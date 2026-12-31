"""What corpus version 7 changed: python -m ident.versions

The identifier as it was delivered on version 6 (its held-out predictions are kept in results/version6/) against the one trained on version 7, on the same held-out records:
the ones whose material both know. An answer needs the model to be sure and the library search to name the same material. Labels are version 7's. TGA has no fixed held-out
sources and is left out. The records of materials neither may name show how often each gives them a wrong name.
"""
import numpy as np, pandas as pd

from agents.harvest import ROOT

from .channels import BOTH, cluster_ci


def run(name, seed=0):
    a = pd.read_csv(ROOT / f"results/version6/pred_{name}.csv").set_index("record_id")
    b = pd.read_csv(ROOT / f"results/pred_{name}_seed{seed}.csv").set_index("record_id")
    j = a.join(b, rsuffix="_new", how="inner")
    for s in ("", "_new"):
        j["named" + s] = j["model_answered" + s] & (j["model_label" + s] == j["search_label" + s])
    k, u = j[j.known & j.known_new], j[~j.known & ~j.known_new]
    out, c = [], (k.source + "|" + k.specimen).to_numpy()
    for m in ("search", "model"):
        o, n = ((k[f"{m}_label{s}"] == k.y_new).to_numpy(float) for s in ("", "_new"))
        lo, hi = cluster_ci(lambda i: (n - o)[i].mean(), c)
        out.append(dict(channel=name, what=m, records=len(k), sources=k.source.nunique(), old=o.mean(), new=n.mean(), gain_lo=lo, gain_hi=hi))
    if name in BOTH:        # the order the tool shows: the model's until 2026-12-31, since then model and search together (ident/ranking.py)
        t = pd.read_csv(ROOT / f"results/ranking_{name}.csv").set_index("record_id").both.reindex(k.index)
        o, n = (k.model_label == k.y_new).to_numpy(float), (t == k.y_new).to_numpy(float)
        lo, hi = cluster_ci(lambda i: (n - o)[i].mean(), c)
        out.append(dict(channel=name, what="list", records=len(k), sources=k.source.nunique(), old=o.mean(), new=n.mean(), gain_lo=lo, gain_hi=hi))
    r = {s: k[f"model_label{s}"] == k.y_new for s in ("", "_new")}
    out.append(dict(channel=name, what="answers", records=len(k), sources=k.source.nunique(), old=k.named.mean(), new=k.named_new.mean()))
    out.append(dict(channel=name, what="right when it answers", records=len(k), sources=k.source.nunique(), old=r[""][k.named].mean(), new=r["_new"][k.named_new].mean()))
    out.append(dict(channel=name, what="wrong names", records=len(k), sources=k.source.nunique(), old=int((k.named & ~r[""]).sum()), new=int((k.named_new & ~r["_new"]).sum())))
    if len(u):
        out.append(dict(channel=name, what="materials it may not name: names one anyway", records=len(u), sources=u.source.nunique(), old=u.named.mean(), new=u.named_new.mean()))
    return out


if __name__ == "__main__":
    t = pd.DataFrame([r for c in ("infrared", "raman", "reflectance", "dsc") for r in run(c)])
    t.round(4).to_csv(ROOT / "results/versions.csv", index=False)
    print(t.round(3).to_string())
