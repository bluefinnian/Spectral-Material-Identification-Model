"""Scores for ident/outside.py: every plastic is hidden under all its names, together with the laboratory of the spectrum. python -m ident.outside_test [weights | final]

Development: sources outside the held-out part, settings were chosen on them. `final`: spectra of the held-out part, looked at once after everything was set.
"""
import sys

import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import data, names, outside
from .preprocess import process

FOLDS = 10
PLAIN = {"infrared": .5, "raman": .2}        # weight of the spectrum itself beside its slope, where a spectrum is predicted


def spectra(channel, final=False):
    d, X, M = data.load(channel)
    t = names.table(channel).set_index("record_id").name
    raw = d.y.where(~d.y.isin(outside.UNKNOWN), d.record_id.map(t)).fillna("").astype(str)
    m = {u: outside.chemical_name(u) for u in raw.unique()}
    d["name"] = raw.map(m)
    k = d.name.notna().to_numpy() & (d.groupby(["name", "source"]).cumcount() < outside.PER).to_numpy()
    return d[k].reset_index(drop=True), (X * M)[k]


def molecules():
    """Infrared spectra of small molecules with their groups and structural pieces. They teach how chemistry looks in a spectrum and are never an answer."""
    import pyarrow.parquet as pq
    from rdkit import Chem
    x, q = [], []
    for r in pq.read_table(ROOT / "corpus/molecules/infrared.parquet").to_pandas().itertuples():
        m = Chem.MolFromSmiles(r.smiles or "")
        try:
            v, k = process(np.asarray(r.wavenumber, float), np.asarray(r.absorbance, float), "infrared", "absorbance")
        except ValueError:
            continue
        if m is not None:
            x.append(v * k); q.append(m)
    return np.array(x), outside.groups(q), outside.pieces(q)


def read(channel, final=False, extra=None, hide=True):
    """What the ranking weighs, for every spectrum, by a reader that saw neither its material nor its laboratory. hide=False: only the laboratory is hidden. Returns (records, clues, features)."""
    from joblib import Parallel, delayed
    d, X = spectra(channel); T = list(outside.table()[0].name)
    fm = d.name.map({m: i % FOLDS for i, m in enumerate(np.random.default_rng(0).permutation(T))}).to_numpy()
    g = d.group.astype(str).to_numpy(); big = {a: i % 4 for i, a in enumerate(np.random.default_rng(1).permutation(np.unique(g)))}; fg = np.array([big[a] for a in g])
    dev = d.dev.to_numpy(); ask = ~dev if final else dev; n, src = d.name.to_numpy(), d.source.to_numpy()

    def one(a, b):
        q = np.flatnonzero(ask & (fg == b) & ((fm == a) | (not hide))); tr = np.flatnonzero(dev & (fg != b) & ((fm != a) | (not hide)))
        if not len(q):
            return q, None, None
        r = outside.Reader().fit(X[tr], n[tr], extra, src[tr], PLAIN[channel]); p = r.clues(X[q])
        return q, p, outside.features(p, r.relatives(X[q]), r.predicted(X[q]))
    P, F = np.full((len(d), len(outside.GROUPS)), np.nan), np.full((len(d), len(T), 8), np.nan)
    for q, p, f in Parallel(4)(delayed(one)(a, b) for a in range(FOLDS if hide else 1) for b in range(4)):
        if p is not None:
            P[q], F[q] = p, f
    k = np.isfinite(P[:, 0])
    return d[k].reset_index(drop=True), P[k], F[k]


def fit(F, i, w, known=0., ridge=.02):
    """Weights that make the right plastic the likeliest (conditional logit). known: log likelihood from other evidence."""
    from scipy.optimize import minimize
    s = F.std((0, 1)) + 1e-9; Z = F / s; r = np.arange(len(i)); w = w / w.sum()

    def f(v):
        L = Z @ v + known; E = np.exp(L - L.max(1, keepdims=True)); E /= E.sum(1, keepdims=True)
        return ridge * v @ v - (w * np.log(E[r, i] + 1e-12)).sum(), 2 * ridge * v - (w[:, None] * (Z[r, i] - (E[..., None] * Z).sum(1))).sum(0)
    return minimize(f, np.zeros(F.shape[2]), jac=True, method="L-BFGS-B").x / s


SHARE = .8          # of the cases the weights are fitted on, how many are plastics with nothing on file


