"""Which elements are in the surface, from an XPS survey spectrum (binding energy axis).

Core-level energies come from the tables in xraydb (Elam, Ravel and Sieber 2002). Auger lines are listed by kinetic energy, rounded to about 5 eV; they move with the X-ray source on a
binding-energy axis, core levels don't. An element counts as found when its main line is there and either a second line of its own agrees or no found element can explain the main line.
XPS sees the outer 5 to 10 nm: oxide, carbon and segregated elements, not the bulk composition, so the result says which elements are there and never names a grade by itself.
"""
from functools import lru_cache

import numpy as np
import xraydb
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

AUGER = {"C": [263], "N": [380], "O": [510, 490], "F": [650], "Na": [990], "Mg": [1180], "Ti": [385, 418], "V": [430, 470], "Cr": [490, 527], "Mn": [540, 585, 636], "Fe": [595, 650, 702], "Co": [655, 715, 773],
         "Ni": [710, 775, 846], "Cu": [770, 838, 918], "Zn": [830, 900, 988], "Ga": [1065], "Ge": [1145], "Pd": [327], "Ag": [351, 357], "Cd": [380], "In": [405], "Sn": [430], "Ru": [275], "Rh": [300], "Mo": [190, 222], "Nb": [168, 198]}
SKIP = set("H He Ne Kr Xe Rn Tc Pm Po At Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf".split())
SOLID = {"N": 398., "O": 531., "F": 685., "Cl": 199.}      # the tables give the free molecule for gases
SHIFT = (-2.5, 5.5)          # an oxide or a charged specimen moves a line up by this much


@lru_cache(None)
def levels(el):
    """[(name, energy, weight)], main line first. Weights are rough: what stands out in a survey."""
    Z = xraydb.atomic_number(el); e = {k: v.energy for k, v in xraydb.xray_edges(el).items()}
    n = {"K": "1s", "L1": "2s", "L2": "2p1/2", "L3": "2p3/2", "M1": "3s", "M2": "3p1/2", "M3": "3p3/2", "M4": "3d3/2", "M5": "3d5/2", "N1": "4s", "N3": "4p3/2", "N4": "4d3/2", "N5": "4d5/2", "N6": "4f5/2", "N7": "4f7/2"}
    pick = (["K"] if Z < 12 else ["L3", "L1"] if Z < 20 else ["L3", "L2", "M3"] if Z < 31 else ["L3", "L2", "M5"] if Z < 34 else ["M5", "M3", "M1"] if Z < 38 else ["M5", "M4", "M3"] if Z < 58 else ["M5", "M4", "N5"] if Z < 71 else ["N7", "N6", "N5", "N3"])
    w = [1., .5, .3, .25]
    if el in SOLID:
        k = pick[0]; e[k] = SOLID[el]
    return [(n[k], float(e[k]), v) for k, v in zip(pick, w) if k in e and e[k] > 8]


def peaks(be, y):
    """Peaks of a survey: positions (eV) and prominence in units of the local noise."""
    o = np.argsort(be); be, y = np.asarray(be, float)[o], np.asarray(y, float)[o]
    g = np.arange(max(be[0], 5), be[-1], .5); y = np.interp(g, be, y)
    f = gaussian_filter1d(y, 1.6 if np.median(np.diff(be)) < .8 else 2.)
    d = y - gaussian_filter1d(y, 3); n = np.sqrt(gaussian_filter1d(np.minimum(d ** 2, 9 * np.median(d ** 2)), 60)) + 1e-9
    i, q = find_peaks(f, prominence=1., wlen=80)                # 40 eV: the steps of the background don't count
    s = q["prominences"] / n[i]; k = (s > 3.5) & (q["prominences"] > .004 * (f.max() - f.min()))
    return g[i][k], q["prominences"][k] / (f.max() - f.min()), s[k]


def identify(be, y, source=None, exclude=()):
    """source: photon energy in eV. Left out, aluminium and magnesium anodes are both tried: the wrong one leaves the Auger lines unexplained."""
    if source:
        return _identify(be, y, source, exclude)
    r = [_identify(be, y, v, exclude) for v in (1486.6, 1253.6)]
    return min(r, key=lambda q: q["left"])


