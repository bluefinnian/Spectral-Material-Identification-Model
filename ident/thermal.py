"""Thermal channel: the DSC curve itself, plus the scalars read off it by one fixed set of conventions.

process_dsc() orients the ramp (melting up on heating, crystallisation up on cooling), normalises by sample mass where the mass is known, subtracts a
baseline that ignores peaks of either sign, and puts the curve on a 1 degree grid. Heating and cooling sit in separate halves of the vector, so a
heating ramp is never compared with a cooling ramp.

Every transition is a Transition with its convention. Comparing two that were read differently raises ConventionMismatch.
"""
import json
import warnings
from dataclasses import dataclass

import numpy as np, pandas as pd, pyarrow.parquet as pq
from scipy.linalg import solveh_banded
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import curve_fit
from scipy.signal import find_peaks, peak_widths

from agents.harvest import OUT, ROOT
from agents.splits import MERGE

from .data import few, label

T = np.arange(-60., 301.)
AXIS = np.r_[T, T + 1000]  # second half: cooling. The offset only keeps the two apart.
PEAK = "peak temperature (ISO 11357-3)"
MID = "midpoint, half step height (ISO 11357-2)"
NOT_STATED = "not stated by the source"

# J/g for a fully crystalline sample. TA Instruments TN048 (Blaine), except PLA: 93 J/g, Fischer 1973, the value most PLA papers use.
# 5 % relative standard uncertainty is this project's allowance for the spread between published values, not a figure from those sources.
H100 = {"PE": 293., "PP": 207., "PET": 140., "PA6": 230., "PA66": 226., "POM": 326., "PTFE": 82., "PLA": 93.}
H100_REL_U = .05


class ConventionMismatch(ValueError):
    pass


@dataclass(frozen=True)
class Transition:
    name: str
    value: float
    u: float            # standard uncertainty, same unit as value
    convention: str
    unit: str = "degC"

    def minus(self, other):
        """(difference, standard uncertainty). Refuses when the two were not read the same way, or when a convention is unknown."""
        if self.name != other.name or self.convention != other.convention or NOT_STATED in (self.convention, other.convention):
            raise ConventionMismatch(f"{self.name} read as '{self.convention}' cannot be compared with {other.name} read as '{other.convention}'")
        return self.value - other.value, float(np.hypot(self.u, other.u))


def robust_baseline(y, lam=3e5, iters=30):
    """Smooth curve through the points that are not peaks. Reweights both signs, so a cold-crystallisation dip does not pull it down."""
    n = len(y)
    d0 = np.full(n, 6.); d0[[0, -1]] = 1; d0[[1, -2]] = 5
    d1 = np.full(n, -4.); d1[1] = d1[-1] = -2
    w, z = np.ones(n), y
    for _ in range(iters):
        z = solveh_banded(np.vstack([lam * np.ones(n), lam * d1, lam * d0 + w]), w * y)
        r = y - z
        s = max(1.4826 * np.median(np.abs(r)), 1e-4 * np.ptp(y), 1e-12)
        w = 1 / (1 + (r / (2 * s)) ** 2) ** 2 + 1e-6
    return z


def _segment(x, cond):
    s = (cond.get("segment") or "").lower()
    if s in ("heating", "cooling"):
        return s, "stated"
    return ("cooling", "read from the axis order") if np.median(np.diff(x)) < 0 else ("heating", "assumed")


def _endo_up(r, t, seg, cond):
    """Sign that puts endotherms up, and where it came from. On heating the last strong peak is melting; on cooling the largest is crystallisation."""
    e = str(cond.get("exotherm_direction") or "").lower()
    if e in ("up", "down"):
        return (-1 if e == "up" else 1), "stated"
    a = np.abs(r)
    if seg == "cooling":
        return (-1 if r[a.argmax()] > 0 else 1), "inferred"
    p, _ = find_peaks(a, prominence=.35 * a.max(), width=2)
    k = p[-1] if len(p) else a.argmax()
    return (1 if r[k] > 0 else -1), "inferred"


