"""Biological molecules and materials for corpus version 8: proteins, amino acids, sugars, starch, plant gums, chitin, lipids, nucleic acids, waxes, silk, bone, pollen.

Twenty-five sources and a set of metabolite mass spectra. Each keeps the exact substance in material_raw; the class is the biochemical group, because few substances have two laboratories.
Left out on purpose: bands traced by hand, spectra of mixtures with live cells, patients' samples, spectra shorter than one band, an ellagic acid file without ellagic acid's bands, curves whose columns the deposit does not explain.
ramanbiolib's spectra were read off published figures by its authors (its own word: "digitized"); the file is ODbL, so it may train but is never shared.
usage: python -m agents.biology build | handover <work folder with lic/ and raw/> <folder of the full last corpus> <target folder>
       data/raw/<source>/ holds the deposit's files, with archives unpacked beside them
"""
import io, json, re, shutil, struct, sys, zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from . import handover as _         # first: it checks the registry before the soft materials and this module add to it
from .harvest import OUT, RAW, ROOT, adapter, build
from .registry import SOURCES
from .soft_materials import CLASSES, SOFT, doi, percent, put, sp

MOLECULE, MATERIAL = "biological molecule", "biological material"
PROTEIN, AMINO, SUGAR, STARCH, CHITIN = "protein", "amino acid or peptide", "sugar", "starch or glycogen", "chitin or chitosan"
GUM, LIPID, NUCLEIC, OTHER, BONE, POLLEN = "plant gum, pectin or alginate", "fat, oil or fatty acid", "DNA, RNA or nucleobase", "other biomolecule", "bone, tooth or antler", "pollen or spores"
ALGAE = "seaweed or algae"
COLLAGEN, KERATIN, SILK, WAX, CELLULOSE = "collagen or gelatin", "keratin (wool, hair, feather)", "silk", "wax or natural resin", "cellulose"
_NOT = r"^(?!.*(fibre|composite|blend|\bink\b|paint|plastic|film with|burnt|coated))"
# class: (family, pattern that finds it among names already held). First match wins, so narrow names come before wide ones.
NEW = {
    CHITIN: (MATERIAL, r"\bchitin|\bchitosan"),
    BONE: (MATERIAL, _NOT + r"(?=.*(\bbones?\b|\bantlers?\b|\bteeth\b|\btooth\b|\benamel, tooth|\bdentine?\b|\bivory\b))(?!.*(glue|black|char|vitreous|synthetic|imitation|burnt|calcite))"),
    ALGAE: (MATERIAL, r"\balgae\b|\bseaweed\b|\bkelp\b"),
    POLLEN: (MATERIAL, r"\bpollen\b|\bspores?\b"),
    STARCH: (MOLECULE, _NOT + r"(?=.*(\bstarch\b|cornstarch|\bamylose\b|\bamylopectin\b|\bglycogen\b))(?!.*(thermoplastic|acetate|\bPLA\b|\bPBAT\b))"),
    GUM: (MOLECULE, r"\balginate\b|\balgin(ic acid)?\b|\bpectin\b|\b(gum arabic|arabic gum|acacia gum|gum tragacanth|tragacanth|guar gum|xanthan|locust bean gum|cherry gum|carrageenan|\bagar(ose)?\b)\b|\bmucilage\b"),
    SUGAR: (MOLECULE, r"\b(D-|L-|α-|β-|alpha-|beta-)?(glucose|dextrose|galactose|mannose|xylose|arabinose|ribose|fructose|fucose|rhamnose|sucrose|saccharose|lactose|maltose|trehalose|raffinose|glucosamine|galactosamine|cellobiose|glucuronic acid|sorbitol|mannitol|xylitol)\b(?!.*(phosphate|acetate|stearate))"),
    AMINO: (MOLECULE, r"\b(L-|D-|DL-)?(alanine|arginine|asparagine|aspartic acid|cysteine|cystine|glutamic acid|glutamine|glycine|histidine|isoleucine|leucine|lysine|methionine|phenylalanine|proline|serine|threonine|tryptophan|tyrosine|valine|glutathione|taurine)\b"),
    NUCLEIC: (MOLECULE, r"\b(DNA|RNA|adenine|cytosine|guanine|thymine|uracil|adenosine|guanosine|cytidine|uridine|thymidine|xanthine|hypoxanthine|dihydrouracil)\b"),
    PROTEIN: (MOLECULE, r"^(?!.*tempera)(?=.*\bprotein (soy|veg) powder)|\b(albumin|casein|caseinate|zein|gluten|lysozyme|h(a)?emoglobin|myoglobin|insulin|whey protein|soy protein|egg (white|glair)|myofibrillar protein|sericin|ferritin|trypsin)\b"),
    LIPID: (MOLECULE, r"\b(linoleic|oleic|stearic|palmitic|lauric|myristic|arachidic|linolenic) acid\b|\b(olive|linseed|sunflower|rapeseed|canola|soybean|palm|coconut|walnut|poppy(seed)?|safflower|hemp(seed)?|peanut|corn|sesame|castor|tung|fish) oil\b(?!.*(paint|after|\bin\b|pigment|varnish|lead|epoxid|alkyd|polym))|\btri(stearin|olein|palmitin|laurin)\b|\bcholesterol\b"),
    OTHER: (MOLECULE, r"\b(citric acid|malic acid|ascorbic acid|riboflavin|quercetin|ellagic acid|theobromine|urea|uric acid|melanin|beta-carotene|β-carotene|orotic acid|naringenin|tannic acid|purine)\b"),
}
CLASSES.update(NEW)


