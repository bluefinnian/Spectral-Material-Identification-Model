"""Grades from compositions another laboratory measured: 11 commercial alloys, several instruments each (Seidel et al. 2021, Rodare 957, CC BY 4.0).

python -m ident.grade_test <folder with the deposit's xlsx files>
Writes results/metals_grades.csv. The table of grades and the measuring error in ident/grade.py were fixed before this deposit was opened.
"""
import sys
from pathlib import Path

import openpyxl, pandas as pd

from agents.harvest import ROOT
from .grade import MINOR, grades, table

# The alloy as sold (European name) and the same alloy in our table, None if the table lacks it
SOLD = {"Al99,5": None, "AlMg4,5Mn0,7": "5083", "AlSi1MgMn": "6082", "CuNi10Fe1Mn": None, "CuZn39Pb3": None, "CuSn8": None,
        "45NiCrMo": None, "42CrMo4": "4140", "X5CrNi18": "304", "ZnAl4Cu1": "Zamak 5", "ZnAl4Cu3": None}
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
            c = {e: number(v) for e, v in zip(el[2:], r[2:]) if e}
            c = {e: v for e, v in c.items() if v is not None}
            if c:
                yield alloy, m, str(r[1] or "") if m == "spark-OES" else "", c


def main(folder):
    out = []
    for alloy, m, lab, c in rows(folder):
        g = grades(c); want = SOLD[alloy]
        out.append(dict(alloy=alloy, in_table=want or "", method=m, laboratory=lab, first=g[0][0] if g else "", misfit=g[0][1] if g else None, inside="; ".join(n for n, s in g if s == 0), listed="; ".join(f"{n} {s}" for n, s in g)))
    d = pd.DataFrame(out); d.to_csv(ROOT / "results/metals_grades.csv", index=False); return d


if __name__ == "__main__":
    print(main(sys.argv[1]).drop(columns="inside").to_string())
