"""Which plastic gave this pyrolysis GC-MS run? Compared with whole runs of other laboratories. python -m ident.pyrolysis_runs

Three likenesses, none trained: the spectrum summed over the run; its separate products, each looked for among the products of the other run and the other way round;
and the mean of the two. The laboratory under test is held out of the library. A density of the same plastic can then re-weigh the list.
"""
import numpy as np, pandas as pd

from agents.harvest import ROOT
from agents.technique_report import key, sim_pyrolysis

from .values import CLASS, cases, place

DATA = ROOT / "corpus/techniques"
MASSES = np.arange(45, 241)     # as in agents.technique_report
SILOXANE = [73, 147, 207, 221]
WAYS = ("sum of the run", "separate products", "both")


def runs(dirty=False):
    """(table of runs, likeness by the summed spectrum, likeness by products). Products that three or more other plastics gave as well are left out;
    dirty: only from the reference runs, as if nobody had looked at the blanks of the run in question."""
    d = pd.read_parquet(DATA / "pyrolysis.parquet")
    d["key"] = key(d)
    d = d[((d.key != "") | (d.material == "mixture")) & (d.source_id != "tattoo_pigment_ms")]      # pigments; their products are not tied to a run
    d["run"] = d.source_id + "|" + d.conditions.str.extract(r"run ([^;]+)")[0].fillna("") + "|" + d["sample"]
    a = d[d.technique == "Py-GC-MS, average of the run"].drop_duplicates("run").reset_index(drop=True)
    p = d[(d.technique == "Py-GC-MS, one pyrolysis product") & d.run.isin(a.run)].reset_index(drop=True)
    own = ~p.notes.fillna("").str.contains("also in the runs of").to_numpy()
    A, S = sim_pyrolysis(a), np.nan_to_num(sim_pyrolysis(p))
    at = {r: g.index.to_numpy() for r, g in p[own].groupby("run")}
    asked = {r: g.index.to_numpy() for r, g in p.groupby("run")} if dirty else at
    P = np.full((len(a), len(a)), np.nan)
    for i, r in enumerate(a.run):
        for j, q in enumerate(a.run):
            if r in asked and q in at:
                s = S[np.ix_(asked[r], at[q])]
                P[i, j] = (s.max(1).mean() + s.max(0).mean()) / 2
    return a, A, P


def by_material(s, a, rest):
    """Best run of each material among the runs `rest`."""
    ok = rest & np.isfinite(s) & (a.key != "").to_numpy()
    return pd.Series(s[ok]).groupby(a.key.to_numpy()[ok]).max()


def ranks(dirty=False):
    a, A, P = runs(dirty)
    lab, rows = a.laboratory.to_numpy(), []
    for i in np.flatnonzero((a.key != "").to_numpy()):
        rest = lab != lab[i]
        for way, S in zip(WAYS, (A, P, (A + P) / 2)):
            m = by_material(S[i], a, rest)
            if a.key[i] in m.index and len(m) > 1:
                rows.append(dict(way=way, run=a.run[i], laboratory=lab[i], plastic=a.key[i], rank=int((m >= m[a.key[i]]).sum()), compared=len(m), best=m.idxmax()))
    return pd.DataFrame(rows), (a, A, P)


def temperature(a, S, skip):
    """How sharply a likeness separates materials, fitted on the runs of the laboratories other than `skip`, each against the rest of them."""
    lab, grid, tot = a.laboratory.to_numpy(), np.geomspace(.005, .5, 25), np.zeros(25)
    for i in np.flatnonzero((lab != skip) & (a.key != "").to_numpy()):
        m = by_material(S[i], a, (lab != skip) & (lab != lab[i]))
        if a.key[i] in m.index and len(m) > 1:
            z = m.to_numpy()[None] / grid[:, None]
            z -= z.max(1, keepdims=True)
            tot += z[:, m.index.get_loc(a.key[i])] - np.log(np.exp(z).sum(1))
    return grid[tot.argmax()] if tot.any() else .05


def with_density(parts):
    a, A, P = parts
    S, lab, rows = (A + P) / 2, a.laboratory.to_numpy(), []
    T = {v: temperature(a, S, v) for v in set(lab)}
    for i in np.flatnonzero((a.key != "").to_numpy()):
        m = by_material(S[i], a, lab != lab[i])
        if a.key[i] not in m.index or len(m) < 2:
            continue
        cl, y = [CLASS.get(c, c) for c in m.index], m.index.get_loc(a.key[i])
        p = np.exp((m.to_numpy() - m.max()) / T[lab[i]])
        for kind, c, l, s, mixed, f in cases():
            if c == cl[y] and not mixed:
                rows.append(dict(run=a.run[i], laboratory=lab[i], plastic=a.key[i], second=kind, value_from=l, alone=int(place(p, y)[0]), both=int(place(p * f(cl), y)[0]), compared=len(m)))
    return pd.DataFrame(rows)


