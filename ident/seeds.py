"""How much of a score is only the random start, and how much the choice of laboratories: python -m ident.seeds FOLDER [FOLDER_OF_LABORATORY_RUNS]

FOLDER holds the results of the evaluate, sweep and mixtures jobs for several seeds (jobs/configs). Writes results/seeds.csv (held-out scores per seed), results/sweep/sweep_full.csv and
results/ir_lod_SYNTHETIC.csv (all series of all seeds together). The second folder holds runs of jobs/configs/laboratories.yaml, each with other laboratories held out;
from those come results/laboratories.csv (one row per laboratory and method, averaged over the runs that held it out) and results/laboratories_runs.csv (one row per run). Nothing is chosen here: the settings stay those of ident/channels.py.
"""
import json, sys
from pathlib import Path

import numpy as np, pandas as pd

from agents.harvest import ROOT

CHANNELS = ("infrared", "raman", "reflectance", "dsc", "tga")


def scores(folder):
    rows = []
    for f in sorted(folder.glob("pred_*_seed*.csv")):
        c, s = f.stem.removeprefix("pred_").split("_seed")
        p = pd.read_csv(f); k = p[p.known]; u = p[~p.known]
        agree = lambda t: t.model_answered & (t.model_label == t.search_label)
        for how, best, ans in (("search", k.search_label, k.search_answered), ("model", k.model_label, k.model_answered), ("both agree", k.model_label, agree(k))):
            ans = ans.astype(bool)
            quiet = 1 - {"search": u.search_answered, "model": u.model_answered, "both agree": agree(u)}[how].astype(float).mean() if len(u) else np.nan
            rows.append(dict(channel=c, seed=int(s), method=how, records=len(k), accuracy=(best == k.y).mean() if how != "both agree" else np.nan, answered=ans.mean(), right_when_answered=(best == k.y)[ans].mean() if ans.any() else np.nan, wrong_answers=int((best != k.y)[ans].sum()), silent_on_untaught=quiet))
    for f in sorted(folder.glob("fusion_seed*.json")):
        t = json.loads(f.read_text())["table"][-1]
        rows.append(dict(channel=t["channels"], seed=int(f.stem.split("seed")[1]), method="fusion", records=t["cases"], accuracy=t["accuracy"], answered=t["answered"], right_when_answered=t["right_when_answered"]))
    return pd.DataFrame(rows).round(4)


def lod(folder):
    """Limits of the SYNTHETIC infrared mixtures over the series of all seeds; low and high are the limits of the single seeds."""
    from .mix_benchmark import summary
    D = [pd.read_parquet(f).assign(series=lambda d, n=n: str(n) + ":" + d.series.astype(str)) for n, f in enumerate(sorted(folder.glob("ir_mixtures_SYNTHETIC_seed*.parquet")))]
    key = ["kind", "source", "major", "minor", "method"]
    each = pd.concat([summary(d).set_index(key).limit_of_detection.rename(i) for i, d in enumerate(D)], axis=1)
    t = summary(pd.concat(D)).set_index(key)
    return t.assign(seeds=pd.concat([s.groupby(level=key).size() > 0 for s in (summary(d).set_index(key).series for d in D)], axis=1).sum(axis=1), low=each.min(axis=1), high=each.max(axis=1)).reset_index()


def laboratories(folder):
    """(per laboratory, per run). Five runs in a row hold out every laboratory once, so the average over a laboratory's own rows is over the repeats."""
    from .data import laboratories as names
    lab, rows = names(), []
    for f in sorted(folder.glob("pred_*_seed*.csv")):
        c, s = f.stem.removeprefix("pred_").split("_seed")
        p = pd.read_csv(f); p = p[p.known]; p["laboratory"] = p.source.map(lab); agree = (p.model_answered & p.search_answered.notna() & (p.model_label == p.search_label)).astype(bool)
        for how, hit, ans in (("search", p.search_label == p.y, p.search_answered.astype(bool)), ("model", p.model_label == p.y, p.model_answered.astype(bool)), ("both agree", p.model_label == p.y, agree)):
            rows.append(pd.DataFrame(dict(channel=c, run=int(s), method=how, laboratory=p.laboratory, hit=hit, answered=ans, wrong=ans & ~hit)))
    d = pd.concat(rows); g = lambda by: d.groupby(by, sort=False).agg(records=("hit", "size"), accuracy=("hit", "mean"), answered=("answered", "mean"), wrong_answers=("wrong", "sum")).reset_index()
    return g(["channel", "method", "laboratory"]).round(4), g(["channel", "method", "run"]).assign(repeat=lambda t: t.run // 5).round(4)


if __name__ == "__main__":
    F = Path(sys.argv[1])
    scores(F).to_csv(ROOT / "results/seeds.csv", index=False)
    pd.concat([pd.read_csv(f) for f in sorted(F.glob("sweep-*/sweep_seed0.csv"))]).to_csv(ROOT / "results/sweep/sweep_full.csv", index=False)
    if len(sys.argv) > 2:
        L = Path(sys.argv[2]); a, b = laboratories(L); a.to_csv(ROOT / "results/laboratories.csv", index=False); b.to_csv(ROOT / "results/laboratories_runs.csv", index=False)
    lod(F).to_csv(ROOT / "results/ir_lod_SYNTHETIC.csv", index=False)
