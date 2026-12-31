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
    s["together"] = json.loads((S / "together.json").read_text())
    p = pd.read_csv(ROOT / "results/powder_summary.csv").query("question == 'mineral or compound' and group == 'all'").set_index("route")
    s["xrd"] = {r: dict(patterns=int(q.patterns), first=q["first"] / q.patterns, five=q.in_5 / q.patterns, named=int(q.named), right=int(q.named_right)) for r, q in p.iterrows()}
    r = lambda v: {k: r(x) for k, x in v.items()} if isinstance(v, dict) else [r(x) for x in v] if isinstance(v, list) else round(float(v), 4) if isinstance(v, float) or type(v).__module__ == "numpy" else v
    (Path(out) / "scores.json").write_text(json.dumps(r(s))); (S / "scores.json").write_text(json.dumps(r(s), indent=1))
    print(json.dumps({k: {a: b for a, b in r(v).items() if a != "materials"} for k, v in s.items()}, indent=0))
    for c in ("infrared", "raman"):
        print(c, [(m["name"], m["records"], m["laboratories"], round(m["first"], 2)) for m in s[c]["materials"]])


if __name__ == "__main__":
    main(sys.argv[1])
