"""Rubbers, bitumen, oil paints, biochar, tapes and hydrated cement collected on 2026-12-30 for the corpus version after 6.

Deposits have a reader each. Supplementary files of open-access papers share one reader and are listed in PAPERS, one line per curve.
usage: python -m agents.soft_next build | handover <target folder>
"""
import io, json, re, shutil, sys
from pathlib import Path

import numpy as np
import pandas as pd

from .harvest import OUT, RAW, ROOT, adapter, dec, members, num
from .literature import sheets
from .registry import SOURCES, fig, zen
from .soft_handover import deposit
from .soft_materials import CLASSES, SOFT, doi, percent, put

ND = dict(lic="CC-BY-NC-ND-4.0", public_ok=False)
CLASSES |= {
    "butyl rubber": ("polymer", r"\bbutyl rubber\b"),
    "bitumen": ("bituminous", r"\bbitumen\b|asphalt binder"),
}
RUBBER, PSA = "natural rubber or polyisoprene", "pressure-sensitive adhesive"
NEXT = {
    "rubber_mullins": zen(13890905, r"zip$"),
    "rubber_nr_cellulose": zen(16939440, r"zip$", r"readme"),
    "rubber_ssbr_ldh": fig(28430240, r"^LJ-\d+\.csv", r"master"),
    "paint_kiruna": zen(18432054, r"FTIR data"),
    "paint_boglosa": zen(18350875, r"FTIR data"),
    "lignin_birch": zen(15189190, r"xlsx$"),
    "tapes_electrical": zen(17495977, r"xlsx$"),
    "bitumen_vienna": doi("10.48436/8fga8-q5257"),
    "leather_zeolite": doi("10.24339/3ffe0d06-04ba-415d-82c7-27b15f93c3eb", paper="10.1039/D3GC00381G"),
    "collagen_des": doi("10.24339/4620715c-398f-4454-b6d2-f9da10afa12a", paper="10.1007/s42452-023-05460-2"),
}
LAB = {
    "rubber_mullins": "Polish group with Tomas Bata University in Zlin", "rubber_nr_cellulose": "VSB - Technical University of Ostrava",
    "rubber_ssbr_ldh": "University of Pretoria", "paint_kiruna": "Swedish National Heritage Board", "paint_boglosa": "Swedish National Heritage Board", "lignin_birch": "Polish Academy of Sciences, Lodz",
    "tapes_electrical": "Bundelkhand University", "bitumen_vienna": "TU Wien",
    "leather_zeolite": "University of Northampton and New Zealand partners", "collagen_des": "University of Northampton and University of Leicester",
}

