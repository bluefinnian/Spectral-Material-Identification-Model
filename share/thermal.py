"""DSC and TGA for the page: python -m share.thermal fit | export FOLDER

fit      trains on openly licensed curves, scores beside the full data -> share/held_out_{dsc,tga}_{open,full}.csv
export   the library and the trees, from every open curve except the page's example

Two things differ from ident/, both chosen on development laboratories (933 DSC curves of 15 materials, each laboratory left out in turn). The DSC model doesn't read the glass
transition and the heat of melting: with them it is right first for 55.2 %, without them for 55.1 %, and the page then needs neither a curve fit nor a sample mass. Candidates are ordered by
the mean of model and search (57.6 %). 200 trees do as well as 500.
TGA follows ident/: the trees read the mass curve in steps of 20 degrees, records of untaught materials are one class of their own, and only cement with its calcium hydroxide step is named.
DSC has held-out laboratories of its own. TGA has too few, so each source is left out in turn.
"""
import json, pickle, sys
from pathlib import Path

import numpy as np, pandas as pd, pyarrow.parquet as pq

from agents.harvest import OUT, ROOT
from ident import thermal
from ident.channels import LEAST_LOSS, LIME, MODEL, OTHER, Calibration, Channel, Fitted, cross, sure, thin
from ident.data import THIN, UNSEEN

from .export import Pack, credits
from .licences import is_open, reason

TREES = 200
UNREAD = [4, 5, 6]              # Tg, its step, heat of melting: columns of thermal.model_inputs
EXAMPLES = {"dsc": ("pet_textile_dsc",), "tga": ("pvc_waste",)}        # the page's examples, left out of the model it ships
BUNDLE = ROOT / "cache/share_thermal.pkl"

SOURCES = {}


def channel(name):
    ch = Channel(name)
    licence = {}
    for s in ch.d.source_id.unique():
        t = pq.read_table(OUT / f"{s}.parquet", columns=["record_id", "licence_id"])
        licence |= dict(zip(t["record_id"].to_pylist(), t["licence_id"].to_pylist()))
    ch.licence = ch.d.record_id.map(licence)
    ch.open = ch.licence.map(is_open).to_numpy(bool)
    if name == "dsc":
        ch.Z[:, UNREAD] = np.nan
    return ch


def calibrated(ch, idx, seed=0):
    keep, ch.dev = ch.dev, idx
    kind, g = ch.folds()
    o = cross(ch, idx, g, kind, seed, opts=dict(MODEL[ch.name][1], trees=TREES))
    ch.dev = keep
    return o, Calibration.fit(o)


def fitted(ch, idx, seed=0):
    return Fitted(ch, idx, seed, opts=dict(MODEL[ch.name][1], trees=TREES))


def answers(cal, r, classes):
    """What the page would say: order, best, named or not."""
    P, S = cal.proba(r, "model"), cal.proba(r, "search")
    both, best = (P + S) / 2, P.argmax(1)
    if "other" in r:
        return both, best, sure("tga", r, classes, P)
    ok = ((1 - P <= cal.q["model"]).sum(1) == 1) & (r["top"] >= cal.novel) & ~thin(classes, best) & (S.argmax(1) == best)
    return both, best, ok


def scored(ch, idx, cal, r, classes):
    both, best, ok = answers(cal, r, classes)
    o, y = np.argsort(-both, 1, kind="stable"), ch.d.y.to_numpy()[idx]
    at = classes[o] == y[:, None]
    d = ch.d.iloc[idx]
    return pd.DataFrame(dict(record_id=d.record_id.to_numpy(), source=d.source.to_numpy(), y=y, known=at.any(1), first=classes[o[:, 0]], place=np.where(at.any(1), at.argmax(1) + 1, 0), named=ok, name=classes[best]))


def strangers(ch, idx, g, cal_of, seed=0):
    """TGA curves of materials that aren't taught, each source left out in turn like the others."""
    out = []
    y = ch.d.y.to_numpy()[idx]
    for s in pd.unique(g[np.isin(y, list(UNSEEN))]):
        f = fitted(ch, idx[g != s], seed)
        q = idx[(g == s) & np.isin(y, list(UNSEEN))]
        r = f.raw(ch.X[q], ch.M[q], ch.z(q))
        out.append(scored(ch, q, cal_of, r, f.classes))
    return pd.concat(out)


