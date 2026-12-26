import re

import numpy as np

from agents.soft_handover import LAB, SAME_LAB
from agents.soft_materials import CLASSES, SOFT, nbr_name, netzsch, percent


def named(raw):
    return next((c for c, (_, pat) in CLASSES.items() if re.search(pat, raw, re.I)), None)


def test_class_words():
    assert named("Scots pine wood") == "wood"
    assert named("organosolv lignin, hardwood") == "lignin"
    assert named("merino wool yarn") == "keratin (wool, hair, feather)"
    assert named("wind turbine blade, glass fibre composite") == "glass fibre composite"
    assert named("Yellow Wood") is None  # a pigment


def test_netzsch_separators():
    for sep in ";\t,":
        text = f"#EXO:{sep}-1\n#RANGE:{sep}30/10.0(K/min)/600\n\n##Temp./C{sep}Time/min{sep}Mass/%\n30.0{sep}0{sep}100\n31.0{sep}0.1{sep}99.5\n"
        head, names, a = netzsch(text.encode())
        assert head["EXO"] == "-1" and names[2] == "Mass/%"
        assert np.allclose(a[1], [31, .1, 99.5])


def test_percent():
    assert np.allclose(percent([100, 10]), [0, 1]) and np.isnan(percent([0])[0])


def test_laboratories():
    assert set(LAB) <= set(SOFT)
    assert all(s in SOFT for g in SAME_LAB for s in g)
    assert not any(s.get("public_ok", True) for s in SOFT.values() if "ND" in s["licence_id"] or s["licence_id"] == "no licence stated")


def test_rubber_deposit_names():
    assert nbr_name("NBR")[0] == nbr_name("Devulcanized blue glove")[0] == "NBR"
    assert nbr_name("ORING")[0] is None and "fluorinated" in nbr_name("ORING")[1]
    cls, raw, *_ = nbr_name("Polyamine from Gray glove")
    assert cls == "other polymer" and named(raw) is None  # a product of the rubber must not be filed as the rubber
