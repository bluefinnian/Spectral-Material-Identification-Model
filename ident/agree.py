"""The second-opinion rule: answer only when the trained model is sure and the library search names the same material. python -m ident.agree

It has no setting to tune. It was added after the first held-out run showed the model naming materials it had never been taught, so its held-out numbers
are a second look at those sources and are reported as such. The dev numbers here were not used by anything else and are the cleaner check.
Unfamiliar materials are the records the corpus only knows as "other polymer" and "other crystalline", the plastics that are taught but never named (data.THIN), plus one class at a time removed from training.
"""
import argparse, hashlib, json, pickle

import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import names
from .channels import MODEL, SEARCH, Calibration, Channel, Fitted, dev_predictions, named
from .data import THIN, UNSEEN

RULES = ("search", "model", "agree", "agree, nothing untaught closer")


def decide(cal, r, classes, closer=None):
    """{rule: (label index, answered)}. closer(labels, top correlations): the untaught material that is closer than any taught one, or "" (ident/names.py)."""
    out = {m: cal.decide(r, m, classes=classes)[1:3] for m in ("search", "model")}
    b, a = out["model"]
    a = a & (out["search"][0] == b)
    return out | {"agree": (b, a), RULES[3]: (b, a & (closer(classes[b], r["top"]) == "") if closer else a)}


def own_names(ch):
    """The name each record of the channel goes by in the corpus, more exact than its class."""
    from .data import grades
    g = grades().reindex(ch.d.record_id).to_numpy()
    raw = names.raw(ch.name).reindex(ch.d.record_id).to_numpy()
    return np.where(pd.notna(g), g, raw).astype(str)


def foreign(own, answers):
    """False where the name given is one the material is a variety of: an unnamed polyester called PET, a propylene copolymer called PP."""
    return np.array([not names.variety([o], a)[0] for o, a in zip(own, answers)], bool)


def tally(rows, where, y, classes, d, own):
    known = named(y, classes)
    for m, (b, a) in d.items():
        hit = classes[b] == y
        k = known & a
        rows.append(dict(sources=where, rule=m, known_records=int(known.sum()), answers_known=a[known].mean(), right_when_answered=hit[k].mean() if k.any() else np.nan,
                         unfamiliar_records=int((~known).sum()), abstains_unfamiliar=(~a[~known]).mean() if (~known).any() else np.nan,
                         no_wrong_name_unfamiliar=(~(a & foreign(own, classes[b])))[~known].mean() if (~known).any() else np.nan))


def raw(ch, train, te, seed):
    """(classes, raw output on te) of an identifier trained on train. Kept in cache/, so that the rules can be compared again without training again."""
    ids = ch.d.record_id.to_numpy()
    f = ROOT / f"cache/agree_{ch.name}_{hashlib.sha256('|'.join([str(seed), str(MODEL[ch.name]), str(SEARCH[ch.name]), *ids[train], *ch.d.y.iloc[train], '>', *ids[te]]).encode()).hexdigest()[:12]}.pkl"
    if f.exists():
        return pickle.loads(f.read_bytes())
    m = Fitted(ch, train, seed)
    out = m.classes, m.raw(ch.X[te], ch.M[te], ch.z(te))
    f.write_bytes(pickle.dumps(out))
    return out


def main(name, seed=0, removed=True):
    ch, rows, gone = Channel(name), [], []
    _, g = ch.folds()
    y = ch.d.y.to_numpy()
    cal = Calibration.fit(dev_predictions(ch, seed))
    parts, own = [], own_names(ch)
    far = names.of(name, ch)[0] if name in ("infrared", "raman") else None
    if far:
        home = far.t.record_id.map(dict(zip(ch.d.record_id.iloc[ch.dev], g)))      # the development fold an untaught spectrum is in, none for held-out sources

    def brake(i, use):
        return (lambda labels, top: far.closer(ch.X[i], ch.M[i], labels, top, (home.notna() & use).to_numpy())) if far else None
    for v in pd.unique(g):       # each dev source predicted by a model that did not see it, unfamiliar materials included
        te = ch.dev[g == v]
        cl, r = raw(ch, ch.dev[g != v], te, seed)
        d = decide(cal, r, cl, brake(te, home != v) if far else None)
        parts.append((y[te], own[te], named(y[te], cl), {m: (cl[b], a) for m, (b, a) in d.items()}))
    for m in RULES:
        Y, O, K = (np.concatenate([p[i] for p in parts]) for i in (0, 1, 2))
        L, A = (np.concatenate([p[3][m][i] for p in parts]) for i in (0, 1))
        U = np.isin(Y, list(UNSEEN | THIN))
        rows.append(dict(sources="dev, one left out in turn", rule=m, known_records=int(K.sum()), answers_known=A[K].mean(), right_when_answered=(L == Y)[K & A].mean(),
                         unfamiliar_records=int(U.sum()), abstains_unfamiliar=(~A[U]).mean() if U.any() else np.nan, no_wrong_name_unfamiliar=(~(A & foreign(O, L)))[U].mean() if U.any() else np.nan))
    cl, r = raw(ch, ch.dev, ch.test, seed)
    tally(rows, "held out", y[ch.test], cl, decide(cal, r, cl, brake(ch.test, True)), own[ch.test])
    for c in sorted(set(y[ch.dev]) - UNSEEN - THIN) if removed else ():
        te = ch.test[y[ch.test] == c]
        if len(te) >= 5:
            cl, r = raw(ch, ch.dev[y[ch.dev] != c], te, seed)
            gone.append(dict(removed=c, records=len(te), specimens=ch.d.specimen.iloc[te].nunique(), **{m: round(float((~a).mean()), 3) for m, (_, a) in decide(cal, r, cl, brake(te, True)).items()}))
    if not removed:         # the slow part: keep what an earlier run found
        gone = json.loads((ROOT / f"results/agree_{name}_seed{seed}.json").read_text())["removed_class_abstained"]
    out = dict(rules=json.loads(pd.DataFrame(rows).round(4).to_json(orient="records")), removed_class_abstained=gone)
    (ROOT / f"results/agree_{name}_seed{seed}.json").write_text(json.dumps(out, indent=1))
    print(pd.DataFrame(rows).round(3).to_string()); print(pd.DataFrame(gone).to_string())


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("channel"); a.add_argument("--seed", type=int, default=0); a.add_argument("--keep-removed", action="store_true")
    a = a.parse_args()
    main(a.channel, a.seed, not a.keep_removed)
