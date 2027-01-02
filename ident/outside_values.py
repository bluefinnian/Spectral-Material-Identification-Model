"""Values for the plastics of data/plastics_chemistry.csv that need no sample: weight per cent of each element, a density calculated from the repeat unit, and glass transitions, published where there is one
(OpenPoly, CC BY 4.0) and predicted from the repeat unit for all. Writes data/plastics_values.csv. python -m ident.outside_values

Density: van der Waals volumes by atom and bond (Zhao, Abraham and Zissimos 2003, J. Org. Chem. 68, 7368) times one packing factor, .708, fitted on 24 common plastics (spread 6 per cent).
"""
import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import outside

VOLUME = dict(C=20.58, H=7.24, N=15.60, O=14.71, F=13.31, Cl=22.45, Br=26.52, S=24.43, P=24.43, Si=38.79)
PACKING = .708


def unit(s):
    """({element: weight per cent}, density in g/cm3) of a repeat unit with * at both ends."""
    from rdkit import Chem
    m = Chem.AddHs(Chem.MolFromSmiles(s)); a = [x for x in m.GetAtoms() if x.GetAtomicNum()]; M = sum(x.GetMass() for x in a); w = {}
    for x in a:
        w[x.GetSymbol()] = w.get(x.GetSymbol(), 0) + 100 * x.GetMass() / M
    rings = m.GetRingInfo().AtomRings(); ar = sum(all(m.GetAtomWithIdx(i).GetIsAromatic() for i in r) for r in rings)
    v = sum(VOLUME[x.GetSymbol()] for x in a) - 5.92 * (len(a) + len(rings)) - 14.7 * ar - 3.8 * (len(rings) - ar)        # a chain has as many bonds as atoms, and one more for each ring
    return w, PACKING * M / v / .6022


def chain(s):
    """Three units in a row, so that the cut point hardly matters."""
    from rdkit import Chem
    m = Chem.MolFromSmiles(s); a = [x.GetIdx() for x in m.GetAtoms() if x.GetAtomicNum() == 0]
    if len(a) != 2:
        return None
    n = [m.GetAtomWithIdx(i).GetNeighbors()[0].GetIdx() for i in a]; N = m.GetNumAtoms(); d = Chem.RWMol(Chem.CombineMols(Chem.CombineMols(m, m), m))
    for i in range(2):
        d.AddBond(n[1] + i * N, n[0] + (i + 1) * N, Chem.BondType.SINGLE)
    for i in sorted([a[1], a[0] + N, a[1] + N, a[0] + 2 * N], reverse=True):
        d.RemoveAtom(i)
    try:
        Chem.SanitizeMol(d)
    except Exception:
        return None
    return d.GetMol()


def prints(ms):
    from rdkit.Chem import rdFingerprintGenerator as F
    z = []
    for g in (F.GetMorganGenerator(radius=2, fpSize=2048), F.GetMorganGenerator(radius=1, fpSize=1024)):
        x = np.array([g.GetCountFingerprintAsNumPy(m) for m in ms], "f4") ** .5; z.append(x / np.linalg.norm(x, axis=1, keepdims=True))
    return np.hstack(z) * .5 ** .5


def main():
    import pyarrow.parquet as pq
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    p = pq.read_table(ROOT / "corpus/tables/properties.parquet", columns=["name", "smiles", "property", "value", "value_basis", "source_id"]).to_pandas()
    p = p[(p.source_id == "openpoly") & p.property.isin(["Tg_K", "Tm_K"]) & (p.value_basis == "measured")].copy()
    p["n"] = [outside.chemical_name(n) for n in p.name.fillna("")]
    ref = {k: (p[(p.property == k + "_K") & p.n.notna()].groupby("n").value.median() - 273.15).to_dict() for k in ("Tg", "Tm")}
    p = p[(p.property == "Tg_K") & p.smiles.str.len().lt(120) & ~p.smiles.str.contains(r"\[R|Si.*Si.*Si|%", regex=True)]      # cages and dendrimers left out
    can = lambda s: Chem.MolToSmiles(m) if (m := Chem.MolFromSmiles(s.replace("[*]", "*"))) else None
    g = p.groupby(p.smiles.map(can)).value.median() - 273.15; U = {s: chain(s) for s in g.index if s.count("*") == 2}; U = {s: m for s, m in U.items() if m is not None}
    T = outside.table()[0]; M = [chain(can(s)) for s in T.unit]; A, B, y = prints(U.values()), prints(M), g[list(U)].to_numpy("f4")
    near = lambda a, b: np.exp(3 * (a @ b.T - 1)); K = near(A, A) + .1 * np.eye(len(y), dtype="f4"); mid = y.mean()
    t = np.random.default_rng(0).random(len(y)) > .2; e = mid + near(A[~t], A[t]) @ np.linalg.solve(K[np.ix_(t, t)], y[t] - mid) - y[~t]
    print(f"{len(y)} polymers; on the fifth left out: mean error {abs(e).mean():.0f} K, spread {e.std():.0f} K")
    hit = pd.Series(y, [Chem.MolToSmiles(m) for m in U.values()]).groupby(level=0).median(); said = mid + near(B, A) @ np.linalg.solve(K, y - mid); rows = []
    for r, m, s in zip(T.itertuples(), M, said):
        w, d = unit(r.unit); k = Chem.MolToSmiles(m); tg = ref["Tg"].get(r.name, hit.get(k) if not r.varies else None)
        rows.append(dict(name=r.name, **{c: round(w.get(c, 0), 2) for c in outside.AMOUNT}, density_calculated=round(d, 3), Tg=round(float(s if tg is None else tg), 1), Tg_basis="predicted" if tg is None else "measured", Tg_predicted=round(float(s), 1), Tm=round(ref["Tm"][r.name], 1) if r.name in ref["Tm"] else None))
    pd.DataFrame(rows).to_csv(outside.VALUES, index=False)


if __name__ == "__main__":
    main()
