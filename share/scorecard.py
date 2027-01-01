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
                s[c][n] = dict(records=len(q), laboratories=int(q.source.nunique()), first=(q.place == 1).mean(), five=q.place.between(1, 5).mean(), named=q.named.mean(), right_when_named=(q.name == q.y)[q.named].mean())
    a = pd.read_csv(S / "held_out_msms_open.csv"); k = a[a.known]
    f = pd.read_csv(ROOT / "results/molecules_MSMS_pred_seed0.csv"); f["named"] = f.score_model >= json.loads((ROOT / "results/molecules_MSMS_seed0.json").read_text())["limits"]["model"]
    both = k.merge(f[f.in_library], on="record_id", suffixes=("", "_full"))
    lib = json.loads((Path(out) / "mass.json").read_text())
    s["msms"] = dict(library=lib["spectra"], library_molecules=lib["molecules"], records=len(k), molecules=int(k.molecule.nunique()), laboratories=int(k.laboratory.nunique()), first=(k.place == 1).mean(), five=k.place.between(1, 5).mean(), named=k.named.mean(), right_when_named=(k.place == 1)[k.named].mean(), unknown=int((~a.known).sum()), unknown_named=a[~a.known].named.mean(),
                     same_records=len(both), first_same=(both.place == 1).mean(), first_full=both.right_model.mean(), named_same=both.named.mean(), named_full=both.named_full.mean())
    a = pd.read_csv(S / "held_out_ei_open.csv"); k = a[a.known]
    s["ei"] = dict(library=lib["ei"]["spectra"], library_molecules=lib["ei"]["molecules"], asked=len(a), records=len(k), molecules=int(k.molecule.nunique()), laboratories=int(k.laboratory.nunique()), first=(k.place == 1).mean(), five=k.place.between(1, 5).mean())
    s["together"] = json.loads((S / "together.json").read_text())
    p = pd.read_csv(ROOT / "results/powder_summary.csv").query("question == 'mineral or compound' and group == 'all'").set_index("route")
    s["xrd"] = {r: dict(patterns=int(q.patterns), first=q["first"] / q.patterns, five=q.in_5 / q.patterns, named=int(q.named), right=int(q.named_right)) for r, q in p.iterrows()}
    g = pd.read_csv(ROOT / "results/metals_grades.csv").fillna(""); k = g[g.in_table != ""]; fits = k[k.answer == "fits"]; alone = fits[~fits.grades.str.contains(";")]; q = json.loads((ROOT / "results/metals_grades.json").read_text())["simulated"]
    s["composition"] = dict(grades=len(json.loads((Path(out) / "alloys.json").read_text())["grades"]), measured=len(k), alloys=int(k.alloy.nunique()), listed=fits.right.sum() / len(k), alone=len(alone) / len(k), alone_right=alone.right.mean(),
                            simulated=q["compositions"], simulated_listed=q["grade_in_table"]["right grade among those that fit"] / q["compositions"], simulated_alone=q["only_the_right_grade_fits"] / q["compositions"], missing_fits=q["grade_taken_out"]["fits"] / q["compositions"])
    r = lambda v: {k: r(x) for k, x in v.items()} if isinstance(v, dict) else [r(x) for x in v] if isinstance(v, list) else round(float(v), 4) if isinstance(v, float) or type(v).__module__ == "numpy" else v
    (Path(out) / "scores.json").write_text(json.dumps(r(s))); (S / "scores.json").write_text(json.dumps(r(s), indent=1))
    print(json.dumps({k: {a: b for a, b in r(v).items() if a != "materials"} for k, v in s.items()}, indent=0))
    for c in ("infrared", "raman", "dsc", "tga"):
        print(c, [(m["name"], m["records"], m["laboratories"], round(m["first"], 2)) for m in s[c]["materials"]])


if __name__ == "__main__":
    main(sys.argv[1])