# Miller's library: one "chitin" shows the carotenoid of a coloured shell, two match no chitin, and one "myofibrillar protein" is mostly fat.
DOUBTFUL = {"miller_2022:4178a2d76e641c2bb60f", "miller_2022:34964bd170cf6b10f86b", "miller_2022:ba76bd77aa22083e8aba", "miller_2022:39e932084fb699da9dff"}


def relabel(held):
    """Records of the last version that lie in a collecting class although their name is biological. held: record_id, source_id, material_raw, material_label, material_family, measurement_type."""
    held = held[held.material_label.isin(["other polymer", "unmapped", "pigment or paint", "other crystalline"]) & ~held.measurement_type.isin(["xrf"]) & ~held.record_id.isin(DOUBTFUL)].reset_index(drop=True)
    name = held.material_raw.astype(str).str.replace("_", " ")
    free = ~name.str.contains(r"BHVO| in |tempera|\[CN[\d.]*[1-9]")  # basalt mixtures, paints, starch with an unexplained additive
    out = []
    has = lambda pat: name.map(lambda n: bool(re.search(pat, n, re.I)))
    for cls, (fam, pat) in {**NEW, KERATIN: ("animal fibre and hide", r"\bfur\b")}.items():
        hit = free & has(pat)
        free &= ~hit
        out.append(held[hit].assign(proposed_label=cls, proposed_family=fam))
    return pd.concat(out, ignore_index=True)

ODBL = dict(lic="ODbL-1.0", public_ok=False, paper="10.1016/j.chemolab.2025.105476")
SETS = {
    "bio_ramanbiolib": doi("10.1016/j.chemolab.2025.105476", **ODBL) | dict(url="https://github.com/mteranm/ramanbiolib"),
    "bio_chiral_raman": doi("10.6084/m9.figshare.31287922"),
    "bio_collagen_gdansk": doi("10.34808/jwbd-w837", lic="CC0-1.0"),
    "bio_gelatin_alginate_4tu": doi("10.4121/5e6597b4-a7f8-4044-9c6d-6263688faa31"),
    "bio_bc_alginate_gelatin": doi("10.6084/m9.figshare.21725303"),
    "bio_opuntia": doi("10.6084/m9.figshare.29508983"),
    "bio_starch_film": doi("10.5281/zenodo.25761759"),
    "bio_beet_protein": doi("10.5281/zenodo.17202055"),
    "bio_spidroin": doi("10.5281/zenodo.18335068", paper="10.1002/adfm.78904"),
    "bio_silk_hydrogel": doi("10.5281/zenodo.7921117"),
    "bio_wax": doi("10.5281/zenodo.18458747"),
    "bio_plant_exudates": doi("10.5281/zenodo.5484203", paper="10.1073/pnas.2116021119"),
    "bio_enamel": doi("10.5281/zenodo.12626814", paper="10.1038/s41597-024-03725-y"),
    "bio_bone_antler": doi("10.5281/zenodo.16108826"),
    "bio_bone_raman": doi("10.5281/zenodo.20157093", paper="10.1016/j.bone.2026.117989"),
    "bio_pollen_spores": doi("10.5061/dryad.f4v0s", lic="CC0-1.0", paper="10.1371/journal.pone.0124240"),
    "bio_pollen_multi": doi("10.5281/zenodo.5013544", lic="CC0-1.0"),
    "bio_chitin_laccase": doi("10.5281/zenodo.15012049"),
    "bio_lipid_standards": doi("10.5281/zenodo.6592243"),
    "bio_pha_lemon": doi("10.5281/zenodo.20066096", paper="10.3390/polym18030340"),
    "bio_feather": doi("10.5281/zenodo.8161216"),
    "bio_oils_raman": doi("10.5281/zenodo.15279321"),
    "bio_olive": doi("10.5281/zenodo.14651816"),
    "bio_quercetin": doi("10.5281/zenodo.8146510", paper="10.1021/acs.cgd.3c00584"),
    "bio_nairdb": doi("10.1093/nar/gkae885", lic="other-research-only", public_ok=False) | dict(url="https://nairdb.genesilico.pl/"),
}
LAB = {
    "bio_ramanbiolib": "17 published papers, one laboratory each; the paper of a record is in its conditions", "bio_chiral_raman": "not stated in the record", "bio_collagen_gdansk": "Gdansk University of Technology",
    "bio_gelatin_alginate_4tu": "Le Mans University", "bio_bc_alginate_gelatin": "not stated in the record", "bio_opuntia": "University of Science and Technology of Oran", "bio_starch_film": "Sylhet Agricultural University",
    "bio_beet_protein": "Ege University", "bio_spidroin": "not stated in the record", "bio_silk_hydrogel": "not stated in the record", "bio_wax": "Technische Universität Berlin", "bio_plant_exudates": "MNHN, CNRS and Flinders University",
    "bio_enamel": "CNRS and CENIEH", "bio_bone_antler": "not stated in the record", "bio_bone_raman": "CNR-IRGB, Milan", "bio_pollen_spores": "Norwegian University of Life Sciences", "bio_pollen_multi": "Norwegian University of Life Sciences",
    "bio_chitin_laccase": "not stated in the record", "bio_lipid_standards": "QIMR Berghofer", "bio_pha_lemon": "CETEC, Murcia", "bio_feather": "University College Cork",
    "bio_oils_raman": "not stated in the record", "bio_olive": "University of Granada", "bio_quercetin": "Politecnico di Torino, Leeds and GSK", "bio_nairdb": "SOLEIL synchrotron"}
SAME_LAB = [("bio_pollen_spores", "bio_pollen_multi")]
SOFT.update(SETS)
SOURCES.update(SETS)


