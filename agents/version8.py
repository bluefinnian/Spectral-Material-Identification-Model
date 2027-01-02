"""Version 8: how the newly collected sets are made to fit the corpus, and which older records change their class.

tidy(r, c, sid)   names, units and conditions of a handed-over record of version 8 (agents/handover.py calls it)
relabel(rows)     the class of older records that version 8 corrects (agents/harvest.py calls it for every source)
"""
import json, re

import numpy as np
import pandas as pd

from .harvest import DSC_FIELDS, MAX_POINTS, ROOT
from .vocab import MORE, PHASES, POLYMERS, refine

SETS = ["inorganics_6", "inorganics_7", "biology", "downloads_1230", "downloads_0101", "csiro_mir", "open_0101", "thermal_0101", "thermal_0101b", "thermal_0102", "second_sources_0102", "second_sources_0102b", "minerals_reflect_0102"]

# The same numbers as a record that is already held. Two whole sources were copies too and have no entry in data/handover_sources.json: bio_collagen_gdansk (the collagens of version 7) and ox_nio_odh (semi_nio_oxalic).
# The last two are one curve published under two names, adhesive and carbon fibre plate, so neither is kept.
COPIES = {"metal_ti2448_quench:c04006eaebdee6e9c66f", "metal_ti_ta_v_w:07d1dbb97f2f291a2d7c", "metal_ti_ta_v_w:17947a9fdb9ae27040ae", "metal_ti_ta_v_w:a71ca12423b8ff071084", "metal_ti_ta_v_w:c5d608a490f22d11f6ea", "metal_ti_ta_v_w:fed722639bee75d0fc6b", "bnt_bt_novisad:85cfc4bd4441f3276f19", "gypsum_loughborough:6647d7b4d14803da87f2", "cfrp_bridges_delaware:ad0e91f6b5eade987b2d", "cfrp_bridges_delaware:0aa597eb6bc50bdf43d3"}

# Two names for one class.
SAME = {"hematite": "iron oxide", "magnetite": "iron oxide", "magnetite / maghemite nanoparticles": "iron oxide", "lanthanum-doped ceria": "ceria"}
KINDS = {"W/g": "heat flow W/g", "mW/mg": "heat flow W/g", "heat flow, a.u.": "heat flow a.u."}

