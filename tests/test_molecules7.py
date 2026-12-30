"""Checks on the additions for version 7. The first three run anywhere; the rest are skipped where the tables are not on disk."""
import numpy as np, pandas as pd, pytest

from agents import molecules as M, molecules7 as A


def test_calibration_ions_are_found_at_a_shifted_scale():
    x = np.sort(np.r_[A.MAIN * 1.0004, 105.034, 178.080, 226.095])
    assert A.reference(x).sum() == len(A.MAIN) and not A.reference(np.array([51.02, 77.04, 105.03, 178.08, 226.10])).any()


def test_expected_ion():
    assert abs(A.expected(194.0804, "[M+H]+") - 195.0877) < 1e-3 and abs(A.expected(100., "[2M+Na]+") - 222.989) < 1e-2 and np.isnan(A.expected(100., "[M+Xx]+"))


def test_tidy_keeps_the_large_peaks_in_order():
    x, y = A.tidy([300, 100, 200], [50, 1000, 5])
    assert x.tolist() == [100, 300] and y.max() == 1


def table(name):
    if not (A.DEST / name).exists():
        pytest.skip("spectra are not in the repo")
    return pd.read_parquet(A.DEST / name)


@pytest.mark.parametrize("name", ["ms7.parquet", "nmr7.parquet", "infrared7.parquet"])
def test_every_spectrum_names_its_source_and_authors(name):
    d = table(name)
    for c in ("record_id", "source_id", "authors", "licence_id", "url", "inchikey14"):
        assert (d[c].fillna("").str.strip(" ,;").str.len() > 0).all(), c
    assert d.record_id.is_unique and d.measured.all() and d.source_id.isin(M.SOURCES).all()
    assert not d.licence_id.str.contains(r"ND\b").any()


def test_columns_fit_the_older_tables():
    ms, nmr = table("ms7.parquet"), table("nmr7.parquet")
    assert list(ms.columns) == M.MS_COLUMNS + ["inchikey14"]
    old = M.DEST / "nmr.parquet"
    if old.exists():
        o = pd.read_parquet(old, columns=["record_id"])
        assert not nmr.record_id.isin(o.record_id).any()
    assert all(len(x) == len(y) >= 3 and (np.diff(x) >= 0).all() and (y > 0).all() for x, y in zip(ms.mz, ms.intensity))
    assert all(len(a) == len(b) == len(c) == len(e) > 0 for a, b, c, e in zip(nmr.shift_ppm, nmr.multiplicity, nmr.coupling_hz, nmr.atoms))


def test_drug_collections_and_computed_spectra_stay_out():
    ms = table("ms7.parquet")
    assert not ms.contributor.str.contains("DRUG|MCEBIO|FDA|PRESTWICK|ISDB|SUSPECT|PROPOG", case=False).any()


def test_direct_probe_spectra_name_their_ionisation():
    d = table("ms7.parquet")
    d = d[d.source_id == "chemotion_ms"]
    assert set(d.ionisation) == {"EI", "FAB"} and (d["sample"].str.len() > 0).all() and d.notes.str.contains("molecul").all()


def test_known_spectra():
    """Caffeine loses methyl isocyanate: 195 gives 138. Menthol has a carbon at 71.5 ppm. An ester shows a C=O band."""
    ms, nmr, ir = table("ms7.parquet"), table("nmr7.parquet"), table("infrared7.parquet")
    c = ms[(ms.inchikey14 == "RYYVLZVUVIJVGH") & (ms.adduct == "[M+H]+")]
    assert not len(c) or np.mean([(np.abs(x - 138.066) < .05).any() for x in c.mz]) > .6
    m = nmr[(nmr.inchikey14 == "NOOLISFMXDJSKH") & (nmr.nucleus == "13C")]
    assert not len(m) or np.mean([(np.abs(np.asarray(x) - 71.5) < 1).any() for x in m.shift_ppm]) > .8
    e = ir[(ir.source_id == "liquid_ir") & (ir.name == "dimethyl carbonate")].iloc[0]
    assert 1735 < e.wavenumber[(e.wavenumber > 1600)][np.argmax(e.absorbance[e.wavenumber > 1600])] < 1775
