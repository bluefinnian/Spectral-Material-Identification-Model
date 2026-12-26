"""The real mixtures in the corpus, unmixed by the same methods as the synthetic ones. Few samples, so every table prints its count.

  LDPE + cellulose or diatomite, infrared, 1 to 10 weight % filler (dsc_ldpefill)
  PEF or PBF + epoxidised natural rubber, infrared, 10 to 50 weight % (dsc_pefpbf), the only real polymer blends seen by a spectrum
  PA6 + PA66, DSC, 0 to 100 weight % (dsc_pa6pa66)
  six plastics in six substrates, reflectance, 0.15 to 50 weight % (refl_mixtures)
"""
import json, re

import numpy as np, pandas as pd, pyarrow.parquet as pq
from scipy.stats import spearmanr

from agents.harvest import OUT

from . import mix, thermal
from .data import NAMED, UNSEEN, load
from .preprocess import SPECS, process


def _infrared(sid):
    t = pq.read_table(OUT / f"{sid}.parquet", filters=[("measurement_type", "=", "infrared")]).to_pandas()
    t["c"] = t.components.map(lambda s: json.loads(s) if isinstance(s, str) else {})
    return t, np.stack([process(a, v, "infrared", k)[0] for a, v, k in zip(t.axis, t["values"], t.value_kind)])


def series(D, S0, idx=1):
    """Estimated share of component idx by each method, on one series of spectra."""
    S0 = S0 / np.linalg.norm(S0, axis=1, keepdims=True)
    own = np.arange(len(S0))
    return {"least squares": np.array([mix.cls(x, S0, own, len(S0))[0][idx] for x in D]),
            "curve resolution (MCR-ALS)": mix.mcr(D, S0)[0][:, idx], "matrix factorisation (NMF)": mix.nmf(D, S0)[0][:, idx]}


def with_response(est, true, group):
    """Turn signal shares into weight shares with one response ratio, estimated without the specimen it is applied to."""
    out, k = np.full(len(est), np.nan), (true > 0) & (true < 1) & (est > 1e-6) & (est < 1 - 1e-6)
    lo = np.zeros(len(est))
    lo[k] = np.log(est[k] / (1 - est[k]) * (1 - true[k]) / true[k])
    for g in np.unique(group):
        fit = k & (group != g)
        if fit.any():
            q = np.exp(np.median(lo[fit]))
            e = np.clip(est[group == g], 0, 1)
            out[group == g] = e / (e + (1 - e) * q)
    return out


def infrared():
    d, X, M = load("infrared")
    rows = []
    t, D = _infrared("dsc_ldpefill")
    ref = lambda c, k=6: np.median(X[(d.y == c) & (d.source != "dsc_ldpefill") & d.dev & (M.mean(1) > .97)], 0)
    pe = np.flatnonzero(t.c.map(len) == 0)
    names = sorted(set(d.y[d.dev & (M.mean(1) > .97)]) - UNSEEN - set(NAMED["infrared"]) - {"silk"})
    lib = np.stack([ref(c) for c in names]); lib /= np.linalg.norm(lib, axis=1, keepdims=True)
    for filler in ("cellulose", "diatomite"):
        k = np.r_[pe, np.flatnonzero(t.c.map(lambda c: filler in c))]
        true = t.c.iloc[k].map(lambda c: c.get(filler, 0) / 100).to_numpy()
        if filler == "cellulose":
            est = series(D[k], np.stack([D[pe].mean(0), ref("cellulose")]))
            est["least squares, identity unknown"] = np.array([mix.cls(x, lib, np.arange(len(lib)), len(lib))[0][names.index("cellulose")] for x in D[k]])
        else:   # no diatomite reference exists here: the only thing to report is how much of the spectrum the matrix fails to explain
            est = {"unexplained by the polymer, no reference for the filler": np.array([mix.cls(x, D[pe].mean(0)[None], np.array([0]), 1)[2] for x in D[k]])}
        for m, e in est.items():
            rows += [dict(set=f"LDPE + {filler}", channel="infrared", method=m, sample=s, true=a, estimate=b) for s, a, b in zip(t.sample_id.iloc[k], true, e)]
    t, D = _infrared("dsc_pefpbf")
    pure = {r.material_raw: i for i, r in enumerate(t.itertuples()) if not r.c}
    for p in ("PEF", "PBF"):
        k = np.flatnonzero(t.c.map(lambda c: p in c))
        true = t.c.iloc[k].map(lambda c: c["epoxidised natural rubber"] / 100).to_numpy()
        for m, e in series(D[k], np.stack([D[pure[p]], D[pure["ENR"]]])).items():
            rows += [dict(set=f"{p} + epoxidised natural rubber", channel="infrared", method=m, sample=s, true=a, estimate=b) for s, a, b in zip(t.sample_id.iloc[k], true, e)]
    return rows


