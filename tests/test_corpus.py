"""Checks on what was built. Run: python -m pytest -q   (needs corpus/ and splits/)"""
import json, re
import numpy as np, pandas as pd, pytest

from agents.common import corpus, with_channels
from agents.harvest import OUT, ROOT, SCHEMA, Sink, xy
from agents import gaps6, version6, version7, version8  # noqa: F401
from agents.handover import SOURCES  # the registry with every source
from agents.vocab import MORE, PHASES, POLYMERS, classify, refine


@pytest.fixture(scope="module")
def d():
    return with_channels(corpus())


def test_every_record_traces_to_a_used_source(d):
    md = (ROOT / "data/SOURCES.md").read_text().split("## Anchors")[0]
    listed = set(re.findall(r"^\| (\w+) \| http", md, re.M))
    assert set(d.source_id) <= listed
    assert all(SOURCES[s]["status"] == "cleared" for s in d.source_id.unique())
    assert (d.licence_id == d.source_id.map(lambda s: SOURCES[s]["licence_id"])).all()


def test_labels_come_from_the_vocabulary(d):
    assert set(d.material_label) <= {*PHASES, *POLYMERS, *MORE, "mixture", "unmapped"}


def test_record_ids_are_unique(d):
    assert d.record_id.is_unique


def test_simulated_records_say_so(d):
    s = d[d.simulated_flag]
    assert set(s.source_id) == {"cod", "pe_cell"} and s.instrument.str.startswith("SIMULATED").all()
    assert not d[~d.simulated_flag].instrument.str.contains("SIMULATED").any()


def test_every_unmapped_label_is_printed(d):
    u = pd.read_csv(ROOT / "reports/unmapped_labels.csv")
    assert u.records.sum() == (d.material_label == "unmapped").sum()


def test_dsc_records_carry_all_condition_fields(d):
    need = {"heating_rate_K_min", "cooling_rate_K_min", "sample_mass_mg", "atmosphere", "gas_flow_ml_min", "pan_type", "read_from_heat", "tg_convention"}
    assert d[d.measurement_type == "dsc"].conditions.map(lambda c: need <= json.loads(c).keys()).all()


@pytest.mark.parametrize("ch", ["infrared", "raman", "reflectance", "dsc_tga_polymer", "dsc_tga_inorganic", "xrd"])
def test_grouped_split_shares_nothing(ch):
    s = pd.read_csv(ROOT / f"splits/grouped_{ch}.csv")
    named = s[~s.instrument.str.contains("not stated")]
    for t, k in ((s, "source_id"), (s, "sample_id"), (named, "instrument")):
        assert (t.groupby(k).part.nunique() == 1).all(), k


def test_schema_file_matches_the_corpus():
    assert list(json.loads((ROOT / "schema/record.schema.json").read_text())["properties"]) == SCHEMA.names


@pytest.mark.parametrize("raw,label", [("PET", "PET"), ("polypropylene glycol", "other polymer"), ("LLDPE", "LDPE"), ("Nylon 6,6", "PA66"), ("PE", "PE (grade not stated)"),
                                       ("Polyethylene high density", "HDPE"), ("fibre_polyamide_6", "PA6"), ("rutile", "TiO2 rutile"), ("paint", None)])
def test_classify(raw, label):
    assert classify(raw)[0] == label


def test_comma_is_a_decimal_mark_when_tabs_separate():
    x, y = xy("1,5\t2,25\n2,5\t3,75\n")
    assert x.tolist() == [1.5, 2.5] and y.tolist() == [2.25, 3.75]


def test_sink_drops_repeats_and_constants():
    s = Sink("raman_agh")
    k = dict(instrument="i", sample="s", raw_file="f")
    x = list(range(30))
    assert s.raman("PP", x, [v % 7 for v in x], **k) and not s.raman("PP", x, [v % 7 for v in x], **k) and not s.raman("PP", x, [1] * 30, **k)


def test_no_micrographs_and_every_record_is_a_curve(d):
    assert not d.measurement_type.str.contains("micrograph").any()


def test_state_columns(d):
    curves = d.measurement_type.isin(["dsc", "tga"])
    assert d[curves].temperature_C.isna().all()  # there temperature is the axis
    assert d.temperature_C.dropna().between(-273.15, 1000).all()
    assert (d.paper.dropna().str.match(r"10\.\d{4,}/")).all()


def test_earlier_sources_keep_their_part():
    v1 = pd.read_csv(ROOT / "data/version7_parts.csv")
    for ch, q in v1.groupby("channel"):
        s = pd.read_csv(ROOT / f"splits/grouped_{ch}.csv").drop_duplicates("source_id").merge(q, on="source_id")
        assert len(s) and (s.part_x == s.part_y).all()


def test_one_paper_is_never_split(d):
    for ch in ("infrared", "raman", "dsc_tga_polymer", "xrd"):
        s = pd.read_csv(ROOT / f"splits/grouped_{ch}.csv").merge(d[["record_id", "paper"]], on="record_id").dropna(subset="paper")
        assert (s.groupby("paper").part.nunique() == 1).all()


def test_new_measurement_types_have_their_units(d):
    unit = {"eds": {"keV"}, "xrf": {"keV"}, "xps": {"eV"}, "xas": {"eV", "1/angstrom"}}
    a = corpus(["measurement_type", "axis_unit"])
    for m, u in unit.items():
        got = set(a.axis_unit[a.measurement_type == m])
        assert got and got <= u, (m, got)


