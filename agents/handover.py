"""Sources read by other people's scripts and handed over as finished records: soft materials (rubbers, coatings, wood, fibres), inorganics (ceramics, cement,
semiconductors, batteries), and the metal deposits new in version 6.

data/raw/handover/<set>/ holds sources.json (link, licence as the deposit words it, laboratory), corpus/<source>.parquet in the schema of this corpus and
diffraction_type.csv. Importing this module adds the sources to the registry and copies their records through one check of names and licences.
"""
import json, re
import numpy as np
import pyarrow.parquet as pq

from . import version8
from .harvest import RAW, ROOT, SCHEMA, adapter
from .registry import SOURCES
from .version4 import METALS as METALS_4, NOT_STATED, metal
from .version5 import METALS as METALS_5
from .vocab import MORE, classify

SETS = ["soft_materials", "inorganics", "inorganics_2", "soft_materials_7", "soft_materials_next", "inorganics_3", "inorganics_4", "inorganics_5", "minerals_open", "plastics_oils_sb2se3", "tartu_atr",  # the last eight are new in version 7
        *version8.SETS]
INFO = json.loads((ROOT / "data/handover_sources.json").read_text())  # {source: title, authors, laboratory, licence}; batt_graphite_mill2 is left out: its five patterns are those of batt_graphite_mill
assert not set(INFO) & set(SOURCES), set(INFO) & set(SOURCES)


def licence(s):
    name = s.get("licence_id") or s.get("licence")
    return NOT_STATED if str(name).lower() in ("not stated", "none", "") else name


SOURCES.update({sid: dict(kind="table", licence_id=licence(s), url=s["url"], status="cleared", public_ok=bool(s["public_ok"]), quote=s["quote"], laboratory=s["laboratory"], title=s.get("title"),
                            authors=s["authors"] if isinstance(s["authors"], list) else [a.strip() for a in str(s["authors"]).split(";")]) for sid, s in INFO.items()})
WAVE = {"Cu K-alpha": 1.5406, "Mo K-alpha": 0.7107, "Co K-alpha": 1.789}  # assumed by the reader; wavelength_assumed stays in conditions
PEO = "polyethylene glycol / PEO (existing class)"  # version 5 keeps it under other polymer, with the grade PEO

# The same numbers twice, or the same curve on another scale or a shifted axis: the first copy is kept.
COPIES = {"cem_coal_gangue:0685436a55640d9724c0", "cer_nzp_thermal:714ebaface70f543653c", "cem_bfs_tga:fe8bfb2c48f380a25257", "semi_nio_nanorod:ad7a8cde393de5cb371b", "semi_wo3_mo:0e6ceaa7e406faea0527",
          "semi_zno_cuo:f8822e279d1f7c89c69d"}


# Preparation decides the name: hide that was only pickled is not leather yet, nor plain collagen.
NOT_TANNED = {"hide_tanning_scidb:a5afe1e317313979632c", "hide_tanning_scidb:a62e0bc9ae23d62d6938"}
# Names of the Tartu library that its reader left open. Fresh oils, solvents, sugars, foods and varnishes of unknown binder stay unmapped; pigments in oil stay mixtures.
TARTU = [(re.compile(rx), lab, fam) for rx, lab, fam in [
    (r"colophony|birch bark tar|pine tar|dammar|fir resin|copal|mastic|pine tree resin|propolis|sandarac|shellac|beeswax|candelilla|carnauba", "wax or natural resin", "adhesive or coating"),
    (r"(bone|fish|hide|rabbitskin) glue", "collagen or gelatin", "animal fibre and hide"), (r"lukascryl", "acrylic coating", "adhesive or coating"),
    (r"klucel|paraloid|^polyvinyl|cellulose acetate|elastane|polyacrylic fiber|carbopol|^starch", "other polymer", "polymer"),
    (r"^(sodium carbonate|aragonite|barium (carbonate|sulphate)|chlorite|dolomite|glauconite|gypsum|lead sulphate|hydromagnesite|microcline|plagioclase|potassium (carbonate|sulphate)|sodium sulphate|atacamite standard)$", "other crystalline", "crystalline"),
    (r"indigo|alizarin|amberg|anthraquinone|azurite|yellow|blue|bice|green|black|ochre|umber|red\b|caput|chromium oxide|chrysocolla|cinnabar|violet|dpp|lapis|white$|lithopone|malachite|massicot|orpiment|purpurin|magenta|sienna|smalt|spinel|verdigris|vivianite|iron oxide orange", "pigment or paint", "crystalline")]]