# ---------------------------------------------------------------- papers: (number, laboratory, licence, curves)
# A curve is (file, sheet, x column, y column, class, name as the paper gives it, technique, what the numbers are, extra). "pct" is transmittance in percent.
BIT, BIO, HYD, LIME = "bitumen", "biochar", "hydrated cement paste, mortar or concrete", "other crystalline"
FILLED, BLEND = dict(mix="filled_polymer"), dict(mix="polymer_blend")
PAPERS = {
    "pmc_9824361": ("University College London and Tate", "CC-BY-4.0", dict(instrument="Bruker Alpha II, external reflection", cond=dict(mode="external reflection", scans=16, resolution_cm1=4)), [
        ("File 2_ER", "ER-FTIR", 2 * j, 2 * j + 1, c, f"{n}, museum object, {o}", "infrared", "abs", dict(sample=f"{o} ({j})", **k)) for j, c, n, o, k in [
            (1, "other polymer", "cellulose acetate", "historic", {}), (2, "nitrocellulose", "cellulose nitrate", "HS3, box", {}),
            (3, "PVC", "PVC", "HS5, doll", {}), (4, "PVC", "PVC", "HS5, doll, second spot", {}), (5, "PVC", "PVC", "HS114, doll", {}), (6, "PVC", "PVC", "HS114, doll, second spot", {}),
            (7, "PE (grade not stated)", "PE", "HS15, doll", {}), (8, "ABS", "ABS", "HS72", {}), (9, "PE (grade not stated)", "PE", "HS80", {}), (10, "PS", "PS", "HS300", {}), (11, "PP", "PP", "HS305", {}), (12, "PP", "PP", "HS18", {})]]),
    "pmc_10904857": ("Jiangsu University", "CC-BY-4.0", {}, [
        (r"figure13\(a\)", "Sheet1", 0, 1, "butyl rubber", "butyl rubber (IIR)", "tga", "mass", dict(sample="IIR")),
        (r"figure13\(a\)", "Sheet1", 2, 3, None, "butyl rubber modified with dibenzyl acetone, filled with mica and 10 phr lignin-based phenolic resin (IIR-H8DBA/M/LPF-10)", "tga", "mass", dict(sample="IIR-H8DBA/M/LPF-10", **FILLED))]),
    "pmc_7959347": ("Indian Institute of Technology Guwahati", "CC-BY-4.0", dict(instrument="PerkinElmer UATR Two, ATR", prep="cast from tetrahydrofuran", cond=dict(mode="ATR")), [
        ("xlsx", "Figure 16a$", 0, 1, BIT, "bitumen (asphalt binder), unmodified, hot-stored, top of tube", "infrared", "abs", dict(sample="Control-top")),
        ("xlsx", "Figure 16a$", 0, 2, BIT, "bitumen (asphalt binder), unmodified, hot-stored, bottom of tube", "infrared", "abs", dict(sample="Control-bottom"))]
        + [("xlsx", f"Figure 16{p}$", 0, j, None, f"bitumen (asphalt binder) with 20 % waste plastic pyrolytic char and {q} % sulfur", "infrared", "abs", dict(sample=f"PPC-{q}S-{w}", **FILLED)) for p, q in (("b", "0.15"), ("c", "0.30"), ("d", "0.45")) for j, w in ((1, "top"), (2, "bottom"))]),
    "pmc_8376042": ("Indian Institute of Technology Guwahati", "CC-BY-4.0", dict(instrument="PerkinElmer UATR Two, ATR", prep="cast from tetrahydrofuran", cond=dict(mode="ATR", scans=64)), [
        ("xlsx", "FTIR Spectra", 1, 2 + i, BIT, f"bitumen (asphalt binder), {a}", "infrared", "abs", dict(sample=f"Control {i}")) for i, a in enumerate(("unaged", "short-term aged (rolling thin film oven)", "long-term aged (pressure vessel)"))]
        + [("xlsx", "FTIR Spectra", 1, 5 + 3 * m + i, None, f"bitumen (asphalt binder) with waste {c} pyrolytic char, {a}", "infrared", "abs", dict(sample=f"{c} {i}", **FILLED)) for m, c in enumerate(("tyre", "plastic")) for i, a in enumerate(("unaged", "short-term aged", "long-term aged"))]),
    "pmc_10104313": ("Indian Institute of Technology Guwahati", "CC-BY-4.0", dict(instrument="FTIR, asphalt binder study"), [
        ("xlsx", "Fig 9", 3, 4 + i, None, f"bitumen (asphalt binder VG 30) with 16 % EPDM rubber{o}, hot-stored, {w} of tube", "infrared", "abs", dict(sample=s, **BLEND)) for i, (o, w, s) in enumerate([("", "top", "R_Top"), ("", "bottom", "R_Bot"), (" and 6 % plastic pyrolysis oil", "top", "RP6p_Top"), (" and 6 % plastic pyrolysis oil", "bottom", "RP6p_Bot")])]),
    "pmc_13838207": ("Henan Agricultural University", "CC-BY-4.0", dict(instrument="Shimadzu IRTracer-100, ATR", cond=dict(mode="ATR", scans=32, resolution_cm1=4, processing="baseline-corrected, normalised, may be offset")), [
        ("xlsx", "FTIR_Asphalt", 0, 1, BIT, "bitumen (asphalt binder), neat", "infrared", "abs", dict(sample="neat")),
        ("xlsx", "FTIR_Asphalt", 0, 8, None, "bitumen (asphalt binder) with 16 % enzymatic hydrolysis lignin", "infrared", "abs", dict(sample="E16", **FILLED)),
        ("xlsx", "FTIR_Asphalt", 0, 9, None, "bitumen (asphalt binder) with 16 % enzymatic hydrolysis lignin and polymeric MDI", "infrared", "abs", dict(sample="E16M24", **FILLED)),
        ("xlsx", "FTIR_Model", 0, 1, "lignin", "lignin, enzymatic hydrolysis", "infrared", "abs", dict(sample="EHL"))]),
    "pmc_13372181": ("Inner Mongolia University of Technology", "CC-BY-4.0", dict(instrument="FTIR, recycled asphalt study", cond=dict(scans=32, resolution_cm1=4)), [
        ("xlsx", "Sheet1", 0, 5, BIT, "bitumen (90# base asphalt binder)", "infrared", "abs", dict(sample="90# matrix")), ("xlsx", "Sheet1", 0, 6, BIT, "bitumen extracted from reclaimed road surface", "infrared", "abs", dict(sample="RAP bitumen"))]
        + [("xlsx", "Sheet1", 0, 1 + i, BIT, f"bitumen, reclaimed with aromatic oil rejuvenator{a}", "infrared", "abs", dict(sample=s)) for i, (s, a) in enumerate([("0h", ""), ("20h", ", aged 20 h at 163 C"), ("30h", ", aged 30 h at 163 C"), ("40h", ", aged 40 h at 163 C")])]),
    "pmc_12396728": ("Shanxi Agricultural University", "CC-BY-4.0", {}, [
        ("Fig10", "^A$", 0, 1, BIO, "biochar from corncob", "xrd", None, dict(sample="CCBC", instrument="Bruker D8 Advance")), ("Fig10", "^A$", 4, 5, BIO, "biochar from corncob, magnesium-modified", "xrd", None, dict(sample="CCBC-Mg", instrument="Bruker D8 Advance")),
        ("Fig9", "^A$", 1, 2, BIO, "biochar from corncob", "infrared", "pct", dict(sample="CCBC", instrument="Nicolet iS5", basis="expert_assignment", cond=dict(basis="unnamed first column, taken in the order of the diffraction sheet")))]),
    "pmc_12526432": ("Moutai Institute", "CC-BY-4.0", {}, [
        ("xlsx", "XRD", 0, 1, BIO, "biochar from brewery sludge", "xrd", None, dict(sample="DC"))]
        + [("xlsx", s, 0, j, BIO, n, t, k, dict(sample=c, instrument=i)) for s, t, k, i in (("FT-IR", "infrared", "abs", "Nicolet iS10"), ("Raman", "raman", None, "Renishaw RM2000")) for j, n, c in ((1, "biochar from brewery sludge", "DC"), (5, "biochar from brewery sludge, iron-doped", "SC-0.2"))]),
    "pmc_13728177": ("Northeastern University, Shenyang", "ND", {}, [
        ("MOESM6", "Figure 1g", 3 * i, 3 * i + 1, BIO, f"biochar from corn straw, {c}", "xrd", None, dict(sample=c)) for i, c in enumerate(("CBC-I", "CBC-II", "CBC-III", "CBC-IV"))]),
    "pmc_13765172": ("Instituto de Investigacion Geologico y Energetico, Quito", "CC-BY-4.0", dict(instrument="Jasco FT/IR-460, ATR", cond=dict(mode="ATR")), [
        ("DATA_FTIR_BC-", "", 0, 1, BIO, "biochar from municipal organic waste, 575 C", "infrared", "pct", dict(sample="BC-OFMSW")), ("DATA_FTIR_BCA-", "", 0, 1, BIO, "biochar from municipal organic waste, activated with CO2 at 820 C", "infrared", "pct", dict(sample="BCA-OFMSW"))]),
    "pmc_13899472": ("North China University of Science and Technology", "CC-BY-4.0", {}, [
        ("xlsx", "XRD", 4, 5, BIO, "biochar from chestnut shell, 800 C", "xrd", None, dict(sample="PCS800"))]),
    "pmc_13396522": ("Shanghai Jiao Tong University", "ND", {}, [
        ("xlsx", "Fig. 2d", 3, 4, BIO, "biochar, pristine", "xrd", None, dict(sample="Pristine Biochar", instrument="Rigaku")), ("xlsx", r"Supplementary Fig\. 12$", 4, 5, BIO, "biochar, pristine", "infrared", "abs", dict(sample="Pristine Biochar", instrument="Bruker FTIR"))]),
    "pmc_10761815": ("Nnamdi Azikiwe University and Worcester Polytechnic Institute", "CC-BY-4.0", dict(instrument="Shimadzu FTIR, ATR", cond=dict(mode="ATR")), [
        ("xlsx", "FTIR", 0, 1, "silicone", "PDMS, porous", "infrared", "abs", dict(sample="porous")), ("xlsx", "FTIR", 4, 5, "silicone", "PDMS, non-porous", "infrared", "abs", dict(sample="non-porous"))]),
    "pmc_11624205": ("Beijing Institute of Nanoenergy and Nanosystems", "ND", dict(instrument="Bruker Vertex 80v"), [("xlsx", "Figure S14", 0, 1, "silicone", "PDMS", "infrared", "abs", dict(sample="PDMS"))]),
    "pmc_8539077": ("Universite Clermont Auvergne", "CC-BY-4.0", dict(instrument="ATR-FTIR, catheter study", cond=dict(mode="ATR")), [
        ("xlsx", "FTIR Spectra", 0, 1 + i, c, f"{m} catheter, {b}", "infrared", "abs", dict(sample=b)) for i, (b, c, m) in enumerate([("Turbo-Flo", "PU", "polyurethane"), ("Blue FlexTip", "PU", "polyurethane"), ("PowerPicc", "PU", "polyurethane"), ("Lifecath", "silicone", "silicone")])]),
    # the column headed PU-MCM shows the isocyanate band, so its header is wrong; left out
    "pmc_13323342": ("The University of Osaka", "CC-BY-4.0", dict(instrument="JASCO FT/IR-6100"), [
        ("S11", "Sheet1", 4 + 2 * i, 5 + 2 * i, "PU", f"polyurethane elastomer, {n} ({c})", "infrared", "pct", dict(sample=c)) for i, (c, n) in enumerate([("PU-C", "covalently crosslinked"), ("PU-R", "crosslinked with rotaxane")])]),
    "pmc_13186944": ("Fujian Institute of Research on the Structure of Matter", "ND", {}, [
        ("xlsx", s, 0, 1 + i, "PU", f"polyurethane elastomer from polytetramethylene ether glycol, {h} mmol/cm3 hydrogen bonds", t, k, dict(sample=f"PU{h}", instrument=ins)) for s, t, k, ins in ((r"^\s*FTIR", "infrared", "frac", "Bruker Vertex 70, ATR"), ("^XRD", "xrd", None, "Bruker D8 Advance"))
        for i, h in enumerate(("2.90", "3.41", "3.74", "5.00"))]),
    "pmc_12820368": ("Yasouj University", "ND", {}, [
        (f"ATR/{i}.CSV", "", 0, 1, "PU", f"polyurethane casting elastomer (polybutylene adipate, TDI, MOCA), {p} % propylene carbonate", "infrared", "abs", dict(sample=f"PU{p}", instrument="Thermo Nicolet Nexus 670, ATR on ZnSe", basis="expert_assignment", cond=dict(mode="ATR", basis="files 1 to 5 taken in the order of the paper's formulations")))
        for i, p in enumerate((0, 1, 5, 10, 20), 1)]),
    "pmc_12541047": ("The University of British Columbia", "ND", {}, [
        ("xlsx", "Supplementary Fig. S10", 0, 1 + i, LIME, f"calcium hydroxide recovered by electrolysis from {n}", "infrared", "pct", dict(sample=f"Ca(OH)2 from {s}", instrument="Bruker Invenio-R")) for i, (n, s) in enumerate([
            ("white Portland cement", "White PC"), ("Portland cement (St. Marys)", "St. Marys"), ("rapid-setting cement (CementAll)", "CementAll"), ("aged waste cement", "Aged waste cement"), ("natural limestone", "Natural limestone")])]
        + [("xlsx", "Supplementary Fig. S2$", x, y, HYD, n, "xrd", None, dict(sample=s, cond=dict(radiation="Cu Ka", wavelength_A=1.5405))) for x, y, n, s in [
            (0, 1, "hydrated white Portland cement, 28 days", "White PC"), (3, 4, "hydrated Portland cement (St. Marys), 28 days", "St. Marys"), (5, 6, "hydrated rapid-setting cement (CementAll), 28 days", "CementAll"), (7, 8, "aged waste cement from demolished concrete", "Aged waste cement")]]),
    "pmc_13469936": ("Nanjing University", "ND", {}, [
        ("xlsx", "Figure S8", 0, 2, "hard carbon", "hard carbon", "xrd", None, dict(sample="HC")), ("xlsx", "Figure S11", 10, 11, "hard carbon", "hard carbon", "raman", None, dict(sample="HC"))]),
}
FAMILY = {BIO: "carbon", "hard carbon": "carbon", HYD: "inorganic", LIME: "crystalline"}
SAME_LAB = [("pmc_7959347", "pmc_8376042", "pmc_10104313"), ("paint_kiruna", "paint_boglosa", "adh_prisma", "lacquer_nitrocellulose", "wood_medieval", "leather_vasa2"), ("rubber_ssbr_ldh", "wood_pulp_tga"), ("leather_zeolite", "collagen_des")]
for _sid, (_lab, _lic, *_rest) in PAPERS.items():
    NEXT[_sid] = doi("10.0/pmc", **(ND if _lic == "ND" else dict(lic=_lic))) | dict(url=f"https://pmc.ncbi.nlm.nih.gov/articles/{_sid.replace('pmc_', 'PMC')}/", rec=_sid)
    LAB[_sid] = _lab
