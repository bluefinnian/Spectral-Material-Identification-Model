"""Cells of metals and metal solid solutions, from measured structures in the Crystallography Open Database (CC0) -> data/metal_cells.csv.

usage: python -m agents.metal_cells

Kept: entries that hold metals only (Si, C and N allowed) with one atom type of site: fcc (space group 225, 4 atoms), bcc (229, 2 atoms), hcp (194, 2 atoms), B2 (221, 2 atoms)
L12 (221, 4 atoms) and bct (141, 4 atoms: white tin only). Pure iron as fcc or hcp exists only hot or under pressure, so those entries are left out. Lattice parameters only: no diffraction pattern is stored.
"""
import numpy as np, pandas as pd
import xraydb

from ident.phase import composition

from .harvest import ROOT

METALS = set("Li Be Na Mg Al K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Cs Ba La Ce Pr Nd Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Si C N".split())
KIND = {("fcc"): (225, 4), "bcc": (229, 2), "hcp": (194, 2), "B2": (221, 2), "L12": (221, 4), "bct": (141, 4)}


def main():
    d = pd.read_parquet(ROOT / "corpus/tables/xrd_library_SIMULATED.parquet", columns=["id", "source_id", "structure_basis", "formula", "elements", "space_group", "a", "c", "volume", "density"])
    d = d[(d.source_id == "cod_snapshot") & (d.structure_basis == "measured") & d.elements.map(lambda e: set(e.split()) <= METALS)].copy()
    comp = d.formula.map(composition)
    d = d[comp.map(bool)]; comp = comp[comp.map(bool)]
    d["atoms"] = d.volume * d.density * .60221 / comp.map(lambda c: sum(v * xraydb.atomic_mass(k) for k, v in c.items()))
    out = []
    for kind, (sg, n) in KIND.items():
        q = d[(d.space_group == sg) & ((d.atoms - n).abs() < .35)].copy()
        q["structure"] = kind
        out.append(q)
    q = pd.concat(out)
    q = q[~((q.formula == "Fe") & q.structure.isin(["fcc", "hcp"]))]
    q = q[(q.structure != "bct") | (q.formula == "Sn")]
    q["base"] = q.formula.map(lambda f: max(composition(f), key=composition(f).get))
    # one row per formula and structure: the median cell, so that a much-studied metal doesn't count many times
    g = q.groupby(["structure", "formula", "base"], as_index=False).agg(a=("a", "median"), c=("c", "median"), entries=("id", "size"), cod_id=("id", "first"))
    g[["a", "c"]] = g[["a", "c"]].round(4)
    g.to_csv(ROOT / "data/metal_cells.csv", index=False)
    print(g.structure.value_counts().to_string())


if __name__ == "__main__":
    main()
