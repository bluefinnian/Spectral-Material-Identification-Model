"""The readers and the class list of agents/biology.py, on small made-up files."""
import re, struct

import numpy as np
import pandas as pd
import pytest

from agents import biology as b


def group(name):
    return next((c for c, (_, p) in b.NEW.items() if re.search(p, name, re.I)), None)


@pytest.mark.parametrize("name, cls", [
    ("chitin from crustacean shells", b.CHITIN), ("Bone-Archaeological-CAR", b.BONE), ("dentin", b.BONE), ("Starch corn Argo GDS549", b.STARCH), ("sodium alginate", b.GUM), ("Gum arabic", b.GUM), ("D-Glucose", b.SUGAR), ("lactose", b.SUGAR),
    ("L-Tyrosine NF", b.AMINO), ("Adenine SA-A8626", b.NUCLEIC), ("casein", b.PROTEIN), ("egg white", b.PROTEIN), ("linseed oil, liquid", b.LIPID), ("stearic acid", b.LIPID), ("Quercetin SA-Q4951", b.OTHER), ("algae fucus serratus", b.ALGAE),
    ("Bone black 47100 532", None), ("Bone-Burnt-900C-60min", None), ("Bone Mineral - Calcite 0,5", None), ("bone glue", None), ("red ochre in linseed oil paint", None), ("linseed oil, after 66.0 h at 70 C", None), ("polylactic acid", None),
    ("poly(ethylene terephthalate)", None), ("PA6", None), ("calcite", None), ("calcium stearate", None)])
def test_names(name, cls):
    assert group(name) == cls


def test_relabel_moves_only_pools():
    d = pd.DataFrame([dict(record_id=i, source_id="s", material_raw=r, material_label=l, material_family="", measurement_type=t) for i, (r, l, t) in enumerate([
        ("algae_fucus", "unmapped", "infrared"), ("casein", "unmapped", "xrf"), ("BHVO-2F+4%_glycine", "unmapped", "reflectance"), ("starch", "mixture", "infrared"), ("fur_cow", "unmapped", "infrared"), ("starch [CN3]", "other polymer", "infrared")])])
    got = b.relabel(d)
    assert dict(zip(got.material_raw, got.proposed_label)) == {"algae_fucus": b.ALGAE, "fur_cow": b.KERATIN}


def test_two_drops_omnic_start():
    x, y = b.two("3.99e+002,0.0e+000\n4.00e+002,2.0e-001\nname,x\n4.01e+002,1.0e-001\n")
    assert list(x) == [400, 401] and list(y) == [.2, .1]


def test_spa():
    y = np.linspace(0, 1, 50, dtype="<f4")
    f = bytearray(700 + 200)
    struct.pack_into("<H", f, 294, 2)
    struct.pack_into("<HII", f, 304, 2, 400, 152)
    struct.pack_into("<HII", f, 320, 3, 600, 200)
    struct.pack_into("<I", f, 404, 50)
    f[412] = 17
    struct.pack_into("<ff", f, 416, 4000, 600)
    f[600:800] = y.tobytes()
    x, v, unit = b.spa(bytes(f))
    assert unit == "absorbance" and (x[0], x[-1]) == (4000, 600) and np.allclose(v, y)


@pytest.mark.parametrize("exponent", [-128, 8])
def test_spc(exponent):
    f = bytearray(544)
    f[1] = 0x4B
    struct.pack_into("<IddI", f, 4, 40, 4000., 400., 1)
    struct.pack_into("<b", f, 513, exponent)
    y = np.arange(40)
    f += y.astype("<f4").tobytes() if exponent == -128 else (y * 2 ** 24).astype("<i4").tobytes()
    x, v = b.spc(bytes(f))
    assert (x[0], x[-1]) == (4000, 400) and np.allclose(v, y)


def test_every_source_says_who_and_whether_it_may_be_shared():
    assert set(b.SETS) == set(b.LAB)
    closed = {"bio_ramanbiolib", "bio_nairdb"}      # a share-alike database licence; for research only
    assert not any(b.SETS[k]["public_ok"] for k in closed)
    assert all(s["licence_id"] in ("CC-BY-4.0", "CC0-1.0") for k, s in b.SETS.items() if k not in closed)


# ---------------------------------------------------------------- the "biological material" option
def result(answer, status="ANSWER"):
    a = dict(answer=answer, reason="", ranked=[], library_search=[("PET", .9), ("silk", .8)], on_file=[])
    return dict(per_channel=dict(infrared=a), status=status, answer=answer, ranked=[], leading=answer, stance={}, grade=dict(grade="x"))


FULL = dict(infrared=[("PET", .6), ("silk", .3), ("wood", .05), ("lignin", .001)])
LISTED = dict(infrared=[dict(name="calcite", likeness=.9), dict(name="casein", likeness=.8), dict(name="chitosan [CS]", likeness=.7)])


def test_every_class_of_the_table_is_in_the_vocabulary():
    from agents.vocab import MORE, POLYMERS
    from ident import biological
    assert set(biological.table()[0]) <= {*MORE, *POLYMERS}
    assert set(b.NEW) <= set(MORE)
    assert {r: biological.kind(r) for r in b.NEW} == {c: f for c, (f, _) in b.NEW.items()}


@pytest.mark.parametrize("name, yes", [("silk", 1), ("Cotton", 1), ("Sericin", 1), ("leather", 1), ("nitrocellulose", 0), ("Cellulose acetate fibre, Cellulose Diacetate", 0), ("PLA", 0), ("PHB", 0), ("oil paint", 0), ("hydroxyapatite / calcium phosphate", 0), ("tyre rubber", 0)])
def test_kind(name, yes):
    from ident.biological import kind
    assert bool(kind(name)) == bool(yes)


def test_option_withholds_a_name_that_is_not_biological():
    from ident.biological import narrow
    r = narrow(result("PET"), FULL, LISTED, may_name=True)
    assert r["answer"] == r["status"] == "ABSTAIN" and r["biological"]["reads_as"] == "PET" and "PET" in r["reason"]
    assert r["ranked"] == [("silk", .3), ("wood", .05)]
    assert [c["name"] for c in r["per_channel"]["infrared"]["on_file"]] == ["casein", "chitosan [CS]"]
    assert "grade" not in r and "stance" not in r


def test_option_names_only_when_the_model_was_scored_for_it():
    from ident.biological import narrow
    assert narrow(result("silk"), FULL, LISTED, may_name=True)["answer"] == "silk"
    r = narrow(result("silk"), FULL, LISTED)
    assert r["answer"] == "ABSTAIN" and r["ranked"][0][0] == "silk" and r["biological"]["reads_as"] is None
    assert narrow(result("ABSTAIN", "ABSTAIN"), FULL, LISTED, may_name=True)["answer"] == "ABSTAIN"     # it never adds a name


def test_nairdb_page():
    page = "<style>x</style><p>Experiment Name dA4_D2O Type DNA Subtype ssDNA Low Wavenumber 700 High</p> Solvent D2O Solvent Comment solution Added Salt no Mol. Weight 9 Expected Structure single strand Reference <a>DOI:10.1093/nar/1</a>&nbsp; Machine SOLEIL <script>var wl = [700.0, 701.0];\nvar abs = [0.1, 0.2];</script>"
    name, x, y, c = b.nairdb(page)
    assert name == "dA4_D2O" and list(x) == [700, 701] and list(y) == [.1, .2]
    assert c == dict(kind="DNA", strands="ssDNA", solvent="D2O", state="solution", salt="no", structure="single strand", reference="10.1093/nar/1")