def found(sid, pattern):
    return [p for p in sorted((RAW / sid).rglob("*")) if p.is_file() and "__MACOSX" not in str(p) and not p.name.startswith("._") and re.search(pattern, str(p.relative_to(RAW / sid)), re.I)]


def two(text):
    """The first two columns of the lines made of numbers. OMNIC writes its first point as zero; that one is dropped."""
    out = []
    for line in text.splitlines():
        try:
            v = [float(c) for c in re.split(r"[,;\s]+", line.strip()) if c]
        except ValueError:
            continue
        if len(v) >= 2:
            out.append(v[:2])
    x, y = np.array(out).T
    keep = np.cumsum(y != 0) > 0
    return x[keep], y[keep]


def cols(m, i, j):
    a = m.iloc[:, [i, j]].apply(pd.to_numeric, errors="coerce").dropna().to_numpy(float)
    return a[:, 0], a[:, 1]


def spa(b):
    """(wavenumber, values, unit) of a Nicolet OMNIC file: a directory of 16-byte entries at byte 304."""
    head = at = None
    for i in range(304, 304 + 16 * struct.unpack_from("<H", b, 294)[0], 16):
        key, off, size = struct.unpack_from("<HII", b, i)
        head, at = off if key == 2 else head, (off, size) if key == 3 else at
    n, unit = struct.unpack_from("<I", b, head + 4)[0], b[head + 12]
    x0, x1 = struct.unpack_from("<ff", b, head + 16)
    assert n * 4 == at[1]
    return np.linspace(x0, x1, n), np.frombuffer(b, "<f4", n, at[0]).astype(float), {17: "absorbance", 16: "transmittance %"}.get(unit, f"unit {unit}")


def spc(b):
    """(x, values) of a one-spectrum GRAMS file, new format, values stored as 32-bit floats or scaled integers."""
    assert b[1] == 0x4B and not b[0] & 0x80, "x values of their own are not handled"
    n, x0, x1, subs = struct.unpack_from("<IddI", b, 4)
    assert subs == 1
    e = struct.unpack_from("<b", b, 512 + 1)[0]
    y = np.frombuffer(b, "<f4", n, 544).astype(float) if e == -128 else np.frombuffer(b, "<i4", n, 544) * 2.0 ** (e - 32)
    return np.linspace(x0, x1, n), y


# ---------------------------------------------------------------- libraries of molecules
KIND = [("AminoAcids|Peptides", AMINO), ("NucleicAcids", NUCLEIC), ("Hormones$", OTHER), ("Proteins", PROTEIN), ("Lipids", LIPID), ("Saccharides", SUGAR), ("Pigments|Metabolites|Vitamins", OTHER)]
ALONE = {"collagen": COLLAGEN, "keratin": KERATIN, "cellulose": CELLULOSE, "chitin": CHITIN, "amylose": STARCH, "amylopectin": STARCH, "glycogen": STARCH, "glycerol": OTHER, "insulin": PROTEIN,
         "xylanase": None}  # the three enzyme preparations show the bands of starch, not of protein


@adapter("bio_ramanbiolib")
def _(s):
    meta = pd.read_csv(found(s.sid, r"metadata_db\.csv$")[0])
    data = pd.read_csv(found(s.sid, r"raman_spectra_db\.csv$")[0]).set_index("id")
    for r in meta.itertuples():
        name = r.component.replace("ﬂ", "fl").replace("- ", "-")
        cls = ALONE[name] if name in ALONE else next(c for rx, c in KIND if re.search(rx, r.type))
        cond = dict(laser=r.laser_wavelength, technique=r.raman_technique, points_from="read off the published figure by ramanbiolib's authors", supplier=r.sample_source, laboratory=r.reference)
        put(s, cls, name, "raman", json.loads(data.wavenumbers[r.id]), json.loads(data.intensity[r.id]), instrument=str(r.raman_system), sample=f"{r.id}", raw_file=f"raman_spectra_db.csv#{r.id}",
            family=MOLECULE, cond={k: v for k, v in cond.items() if str(v) != "nan"}, prep=None if str(r.sample_preparation) == "nan" else r.sample_preparation)


@adapter("bio_chiral_raman")
def _(s):
    full = {"Ala": ("alanine", AMINO), "Glu": ("glutamic acid", AMINO), "Tyr": ("tyrosine", AMINO), "Glc": ("glucose", SUGAR)}
    for f in found(s.sid, r"/[DL]-(Ala|Glu|Tyr|Glc)-\d+mW/[^/]*csv$"):  # the other folders hold soil mixtures and irradiated samples
        hand, code, mw = f.parent.name.split("-")
        put(s, full[code][1], f"{hand}-{full[code][0]}", "raman", *two(f.read_text()), instrument="not stated", sample=f"{hand}-{code}", raw_file=f.name, form="powder", cond=dict(laser_power=mw))


def nairdb(t):
    """(name, x, absorbance, conditions) of one experiment page of NAIRDB. The curve stands in the page's script."""
    word = re.sub(r"\s+", " ", re.sub(r"&[a-z]+;?|<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", "", t)))
    word = word[word.index(" Experiment Name "):]
    part = lambda a, b: (re.search(rf" {a} (.*?) {b} ", word) or ["", ""])[1].strip()
    x, y = (json.loads(re.search(rf"(?s)var {v} = (\[.*?\])", t)[1]) for v in ("wl", "abs"))
    cond = dict(kind=part("Type", "Subtype"), strands=part("Subtype", "Low Wavenumber"), solvent=part("Solvent", "Solvent Comment"), state=part("Solvent Comment", "Added Salt"), salt=part("Added Salt", "Mol. Weight"),
                structure=part("Expected Structure", "Reference"), reference=" ".join(re.findall(r"10\.\d{4,}/\S+", part("Reference", "Machine"))))
    return part("Experiment Name", "Type"), np.array(x, float), np.array(y, float), {k: v for k, v in cond.items() if v}