def _vectors(peaks):
    """Square-root spectra over the masses every run recorded, one row per (m/z, height) list, each of length one."""
    keep = ~np.isin(MASSES, SILOXANE)
    X = np.zeros((len(peaks), len(MASSES)))
    for i, (x, y) in enumerate(peaks):
        m = np.rint(np.asarray(x, float)).astype(int) - MASSES[0]
        k = (m >= 0) & (m < len(MASSES))
        np.add.at(X[i], m[k], np.asarray(y, float)[k])
    X = np.sqrt(X[:, keep])
    return X / np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)


def library():
    """What the tool compares a run with: each run's summed spectrum and products, and how sharply each likeness separates materials."""
    (a, A, P), d = runs(), pd.read_parquet(DATA / "pyrolysis.parquet")
    d["run"] = d.source_id + "|" + d.conditions.str.extract(r"run ([^;]+)")[0].fillna("") + "|" + d["sample"]
    d = d[(d.technique == "Py-GC-MS, one pyrolysis product") & ~d.notes.fillna("").str.contains("also in the runs of")]
    p = {r: _vectors(list(zip(g.x, g.y))) for r, g in d.groupby("run") if r in set(a.run)}
    t = {w: temperature(a, S, None) for w, S in zip(WAYS, (A, P, (A + P) / 2))}
    return dict(runs=a[["run", "key", "material", "laboratory", "authors", "url", "licence_id"]], sums=_vectors(list(zip(a.x, a.y))), products=[p.get(r) for r in a.run], temperature=t)


def find(b, total=None, products=None):
    """Ranked plastics for one run. total: (m/z, height) summed over the run. products: list of such lists, one per peak of the chromatogram."""
    s = {}
    if total is not None:
        s[WAYS[0]] = b["sums"] @ _vectors([total])[0]
    if products:
        q = _vectors(products)
        s[WAYS[1]] = np.array([np.nan if v is None else ((q @ v.T).max(1).mean() + (q @ v.T).max(0).mean()) / 2 for v in b["products"]])
    way = WAYS[2] if len(s) == 2 else next(iter(s))
    v, a = np.mean(list(s.values()), axis=0), b["runs"]
    o = [i for i in np.argsort(-np.nan_to_num(v, nan=-1)) if np.isfinite(v[i]) and a.key[i]]
    name, best = [CLASS.get(k, k) if k != k.lower() else m for k, m in zip(a.key, a.material)], {}
    for i in o:
        best.setdefault(name[i], i)         # best run of each plastic
    first = list(best.values())
    w = np.exp((v[first] - v[first[0]]) / b["temperature"][way])
    return [dict(name=name[i], likeness=round(float(v[i]), 3), share=round(float(x), 3), source=a.url[i], authors=a.authors[i], publication="", licence=a.licence_id[i], formula="") for i, x in zip(first, w / w.sum())][:10]


def main():
    pd.set_option("display.width", 200)
    t, parts = ranks()
    t.to_csv(ROOT / "results/pyrolysis_runs.csv", index=False)
    f = lambda r: pd.Series(dict(runs=len(r), first=(r == 1).mean(), five=(r <= 5).mean(), ten=(r <= 10).mean()))
    print(t.groupby("way")["rank"].apply(f).unstack().round(3)); print(t.groupby(["way", "laboratory", "plastic"])["rank"].apply(list).to_string()); print(t.groupby("way").compared.describe())
    u, _ = ranks(True)
    u.to_csv(ROOT / "results/pyrolysis_runs_uncleaned.csv", index=False)
    print("impurities left in the run in question\n", u.groupby("way")["rank"].apply(f).unstack().round(3))
    b = with_density(parts)
    b.to_csv(ROOT / "results/pyrolysis_second.csv", index=False)
    print(b.groupby(["second", "laboratory", "plastic"]).agg(runs=("run", "nunique"), alone=("alone", lambda r: (r == 1).mean()), both=("both", lambda r: (r == 1).mean()), alone5=("alone", lambda r: (r <= 5).mean()), both5=("both", lambda r: (r <= 5).mean())).round(2).to_string())


if __name__ == "__main__":
    main()