def nylons():
    """PA6 + PA66 by the whole melting (or crystallisation) curve in W/g, and by the usual two-peak reading beside it."""
    t = pq.read_table(OUT / "dsc_pa6pa66.parquet").to_pandas()
    t["c"] = t.components.map(lambda s: json.loads(s) if isinstance(s, str) else {})
    res = [thermal.process_dsc(a, v, k, json.loads(c)) for a, v, k, c in zip(t.axis, t["values"], t.value_kind, t.conditions)]
    t["seg"] = [r["segment"] for r in res]
    rows, w = [], (thermal.T > 120) & (thermal.T < 285)
    for i, r in t.iterrows():
        c = r.c or {r.material_label: 100}
        t.loc[i, "w66"] = c.get("PA66", 0) / (c.get("PA66", 0) + c.get("PA6", 0))
        t.loc[i, "cnt"] = c.get("carbon nanotubes", 0)
    for seg, g in t.groupby("seg"):
        D = np.stack([np.clip(res[i]["per_gram"][w], 0, None) / (1 - t.cnt[i] / 100) for i in g.index])
        a, b = (g.w66 == 0).to_numpy(), (g.w66 == 1).to_numpy()
        for spec in g.sample_id.unique():       # a pure sample is never unmixed with itself
            me = (g.sample_id == spec).to_numpy()
            S = np.stack([D[a & ~me].mean(0), D[b & ~me].mean(0)])
            n = np.linalg.norm(S, axis=1)
            for m, e in series_scaled(D, S, n).items():
                rows += [dict(set="PA6 + PA66" + (" with 1 % or more carbon nanotubes" if c else ""), channel=f"DSC, {seg}", method=m, sample=spec, true=y, estimate=v)
                         for y, v, c in zip(g.w66[me], e[me], g.cnt[me])]
        if seg == "heating":
            for i in g.index:
                v = res[i]["per_gram"] / (1 - t.cnt[i] / 100)
                h = [np.trapezoid(np.clip(v[(thermal.T >= p) & (thermal.T < q)], 0, None)) for p, q in ((180, 235), (235, 275))]
                f = h[1] / thermal.H100["PA66"], h[0] / thermal.H100["PA6"]
                rows.append(dict(set="PA6 + PA66" + (" with 1 % or more carbon nanotubes" if t.cnt[i] else ""), channel="DSC, heating", method="area above and below 235 degC, no reference curves", sample=t.sample_id[i],
                                 true=t.w66[i], estimate=f[0] / (sum(f) or 1)))
    return rows


def series_scaled(D, S, n):
    """As series(), but the references carry W per gram, so the shares are mass shares."""
    U = S / n[:, None]
    own, out = np.arange(2), {}
    fix = lambda c: (lambda q: q[:, 1] / (q.sum(1) + 1e-12))(np.asarray(c) / n)
    from scipy.optimize import nnls
    out["least squares"] = fix([nnls(U.T, x)[0] for x in D])
    s = lambda C: fix(C)  # both return shares, whose ratio is what matters
    out["curve resolution (MCR-ALS)"] = s(mix.mcr(D, U)[0])
    out["matrix factorisation (NMF)"] = s(mix.nmf(D, U)[0])
    return out


def soils():
    """Plastic in a substrate by reflectance. The source gives reflectance with the continuum already removed, so the
    logarithm of it, the band depth, is what is added up. Kubelka-Munk units were tried first and are wrong for continuum-removed data."""
    t = pq.read_table(OUT / "refl_mixtures.parquet").to_pandas()
    ax = np.asarray(t.axis.iloc[0])
    k = (ax >= 1100) & (ax <= 2400)
    R = np.clip(np.stack([np.interp(ax[k], a, v) for a, v in zip(t.axis, t["values"])]), .02, 1.2)
    F = -np.log(np.minimum(R, 1))
    name = t.sample_id.str.replace("refl_mixtures/", "")
    row = {n: i for i, n in enumerate(name)}
    rows = []
    for n, i in row.items():
        g = re.match(r"(\w+?)_(PE|PET|PLA|PP|PVC|SBR)_(\d+(?:X\d+)?)$", n)
        if not g or f"{g[1]}__0" not in row or f"_{g[2]}_100" not in row:
            continue
        S = np.stack([F[row[f"{g[1]}__0"]], F[row[f"_{g[2]}_100"]]])
        x = F[i]
        from scipy.optimize import nnls
        c, _ = nnls(S.T, x)
        rows.append(dict(set=f"{g[2]} in substrate", channel="reflectance", method="least squares", sample=n, true=float(g[3].replace("X", ".")) / 100, estimate=c[1] / (c[:2].sum() or 1), substrate=g[1]))
    return rows


def table():
    d = pd.DataFrame(infrared() + nylons() + soils())
    d["after_response"] = np.nan
    for _, g in d.groupby(["set", "channel", "method"]):
        if g.channel.iloc[0] != "reflectance" and "unexplained" not in g.method.iloc[0]:
            d.loc[g.index, "after_response"] = with_response(g.estimate.to_numpy(), g.true.to_numpy(), g["sample"].to_numpy())
    return d


def summary(d):
    rows = []
    for (s, c, m), g in d.groupby(["set", "channel", "method"], sort=False):
        e = g.estimate - g.true
        q = (g.after_response - g.true).dropna()
        rows.append(dict(set=s, channel=c, method=m, spectra=len(g), specimens=g["sample"].nunique(), rank_correlation=round(float(spearmanr(g.true, g.estimate)[0]), 2) if g.true.nunique() > 2 else None,
                         mean_error=round(e.mean(), 3), rms_error=round(float(np.sqrt((e ** 2).mean())), 3), rms_error_after_response=round(float(np.sqrt((q ** 2).mean())), 3) if len(q) else None))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    from agents.harvest import ROOT
    d = table()
    d.round(4).to_csv(ROOT / "results/real_mixtures.csv", index=False)
    s = summary(d)
    s.to_csv(ROOT / "results/real_mixtures_summary.csv", index=False)
    print(s.to_string())
