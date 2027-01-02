import numpy as np, pytest

from ident import alloy, grade, special, xps_elements


def pattern(phases, lam=1.5418, shift=0., lo=20, hi=100, noise=8, seed=0):
    """SIMULATED pattern: [(structure, a, c, height)] with a resolved K-alpha doublet, a sloping background and counting noise."""
    x = np.arange(lo, hi, .02); y = 200 - x
    for k, a, c, height in phases:
        for t, i in zip(alloy.angle(alloy.spacing(k, a, c), lam, shift), alloy.LINES[k][1]):
            if np.isfinite(t):
                d = np.degrees(alloy.DOUBLET[lam] * np.tan(np.radians(t / 2)))
                y = y + height * i * (np.exp(-((x - t + d * 2 / 3) / .12) ** 2) + .5 * np.exp(-((x - t - d * 4 / 3) / .12) ** 2))
    return x, y + np.random.default_rng(seed).normal(0, noise, len(x))


@pytest.mark.parametrize("kind,a,c,lam", [("fcc", 3.595, None, 1.5418), ("bcc", 2.873, None, 1.7902), ("hcp", 2.93, 4.67, 1.5418), ("fcc", 4.05, None, 1.7902), ("bcc", 3.29, None, .7107)])
def test_one_phase(kind, a, c, lam):
    r = alloy.identify(*pattern([(kind, a, c or np.nan, 4000)], lam, lo=12 if lam < 1 else 20, hi=60 if lam < 1 else 110), lam)
    assert r["answer"] == kind and abs(r["phases"][0]["a"] / a - 1) < .003


def test_two_phases_and_a_displaced_specimen():
    r = alloy.identify(*pattern([("bcc", 2.873, np.nan, 4000), ("fcc", 3.595, np.nan, 1200)], shift=.3))
    assert r["answer"] == "bcc+fcc" and abs(r["phases"][1]["a"] / 3.595 - 1) < .005


def test_no_metal_is_left_alone():
    x = np.arange(20, 100, .02); rng = np.random.default_rng(1)
    y = 100 + sum(1000 * h * np.exp(-((x - t) / .1) ** 2) for t, h in zip(rng.uniform(22, 98, 25), rng.uniform(.2, 1, 25))) + rng.normal(0, 5, len(x))
    assert alloy.identify(x, y)["answer"] == "ABSTAIN"
    assert alloy.identify(x, rng.normal(100, 10, len(x)))["answer"] == "ABSTAIN"


def test_families_use_the_composition():
    p = dict(structure="fcc", a=3.597, c=None)
    assert alloy.families(p, dict(Fe=66, Cr=17, Ni=12, Mo=2.5))[0].startswith("austenitic") and "nickel superalloy" in alloy.families(p, dict(Ni=53, Cr=19, Fe=18, Nb=5, Mo=3))
    assert len(alloy.families(p)) >= 3                                   # the cell alone can't tell them apart


def test_expected_cell():
    assert abs(alloy.expected_cell(alloy.atomic(dict(Cu=100)), "fcc") / 3.615 - 1) < .004 and alloy.expected_cell({"Xx": 1}, "fcc") is None


def test_grade_verdict_fits_comes_close_or_declines():
    v = grade.verdict(dict(Fe=93.3, Ni=3.96, Cr=1.36, Mn=.34, Mo=.2, Si=.26))          # 45NiCrMo16, in no table of ours
    assert v["answer"] == "close to" and len(v["grades"]) == 1
    assert grade.verdict(dict(Au=100))["answer"] == "none"
    v = grade.verdict(dict(Fe=98.5, Mn=.75)); assert v["answer"] == "fits" and "carbon" in v["note"]
    assert grade.verdict(dict(Ni=53, Cr=19, Fe=18, Nb=5, Mo=3, Ti=.9, Al=.5))["grades"][0][0] == "Inconel 718"


