"""The reflectance identifier on near-infrared sets it has never seen: python -m ident.near_infrared

One look, after the identifier was built: models/identify.pkl as delivered (corpus version 3), its own thresholds, no change afterwards. A density of the same
plastic from another laboratory can then re-weigh the list.
"""
import numpy as np, pandas as pd

from agents.harvest import ROOT
from agents.splits import MERGE

from .identify import Identifier
from .values import CLASS, cases, place

NEW = ("nir_farm_film", "nir_hsi_types", "madlib")         # madlib: dry plastics and litter, three laboratories, looked at once after the other two


def main():
    d = pd.read_parquet(ROOT / "corpus/techniques/near_infrared.parquet")
    d = d[d.source_id.isin(NEW) & (d.technique == "Near-infrared reflectance")]
    d["source_id"] = np.where(d.source_id == "madlib", "madlib, " + d.laboratory, d.source_id)
    d["cls"] = d.material_label.replace(MERGE).replace(CLASS)
    I, C, rows, skipped = Identifier(), cases(), [], []
    cl = [str(c) for c in I.b["channels"]["reflectance"]["fitted"].classes]
    d = d[d.cls.ne("") & ~d.material.str.contains("not stated|soil")]
    taught = d.cls.isin(cl) & (d.cls != "other polymer")
    for r, known in zip(d.itertuples(), taught):
        x, y = np.asarray(r.x, float), np.asarray(r.y, float)
        try:
            a, ev = I.spectrum("reflectance", x, y)
        except ValueError:
            skipped.append(r.record_id); continue
        if not known:
            rows.append(dict(record_id=r.record_id, source=r.source_id, specimen=r.specimen, plastic=r.cls, sample=r.sample, taught=False, answer=a["answer"], best=a["ranked"][0][0]))
            continue
        P, y = np.asarray(ev.p), cl.index(r.cls)
        both = [place(P * f(cl), y)[0] for kind, c, *_, mixed, f in C if kind == "density" and c == r.cls and not mixed]
        search = a["library_search"][0][0]
        rows.append(dict(record_id=r.record_id, source=r.source_id, specimen=r.specimen, plastic=r.cls, sample=r.sample, taught=True, answer=a["answer"], best=a["ranked"][0][0], search=search, rank=int(place(P, y)[0]), with_density_first=np.mean([b == 1 for b in both]) if both else np.nan, with_density_three=np.mean([b <= 3 for b in both]) if both else np.nan, compared=len(cl)))
    t = pd.DataFrame(rows)
    print(len(skipped), "curves cover too little of 1000 to 2400 nm and are not read")
    t.round(4).to_csv(ROOT / "results/near_infrared.csv", index=False)
    print(t[~t.taught][["plastic", "answer", "best"]].value_counts())
    t = t[t.taught]
    g = t.assign(first=t["rank"] == 1, five=t["rank"] <= 5, three=t["rank"] <= 3, search_first=t.search == t.plastic, named=t.answer != "ABSTAIN", named_right=t.answer == t.plastic)
    c = ["first", "search_first", "three", "five", "named", "named_right", "with_density_first", "with_density_three"]
    print(g.groupby("source")[c].mean().round(3).to_string()); print(g.groupby(["source", "plastic"])[c].mean().round(2).assign(n=g.groupby(["source", "plastic"]).size()).to_string()); print(t[(t.answer != "ABSTAIN") & (t.answer != t.plastic)][["source", "plastic", "answer", "sample"]].to_string())


if __name__ == "__main__":
    main()