def process_dsc(x, y, kind="", cond=None):
    """dict(X, M, scalars, transitions, notes) for one ramp. x in degC."""
    cond = cond or {}
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if len(x) < 30:
        raise ValueError("fewer than 30 points")
    seg, seg_from = _segment(x, cond)
    o = np.argsort(x, kind="stable")
    x, y = x[o], y[o]
    mass, per_gram = cond.get("sample_mass_mg"), "W/g" in kind or "mW/g" in kind
    if not per_gram and "mW" in kind and mass:
        y, per_gram = y / mass, True
    if "mW/g" in kind:
        per_gram = False  # the one source that says mW/g gives numbers of W/g size, so its scale is not trusted
    native = max(np.median(np.diff(x)), 1e-3)
    v = np.interp(T, x, gaussian_filter1d(y, .5 / native) if native < .7 else y)
    # the first degrees of a ramp are the instrument settling, not the sample
    a, b = x[0] + (4 if seg == "heating" else 0), x[-1] - (4 if seg == "cooling" else 0)
    m = (T >= a) & (T <= b)
    if m.sum() < 25:
        raise ValueError("covers under 25 degrees between -60 and 300 degC")
    t, v = T[m], v[m]
    r = v - robust_baseline(v)
    sign, sign_from = _endo_up(gaussian_filter1d(r, 1), t, seg, cond)
    r, v = r * sign, v * sign
    if seg == "cooling":
        r, v = -r, -v     # crystallisation up
    rate = cond.get("heating_rate_K_min") if seg == "heating" else cond.get("cooling_rate_K_min")
    tr, sc = read_off(t, v, r, seg, per_gram, rate)
    c = np.zeros(len(T)); c[m] = gaussian_filter1d(r, 1) / max(np.abs(r).max(), 1e-12)
    z = np.zeros(len(T))
    X, M = (np.r_[c, z], np.r_[m, z > 0]) if seg == "heating" else (np.r_[z, c], np.r_[z > 0, m])
    per_g = np.zeros(len(T)); per_g[m] = r
    return dict(X=X.astype("f4"), M=M, per_gram=per_g if per_gram else None, segment=seg, scalars=sc, transitions=tr,
                notes=dict(segment=f"{seg} ({seg_from})", direction=sign_from, mass_normalised=bool(per_gram), rate_K_min=rate))


def _peak(t, r, floor):
    p, q = find_peaks(r, height=floor, prominence=floor, width=1.5)
    if not len(p):
        return None
    k = p[np.argmax(q["prominences"])]
    w = peak_widths(r, [k], .5)[0][0] * (t[1] - t[0])
    lo = k - np.argmax(r[k::-1] <= .02 * r[k]) if (r[:k + 1] <= .02 * r[k]).any() else 0
    hi = k + np.argmax(r[k:] <= .02 * r[k]) if (r[k:] <= .02 * r[k]).any() else len(r) - 1
    return dict(T=t[k], h=r[k], w=w, area=float(np.trapezoid(r[lo:hi + 1], t[lo:hi + 1])), n=int((q["prominences"] > .15 * q["prominences"].max()).sum()), lo=lo, hi=hi)


