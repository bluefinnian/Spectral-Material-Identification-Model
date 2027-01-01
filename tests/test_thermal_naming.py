"""TGA may name cement and nothing else, and never from a flat curve."""
import types

import numpy as np, pandas as pd

from ident import channels, thermal
from ident.channels import Calibration, Fitted, sure, unlike
from ident.data import CEMENT


def _curve(*steps):
    """Mass left after losses of (share, centre, width)."""
    x = np.arange(30., 801.)
    return x, 100 * (1 - sum(s / (1 + np.exp(-(x - c) / w)) for s, c, w in steps))


def _channel(kinds, n=6):
    rows, R, rng = [], [], np.random.default_rng(0)
    for y, material, steps in kinds:
        for i in range(n):
            R.append(thermal.process_tga(*_curve(*[(s * rng.uniform(.9, 1.1), c + rng.normal(0, 5), w) for s, c, w in steps])))
            rows.append(dict(record_id=f"{material}{i}", y=y, material_label=material, source=f"s{i % 3}", specimen=f"{material}{i}"))
    X, S = np.stack([r["X"] for r in R]), pd.DataFrame([r["scalars"] for r in R])
    return types.SimpleNamespace(name="tga", d=pd.DataFrame(rows), X=X, M=np.ones(X.shape, bool), Z=thermal.tga_inputs(X, S), axis=thermal.TG_AXIS)


PASTE, PLASTIC, CARBON = [(.08, 130, 20), (.05, 430, 12)], [(.98, 430, 12)], [(.05, 90, 8), (.3, 650, 60)]
CH = _channel([(CEMENT, CEMENT, PASTE), ("PE", "PE", PLASTIC), ("other crystalline", "biochar", CARBON)])
F = Fitted(CH, np.arange(len(CH.d)))


def _ask(*steps):
    r = thermal.process_tga(*_curve(*steps))
    X = r["X"][None]
    return F.raw(X, np.ones(X.shape, bool), thermal.tga_inputs(X, pd.DataFrame([r["scalars"]])))


def test_the_mass_left_is_recovered_from_the_processed_curve():
    r = thermal.process_tga(*_curve(*PLASTIC))
    W, R = thermal.mass_rate(r["X"][None])
    assert abs(W[0, 0] - 1) < 1e-5 and W[0, -1] < .05 and abs(thermal.TG[R[0].argmax()] - 430) <= 8


def test_cement_is_named_and_a_plastic_is_not():
    cal = Calibration(F.classes, q=dict(model=.5))
    for steps, best, named in ((PASTE, CEMENT, True), (PLASTIC, "PE", False)):
        r = _ask(*steps)
        P = cal.proba(r)
        assert F.classes[P.argmax()] == best and bool(sure("tga", r, F.classes, P)[0]) is named


def test_a_flat_curve_and_an_untaught_material_get_no_name():
    cal = Calibration(F.classes, q=dict(model=.5))
    flat, carbon = _ask((.005, 120, 20)), _ask(*CARBON)
    assert unlike(flat)[0] and unlike(carbon)[0] and carbon["other"][0] > .5
    for r in (flat, carbon):
        assert not cal.decide(r, classes=F.classes)[2][0] and not sure("tga", r, F.classes, cal.proba(r))[0]


def test_cement_needs_its_calcium_hydroxide_step():
    """Treated clay and activated carbon keep as much mass as a paste and lose it slowly."""
    cal = Calibration(F.classes, q=dict(model=.5))
    slow = _ask((.08, 130, 20), (.05, 430, 120))
    assert slow["lime"][0] < channels.LIME < _ask(*PASTE)["lime"][0]
    assert not sure("tga", slow, F.classes, cal.proba(slow))[0]


def test_the_untaught_class_never_shows_up_as_an_answer():
    assert channels.OTHER not in F.classes and F.raw(CH.X, CH.M, CH.Z)["model"].shape[1] == len(F.classes)
    assert set(F.untaught.y) == {"biochar"}


def test_the_tool_reads_a_curve_with_the_same_features_as_the_training():
    from ident.identify import Identifier, show
    I = Identifier.__new__(Identifier)
    I.b, I.listed = dict(corpus={}, channels=dict(tga=dict(fitted=F, cal=Calibration(F.classes, q=dict(model=.5)), conflict_q=.9))), {}
    for steps, answer in ((PASTE, CEMENT), (PLASTIC, "ABSTAIN"), (((.005, 120, 20),), "ABSTAIN")):
        a, _ = I.tga(*_curve(*steps))
        assert a["answer"] == answer and a["nearest_difference_percent"] >= 0
        assert a["flat"] is (steps[0][0] == .005)


def test_typing_errors_and_missing_files_end_in_one_line(tmp_path, capsys):
    import pytest
    from ident.identify import main, read_composition, symbols
    assert symbols(["cu", " ZN"]) == ["Cu", "Zn"] and read_composition("fe=97, cr=1") == {"Fe": 97., "Cr": 1.}
    for bad in ("Fe", "Fe=abc", "Fe=300", "Fe=-5", "Xx=5,Fe=95", "Fe=0"):
        with pytest.raises(ValueError):
            read_composition(bad)
    short = tmp_path / "short.txt"
    short.write_text("20 1\n21 2\n")
    for args, says in ((["--ir", str(tmp_path / "none.csv")], "No such file"), (["--powder", str(short)], "at least 25"), (["--composition", "Fe=abc"], "weight per cent")):
        assert main(args) == 2 and says in capsys.readouterr().err


def test_grades_are_ranked_and_cast_irons_get_no_shares(capsys):
    from ident.identify import main
    main(["--composition", "18Cr 8Ni, Fe bal"]); out = capsys.readouterr().out
    assert "304" in out and "%" in out and "to narrow it down" in out
    main(["--composition", "Fe=92,C=3.6,Si=2.5"]); out = capsys.readouterr().out
    assert "shape of the graphite" in out and "100%" not in out


def test_every_laboratory_is_held_out_once_per_repeat():
    from agents.splits import NOT_A_TEST
    from ident import data
    if not (data.ROOT / "splits/grouped_infrared.csv").exists():
        import pytest
        pytest.skip("needs the split files")
    try:
        lab = data.laboratories(); held = {}
        for data.DRAW in range(5):
            for c in data.DRAWN:
                for s in set(data.split(c).query("part == 'test'").source_id):
                    held.setdefault(lab[s], set()).add(data.DRAW)
        assert all(len(v) == 1 for v in held.values()) and set(held) >= set(lab[s] for c in data.DRAWN for s in data.split(c).source_id if s not in NOT_A_TEST)
    finally:
        data.DRAW = None
