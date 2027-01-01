"""The second step (grades), the nitrile line, and materials that may be listed and never named."""
import pytest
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
    assert label("infrared", ["other polymer"], ["PA12"]).tolist() == ["PA"]
    assert "EVA" not in THIN and {"PBAT", "PBT", "SAN"} <= THIN and set(NAMED) == {"infrared", "raman", "dsc"}


@pytest.mark.parametrize("tm, family, want", [(131, "PE", "HDPE"), (111, "PE", "LDPE or LLDPE"), (222, "PA", "PA6"), (264, "PA", "PA66"), (250, "PET", "PET"), (224, "PET", "PBT")])
def test_grade_from_melting(tm, family, want):
    assert thermal.grade([thermal.Transition("Tm", tm, .6, thermal.PEAK)])[family] == want


def test_grade_by_density_and_lean():
    assert [grades.by_density(v, "PE") for v in (.95, .93, .918)] == ["HDPE", "MDPE", "LDPE or LLDPE"] and grades.by_density(1.13, "PA") is None
    assert grades.lean(.9, "PE") == "HDPE" and grades.lean(.1, "PE") == "LDPE or LLDPE" and grades.lean(.6, "PE") is None


def test_no_held_out_record_was_taken_out():
    d = pd.read_csv(ROOT / "data/label_proposals.csv")
    part = pd.read_csv(ROOT / "splits/grouped_infrared.csv").set_index("record_id").part
    assert len(d) and (part.reindex(d.record_id) != "test").all()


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


def test_advice_beyond_spectra():
    U, p = ["PVC", "PP", "PS"], np.array([.48, .47, .05])
    assert np.isclose(advice.chance_elements(p, U), .95)            # chlorine or none settles PVC against PP
    L = {"density": {"PVC": np.array([[9, 1, 1.]]), "PP": np.array([[1, 9, 1.]])}}
    r = dict(advice.rank(p, U, {}, {}, numbers=L, elements=True)); assert np.isclose(r["density"], .95) and np.isclose(r["elements"], .95)
    assert "density" not in dict(advice.rank(p, U, {}, {}, have=("density",), numbers=L))
    assert advice.splitting(["CaCO3", "MgCO3", "CaMg(CO3)2"])[:2] == ["Ca", "Mg"] and advice.splitting(["TiO2", "TiO2"]) == []
    x = dict(answer="ABSTAIN", candidates=[dict(formula="CaCO3"), dict(formula="NaNO3")], possible=["CaCO3", "NaNO3"])
    assert "Ca" in advice.pattern(x)[0]["why"] and advice.pattern(x, ["Ca"]) == [] and advice.pattern(x | dict(answer="calcite")) == []
    assert advice.pattern(dict(answer="ABSTAIN", candidates=[dict(formula="TiO2")] * 2, possible=["TiO2"]), ["Ti"])[0]["measure"] == "Raman"
    assert "13C" in advice.molecule(dict(msms=dict(answer="ABSTAIN")))[0]["measure"] and advice.molecule(dict(msms=dict(answer="toluene"))) == []


def test_the_advice_quotes_the_scores_on_file():
    import json
    for k, (_, pair, one) in advice.PARTNER.items():
        d = json.loads((ROOT / f"results/pairs_{pair}_seed0.json").read_text()); s = d["scores"]
        both = max(s[m]["first"] for m in ("search", "model") if m in s); alone = s["a" if d["pair"].split("+")[0] == one else "b"]["first"]
        assert (round(alone, 2), round(both, 2)) == advice.GAIN[k], k
    t = pd.read_csv(ROOT / "results/powder_summary.csv"); t = t[(t.question == "mineral or compound") & (t.group == "all")].set_index("route")
    assert (t["first"]["elements"], t["first"]["lines"], t.patterns["lines"]) == (138, 105, 201)


