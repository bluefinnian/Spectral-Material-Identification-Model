"""Two-phase alloys, SIMULATED patterns only. Limit of detection of the second phase, per pair.

Each pattern is built from one crystal structure per phase and fitted with a different structure of the same phase where the database has one. What makes
it differ from a clean sum: line intensities disturbed line by line (texture and coarse grains, log-normal 20 %), a weight-scale error between the
phases (microabsorption, 12 %), a different line width per phase, solute strain in the cell, zero error, fluorescence background, counting noise.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import mix, xrd

PAIRS = [("ferrite", "austenite"), ("ferrite", "cementite"), ("Al (fcc)", "Mg2Si"), ("Al (fcc)", "Al2Cu"), ("alpha-Ti", "beta-Ti")]


def simulate(ra, rb, f, rng, grid, texture=.2, micro=.12, common=None):
    """Counts for weight fraction f of phase b in a. common keeps one specimen's texture, width and strain over a series."""
    c = common
    s = lambda r, k: xrd.profile(r, grid, c["fwhm"][k], c["zero"], c["strain"][k], np.exp(texture * c["tex"][k][:len(r["two_theta"])]))
    y = (1 - f) * s(ra, 0) + f * np.exp(micro * c["micro"]) * s(rb, 1)
    ref = xrd.profile(ra, grid, .25).max()
    t = np.linspace(-1, 1, len(grid))
    y = y / ref * c["peak"] + c["back"] * (1 + .3 * c["tilt"] * t + .2 * t ** 2)
    return rng.poisson(np.clip(y, 0, None)).astype(float)


def specimen(rng):
    return dict(fwhm=rng.uniform(.12, .5, 2), zero=rng.normal(0, .04), strain=rng.normal(0, .0015, 2), tex=rng.normal(size=(2, 400)), micro=rng.normal(),
                peak=rng.uniform(3000, 15000), back=rng.uniform(100, 1500), tilt=rng.normal())


def _series(a):
    pa, pb, fracs, seed = a
    rng = np.random.default_rng(seed)
    L = xrd.lines()
    A, B = [r for r in L if r["phase"] == pa], [r for r in L if r["phase"] == pb]
    ra, rb = A[rng.integers(len(A))], B[rng.integers(len(B))]
    fa, fb = (([q for q in P if q["id"] != r["id"]] or P)[0] for P, r in ((A, ra), (B, rb)))
    g, c = xrd.GRID, specimen(rng)
    D = np.stack([simulate(ra, rb, f, rng, g, common=c) for f in fracs])
    out = {}
    fits = [xrd.fit(y, g, [fa, fb]) for y in D]
    out["full-pattern least squares"] = [q["fractions"][1] for q in fits]
    # series methods: backgrounds from the fits are removed, then the two phase profiles are allowed to adapt
    p = fits[len(fracs) // 2]["params"]
    S = np.stack([xrd.profile(r, g, w, p[0], e) for r, w, e in zip((fa, fb), p[1:3], p[3:])])
    n = np.linalg.norm(S, axis=1)
    bg = xrd.background(g)
    N = np.stack([np.clip(y - bg @ np.linalg.lstsq(bg[k], y[k], rcond=None)[0], 0, None) for y in D for k in [y < np.percentile(y, 60)]])
    for name, fn in (("curve resolution (MCR-ALS)", mix.mcr), ("matrix factorisation (NMF)", mix.nmf)):
        C, _ = fn(N, S / n[:, None])
        w = C / n
        out[name] = (w / (w.sum(1, keepdims=True) + 1e-300))[:, 1].tolist()
    return [dict(major=pa, minor=pb, method=m, seed=seed, fraction=f, estimate=float(e), same_structure=len(B) == 1 or len(A) == 1) for m, v in out.items() for f, e in zip(fracs, v)]


def run(cfg, seed, out):
    fr = cfg["fractions"]
    pairs = [q for a, b in PAIRS for q in ((a, b), (b, a))]
    jobs = [(a, b, fr, seed * 100003 + 1000 * i + k) for i, (a, b) in enumerate(pairs) for k in range(cfg["series"])]
    with ProcessPoolExecutor(cfg.get("workers")) as ex:
        d = pd.DataFrame([r for v in ex.map(_series, jobs, chunksize=2) for r in v])
    d.to_csv(out / f"xrd_mixtures_SIMULATED_seed{seed}.csv", index=False)
    summary(d).to_csv(out / f"xrd_lod_SIMULATED_seed{seed}.csv", index=False)


def summary(d):
    rows = []
    for (a, b, m), g in d.groupby(["major", "minor", "method"], sort=False):
        W = g.pivot(index="seed", columns="fraction", values="estimate")
        thr = np.quantile(W[0.0], .95)
        fr = [f for f in W.columns if f > 0]
        det = (W[fr] > thr).to_numpy()
        r = dict(major=a, minor=b, method=m, series=len(W), threshold=round(thr, 4), limit_of_detection=mix.limit_of_detection(fr, det),
                 other_structure_used=not bool(g.same_structure.any()))
        r |= {f"found_at_{f:g}": round(float(v), 3) for f, v in zip(fr, det.mean(0))}
        r |= {f"rmse_at_{f:g}": round(float(np.sqrt(((W[f] - f) ** 2).mean())), 4) for f in fr}
        rows.append(r)
    return pd.DataFrame(rows)


def pool(folder):
    """All seeds in a folder as one table: python -m ident.xrd_benchmark FOLDER. The limit uses every series; low and high are the limits of the single seeds."""
    D = [pd.read_csv(f) for f in sorted(Path(folder).glob("xrd_mixtures_SIMULATED_seed*.csv"))]
    key = ["major", "minor", "method"]
    each = pd.concat([summary(d).set_index(key).limit_of_detection for d in D], axis=1).fillna(np.inf)
    t = summary(pd.concat(D)).set_index(key)
    return t.assign(seeds=len(D), low=each.min(axis=1), high=each.max(axis=1)).reset_index()


if __name__ == "__main__":
    pool(sys.argv[1]).to_csv(ROOT / "results/xrd_lod_SIMULATED.csv", index=False)
