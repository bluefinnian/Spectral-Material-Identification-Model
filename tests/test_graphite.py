import subprocess, sys

import numpy as np, pytest

from ident import grade, graphite, identify

IRON = dict(Fe=93.6, C=3.5, Si=2.5)


def drawing(kind, seed=0, n=70):
    """SIMULATED section: dark balls or thin dark flakes on a bright ground that is lit unevenly."""
    cv2 = pytest.importorskip("cv2"); rng = np.random.default_rng(seed)
    g = np.tile(np.linspace(200, 235, 900), (700, 1)).astype(np.uint8)
    for _ in range(n):
        x, y = int(rng.uniform(40, 860)), int(rng.uniform(40, 660))
        if kind == "balls":
            cv2.circle(g, (x, y), int(rng.uniform(9, 17)), 50, -1)
        else:
            t, l = rng.uniform(0, np.pi), rng.uniform(30, 60)
            cv2.line(g, (int(x - l * np.cos(t)), int(y - l * np.sin(t))), (int(x + l * np.cos(t)), int(y + l * np.sin(t))), 50, 5)
    return g


@pytest.fixture(autouse=True)
def _needs_skimage():
    pytest.importorskip("skimage")


@pytest.mark.parametrize("kind,answer", [("balls", "ductile"), ("flakes", "not ductile")])
def test_shape(kind, answer):
    r = graphite.identify(drawing(kind), IRON)
    assert r["answer"] == answer and r["reason"] == ""


def test_colour_and_grey_agree():
    g = drawing("balls")
    assert graphite.identify(np.dstack([g] * 3), IRON)["round_share"] == graphite.identify(g, IRON)["round_share"]


@pytest.mark.parametrize("comp,word", [(None, "composition"), (dict(Al=90, Si=10), "not that of a cast iron"), (dict(Fe=99, C=.4), "not that of a cast iron")])
def test_refuses_what_is_not_cast_iron(comp, word):
    r = graphite.identify(drawing("balls"), comp)
    assert r["answer"] == "cannot say" and word in r["reason"]


def test_says_when_carbon_is_missing():
    r = graphite.identify(drawing("balls"), dict(Fe=97, Si=2.5))
    assert r["answer"] == "ductile" and "carbon" in r["reason"]


def test_blank_and_nearly_empty_images():
    for g in (np.full((700, 900), 200, np.uint8), drawing("balls", n=4)):
        assert graphite.identify(g, IRON)["answer"] == "cannot say"


def test_command_line(tmp_path, capsys):
    from PIL import Image
    f = tmp_path / "section.png"; Image.fromarray(drawing("balls")).save(f)
    assert identify.main(["--graphite-image", str(f), "--composition", "Fe=93.6,C=3.5,Si=2.5"]) == 0
    assert "graphite shape: ductile iron" in capsys.readouterr().out


def test_tool_starts_without_scikit_image():
    subprocess.run([sys.executable, "-c", "import ident.graphite, ident.identify, sys; assert 'skimage' not in sys.modules"], check=True)


RESIST = dict(Fe=72, C=2.6, Si=2.2, Mn=1, Ni=20, Cr=2)          # fits a grey and a ductile Ni-Resist


@pytest.mark.parametrize("shape,left", [("cannot say", {"Ni-Resist 2", "Ni-Resist D-2"}), ("ductile", {"Ni-Resist D-2"}), ("not ductile", {"Ni-Resist 2"})])
def test_image_takes_grades_away(shape, left):
    r = grade.with_graphite(grade.verdict(RESIST), shape)
    assert r["answer"] == "fits" and {g for g, _ in r["grades"]} == left


def test_no_other_grade_is_named_instead():
    before = grade.verdict(IRON); r = grade.with_graphite(before, "not ductile")
    assert [g for g, _ in before["grades"]] == ["60-40-18"] == r["ruled_out"]
    assert r["answer"] == "none" and not r["grades"] and "60-40-18" in r["note"]


def test_steel_grades_are_left_alone():
    v = grade.verdict(dict(Fe=98, C=.4, Mn=.8))
    assert grade.with_graphite(v, "not ductile") == v


def test_command_line_drops_the_ductile_grade(tmp_path, capsys):
    from PIL import Image
    f = tmp_path / "section.png"; Image.fromarray(drawing("flakes")).save(f)
    assert identify.main(["--graphite-image", str(f), "--composition", "Fe=93.6,C=3.5,Si=2.5"]) == 0
    out = capsys.readouterr().out
    assert "not ductile" in out and "grade: no answer" in out and "rules out 60-40-18" in out
