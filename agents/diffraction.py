"""Which diffraction records are powder diffraction and which are single-crystal diffraction.

usage: python -m agents.diffraction      writes data/diffraction_type.csv, one row per diffraction record

method    powder: the source calls it powder diffraction, or says the specimen was a powder, or names the Bragg-Brentano geometry that powder diffraction uses.
          grazing incidence: the beam skims the surface, so a thin surface layer gives the pattern.
          single crystal: the source says so. No record of the corpus is one: such an experiment gives spots in three dimensions and a structure, not a curve.
          not stated: the source gives a curve of intensity against angle, as powder diffraction does, but does not name the method.
specimen  powder, or solid (a piece, film or fibre: grains can lie in preferred directions, which changes peak heights), or not stated.
basis     what the method was read from.
Join it to the corpus on record_id. Simulated patterns are calculated powder patterns.
"""
import pandas as pd

from .common import corpus
from .handover import SETS
from .harvest import OUT, RAW, ROOT

DATABASE = {"opxrd": "the database describes itself as powder X-ray diffraction", "xrd_minerals3": "the deposit says powder X-ray diffraction"}
# Papers whose text calls this measurement powder diffraction (full texts read 2026-12-26).
PAPERS = ["pmc_" + k for k in "10344865 10979025 11153219 11222431 12069521 13334034 13443542 13534651 13796888 6488602 6684526 6728325 7125120 8648715 9372092 9755215 9755285 9814760 9834297".split()]
GRAZING = {"pmc_10556094": "the paper says grazing-incidence diffraction"}
SOLID = r"film|print|sheet|weld|cast|foam|sinter|consolidated|torsion|polish|anodis|nitrided|laser|anneal|quench|treated|wrought|bulk|oxidised|deform|drawn|extruded|melt|^AM_|^AP$|^T\d|MPa|-FC$|-WQ$|plain|chips, as cut"
POWDER = r"powder|milled|ball mill"


def table():
    d = corpus()
    d = d[d.measurement_type == "xrd"]
    parts = [pd.read_parquet(OUT / f"{s}.parquet", columns=["record_id", "form", "preparation"]) for s in d.source_id.unique()]
    d = d.drop(columns=["form", "preparation"], errors="ignore").merge(pd.concat(parts), on="record_id")
    prep, form = d.preparation.fillna(""), d.form.fillna("")
    raw_powder = d.material_raw.str.contains(r"\bpowder\b", case=False)
    compact = prep.str.contains("compacted powder")
    powder = (form.eq("powder") | prep.str.contains(POWDER, case=False) | raw_powder) & ~compact
    solid = ~powder & (compact | prep.str.contains(SOLID, case=False) | ~form.isin(["", "powder", "metal"]))
    d["specimen"] = "not stated"
    d.loc[powder, "specimen"] = "powder"
    d.loc[solid, "specimen"] = "solid"
    d["method"], d["basis"] = "not stated", "the source gives a curve but does not name the method"
    d.loc[powder, ["method", "basis"]] = ["powder", "the specimen was a powder"]
    named = d.source_id.map(DATABASE).fillna(d.source_id.isin(PAPERS).map({True: "the paper says powder diffraction"}))
    d.loc[named.notna(), "method"] = "powder"
    d["basis"] = named.fillna(d.basis)
    d.loc[d.source_id.isin(GRAZING), "method"] = "grazing incidence"
    d["basis"] = d.source_id.map(GRAZING).fillna(d.basis)
    metals = pd.read_csv(ROOT / "data/diffraction_type_metals.csv").set_index("record_id")  # read from the deposits' own descriptions
    d = d.set_index("record_id")
    d.update(metals[["method", "specimen", "basis"]])
    for k in SETS:
        if not (RAW / "handover" / k / "diffraction_type.csv").exists():  # nothing said beyond the record itself
            continue
        h = pd.read_csv(RAW / "handover" / k / "diffraction_type.csv").set_index("record_id")
        if "method" not in h:
            h = h.assign(method=h.diffraction_type, specimen="not stated", basis="read from the deposit by the inorganics scripts")
        h = h[["method", "specimen", "basis"]]
        d.update(h[h.index.isin(d.index)])
    d = d.reset_index()
    sim = d.simulated_flag.astype(bool)
    d.loc[sim, ["method", "specimen", "basis"]] = ["powder", "not stated", "SIMULATED powder pattern"]
    return d[["record_id", "source_id", "method", "specimen", "basis"]].sort_values("record_id")


if __name__ == "__main__":
    t = table()
    t.to_csv(ROOT / "data/diffraction_type.csv", index=False)
    print(t.groupby(["method", "specimen", "basis"]).size().to_string())