def read_off(t, v, r, seg, per_gram, rate):
    """Transitions, and the numeric features made from them (NaN where a value could not be read)."""
    s = gaussian_filter1d(r, 1)
    noise = 1.4826 * np.median(np.abs(np.diff(r))) + 1e-12
    floor = max(8 * noise, .05 * np.abs(s).max())
    out, sc = [], dict.fromkeys(["T_main", "w_main", "T_dip", "dip_ratio", "Tg", "step", "H_main", "n_peaks"], np.nan)
    up = _peak(t, s, floor)
    u_T = .6  # degC: 1 degree grid (rectangular, 0.29) and typical 0.5 calibration
    if up:
        out.append(Transition("Tm" if seg == "heating" else "Tc", float(up["T"]), u_T, PEAK))
        sc.update(T_main=up["T"], w_main=up["w"], n_peaks=up["n"])
        if per_gram and rate:
            H = up["area"] * 60 / rate  # W/g * K / (K/min) * 60 s/min = J/g
            out.append(Transition("dHm" if seg == "heating" else "dHc", float(H), float(.05 * H + 1), "area above a smooth baseline", "J/g"))
            sc["H_main"] = H
    if seg == "heating":
        dn = _peak(t, -s, floor)
        if dn and up and dn["T"] < up["T"]:
            out.append(Transition("Tcc", float(dn["T"]), u_T, PEAK))
            sc.update(T_dip=dn["T"], dip_ratio=dn["area"] / max(up["area"], 1e-9))
        g = glass(t, v, min([p["T"] - 1.5 * p["w"] for p in (up, dn) if p] or [t[-1]]), np.abs(s).max())
        if g:
            out.append(Transition("Tg", g[0], float(np.hypot(g[1], u_T)), MID))
            sc.update(Tg=g[0], step=g[2])
    return out, sc


def glass(t, v, stop, scale):
    """Step in the heat flow before the first peak: two straight lines joined by a sigmoid, whose centre is the half-height point."""
    k = t < stop
    if k.sum() < 25:
        return None
    t, v = t[k], v[k] / scale
    f = lambda x, a, b, c, d, x0, w: a + b * (x - x0) + (c + d * (x - x0)) / (1 + np.exp(-(x - x0) / w))
    dv = gaussian_filter1d(np.gradient(v), 2)
    best = None
    for i in np.argsort(-(dv - np.median(dv)))[:1]:
        q = np.abs(t - t[i]) < 25
        if q.sum() < 20 or i < 6 or i > len(t) - 6:
            continue
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                p, cov = curve_fit(f, t[q], v[q], [v[q][0], 0, np.ptp(v[q]), 0, t[i], 2], maxfev=800,
                                   bounds=([-np.inf] * 4 + [t[q][0] + 4, .4], [np.inf] * 4 + [t[q][-1] - 4, 8]), absolute_sigma=False)
        except (RuntimeError, ValueError):
            continue
        e = np.std(v[q] - f(t[q], *p), ddof=6)
        if p[2] > 6 * e and p[2] > .004 and np.isfinite(cov[4, 4]) and cov[4, 4] ** .5 < 3:
            best = float(p[4]), float(cov[4, 4] ** .5), float(p[2])
    return best


def crystallinity(H, u, polymer, H_cc=0.):
    """(percent, standard uncertainty) from a melting enthalpy in J/g, with the propagated uncertainty of both enthalpies."""
    x = 100 * (H - H_cc) / H100[polymer]
    return x, float(abs(x) * np.hypot(u / max(H - H_cc, 1e-9), H100_REL_U))


def grade(tr):
    """Which grade the melting peak is consistent with. Windows are wide on purpose: heating rate and thermal history move the peak."""
    tm = next((a.value for a in tr if a.name == "Tm" and a.convention == PEAK), None)
    if tm is None:
        return {}
    # PA6 spun or cast from solution melts from 192 degC (its source says so); PA6 from the melt at 212 to 230
    pe = "LDPE or LLDPE" if tm < 126 else "HDPE" if tm > 129 else "undecided between LDPE/LLDPE and HDPE"
    pa = "PA6" if 192 <= tm <= 230 else "PA66" if 248 <= tm <= 270 else "undecided between PA6 and PA66"
    es = "PBT" if 218 <= tm <= 230 else "PET" if 238 <= tm <= 262 else "undecided between PET and PBT"      # badly degraded PET melts down to 223 and then reads as PBT
    return {"PE": pe, "PA": pa, "PET": es}


def blur(X, width=6.):
    """Curves are compared after smoothing by 6 degrees, so that a peak moved a little by heating rate or thermal history still overlaps itself."""
    n = len(T)
    return np.concatenate([gaussian_filter1d(X[:, :n], width, axis=1), gaussian_filter1d(X[:, n:], width, axis=1)], 1).astype("f4")


def _one(a):
    try:
        return process_dsc(*a)
    except ValueError as e:
        return str(e)


