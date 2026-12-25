"""Checks on the mass spectra and NMR tables. Skipped where the corpus is not on disk (the public repo has no spectra)."""
import numpy as np, pandas as pd, pytest

from agents import molecules as M
from agents.harvest import ROOT

pytestmark = pytest.mark.skipif(not (M.DEST / "ms.parquet").exists(), reason="spectra are not in the repo")


@pytest.fixture(scope="module")
def ms():
    return pd.read_parquet(M.DEST / "ms.parquet")


@pytest.fixture(scope="module")
def nmr():
    return pd.read_parquet(M.DEST / "nmr.parquet")


def test_every_spectrum_names_its_source_and_authors(ms, nmr):
    for d in (ms, nmr):
        for c in ("record_id", "source_id", "authors", "licence_id", "url", "contributor"):
            assert (d[c].fillna("").str.len() > 0).all(), c
        assert d.record_id.is_unique and d.measured.all()
        assert d.source_id.isin(M.SOURCES).all()


def test_only_massbank_has_no_derivatives_records(ms, nmr):
    assert set(ms.source_id[ms.licence_id.str.contains(r"ND\b")]) == {"massbank"} and not nmr.licence_id.str.contains(r"ND\b").any()


def test_derivatives_are_marked(ms):
    ei = ms[ms.technique.str.contains("EI")]
    assert ei.derivative.any() and not ms.derivative[~ms.index.isin(ei.index)].any()
    split = pd.read_csv(ROOT / "splits/molecules_ms.csv")
    assert not split.record_id.isin(ms.record_id[ms.derivative]).any()


def test_no_sdbs_and_no_computed_nmr(nmr):
    assert not nmr.contributor.str.contains("sdbs|spartan").any()


def test_spectra_are_well_formed(ms, nmr):
    assert all(len(x) == len(y) > 0 and np.isfinite(x).all() and (x > 0).all() and (y >= 0).all() for x, y in zip(ms.mz, ms.intensity))
    assert all(len(a) == len(b) == len(c) == len(e) > 0 for a, b, c, e in zip(nmr.shift_ppm, nmr.multiplicity, nmr.coupling_hz, nmr.atoms))


def test_molecule_list_is_consistent():
    from rdkit import Chem
    m = pd.read_csv(M.DATA / "molecules.csv")
    assert m.molecule.is_unique and m.inchikey.is_unique
    assert all(Chem.MolToInchiKey(Chem.MolFromSmiles(s)) == k for s, k in zip(m.smiles, m.inchikey))
    assert pd.read_csv(M.DATA / "material_molecules.csv").molecule.isin(m.molecule).all()


def test_known_spectra(ms, nmr):
    """Values any textbook gives, so that a shifted column or a wrong join shows."""
    keys = pd.read_csv(M.DATA / "molecules.csv").set_index("molecule").inchikey.str[:14]
    ei = ms[(ms.inchikey14 == keys["bis(2-ethylhexyl) phthalate"]) & ms.technique.str.contains("EI")]
    assert (sum(149 in np.rint(x[np.argsort(-y)[:3]]) for x, y in zip(ei.mz, ei.intensity))) >= len(ei) * 0.6
    c = nmr[(nmr.inchikey14 == keys["benzene"]) & (nmr.nucleus == "13C")]
    assert abs(np.median([np.mean(s) for s in c.shift_ppm]) - 128.4) < 0.5
    ps = ms[(ms.source_id == "alm_pygcms") & (ms.material_label == "PS") & ms.technique.str.contains("one pyrolysis")]
    for _, run in ps.groupby(ps.accession.str.split(":").str[1]):  # polystyrene breaks down to styrene, m/z 104
        assert any(round(x[np.argmax(y)]) == 104 for x, y in zip(run.mz, run.intensity))


def test_grouped_splits_keep_a_group_on_one_side():
    for n in ("ms", "nmr"):
        s = pd.read_csv(ROOT / f"splits/molecules_{n}.csv")
        assert (s.groupby("group").part.nunique() == 1).all()
        assert set(s.part) == {"train", "validation", "test"}