SOFT.update(NEXT)
SOURCES.update(NEXT)


def tables(name, b, want):
    """Every (path, sheet, rows) in a supplementary file, opening archives on the way; `want` is found in the path."""
    ext = name.lower().rsplit(".", 1)[-1]
    if ext == "zip":
        for n, x in members(io.BytesIO(b), r"\.(xlsx?|csv|zip)$"):
            if "__MACOSX" not in n:
                yield from tables(f"{name}::{n}", x, want)
    elif re.search(want, name):
        if ext.startswith("xls"):
            for k, d in sheets(io.BytesIO(b)).items():
                yield name, k, d
        else:
            yield name, "", pd.DataFrame([re.split(r"[;,\t]", ln) for ln in dec(b).splitlines()])


def paper(s):
    _, _, common, curves = PAPERS[s.sid]
    done = {}
    for f in sorted((RAW / s.sid).iterdir()):
        for want in dict.fromkeys(c[0] for c in curves):
            for path, sheet, d in tables(f.name, f.read_bytes(), want):
                for i, (w, sh, jx, jy, cls, raw, mtype, what, k) in enumerate(curves):
                    if w != want or i in done or not re.search(sh, sheet) or d.shape[1] <= jy:
                        continue
                    x, y = (d.iloc[:, j].map(num).to_numpy(float) for j in (jx, jy))
                    ok = np.isfinite(x) & np.isfinite(y)
                    x, y = x[ok], y[ok]
                    if mtype == "infrared":  # exports fill the range the detector does not reach with zeros
                        x, y = x[y != 0], y[y != 0]
                        y = percent(y * (100 if what == "frac" else 1)) if what in ("pct", "frac") else y
                    c = {**common.get("cond", {}), **k.get("cond", {}), **(dict(converted_from="transmittance in %") if what == "pct" else dict(converted_from="transmittance") if what == "frac" else {})}
                    kw = {a: b for a, b in common.items() if a not in ("cond", "instrument")} | {a: b for a, b in k.items() if a not in ("cond", "instrument")}
                    ins = k.get("instrument") or common.get("instrument") or "not stated"
                    done[i] = put(s, cls, raw, mtype, x, y, instrument=ins, raw_file=f"{path}::{sheet}#col{jy}", cond=c, family=FAMILY.get(cls), **kw)
    lost = [c[5] for i, c in enumerate(curves) if i not in done]
    assert not lost, lost


