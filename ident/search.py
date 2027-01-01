"""Correlation library search: what a commercial instrument does, and the baseline every trained model is reported beside.

The score is the Pearson-type correlation of first derivatives over the points that both spectra cover (1 = identical shape).
"""
import numpy as np

from .preprocess import derivative


def features(X, M, axis, deriv=True, windows=True):
    """Matrix the search compares. windows=True gives the fingerprint and the C-H stretch region equal weight, so strong C-H bands cannot decide alone."""
    F, E = derivative(X, M) if deriv else (X, M)
    F = F.copy()
    if windows:
        cut = np.flatnonzero(np.diff(axis) > 3 * np.median(np.diff(axis))) + 1
        for w in np.split(np.arange(len(axis)), cut):
            n = np.linalg.norm(F[:, w], axis=1, keepdims=True)
            F[:, w] /= np.where(n > 1e-9, n, 1)
    return F.astype("f4"), E.astype("f4")


class Library:
    def __init__(self, X, M, y, axis, ids=None, min_overlap=0., **opt):
        self.axis, self.opt, self.y, self.ids = axis, opt, np.asarray(y), ids
        self.min_overlap = min_overlap   # smallest share of the query's points that a library curve has to cover
        self.F, self.E = features(X, M, axis, **opt)
        self.classes = np.unique(self.y)

    def correlate(self, X, M, block=1000):
        """Correlation of every query with every library spectrum over shared points."""
        Q, E = features(X, M, self.axis, **self.opt)
        F2, out = (self.F ** 2).T, []
        for a in range(0, len(Q), block):
            q, e = Q[a:a + block], E[a:a + block]
            d = np.sqrt((e @ F2) * ((q ** 2) @ self.E.T))
            C = (q @ self.F.T) / np.where(d > 1e-9, d, np.inf)
            if getattr(self, "min_overlap", 0):
                C[(e @ self.E.T) < self.min_overlap * e.sum(1, keepdims=True)] = -1
            out.append(C)
        return np.vstack(out)

    def best(self, X, M, return_hit=False):
        """(queries x classes) best correlation per class; with return_hit also the index of the overall best library spectrum."""
        C = self.correlate(X, M)
        S = np.stack([C[:, self.y == c].max(1) for c in self.classes], 1)
        return (S, C.argmax(1), C.max(1)) if return_hit else S


class Nearest(Library):
    """The same search by distance instead of correlation, for curves whose height matters: a correlation can't tell a loss of 5 % from a loss of 95 %. shape: curves to what is compared."""
    def __init__(self, X, y, shape, ids=None):
        self.shape, self.y, self.ids, self.F, self.classes = shape, np.asarray(y), ids, shape(X), np.unique(y)

    def correlate(self, X, M=None):
        """Minus the mean difference in per cent, so that larger is closer, as for Library."""
        from scipy.spatial.distance import cdist
        return -200 * cdist(self.shape(X), self.F, "cityblock") / self.F.shape[1]
