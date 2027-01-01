"""The page's worked examples as plain two-column files: python -m share.examples FOLDER"""
import json, sys
from pathlib import Path

import pandas as pd, pyarrow.parquet as pq

from agents.harvest import OUT

from .licences import EXAMPLES, is_open


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    for s in EXAMPLES:
        for r in pq.read_table(OUT / f"{s}.parquet").to_pylist():
            if r["measurement_type"] in ("infrared", "raman", "xrd") and is_open(r["licence_id"]):
                n = f"{r['measurement_type']}__{r['sample_id'].replace('/', '_').replace(' ', '-')}__{r['record_id'][-5:]}.txt"
                (out / n).write_text("\n".join(f"{a:g}\t{b:.6g}" for a, b in zip(r["axis"], r["values"])))
                print(n, r["material_label"], "|", r["material_raw"], "|", r["value_kind"], len(r["axis"]))


if __name__ == "__main__":
    main(sys.argv[1])
