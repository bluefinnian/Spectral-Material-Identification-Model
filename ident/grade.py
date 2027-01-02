"""Alloy grades from a measured composition, and compositions from emission spectra of one instrument.

grades(composition): the grades of data/alloys.csv whose limits hold the composition, nearest first. Several grades can fit; a composition near a border fits both.
verdict(composition): "fits" (every element inside the limits, give or take the measuring error), "close to" (nearest grade, but outside its limits) or "none".
Emission: a ridge regression on the spectrum of certified samples. It holds for the instrument and the alloy group it was taught on, as every emission spectrometer is calibrated.
"""
import re
from functools import lru_cache
from math import erf, exp, log

import numpy as np, pandas as pd

from agents.harvest import ROOT

phi = lambda x: .5 * (1 + erf(x / 2 ** .5))
MINOR = {"P", "S", "N", "C", "B", "O", "H"}      # rarely measured by X-ray methods: a missing value says nothing


# What an element the sheet doesn't mention may reach: steel standards leave these residuals open, scrap brings them in. For steel these are the contents from which EN 10020 calls a steel alloyed;
# the others are our own allowance.
RESIDUAL = {"steel": dict(Si=.6, Cu=.4, Ni=.3, Cr=.3, Mo=.08, V=.1, W=.3, Co=.3), "tool steel": dict(Cu=.4, Ni=.3, Mo=.1, W=.3, Co=.3), "stainless": dict(Cu=.75, Mo=.75, Co=.5, Ni=.75, W=.2, V=.2),
            "grey iron": dict(Cu=.8, Ni=.3, Cr=.3), "ductile iron": dict(Mn=.8, Cu=.8, Ni=.3)}
IRON = "a cast iron: the composition can't tell grey, ductile and compacted iron apart, the shape of the graphite does; most of their grades have no published composition limits and can't be listed"


MORE = ("data/alloys_steel.csv", "data/raw/alloys_restricted.csv")      # the second one is copyrighted: git-ignored, used only where it has been made (agents/more_grades.py)
WORD = {"Al": "aluminium", "steel": "steel", "copper": "copper"}


def plain(name):
    """A grade's name without its issuer and punctuation: "AISI 304 L" and "304L", "SAE 4140" and "4140" are one name."""
    s = re.sub(r"\((?:R|S|H)\)", "", name); s = re.sub(r"^(AISI|SAE|DIN|Titanium|Alloy|ALLOY|EN(?= 1\.))\s+", "", s)
    return re.sub(r"(?<=\d)/(?=\d)|[\s\-]", "", s).upper().replace("TIGRADE", "GRADE")


@lru_cache(4)
def table(more=False):
    """more: False for the hand-checked grades alone, "public" with the openly licensed steel list, True with the copyrighted lists too, where they have been made.
    {grade: dict(family, limits, balance, common, same)}. The hand-checked table comes first; a grade of the longer lists is added when its name isn't there yet. `common` marks the hand-checked ones,
    which were chosen because they are the grades in everyday use."""
    out = {}; have = {}
    for path in ("data/alloys.csv", *(MORE[:1] if more == "public" else MORE if more else ())):
        if not (ROOT / path).exists():
            continue
        d = pd.read_csv(ROOT / path, dtype={"grade": str})
        for g, q in d[d.basis != "no published limits"].groupby("grade", sort=False):          # those would fit anything
            fam = q.family.iloc[0]; names = {plain(n) for n in g.split(" / ")}; kind = "steel" if "steel" in fam or fam == "stainless" else fam
            same = str(q.same_as.iloc[0]) if "same_as" in q and q.same_as.iloc[0] == q.same_as.iloc[0] else ""
            old = next((have[kind, n] for n in names if (kind, n) in have), None)
            if old:
                out[old]["same"] = out[old]["same"] or same; continue
            name = f"{WORD.get(fam, fam)} {g}" if g in out else g
            have.update({(kind, n): name for n in names})
            out[name] = dict(family=fam, limits={r.element: (r.min_wt_pct, r.max_wt_pct) for r in q.itertuples() if r.min_wt_pct == r.min_wt_pct}, balance=next((r.element for r in q.itertuples() if r.basis == "balance"), None),
                             common=path == "data/alloys.csv", same=same, inactive=same == "inactive")
    return out


