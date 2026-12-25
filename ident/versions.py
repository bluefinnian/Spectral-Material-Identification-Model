"""What the larger corpus changed: python -m ident.versions

The same search and model, trained once on the development sources corpus version 2 had and once on all of version 3's, scored on the same held-out records. The
records are split into held-out sources version 2 already had and the ones version 3 added, so a change in the test set is not mistaken for a better model. TGA has no
fixed held-out sources and is left out. Reads results/pred_<channel>_seed0.csv for the version 3 scores.
"""
import numpy as np, pandas as pd

from agents.harvest import ROOT

from .channels import Channel, Fitted, cluster_ci


def run(name, seed=0):
    ch, old = Channel(name), set(pd.read_csv(ROOT / "data/version2_parts.csv").source_id)
    dev = ch.dev[ch.d.source.iloc[ch.dev].isin(old).to_numpy()]
    p = pd.read_csv(ROOT / f"results/pred_{name}_seed{seed}.csv").set_index("record_id")
    f = Fitted(ch, dev, seed)
    d = ch.d.iloc[ch.test].reset_index(drop=True)
    r = f.raw(ch.X[ch.test], ch.M[ch.test], ch.z(ch.test))
    q = p.loc[d.record_id]
    ok = d.y.isin(f.classes).to_numpy() & q.known.to_numpy(bool)
    rows = []
    for part, k in (("held-out sources of version 2", d.source.isin(old).to_numpy()), ("held-out sources added in version 3", ~d.source.isin(old).to_numpy()), ("all", np.ones(len(d), bool))):
        i = np.flatnonzero(k & ok)
        if not len(i):
            continue
        y, c = d.y.to_numpy()[i], (d.source + "|" + d.specimen).to_numpy()[i]
        for m in ("search", "model"):
            a, b = (f.classes[r[m].argmax(1)][i] == y).astype(float), (q[f"{m}_label"].to_numpy()[i] == y).astype(float)
            lo, hi = cluster_ci(lambda j: (b - a)[j].mean(), c)
            rows.append(dict(channel=name, tested_on=part, records=len(i), sources=d.source.iloc[i].nunique(), method=m, trained_on_old=a.mean(), trained_on_new=b.mean(), gain=(b - a).mean(), gain_lo=lo, gain_hi=hi,
                             train_records_old=len(dev), train_records_new=len(ch.dev), train_sources_old=ch.d.source.iloc[dev].nunique(), train_sources_new=ch.d.source.iloc[ch.dev].nunique()))
    return rows


if __name__ == "__main__":
    import sys
    out, f, todo = [], ROOT / "results/versions.csv", sys.argv[1:] or ["infrared", "raman", "reflectance", "dsc"]
    if f.exists():      # channels that are not rerun keep their rows
        out = [r for r in pd.read_csv(f).to_dict("records") if r["channel"] not in todo]
    for c in todo:
        out += run(c); print(pd.DataFrame(out).tail(6).round(3).to_string(), flush=True)
    pd.DataFrame(out).round(4).to_csv(f, index=False)
