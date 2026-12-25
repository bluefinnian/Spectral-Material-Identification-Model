"""No blind-test file may be in anything the tool learns from: python -m fa.guard

Compares checksums, so a renamed copy is caught too. Spectra are also compared by value, because a corpus stores the curve and not the file.
"""
import hashlib, sys
from pathlib import Path

import numpy as np

from .fracture import ROOT


def refuse_blind(path):
    """Training code calls this on every folder it reads."""
    if "blind" in Path(path).resolve().relative_to(ROOT).parts if Path(path).resolve().is_relative_to(ROOT) else "blind" in Path(path).resolve().parts:
        raise SystemExit(f"{path}: blind-test files are never used for training")
    return path


def files(folder):
    return [p for p in Path(folder).rglob("*") if p.is_file()] if Path(folder).exists() else []


def curve_key(x, y):
    """The same curve gives the same key whatever the file format: ends of the axis and ten rounded shape values."""
    x, y = np.asarray(x, float), np.asarray(y, float); o = np.argsort(x); x, y = x[o], y[o]
    v = np.interp(np.linspace(x[0], x[-1], 12)[1:-1], x, y); s = np.ptp(y) or 1
    return (round(x[0], 1), round(x[-1], 1), *np.round((v - y.min()) / s, 3))


def main(root=ROOT):
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    parts = files(root / "blind/parts")
    blind = {sha(p): p for p in parts if "analysis" not in p.parts and p.name[0] != "." and p.name not in ("case.json", "report.pdf")}
    hits = [(blind[h], p) for d in ("data/fracture", "data/raw") for p in files(root / d) for h in [sha(p)] if h in blind]
    curves = {}
    if any(root.glob("corpus/*.parquet")) and blind:
        import pandas as pd
        from ident.identify import read_file
        for p in blind.values():
            try:
                curves[curve_key(*read_file(p))] = p
            except (ValueError, UnicodeDecodeError):
                pass
        for f in root.glob("corpus/*.parquet"):
            d = pd.read_parquet(f, columns=["record_id", "axis", "values"])
            hits += [(curves[k], r) for r, x, y in d.itertuples(index=False) if len(x) > 1 for k in [curve_key(x, y)] if k in curves]
    for a, b in hits:
        print(f"LEAK {a} is also {b}")
    print(f"{len(blind)} blind files checked, {len(hits)} found in training data")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
