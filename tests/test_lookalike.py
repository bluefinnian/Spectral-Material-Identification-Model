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
    assert lookalike.question(CELLULOSE)[0] == "fibre"
    assert lookalike.question(None, CLAY)[0] == "clay"
    assert lookalike.question(dict(status="ANSWER", answer="Kaolinite", per_channel=dict(xrd=dict(answer="Kaolinite"))))[0] == "clay"
    for r, c in ((None, None), (CELLULOSE | dict(status="ABSTAIN"), None), (CELLULOSE | dict(answer="PET"), None), (CELLULOSE, CLAY)):
        assert lookalike.question(r, c)[0] is None


def test_image_is_not_opened_without_a_pair():
    r = lookalike.identify("no_such_file.png")
    assert r["answer"] == "cannot say" and "not used" in lookalike.show(r)


def test_answers(monkeypatch):
    g = np.zeros((300, 400), np.uint8)
    monkeypatch.setattr(lookalike, "features", lambda g: None)
    for said, answer in ((("cotton", .9), "cotton"), (("cotton", .69), "cannot say"), (("neither", .95), "cannot say")):
        monkeypatch.setattr(lookalike, "decide", lambda pair, x: said)
        r = lookalike.identify(g, CELLULOSE)
        assert r["answer"] == answer and bool(r["reason"]) == (answer == "cannot say") and "viscose" in lookalike.show(r)
    assert "pixels" in lookalike.identify(g[:90], CELLULOSE)["reason"]


def test_weights():
    for pair, names in (("clay", {"halloysite", "kaolinite", "neither"}), ("fibre", {"cotton", "bast", "neither"})):
        assert set(lookalike.weights()[pair + "_classes"]) == names
        a, p = lookalike.decide(pair, lookalike.weights()["mean"])
        assert a in names and 1 / 3 <= p <= 1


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
