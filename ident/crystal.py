"""Crystal system from the peak positions of a powder pattern, with no reference library.

Every line obeys Q = 1/d^2 = a sum of squared indices times one, two or three lattice constants. index() assigns small indices to a few low-angle lines, solves for the
cell, and counts how many of the other lines the cell explains. A large or low-symmetry cell explains almost anything, so each candidate is judged by how
likely it is to match that many lines by chance, multiplied by the number of cells tried. The system with the least likely coincidence is the answer, and when
no system beats chance the answer is ABSTAIN. Monoclinic and triclinic cells are not tried: their patterns should end in ABSTAIN.
"""
from functools import lru_cache

import numpy as np
from scipy.stats import binom

LAM = 1.54184      # Cu K-alpha, weighted mean
TOLS = (.04, .08, .12)   # degrees 2 theta; a cell may use the one that suits it, and pays for having had three tries
MAX_LINES = 20
# log10 of the number of chance matches expected over all trials, and the share of the lines the cell must explain. The first value, -2, was fixed before any measured
# pattern was scored and let through too many false cells on opXRD, so both were set again on a fifth of opXRD's patterns, which are left out of the score.
LIMIT, MIN_SHARE = -4.5, .85
MARGIN = 1.        # a lower symmetry must win by a factor of ten over a higher one


def _hkl(n):
    h, k, l = np.meshgrid(*[np.arange(n + 1)] * 3, indexing="ij")
    v = np.stack([h.ravel(), k.ravel(), l.ravel()], 1)
    return v[v.sum(1) > 0]


ALLOWED = {"P": lambda h, k, l: np.ones(len(h), bool), "I": lambda h, k, l: (h + k + l) % 2 == 0, "F": lambda h, k, l: ((h + k) % 2 == 0) & ((k + l) % 2 == 0),
           "C": lambda h, k, l: (h + k) % 2 == 0, "R": lambda h, k, l: ((-h + k + l) % 3 == 0) | ((h - k + l) % 3 == 0)}
SYSTEMS = {"cubic": ("PIF", 1), "tetragonal": ("PI", 2), "hexagonal or trigonal": ("PR", 2), "orthorhombic": ("PCIF", 3)}


@lru_cache(None)
def terms(system, centring, n):
    """Distinct coefficient rows c with Q = c . (1/a^2, ...)."""
    v = _hkl(n)
    v = v[ALLOWED[centring](*v.T)]
    h, k, l = v.T
    c = {"cubic": lambda: (h * h + k * k + l * l)[:, None], "tetragonal": lambda: np.stack([h * h + k * k, l * l], 1),
         "hexagonal or trigonal": lambda: np.stack([h * h + h * k + k * k, l * l], 1), "orthorhombic": lambda: np.stack([h * h, k * k, l * l], 1)}[system]()
    return np.unique(c, axis=0).astype(float)


def q_of(two_theta):
    return (2 * np.sin(np.radians(two_theta / 2)) / LAM) ** 2


def trials(system, centring, Q):
    """Cells that put low-index lines exactly on some of the first observed lines."""
    n = SYSTEMS[system][1]
    low = terms(system, centring, {1: 3, 2: 3, 3: 2}[n])
    low = low[np.argsort(low.sum(1))][:{1: 12, 2: 30, 3: 18}[n]]
    first = range(min(len(Q), 5))
    out = []
    from itertools import combinations
    for pick in combinations(first, n):
        g = np.stack(np.meshgrid(*[np.arange(len(low))] * n, indexing="ij"), -1).reshape(-1, n)
        A = low[g]
        ok = np.abs(np.linalg.det(A)) > 1e-6
        out.append(np.linalg.solve(A[ok], np.broadcast_to(Q[list(pick)], (ok.sum(), n))[..., None])[..., 0])
    p = np.concatenate(out)
    with np.errstate(divide="ignore", invalid="ignore"):
        a = 1 / np.sqrt(p) * (np.sqrt(4 / 3) if system.startswith("hex") else 1)
    k = (p > 0).all(1)
    k[k] = ((a[k] > 2.3) & (a[k] < 25)).all(1)
    if n == 1:
        k &= np.where(k, a[:, 0] < 27, False)
    p = p[k]
    if n == 3:
        p = np.sort(p, 1) if centring != "C" else p
    return np.unique(np.round(p, 6), axis=0)


