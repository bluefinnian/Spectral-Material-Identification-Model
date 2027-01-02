"""  python -m ident.alloy pattern.xy --tube Co --composition Fe=66 Cr=17 Ni=12 Mo=2.5
  python -m ident.alloy pattern.xy --elements Al Cu Zr

Metals and alloys from a diffraction pattern: which simple structures (fcc, bcc, hcp, B2, and bct for tin) are there, how large their cells are, and which metals have such cells.

A solid solution keeps the structure of its main metal, while its cell stretches with the composition, so no fixed line list fits. Here the cell is free: every structure is tried
over all cells that metals have, alone and with up to two more, and scored on the peaks it explains and on the lines it should show but doesn't. Preferred orientation is common in
metals, so heights only weigh the evidence; they are never matched. The specimen may sit off the axis of the diffractometer (2theta shifts by z cos theta).

The comparison table, data/metal_cells.csv, holds measured cells from the Crystallography Open Database. With elements given (from EDS, XRF, emission or XPS) the table is cut to them.
"""
import itertools, json, sys
from functools import lru_cache

import numpy as np, pandas as pd
from scipy.ndimage import gaussian_filter1d, minimum_filter1d, uniform_filter1d
from scipy.optimize import least_squares
from scipy.signal import find_peaks, peak_widths

from agents.harvest import ROOT

TUBES = dict(Cu=1.5418, Co=1.7902, Mo=.7107, Cr=2.2910, Fe=1.9374, Ag=.5609)

DOUBLET = {1.5418: .00248, 1.7902: .00218, .7107: .00606, 2.2910: .00171, 1.9374: .00206, .5609: .00790}   # relative distance of K-alpha 1 and 2, in the order of TUBES
FLOOR = .02                  # peaks lower than this share of the highest are left alone
WEAK = .006                  # the same limit when compounds in small amounts are searched
COMPOUND = 6.                # log odds a compound must reach to be listed
SEEN, OWN = .85, .8          # share of expected lines that are seen, share of peaks that belong to the metal phases
NEW_PHASE = 4.               # log odds a further phase must bring
TEXTURE = 1.                 # log odds lost per factor e by which a phase's highest peak exceeds ten times what its strongest line, seen or missing, allows. Grains lined up do that, but rarely that far
MARGIN = 1.5                 # log odds over the best answer with another main structure. Chosen on measured patterns once rivals were kept in the comparison (see solve)
TWO = {"hcp", "bct", "orth", "tetra"}      # structures with two free lengths; orth and tetra are the martensites of titanium and of steel (ident/special.py). bct is white tin and nothing else: 4 atoms, space group 141
TIN = 3.                     # log odds against tin, which is rare beside the other metals and has many lines to fit by chance
Z = np.round(np.r_[np.arange(-1.2, -.5, .2), np.arange(-.4, .41, .1), np.arange(.6, 1.21, .2)], 1)   # zero shifts tried, in degrees at low angle
Z_SD = .15


def _lines():
    """{structure: (hkl, relative height in a powder)}. Heights: multiplicity x structure factor x Lorentz-polarisation x a falling scattering factor, for a typical metal and Cu K-alpha."""
    out = {}
    for kind, a, ratio in (("fcc", 3.6, 1), ("bcc", 2.9, 1), ("B2", 2.9, 1), ("hcp", 2.7, 1.6), ("bct", 5.831, .5456), ("tetra", 2.86, 1.03), ("orth", 3.05, 1)):
        acc = {}
        for h, k, l in itertools.product(range(-6, 7), repeat=3):
            if kind == "hcp":
                q, F = (4 / 3 * (h * h + h * k + k * k) / a ** 2 + (l / ratio / a) ** 2), 4 * np.cos(np.pi * ((h + 2 * k) / 3 + l / 2)) ** 2
                key = tuple(sorted((abs(h), abs(k), abs(h + k)))[:2][::-1]) + (abs(l),)
            elif kind == "bct":              # atoms at 0 0 0 and 0 1/2 1/4, and both again half a cell diagonal away
                q, F = (h * h + k * k + (l / ratio) ** 2) / a ** 2, 16 * ((h + k + l) % 2 == 0) * np.cos(np.pi * (k / 2 + l / 4)) ** 2
                key = tuple(sorted((abs(h), abs(k)), reverse=True)) + (abs(l),)
            elif kind == "tetra":            # bcc iron stretched along one axis by carbon
                q, F = (h * h + k * k + (l / ratio) ** 2) / a ** 2, 4. * ((h + k + l) % 2 == 0)
                key = tuple(sorted((abs(h), abs(k)), reverse=True)) + (abs(l),)
            elif kind == "orth":             # space group 63, atoms at 0 y 1/4 with y = 0.2
                q, F = h * h / a ** 2 + k * k / 4.99 ** 2 + l * l / 4.67 ** 2, 16 * ((h + k) % 2 == 0) * np.cos(2 * np.pi * (.2 * k + l / 4)) ** 2
                key = (abs(h), abs(k), abs(l))
            else:
                q = (h * h + k * k + l * l) / a ** 2
                F = {"fcc": 16. * (h % 2 == k % 2 == l % 2), "bcc": 4. * ((h + k + l) % 2 == 0), "B2": 4. if (h + k + l) % 2 == 0 else .12}[kind]
                key = tuple(sorted(map(abs, (h, k, l)), reverse=True))
            s = 1.5418 * np.sqrt(q) / 2
            if F < 1e-6 or not 0 < s < .999:
                continue
            t = np.arcsin(s)
            acc[key] = acc.get(key, 0) + F * (1 + np.cos(2 * t) ** 2) / (np.sin(t) ** 2 * np.cos(t)) * np.exp(-1.9 * q)
        top = max(acc.values())
        keep = [(k, v / top) for k, v in acc.items() if v > .008 * top]
        out[kind] = (np.array([k for k, _ in keep], float), np.array([v for _, v in keep]))
    return out