@adapter("bio_nairdb")
def _(s):
    for f in found(s.sid, r"^p_[^/]*html$"):
        name, x, y, cond = nairdb(f.read_text(errors="replace"))
        put(s, NUCLEIC, f"{cond['kind']} {name}", "infrared", x, y, instrument="infrared spectrometer, SOLEIL", sample=name, raw_file=f.name, form="film at a set humidity" if cond.get("state", "").startswith("RH") else "solution", cond=cond)


# ---------------------------------------------------------------- proteins
@adapter("bio_collagen_gdansk")
def _(s):
    for f in found(s.sid, r"\.dpt$"):
        code = f.name.split(".")[0]
        if re.fullmatch(r"\d[ZK]|K\d", code) and code != "3K":  # 3K and the CS, N and flame-retardant files do not look like collagen
            put(s, COLLAGEN, "collagen or gelatin, animal tendon, skin or fish", "infrared", *two(f.read_text()), instrument="Bruker FTIR, ATR", sample=code, raw_file=f.name, cond=dict(mode="ATR", note="the deposit does not explain its sample codes"))


RAW_4TU = {"Gelatin.dpt": (COLLAGEN, "gelatin"), "Sodium Alginate.dat": (GUM, "sodium alginate")}


@adapter("bio_gelatin_alginate_4tu")
def _(s):
    for name, (cls, raw) in RAW_4TU.items():
        t = found(s.sid, re.escape(name) + "$")[0].read_text()
        if name.endswith("dat"):
            line = next(i for i, v in enumerate(t.split("\n")) if v.startswith("#c"))
            rows = t.split("\n")
            x = np.array(rows[line].split()[1:], float)
            y = np.array(" ".join(rows[line + 1:]).split(), float)[-len(x):]
        else:
            x, y = two(t)
        put(s, cls, raw, "infrared", x, percent(100 * y), instrument="Bruker Vertex 70V, ATR", sample=raw, raw_file=name, form="powder", cond=dict(mode="ATR", converted_from="transmittance"))


@adapter("bio_bc_alginate_gelatin")
def _(s):
    is_ = {"BC": (CELLULOSE, "bacterial cellulose", "bacterial cellulose"), "SA": (GUM, "sodium alginate", "sodium alginate"), "CA": (GUM, "calcium alginate", "calcium alginate"), "G": (COLLAGEN, "gelatin", "gelatin")}
    for code, (cls, raw, folder) in is_.items():
        f = found(s.sid, rf"FTIR.*/{code}\.csv$")[0]
        put(s, cls, raw, "infrared", *two(f.read_text()), instrument="Nicolet FTIR", sample=code, raw_file=f.name)
        f = found(s.sid, rf"XRD.*/{code}\.txt$")[0]
        put(s, cls, raw, "xrd", *two(f.read_text()), instrument="PANalytical X'Pert, PW3050", sample=code, raw_file=f.name, cond=dict(diffraction_type="powder", radiation="Cu Ka", wavelength_A=1.5406))
        f = found(s.sid, rf"TGA.*/{folder}/TG-DTG\.xlsx$")[0]
        put(s, cls, raw, "tga", *cols(pd.read_excel(f, header=None), 0, 1), instrument="not stated", sample=code, raw_file=f"{folder}/{f.name}")


@adapter("bio_beet_protein")
def _(s):
    f = found(s.sid, r"FTIR.*xlsx$")[0]
    m = pd.read_excel(f, sheet_name="FTIR", header=None)
    how = {"AIP": "alkaline extraction", "U+AIP": "ultrasound, then alkaline extraction", "E+AIP": "enzyme, then alkaline extraction", "UE+AIP": "ultrasound and enzyme, then alkaline extraction"}
    x = 4000.0 - np.arange(len(m) - 1)
    assert all(str(int(v)).rstrip("0").startswith(str(int(w)).rstrip("0")) for v, w in zip(m.iloc[1:, 0], x))  # the sheet lost its decimal points
    for j in range(1, m.shape[1]):
        code, last, y = str(m.iloc[0, j]), 99.0, []
        for v in m.iloc[1:, j]:
            digits = float("0." + str(int(v)))
            last = min((digits * 10, digits * 100, digits * 1000), key=lambda q: abs(q - last))
            y.append(last)
        assert np.abs(np.diff(y)).max() < 3
        put(s, PROTEIN, "sugar beet leaf protein", "infrared", x, percent(y), instrument="not stated", sample=code, raw_file=f"{f.name}#{code}", form="powder", prep=how[code],
            cond=dict(converted_from="percent transmittance", note="decimal points lost in the sheet, put back from the neighbouring points"))


SPIDROIN = "recombinant spider silk protein"


