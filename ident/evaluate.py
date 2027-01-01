"""Score every trained channel. One JSON per channel and one CSV of test predictions, read by report.py and fusion.py.

Three accuracies on the same classes: within source (new specimens, instruments seen), held-out sources (the number to quote), and the leaked random split.
"""
import json

import numpy as np, pandas as pd

from .channels import ALPHA_NOVEL, ALPHA_SET, Calibration, Channel, Fitted, balanced_weights, cluster_ci, cross, dev_predictions, ece, named, softmax, weighted_quantile
from . import data
from .data import THIN, UNSEEN

METHODS = ("search", "model")


def score(y, pred, cluster, source):
    hit = (y == pred).astype(float)
    rec = lambda k: pd.Series(hit[k]).groupby(y[k]).mean().mean()
    by = pd.Series(hit).groupby(source).agg(["mean", "size"])
    return dict(accuracy=hit.mean(), accuracy_ci=cluster_ci(lambda k: hit[k].mean(), cluster), class_recall=rec(np.arange(len(y))), class_recall_ci=cluster_ci(rec, cluster),
                source_mean=by["mean"].mean(), records=len(y), specimens=len(set(cluster)), sources=len(by), classes=len(set(y)),
                by_source={s: [float(a), int(n)] for s, a, n in by.itertuples()})


def compare(y, a, b, cluster):
    d = (a == y).astype(float) - (b == y)
    return dict(difference=d.mean(), ci=cluster_ci(lambda k: d[k].mean(), cluster))


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, np.ndarray)):
        return [clean(v) for v in o]
    return round(float(o), 5) if isinstance(o, (float, np.floating)) else int(o) if isinstance(o, np.integer) else o


def evaluate(ch, seed=0):
    d, res = ch.d, dict(channel=ch.name, dev_records=len(ch.dev), test_records=len(ch.test))
    y, spec = d.y.to_numpy(), (d.source + "|" + d.specimen).to_numpy()
    kind, g = ch.folds()
    # ---- calibration, dev sources only
    o = dev_predictions(ch, seed)
    cal = Calibration.fit(o)
    res |= dict(calibration=dict(basis=f"each dev {kind} predicted by a model that did not see it", records=cal.n, groups=len(set(o.group)), alpha_set=ALPHA_SET, alpha_novel=ALPHA_NOVEL,
                                 t_search=cal.t_search, t_model=cal.t_model, novel=cal.novel, q=cal.q),
                dev_out_of_source={m: score(o.y, o.classes[np.nanargmax(getattr(o, m), 1)], spec[o.idx], d.source.to_numpy()[o.idx]) for m in METHODS})
    # ---- within source: specimens held out, their sources seen
    rng = np.random.default_rng(seed)
    u = pd.unique(spec[ch.dev])
    w = cross(ch, ch.dev, pd.Series(spec[ch.dev]).map(dict(zip(rng.permutation(u), np.arange(len(u)) % 5))).to_numpy(), "specimen", seed)
    res["within"] = {m: score(w.y, w.classes[np.nanargmax(getattr(w, m), 1)], spec[w.idx], d.source.to_numpy()[w.idx]) for m in METHODS}
    # ---- the held-out sources, once
    f = Fitted(ch, ch.dev, seed)
    r = f.raw(ch.X[ch.test], ch.M[ch.test], ch.z(ch.test))
    known = named(y[ch.test], f.classes)
    cal_c = [int(np.searchsorted(cal.classes, c)) for c in f.classes]
    yt, st, sr = y[ch.test], spec[ch.test], d.source.to_numpy()[ch.test]
    pred = pd.DataFrame(dict(record_id=d.record_id.to_numpy()[ch.test], y=yt, known=known, source=sr, specimen=st, nearest=f.lib.ids[r["hit"]], top=r["top"]))
    res["held_out"], res["classes"] = {}, f.classes.tolist()
    for m in METHODS:
        P, best, ans, size, new = cal.decide(r, m, classes=f.classes)
        lab, p = f.classes[best], P.max(1)
        pred[f"{m}_label"], pred[f"{m}_p"], pred[f"{m}_answered"], pred["novel"] = lab, p, ans, new
        if m == "model":
            for j, c in enumerate(f.classes):
                pred["P:" + c] = P[:, j]
        h = lab == yt
        e, bins = ece(p[known], h[known])
        q = score(yt[known], lab[known], st[known], sr[known])
        q |= dict(ece=e, reliability=bins)
        q["abstain"] = abstain(yt, lab, ans, known, st)
        q["curve"] = curve(cal, o, r, m, f, yt, known)
        res["held_out"][m] = q
    res["model_minus_search"] = compare(yt[known], pred.model_label.to_numpy()[known], pred.search_label.to_numpy()[known], st[known])
    miss = pred[known & (pred.model_label != pred.y)]
    res["confusions"] = [dict(true=a, called=b, records=int(n), specimens=int(s), sources=t) for (a, b), n, s, t in
                         ((k, len(v), v.specimen.nunique(), sorted(set(v.source))) for k, v in miss.groupby(["y", "model_label"]))]
    res["confusions"].sort(key=lambda c: -c["records"])
    # ---- leaked baseline, same classes and methods
    rp = d.random_part.to_numpy()
    tr, te = np.flatnonzero(ch.pure & np.isin(rp, ["train", "validation"])), np.flatnonzero(ch.pure & (rp == "test"))
    fl = Fitted(ch, tr, seed)
    k = te[named(y[te], fl.classes)]
    rl = fl.raw(ch.X[k], ch.M[k], ch.z(k))
    res["leaked"] = {m: score(y[k], fl.classes[rl[m].argmax(1)], spec[k], d.source.to_numpy()[k]) for m in METHODS}
    return res, pred, (f, cal, o)


