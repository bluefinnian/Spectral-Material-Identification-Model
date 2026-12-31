"""The nitrile line near 2237 cm-1, which preprocessing cuts out: python -m ident.nitrile

ABS, ASA, SAN and PAN hold acrylonitrile, polystyrene does not, and their other lines are nearly the same. strength() reads the height of a narrow line there above a straight
background, in units of the noise beside it. The limit is set on development sources only, then checked once on the held-out ones.
"""
import numpy as np, pandas as pd, pyarrow.parquet as pq
from scipy.ndimage import gaussian_filter1d

from agents.harvest import OUT, ROOT

from .preprocess import to_absorbance

HAS = {"ABS", "SAN", "PAN", "ASA"}
STYRENE = {"PS", "ABS", "SAN", "ASA"}
# {channel: (limit, share of ABS, SAN and PAN spectra above it, share of PS above it)}: development sources, every source counting equally
RATE = {"raman": (6., .96, .01), "infrared": (5., .72, .04)}
WINDOW, LINE = (2180., 2290.), (2224., 2250.)


def strength(x, y, kind=""):
    """Signal to noise of the line, or None when the spectrum does not cover the region finely enough."""
    x, y = np.asarray(x, float), to_absorbance(np.asarray(y, float), kind)
    ok = np.isfinite(x) & np.isfinite(y)
    o = np.argsort(x[ok]); x, y = x[ok][o], y[ok][o]
    k = (x >= WINDOW[0]) & (x <= WINDOW[1])
    if k.sum() < 12 or x[k][0] > WINDOW[0] + 10 or x[k][-1] < WINDOW[1] - 10:
        return None
    g = np.arange(WINDOW[0] + 2, WINDOW[1] - 1, 2.)
    native = np.median(np.diff(x[k]))
    v = np.interp(g, x, gaussian_filter1d(y, 4 / native) if native < 8 else y)     # 4 cm-1 wide smoothing: the line is about 10 wide
    line = (g >= LINE[0] - 8) & (g <= LINE[1] + 8)
    p = np.polyfit(g[~line], v[~line], 2)
    r = v - np.polyval(p, g)
    noise = max(r[~line].std(ddof=3), 1e-3 * np.ptp(y), 1e-12)       # digitised or smoothed curves have no noise of their own; a line under 0.1 % of the spectrum is not counted
    top = (g >= LINE[0]) & (g <= LINE[1])
    return float(r[top].max() / noise)


def reweigh(P, classes, channel, z):
    """P (classes on the last axis) with the line taken into account. Only the split between PS, ABS, ASA and SAN changes; what they hold together stays."""
    classes = list(classes)
    i = [classes.index(c) for c in sorted(STYRENE) if c in classes]
    if channel not in RATE or z is None or not np.isfinite(z) or len(i) < 2:
        return P
    limit, there, false = RATE[channel]
    f = np.array([(there if classes[j] in HAS else false) if z > limit else 1 - (there if classes[j] in HAS else false) for j in i])
    P = P.copy()
    w = P[..., i] * f
    P[..., i] = w / np.maximum(w.sum(-1, keepdims=True), 1e-300) * P[..., i].sum(-1, keepdims=True)
    return P


def measured(channel):
    g = pd.read_csv(ROOT / f"splits/grouped_{channel}.csv")
    out = []
    for s, q in g.groupby("source_id"):
        t = pq.read_table(OUT / f"{s}.parquet", columns=["record_id", "axis", "values", "value_kind", "grade", "material_label"]).to_pandas()
        for r in t[t.record_id.isin(set(q.record_id))].itertuples():
            name = r.material_label if r.material_label != "other polymer" else (r.grade or "other polymer")
            if name in HAS | {"PS"}:
                out.append(dict(record_id=r.record_id, source=s, material=name, z=strength(r.axis, r.values, r.value_kind)))
    return pd.DataFrame(out).merge(g[["record_id", "part", "sample_id"]], on="record_id")


def check(channel, seed=0):
    """What the line changes, on styrene plastics: development sources each left out in turn, and the held-out ones."""
    from . import channels as C
    ch, t = C.Channel(channel), measured(channel).set_index("record_id").z
    o = C.dev_predictions(ch, seed)
    cal, f = C.Calibration.fit(o), C.Fitted(ch, ch.dev, seed)
    rows = []
    for part, idx, r, classes in (("dev, one left out in turn", o.idx, dict(search=o.search, model=o.model, top=o.top), o.classes),
                                  ("held out", ch.test, f.raw(ch.X[ch.test], ch.M[ch.test]), f.classes)):
        y, z = ch.d.y.to_numpy()[idx], t.reindex(ch.d.record_id.iloc[idx]).to_numpy(float)
        P, S, old = cal.proba(r, "model"), cal.proba(r, "search"), r["top"] >= cal.novel
        for i in np.flatnonzero(np.isin(y, ["PS", "ABS", "SAN"]) & np.isin(y, classes)):
            a = dict(channel=channel, part=part, source=ch.d.source.iloc[idx[i]], record_id=ch.d.record_id.iloc[idx[i]], y=y[i], z=z[i])
            for k, p, s in (("without", P[i], S[i]), ("with", reweigh(P[i], classes, channel, z[i]), reweigh(S[i], classes, channel, z[i]))):
                b = classes[p.argmax()]
                a |= {f"{k}_best": b, f"{k}_search": classes[s.argmax()], f"{k}_named": bool((1 - p <= cal.q["model"]).sum() == 1 and old[i] and b == classes[s.argmax()])}
            rows.append(a)
    return pd.DataFrame(rows)


def table(t):
    t = t.copy()
    for k in ("without", "with"):
        t[k], t[k + "_right"], t[k + "_wrong"] = t[k + "_best"] == t.y, t[k + "_named"] & (t[k + "_best"] == t.y), t[k + "_named"] & (t[k + "_best"] != t.y)
        t[k + "_s"] = t[k + "_search"] == t.y
    return t.groupby(["channel", "part", "y"], sort=False).agg(records=("y", "size"), sources=("source", "nunique"), line_seen=("z", "count"), model_without=("without", "mean"), model_with=("with", "mean"), search_without=("without_s", "mean"), search_with=("with_s", "mean"),
                                                               named_right_without=("without_right", "sum"), named_right_with=("with_right", "sum"), named_wrong_without=("without_wrong", "sum"), named_wrong_with=("with_wrong", "sum")).reset_index()


if __name__ == "__main__":
    t = pd.concat([check(c) for c in RATE], ignore_index=True)
    t.round(3).to_csv(ROOT / "results/nitrile.csv", index=False)
    table(t).round(4).to_csv(ROOT / "results/nitrile_summary.csv", index=False)
    pd.set_option("display.width", 250); print(table(t).round(2).to_string())
