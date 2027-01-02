"""The numbers the page shows, from the files the scoring runs left: python -m share.scorecard FOLDER"""
import json, sys
from pathlib import Path

import pandas as pd

from agents.harvest import ROOT


def main(out):
    s, S = {}, ROOT / "share"
    for c in ("infrared", "raman"):
        a, b = (pd.read_csv(S / f"held_out_{c}_{w}.csv") for w in ("open", "full"))
        k = a[a.known]
        both = a.merge(b, on="record_id", suffixes=("", "_full")); both = both[both.known & both.known_full]
        m = k.groupby("y").agg(records=("place", "size"), laboratories=("source", "nunique"), first=("place", lambda v: (v == 1).mean()), five=("place", lambda v: v.between(1, 5).mean()))
        s[c] = dict(records=len(k), laboratories=int(k.source.nunique()), first=(k.place == 1).mean(), five=k.place.between(1, 5).mean(), named=k.named.mean(), right_when_named=(k.name == k.y)[k.named].mean(), average_laboratory=(k.place == 1).groupby(k.source).mean().mean(),
                    unknown=int((~a.known).sum()), unknown_named=a[~a.known].named.mean(), same_records=len(both), first_same=(both.place == 1).mean(), first_full=(both.place_full == 1).mean(), named_same=both.named.mean(), named_full=both.named_full.mean(),
                    materials=[dict(name=n, **r) for n, r in m.sort_values("records", ascending=False).to_dict("index").items()])
        q = pd.read_csv(S / f"minerals_{c}_alone.csv"); g = q.groupby("name").place
        j = pd.read_csv(S / f"minerals_{c}.csv").groupby("name")
        rate = lambda g, n: float(g.agg(lambda v: v.between(1, n).mean()).mean())
        s[c]["minerals"] = dict(spectra=len(q), minerals=int(q.name.nunique()), among=int(q.compared.median()), first=rate(g, 1), five=rate(g, 5),
                                pattern=dict(cases=int(j.size().sum()), minerals=len(j), first_alone=rate(j.spectrum, 1), five_alone=rate(j.spectrum, 5), first=rate(j.together, 1), five=rate(j.together, 5)))
    for c in ("dsc", "tga"):
        a, b = (pd.read_csv(S / f"held_out_{c}_{w}.csv") for w in ("open", "full"))
        k = a[a.known]; both = k.merge(b[b.known], on="record_id", suffixes=("", "_full"))
        m = k.groupby("y").agg(records=("place", "size"), laboratories=("source", "nunique"), first=("place", lambda v: (v == 1).mean()))
        s[c] = dict(records=len(k), laboratories=int(k.source.nunique()), first=(k.place == 1).mean(), five=k.place.between(1, 5).mean(), named=k.named.mean(), right_when_named=(k.name == k.y)[k.named].mean() if k.named.any() else None,
                    unknown=int((~a.known).sum()), unknown_named=a[~a.known].named.mean(), same_records=len(both), first_same=(both.place == 1).mean(), first_full=(both.place_full == 1).mean(), named_same=both.named.mean(), named_full=both.named_full.mean(),
                    materials=[dict(name=n, **r) for n, r in m.sort_values("records", ascending=False).to_dict("index").items()])
        if c == "tga":          # half the curves are cement and all of them are right, so the two are told apart
            for n, q in (("cement", k[k.y.str.contains("cement")]), ("others", k[~k.y.str.contains("cement")])):
                s[c][n] = dict(records=len(q), laboratories=int(q.source.nunique()), first=(q.place == 1).mean(), five=q.place.between(1, 5).mean(), named=q.named.mean(), right_when_named=(q.name == q.y)[q.named].mean() if q.named.any() else None)
    first = lambda q, by="source": (q.place == 1).groupby(q[by]).mean().mean()
    for c in ("infrared", "raman", "dsc"):          # every laboratory left out in turn: the fixed held-out ones can be lucky (share/laboratories.py)
        q = pd.read_csv(S / f"all_laboratories_{c}.csv")
        s[c]["everywhere"] = dict(records=len(q), laboratories=int(q.source.nunique()), first=(q.place == 1).mean(), five=q.place.between(1, 5).mean(), average_laboratory=first(q))
    m = q.groupby("y").agg(records=("place", "size"), laboratories=("source", "nunique"), first=("place", lambda v: (v == 1).mean()))          # q is DSC here
    s["dsc"]["materials"] = [dict(name=n, **r) for n, r in m.sort_values("records", ascending=False).to_dict("index").items()]
    a = pd.read_csv(S / "held_out_msms_open.csv"); k = a[a.known]
    f = pd.read_csv(ROOT / "results/molecules_MSMS_pred_seed0.csv"); f["named"] = f.score_model >= json.loads((ROOT / "results/molecules_MSMS_seed0.json").read_text())["limits"]["model"]
    both = k.merge(f[f.in_library], on="record_id", suffixes=("", "_full"))
    lib = json.loads((Path(out) / "mass.json").read_text())
    s["msms"] = dict(library=lib["spectra"], library_molecules=lib["molecules"], records=len(k), molecules=int(k.molecule.nunique()), laboratories=int(k.laboratory.nunique()), first=(k.place == 1).mean(), five=k.place.between(1, 5).mean(), named=k.named.mean(), right_when_named=(k.place == 1)[k.named].mean(), unknown=int((~a.known).sum()), unknown_named=a[~a.known].named.mean(), average_laboratory=first(k, "laboratory"),
                     same_records=len(both), first_same=(both.place == 1).mean(), first_full=both.right_model.mean(), named_same=both.named.mean(), named_full=both.named_full.mean())
    a = pd.read_csv(S / "held_out_ei_open.csv"); k = a[a.known]
    s["ei"] = dict(library=lib["ei"]["spectra"], library_molecules=lib["ei"]["molecules"], asked=len(a), records=len(k), molecules=int(k.molecule.nunique()), laboratories=int(k.laboratory.nunique()), first=(k.place == 1).mean(), five=k.place.between(1, 5).mean())
    s["together"] = json.loads((S / "together.json").read_text())
    p = pd.read_csv(ROOT / "results/powder_summary.csv").query("question == 'mineral or compound' and group == 'all'").set_index("route")
    s["xrd"] = {r: dict(patterns=int(q.patterns), first=q["first"] / q.patterns, five=q.in_5 / q.patterns, named=int(q.named), right=int(q.named_right)) for r, q in p.iterrows()}
    g = pd.read_csv(S / "alloy_scores.csv").fillna(""); part = lambda q: dict(samples=len(q), first=(q.place == 1).mean(), three=q.place.between(1, 3).mean(), listed=(q.place > 0).mean(), nothing=(q.fit == 0).mean())
    k = g[g.grade != ""]; sim = json.loads((S / "alloy_simulated.json").read_text())
    s["composition"] = dict(grades=len(json.loads((Path(out) / "alloys.json").read_text())["grades"]), instruments=part(k[k.set == "instruments"]) | dict(alloys=int(k[k.set == "instruments"]["sample"].nunique())), papers=part(k[k.set == "papers"]), xray=sim["laboratory XRF"], spark=sim["spark emission"])
    m = json.loads((Path(out) / "nmr.json").read_text())
    s["nmr"] = json.loads((S / "nmr_scores.json").read_text()) | dict(library=dict(c=m["shifts"]["13C"]["spectra"], h=m["shifts"]["1H"]["spectra"], molecules=m["molecules"], papers=m["papers"])); s["advice"] = json.loads((S / "advice_scores.json").read_text())
    s["eds"] = json.loads((S / "eds_scores.json").read_text())
    s["metals"] = json.loads((S / "metals_scores.json").read_text())
    s["form"] = json.loads((S / "chiral_scores.json").read_text())
    r = lambda v: {k: r(x) for k, x in v.items()} if isinstance(v, dict) else [r(x) for x in v] if isinstance(v, list) else round(float(v), 4) if isinstance(v, float) or type(v).__module__ == "numpy" else v
    (Path(out) / "scores.json").write_text(json.dumps(r(s), allow_nan=False)); (S / "scores.json").write_text(json.dumps(r(s), indent=1, allow_nan=False))
    print(json.dumps({k: {a: b for a, b in r(v).items() if a != "materials"} for k, v in s.items()}, indent=0))
    for c in ("infrared", "raman", "dsc", "tga"):
        print(c, [(m["name"], m["records"], m["laboratories"], round(m["first"], 2)) for m in s[c]["materials"]])


if __name__ == "__main__":
    main(sys.argv[1])
