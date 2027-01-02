"""Checks on the educated guess for materials outside the library. They need neither the corpus nor a built model, except the last one."""
import re

import pytest

pytest.importorskip("rdkit")
from rdkit import Chem

from ident import isotype, outside


def test_every_plastic_has_a_valid_repeat_unit_and_one_row():
    t = outside.table()[0]
    assert t.name.is_unique and len(t) > 120
    assert all(Chem.MolFromSmiles(s) is not None for s in t.smiles)
    for p in t.pattern.dropna():
        re.compile(p)


def test_elements_favour_the_plastics_that_hold_them():
    t = outside.table()[0]
    L = outside.by_elements({"C", "F"})
    holds = [({a.GetSymbol() for a in Chem.MolFromSmiles(s).GetAtoms()} - {"*", "H"}) for s in t.smiles]
    assert holds[int(L.argmax())] == {"C", "F"}


def test_an_element_that_may_be_there_costs_nothing_when_it_is_missing():
    plain, maybe = outside.by_elements({"C"}), outside.by_elements({"C"}, maybe={"O"})
    assert (maybe >= plain - 1e-9).all() and (maybe > plain).any()


def test_elements_of_one_column_replace_each_other_first():
    assert isotype.unlike("Sr", "Ba") < isotype.unlike("Sr", "Fe")
    assert isotype.unlike("Hf", "Zr") < isotype.unlike("Hf", "Si")
    assert isotype.unlike("Mo", "Mo") == 0


def test_a_weak_or_contested_guess_is_not_called_likely():
    a, b = isotype.LIKELY
    row = lambda x: dict(log_odds=x)
    assert not isotype.stated([row(a - 1), row(-20)])
    assert not isotype.stated([row(a + 5), row(a + 5 - b + 1)])


def test_every_result_says_it_is_a_guess():
    if not outside.MODEL.exists():
        pytest.skip("models/outside.pkl is not built")
    g = outside.plastic({}, elements={"C", "F"})
    assert "not an identification" in outside.show([g])


def test_measured_amounts_and_density_favour_the_right_plastic():
    t = outside.table()[0]; v = outside.values(); i = int((t.name == "PMMA").to_numpy().argmax())
    L = outside.by_amounts({"C": 60.0, "H": 8.05, "N": 0.})
    assert L[i] > L.max() - 1.5
    assert outside.by_density(2.17).argmax() != i
    assert len(v) == len(t)


def test_charge_balance_tells_salts_from_impossible_formulas():
    share = lambda **c: tuple(sorted((e, n / sum(c.values())) for e, n in c.items()))
    assert isotype.charge(share(Cs=1, Sn=1, I=3)) == 0 and isotype.charge(share(Fe=3, O=4)) == 0 and isotype.charge(share(Ni=3, Al=1)) == 0
    assert isotype.charge(share(Na=1, Cl=3)) > .2


def test_amounts_are_compared_as_atoms():
    a = isotype.atoms({"Ti": 59.9, "O": 40.1})
    assert isotype.far({"Ti": 1 / 3, "O": 2 / 3}, a) < .001 < .1 < isotype.far({"Ti": .6, "O": .4}, a)
    assert isotype.far({"Ti": .5}, {"Ti": 1}) == 0


@pytest.mark.parametrize("composition, family_, words", [
    (dict(Fe=70, Cr=18.5, Ni=9, Mn=1.5, C=.05), "stainless", "austenitic"), (dict(Fe=67, Cr=22.5, Ni=5.5, Mo=3.2, Mn=1.5, C=.02, N=.17), "stainless", "duplex"), (dict(Fe=82, W=6, Mo=5, Cr=4, V=2, C=.9), "tool steel", "high-speed"),
    (dict(Cu=68, Zn=32), "copper", "brass"), (dict(Cu=90, Sn=10), "copper", "tin bronze"), (dict(Ti=90, Al=6, V=4), "titanium", "alpha-beta"), (dict(Al=90, Zn=6, Mg=2.5, Cu=1.5), "Al", "7000"), (dict(Co=20, Cr=20, Fe=20, Ni=20, Mn=20), "other", "high-entropy"),
    (dict(Fe=93.5, C=3.5, Si=2.5, Mn=.5), "iron", "cast iron"), (dict(Zr=97.4, Nb=2.6), "other", "zirconium")])
def test_alloys_get_the_sort_the_trade_gives_them(composition, family_, words):
    from ident import family
    fam, sort, _ = family.sort(composition)
    assert fam == family_ and words in sort


def test_a_grade_with_another_base_is_never_named_as_close():
    from ident import family
    g = family.guess(dict(Zr=97.4, Nb=2.6))
    assert g["like"] == [] and "not an identification" in family.show(g)


def test_elements_rule_kinds_in_and_out():
    from ident import kind
    K = ["carbonate", "halide", "plastic", "silicate"]
    assert K[int(kind.by_elements(K, {"Na", "Cl"}).argmax())] == "halide"
    assert K[int(kind.by_elements(K, {"Mg", "Si", "O"}).argmax())] == "silicate"
    assert K[int(kind.by_elements(K, {"Ca", "O"}, maybe={"C"}).argmax())] == "carbonate"


def test_one_raman_spectrum_never_states_a_kind():
    import numpy as np

    from ident import kind
    rng = np.random.default_rng(0); base = {k: rng.normal(size=300).cumsum() for k in "ab"}; X = np.array([base[k] + rng.normal(size=300) * .1 for k in "ab" for _ in range(10)])
    r = kind.Reader().fit(X, np.repeat(["a", "b"], 10), np.array([f"{k}{i // 2}" for k in "ab" for i in range(10)]), ["a", "b"])
    g = {c: kind.guess({c: X[0]}, model={c: r}) for c in ("raman", "infrared")}
    assert next(iter(g["raman"]["kinds"])) == "a" and not g["raman"]["stated"]


def test_materials_set_aside_are_known_and_have_a_kind():
    import pandas as pd
    f = pd.read_csv(outside.ROOT / "data/outside_final_kinds.csv", keep_default_na=False); k = pd.read_csv(outside.ROOT / "data/material_kinds.csv", keep_default_na=False)
    assert set(f[f.what == "material"].name) <= set(k.same_as)