def fit():
    for name in ("dsc", "tga"):
        ch = channel(name)
        for which in ("full", "open"):
            dev = ch.dev if which == "full" else ch.dev[ch.open[ch.dev]]
            o, cal = calibrated(ch, dev)
            if name == "dsc":
                f = fitted(ch, dev)
                t = scored(ch, ch.test, cal, f.raw(ch.X[ch.test], ch.M[ch.test], ch.z(ch.test)), f.classes)
            else:
                t = scored(ch, o.idx, cal, dict(search=o.search, model=o.model, top=o.top, **o.more), o.classes)
                if which == "open":
                    t = pd.concat([t, strangers(ch, dev, ch.d.source.to_numpy()[dev], cal)])
            t.to_csv(ROOT / f"share/held_out_{name}_{which}.csv", index=False)
            k = t[t.known]
            print(name, which, dict(trained=len(dev), records=len(k), sources=k.source.nunique(), materials=k.y.nunique(), first=round((k.place == 1).mean(), 3), each_source=round((k.place == 1).groupby(k.source).mean().mean(), 3), five=round(k.place.between(1, 5).mean(), 3), named=round(k.named.mean(), 3),
                                    right=round((k.name == k.y)[k.named].mean(), 3), names=k[k.named].name.value_counts().to_dict(), unknown=int((~t.known).sum()), unknown_named=round(t[~t.known].named.mean(), 3)), flush=True)
            if which == "open":
                q = ch.d[ch.pure].assign(licence=ch.licence[ch.pure], technique=name).groupby(["technique", "source_id", "licence"]).size().rename("records").reset_index()
                SOURCES[name] = q.assign(shared=q.licence.map(is_open), reason=q.licence.map(reason))
                own = np.flatnonzero(ch.pure & ch.open & ~ch.d.source.isin(EXAMPLES[name]).to_numpy())
                b = pickle.loads(BUNDLE.read_bytes()) if BUNDLE.exists() else {}
                b[name] = dict(f=fitted(ch, own), cal=cal, source=ch.d.set_index("record_id").source, licence=ch.licence.set_axis(ch.d.record_id).to_dict())
                BUNDLE.write_bytes(pickle.dumps(b))
    pd.concat(SOURCES.values()).to_csv(ROOT / "share/thermal_sources.csv", index=False)


def trees(p, m):
    """scikit-learn's trees in one table: for a split its feature, threshold and right child (the left one comes next); for a leaf -1 and its row of class shares."""
    F, H, R, V, start = [], [], [], [], [0]
    for e in m.estimators_:
        t = e.tree_; leaf = t.children_left < 0
        assert (t.children_left[~leaf] == np.flatnonzero(~leaf) + 1).all()
        v = t.value[:, 0, :]; v = v / v.sum(1, keepdims=True)
        row = len(V) + np.cumsum(leaf) - 1
        F.append(np.where(leaf, -1, t.feature)); H.append(np.where(leaf, 0, t.threshold)); R.append(np.where(leaf, row, t.children_right)); V.extend(v[leaf]); start.append(start[-1] + len(leaf))
    p.add("feature", np.concatenate(F).astype("i2")); p.add("threshold", np.concatenate(H).astype("f4")); p.add("right", np.concatenate(R).astype("i4"))
    p.add("share", np.round(65535 * np.array(V)).astype("u2")); p.add("tree", np.array(start, "i4"))


def export(out):
    b = pickle.loads(BUNDLE.read_bytes())
    for name in ("dsc", "tga"):
        f, cal, ids = b[name]["f"], b[name]["cal"], b[name]["f"].lib.ids
        src = b[name]["source"][ids].to_numpy(); lic = [b[name]["licence"][i] for i in ids]
        assert all(map(is_open, lic)) and not set(src) & set(EXAMPLES[name])
        X, M, n = f.lib.F, f.lib.E > 0 if name == "dsc" else None, len(f.lib.F)           # TGA: the mass left and the root of its rate, as thermal.tga_shape has them
        half = X.shape[1] // 2
        p = Pack()
        if name == "dsc":           # a curve is heating or cooling, never both: one half is kept
            cool = M[:, half:].any(1)
            X, M = (np.where(cool[:, None], a[:, half:], a[:, :half]) for a in (X, M))
            p.add("cool", cool.astype("u1")); p.add("M", np.packbits(M, axis=1))
        top = np.maximum(np.abs(X).max(1), 1e-12)
        p.add("X", np.round(32767 * X / top[:, None]).astype("i2")); p.add("scale", (top / 32767).astype("f4"))
        sources = sorted(set(src))
        p.add("source", np.array([sources.index(s) for s in src], "u2")); p.add("taught", np.searchsorted(f.classes, f.lib.y).astype("u1"))
        trees(p, f.model.m)
        who = credits(sources)
        one = dict(zip(src, lic))
        meta = dict(channel=name, classes=f.classes.tolist(), never_named=sorted(THIN & set(f.classes)), t_search=cal.t_search, t_model=cal.t_model, novel=cal.novel, q=cal.q["model"], **(dict(overlap=f.lib.min_overlap) if name == "dsc" else dict(model_classes=[c if c != OTHER else None for c in f.model.classes], lime=LIME, least_loss=LEAST_LOSS)), spectra=n,
                    sources=[dict(id=s, licence=one[s], **{k: who[s].get(k) for k in ("authors", "title", "url")}) for s in sources], pack=p.write(out / f"{name}.bin"))
        if name == "tga":           # curves of untaught materials: they train the class that gets no name and are not searched
            other = b[name]["source"][f.untaught.ids]; assert all(is_open(b[name]["licence"][i]) for i in f.untaught.ids) and not set(other) & set(EXAMPLES[name])
            meta["untaught"] = dict(spectra=len(other), sources=sorted(set(other)))
        (out / f"{name}.json").write_text(json.dumps(meta, ensure_ascii=False))
        print(name, n, "curves", len(sources), "sources", f.classes.tolist(), p.n, "bytes", {k: v["shape"] for k, v in p.at.items()})


if __name__ == "__main__":
    fit() if sys.argv[1] == "fit" else export(Path(sys.argv[2]))
