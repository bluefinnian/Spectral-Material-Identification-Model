"""Scores for ident/outside.py: every plastic is hidden under all its names, together with the laboratory of the spectrum. python -m ident.outside_test [final]

Development: sources outside the held-out part, settings were chosen on them. `final`: spectra of the held-out part, looked at once after everything was set.
"""
import sys

import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import data, names, outside
from .preprocess import process

FOLDS = 10


def spectra(channel, final=False):
    d, X, M = data.load(channel)
    t = names.table(channel).set_index("record_id").name
    raw = d.y.where(~d.y.isin(outside.UNKNOWN), d.record_id.map(t)).fillna("").astype(str)
    m = {u: outside.chemical_name(u) for u in raw.unique()}
    d["name"] = raw.map(m)
    k = d.name.notna().to_numpy() & (d.groupby(["name", "source"]).cumcount() < outside.PER).to_numpy()
    return d[k].reset_index(drop=True), (X * M)[k]


def molecules():
    """Infrared spectra of small molecules and their groups. They teach groups only and are never an answer."""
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
    return np.array(x), outside.groups(q)


def read(channel, final=False, extra=None):
    """Clues and resemblance for every spectrum, by a reader that saw neither its material nor its laboratory. Returns (records, clues, resemblance)."""
    from joblib import Parallel, delayed
    d, X = spectra(channel)
    T = list(outside.table()[0].name)
    mats = np.random.default_rng(0).permutation(T)
    fm = d.name.map({m: i % FOLDS for i, m in enumerate(mats)}).to_numpy()
    g = d.group.astype(str).to_numpy()
    big = {a: i % 4 for i, a in enumerate(np.random.default_rng(1).permutation(np.unique(g)))}
    fg = np.array([big[a] for a in g])
    ask = ~d.dev.to_numpy() if final else d.dev.to_numpy()

    def one(a, b):
        q = np.flatnonzero(ask & (fm == a) & (fg == b))
        tr = np.flatnonzero((d.dev.to_numpy()) & (fm != a) & (fg != b))
        if not len(q):
            return q, None, None
        r = outside.Reader().fit(X[tr], d.name.to_numpy()[tr], extra)
        rel = r.relatives(X[q])
        return q, r.clues(X[q]), rel
    P, R = np.full((len(d), len(outside.GROUPS)), np.nan), np.full((len(d), len(T)), np.nan)
    for q, p, r in Parallel(4)(delayed(one)(a, b) for a in range(FOLDS) for b in range(4)):
        if p is not None:
            P[q], R[q] = p, r
    k = np.isfinite(P[:, 0])
    return d[k].reset_index(drop=True), P[k], R[k]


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


def main(final=False, got=None):
    T, G, _ = outside.table(); N = list(T.name); rng = np.random.default_rng(0); V = measured_values(); rows, groups = [], []
    got = got or {c: read(c, final, molecules() if c == "infrared" else None) for c in ("infrared", "raman")}
    E = {c: (d, outside.evidence(P, R)) for c, (d, P, R) in got.items()}
    el = {n: outside.by_elements(set(e)) for n, e in zip(T.name, T.elements)}
    heat = lambda n: sum(outside.by_value(p, V[p][n]) for p in V if n in V[p])
    for c, (d, L) in E.items():
        n = d.name.to_numpy()
        rows += [line(c, L, n)[0], line(f"{c} + elements", L + np.array([el[a] for a in n]), n)[0]]
        k = np.array([any(a in V[p] for p in V) for a in n])
        rows += [line(f"{c}, materials with Tg or Tm", L[k], n[k])[0], line(f"{c} + Tg and Tm", L[k] + np.array([heat(a) for a in n[k]]), n[k])[0],
                 line(f"{c} + elements + Tg and Tm", L[k] + np.array([el[a] + heat(a) for a in n[k]]), n[k])[0]]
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
    A, B, e = np.array(A), np.array(B), np.array([el[m] for m in pick])
    k = np.array([any(a in V[p] for p in V) for a in pick]); h = np.array([heat(a) if x else np.zeros(len(T)) for a, x in zip(pick, k)])
    for what, L in (("infrared", A), ("Raman", B), ("infrared + Raman", A + B), ("infrared + elements", A + e), ("infrared + Raman + elements", A + B + e), ("infrared + Raman + elements + Tg and Tm", A + B + e + h)):
        rows.append(line("same materials: " + what, L, np.array(pick))[0])
    rows.append(line("same materials: elements alone", e, np.array(pick))[0])
    t, g = pd.DataFrame(rows), pd.DataFrame(groups); part = "final" if final else "dev"
    t.to_csv(ROOT / f"results/outside_plastics_{part}.csv", index=False); g.to_csv(ROOT / f"results/outside_groups_{part}.csv", index=False)
    print(t.to_string()); print(g.to_string())
    return got, E


if __name__ == "__main__":
    main("final" in sys.argv)