LINES = _lines()


def spacing(kind, a, c=None):
    """d of every line; a (and c for hcp and bct) may be arrays, the lines are the last axis."""
    h, k, l = LINES[kind][0].T
    a = np.asarray(a, float)[..., None]
    if kind == "hcp":
        return 1 / np.sqrt(4 / 3 * (h * h + h * k + k * k) / a ** 2 + (l / np.asarray(c, float)[..., None]) ** 2)
    if kind == "orth":               # c stands for the second axis here; the third hardly moves with composition and follows the first (Ti-Nb, doi 10.1107/S1600576726007739)
        return 1 / np.sqrt((h / a) ** 2 + (k / np.asarray(c, float)[..., None]) ** 2 + (l / (4.687 - .19 * (a - 2.964))) ** 2)
    if kind in ("bct", "tetra"):
        return 1 / np.sqrt((h * h + k * k) / a ** 2 + (l / np.asarray(c, float)[..., None]) ** 2)
    return a / np.sqrt(h * h + k * k + l * l)


def angle(d, lam, z=0.):
    s = lam / (2 * d)
    t = np.where(s < 1, np.arcsin(np.minimum(s, 1)), np.nan)
    return 2 * np.degrees(t) + z * np.cos(t)


def baseline(y, w):
    """Clip peaks away on a square-root scale with a shrinking window (SNIP)."""
    b = np.log1p(np.sqrt(np.clip(y, 0, None) + 1)); n = len(b)
    for k in np.unique(np.geomspace(w, 1, 24).astype(int))[::-1]:
        m = b.copy(); m[k:n - k] = np.minimum(b[k:n - k], (b[:n - 2 * k] + b[2 * k:]) / 2); b = m
    return np.expm1(b) ** 2 - 1


