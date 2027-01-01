"""Infrared and Raman of one sample together, for the shareable model: python -m share.together FOLDER

The rule is ident/fusion.py's. Weights and the answering limits are set on cases built from the open development laboratories, each predicted without itself. The scores come from
held-out laboratories. Cases are assembled: the two spectra show the same material and come from different specimens.
"""
import json, sys
from pathlib import Path

import numpy as np, pandas as pd

from agents.harvest import ROOT

from ident import fusion, nitrile
from ident.channels import Calibration, Channel, balanced_weights, dev_predictions, named
from ident.ranking import lines

from .export import fitted
from .licences import restrict

PAIR = ("infrared", "raman")


def pools(seed=0):
    """(materials, development cases by technique, held-out cases, how reliable each technique is, the predictions behind them)"""
    dev, test, rel, classes = {}, {}, {}, {}
    keep = {}
    for k in PAIR:
        ch = restrict(Channel(k)); o = dev_predictions(ch, seed); cal, f = Calibration.fit(o), fitted(ch, ch.dev, seed)
        keep[k] = ch, o, cal, f; classes[k] = f.classes
    U = sorted({c for v in classes.values() for c in v})
    for k, (ch, o, cal, f) in keep.items():
        q, spec, y = fusion.conflict_q(o, cal, "model"), (ch.d.source + "|" + ch.d.specimen).to_numpy(), ch.d.y.to_numpy()
        re = lambda P, c, i: np.stack([nitrile.reweigh(p, c, k, z) for p, z in zip(P, lines(ch.d.iloc[i]))])
        P = re(cal.proba(dict(model=o.model)), o.classes, o.idx)
        rel[k] = float((balanced_weights(o.group) * (o.classes[P.argmax(1)] == o.y)).sum())
        dev[k] = fusion._pool(o.y, spec[o.idx], fusion.evidence(k, o.classes, P, o.top < cal.novel, q, cal.q["model"]), U)
        r = f.raw(ch.X[ch.test], ch.M[ch.test]); i = named(y[ch.test], f.classes)
        P, S = re(cal.proba(r, "model"), f.classes, ch.test), re(cal.proba(r, "search"), f.classes, ch.test)
        ev = fusion.evidence(k, f.classes, P, r["top"] < cal.novel, q, cal.q["model"])
        for e, p, s in zip(ev, P, S):
            e.alone = e.alone and p.argmax() == s.argmax()
        test[k] = fusion._pool(y[ch.test][i], spec[ch.test][i], [e for e, j in zip(ev, i) if j], U)
    return U, dev, test, rel, keep


def main(out, seed=0):
    U, dev, test, rel, _ = pools(seed)
    dc = fusion.build_cases(dev, np.random.default_rng(seed), 150)
    weight = {k: 1. for k in PAIR}
    loss = lambda w: -np.mean([np.log(max(fusion.combine(list(c.values()), U, w)[U.index(y)], 1e-9)) for y, c in dc])
    for k in PAIR:
        weight[k] = min([.25, .5, 1.], key=lambda g: loss({**weight, k: g}))
    limit = fusion.fit_limits(dc, list(PAIR), U, rel, weight)
    cases, rows = fusion.build_cases(test, np.random.default_rng(seed + 1), 200), []
    cases = [(y, c) for y, c in cases if len(c) == 2]
    for y, c in cases:
        d = fusion.decide(list(c.values()), U, limit, rel, weight)
        rows.append(dict(y=y, status=d["status"], together=d["best"] == y, named=d["answer"] is not None, right=d["answer"] == y, five=y in [U[i] for i in np.argsort(-d["p"])[:5]], **{k: fusion.top(e) == y for k, e in c.items()}))
    t = pd.DataFrame(rows); t.to_csv(ROOT / "share/together.csv", index=False)
    m = t.groupby("y")[["infrared", "raman", "together", "five", "named"]].mean()
    s = dict(materials=len(m), cases=len(t), infrared=t.infrared.mean(), raman=t.raman.mean(), together=t.together.mean(), five=t.five.mean(), named=t.named.mean(), right_when_named=t.right[t.named].mean(), conflict=(t.status == "CONFLICT").mean())
    print(m.round(2).to_string()); print({k: round(float(v), 3) for k, v in s.items()}); print(weight, limit)
    (Path(out) / "together.json").write_text(json.dumps(dict(universe=U, weight=weight, limit=limit["infrared+raman"], reliability=rel)))
    (ROOT / "share/together.json").write_text(json.dumps({k: round(float(v), 4) for k, v in s.items()}))


if __name__ == "__main__":
    main(sys.argv[1])