@adapter("bio_spidroin")
def _(s):
    f = found(s.sid, r"Raman\.xlsx$")[0]
    m = pd.read_excel(f, header=None)
    for j in range(0, m.shape[1], 4):
        for k in (1, 2):
            if j + k < m.shape[1] and str(m.iloc[1, j + k]) != "nan":
                put(s, SILK, f"{SPIDROIN} {m.iloc[0, j + 1]}, pulled fibre", "raman", *cols(m, j, j + k), instrument="not stated", sample=f"{m.iloc[0, j + 1]} {m.iloc[1, j + k]} h", raw_file=f"{f.name}#{j + k}", form="fibre", prep=f"pulled from a dope aged {m.iloc[1, j + k]} h")
    f = found(s.sid, r"FTIR\.xlsx$")[0]
    m, name = pd.read_excel(f, sheet_name="FTIR_dope", header=None), None
    for j in range(1, m.shape[1]):
        name = m.iloc[0, j] if str(m.iloc[0, j]) != "nan" and m.iloc[0, j] != "Variant" else name
        if str(m.iloc[2, j]) == "0":  # fresh dope only; the others follow the same sample as it ages
            put(s, PROTEIN, f"{SPIDROIN} {name}, in solution", "infrared", *cols(m, 0, j), instrument="not stated", sample=f"{name} dope", raw_file=f"{f.name}#dope#{j}", form="solution", solvent="water (buffer)", cond=dict(concentration="300 to 450 mg/mL"))


@adapter("bio_silk_hydrogel")
def _(s):
    for f in found(s.sid, r"10% FBS/Day 0/Untreated/C \([789]\)\.SPA$"):  # the other gels give almost no signal
        x, y, unit = spa(f.read_bytes())
        put(s, SILK, "silk fibroin hydrogel", "infrared", x, y if unit == "absorbance" else percent(y), instrument="Thermo Nicolet iS5", sample=f"{f.parts[-4]} {f.stem}", raw_file=f.name, form="gel", prep="gelled, no cells or enzyme", cond=dict(scans=64))


@adapter("bio_feather")
def _(s):
    for f in found(s.sid, r"(gallus|egret)_(untreated|200|250)_\d+_\d+\.sp$"):
        bird, heat, piece, n = re.search(r"TS_(\w+?_\w+?)_(untreated|200|250)_(\d+)_(\d+)", f.name).groups()
        x, y, _ = sp(f.read_bytes())  # percent transmittance
        name = {"black_gallus": "black chicken feather", "white_egret": "white egret feather"}[bird]
        put(s, KERATIN if heat != "250" else None, name + ("" if heat == "untreated" else f", heated at {heat} C"), "infrared", x, percent(y), instrument="PerkinElmer Frontier, diamond ATR", sample=f"{bird} {heat} {piece}", raw_file=f.name,
            family="animal fibre and hide", prep=None if heat == "untreated" else f"heated at {heat} C", cond=dict(mode="ATR", scans=10, note="baseline corrected by the authors"))


# ---------------------------------------------------------------- sugars' polymers
@adapter("bio_opuntia")
def _(s):
    f = found(s.sid, r"xlsx$")[0]
    is_ = {"M1": (GUM, "prickly pear mucilage"), "M2": (GUM, "prickly pear mucilage"), "P1": (GUM, "prickly pear pectin"), "P2": (GUM, "prickly pear pectin"), "HEMICELL": ("hemicellulose", "prickly pear hemicellulose"), "CELLULOSE": (CELLULOSE, "prickly pear cellulose"),
           "BRUT": (None, "prickly pear cladode, untreated")}
    for sheet, m in pd.read_excel(f, sheet_name=None, header=None).items():
        cls, raw = is_[sheet]
        put(s, cls, raw, "infrared", *(lambda x, y: (x, percent(100 * y)))(*cols(m, 0, 1)), instrument="Thermo Nicolet iS50, diamond ATR", sample=sheet, raw_file=f"{f.name}#{sheet}", family=MATERIAL, cond=dict(mode="ATR", scans=32, resolution_cm1=4, converted_from="transmittance"))


@adapter("bio_starch_film")
def _(s):
    get = lambda n: pd.read_csv(found(s.sid, n)[0])
    a = dict(instrument="see README of the deposit")
    for n, cls, raw in (("1_FTIR_corm_starch.csv", STARCH, "banana corm starch"), ("2_FTIR_glycerol.csv", OTHER, "glycerol")):
        d = get(n)
        put(s, cls, raw, "infrared", d.iloc[:, 0], d.iloc[:, 1], sample=raw, raw_file=n, cond=dict(mode="ATR"), **a)
    film = dict(sample="CS", form="film", prep="cast with glycerol as plasticiser", **a)
    d = get("3_FTIR_CS.csv")
    put(s, STARCH, "banana corm starch film with glycerol", "infrared", d.iloc[:, 0], d.iloc[:, 1], raw_file="3_FTIR_CS.csv", cond=dict(mode="ATR"), **film)
    d = get("1_XRD_CS.csv")
    put(s, STARCH, "banana corm starch film with glycerol", "xrd", d.iloc[:, 0], d.iloc[:, 1], raw_file="1_XRD_CS.csv", cond=dict(diffraction_type="powder", radiation="Cu Ka", wavelength_A=1.5406), **film)
    d = get("1_TGA_CS.csv")
    put(s, STARCH, "banana corm starch film with glycerol", "tga", d.Temperature_C, d.iloc[:, 3], raw_file="1_TGA_CS.csv", cond=dict(atmosphere="nitrogen", heating_rate_K_min=10), **film)


@adapter("bio_chitin_laccase")
def _(s):
    f = found(s.sid, r"^Chit\.dpt$")[0]
    x, y = two(f.read_text())
    put(s, CHITIN, "chitin membrane", "infrared", x[x <= 4000], y[x <= 4000], instrument="Bruker FTIR", sample="Chit", raw_file=f.name, form="film")


@adapter("bio_plant_exudates")
def _(s):
    for f in found(s.sid, r"FTIR/.*\.csv$"):
        plant = re.search(r"acacia|xanth|callitris|eucal", f.name, re.I)[0].lower()
        cls, raw = {"acacia": (GUM, "acacia gum"), "xanth": (WAX, "Xanthorrhoea (grass tree) resin"), "callitris": (WAX, "Callitris (sandarac) resin"), "eucal": (None, "kino, the tannin exudate of a gum tree")}[plant]
        put(s, cls, raw, "infrared", *two(f.read_text()), instrument="Thermo Nicolet, OMNIC", sample=f.stem, raw_file=f.name, family=MATERIAL, cond=dict(note="fresh or herbarium exudate"))


