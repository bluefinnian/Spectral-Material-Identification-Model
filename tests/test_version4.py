"""The second step (grades), the nitrile line, and materials that may be listed and never named."""
import numpy as np, pandas as pd, pytest

from agents.harvest import ROOT
from ident import fusion, grades, nitrile, thermal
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
