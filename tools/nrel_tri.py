"""Turns the NREL instrument files (figshare 24462004 DSC, 24593118 TGA in nitrogen, 24595626 TGA in air; 4 GB) into two small tables.

    python tools/nrel_tri.py FOLDER_WITH_TRI_FILES OUT.parquet

A DSC file holds three pieces of the same sample measured side by side (A, B, C), each with its own mass. Ten readings are averaged into one.
"""
import re
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agents.tri import steps, strings  # noqa: E402


def thin(a, k=10):
    n = len(a) // k * k
    return a[:n].astype("f8").reshape(-1, k).mean(1)


def masses(b, first):
    """mg of A, B and C: the first three masses after the picture."""
    out = []
    for i in range(b.find(b"IEND"), b.find(b"IEND") + 30000):
        v = struct.unpack_from("<d", b, i)[0]
        if 2e-6 < v < 3e-5 and abs(v * 1e8 - round(v * 1e8)) < 1e-6:
            out.append(round(v * 1e6, 3))
    k = next((j for j, v in enumerate(out) if abs(v - first) < 0.006), None)
    if k is None or len(out) < k + 3:
        return [first, None, None]
    return out[k:k + 3]


def one(f):
    b = f.read_bytes()
    s = strings(b)
    base = dict(file=f.name, sample=s["samplename"], instrument=s["instrumenttype"], date=s["rundate"], pan=s["pantype"], program=s["proceduresegments"])
    rows = []
    st = steps(b)
    if "DSC" in s["instrumenttype"]:
        m = masses(b, float(s["samplesize"]))
        for i, g in enumerate(st):
            T = thin(g["Reference Temperature"])
            if len(T) < 50 or abs(T[-1] - T[0]) < 40:
                continue  # an isothermal step
            rate = abs(np.median(np.diff(g["Tzero Temperature"][::50]) / np.diff(g["Time"][::50]))) * 60
            for j, abc in enumerate("ABC"):
                if m[j] and f"Heat Flow {abc}" in g:
                    rows.append(base | dict(step=i, piece=abc, mass_mg=m[j], rate=round(float(rate), 1), x=thin(g.get(f"Temperature {abc}", g["Reference Temperature"])), y=thin(g[f"Heat Flow {abc}"]) * 1000 / m[j]))
    else:
        T = np.concatenate([thin(g["Temperature"]) for g in st])
        W = np.concatenate([thin(g["Weight"]) for g in st])
        rows.append(base | dict(step=0, piece="", mass_mg=round(float(W[0]) * 1e6, 3), rate=np.nan, x=T, y=100 * W / W[0]))
    return rows


if __name__ == "__main__":
    fs = sorted(p for p in Path(sys.argv[1]).iterdir() if p.suffix.lower() == ".tri")
    out = []
    with ProcessPoolExecutor(3) as ex:
        for f, r in zip(fs, ex.map(one, fs)):
            out += r
            if not r:
                print("nothing read:", f.name)
    d = pd.DataFrame(out)
    d.to_parquet(sys.argv[2], compression="zstd")
    print(len(fs), "files", len(d), "curves")
