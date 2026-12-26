"""The second-opinion rule: answer only when the trained model is sure and the library search names the same material. python -m ident.agree

It has no setting to tune. It was added after the first held-out run showed the model naming materials it had never been taught, so its held-out numbers
are a second look at those sources and are reported as such. The dev numbers here were not used by anything else and are the cleaner check.
Unfamiliar materials are the records the corpus only knows as "other polymer" and "other crystalline", the plastics that are taught but never named (data.THIN), plus one class at a time removed from training.
"""
import argparse, json

import numpy as np, pandas as pd

from agents.harvest import ROOT

from .channels import Calibration, Channel, Fitted, cross, named
from .data import THIN, UNSEEN

RULES = ("search", "model", "agree")


def decide(cal, r, classes):
    """{rule: (label index, answered)}"""
    out = {m: cal.decide(r, m, classes=classes)[1:3] for m in ("search", "model")}
    b, a = out["model"]
    return out | {"agree": (b, a & (out["search"][0] == b))}


def tally(rows, where, y, classes, d):
    known = named(y, classes)
    for m, (b, a) in d.items():
        hit = classes[b] == y
        k = known & a
        rows.append(dict(sources=where, rule=m, known_records=int(known.sum()), answers_known=a[known].mean(), right_when_answered=hit[k].mean() if k.any() else np.nan,
                         unfamiliar_records=int((~known).sum()), abstains_unfamiliar=(~a[~known]).mean() if (~known).any() else np.nan))


def main(name, seed=0):
    ch, rows, gone = Channel(name), [], []
    _, g = ch.folds()
    y = ch.d.y.to_numpy()
    cal = Calibration.fit(cross(ch, ch.dev, g, seed=seed))
    parts = []
    for v in pd.unique(g):       # each dev source predicted by a model that did not see it, unfamiliar materials included
        te, f = ch.dev[g == v], Fitted(ch, ch.dev[g != v], seed)
        d = decide(cal, f.raw(ch.X[te], ch.M[te], ch.z(te)), f.classes)
        parts.append((y[te], named(y[te], f.classes), {m: (f.classes[b], a) for m, (b, a) in d.items()}))
    for m in RULES:
        Y, K = (np.concatenate([p[i] for p in parts]) for i in (0, 1))
        L, A = (np.concatenate([p[2][m][i] for p in parts]) for i in (0, 1))
        U = np.isin(Y, list(UNSEEN | THIN))
        rows.append(dict(sources="dev, one left out in turn", rule=m, known_records=int(K.sum()), answers_known=A[K].mean(), right_when_answered=(L == Y)[K & A].mean(),
                         unfamiliar_records=int(U.sum()), abstains_unfamiliar=(~A[U]).mean() if U.any() else np.nan))
    f = Fitted(ch, ch.dev, seed)
    tally(rows, "held out", y[ch.test], f.classes, decide(cal, f.raw(ch.X[ch.test], ch.M[ch.test], ch.z(ch.test)), f.classes))
    for c in sorted(set(y[ch.dev]) - UNSEEN - THIN):
        te = ch.test[y[ch.test] == c]
        if len(te) >= 5:
            f = Fitted(ch, ch.dev[y[ch.dev] != c], seed)
            gone.append(dict(removed=c, records=len(te), specimens=ch.d.specimen.iloc[te].nunique(), **{m: round(float((~a).mean()), 3) for m, (_, a) in decide(cal, f.raw(ch.X[te], ch.M[te], ch.z(te)), f.classes).items()}))
    out = dict(rules=json.loads(pd.DataFrame(rows).round(4).to_json(orient="records")), removed_class_abstained=gone)
    (ROOT / f"results/agree_{name}_seed{seed}.json").write_text(json.dumps(out, indent=1))
    print(pd.DataFrame(rows).round(3).to_string()); print(pd.DataFrame(gone).to_string())


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("channel"); a.add_argument("--seed", type=int, default=0)
    a = a.parse_args()
    main(a.channel, a.seed)