def allowed(t, e):
    """(low, high) in wt % that grade t allows for element e."""
    return t["limits"].get(e, (0, RESIDUAL.get(t["family"], {}).get(e, .05 if e in MINOR else .15)))


def misfit(comp, t, tol, unseen=MINOR):
    s = 0.
    for e in {*comp, *t["limits"]}:
        v = comp.get(e)
        if v is None and e in unseen or e == t["balance"]:
            continue
        v = v or 0.; lo, hi = allowed(t, e)
        s += (max(lo - v, v - hi, 0) / tol(e, max(v, lo))) ** 2
    return float(np.sqrt(s))


def outside(comp, t, tol, unseen=MINOR):
    """The elements that keep a composition out of a grade, worst first: "W 0.8, its sheet names none", "Mo 5.45, limit 4"."""
    out = []
    for e in {*comp, *t["limits"]}:
        v = comp.get(e)
        if v is None and e in unseen or e == t["balance"]:
            continue
        v = v or 0.; lo, hi = allowed(t, e); k = max(lo - v, v - hi, 0) / tol(e, max(v, lo))
        if k > .5:
            out.append((k, f"{e} {v:.3g}, " + ("its sheet names none" if e not in t["limits"] else f"at least {lo:g} needed" if v < lo else f"limit {hi:g}")))
    return [s for _, s in sorted(out, reverse=True)]


def grades(comp, rel=.08, floor=.1, top=8, out_of=3., leave_out=(), tol=None, unseen=MINOR, more=False):
    """[(grade, misfit)]: misfit is the root sum square of how far each element lies outside the limits, in units of the measuring error (rel x value + floor, in wt %, or tol(element, value)).
    0 = inside every limit. Elements the grade's sheet doesn't list may reach 0.15 %, more for the usual residuals of steel."""
    tol = tol or (lambda e, v: rel * v + floor)
    res = [(g, round(misfit(comp, t, tol, unseen), 2)) for g, t in table(more).items() if g not in leave_out]
    return [r for r in sorted(res, key=lambda r: r[1]) if r[1] < out_of][:top]


def verdict(comp, **kw):
    """dict(answer, grades, note). "fits": misfit up to 1, that is within the measuring error. Several grades may fit, and all are listed. "close to": the nearest grade only, not a name for the sample."""
    r = grades(comp, top=None, **kw); fit = [q for q in r if q[1] <= 1]; note = ""
    if fit and comp.get("C") is None and any(table()[g]["family"].endswith("steel") for g, _ in fit):
        note = "carbon is missing, and steels that differ only in carbon can't be told apart"
    iron = ""
    if comp.get("Fe", 0) > 50 and (comp.get("C") or 0) > 2.5 and (comp.get("Cr") or 0) < 10 or any(table()[g]["family"].endswith(" iron") for g, _ in fit):
        iron = IRON if comp.get("C") else "it may also be " + IRON
    say = lambda *notes: "; ".join(filter(None, [*notes, iron]))
    if fit:
        return dict(answer="fits", grades=fit, note=say(note))
    if r:
        return dict(answer="close to", grades=r[:1], note=say("outside the limits of every grade in the table; elements you didn't give count as zero"))
    return dict(answer="none", grades=[], note=say(f"none of the {len(table())} grades in the table is near; elements you didn't give count as zero"))


@lru_cache(None)
def aliases(g, more=True):
    """The names of one alloy under different standards, as far as the sheets give them: 304 is also 1.4301 and S30400."""
    t = table(more)[g]; return {plain(n) for n in g.split(" / ")} | {plain(n.strip()) for n in t["same"].split("·") if n.strip() and n != "inactive"}


