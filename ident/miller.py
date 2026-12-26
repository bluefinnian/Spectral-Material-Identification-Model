"""Raman identifier on Miller et al. 2022 (doi:10.1038/s41597-022-01883-5, CC BY 4.0), held out of every corpus version until now: python -m ident.miller FILE

One look, after all choices were fixed: the search and model trained on the development sources, seed 0, thresholds as in the card. Many specimens do not show the
material the paper names (dye, carbon, fluorescence, or a different plastic). That was judged from line positions by one reader, and the check removes hard spectra, so
both scores are given: specimens whose spectrum agrees with the name, and every specimen with a claimed class.
"""
import json, sys

import numpy as np, pandas as pd

from agents.harvest import ROOT
from agents.splits import MERGE

from .channels import Calibration, Channel, Fitted, cluster_ci, dev_predictions
from .preprocess import process

if __name__ == "__main__":
    d = pd.read_parquet(sys.argv[1])
    c = d.conditions.map(json.loads)
    d["claimed"], d["check"], d["laser"] = c.map(lambda q: q.get("claimed_label")).replace(MERGE), c.map(lambda q: q.get("label_check")), c.map(lambda q: q.get("laser_nm"))
    P = [process(a, v, "raman", k) for a, v, k in zip(d.axis, d["values"], d.value_kind)]
    ch = Channel("raman"); o = dev_predictions(ch, 0); cal = Calibration.fit(o); f = Fitted(ch, ch.dev, 0)
    r = f.raw(np.stack([p[0] for p in P]), np.stack([p[1] for p in P]))
    for m in ("search", "model"):
        p, best, ans, _, new = cal.decide(r, m, classes=f.classes)
        d[m], d[m + "_answered"] = f.classes[best], ans
    d["both"] = (d.model_answered & (d.search == d.model))
    d["known"] = d.claimed.isin(f.classes)
    d[["record_id", "sample_id", "material_raw", "claimed", "check", "laser", "known", "search", "model", "search_answered", "model_answered", "both"]].to_csv(ROOT / "results/miller_2022.csv", index=False)
    rows = []
    for name, k in (("spectrum agrees with the name", d.known & d.check.isin(["agrees", "library match"])), ("every specimen with a claimed class", d.known)):
        g = d[k]
        ci = {m: cluster_ci(lambda i, h=(g[m] == g.claimed).to_numpy(): h[i].mean(), g.sample_id.to_numpy()) for m in ("search", "model")}
        rows.append(dict(set=name, spectra=len(g), specimens=g.sample_id.nunique(), classes=g.claimed.nunique(), **{m: (g[m] == g.claimed).mean() for m in ci}, **{f"{m}_{e}": v for m in ci for e, v in zip(("lo", "hi"), ci[m])}, answered=g.both.sum(), answered_right=(g.both & (g.model == g.claimed)).sum()))
    u = d[d.claimed.isin(["other polymer", "other crystalline"]) & d.check.isin(["agrees", "library match"])]
    rows.append(dict(set="materials the model was never taught", spectra=len(u), specimens=u.sample_id.nunique(), answered=u.both.sum(), answered_right=0))
    s = pd.DataFrame(rows); s.round(4).to_csv(ROOT / "results/miller_2022_summary.csv", index=False)
    print(s.round(3).T.to_string()); print(d[d.known][["material_raw", "claimed", "check", "laser", "search", "model", "both"]].to_string())
