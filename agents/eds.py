"""EDS/XRF: a peak finder, published line energies (xraylib) and a comparison with published alloy ranges. Nothing is trained.

1. find_peaks_ev      peaks in the spectrum, with their significance
2. identify           elements whose strongest usable line is there, then a joint non-negative fit of whole line families and the
                      continuum, so that S K / Mo L / Pb M or Ti K / Ba L are separated by the full shape, not by the first match
3. quantify           standardless estimate in wt % (ionisation cross-section, fluorescence yield, absorption). Expect 5 to 10 % relative
4. match              distance of the estimate from each grade in alloys.py; grades that cannot be told apart are returned together
"""
from functools import lru_cache

import numpy as np
import xraylib as xl
from scipy.optimize import nnls
from scipy.signal import find_peaks

from .alloys import GRADES, ranges

EV = 10.0  # channel width
NOT_SEEN = {"H", "B", "C", "N", "O"}  # light elements are never quantified here
# families: shell of the edge, lines, exponent-free relative weights come from xraylib radiative rates
_K = [xl.KL3_LINE, xl.KL2_LINE, xl.KM3_LINE, xl.KM2_LINE]
_L = [("L3", xl.L3_SHELL, [xl.L3M5_LINE, xl.L3M4_LINE, xl.L3N5_LINE, xl.L3M1_LINE]), ("L2", xl.L2_SHELL, [xl.L2M4_LINE, xl.L2N4_LINE, xl.L2M1_LINE]), ("L1", xl.L1_SHELL, [xl.L1M3_LINE, xl.L1M2_LINE])]
_M = [("M5", xl.M5_SHELL, [xl.M5N7_LINE, xl.M5N6_LINE]), ("M4", xl.M4_SHELL, [xl.M4N6_LINE])]
_POP = {"K": 2, "L3": 4, "L2": 2, "L1": 2, "M5": 6, "M4": 4}
HIDDEN = .12  # below this share of an overlapping line the line-ratio uncertainty is as large as the signal
CANDIDATES = "Na Mg Al Si P S Cl K Ca Ti V Cr Mn Fe Co Ni Cu Zn Zr Nb Mo Ag Cd Sn Sb Ba W Pb Bi".split()
WIDER = CANDIDATES + "Ga Ge As Se Br Sr Y Rh Pd In Te Ta Pt Au Hg".split()  # for a sample that need not be one of the alloys


def _try(fn, *a):
    try:
        return fn(*a)
    except ValueError:
        return 0.0


def fwhm(e_kev):
    """Detector width in eV: 130 eV at Mn K-alpha, Fano statistics."""
    return np.sqrt(130.0 ** 2 + 2422 * (e_kev - 5.895))


def _holes(z, name, e0):
    """Relative number of vacancies in a subshell: direct ionisation plus Coster-Kronig transfer from L1 and L2."""
    shell = {"K": xl.K_SHELL, "L1": xl.L1_SHELL, "L2": xl.L2_SHELL, "L3": xl.L3_SHELL, "M4": xl.M4_SHELL, "M5": xl.M5_SHELL}[name]
    edge = _try(xl.EdgeEnergy, z, shell)
    n = _POP[name] * max(e0 / edge - 1, 0) ** (1.67 if name == "K" else 1.6) if edge else 0.0
    f = lambda t: _try(xl.CosKronTransProb, z, t)
    if name == "L2":
        n += f(xl.FL12_TRANS) * _holes(z, "L1", e0)
    elif name == "L3":
        n += (f(xl.FL13_TRANS) * _holes(z, "L1", e0) + f(xl.FL23_TRANS) * _holes(z, "L2", e0))
    return n


@lru_cache(maxsize=None)
def lines(el, e0):
    """[(energy keV, intensity per unit mass fraction before absorption, family)] at beam energy e0."""
    z = xl.SymbolToAtomicNumber(el)
    out = []
    for name, shell, ls in [("K", xl.K_SHELL, _K)] + _L + _M:
        edge = _try(xl.EdgeEnergy, z, shell)
        if not edge or edge < .25 or e0 / edge < 1.15:
            continue
        u = e0 / edge
        gen = _holes(z, name, e0) * _try(xl.FluorYield, z, shell) / xl.AtomicWeight(z)
        for ln in ls:
            r, e = _try(xl.RadRate, z, ln), _try(xl.LineEnergy, z, ln)
            if r and e > .5:
                out.append((e, gen * r, name[0]))
    return out