def rank(comp, instrument="unknown", measured=None, top=10, more=True):
    """The grades a composition fits, likeliest first, and the measurement that would narrow them down most.
    comp in wt %. measured: the elements the instrument reported on, found or not; without it, an element that isn't given counts as zero unless the instrument can't see it.
    Each grade is taken to be evenly spread over its limits and blurred by the instrument's error, so a narrow grade that holds the sample beats a wide one. Hand-checked grades, the ones in everyday use, count ten
    times, withdrawn ones a tenth. The shares compare the listed grades with each other and say nothing about grades outside the table."""
    from . import assay
    if not sum(comp.values()) > 0:
        return dict(answer="none", grades=[], next=None, total=0, note="no element was found, so there is nothing to compare")
    dirt = {e for e in comp if e in assay.XRAY_BLIND and (measured is None or e in measured)} if instrument == "EDS" else set(); seen = sum(comp.values()); metal = sum(v for e, v in comp.items() if e not in dirt)
    if dirt and metal > 0:                          # carbon and oxygen in an EDS table are mostly surface dirt and oxide: taken as not measured, and the rest scaled up
        comp = {e: v * seen / metal for e, v in comp.items() if e not in dirt}; measured = None if measured is None else set(measured) - dirt
    blind = assay.BLIND[instrument]; T = table(more); left = 100 - sum(comp.values()); note = f"{left:.0f} % of the sample isn't accounted for; what it is could change the answer" if left > 5 and max(comp.values()) > 50 else ""
    if dirt and metal > 0:
        note = "; ".join(filter(None, [f"{' and '.join(assay.NAMES.get(e, e) for e in sorted(dirt))} from EDS left out: mostly surface dirt and oxide", note]))
    tol = assay.tolerance(instrument, {e for e in comp if e in blind and e not in (measured or ())} if instrument != "unknown" else ())       # what the instrument can't see was measured another way, unless its own file lists it
    see = lambda e: e in comp or (e in measured if measured is not None else e not in blind)
    every = {e for t in T.values() for e in t["limits"]}; hidden = {e for e in every if not see(e)}
    ranked = [(g, misfit(comp, t, tol, hidden)) for g, t in T.items()]; fit = [g for g, m in ranked if m <= 1]
    if not fit:
        near = [g for g, m in sorted(ranked, key=lambda q: q[1]) if m < 3]; out = []
        for g in near:
            home = next((q for q in out if q["ids"] & aliases(g, more)), None)
            if home:
                home["also"].append(g); continue
            out.append(dict(name=g, also=[], family=T[g]["family"], share=None, ids=aliases(g, more), off=outside(comp, T[g], tol, hidden)))
        return dict(answer="close to" if out else "none", grades=[{k: v for k, v in q.items() if k != "ids"} for q in out[:3]], next=None, total=0, note=note)
    use = {e for e in {*comp, *(e for g in fit for e in T[g]["limits"])} if see(e)}; logp = {}
    for g in fit:
        t = T[g]; s = log(10) if t["common"] else -log(10) if t["inactive"] else 0.
        for e in use:
            if e != t["balance"]:
                v = comp.get(e) or 0.; lo, hi = allowed(t, e); d = tol(e, v) / 2
                s += log(max((phi((hi - v) / d) - phi((lo - v) / d)) / max(hi - lo, .01), 1e-9))
        logp[g] = s
    m = max(logp.values()); p = {g: exp(s - m) for g, s in logp.items()}; z = sum(p.values()); p = {g: v / z for g, v in p.items()}; groups = []
    for g in sorted(p, key=p.get, reverse=True):
        a = aliases(g, more); home = next((q for q in groups if q["ids"] & a), None)
        if home:
            home["also"].append(g); home["ids"] |= a; home["share"] += p[g]
        else:
            groups.append(dict(name=g, also=[], family=T[g]["family"], share=p[g], ids=a))
    groups.sort(key=lambda q: -q["share"])
    return dict(answer="fits", grades=[dict(name=q["name"], also=q["also"], family=q["family"], share=round(q["share"], 3)) for q in groups[:top]], next=next_test(groups, comp, tol, see, T), total=len(groups), note=note)


