"""Shared by the census and the splits: load the corpus table and name the channels."""
import json
import pandas as pd

from .harvest import OUT

COLS = ["record_id", "material_label", "grade", "material_family", "measurement_type", "instrument", "sample_id", "source_id", "licence_id", "simulated_flag",
        "label_basis", "components", "mixture_kind", "conditions", "material_raw", "value_kind",
        "phase", "form", "solvent", "temperature_C", "preparation", "paper"]
METAL_THERMAL = ("dsc_al6xxx", "dsc_ni_super", "dsc_steel_dta")
THERMAL = ["dsc", "tga", "dsc_isothermal", "dsc_oxidation"]


def corpus(cols=COLS):
    return pd.concat([pd.read_parquet(p, columns=cols) for p in sorted(OUT.glob("*.parquet"))], ignore_index=True)


def channel(r):
    """measurement type, with DSC and TGA as one category for each kind of material and simulated patterns kept apart"""
    if r.measurement_type in THERMAL:
        if r.material_family in ("inorganic", "carbon") or r.source_id.startswith(("cer_", "cem_", "semi_", "batt_")) and r.material_family != "polymer":
            return "DSC/TGA, inorganic"
        if r.material_family == "crystalline":  # only the three metal sets are metals; every other crystal is an inorganic compound
            return "DSC/TGA, metal" if r.source_id in METAL_THERMAL else "DSC/TGA, inorganic"
        return "DSC/TGA, polymer"
    return r.measurement_type + (", SIMULATED" if r.simulated_flag else "")


def with_channels(d):
    d = d.assign(channel=[channel(r) for r in d.itertuples()])
    d["axis_suspect"] = d.conditions.map(lambda s: isinstance(s, str) and bool(json.loads(s).get("axis_suspect")))
    # good enough to learn from or to test on: one known class, a label that does not itself come from a spectral search and is not contradicted by the spectrum, a sound axis
    d["usable"] = ~d.material_label.isin(["unmapped", "mixture"]) & ~d.label_basis.isin(["library_match", "doubtful"]) & ~d.axis_suspect
    return d