def test_cast_irons():
    """Ductile iron is found, grades without published limits are never proposed, and the note says that composition can't tell the kinds of cast iron apart."""
    import pandas as pd
    d = pd.read_csv(grade.ROOT / "data/alloys.csv"); iron = d[d.family.str.endswith(" iron")]
    assert set(iron.family) == {"grey iron", "ductile iron", "compacted iron"}
    open_ = set(iron[iron.basis == "no published limits"].grade)
    assert open_ == {"Dura-Bar G2", "GJV 400", "GJV 450"} and not open_ & set(grade.table())
    assert grade.table()["60-40-18"]["family"] == "ductile iron"
    v = grade.verdict(dict(Fe=93.4, C=3.4, Si=2.5, Mn=.3, Mg=.04, P=.02)); assert v["grades"][0][0] == "60-40-18" and "graphite" in v["note"]
    assert grade.verdict(dict(Fe=69.5, C=2.8, Si=2, Mn=1, Ni=20, Cr=2.2, Cu=.2))["grades"][0][0].startswith("Ni-Resist")
    v = grade.verdict(dict(Fe=92, C=3.7, Si=2.3, Mn=.3, Cu=1.5, Sn=.3)); assert v["answer"] != "fits" and "graphite" in v["note"]
    assert not any(grade.table()[g]["family"].endswith(" iron") for g, _ in grade.verdict(dict(Fe=98.5, C=.4, Mn=.75, Si=.25))["grades"])
    assert "graphite" not in grade.verdict(dict(Fe=84.5, C=2.2, Cr=12, Si=.4, Mn=.4))["note"]          # tool steel D3


def test_grades():
    assert grade.grades(dict(Fe=68, Cr=17, Ni=12, Mo=2.5, Mn=1.2, Si=.5))[0] == ("316", 0.)
    assert grade.grades(dict(Cu=70, Zn=30))[0][0] == "C26000" and grade.grades(dict(Au=100)) == []


def test_xps_finds_the_anode():
    be = np.arange(0, 1100, 1.); y = np.full(len(be), 1000.)
    for e, h in [(368, 900), (374, 600), (573, 200), (604, 120), (1253.6 - 351, 300), (1253.6 - 357, 250)]:   # silver under magnesium radiation
        y += h * np.exp(-((be - e) / 1.2) ** 2)
    r = xps_elements.identify(be, y + np.random.default_rng(0).normal(0, 5, len(be)))
    assert r["elements"][0][0] == "Ag" and r["source"] == 1253.6


def test_bruker_text_file(tmp_path):
    from agents.metals import uxd
    p = tmp_path / "a.uxd"
    p.write_text("; made up\n_START=14.0\n_STEPSIZE=0.05\n_2THETACOUNTS\n   14.0000   120\n   14.0500   131\n", "cp1251")
    x, y = uxd(p)
    assert x.tolist() == [14.0, 14.05] and y.tolist() == [120.0, 131.0]


def test_russian_steel_names_reach_their_grade():
    from ident.grade import verdict
    v = verdict({"Fe": 84.6, "Cr": 13., "C": .2, "Mn": .6, "Si": .6, "Ni": .6, "P": .03, "S": .025})      # 20X13
    assert v["answer"] == "fits" and v["grades"][0][0] == "420"


def test_bruker_raw_version_4_and_decimal_commas(tmp_path):
    import struct
    from agents.metals import comma, raw4
    y = np.arange(200, dtype="<f4")
    p = tmp_path / "a.raw"; p.write_bytes(b"RAW4.00" + b"\0" * 90 + b"Locked Coupled".ljust(36, b"\0") + struct.pack("<ddI", 10., .02, 200) + b"\1" * 50 + y.tobytes())
    x, z = raw4(p)
    assert np.isclose(x[-1], 10 + .02 * 199) and (z == y).all()
    q = tmp_path / "b.txt"; q.write_text("2T\tI\n20,00\t1,5\n20,02\t2,5\n", "latin1")
    assert comma(q).tolist() == [[20.0, 20.02], [1.5, 2.5]]