def table(include_mixtures=False):
    """All polymer DSC ramps with a known class (and, on request, the filled and blended ones), preprocessed."""
    import glob
    out = []
    g = pd.read_csv(ROOT / "splits/grouped_dsc_tga_polymer.csv").set_index("record_id")
    r = pd.read_csv(ROOT / "splits/random_dsc_tga_polymer.csv").set_index("record_id").part
    for f in sorted(glob.glob(str(OUT / "*.parquet"))):
        if "measurement_type" not in pq.read_schema(f).names:
            continue
        t = pq.read_table(f, filters=[("measurement_type", "=", "dsc")]).to_pandas()
        out.append(t[t.record_id.isin(g.index) | (t.mixture_kind.notna() if include_mixtures else False)])
    d = pd.concat(out, ignore_index=True)
    d = d[few(d)].reset_index(drop=True)
    res = [_one((a.axis, a["values"], a.value_kind, json.loads(a.conditions) if isinstance(a.conditions, str) else {})) for _, a in d.iterrows()]
    ok = np.array([not isinstance(v, str) for v in res])
    res = [v for v in res if not isinstance(v, str)]
    dropped = d[~ok].source_id.value_counts().to_dict()
    d = d[ok].drop(columns=["axis", "values"]).reset_index(drop=True)
    # a source that is only in the mixtures belongs where its group was put; if it has no pure record it is new to every model
    src = g.groupby("source_id").part.first()
    d["part"] = d.source_id.map(src).fillna("test")
    d["random_part"] = d.record_id.map(r)
    d["y"], d["source"], d["specimen"], d["dev"] = label("dsc", d.material_label, d.grade), d.source_id, d.sample_id, d.part != "test"
    S = pd.DataFrame([v["scalars"] for v in res])
    d.attrs["dropped"] = dropped
    return d, blur(np.stack([v["X"] for v in res])), np.stack([v["M"] for v in res]), S, res


def model_inputs(X, S):
    """What the trained thermal model reads: the scalars, the segment, and the curve in 6 degree averages."""
    h = X[:, :len(T)] , X[:, len(T):]
    k = len(T) // 6 * 6
    C = np.concatenate([a[:, :k].reshape(len(X), -1, 6).mean(2) for a in h], 1)
    cool = (np.abs(h[1]).sum(1) > 0)[:, None]
    return np.concatenate([S.to_numpy(float), cool, C], 1)


# ---------------------------------------------------------------- TGA
TG = np.arange(60., 541., 4.)       # every pure curve in the corpus covers this range
TG_AXIS = np.r_[TG, TG + 1000]      # mass left, then the rate of loss