def abstain(y, lab, ans, known, cluster):
    hit = lab == y
    k = known & ans
    out = dict(answered=ans[known].mean(), answered_ci=cluster_ci(lambda i: ans[known][i].mean(), cluster[known]), right_when_answered=hit[k].mean() if k.any() else np.nan,
               right_when_answered_ci=cluster_ci(lambda i: hit[k][i].mean(), cluster[k]) if k.sum() > 5 else [np.nan, np.nan], answered_records=k.sum())
    for name in sorted(set(y[~known])):
        u = y == name
        out.setdefault("unseen", {})[name] = dict(records=u.sum(), specimens=len(set(cluster[u])), abstained=(~ans[u]).mean(),
                                                  ci=cluster_ci(lambda i: (~ans[u])[i].mean(), cluster[u]) if len(set(cluster[u])) > 3 else [np.nan, np.nan])
    return out


def curve(cal, o, r, m, f, y, known):
    """Trade-off at other error levels. Reported for the reader; the operating point was fixed beforehand."""
    w = balanced_weights(o.group)
    s = 1 - softmax(getattr(o, m), getattr(cal, "t_" + m))[np.arange(len(o.y)), np.searchsorted(o.classes, o.y)]
    out = []
    for a in (.01, .02, .05, .1, .15, .2, .3):
        q = float(weighted_quantile(s, w, min(1, (1 - a) * (1 + 1 / len(s)))))
        _, b, ans, _, _ = cal.decide(r, m, q=q, classes=f.classes)
        k = known & ans
        out.append(dict(alpha=a, answered=ans[known].mean(), right=(f.classes[b][k] == y[k]).mean() if k.any() else np.nan, unseen_abstained=(~ans[~known]).mean() if (~known).any() else np.nan))
    return out


def withheld(ch, seed=0, min_records=5, cal=None):
    """Leave one class out of training entirely, then show it to the identifier. Uses the held-out sources, with the limits set for the full class list."""
    d, rows = ch.d, []
    _, g = ch.folds()
    y = d.y.to_numpy()
    cal = cal or Calibration.fit(cross(ch, ch.dev, g, seed=seed))
    for c in sorted(set(y[ch.dev]) - UNSEEN - THIN):
        te = ch.test[y[ch.test] == c]
        if len(te) < min_records:
            continue
        f = Fitted(ch, ch.dev[y[ch.dev] != c], seed)
        r = f.raw(ch.X[te], ch.M[te], ch.z(te))
        for m in METHODS:
            _, b, ans, _, new = cal.decide(r, m, classes=f.classes)
            rows.append(dict(channel=ch.name, withheld=c, method=m, records=len(te), specimens=d.specimen.iloc[te].nunique(), abstained=round(float((~ans).mean()), 3),
                             most_often_called=pd.Series(f.classes[b][ans]).mode().iloc[0] if ans.any() else ""))
    return pd.DataFrame(rows)


