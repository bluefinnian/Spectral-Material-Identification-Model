"""Checks on the identifiers. Tests that need the corpus or the built model are skipped where those files are missing."""
import json

import numpy as np, pandas as pd, pytest

from agents.harvest import OUT, ROOT
from ident import bands, fusion, mix, thermal, xrd
from ident.channels import Calibration, Out, ece, softmax
from ident.preprocess import SPECS, process
from ident.search import Library

AX = np.arange(500, 4001, 2.)


def lines(*p, w=8, base=0.):
    return sum(h * np.exp(-((AX - c) / w) ** 2) for c, h in p) + base


PEAKS = {"a": [(720, .5), (1465, .6), (2850, .8), (2918, 1)], "b": [(1095, .8), (1245, .9), (1715, 1), (725, .6)]}


def test_library_and_user_spectra_take_the_same_road():
    y = lines(*PEAKS["b"])
    a, _ = process(AX, y, "infrared", "absorbance")
    b, _ = process(AX[::-1], (100 * 10 ** -y)[::-1], "infrared", "transmittance %")   # reversed and in per cent transmittance
    c, _ = process(AX, 3 * y + 2 + AX / 2000, "infrared", "absorbance")               # scaled, on a sloping baseline
    assert a @ b > .995 and a @ c > .98


def test_points_not_measured_are_masked_not_invented():
    k = AX > 900
    x, m = process(AX[k], lines(*PEAKS["a"])[k], "infrared")
    assert not m[SPECS["infrared"].axis < 890].any() and (x[~m] == 0).all()


def test_search_finds_the_right_class_on_a_partial_range():
    X, M = map(np.stack, zip(*[process(AX, lines(*PEAKS[c]), "infrared") for c in "ab"]))
    L = Library(X, M, ["a", "b"], SPECS["infrared"].axis)
    k = AX > 1000
    q, m = process(AX[k], lines(*PEAKS["b"], base=.1)[k], "infrared")
    S = L.best(q[None], m[None])[0]
    assert S[1] > .95 and S[1] > S[0] + .3


def test_transitions_read_differently_cannot_be_compared():
    a = thermal.Transition("Tg", 60., .5, thermal.MID)
    assert a.minus(thermal.Transition("Tg", 58., .5, thermal.MID))[0] == 2
    for conv in ("onset (ISO 11357-2)", thermal.NOT_STATED):
        with pytest.raises(thermal.ConventionMismatch):
            a.minus(thermal.Transition("Tg", 58., .5, conv))
    with pytest.raises(thermal.ConventionMismatch):
        thermal.Transition("Tg", 60., .5, thermal.NOT_STATED).minus(thermal.Transition("Tg", 58., .5, thermal.NOT_STATED))


def curve(exo_down=True):
    T = np.arange(0, 200, .5)
    q = .1 + .0005 * T + .06 / (1 + np.exp(-(T - 60) / 1.5)) + 1.0 * np.exp(-((T - 165) / 4) ** 2) - .3 * np.exp(-((T - 110) / 5) ** 2)
    return T, q if exo_down else -q


@pytest.mark.parametrize("down", [True, False])
def test_dsc_reads_known_transitions_either_way_up(down):
    T, q = curve(down)
    for stated in ("down" if down else "up", None):        # with and without the direction written in the file
        r = thermal.process_dsc(T, q, "heat flow W/g", dict(segment="heating", heating_rate_K_min=10, exotherm_direction=stated))
        t = {a.name: a.value for a in r["transitions"]}
        assert abs(t["Tm"] - 165) <= 1 and abs(t["Tcc"] - 110) <= 1 and abs(t["Tg"] - 60) <= 2
        assert t["dHm"] == pytest.approx(np.sqrt(np.pi) * 4 * 60 / 10, rel=.1)     # J/g, area of the melting peak


def test_no_enthalpy_without_mass_or_rate():
    T, q = curve()
    for kind, c in (("heat flow mW", dict(heating_rate_K_min=10)), ("heat flow W/g", {})):
        assert "dHm" not in [a.name for a in thermal.process_dsc(T, q, kind, dict(segment="heating", exotherm_direction="down", **c))["transitions"]]


def test_crystallinity_and_its_uncertainty():
    v, u = thermal.crystallinity(103.5, 2., "PP")
    assert v == pytest.approx(50) and u == pytest.approx(50 * np.hypot(2 / 103.5, .05))


