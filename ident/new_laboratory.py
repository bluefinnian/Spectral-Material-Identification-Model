"""Infrared, Raman and near-infrared of the same 23 plastic pieces from a laboratory the identifier has never seen: python -m ident.new_laboratory

One look: models/identify.pkl as delivered (corpus version 3), its own thresholds. Set before looking: the infrared was measured as reflectance, so it is scored twice,
read as it is and after a Kramers-Kronig transform, the textbook way from a mirror-like reflection to an absorption. Every piece has all techniques, so here two
spectra really come from one sample. Near-infrared of the same laboratory was looked at once before (ident.near_infrared), partly on the same pieces.
"""
from itertools import combinations

import numpy as np, pandas as pd

from agents.harvest import ROOT
from agents.splits import MERGE

from . import fusion
from .identify import Identifier
from .preprocess import absorption_index
from .values import CLASS, cases, place

SHORT = {"infrared": "infrared as read", "converted": "infrared, converted", "raman": "Raman", "reflectance": "near-infrared"}


def main():
    v = pd.read_parquet(ROOT / "corpus/techniques/vibrational.parquet")
    n = pd.read_parquet(ROOT / "corpus/techniques/near_infrared.parquet")
    n = n[n.source_id == "ramses"].sort_values("conditions").drop_duplicates("specimen")       # the mean of the piece where there is one
    I, C, rows = Identifier(), cases(), []
    fu = I.b["fusion"]
    U = fu["universe"]
    for s, g in v.groupby("specimen"):
        y, ev, res = CLASS.get(g.material_label.iloc[0], MERGE.get(g.material_label.iloc[0], g.material_label.iloc[0])), {}, {}
        ir, ra = g[g.technique == "Infrared reflectance"].iloc[0], g[g.technique == "Raman"].iloc[0]
        x, r = np.asarray(ir.x, float), np.asarray(ir.y, float)
        spectra = dict(infrared=(x, r), converted=(x, absorption_index(x, r)), raman=(np.asarray(ra.x, float), np.asarray(ra.y, float)))
        if s in set(n.specimen):
            q = n[n.specimen == s].iloc[0]
            spectra["reflectance"] = (np.asarray(q.x, float), np.asarray(q.y, float))
        for k, (a, b) in spectra.items():
            try:
                res[k], ev[k] = I.infrared(a, b, "absorbance") if k in ("infrared", "converted") else I.spectrum(k, a, b)
            except ValueError as err:
                rows.append(dict(specimen=s, plastic=y, colour=ir.conditions.split("; ")[-1], used=SHORT[k], taught=None, answer="ABSTAIN", note=str(err)))
        info = dict(specimen=s, plastic=y, colour=ir.conditions.split("; ")[-1])
        for k, e in ev.items():
            cl, known = list(map(str, e.classes)), y in e.classes
            rows.append(info | dict(used=SHORT[k], taught=known, answer=res[k]["answer"], best=res[k]["ranked"][0][0], search=res[k]["library_search"][0][0], rank=int(place(e.p, cl.index(y))[0]) if known else None))
        for a, b in combinations(ev, 2):
            if {a, b} == {"infrared", "converted"}:
                continue
            d = fusion.decide([ev[a], ev[b]], U, fu["limit"], fu["reliability"], fu["weight"])
            known = all(y in ev[k].classes for k in (a, b))
            rows.append(info | dict(used=f"{SHORT[a]} + {SHORT[b]}", taught=known, answer=d["answer"] or d["status"], best=U[int(np.argmax(d["p"]))], rank=int(place(d["p"], U.index(y))[0]) if y in U else None))
        dens = [f for kind, c, *_, mixed, f in C if kind == "density" and c == y and not mixed]
        for k, e in ev.items():
            if dens and y in e.classes:
                r_ = [place(e.p * f(list(e.classes)), list(e.classes).index(y))[0] for f in dens]
                rows.append(info | dict(used=f"{SHORT[k]} + density", taught=True, answer="", rank=float(np.mean([q == 1 for q in r_])), best="share of densities that put it first"))
    t = pd.DataFrame(rows)
    t.to_csv(ROOT / "results/new_laboratory.csv", index=False)
    show(t)


def summary(t):
    out = []
    for u, g in t.groupby("used", sort=False):
        k = g[g.taught == True]
        dens = u.endswith("density")
        named = g.answer.ne("") & ~g.answer.isin(["ABSTAIN", "CONFLICT"])
        out.append(dict(used=u, pieces=len(g), taught=len(k), first=k["rank"].mean() if dens else (k["rank"] == 1).mean(), three=np.nan if dens else (k["rank"] <= 3).mean(), five=np.nan if dens else (k["rank"] <= 5).mean(),
                        named=np.nan if dens else int(named.sum()), named_right=np.nan if dens else int((named & (g.answer == g.plastic)).sum()), conflict=int((g.answer == "CONFLICT").sum())))
    return pd.DataFrame(out)


def show(t):
    pd.set_option("display.width", 220, "display.max_rows", 200)
    print(summary(t).round(2).to_string())
    print(t[~t.used.str.contains(r"\+")].pivot(index=["plastic", "specimen", "colour"], columns="used", values="best").to_string())
    print(t[~t.used.str.contains("density")].pivot(index=["plastic", "specimen"], columns="used", values="answer").to_string())


if __name__ == "__main__":
    main()
