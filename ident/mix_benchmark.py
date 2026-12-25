"""Synthetic infrared mixtures: built from pure library spectra at known ratios, unmixed with references from other sources.

A mixture is not a clean sum here. For fraction f of component b in a:
  - the two spectra come from one instrument; the references used to unmix come from other instruments (minerals exist in one source only, so there the
    references are other specimens of that source, and the table says so);
  - part of the sample is mixed finely (absorbances add) and part is patches side by side (transmittances add, which bends strong bands);
  - stray light flattens strong bands; each component may shift by about 1.5 cm-1; what the beam sees differs from what was weighed in (15 %);
  - baseline drift and noise are added, and the result goes through preprocess.process like any measured file.
"Fraction" is the share of the signal when both pure spectra are scaled to equal length. It is not weight per cent: that needs the ratio of the two
absorption strengths, which takes one mixture of known weight per pair.
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np, pandas as pd

from . import mix
from .data import load
from .preprocess import SPECS, process

POLYMERS = ["PE", "PP", "PS", "PET", "PVC", "PA", "PLA", "PMMA", "PC", "PU"]
FILLERS = ["calcite", "talc", "quartz"]
SAMPLES = {"polymer": ["os_flopp", "ftir_platereader"], "filler": ["os_moore"]}
AX = SPECS["infrared"].axis
CUT = 806
_G = {}


def prepare(seed=0, k_refs=4):
    """Pure spectra to mix, and per sample source a reference set that leaves that source out."""
    from sklearn.cluster import KMeans
    d, X, M = load("infrared")
    # the mineral source starts at 806 cm-1, so everything it is mixed or compared with is cut there too
    ok = d.dev.to_numpy() & ((M.mean(1) > .97) | (d.source == "os_moore").to_numpy() & M[:, AX >= CUT].all(1))
    d, X = d[ok].reset_index(drop=True), X[ok]
    names = POLYMERS + FILLERS
    y, s = d.y.to_numpy(), d.source.to_numpy()
    spec = d.specimen.to_numpy()

    def centres(k):
        if k.sum() <= k_refs:
            return X[k]
        c = KMeans(k_refs, n_init=2, random_state=seed).fit(X[k][:3000]).cluster_centers_
        return c / np.linalg.norm(c, axis=1, keepdims=True)
    pure, refs = {}, {}
    for src in ("os_flopp", "ftir_platereader", "os_moore"):
        R, own = [], []
        half = np.array([hash_half(v) for v in spec])
        for i, c in enumerate(names):
            k = (y == c) & (s != src) & (s != "os_moore")
            if c in FILLERS:
                k = (y == c) & ~half        # one source only: references are the other half of its specimens
            if not k.any() or c in FILLERS and src != "os_moore":
                continue
            r = centres(k)
            R.append(r); own += [i] * len(r)
            q = np.flatnonzero((y == c) & (s == src) & (half if c in FILLERS else True))
            if len(q):
                # a poor pure spectrum would test the spectrum, not the unmixing: keep those that at least one foreign reference resembles
                keep = q[(X[q] @ r.T).max(1) > .75]
                if len(set(spec[keep])) >= 2:
                    pure[src, c] = X[keep]
        R = np.vstack(R)
        if src == "os_moore":
            R = np.where(AX >= CUT, R, 0)
            R /= np.linalg.norm(R, axis=1, keepdims=True)
        refs[src] = R, np.array(own)
    return names, pure, refs


def hash_half(v):
    import zlib
    return zlib.crc32(str(v).encode()) % 2 == 0


def shift(x, d):
    return np.interp(np.arange(len(x)) - d, np.arange(len(x)), x)


def blend(a, b, f, rng, c):
    """One measured-like spectrum with signal fraction f of b. c holds what stays the same over one series."""
    a, b = shift(a, c["shift"][0]) * c["scale"], shift(b, c["shift"][1]) * c["scale"]
    g = np.exp(rng.normal(0, .15))
    f = f * g / (f * g + 1 - f)
    fine = (1 - f) * a + f * b
    patch = -np.log10((1 - f) * 10 ** -a + f * 10 ** -b)
    A = c["fine"] * fine + (1 - c["fine"]) * patch
    A = -np.log10((1 - c["stray"]) * 10 ** -A + c["stray"])
    t = np.linspace(-1, 1, len(a))
    A = A + .03 * A.max() * (rng.normal() * t + rng.normal() * t ** 2) + rng.normal(0, c["noise"] * A.max(), len(a))
    return process(AX[c["seen"]], A[c["seen"]], "infrared")[0]


def series(rng, a, b, fracs, seen=slice(None)):
    c = dict(seen=seen, shift=rng.normal(0, .25, 2), scale=rng.uniform(.3, 1.2) / max(a.max(), b.max()), fine=rng.uniform(0, 1), stray=rng.uniform(0, .02), noise=10 ** rng.uniform(-3, -2))
    return np.stack([blend(a, b, f, rng, c) for f in fracs])


def _pair(a):
    kind, src, ca, cb, fracs, n, seed = a
    names, pure, refs = _G["v"]
    rng = np.random.default_rng(seed)
    R, own = refs[src]
    ia, ib, rows = names.index(ca), names.index(cb), []
    two = np.isin(own, [ia, ib])
    for s in range(n):
        A, B = pure[src, ca], pure[src, cb]
        D = series(rng, A[rng.integers(len(A))], B[rng.integers(len(B))], fracs, AX >= CUT if src == "os_moore" else slice(None))
        est = {"least squares, identity unknown": [mix.cls(x, R, own, len(names))[0] for x in D],
               "least squares, pair known": [mix.cls(x, R[two], own[two], len(names))[0] for x in D]}
        S0 = np.stack([R[own == i].mean(0) for i in (ia, ib)])
        S0 /= np.linalg.norm(S0, axis=1, keepdims=True)
        for m, fn in (("curve resolution (MCR-ALS), pair known", mix.mcr), ("matrix factorisation (NMF), pair known", mix.nmf)):
            C, _ = fn(D, S0)
            e = np.zeros((len(D), len(names))); e[:, [ia, ib]] = C
            est[m] = e
        for m, E in est.items():
            for f, e in zip(fracs, E):
                o = np.delete(e, [ia, ib])
                rows.append((kind, src, ca, cb, m, f"{seed}-{s}", f, e[ib], e[ia], o.max() if len(o) else 0.))
    return rows


def _init(v):
    _G["v"] = v


def run(cfg, seed, out):
    v = prepare(seed)
    names, pure, _ = v
    jobs = []
    for src in SAMPLES["polymer"]:
        have = [c for c in POLYMERS if (src, c) in pure]
        jobs += [("polymer pair", src, a, b) for a in have for b in have if a != b]
    for src in SAMPLES["filler"]:
        jobs += [("mineral filler", src, a, b) for a in POLYMERS for b in FILLERS if (src, a) in pure and (src, b) in pure]
    jobs = [j for j in jobs if j[0] in cfg.get("kinds", [j[0]])]
    print({k: len(x) for k, x in pure.items()}, len(jobs), "pairs", flush=True)
    jobs = [(*j, cfg["fractions"], cfg["series"], seed * 100003 + i) for i, j in enumerate(jobs)]
    with ProcessPoolExecutor(cfg.get("workers"), initializer=_init, initargs=(v,)) as ex:
        rows = [r for x in ex.map(_pair, jobs) for r in x]
    d = pd.DataFrame(rows, columns=["kind", "source", "major", "minor", "method", "series", "fraction", "estimate", "estimate_major", "largest_other"])
    d.to_parquet(out / f"ir_mixtures_SYNTHETIC_seed{seed}.parquet", index=False)
    summary(d).to_csv(out / f"ir_lod_SYNTHETIC_seed{seed}.csv", index=False)


def summary(d):
    rows = []
    for (k, s, a, b, m), g in d.groupby(["kind", "source", "major", "minor", "method"], sort=False):
        W = g.pivot(index="series", columns="fraction", values="estimate")
        thr = float(np.quantile(W[0.0], .95))
        fr = [f for f in W.columns if f > 0]
        det = (W[fr] > thr + 1e-9).to_numpy()
        r = dict(kind=k, source=s, major=a, minor=b, method=m, series=len(W), threshold=round(thr, 4), limit_of_detection=mix.limit_of_detection(fr, det))
        r |= {f"found_at_{f:g}": round(float(v), 3) for f, v in zip(fr, det.mean(0))}
        r |= {f"rmse_at_{f:g}": round(float(np.sqrt(((W[f] - f) ** 2).mean())), 4) for f in fr}
        r |= {f"bias_at_{f:g}": round(float((W[f] - f).mean()), 4) for f in fr}
        rows.append(r)
    return pd.DataFrame(rows)
