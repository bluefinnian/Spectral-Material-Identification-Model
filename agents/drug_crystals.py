"""SIMULATED powder diffraction lines of common drugs, from crystal structures that were measured and deposited in the Crystallography Open Database (public domain).

python -m agents.drug_crystals      drug_xrd_SIMULATED.parquet. No instrument measured any of these lines.

data/raw/cod_drugs/candidates.csv lists the entries whose formula is that of a common drug: as such, as a hydrate, hydrochloride, hydrobromide or sodium salt.
cif.parquet holds their files. A formula does not name a molecule (nicotinamide and isonicotinamide share one), so each crystal is checked: bonds are drawn
between heavy atoms that are close enough, and the molecule so found must have the drug's skeleton. Names in the files are kept but never decide.
Mirror images are not told apart. One drug can have several rows: other crystal forms, hydrates and salts, and repeats at other temperatures.
"""
import ast
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .drugs import DEST, common
from .harvest import RAW

# tags of the file are often empty for work in a diamond anvil cell, so its text is read as well
SQUEEZED = re.compile(r"diamond[ -]anvil|high[ -]pressure|pressure-induced|compression stud|compressibility|\bat \d[\d.]* ?[GM]Pa|\d ?GPa|\d ?kbar", re.I)
METALS = {"Na", "K", "Ca", "Mg"}
MAX_HEAVY = 1500


def skeleton(elements, bonds):
    from rdkit import Chem
    m = Chem.RWMol()
    for e in elements:
        a = Chem.Atom(e)
        a.SetNoImplicit(True)
        m.AddAtom(a)
    for i, j in bonds:
        m.AddBond(int(i), int(j), Chem.BondType.SINGLE)
    return Chem.MolToSmiles(m, isomericSmiles=False)


def skeleton_of(smiles):
    """The same for a structure formula: its largest molecule."""
    from rdkit import Chem
    out = []
    for f in Chem.GetMolFrags(Chem.MolFromSmiles(smiles), asMols=True):
        at = {a.GetIdx(): k for k, a in enumerate([a for a in f.GetAtoms() if a.GetAtomicNum() > 1])}
        out.append((len(at), skeleton([f.GetAtomWithIdx(i).GetSymbol() for i in at], [(at[b.GetBeginAtomIdx()], at[b.GetEndAtomIdx()]) for b in f.GetBonds() if b.GetBeginAtomIdx() in at and b.GetEndAtomIdx() in at])))
    return max(out)[1]


def molecules(text):
    """(skeletons in the unit cell with their number, whether atoms are disordered)"""
    import gemmi
    s = gemmi.make_small_structure_from_block(gemmi.cif.read_string(text).sole_block())
    s.setup_cell_images()
    el, xyz, mixed = [], [], False
    for a in s.get_all_unit_cell_sites():
        if a.element.is_hydrogen or a.element.name == "X":
            continue
        mixed |= a.occ < 0.999
        if 0 < a.occ < 0.499:
            continue
        el.append(a.element.name)
        xyz.append([a.fract.x % 1, a.fract.y % 1, a.fract.z % 1])
    if not 0 < len(el) <= MAX_HEAVY:
        return {}, mixed
    xyz, r = np.array(xyz), np.array([gemmi.Element(e).covalent_r for e in el])
    d = xyz[:, None] - xyz[None]
    D = np.sqrt((((d - np.round(d)) @ np.array(s.cell.orth.mat.tolist()).T) ** 2).sum(-1))
    keep = [i for i in range(len(el)) if not (D[i, :i] < 0.5).any()]       # two positions of one disordered atom
    mixed |= len(keep) < len(el)
    el, D, r = [el[i] for i in keep], D[np.ix_(keep, keep)], r[keep]
    ion = np.array([e in METALS for e in el])
    B = (D < r[:, None] + r[None] + 0.3) & (D > 0.5) & ~ion[:, None] & ~ion[None]
    seen, out = np.zeros(len(el), bool), Counter()
    for i in range(len(el)):
        if not seen[i]:
            todo, m = [i], [i]
            seen[i] = True
            while todo:
                for k in np.flatnonzero(B[todo.pop()] & ~seen):
                    seen[k] = True
                    todo.append(k)
                    m.append(k)
            out[skeleton([el[k] for k in m], zip(*np.nonzero(np.triu(B[np.ix_(m, m)]))))] += 1
    return dict(out), mixed


