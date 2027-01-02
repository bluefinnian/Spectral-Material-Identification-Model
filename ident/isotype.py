"""An educated guess for a crystal whose structure is in no list: which known structure type would give this powder pattern if the elements of the sample took the places of related ones.

Isostructural compounds have the same lines, moved by the size of the atoms. So the search of ident/phase.py is repeated with three changes: a structure may hold other elements than the sample, as
long as each can stand for one of the sample's (an oxide stays an oxide, a metal is replaced by a chemically similar one); the cell may differ by up to 5 %; and each axis is then fitted
on its own, as far as the symmetry allows. The answer is a structure type with the sample's elements put in: a hypothesis, never a name. Needs the elements. python -m ident.isotype scores it.
"""
import itertools, re, sys, zlib
from functools import lru_cache

import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import phase
from .xrd import LAM

WIDE, SD = np.linspace(-.05, .05, 41), .02      # change of the cell, and how large it usually is
KEEP, TIGHT = 250, .12                          # structures whose cell is fitted; degrees a fitted line may be off
COST, CHARGE, AMOUNT = 8., 20., 60.              # log odds lost per unit of chemical unlikeness, of charge left over per atom, and of mean squared log ratio to the measured amounts; set on opXRD's patterns
FAR = .35                                       # a structure whose proportions are further than this from the measured amounts isn't tried
SAME_KIND = [{"O"}, {"F"}, {"Cl", "Br", "I"}, {"S", "Se", "Te"}, {"N"}, {"C"}, {"B"}, {"P", "As", "Sb", "Bi"}]


@lru_cache(None)
def unlike(a, b):
    """0 for the same element, 1 or more for elements that seldom replace each other, None when they never do."""
    from pymatgen.core import Element
    if a == b:
        return 0.
    for s in SAME_KIND[:7]:
        if (a in s) != (b in s):
            return None
    x, y = Element(a), Element(b)
    r = lambda e: float(e.average_ionic_radius or e.atomic_radius or 1.)
    share = bool(set(x.common_oxidation_states) & set(y.common_oxidation_states))
    return .2 + 2. * abs(np.log(r(x) / r(y))) + (0 if share else .6) + (0 if x.block == y.block else .3)


def swap(have, want):
    """(cost, {element of the structure: element of the sample}) of the best one-to-one replacement, or None."""
    have, want = sorted(have), sorted(want)
    if len(have) != len(want) or len(have) > 5:
        return None
    best = None
    for p in itertools.permutations(want):
        c = [unlike(a, b) for a, b in zip(have, p)]
        if None not in c and (best is None or sum(c) < best[0]):
            best = (sum(c), dict(zip(have, p)))
    return best


STATES = {"O": (-2,), "F": (-1,), "Cl": (-1,), "Br": (-1,), "I": (-1,), "S": (-2, 6, 4), "Se": (-2, 4, 6), "Te": (-2, 4, 6), "N": (-3, 5), "C": (4, -4), "H": (1,), "P": (5, -3, 3), "As": (5, 3, -3), "Sb": (3, 5, -3), "Bi": (3, 5, -3), "B": (3,), "Si": (4, -4), "Ge": (4,)}


@lru_cache(None)
def charge(parts):
    """Smallest charge per atom that usual oxidation states leave over, at most .5. parts: ((element, share of the atoms), ...). Metals and alloys count as balanced, and a metal may sit between two of its states."""
    from pymatgen.core import Element
    if not {e for e, _ in parts} & {"O", "F", "Cl", "Br", "I", "S", "Se", "Te", "N"}:
        return 0.
    ways = []
    for e, v in parts:
        o = STATES.get(e) or tuple(sorted({*Element(e).common_oxidation_states, *[x for x in Element(e).icsd_oxidation_states if x > 0]})) or (0,)
        ways.append([(v * a, v * b) for a, b in zip(o, o[1:]) if a * b > 0] + [(v * a, v * a) for a in o])
    best = .5
    for p in itertools.product(*ways):
        lo, hi = sum(a for a, _ in p), sum(b for _, b in p); best = min(best, 0. if lo * hi <= 0 or min(abs(lo), abs(hi)) < .02 else min(abs(lo), abs(hi)))
    return best


