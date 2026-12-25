"""Interval on each proportion: python -m ident.mix_interval

Half of the synthetic series set the half-width at each estimated fraction (split conformal, 90 %); the other half check the coverage. The same intervals are
then tried on the real infrared mixtures, because coverage on synthetic data says nothing about a real sample.
"""
import argparse, json, zlib

import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import mix

# what the identify tool runs on one spectrum: components found by the fit, or named by the user
METHODS = dict(unknown="least squares, identity unknown", known="least squares, pair known")


def table(d, method, real):
    d = d[(d.method == method) & (d.kind == "polymer pair")]
    first = np.array([zlib.crc32(f"{a}{b}{c}{s}".encode()) % 2 == 0 for a, b, c, s in zip(d.source, d.major, d.minor, d.series)])
    # both components are listed, so an interval has to hold for the major one too
    est, true = d[["estimate", "estimate_major"]].to_numpy(), np.c_[d.fraction, 1 - d.fraction]
    t = mix.interval_table(est[first].ravel(), true[first].ravel())
    lo, hi = mix.interval(est[~first], t)
    inside = (true[~first] >= lo) & (true[~first] <= hi)
    t |= dict(basis="SYNTHETIC infrared polymer pairs, signal share", method=method, calibration_series=int(first.sum() / d.fraction.nunique()),
              coverage_synthetic=round(float(inside.mean()), 3), median_width_synthetic=round(float(np.median(hi - lo)), 3),
              coverage_by_fraction={f"{f:g}": round(float(inside[(d.fraction[~first] == f).to_numpy(), 0].mean()), 3) for f in sorted(d.fraction.unique())})
    r = real[(real.method == (method if "unknown" in method else "least squares")) & (real.channel == "infrared")]
    if len(r):
        lo, hi = mix.interval(r.estimate.to_numpy(), t)
        k = (r.true.to_numpy() >= lo) & (r.true.to_numpy() <= hi)
        t["coverage_real"] = {s: [round(float(k[(r["set"] == s).to_numpy()].mean()), 3), int((r["set"] == s).sum())] for s in r["set"].unique()}
    return t


def main(seed=0):
    d, real = pd.read_parquet(ROOT / f"results/ir_mixtures_SYNTHETIC_seed{seed}.parquet"), pd.read_csv(ROOT / "results/real_mixtures.csv")
    t = {k: table(d, m, real) for k, m in METHODS.items()}
    (ROOT / f"results/ir_interval_SYNTHETIC_seed{seed}.json").write_text(json.dumps(t, indent=1))
    print(json.dumps(t, indent=1))


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--seed", type=int, default=0)
    main(a.parse_args().seed)
