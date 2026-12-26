"""What to do with the training labels that their own spectrum contradicts: python -m ident.relabel  -> data/label_proposals.csv

A record on data/label_doubts.csv gets a new label only when both of these say the same:
  1. the identifier trained without that record's source and without any doubted record: model and library search agree, and its usual limit for naming is met;
  2. the lines of the proposed plastic are there (LINES), which were chosen from its structure and are counted below on spectra nobody doubts.
Every other record stays out of training. The label of the source is kept beside the new one.

This was run on corpus version 4. Version 5 carries the result (label_basis relabelled or doubtful), so the list of doubts is empty there and there is nothing left to propose.
"""
import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import channels as C, data
from .label_check import FILE as DOUBTS
from .nitrile import RATE, reweigh

FILE = ROOT / "data/label_proposals.csv"
# cm-1: least height over a straight line between its shoulders, in a spectrum of unit length
LINES = {"PP": {1376: .025, 1167: .005, 998: .005, 973: .005},      # methyl group; the three lines of the helix
         "PE": {1462: .025, 720: .02},                              # CH2 bending and rocking
         "ABS": {698: .05, 966: .02}}                               # styrene ring, butadiene; the nitrile line comes on top
NOT = {"PE": {1376: .025}, "PP": {698: .025}}                       # too much of this line rules the plastic out


def height(X, axis, line):
    k = lambda a, b: (axis >= line + a) & (axis <= line + b)
    return X[:, k(-6, 6)].max(1) - (X[:, k(-22, -12)].mean(1) + X[:, k(12, 22)].mean(1)) / 2


def shows(X, axis, plastic, nitrile=None):
    ok = np.all([height(X, axis, n) >= v for n, v in LINES[plastic].items()], 0) & np.all([height(X, axis, n) < v for n, v in NOT.get(plastic, {}).items()] or [np.ones(len(X), bool)], 0)
    return ok & (np.nan_to_num(np.asarray(nitrile, float)) > RATE["infrared"][0]) if plastic == "ABS" else ok


def main(seed=0):
    d, X, M = data.load("infrared", doubts=False)
    t = pd.read_csv(DOUBTS).set_index("record_id")
    ch = C.Channel("infrared")
    cal, where, rows = C.Calibration.fit(C.dev_predictions(ch, seed)), pd.Series(np.arange(len(d)), index=d.record_id), []
    for s, g in t.groupby("source"):
        f, i = C.Fitted(ch, ch.dev[(ch.d.source.iloc[ch.dev] != s).to_numpy()], seed), where[g.index].to_numpy()
        r = f.raw(X[i], M[i])
        P, S, old = cal.proba(r, "model"), cal.proba(r, "search"), r["top"] >= cal.novel
        for j, (rec, a) in enumerate(g.iterrows()):
            p, q = (reweigh(v[j], f.classes, "infrared", a.nitrile) for v in (P, S))
            m = f.classes[p.argmax()]
            sure = bool((1 - p <= cal.q["model"]).sum() == 1 and old[j] and m == f.classes[q.argmax()])
            lines = bool(m in LINES and shows(X[i[j]][None], ch.axis, m, [a.nitrile])[0])
            new = m if sure and lines and m != a.label else None
            rows.append(dict(record_id=rec, source=s, specimen=a.specimen, source_label=a.label, reason=a.reason, model=m, model_p=round(float(p.max()), 3), search=f.classes[q.argmax()], identifier_names_it=sure, lines_there=lines, new_label=new, action="relabel" if new else "leave out"))
    t = pd.DataFrame(rows)
    t.to_csv(FILE, index=False)
    print(t.groupby(["source", "source_label", "action", t.new_label.fillna("")]).size().to_string())
    c = ~d.record_id.isin(t.record_id) & d.dev                      # how often the lines are there in spectra nobody doubts
    from .nitrile import measured
    z = d.record_id.map(measured("infrared").set_index("record_id").z)
    for p in LINES:
        k = shows(X, ch.axis, p, z)
        by = [f"{y} {k[c & (d.y == y)].mean():.1%} of {(c & (d.y == y)).sum()}" for y in ("PP", "PE", "ABS", "PS", "PVC", "SAN", "PET", "PA", "PU", "EVA")]
        print(f"lines of {p}:", ", ".join(by))


if __name__ == "__main__":
    main()