OC = "other crystalline"
Q, WAX, CLAY, HAP = "quartz", "wax or natural resin", "clay mineral / raw clay", "hydroxyapatite / calcium phosphate"
# The heritage reference set by its file names: {name in the file: (mineral or substance, class)}. Stones sold under a trade name, and minerals that come as a mixture of two, are rocks: unmapped.
_REFLECT = {
    **{n: (f"quartz ({n.lower()})", Q) for n in ("Agate", "Amethyst", "Aventurine Quartz", "Carnelian", "Chysoprase", "Citrine Quartz", "Heliotrope", "Iris Quartz", "Jasper", "Moss Agate", "Smoky Quartz", "Pink Quartz", "Vermarine", "Tigers eye", "Rutilated Quartz", "Petrified Wood", "Tourmalinated Quartz")},
    "Quartz PARA C": ("quartz", Q), "Quartz ORTO C": ("quartz", Q),
    **{n: (n.lower(), OC) for n in ("Almandine", "Analcime", "Aragonite", "Atacamite", "Beryl", "Celestine", "Cerussite", "Chabazite", "Chrysocolla", "Danburite", "Diopside", "Epidote", "Halite", "Harmotome", "Ilvaite", "Jadeite", "Labradorite", "Lepidolite", "Malachite", "Mesolite",
                                    "Muscovite", "Natrolite", "Orthoclase", "Pargasite", "Plagioclase", "Rhodochrosite", "Rhodonite", "Siderite", "Smithsonite", "Sodalite", "Staurolite", "Strontianite", "Topaz", "Vesuvianite", "Whewellite", "Zoisite", "Brushite")},
    "Amazonite": ("microcline (amazonite)", OC), "Moonstone": ("orthoclase (moonstone)", OC), "Hessonite": ("grossular (hessonite)", OC), "Aquamarine": ("beryl (aquamarine)", OC), "Emerald": ("beryl (emerald)", OC), "Fuchsite": ("muscovite (fuchsite)", OC),
    "Hedembergite": ("hedenbergite", OC), "Hiddennite": ("spodumene (hiddenite)", OC), "Kunzite": ("spodumene (kunzite)", OC), "Peridot": ("forsterite (peridot)", OC), "Zircon": ("zircon", OC), "Biotite ORTO": ("biotite", OC), "Biotite PARA": ("biotite", OC),
    "Blue Opal": ("opal", OC), "Fire Opal": ("opal", OC), "Schorl": ("schorl", OC), "Rubelite": ("elbaite (rubellite)", OC), "Verdelite": ("elbaite (verdelite)", OC), "Brown Uvite": ("uvite", OC), "Uvite black": ("uvite", OC), "Brown dravite": ("dravite", OC), "Green dravite": ("dravite", OC),
    "Green elbaite": ("elbaite", OC), "Elabite orange": ("elbaite", OC), "Elbaite orange": ("elbaite", OC), "Elbaite pink": ("elbaite", OC), "Rossmanite": ("rossmanite", OC), "Tsilaisite": ("tsilaisite", OC),
    "Blue Apatite": ("apatite", HAP), "Green Apatite": ("apatite", HAP), "Apatite": ("apatite", HAP), "Calcite": ("calcite", "calcite"), "Corundum": ("corundum", "alumina"), "Ruby": ("corundum (ruby)", "alumina"), "Sapphire": ("corundum (sapphire)", "alumina"),
    "Diamond": ("diamond", "diamond"), "Gypsum": ("gypsum", "gypsum"), "Hematite": ("hematite", "iron oxide"), "Iolite": ("cordierite (iolite)", "cordierite"), "Kaolinite": ("kaolinite", CLAY),
    "Animal glue": ("animal glue", "collagen or gelatin"), "Horn": ("horn", "keratin (wool, hair, feather)"), "Paraloid B72": ("Paraloid B-72", "other polymer"),
    "Beeswax": ("beeswax", WAX), "Candelilla": ("candelilla wax", WAX), "Carnauba": ("carnauba wax", WAX), "Montana": ("montan wax", WAX), "Copal": ("copal", WAX), "Dammar": ("dammar", WAX), "Shella": ("shellac", WAX)}
# Names of the sediment library (Toffolo) that have a class. Heated clay, mixed clay, charcoal, amber, paraffin, humic acid and obsidian stay unmapped, as in version 7.
_TOFFOLO = {
    **{n: OC for n in ("Anhydrite", "Aragonite", "Barite", "Biotite", "Bobierrite", "Brushite", "Crandallite", "Cristobalite", "Dolomite", "Jahnsite", "Leucophosphite", "Limonite", "Magnesium sulfate eptahydrate", "Moganite", "Montgomeryite", "Muscovite", "Opal", "Potassium nitrate", "Potassium sulfate",
                       "Purpurite", "Richellite", "Serpentine", "Sodium nitrate", "Sudoite", "Taranakite", "Tridymite", "Variscite", "Vivianite", "Wavellite", "Weddellite", "Whewellite", "Whitlockite")},
    "Bassanite": "calcium sulfate hemihydrate", "Gypsum": "gypsum", "Calcite spar": "calcite", "Quartz alpha": Q, "Flint": Q, "Goethite": "iron oxide", "Hematite": "iron oxide", "Kaolinite": CLAY, "Illite-smectite mixed layer": CLAY, "Montmorillonite Ca-rich Arumpo bentonite": CLAY, "Montmorillonite Na-rich": CLAY,
    "Carbonate hydroxyapatite": HAP, "Fluorapatite": HAP, "Fluoridated carbonate hydroxyapatite": HAP, "Beeswax": WAX, "Carnauba wax": WAX, "Copal": WAX, "Pine tar": WAX, "Lanolin": WAX, "Bone modern": "bone, tooth or antler", "Cellulose": "cellulose", "Chitin": "chitin or chitosan",
    "Collagen fresh": "collagen or gelatin", "Keratin": "keratin (wool, hair, feather)", "Wood": "wood", "Epoxy": "epoxy", "Polyester": "other polymer"}
