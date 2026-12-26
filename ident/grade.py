"""Alloy grades from a measured composition, and compositions from emission spectra of one instrument.

grades(composition): the grades of data/alloys.csv whose limits hold the composition, nearest first. Several grades can fit; a composition near a border fits both.
verdict(composition): "fits" (every element inside the limits, give or take the measuring error), "close to" (nearest grade, but outside its limits) or "none".
Emission: a ridge regression on the spectrum of certified samples. It holds for the instrument and the alloy group it was taught on, as every emission spectrometer is calibrated.
"""
import re
from functools import lru_cache

import numpy as np, pandas as pd

from agents.harvest import ROOT

MINOR = {"P", "S", "N", "C", "B", "O", "H"}      # rarely measured by X-ray methods: a missing value says nothing


# What an element the sheet doesn't mention may reach: steel standards leave these residuals open, scrap brings them in. Our allowance, not a published limit.
RESIDUAL = {"steel": dict(Si=.6, Cu=.35, Ni=.25, Cr=.2, Mo=.06), "tool steel": dict(Cu=.35, Ni=.3, Mo=.1), "stainless": dict(Cu=.75, Mo=.75, Co=.5, Ni=.75, W=.2, V=.2),
            "grey iron": dict(Cu=.8, Ni=.3, Cr=.3), "ductile iron": dict(Mn=.8, Cu=.8, Ni=.3)}
IRON = "a cast iron: the composition can't tell grey, ductile and compacted iron apart, the shape of the graphite does; most of their grades have no published composition limits and can't be listed"


@lru_cache(1)
def table():
    d = pd.read_csv(ROOT / "data/alloys.csv"); out = {}
    for g, q in d[d.basis != "no published limits"].groupby("grade", sort=False):          # those would fit anything
        out[g] = dict(family=q.family.iloc[0], limits={r.element: (r.min_wt_pct, r.max_wt_pct) for r in q.itertuples() if r.min_wt_pct == r.min_wt_pct}, balance=next((r.element for r in q.itertuples() if r.basis == "balance"), None))
    return out


def grades(comp, rel=.08, floor=.1, top=8, out_of=3., leave_out=()):
    """[(grade, misfit)]: misfit is the root sum square of how far each element lies outside the limits, in units of the measuring error (rel x value + floor, in wt %).
    0 = inside every limit. Elements the grade's sheet doesn't list may reach 0.15 %, more for the usual residuals of steel."""
    res = []
    for g, t in table().items():
        if g in leave_out:
            continue
        s = 0.; spare = RESIDUAL.get(t["family"], {})
        for e in {*comp, *t["limits"]}:
            v = comp.get(e)
            if v is None and e in MINOR or e == t["balance"]:
                continue
            v = v or 0.; lo, hi = t["limits"].get(e, (0, spare.get(e, .05 if e in MINOR else .15)))
            s += (max(lo - v, v - hi, 0) / (rel * max(v, lo) + floor)) ** 2
        res.append((g, round(float(np.sqrt(s)), 2)))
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
