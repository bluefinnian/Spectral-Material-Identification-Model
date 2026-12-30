"""python tools/uftir_means.py FOLDER OUT.parquet: means of the infrared camera pixels in figshare 29911817.

A file holds hundreds to thousands of pixels of one group of particles. Pixels of one piece say little new, so each file gives twelve means of pixels that follow each other.
"""
import sys
from multiprocessing import Pool
from pathlib import Path
import h5py
import numpy as np
import pandas as pd

def one(p):
    with h5py.File(p, "r") as h:
        x = h["wavenumbers"][:].astype("f4")
        keys = sorted((k for k in h if k.isdigit()), key=int)
        return [dict(file=p.stem, part=i, pixels=len(k), x=x, y=np.mean([h[a][:] for a in k], 0).astype("f4")) for i, k in enumerate(np.array_split(keys, 12)) if len(k)]


if __name__ == "__main__":
    with Pool(4) as pool:
        rows = sum(pool.map(one, sorted(Path(sys.argv[1]).glob("*.hdf5")), 1), [])
    pd.DataFrame(rows).to_parquet(sys.argv[2])
    print(len(rows), "means of", len({r["file"] for r in rows}), "files")