def test_nickel_titanium_shape_memory_family():
    b2 = dict(structure="B2", a=3.012, c=None); name = "nickel-titanium shape-memory alloy"
    assert alloy.families(b2, elements=["Ni", "Ti"])[0] == name and alloy.families(b2, dict(Ni=55.8, Ti=44.2))[0] == name
    assert name in alloy.families(b2)                                                          # listed from the cell alone, beside the refractory metals
    for el in (["Ti", "V"], ["Ni", "Cr"], ["Al", "Co", "Cr", "Fe", "Ni"]):                     # both nickel and titanium have to be there
        assert name not in alloy.families(b2, elements=el)
    assert name not in alloy.families(b2, dict(Ti=90, Al=6, V=4)) and name not in alloy.families(dict(structure="B2", a=2.88, c=None), elements=["Ni", "Ti"])


def _simulated(lib, shares, seed=0):
    """SIMULATED pattern of library structures, {library_id: share}, with their cells stretched by 0.1 % and noise added."""
    x = np.arange(20, 100, .02); y = np.full(len(x), 100.); n = {q["library_id"]: j for j, q in enumerate(lib.info)}
    for k, s in shares.items():
        for t, i in zip(lib.t[n[k]], lib.i[n[k]]):
            p = 2 * np.degrees(np.arcsin(np.sin(np.radians(t / 2)) / 1.001)); y += 3000 * s * i * np.exp(-((x - p) / .12) ** 2)
    return x, np.random.default_rng(seed).poisson(y).astype(float)


def test_nickel_titanium_martensite_on_simulated_patterns():
    from ident import phase
    lib = phase.library()
    if lib is None:
        import pytest; pytest.skip("the corpus has not been built")
    m, r, b2 = "cod_snapshot:9015813", "cod_snapshot:9014315", "cod_snapshot:1100132"
    f = lambda q, el: [k for k, _ in alloy.identify(*_simulated(lib, q), elements=el, library=lib)["shape_memory"]]
    assert f({m: 1}, ["Ni", "Ti"]) == [alloy.MARTENSITE[11]]
    assert f({b2: 1}, ["Ni", "Ti"]) == ["austenite (cubic, B2)"]
    assert f({b2: 1, m: .5}, ["Ni", "Ti"])[0].startswith("austenite") and alloy.MARTENSITE[11] in f({b2: 1, m: .5}, ["Ni", "Ti"])
    assert f({m: 1}, ["Fe", "Cr"]) == [] and f({"cod_snapshot:2310267": 1}, ["Ni", "Ti"]) == []      # Ti2Ni isn't a shape-memory phase


def test_bcc_with_one_towering_line_is_not_called_hcp():
    """Grains lined up along 110, and a few weak lines of a compound that happen to fit an hcp cell of 2.76 A. The bcc answer used to drop out of the comparison unseen. SIMULATED."""
    P = dict(T=np.array([34.8, 37.5, 41.05, 43., 54.25, 67.85, 80.2, 117.3]), h=np.array([.06, 1, .14, .03, .09, .09, .04, .02]), w=np.full(8, .7), lo=20., hi=140., floor=.01)
    s = alloy.solve(P, 1.5418)
    assert "bcc" in [k for k, *_ in s[0][2]] and any({k for k, *_ in r[2]} == {"hcp"} for r in s[1:])      # both are weighed, and bcc wins


def test_xrf_amounts_come_back():
    """SIMULATED spectrum of a thick sample with known amounts: the fit and the amounts must return them."""
    pytest.importorskip("xraydb"); from agents import xrf_metals as X
    import xraydb
    at = {"Cr": 11, "Mn": 11, "Fe": 12, "Co": 10, "Ni": 55, "Cu": 1}; w = {e: v * xraydb.atomic_mass(e) for e, v in at.items()}; w = {e: v / sum(w.values()) for e, v in w.items()}
    s = X.sensitivity(w); a = np.array([w[e] * s[e] for e in X.EL]); x = np.arange(2048.)
    y = X.shapes(x, .0145, .04, .1, .03) @ np.r_[3000 * a / a.max(), 10, 0, 0]
    area, gain, _ = X.fit(x, np.random.default_rng(0).poisson(np.maximum(y, 0)).astype(float)); got = X.amounts(area)
    assert abs(gain - .0145) < 1e-4 and all(abs(got[e] - at[e]) < 1.5 for e in at)


