"""Which plastic gave these pyrolysis products? python -m ident.pyrolysis

Py-GC-MS heats a plastic until it breaks and records one mass spectrum per product. Each product is looked up in the electron-impact library. A product counts when its best
match is close (weighted cosine 0.9 or more) and the matched molecule is on the corpus's list of monomers and pyrolysis products of a material. A molecule that belongs to
several materials gives each of them a share. Nothing is trained. The real runs come from two laboratories and few of each plastic, so this is a demonstration and not an accuracy.
"""
import numpy as np, pandas as pd

from agents.harvest import ROOT

from .molecules import DATA, Spectra, shortlist, too_heavy

CLOSE = .9


def links():
    """{molecule key: {material: relation}} for monomers and pyrolysis products. Grades of one plastic are one material."""
    t = pd.read_parquet(DATA / "links.parquet")
    t = t[(t.match_on == "class") & t.relation.isin(["monomer", "pyrolysis product"])]
    name = t.material.str.replace(r"^(HDPE|LDPE|PE \(.*\))$", "PE", regex=True).str.replace(r"^PA.*", "PA", regex=True)
    return {k: dict(zip(g.m, g.relation)) for k, g in t.assign(m=name).groupby("inchikey14")}


def verdict(products, L):
    """products: list of (molecule key, name, score). Returns {material: points} and the products that count."""
    seen, points = {}, {}
    for k, n, s in products:
        if s >= CLOSE and k in L and s > seen.get(k, ("", 0))[1]:
            seen[k] = (n, s)
    for k in seen:
        for m in L[k]:
            points[m] = points.get(m, 0) + 1 / len(L[k])
    return dict(sorted(points.items(), key=lambda v: -v[1])), seen


def second_laboratory():
    """Products of pure plastics (and one mixture) from a second laboratory, as query rows. Products that three or more other plastics also gave are left out."""
    p = pd.read_parquet(ROOT / "corpus/techniques/pyrolysis.parquet")
    p = p[(p.source_id == "pe_soil_pygcms") & (p.technique == "Py-GC-MS, one pyrolysis product") & ~p.notes.fillna("").str.contains("also in the runs of")]
    run = p.conditions.str.extract(r"run ([^;]+);")[0]
    return pd.DataFrame(dict(record_id=p.record_id, source_id=p.source_id, accession="soil:" + run, material_label=p.material.str.replace("LDPE", "PE").str.replace("PA66", "PA"), sample=p.material, mz=p.x, intensity=p.y, name="", inchikey14=""))


def main():
    d = pd.read_parquet(DATA / "ms.parquet")
    e = d.merge(pd.read_csv(ROOT / "splits/molecules_ms.csv"), on="record_id")
    e = e[(e.family == "EI") & (e.inchikey14.fillna("") != "")]
    p = d[(d.source_id == "alm_pygcms") & ~d.accession.str.endswith(":run")]
    p = pd.concat([p, second_laboratory()], ignore_index=True).assign(part="query")
    S = Spectra("EI", pd.concat([e[~too_heavy(e)], p], ignore_index=True))
    lib, L, rows = np.flatnonzero(S.d.part != "query"), links(), []
    run = S.d.accession.str.split(":").str[1]
    for r in run[S.d.part == "query"].unique():
        q = np.flatnonzero((run == r) & (S.d.part == "query"))
        best = [shortlist(S, S.query(i), lib, 1).iloc[0] for i in q]
        pts, seen = verdict([(b.molecule, S.d.name[int(b.row)], b["weighted cosine"]) for b in best], L)
        v = list(pts.items())
        first = "none" if not v else v[0][0] if len(v) == 1 or v[0][1] > v[1][1] else "tie"
        rows.append(dict(run=r, laboratory=S.d.source_id[q[0]], true=S.d.material_label[q[0]], specimen=S.d["sample"][q[0]], products=len(q), recognised=len(seen), first=first, points="; ".join(f"{m} {x:.2f}" for m, x in v), molecules="; ".join(f"{n.lower()} {s:.2f}" for n, s in seen.values())))
    t = pd.DataFrame(rows)
    t.to_csv(ROOT / "results/pyrolysis.csv", index=False)
    print(t.drop(columns="run").to_string()); print(t.groupby(["laboratory", "true"])["first"].value_counts())
    return t


if __name__ == "__main__":
    main()
