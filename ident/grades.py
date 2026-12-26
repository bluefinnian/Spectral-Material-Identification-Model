"""Second step: once the class is known, which grade? python -m ident.grades

PE: high density (HDPE) or branched (LDPE, LLDPE, ULDPE). Nylon: PA6 or PA66. Polyester: PET or PBT.
Heating DSC decides by the melting peak (thermal.grade, windows set on published values), a density decides by the usual density classes, and an infrared spectrum gives a
lean for PE only: a logistic regression on the first derivative, trained on the development sources. It says nothing unless it is SURE on one side.
Raman and the infrared of nylons were tried the same way and did not work on laboratories left out, so they give no grade. Their numbers are in the table too.
"""
import json

import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import thermal
from .data import load
from .preprocess import derivative

SIDES = {"PE": ("LDPE or LLDPE", "HDPE"), "PA": ("PA66", "PA6")}
GRADE = {"PE": dict(HDPE=1, LDPE=0, LLDPE=0, ULDPE=0), "PA": dict(PA6=1, PA66=0)}
SURE = .85


def features(X, M):
    D = derivative(X, M)[0]
    return D / (np.linalg.norm(D, axis=1, keepdims=True) + 1e-9)


def fit(F, y, source):
    """Every laboratory and grade counts equally."""
    from sklearn.linear_model import LogisticRegression
    k = pd.Series([f"{a} {b}" for a, b in zip(source, y)])
    w = k.map(1 / k.value_counts()).to_numpy()
    return LogisticRegression(C=100., max_iter=1000).fit(F, y, sample_weight=w * len(y) / w.sum())


def lean(p, family):
    return None if .5 - (SURE - .5) < p < SURE else SIDES[family][int(p > .5)]


def by_density(v, family):
    """The usual density classes of polyethylene, g/cm3 at 23 degC, for unfilled material: from 0.941 high, up to 0.925 low, medium between."""
    return None if family != "PE" else "HDPE" if v >= .941 else "LDPE or LLDPE" if v <= .925 else "MDPE"


def curves(name, family):
    d, X, M = load(name)
    i = np.flatnonzero(d.grade.isin(GRADE[family]).to_numpy())
    return d.iloc[i].reset_index(drop=True), features(X[i], M[i]), d.grade.iloc[i].map(GRADE[family]).to_numpy(int)


def trained(family="PE", without=()):
    """The infrared model for the delivered file: all sources."""
    d, F, y = curves("infrared", family)
    k = ~d.source.isin(without).to_numpy()
    d, F, y = d[k], F[k], y[k]
    return fit(F, y, d.source.to_numpy())


def spectra(name, family):
    d, F, y = curves(name, family)
    s, dev, p = d.source.to_numpy(), d.dev.to_numpy(), np.full(len(d), np.nan)
    for g in np.unique(s[dev]):
        a, b = dev & (s != g), dev & (s == g)
        if len(set(y[a])) == 2:
            p[b] = fit(F[a], y[a], s[a]).predict_proba(F[b])[:, 1]
    if (~dev).any():
        p[~dev] = fit(F[dev], y[dev], s[dev]).predict_proba(F[~dev])[:, 1]
    return pd.DataFrame(dict(read_from=name, family=family, record_id=d.record_id, source=s, grade=d.grade, part=np.where(dev, "dev, one laboratory left out", "held out"), p=p,
                             truth=[SIDES[family][v] for v in y], best=[SIDES[family][int(v > .5)] if v == v else None for v in p], said=[lean(v, family) if v == v else None for v in p]))


def heating():
    from .channels import Channel
    ch, rows = Channel("dsc"), []
    for i in np.flatnonzero(ch.pure):
        r, g = ch.d.iloc[i], ch.d.grade.iloc[i]
        g = g if isinstance(g, str) else r.material_label
        f = "PE" if g in GRADE["PE"] else "PA" if g in GRADE["PA"] else "PET" if g in ("PET", "PBT") else None
        if not f or json.loads(r.conditions).get("segment") == "cooling" or ch.read[i]["segment"] == "cooling":
            continue
        s = thermal.grade(ch.read[i]["transitions"]).get(f)
        t = SIDES[f][GRADE[f][g]] if f in GRADE else g
        rows.append(dict(read_from="DSC, heating", family=f, record_id=r.record_id, source=r.source, grade=g, part="windows set beforehand", truth=t, best=s, said=None if s is None or "undecided" in s else s))
    return pd.DataFrame(rows)


def table(t):
    t = t[t.best.notna()].copy()
    t["hit"], t["sure"] = t.best == t.truth, t.said.notna()
    out = []
    for (r, f, p), g in t.groupby(["read_from", "family", "part"], sort=False):
        cell = g.groupby(["source", "truth"]).hit.mean()
        out.append(dict(read_from=r, family=f, part=p, records=len(g), laboratories=g.source.nunique(), right_if_forced=g.hit.mean(), mean_over_laboratories=cell.mean(), says=g.sure.mean(), right_when_it_says=(g.said == g.truth)[g.sure].mean(),
                        **{f"records_{i}": f"{int((g.truth == v).sum())} {v}" for i, v in enumerate(sorted(set(g.truth)))}))
    return pd.DataFrame(out)


if __name__ == "__main__":
    t = pd.concat([heating(), *(spectra(c, f) for c in ("infrared", "raman") for f in GRADE)], ignore_index=True)
    t.round(3).to_csv(ROOT / "results/grades.csv", index=False)
    table(t).round(3).to_csv(ROOT / "results/grades_summary.csv", index=False)
    pd.set_option("display.width", 250)
    print(table(t).round(2).to_string()); print(t[t.best.notna()].assign(hit=lambda q: q.best == q.truth, sure=lambda q: q.said.notna(), wrong=lambda q: q.said.notna() & (q.said != q.truth)).groupby(["read_from", "family", "part", "source", "grade"]).agg(n=("hit", "size"), hit=("hit", "mean"), sure=("sure", "mean"), wrong=("wrong", "sum")).round(2).to_string())
