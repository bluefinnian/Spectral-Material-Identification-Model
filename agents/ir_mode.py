"""How each infrared or reflectance spectrum was measured: ATR, transmission, reflection, emission or not stated.

usage: python -m agents.ir_mode      writes data/infrared_mode.csv, one row per record

Band positions and heights of minerals differ between these ways of measuring, so spectra match best within one of them.
Only what the source says is used. "Transmittance" as a unit doesn't count, because ATR instruments export it too.
"""
import json

import pandas as pd

from .harvest import OUT, ROOT


def mode(measurement_type, conditions, value_kind, instrument):
    c = json.loads(conditions) if isinstance(conditions, str) else {}
    said = f"{c.get('mode') or ''} {c.get('geometry') or ''}".lower()
    text = f"{said} {value_kind} {instrument}".lower()
    if "emission" in said or "emissivity" in text:
        return "emission"
    if "atr" in said.split() or "atr" in text.replace("-", " ").replace(",", " ").replace("(", " ").replace(")", " ").split():
        return "ATR"
    if measurement_type == "reflectance" or "reflect" in text or "transflect" in text:
        return "reflection"
    return "transmission" if "transmission" in text else "not stated"


def table():
    cols = ["record_id", "source_id", "measurement_type", "conditions", "value_kind", "instrument", "material_family"]
    d = pd.concat([pd.read_parquet(p, columns=cols) for p in sorted(OUT.glob("*.parquet"))])
    d = d[d.measurement_type.isin(["infrared", "reflectance"])]
    d["mode"] = [mode(*r) for r in d[["measurement_type", "conditions", "value_kind", "instrument"]].itertuples(index=False)]
    return d


if __name__ == "__main__":
    t = table()
    t[["record_id", "source_id", "mode"]].to_csv(ROOT / "data/infrared_mode.csv", index=False)
    print(t.assign(polymer=t.material_family == "polymer").groupby(["polymer", "measurement_type", "mode"]).size().to_string())