def evaluate(system, centring, p, T, lo, hi):
    """(log10 chance expectation per cell, matched lines, mean error) without the trial count."""
    c = terms(system, centring, {1: 16, 2: 12, 3: 9}[SYSTEMS[system][1]])
    n, res = len(T), []
    for a in range(0, len(p), 1500):
        q = p[a:a + 1500] @ c.T
        s = np.sqrt(q) * LAM / 2
        t = np.where(s < 1, 2 * np.degrees(np.arcsin(np.clip(s, 0, 1))), 999.)
        t = np.where((t > lo - .3) & (t < hi + .3), t, 999.)
        t.sort(1)
        t = t[:, :max(int((t < 999).sum(1).max(initial=0)), 1)]
        N = ((np.diff(t, axis=1, prepend=-9) > .02) & (t < 999)).sum(1)
        d = np.abs(t[:, None, :] - T[None, :, None]).min(2)
        free, each = p.shape[1], []
        for tol in TOLS:
            m = d < tol
            f = np.clip(1 - np.exp(-2 * tol * N / (hi - lo)), 1e-6, 1)
            k = m.sum(1)
            # the lines used to build the cell match by construction and are not evidence
            lp = binom.logsf(np.maximum(k - free, 0) - 1, max(n - free, 0), f) / np.log(10) + np.log10(len(TOLS))
            each.append(np.stack([lp, k, np.where(m, d, 0).sum(1) / np.maximum(k, 1), N], 1))
        each = np.stack(each)
        res.append(each[each[:, :, 0].argmin(0), np.arange(each.shape[1])])
    return np.concatenate(res) if res else np.zeros((0, 4))


def index(two_theta, lo=None, hi=None):
    """Ranked systems, each with its best cell, and an answer that may be ABSTAIN. two_theta: observed peak positions in degrees for Cu K-alpha."""
    T = np.sort(np.asarray(two_theta, float))[:MAX_LINES]
    lo, hi = T[0] - 2 if lo is None and len(T) else lo, T[-1] + 1 if hi is None and len(T) else hi
    hi = min(hi, T[-1] + 1) if len(T) == MAX_LINES else hi
    if len(T) < 3:
        return dict(answer="ABSTAIN", reason=f"{len(T)} usable peaks; at least 3 are needed", candidates=[])
    Q, rows = q_of(T), []
    for s, (cent, n) in SYSTEMS.items():
        if len(T) < n + 2:
            continue
        best, count = None, 0
        for c in cent:
            p = trials(s, c, Q)
            count += len(p)
            if not len(p):
                continue
            r = evaluate(s, c, p, T, lo, hi)
            i = np.lexsort((r[:, 2], np.round(r[:, 0], 3)))[0]
            if best is None or r[i, 0] < best[0]:
                best = (r[i, 0], c, p[i], *r[i, 1:])
        if best is None:
            continue
        a = 1 / np.sqrt(best[2]) * (np.r_[np.sqrt(4 / 3), 1] if s.startswith("hex") else 1)
        rows.append(dict(system=s, centring=best[1], cell=[round(float(v), 3) for v in a], log10_chance=round(float(best[0] + np.log10(count)), 2), lines_explained=int(best[3]), lines=len(T),
                         lines_possible=int(best[5]), mean_error_deg=round(float(best[4]), 3)))
    order = list(SYSTEMS)
    rows.sort(key=lambda r: r["log10_chance"] + MARGIN * {1: 0, 2: 1, 3: 2}[SYSTEMS[r["system"]][1]])
    ok = bool(rows) and rows[0]["log10_chance"] < LIMIT and rows[0]["lines_explained"] >= MIN_SHARE * len(T)
    return dict(answer=rows[0]["system"] if ok else "ABSTAIN", reason="" if ok else "no cell explains the lines well enough", candidates=rows)


def merge_doublets(t, h, gap=.35):
    """K-alpha 1 and 2 of one reflection are kept as one line, at the height-weighted position."""
    out = []
    for a, b in sorted(zip(t, h)):
        if out and a - out[-1][0] < gap:
            p, q = out[-1]; out[-1] = ((p * q + a * b) / (q + b), max(q, b))
        else:
            out.append((a, b))
    return np.array(out).reshape(-1, 2).T


def from_pattern(two_theta, counts):
    from . import xrd
    x, y = np.asarray(two_theta, float), np.asarray(counts, float)
    o = np.argsort(x); x, y = x[o], y[o]
    g = np.arange(max(x[0], 5), min(x[-1], 90), .02)
    if len(g) < 500:
        return dict(answer="ABSTAIN", reason="under 10 degrees between 5 and 90", candidates=[], peaks=[])
    y = np.interp(g, x, y); y = y - min(y.min(), 0)
    from scipy.ndimage import gaussian_filter1d
    t, h = xrd.peaks(g, gaussian_filter1d(y, 3))
    if len(t):
        t, h = merge_doublets(t, h)
    return index(t, g[0], g[-1]) | dict(peaks=[round(float(v), 2) for v in t])
