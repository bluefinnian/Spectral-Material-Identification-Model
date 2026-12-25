"""Checks on near-infrared, DMA, evolved gas, density and CHNS. The tables are tested only where they are on disk (the public repo has no spectra)."""
import numpy as np, pandas as pd, pytest

from agents import six_techniques as S, technique_report as R
from agents.techniques import DEST, nrel

tables = pytest.mark.skipif(not (DEST / "dma.parquet").exists(), reason="spectra are not in the repo")


def load(name):
    return pd.read_parquet(DEST / f"{name}.parquet")


def test_weight_per_cent_from_formula():
    w = S.weights("C2H3Cl")
    assert abs(w["Cl"] - 56.7) < 0.1 and abs(w["C"] - 38.4) < 0.1 and abs(sum(w.values()) - 100) < 1e-9


def test_nrel_codes():
    assert nrel("PE-10") == ("HDPE", "HDPE") and nrel("PE-1") == ("PE", "PE (grade not stated)") and nrel("PE-NEW")[0] == "PE" and nrel("NYLON-66")[0] == "PA66" and nrel("Nylon-6")[0] == "PA6"
    assert nrel("PMMA-3") == ("PMMA", "PMMA") and nrel("EVOH-2")[0] == "EVOH" and nrel("PVAc-1")[0] == "PVAc"


def test_melted_or_broken_part_of_a_dma_run_is_left_out():
    d = S.dma("PLA", [20, 60, 100, 100.5], [3e9, 1e8, 1, "--"], [0.02, 2, 90, None], 1e-6)
    assert list(d["y"]) == [3000, 100] and len(d["x"]) == len(d["y2"]) == 2


def test_right_material_is_ranked_among_other_laboratories_only():
    r = R.rank(np.array([9, 8, 5, 7.0]), np.array(["PP", "PP", "PP", "PS"]), np.array(["a", "a", "b", "b"]), 0, "PP")
    assert r == (2, 2)


@tables
def test_glass_transitions_are_where_they_belong():
    d = load("dma")
    tg = lambda r: r.x[np.nanargmax(np.where(r.x < 170, r.y2, np.nan))]
    pla = [tg(r) for r in d[(d.material == "PLA") & (d.source_id != "dma_pla_phsq")].itertuples()]
    pc = [tg(r) for r in d[d.material == "PC"].itertuples()]
    assert all(60 < t < 80 for t in pla) and all(140 < t < 170 for t in pc)
    assert d.y.map(max).between(5, 1e5).all()  # MPa


@tables
def test_gas_from_pvc_is_hydrogen_chloride():
    d = load("evolved_gas")
    r = d[(d["sample"] == "PVC-1") & d.technique.str.endswith("infrared")].iloc[0]
    band = (r.x > 2700) & (r.x < 3050)
    assert r.y[band].max() > 3 * np.median(np.abs(r.y)) and "hydrogen chloride" in r.notes


@tables
def test_values_are_plausible_and_calculated_ones_are_marked():
    d, c = load("density"), load("chns")
    v = d.density.fillna((d.low + d.high) / 2)
    assert v.between(0.7, 4).all() and (~d.measured).sum() > 100
    assert not c[c.source_id == "repeat_unit"].measured.any() and c[c.source_id != "repeat_unit"].measured.all()
    assert not pd.concat([d, c]).query("source_id == 'hand_values'").public_ok.any()
    n = load("near_infrared")
    assert (n[n.technique == "Near-infrared reflectance"].material != "").all() and all((x[0] < 1000) & (x[-1] > 1650) for x in n.x)