# {source: [(pattern on the source's name, class)]}
_BY_NAME = {
    "geo_reference_wu": [(r"^L-cystine", "amino acid or peptide"), (r"^aluminium hydroxide", "aluminium hydroxide"), (r"^fayalite", "fayalite"), (r"^glassy carbon", "glassy carbon"), (r"^pyrite", "pyrite"), (r"^sulfur", "sulfur")],
    "sioc_fibre_kansas": [(r"fibre, pyrolysed at 800", "SiOC"), (r"^polyacrylic acid$", "other polymer")],
    "graphite_intercalated_liberec": [(r"^expandable graphite", "expandable graphite")],
    "bnt_bt_novisad": [(r"^bismuth sodium titanate( with [24] % barium titanate)?$", "bismuth sodium titanate")],  # with 6 % and more the strongest line is elsewhere: a second phase
    "serpentine_kii": [(r"^serpentine", OC)], "serpentine_swir": [(r"^serpentine", OC)], "y2ti2o7_nims": [(r"^yttrium titanate", OC)], "zeolite13x_imperial": [(r"^zeolite 13X", OC)]}


def reflect_name(n):
    """(substance, class, how the spectrum was written, specimen) of one file name of the heritage set."""
    s = re.sub(r"\.+(\d\.+)?dpt$|\.\d$", "", n)
    how = "ATR" if re.search(r"\bATR\b", s) else "KKT" if "KKT" in s else "log refl" if re.search("log refl", s, re.I) else "reflection"
    core = re.sub(r"\s*\b(ATR|KKT|log refl|refl|REFL|ER)\b\s*", " ", s).strip()
    hit = max((k for k in _REFLECT if re.match(re.escape(k) + r"(?![a-z])", core) or k == "Shella" and core.startswith(k)), key=len, default=None)
    return *(_REFLECT[hit] if hit else (core.replace("_", " "), "unmapped")), how, "Shellac" if core.startswith("Shella") else core


# These only say what kind of instrument it was, so two laboratories that both wrote it share nothing.
KIND_ONLY = {"powder diffractometer", "thermogravimetric analyser", "DSC", "TGA", "FTIR", "FTIR, ATR", "Raman", "Raman microscope", "Rigaku diffractometer"}