for _sid in PAPERS:
    adapter(_sid)(paper)


# ---------------------------------------------------------------- deposits
@adapter("rubber_mullins")
def _(s):
    z = next((RAW / s.sid).glob("*.zip"))
    for n, b in members(z, r"(DSC|FTIR|TGA|XRD)_.*\.(txt|csv)$"):
        base = n.split("/")[-1]
        t, pre, age, clay = re.match(r"(\w+?)_([AN]M)[-_]([AN]A)_(\d%(?:_Na\+|_20A)?)", base).groups()
        raw = "nitrile rubber (KER N-29) and natural rubber (SVR 3L) blend, vulcanised" + {"0": "", "1": ", with 1 % montmorillonite clay", "2": ", with 2 % organically modified clay"}[clay[0]] + (", aged" if age == "AA" else "") + (", after repeated stretching" if pre == "AM" else "")
        k = dict(sample=f"{pre}-{age} {clay}", raw_file=f"{z.name}::{n}", mix="polymer_blend")
        note = dict(paper="10.3390/polym16223141", rubber_ratio="not stated in the deposit")
        a = np.array([[num(q.replace(",", ".")) if t in ("DSC", "TGA") else num(q) for q in re.split(r"[;,]" if t in ("FTIR", "XRD") else r"\s+", ln.strip())][:4] for ln in dec(b).splitlines() if re.match(r"\s*-?\d", ln)], float)
        if t == "FTIR":
            put(s, None, raw, "infrared", a[:, 0], a[:, 1], instrument="Thermo Nicolet 6700, ATR", cond=note | dict(mode="ATR"), **k)
        elif t == "XRD":
            put(s, None, raw, "xrd", a[:, 0], a[:, 1], instrument="not stated", cond=note, **k)
        elif t == "TGA":
            put(s, None, raw, "tga", a[:, 1], a[:, 2], instrument="TA Instruments Q500", cond=note | dict(heating_rate_K_min=10, atmosphere="nitrogen"), **k)
        else:
            put(s, None, raw, "dsc", a[:, 1], a[:, 2], instrument="Mettler Toledo DSC", cond=note | dict(segment="heating", exotherm_direction="up"), **k)


