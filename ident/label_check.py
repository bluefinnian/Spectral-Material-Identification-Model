"""Training labels that the spectrum itself contradicts: python -m ident.label_check  -> data/label_doubts.csv

Only development sources are looked at; the held-out ones stay as their sources labelled them. The rules are band assignments, not a model:
  - polystyrene must show its ring line at 698 cm-1;
  - polystyrene and PVC hold no nitrile, so a clear line near 2237 cm-1 (ident/nitrile.py) rules them out.
Records on the list are left out of training and of every development score. They are not given another label.
On corpus version 5, where ident/relabel.py's proposals are already in, no record is left on the list.
"""
import numpy as np, pandas as pd, pyarrow.parquet as pq

from agents.harvest import OUT, ROOT

from . import data
from .nitrile import RATE, strength

FILE = ROOT / "data/label_doubts.csv"
RING = .05      # height at 698 cm-1 in a spectrum of unit length, far below any clean PS spectrum; a weak or dirty one passes


def main():
    d, X, M = data.load("infrared", doubts=False)
    ax = data.SPECS["infrared"].axis
    k = (ax >= 692) & (ax <= 704)
    d["ring"] = np.where(M[:, k].all(1), X[:, k].max(1), np.nan)
    d = d[d.dev & d.y.isin(["PS", "PVC"])]
    rows = []
    for s, g in d.groupby("source"):
        t = pq.read_table(OUT / f"{s}.parquet", columns=["record_id", "axis", "values", "value_kind"]).to_pandas().set_index("record_id")
        for r in g.itertuples():
            a = t.loc[r.record_id]
            z = strength(a.axis, a["values"], a.value_kind)
            why = [w for w, bad in (("shows a nitrile line near 2237 cm-1", z is not None and z > RATE["infrared"][0]), ("no ring line at 698 cm-1", r.y == "PS" and r.ring < RING)) if bad]
            rows.append(dict(record_id=r.record_id, source=s, specimen=r.specimen, label=r.y, nitrile=z, ring=r.ring, reason="; ".join(why)))
    t = pd.DataFrame(rows)
    t[t.reason != ""].round(3).to_csv(FILE, index=False)
    print(t.assign(out=t.reason != "").groupby(["label", "source"]).agg(records=("out", "size"), doubted=("out", "sum"), specimens=("specimen", "nunique"), ring_low=("ring", lambda v: v.quantile(.05)), ring_median=("ring", "median")).round(2).to_string())
    print(t[t.reason != ""].groupby(["label", "reason"]).size().to_string())
    print(np.histogram(t[t.label == "PS"].ring.dropna(), bins=np.arange(0, .75, .05)))


if __name__ == "__main__":
    main()
