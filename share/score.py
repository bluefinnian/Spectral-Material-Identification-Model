"""The shareable model beside the full one, on the same held-out laboratories: python -m share.score infrared full|open

Both are trained on development laboratories only, with the code in ident/. "open" sees only records whose licence allows sharing. A name counts only when every rule of the
tool allows it: one material left, familiar sample, model and search agree, and no untaught material closer.
"""
import json, sys

import numpy as np, pandas as pd

from agents.harvest import ROOT

from ident import names as untaught, nitrile
from ident.channels import Calibration, Channel, dev_predictions, named, thin
from ident.ranking import lines

from .export import fitted
from .licences import restrict


def answers(ch, f, cal, idx, names, use):
    """One row per record of idx: the list the tool would show, and the name if it gives one. use: which untaught spectra may hold a name back."""
    r = f.raw(ch.X[idx], ch.M[idx])
    c, d = f.classes, ch.d.iloc[idx]
    z = lines(d)
    _, _, _, _, new = cal.decide(r, "model", classes=c)
    P, S = (np.stack([nitrile.reweigh(p, c, ch.name, v) for p, v in zip(cal.proba(r, m), z)]) for m in ("model", "search"))
    both = (P + S) / 2
    best = P.argmax(1)
    ans = ((1 - P <= cal.q["model"]).sum(1) == 1) & ~new & ~thin(c, best) & (S.argmax(1) == best)
    near = names.closer(ch.X[idx], ch.M[idx], list(c[best]), r["top"], use=use)
    ans &= near == ""
    o = np.argsort(-both, 1, kind="stable")
    y = d.y.to_numpy()
    at = c[o] == y[:, None]
    return pd.DataFrame(dict(record_id=d.record_id.to_numpy(), source=d.source.to_numpy(), y=y, known=named(y, c), first=c[o[:, 0]], place=np.where(at.any(1), at.argmax(1) + 1, 0), named=ans, name=c[best], nearer=near, novel=new, top=r["top"]))


def main(channel, which, seed=0):
    ch = Channel(channel)
    if which == "open":
        restrict(ch)
    o = dev_predictions(ch, seed)
    cal, f = Calibration.fit(o), fitted(ch, ch.dev, seed)
    n, _ = untaught.of(channel, ch)
    use = n.t.record_id.isin(set(ch.d.record_id.iloc[ch.dev])).to_numpy()
    t = answers(ch, f, cal, ch.test, n, use)
    t.to_csv(ROOT / f"share/held_out_{channel}_{which}.csv", index=False)
    k = t[t.known]
    print(json.dumps(dict(channel=channel, model=which, trained_on=len(f.lib.y), classes=len(f.classes), records=len(k), first=round((k.place == 1).mean(), 4), five=round(k.place.between(1, 5).mean(), 4), named=round(k.named.mean(), 4),
                          right_when_named=round((k.name == k.y)[k.named].mean(), 4), unknown=int((~t.known).sum()), unknown_named=round(t[~t.known].named.mean(), 4), untaught_spectra=int(use.sum()), on_file_leads_known=round(((k.nearer != "") | k.novel).mean(), 4), on_file_leads_unknown=round(((t.nearer != "") | t.novel)[~t.known].mean(), 4), missing=sorted(set(t.y) - set(f.classes)))))


if __name__ == "__main__":
    main(*sys.argv[1:3])