@adapter("rubber_nr_cellulose")
def _(s):
    z = next((RAW / s.sid).glob("*.zip"))
    for n, b in members(z, r"txt$"):
        what, part, rate = re.match(r"(NR-CELS|CELS|CEL) ?(\d+)? (\d+)Cmin", n.split("/")[-1]).groups()
        head = next(ln for ln in dec(b).splitlines() if ln.startswith("Time(s)")).split("\t")
        j = next(i for i, v in enumerate(head) if v.startswith("TG"))  # the order of the columns differs between files
        a = np.array([[num(v.replace(",", ".")) for v in ln.split("\t")][:4] for ln in dec(b).splitlines() if re.match(r"\d", ln) and "\t" in ln], float)
        raw = {"NR-CELS": f"natural rubber filled with {part} phr silanised cellulose", "CELS": "cellulose, silanised", "CEL": "cellulose"}[what]
        put(s, None if part else "cellulose", raw, "tga", a[:, 1], a[:, j], family="polymer", mix="filled_polymer" if part else None, instrument="Setaram thermal analyser", sample=f"{what} {part or ''}".strip(), raw_file=f"{z.name}::{n}",
            cond=dict(heating_rate_K_min=float(rate), atmosphere="argon"))


@adapter("paint_kiruna")
def _(s):
    z = next((RAW / s.sid).glob("*.zip"))
    for n, b in members(z, r"csv$"):
        glue = "glue sample" in n
        if not (glue or "white pigment" in n):
            continue  # corroded lead coupons
        a = np.array([[num(v) for v in ln.split(",")] for ln in dec(b).splitlines() if re.match(r"\d", ln)], float)
        put(s, "oil paint" if glue else None, "oil paint, lead white in a drying oil, used as glue behind a painting" if glue else "lead white pigment", "infrared", a[:, 0], a[:, 1], instrument="PerkinElmer Spectrum One, ATR", sample=n.split("/")[-1][:-4], raw_file=f"{z.name}::{n}",
            basis="expert_assignment" if glue else "known_material", cond=dict(mode="ATR", scans=64, resolution_cm1=4, **(dict(basis="the laboratory's report names oil and lead white") if glue else {})))


# spectra in which the laboratory's own report names an oil; the outer crusts (chalk, oxalate) are left out
OIL = r"_acetone|11_[12]_side|1[23]_\d_side1|14_1_side2|18_4th|18_layer4|23_2_side1|23_3_side|26_1_side1|26_2_side1|26_3_side1|26_2nd layer|43_1_3rd layer"


@adapter("paint_boglosa")
def _(s):
    z = next((RAW / s.sid).glob("*.zip"))
    for n, b in members(z, r"csv$"):
        base = n.split("/")[-1][:-4]
        if not re.match(OIL, base) and "Blymonja" not in base:
            continue
        a = np.array([[num(v) for v in ln.split(",")] for ln in dec(b).splitlines() if re.match(r"\d", ln)], float)
        y = percent(a[:, 1]) if "%T" in dec(b)[:200] else a[:, 1]
        micro = re.search(r"layer(?! ?\d? scrape)|scrape", base) is not None
        ref = "Blymonja" in base
        raw = "red lead pigment" if ref else "oil paint binder, aged, extracted with acetone from a church door" if "acetone" in base else "oil paint with iron oxide, chalk or red lead, from a church door"
        put(s, None if ref else "oil paint", raw, "infrared", a[:, 0], y, instrument="PerkinElmer Spotlight 200 microscope" if micro else "PerkinElmer Spectrum One, ATR", sample=re.sub(r"[_ ]?(ATR|\d)$", "", base) if micro else base, raw_file=f"{z.name}::{n}",
            basis="known_material" if ref else "expert_assignment", cond=dict(mode="transmission, diamond cell" if micro else "ATR", scans=16, resolution_cm1=4, **({} if ref else dict(basis="the laboratory's report names an oil; pine tar may be present"))))