def next_test(groups, comp, tol, see, T):
    """The element whose better measurement would tell the listed grades apart most often, with the grades in question. None when their limits overlap too much for any element to help."""
    from . import assay
    g = groups[:12]; best = {}; fine = assay.tolerance("spark emission")
    if len(g) < 2:
        return None
    for e in sorted({e for q in g for e in T[q["name"]]["limits"]}):
        if see(e) and tol(e, comp.get(e) or 0) <= 1.5 * fine(e, comp.get(e) or 0):
            continue                                    # already known well enough
        gain = total = 0.
        for i, a in enumerate(g):
            for b in g[:i]:
                x, y = T[a["name"]], T[b["name"]]; w = a["share"] * b["share"]; total += w
                if e in (x["balance"], y["balance"]) or e not in x["limits"] and e not in y["limits"]:
                    continue
                (p, q), (r, s) = allowed(x, e), allowed(y, e); d = fine(e, max(p, r))
                if see(e):                              # only the part of the limits that the first reading leaves open
                    v = comp.get(e) or 0.; k = tol(e, v); p, r = max(p, v - k), max(r, v - k); q, s = max(min(q, v + k), p), max(min(s, v + k), r)
                over = max(min(q, s) - max(p, r) + d, 0); gain += w * max(1 - over / max(q - p + d, s - r + d, 1e-6), 0)
        best[e] = gain / max(total, 1e-12)
    if not best or max(best.values()) < .1:
        return dict(element=None, text="their limits overlap in every element, so composition alone can't separate them; ask for the certificate, or test what was ordered: hardness, strength or heat treatment")
    e = max(best, key=best.get); two = [q["name"] for q in g if e in T[q["name"]]["limits"]][:3]
    how = {"C": "by spark emission or a combustion analyser", "S": "by spark emission or a combustion analyser", "N": "by inert gas fusion or spark emission", "O": "by inert gas fusion", "H": "by inert gas fusion"}.get(e, "by spark emission or ICP")
    return dict(element=e, separates=round(best[e], 2), text=f"measure {assay.NAMES.get(e, e)} {how}: " + ", ".join(f"{n} {'up to ' if allowed(T[n], e)[0] == 0 else str(allowed(T[n], e)[0]) + ' to '}{allowed(T[n], e)[1]:g} %" for n in two))


def with_graphite(v, shape):
    """A verdict without the cast iron grades that the graphite in the image rules out (shape: "ductile" or "not ductile" from ident/graphite.py). It only takes grades away: no other grade is
    put in their place, because the image doesn't make one likelier."""
    out = {"ductile": "grey iron", "not ductile": "ductile iron"}.get(shape); gone = [g for g, _ in v["grades"] if table()[g]["family"] == out]
    if not gone:
        return v
    left = [q for q in v["grades"] if q[0] not in gone]; why = f"the image shows {'round' if shape == 'ductile' else 'no round'} graphite, which rules out {', '.join(gone)}"
    return v | dict(grades=left, answer=v["answer"] if left else "none", note="; ".join(filter(None, [why, v["note"]])), ruled_out=gone)


def spectrum(x, y, step=.1):
    """Emission spectrum on a coarse common grid, background taken off, total light set to one."""
    g = np.arange(np.ceil(x[0]), np.floor(x[-1]), step); i = np.clip(((np.asarray(x) - g[0]) / step).astype(int), 0, len(g) - 1)
    k = (np.asarray(x) >= g[0]) & (np.asarray(x) < g[-1] + step)
    b = np.bincount(i[k], np.asarray(y, float)[k], len(g)) / np.maximum(np.bincount(i[k], minlength=len(g)), 1)
    b = np.clip(b - pd.Series(b).rolling(101, center=True, min_periods=1).quantile(.2).to_numpy(), 0, None)
    return np.sqrt(b / b.sum())


def leave_one_out(X, Y, alphas=(1e-4, 1e-3, 1e-2, 1e-1, 1.)):
    """Kernel ridge; each specimen is predicted by the others, and the strength of the ridge is chosen inside those others."""
    X = np.asarray(X); Y = np.asarray(Y, float); n = len(X); out = np.zeros_like(Y)
    def fit(tr, te, a):
        m, u = X[tr].mean(0), Y[tr].mean(0); K = (X[tr] - m) @ (X[tr] - m).T
        return u + (X[te] - m) @ (X[tr] - m).T @ np.linalg.solve(K + a * np.trace(K) / len(tr) * np.eye(len(tr)), Y[tr] - u)
    for i in range(n):
        tr = np.array([j for j in range(n) if j != i]); err = np.zeros((len(alphas), Y.shape[1]))
        for k, a in enumerate(alphas):
            for f in np.array_split(tr, 8):
                t = np.setdiff1d(tr, f); err[k] += ((fit(t, f, a) - Y[f]) ** 2).sum(0)
        for e in range(Y.shape[1]):
            out[i, e] = fit(tr, [i], alphas[err[:, e].argmin()])[0, e]
    return np.clip(out, 0, None)
