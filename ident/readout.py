"""Identification from values read off the curve and compared with published values. No example spectrum is used, so a material can be named from a table alone.

Bands: which of the published band positions of a material does the spectrum show, and how much of the spectrum's strong bands does the material account for? Both
are weighed against chance, because a spectrum with many peaks agrees with any list. Transitions: each value read by thermal.read_off against published
values of the SAME convention; a published value whose convention is not stated is never used (thermal.ConventionMismatch).

The numbers below are set by hand from what they mean and are not fitted to any spectrum.
"""
from collections import defaultdict

import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import bands, thermal
from .data import UNSEEN
from .preprocess import SPECS

KNOWN = ROOT / "corpus/tables/known_values.parquet"
SHOWN = .85              # a published band is there in 85 % of good spectra of the right material
OWN = .75                # 75 % of the strong peaks of the right material are in its list, which is never complete
STRONG = .30             # a strong peak reaches 30 % of the highest
ANSWER = np.log(20)      # the best material must beat the second by odds of 20 to 1, and chance as well
MIN_BANDS = 3


def band_table(channel):
    """{material: sorted positions}: the short list with its sources in bands.py, and the corpus table of published values where there is one."""
    out = defaultdict(list)
    for w, _, cls, _ in bands.TABLE[channel]:
        for c in cls:
            out[c].append(float(w))
    if KNOWN.exists():
        t = pd.read_parquet(KNOWN)
        t = t[(t.property == f"band_{channel}") & (t.value_basis == "measured") & t.material_label.notna() & t.value.notna()]
        for r in t.itertuples():       # "other polymer" is a pool, so its members go by their own names (PCL, PEEK)
            out[r.material if r.material_label in UNSEEN else thermal.MERGE.get(r.material_label, r.material_label)].append(float(r.value))
    ax, tol = SPECS[channel].axis, bands.TOL[channel]
    res = {}
    for c, v in out.items():
        v = np.array(sorted(x for x in v if np.abs(ax - x).min() <= 6))
        if len(v):  # values closer than half a tolerance are one band reported by several sources
            v = np.array([g.mean() for g in np.split(v, np.flatnonzero(np.diff(v) > tol / 2) + 1)])
        if len(v) >= MIN_BANDS:
            res[c] = v
    return res


def score_bands(x, m, channel, table):
    """Log odds of each material against chance agreement."""
    ax, tol = SPECS[channel].axis[m], bands.TOL[channel]
    p, h = bands.peak_heights(x, channel)
    if not len(p) or not m.any():
        return {c: 0. for c in table}
    near = lambda grid, pts: (np.abs(grid[:, None] - pts[None]).min(1) <= tol)
    f = np.clip(near(ax, p).mean(), .02, .95)         # chance that any position lies near some peak
    s = p[h >= STRONG]
    out = {}
    for c, b in table.items():
        b = b[np.abs(ax[:, None] - b[None]).min(0) <= 6]
        if len(b) < MIN_BANDS:
            out[c] = -np.inf; continue
        hit, g = near(b, p), np.clip(near(ax, b).mean(), .02, .95)
        own = near(s, b)
        out[c] = float(hit.sum() * np.log(SHOWN / f) + (~hit).sum() * np.log((1 - SHOWN) / (1 - f)) + own.sum() * np.log(OWN / g) + (~own).sum() * np.log((1 - OWN) / (1 - g)))
    return out


def decide(score):
    s = sorted(score.items(), key=lambda q: -q[1])
    if not s or not np.isfinite(s[0][1]):
        return "ABSTAIN", None
    second = max(s[1][1] if len(s) > 1 else 0., 0.)
    return (s[0][0] if s[0][1] - second >= ANSWER else "ABSTAIN"), s[0][0]


# ---- transitions
SPREAD = {"Tg": 4., "Tm": 4., "Tc": 6.}   # degC allowed between laboratories when the table holds fewer than three values
MISSING = .10                              # chance that a published transition inside the scanned range is not seen
RANGE = 250.                               # a peak of an unknown material falls anywhere in this many degrees


READ_AS = {"Tg": ("midpoint", "inflection"), "Tm": ("peak",), "Tc": ("peak",)}     # conventions that thermal.read_off's own reading satisfies: it fits a
                                                                                      # symmetric step, whose half height is also its inflection


def thermal_table():
    """{(material, property): (mean, spread, values)}, stated conventions only. Materials keep their exact name (PCL, PEEK) and are not pooled."""
    if not KNOWN.exists():
        return {}
    t = pd.read_parquet(KNOWN)
    t = t[t.property.isin(SPREAD) & (t.value_basis == "measured") & t.material_label.notna() & t.value.notna()]
    c = t.convention.fillna("not stated").str.lower()
    t = t[[any(w in v for w in READ_AS[p]) for p, v in zip(t.property, c)]]
    t = t.assign(m=t.material if "material" in t else t.material_label)
    out = {}
    for (m, p), g in t.groupby(["m", "property"]):
        # one paper with ten blends of one plastic is one opinion, so the mean is over papers
        v = (g.groupby("source").value.mean() if "source" in g else g.value).to_numpy(float)
        out[m, p] = float(v.mean()), float(max(v.std(ddof=1), 2.) if len(v) >= 3 else SPREAD[p]), len(v)
    return out


