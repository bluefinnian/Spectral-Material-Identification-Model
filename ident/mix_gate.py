"""When may the tool say "mixture"? python -m ident.mix_gate

Measured on infrared spectra from a source that neither the identifier nor the references have seen: pure spectra as recorded, and SYNTHETIC polymer pairs.
Two rules are compared: the second share alone, and the second share together with the identifier not being sure of a single material.
"""
import json

import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import mix
from . import mix_benchmark as B
from .agree import decide
from .channels import Calibration, Channel, Fitted, dev_predictions

FR = (0., .1, .2, .3, .5)


def main(seed=0, per_pair=6):
    names, pure, refs = B.prepare(seed)
    ch, rows = Channel("infrared"), []
    cal = Calibration.fit(dev_predictions(ch, seed))
    src = ch.d.source.to_numpy()
    for s in B.SAMPLES["polymer"]:
        f, (R, own), rng = Fitted(ch, ch.dev[src[ch.dev] != s], seed), refs[s], np.random.default_rng(seed)
        X, tag = [], []
        have = [c for c in B.POLYMERS if (s, c) in pure]
        for c in have:
            P = pure[s, c]
            for i in rng.choice(len(P), min(40, len(P)), replace=False):
                X.append(P[i]); tag.append(("as recorded", 0.))
        for a in have:
            for b in have:
                for _ in range(per_pair if a != b else 0):
                    A, C = pure[s, a], pure[s, b]
                    X += list(B.series(rng, A[rng.integers(len(A))], C[rng.integers(len(C))], FR))
                    tag += [("SYNTHETIC", v) for v in FR]
        X = np.array(X)
        sure = decide(cal, f.raw(X.astype("f4"), np.ones(X.shape, bool)), f.classes)["agree"][1]
        for t, x, k in zip(tag, X, sure):
            rows.append((s, *t, float(np.sort(mix.cls(x, R, own, len(names))[0])[-2]), bool(k)))
    d = pd.DataFrame(rows, columns=["source", "kind", "fraction", "second", "sure"])
    cut = float(d[(d.kind == "as recorded")].groupby("source").second.quantile(.95).max())
    d["share_only"], d["both"] = d.second > cut, (d.second > cut) & ~d.sure
    t = d.groupby(["kind", "fraction"])[["share_only", "both", "sure"]].mean().round(3).reset_index()
    t["spectra"] = d.groupby(["kind", "fraction"]).size().to_numpy()
    (ROOT / f"results/ir_mixture_gate_seed{seed}.json").write_text(json.dumps(dict(second_share_above=round(cut, 3), rates=t.to_dict("records")), indent=1))
    print(cut); print(t.to_string())


if __name__ == "__main__":
    main()
