"""Unmixing: components, proportions, and an interval on each.

cls()  classical least squares against library spectra, non-negative, with a few smooth terms for leftover baseline. Works on one spectrum.
mcr()  multivariate curve resolution by alternating least squares, started from and loosely tied to the library spectra. Needs a series of spectra.
nmf()  non-negative matrix factorisation started from the library spectra, free to leave them. Needs a series of spectra.
"""
import numpy as np
from scipy.optimize import nnls


def smooth_terms(p, n=3):
    t = np.linspace(-1, 1, p)
    B = np.stack([np.ones(p), 1 + t, 1 - t, t ** 2][:n], 1) / np.sqrt(p)
    return np.c_[B, -B] * .3


def cls(x, refs, owner, n_owner, mask=None, base=3):
    """x (p,), refs (k, p) unit length, owner (k,) component index. Returns (fractions per component, fit, relative residual)."""
    m = slice(None) if mask is None else mask
    A = np.c_[refs.T, smooth_terms(refs.shape[1], base)] if base else refs.T
    c, r = nnls(A[m], x[m])
    k = len(refs)
    f = np.bincount(owner, c[:k], minlength=n_owner)
    return f / (f.sum() or 1), A @ c, r / (np.linalg.norm(x[m]) or 1)


def mcr(D, S0, tie=.05, iters=60, tol=1e-6):
    """D (n, p) = C S. S stays non-negative and is pulled towards S0 with weight tie. Rows of S are kept at unit length, so C keeps its meaning."""
    S, old = S0.copy(), np.inf
    for _ in range(iters):
        C = np.stack([nnls(S.T, d)[0] for d in D])
        lam = tie * np.trace(C.T @ C) / len(S)
        G = C.T @ C + lam * np.eye(len(S))
        S = np.clip(np.linalg.solve(G, C.T @ D + lam * S0), 0, None)
        S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-12
        e = np.linalg.norm(D - C @ S)
        if old - e < tol * old:
            break
        old = e
    C = np.stack([nnls(S.T, d)[0] for d in D])
    return C / (C.sum(1, keepdims=True) + 1e-12), S


def nmf(D, S0, iters=300):
    """Lee-Seung multiplicative updates (Frobenius), started from the library."""
    S = np.clip(S0, 1e-4 * S0.max(), None)
    C = np.stack([nnls(S0.T, d)[0] for d in D]) + 1e-4
    X = np.clip(D, 0, None)
    for _ in range(iters):
        C *= (X @ S.T) / (C @ S @ S.T + 1e-12)
        S *= (C.T @ X) / (C.T @ C @ S + 1e-12)
    n = np.linalg.norm(S, axis=1)
    C = C * n
    return C / (C.sum(1, keepdims=True) + 1e-12), S / n[:, None]


def limit_of_detection(fracs, detected):
    """Smallest tested fraction from which the component is found in at least 95 % of spectra, at that fraction and at every larger one.
    detected: (series, fractions) bool. None when even the largest tested fraction fails."""
    rate = detected.mean(0)
    lod = None
    for f, r in sorted(zip(fracs, rate), reverse=True):
        if r < .95:
            break
        lod = f
    return lod


def interval_table(est, true, edges=(0, .02, .05, .1, .2, .35, .65, 1.0001), level=.9):
    """Half-width of the interval by estimated fraction: the split-conformal quantile of |estimate - truth| on calibration mixtures."""
    e, out = np.abs(est - true), []
    for a, b in zip(edges, edges[1:]):
        k = (est >= a) & (est < b)
        n = k.sum()
        out.append(float(np.quantile(e[k], min(1, level * (1 + 1 / n)))) if n >= 20 else np.nan)
    v = np.array(out)
    v[np.isnan(v)] = np.nanmax(v)
    return dict(edges=list(edges), half_width=v.tolist(), level=level)


def interval(f, table):
    h = np.array(table["half_width"])[np.clip(np.searchsorted(table["edges"], f, side="right") - 1, 0, len(table["half_width"]) - 1)]
    return np.clip(f - h, 0, 1), np.clip(f + h, 0, 1)
