import pandas as pd

from agents.soft_materials import CLASSES, SOFT
from agents.soft_next import LAB, NEXT, OIL, PAPERS, SAME_LAB, binder, tables


def test_sources_are_described():
    assert set(LAB) == set(NEXT) and set(NEXT) <= set(SOFT)
    assert all(s in SOFT for g in SAME_LAB for s in g)
    assert not any(s.get("public_ok", True) for s in NEXT.values() if "ND" in s["licence_id"])


def test_mixtures_carry_no_class():
    for _, _, _, curves in PAPERS.values():
        for c in curves:
            assert (c[4] is None) == ("mix" in c[8]), c[5]


def test_bitumen_names():
    assert binder("Mineral_Filler_normalised_spectrum") is None
    assert binder("Bit_A_Unaged_1") == ("bitumen A, unaged", None)
    assert binder("Bit_A_3xPAV_1") == ("bitumen A, long-term aged (3 pressure-vessel cycles)", None)
    assert binder("Bit_F_SBS_Unaged_normalised_spectrum")[1] == "polymer_blend"
    assert binder("Bit_A_Unaged_20%Filler_normalised_spectrum") == ("bitumen A with 20 % mineral filler, unaged", "filled_polymer")
    assert {"bitumen", "butyl rubber"} <= set(CLASSES)


def test_only_oil_layers_of_the_door():
    import re
    assert re.match(OIL, "12_1_side1red_ATR") and not re.match(OIL, "12_1_side2brown_ATR") and not re.match(OIL, "fiber A or B 1")


def test_tables_reads_csv():
    (_, _, d), = tables("DATA_FTIR_BC-X.csv", b"Sample,BC\n599.7,90.1\n", "FTIR_BC-")
    assert isinstance(d, pd.DataFrame) and d.iloc[1, 1] == "90.1"


def test_only_tanned_hide_is_leather():
    import inspect
    import agents.soft_next as n
    assert "not tanned" in n.PICKLED and "pickled, then tanned" in n.TANNED
    code = inspect.getsource(n.hide_curves)
    assert all("None)" in ln.split("PICKLED")[1][:7] for ln in code.splitlines() if "PICKLED" in ln)


def test_exotherm_sign_with_and_without_plus():
    from pathlib import Path
    assert Path("agents/soft_materials.py").read_text().count('h.get("EXO", "").lstrip("+")') == 2