def test_tin_and_solder():
    """SIMULATED tin, cold and near melting, alone and with the hcp-like Ag3Sn of solder. Tin used to be called hcp. Without tin among the elements it isn't an answer."""
    for a, c in ((5.832, 3.181), (5.856, 3.203)):
        r = alloy.identify(*pattern([("bct", a, c, 4000)])); f = r["phases"][0]
        assert r["answer"] == "bct" and abs(f["a"] / a - 1) < .002 and abs(f["c"] / c - 1) < .002 and f["families"] == ["tin or tin-based solder"]
    r = alloy.identify(*pattern([("bct", 5.832, 3.181, 4000), ("hcp", 2.985, 4.785, 1200)]), elements=["Sn", "Ag"])
    assert r["answer"] == "bct+hcp" and r["phases"][1]["families"] == ["silver-tin compound of solder (Ag3Sn)"]
    assert "bct" not in alloy.identify(*pattern([("bct", 5.832, 3.181, 4000)]), elements=["Fe", "Cr"])["answer"]


def test_reader_takes_handheld_tables_with_errors_and_lod(tmp_path):
    from ident import assay
    f = tmp_path / "a.csv"; f.write_text("File #,Field2,Alloy 1,Cr,Cr Err,Ni,Ni Err,Mo,Mo Err,Fe,Fe Err,C\n1,bar,304SS,18.2,.1,8.3,.1,< LOD,.02,71.9,.2,\n2,bar,304SS,18.4,.1,8.1,.1,0.02,.01,71.7,.2,\n")
    q, = assay.read(f)
    assert q["name"] == "bar" and q["readings"] == 2 and abs(q["composition"]["Cr"] - 18.3) < 1e-9 and abs(q["composition"]["Mo"] - .01) < 1e-9
    assert "C" not in q["measured"] and q["match"] == "304SS"


def test_reader_takes_ppm_decimal_commas_eds_tables_and_mean_lines(tmp_path):
    from ident import assay
    f = tmp_path / "b.csv"; f.write_text("Sample;Cr (ppm);Ni %;Fe %;Mn %\nx;2500;1,5;97;0,7\n"); assert abs(assay.read(f)[0]["composition"]["Cr"] - .25) < 1e-9 and assay.read(f)[0]["composition"]["Ni"] == 1.5
    f = tmp_path / "c.txt"; f.write_text("Element\tAt%\tWt%\tWt% Error\nAl K\t97\t95.1\t.3\nMg K\t2\t2.1\t.1\nCu K\t1\t2.8\t.2\n"); assert assay.read(f)[0]["composition"] == {"Al": 95.1, "Mg": 2.1, "Cu": 2.8}
    f = tmp_path / "d.txt"; f.write_text("Sample: plate\nRun Si Fe Cu Mn\n1 0.5 0.3 0.1 0.2\n2 0.7 0.3 0.1 0.2\nMW 0.6 0.3 0.1 0.2\nSA 0.1 0.0 0.0 0.0\n\nRun Mg Zn Ti Al\n1 1 0.1 0 97.7\nMW 1 0.1 0 97.7\n")
    q, = assay.read(f); assert q["name"] == "plate" and q["composition"]["Si"] == .6 and q["composition"]["Al"] == 97.7


def test_reader_refuses_what_is_not_a_composition(tmp_path):
    import pytest
    from ident import assay
    f = tmp_path / "x.csv"; f.write_text("a,b\n1,2\n")
    with pytest.raises(ValueError):
        assay.read(f)
    f.write_text("Sample,Cr,Ni,Fe\nx,1000,2000,3000\n")
    with pytest.raises(ValueError):
        assay.read(f)