def _identify(be, y, source, exclude=()):
    """dict(elements=[(symbol, height of the main line, lines seen)], doubtful=[...], unexplained=[eV])."""
    p, h, s = peaks(be, y); lo, hi = min(be) + 3, max(be) - 3
    if not len(p):
        return dict(elements=[], doubtful=[], unexplained=[], source=source, left=0.)
    c1s = [(v, q) for v, q in zip(p, h) if 280 < v < 292]
    charge = min(max(max(c1s, key=lambda t: t[1])[0] - 284.8, -2), 6) if c1s else 0.   # adventitious carbon sets the zero
    p = p - charge
    def near(e, a=SHIFT[0], b=SHIFT[1]):
        j = [i for i in range(len(p)) if a <= p[i] - e <= b]
        return max(j, key=lambda i: h[i]) if j else None
    cand = []
    for Z in range(3, 84):
        el = xraydb.atomic_symbol(Z)
        if el in SKIP or el in exclude:
            continue
        lv = [q for q in levels(el) if lo < q[1] < hi]
        if not lv or lv[0][0] != levels(el)[0][0] and el not in ("Mg",):
            continue
        m = near(lv[0][1])
        if m is None:
            continue
        move = p[m] - lv[0][1]; hits, miss = {m}, 0
        for name, e, w in lv[1:]:
            i = near(e, move - 2.5, move + 2.5)
            gap = abs(e - lv[0][1])
            if i is not None and i != m:
                hits.add(i)
            elif gap > 6 and w * h[m] > .012:                   # it should have been seen
                miss += 1
        au = [near(source - k, -8, 8) for k in AUGER.get(el, []) if lo < source - k < hi]
        cand.append(dict(el=el, main=m, h=float(h[m]), hits=hits, miss=miss, auger={i for i in au if i is not None}, move=float(move)))
    found, taken = [], {}
    order = sorted(cand, key=lambda c: -(c["h"] ** .5 * (1 + .6 * (len(c["hits"]) - 1) + .3 * min(len(c["auger"]), 2) - .7 * c["miss"]) - .02 * abs(c["move"] - 1)))
    doubt = []
    for c in order:
        own = {i for i in c["hits"] if i not in taken}
        if c["main"] in taken:                                   # the main line belongs to someone else already
            if len(own) >= 2 and not c["miss"]:
                doubt.append(c["el"])
            continue
        single = len(levels(c["el"])) == 1 or c["h"] < .03       # nothing else can be expected
        if c["miss"] and len(c["hits"]) < 2:
            doubt.append(c["el"]); continue
        if len(c["hits"]) < 2 and not single and not c["auger"]:
            doubt.append(c["el"]); continue
        if c["h"] < .01 and len(c["hits"] | c["auger"]) < 3 and c["el"] not in ("C", "O"):
            doubt.append(c["el"]); continue                      # one or two small bumps name nothing
        found.append((c["el"], round(c["h"], 3), len(c["hits"] | c["auger"])))
        for i in c["hits"] | c["auger"]:
            taken.setdefault(i, c["el"])
        for e in AUGER.get(c["el"], []):                         # the whole Auger group belongs to it
            for i in range(len(p)):
                if abs(p[i] - (source - e)) < 14 and h[i] < 1.5 * max(c["h"], .02):
                    taken.setdefault(i, c["el"])
        for name, e, w in levels(c["el"]):                       # and its loss tail
            for i in range(len(p)):
                if 0 < p[i] - e - c["move"] < 26 and h[i] < .25 * c["h"]:
                    taken.setdefault(i, c["el"])
        e = xraydb.xray_edges(c["el"])
        for k in e.values():
            for i in range(len(p)):
                if abs(p[i] - k.energy - c["move"]) < 3.5 and h[i] < 1.2 * c["h"]:
                    taken.setdefault(i, c["el"])
    return dict(elements=found, doubtful=doubt[:6], unexplained=[round(float(p[i]), 1) for i in range(len(p)) if i not in taken], charge=round(float(charge), 1), source=source, left=round(float(sum(h[i] ** .5 for i in range(len(p)) if i not in taken)), 3))
