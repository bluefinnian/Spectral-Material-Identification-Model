"""Density and CHNS elemental analysis: one or a few numbers that re-weigh a shortlist. python -m ident.values

A number never names a plastic here. Density is compared with the values of other laboratories, CHNS with the composition calculated from the repeat unit.
The spread of each comes from how far other laboratories lie from the same reference, so the laboratory under test never sets its own tolerance.
"""
import numpy as np, pandas as pd
from scipy.stats import t as student

from agents.harvest import ROOT

DATA = ROOT / "corpus/techniques"
FLOOR = .02         # g/cm3, least spread assumed for a plastic: grade and crystallinity
RANGE = dict(C=70., H=17., N=27.)       # wt %, span of the calculated compositions
LEAST = dict(C=.5, H=.5, N=.5)          # wt %, about what two runs of an analyser differ by
MIXED = r"glass fibre|plasticise|plasticiser|flame retarded|blend|copolymer|EVA|rubber|TPE"
CLASS = {"HDPE": "PE", "LDPE": "PE", "PE (grade not stated)": "PE", "PA6": "PA", "PA66": "PA", "PA11": "PA", "PA12": "PA", "PA (type not stated)": "PA", "silicone (PDMS)": "silicone"}


def densities():
    """Measured densities of plastics with a class. Handbook values of PE and PP are for the amorphous plastic, which no solid sample is, so they are left out."""
    d = pd.read_parquet(DATA / "density.parquet")
    d = d[d.measured & (d.source_id != "glass_density") & (d.material != "polymer known by formula only")]
    d = d[~((d.source_id == "polymer_density") & d.material.isin(["PE", "PP"]))]
    d["cls"] = d.material_label.where(d.source_id != "polymer_density", d.material).replace(CLASS)
    d["mixed"] = (d.material + " " + d["sample"]).str.contains(MIXED, case=False)
    d["value"], d["range"] = d.density.fillna((d.low + d.high) / 2), d.density.isna()
    return d[~d.cls.str.startswith("other")].reset_index(drop=True)


def density_likelihood(v, table, classes, floor=FLOOR):
    """One factor per class, NaN for a class without a reference value: weigh() leaves that one's probability as it was."""
    g = table[~table.mixed & ~table.range].groupby(["cls", "laboratory"]).value.mean().reset_index()
    m = g.groupby("cls").value.mean()
    dev, df = g.value - g.cls.map(m), max(len(g) - len(m), 1)
    sd = max(float(np.sqrt((dev ** 2).sum() / df * 1.5)), floor)
    out = []
    for c in classes:
        if c in m.index:
            out.append(student.pdf((v - m[c]) / sd, df) / sd)
        else:
            r = table[(table.cls == c) & table.range]
            out.append(np.mean([1 / (b - a + 4 * sd) if a - 2 * sd <= v <= b + 2 * sd else .02 for a, b in zip(r.low, r.high)]) if len(r) else np.nan)
    return np.array(out)


def compositions():
    d = pd.read_parquet(DATA / "chns.parquet")
    d["cls"] = d.material.replace(CLASS)
    return d[~d.measured].reset_index(drop=True), d[d.measured].reset_index(drop=True)


def chns_spread(ref, measured):
    """Root mean square distance of measured values from the calculated ones, per element."""
    out = {}
    for e in "CHN":
        r = [min(abs(x - ref[e][ref.cls == c])) for x, c in zip(measured[e], measured.cls) if np.isfinite(x) and (ref.cls == c).any()]
        out[e] = max(float(np.sqrt(np.mean(np.square(r)))) if r else 0, LEAST[e])
    return out


def chns_likelihood(found, ref, sd, classes, df=5):
    """found: {"C": wt %, ...}. A class with several repeat units (nylons) counts by its best one."""
    use = [e for e in "CHN" if np.isfinite(found.get(e, np.nan))]
    f = np.ones(len(ref))
    for e in use:
        f = f * student.pdf((found[e] - ref[e].to_numpy()) / sd[e], df) / sd[e]
    best = pd.Series(f).groupby(ref.cls.to_numpy()).max()
    return np.array([best.get(c, np.nan) for c in classes])


