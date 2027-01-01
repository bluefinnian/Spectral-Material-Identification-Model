"""The grade ranking on steels whose composition was measured and printed in 945 open papers: python -m ident.grade_papers FOLDER

FOLDER holds states.csv and composition_norm.csv of Taniushkina et al. 2026 (Zenodo 24231683, CC BY 4.0). Only compositions marked "measured" or "certificate" count, one per paper and steel.
The label is the grade name in the authors' designation, when the table knows that name; it was fixed before any score was looked at (`labels`); two sample codes
that had slipped through as grades were taken out afterwards. First score, with the allowance for residuals as it was: right grade first for 18 of 35, listed for 22, no grade fitting for 8.
The misses showed that the sheets leave small residuals open, so the allowance now follows EN 10020, and the nearest grades are listed with the element that is out. Later scores are not an unseen test. Writes results/metals_grades_papers.csv.
"""
import json, re, sys
from pathlib import Path

import pandas as pd

from agents.harvest import ROOT
from . import grade

ELEMENTS = "C Si Mn P S Cr Ni Mo V Cu Al Ti Nb N B W Co".split()
SKIP = re.compile(r"modif|weld|clad|deposit|powder|experimental|composite|\bxAl|doped|variant|\+ ?\d|added|free|HAZ|zone|model|type", re.I)

NOT_A_GRADE = re.compile(r"^L2$|austenitized|carburized|t/\d|^0\.\d+C |^37SiB6|^Charge |^Fe-21Mn|^M4 A$")           # the authors' own sample codes, temperatures and times that look like a grade


def labels(name):
    """The grades of the table that a designation names."""
    T = names(); s = re.sub(r"\(.*?\)", " ", name); out = set()
    words = re.split(r"[\s,;/]+", s); tries = {" ".join(words[i:j]) for i in range(len(words)) for j in range(i + 1, min(i + 4, len(words)) + 1)}
    for t in tries:
        k = grade.plain(re.sub(r"^(AISI|SAE|DIN|UNS|EN|ASTM|JIS|type)\s+", "", t))
        if len(k) >= 2 and re.search(r"\d", k) and k in T and (len(k) > 2 or k[0].isalpha()):
            if k.isdigit() and not re.search(rf"(AISI|SAE|stainless|steel|^)\W*{re.escape(t.split()[-1])}", name, flags=re.I):
                continue
            out |= T[k]
    return out


def names():
    global _names
    try:
        return _names
    except NameError:
        _names = {}
        for g, t in grade.table(True).items():
            if t["family"] in ("steel", "stainless", "tool steel"):
                for a in grade.aliases(g):
                    _names.setdefault(a, set()).add(g)
        return _names


def number(v):
    v = str(v).strip().lstrip("~≈")
    if v.startswith("<"):
        return 0.
    try:
        return float(v)
    except ValueError:
        return None


def samples(folder):
    f = Path(folder); s = pd.read_csv(f / "states.csv", dtype=str); c = pd.read_csv(f / "composition_norm.csv", dtype=str)
    d = s.merge(c, on="state_id"); d = d[d.composition_type.isin(["measured", "certificate"]) & (d.parsed_ok == "True") & d.specimen_type.isin(["base"])]
    for (src, name, raw), q in d.groupby(["source_id", "material_designation", "raw"], sort=False):
        r = q.iloc[0]; comp = {e: number(r[e]) for e in ELEMENTS if isinstance(r[e], str)}; comp = {e: v for e, v in comp.items() if v is not None}
        comp["Fe"] = max(100 - sum(comp.values()), 0)          # the papers print "balance"
        g = labels(name)
        if g and not SKIP.search(name) and not NOT_A_GRADE.search(name) and len(comp) >= 4:
            yield dict(source=src, designation=name, method=str(r.composition_method), type=r.composition_type, label=g, comp=comp)


if __name__ == "__main__":
    seen = set(); rows = []
    for q in samples(sys.argv[1]):
        k = (q["source"], tuple(sorted(q["label"])))
        if k in seen:
            continue
        seen.add(k)
        if "--labels" in sys.argv:
            print(q["designation"], "->", sorted(q["label"])); continue
        cells = [q["designation"], "; ".join(sorted(q["label"])), q["type"], q["method"]]
        for carbon in (True, False):
            comp = {e: v for e, v in q["comp"].items() if carbon or e not in ("C", "N", "B")}; r = grade.rank(comp, "spark emission" if carbon else "laboratory XRF", set(comp), top=10 ** 6)
            at = next((i + 1 for i, g in enumerate(r["grades"]) if q["label"] & {g["name"], *g["also"]}), 0) if r["answer"] == "fits" else 0
            cells += [r["answer"], at, r["total"], r["grades"][0]["name"] if r["grades"] else ""]
        rows.append([q["source"]] + cells)
    if rows:
        d = pd.DataFrame(rows, columns="paper designation label basis method answer place listed first answer_no_carbon place_no_carbon listed_no_carbon first_no_carbon".split()); d.to_csv(ROOT / "results/metals_grades_papers.csv", index=False)
        for tail in ("", "_no_carbon"):
            p = d["place" + tail]; print(f"{'with carbon' if not tail else 'without carbon'}: {len(d)} steels, {d.paper.nunique()} papers; right first {(p == 1).sum()}, in three {p.between(1, 3).sum()}, in ten {p.between(1, 10).sum()}, listed {(p > 0).sum()}; fits nothing {(d['answer' + tail] != 'fits').sum()}; median listed {d['listed' + tail].median()}")
