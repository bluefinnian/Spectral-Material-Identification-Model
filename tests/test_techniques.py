"""Checks on the added techniques. The readers' helpers are tested on made-up input; the tables only where they are on disk (the public repo has no spectra)."""
import struct
import numpy as np, pandas as pd, pytest

from agents import six_techniques as S, techniques as T
from agents.harvest import ROOT

tables = pytest.mark.skipif(not (T.DEST / "optical.parquet").exists(), reason="spectra are not in the repo")


def load(name):
    return pd.read_parquet(T.DEST / f"{name}.parquet")


def test_chemstation_reader():
    b = bytearray(300)
    b[266:268] = struct.pack(">H", 151)  # first record at 2 * 151 - 2 = 300
    for t, peaks in ((60000, [(55.0, 100), (57.0, 3 << 14 | 2)]), (120000, [(91.0, 7)])):
        b += struct.pack(">HIHHHH4x", (18 + 4 * len(peaks)) // 2 + 1, t, 0, 0, 0, len(peaks)) + b"".join(struct.pack(">HH", int(m * 20), y) for m, y in peaks) + b"\0\0"
    t, mz, M = T.chemstation(bytes(b))
    assert list(t) == [1, 2] and mz[0] == 55 and mz[-1] == 91
    assert M[0, 0] == 100 and M[0, 2] == 2 * 8 ** 3 and M[1, -1] == 7


def test_emsa_both_layouts():
    x, y = T.emsa(b"#FORMAT : EMSA\n#DATATYPE : Y\n#OFFSET : 100.0\n#XPERCHAN : 0.5\n#SPECTRUM :\n1, 2, 3\n4\n#ENDOFDATA :")
    assert list(x) == [100, 100.5, 101, 101.5] and list(y) == [1, 2, 3, 4]
    x, y = T.emsa(b"0.5 10\n0.6 20\n")
    assert list(x) == [0.5, 0.6] and list(y) == [10, 20]


def test_dispersion_formula_gives_the_index_of_fused_silica():
    c = "0 0.6961663 0.0684043 0.4079426 0.1162414 0.8974794 9.896161".split()
    assert abs(T.dispersion(1, c, np.array([0.5876]))[0] - 1.4585) < 1e-4


def test_overloaded_peak_is_read_on_its_flank():
    shape = np.exp(-0.5 * (np.arange(-10, 11) / 2.5) ** 2)
    M = np.minimum(np.outer(shape, [9e6, 4.5e6, 1e3]), 3.4e6)  # true ratio 2 to 1, cut off at the top
    y, how = T.unsaturated(np.arange(21) / 100, M, M, 10, 8)
    assert M[10, 0] == M[10, 1] and abs(y[0] / y[1] - 2) < 0.01 and "flank" in how
    assert T.unsaturated(np.arange(21) / 100, np.full((21, 3), 3.4e6), np.full((21, 3), 3.4e6), 10, 8) is None


def test_calcium_sulfate_is_named_from_its_lines():
    x = np.linspace(5, 60, 1000)
    line = lambda c, h: h * np.exp(-0.5 * ((x - c) / 0.1) ** 2)
    assert T.sulfate_phase(x, 1 + line(11.6, 90))[0] == "CaSO4.2H2O" and T.sulfate_phase(x, 1 + line(14.75, 90))[0] == "CaSO4.0.5H2O"
    assert T.sulfate_phase(x, 1 + line(11.6, 90) + line(14.75, 50))[0] == ""


@tables
def test_every_record_names_its_source_and_can_be_plotted():
    d = pd.concat([load(f) for f in T.FILES])
    assert d.record_id.is_unique
    for c in ("source_id", "technique", "sample", "laboratory", "authors", "licence_id", "url", "x_unit", "y_unit"):
        assert (d[c].str.len() > 0).all(), c
    assert all(len(x) == len(y) >= 3 and (np.diff(x) >= 0).all() for x, y in zip(d.x, d.y))
    assert not d.public_ok[d.source_id == "pe_soil_pygcms"].any()  # no licence stated


@tables
def test_known_peaks():
    p = load("pyrolysis")
    top = lambda m: set(np.concatenate([r.x[np.argsort(-r.y)[:12]] for r in p[(p.source_id == "pe_soil_pygcms") & (p.material == m) & (p.technique == "Py-GC-MS, average of the run")].itertuples()]).astype(int))
    assert {91, 117} <= top("PS") and {105, 77} <= top("PET") and {69, 41} <= top("PMMA") and {55, 84} <= top("PA66")
    n = load("nmr_plastics").set_index("sample")
    r = n.loc["PP-g-MA-Exxelor"]
    k = (r.x > 21) & (r.x < 23)
    assert r.y[k].max() > 20 * np.median(np.abs(r.y))  # methyl carbon of polypropylene
    o = load("optical")
    ps = o[(o.material == "polystyrene") & (o.laboratory == "Sultanova")].iloc[0]
    assert abs(np.interp(0.589, ps.x, ps.y) - 1.59) < 0.005


@tables
def test_split_file_matches_the_tables():
    s = pd.read_csv(ROOT / "splits/techniques.csv")
    d = pd.concat([load(f) for f in [*T.FILES, *S.FILES, "inorganics"]])
    assert set(s.record_id) == set(d.record_id) and s.record_id.is_unique