@pytest.mark.parametrize("fn", ["cls", "mcr", "nmf"])
def test_unmixing_recovers_a_clean_mixture(fn):
    S = np.stack([process(AX, lines(*PEAKS[c]), "infrared")[0] for c in "ab"]).astype(float)
    f = np.array([.05, .2, .5])
    D = np.outer(1 - f, S[0]) + np.outer(f, S[1])
    e = np.array([mix.cls(x, S, np.arange(2), 2)[0][1] for x in D]) if fn == "cls" else getattr(mix, fn)(D, S)[0][:, 1]
    assert np.abs(e - f).max() < .03


def test_limit_of_detection_needs_every_larger_fraction_to_pass():
    d = np.ones((100, 4), bool); d[:20, 2] = False
    assert mix.limit_of_detection([.05, .1, .2, .5], d) == .5
    assert mix.limit_of_detection([.05, .1, .2, .5], np.zeros((10, 4), bool)) is None


def test_two_phase_pattern_gives_weight_fractions():
    r = {k: next(q for q in xrd.lines() if q["phase"] == k) for k in ("ferrite", "austenite")}
    y = 1e4 * (.7 * xrd.profile(r["ferrite"], xrd.GRID, .25) + .3 * xrd.profile(r["austenite"], xrd.GRID, .25)) / xrd.profile(r["ferrite"], xrd.GRID, .25).max() + 100
    f = xrd.fit(y, xrd.GRID, [r["ferrite"], r["austenite"]])
    assert f["fractions"][1] == pytest.approx(.3, abs=.02) and f["Rwp"] < 3


def test_diffraction_answer_says_it_is_simulated_and_uncalibrated():
    r = next(q for q in xrd.lines() if q["phase"] == "Cu")
    m = xrd.match(xrd.GRID, 5e3 * xrd.profile(r, xrd.GRID, .3) / xrd.profile(r, xrd.GRID, .3).max() + 50)
    assert m["answer"] == "Cu" and m["probability"] is None and "SIMULATED" in m["candidates"][0]["reference"]


def test_calibration_is_from_unseen_sources_and_covers_them():
    rng = np.random.default_rng(0)
    n, c = 4000, np.array(["a", "b", "c"])
    y = rng.integers(3, size=n)
    L = rng.normal(size=(n, 3)); L[np.arange(n), y] += 2
    o = Out(c, c[y], rng.integers(4, size=n).astype(str), L, 3 * L, rng.random(n), np.arange(n))
    k = Calibration.fit(o)
    P = softmax(3 * L, k.t_model)
    assert k.t_model < .9 and ece(P.max(1), P.argmax(1) == y)[0] < .05        # an overconfident model is cooled down
    assert np.mean(1 - P[np.arange(n), y] <= k.q["model"]) == pytest.approx(.9, abs=.02)


def ev(ch, p, kept, novel=False):
    return fusion.Evidence(ch, ["PE", "PP", "PET"], np.array(p), kept, novel)


def test_two_sure_channels_that_disagree_are_a_conflict_not_an_average():
    r = fusion.decide([ev("infrared", [.97, .02, .01], ["PE"]), ev("dsc", [.03, .02, .95], ["PET"])], ["PE", "PET", "PP"], {"dsc+infrared": .5}, dict(infrared=.9, dsc=.6))
    assert r["status"] == "CONFLICT" and r["answer"] is None and r["conflict"]["repeat"] == "dsc"


def test_agreeing_channels_strengthen_each_other_and_an_unfamiliar_one_is_silent():
    a, b = ev("infrared", [.6, .3, .1], ["PE", "PP"]), ev("dsc", [.6, .1, .3], ["PE", "PET"])
    u = ["PE", "PET", "PP"]
    assert fusion.combine([a, b], u)[0] > .75
    assert np.allclose(fusion.combine([a, ev("raman", [0, 0, 1], ["PET"], True)], u), fusion.combine([a], u))


@pytest.mark.parametrize("name", ["micrograph", "xrd", "morphology"])
def test_fusion_refuses_what_carries_no_calibrated_identity(name):
    with pytest.raises(ValueError):
        ev(name, [1, 0, 0], ["PE"])


def test_band_table_reads_a_polyester():
    x, _ = process(AX, lines(*PEAKS["b"]), "infrared")
    assert "PET" in {c for r in bands.read(x, "infrared") for c in r["points_to"]}


