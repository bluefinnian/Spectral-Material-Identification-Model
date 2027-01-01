"""The matching of crystals to drugs, the near-infrared labels and the list of names. Needs rdkit; the files of spectra are not needed."""
import pandas as pd
import pytest

pytest.importorskip("rdkit")
from agents.drug_crystals import skeleton_of
from agents.drug_spectra import EXCIPIENT, NIR, names
from agents.drugs import NOT_GNPS, common


def test_isomers_with_one_formula_are_told_apart():
    nicotinamide, isonicotinamide = "NC(=O)c1cccnc1", "NC(=O)c1ccncc1"
    assert skeleton_of(nicotinamide) != skeleton_of(isonicotinamide)


def test_salt_and_charge_do_not_matter():
    assert skeleton_of("CC(C)NCC(O)COc1cccc2ccccc12") == skeleton_of("CC(C)[NH2+]CC(O)COc1cccc2ccccc12.[Cl-]")


def test_every_name_used_by_a_reader_has_a_structure():
    n = names()
    assert all(c in n for c in NIR.values()) and all(c is None or c in n for c in EXCIPIENT.values())


def test_list_of_common_drugs():
    from rdkit import Chem
    c = common()
    assert not c.name.duplicated().any() and c.key.str.fullmatch("[A-Z]{14}").all()
    assert all(Chem.MolFromSmiles(s) is not None for s in c.smiles if s)


def test_spectra_named_by_library_likeness_stay_out():
    assert NOT_GNPS.search("GNPS-NIST14-MATCHES") and not NOT_GNPS.search("GNPS-SELLECKCHEM-FDA-PART1")


def test_salts_are_stripped_from_names_but_esters_are_not():
    from agents.swgdrug import find
    t = {"ephedrine": 1, "testosterone": 2, "lidocaine": 3}
    assert find("(1R,2S)-(-)-Ephedrine HCl", t) == 1 and find("d,l-Ephedrine HCl", t) == 1 and find("Lidocaine HCl monohydrate", t) == 3
    assert find("Testosterone Acetate", t) is None and find("3-Lidocaine", t) is None
