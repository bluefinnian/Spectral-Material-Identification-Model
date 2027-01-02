"""Metal phases that the free cell of ident/alloy.py has no simple structure for. Each needs the elements (from EDS, XRF, emission or XPS).

martensite   titanium quenched with a few per cent of niobium, molybdenum or tantalum turns into an orthorhombic crystal, between the hexagonal and the cubic form; hardened steel with much carbon
             is bcc iron stretched along one axis. Both are fitted with a free cell beside the simple structures and have to win by CLEAR.
omega        a brittle phase that grows inside cubic titanium and zirconium. Its cell is tied to the cubic one (a = sqrt 2 a, c = sqrt 3 / 2 a), so the lines it adds are known beforehand.
compound     an alloy that is mostly one compound (titanium aluminide, sigma, Laves phases). The whole pattern is searched in the library of SIMULATED patterns.
"""
import itertools, re

import numpy as np

CLEAR = 3.                    # log odds over the best set of simple structures. Chosen on ti24nb_quench, ti2448_stress, ti_nb_cool and the older titanium patterns
FAINT = .002                  # height from which a line of omega counts
ODDS = 4.                     # log odds for omega
NAMES = {"orth": "orthorhombic titanium martensite", "tetra": "tetragonal martensite (carbon-rich iron)"}


def martensite(P, lam, elements, best, done=False):
    """None, or dict(name, a, b, c, lines, share, ...). best: log odds of the simple structures; done: one of them explains every peak, so nothing is left to find."""
    from . import alloy
    e = set(elements)
    kind = "orth" if e & {"Ti"} else "tetra" if e & {"Fe"} else None
    if not kind or len(P["T"]) < 4 or done:
        return None
    s = [r for r in alloy.solve(P, lam, elements=frozenset(elements), extra=kind) if any(p[0] == kind for p in r[2])]
    if not s or s[0][0] - best < CLEAR:
        return None
    z, fit = alloy.refine(P, lam, s[0][1], s[0][2]); f = next(q for q in fit if q["structure"] == kind)
    if f["lines"] < alloy.NEED[kind] or sum(q["share"] for q in fit) < .6:
        return None
    out = dict(name=NAMES[kind], kind="martensite", lines=f["lines"], share=round(f["share"], 2), margin=round(float(s[0][0] - best), 1), beside=[q["structure"] for q in fit if q is not f and q["share"] > .05])
    if kind == "orth":
        return out | dict(a=f["a"], b=f["c"], c=round(4.687 - .19 * (f["a"] - 2.964), 3))
    r = f["c"] / f["a"]
    return out | dict(a=f["a"], c=f["c"], carbon=round((r - 1) / .045, 2))      # c/a = 1 + 0.045 x wt % carbon


def _omega_lines():
    """[(d over the cubic a, relative height)] of the lines omega has to itself. Atoms at 0 0 0 and 1/3 2/3 1/2, 2/3 1/3 1/2."""
    a, c = np.sqrt(2), np.sqrt(3) / 2; acc = {}
    for h, k, l in itertools.product(range(-4, 5), repeat=3):
        q = 4 / 3 * (h * h + h * k + k * k) / a ** 2 + (l / c) ** 2
        F = 1 + 2 * np.cos(2 * np.pi * (h + 2 * k) / 3) * (-1) ** l
        if 0 < q < 8 and F * F > 1e-6:
            acc[round(q, 5)] = acc.get(round(q, 5), 0) + F * F / q * np.exp(-.17 * q)
    top = max(acc.values()); cubic = np.arange(2, 20, 2)
    return [(1 / np.sqrt(q), v / top) for q, v in sorted(acc.items()) if v > .03 * top and np.abs(np.sqrt(q / cubic) - 1).min() > .012]


OMEGA = _omega_lines()


def omega(P, a, others, lam, shift):
    """None, or dict. P: peaks down to FAINT; a: cell of the cubic phase; others: every simple phase in the fit, whose lines are taken out first."""
    from . import alloy
    T, h = P["T"], P["h"]; scale = min(lam / 1.5418, 1); tol = np.clip(.3 * P["w"], .1 * scale, .3 * scale + .03)
    known = np.concatenate([(t := alloy.angle(alloy.spacing(f["structure"], f["a"], f["c"]), lam, shift))[np.isfinite(t)] for f in others]); free = np.abs(T[:, None] - known[None]).min(1) > 1.5 * tol
    T, h, tol = T[free], h[free], tol[free]
    d = np.array([q for q, _ in OMEGA]) * a; best = None
    if not len(T):
        return None
    for e in np.linspace(-.006, .006, 7):                 # the cell may miss the ideal one by half a per cent
        t = alloy.angle(d * (1 + e), lam, shift); k = np.isfinite(t) & (t > P["lo"] + .3 * scale) & (t < P["hi"] - .3 * scale)
        if k.sum() < 3:
            continue
        gap = np.abs(t[k][:, None] - T[None]); j = gap.argmin(1); hit = gap[np.arange(len(j)), j] < tol[j]
        p = min(2 * tol.mean() * len(T) / (P["hi"] - P["lo"]), .6)
        L = float(np.where(hit, np.log(.6 / p), np.log(.4 / (1 - p))).sum()) - .5 * (e / .003) ** 2
        if best is None or L > best[0]:
            best = L, hit.sum(), sorted({round(float(T[i]), 2) for i in j[hit]}), float(h[np.unique(j[hit])].sum()) if hit.any() else 0., d[k][hit][:1]
    if best is None or best[0] < ODDS or len(best[2]) < 3:
        return None
    return dict(name="omega", kind="omega", lines=len(best[2]), at=best[2], a=round(a * 2 ** .5, 3), c=round(a * .75 ** .5, 3), log_odds=round(best[0], 1))


