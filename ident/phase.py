"""Name the phase of a powder pattern against a library of SIMULATED line lists: a fast search over peak positions and heights, then a full-pattern fit of the best few.

The search scores each structure like the band table in readout.py: strong calculated lines that are seen, strong observed peaks that are explained, both against
chance. A real cell differs from the library's by temperature and composition, so each structure may stretch by up to 1 %. Several structures of one phase
count as one answer. The library is computed; the patterns it is scored on are measured.
"""
import re
from functools import lru_cache

import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import crystal, xrd

LIBRARY = ROOT / "corpus/tables/xrd_library_SIMULATED.parquet"
TOL, STRETCH = .15, np.linspace(-.01, .01, 21)
CELL = .003              # typical relative difference between a sample's cell and the library's: temperature, composition, sample height
SEEN, OWN = .85, .85     # set by hand: share of strong calculated lines that are observed, share of strong observed peaks that belong to the phase
ANSWER = np.log(20)      # odds over the best other phase
MIN_EVIDENCE = np.log(1000)


COLUMNS = ["library_id", "source_id", "structure_basis", "phase", "formula", "elements", "space_group", "crystal_system", "volume", "two_theta", "intensity"]
SHORTLIST = 400          # structures that get the exact score after the fast pass


def composition(formula):
    """{element: atomic fraction} without hydrogen, which old structures often leave out."""
    def read(s):
        out, i = {}, 0
        for m in re.finditer(r"\(([^()]*)\)([\d.]*)|([A-Z][a-z]?)([\d.]*)", s):
            if m.group(3):
                out[m.group(3)] = out.get(m.group(3), 0) + float(m.group(4) or 1)
            else:
                for k, v in read(m.group(1)).items():
                    out[k] = out.get(k, 0) + v * float(m.group(2) or 1)
        return out
    c = {k: v for k, v in read(str(formula)).items() if k not in ("H", "D")}
    n = sum(c.values())
    return {k: v / n for k, v in c.items()} if n else {}


def same(a, b):
    """Two structures are one phase when the space group agrees and the compositions differ by less than a tenth of the atoms."""
    return a["space_group"] == b["space_group"] and .5 * sum(abs(a["comp"].get(k, 0) - b["comp"].get(k, 0)) for k in {*a["comp"], *b["comp"]}) < .1