def check(job):
    i, text = job
    try:
        return i, *molecules(text)
    except Exception as e:
        return i, {"error " + type(e).__name__: 1}, False


def main():
    from .xrd_library import from_cif, meta
    c = common()
    c = c[c.smiles != ""]
    key = dict(zip(c.name, c.key))
    want = {}
    for n, s in zip(c.name, c.smiles):
        want.setdefault(skeleton_of(s), []).append(n)
    d = pd.read_csv(RAW / "cod_drugs/candidates.csv", dtype={"file": str})
    t = pd.read_parquet(RAW / "cod_drugs/cif.parquet")
    text = dict(zip(t.file.astype(str), t.cif_text))
    with ProcessPoolExecutor(4) as pool:
        got = {i: (p, m) for i, p, m in pool.map(check, [(i, text[i]) for i in d.file], chunksize=40)}
        rows = []
        for r in d.itertuples():
            parts, mixed = got[r.file]
            here = {n for s in parts for n in want.get(s, [])}
            fits = [(n, f) for n, f in ast.literal_eval(r.cand) if n in here]       # the skeleton leaves hydrogens out, the formula counts them
            if fits and pd.isna(r.duplicateof):
                rows.append((r, fits, mixed))
        high = [x for x in rows if pd.to_numeric(x[0].diffrpressure, errors="coerce") > 1000 or pd.to_numeric(x[0].cellpressure, errors="coerce") > 1000 or SQUEEZED.search(text[x[0].file])]      # kPa
        rows = [x for x in rows if x not in high]
        print(len(d), "entries with the right formula,", len(rows), "with the right molecule;", len(high), "measured under pressure left out")
        out = list(pool.map(from_cif, [(meta(r.file, "cod", "measured", fits[0][0]), text[r.file]) for r, fits, _ in rows], chunksize=4))
    for o, (r, fits, mixed) in zip(out, rows):
        T = pd.to_numeric(pd.Series([r.diffrtemp, r.celltemp]), errors="coerce").dropna()
        o.update(record_id="cod_drugs-" + r.file, source_id="cod", compound=fits[0][0], inchikey14=key[fits[0][0]], also_fits="; ".join(sorted({n for n, _ in fits} - {fits[0][0]})), composition={"free": "as such"}.get(fits[0][1], fits[0][1]),
                 name_in_file=" ".join(x for x in (r.commonname, r.chemname) if isinstance(x, str)).strip(), crystal_temperature_K=float(T.iloc[0]) if len(T) else np.nan, disordered=mixed, doi=r.doi if isinstance(r.doi, str) else "", year=r.year, stated=next(iter(re.findall(r"_exptl_crystal_density_diffrn\s+([\d.]+)", text[r.file])), None),
                 licence_id="CC0-1.0", url=f"https://www.crystallography.net/cod/{r.file}.html", simulated=True)
    d = pd.DataFrame(out)
    bad = d[d.error.notna()]
    print("no pattern:", len(bad), bad.error.str[:50].value_counts().head(5).to_dict())
    # a density off the one the authors state means that atoms are missing from the file, or counted twice
    d = d[d.error.isna() & ~((d.density / d.stated.astype(float) - 1).abs() > 0.03)].drop(columns=["error", "stated", "phase", "ehull_eV_atom", "has_icsd_number", "space_group_given", "id"])
    d["simulated_flag"] = True
    d.to_parquet(DEST / "drug_xrd_SIMULATED.parquet", compression="zstd", index=False)
    print(len(d), "patterns,", d.inchikey14.nunique(), "drugs;", d.composition.value_counts().to_dict())


if __name__ == "__main__":
    main()