def peaks(x, y, lam=1.5418, probe="X-ray", least=FLOOR):
    """dict(T position, h height, w width, lo, hi, floor). Positions belong to the mean wavelength: a resolved K-alpha doublet counts as one peak."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    k = np.isfinite(x) & np.isfinite(y); x, y = x[k], y[k]; k = np.argsort(x, kind="stable"); x, y = x[k], y[k]
    if not len(x):
        raise ValueError("the pattern has no usable points; the scan has to cover at least 6 degrees 2theta")
    scale = lam / 1.5418                                    # keep the same d-range and resolution for every tube
    lo, hi = max(x[0], 18 * scale if scale < 1 else 18), x[-1]
    need = 5.5 * min(scale, 1) * (3 if probe == "neutron" else 1)
    if len(x) < 25 or hi - lo < need:
        raise ValueError(f"the scan has to cover at least {need:.0f} degrees 2theta above {18 * min(scale, 1):.0f}; this one runs from {x[0] if len(x) else 0:g} to {x[-1] if len(x) else 0:g}")
    step = max(.02 * min(scale, 1), np.median(np.diff(x)))
    g = np.arange(lo, hi, step); y = np.interp(g, x, y)
    y = y - min(y.min(), 0); y = y * (1e4 / max(y.max(), 1e-9))
    s = max(.05 * min(scale, 1) / step, 1.2); f = gaussian_filter1d(y, s)
    r = f - baseline(f, int(2.5 * min(scale, 1) * (3 if probe == "neutron" else 1) / step))
    raw = max(1.4826 * np.median(np.abs(np.diff(y, n=2))) / np.sqrt(6), 1.4826 * np.median(np.abs(y - f)))
    rough = raw / np.sqrt(2 * np.sqrt(np.pi) * s) + 1e-9
    floor = max(5 * rough, least * r.max())
    i, q = find_peaks(r, height=floor, prominence=.8 * floor)
    if not len(i):
        return dict(T=np.zeros(0), h=np.zeros(0), w=np.zeros(0), lo=lo, hi=hi, floor=1.)
    w = np.clip(peak_widths(r, i, .5)[0] * step, .05 * min(scale, 1), 4)
    T, h = list(g[i]), list(r[i]); w = list(w)
    split = next((v for l, v in DOUBLET.items() if abs(l / lam - 1) < .004), None) if probe == "X-ray" else None
    j = 0
    while split and j < len(T) - 1:
        gap = 2 * np.degrees(split * np.tan(np.radians(T[j] / 2)))
        if gap > .08 and abs(T[j + 1] - T[j] - gap) < .3 * gap + .03 and .25 < h[j + 1] / h[j] < .85:
            T[j] = T[j] + gap / 3; w[j] = max(w[j], .1); del T[j + 1], h[j + 1], w[j + 1]
        j += 1
    T, h, w = map(np.array, (T, h, w))
    return dict(T=T, h=h / h.max(), w=w, lo=lo, hi=hi, floor=floor / h.max())


@lru_cache(1)
def cells():
    return pd.read_csv(ROOT / "data/metal_cells.csv")


def _allowed(elements):
    t = cells()
    if elements:
        e = set(elements) | {"C", "N"}
        t = t[t.formula.map(lambda f: set(json_el(f)) <= e)]
    return t


@lru_cache(None)
def json_el(formula):
    from .phase import composition
    return tuple(composition(formula))


GRID = .0008


@lru_cache(None)
def _grid(elements=None, extra=""):
    """[(structure, a, c, log prior)]: all cells to try; extra: orth or tetra as well. The prior is the share of known metals near that cell, over a flat floor."""
    out = []
    t = _allowed(elements)
    for kind in ("fcc", "bcc", "hcp", "B2"):
        q = t[t.structure == kind]
        if kind == "hcp":
            q = q[(q.c / q.a).between(1.5, 1.95)]
            la = np.arange(np.log(2.25), np.log(3.75), 2 * GRID); r = np.r_[np.arange(1.56, 1.665, .004), np.arange(1.8, 1.9, .008)]
            a, r = (v.ravel() for v in np.meshgrid(np.exp(la), r)); c = a * r
            u = np.exp(-.5 * (np.subtract.outer(np.log(a), np.log(q.a.to_numpy())) / .008) ** 2 - .5 * (np.subtract.outer(r, (q.c / q.a).to_numpy()) / .012) ** 2).sum(1) / max(len(q), 1)
            u = u * 60 + .05
        else:
            la = np.arange(np.log({"fcc": 3.4, "bcc": 2.78, "B2": 2.8}[kind]), np.log({"fcc": 5.8, "bcc": 3.7, "B2": 3.5}[kind]), GRID)
            a = np.exp(la); c = np.full(len(a), np.nan)
            u = np.exp(-.5 * (np.subtract.outer(la, np.log(q.a.to_numpy())) / .006) ** 2).sum(1) / max(len(q), 1) * 30 + .05
        out.append((kind, a, c, np.log(u) - (1.5 if kind == "B2" else 0)))
    if not elements or "Sn" in elements:      # from room temperature to melting; c grows about twice as fast as a
        a, c = (v.ravel() for v in np.meshgrid(np.arange(5.80, 5.885, .008), np.arange(3.165, 3.225, .005)))
        out.append(("bct", a, c, np.full(len(a), -TIN)))
    if extra == "orth":                       # a and b of Ti-Nb martensites run along one line, from nearly hexagonal (8 % niobium) to nearly cubic
        a, d = (v.ravel() for v in np.meshgrid(np.arange(2.95, 3.24, .0045), np.arange(-.018, .0181, .003)))
        out.append(("orth", a, (5.068 - 1.09 * (a - 2.964)) * (1 + d), -.5 * (d / .01) ** 2))
    if extra == "tetra":
        a, r = (v.ravel() for v in np.meshgrid(np.arange(2.835, 2.875, .0025), np.arange(1.012, 1.0821, .0025)))
        out.append(("tetra", a, a * r, np.zeros(len(a))))
    return out


def tables(P, lam, elements=None, extra=""):
    """For every zero shift and structure: which peak each line of each cell hits, and what a hit or a miss is worth."""
    T, h, w = P["T"], P["h"], P["w"]; lo, hi = P["lo"] + .3, P["hi"] - .3
    tol = np.clip(.35 * w, .13, .6)
    dens = np.clip(2 * tol.mean() * len(T) / (hi - lo), .01, .6)
    out = []
    for z in Z:
        for kind, a, c, prior in _grid(elements, extra):
            I = LINES[kind][1]
            t = angle(spacing(kind, a, c), lam, z)                    # cells x lines
            inside = (t > lo) & (t < hi)
            tt = np.where(inside, t, -99.)
            j = np.clip(np.searchsorted(T, tt), 1, max(len(T) - 1, 1)) if len(T) > 1 else np.ones_like(tt, int)
            left = np.abs(tt - T[j - 1]); right = np.abs(tt - T[np.minimum(j, len(T) - 1)])
            n = np.where(left <= right, j - 1, np.minimum(j, len(T) - 1)); gap = np.minimum(left, right)
            hit = inside & (gap < tol[n])
            H = np.where(hit, h[n], 0.)
            size = (H / np.maximum(I, .03) * np.sqrt(I) * hit).sum(1) / np.maximum((np.sqrt(I) * hit).sum(1), 1e-9)   # height the strongest line should have
            strong = np.where(inside, I, 0).argmax(1)
            sh = H[np.arange(len(H)), strong]; size = np.where(sh > 0, np.minimum(size, 3 * sh), size)
            expect = size[:, None] * I
            over = np.where(hit, H / np.maximum(I, .03) * I[strong][:, None] / np.maximum(sh, P["floor"])[:, None], 0.)      # how much higher than the strongest line allows
            v = np.sqrt(np.clip(expect / np.maximum(expect.max(1, keepdims=True), 1e-9), 0, 1))
            see = inside & (expect > 2.5 * P["floor"])                # a line under the noise tells nothing
            fit = 1 - .5 * (gap / tol[n]) ** 2
            out.append(dict(z=z, kind=kind, a=a, c=c, prior=prior - np.log1p((z / Z_SD) ** 2) / 1.5, n=np.where(hit, n, -1), over=over, gain=np.where(hit, v * (np.log(SEEN / dens) * fit), 0.), loss=np.where(see & ~hit, v * np.log((1 - SEEN) / (1 - dens)), 0.).sum(1)))
    return out, dens


def solve(P, lam, most=3, elements=None, extra=""):
    """The best sets of up to `most` phases: [(log odds, z, [(structure, a, c)])], best first, one per set of structures."""
    T, h = P["T"], P["h"]
    if len(T) < 1:
        return []
    tab, dens = tables(P, lam, elements, extra)
    u = np.sqrt(h); own = np.log(OWN / .3); other = np.log((1 - OWN) / .7)
    done = {}
    for z in Z:
        tz = [q for q in tab if q["z"] == z]
        def extend(state):
            L0, S, cov = state
            free = np.r_[~cov, False]                                 # index -1 = no peak
            res = []
            for q in tz:
                g = (q["gain"] * free[q["n"]]).sum(1) + q["loss"]
                k = np.where(free[q["n"]], np.r_[h, 0][q["n"]], 0).argmax(1)      # the highest peak this phase would add
                g = g - TEXTURE * np.log(np.maximum(q["over"][np.arange(len(k)), k] * free[q["n"][np.arange(len(k)), k]] / 10, 1))
                m = np.zeros((len(q["a"]), len(T) + 1), bool); np.put_along_axis(m, np.where(q["n"] < 0, len(T), q["n"]), True, 1)
                new = m[:, :-1] & ~cov
                s = g + (new * u).sum(1) * (own - other) + q["prior"] - (NEW_PHASE if S else 0)
                for i in np.argsort(-s)[:4 if S else 6]:
                    if s[i] > 0 or not S:
                        res.append((L0 + s[i], S + [(q["kind"], float(q["a"][i]), float(q["c"][i]))], cov | new[i]))
            return res
        beam = [(u.sum() * other, [], np.zeros(len(T), bool))]
        for _ in range(most):
            nxt = [r for s in beam for r in extend(s)]
            nxt, kinds = sorted(nxt, key=lambda r: -r[0]), {}
            for r in nxt:                                             # six in all used to be kept: near copies of one cell pushed every rival out, unseen
                kinds.setdefault("+".join(sorted({FAMILY.get(p[0], p[0]) for p in r[1]})), []).append(r)
            nxt = sorted(nxt[:6] + [r for v in kinds.values() for r in v[:2] if not any(r is q for q in nxt[:6])], key=lambda r: -r[0])
            for r in nxt:
                key = "+".join(sorted(p[0] for p in r[1]))
                if key not in done or r[0] > done[key][0]:
                    done[key] = (r[0], z, r[1], r[2])
            beam = nxt
            if not beam:
                break
    return sorted(done.values(), key=lambda r: -r[0])


def refine(P, lam, z, phases):
    """Least squares on the matched peaks: one shift and the cells. Returns z and [(structure, a, c, number of lines, share of height, standard error of a)]."""
    T, h, w = P["T"], P["h"], P["w"]; tol = np.clip(.35 * w, .13, .6)
    def match(z, ph):
        m = []
        for i, (k, a, c) in enumerate(ph):
            t = angle(spacing(k, a, c), lam, z)
            for l, v in enumerate(t):
                if np.isfinite(v) and P["lo"] < v < P["hi"] and (j := int(np.abs(T - v).argmin())) is not None and abs(T[j] - v) < tol[j]:
                    m.append((j, i, l, abs(T[j] - v)))
        best = {}
        for j, i, l, e in m:                                           # a peak belongs to the nearest line
            if j not in best or e < best[j][2]:
                best[j] = (i, l, e)
        return best
    se = None
    for _ in range(3):
        b = match(z, phases)
        if not b:
            break
        def unpack(p):
            out, q = [], 1
            for k, a, c in phases:
                if k in TWO:
                    out.append((k, a * np.exp(p[q]), c * np.exp(p[q + 1]))); q += 2
                else:
                    out.append((k, a * np.exp(p[q]), c)); q += 1
            return out
        n = 1 + sum(2 if k in TWO else 1 for k, *_ in phases)
        J = np.array(list(b)); S = .02 + .1 * w[J] / np.sqrt(np.clip(h[J], .05, 1))
        def res(p):
            ph = unpack(p); t = [angle(spacing(*q), lam, p[0]) for q in ph]
            return np.r_[(np.array([t[b[j][0]][b[j][1]] for j in J]) - T[J]) / S, p[0] / .4, p[1:] / .02]
        r = least_squares(res, np.r_[z, np.zeros(n - 1)], bounds=(np.r_[-1.6, [-.03] * (n - 1)], np.r_[1.6, [.03] * (n - 1)]), loss="soft_l1")
        z, phases = float(r.x[0]), unpack(r.x)
        cov = np.linalg.pinv(r.jac.T @ r.jac); se = np.sqrt(np.diag(cov))[1:] * max(1, np.sqrt(2 * r.cost / max(len(J) - n, 1)))
    b = match(z, phases); out, q = [], 0
    for i, (k, a, c) in enumerate(phases):
        J = [j for j, v in b.items() if v[0] == i]
        out.append(dict(structure=k, a=round(a, 4), c=round(c, 4) if k in TWO else None, a_error=round(float(a * se[q]), 4) if se is not None else None, lines=len(J), share=float(h[J].sum() / h.sum()) if J else 0.))
        q += 2 if k in TWO else 1
    return z, out


def relatives(structure, a, c=None, elements=None, sd=.004, top=6):
    """Main metals whose alloys have this structure and cell, with a rough share: [(element, share, example formula, its a)]."""
    t = _allowed(elements); q = t[t.structure == structure]
    if structure == "hcp":
        q = q[(q.c / q.a).between(1.5, 1.95)]
    if not len(q):
        return []
    e = np.log(q.a / a) / sd
    k = np.exp(-.5 * e ** 2)
    if structure == "hcp" and c:
        k = k * np.exp(-.5 * (np.log((q.c / q.a) / (c / a)) / .008) ** 2)
    q = q.assign(k=k, gap=np.abs(e))
    pure = q.formula.map(lambda f: len(json_el(f)) == 1)
    q["k"] *= np.where(pure, 3, 1)                                     # unalloyed metal is commoner in practice than any one alloy
    if q.k.sum() < 1e-3:
        return []
    g = q.sort_values("gap").groupby("base", sort=False).agg(k=("k", "sum"), formula=("formula", "first"), a=("a", "first"))
    g = g.assign(share=g.k / g.k.sum()).sort_values("share", ascending=False)
    return [(b, round(float(r.share), 3), r.formula, float(r.a)) for b, r in g.head(top).iterrows() if r.share > .01]


NEED = {"fcc": 2, "bcc": 2, "B2": 2, "hcp": 5, "bct": 5, "orth": 6, "tetra": 5}      # lines a phase must show: hcp and bct have one more free length
FAMILY = {"B2": "bcc"}        # ordered B2 has every line of bcc and a few weak ones more: the two never compete


@lru_cache(None)
def _volumes(leave=""):
    """Volume one atom of each element takes up in a solid solution, fitted to the measured fcc, bcc, hcp and B2 cells by ridge regression towards the pure metal."""
    t = cells(); t = t[t.structure.isin(["fcc", "bcc", "hcp", "B2"]) & (t.formula != leave)]
    from .phase import composition
    n = t.structure.map({"fcc": 4, "bcc": 2, "hcp": 2, "B2": 2}).to_numpy()
    V = np.where(t.structure == "hcp", np.sqrt(3) / 2 * t.a ** 2 * t.c, t.a ** 3) / n
    C = [composition(f) for f in t.formula]; el = sorted({e for c in C for e in c})
    pure = {e: np.median([v for v, c in zip(V, C) if len(c) == 1 and e in c] or [np.nan]) for e in el}
    v0 = np.array([pure[e] if np.isfinite(pure[e]) else 15. for e in el]); lam = np.array([.3 if np.isfinite(pure[e]) else .02 for e in el])
    X = np.array([[c.get(e, 0) for e in el] for c in C]); w = np.ones(len(V))
    for _ in range(8):                                                  # wrong or odd entries lose their weight
        r = (V - X @ v0) / V
        b = np.linalg.solve(X.T @ (X * w[:, None] / V[:, None] ** 2) + np.diag(lam / v0 ** 2), X.T @ (w * r / V))
        w = 1 / (1 + ((V - X @ (v0 + b)) / V / .01) ** 2)
    return dict(zip(el, v0 + b))


def atomic(wt):
    """wt % -> atomic fractions."""
    import xraydb
    n = {k: v / xraydb.atomic_mass(k) for k, v in wt.items() if v > 0}; s = sum(n.values())
    return {k: v / s for k, v in n.items()}


def expected_cell(at, structure, leave=""):
    """Lattice parameter a that a solid solution of these atomic fractions should have (hcp: for the ideal axial ratio 1.6), or None for an unknown element.
    Carbon and nitrogen sit between the metal atoms and are left out."""
    v = _volumes(leave); at = {k: x for k, x in at.items() if k not in ("C", "N", "B", "O", "H")}; s = sum(at.values())
    if not s or set(at) - set(v):
        return None
    V = sum(x * v[k] for k, x in at.items()) / s
    return float({"fcc": (4 * V) ** (1 / 3), "bcc": (2 * V) ** (1 / 3), "B2": (2 * V) ** (1 / 3), "hcp": (2 * V * 2 / np.sqrt(3) / 1.6) ** (1 / 3)}[structure])


@lru_cache(1)
def _families():
    return pd.read_csv(ROOT / "data/metal_families.csv", keep_default_na=False).to_dict("records")


def families(phase, composition=None, elements=None, slack=.0025):
    """Alloy families whose cell range holds this phase, nearest to the middle of the range first. composition: wt %; elements: symbols only.
    A structure and a cell rarely settle the family alone: austenitic steel, nickel superalloy and mixed fcc alloys share 3.57 to 3.62 A."""
    at = atomic(composition) if composition else None; out = []
    a, k = phase["a"], phase["structure"]
    for f in _families():
        if FAMILY.get(f["structure"], f["structure"]) != FAMILY.get(k, k) or not float(f["a_min"]) * (1 - slack) <= a <= float(f["a_max"]) * (1 + slack):
            continue
        if f["ca_min"] and not float(f["ca_min"]) - .005 <= phase["c"] / a <= float(f["ca_max"]) + .005:
            continue
        main, needs = set(f["main"].split()), set(f["needs"].split())      # any one of needs will do, but Ni+Ti asks for both
        both = {e for q in needs if "+" in q for e in q.split("+")}; needs = {q for q in needs if "+" not in q}
        if at:
            metals = {e: v for e, v in at.items() if e not in ("C", "N", "O", "H")}; top = max(metals, key=metals.get); mixed = sum(v > .1 for v in metals.values()) >= 4 and metals[top] < .5
            if main and (top not in main or mixed) or not main and not mixed:
                continue
            if needs and sum(at.get(e, 0) for e in needs) < .02 or any(at.get(e, 0) < .3 for e in both):
                continue
        elif elements and (main and not main & set(elements) or both - set(elements) or needs and not needs & set(elements) or not main and len(set(elements) - {"C", "N", "O", "H", "Si"}) < 4):
            continue
        lo, hi = float(f["a_min"]), float(f["a_max"])
        out.append((abs(a - (lo + hi) / 2) / (hi - lo) + .3 * (not main), f["family"]))
    return list(dict.fromkeys(n for _, n in sorted(out)))


def extras(P, phases, shift, lam, elements, library, top=5):
    """Compounds beside the metal phases: the peaks these leave over are searched in the library of SIMULATED patterns, cut to the known elements.
    A compound line may hide under a metal peak, so those count as places where a line is seen, but not as something to explain."""
    from . import phase as ph
    T, h = P["T"], P["h"].copy(); tol = np.clip(.35 * P["w"], .13, .6)
    for f in phases:
        t = angle(spacing(f["structure"], f["a"], f["c"]), lam, shift); t = t[np.isfinite(t)]
        h[np.abs(T[:, None] - t[None]).min(1) < 1.5 * tol] = 0
    left = [round(float(v), 2) for v in T[h > 0]]
    if len(left) < 2 or library is None:
        return dict(left_over=left, compounds=[])
    cu = lambda t: 2 * np.degrees(np.arcsin(np.clip(np.sin(np.radians((t - shift * np.cos(np.radians(t / 2))) / 2)) * 1.5418 / lam, 0, 1)))
    r, n = library.search(cu(T), h, max(cu(P["lo"]), 5), min(cu(P["hi"]), 90), set(elements)); out = []
    for L, j, e in r:
        q = library.info[j]
        if L < max(np.log(max(n, 1)), COMPOUND):
            break
        if not q["comp"]:                                        # solid hydrogen
            continue
        metal = {225: "fcc", 229: "bcc", 194: "hcp", 141: "bct"}.get(int(q["space_group"]))
        if not (len(q["comp"]) == 1 and metal in {f["structure"] for f in phases}) and not any(ph.same(q, c["_"]) for c in out):
            out.append(dict(phase=q["phase"], formula=q["formula"], structure=q["structure_basis"], reference=f"SIMULATED {q['library_id']}", log_odds=round(L, 1), space_group=int(q["space_group"]), _=q))
        if len(out) == top:
            break
    for c in out:
        c.pop("_")
    return dict(left_over=left, compounds=out)


MARTENSITE = {11: "martensite (monoclinic, B19')", 147: "R phase (trigonal)", 157: "R phase (trigonal)", 143: "R phase (trigonal)"}


def shape_memory(P, out, lam, elements, library):
    """The forms of nickel-titanium shape-memory alloy in a pattern, once nickel and titanium are known: [(form, reference)].
    Austenite is cubic and comes from the free cell. Martensite and the R phase aren't cubic, so the whole pattern is searched in the library of SIMULATED patterns:
    one of them must be the best match, and ahead of everything that isn't nickel-titanium by the usual margin."""
    from . import phase as ph
    if not {"Ni", "Ti"} <= set(elements or ()):
        return []
    def form(q):
        ti = q["comp"].get("Ti", 0)
        return MARTENSITE.get(int(q["space_group"])) if set(q["comp"]) == {"Ni", "Ti"} and .44 < ti < .56 else None
    out_ = []
    if out["answer"] != "ABSTAIN":
        out_ = [("austenite (cubic, B2)", f"cell {f['a']:.3f} A") for f in out["phases"] if any(n.startswith("nickel-titanium") for n in f["families"])][:1]
        for c in out.get("extras", {}).get("compounds", []) if out_ else []:      # beside austenite: what explains the peaks it leaves over
            k = form(dict(space_group=c["space_group"], comp=ph.composition(c["formula"])))
            if k and k not in [f for f, _ in out_]:
                out_.append((k, c["reference"]))
    if out_ or library is None:
        return out_
    cu = lambda t: 2 * np.degrees(np.arcsin(np.clip(np.sin(np.radians(t / 2)) * 1.5418 / lam, 0, 1)))
    r, n = library.search(cu(P["T"]), P["h"], max(cu(P["lo"]), 5), min(cu(P["hi"]), 90), set(elements))
    if not r or not form(library.info[r[0][1]]) or r[0][0] < max(np.log(max(n, 1)), ph.MIN_EVIDENCE):
        return []
    other = max((L for L, j, _ in r if not form(library.info[j])), default=-np.inf); q = library.info[r[0][1]]
    return [(form(q), f"SIMULATED {q['library_id']}")] if r[0][0] - other > ph.ANSWER else []