def test_biochar_is_not_called_pla(d):
    q = d[(d.source_id == "tga_biochar") & d.material_raw.str.contains("SWP")]
    q = q[~q.material_raw.str.contains("PLA")]
    assert len(q) and not (q.material_label == "PLA").any()


def test_simulated_library_is_marked_and_has_known_lines():
    x = pd.read_parquet(OUT / "tables/xrd_library_SIMULATED.parquet", columns=["source_id", "formula", "space_group", "structure_basis", "simulated", "library_id", "two_theta", "wavelength_A"])
    assert x.simulated.all() and x.library_id.is_unique and set(x.structure_basis) == {"measured", "computed"}
    assert (x.structure_basis[x.source_id == "jarvis"] == "computed").all()
    for f, lines in (("Cu", (43.3, 50.4)), ("NaCl", (31.7, 45.4))):
        q = x[(x.formula == f) & x.space_group.astype(str).str.contains("Fm-3m|225") & (x.structure_basis == "measured")]
        assert any(all(min(abs(v - t) for v in r) < .3 for t in lines) for r in q.two_theta), f


def test_known_values_have_a_source_and_a_basis():
    k = pd.read_parquet(OUT / "tables/known_values.parquet")
    assert k.value_id.is_unique and k.source.notna().all() and k.licence_id.notna().all() and k.unit.notna().all()
    assert set(k.value_basis) == {"measured", "computed"} and (k.value_basis[k.property == "d_spacing"] == "computed").all()
    assert (k.value.notna() | (k.value_low.notna() & k.value_high.notna())).all()
    m = k[k.property == "Tm"].groupby("material").value.median()
    assert 155 < m["PP"] < 172 and 240 < m["PET"] < 258 and 212 < m["PA6"] < 228 and 252 < m["PA66"] < 270


def test_miller_labels():
    d = pd.read_parquet(OUT / "miller_2022.parquet")
    c = d.conditions.map(json.loads)
    assert len(d) == 84 and d.sample_id.nunique() == 79 and not d.simulated_flag.any()
    assert (d.material_label[~c.str["label_check"].isin(["agrees", "library match"])] == "unmapped").all()  # a spectrum that shows something else must not teach the claimed name


def test_nylon_structures():
    """Cell densities the two papers state: 1.23 for nylon 6 and 1.24 for nylon 66."""
    from agents.xrd_library import lines, papers
    rows = {r["phase"]: r for r in map(lines, papers())}
    assert abs(rows["PA6 alpha"]["density"] - 1.23) < 0.01 and abs(rows["PA66 alpha"]["density"] - 1.24) < 0.01
    for r in rows.values():  # the two strong lines every alpha nylon shows
        two = sorted(np.asarray(r["two_theta"])[np.argsort(r["intensity"])[-3:]])
        assert abs(two[0] - 20.2) < 0.4 and 23.5 < two[1] < 24.5


def test_grade_agrees_with_class(d):
    c = {"HDPE": "HDPE", "LLDPE": "LDPE", "LDPE": "LDPE", "PA6": "PA6", "PA66": "PA66", "PET": "PET", "HIPS": "PS", "ABS": "ABS"}
    g = d[d.grade.isin(c)]
    assert (g.grade.map(c) == g.material_label).all()
    assert d[d.material_label == "mixture"].grade.isna().all()
    assert not (d.grade.isin(["PBT", "PBAT", "PETG"]) & (d.material_label == "PET")).any()


def test_mass_curves_start_near_100(d):
    t = corpus(["measurement_type", "values", "source_id"])
    first = t[(t.measurement_type == "tga") & t.source_id.isin(["dsc_pepp_env", "dsc_cups"])]["values"].map(lambda v: v[0])
    assert first.between(95, 105).all()


def test_every_diffraction_record_has_a_type():
    d, t = corpus(), pd.read_csv(ROOT / "data/diffraction_type.csv")
    assert set(t.record_id) == set(d.record_id[d.measurement_type == "xrd"]) and t.record_id.is_unique
    assert set(t.method) <= {"powder", "grazing incidence", "single crystal", "not stated"}


@pytest.mark.parametrize("raw,pool,label", [("Kaolinite_CM3", "other crystalline", "clay mineral / raw clay"), ("LiPF6 (lithium hexafluoroph...)", "other crystalline", "battery salt"), ("AgInZnS", "other crystalline", None),
                                            ("Berlinite", "other crystalline", None), ("Yellow Wood", None, None), ("natural rubber", "other polymer", "natural rubber or polyisoprene"), ("PP", "PP", None)])
def test_refine(raw, pool, label):
    assert refine(raw, pool) == label


def test_handed_over_records_kept_their_names(d):
    """The class rules must not send a new record back to a pool or to another plastic."""
    q = d[d.material_label.isin(MORE)]
    assert (q.material_family == q.material_label.map(MORE)).all() and q.material_label.nunique() > 100


def test_patterns_that_cannot_be_compared_are_not_usable(d):
    c = d.conditions[d.measurement_type == "xrd"].map(lambda s: json.loads(s) if isinstance(s, str) else {})
    unknown = c[c.map(lambda x: bool(x.get("wavelength_unknown")))].index
    assert len(unknown) and not d.loc[unknown, "usable"].any()
    assert not c.map(lambda x: x.get("radiation") == "neutron").any()
