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