@adapter("lignin_birch")
def _(s):
    d = sheets(next((RAW / s.sid).glob("*.xlsx")))
    raw = "Klason lignin from birch bark"
    a = d["Lignin_FTIR"].iloc[1:, :2].map(num).dropna().to_numpy(float)
    put(s, "lignin", raw, "infrared", a[:, 0], a[:, 1], instrument="FTIR, birch bark study", sample="KL", raw_file="RAW_data.xlsx::Lignin_FTIR")
    a = d["TGA"].iloc[3:, 1:3].map(num).dropna().to_numpy(float)
    put(s, "lignin", raw, "tga", a[:, 0], 100 * a[:, 1] / a[0, 1], instrument="TGA, birch bark study", sample="KL", raw_file="RAW_data.xlsx::TGA", cond=dict(sample_mass_mg=a[0, 1]))


@adapter("tapes_electrical")
def _(s):
    d = sheets(next((RAW / s.sid).glob("*.xlsx")))
    for sheet, side, groups in (("Raw_Adhesive_Data", "adhesive", "Adhesives_Electrical_Trimmed"), ("Raw_Backing_Data", "backing", "Backing_Electrical_Trimmed")):
        a, g = d[sheet], d[groups]
        kind = dict(zip(g.iloc[1:, 0], g.iloc[1:, 1]))
        x = a.iloc[0, 2:].map(num).to_numpy(float)
        for i in range(1, len(a)):
            code = a.iloc[i, 1]
            if side == "adhesive":
                cls, raw = PSA, f"pressure-sensitive adhesive of an electrical tape, {str(kind.get(code, 'type not stated')).lower()}"
            else:
                cls, raw = "tape", f"electrical tape backing, group {kind.get(code, '?')} of the study (substance not stated)"
            put(s, cls, raw, "infrared", x, percent(a.iloc[i, 2:].map(num).to_numpy(float)), instrument="FTIR, electrical tape study", sample=f"{code} {side}", raw_file=f"IR_Spectra_Electrical_Tapes_RSE1_25.xlsx::{sheet}#{code}", form="tape",
                cond=dict(converted_from="transmittance in %", brand=str(a.iloc[i, 0])))


AGED = {"Unaged": "unaged", "RTFOT": "short-term aged", "VBA aged": "aged in the Vienna binder ageing device", "Field_aged": "aged in the road"}


def binder(stem):
    """(name, kind of mixture) of a bitumen file of TU Wien; None for the mineral filler on its own."""
    if stem.startswith("Mineral"):
        return None
    letter = re.match(r"Bit[-_]([A-I])", stem)[1]
    n = re.search(r"(\d)x?_?PAV", stem)
    age = f"long-term aged ({n[1]} pressure-vessel cycles)" if n else next((v for k, v in AGED.items() if k.replace("_", " ") in stem.replace("_", " ")), "unaged" if "Filler" in stem else "ageing not stated")
    sbs, fill = "SBS" in stem, re.search(r"(\d+)%?Filler", stem)
    return f"bitumen {letter}" + (" modified with SBS" if sbs else "") + (f" with {fill[1]} % mineral filler" if fill else "") + f", {age}", "polymer_blend" if sbs else "filled_polymer" if fill else None


@adapter("bitumen_vienna")
def _(s):
    for f, mode in (("ATR-FTIR (Diamond).zip", "ATR, diamond"), ("ATR-FTIR (Germanium).zip", "ATR, germanium"), ("Transmittance FTIR.zip", "transmission")):
        for n, b in members(RAW / s.sid / f, r"csv$"):
            stem = n.split("/")[-1][:-4]
            name = binder(stem)
            if not name or not re.search(r"factors that|Transmittance", n) and not stem.endswith("_1"):
                continue  # up to four repeats of each; the first is enough
            a = np.array([[num(v) for v in ln.split(",")] for ln in dec(b).splitlines() if re.match(r"\d", ln)], float)
            put(s, None if name[1] else BIT, name[0], "infrared", a[:, 0], a[:, 1], mix=name[1], instrument="Bruker FTIR, TU Wien bitumen study", sample=stem, raw_file=f"{f}::{n}",
                cond=dict(mode=mode, **(dict(processing="normalised by the authors") if "normalised" in stem else {})))


