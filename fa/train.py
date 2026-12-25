"""Train and score the fracture classifier.

  python -m fa.train --offtopic DIR          # five folds, no specimen on both sides; writes results/fracture_*.csv and .json
  python -m fa.train --final --holdout G,G   # all crops except those groups; writes models/fracture.pt

Fixed before the first run: the network, the schedule, the 90 % precision target of the probability limit and the 95 % percentile of the distance limit.
Temperature and both limits for a fold come from the other folds' out-of-fold predictions. Off-topic images are never trained on.
"""
import argparse, json, random
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold

from .guard import refuse_blind
from .fracture import CLASSES, CT, MODEL, ROOT, Head, backbone, decide, distance, read, softmax, tensor

DATA, OUT, CACHE = ROOT / "data/fracture", ROOT / "results", ROOT / "cache"
VIEWS, EPOCHS, BATCH, LR, FOLDS, SEED = 6, 10, 32, 1e-4, 5, 0
TARGET, KEEP = .90, .95


def augment(g, r):
    s = int(384 * r.uniform(.6, 1)); y, x = r.integers(0, 385 - s, 2)
    g = np.rot90(g[y:y + s, x:x + s], r.integers(4))
    g = (g[:, ::-1] if r.random() < .5 else g).astype(np.float32) / 255
    g = g ** r.uniform(.6, 1.6)
    if r.random() < .4:
        g = cv2.GaussianBlur(g.copy(), (0, 0), r.uniform(.5, 2))
    return (255 * g + r.normal(0, r.uniform(0, 8), g.shape)).clip(0, 255).astype(np.uint8)


@torch.no_grad()
def front(images, f):
    return torch.cat([f(torch.stack([tensor(g) for g in images[i:i + 32]])).half() for i in range(0, len(images), 32)])


def cached(name, make):
    CACHE.mkdir(exist_ok=True); p = CACHE / f"{name}.pt"
    if not p.exists():
        torch.save(make(), p)
    return torch.load(p, weights_only=True)


def fit(Z, y, rows, epochs=EPOCHS):
    """Z: (views, n, c, h, w), view 0 is the plain image. Classes are drawn equally often, and specimens equally often inside a class."""
    torch.manual_seed(SEED); rng = np.random.default_rng(SEED)
    h = Head(backbone()[1]); h.train()
    opt = torch.optim.AdamW([dict(params=h.last.parameters(), lr=LR), dict(params=[*h.norm.parameters(), *h.fc.parameters()], lr=10 * LR)], weight_decay=.05)
    idx, w = rows["i"].to_numpy(), rows["w"].to_numpy()
    steps = epochs * len(idx) // BATCH
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, [LR, 10 * LR], total_steps=steps)
    for _ in range(steps):
        i = rng.choice(idx, BATCH, p=w); v = rng.integers(0, len(Z), BATCH)
        loss = torch.nn.functional.cross_entropy(h(Z[v, i].float())[0], y[i], label_smoothing=.05)
        opt.zero_grad(); loss.backward(); opt.step(); sch.step()
    return h.eval()


@torch.no_grad()
def run(h, Z):
    r = [h(Z[i:i + 64].float()) for i in range(0, len(Z), 64)]
    return torch.cat([a for a, _ in r]).numpy(), torch.cat([b for _, b in r]).numpy()


def weights(d):
    n = d.groupby(["label_1", "group"]).i.transform("size") ** .5       # square root: a big specimen counts more than a small one, but not in proportion
    w = 1 / n; w = w / w.groupby(d.label_1).transform("sum")
    return d.assign(w=w / w.sum())