@pytest.mark.skipif(not OUT.exists(), reason="needs the corpus")
def test_no_test_source_reaches_training():
    from ident.channels import Channel
    for c in ("raman", "dsc"):
        ch = Channel(c)
        assert not set(ch.d.source.iloc[ch.dev]) & set(ch.d.source.iloc[ch.test])


@pytest.mark.skipif(not (ROOT / "models/identify.pkl").exists(), reason="needs python -m ident.build")
def test_identify_tool_end_to_end(tmp_path, capsys):
    from ident import identify
    y = lines((720, .5), (1465, .6), (1471, .3), (2850, .9), (2918, 1), w=9)
    f = tmp_path / "pe.csv"
    f.write_text("Wavenumber;Transmittance\n" + "\n".join(f"{a:.1f};{b:.4f}".replace(".", ",") for a, b in zip(AX, 100 * 10 ** -y)))
    assert identify.main(["--ir", str(f), "--json"]) == 0
    r = json.loads(capsys.readouterr().out)
    assert r["ranked"][0][0] == "PE" and r["per_channel"]["infrared"]["read_as"] == "transmittance %"
    g = tmp_path / "noise.csv"
    g.write_text("\n".join(f"{a},{b}" for a, b in zip(AX, np.random.default_rng(0).random(len(AX)))))
    identify.main(["--ir", str(g), "--json"])
    assert json.loads(capsys.readouterr().out)["answer"] == "ABSTAIN"


def _sticks(lines, seed=0):
    rng = np.random.default_rng(seed)
    x = np.arange(10, 90, .02)
    y = sum(1000 * np.exp(-.5 * ((x - t) / .08) ** 2) for t in lines)
    return x, y + rng.normal(20, 1, len(x))


def test_crystal_system_from_positions():
    from ident import crystal
    two = lambda q: 2 * np.degrees(np.arcsin(np.sqrt(q) * crystal.LAM / 2))
    fcc = [two(n / 4.05 ** 2) for n in (3, 4, 8, 11, 12)]
    a = crystal.from_pattern(*_sticks(fcc))
    assert a["answer"] == "cubic" and a["candidates"][0]["centring"] == "F" and abs(a["candidates"][0]["cell"][0] - 4.05) < .01
    rng = np.random.default_rng(1)  # random lines must not be given a cell
    assert np.mean([crystal.index(np.sort(rng.uniform(15, 85, 9)), 10, 90)["answer"] != "ABSTAIN" for _ in range(12)]) <= .1


def test_phase_search_needs_the_elements_to_name_a_compound():
    from ident import phase, xrd
    r = next(q for q in xrd.lines() if q["phase"] == "TiO2 anatase")
    y = 5e3 * xrd.profile(r, xrd.GRID, .3) / xrd.profile(r, xrd.GRID, .3).max() + 50
    formula = {"TiO2 anatase": "TiO2", "TiO2 rutile": "TiO2", "quartz": "SiO2", "calcite": "CaCO3", "Cu": "Cu", "ferrite": "Fe"}
    row = lambda q, f: dict(library_id=q["id"], source_id="cod", structure_basis="measured", phase=q["phase"], formula=f, elements=" ".join(phase.composition(f)), space_group={"TiO2 anatase": 141, "TiO2 rutile": 136}.get(q["phase"], 1),
                            crystal_system="tetragonal", volume=1., two_theta=q["two_theta"], intensity=q["intensity"])
    d = [row(q, formula[q["phase"]]) for q in xrd.lines() if q["phase"] in formula]
    d.append(row(r, "ZrO2") | dict(library_id="twin", phase="look-alike"))      # another compound with the same lines
    lib = phase.Library(pd.DataFrame(d))
    m = phase.identify(xrd.GRID, y, lib)
    assert m["answer"] == "ABSTAIN" and {"TiO2", "ZrO2"} <= set(m["possible"])
    assert phase.identify(xrd.GRID, y, lib, ["Ti", "O"])["answer"] == "TiO2 anatase"
    assert "Nb" in phase.identify(xrd.GRID, y, lib, ["Ti", "O", "Nb"])["reason"]     # a phase without one of the elements is not the whole sample
    assert phase.identify(*_sticks([17.3, 31.9, 52.2]), lib, ["Ti", "O"])["answer"] == "ABSTAIN"


def test_formula_reader():
    from ident.phase import composition
    assert composition("Ba(FeAs)2") == pytest.approx({"Ba": .2, "Fe": .4, "As": .4}) and composition("Ca(NH3)2") == pytest.approx({"Ca": 1 / 3, "N": 2 / 3})