def weigh(P, L):
    """Probabilities (rows) after a number whose chance under each class is L. A class with no reference value (NaN) keeps its probability: nothing was learned about it,
    so it is neither helped nor pushed down. The classes that have a value share out what they had between them."""
    P = np.atleast_2d(np.asarray(P, float))
    P = P / P.sum(1, keepdims=True)
    L, k = np.asarray(L, float), np.isfinite(L)
    had, got = P[:, k].sum(1, keepdims=True), (P[:, k] * L[k]).sum(1, keepdims=True)
    out = P.copy()
    out[:, k] = np.where(got > 0, P[:, k] * L[k] * had / np.where(got > 0, got, 1), P[:, k])
    return out


def place(P, y):
    """1 for the right one on top. Ties count against it."""
    P = np.atleast_2d(P)
    return (P >= P[:, [y]] * (1 - 1e-9)).sum(1)


def cases():
    """Every measured density or analysis as (kind, class, laboratory, sample, likelihood function), judged with other laboratories' values only."""
    d, (ref, m), out = densities(), compositions(), []
    for r in d[~d.range].itertuples():
        rest = d[d.laboratory != r.laboratory]
        out.append(("density", r.cls, r.laboratory, r.sample, r.mixed, lambda c, v=r.value, t=rest: density_likelihood(v, t, c)))
    for r in m.itertuples():
        sd = chns_spread(ref, m[m.laboratory != r.laboratory])
        out.append(("CHNS", r.cls, r.laboratory, r.sample, False, lambda c, f=dict(C=r.C, H=r.H, N=r.N), s=sd: chns_likelihood(f, ref, s, c)))
    return out


def second(seed=0):
    """Infrared, Raman or reflectance of a held-out source, then a number for the same plastic from yet another laboratory."""
    rows, C = [], cases()
    for ch in ("infrared", "raman", "reflectance"):
        p = pd.read_csv(ROOT / f"results/pred_{ch}_seed{seed}.csv")
        cl = [c[2:] for c in p if c.startswith("P:")]
        for kind, c, lab, sample, mixed, f in C:
            q = p[p.known & (p.y == c) & (p.source != "ftir_filter")]
            if len(q) and c in cl:
                P, y = q[["P:" + v for v in cl]].to_numpy(), cl.index(c)
                a, b = place(P, y), place(weigh(P, f(cl)), y)
                rows.append(dict(channel=ch, second=kind, plastic=c, laboratory=lab, sample=sample, mixed=mixed, spectra=len(q), alone_first=(a == 1).mean(), both_first=(b == 1).mean(), alone_three=(a <= 3).mean(), both_three=(b <= 3).mean()))
    return pd.DataFrame(rows)


def two_numbers():
    """Density and CHNS alone and together, among every plastic that has a density or a composition."""
    d, (ref, _), C, rows = densities(), compositions(), cases(), []
    classes = sorted({*d.cls, *ref.cls})
    for k, c, lab, s, mixed, f in C:
        if c in classes:
            rows.append(dict(used=k, plastic=c, rank=int(place(weigh(np.ones(len(classes)), f(classes)), classes.index(c))[0]), compared=len(classes), mixed=mixed))
    for k, c, lab, s, mixed, f in C:
        for k2, c2, lab2, s2, mixed2, f2 in C:
            if (k, k2) == ("density", "CHNS") and c == c2:
                rows.append(dict(used="density and CHNS", plastic=c, rank=int(place(weigh(weigh(np.ones(len(classes)), f(classes)), f2(classes)), classes.index(c))[0]), compared=len(classes), mixed=mixed))
    return pd.DataFrame(rows)


def main():
    pd.set_option("display.width", 200)
    a, b = two_numbers(), second()
    a.to_csv(ROOT / "results/values_alone.csv", index=False); b.round(4).to_csv(ROOT / "results/values_second.csv", index=False)
    print(a.groupby(["used", "mixed", "plastic"])["rank"].agg(["size", lambda r: (r == 1).mean(), lambda r: (r <= 5).mean(), "median", "max"]).round(2).to_string())
    print(b.groupby(["channel", "second", "mixed", "plastic"])[["spectra", "alone_first", "both_first", "alone_three", "both_three"]].mean().round(3).to_string())


if __name__ == "__main__":
    main()