def test_rank_suggests_carbon_for_4130_and_4140_and_names_what_is_out():
    c = dict(Fe=97.4, Cr=1., Mn=.72, Mo=.2, Si=.25); r = grade.rank(c, "laboratory XRF", set(c), more="public"); names = {n for g in r["grades"] for n in [g["name"], *g["also"]]}
    assert r["answer"] == "fits" and "4140" in names and r["next"]["element"] == "C"
    c = dict(Fe=97.4, Cr=1., Mn=.85, Mo=.2, Si=.25, C=.405); assert grade.rank(c, "spark emission", set(c), more="public")["grades"][0]["name"] == "4140"
    c = dict(Fe=67, Cr=17, Ni=11, Mo=2.2, Mn=1, Zn=1.5); r = grade.rank(c, "spark emission", set(c), more="public"); assert r["answer"] != "fits" and (not r["grades"] or "Zn" in r["grades"][0]["off"][0])


def test_phase_amounts_of_a_simulated_mixture():
    from ident import amounts
    x = np.arange(40, 100, .02); y = np.full(len(x), 20.); lam = 1.5418; at = {"Fe": 1.}
    for kind, a, share in (("bcc", 2.866, .7), ("fcc", 3.59, .3)):
        for t, r in amounts.strength(kind, a, None, lam, at):
            y += share * r * 40 / .3 * np.exp(-np.log(2) * ((x - t) / .15) ** 2)
    o = alloy.identify(x, y, lam, ["Fe"]); q = {p["structure"]: p for p in o["amounts"]}
    assert abs(q["fcc"]["percent"] - 30) <= 5 and q["fcc"]["low"] <= 30 <= q["fcc"]["high"]


def test_cell_gives_the_second_metal_only_where_alloys_were_measured():
    from ident import solute
    r = solute.estimate(3.6805, "fcc", "Cu", "Zn"); assert r["low"] <= 30 <= r["high"]
    assert solute.estimate(2.868, "bcc", "Fe", "Cr", ) is None or solute.curve("bcc", "Fe", "Cr")[3] > 0


def test_example_exports_name_their_steel():
    from ident import assay
    for name in ("304", "4140"):
        for r in assay.read(f"data/examples/handheld_xrf_{name}.csv"):
            g = grade.rank(r["composition"], "handheld XRF", r["measured"])["grades"][:3]
            assert any(name in [q["name"], *q.get("also", [])] for q in g), (name, r["name"], g)


def test_public_ranking_reads_only_the_public_table(monkeypatch):
    real = grade.table; monkeypatch.setattr(grade, "table", lambda more=False: real(more) if more == "public" else pytest.fail("read another table"))
    for c in (dict(Fe=97.4, Cr=1., Mn=.72, Mo=.2, Si=.25), dict(Fe=90., Cr=7., Ni=3.)):
        grade.rank(c, "handheld XRF", more="public")


def test_carbon_typed_beside_an_xrf_reading_counts_as_a_good_value():
    c = dict(Fe=97.4, Cr=1., Mn=.72, Mo=.2, Si=.25, C=.3); seen = set(c) - {"C"}
    typed = grade.rank(c, "handheld XRF", seen); own = grade.rank(c, "handheld XRF", set(c))
    assert typed["grades"][0]["name"] == "4130" and "4150" not in {g["name"] for g in typed["grades"]}
    assert (typed["next"] or {}).get("element") != "C" and typed["total"] < own["total"]


def test_typed_composition_is_read_or_refused_with_a_reason():
    from ident import assay
    for t in ("Fe=97.4 Cr=1", ["Fe=97.4,Cr=1"], "fe = 97,4, cr=1%", "Fe=97.4 Cr=10000ppm"):
        assert assay.typed(t) == {"Fe": 97.4, "Cr": 1}, t
    for t, why in (("Fe", "can't read"), ("Xx=5", "isn't an element"), ("Fe=-5", "can't read"), ("Fe=0", "no element"), ("Fe=300", "adds up"), ("Fe=1 Fe=2", "twice"), ("Fe=.71 Cr=.18 Ni=.11", "fractions")):
        with pytest.raises(ValueError, match=why):
            assay.typed(t)