def tidy(r, c, sid):
    """Changes r and returns its conditions. The class may still be one of SAME."""
    if r["instrument"] in KIND_ONLY:
        r["instrument"] += ", model not stated"
    elif r["instrument"] == "Renishaw inVia" and sid.endswith("_zut") or sid == "mxene_zut_szczecin" and r["instrument"] == "Renishaw inVia":
        r["instrument"] = "Renishaw inVia, West Pomeranian University of Technology"  # os_gorzsas has the same model at another university
    raw = r["material_raw"]
    if sid == "minerals_reflect":
        name, r["material_label"], how, specimen = reflect_name(raw)
        r["material_raw"], r["sample_id"] = name, f"{sid}/{specimen}"  # ATR, reflection and the computed absorbance of one piece are one sample
        c |= {"mode": "ATR" if how == "ATR" else "reflection", "geometry": "contact" if how == "ATR" else "external reflection", "original_name": raw}
        r["value_kind"] = "reflectance, scale as exported" if how == "reflection" and c["stored_as"] != "absorbance" else {"ATR": "absorbance", "KKT": "absorbance, computed from reflectance (Kramers-Kronig)"}.get(how, "absorbance, -log reflectance")
    elif sid == "sediment_toffolo":
        r["material_label"] = _TOFFOLO.get(raw, "unmapped")
    elif sid == "csiro_mir":
        r["material_label"] = {"gypsum": "gypsum", "bassanite": "calcium sulfate hemihydrate", "pyrite": "pyrite", "fayalite": "fayalite", "gibbsite": "aluminium hydroxide", "hausmannite": "hausmannite", "sulfur": "sulfur", "eskolaite": "chromium oxide"}.get(raw, r["material_label"])
    elif r["material_label"] == "unmapped" and sid in _BY_NAME:
        r["material_label"] = next((k for rx, k in _BY_NAME[sid] if re.search(rx, raw)), "unmapped")
    r["material_label"] = SAME.get(r["material_label"], r["material_label"])
    if r["material_label"] == OC:
        r["material_label"] = refine(raw, OC) or refine(raw.capitalize(), OC) or OC
    if r["material_label"] == OC:
        r["material_family"] = "crystalline"
        r["phase"] = r["phase"] or "crystal"
    elif r["material_label"] == "unmapped" and r["material_family"] in ("ash", "clay", "cement"):
        r["material_family"] = "inorganic"
    r["value_kind"] = KINDS.get(r["value_kind"], r["value_kind"])
    if str(r["label_basis"]).startswith("stated only"):
        c["label_note"], r["label_basis"] = r["label_basis"], "known_material"
    if str(c.get("wavelength_assumed") or "").startswith("Cu K-alpha;"):
        c["wavelength_assumed"], c["wavelength_basis"] = "Cu K-alpha", "line positions fit it"
    if sid == "clay_activation_bath" and r["measurement_type"] == "xrd":
        c["wavelength_A"] = 1.5406  # the deposit's readme: monochromatic copper K-alpha 1
    if r["measurement_type"] == "dsc":
        says = str(c.get("exotherm") or "")
        if not c.get("exotherm_direction"):
            c["exotherm_direction"] = None if re.match(r"not stated|up \(not stated|$", says) else says.split()[0].strip(",")
        assert c["exotherm_direction"] in ("up", "down", None), says
        seg = str(c.get("segment") or "")
        if m := re.match(r"(heating|cooling) (\d)", seg):
            c["segment_note"], c["segment"], c["read_from_heat"] = seg, m[1], int(m[2]) if m[1] == "heating" else None
        elif seg == "last heating":
            c["segment_note"], c["segment"] = seg, "heating"
        c = {**dict.fromkeys(DSC_FIELDS), **c}
    if r["temperature_C"] is None and r["measurement_type"] not in ("dsc", "tga"):
        t = c.get("temperature_C") if c.get("temperature_C") is not None else c["temperature_K"] - 273.15 if c.get("temperature_K") is not None else None
        r["temperature_C"] = None if t is None else float(t)
    k = -(-len(r["axis"]) // MAX_POINTS)
    if k > 1:
        r["n_points_raw"] = max(r["n_points_raw"] or 0, len(r["axis"]))
        r["axis"], r["values"] = np.asarray(r["axis"])[::k], np.asarray(r["values"])[::k]
    return c


# ---- older records ----
_w = pd.read_csv(ROOT / "data/relabel_version8.csv")  # record_id, new_label, reason
OLDER = dict(zip(_w.record_id, _w.new_label))


NEW_CLASSES = set(pd.read_csv(ROOT / "data/classes.csv").query("`from` == 'version 8' or family.str.startswith('biological')", engine="python").iloc[:, 0])


def relabel(rows):
    rows[:] = [r for r in rows if r["record_id"] not in COPIES]
    for r in rows:
        if r["source_id"] == "xrf_infraart" and r["material_label"] in NEW_CLASSES:  # elements in a paint layer: X-ray fluorescence doesn't see the binder
            r["material_label"] = r["material_family"] = "pigment or paint"
        if new := OLDER.get(r["record_id"]):
            r["material_label"] = new
            r["material_family"] = MORE.get(new) or ("polymer" if new in POLYMERS else "crystalline" if new in PHASES else "unmapped")