def test_published_bands_name_a_material_without_examples():
    from ident import readout
    t = {"A": np.array([800., 1000., 1300., 1600.]), "B": np.array([900., 1100., 1450., 1700.])}
    from ident.preprocess import SPECS
    ax = SPECS["raman"].axis
    x = sum(np.exp(-.5 * ((ax - w) / 6) ** 2) for w in t["A"])
    s = readout.score_bands(x, np.ones(len(ax), bool), "raman", t)
    assert readout.decide(s)[0] == "A"


def test_transitions_need_a_stated_convention(tmp_path, monkeypatch):
    from ident import readout
    k = tmp_path / "known.parquet"
    pd.DataFrame([dict(material_label="PET", property="Tm", value=250., value_basis="measured", convention="peak"), dict(material_label="PLA", property="Tm", value=170., value_basis="measured", convention="not stated")]).to_parquet(k)
    monkeypatch.setattr(readout, "KNOWN", k)
    assert set(readout.thermal_table()) == {("PET", "Tm")}


def test_two_channels_that_each_abstain_do_not_make_an_answer():
    a, b = ev("infrared", [.6, .3, .1], ["PE", "PP"]), ev("tga", [.7, .2, .1], ["PE", "PP"])
    u, lim = ["PE", "PET", "PP"], {"infrared+tga": .5}
    a.alone = b.alone = False
    assert fusion.decide([a, b], u, lim, {})["status"] == "ABSTAIN"
    a.alone = True
    assert fusion.decide([a, b], u, lim, {})["answer"] == "PE"


# molecules: small made-up peak lists, nothing downloaded
def test_molecule_search_scores_itself_highest():
    from ident import molecules as M
    x, y = M.clean_ms([50, 77, 51, 105], [20, 100, 40, 1e-9])
    assert list(x) == [50, 51, 77] and abs(y.sum() - 1) < 1e-9          # sorted, dust removed
    z = M.clean_ms([91, 92, 65], [100, 60, 10])
    start = np.array([0, 3, 6]); X, Y = np.r_[x, z[0]], np.r_[y, z[1]]
    f = M.ms_scores(x, y, -1., True, start, X, Y, np.full(2, -1.), np.ones(2, bool), np.arange(2), 1.3, .53)
    assert np.allclose(f[0, :5], 1, atol=1e-5) and np.allclose(f[1, :5], 0, atol=1e-5)


def test_nmr_search_tolerates_small_shifts():
    from ident import molecules as M
    q, m = M.clean_nmr([171.1, 14.2, 60.4])
    X, start = np.r_[q + .1, q + 5.], np.array([0, 3, 6])
    f = M.nmr_scores(q, m, start, X, np.zeros(6, np.int8), np.arange(2), .4, M.nmr_self(start, X, .4))
    assert f[0, 0] > .95 and f[0, 1] == 1 and f[1, 1] == 0 and f[1, 0] < .01


def test_spectrum_heavier_than_its_molecule_is_set_aside():
    from ident import molecules as M
    d = pd.DataFrame(dict(formula=["C2H5NO2", "C8H8"], mz=[[73, 147, 204], [51, 78, 104]], intensity=[[100, 50, 30], [20, 40, 100]]))
    assert list(M.too_heavy(d)) == [True, False] and abs(M.mass("C8H8") - 104.0626) < 1e-3


def test_answer_limit_needs_the_target():
    from ident import molecules as M
    s = np.linspace(1, 0, 200)
    b = pd.DataFrame(dict(query=np.arange(200), score=s, right=s > .5))
    assert .45 < M.limit(b, np.repeat(["a", "b"], 100)) < .55
    assert M.limit(b.assign(right=False), np.repeat(["a", "b"], 100)) == np.inf


def test_peak_lists_are_read_in_both_forms():
    from ident import molecules as M
    assert list(M.read_peaks("128.4, 127.9 40.4")[0]) == [128.4, 127.9, 40.4]
    x, y = M.read_peaks("m/z height\n77.0 100\n105.0 50")
    assert list(x) == [77, 105] and list(y) == [100, 50]
    with pytest.raises(ValueError):
        M.read_peaks("no_such_file.txt")