def process_tga(x, y, kind="", cond=None):
    """Mass left (1 at the start of the range) and its rate of loss, with the temperatures at 5 and 50 % loss, the fastest-loss peak and the residue.
    Degradation moves with heating rate and with air or nitrogen, and most sources state neither, so these temperatures carry that unknown."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    jump = np.flatnonzero(np.diff(x) < -50) + 1     # some files hold several curves one after another: the first is the mass
    if len(jump):
        x, y = x[:jump[0]], y[:jump[0]]
    o = np.argsort(x, kind="stable")
    x, y = x[o], y[o]
    if len(x) < 50 or x[0] > 100 or x[-1] < 500:
        raise ValueError("a TGA curve has to run from below 100 to above 500 degC")
    native = max(np.median(np.diff(x)), 1e-3)
    w = np.interp(TG, x, gaussian_filter1d(y, 2 / native) if native < 4 else y)
    w = w / w[0]
    rate = np.clip(-np.gradient(w, TG), 0, None)
    at = lambda q: float(np.interp(-q, -np.minimum.accumulate(w), TG)) if w.min() < q else np.nan
    end = float(np.interp(min(x[-1], 600.), x, y) / np.interp(TG[0], x, y))
    t95, t50 = at(.95), at(.5)
    tr = [Transition(n, v, 5., c) for n, v, c in (("T5%", t95, "5 % mass loss from 60 degC"), ("T50%", t50, "50 % mass loss from 60 degC"),
                                                  ("Tmax", float(TG[rate.argmax()]), "peak of the rate of loss")) if np.isfinite(v)]
    tr.append(Transition("residue", 100 * end, 2., f"mass left at {min(x[-1], 600.):.0f} degC", "%"))
    r = gaussian_filter1d(rate, 3)
    return dict(X=np.r_[w - w.mean(), r / r.max()].astype("f4"), M=np.ones(2 * len(TG), bool), transitions=tr,
                scalars=dict(T95=t95, T50=t50, Tmax=float(TG[rate.argmax()]), residue=end), notes=dict(rate_K_min=(cond or {}).get("heating_rate_K_min"), atmosphere=(cond or {}).get("atmosphere")))


def mass_rate(X):
    """(mass left, loss per degree) on TG, from the processed curve, which holds the mass minus its mean and a rate scaled to 1."""
    n = len(TG)
    W = X[:, :n] - X[:, :1] + 1
    return W, np.clip(-np.gradient(W, TG, axis=1), 0, None)


def tga_inputs(X, S):
    """What the TGA model sees: the four readings, then the mass left and the loss per degree, each averaged over steps of 20 degrees. The true rate separates a slow loss
    of water from a polymer that falls apart; until version 8 the model had the four readings alone."""
    step = lambda A: A[:, :len(TG) // 5 * 5].reshape(len(A), -1, 5).mean(2)
    W, R = mass_rate(X)
    return np.c_[S.to_numpy(float), step(W), 100 * step(R)]


def lime_step(X):
    """How far the fastest loss between 390 and 490 degC stands above the loss just before and just after. Hydrated Portland cement holds calcium hydroxide, which gives off its water there in one
    sharp step. Carbons, clays and most other things that keep their mass lose it slowly across the whole range and come out near 1."""
    r = gaussian_filter1d(mass_rate(X)[1], 1, axis=1)
    at = lambda lo, hi: r[:, (TG >= lo) & (TG <= hi)]
    return at(390, 490).max(1) / np.maximum(np.maximum(at(330, 370).mean(1), at(505, 535).mean(1)), 1e-8)


def tga_shape(X):
    """What the TGA search compares: the mass left and the square root of the smoothed rate, scaled so that both count about equally."""
    W, R = mass_rate(X)
    return np.c_[W, 6 * np.sqrt(gaussian_filter1d(R, 2, axis=1))]


FILLER_ONLY = ("tga_biochar/SWP550", "tga_biochar/SWP700")   # biochar without polymer, labelled PLA in corpus version 2


def tga_table():
    """All TGA curves with a known composition. Too few to set sources aside for good, so every score leaves one source out."""
    import glob
    out = []
    for f in sorted(glob.glob(str(OUT / "*.parquet"))):
        if "measurement_type" in pq.read_schema(f).names:
            out.append(pq.read_table(f, filters=[("measurement_type", "=", "tga")]).to_pandas())
    d = pd.concat([o for o in out if len(o)], ignore_index=True)
    d = d[(d.material_label != "unmapped") & ~d.sample_id.isin(FILLER_ONLY)].reset_index(drop=True)
    d.loc[d.material_raw.astype(str).str.startswith("alkali-activated"), "material_label"] = "alkali-activated binder / geopolymer"      # glass wool dissolved into a binder, filed as glass fibre
    res, keep = [], []
    for i, a in d.iterrows():
        try:
            res.append(process_tga(a.axis, a["values"], a.value_kind, json.loads(a.conditions) if isinstance(a.conditions, str) else {})); keep.append(i)
        except ValueError:
            pass
    d = d.iloc[keep].drop(columns=["axis", "values"]).reset_index(drop=True)
    d["y"], d["source"], d["specimen"], d["dev"], d["part"] = label("tga", d.material_label, d.grade), d.source_id, d.sample_id, True, "train"
    return d, np.stack([v["X"] for v in res]), np.stack([v["M"] for v in res]), pd.DataFrame([v["scalars"] for v in res]), res