def test_a_class_a_channel_lacks_does_not_break_the_answer():
    """The version 4 tool stopped on DSC curves whose best class it could only list."""
    c = np.array(["PE", "silicone"])
    cal = Calibration(np.array(["PE"]), q=dict(search=.5, model=.5), novel=0.)
    r = dict(search=np.array([[0., 5.]]), model=np.array([[0., 5.]]), top=np.ones(1))
    assert len(cal.decide(r, classes=c)[2]) == 1


def test_powder_and_single_crystal_stay_apart(tmp_path):
    from ident.identify import read_powder
    x = np.arange(10, 80, .1); body = "\n".join(f"{a:.2f} {100 + 900 * np.exp(-.5 * ((a - 40) / .1) ** 2):.1f}" for a in x)
    for n in ("a.xy", "a.cif", "a.hkl"):
        (tmp_path / n).write_text(body)
    assert len(read_powder(tmp_path / "a.xy")[0]) == len(x)
    for n in ("a.cif", "a.hkl"):
        with pytest.raises(ValueError, match="single-crystal"):
            read_powder(tmp_path / n)


def test_powder_axis_goes_to_copper():
    from ident.powder import CU, to_copper
    t, ok = to_copper([20., 60.], CU)
    assert np.allclose(t, [20, 60]) and ok.all()
    t, _ = to_copper([2 * np.degrees(np.arcsin(.71073 / 2 / 2.0))], .71073)          # a 2 angstrom spacing seen with molybdenum
    assert np.isclose(t[0], 2 * np.degrees(np.arcsin(CU / 4)))


def test_powder_scores_hold_no_single_crystal():
    s = pd.read_csv(ROOT / "results/powder_summary.csv"); a = s[s.group == "all"]
    k = pd.read_csv(ROOT / "data/diffraction_type.csv")
    assert set(k.method) == {"powder", "not stated", "grazing incidence"} and (a.named_right <= a.named).all()


def _names():
    from ident.names import Names
    x = np.linspace(0, 1, 200)
    X = np.stack([np.exp(-((x - c) / .02) ** 2) for c in (.2, .5, .8)]).astype("f4")
    t = pd.DataFrame(dict(name=["natural rubber", "oxidized polyethylene", "gypsum"], formula=["", "", "Ca S O4 H4 O2"], laboratory="a", crystal=[False, False, True]))
    return Names(t, X, np.ones(X.shape, bool), x), X, np.ones(X.shape, bool)


def test_a_closer_untaught_material_holds_the_name_back():
    n, X, M = _names()
    assert n.closer(X, M, ["PP", "PE", "PP"], [.9, .9, .9]).tolist() == ["natural rubber", "", "gypsum"]       # oxidized PE is a variety of PE
    assert n.closer(X[:1], M[:1], ["PP"], [1.01]).tolist() == [""]


def test_the_name_shortlist_respects_the_elements_seen():
    n, X, M = _names()
    assert n.find(X[2], M[2])[0]["name"] == "gypsum" and [c["name"] for c in n.find(X[2], M[2], ["Ca", "S"], crystals=True)] == ["gypsum"]
    assert n.find(X[2], M[2], ["Si"], crystals=True) == []


def test_one_name_for_the_ways_a_mineral_is_written():
    from ident.names import clean
    assert clean("F4 Li Y") == clean("Li Y F4") and clean("Baryte") == clean("Barite") == "barite" and clean("Biogenic Silica (Sponge) - 1") == "biogenic silica"


def test_a_missing_reference_neither_helps_nor_hurts():
    from ident.values import weigh
    p = weigh([.5, .3, .2], [4., np.nan, 1.])[0]
    assert np.isclose(p[1], .3) and p[0] > .5 and np.isclose(p.sum(), 1)
    assert np.allclose(weigh([.5, .3, .2], [np.nan] * 3)[0], [.5, .3, .2])


