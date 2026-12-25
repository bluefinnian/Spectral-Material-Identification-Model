import pandas as pd
from agents.alloys import GRADES, ranges
from agents.harvest import ROOT


def test_each_grade_has_one_citation_and_ordered_ranges():
    a = pd.read_csv(ROOT / "data/alloys.csv", dtype={"grade": str})
    assert set(a.grade) == set(GRADES) and (a.groupby("grade").citation.nunique() == 1).all() and a.citation.notna().all()
    assert all(lo <= hi for g in GRADES for lo, hi in ranges(g).values())
