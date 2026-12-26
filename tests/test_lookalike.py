import subprocess, sys

import numpy as np, pytest

from ident import identify, lookalike

CLAY = dict(Al=20.9, Si=21.8, O=55.8)
CELLULOSE = dict(status="ANSWER", answer="cellulose", per_channel={})


@pytest.mark.parametrize("composition,yes", [(CLAY, True), (dict(Al=49, Si=51), True), (dict(Al=72, Si=28), False), (dict(Al=20, Si=21, K=10, O=48), False), (dict(Al=19, Si=20, Ca=14, O=46), False), (dict(Si=47, O=53), False)])
def test_clay_composition(composition, yes):
    """Kaolin with and without oxygen; mullite, muscovite, anorthite and silica are not it."""
    assert lookalike.clay_composition(composition) is yes


def test_question():
    assert lookalike.question(CELLULOSE, natural=True)[0] == "fibre"
    assert lookalike.question(CELLULOSE)[0] is None and "viscose" in lookalike.question(CELLULOSE)[1]
    assert lookalike.question(None, CLAY)[0] == "clay"
    assert lookalike.question(dict(status="ANSWER", answer="Kaolinite", per_channel=dict(xrd=dict(answer="Kaolinite"))))[0] == "clay"
    for r, c in ((None, None), (CELLULOSE | dict(status="ABSTAIN"), None), (CELLULOSE | dict(answer="PET"), None), (CELLULOSE, CLAY)):
        assert lookalike.question(r, c, natural=True)[0] is None


def raman(*bands, lo=200, hi=3200, noise=.01):
    """Synthetic: (centre, full width at half height, height)."""
    x = np.arange(lo, hi, 2.); y = 1 + noise * np.random.default_rng(0).normal(size=len(x))
    return x, y + sum(h / (1 + (2 * (x - c) / w) ** 2) for c, w, h in bands)


CARBON = raman((1345, 120, 1), (1590, 70, .9))
ABSTAIN = dict(status="ABSTAIN", answer="ABSTAIN", per_channel={})


@pytest.mark.parametrize("spectrum,yes", [(CARBON, True), (raman((1580, 18, 1), (2700, 50, .5)), True), (raman((1580, 18, 1)), False), (raman((1345, 12, 1), (1590, 12, .9)), False),
                                          (raman((1001, 8, 1), (1602, 10, .5)), False), (raman((1345, 120, 1), (1590, 70, .9), (1730, 15, .8)), False), (raman(), False), (raman((1345, 120, 1), (1590, 70, .9), lo=1200), False)])
def test_elemental_carbon(spectrum, yes):
    """Carbon black, graphite; then one lone band, narrow bands, polystyrene, a carbonyl band beside carbon, noise, and too short a spectrum."""
    assert lookalike.elemental_carbon(*spectrum) is yes


def test_carbon_question():
    assert lookalike.question(ABSTAIN, raman=CARBON)[0] == "carbon"
    assert lookalike.question(ABSTAIN, dict(C=97, O=3), raman=CARBON)[0] == "carbon"
    assert lookalike.question(ABSTAIN, dict(C=60, Si=40), raman=CARBON)[0] is None          # a filled plastic, say
    assert lookalike.question(ABSTAIN, elements=["Zn"], raman=CARBON)[0] is None
    assert lookalike.question(dict(status="ANSWER", answer="PE", per_channel={}), raman=CARBON)[0] is None


def test_image_is_not_opened_without_a_pair():
    r = lookalike.identify("no_such_file.png")
    assert r["answer"] == "cannot say" and "not used" in lookalike.show(r)


def test_answers(monkeypatch):
    g = np.zeros((300, 400), np.uint8)
    monkeypatch.setattr(lookalike, "features", lambda g: None)
    for said, answer in ((("cotton", .9), "cotton"), (("cotton", .69), "cannot say"), (("neither", .95), "cannot say")):
        monkeypatch.setattr(lookalike, "decide", lambda pair, x: said)
        r = lookalike.identify(g, CELLULOSE, natural=True)
        assert r["answer"] == answer and bool(r["reason"]) == (answer == "cannot say") and "viscose" in lookalike.show(r)
    assert "pixels" in lookalike.identify(g[:90], CELLULOSE, natural=True)["reason"]


def test_weights():
    for pair, names in (("clay", {"halloysite", "kaolinite", "neither"}), ("fibre", {"cotton", "bast", "neither"}), ("carbon", {"cnt", "graphite", "carbon_black", "neither"})):
        assert set(lookalike.weights()[pair + "_classes"]) == names
        a, p = lookalike.decide(pair, lookalike.weights()["mean"])
        assert a in names and 1 / len(names) <= p <= 1


def test_tiles():
    pytest.importorskip("cv2")
    t = lookalike.tiles(np.random.default_rng(0).integers(0, 255, (300, 500)).astype(np.uint8))
    assert t.shape == (5, 224, 224) and abs(t.mean()) < .05 and np.abs(t).max() <= 3


def test_command_line(capsys):
    assert identify.main(["--sem", "no_such_file.png"]) == 0
    assert "not used" in capsys.readouterr().out


def test_nothing_heavy_is_loaded():
    code = "import sys; from ident import identify, lookalike; assert 'torchvision' not in sys.modules and 'cv2' not in sys.modules"
    subprocess.run([sys.executable, "-c", code], check=True)