def test_odd_instrument_files(tmp_path):
    from ident import assay
    f = tmp_path / "a.csv"; same = {"Fe": 71., "Cr": 18.2, "Ni": 8.3}
    for t in ("S,Fe,Cr,Ni\nx,71%,18.2%,8.3%\n", "S;Fe;Cr;Ni\nx;71,0±0,2;18,2±0,1;8,3\n", "Element  Weight %  Atomic %\nFe  71.0  70\nCr  18.2  19\nNi  8.3  8\nTotal  100  100\n", "Element,Wt%\niron,71\nchromium,18.2\nnickel,8.3\n"):
        f.write_text(t); assert assay.read(f)[0]["composition"] == same, t
    f.write_text("S,Fe,C\nx,99.5,.4\n"); assert assay.read(f)[0]["composition"] == {"Fe": 99.5, "C": .4}
    for t, why in (("S,Fe,Cr,Ni\nx,<LOD,0,0\n", "no element"), ("S,Fe,Cr,Ni\nx,.71,.18,.11\n", "fractions"), ("S,SiO2,Al2O3,MgO\nx,50,20,10\n", "oxides"), ("", "no table"), ("S,Fe,Cr,Ni\n", "no table")):
        f.write_text(t)
        with pytest.raises(ValueError, match=why):
            assay.read(f)


def test_empty_or_partial_reading_names_no_grade_without_saying_so():
    assert grade.rank({"Fe": 0., "Cr": 0.})["answer"] == "none" and "30 %" in grade.rank({"Fe": 70.})["note"]


def test_reversed_scan_reads_the_same_and_a_short_one_says_why():
    x = np.arange(30, 100, .02); y = 5 + sum(h * np.exp(-((x - t) / .1) ** 2) for t, h in ((43.3, 100), (50.43, 45), (74.13, 22), (89.93, 24)))
    a, b = alloy.identify(x, y), alloy.identify(x[::-1], y[::-1]); assert a["answer"] == b["answer"] == "fcc" and a["peaks"] == b["peaks"]
    for k in (slice(0, 100), slice(0, 0)):
        with pytest.raises(ValueError, match="cover at least"):
            alloy.identify(x[k], y[k])


def test_usual_notations_of_a_typed_composition():
    from ident import assay
    for t, c in {"Ti-6Al-4V": dict(Ti=90, Al=6, V=4), "18Cr 8Ni": dict(Cr=18, Ni=8), "70Fe-30Ni": dict(Fe=70, Ni=30), "Fe70Ni30": dict(Fe=70, Ni=30), "Cr 18, Ni 8, Fe bal": dict(Cr=18, Ni=8, Fe=74), "C 300 ppm, Fe 99": dict(C=.03, Fe=99), "Fe .5": dict(Fe=.5), "18 % Cr": dict(Cr=18)}.items():
        assert assay.typed(t) == pytest.approx(c), t
    for t in ("Fe 60-70", "Fe 70.5.2", "Fe2O3", "Fe 70 Fe 10"):
        with pytest.raises(ValueError):
            assay.typed(t)


def test_surface_dirt_in_an_eds_table_is_left_out():
    clean = dict(Fe=70.6, Cr=18.3, Ni=8.4, Mn=1.6, Si=.6); dirty = {e: v * .958 for e, v in clean.items()} | dict(C=3.1, O=1.1)
    r = grade.rank(dirty, "EDS", set(dirty)); q = grade.rank(clean, "EDS", set(clean))
    assert r["answer"] == "fits" and [g["name"] for g in r["grades"]] == [g["name"] for g in q["grades"]] and "304" in [g["name"] for g in r["grades"]] and "dirt" in r["note"]
    assert grade.rank(clean | dict(C=.9), "EDS", set(clean))["note"] == ""          # carbon from another test stays


def draw(lines, noise=8, seed=0):
    """SIMULATED copper-tube pattern from (angle, height up to 1)."""
    x = np.arange(20, 100, .02); y = 200 - x
    for t, i in lines:
        y = y + 3000 * i * np.exp(-((x - t) / .14) ** 2)
    return x, y + np.random.default_rng(seed).normal(0, noise, len(x))


