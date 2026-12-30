"""python tools/uftir_means.py FOLDER OUT.parquet: means of the infrared camera pixels in figshare 29911817.

A file holds hundreds to thousands of pixels of one group of particles. Pixels of one piece say little new, so each file gives twelve means of pixels that follow each other.
"""
import sys
from pathlib import Path
import h5py
import numpy as np
import pandas as pd

if __name__ == "__main__":
    rows = []
    for p in sorted(Path(sys.argv[1]).glob("*.hdf5")):
        with h5py.File(p, "r") as h:
            x = h["wavenumbers"][:]
            keys = sorted((k for k in h if k.isdigit()), key=int)
            for i, part in enumerate(np.array_split(keys, 12)):
                if len(part):
                    rows.append(dict(file=p.stem, part=i, pixels=len(part), x=x.astype("f4"), y=np.mean([h[k][:] for k in part], 0).astype("f4")))
    pd.DataFrame(rows).to_parquet(sys.argv[2])
    print(len(rows), "means of", len({r["file"] for r in rows}), "files")
