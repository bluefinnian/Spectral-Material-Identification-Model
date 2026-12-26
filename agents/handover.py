"""Sources read by other people's scripts and handed over as finished records: soft materials (rubbers, coatings, wood, fibres), inorganics (ceramics, cement,
semiconductors, batteries), and the metal deposits new in version 6.

data/raw/handover/<set>/ holds sources.json (link, licence as the deposit words it, laboratory), corpus/<source>.parquet in the schema of this corpus and
diffraction_type.csv. Importing this module adds the sources to the registry and copies their records through one check of names and licences.
"""
import json
import numpy as np
import pyarrow.parquet as pq

from .harvest import RAW, SCHEMA, adapter
from .registry import SOURCES
from .version4 import METALS as METALS_4, NOT_STATED, metal
from .version5 import METALS as METALS_5
from .vocab import MORE, classify

SETS = ["soft_materials", "inorganics", "inorganics_2"]
REPEATS = {"batt_graphite_mill2"}  # the same five patterns as batt_graphite_mill, deposited twice
INFO = {}
for _k in SETS:
    _f = RAW / "handover" / _k / "sources.json"
    for _sid, _s in (json.loads(_f.read_text()) if _f.exists() else {}).items():
        if _sid not in REPEATS and (_f.parent / "corpus" / f"{_sid}.parquet").exists():  # the rest gave no curve in this schema
            INFO[_sid] = _s | {"set": _k}
assert not set(INFO) & set(SOURCES), set(INFO) & set(SOURCES)


def licence(s):
    name = s.get("licence_id") or s.get("licence")
    return NOT_STATED if str(name).lower() in ("not stated", "none", "") else name


SOURCES.update({sid: dict(kind="table", licence_id=licence(s), url=s["url"], status="cleared", public_ok=bool(s["public_ok"]), quote=s["quote"], laboratory=s["laboratory"],
                            authors=s["authors"] if isinstance(s["authors"], list) else [a.strip() for a in str(s["authors"]).split(";")]) for sid, s in INFO.items()})
WAVE = {"Cu K-alpha": 1.5406, "Mo K-alpha": 0.7107, "Co K-alpha": 1.789}  # assumed by the reader; wavelength_assumed stays in conditions
PEO = "polyethylene glycol / PEO (existing class)"  # version 5 keeps it under other polymer, with the grade PEO

# The same numbers twice, or the same curve on another scale or a shifted axis: the first copy is kept.
COPIES = {"cem_coal_gangue:0685436a55640d9724c0", "cer_nzp_thermal:714ebaface70f543653c", "cem_bfs_tga:fe8bfb2c48f380a25257", "semi_nio_nanorod:ad7a8cde393de5cb371b", "semi_wo3_mo:0e6ceaa7e406faea0527",
          "semi_zno_cuo:f8822e279d1f7c89c69d"}


@adapter(*INFO)
def _(s):
    d = pq.read_table(RAW / "handover" / INFO[s.sid]["set"] / "corpus" / f"{s.sid}.parquet").to_pandas()
    for r in d[SCHEMA.names].to_dict("records"):
        r = {k: None if isinstance(v, float) and v != v else v for k, v in r.items()}
        if r["record_id"] in COPIES:
            continue
        lab = r["material_label"]
        if lab == PEO:
            lab, r["grade"] = "other polymer", "PEO"
        if lab not in ("mixture", "unmapped"):
            lab, fam = classify(lab)
            assert lab, r["material_label"]
            r["material_family"] = MORE.get(lab, fam)
        c = json.loads(r["conditions"]) if r["conditions"] else {}
        if r["measurement_type"] == "xrd":
            if c.get("radiation") == "neutron":  # same positions, other heights: never searched with X-ray patterns
                r["measurement_type"] = "neutron"
            elif c.get("wavelength_A") is None and c.get("wavelength_assumed") in WAVE:
                c["wavelength_A"] = WAVE[c["wavelength_assumed"]]
            elif c.get("wavelength_unknown"):
                c["axis_suspect"] = "the wavelength is not stated, so angles cannot be compared"
            r["conditions"] = json.dumps(c)
        if r["value_kind"] == "transmittance":
            v = np.asarray(r["values"], float)
            r["values"], r["value_kind"] = (v * 100 if np.nanmax(v) <= 1.5 else v).astype("f4"), "transmittance %"
        r.update(material_label=lab, licence_id=s.s["licence_id"])
        s.rows.append(r)


OWNER = "cc-by-4.0 or cc0-1.0, read on the page by the project owner"
UNSEEN = "licence line not seen; used for training only, under the project owner's decision of 2026-12-25, and never shared"
METALS = {
    "ag_ti": ("CC-BY-4.0", None, OWNER), "cu_mg": ("CC-BY-4.0", None, OWNER), "cu_porous": ("CC-BY-4.0", None, OWNER), "high_mn_steel": ("CC-BY-4.0", None, OWNER), "pd_os": ("CC-BY-4.0", None, OWNER),
    "alcocrfeni_mo": ("CC-BY-4.0", None, "cc-by-4.0"), "niti_hvaf": ("CC-BY-4.0", None, "cc-by-4.0"),
    "cofeni_coating": (NOT_STATED, False, UNSEEN), "niti_etched": (NOT_STATED, False, UNSEEN),
    "cocrfemnni_coating": ("CC-BY-4.0", None, "cc by 4.0"),
    "bainitic_steel": ("CC-BY-NC-3.0", False, "cc by-nc 3.0; used for training only, under the project owner's decision of 2026-12-25, and never shared"),
}
assert not set(METALS) & {*METALS_4, *METALS_5}
_t = pq.read_table(RAW / "metals_xrd/xrd.parquet", columns=["source_id", "url"]).to_pandas().drop_duplicates("source_id").set_index("source_id").url
SOURCES.update({f"metal_{k}": dict(kind="table", licence_id=lic, url=_t[k], status="cleared", quote=q, state=dict(phase="crystalline", form="metal"), **({} if ok is None else {"public_ok": ok})) for k, (lic, ok, q) in METALS.items()})
adapter(*(f"metal_{k}" for k in METALS))(metal)
