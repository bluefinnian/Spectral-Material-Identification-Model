"""The second step (grades), the nitrile line, and materials that may be listed and never named."""
import numpy as np, pandas as pd, pytest

from agents.harvest import ROOT
from ident import advice, fusion, grades, nitrile, thermal
from ident.channels import Calibration
from ident.data import NAMED, THIN, label

X = np.arange(2000., 2400., 2.)


def spectrum(height, seed=0):
    return 1 + 1e-3 * X + height * np.exp(-.5 * ((X - 2237) / 5) ** 2) + np.random.default_rng(seed).normal(0, .02, len(X))


def test_nitrile_line_is_seen_and_not_invented():
    assert nitrile.strength(X, spectrum(.5)) > 10
    assert np.mean([nitrile.strength(X, spectrum(0, s)) > 5 for s in range(200)]) < .1      # white noise alone passes 6 % of the time
    assert nitrile.strength(X[X < 2200], spectrum(.5)[X < 2200]) is None


def test_nitrile_moves_only_the_styrene_plastics():
    c = ["ABS", "PE", "PS"]
    P = np.array([[.3, .2, .5]])
    a, b = nitrile.reweigh(P, c, "raman", 20.), nitrile.reweigh(P, c, "raman", 0.)
    assert a[0, 0] > .7 and b[0, 2] > .7
    assert a[0, 1] == b[0, 1] == .2 and np.isclose(a.sum(), 1) and np.isclose(b.sum(), 1)
    assert (nitrile.reweigh(P, c, "raman", None) == P).all() and (nitrile.reweigh(P, c, "dsc", 20.) == P).all()


def test_thin_classes_are_never_named():
    c = np.array(["PBAT", "PET"])
    cal = Calibration(c, q=dict(search=.5, model=.5), novel=0.)
    r = dict(search=np.array([[5., 0.], [0., 5.]]), model=np.array([[5., 0.], [0., 5.]]), top=np.ones(2))
    assert cal.decide(r)[2].tolist() == [False, True]
    e = fusion.evidence("infrared", c, cal.proba(r), np.zeros(2, bool), .5, .5)
    assert not e[0].alone and e[1].alone
    assert fusion.decide([e[0]], list(c), {"infrared": 0.}, {})["status"] == "ABSTAIN"


def test_named_plastics():
    assert label("infrared", ["other polymer", "HDPE", "other polymer"], ["EVA", "HDPE", None]).tolist() == ["EVA", "PE", "other polymer"]
    assert label("reflectance", ["other polymer"], ["EVA"]).tolist() == ["other polymer"]
    assert "EVA" not in THIN and {"PBAT", "PBT", "SAN"} <= THIN and set(NAMED) == {"infrared", "raman", "dsc"}


@pytest.mark.parametrize("tm, family, want", [(131, "PE", "HDPE"), (111, "PE", "LDPE or LLDPE"), (222, "PA", "PA6"), (264, "PA", "PA66"), (250, "PET", "PET"), (224, "PET", "PBT")])
def test_grade_from_melting(tm, family, want):
    assert thermal.grade([thermal.Transition("Tm", tm, .6, thermal.PEAK)])[family] == want


def test_grade_by_density_and_lean():
    assert [grades.by_density(v, "PE") for v in (.95, .93, .918)] == ["HDPE", "MDPE", "LDPE or LLDPE"] and grades.by_density(1.13, "PA") is None
    assert grades.lean(.9, "PE") == "HDPE" and grades.lean(.1, "PE") == "LDPE or LLDPE" and grades.lean(.6, "PE") is None


def test_no_held_out_record_was_taken_out():
    d = pd.read_csv(ROOT / "data/label_doubts.csv")
    part = pd.read_csv(ROOT / "splits/grouped_infrared.csv").set_index("record_id").part
    assert len(d) and (part[d.record_id] != "test").all()


def test_new_label_needs_the_lines():
    from ident.relabel import LINES, shows
    axis, z = np.arange(650., 3700., 6.), [20.]
    draw = lambda lines: sum(.1 * np.exp(-.5 * ((axis - n) / 8) ** 2) for n in lines)[None]
    assert shows(draw(LINES["PP"]), axis, "PP")[0] and not shows(draw(LINES["PP"]), axis, "PE")[0]
    assert shows(draw(LINES["PE"]), axis, "PE")[0] and not shows(draw(LINES["PE"]), axis, "PP")[0]
    assert shows(draw(LINES["ABS"]), axis, "ABS", z)[0] and not shows(draw(LINES["ABS"]), axis, "ABS", [1.])[0]


def test_advice():
    U, p = ["PE", "PP", "PS"], np.array([.48, .47, .05])
    sharp = dict(classes=U, by={c: np.tile(np.where(np.array(U) == c, .98, .01), (5, 1)) for c in U})
    blunt = dict(classes=U, by={c: np.full((5, 3), 1 / 3) for c in U})
    r = advice.rank(p, U, {"raman": sharp, "tga": blunt}, {})
    assert r[0][0] == "raman" and r[0][1] > .95 and np.isclose(r[1][1], .48)
    case = lambda **k: dict(per_channel={"infrared": {}}, status="ABSTAIN", answer="ABSTAIN", ranked=list(zip(U, p))) | k
    ask = lambda c, **k: [a["measure"] for a in advice.advise(c, U, p, {"infrared": sharp, "raman": sharp, "tga": blunt}, {}, **k)]
    assert ask(case()) == ["Raman"]
    assert ask(case(status="ANSWER", answer="PE")) == ["DSC, heating run"]
    assert ask(case(status="ANSWER", answer="PE", grade=dict(grade="HDPE", read_from="density"))) == []
    assert ask(case(status="CONFLICT", answer="CONFLICT", conflict=dict(repeat="raman")))[0].startswith("repeat the raman")
    assert "pyrolysis" in ask(case(), unfamiliar=["infrared"])[0]
