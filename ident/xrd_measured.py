"""Run the matcher on every measured diffraction pattern in the corpus: python -m ident.xrd_measured

The patterns come from papers, a few from each. The small library here holds metals, some oxides and polyethylene, so for most patterns the right answer is ABSTAIN.
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np, pandas as pd

from agents.harvest import OUT, ROOT

from . import xrd


def measured():
    rows = []
    for f in sorted(OUT.glob("*.parquet")):
        if f.stem == "opxrd":       # 2,116 patterns at several wavelengths, scored by phase_measured.py
            continue
        d = pd.read_parquet(f, columns=["record_id", "material_label", "measurement_type", "axis", "values", "source_id", "simulated_flag", "axis_unit", "conditions", "components", "sample_id"])
        d = d[d.measurement_type.str.contains("diffraction|xrd", case=False) & ~d.simulated_flag.astype(bool)]
        rows += d.to_dict("records")
    return rows


def one(r):
    m = xrd.match(np.asarray(r["axis"], float), np.asarray(r["values"], float))
    b = m["candidates"][0] if m["candidates"] else {}
    c = r["components"]
    return dict(record_id=r["record_id"], source=r["source_id"], material=r["material_label"], components=c if isinstance(c, str) else "", answer=m["answer"],
                best_phase=b.get("phase"), reference=b.get("reference"), Rwp_percent=b.get("Rwp_percent"), Rwp_background_removed=b.get("Rwp_background_removed"), F_N=b.get("F_N"),
                peak_height_explained=b.get("observed_peak_height_explained"))


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        t = pd.DataFrame(ex.map(one, measured()))
    t.to_csv(ROOT / "results/xrd_measured_vs_SIMULATED.csv", index=False)
    print(t.drop(columns=["record_id", "reference"]).to_string())