@adapter(*INFO)
def _(s):
    d = pq.read_table(RAW / "handover" / INFO[s.sid]["set"] / "corpus" / f"{s.sid}.parquet").to_pandas()
    for r in d[SCHEMA.names].to_dict("records"):
        r = {k: None if isinstance(v, float) and v != v else v for k, v in r.items()}
        if r["record_id"] in COPIES:
            continue
        c = json.loads(r["conditions"]) if r["conditions"] else {}
        new = INFO[s.sid]["set"] in version8.SETS
        if new:
            c = version8.tidy(r, c, s.sid)
            r["conditions"] = json.dumps(c, ensure_ascii=False)
        lab = r["material_label"]
        if r["record_id"] in NOT_TANNED:
            lab = "unmapped"
        if s.sid == "tartu_atr" and lab == "unmapped" and r["material_raw"] not in ("white spirit", "egg white"):
            lab, r["material_family"] = next(((b, c) for rx, b, c in TARTU if rx.search(r["material_raw"])), (lab, r["material_family"]))
        if s.sid == "batt_textile_carbon" and r["material_raw"] == "wool fabric":
            lab = "keratin (wool, hair, feather)"
        if lab == PEO:
            lab, r["grade"] = "other polymer", "PEO"
        if lab not in ("mixture", "unmapped"):
            lab, fam = classify(lab)
            assert lab, r["material_label"]
            r["material_family"] = MORE.get(lab, fam)
        if r["paper"] and not re.match(r"10\.\d{4,}/", str(r["paper"])):  # that column holds DOIs only
            c["reference"], r["paper"] = r["paper"], None
            r["conditions"] = json.dumps(c, ensure_ascii=False)
        if r["measurement_type"] == "xrd":
            if c.get("wavelength_assumed") in WAVE:  # the reader set it from the line positions, so the angles can be compared
                c.pop("wavelength_unknown", None)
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
    "ag_ti": ("https://doi.org/10.18150/6RMDSQ", "CC-BY-4.0", None, OWNER), "cu_mg": ("https://doi.org/10.18150/NRVM7R", "CC-BY-4.0", None, OWNER), "cu_porous": ("https://doi.org/10.18150/CUO29S", "CC-BY-4.0", None, OWNER), "high_mn_steel": ("https://doi.org/10.18150/WBWRXJ", "CC-BY-4.0", None, OWNER), "pd_os": ("https://doi.org/10.18150/WZO3HE", "CC-BY-4.0", None, OWNER),
    "alcocrfeni_mo": ("https://doi.org/10.18150/OAK1NJ", "CC-BY-4.0", None, "cc-by-4.0"), "niti_hvaf": ("https://zenodo.org/records/21101822", "CC-BY-4.0", None, "cc-by-4.0"),
    "cofeni_coating": ("https://doi.org/10.18150/SIOWH6", NOT_STATED, False, UNSEEN), "niti_etched": ("https://doi.org/10.18150/68SKRY", NOT_STATED, False, UNSEEN),
    "cocrfemnni_coating": ("https://doi.org/10.17632/rbmxf6dg2w.1", "CC-BY-4.0", None, "cc by 4.0"),
    "bainitic_steel": ("https://doi.org/10.17632/7y2p3w6s5w.1", "CC-BY-NC-3.0", False, "cc by-nc 3.0; used for training only, under the project owner's decision of 2026-12-25, and never shared"),
}
# Third search, version 7: {deposit: [licence, address, may be shared, authors, laboratory]}, copied from metals/SOURCES.md and xrd.parquet.
THIRD = json.loads((ROOT / "data/metals_third.json").read_text())
METALS.update({k: (v["url"], v["licence_id"], None if v["public_ok"] else False, v["quote"]) for k, v in THIRD.items()})
assert not set(METALS) & {*METALS_4, *METALS_5}
SOURCES.update({f"metal_{k}": dict(kind="table", licence_id=lic, url=url, status="cleared", quote=q, state=dict(phase="crystalline", form="metal"), **({} if ok is None else {"public_ok": ok})) for k, (url, lic, ok, q) in METALS.items()})
for k, v in THIRD.items():
    SOURCES[f"metal_{k}"].update(authors=v["authors"], title=v["title"], laboratory=v["laboratory"])
adapter(*(f"metal_{k}" for k in METALS))(metal)