# ---------------------------------------------------------------- DMA of the Pretoria rubbers
def dma_pretoria():
    root = RAW / "rubber_ssbr_ldh"
    m = sheets(root / "Samples master file.xlsx")["Composites"]
    info = {str(r[0]).strip(): [("" if v is None or v != v else str(v).replace("\xa0", " ").strip()) for v in r] for r in m.iloc[1:].itertuples(index=False)}
    out, seen = [], set()
    for f in sorted(root.glob("LJ-*.csv")):
        t = dec(f.read_bytes()).splitlines()
        code = f.stem.split("__")[0]
        if not t[0].startswith("T,Es,El,tan delta") or code not in info or code in seen:
            continue
        a = np.array([v[:4] for v in ([num(q) for q in ln.split(",")] for ln in t[1:]) if len(v) >= 4 and all(q == q for q in v[:4])])
        rub, filler, phr, note = info[code][3], info[code][1], info[code][2], info[code][4]
        label = "SBR" if "SPRINTAN" in rub.upper() or "SSBR" in rub.upper() else RUBBER if re.search(r"\bNR\b|polyisoprene", rub) else None
        if not label or len(a) < 15:
            continue
        seen.add(code)
        name = {"NR": "natural rubber (SIR 20)", "Clean NR": "natural rubber, clean grade"}.get(rub, rub if label == RUBBER else f"solution styrene-butadiene rubber ({rub.title()})")
        s = NEXT["rubber_ssbr_ldh"]
        out.append(dict(record_id=f"rubber_ssbr_ldh-{len(out):05d}", source_id="rubber_ssbr_ldh", technique="DMA", material=name + ", vulcanised" + (f", {phr} phr {filler} layered double hydroxide" if filler != "Reference" else ""), material_label=label, material_family="polymer", formula="", composition="",
                        sample=code, specimen=code, laboratory=LAB["rubber_ssbr_ldh"], conditions=note, instrument="", authors="Louise Jones", publication="https://hdl.handle.net/2263/101009", licence_id=s["licence_id"], url="https://doi.org/10.25403/UPresearchdata.28430240", public_ok=True,
                        measured=True, notes="storage and loss modulus taken to be in MPa; the file gives no unit", x_unit="C", y_unit="MPa", x=a[:, 0], y=a[:, 1], y2=a[:, 3]))
    return pd.DataFrame(out)


# ================================================================ leather and hide: what was done to the skin decides the class
# Pickled hide, dissolved collagen and collagen plasticised with a solvent are neither plain collagen nor leather, so they carry a name and no class.
DES = "choline chloride and ethylene glycol (1:2)"
PICKLED, TANNED = "bovine hide, limed, delimed and pickled in acid and salt, not tanned", "bovine hide, limed, delimed, pickled, then tanned with {}"
READ_OFF = "few, unevenly spaced points: looks read off a printed figure"


def numbers(m, *cols):
    a = m.iloc[:, list(cols)].map(num).to_numpy(float)
    return a[np.isfinite(a).all(axis=1)].T


@adapter("leather_zeolite")
def _(s):
    f = next((RAW / s.sid).glob("*figure_data.xlsx"))
    m = sheets(f)["Figure 1 FTIR"]
    base = "tanning chemical, zeolite with carboxylic acids (Zeology MZ 8132)"
    for j, code, how in ((1, "ZL-P", "as supplied"), (2, "ZL-A", "stirred in formic acid, sulfuric acid and salt, filtrate dried 48 h at 105 C"), (3, "ZL-B", "as ZL-A, then brought to pH 5.5 with sodium hydroxide and dried at 120 C")):
        put(s, "tanning chemical", f"{base}, {how}", "infrared", *(lambda x, y: (x, percent(y)))(*numbers(m, 0, j)), instrument="PerkinElmer Spectrum 65, ZnSe ATR", sample=code, raw_file=f"{f.name}#Figure 1#{j}", form="powder", prep=how,
            family="inorganic", cond=dict(mode="ATR", scans=8, converted_from="percent transmittance", note="the chemical, not leather"))


@adapter("collagen_des")
def _(s):
    f = next((RAW / s.sid).glob("*.xlsx"))
    m = sheets(f)
    gel = f"collagen gel from bovine hide, dissolved in hydrochloric acid, precipitated with {DES} and chestnut tannin, extruded"
    how = "dissolved in 1 M HCl; precipitated with the solvent holding 10 wt% chestnut tannin; extruded at 40 C; hot-pressed"
    x = dict(diffraction_type="powder", specimen="sheet", radiation="not stated", note=READ_OFF)
    put(s, None, gel, "xrd", *numbers(m["XRD"], 0, 1), instrument="not stated", sample="extruded tanned gel", raw_file=f"{f.name}#XRD#0", form="sheet", prep=how, mix="other", family="animal fibre and hide", cond=x)
    put(s, "leather", "leather, commercial, tanning agent not stated", "xrd", *numbers(m["XRD"], 4, 5), instrument="not stated", sample="pure tanned leather", raw_file=f"{f.name}#XRD#4", form="sheet", prep="tanned; agent not stated", cond=x)
    for j, src in ((0, "DEVRO collagen gel"), (4, "hide powder")):
        put(s, None, gel.replace("collagen gel from bovine hide", src), "dsc", *numbers(m["DSC"], j, j + 1), kind="heat flow mW", instrument="Mettler Toledo DSC 1", sample=src, raw_file=f"{f.name}#DSC#{j}", form="sheet", prep=how, mix="other",
            family="animal fibre and hide", cond=dict(segment="heating", heating_rate_K_min=10, exotherm_direction="up", atmosphere="nitrogen", note=READ_OFF))


