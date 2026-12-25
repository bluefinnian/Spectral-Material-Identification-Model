"""Crystal system without a library, scored on every measured pattern in the corpus whose phase the source states: python -m ident.crystal_measured

The truth is the room-temperature structure of the named phase. Trigonal and hexagonal lattices count as one answer because their line positions obey the same formula.
Patterns whose phase the source leaves open (TiO2 of unknown form is tetragonal either way, so it stays in), layered clays, and perovskites that change
phase near room temperature are left out.
"""
import re
from concurrent.futures import ProcessPoolExecutor

import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import crystal
from .xrd_measured import measured

C, T, H, O, M = "cubic", "tetragonal", "hexagonal or trigonal", "orthorhombic", "monoclinic"
SYSTEM = {"Cu": C, "Ag": C, "Au": C, "Ni": C, "Pt": C, "Pd": C, "Rh": C, "Al (fcc)": C, "Ru": H, "MgO": C, "CeO2": C, "Cu2O": C, "ZIF-8": C, "ZnFe2O4": C, "magnetite (Fe3O4)": C, "6LiF": C, "7LiF": C, "LiH": C,
          "Li2O": C, "TiO2": T, "BiOBr": T, "MnF2": T, "NiF2": T, "BaTiO3": T, "calcite": H, "graphite": H, "boron nitride (hexagonal)": H, "MoS2": H, "MoSe2": H, "Nb2AlC": H, "Ti3AlC2": H, "Mo2Ti2AlC3": H,
          "PbI2": H, "ZnO": H, "alpha-Fe2O3": H, "hematite (Fe2O3)": H, "LiCoO2": H, "LiPF6": H, "CsPbBr3": O, "Bi2WO6": O, "CuO": M, "BiVO4": M, "Li2CO3": M}


def name(r):
    s = r["sample_id"].split("/", 1)[1].split(" | ")[0]
    return next((k for k in sorted(SYSTEM, key=len, reverse=True) if s == k or re.match(re.escape(k) + r"( \(|-\d|$)", s)), None)


def one(r):
    a = crystal.from_pattern(r["axis"], r["values"])
    b = a["candidates"][0] if a["candidates"] else {}
    t = SYSTEM[name(r)]
    return dict(record_id=r["record_id"], source=r["source_id"], material=name(r), true=t, answer=a["answer"], best_system=b.get("system"), centring=b.get("centring"), cell=b.get("cell"),
                log10_chance=b.get("log10_chance"), lines_explained=b.get("lines_explained"), peaks=len(a["peaks"]))


if __name__ == "__main__":
    R = [r for r in measured() if r["material_label"] != "mixture" and name(r)]
    with ProcessPoolExecutor(2) as ex:
        t = pd.DataFrame(ex.map(one, R))
    t.to_csv(ROOT / "results/crystal_system_measured.csv", index=False)
    print(t.drop(columns="record_id").to_string())
    a = t.answer != "ABSTAIN"
    print(len(t), "patterns,", t.material.nunique(), "materials,", t.source.nunique(), "sources; answered", int(a.sum()), "right", int((t.answer == t.true)[a].sum()), "| monoclinic abstained", int((~a & (t.true == M)).sum()), "of", int((t.true == M).sum()))