def atoms(weights):
    """Weight per cent -> atoms, in any unit."""
    from pymatgen.core import Element
    return {e: v / float(Element(e).atomic_mass) for e, v in weights.items() if v > 0}


def far(comp, amounts):
    """Mean squared log ratio between a structure's proportions and measured ones, over the elements that were measured, at most 1. amounts: atoms, in any unit."""
    k = [e for e in amounts if e not in ("H", "D") and amounts[e] > 0]
    if len(k) < 2:
        return 0.
    a, b = np.array([comp.get(e, 0) + 1e-4 for e in k]), np.array([amounts[e] for e in k], float)
    return float(min(((np.log(a / a.sum()) - np.log(b / b.sum())) ** 2).mean(), 1.))


@lru_cache(1)
def cells():
    """hkl and cell of every library structure, by library id."""
    import pyarrow.parquet as pq
    t = pq.read_table(phase.LIBRARY, columns=["library_id", "hkl", "a", "b", "c", "alpha", "beta", "gamma", "two_theta", "intensity"])
    return t, {k: i for i, k in enumerate(t.column("library_id").to_pylist())}


def _hkl(words):
    v = [[int(a) for a in re.findall(r"-?\d+", w)] for w in words]
    return np.array([w if len(w) == 3 else [w[0], w[1], w[3]] for w in v], float)


def design(H, cell, system):
    """Columns whose sum is 1/d^2 for the library's own cell; each may grow or shrink separately without breaking the symmetry."""
    a, b, c, al, be, ga = cell
    ca, cb, cg = np.cos(np.radians([al, be, ga]))
    G = np.linalg.inv(np.array([[a * a, a * b * cg, a * c * cb], [a * b * cg, b * b, b * c * ca], [a * c * cb, b * c * ca, c * c]]))
    h, k, l = H.T
    parts = [h * h * G[0, 0], k * k * G[1, 1], l * l * G[2, 2], 2 * h * k * G[0, 1], 2 * h * l * G[0, 2], 2 * k * l * G[1, 2]]
    near = lambda x, y: abs(x / y - 1) < 2e-3
    if system == "cubic" or (near(a, b) and near(b, c) and abs(al - 90) > .1):
        g = [sum(parts)]                    # one axis length; a rhombohedral cell keeps its angle
    elif near(a, b):
        g = [parts[0] + parts[1] + parts[3], parts[2] + parts[4] + parts[5]]
    elif near(b, c):
        g = [parts[1] + parts[2] + parts[5], parts[0] + parts[3] + parts[4]]
    elif near(a, c):
        g = [parts[0] + parts[2] + parts[4], parts[1] + parts[3] + parts[5]]
    else:
        g = [parts[0], parts[1], parts[2], sum(parts[3:])]
    return np.stack([x for x in g if np.abs(x).max() > 1e-9], 1)


