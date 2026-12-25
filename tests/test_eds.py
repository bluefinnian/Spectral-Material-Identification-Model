import pandas as pd
from agents.alloys import GRADES, ranges
from agents.harvest import ROOT


def test_each_grade_has_one_citation_and_ordered_ranges():
    a = pd.read_csv(ROOT / "data/alloys.csv", dtype={"grade": str})
    assert set(a.grade) == set(GRADES) and (a.groupby("grade").citation.nunique() == 1).all() and a.citation.notna().all()
    assert all(lo <= hi for g in GRADES for lo, hi in ranges(g).values())


def test_checked_grade_limits_agree_with_the_second_source():
    """Editions differ a little; a gap over 0.6 of the limit itself is a misreading unless a reason is given."""
    from agents.alloys_check import compare
    bad = [(r["grade"], r["element"]) for r in compare() if not r["note"] and abs(r["max_used"] - r["max_second"]) > .6 * r["max_second"]]
    assert len(list(compare())) > 600 and bad == []
