"""In which order to list the materials: python -m ident.ranking

The model and the library search make different mistakes, so the list is ordered by the mean of their calibrated probabilities. That was decided on the development laboratories, each left
out in turn; training longer and averaging three random starts were tried there too and added almost nothing on top. The rule for giving a name is unchanged. The held-out records are scored
with a model of the development laboratories, the one behind results/pred_*.csv (the delivered tool also holds the test laboratories). "line" adds the nitrile line, as the tool does (ident/nitrile.py).
"""
import numpy as np, pandas as pd, pyarrow.parquet as pq

from agents.harvest import OUT, ROOT

from . import nitrile
from .channels import BOTH, Calibration, Channel, Fitted, dev_predictions, named


def lines(d):
    """Strength of the nitrile line of every record in d."""
    z = {}
    for s, q in d.groupby("source"):
        t = pq.read_table(OUT / f"{s}.parquet", columns=["record_id", "axis", "values", "value_kind"]).to_pandas()
        z |= {r.record_id: nitrile.strength(r.axis, r.values, r.value_kind) for r in t[t.record_id.isin(set(q.record_id))].itertuples()}
    return d.record_id.map(z).to_numpy(float)


def ranks(ch, idx, r, cal, classes):
    """One row per record: first material and place of the right one, by each way of ranking."""
    d, classes = ch.d.iloc[idx], np.asarray(classes)
    out = pd.DataFrame(dict(record_id=d.record_id.to_numpy(), y=d.y.to_numpy(), known=named(d.y.to_numpy(), classes), source=d.source.to_numpy(), specimen=d.specimen.to_numpy()))
    z = lines(d)
    M, S = np.nan_to_num(cal.proba(r, "model")), np.nan_to_num(cal.proba(r, "search"))
    for tail in ("", " line"):
        if tail:
            M, S = (np.stack([nitrile.reweigh(p, classes, ch.name, v) for p, v in zip(X, z)]) for X in (M, S))
        for k, P in (("search", S), ("model", M), ("both", (M + S) / 2)):
            o = np.argsort(-P, axis=1, kind="stable")
            at = classes[o] == out.y.to_numpy()[:, None]
            out[k + tail], out[k + tail + " place"] = classes[o[:, 0]], np.where(at.any(1), at.argmax(1) + 1, 0)
    return out


def summary(t, channel, part):
    t, rows = t[t.known], []
    for k in ("search", "model", "both", "search line", "model line", "both line"):
        p = t[k + " place"]
        first, five = p == 1, p.between(1, 5)
        rows.append(dict(channel=channel, part=part, ranked_by=k, records=len(t), sources=t.source.nunique(), first=first.mean(), first_average_source=first.groupby(t.source).mean().mean(), five=five.mean(),
                         five_average_source=five.groupby(t.source).mean().mean(), ps_first=first[t.y == "PS"].mean(), abs_first=first[t.y == "ABS"].mean()))
    return rows


if __name__ == "__main__":
    rows = []
    for c in ("infrared", "raman"):
        ch = Channel(c)
        o = dev_predictions(ch, 0)
        f, cal = Fitted(ch, ch.dev, 0), Calibration.fit(o)
        rows += summary(ranks(ch, o.idx, dict(search=o.search, model=o.model, top=o.top), cal, o.classes), c, "dev, one left out in turn")
        t = ranks(ch, ch.test, f.raw(ch.X[ch.test], ch.M[ch.test]), cal, f.classes)
        rows += summary(t, c, "held out")
        was = pd.read_csv(ROOT / f"results/pred_{c}_seed0.csv").set_index("record_id").model_label.reindex(t.record_id)
        print(c, "same model as in the main table:", round(float((was.to_numpy() == t.model.to_numpy()).mean()), 4), flush=True)
        t.to_csv(ROOT / f"results/ranking_{c}.csv", index=False)
    r = pd.DataFrame(rows)
    r.round(4).to_csv(ROOT / "results/ranking.csv", index=False)
    pd.set_option("display.width", 250); print(r.round(3).to_string())