def weights():
    """Fits outside.WAY on development laboratories, and scores it on plastics left out of the fit, hidden and on file. Writes results/outside_weights.csv."""
    T = outside.table()[0]; N = {n: i for i, n in enumerate(T.name)}; rows = []
    for c in ("infrared", "raman"):
        m = molecules() if c == "infrared" else None; d, _, A = read(c, False, m); e, _, B = read(c, False, m, hide=False)
        i, j = d.name.map(N).to_numpy(), e.name.map(N).to_numpy(); k = B[np.arange(len(j)), j, 3] > 0
        n = np.r_[d.name, e.name[k]]; F = np.r_[A, B[k]]; i = np.r_[i, j[k]]; h = np.arange(len(n)) < len(d)
        w = np.zeros(len(n))
        for s, z in ((h, SHARE), (~h, 1 - SHARE)):
            w[s] = z / pd.Series(n[s]).map(pd.Series(n[s]).value_counts()).to_numpy() / len(set(n[s]))
        E = np.array([outside.by_elements(set(T.elements[a])) for a in i]); fold = pd.Series(n).map({a: z % 8 for z, a in enumerate(np.random.default_rng(3).permutation(sorted(set(n))))}).to_numpy()
        for what, x in (("", 0 * E), (" + elements", E)):
            L = np.zeros(F.shape[:2]); v = fit(F, i, w, x)
            for z in range(8):
                t = fold != z; L[~t] = F[~t] @ fit(F[t], i[t], w[t], x[t]) + x[~t]
            for s, t in ((h, "hidden"), (~h, "on file from another laboratory")):
                rows.append(dict(line(c + what, L[s], n[s])[0], sample=t, weights=" ".join(f"{a:.2f}" for a in v)))
    t = pd.DataFrame(rows); t.to_csv(ROOT / "results/outside_weights.csv", index=False); print(t.to_string())


SAME = {"PA6": "PA", "PA66": "PA", "HDPE": "PE", "LDPE": "PE", "PLLA": "PLA", "PEO": "PEG or polyethylene oxide", "PHBV": "PHB", "PVA": "PVA (polyvinyl alcohol)", "TPU": "PU", "PETG": None, "PEF": "polyethylene furanoate (PEF)"}


def measured_values():
    """{property: {material: value}} that stand in for the sample's own measurement: medians of the papers in known_values, another collection than the reference."""
    import pyarrow.parquet as pq
    k = pq.read_table(ROOT / "corpus/tables/known_values.parquet").to_pandas()
    k["n"] = [SAME.get(m, outside.chemical_name(m)) for m in k.material]
    return {p: k[(k.property == p) & k.n.notna()].groupby("n").value.median().to_dict() for p in ("Tg", "Tm")}


def place(L, i):
    own = L[np.arange(len(L)), i][:, None]
    return (L > own + 1e-9).sum(1) + ((np.abs(L - own) <= 1e-9).sum(1) - 1) / 2


def line(what, L, n):
    """Every material counts once, however many spectra it has."""
    T = outside.table()[0]; f = T.family.to_numpy(); N = list(T.name)
    i = np.array([N.index(a) for a in n]); r = place(L, i); u, F = outside.families(L); q = F.max(1); ok = u[F.argmax(1)] == f[i]; s = q >= outside.STATE
    w = pd.DataFrame(dict(n=np.asarray(n), first=r < 1, in_3=r < 3, in_5=r < 5, family=ok)).groupby("n").mean().mean()
    k = pd.DataFrame(dict(n=np.asarray(n), s=s, h=s & ok)).groupby("n").mean().mean()
    return dict(clues=what, spectra=len(n), materials=len(set(n)), names=len(T), **w.round(3).to_dict(), family_stated=round(k.s, 3), stated_right=round(k.h / max(k.s, 1e-9), 3)), q, ok


def analyses():
    """Measured elemental analyses and densities of the materials: {material: [{element: weight per cent}]}, {material: [g/cm3]}."""
    import pyarrow.parquet as pq
    c = pq.read_table(ROOT / "corpus/techniques/chns.parquet").to_pandas(); c = c[c.laboratory != "calculated"]; c["n"] = c.material_label.map(lambda m: outside.chemical_name(m or "")); A = {}
    for r in c[c.n.notna()].to_dict("records"):
        A.setdefault(r["n"], []).append({e: r[e] for e in outside.AMOUNT if pd.notna(r.get(e))})
    d = pq.read_table(ROOT / "corpus/techniques/density.parquet").to_pandas(); d["n"] = d.material_label.map(lambda m: outside.chemical_name(m or ""))
    return A, d[d.n.notna() & d.density.notna()].groupby("n").density.apply(list).to_dict()


