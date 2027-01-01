"""How much of each simple metal phase a diffraction pattern shows, in volume per cent: austenite against ferrite or martensite, alpha against beta titanium.

amounts(x, y, lam, phases, shift, composition, probe): the phases that ident/alloy.py found, each with `percent`, `low` and `high`.
Direct comparison (as in ASTM E975, for any pair of fcc, bcc and hcp): the area of every line over the intensity that line has in a powder of that phase, averaged over the lines of the phase. The spread between the
lines of one phase is the sign of grains that lie in rows; it sets the range. No correction for absorption between phases, and the phases are taken to have the same composition, the one given.
"""
import numpy as np
from scipy.optimize import least_squares, nnls

from . import alloy

ROWS = .25                     # relative error of one line that we expect at least, from grains that aren't perfectly random
B = .5                         # thermal factor, square angstrom: typical of steel and titanium near room temperature


def strength(kind, a, c, lam, at, probe="X-ray"):
    """[(2theta, intensity per volume of the phase)] of each line: multiplicity x |F|^2 x Lorentz-polarisation x thermal factor / cell volume squared."""
    import itertools, xraydb
    vol = np.sqrt(3) / 2 * a * a * c if kind == "hcp" else a ** 3; acc = {}; ev = 12398.4 / lam; out = []
    for h, k, l in itertools.product(range(-6, 7), repeat=3):
        if kind == "hcp":
            q = 4 / 3 * (h * h + h * k + k * k) / a ** 2 + (l / c) ** 2; F2 = 4 * np.cos(np.pi * ((h + 2 * k) / 3 + l / 2)) ** 2
        else:
            q = (h * h + k * k + l * l) / a ** 2; F2 = {"fcc": 16. * (h % 2 == k % 2 == l % 2), "bcc": 4. * ((h + k + l) % 2 == 0)}[kind]
        if F2 > 1e-6 and 0 < lam * np.sqrt(q) / 2 < .999:
            acc[round(q, 6)] = acc.get(round(q, 6), 0) + F2
    for q, mF in sorted(acc.items()):
        s = np.sqrt(q) / 2; t = np.arcsin(lam * s)
        if probe == "neutron":
            f2, lp = 1., 1 / (np.sin(t) ** 2 * np.cos(t))
        else:
            f = sum(x * (xraydb.f0(e, s)[0] + float(xraydb.f1_chantler(e, ev)) + 1j * float(xraydb.f2_chantler(e, ev))) for e, x in at.items()); f2 = abs(f) ** 2
            lp = (1 + np.cos(2 * t) ** 2) / (np.sin(t) ** 2 * np.cos(t))
        out.append((2 * np.degrees(t), mF * f2 * lp * np.exp(-2 * B * s * s) / vol ** 2))
    return out


