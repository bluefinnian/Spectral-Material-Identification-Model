"""The shareable models on every laboratory: python -m share.laboratories

The fixed held-out laboratories can be lucky or unlucky. Here each development laboratory is left out of training in turn (small ones together), and its answers are put beside those for the
fixed held-out ones, so every laboratory is scored by a model that never saw it -> share/all_laboratories_{infrared,raman,dsc}.csv
The settings were chosen on the development laboratories, so this shows the spread and is not a fresh test. TGA is scored this way already (share/thermal.py).
"""
import sys

import numpy as np, pandas as pd

from agents.harvest import ROOT
from ident import names as untaught, nitrile
from ident.channels import Calibration, Channel, dev_predictions, named, thin
from ident.ranking import lines

from . import thermal
from .licences import restrict


def spectra(name):
    """As share/score.py answers, from the predictions each laboratory got while it was left out."""
    ch = restrict(Channel(name)); o = dev_predictions(ch); cal = Calibration.fit(o); c = o.classes
    d = ch.d.iloc[o.idx]; z = lines(d)
    P, S = (np.stack([nitrile.reweigh(p, c, name, v) for p, v in zip(cal.proba(dict(search=o.search, model=o.model), m), z)]) for m in ("model", "search"))
    both, best = (P + S) / 2, P.argmax(1)
    ok = ((1 - P <= cal.q["model"]).sum(1) == 1) & (o.top >= cal.novel) & ~thin(c, best) & (S.argmax(1) == best)
    n, _ = untaught.of(name, ch); dev = set(ch.d.record_id.iloc[ch.dev])
    for g in pd.unique(o.group[ok]):
        q = np.flatnonzero(ok & (o.group == g)); own = set(d.record_id[o.group == g]) | set(ch.d.record_id[ch.d.source.isin(set(d.source[o.group == g]))])
        ok[q] = n.closer(ch.X[o.idx[q]], ch.M[o.idx[q]], list(c[best[q]]), o.top[q], use=n.t.record_id.isin(dev - own).to_numpy()) == ""
    order, y = np.argsort(-both, 1, kind="stable"), d.y.to_numpy(); at = c[order] == y[:, None]
    return pd.DataFrame(dict(record_id=d.record_id.to_numpy(), source=d.source.to_numpy(), y=y, known=named(y, c), first=c[order[:, 0]], place=np.where(at.any(1), at.argmax(1) + 1, 0), named=ok, name=c[best]))


def dsc():
    ch = thermal.channel("dsc"); o, cal = thermal.calibrated(ch, ch.dev[ch.open[ch.dev]])
    return thermal.scored(ch, o.idx, cal, dict(search=o.search, model=o.model, top=o.top), o.classes)


def main(names):
    for c in names:
        t = pd.concat([pd.read_csv(ROOT / f"share/held_out_{c}_open.csv").assign(part="held out"), (dsc() if c == "dsc" else spectra(c)).assign(part="development")])
        t = t[t.known][["record_id", "source", "y", "place", "named", "name", "part"]]; t.to_csv(ROOT / f"share/all_laboratories_{c}.csv", index=False)
        for p, k in [*t.groupby("part"), ("all", t)]:
            g = k.groupby("source").place; first = g.agg(lambda v: (v == 1).mean())
            print(c, p, dict(records=len(k), laboratories=k.source.nunique(), pooled=round((k.place == 1).mean(), 3), each_laboratory=round(first.mean(), 3), five=round(g.agg(lambda v: v.between(1, 5).mean()).mean(), 3), none_right=int((first == 0).sum()), named=round(k.groupby("source").named.mean().mean(), 3), right_when_named=round((k.name == k.y)[k.named].mean(), 3)), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or ("infrared", "raman", "dsc"))