def shortlist(lib, T, lo, hi, allowed, n=KEEP):
    """lib.shortlist with a wide change of the cell and no gift for an unchanged one."""
    step, s0 = 2e-4, np.log(np.sin(np.radians(max(lo, 1) / 2))) - .07
    g = 2 * np.degrees(np.arcsin(np.clip(np.exp(s0 + step * np.arange(int((np.log(np.sin(np.radians(hi / 2))) + .07 - s0) / step) + 1)), 0, 1)))
    j = np.clip(np.searchsorted(T, g), 1, max(len(T) - 1, 1)); tol = .2
    near = np.minimum(np.abs(g - T[j - 1]), np.abs(g - T[min(len(T) - 1, 1) if len(T) == 1 else j])) < tol
    k = allowed[lib.own] & (lib.T > lo + .5) & (lib.T < hi - .5) & (lib.I > .08)
    own, S, I = lib.own[k], lib.S[k], np.sqrt(lib.I[k])
    if not len(own):
        return []
    f = np.clip(2 * tol * len(T) / (hi - lo), .01, .9); hit, miss = np.log(.85 / f), np.log(.15 / (1 - f))
    ids, own = np.unique(own, return_inverse=True); full = np.bincount(own, I); pos = (S - s0) / step
    best, at = np.full(len(ids), -np.inf), np.zeros(len(ids))
    for e in WIDE:
        v = miss * full + (hit - miss) * np.bincount(own, I * near[np.clip((pos - np.log1p(e) / step).astype(int), 0, len(near) - 1)], len(ids)) - .5 * (e / SD) ** 2
        b = v > best; best[b], at[b] = v[b], e
    share = best / np.maximum(full, 1.5)
    o = np.unique(np.r_[np.argsort(-best)[:n], np.argsort(-share)[:n // 2]])
    return [(int(ids[i]), float(at[i])) for i in o]


def fit(T, h, lo, hi, lib_id, system, start):
    """(log odds, cell change per free axis) after fitting the axes to the lines."""
    t, where = cells(); i = where[lib_id]
    H = t.column("hkl")[i].as_py(); w = np.array(t.column("intensity")[i].as_py(), float); th = np.array(t.column("two_theta")[i].as_py(), float)
    k = (w > .05 * w.max()) & (th < 100)
    H, w = _hkl([a for a, b in zip(H, k) if b]), w[k] / w.max()
    D = design(H, [t.column(c)[i].as_py() for c in ("a", "b", "c", "alpha", "beta", "gamma")], system)
    x, Q = np.full(D.shape[1], 1 / (1 + start) ** 2), (2 * np.sin(np.radians(T / 2)) / LAM) ** 2
    two = lambda x: 2 * np.degrees(np.arcsin(np.clip(np.sqrt(np.clip(D @ x, 0, None)) * LAM / 2, 0, 1)))
    for tol in (.5, .35, .25, .2, .15):
        p = two(x); d = np.abs(p[:, None] - T[None]); j = d.argmin(1); m = (d.min(1) < tol) & (p > lo) & (p < hi)
        if m.sum() < D.shape[1] + 1:
            break
        v = np.sqrt(w[m]) / (D[m].sum(1) + 1e-9)
        pull = .3 * np.eye(D.shape[1])                       # holds an axis that few lines speak about near the common change
        x = np.linalg.lstsq(np.r_[D[m] * v[:, None], pull], np.r_[Q[j[m]] * v, .3 * np.full(D.shape[1], x.mean())], rcond=None)[0]
    change = 1 / np.sqrt(np.clip(x, .5, 2)) - 1
    if np.abs(change).max() > .08:
        return -np.inf, change
    p = two(x); k = (p > lo + .2) & (p < hi - .2) & (w > .08)
    if k.sum() < 2:
        return -np.inf, change
    p, w = p[k], w[k]; span = hi - lo; d = np.abs(p[:, None] - T[None])
    f, g = np.clip(2 * TIGHT * len(T) / span, .01, .9), np.clip(2 * TIGHT * len(p) / span, .01, .9)
    a, b, v, u = d.min(1) < TIGHT, d.min(0) < TIGHT, np.sqrt(w), np.sqrt(h / h.max())
    L = (v * np.where(a, np.log(.85 / f), np.log(.15 / (1 - f)))).sum() + (u * np.where(b, np.log(.85 / g), np.log(.15 / (1 - g)))).sum()
    return L - 2. * D.shape[1] - .5 * (change.mean() / SD) ** 2 - .5 * ((change - change.mean()) / .015 @ (change - change.mean()) / .015), change


def anonymous(comp):
    return np.sort(np.array(list(comp.values())))[::-1]


def kind(a, b):
    """Two structures are of one type here when space group and proportions agree."""
    x, y = anonymous(a["comp"]), anonymous(b["comp"])
    return int(a["space_group"]) == int(b["space_group"]) and len(x) == len(y) and np.abs(x - y).max() < .04


def guess(two_theta, counts, elements, lib, leave_out=None, top=5, amounts=None):
    """Structure types for a pattern (copper wavelength) with these elements. leave_out: mask of structures not to use. amounts: {element: atoms}, as measured."""
    T, h, lo, hi = phase.observed(two_theta, counts); E = {*elements} - {"H", "D"}
    if len(T) < 4 or not E:
        return []
    seen = {}
    for e in {frozenset(q) for q in lib.el}:
        if len(e) == len(E) and (s := swap(e, E)) is not None:
            seen[e] = s
    ok = np.array([frozenset(q) in seen for q in lib.el])
    if leave_out is not None:
        ok &= ~leave_out
    put_in = lambda j: {seen[frozenset(lib.el[j])][1].get(e, e): v for e, v in lib.info[j]["comp"].items()}
    if amounts:
        k = np.flatnonzero(ok); ok[k] = [far(put_in(j), amounts) < FAR for j in k]
    out = []
    for j, e in shortlist(lib, T, lo, hi, ok):
        q = lib.info[j]
        if q["library_id"] not in cells()[1]:
            continue
        L, change = fit(T, h, lo, hi, q["library_id"], q["crystal_system"], e)
        cost, put = seen[frozenset(lib.el[j])]
        c = put_in(j); L -= COST * cost + CHARGE * charge(tuple(sorted((a, round(b, 4)) for a, b in c.items()))) + (AMOUNT * far(c, amounts) if amounts else 0)
        out.append((L, j, change, put))
    out.sort(key=lambda r: -r[0]); show = []
    for L, j, change, put in out:
        q = lib.info[j]
        if np.isfinite(L) and not any(kind(q, c["_"]) for c in show):
            show.append(dict(formula=re.sub(r"[A-Z][a-z]?", lambda m: put.get(m[0], m[0]), q["formula"]), like=q["phase"], like_formula=q["formula"], space_group=int(q["space_group"]), crystal_system=q["crystal_system"],
                             cell_change=[round(100 * float(c), 1) for c in change], log_odds=round(L, 1), reference=f"SIMULATED {q['library_id']}", _=q))
        if len(show) == top:
            break
    return show


LIKELY = (15., 7.)        # log odds, and lead over the next structure type, from which a guess is called likely; set on opXRD's patterns


def stated(g):
    return bool(g) and g[0]["log_odds"] >= LIKELY[0] and (len(g) == 1 or g[0]["log_odds"] - g[1]["log_odds"] >= LIKELY[1])


NON_METAL = {"C", "H", "N", "O", "S", "P", "F", "Cl", "Br", "I", "D", "Se"}


def cases(which):
    """Measured patterns of materials whose real structure is in the library, one per material. dev: opXRD and two small sets. minerals: the Paris museum's set. new: data/outside_final.csv."""
    from . import powder
    t = powder.records(); powder.LIB = lib = phase.Library(leave_out=("opxrd",)); names = {}
    for j, q in enumerate(lib.info):
        names.setdefault(str(q["phase"]).lower(), []).append(j)
    final = set(pd.read_csv(ROOT / "data/outside_final.csv").material_label)
    if which == "dev":
        t = t[t.source_id.isin(["opxrd", "seidb", "pmc_10113222"]) & (t.part != "test") & ~t.material_label.isin(final)]
    else:
        t = t[t.material_label.isin(final)] if which == "new" else t[t.source_id == "mnhn"]
    t = t.copy()
    if which == "new":
        t["material_raw"] = [c.get("formula") or r for c, r in zip(t.cond, t.material_raw)]
    t["true"] = [powder.truth(r, names) for r in t.itertuples()]
    print(which, len(t), "patterns,", int(t.true.isna().sum()), "without a structure to compare with:", sorted(set(t.material_raw[t.true.isna()].astype(str)))[:20])
    t = t[t.true.notna()].copy()
    t["el"] = [set(lib.el[r[0]]) for r in t.true]
    organic = lambda e: "C" in e and len(e & {"N", "O", "S"}) > 0 and not e - NON_METAL
    t = t[[len(e) <= 4 and (bool(e - NON_METAL) or e == {"Se"}) and not organic(e) for e in t.el]]
    return t.drop_duplicates("material_label" if which == "new" else "material_raw").drop(columns="cond"), lib


NOISE = .1          # relative error put on the ideal amounts in the test, about what EDS without standards gives


def score_one(r):
    from . import powder
    lib, el = LIB, sorted(r["el"]); own = [lib.info[j] for j in r["true"]]; o = own[0]["comp"]
    out = np.array([q["comp"].keys() == o.keys() and max(abs(q["comp"][k] - o[k]) for k in o) < .06 for q in lib.info])        # every structure of this substance, in any form
    x, k = powder.to_copper(r["axis"], r["lam"]); x, y = x[k], np.asarray(r["values"], float)[k]; row = dict(material=r["material_raw"], label=r["material_label"], source=r["source_id"])
    rng = np.random.default_rng(zlib.crc32(str(r["material_raw"]).encode())); amounts = {e: v * np.exp(NOISE * rng.standard_normal()) for e, v in o.items() if e not in ("H", "D")}
    for to, a in (("", None), ("_amounts", amounts)):
        g = guess(x, y, el, lib, out, amounts=a); hit = [any(kind(c["_"], q) for q in own) for c in g]
        row.update({"rank" + to: hit.index(True) + 1 if any(hit) else 0, "system" + to: bool(g) and g[0]["crystal_system"] in {q["crystal_system"] for q in own}, "likely" + to: stated(g), "guess" + to: g[0]["formula"] if g else "", "like" + to: g[0]["like_formula"] if g else "",
                    "space_group" + to: g[0]["space_group"] if g else 0, "log_odds" + to: g[0]["log_odds"] if g else np.nan, "lead" + to: round(g[0]["log_odds"] - g[1]["log_odds"], 1) if len(g) > 1 else np.nan})
    near = [j for j, m in enumerate(phase.identify(x, y, KEPT(out), el)["candidates"][:5]) if any(kind(dict(comp=phase.composition(m["formula"]), space_group=m["space_group"]), q) for q in own)]
    return dict(row, plain_rank=near[0] + 1 if near else 0)


class KEPT:
    """The library without some structures, for the plain search it is compared with."""

    def __init__(self, out):
        self.out = out

    def __getattr__(self, n):
        return getattr(LIB, n)

    def search(self, T, h, lo, hi, elements=None, maybe=()):
        r, n = LIB.search(T, h, lo, hi, elements, maybe)
        return [a for a in r if not self.out[a[1]]], n


def main(which):
    global LIB
    from multiprocessing import Pool
    c, LIB = cases(which); cells()
    with Pool(4) as p:
        d = pd.DataFrame(p.map(score_one, c.to_dict("records"), chunksize=2))
    d.to_csv(ROOT / f"results/outside_crystals_{which}.csv", index=False)
    s = []
    for what, to in (("elements", ""), ("elements and amounts", "_amounts")):
        k, r = d["likely" + to], d["rank" + to]
        s.append(dict(set=which, known=what, materials=len(d), right_type_first=round((r == 1).mean(), 3), in_five=round((r > 0).mean(), 3), crystal_system=round(d["system" + to].mean(), 3), plain_search_first=round((d.plain_rank == 1).mean(), 3),
                      called_likely=int(k.sum()), likely_right=int((r[k] == 1).sum()), likely_system_right=int(d["system" + to][k].sum())))
    s = pd.DataFrame(s)
    print(d.to_string()); print(s.to_string())
    return s


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dev")