def areas(x, y, lines, lam, probe):
    """Area of each line (2theta, phase number), by fitting them all at once on a flat background per window. Each phase has one width, which grows with the angle."""
    x, y = np.asarray(x, float), np.asarray(y, float); step = np.median(np.diff(x)); half = 3. if probe == "X-ray" else 5.
    keep = np.zeros(len(x), bool)
    for t, _ in lines:
        keep |= abs(x - t) < half
    X, Y = x[keep], y[keep]; cut = np.flatnonzero(np.diff(X) > 3 * step) + 1; parts = np.split(np.arange(len(X)), cut); n = max(p for _, p in lines) + 1
    split = next((v for l, v in alloy.DOUBLET.items() if abs(l / lam - 1) < .004), 0) if probe == "X-ray" else 0
    def design(w):
        cols = []
        for t, p in lines:
            s = np.exp(w[p]) / np.cos(np.radians(t / 2)); t0 = t + w[n + p]; prof = np.zeros(len(X)); gap = 2 * np.degrees(split * np.tan(np.radians(t / 2)))
            for d, m in ((-gap / 3, 2 / 3), (2 * gap / 3, 1 / 3)) if gap else ((0, 1.),):
                u = (X - t0 - d) / s; prof += m * (.5 * np.exp(-np.log(2) * u * u) * np.sqrt(np.log(2) / np.pi) + .5 / np.pi / (1 + u * u)) / s
            cols.append(prof)
        for p in parts:
            one = np.zeros(len(X)); one[p] = 1; slope = np.zeros(len(X)); slope[p] = (X[p] - X[p].mean()) / half; cols += [one, slope, -slope]
        return np.array(cols).T
    sd = np.sqrt(np.clip(Y, max(np.median(Y), 1e-9) * .2, None))
    def solve(w):
        A = design(w); k = nnls(A / sd[:, None], Y / sd)[0]; return k, (A @ k - Y) / sd
    r = least_squares(lambda w: np.r_[solve(w)[1], 3 * w[n:] / .15 * np.sqrt(len(X)) * .02], np.r_[np.full(n, np.log(.25 if probe == "X-ray" else .5)), np.zeros(n)], bounds=(np.r_[np.full(n, np.log(.03)), np.full(n, -.4)], np.r_[np.full(n, np.log(2.5)), np.full(n, .4)]), diff_step=1e-3, max_nfev=25)
    k = solve(r.x)[0]; return k[:len(lines)]


def amounts(x, y, lam, phases, shift=0., composition=None, probe="X-ray"):
    at = {e: v for e, v in alloy.atomic(composition or {"Fe": 100}).items() if e not in ("H", "C", "N", "O", "B")}; s = sum(at.values()); at = {e: v / s for e, v in at.items()}
    ph = [p for p in phases if p["structure"] in ("fcc", "bcc", "hcp")]
    if len(ph) < 2 or len(ph) != len(phases):
        return None
    lines, R = [], []
    for i, p in enumerate(ph):
        for t, r in strength(p["structure"], p["a"], p["c"], lam, at, probe):
            t += shift * np.cos(np.radians(t / 2))
            if x[0] + 1 < t < x[-1] - 1:
                lines.append((t, i)); R.append(r)
    top = [max((r for r, (_, j) in zip(R, lines) if j == i), default=0) for i in range(len(ph))]
    sel = [k for k, (t, i) in enumerate(lines) if R[k] > .04 * top[i]]; lines = [lines[k] for k in sel]; R = np.array([R[k] for k in sel])
    if len({i for _, i in lines}) < len(ph):
        return None
    I = areas(x, y, lines, lam, probe); T = np.array([t for t, _ in lines]); who = np.array([i for _, i in lines]); q = []; e = []
    for i in range(len(ph)):
        k = [j for j in np.flatnonzero(who == i) if min([abs(T[j] - T[m]) for m in range(len(T)) if who[m] != i], default=9) > .35]          # lines of two phases on top of each other say nothing
        if not k:
            return None
        v = I[k] / R[k]; w = R[k]; m = (v * w).sum() / w.sum(); q.append(m); n = len(k)          # summed areas over summed strengths: strong lines count more
        e.append(np.hypot(ROWS / np.sqrt(n), (np.sqrt((w * (v - m) ** 2).sum() / w.sum()) / max(m, 1e-12) / np.sqrt(max(n - 1, 1)))))
    q, e = np.array(q), np.array(e)
    if q.sum() <= 0:
        return None
    f = q / q.sum(); out = []
    for i, p in enumerate(ph):
        rel = np.hypot(e[i], np.sqrt((f[np.arange(len(f)) != i] ** 2 * e[np.arange(len(f)) != i] ** 2).sum()) / max(1 - f[i], 1e-9)); sd = f[i] * (1 - f[i]) * rel
        out.append(dict(structure=p["structure"], a=p["a"], percent=round(100 * f[i]), low=round(100 * max(f[i] - 1.6 * sd, 0)), high=round(100 * min(f[i] + 1.6 * sd, 1)), lines=int((who == i).sum())))
    return out