def _ev(channel, p, alone=True, novel=False):
    from ident.fusion import Evidence
    c = ["PE", "PET", "PP"]
    p = np.array(p, float)
    return Evidence(channel, c, p, [x for x, v in zip(c, p) if v > .04], novel, alone)


def test_one_odd_measurement_is_set_aside_and_named():
    from ident.fusion import decide, stance
    from itertools import combinations
    names = ("infrared", "raman", "dsc", "tga")
    limits = {"+".join(sorted(s)): .5 for n in range(1, 5) for s in combinations(names, n)}
    rel = dict(infrared=.9, raman=.85, dsc=.6, tga=.6)
    pet, pe = [.01, .98, .01], [.98, .01, .01]
    d = decide([_ev("infrared", pet), _ev("raman", pet), _ev("dsc", pe)], ["PE", "PET", "PP"], limits, rel)
    assert d["status"] == "ANSWER" and d["answer"] == "PET" and d["set_aside"]["channel"] == "dsc"
    assert stance([_ev("dsc", pe)], "PET")["dsc"] == ("contradicts", "PE")
    d = decide([_ev("infrared", pet), _ev("raman", pet), _ev("dsc", pe), _ev("tga", pet)], ["PE", "PET", "PP"], limits, rel)
    assert d["answer"] == "PET"
    assert decide([_ev("infrared", pet), _ev("raman", pe)], ["PE", "PET", "PP"], limits, rel)["status"] == "CONFLICT"                       # two cannot settle it
    assert decide([_ev("infrared", pet), _ev("raman", pet), _ev("dsc", pe), _ev("tga", pe)], ["PE", "PET", "PP"], limits, rel)["status"] == "CONFLICT"    # two against two


def test_other_measurements_are_held_against_the_answer():
    from ident import together as t
    a = {r["measurement"]: r for r in t.agreement("PVC", {"infrared": ("supports", "PVC")}, {"sims": ["PET", "PVC"]}, {"density": ([.001, 5., np.nan], ["PVC", "PE", "PLA"])}, ["C", "O"])}
    assert a["density"]["stance"] == "contradicts" and a["elements"]["stance"] == "contradicts: no Cl was seen" and a["sims"]["stance"] == "has it in place 2"
    assert t.by_number([1., np.nan], ["PE", "PLA"], "PLA")[0] == "has no reference value for it" and t.by_elements(["Ti"], "PE")[0] == "cannot tell"
    assert t.plain("HDPE") == "PE" and t.plain("PA66") == "PA" and t.plain("Acrylonitrile Butadiene Styrene copolymer (ABS)") == "ABS"
    assert any("speaks against it: no Cl" in v for v in t.show(list(a.values()), "PVC"))


def test_a_map_saved_as_one_list_is_refused():
    from ident.preprocess import process
    x = np.tile(np.linspace(200, 1800, 400), 3)
    with pytest.raises(ValueError, match="several spectra"):
        process(x, np.random.default_rng(0).random(len(x)), "raman")


def test_new_classes_are_taught_only_where_they_were_recognised():
    from ident.data import CANDIDATES, TEACH, label
    assert label("infrared", ["wood", "oil paint", "zirconia"], None).tolist() == ["wood", "other polymer", "other crystalline"]
    assert label("raman", ["wood", "diamond"], None).tolist() == ["other polymer", "diamond"]
    assert label("infrared", ["other polymer"], ["wool"]).tolist() == ["keratin (wool, hair, feather)"]
    assert all(set(v) <= set(CANDIDATES[k]) for k, v in TEACH.items() if k in CANDIDATES)


def test_repeats_are_thinned_per_specimen():
    from ident import data
    source, most = next(iter(data.REPEATS.items()))
    d = pd.DataFrame(dict(source_id=[source] * (most + 5) + [source] * 2 + ["another"] * 40, sample_id=["a"] * (most + 5) + ["b"] * 2 + ["a"] * 40))
    k = data.few(d)
    assert k[:most + 5].sum() == most and k[most + 5:].all()
