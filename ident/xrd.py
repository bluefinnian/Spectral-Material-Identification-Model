"""Diffraction: match a powder pattern against SIMULATED reference patterns, and split a two-phase pattern into weight fractions.

This is a lookup, not a trained channel. The census found 28 measured patterns, so nothing here has a calibrated probability, and every answer says that the
reference is simulated. Match quality is given the way a crystallographer reports it: the weighted profile residual R_wp and the Smith-Snyder figure
of merit F_N = (1 / mean |delta 2theta|) * (N observed / N possible) (J. Appl. Cryst. 1979, 12, 60).

Line lists are calculated by pymatgen for Cu K-alpha from structures in the Crystallography Open Database (CC0) and from the published cell of
polyethylene. Intensities are kept on an absolute scale, |F|^2 x multiplicity x Lorentz-polarisation per cell, so weight fractions follow
Hill and Howard (J. Appl. Cryst. 1987, 20, 467): I of phase a is proportional to w_a / (rho_a V_a^2).
"""
import json
import warnings
from functools import lru_cache

import numpy as np
from scipy.optimize import least_squares, nnls
from scipy.signal import find_peaks

from agents.harvest import ROOT

LINES = ROOT / "data/xrd_lines_SIMULATED.json"
GRID = np.arange(20, 90.001, .04)
LAM = 1.54184
SHIFT, STRAIN = .15, .015   # largest zero error in degrees and largest relative cell change a match may use


def build_lines():
    """Batch step: every structure -> line list. Needs pymatgen and data/raw/cod."""
    from pymatgen.analysis.diffraction.xrd import XRDCalculator
    from pymatgen.core import Lattice, Structure
    from pymatgen.io.cif import CifParser

    from agents.harvest import files
    from agents.registry import COD_IDS
    todo = []
    for f in files("cod", r"cif$"):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            todo.append((f.stem, COD_IDS[f.stem], CifParser.from_str(f.read_text(errors="replace"), occupancy_tolerance=1.05).parse_structures(primitive=False)[0]))
    a, b, c = 7.417, 4.945, 2.550
    r = np.sqrt(1.53 ** 2 - (c / 2) ** 2) / 2 * np.sqrt(.5)
    x, y = r / a, r / b
    todo.append(("pe-tashiro-300K", "PE", Structure(Lattice.orthorhombic(a, b, c), ["C"] * 4, [[x, y, .25], [-x, -y, .75], [.5 - x, .5 + y, .75], [.5 + x, .5 - y, .25]])))
    out = []
    for sid, phase, st in todo:
        p = XRDCalculator(wavelength="CuKa").get_pattern(st, scaled=False, two_theta_range=(8, 92))
        k = p.y > 1e-4 * p.y.max()
        out.append(dict(id=sid, phase=phase, simulated=True, density=round(float(st.density), 4), volume=round(float(st.volume), 4),
                        cell=[round(v, 4) for v in st.lattice.abc], two_theta=[round(float(v), 4) for v in p.x[k]], intensity=[float(f"{v:.5g}") for v in p.y[k]]))
    LINES.write_text(json.dumps(out))
    return out


@lru_cache(1)
def lines():
    return json.loads(LINES.read_text())


def profile(ref, grid, fwhm, zero=0., strain=0., weights=None):
    """Pattern of one phase per unit weight: pseudo-Voigt lines, moved by a zero error and an isotropic cell change."""
    s = np.sin(np.radians(np.asarray(ref["two_theta"]) / 2)) / (1 + strain)
    p = 2 * np.degrees(np.arcsin(np.clip(s, 0, 1))) + zero
    k = (p > grid[0] - 2) & (p < grid[-1] + 2)
    i = np.asarray(ref["intensity"])[k] * (1 if weights is None else weights[k])
    d = (grid[:, None] - p[k][None]) / (fwhm / 2)
    y = (.5 * np.exp(-np.log(2) * d ** 2) * np.sqrt(np.log(2) / np.pi) + .5 / (np.pi * (1 + d ** 2))) @ i * 2 / fwhm
    return y / (ref["density"] * ref["volume"] ** 2)


def background(grid, n=5):
    t = np.linspace(-1, 1, len(grid))
    return np.stack([t ** k for k in range(n)], 1)