NEW = .15                     # share of the peak height a compound must explain that the simple structures don't


def compound(P, out, lam, elements, library):
    """None, or dict. The best match of the whole pattern in the library, if it is a compound, beats everything else there by the usual odds and explains peaks the free cells leave over.
    Where the simple structures gave no single clean answer, a compound beside one cubic phase is tried as well."""
    if library is None or len(set(elements)) < 2 or len(P["T"]) < 5:
        return None
    q = _match(P, out, [], out["phases"], lam, elements, library)
    cubic = [f for f in out["phases"] if f["structure"] in ("fcc", "bcc", "B2") and f["lines"] > 1]      # an ordered cubic alloy such as FeNi must not stand in for a second cubic phase
    for f in cubic if not q and (out["answer"] == "ABSTAIN" or len(out["phases"]) > 1) else []:
        if (q := _match(P, out, [f], cubic, lam, elements, library)):
            return q | dict(beside=[f["structure"]])
    return q


def _match(P, out, taken, simple, lam, elements, library):
    """taken: phases whose peaks need no explaining; simple: phases whose peaks the compound gets no credit for."""
    from . import alloy, phase as ph
    T, h, tol = P["T"], P["h"].copy(), np.clip(.35 * P["w"], .13, .6)
    def covers(phases):
        k = np.zeros(len(T), bool)
        for f in phases:
            t = alloy.angle(alloy.spacing(f["structure"], f["a"], f["c"]), lam, out["shift"]); t = t[np.isfinite(t)]; k |= np.abs(T[:, None] - t[None]).min(1) < tol if len(t) else False
        return k
    h[covers(taken)] = 0
    if (h > 0).sum() < 4:
        return None
    cu = lambda t: 2 * np.degrees(np.arcsin(np.clip(np.sin(np.radians(t / 2)) * 1.5418 / lam, 0, 1)))
    r, n = library.search(cu(T), h, max(cu(P["lo"]), 5), min(cu(P["hi"]), 90), set(elements))
    r = [(L, library.info[j], j, e) for L, j, e in r if library.info[j]["comp"]]
    real = [v for v in r if len(v[1]["comp"]) > 1 and not re.search(r"[HD](?![a-z])", v[1]["formula"]) and min(v[1]["comp"].values()) > .04]
    if not real:
        return None
    L, q, j, e = real[0]
    line = 2 * np.degrees(np.arcsin(np.clip(np.sin(np.radians(library.t[j] / 2)) / (1 + e) * lam / 1.5418, 0, 1)))[library.i[j] > .02 * library.i[j].max()]
    mine = np.abs(T[:, None] - line[None]).min(1) < tol; H = P["h"]
    new, share = (float(H[k].sum() / H.sum()) for k in (mine & ~covers(simple), mine))
    other = max([x for x, o, *_ in r if not ph.same(q, o)], default=-np.inf)
    if L < max(np.log(max(n, 1)), ph.MIN_EVIDENCE) or L - other < ph.ANSWER or new < NEW:
        return None
    return dict(name=re.sub(r"\d+\.\d+", lambda v: f"{float(v[0]):.1f}".removesuffix(".0"), q["formula"]), kind="compound", phase=q["phase"], structure=q["structure_basis"], space_group=int(q["space_group"]), reference=f"SIMULATED {q['library_id']}", log_odds=round(float(L), 1), margin=round(float(min(L - other, 99)), 1), share=round(share, 2), new=round(new, 2))


def find(x, y, lam, probe, P, out, best, elements, library):
    """Every phase of this file that a pattern shows, the main one first. out: what alloy.identify found; best: log odds of its simple structures."""
    from . import alloy
    if not elements:
        return []
    found = [q for q in (martensite(P, lam, elements, best, len(out["phases"]) == 1 and out["explained"] > .97), compound(P, out, lam, elements, library)) if q]
    found = sorted(found, key=lambda q: -q["share"])[:1]
    if {"Ti", "Zr", "Hf"} & set(elements) and (c := [f for f in out["phases"] if f["structure"] in ("bcc", "B2") and f["lines"] > 1]) and not any(q["kind"] == "martensite" for q in found):
        o = omega(alloy.peaks(x, y, lam, probe, FAINT), c[0]["a"], out["phases"], lam, out["shift"])
        found += [o] if o else []
    return found


def text(q):
    """One line for a person."""
    beside = f", beside {' and '.join(q['beside'])}" if q.get("beside") else ""
    if q["kind"] == "omega":
        return f"omega, a brittle phase inside the cubic metal: {q['lines']} of its own lines, a = {q['a']:.3f} A, c = {q['c']:.3f} A"
    if q["kind"] == "compound":
        return f"compound {q['name']}{beside}: covers {100 * q['share']:.0f} % of the peak height, against {q['reference']}"
    return f"{q['name']}{beside}: " + ", ".join(f"{k} = {q[k]:.3f} A" for k in "abc" if k in q) + (f", about {q['carbon']:.1f} wt % carbon" if "carbon" in q else "")
