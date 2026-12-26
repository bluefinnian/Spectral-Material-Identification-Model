import json

import numpy as np, pandas as pd, pytest

from ident import ebsd, identify, phase

CTF = """Channel Text File
Prj\ttest
XCells\t2
Euler angles refer to Sample Coordinate system (CS0)!\tMag\t1000
Phases\t3
4.913;4.913;5.504\t90;90;120\tQuartz\t7\t152\t\t\tSomeone
3.61;3.61;3.61\t90;90;90\tCopper\t11\t0\t\t\tSomeone
9.5;17.7;5.3\t90;104;90\tGlaucophane\t2\t12\t\t\tSomeone
Phase\tX\tY\tBands\tError
"""


def ctf(tmp_path, *counts):
    f = tmp_path / "map.ctf"; f.write_text(CTF + "".join(f"{p}\t0\t0\t8\t0\n" * n for p, n in enumerate(counts)), encoding="latin-1")
    return str(f)


def test_map(tmp_path):
    """Space group, or Laue class when the group is not given; a phase with a few stray points is left out."""
    r = ebsd.read(ctf(tmp_path, 50, 60, 38, 2))
    assert [(p["system"], p["share"]) for p in r["phases"]] == [("trigonal", .6), ("cubic", .38)] and r["indexed"] == .667
    assert "called Quartz by the operator" in ebsd.show(r)
    with pytest.raises(ValueError, match="no point"):
        ebsd.read(ctf(tmp_path, 5, 0, 0, 0))


def test_typed():
    assert [p["system"] for p in ebsd.read("225, 194, Trigonal")["phases"]] == ["cubic", "hexagonal", "trigonal"]
    assert [ebsd.system(g) for g in (1, 2, 3, 15, 16, 74, 75, 142, 143, 167, 168, 194, 195, 230)] == [s for s in ebsd.SYSTEMS for _ in "ab"]
    for bad in ("fcc", "231", "0"):
        with pytest.raises(ValueError):
            ebsd.read(bad)


def library():
    """Two structures with the same lines, as a compound and its slightly distorted form have, and one that has other lines."""
    t = np.array([20., 28.3, 34.9, 40.6, 45.7, 50.5, 59.2, 63.3]); i = np.array([50., 100, 80, 30, 60, 40, 30, 20])
    row = dict(source_id="x", structure_basis="measured", intensity=i, volume=100.)
    return phase.Library(pd.DataFrame([row | dict(library_id="a", phase="A", formula="FeO", elements="Fe O", space_group=225, crystal_system="cubic", two_theta=t),
                                       row | dict(library_id="b", phase="B", formula="FeO", elements="Fe O", space_group=139, crystal_system="tetragonal", two_theta=t),
                                       row | dict(library_id="c", phase="C", formula="Fe2O3", elements="Fe O", space_group=167, crystal_system="trigonal", two_theta=t * 1.13 + 1)])), t, i


def test_ebsd_chooses_but_never_overrules():
    lib, t, i = library(); x = np.arange(10, 80, .02); y = 5 + sum(h * np.exp(-.5 * ((x - c) / .06) ** 2) for c, h in zip(t, i))
    ask = lambda **k: phase.identify(x, y, lib, ["Fe", "O"], **k)
    assert ask()["answer"] == "ABSTAIN" and ask(systems={"cubic"})["answer"] == "A" and ask(systems={"tetragonal"})["answer"] == "B"
    r = ask(systems={"trigonal"})
    assert r["answer"] == "ABSTAIN" and r["ebsd"].startswith("disagrees") and [c["phase"] for c in r["candidates"]] == [c["phase"] for c in ask()["candidates"]]
    # oxygen that EDS cannot see: only iron oxides fit, so without the allowance there is nothing left
    assert phase.identify(x, y, lib, ["Fe"])["candidates"] == [] and phase.identify(x, y, lib, ["Fe"], maybe=("O",), systems={"cubic"})["answer"] == "A"


def test_shortlist():
    lib, *_ = library()
    r = ebsd.shortlist(ebsd.read("cubic"), ["Fe"], ("O",), lib)
    assert r["with_elements"] == 3 and r["phases"][0]["names"] == ["A (FeO)"]
    assert ebsd.shortlist(ebsd.read("hexagonal"), ["Fe", "O"], (), lib)["phases"][0]["fits"] == 0