def fit(y, grid, refs, fwhm=.25, refine=True, bg=5):
    """Weighted full-pattern fit of the given phases. Scales are solved by non-negative least squares inside a search over one zero error and, for each
    phase, a line width and a cell change. The cell change is scanned coarsely first, because a shifted line gives no gradient.
    Returns dict(fractions, Rwp, Rwp_net, fit, params) with params = zero error, widths, cell changes."""
    n_ref = len(refs)
    w = 1 / np.sqrt(np.clip(y, 1, None))
    B = background(grid, bg)
    B = np.c_[B, -B]

    def solve(p):
        A = np.stack([profile(r, grid, f, p[0], e) for r, f, e in zip(refs, p[1:1 + n_ref], p[1 + n_ref:])], 1)
        n = A.max(0) + 1e-300
        c, r = nnls(np.c_[A / n, B] * w[:, None], y * w)
        return c, n, np.c_[A / n, B] @ c, r
    p = np.r_[0, np.full(n_ref, fwhm), np.zeros(n_ref)]
    lo, hi = np.r_[-SHIFT, [.08] * n_ref, [-STRAIN] * n_ref], np.r_[SHIFT, [1.2] * n_ref, [STRAIN] * n_ref]
    polish = lambda p, n: least_squares(lambda p: (solve(p)[2] - y) * w, p, bounds=(lo, hi), x_scale=np.r_[.02, [.05] * n_ref, [.001] * n_ref],
                                        diff_step=1e-3, max_nfev=n).x
    if refine:
        for k in range(n_ref):  # the major phase is settled before the next one is searched for
            trial = []
            for e in np.linspace(-STRAIN, STRAIN, 11)[1:-1]:
                q = p.copy(); q[1 + n_ref + k] = e
                trial.append((solve(q)[3], e))
            p[1 + n_ref + k] = min(trial, key=lambda v: (v[0], abs(v[1])))[1]
            p = polish(p, 12)
    c, n, f, _ = solve(p)
    s = c[:n_ref] / n
    net = y - B @ c[n_ref:]
    e2 = (w ** 2 * (y - f) ** 2).sum()
    return dict(fractions=s / (s.sum() or 1), Rwp=float(100 * np.sqrt(e2 / (w ** 2 * y ** 2).sum())),
                Rwp_net=float(100 * np.sqrt(e2 / max((w ** 2 * net ** 2).sum(), 1e-12))), fit=f, params=p)


def peaks(x, y):
    from .thermal import robust_baseline
    r = y - robust_baseline(y, lam=1e6)
    s = 1.4826 * np.median(np.abs(np.diff(r))) + 1e-9
    k, _ = find_peaks(r, prominence=max(6 * s, .03 * r.max()), distance=5)
    return x[k], r[k]


def smith_snyder(obs, ref, zero=0., strain=0., window=.25):
    """(F_N, N matched, N possible, mean |delta 2theta|) over the reference lines above 2 % within the measured range."""
    i = np.asarray(ref["intensity"])
    s = np.sin(np.radians(np.asarray(ref["two_theta"]) / 2)) / (1 + strain)
    p = (2 * np.degrees(np.arcsin(np.clip(s, 0, 1))) + zero)[i > .02 * i.max()]
    p = p[(p >= obs["lo"]) & (p <= obs["hi"])]
    if not len(p) or not len(obs["T"]):
        return 0., 0, len(p), np.nan
    d = np.abs(obs["T"][:, None] - p[None]).min(0)
    m = d < window
    if not m.any():
        return 0., 0, len(p), np.nan
    e = float(d[m].mean())
    return float(m.sum() / len(p) / max(e, .01)), int(m.sum()), len(p), e


# A candidate must explain the pattern this well to be named. These are working limits, not fitted: there is no measured set to fit them on.
RWP_NET_MAX, STRONG_LINES = 45., .8


def match(two_theta, counts, top=5):
    """Ranked single-phase candidates with R_wp and F_N, or ABSTAIN. The probability is None: 28 measured patterns cannot calibrate one."""
    x, y = np.asarray(two_theta, float), np.asarray(counts, float)
    o = np.argsort(x); x, y = x[o], y[o]
    g = np.arange(max(x[0], 10), min(x[-1], 90), .04)
    y = np.interp(g, x, y)
    y = np.clip(y - min(y.min(), 0), 0, None)
    if y.max() < 500:
        y = y * 1e4 / max(y.max(), 1e-9)  # no counting statistics: any constant weight scale will do
    t, h = peaks(g, y)
    obs = dict(T=t, lo=g[0], hi=g[-1])
    out = []
    for r in lines():
        F, n, N, e = smith_snyder(obs, r, window=.6)
        if n < 1:
            continue
        f = fit(y, g, [r])
        F, n, N, e = smith_snyder(obs, r, f["params"][0], f["params"][2])
        q = np.sin(np.radians(np.asarray(r["two_theta"]) / 2)) / (1 + f["params"][2])
        ref_p = 2 * np.degrees(np.arcsin(np.clip(q, 0, 1))) + f["params"][0]
        seen = float(h[np.abs(t[:, None] - ref_p[None]).min(1) < .3].sum() / h.sum()) if len(h) else 0.
        out.append(dict(phase=r["phase"], reference=f"SIMULATED {r['id']}", Rwp_percent=round(f["Rwp"], 1), Rwp_background_removed=round(f["Rwp_net"], 1),
                        F_N=f"F{n} = {F:.1f} ({e:.3f}, {N})", F=F, observed_peak_height_explained=round(seen, 2), cell_change_percent=round(100 * f["params"][2], 2)))
    out.sort(key=lambda c: c["Rwp_background_removed"])
    best, u = [], set()
    for c in out:
        if c["phase"] not in u:
            u.add(c["phase"]); best.append(c)
    ok = bool(best) and best[0]["Rwp_background_removed"] <= RWP_NET_MAX and best[0]["observed_peak_height_explained"] >= STRONG_LINES
    return dict(answer=best[0]["phase"] if ok else "ABSTAIN", probability=None, candidates=best[:top], observed_peaks=[round(float(v), 2) for v in t],
                note="References are simulated. No calibrated probability: too few measured patterns.")
