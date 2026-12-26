"""The structure check: reading peak lists, pairing signals, isomers, masses, and a few molecules with well-known spectra (typed from textbooks, none taken from the training tables)."""
import numpy as np, pytest

pytest.importorskip("rdkit")
from rdkit import Chem

from ident import structure as S

ESTER = "COC(=O)c1ccccc1"
C13 = "13C NMR (101 MHz, CDCl3) δ 167.1, 132.9, 130.2, 129.6, 128.4, 52.1"
H1 = "1H NMR (400 MHz, CDCl3) δ 8.04 (d, J = 7.8 Hz, 2H), 7.55 (t, J = 7.4 Hz, 1H), 7.43 (t, J = 7.6 Hz, 2H), 3.91 (s, 3H)"


@pytest.fixture(scope="module")
def checker():
    return S.Checker()


def test_reads_the_way_papers_write():
    assert [v[0] for v in S.signals(C13, "13C")] == [52.1, 128.4, 129.6, 130.2, 132.9, 167.1]
    assert S.signals(H1, "1H")[0] == (3.91, 3, "s") and S.signals(H1, "1H")[-1] == (8.04, 2, "d")
    assert S.signals("7.21–7.17 (m, 3H), 1.33 (9H, br s)", "1H") == [(1.33, 9, "s"), (pytest.approx(7.19), 3, "m")]
    assert S.signals("3.91 3 s\n7.43 2 t\n", "1H") == [(3.91, 3, "s"), (7.43, 2, "t")]
    assert S.signals("-0.02 (s, 9H)", "1H") == [(-.02, 9, "s")]
    for bad in ("missing_file.txt", "no numbers"):
        with pytest.raises(ValueError):
            S.signals(bad, "13C")


def test_pairing_leaves_out_what_does_not_belong():
    mu, s = np.array([20., 60., 130.]), np.ones(3)
    p = S.pair(mu, s, np.ones(3), np.zeros(3, bool), np.array([20.5, 90., 129.]), np.ones(3), 4., 5., 1.)
    assert list(p) == [0, -1, 2]


def test_isomers_keep_the_formula():
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    for smi in ("COC(=O)c1ccc(Cl)cc1", "CCOC(=O)/C=C/c1ccccc1", "CC(C)Cc1ccc(cc1)C(C)C(=O)O", "O=C(NCc1ccccc1)c1ccncc1"):
        m = Chem.MolFromSmiles(smi)
        other = S.alternatives(m)
        assert other and all(CalcMolFormula(Chem.MolFromSmiles(s)) == CalcMolFormula(m) for s in other)
        assert Chem.MolToSmiles(m) not in other
    assert S.alternatives(Chem.MolFromSmiles("CCOC(=O)/C=C/c1ccccc1"))["CCOC(=O)/C=C\\c1ccccc1"] == "the other double-bond isomer"
    assert set(S.alternatives(Chem.MolFromSmiles("COC(=O)c1ccc(Cl)cc1"))) == {"COC(=O)c1cccc(Cl)c1", "COC(=O)c1ccccc1Cl", "CC(=O)Oc1ccc(Cl)cc1"}


def test_double_bond_from_the_coupling(checker):
    c13 = "166.9, 144.5, 134.4, 130.2, 128.8, 128.0, 118.2, 60.5, 14.3"
    h1 = "7.68 (d, J = 16.0 Hz, 1H), 7.52 (m, 2H), 7.38 (m, 3H), 6.43 (d, J = 16.0 Hz, 1H), 4.26 (q, J = 7.1 Hz, 2H), 1.33 (t, J = 7.1 Hz, 3H)"
    assert S.couplings("1.29 (m, 15H), 6.43 (dd, J = 16.0, 7.1 Hz, 1H)") == [(1.29, []), (6.43, [16., 7.1])]
    e, z = (S.check(s, c13, h1, checker=checker) for s in ("CCOC(=O)/C=C/c1ccccc1", "CCOC(=O)/C=C\\c1ccccc1"))
    assert e["verdict"] == "CONSISTENT" and z["verdict"] == "ANOTHER FITS BETTER" and z["fit_better"][0]["structure"] == "CCOC(=O)/C=C/c1ccccc1"