def spectrum(tmp_path, elements, kind="XY", kv=20, unit="keV"):
    """SIMULATED: the finder's own line shapes with counting noise, in 20 eV channels that start below zero."""
    eds = pytest.importorskip("agents.eds", exc_type=ImportError)
    x = np.arange(-.2, 20, .02); f = np.arange(0, 20.2, .01)
    y = 40 * np.exp(-f / 4) + 1e5 * sum(w * v / v.sum() for e, w in elements.items() for v in [sum(eds._templates([e], elements, 20., np.maximum(f, .05)).values())])
    c = np.random.default_rng(0).poisson(2 * np.interp(x, f, y, left=0)); s = 1000 if unit == "eV" else 1
    head = f"#FORMAT      : EMSA/MAS Spectral Data File\n#NPOINTS     : {len(x)}.0\n#XUNITS      : {unit}\n#DATATYPE    : {kind}\n#XPERCHAN    : {.02 * s}\n#OFFSET      : {-.2 * s}\n" + (f"#BEAMKV      : {kv}\n" if kv else "") + "#SPECTRUM    : here\n"
    f = tmp_path / "spot.msa"; f.write_text(head + "\n".join(f"{a * s:.3f}, {b}" if kind == "XY" else f"{b}," for a, b in zip(x, c)) + "\n#ENDOFDATA   :\n")
    return str(f)


@pytest.mark.parametrize("kind,unit", [("XY", "keV"), ("Y", "keV"), ("XY", "eV")])
def test_eds_file(tmp_path, kind, unit):
    f = spectrum(tmp_path, dict(Ti=.6, Fe=.4), kind, unit=unit)
    from ident import eds_file
    y, kv = eds_file.read(f)
    assert kv == 20 and abs(int(np.argmax(y)) - 451) <= 2            # Ti K-alpha, 4.51 keV
    r = eds_file.identify(f)
    assert set(r["sure"]) == {"Ti", "Fe"} and not r["beam_assumed"]


def test_eds_overlaps_and_voltage(tmp_path):
    pytest.importorskip("agents.eds", exc_type=ImportError)
    from ident import eds_file
    y = np.full(2100, 1.)
    for e in "Al", "Br", "Ni", "Fe":
        y[int(round(100 * eds_file.main_line(e, 20.)))] += 1000
    assert eds_file.split(dict(Al=70., Br=20., Ni=8., Fe=2.), dict(Ta=3), 20., y) == (["Al", "Ni"], ["Br", "Fe", "Ta"])        # Br L lies on Al K
    assert eds_file.identify(spectrum(tmp_path, dict(Ti=1.), kv=None))["beam_assumed"]
    (tmp_path / "short.txt").write_text("1 2\n3 4\n")
    with pytest.raises(ValueError, match="channels"):
        eds_file.read(tmp_path / "short.txt")


def test_zinc_or_sodium_at_low_voltage():
    pytest.importorskip("agents.eds", exc_type=ImportError)
    from ident import eds_file
    y = np.full(2100, 1.); y[int(round(100 * eds_file.main_line("Zn", 5.)))] += 100000
    assert eds_file.split(dict(Zn=100.), dict(Na=700), 5., y) == ([], ["Zn", "Na"])
    assert eds_file.split(dict(Zn=100.), dict(Na=100), 5., y) == (["Zn"], ["Na"])


def test_low_voltage_leaves_the_metals_it_cannot_see_open(tmp_path):
    pytest.importorskip("agents.eds", exc_type=ImportError)
    from types import SimpleNamespace
    from ident import eds_file
    assert {"Ti", "Cr", "Fe", "Ni", "Cu", "Ba"} <= set(eds_file.unseen(5.)) and "Si" not in eds_file.unseen(5.) and not eds_file.unseen(20.)
    f = spectrum(tmp_path, dict(Si=1.), kv=5.); r = eds_file.identify(f)
    assert "Fe" in r["unseen"] and "Not judged at 5 kV" in eds_file.show(r)
    _, need, maybe = identify.microscope(SimpleNamespace(eds=f, eds_kv=None, ebsd=None, xrd=None), None)
    assert need == ["Si"] and "Fe" in maybe


def test_a_heavy_weight_on_a_tiny_peak_is_not_sure():
    pytest.importorskip("agents.eds", exc_type=ImportError)
    from ident import eds_file
    y = np.full(2100, 1.); y[int(round(100 * eds_file.main_line("Al", 20.)))] += 100000; y[int(round(100 * eds_file.main_line("Ni", 20.)))] += 100
    assert eds_file.split(dict(Al=80., Ni=20.), {}, 20., y) == (["Al"], ["Ni"])


def test_command_line(tmp_path, capsys):
    f = spectrum(tmp_path, dict(Ti=1.))
    assert identify.main(["--eds", f, "--ebsd", "tetragonal", "--json"]) == 0
    r = json.loads(capsys.readouterr().out)
    assert r["microscope"]["eds"]["sure"] == ["Ti"] and r["microscope"]["ebsd"]["phases"][0]["system"] == "tetragonal" and not r["metals"]
    assert identify.main(["--eds", f, "--elements", "Fe,O"]) == 0
    assert "you typed" in capsys.readouterr().out


def test_elements_eds_leaves_open_neither_back_nor_contradict():
    from ident.together import by_elements
    assert by_elements(["Ti"], "PTFE", ("F",))[0] == "cannot tell" and by_elements(["Ti"], "PVC", ("F",))[0].startswith("contradicts")
    assert by_elements(["Cl"], "PVC", ("F",))[0] == "supports" and by_elements(["Ti"], "PVC", ("Cl",))[0] == "cannot tell"