def absorption(e, comp, e0, takeoff=40.0):
    """Philibert absorption factor f(chi), Duncumb-Shields sigma."""
    mu = sum(w * xl.CS_Total(xl.SymbolToAtomicNumber(el), e) for el, w in comp.items())
    chi = mu / np.sin(np.radians(takeoff))
    ec = min(e * 1.05, .97 * e0)
    sigma = 4.5e5 / (e0 ** 1.65 - ec ** 1.65)
    zbar = sum(w * xl.SymbolToAtomicNumber(el) for el, w in comp.items())
    abar = sum(w * xl.AtomicWeight(xl.SymbolToAtomicNumber(el)) for el, w in comp.items())
    h = 1.2 * abar / zbar ** 2
    return 1 / ((1 + chi / sigma) * (1 + h / (1 + h) * chi / sigma))


def efficiency(e):
    """Thin polymer window and 0.45 mm of silicon, close to 1 between 2 and 10 keV."""
    if np.ndim(e):
        return np.array([efficiency(float(v)) for v in e])
    return np.exp(-0.35 * e ** -2.8) * (1 - np.exp(-xl.CS_Total(14, e) * 2.33 * 0.045))


def find_peaks_ev(y, sigma=5.0):
    """Peak energies (eV) by a zero-area top-hat filter, which cancels any straight background; significance in counting noise."""
    y = np.asarray(y, float)
    out = {}
    for lo, hi, e_mid in ((50, 200, 1.2), (200, 500, 3.5), (500, len(y), 7.5)):  # filter width follows the detector resolution
        w = max(int(fwhm(e_mid) / EV), 5) | 1
        v = max(w // 2, 2)
        k = np.r_[np.full(v, -1 / (2 * v)), np.full(w, 1 / w), np.full(v, -1 / (2 * v))]
        z = np.convolve(y, k, "same") / np.sqrt(np.convolve(np.maximum(y, 1), k ** 2, "same"))
        for i in find_peaks(z, height=sigma, distance=4)[0]:
            if lo <= i < hi:
                out[float(i * EV)] = float(z[i])
    return sorted(out.items())


def _templates(els, comp, e0, x, width=1.0, shift=0.0, gain=1.0):
    """Per element and line family, the expected shape for unit mass fraction in a matrix of composition comp. width, shift (keV) and gain describe the detector."""
    out = {}
    for el in els:
        for e, w, fam in lines(el, e0):
            s = width * fwhm(e) / 2.3548 / 1000
            g = np.exp(-.5 * ((x - e * gain - shift) / s) ** 2) * EV / 1000 / (s * np.sqrt(2 * np.pi))
            out[(el, fam)] = out.get((el, fam), 0) + w * absorption(e, comp, e0) * efficiency(e) * g
    return out


def _continuum(comp, e0, x, knots=7):
    """Bremsstrahlung: Kramers' law times matrix absorption times detector efficiency, times a smooth non-negative correction."""
    base = (e0 - x) / x * np.array([absorption(e, comp, e0) for e in x[::4]]).repeat(4)[:len(x)] * efficiency(x)
    t = np.log(x / x[0]) / np.log(x[-1] / x[0]) * (knots - 1)
    return np.array([base * np.maximum(1 - np.abs(t - k), 0) for k in range(knots)]).T


def detector(els, e0, x, y, wt):
    """(width factor, shift in keV, gain) that fit this spectrum best: real detectors differ from the nominal 130 eV and from the nominal energy scale."""
    from scipy.optimize import minimize
    comp = {el: 1 / len(els) for el in els}
    B = _continuum(comp, e0, x)

    def cost(p):
        t = _templates(els, comp, e0, x, p[0], p[1] / 100, 1 + p[2] / 100)
        A = np.c_[np.array([v for v in t.values() if (v > 0).any()]).T, B] * wt[:, None]
        return nnls(A / (np.linalg.norm(A, axis=0) + 1e-300), y * wt)[1] + 1e3 * (max(abs(p[0] - 1.05) - .4, 0) + max(abs(p[1]) - 4, 0) + max(abs(p[2]) - 2, 0))
    r = minimize(cost, [1., 0., 0.], method="Nelder-Mead", options=dict(maxfev=90, initial_simplex=[[1, 0, 0], [1.12, 0, 0], [1, .8, 0], [1, 0, .4]]))
    return float(r.x[0]), float(r.x[1] / 100), float(1 + r.x[2] / 100)


def identify_and_quantify(y, e0=20.0, sigma=6.0, iterations=6, fit_detector=False, elements=CANDIDATES):
    """Returns ({element: wt %}, {element: height as % of the line that hides it}, peaks). The second dict lists elements that are
    possible but not claimed, because their best line is a small part of another element's line."""
    y = np.asarray(y, float)
    x = np.arange(len(y)) * EV / 1000
    use = (x > .9) & (x < min(e0 * .95, x[-1]))
    X, Y = x[use], y[use]
    # counting noise plus 2 % for line-shape and line-ratio errors, so that a strong peak's misfit is not taken for a new element
    wt = 1 / np.sqrt(np.maximum(Y, 1) + (.02 * Y) ** 2)
    peaks = find_peaks_ev(y)
    pk = np.array([p[0] for p in peaks]) / 1000
    els = []
    for el in elements:  # a candidate needs a peak at the strongest line of at least one of its families
        ls = [q for q in lines(el, e0) if .95 < q[0] < e0 * .9]
        for f in {q[2] for q in ls}:
            e = max((q for q in ls if q[2] == f), key=lambda q: q[1] * efficiency(q[0]))[0]
            if len(pk) and np.abs(pk - e).min() < max(fwhm(e) / 2000, .035):
                els.append(el)
                break
    comp, sig, doubtful = {el: 1 / len(els) for el in els}, {}, {}
    det = detector(els, e0, X, Y, wt) if fit_detector and els else (1.0, 0.0, 1.0)
    for _ in range(iterations):
        if not comp:
            break
        t = _templates(list(comp), comp, e0, X, *det)
        # one free amplitude per line family: M and L yields are too uncertain to tie to K
        names = [k for k in t if (t[k] > 0).any()]
        A = np.c_[np.array([t[k] for k in names]).T, _continuum(comp, e0, X)] * wt[:, None]
        scale = np.linalg.norm(A, axis=0) + 1e-300
        c, _ = nnls(A / scale, Y * wt)
        cov = np.linalg.pinv((A / scale).T @ (A / scale))
        z = c / np.sqrt(np.maximum(np.diag(cov), 1e-300))
        fam = {k: (c[i] / scale[i], z[i]) for i, k in enumerate(names)}
        keep = {}
        for el in comp:
            best = [(f, *fam[(el, f)]) for f in "KLM" if (el, f) in fam]
            sig[el] = float(max((b[2] for b in best), default=0))
            strong = [b for b in best if b[2] > max(sigma, .15 * sig[el])]  # K first, then L, then M
            if not strong:
                continue
            f, amp, _ = strong[0]
            i = int(np.argmax(t[(el, f)]))
            others = sum(fam[k][0] * t[k][i] for k in names if k[0] != el)
            if amp * t[(el, f)][i] < HIDDEN * others or (el == "Na" and "Zn" in comp):
                doubtful[el] = round(100 * amp * t[(el, f)][i] / max(others, 1e-9))  # hidden under another element's line: not claimed
                continue
            keep[el] = amp
        tot = sum(keep.values())
        comp = {el: float(v / tot) for el, v in keep.items()}
    return {el: 100 * w for el, w in sorted(comp.items(), key=lambda q: -q[1])}, doubtful, peaks


def tolerance(w):
    return max(.25, .12 * w)  # wt %, standardless error allowed on top of the published range


def match(comp, top=5):
    """[(grade, score)] best first. Score 0: every measured element is inside its range (after tolerance)."""
    res = []
    for g, (fam, bal, *_ ) in GRADES.items():
        r = {e: v for e, v in ranges(g).items() if e not in NOT_SEEN}
        s = 0.0
        for el in set(r) | set(comp) - {bal}:
            w = comp.get(el, 0.0)
            lo, hi = r.get(el, (0, .15))
            miss = max(lo - w, w - hi, 0.0)
            s += (miss / tolerance(max(w, lo))) ** 2
        ref = 100 - sum(np.mean(v) for v in r.values())
        s += (max(abs(comp.get(bal, 0) - ref) - sum((h - l) / 2 for l, h in r.values()), 0) / tolerance(ref)) ** 2
        res.append((g, float(np.sqrt(s))))
    return sorted(res, key=lambda q: q[1])[:top]


def candidates(comp, limit=1.0, tie=.5):
    """Grades the spectrum cannot tell apart, or [] when nothing fits: an answer of 'none of these' is allowed."""
    m = match(comp, len(GRADES))
    return [g for g, s in m if s <= max(limit, 0) + 1 and s <= m[0][1] + tie]