def main(final=False):
    T, G, _ = outside.table(); N = list(T.name); rng = np.random.default_rng(0); V = measured_values(); C, D = analyses(); rows, groups = [], []
    got = {c: read(c, final, molecules() if c == "infrared" else None) for c in ("infrared", "raman")}
    E = {c: (d, outside.evidence(F, c)) for c, (d, P, F) in got.items()}
    zero = np.zeros(len(T)); el = {n: outside.by_elements(set(e)) for n, e in zip(T.name, T.elements)}
    heat = {n: sum((outside.by_value(p, V[p][n]) for p in V if n in V[p]), zero) for n in N}
    chns = {n: np.array([outside.by_amounts(a) for a in C[n]]) for n in C}; dens = {n: np.array([outside.by_density(a) for a in D[n]]) for n in D}
    known, heavy = {n for p in V.values() for n in p}, lambda b, n: np.array([b[a][rng.integers(len(b[a]))] for a in n])
    for c, (d, L) in E.items():
        n = d.name.to_numpy(); e = np.array([el[a] for a in n])
        rows += [line(c, L, n)[0], line(f"{c} + elements", L + e, n)[0]]
        k = np.array([a in known for a in n]); h = np.array([heat[a] for a in n])
        rows += [line(f"{c}, materials with Tg or Tm", L[k], n[k])[0], line(f"{c} + Tg and Tm", (L + h)[k], n[k])[0], line(f"{c} + elements + Tg and Tm", (L + e + h)[k], n[k])[0]]
        for what, b in (("measured CHNS", chns), ("measured density", dens)):
            k = np.array([a in b for a in n]); x = heavy(b, n[k])
            rows += [line(f"{c}, materials with {what}", L[k], n[k])[0], line(f"{c} + {what}", L[k] + x, n[k])[0], line(f"{c} + elements, materials with {what}", (L + e)[k], n[k])[0], line(f"{c} + elements + {what}", (L + e)[k] + x, n[k])[0]]
        P = got[c][1]
        for j, g in enumerate(outside.GROUPS):
            y = G[[N.index(a) for a in n], j]; s = pd.DataFrame(dict(n=n, y=y, yes=P[:, j] > .8, no=P[:, j] < .2)).groupby("n").mean()
            if 2 < s.y.sum() < len(s) - 2:
                groups.append(dict(channel=c, group=g, materials=len(s), have_it=int(s.y.sum()), said_present=round(s.yes.mean(), 3), right_when_present=round((s.yes * s.y).sum() / max(s.yes.sum(), 1e-9), 3),
                                   said_absent=round(s.no.mean(), 3), right_when_absent=round((s.no * (1 - s.y)).sum() / max(s.no.sum(), 1e-9), 3)))
    both = sorted(set(E["infrared"][0].name) & set(E["raman"][0].name)); pick, A, B = [], [], []
    for m in both:          # put together from separate samples of one material, 20 draws each
        i, j = (np.flatnonzero(E[c][0].name == m) for c in ("infrared", "raman"))
        for _ in range(20):
            pick.append(m); A.append(E["infrared"][1][rng.choice(i)]); B.append(E["raman"][1][rng.choice(j)])
    A, B, e, h = np.array(A), np.array(B), np.array([el[m] for m in pick]), np.array([heat[m] for m in pick])
    for what, L in (("infrared", A), ("Raman", B), ("infrared + Raman", A + B), ("infrared + elements", A + e), ("infrared + Raman + elements", A + B + e), ("infrared + Raman + elements + Tg and Tm", A + B + e + h), ("elements alone", e)):
        rows.append(line("same materials: " + what, L, np.array(pick))[0])
    t, g = pd.DataFrame(rows), pd.DataFrame(groups); part = "final" if final else "dev"
    t.to_csv(ROOT / f"results/outside_plastics_{part}.csv", index=False); g.to_csv(ROOT / f"results/outside_groups_{part}.csv", index=False)
    print(t.to_string()); print(g.to_string())
    return got


if __name__ == "__main__":
    weights() if "weights" in sys.argv else main("final" in sys.argv)