def test_masses():
    m = Chem.MolFromSmiles(ESTER)
    assert S.adduct_mass(m, "[M+H]+") == pytest.approx(137.0597, abs=2e-4) and S.adduct_mass(m, "[M+Na]+") == pytest.approx(159.0417, abs=2e-4)
    assert S.adduct_mass(Chem.MolFromSmiles("OC(=O)c1ccccc1"), "[M-H]-") == pytest.approx(121.0295, abs=2e-4)
    assert S.adduct_mass(Chem.MolFromSmiles("C[N+](C)(C)Cc1ccccc1"), "[M+H]+") == pytest.approx(150.1277, abs=2e-4)     # already an ion
    r = S.mass_check(m, 159.0417, "[M+H]+")
    assert not r["ok"] and r["fits_as"] == ["[M+Na]+"]


def test_fragments_explain_a_benzoyl_ion():
    r = S.explain(Chem.MolFromSmiles(ESTER), np.array([105.0335, 77.0386]), np.array([.7, .3]))
    assert r["explained"] == pytest.approx(1.) and not r["left"]


def test_infrared_rules(tmp_path):
    r = S.infrared(Chem.MolFromSmiles("CCCCO"), S.read_ir("3330 (br), 2960 (w), 1720 (s)"))
    assert [(g["group"], g["seen"]) for g in r["groups"]] == [("O-H or N-H", True)] and [g["group"] for g in r["not_in_structure"]] == ["C=O"]
    coumarin = Chem.MolFromSmiles("O=c1ccc2ccccc2o1")          # a C=O inside an aromatic ring counts too
    assert not S.infrared(coumarin, S.read_ir("1709 (s), 1604 (w)"))["not_in_structure"]
    x = np.arange(4000, 399, -2.)
    T = 100 * 10 ** -(sum(h * np.exp(-((x - c) / 8) ** 2) for c, h in ((1715, .5), (1200, .4), (750, .3))) + .02)
    f = tmp_path / "a.txt"
    f.write_text("\n".join(f"{a} {b:.4f}" for a, b in zip(x, T)))
    j = tmp_path / "a.dx"
    j.write_text("##TITLE=a\n##YUNITS=TRANSMITTANCE\n##FIRSTX=4000\n##LASTX=400\n##YFACTOR=0.0001\n##XYDATA=(X++(Y..Y))\n" + "\n".join(f"{x[i]:.0f}" + "".join(f"+{v * 100:.0f}" for v in T[i:i + 6]) for i in range(0, len(x), 6)) + "\n##END=\n")
    for file in (f, j):
        ir = S.read_ir(str(file))
        assert all(g["seen"] for g in S.infrared(coumarin, ir)["groups"])
        r = S.infrared(Chem.MolFromSmiles("N#Cc1ccccc1"), ir)
        assert [g["seen"] for g in r["groups"]] == [False] and "C=O" in [g["group"] for g in r["not_in_structure"]]


def test_right_and_wrong_structures(checker):
    r = S.check(ESTER, C13, H1, 137.0597, checker=checker)
    assert r["verdict"].startswith("CONSISTENT") and r["mass"]["ok"]
    assert S.check("CC(=O)c1ccccc1O", C13, H1, checker=checker)["verdict"] == "DOESN'T FIT"                  # an isomer from another family
    assert S.check(ESTER, C13, H1, 151.07, checker=checker)["verdict"] == "DOESN'T FIT"                      # right spectra, wrong mass
    assert S.check("OC(=O)c1ccccc1", C13, H1, checker=checker)["verdict"] != "CONSISTENT"                    # the starting acid


def test_impurities_are_named_and_set_aside(checker):
    r = S.check(ESTER, C13 + ", 77.2, 53.5", H1 + ", 5.30 (s, 1H)", checker=checker)
    assert r["set_aside"]["13C"] == {"77.20": "CDCl3", "53.50": "dichloromethane"} and r["set_aside"]["1H"] == {"5.30": "dichloromethane"}


def test_says_when_there_is_nothing_to_go_on(checker):
    assert S.check(ESTER, mz=137.0597)["verdict"] == "CAN'T TELL"
    with pytest.raises(ValueError):
        S.check(ESTER, h1="8.04, 7.55", checker=checker)
    with pytest.raises(ValueError):
        S.check("not a structure", c13=C13, checker=checker)