# ---------------------------------------------------------------- lipids and waxes
WAXES = {"BW": "beeswax", "CL": "candelilla wax", "CR": "carnauba wax", "RB": "rice bran wax", "SF": "sunflower wax"}


@adapter("bio_wax")
def _(s):
    f = found(s.sid, r"^FTIR\.xlsx$")[0]
    m = pd.read_excel(f, sheet_name="Averaged spectra", header=None)
    for j in range(1, m.shape[1]):
        code = str(m.iloc[0, j])
        put(s, WAX, WAXES[code[:2]], "infrared", *cols(m.iloc[1:], 0, j), instrument="not stated", sample=code.split()[0], raw_file=f"{f.name}#{code}", cond=dict(note="average of repeats, by the authors"))
    f = found(s.sid, r"^DSC\.xlsx$")[0]
    for sheet, m in pd.read_excel(f, sheet_name=None, header=None).items():
        if sheet == "Summary":
            continue
        for j in range(1, m.shape[1]):
            code = str(m.iloc[0, j])
            if code[:2] in WAXES and (j == 1 or str(m.iloc[0, j - 1]) != code):  # the first of three repeats
                put(s, WAX, WAXES[code[:2]], "dsc", *cols(m.iloc[1:], 0, j), instrument="not stated", sample=code.split()[0], raw_file=f"{f.name}#{sheet}#{j}", cond=dict(segment="heating", exotherm_direction="down"))


@adapter("bio_lipid_standards")
def _(s):
    f = found(s.sid, r"StandardCurveSpectra\.csv$")[0]
    d = pd.read_csv(f, header=None, encoding="utf-8-sig", low_memory=False)
    j = list(d.iloc[0]).index("StearicAcid_625_4")  # the 3125 solution still shows its methanol, the thinner ones little else than noise
    put(s, LIPID, "stearic acid", "infrared", *cols(d.iloc[1:], 0, j), instrument="ATR-FTIR, model not stated", sample="StearicAcid_625", raw_file=f"{f.name}#{j}", form="film", prep="dried from solution", cond=dict(mode="ATR"))


OILS = {"olive": "olive oil", "canola": "canola oil", "cocos": "coconut oil", "grape_seed": "grape seed oil", "bsesam": "black sesame oil", "peanut": "peanut oil", "sunflower_seeds": "sunflower oil", "lien_seed": "linseed oil"}


@adapter("bio_oils_raman")
def _(s):
    z = zipfile.ZipFile(found(s.sid, r"Oil_data\.zip$")[0])
    meta, d = pd.read_csv(z.open("Oil_data/metadata.csv")), pd.read_csv(z.open("Oil_data/spec.csv"))
    for (batch, oil), i in meta.groupby(["batches", "labels"]).groups.items():
        put(s, LIPID, OILS[oil], "raman", d.columns.astype(float), d.loc[i].mean(), instrument="not stated", sample=f"{oil} {batch}", raw_file=f"Oil_data/spec.csv#{batch}#{oil}", form="liquid", cond=dict(mean_of=len(i), note="normalised by the authors"))


# The deposit has no key: these are Spanish names shortened to three letters. SEM, ORE, DES, EVA and TRI stay out because their meaning is not certain.
SPANISH = {"OVE": "extra virgin olive oil", "OVI": "virgin olive oil", "ORU": "olive pomace oil", "GIR": "sunflower oil", "PAL": "palm oil", "AVE": "hazelnut oil", "SOJ": "soybean oil", "COL": "rapeseed oil", "CAC": "peanut oil", "MAI": "corn oil", "CAN": "canola oil",
           "SES": "sesame oil", "UVA": "grape seed oil", "LIN": "linseed oil", "CAR": "safflower oil"}


@adapter("bio_olive")
def _(s):
    for tech, pat in (("infrared", r"FTIR_spectra_Classif.*xlsx$"), ("raman", r"Raman_spectra_Classif.*xlsx$")):
        f = found(s.sid, pat)[0]
        m = pd.read_excel(f, header=None)
        x, taken, seen = pd.to_numeric(m.iloc[0, 1:]).to_numpy(float), {}, set()
        for i in range(1, len(m)):
            code = str(m.iloc[i, 0])
            oil, bottle = code[:3], code[:-1] if tech == "infrared" else code
            if oil not in SPANISH or bottle in seen or taken.get(oil, 0) >= 6:
                continue
            seen.add(bottle)
            taken[oil] = taken.get(oil, 0) + 1
            put(s, LIPID, SPANISH[oil], tech, x, pd.to_numeric(m.iloc[i, 1:], errors="coerce"), instrument="not stated", sample=bottle, raw_file=f"{f.name}#{i}", form="liquid", cond=dict(name_from="sample code, read as the Spanish name"))


# ---------------------------------------------------------------- other molecules
@adapter("bio_quercetin")
def _(s):
    z = zipfile.ZipFile(found(s.sid, r"zip$")[0])
    form = {"QA": "anhydrous, from the ethanol solvate", "QA2": "anhydrous, from the dihydrate or the DMSO solvate", "QE": "ethanol solvate", "QME": "methanol solvate", "QDH": "dihydrate"}
    for n in z.namelist():
        code = n.split("/")[1]
        if n.endswith(".dat"):
            put(s, OTHER, "quercetin", "xrd", *two(z.read(n).decode()), instrument="not stated", sample=code, raw_file=n.split("/", 1)[1], form="powder", phase=form[code], cond=dict(diffraction_type="powder", wavelength_unknown=True, note="the record does not state the wavelength"))