def test_pyrolysis_products_share_their_points():
    from ident.pyrolysis import verdict
    L = {"a": {"PS": "monomer"}, "b": {"PS": "monomer", "PVC": "pyrolysis product"}}
    pts, seen = verdict([("a", "x", .95), ("b", "y", .99), ("b", "y", .91), ("a", "x", .5), ("c", "z", 1.)], L)
    assert pts == {"PS": 1.5, "PVC": .5} and len(seen) == 2


def test_two_techniques_rank_the_shared_molecule_first():
    """The right molecule is second best in each technique, behind a different wrong one, and the sum puts it first."""
    from ident import pairs as p
    t = pd.DataFrame(dict(query=0, molecule=["right", "x", "y"], right=[True, False, False], a=[.90, .95, .20], b=[.90, .10, .95]))
    assert p.place(t, t.a).place[0] == 1 and p.place(t, t.b).place[0] == 1
    assert p.place(t, t.a + t.b).place[0] == 0


def test_a_tie_or_an_absent_molecule_is_not_a_hit():
    from ident import pairs as p
    t = pd.DataFrame(dict(query=[0, 0, 1], molecule=["right", "x", "x"], right=[True, False, False]))
    z = p.place(t, [.5, .5, .9])
    assert z.place[0] == 1 and z.place[1] == 999


def test_an_index_does_not_judge_a_plastic_it_has_no_value_for():
    from ident import techniques as t
    table = pd.DataFrame(dict(cls=["PMMA", "PMMA", "PS", "PS"], laboratory=list("abab"), n=[1.490, 1.492, 1.590, 1.591]))
    L, _ = t.weigh(1.491, table, ["PMMA", "PS", "PE"])
    assert L[0] > L[1] and np.isnan(L[2])


def test_elements_ignore_what_xray_spectra_cannot_see():
    from ident import techniques as t
    assert t.elements("CaSO4.2H2O") == {"Ca", "S", "O"} and t.elements("(C8H8)n") == {"C"}


def test_a_density_does_not_judge_a_plastic_without_a_value():
    from ident import values as v
    t = pd.DataFrame(dict(cls=["PE", "PE", "PET", "PET"], laboratory=list("abab"), value=[.93, .94, 1.40, 1.39], mixed=False, range=False, low=np.nan, high=np.nan))
    L = v.density_likelihood(.935, t, ["PE", "PTFE", "PET"])
    assert L[0] > L[2] and np.isnan(L[1])


def test_elemental_analysis_cannot_split_pe_from_pp():
    from ident import values as v
    ref = pd.DataFrame(dict(cls=["PE", "PP", "PS"], C=[85.6, 85.6, 92.3], H=[14.4, 14.4, 7.7], N=[0., 0., 0.]))
    a, b, c = v.chns_likelihood(dict(C=85., H=14.), ref, dict(C=2., H=1., N=.5), ["PE", "PP", "PS"])
    assert a == b > c


def test_a_pyrolysis_run_finds_its_own_plastic():
    from ident import pyrolysis_runs as r
    x = np.array([50., 69., 100., 104.])
    runs = pd.DataFrame(dict(run=["1", "2"], key=["PMMA", "PS"], material=["PMMA", "PS"], laboratory=["a", "b"], authors="", url="", licence_id=""))
    s = r._vectors([(x, [1, 9, 5, 0]), (x, [2, 0, 0, 9])])
    b = dict(runs=runs, sums=s, products=[s[:1], s[1:]], temperature={w: .05 for w in r.WAYS})
    out = r.find(b, (x, [1, 8, 5, 0]), [(x, [1, 8, 5, 0])])
    assert out[0]["name"] == "PMMA" and out[0]["share"] > .9


def test_a_mirror_reflection_becomes_an_absorption():
    from ident.preprocess import absorption_index
    x = np.linspace(650, 4000, 4000)
    n = np.sqrt(2.25 + sum(s * c * c / (c * c - x * x - 1j * w * x) for c, w, s in ((1100, 20, .02), (1730, 25, .03), (2920, 30, .01))))
    k, m = absorption_index(x, abs((n - 1) / (n + 1)) ** 2), (x > 900) & (x < 3300)
    assert np.corrcoef(k[m], n.imag[m])[0, 1] > .95


