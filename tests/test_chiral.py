"""Telling mirror-image forms apart: ident/chiral.py and data/chirality/."""
import csv
import json

import numpy as np
import pytest

from ident import chiral as C, chiral_test as T, identify


def test_every_reference_names_its_source_and_is_measured():
    for r in C.table():
        assert r["measured"] == "True" and r["source"] and r["url"].startswith("https://") and r["inchikey"] != r["mirror_inchikey"] and r["inchikey"][:14] == r["mirror_inchikey"][:14]
    M, Y = C.library()
    assert len(M) == len(Y) and all(m["measured"] and m["licence"] == "CC BY 4.0" and m["authors"] for m in M)
    assert np.allclose(np.nansum(Y ** 2, axis=1), 1, atol=1e-4)


def test_hand_written_structures():
    Chem = pytest.importorskip("rdkit.Chem"); known = dict(L_alanine="QNAYBMKLOCPYGJ-REOHCLBHSA-N", D_glucose="WQZGKKKJIJFFOK-GASJEMHNSA-N")
    keys = {r["name"].replace("-", "_"): r for r in C.table()}
    for n, k in known.items():
        assert keys[n]["inchikey"] == k
    for r in C.table():
        assert Chem.MolToInchiKey(Chem.MolFromSmiles(r["smiles"])) == r["inchikey"]


@pytest.mark.parametrize("name,value,solvent,form", [("alanine", 13.9, "1 M HCl", "L-alanine"), ("D-leucine", -14.5, "6N HCl", "D-leucine"), ("leu", -11, "water", "L-leucine"), ("glucose", 52.5, "H2O", "D-glucose"), ("glucose", -52.5, "water", "L-glucose"),
                                                     ("fructose", -91, "water", "D-fructose"), ("borneol", -37, "ethanol", "(-)-borneol")])
def test_rotation_gives_the_form(name, value, solvent, form):
    r = C.rotation(name, value, at=dict(solvent=solvent))
    assert r["answer"] == r["form"] == form and r["share_range"][1] == 100


def test_rotation_abstains():
    no = lambda *a, **k: C.rotation(*a, **k)["reason"] if C.rotation(*a, **k)["answer"] == "ABSTAIN" else None
    assert "give the solvent" in no("alanine", 13)
    assert "too little" in no("alanine", 2.5, at="water") and "acid" in no("alanine", 2.5, at="water")
    assert "racemate" in no("proline", 1, at="water")
    assert "more than pure" in no("proline", -130, at="water")
    assert "not for chloroform" in no("alanine", 13, at="CHCl3")
    assert "sodium line" in no("alanine", 13, at="solvent=water,nm=546")
    assert "no stereo centre" in no("glycine", 3, at="water")
    assert "no published rotation" in no("ibuprofen", 50, at="ethanol")
    assert C.rotation("ibuprofen", -50, at="ethanol", reference=54.5, reference_form="S")["form"] == "mirror image of S"


def test_sugars_with_the_same_bonds_are_not_taken_for_each_other():
    r = C.rotation("WQZGKKKJIJFFOK", 80, at="water")        # glucose, galactose or mannose
    assert r["answer"] == "ABSTAIN" and "D-galactose" in r["reason"]
    assert C.rotation("glucose", 80, at="water")["same_formula"] == ["D-galactose"]


def test_angle_needs_concentration_and_path():
    assert C.rotation("glucose", angle=2.11, at="solvent=water,path=1,c=4")["value"] == 52.75
    with pytest.raises(ValueError):
        C.rotation("glucose", angle=2.11, at="water")
    with pytest.raises(ValueError):
        C.settings("solvnet=water")


def test_solvents_and_names():
    assert [C.solvent(t) for t in ("CHCl3", "6N HCl", "0.5 M NaOH", "MeOH", "glacial acetic acid", "D2O")] == ["chloroform", "acid", "base", "methanol", "acetic acid", "water"]
    assert [C.bare(t) for t in ("L-(+)-Alanine", "(1R,2S,5R)-(-)-Menthol", "D-Glc", "DL-alanine", "(R)-carvone", "lactose", "serine")] == ["alanine", "menthol", "glucose", "alanine", "carvone", "lactose", "serine"]


def test_no_wrong_form_on_the_measured_sets():
    for rows, i, least in ((T.rotations(), 3, 86), (T.samples(), 3, 23), (T.mixtures(), 3, 24), (T.mixtures(), 4, 24), (T.unnamed(), 1, 34), (T.opposites(), 1, 3)):
        seen = [r[i] for r in rows]
        assert "wrong" not in seen and seen.count("right") >= least
    assert max(abs(r[5] - r[2]) for r in T.mixtures()) <= 3
    assert T.impostors()[0] == 0


def test_curves_that_say_nothing():
    x = np.arange(190, 261.); M, Y = C.library(); noise = np.random.default_rng(0).normal(size=len(x))
    assert C.curve("cd", x, noise, "leucine")["answer"] == C.curve("cd", x, noise)["answer"] == "ABSTAIN"
    assert "cover at least" in C.curve("cd", np.arange(240, 300.), np.sin(np.arange(60)), "leucine")["reason"]
    g = C.AXIS["vcd"]
    assert "ordinary spectrum" in C.curve("vcd", g, np.exp(-((g - 1400) / 30) ** 2), "menthol")["reason"]
    assert "none is held" in C.curve("roa", g, np.sin(g), "menthol")["reason"]


def test_chiral_column():
    r = C.chiral_hplc("10.2=95.1,12.4=4.9", "L=10.2,D=12.5")
    assert r["answer"] == "more L than D" and r["share"] == 95.1
    assert C.chiral_hplc("10.2=99.8,12.4=.2", "L=10.2,D=12.5")["answer"] == "L" and C.chiral_hplc("10.2=50,12.4=50", "L=10.2,D=12.5")["racemate"]
    assert "pure standard" in C.chiral_hplc("10.2=95.1,12.4=4.9")["reason"] and C.chiral_hplc("3=100", "L=10.2,D=12.5")["answer"] == "ABSTAIN"
    with pytest.raises(ValueError):
        C.chiral_hplc("10.2")


def test_command_line(capsys, tmp_path):
    M, Y = C.library(); i = next(i for i, m in enumerate(M) if m["name"] == "D-leucine"); f = tmp_path / "cd.csv"
    f.write_text("nm,mdeg\n" + "\n".join(f"{x},{-v}" for x, v in zip(C.AXIS["cd"][:71], Y[i][:71] * 30)))
    assert identify.main(["--molecule", "leucine", "--cd", str(f), "--rotation", "15", "--at", "HCl", "--json"]) == 0
    r = json.loads(capsys.readouterr().out)["mirror_forms"]
    assert r["agreement"].endswith("L") and {v["form"] for v in r["measurements"].values()} == {"L-leucine"}
    assert identify.main(["--molecule", "leucine", "--cd", str(f), "--rotation", "-15", "--at", "HCl"]) == 0 and "disagree" in capsys.readouterr().out
    assert identify.main(["--rotation", "15", "--at", "HCl"]) == 2 and "--molecule" in capsys.readouterr().err


def test_spectra_alone_do_not_give_a_form():
    top = dict(name="L-Menthol", inchikey14="NOOLISFMXDJSKH"); r = {"c13": dict(answer="L-Menthol", ranked=[top])}
    assert C.from_spectra(r) == ("L-Menthol", "NOOLISFMXDJSKH", True) and C.from_spectra({"c13": dict(answer="ABSTAIN", ranked=[dict(top, inchikey14="X")])}) is None