@adapter("bio_pha_lemon")
def _(s):
    f = found(s.sid, r"Raman\.xlsx$")[0]
    for sheet, cls, raw in (("PHBV", "PHBV", "PHBV made by Haloferax mediterranei"), ("Y1000", "PHBV", "PHBV, Enmat Y1000"), ("T", OTHER, "theobromine"), ("AO", OTHER, "orotic acid")):
        put(s, cls, raw, "raman", *cols(pd.read_excel(f, sheet_name=sheet, header=None), 0, 1), instrument="not stated", sample=sheet, raw_file=f"{f.name}#{sheet}", cond={"name_from": "sheet code"} if cls == OTHER else None)
    f = found(s.sid, r"TGA\.xlsx$")[0]
    for sheet, raw in (("HFX PHBV", "PHBV made by Haloferax mediterranei"), ("Y1000", "PHBV, Enmat Y1000")):
        put(s, "PHBV", raw, "tga", *cols(pd.read_excel(f, sheet_name=sheet, header=None), 0, 2), instrument="not stated", sample=sheet, raw_file=f"{f.name}#{sheet}")


# ---------------------------------------------------------------- bone, teeth, pollen
@adapter("bio_enamel")
def _(s):
    first = {}
    for f in found(s.sid, r"FTIR spectra/.*\.csv$"):
        first.setdefault(f.stem.split("_")[0], f)  # the same tooth was ground and measured several times
    for animal, f in first.items():
        put(s, BONE, f"tooth enamel, {re.sub(r'([a-z])([A-Z])', r'\1 \2', re.sub(r'[0-9]+$', '', animal)).replace('WB', ' wildebeest').lower()}", "infrared", *two(f.read_text()), instrument="Thermo Nicolet iS5, iD1 transmission", sample=animal, raw_file=f.name, form="powder", prep="ground in KBr pellet",
            cond=dict(mode="transmission"))


@adapter("bio_bone_antler")
def _(s):
    for f in found(s.sid, r"\.sp[ac]$"):
        b = f.read_bytes()
        x, y = spa(b)[:2] if f.suffix.lower() == ".spa" else spc(b)
        put(s, BONE, "deer bone or antler", "infrared", x, y, instrument="not stated", sample=f.stem.split(" (")[0], raw_file=f.name, cond=dict(note="modern or archaeological; the deposit gives no key to its samples, some were softened in water, sour milk, sorrel, urine or lye"))


@adapter("bio_bone_raman")
def _(s):
    f = found(s.sid, r"def_dataset_final\.csv$")[0]
    d = pd.read_csv(f, low_memory=False, index_col=0, header=None)
    x = d.index[[bool(re.fullmatch(r"\d+(\.\d+)?", str(i))) for i in d.index]]
    meta = d.loc[["bone", "pathology", "sample", "age"]].T
    for (bone, mouse, age), i in meta[meta.pathology == "WT"].groupby(["bone", "sample", "age"]).groups.items():
        put(s, BONE, f"mouse {bone} bone", "raman", x.astype(float), d.loc[x, i].astype(float).mean(axis=1), instrument="home-built Raman microscope", sample=f"{mouse} {bone}", raw_file=f"{f.name}#{mouse}#{bone}", prep="fixed, kept in ethanol, measured in water",
            cond=dict(laser_nm=660, mean_of=len(i), age_days=age))


@adapter("bio_pollen_spores")
def _(s):
    x = np.loadtxt(found(s.sid, r"Wavenumbers\.txt$")[0]).ravel()
    for what, spectra, names, state in ((r"Fresh", r"ATRspectraFresh.*txt$", r"list of Fresh Pollen and Spores\.xlsx$", "fresh"), (r"Archived", r"ATRspectraArchived.*txt$", r"fresh and archived spores\.xlsx$", "from a collection")):
        y = np.loadtxt(found(s.sid, spectra)[0])
        m = pd.read_excel(found(s.sid, names)[0], header=None).iloc[1:]
        m[1] = m[1].ffill()
        y = y if y.shape[1] == len(x) else y.T
        assert y.shape == (len(m), len(x)), (y.shape, len(m), len(x))
        m["y"], seen = list(y), set()
        for r in m.itertuples():
            species = str(r._2).strip()
            if species in seen:  # one spectrum for each species
                continue
            seen.add(species)
            put(s, POLLEN, f"pollen or spores of {species}", "infrared", x, r.y, instrument="Bruker FTIR, single-reflection ATR", sample=f"{species} {state}", raw_file=f"{what}#{r._1}", form="powder", cond=dict(mode="ATR", state=state))


@adapter("bio_pollen_multi")
def _(s):
    def table(n):
        return np.loadtxt(found(s.sid, rf"{n}\.dat$")[0])
    def axis(n):  # a column of numbers saved as the codes of its characters
        return np.array([float("".join(map(chr, r.astype(int))).strip()) for r in np.atleast_2d(table(n))])
    for name, tech, ax, how in (("ZATG", "infrared", "wavenumbers1", "ATR, ground pollen"), ("ZRMC", "raman", "wavenumbers2", "Raman microscope, grain body")):
        x, y = axis(ax), table(name)
        assert y.shape[1] == len(x), (name, y.shape, len(x))
        for i in range(0, len(y), 4):  # 15 species, three or four repeats each, without a key
            put(s, POLLEN, "conifer pollen", tech, x, y[i], instrument="not stated", sample=f"{name} {i}", raw_file=f"{name}.dat#{i}", form="powder", cond=dict(mode=how, note="species not given for each row"))