def evaluate_small(ch, seed=0):
    """For a method with too few records to set sources aside for good: every score leaves one source out in turn. Limits come from the same predictions, so
    the abstain figures are optimistic, and there is no leaked baseline because the census made no split."""
    d = ch.d
    y, spec = d.y.to_numpy(), (d.source + "|" + d.specimen).to_numpy()
    kind, g = ch.folds()
    o = dev_predictions(ch, seed)
    cal = Calibration.fit(o)
    res = dict(channel=ch.name, dev_records=len(ch.dev), test_records=0, classes=o.classes.tolist(), thin=True, held_out={}, confusions=[],
               calibration=dict(basis="each source predicted without itself", records=cal.n, groups=len(set(o.group)), t_search=cal.t_search, t_model=cal.t_model, novel=cal.novel, q=cal.q))
    pred = pd.DataFrame(dict(record_id=d.record_id.to_numpy()[o.idx], y=o.y, known=True, source=d.source.to_numpy()[o.idx], specimen=spec[o.idx], top=o.top, novel=o.top < cal.novel))
    for m in METHODS:
        P, best, ans, _, _ = cal.decide(dict(search=o.search, model=o.model, top=o.top, **o.more), m)
        lab, p = o.classes[best], P.max(1)
        q = score(o.y, lab, spec[o.idx], pred.source.to_numpy())
        q["ece"], q["reliability"] = ece(p, lab == o.y)
        q["abstain"] = abstain(o.y, lab, ans, np.ones(len(o.y), bool), spec[o.idx])
        pred[f"{m}_label"], pred[f"{m}_p"], pred[f"{m}_answered"] = lab, p, ans
        res["held_out"][m] = q
    res["model_minus_search"] = compare(o.y, pred.model_label.to_numpy(), pred.search_label.to_numpy(), spec[o.idx])
    B = np.stack([cal.proba(dict(search=o.search, model=o.model), m) for m in METHODS]).mean(0)      # the order the tool lists them in
    true = np.searchsorted(o.classes, o.y)
    pred["place"] = (np.nan_to_num(B) > B[np.arange(len(B)), true][:, None]).sum(1) + 1
    u = untaught(ch, cal, seed)
    for m in METHODS:
        res["held_out"][m]["abstain"]["unseen"] = {k: dict(records=len(v), specimens=v.specimen.nunique(), abstained=1 - v[f"{m}_answered"].mean(), ci=[np.nan, np.nan]) for k, v in u.groupby("y")}
    return res, pd.concat([pred, u], ignore_index=True), (Fitted(ch, ch.dev, seed), cal, o)


def untaught(ch, cal, seed=0):
    """What a small method does with materials it is not taught: each source is shown to a tool built without it."""
    d, rows = ch.d, []
    for s, i in d[ch.pure & d.y.isin(UNSEEN)].groupby("source").indices.items():
        i = np.flatnonzero(ch.pure & d.y.isin(UNSEEN))[i]
        f = Fitted(ch, ch.dev[(d.source.iloc[ch.dev] != s).to_numpy()], seed)
        r = f.raw(ch.X[i], ch.M[i], ch.z(i))
        t = pd.DataFrame(dict(record_id=d.record_id.to_numpy()[i], y=d.y.to_numpy()[i], known=False, source=s, specimen=(d.source + "|" + d.specimen).to_numpy()[i], top=r["top"], material=d.material_label.to_numpy()[i]))
        for m in METHODS:
            P, best, ans, _, new = cal.decide(r, m, classes=f.classes)
            t[f"{m}_label"], t[f"{m}_p"], t[f"{m}_answered"], t["novel"] = f.classes[best], P.max(1), ans, new
        rows.append(t)
    return pd.concat(rows, ignore_index=True)


def run(cfg, seed, out):
    """draws: true holds out other laboratories in every run, see data.split. The seed then sets the laboratories and the random start together."""
    keep = {}
    data.DRAW = seed if cfg.get("draws") else None
    for c in cfg["channels"]:
        ch = Channel(c)
        res, pred, (f, cal, o) = (evaluate_small if c == "tga" else evaluate)(ch, seed)
        res["corpus"] = corpus_version()
        (out / f"{c}_seed{seed}.json").write_text(json.dumps(clean(res), indent=1))
        pred.round(5).to_csv(out / f"pred_{c}_seed{seed}.csv", index=False)
        keep[c] = ch, f, cal, o, pred
        print(c, {m: tuple(round(res[k][m]["accuracy"], 3) if k in res else None for k in ("within", "held_out", "leaked")) for m in METHODS}, flush=True)
        if cfg.get("withheld") and c != "tga":
            withheld(ch, seed, cal=cal).to_csv(out / f"withheld_{c}_seed{seed}.csv", index=False)
    if cfg.get("fusion"):
        from . import fusion
        e = fusion.experiment(keep, seed, channels=[c for c in cfg["channels"] if c != "tga"], out=out)
        if "tga" in keep:
            fusion.real_cases(keep, e["reliability"], e["weight"], e["limit"], e["universe"], seed).to_csv(out / f"fusion_real_seed{seed}.csv", index=False)
        e["corpus"] = corpus_version()
        (out / f"fusion_seed{seed}.json").write_text(json.dumps(clean(e), indent=1))


def corpus_version():
    """Names the corpus a number came from: record count and a digest of every record id in the split files."""
    import hashlib

    from agents.harvest import ROOT
    h, n = hashlib.sha256(), 0
    for f in sorted((ROOT / "splits").glob("grouped_*.csv")):
        t = pd.read_csv(f, usecols=["record_id", "part"]).sort_values("record_id")
        h.update(t.to_csv(index=False).encode()); n += len(t)
    return f"{n} split records, {h.hexdigest()[:12]}" + (f", laboratories drawn again, draw {data.DRAW}" if data.DRAW is not None else "")