class Library:
    """The big library as flat arrays, so that all structures are scored at once. leave_out: source ids whose structures are not used."""

    def __init__(self, path=LIBRARY, leave_out=()):
        # The polymer cells of huan_2016 are 10 to 17 % too dense, so their lines sit up to 3 degrees from the real ones and would only mislead.
        d = path if isinstance(path, pd.DataFrame) else pd.read_parquet(path, columns=COLUMNS)
        if not isinstance(path, pd.DataFrame):       # room-temperature polyethylene, whose published cell is right, unlike the computed polymers
            pe = next(q for q in xrd.lines() if q["phase"] == "PE")
            d = pd.concat([d, pd.DataFrame([dict(library_id=pe["id"], source_id="tashiro", structure_basis="measured", phase="PE", formula="CH2", elements="C H", space_group=62, crystal_system="orthorhombic", volume=pe["volume"],
                                                 two_theta=np.array(pe["two_theta"]), intensity=np.array(pe["intensity"]))])], ignore_index=True)
        d = d[~d.source_id.isin({"huan_2016", *leave_out})].reset_index(drop=True)
        t = [np.asarray(v, float) for v in d.two_theta]; i = [np.asarray(v, float) for v in d.intensity]
        k = [b > .04 * b.max() if len(b) else np.zeros(0, bool) for b in i]
        self.t = [a[m] for a, m in zip(t, k)]; self.i = [b[m] / b.max() if len(b) else b for b, m in zip(i, k)]
        self.info = d.drop(columns=["two_theta", "intensity"]).assign(comp=[composition(f) for f in d.formula]).to_dict("records")
        self.el = [set(str(e).split()) - {"H", "D"} for e in d.elements]
        n = np.array([len(a) for a in self.t])
        self.T, self.I, self.own = np.concatenate(self.t), np.concatenate(self.i).astype("f4"), np.repeat(np.arange(len(n)), n)
        self.S = np.log(np.sin(np.radians(self.T / 2)))
        self.N = len(n)

    def shortlist(self, T, lo, hi, keep=None, n=SHORTLIST):
        """The structures whose strong lines are best covered by observed peaks. The second half of the score, observed peaks explained, comes in the exact pass."""
        step, s0 = 1e-4, np.log(np.sin(np.radians(max(lo, 1) / 2))) - .02
        g = 2 * np.degrees(np.arcsin(np.clip(np.exp(s0 + step * np.arange(int((np.log(np.sin(np.radians(hi / 2))) + .02 - s0) / step) + 1)), 0, 1)))
        j = np.clip(np.searchsorted(T, g), 1, max(len(T) - 1, 1))
        near = np.minimum(np.abs(g - T[j - 1]), np.abs(g - T[min(len(T) - 1, 1) if len(T) == 1 else j])) < TOL
        k = (self.T > lo + .3) & (self.T < hi - .3)
        if keep is not None:
            k &= keep[self.own]
        own, S, I = self.own[k], self.S[k], self.I[k]
        top = np.zeros(self.N, "f4"); np.maximum.at(top, own, I)
        w = I / top[own]; m = w > .08
        own, S, v = own[m], S[m], np.sqrt(w[m])
        f = np.clip(2 * TOL * len(T) / (hi - lo), .01, .9)
        hit, miss = np.log(SEEN / f), np.log((1 - SEEN) / (1 - f))
        pos, best = (S - s0) / step, np.full(self.N, -np.inf)
        full = np.bincount(own, v, self.N)
        for e in STRETCH[::2]:
            a = near[np.clip((pos + np.log1p(e) * -1 / step).astype(int), 0, len(near) - 1)]
            best = np.maximum(best, miss * full + (hit - miss) * np.bincount(own, v * a, self.N) - .5 * (e / CELL) ** 2)
        best[full == 0] = -np.inf
        share = best / np.maximum(full, 1e-9)            # simple structures have few lines: also keep those whose lines are nearly all there
        o = np.unique(np.r_[np.argsort(-best)[:n], np.argsort(-np.where(full > 1.5, share, -np.inf))[:n]])
        return o[np.isfinite(best[o])]

    def search(self, T, h, lo, hi, elements=None, maybe=()):
        """[(log odds, index, stretch)] best first, and the number of structures that were allowed. maybe: elements a structure may hold but need not."""
        T, h = np.asarray(T, float), np.asarray(h, float)
        keep = None
        if elements is not None:
            e = {*elements, *maybe, "H", "D"}
            keep = np.array([q <= e for q in self.el])
        o = self.shortlist(T, lo, hi, keep)
        r = score(T, h, lo, hi, [(None, int(j), self.t[j], self.i[j]) for j in o]) if len(o) else []
        return [(L, j, e) for L, _, j, e in r], self.N if keep is None else int(keep.sum())


@lru_cache(1)
def library():
    """The big library, or None where the corpus has not been built."""
    return Library() if LIBRARY.exists() else None


def score(T, h, lo, hi, lib, noise=.03):
    """[(log odds, phase, id, stretch)] best first. T, h: observed peaks and heights; noise: smallest height the pattern could have shown."""
    span, h = hi - lo, np.clip(h, 0, None) / h.max()
    out = []
    for phase, sid, t, i in lib:
        s = np.sin(np.radians(t / 2))
        best = (-np.inf, 0.)
        for e in STRETCH:
            p = 2 * np.degrees(np.arcsin(np.clip(s / (1 + e), 0, 1)))
            k = (p > lo + .2) & (p < hi - .2)
            if not k.any():
                continue
            q, w = p[k], i[k] / i[k].max()
            q, w = q[w > max(.08, 2 * noise)], w[w > max(.08, 2 * noise)]
            d = np.abs(q[:, None] - T[None])
            f = np.clip(2 * TOL * len(T) / span, .01, .9); g = np.clip(2 * TOL * len(q) / span, .01, .9)
            a, b = d.min(1) < TOL, d.min(0) < TOL
            # a line counts for more the stronger it is; preferred orientation changes heights, so heights are used as weights only
            v, u = np.sqrt(w), np.sqrt(h)
            L = (v * np.where(a, np.log(SEEN / f), np.log((1 - SEEN) / (1 - f)))).sum() + (u * np.where(b, np.log(OWN / g), np.log((1 - OWN) / (1 - g)))).sum() - .5 * (e / CELL) ** 2
            if L > best[0]:
                best = (float(L), float(e))
        if np.isfinite(best[0]):
            out.append((best[0], phase, sid, best[1]))
    return sorted(out, key=lambda q: -q[0])