def identify(x, y, lam=1.5418, elements=None, probe="X-ray", composition=None, library=None):
    """x in degrees 2theta, lam in angstrom. elements: symbols found in the sample, composition: {element: wt %}, if known. library: phase.library(), to name compounds."""
    elements = elements or (sorted(composition) if composition else None)
    P = peaks(x, y, lam, probe)
    out = dict(answer="ABSTAIN", reason="", phases=[], peaks=[round(float(t), 2) for t in P["T"]], note="Cells are fitted freely and compared with measured cells from the Crystallography Open Database.")
    s = solve(P, lam, elements=frozenset(elements) if elements else None)
    if not s:
        return out | dict(reason="no usable peak")
    L, z, ph, _ = s[0]
    z, fit = refine(P, lam, z, ph)
    fit.sort(key=lambda f: -f["share"])
    for f in fit:
        f["relatives"] = relatives(f["structure"], f["a"], f["c"], elements); f["families"] = families(f, composition, elements)
    sure = [f for i, f in enumerate(fit) if i == 0 or f["lines"] >= NEED[f["structure"]]]
    hint = [f for f in fit if f not in sure]                            # one line can't name a further phase
    kin = lambda k: FAMILY.get(k, k)
    main = fit[0]["structure"]; explained = sum(f["share"] for f in fit)
    rival = next((r[0] for r in s if kin(main) not in [kin(p[0]) for p in r[2]]), -np.inf)
    out.update(phases=sure, hints=hint, shift=round(z, 2), explained=round(explained, 2), log_odds=round(L, 1), margin=round(min(L - rival, 99), 1), alternatives=["+".join(p[0] for p in r[2]) for r in s[1:4]])
    if fit[0]["lines"] < NEED[main]:
        out["reason"] = "too few lines of the main phase are in range to settle its structure"
    elif explained < .6 or fit[0]["share"] < .35:
        out["reason"] = "most of the peaks belong to none of the simple metal structures"
    elif L - rival < MARGIN:
        out["reason"] = "another structure fits almost as well"
    else:
        out["answer"] = "+".join(dict.fromkeys(f["structure"] for f in sure))
        if elements and library is not None:
            out["extras"] = extras(peaks(x, y, lam, probe, WEAK), sure, z, lam, elements, library)
        from . import solute
        if elements and len(elements) == 2 and len(sure) == 1 and sure[0]["structure"] in solute.PER:       # two metals, one phase: the cell says roughly how much of one is dissolved in the other
            two = sorted(elements, key=lambda e: -(composition or {}).get(e, 0)); tries = [solute.estimate(sure[0]["a"], sure[0]["structure"], b, e, sure[0]["c"]) for b, e in ((two[0], two[1]), (two[1], two[0]))]
            out["dissolved"] = [q for q in tries if q]
    use = sure if len(sure) > 1 and out["answer"] != "ABSTAIN" else None; move = z
    if not use and elements and "Fe" in elements and "too few lines" in out["reason"]:       # a short scan of a steel, as made for retained austenite (ASTM E975): iron itself names the two structures
        t = solve(P, lam); move, g = refine(P, lam, t[0][1], t[0][2])
        if sorted(f["structure"] for f in g) == ["bcc", "fcc"] and all(({"bcc": 2.85, "fcc": 3.55}[f["structure"]] < f["a"] < {"bcc": 2.91, "fcc": 3.67}[f["structure"]]) for f in g):
            use = g
    if use:
        from . import amounts
        out["amounts"] = amounts.amounts(x, y, lam, use, move, composition, probe)
    out["shape_memory"] = shape_memory(P, out, lam, elements, library)
    from . import special
    out["special"] = [] if out["shape_memory"] else special.find(x, y, lam, probe, P, out, L, elements, library)
    main = next((q for q in out["special"] if q["kind"] != "omega"), None)
    cubic = [f for f in out["phases"] if main and f["structure"] in (main.get("beside") or ()) and f["structure"] in ("fcc", "bcc")]
    if main:
        out.pop("amounts", None)            # they were worked out for the simple structures alone
    if main and main["kind"] == "compound" and cubic and out["answer"] != "ABSTAIN" and cubic[0]["share"] > main["new"]:      # the cubic metal is the larger part: it keeps the answer, the compound stands beside it
        out.update(phases=cubic, answer=main["beside"][0])
    elif main and not (main["kind"] == "compound" and not main.get("beside") and main["share"] < fit[0]["share"]):      # simple structures that stand in for it are withdrawn
        out.update(answer="ABSTAIN", reason=f"it is mostly {main['name']}" + (f", with {' and '.join(main['beside'])}" if main.get("beside") else "") + ", which is not a simple fcc, bcc or hcp metal")
    return out


