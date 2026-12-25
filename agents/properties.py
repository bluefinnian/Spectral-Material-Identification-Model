"""Property tables -> corpus/properties.parquet, one row per polymer and property, with a value_basis column.

value_basis is "measured" or "computed". The two kinds are never pooled in the census.
"""
import pandas as pd

from .harvest import OUT, files
from .registry import SOURCES
from .vocab import classify

# OpenPoly's file is called "experiment", but these columns are first-principles quantities (their references are DFT studies),
# so they are marked computed here.
OPENPOLY_COMPUTED = ("Atomization_Energy", "Bandgap", "Dielectric_Constant", "Electron_Affinity", "Ionization_Energy", "Crystallization_Tendency")
# property: (column, unit). RadonPy molecular dynamics results.
POLYOMICS = {"density": ("density", "g/cm3"), "heat_capacity_Cp": ("Cp", "J/(kg K)"), "refractive_index": ("refractive_index", ""),
             "thermal_conductivity": ("thermal_conductivity", "W/(m K)"), "linear_expansion": ("linear_expansion", "1/K"),
             "bulk_modulus": ("bulk_modulus", "Pa"), "static_dielectric_const": ("static_dielectric_const", "")}


def openpoly():
    d = pd.read_excel(files("openpoly")[0])
    keys = ["id", "Name", "PSMILES", "Reference"]
    m = d.melt(keys, [c for c in d.columns if c not in keys], "property", "value").dropna(subset=["value"])
    basis = m.property.str.startswith(OPENPOLY_COMPUTED).map({True: "computed", False: "measured"})
    return pd.DataFrame(dict(polymer_id=m.id.astype(str), name=m.Name.astype(str), smiles=m.PSMILES, property=m.property,
                             value=pd.to_numeric(m.value, errors="coerce"), unit="in the property name", value_basis=basis,
                             temperature_K=None, reference=m.Reference.astype(str)))


def polyomics():
    d = pd.read_parquet(files("polyomics")[0], columns=["UUID", "smiles_list", "temp", "check_eq"] + [v[0] for v in POLYOMICS.values()])
    d = d[d.check_eq.astype(bool)]  # only runs that reached equilibrium by the authors' own test
    out = []
    for p, (c, u) in POLYOMICS.items():
        q = d.dropna(subset=[c])
        out.append(pd.DataFrame(dict(polymer_id=q.UUID, name=None, smiles=q.smiles_list, property=p, value=q[c].astype(float), unit=u,
                                     value_basis="computed", temperature_K=q.temp.astype(float), reference="RadonPy molecular dynamics")))
    return pd.concat(out)


def main():
    parts = []
    for sid, fn in (("openpoly", openpoly), ("polyomics", polyomics)):
        d = fn()
        d["source_id"], d["licence_id"] = sid, SOURCES[sid]["licence_id"]
        parts.append(d)
    d = pd.concat(parts, ignore_index=True).dropna(subset=["value"])
    d["material_label"] = [classify(n)[0] if n else None for n in d.name]
    (OUT / "tables").mkdir(exist_ok=True)
    d.to_parquet(OUT / "tables/properties.parquet", compression="zstd", index=False)
    print(d.groupby(["source_id", "value_basis"]).agg(values=("value", "size"), polymers=("polymer_id", "nunique")))


if __name__ == "__main__":
    main()
