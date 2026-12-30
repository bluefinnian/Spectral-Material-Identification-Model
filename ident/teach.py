"""Which of the new materials may the identifier name? python -m ident.teach infrared raman dsc  -> results/teach_<channel>.csv

Development sources only. Each laboratory is left out in turn and predicted from the others, once with the class list of corpus version 5 and once with data.CANDIDATES added.
Set before looking: a new class may be named when it is found in at least two laboratories the training had not seen, at least half the time in the average laboratory, and at least
nine in ten of the spectra given its name are really it. Those go into data.TEACH. The rest are not taught: together they cost the materials taught before more than they brought.
"""
import sys

import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import data
from .channels import Channel, cross


def laboratories(ch):
    """The split files' group of each development record: everything one laboratory measured. Small ones are pooled, as in the scores."""
    f = ("dsc_tga_polymer", "dsc_tga_inorganic") if ch.name in ("dsc", "tga") else (ch.name,)
    g = pd.concat([pd.read_csv(ROOT / f"splits/grouped_{k}.csv") for k in f]).drop_duplicates("record_id").set_index("record_id").group
    d = ch.d.iloc[ch.dev]
    g = d.record_id.map(g).fillna(d.source).astype(str)
    new = d.y.isin(data.CANDIDATES.get(ch.name, ()))
    big = g.map(g[~d.y.isin(data.UNSEEN)].value_counts()).fillna(0) >= (5 if ch.name in ("dsc", "tga") else 25)
    # a small laboratory with a new class must not share a fold with another laboratory of that class, or the class would vanish from the training
    fold = np.where(big, g, "pooled")
    for c in d.y[new].unique():
        for i, k in enumerate(sorted(set(g[(d.y == c) & ~big]))):
            fold[(g == k).to_numpy()] = f"pooled {i % 4}"
    return g.to_numpy(), fold


def predict(ch, fold, seed, classes=None):
    idx = ch.dev if classes is None else ch.dev[ch.d.y.iloc[ch.dev].isin(classes).to_numpy()]
    o = cross(ch, idx, fold if classes is None else fold[ch.d.y.iloc[ch.dev].isin(classes).to_numpy()], seed=seed)
    return pd.DataFrame(dict(y=o.y, search=o.classes[np.nanargmax(o.search, 1)], model=o.classes[np.nanargmax(o.model, 1)]), index=o.idx)


def by_laboratory(hit, lab):
    return hit.groupby(lab).mean()


def main(name, seed=0):
    data.TEACH = data.CANDIDATES
    ch = Channel(name)
    lab, fold = laboratories(ch)
    lab = pd.Series(lab, index=ch.dev)
    new = set(data.CANDIDATES.get(name, ()))
    old = set(ch.d.y) - new - data.UNSEEN
    b, a = predict(ch, fold, seed), predict(ch, fold, seed, old)
    both = lambda t: (t.search == t.model)
    rows = []
    for c in sorted(new & set(b.y)):
        k = b[b.y == c]
        named = b[(b.model == c) & both(b)]
        r = by_laboratory(k.model == c, lab[k.index])
        rows.append(dict(channel=name, material=c, records=len(k), laboratories=len(r), found_model=(k.model == c).mean(), found_search=(k.search == c).mean(), found_average_laboratory=r.mean(),
                         laboratories_found=int((r >= .5).sum()), given_this_name=len(named), really_it=(named.y == c).mean() if len(named) else np.nan, mostly_called=k.model.value_counts().index[0]))
    if not rows:
        return print(name, "no new material was measured in two laboratories")
    t = pd.DataFrame(rows)
    t["may_be_named"] = (t.laboratories_found >= 2) & (t.found_average_laboratory >= .5) & (t.really_it >= .9)
    k = b[b.y.isin(old)].index.intersection(a.index)
    for m in ("search", "model"):
        x, z = ((q.loc[k, m] == q.loc[k, "y"]) for q in (a, b))
        t[f"taught_before_{m}_without"], t[f"taught_before_{m}_with"] = by_laboratory(x, lab[k]).mean(), by_laboratory(z, lab[k]).mean()
    lost = b.loc[k][(b.loc[k].model != b.loc[k].y) & b.loc[k].model.isin(new)]
    t.round(4).to_csv(ROOT / f"results/teach_{name}.csv", index=False)
    b.assign(laboratory=lab[b.index]).to_csv(ROOT / f"results/logs/teach_{name}_pred.csv")
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print(t.round(2).to_string())
    print("taken from a material taught before:", lost.groupby(["y", "model"]).size().sort_values(ascending=False).head(15).to_dict())


if __name__ == "__main__":
    for c in sys.argv[1:]:
        main(c)