def main(argv=None):
    import argparse
    from . import assay, grade, phase
    from .identify import read_file
    p = argparse.ArgumentParser(description="Structure, cell and alloy family of a metal from its diffraction pattern; the grade from its composition.")
    p.add_argument("pattern", nargs="?", help="two columns: 2theta in degrees, intensity"); p.add_argument("--tube", default="Cu", choices=list(TUBES)); p.add_argument("--wavelength", type=float, help="angstrom, instead of --tube"); p.add_argument("--neutron", action="store_true")
    p.add_argument("--elements", nargs="*", help="symbols found by EDS, XRF, emission or XPS"); p.add_argument("--composition", nargs="*", help="wt %%, like Fe=66 Cr=17"); p.add_argument("--json", action="store_true")
    p.add_argument("--instrument", default="unknown", choices=list(assay.ERRORS), help="what measured the composition; sets its error")
    p.add_argument("--partial", action="store_true", help="the composition lists only what you know; without this, an element you leave out counts as zero")
    a = p.parse_args(argv); r = {}
    if not a.pattern and not a.composition:
        p.error("give a diffraction pattern, a --composition, or both")
    if a.wavelength is not None and not .1 < a.wavelength < 5:
        p.error("the wavelength is in angstrom, 1.5418 for a copper tube")
    try:
        comp = assay.typed(a.composition) if a.composition else None; a.elements = assay.symbols(a.elements); curve = read_file(a.pattern) if a.pattern else None
        if a.pattern:
            peaks(*curve, a.wavelength or TUBES[a.tube], "neutron" if a.neutron else "X-ray")
    except OSError as e:
        sys.exit(f"{a.pattern}: {e.strerror}")
    except ValueError as e:
        sys.exit(str(e))
    if a.pattern:
        r = identify(*curve, a.wavelength or TUBES[a.tube], a.elements, "neutron" if a.neutron else "X-ray", comp, phase.library() if a.elements or comp else None)
    if comp:
        r["grades"] = grade.rank(comp, a.instrument, set(comp) if a.partial else None)
        if r["grades"]["answer"] != "fits" and not a.partial:
            r["grades"]["note"] = "; ".join(filter(None, [r["grades"]["note"], "elements you left out count as zero; add --partial if you only listed the ones you know"]))
    if a.json:
        print(json.dumps(r, indent=1, default=float)); return r
    if a.pattern:
        print(f"Structure: {r['answer']}" + (f" ({r['reason']})" if r["reason"] else ""))
        for f in [f for f in r["phases"] if f["lines"]]:
            print(f"  {f['structure']}  a = {f['a']:.4f} A" + (f", c = {f['c']:.4f} A" if f["c"] else "") + f", {f['lines']} lines, {100 * f['share']:.0f} % of the peak height\n    could be: " + ("; ".join(f["families"]) or "no family in the table has this cell"))
        for form, ref in r.get("shape_memory", []):
            print(f"  nickel-titanium shape-memory alloy: {form}, against {ref}" if ref.startswith("SIM") else f"  nickel-titanium shape-memory alloy: {form}, {ref}")
        for q in r["special"]:
            print("  " + special.text(q))
        for c in r.get("extras", {}).get("compounds", []):
            print(f"  small amounts, against {c['reference']}: {c['formula']}")
    for q in r.get("amounts") or []:
        print(f"  {q['structure']}: {q['percent']} % by volume ({q['low']} to {q['high']})")
    for q in r.get("dissolved") or []:
        print(f"  the cell fits about {q['at_pct']:g} at % {q['second']} in {q['base']} ({q['low']:g} to {q['high']:g}), if nothing else is dissolved and the sample isn't strained")
    if comp:
        print("Grade:\n" + assay.show(dict(name="composition", composition=comp, readings=1), r["grades"]))
    return r


if __name__ == "__main__":
    main()
