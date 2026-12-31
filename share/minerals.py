"""A spectrum and a powder pattern of one mineral together: python -m share.minerals raman|infrared

The page looks a mineral up by name, by comparing with every open spectrum on file (ident/minerals.py). The names it finds are then put to the powder pattern: each name's calculated lines
(SIMULATED) get the score of ident/phase.py, and the list is ordered by the sum of the two ranks. That rule has no setting, so nothing was tuned.
Cases are assembled: a held-out spectrum counts only spectra of other laboratories, and the pattern of the same mineral comes from another collection
(ident/powder.py, collections the search had never seen). So the two were not measured on one specimen.
"""
import sys

import numpy as np, pandas as pd, pyarrow.parquet as pq

from agents.harvest import OUT, ROOT

from ident import minerals, names, phase, powder
from ident.channels import Channel

from .licences import restrict

FIRST = 30      # names of the spectrum that are put to the pattern


def by_composition(lib):
    comp = [q["comp"] for q in lib.info]
    el = np.array(["-".join(sorted(c)) for c in comp])

    def of(formula):
        c = phase.composition(formula)
        i = np.flatnonzero(el == "-".join(sorted(c))) if c else []
        return [j for j in i if .5 * sum(abs(c.get(k, 0) - comp[j].get(k, 0)) for k in {*c, *comp[j]}) < .1]
    return of


def main(channel):
    ch = restrict(Channel(channel))
    far, _ = names.of(channel, ch)
    t = far.t
    row = pd.Series(np.arange(len(ch.d)), index=ch.d.record_id).reindex(t.record_id).to_numpy()
    opened = ch.open[row]
    lib = phase.Library(leave_out=("opxrd",)); of = by_composition(lib)
    t["name"] = t.listed
    c = pd.read_csv(ROOT / "results/powder_crystals.csv")
    pat = {}
    for r in c.itertuples():
        pat.setdefault(minerals.one_name(names.clean(r.material_raw)), []).append((r.source_id, r.record_id))
    print(len(pat), "minerals with a pattern;", len(set(pat) & set(t.name)), "of them on file in", channel)
    form = t[t.formula != ""].drop_duplicates("name").set_index("name").formula
    structures = {n: of(f) for n, f in form.items()}
    C, seen, rows = far.shortlist(ch.X[row], ch.M[row], *far.curves), {}, []
    rng = np.random.default_rng(0)
    alone = []
    for (name, lab), g in t[t.crystal].groupby(["name", "laboratory"]):
        o = t.index[(t.laboratory != lab) & opened & t.crystal]
        if name in set(t.name[o]):
            for j in g.index:
                s = pd.Series(C[j][o], index=t.name[o].to_numpy()).groupby(level=0).max()
                alone.append(dict(name=name, laboratory=lab, record_id=t.record_id[j], compared=len(s), place=int((s >= s[name]).sum())))
    a = pd.DataFrame(alone); a.to_csv(ROOT / f"share/minerals_{channel}_alone.csv", index=False)
    rates = lambda q: {n: round(float(q.agg(lambda v: v.between(1, n).mean()).mean()), 3) for n in (1, 5, 10)}
    print("spectrum alone, every mineral", len(a), "spectra", a.name.nunique(), "minerals", "of", int(a.compared.median()), rates(a.groupby("name").place))
    for (name, lab), g in t[t.name.isin(pat) & t.crystal].groupby(["name", "laboratory"]):
        o = t.index[(t.laboratory != lab) & opened & t.crystal]
        if name not in set(t.name[o]):
            continue
        for j in g.index[:3]:
            s = pd.Series(C[j][o], index=t.name[o].to_numpy()).groupby(level=0).max().sort_values(ascending=False)
            choice = [p for p in pat[name] if p[0] != t.source[j]] or pat[name]
            sid, rid = choice[rng.integers(len(choice))]
            if rid not in seen:
                q = pq.read_table(OUT / f"{sid}.parquet", filters=[("record_id", "=", rid)]).to_pylist()[0]
                import json
                x, k = powder.to_copper(q["axis"], float(json.loads(q["conditions"] or "{}").get("wavelength_A") or powder.CU))
                seen[rid] = phase.observed(x[k], np.asarray(q["values"], float)[k])
            T, h, lo, hi = seen[rid]
            short = list(s.index[:FIRST]); odds = {}
            for n in short:
                k = structures.get(n, [])
                b = phase.score(T, h, lo, hi, [(None, i, lib.t[i], lib.i[i]) for i in k]) if k else []
                odds[n] = b[0][0] if b else -np.inf
            x = pd.Series(odds)
            both = x.rank(ascending=False, method="min") + np.arange(1, len(short) + 1)
            order = list(both.sort_values(kind="stable").index) + list(s.index[FIRST:])
            place = lambda l: l.index(name) + 1 if name in l else 0
            rows.append(dict(name=name, laboratory=lab, pattern=sid, compared=len(s), spectrum=place(list(s.index)), together=place(order), no_formula=name not in form))
    r = pd.DataFrame(rows)
    r.to_csv(ROOT / f"share/minerals_{channel}.csv", index=False)
    for w in ("spectrum", "together"):
        q = r.groupby("name")[w]
        print(w, len(r), "cases", r.name.nunique(), "minerals", rates(q))


if __name__ == "__main__":
    main(sys.argv[1])