# ---------------------------------------------------------------- mass spectra of metabolites
def spectra(f):
    """MS/MS spectra of a .mgf file in the layout of molecules_7/ms7.parquet."""
    out = []
    for block in Path(f).read_text().split("BEGIN IONS")[1:]:
        h = dict(re.findall(r"^([A-Z_]+)=(.*)$", block, re.M))
        p = np.array([v.split()[:2] for v in re.findall(r"^[\d.]+\s+[\d.eE+]+.*$", block, re.M)], float)
        if len(p) < 1 or not h.get("INCHIKEY"):
            continue
        out.append(dict(record_id=f"bio_ms_endogenous-{len(out):06d}", source_id="bio_ms_endogenous", accession=h["SPECTRUMID"], inchikey=h["INCHIKEY"], name=h["NAME"], smiles=h["SMILES"], formula=h["FORMULA"], pubchem_cid=None, material_label=None, sample="endogenous metabolite standard",
                        technique="LC-MS/MS", ms_level=f"MS{h['MSLEVEL']}", ion_mode=h["IONMODE"].lower(), ionisation="ESI", collision_energy=f"{h['COLLISION_ENERGY']} {h['FRAGMENTATION_METHOD']}", precursor_mz=float(h["PEPMASS"].split()[0]), adduct=h["ADDUCT"], instrument="Orbitrap",
                        instrument_type="LC-ESI-Orbitrap", chromatography="", retention_time="", retention_index=None, splash="", contributor=h["AFFILIATION"], authors=f"{h['PI']}; {h['DATACOLLECTOR']}", publication="", licence_id="CC-BY-4.0", url="https://doi.org/10.5281/zenodo.21394919",
                        measured=True, derivative=False, notes="", mz=p[:, 0].astype("f4"), intensity=(p[:, 1] / p[:, 1].max()).astype("f4"), inchikey14=h["INCHIKEY"][:14]))
    return pd.DataFrame(out)


QUOTE = {"bio_nairdb": 'its FAQ: "The data is freely accessible for research and academic purposes. Industry users interested in commercial use of NAIRDB data are encouraged to contact us." and its experiment pages: "Pictures and data taken from NAIRDB must be cited in your work"',
         "bio_ramanbiolib": 'its README: "The database files in this repository ... are licensed under the **Open Database License (ODbL)**"',
         "bio_collagen_gdansk": 'the deposit\'s page: "https://creativecommons.org/licenses/zero/1.0", CC0 1.0 (second deposit by the same authors: 10.34808/ckd4-3p13)'}


def handover(work, held, target):
    work, t = Path(work), Path(target)
    for p in ("corpus", "licence_records", "code", "raw"):
        (t / p).mkdir(parents=True, exist_ok=True)
    info = {}
    for sid, s in SETS.items():
        d = pd.read_parquet(OUT / f"{sid}.parquet")
        r = work / "lic" / f"{sid}.json"
        a = json.loads(r.read_text()) if r.exists() else {}
        if "license" in a:  # a 4TU record
            a |= dict(licence=f"{a['license']['name']} ({a['license']['url']})", authors=[q["full_name"] for q in a["authors"]])
        rights = a.get("licence") or "; ".join(f"{q.get('rights')} ({q.get('rightsUri')})" for q in a.get("datacite") or [])
        quote = QUOTE.get(sid) or f'the deposit\'s record: "{rights}"'
        assert sid in QUOTE or rights, sid
        info[sid] = dict(title=a.get("title") or sid, authors=a.get("authors") or [], url=s["url"], paper=s.get("paper"), laboratory=LAB[sid], licence_id=s["licence_id"], quote=quote, public_ok=s.get("public_ok", True), measured=True,
                         counts=d.measurement_type.value_counts().to_dict(), same_laboratory=[x for g in SAME_LAB if sid in g for x in g if x != sid])
        shutil.copyfile(OUT / f"{sid}.parquet", t / "corpus" / f"{sid}.parquet")
        if r.exists():
            shutil.copyfile(r, t / "licence_records" / r.name)
    (t / "sources.json").write_text(json.dumps(info, indent=1, ensure_ascii=False))
    held = pd.read_pickle(held) if str(held).endswith("pkl") else pd.concat(pd.read_parquet(f, columns=["record_id", "source_id", "material_raw", "material_label", "material_family", "measurement_type"]) for f in sorted(Path(held).glob("*.parquet")))
    relabel(held).drop(columns=["licence_id", "v"], errors="ignore").to_csv(t / "relabel_v7.csv", index=False)
    shutil.copyfile(ROOT / "data/biological.csv", t / "biological.csv")
    pd.DataFrame([dict(**{"class": c}, order=i, family=f, pattern=p) for i, (c, (f, p)) in enumerate(NEW.items(), 1)]).to_csv(t / "classes.csv", index=False)
    spectra(next((work / "raw/bio_ms_endogenous").glob("*.mgf"))).to_parquet(t / "ms_metabolites.parquet", index=False, compression="zstd")
    shutil.copyfile(__file__, t / "code/biology.py")


def main(what="build", *a):
    if what == "handover":
        return handover(*a)
    for sid in a or SETS:
        try:
            n, _, dups = build(sid, force=True)
            print(f"{sid:28s}{n:5d}" + (f"  ({len(dups)} dropped)" if dups else ""), flush=True)
        except Exception as e:
            print(f"{sid:28s} FAILED {type(e).__name__}: {e}", flush=True)


if __name__ == "__main__":
    from agents.biology import main as run
    run(*sys.argv[1:])