def classes():
    """{exact material: class of the corpus}"""
    t = pd.read_parquet(KNOWN).dropna(subset=["material", "material_label"]).drop_duplicates("material")
    return {m: thermal.MERGE.get(c, c) for m, c in zip(t.material, t.material_label)}


def score_transitions(transitions, segment, lo, hi, table):
    """Log odds of each material against a transition at any temperature. A property the table lacks for a material says nothing for or against it."""
    got = {t.name: t for t in transitions if t.name in SPREAD}
    out = {}
    for c in sorted({c for c, _ in table}):
        s, n = 0., 0
        for p in (("Tg", "Tm") if segment == "heating" else ("Tc",)):
            ref = table.get((c, p))
            if ref and lo + 10 < ref[0] < hi - 10:
                n += 1
                if p in got:
                    e = np.hypot(ref[1], got[p].u)
                    s += np.log((1 - MISSING) * np.exp(-.5 * ((got[p].value - ref[0]) / e) ** 2) / (e * np.sqrt(2 * np.pi)) + MISSING / RANGE) - np.log(1 / RANGE)
                else:
                    s += np.log(MISSING)
        out[c] = s if n else -np.inf
    return out


def run_thermal(part="test"):
    """Every heating curve of one plastic whose class the table covers, on held-out sources (or the development ones)."""
    d, _, _, _, res = thermal.table()
    table, cls = thermal_table(), classes()
    rows = []
    for r, q in zip(d.itertuples(), res):
        if q["segment"] != "heating" or r.dev == (part == "test"):
            continue
        m = np.flatnonzero(q["M"][:len(thermal.T)])
        s = score_transitions(q["transitions"], "heating", thermal.T[m[0]], thermal.T[m[-1]], table)
        a, best = decide(s)
        v = {t.name: t.value for t in q["transitions"]}
        covered = [p for p in ("Tg", "Tm") if any(cls.get(c) == r.y and pp == p for c, pp in table)]
        rows.append(dict(record_id=r.record_id, source=r.source, specimen=r.specimen, y=r.y, answer=a, best=best, best_class=cls.get(best), Tg=v.get("Tg"), Tm=v.get("Tm"), in_table="+".join(covered)))
    return pd.DataFrame(rows), table


def run(channel, part="test"):
    from .data import load
    d, X, M = load(channel)
    k = (d.part == "test").to_numpy() if part == "test" else d.dev.to_numpy()
    d, X, M = d[k].reset_index(drop=True), X[k], M[k]
    t = band_table(channel)
    r = [decide(score_bands(x, m, channel, t)) for x, m in zip(X, M)]
    return d.assign(answer=[a for a, _ in r], best=[b for _, b in r], in_table=d.y.isin(t), unseen=d.y.isin(UNSEEN)), t


def summary(d):
    q = d[d.in_table]
    by = q.assign(h=q.best == q.y).groupby("source").h.agg(["mean", "size"])
    a = q[q.answer != "ABSTAIN"]
    u, own = d[~d.in_table], set(d.y)
    return dict(records=len(q), sources=q.source.nunique(), classes=q.y.nunique(), accuracy=(q.best == q.y).mean(), source_mean=by["mean"].mean(), answered=len(a) / max(len(q), 1), right=(a.answer == a.y).mean(),
                not_in_table=len(u), abstained_on_them=(u.answer == "ABSTAIN").mean(), called_another_class=u.answer.isin(own).mean())


if __name__ == "__main__":
    import sys
    for ch in ("infrared", "raman"):
        d, t = run(ch, sys.argv[1] if len(sys.argv) > 1 else "test")
        print(ch, {c: len(v) for c, v in t.items()}); print(" ", {k: round(float(v), 3) for k, v in summary(d).items()})
        q = d[d.in_table]; print(q.assign(h=q.best == q.y, a=q.answer != "ABSTAIN", r=q.answer == q.y).groupby("y")[["h", "a", "r"]].agg("mean").round(2).assign(n=q.y.value_counts()).to_string())
        if len(sys.argv) < 2: d.drop(columns=["group", "random_part"], errors="ignore").to_csv(ROOT / f"results/readout_{ch}.csv", index=False)
    if len(sys.argv) < 2:
        run_thermal()[0].to_csv(ROOT / "results/readout_thermal.csv", index=False)