def hide_curves():
    """Aluminium NMR, X-ray scattering and damping curves of treated hide, one row per curve."""
    out, zeo, des = [], RAW / "leather_zeolite", RAW / "collagen_des"
    m, d = sheets(next(zeo.glob("*figure_data.xlsx"))), sheets(next(des.glob("*.xlsx")))["DMTA"]

    def row(sid, technique, material, label, sample, cond, inst, note, xu, yu, x, y):
        title, authors, url, _ = record(sid)
        out.append(dict(record_id=f"{sid}-t{len(out):03d}", source_id=sid, technique=technique, material=material, material_label=label, material_family="animal fibre and hide", formula="", composition="", sample=sample, specimen=sample,
                        laboratory=LAB[sid], conditions=cond, instrument=inst, authors="; ".join(authors), publication=NEXT[sid]["paper"], licence_id="CC-BY-4.0", url=url, public_ok=True, measured=True, notes=note, x_unit=xu, y_unit=yu, x=x, y=y, y2=None))
    act = "a zeolite tanning product (Zeology)"
    for j, code, agent, label in ((0, "COL-ZA", act + ", stopped in the acid stage before the tanning was fixed at pH 5", None), (2, "COL-ZB", act, "leather"), (4, "COL-ALF", "aluminium triformate", "leather")):
        y, x = numbers(m["Figure 2 NMR"], j, j + 1)
        row("leather_zeolite", "27Al solid-state NMR", TANNED.format(agent), label, code, "dried, ground below 2 mm, spun at 18 kHz", "Bruker Avance III HD, 700 MHz for 1H", "shows the aluminium of the tanning agent, not the hide; spinning sidebands present", "ppm", "counts", x, y)
    saxs = next(v for k, v in m.items() if k.startswith("Figure 3 SAXS"))
    for j, code, mat, label in ((0, "W_D1", PICKLED, None), (4, "SZ_H1", PICKLED, None), (7, "SZ_h3", TANNED.format(act), "leather"), (11, "W_A2", TANNED.format("chromium(III) sulfate"), "leather"), (15, "W_D2", TANNED.format("a triazine"), "leather")):
        x, y = numbers(saxs, j, j + 1)
        row("leather_zeolite", "SAXS", mat, label, code, "wet, sealed in polyimide film", "NSRRC beamline 23A1, 15 keV", "below 0.0065 the beam stop hides the signal; collagen banding near 65 nm", "q (1/A)", "intensity", x, y)
    for j, src in ((0, "DEVRO collagen gel"), (5, "hide powder")):
        x, y = numbers(d, j, j + 1)
        row("collagen_des", "DMA", f"{src}, dissolved, precipitated with {DES} and chestnut tannin, extruded", None, src, "dual cantilever, 10 K/min", "Mettler Toledo DMA 1", "loss factor only; " + READ_OFF, "C", "tan delta", x, y)
    return pd.DataFrame(out)


# ================================================================ run
def record(sid):
    """Title, authors, link and the licence as the source's own record words it."""
    if sid not in PAPERS:
        return deposit(sid)
    d = json.load(open(ROOT / f"data/licences/{sid}.json"))
    who = json.load(open(ROOT / "data/papers/next_authors.json"))[sid]
    return f'{d["title"]} ({d["citation"].split(" doi:")[0]})', who, f"https://doi.org/{d['doi']}", f'PubMed Central open-access record {d["pmcid"]}: "license_code": "{d["license_code"]}"'


def handover(target):
    t = Path(target)
    info = json.load(open(t / "sources.json"))
    curves = dma_pretoria()
    curves.to_parquet(t / "dma.parquet", index=False)
    hide = hide_curves()
    hide.to_parquet(t / "hide_curves.parquet", index=False)
    for sid, s in NEXT.items():
        title, authors, url, quote = record(sid)
        counts = {"DMA": len(curves)} if sid == "rubber_ssbr_ldh" else hide[hide.source_id == sid].technique.value_counts().to_dict()
        if (OUT / f"{sid}.parquet").exists():
            d = pd.read_parquet(OUT / f"{sid}.parquet")
            assert not d.simulated_flag.any()
            shutil.copyfile(OUT / f"{sid}.parquet", t / "corpus" / f"{sid}.parquet")
            counts |= d.measurement_type.value_counts().to_dict()
        info[sid] = dict(title=title.strip(), authors=authors, url=url, laboratory=LAB[sid], licence_id=s["licence_id"], quote=quote, public_ok=s.get("public_ok", True), measured=True, counts=counts, same_laboratory=[x for g in SAME_LAB if sid in g for x in g if x != sid])
        name = f"{s['kind']}_{s['rec']}.json" if s["kind"] in ("zenodo", "figshare") else f"{sid}.json"
        shutil.copyfile(ROOT / "data/licences" / name, t / "licence_records" / name)
    json.dump(info, open(t / "sources.json", "w"), indent=1, ensure_ascii=False)
    for f in ("soft_next.py", "soft_materials.py", "soft_handover.py"):
        shutil.copyfile(ROOT / "agents" / f, t / "code" / f)
    print(len(info), "sources", sum(sum(i["counts"].values()) for i in info.values()), "records")


def main(what="build", *a):
    from . import harvest
    if what == "handover":
        return handover(*a)
    for sid in a or NEXT:
        if sid in harvest.ADAPTERS:
            try:
                n, how, dups = harvest.build(sid, force=True)
                print(sid, n, how, "repeats or rejected:", len(dups), flush=True)
            except Exception as e:
                print("FAIL", sid, repr(e)[:300], flush=True)


if __name__ == "__main__":
    from agents.soft_next import main as run  # so that the readers register once, under the package name
    run(*sys.argv[1:])