def rule(z, y, dist):
    """Temperature by least log loss; then the lowest probability limit that keeps named modes right TARGET of the time."""
    T = min(np.arange(.4, 4, .05), key=lambda t: -np.log(softmax(z, t)[np.arange(len(y)), y] + 1e-9).mean())
    p = softmax(z, T); d_max = float(np.quantile(dist, KEEP)); named = (p.argmax(1) != CT) & (dist <= d_max)
    for t in np.arange(.2, .99, .01):
        m = named & (p.max(1) >= t)
        if m.sum() < 20 or (p.argmax(1)[m] == y[m]).mean() >= TARGET:
            break
    return dict(T=float(round(T, 2)), p_min=float(round(t, 2)), d_max=d_max)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--offtopic"); a.add_argument("--final", action="store_true"); a.add_argument("--holdout", default="")
    a = a.parse_args(argv); OUT.mkdir(exist_ok=True)
    [refuse_blind(p) for p in (DATA, a.offtopic or DATA)]
    d = pd.read_csv(DATA / "labels.csv"); d["i"] = range(len(d)); y = torch.tensor([CLASSES.index(c) for c in d.label_1]); Y = y.numpy()

    def views():
        f, r = backbone()[0], np.random.default_rng(SEED)
        G = [read(DATA / "crops" / c) for c in d.crop]
        return torch.stack([front(G, f)] + [front([augment(g, r) for g in G], f) for _ in range(VIEWS)])
    Z = cached("fracture_views", views)
    if len(Z[0]) != len(d):
        raise SystemExit("cache/fracture_views.pt belongs to another label file; remove it")

    if a.final:
        out = set(a.holdout.split(",")) - {""}
        if out - set(d.group):
            raise SystemExit(f"unknown groups: {out - set(d.group)}")
        tr = weights(d[~d.group.isin(out)]); h = fit(Z, y, tr); r = json.loads((OUT / "fracture_scores.json").read_text())["rule_all"]
        _, F = run(h, Z[0, tr.i.to_numpy()])
        MODEL.parent.mkdir(exist_ok=True)
        torch.save(dict(head={k: v.half() for k, v in h.state_dict().items()}, bank=torch.tensor(F), rule=r, info=dict(crops=len(tr), specimens=int(tr.group.nunique()), left_out=sorted(out), seed=SEED)), MODEL)
        print("saved", MODEL, len(tr)); return

    fold = np.zeros(len(d), int)
    for k, (_, te) in enumerate(StratifiedGroupKFold(FOLDS, shuffle=True, random_state=SEED).split(d, d.label_1, d.group)):
        fold[te] = k
    off = [] ; ON = None
    if a.offtopic:
        fs = sorted(Path(a.offtopic).glob("*.jpg"))
        ON = cached("fracture_offtopic", lambda: front([read(f) for f in fs], backbone()[0])); off = [f.stem.split("__")[-1] for f in fs]
    z, dist, probe = np.zeros((len(d), len(CLASSES))), np.zeros(len(d)), np.zeros(len(d), int)
    pool = Z[0].float().mean((2, 3)).numpy(); far = []
    for k in range(FOLDS):
        tr, te = weights(d[fold != k]), np.flatnonzero(fold == k)
        assert not set(tr.group) & set(d.group.iloc[te])
        h = fit(Z, y, tr); zt, F = run(h, Z[0, te]); _, B = run(h, Z[0, tr.i.to_numpy()])
        z[te], dist[te] = zt, distance(F, B)
        s = pool[tr.i].std(0) + 1e-6
        probe[te] = LogisticRegression(C=.1, max_iter=500, class_weight="balanced").fit(pool[tr.i] / s, Y[tr.i]).predict(pool[te] / s)
        if len(off):
            zo, Fo = run(h, ON); far.append((zo, distance(Fo, B)))
        print("fold", k, "accuracy", round(float((zt.argmax(1) == Y[te]).mean()), 3), flush=True)
    p, ans, rules = np.zeros_like(z), np.zeros(len(d), int), []
    for k in range(FOLDS):
        o, te = fold != k, fold == k
        r = rule(z[o], Y[o], dist[o]); rules.append(r)
        p[te] = softmax(z[te], r["T"]); ans[te] = decide(p[te], dist[te], r)
    res = d[["crop", "source", "group", "label_1", "depositor_label"]].assign(fold=fold, forced=[CLASSES[i] for i in p.argmax(1)], answer=[CLASSES[i] for i in ans], probe=[CLASSES[i] for i in probe], p_max=p.max(1).round(4), distance=dist.round(4))
    for i, c in enumerate(CLASSES):
        res["p_" + c] = p[:, i].round(4)
    res.to_csv(OUT / "fracture_predictions.csv", index=False)
    if len(off):
        rows = [dict(category=c, fold=k, image=i, called=CLASSES[j]) for k, (zo, do) in enumerate(far) for i, (c, j) in enumerate(zip(off, decide(softmax(zo, rules[k]["T"]), do, rules[k])))]
        pd.DataFrame(rows).to_csv(OUT / "fracture_offtopic.csv", index=False)
    (OUT / "fracture_scores.json").write_text(json.dumps(dict(rules=rules, rule_all=rule(z, Y, dist), crops=len(d), specimens=int(d.group.nunique())), indent=1))


if __name__ == "__main__":
    main()