def cell(kind, a, c, high=1.):
    return [(t, high * i) for t, i in zip(alloy.angle(alloy.spacing(kind, a, c), 1.5418, 0.), alloy.LINES[kind][1]) if np.isfinite(t)]


@pytest.mark.parametrize("ratio", [1.02, 1.045])
def test_simulated_hardened_steel_gives_its_carbon(ratio):
    r = alloy.identify(*draw(cell("tetra", 2.862, 2.862 * ratio)), 1.5418, ["Fe", "C"]); q = r["special"][0]
    assert r["answer"] == "ABSTAIN" and "martensite" in r["reason"] and q["kind"] == "martensite" and abs(q["carbon"] - (ratio - 1) / .045) < .1
    assert alloy.identify(*draw(cell("bcc", 2.866, np.nan)), 1.5418, ["Fe", "C"])["special"] == []


def test_simulated_orthorhombic_titanium_and_omega():
    r = alloy.identify(*draw(cell("orth", 3.10, 4.90)), 1.5418, ["Ti", "Nb"])
    assert r["special"][0]["kind"] == "martensite" and abs(r["special"][0]["a"] - 3.10) < .01 and abs(r["special"][0]["b"] - 4.90) < .02
    beta = cell("bcc", 3.285, np.nan)
    own = [(t, .06 * h) for d, h in special.OMEGA if np.isfinite(t := alloy.angle(np.array([d * 3.285]), 1.5418, 0.)[0]) and t > 20]
    r = alloy.identify(*draw(beta + own), 1.5418, ["Ti", "Nb"])
    assert r["answer"] == "bcc" and [q["kind"] for q in r["special"]] == ["omega"]
    assert alloy.identify(*draw(beta), 1.5418, ["Ti", "Nb"])["special"] == []
    assert alloy.identify(*draw(cell("hcp", 2.95, 4.685)), 1.5418, ["Ti", "Al"])["special"] == []


@pytest.fixture(scope="module")
def library():
    from ident import phase
    try:
        return phase.library()
    except FileNotFoundError:
        pytest.skip("the library of calculated patterns isn't built here")


@pytest.mark.parametrize("formula,group,elements", [("TiAl", 123, ["Ti", "Al", "Nb"]), ("Mg17Al12", 217, ["Mg", "Al", "Zn"]), ("Al2Cu", 140, ["Al", "Cu"]), ("CrFe", 136, ["Fe", "Cr"])])
def test_simulated_compounds_are_named(library, formula, group, elements):
    j = next(j for j, q in enumerate(library.info) if q["formula"] == formula and int(q["space_group"]) == group)
    r = alloy.identify(*draw([(t, i / library.i[j].max()) for t, i in zip(library.t[j], library.i[j]) if 20 < t < 100]), 1.5418, elements, library=library)
    assert r["answer"] == "ABSTAIN" and r["special"][0]["name"] == formula and "SIMULATED" in special.text(r["special"][0])


def test_ordered_cubic_alloys_do_not_stand_in_for_a_second_phase(library):
    r = alloy.identify(*pattern([("bcc", 2.873, np.nan, 4000), ("fcc", 3.595, np.nan, 1200)]), elements=["Fe", "Cr", "Ni"], library=library)
    assert r["answer"] == "bcc+fcc" and r["special"] == []                # iron-nickel (tetrataenite) has the lines of fcc


def test_simulated_cubic_metal_keeps_the_answer_beside_a_smaller_compound(library):
    j = next(j for j, q in enumerate(library.info) if q["formula"] == "Co3W" and int(q["space_group"]) == 194)
    lines = cell("fcc", 3.573, np.nan) + [(t, .5 * i / library.i[j].max()) for t, i in zip(library.t[j], library.i[j]) if 20 < t < 100]
    r = alloy.identify(*draw(lines), 1.5418, ["Co", "Ni", "W"], library=library)
    assert r["answer"] == "fcc" and [f["structure"] for f in r["phases"]] == ["fcc"] and r["special"][0]["name"] == "Co3W" and r["special"][0]["beside"] == ["fcc"]