def observed(two_theta, counts):
    from scipy.ndimage import gaussian_filter1d
    x, y = np.asarray(two_theta, float), np.asarray(counts, float)
    o = np.argsort(x); x, y = x[o], y[o]
    g = np.arange(max(x[0], 5), min(x[-1], 90), .02)
    if len(g) < 500:
        return np.zeros(0), np.zeros(0), 5., 90.
    y = np.interp(g, x, y); y = y - min(y.min(), 0)
    t, h = xrd.peaks(g, gaussian_filter1d(y, 3))
    return (*(crystal.merge_doublets(t, h) if len(t) else (t, h)), g[0], g[-1])


def identify(two_theta, counts, lib, elements=None, maybe=(), systems=None):
    """two_theta in degrees for Cu K-alpha. elements: symbols known to be in the sample (from EDS or XRF, say); structures with any other element are left out.
    maybe: elements that may be there too, such as the light ones EDS does not see. systems: crystal systems seen by EBSD; they choose between phases that fit the pattern
    about equally well. When none of those has it, the list stays as it is and nothing is named."""
    T, h, lo, hi = observed(two_theta, counts)
    if len(T) < 1:
        return dict(answer="ABSTAIN", reason="no usable peak", candidates=[], possible=[])
    r, n = lib.search(T, h, lo, hi, elements, maybe)

    def best(allowed=None):
        top = []
        for L, j, e in r[:200]:
            q = lib.info[j]
            if (allowed is None or q["crystal_system"] in allowed) and not any(same(q, c["_"]) for c in top):
                top.append(dict(phase=q["phase"], formula=q["formula"], space_group=int(q["space_group"]), crystal_system=q["crystal_system"], reference=f"SIMULATED {q['library_id']}", structure=q["structure_basis"], log_odds=round(L, 2), stretch_percent=round(100 * e, 2), _=q))
            if len(top) == 10:
                break
        return top
    top = best()
    need = MIN_EVIDENCE + np.log(max(n, 1))              # the more structures are tried, the better a chance agreement gets
    ebsd = {}
    if systems and top:
        own = best(systems)
        if own and own[0]["log_odds"] >= need and top[0]["log_odds"] - own[0]["log_odds"] < ANSWER:
            top, ebsd = own, dict(ebsd="agrees: only phases with its crystal system are kept")
        else:
            ebsd = dict(ebsd=f"disagrees: no {' or '.join(sorted(systems))} phase fits the pattern as well as the best one, so the list was left as it is")
    second = max(top[1]["log_odds"] if len(top) > 1 else 0., 0.)
    enough = bool(top) and top[0]["log_odds"] >= need
    ok = enough and top[0]["log_odds"] - second >= ANSWER
    # Line positions hardly change when one metal replaces another in the same structure, so a compound is named only when the elements are known and all in it.
    absent = sorted(set(elements or ()) - {"H", "D"} - set(top[0]["_"]["comp"])) if top else []
    why = "" if ok else "too few lines agree" if not enough else "another phase fits almost as well"
    if ok and elements is None:
        ok, why = False, "the structure type fits, but compounds of one type look alike: give the elements, from EDS or XRF"
    elif ok and absent:
        ok, why = False, f"the best phase holds no {', '.join(absent)}, so it is not the whole sample"
    elif ok and ebsd and not ebsd["ebsd"].startswith("agrees"):
        ok, why = False, "the pattern and the EBSD crystal system contradict each other: repeat one of them"
    near = [c["formula"] for c in top if c["log_odds"] >= need and top[0]["log_odds"] - c["log_odds"] < ANSWER]
    for c in top:
        c.pop("_")
    return dict(answer=top[0]["phase"] if ok else "ABSTAIN", reason=why, possible=near, candidates=top, structures_tried=n, **ebsd,
                note="References are SIMULATED. The limits were set by hand, so there is no probability.")