def test_metals_go_to_the_free_cell_and_compounds_do_not():
    from ident.identify import is_metal, metals, read_composition, show_metals
    from ident import alloy
    assert all(is_metal(e) for e in (["Fe", "C"], ["Al", "Si"], ["Ti"], ["Cu", "Zn"])) and not any(is_metal(e) for e in (["Ti", "O"], ["Ti", "C"], ["Mg", "Si"], ["Si"], ["Si", "C"], ["Fe", "S"], []))
    c = read_composition("Fe=66, Cr=17,Ni=12,Mo=2.5,S=0.01")
    assert is_metal(c, c) and not is_metal(["Fe", "S"], dict(Fe=47, S=53))
    with pytest.raises(ValueError):
        read_composition("steel")
    x = np.arange(40, 130, .02); y = 100 + np.random.default_rng(0).normal(0, 5, len(x))
    for t, h in zip(alloy.angle(alloy.spacing("fcc", 3.597), 1.7902), alloy.LINES["fcc"][1]):
        if np.isfinite(t):
            y += 3000 * h * np.exp(-((x - t) / .15) ** 2)
    files = dict(xrd=(x, y)); r = metals(files, composition=c, wavelength=1.7902)
    assert not files and r["xrd"]["answer"] == "fcc" and r["xrd"]["phases"][0]["families"][0].startswith("austenitic") and "316" in [g for g, _ in r["grade"]["grades"]]
    assert "near twin" in show_metals(r)
    files = dict(xrd=(x, y)); assert metals(files, ["Ti", "O"]) == {} and files            # a compound stays with the phase search


def test_a_pattern_of_no_simple_metal_goes_on_to_the_phase_search():
    from ident.identify import metals
    x = np.arange(20, 100, .02); g = np.random.default_rng(1)
    files = dict(xrd=(x, 100 + sum(1000 * h * np.exp(-((x - t) / .1) ** 2) for t, h in zip(g.uniform(22, 98, 25), g.uniform(.2, 1, 25))) + g.normal(0, 5, len(x))))
    r = metals(files, metal=True)
    assert r["xrd"]["answer"] == "ABSTAIN" and "xrd" in files and "known phases" in r["xrd"]["reason"]


def test_all_the_evidence_for_a_substance_counts():
    from ident import molecules as M
    d = pd.DataFrame(dict(inchikey14=["A", "A", "B", "C"], group=["x", "y", "x", "x"], precursor_mz=[150.05, 150.05, 150.05, 200.], instrument_type=["LC-ESI-QTOF"] * 4, ion_mode=["positive"] * 4,
                          mz=[[50, 77, 150.05], [50, 77, 105, 150.05], [60, 91, 150.05], [50, 77]], intensity=[[20, 50, 100], [20, 100, 40, 1], [30, 100, 100], [20, 100]],
                          **{"isomers": 3., "has NMR": True, "natural product": False}))
    S = M.Spectra("MS/MS", d)
    lib = np.arange(4)
    x, y = M.clean_ms([50, 77, 105, 150.05], [20, 100, 40, 100])
    t = M.weigh(S, (x, y, 150.05, False, False), lib)
    assert list(t.molecule) == ["A", "B"]                       # C has another precursor mass
    assert t["best cosine bare"][0] > .999 and t["query peaks bare"][0] == 3       # equal once the precursor peak is set aside
    assert list(t.laboratories) == [2, 1] and list(t["laboratories of the rival"]) == [1, 2] and t["spectra"][0] == 2
    import pickle
    S.labs(lib); assert "_labs" not in pickle.loads(pickle.dumps(S)).__dict__ and "_bare" not in pickle.loads(pickle.dumps(S)).__dict__


def test_salts_and_tautomers_count_as_one_substance():
    t = pd.read_csv(ROOT / "data/molecules/same_substance.csv")
    assert t.inchikey14.is_unique and not set(t.key) & set(t.inchikey14)       # one step leads to the name that stands for all


def test_list_keeps_the_agreed_material_first():
    from ident.channels import together
    r = np.random.default_rng(0)
    P, S = r.dirichlet(np.ones(6), 300), r.dirichlet(np.ones(6), 300)
    k = P.argmax(1) == S.argmax(1)
    assert k.any() and (together("infrared", P, S)[k].argmax(1) == P[k].argmax(1)).all()
    assert (together("reflectance", P, S) == P).all()


def test_nitrile_line_moves_weight_to_asa_too():
    from ident import nitrile as N
    P = N.reweigh(np.array([[.1, .1, .6, .2]]), ["ABS", "ASA", "PS", "PVC"], "infrared", 50.)[0]
    assert P[1] > P[2] and P[3] == .2 and abs(P.sum() - 1) < 1e-9
