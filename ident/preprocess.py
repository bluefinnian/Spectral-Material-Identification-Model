"""Preprocessing, written once. Library spectra, training spectra and a user's own file all go through process().

Order: put the values on an absorbance-like scale, sort the axis, remove Raman spikes, resample to the channel's fixed grid (averaging first when the
instrument is finer than the grid), subtract a baseline (arPLS, Baek et al. 2015, doi:10.1039/C4AN01061B), smooth (Savitzky-Golay), scale to unit
length. Grid points the instrument did not cover are masked, never extrapolated.
"""
from dataclasses import dataclass

import numpy as np
from scipy.linalg import solveh_banded
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.signal import savgol_filter

STEP = 6.0


@dataclass(frozen=True)
class Spec:
    lo: float
    hi: float
    step: float
    gaps: tuple = ()        # (from, to) left out: atmospheric CO2, empty regions
    lam: float = 1e4        # baseline stiffness, in grid points; larger follows the baseline less
    smooth: int = 5         # Savitzky-Golay window, grid points
    spikes: bool = False
    invert: bool = False    # bands point down (reflectance)

    @property
    def grid(self):
        return np.arange(self.lo, self.hi + 1e-6, self.step)

    @property
    def keep(self):
        g = self.grid
        return ~np.any([(g > a) & (g < b) for a, b in self.gaps], axis=0) if self.gaps else np.ones(len(g), bool)

    @property
    def axis(self):
        return self.grid[self.keep]


SPECS = {
    "infrared": Spec(650, 3700, STEP, gaps=((1850, 2700),), lam=1e4),
    "raman": Spec(200, 3100, STEP, gaps=((1850, 2700),), lam=3e2, spikes=True),
    "reflectance": Spec(1000, 2400, 10, lam=1e3, invert=True),
}


def arpls(y, lam, ratio=1e-3, iters=25):
    """Asymmetrically reweighted penalised least squares baseline. Solves a pentadiagonal system, so it is linear in the number of points."""
    n = len(y)
    d0 = np.full(n, 6.0); d0[[0, -1]] = 1; d0[[1, -2]] = 5
    d1 = np.full(n, -4.0); d1[1] = d1[-1] = -2
    d2 = np.ones(n)
    w = np.ones(n)
    z = y
    for _ in range(iters):
        ab = np.vstack([lam * d2, lam * d1, lam * d0 + w])
        z = solveh_banded(ab, w * y, check_finite=False)
        r = y - z
        neg = r[r < 0]
        if len(neg) < 2:
            break
        m, s = neg.mean(), max(neg.std(), 1e-12)
        new = 1 / (1 + np.exp(np.clip(2 * (r - (2 * s - m)) / s, -500, 500)))
        if np.linalg.norm(w - new) / np.linalg.norm(w) < ratio:
            break
        w = new
    return z


def to_absorbance(y, kind):
    """Transmittance in % becomes absorbance. Anything already absorbance-like, or a count rate, passes through."""
    return -np.log10(np.clip(y, .1, None) / 100) if "transmittance %" in str(kind) else y


def resample(x, y, spec):
    """(values on the grid, mask). Averages over one grid step first when the data are finer than the grid."""
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if len(x) < 10:
        raise ValueError("fewer than 10 usable points")
    o = np.argsort(x, kind="stable")
    x, y = x[o], y[o]
    if np.median(np.diff(x)) == 0:
        raise ValueError("most axis values repeat, so this looks like several spectra in one list (a map); give one spectrum, or their average")
    g = spec.grid
    native = max(float(np.median(np.diff(x))), 1e-6)
    if spec.spikes:
        k = 2 * max(1, int(round(6 / native))) + 1
        m = median_filter(y, k)
        r = y - m
        s = 1.4826 * np.median(np.abs(r - np.median(r))) or 1e-12
        y = np.where(r > 12 * s, m, y) if native < 4 else y
    if spec.step / native > 1.5:
        y = gaussian_filter1d(y, .5 * spec.step / native)
    inside = (g >= x[0] - spec.step / 2) & (g <= x[-1] + spec.step / 2)
    return np.interp(g, x, y), inside


def process(x, y, channel, kind="", spec=None):
    """One spectrum in, (unit-length vector on SPECS[channel].axis, mask) out."""
    spec = spec or SPECS[channel]
    v, m = resample(np.asarray(x, float), to_absorbance(np.asarray(y, float), kind), spec)
    if m.sum() < .3 * len(m):
        raise ValueError(f"covers under 30 % of {spec.lo:g} to {spec.hi:g}")
    s = v[m] * (-1 if spec.invert else 1)
    s = s - s.min()
    s = s / (np.percentile(s, 99) or 1)
    s = s - arpls(s, spec.lam)
    if spec.smooth > 3 and len(s) > spec.smooth:
        s = savgol_filter(s, spec.smooth, 2)
    out = np.zeros(len(v))
    out[m] = np.clip(s, 0, None)
    out, m = out[spec.keep], m[spec.keep]
    n = np.linalg.norm(out)
    if not n > 0:
        raise ValueError("no signal left after the baseline")
    return (out / n).astype("f4"), m


def derivative(X, M):
    """First derivative along the axis with masked points and window edges set to zero. This is what the library search compares."""
    D = np.gradient(X, axis=-1)
    E = M & np.roll(M, 1, -1) & np.roll(M, -1, -1)
    return np.where(E, D, 0).astype("f4"), E


def absorption_index(x, r):
    """Mirror-like infrared reflectance (0 to 1) to the absorption index k, by the Kramers-Kronig relation: the phase follows from the reflectance at all wavenumbers.
    Holds for a thick, smooth sample at near-normal incidence. Light that comes back from inside the sample makes it wrong."""
    o = np.argsort(x)
    v = np.linspace(x[o][0], x[o][-1], 1700)
    L = .5 * np.log(np.clip(np.interp(v, x[o], r[o]), 1e-5, None))
    h, phase = v[1] - v[0], np.zeros(len(v))
    for i in range(len(v)):         # Maclaurin's rule: every other point, so the pole is never touched
        j = np.arange((i + 1) % 2, len(v), 2)       # L[i] is taken off because the integral of a constant is zero over all wavenumbers, not over a window
        phase[i] = -4 * h * v[i] / np.pi * np.sum((L[j] - L[i]) / (v[j] ** 2 - v[i] ** 2))
    a = np.exp(L)
    k = 2 * a * np.sin(phase) / (1 + a ** 2 - 2 * a * np.cos(phase))
    return np.interp(x, v, k)
