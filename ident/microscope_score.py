"""What EDS and EBSD add to a powder pattern: python -m ident.microscope_score

The 201 measured patterns of minerals and compounds of ident/powder.py, read again with what an electron microscope would give beside them. The patterns are measured. The microscope's part is
SIMULATED from each mineral's own formula and crystal system, because no public set has the pattern, the EDS spectrum and the EBSD map of the same sample:
  visible      the elements EDS can see; the light ones are only allowed, not known
  with errors  the same with the error rates of our EDS test: 8.5 % of the elements missed, a false one in 21 % of the samples (seed 0)
  system       the crystal system of most library structures of that name; "wrong system" gives another one drawn at random
A second table says how often the elements that ident/eds_file.py calls sure are right, on the measured NIST spectra (one per material, detector and voltage).
"""
import json, os
from collections import Counter
from multiprocessing import Pool

import numpy as np, pandas as pd

from agents.harvest import OUT, ROOT

from . import ebsd, eds_file, phase, powder

MISSED, FALSE = .085, .21
COMMON = "Na Mg Al Si P S Cl K Ca Ti Cr Mn Fe Ni Cu Zn As Br Sr Ba W Pb".split()


def one(r):
    lib = powder.LIB; x, k = powder.to_copper(r["axis"], r["lam"]); y = np.asarray(r["values"], float)[k]; x = x[k]
    own = [lib.info[j] for j in r["true"]]
    el = sorted(max(({*q["comp"]} for q in own), key=lambda s: sum(s == {*q["comp"]} for q in own)))
    right = Counter(q["crystal_system"] for q in own).most_common(1)[0][0]
    g = np.random.default_rng(r["seed"]); wrong = str(g.choice([s for s in ebsd.SYSTEMS if s != right]))
    seen = [e for e in el if e not in eds_file.LIGHT]; light = eds_file.LIGHT
    noisy = [e for e in seen if g.random() > MISSED] + ([str(g.choice([e for e in COMMON if e not in el]))] if g.random() < FALSE else [])
    out = dict(visible=len(seen))
    for name, e, m, s in (("elements", el, (), None), ("elements + system", el, (), {right}), ("elements + wrong system", el, (), {wrong}), ("visible", seen, light, None), ("visible + system", seen, light, {right}),
                          ("with errors", noisy, light, None), ("with errors + system", noisy, light, {right}), ("system alone", None, (), {right})):
        a = phase.identify(x, y, lib, e if e or name != "with errors" else [], m, s)
        hit = [any(phase.same(dict(space_group=c["space_group"], comp=phase.composition(c["formula"])), q) for q in own) for c in a["candidates"]]
        out[name] = hit.index(True) + 1 if any(hit) else 0; out[name + ", named"] = a["answer"] != "ABSTAIN"
    return out


def elements(a):
    from agents.eds import EV, WIDER, identify_and_quantify, lines
    x, y, kv, comp = a
    b = np.histogram(1000 * np.asarray(x, float), np.arange(0, 20480 + EV, EV) - EV / 2, weights=np.asarray(y, float))[0]
    found, doubtful, _ = identify_and_quantify(b, e0=kv, fit_detector=True, elements=WIDER); sure, maybe = eds_file.split(found, doubtful, kv, b)
    want = {e for e, w in comp.items() if w >= 1 and e in WIDER and any(.95 < q[0] < .9 * kv for q in lines(e, kv))}
    return dict(want=len(want), sure=len(want & {*sure}), sure_or_maybe=len(want & {*sure, *maybe}), false_sure=" ".join(e for e in sure if e not in comp))


def eds():
    d = pd.read_parquet(OUT / "eds_nist.parquet", columns=["record_id", "material_raw", "conditions", "instrument", "axis", "values"]); c = d.conditions.map(json.loads)
    d = d.assign(kv=c.map(lambda q: q["beam_kV"]), comp=c.map(lambda q: q["composition_wt_pct"])); d = d[d.comp.notna()].groupby(["instrument", "kv", "material_raw"]).head(1).reset_index(drop=True)
    with Pool(int(os.environ.get("WORKERS", 4))) as p:
        r = pd.DataFrame(p.map(elements, list(zip(d.axis, d["values"], d.kv, d.comp)), chunksize=2))
    r = pd.concat([d[["record_id", "material_raw", "instrument", "kv"]], r], axis=1); r.to_csv(ROOT / "results/microscope_eds.csv", index=False); w = r[r.want > 0]
    print(f"EDS: {len(r)} spectra, elements among the sure ones {(w.sure / w.want).mean():.1%}, sure or perhaps {(w.sure_or_maybe / w.want).mean():.1%}, a false sure one in {(r.false_sure != '').mean():.1%}")


def main():
    eds(); powder.LIB = phase.Library(leave_out=("opxrd",)); names = {}
    for j, q in enumerate(powder.LIB.info):
        names.setdefault(str(q["phase"]).lower(), []).append(j)
    t = powder.records(); t = t[t.source_id.isin(powder.CRYSTALS)].reset_index(drop=True)
    t["true"] = [powder.truth(r, names) for r in t.itertuples()]; t = t[t.true.notna()].reset_index(drop=True); t["seed"] = range(len(t))
    with Pool(int(os.environ.get("WORKERS", 4))) as p:
        d = pd.concat([t[["record_id", "source_id", "material_raw"]], pd.DataFrame(p.map(one, t.to_dict("records"), chunksize=2))], axis=1)
    rows = [dict(given=k, patterns=len(d), first=int((d[k] == 1).sum()), in_5=int(d[k].between(1, 5).sum()), in_10=int(d[k].between(1, 10).sum()), named=int(d[k + ", named"].sum()), named_right=int((d[k + ", named"] & (d[k] == 1)).sum()))
            for k in d.columns if k + ", named" in d]
    s = pd.DataFrame(rows); d.to_csv(ROOT / "results/microscope.csv", index=False); s.to_csv(ROOT / "results/microscope_summary.csv", index=False); print(s.to_string())


if __name__ == "__main__":
    main()
