"""How often the grade table names an alloy, and whether it declines when the alloy isn't in it.

python -m ident.grade_test <folder with the xlsx files of Rodare record 957>      writes results/metals_grades.csv and results/metals_grades.json
1. 11 commercial alloys, their compositions measured by another laboratory on several instruments (Seidel et al. 2021, CC BY 4.0).
2. Reference materials: does a measured composition get the answer that the certificate gets? Same deposit, plus the glow discharge specimens.
3. SIMULATED: compositions drawn inside each grade's limits, with measuring error, once with that grade in the table and once with it taken out.
The first table (40 grades) was fixed before the deposit was opened. The other grades, the allowance for residuals and the three answers came after the first look.
"""
import json, sys
from collections import Counter
from pathlib import Path

import numpy as np, openpyxl, pandas as pd

from agents.alloys import GRADES
from agents.harvest import ROOT
from .grade import MINOR, table, verdict

ADDED = tuple(list(GRADES)[40:])
# The alloy as sold (European name) and the same alloy in our table; 45NiCrMo16 is in no table of ours
SOLD = {"Al99,5": "1050", "AlMg4,5Mn0,7": "5083", "AlSi1MgMn": "6082", "CuNi10Fe1Mn": "C70600", "CuZn39Pb3": "C38500", "CuSn8": "C52100",
        "45NiCrMo": None, "42CrMo4": "4140", "X5CrNi18": "304", "ZnAl4Cu1": "Zamak 5", "ZnAl4Cu3": "Zamak 2"}
METHODS = ("pXRF", "WDXRF", "LIBS", "spark-OES")


def number(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None                # '-', '<0,001', '#DIV/0!' : not measured or below the limit


def rows(folder):
    s = openpyxl.load_workbook(Path(folder) / "Comparison chemistry reference alloys.xlsx", data_only=True)["Experimental"]
    it = list(s.iter_rows(values_only=True)); el = [str(c).strip() if c else None for c in it[0]]; alloy = None
    for r in it[1:]:
        name = str(r[0] or "")
        if "_norm" in name or name.startswith("AlMg4,5Mn0,7"):
            alloy = next(a for a in sorted(SOLD, key=len, reverse=True) if name.startswith(a))
        m = next((m for m in METHODS if name.startswith(m)), None)
        if alloy and m and r[1] != "min":
            c = {e: v for e, v in zip(el[2:], map(number, r[2:])) if e and v is not None}
            if c:
                yield alloy, m, str(r[1] or "") if m == "spark-OES" else "", c


def certified(folder):
    """(name, certified composition, compositions the laboratories measured)"""
    s = openpyxl.load_workbook(Path(folder) / "CRM multi-method.xlsx", data_only=True)["Multi-method comparison"]
    it = list(s.iter_rows(values_only=True)); el = [str(c).strip() if c else None for c in it[0]]; out = []
    for r in it[1:]:
        name = str(r[0] or ""); c = {e: v for e, v in zip(el[1:], map(number, r[1:])) if e and v is not None}
        if not c or "σ" in name or "95%" in name:
            continue
        if any(q in name for q in ("spark", "Labor", "Proben")):
            out[-1][2].append(c)
        else:
            out.append((name, c, []))
    return out


def best(v):
    return {g for g, m in v["grades"]} if v["answer"] == "fits" else {v["answer"]}


def commercial(folder):
    out = []
    for alloy, m, lab, c in rows(folder):
        want = SOLD[alloy]; new, old = verdict(c), verdict(c, leave_out=ADDED); fit = [g for g, _ in new["grades"]]
        out.append(dict(alloy=alloy, in_table=want or "", method=m, laboratory=lab, answer=new["answer"], grades="; ".join(f"{g} {s}" for g, s in new["grades"]), right=want in fit if want else new["answer"] != "fits", only=fit == [want], right_grade_listed_first=bool(fit) and new["grades"][0][1] >= dict(new["grades"]).get(want, 99),
                        answer_with_first_40="; ".join([old["answer"]] + [f"{g} {s}" for g, s in old["grades"]])))
    return pd.DataFrame(out)


def simulated(n=40, seed=0):
    """Compositions drawn evenly inside the limits of one grade, 5 % relative and 0.05 wt % absolute error on every element; carbon and the other light elements not measured."""
    rng = np.random.default_rng(seed); out = dict(with_it=Counter(), without_it=Counter()); alone = 0; size = []; false = Counter()
    for g, t in table().items():
        for _ in range(n):
            c = {e: rng.uniform(lo, hi) for e, (lo, hi) in t["limits"].items() if e not in MINOR}
            c[t["balance"]] = max(100 - sum(c.values()), 0)
            c = {e: max(v * (1 + .05 * rng.normal()) + .05 * rng.normal(), 0) for e, v in c.items()}
            a, b = verdict(c), verdict(c, leave_out=(g,)); names = [q for q, _ in a["grades"]]
            out["with_it"]["right grade among those that fit" if a["answer"] == "fits" and g in names else a["answer"] + (" others only" if a["answer"] == "fits" else "")] += 1
            alone += names == [g] and a["answer"] == "fits"; size += [len(names)] * (a["answer"] == "fits")
            out["without_it"][b["answer"]] += 1; false[g] += b["answer"] == "fits"
    total = n * len(table())
    return dict(label="SIMULATED", compositions=total, grades=len(table()), grade_in_table=dict(out["with_it"]), only_the_right_grade_fits=int(alone), grades_that_fit_median=float(np.median(size)), grade_taken_out=dict(out["without_it"]),
                grades_with_a_twin=sorted(g for g, k in false.items() if k > n / 2))


def main(folder):
    d = commercial(folder); d.to_csv(ROOT / "results/metals_grades.csv", index=False); k = d.in_table != ""
    crm = [dict(material=name, certificate=(v := verdict(c))["answer"], certificate_grades=[g for g, _ in v["grades"]], measured=len(ms), same_answer=sum(bool(best(verdict(m)) & best(v)) for m in ms)) for name, c, ms in certified(folder)]
    r = dict(commercial=dict(in_table=int(k.sum()), alloys_in_table=int(d[k].alloy.nunique()), right_grade_fits=int((d[k].right & (d[k].answer == "fits")).sum()), only_that_grade=int(d[k].only.sum()), right_grade_only_close=int((d[k].right & (d[k].answer == "close to")).sum()), wrong_or_none=int((~d[k].right).sum()), not_in_table=int((~k).sum()), of_those_declined=int((d[~k].answer != "fits").sum())),
             reference_materials=crm, simulated=simulated())
    (ROOT / "results/metals_grades.json").write_text(json.dumps(r, indent=1)); return d, r


if __name__ == "__main__":
    d, r = main(sys.argv[1]); print(d.drop(columns=["laboratory", "only"]).to_string()); print(json.dumps(r, indent=1))
