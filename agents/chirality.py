"""Reference data that tells mirror-image molecules apart: data/chirality/.

    python -I agents/chirality.py DOWNLOADS

DOWNLOADS holds what data/chirality/SOURCES.md lists: annotations.json (PubChem, heading "Optical Rotation"), structures.json ({PubChem number: {title, InChIKey,
SMILES}}), curves.json and mixtures.json (agents/chirality_curves.py), vcd/ (Zenodo 7875469) and benzoin.xlsx (Zenodo 22236481). Every value here was measured.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from rdkit import Chem, RDLogger
from rdkit.Chem.EnumerateStereoisomers import EnumerateStereoisomers

OUT = Path(__file__).resolve().parent.parent / "data" / "chirality"
SOLVENTS = [("acid", r"(?<!c)h\s?cl\b|hydrochloric|hydrogen chloride|h2so4"), ("base", r"naoh|sodium hydroxide|koh|potassium hydroxide|na2co3|sodium carbonate|ammonium hydroxide"),
            ("acetic acid", r"acetic acid|hoac"), ("chloroform", r"chcl3|chloroform|chc13"), ("methanol", r"methanol|meoh|ch3oh|methyl alcohol"), ("DMF", r"dimethyl ?formamide|dmf"),
            ("DMSO", r"dmso|dimethyl sulfoxide"), ("dioxane", "dioxane"), ("pyridine", "pyridine"), ("acetone", "acetone"), ("benzene", r"\bbenzene"), ("toluene", "toluene"),
            ("acetonitrile", "acetonitrile"), ("ether", r"diethyl ether"), ("isooctane", "isooctane"), ("hexane", r"\bhexane"), ("ethyl acetate", "ethyl acetate"),
            ("ethanol", r"(?<!m)ethanol|alcohol|\balc\b|etoh"), ("neat", r"\bneat\b"), ("water", r"water|h2o|\baq|aqueous")]
SIGNED = r"([+\-]\s?\d+(?:[.,]\d+)?)"

HSDB = "Hazardous Substances Data Bank (National Library of Medicine), through PubChem"
CIR = "Cosmetic Ingredient Review, Monosaccharides, Disaccharides, and Related Ingredients, 2014, Table 2"
BIOSYNTH = "Biosynth, Monosaccharides Toolbox, table of specific rotations"
EP = "European Pharmacopoeia range as quoted in EFSA Journal"
LINK = {HSDB: "https://pubchem.ncbi.nlm.nih.gov/", CIR: "https://www.cir-safety.org/sites/default/files/monsac032014FR.pdf", BIOSYNTH: "https://www.biosynth.com/", EP: "https://pmc.ncbi.nlm.nih.gov/articles/PMC7748027/"}

# flat structure and the R/S letters of its stereo centres in the order written. L amino acids, D sugars unless named otherwise.
AMINO = dict(alanine=("CC(N)C(=O)O", "S"), arginine=("NC(CCCNC(=N)N)C(=O)O", "S"), asparagine=("NC(CC(N)=O)C(=O)O", "S"), **{"aspartic acid": ("NC(CC(=O)O)C(=O)O", "S")}, cysteine=("NC(CS)C(=O)O", "R"),
             glutamine=("NC(CCC(N)=O)C(=O)O", "S"), **{"glutamic acid": ("NC(CCC(=O)O)C(=O)O", "S")}, histidine=("NC(Cc1cnc[nH]1)C(=O)O", "S"), isoleucine=("CCC(C)C(N)C(=O)O", "SS"), leucine=("CC(C)CC(N)C(=O)O", "S"),
             lysine=("NCCCCC(N)C(=O)O", "S"), methionine=("CSCCC(N)C(=O)O", "S"), phenylalanine=("NC(Cc1ccccc1)C(=O)O", "S"), proline=("O=C(O)C1CCCN1", "S"), serine=("NC(CO)C(=O)O", "S"),
             threonine=("CC(O)C(N)C(=O)O", "RS"), tryptophan=("NC(Cc1c[nH]c2ccccc12)C(=O)O", "S"), tyrosine=("NC(Cc1ccc(O)cc1)C(=O)O", "S"), valine=("CC(C)C(N)C(=O)O", "S"))
CODE = dict(Ala="alanine", Arg="arginine", Asn="asparagine", Asp="aspartic acid", Cys="cysteine", Gln="glutamine", Glu="glutamic acid", His="histidine", Ile="isoleucine", Leu="leucine", Lys="lysine",
            Met="methionine", Phe="phenylalanine", Pro="proline", Ser="serine", Thr="threonine", Trp="tryptophan", Tyr="tyrosine", Val="valine")
# name, rotation, solvent, temperature, g/100 mL, remark. "" as solvent: the source doesn't say, and the value agrees with water.
ACIDS = [("alanine", 2.42, "water", 25, 10), ("alanine", 2.8, "water", 25, 6), ("alanine", 13.7, "acid", 25, 2.063), ("alanine", 9.55, "acid", 25, None), ("arginine", 26.9, "acid", 20, 1.65),
         ("asparagine", -5.3, "", 20, 1.3), ("asparagine", 34.26, "acid", 20, 2.24), ("aspartic acid", 4.36, "water", 20, None), ("aspartic acid", 25.0, "acid", 20, 1.97), ("cysteine", 6.5, "acid", 25, None),
         ("cysteine", 9.7, "acid", 25, 8), ("cysteine", 13.0, "acetic acid", 25, None), ("glutamic acid", 31.4, "acid", 22.4, None), ("histidine", -39.7, "water", 20, 1.13), ("histidine", -38.95, "", 25, .75),
         ("histidine", 13.34, "acid", 25, None), ("histidine", -10.9, "base", 20, .77), ("isoleucine", 14.0, "", 20, 3), ("isoleucine", 38.1, "acid", 20, 2), ("isoleucine", 40.6, "acid", 20, 4.6),
         ("leucine", -10.8, "", 25, 2.2), ("leucine", 15.1, "acid", 26, None), ("leucine", 7.6, "base", 20, None), ("lysine", 14.6, "", 20, 6.5), ("lysine", 25.9, "acid", 23, 2), ("methionine", -8.2, "", 25, .8),
         ("methionine", 23.4, "acid", 20, 5), ("phenylalanine", -35.1, "", 20, 1.94), ("proline", -80.9, "water", 20, 1), ("proline", -85.0, "", 23.4, None), ("proline", -52.6, "acid", 20, .58),
         ("proline", -93.9, "base", 20, 2.4), ("serine", -6.83, "water", 20, 10), ("serine", 14.45, "acid", 25, None), ("tryptophan", -31.5, "water", 23, 1), ("tryptophan", 2.4, "acid", 20, None),
         ("tryptophan", .15, "base", 20, 2.43), ("tryptophan", 6.1, "base", 20, 11), ("tyrosine", -10.6, "acid", 22, 4), ("valine", 22.9, "acid", 23, .8)]
HEX, PENT, DEOXY = "OCC1OC(O)C(O)C(O)C1O", "OC1COC(O)C(O)C1O", "CC1OC(O)C(O)C(O)C1O"
# name, rotation in water (at rest), source, natural form, whether the source prints the form, isomeric SMILES of the form given
SUGARS = [("glucose", 52.7, CIR, "D", 1, "OC[C@H]1OC(O)[C@H](O)[C@@H](O)[C@@H]1O"), ("galactose", 80.2, CIR, "D", 1, "OC[C@H]1OC(O)[C@H](O)[C@@H](O)[C@H]1O"), ("mannose", 14.2, CIR, "D", 0, "OC[C@H]1OC(O)[C@@H](O)[C@@H](O)[C@@H]1O"),
          ("fructose", -92.0, CIR, "D", 1, "OC[C@@H](O)[C@@H](O)[C@H](O)C(=O)CO"), ("fucose", -75.6, CIR, "L", 1, "C[C@@H]1OC(O)[C@@H](O)[C@H](O)[C@@H]1O"), ("rhamnose", 8.9, CIR, "L", 0, "C[C@@H]1OC(O)[C@H](O)[C@H](O)[C@H]1O"),
          ("ribose", -25.0, CIR, "D", 0, "OC[C@@H](O)[C@@H](O)[C@@H](O)C=O"), ("xylose", 18.6, CIR, "D", 0, "OC[C@@H](O)[C@H](O)[C@@H](O)C=O"), ("arabinose", -105.0, BIOSYNTH, "D", 1, "OC[C@@H](O)[C@@H](O)[C@H](O)C=O"),
          ("sorbose", -42.7, HSDB, "L", 0, "OC[C@H](O)[C@@H](O)[C@H](O)C(=O)CO"), ("sucrose", 66.5, CIR, "D", 1, "OC[C@H]1O[C@@](CO)(O[C@H]2O[C@H](CO)[C@@H](O)[C@H](O)[C@H]2O)[C@@H](O)[C@@H]1O"),
          ("trehalose", 178.0, CIR, "D", 1, "OC[C@H]1O[C@H](O[C@H]2O[C@H](CO)[C@@H](O)[C@H](O)[C@H]2O)[C@H](O)[C@@H](O)[C@@H]1O"), ("maltose", 130.4, CIR, "D", 1, "OC[C@H]1O[C@H](O[C@H]2[C@H](O)[C@@H](O)C(O)O[C@@H]2CO)[C@H](O)[C@@H](O)[C@@H]1O"),
          ("lactose", 52.3, CIR, "D", 1, "OC[C@H]1O[C@@H](O[C@H]2[C@H](O)[C@@H](O)C(O)O[C@@H]2CO)[C@H](O)[C@@H](O)[C@H]1O")]
OTHER = [("(-)-menthol", "(+)-menthol", "CC(C)C1CCC(C)CC1O", "SRR", -48.0, "", 25, None, HSDB), ("(R)-limonene", "(S)-limonene", "CC(=C)C1CCC(C)=CC1", "R", 123.8, "", 19.5, None, HSDB),
         ("(+)-borneol", "(-)-borneol", "CC1(C)C2CCC1(C)C(O)C2", "RRS", 37.7, "ethanol", 20, 5, HSDB), ("L-tartaric acid", "D-tartaric acid", "OC(C(O)C(=O)O)C(=O)O", "RR", 12.5, "water", 20, 20, "Regulation (EU) 231/2012, through PubChem")]
# (-)-menthol: CC(C)[C2 is S][C5 is R]..., the letters follow the order of the atoms in the flat SMILES
TERPENES = dict(R_camphor=("camphor", "R", "S", "CC1(C)C2CCC1(C)C(=O)C2", "RR"), R_carvone=("carvone", "R", "S", "CC(=C)C1CC=C(C)C(=O)C1", "R"), R_limonene=("limonene", "R", "S", "CC(=C)C1CCC(C)=CC1", "R"), R_pulegone=("pulegone", "R", "S", "CC1CCC(=C(C)C)C(=O)C1", "R"),
                S_terpinen_4_ol=("terpinen-4-ol", "S", "R", "CC1=CCC(O)(C(C)C)CC1", "S"), linalyl_acetate=("linalyl acetate", "-", "+", "CC(C)=CCCC(C)(C=C)OC(C)=O", "R"), minus_alpha_terpineol=("alpha-terpineol", "-", "+", "CC1=CCC(C(C)(C)O)CC1", "S"), minus_alpha_thujone=("alpha-thujone", "-", "+", "CC1C(=O)CC2(C(C)C)CC12", "RSR"),
                minus_beta_citronellol=("beta-citronellol", "-", "+", "CC(CCO)CCC=C(C)C", "S"), minus_beta_pinene=("beta-pinene", "-", "+", "C=C1CCC2CC1C2(C)C", "SS"), minus_borneol=("borneol", "-", "+", "CC1(C)C2CCC1(C)C(O)C2", "SSR"),
                minus_bornyl_acetate=("bornyl acetate", "-", "+", "CC(=O)OC1CC2CCC1(C)C2(C)C", "RSS"), minus_citronellal=("citronellal", "-", "+", "CC(CC=O)CCC=C(C)C", "S"), minus_isopinocampheol=("isopinocampheol", "-", "+", "CC1C(O)CC2CC1C2(C)C", "RRSR"),
                minus_isopulegol=("isopulegol", "-", "+", "CC(=C)C1CCC(C)CC1O", "SRR"), minus_linalool=("linalool", "-", "+", "CC(C)=CCCC(C)(O)C=C", "R"), minus_menthol=("menthol", "-", "+", "CC(C)C1CCC(C)CC1O", "SRR"),
                minus_myrtenal=("myrtenal", "-", "+", "O=CC1=CCC2CC1C2(C)C", "SR"), minus_myrtenol=("myrtenol", "-", "+", "OCC1=CCC2CC1C2(C)C", "SR"), minus_perillaldehyde=("perillaldehyde", "-", "+", "CC(=C)C1CCC(C=O)=CC1", "S"),
                minus_perillyl_alcohol=("perillyl alcohol", "-", "+", "CC(=C)C1CCC(CO)=CC1", "S"), minus_verbenone=("verbenone", "-", "+", "CC1=CC(=O)C2CC1C2(C)C", "SS"), plus_alpha_pinene=("alpha-pinene", "+", "-", "CC1=CCC2CC1C2(C)C", "RR"),
                plus_carene=("3-carene", "+", "-", "CC1=CCC2C(C1)C2(C)C", "RS"), plus_endo_fenchol=("fenchol", "+", "-", "CC1(C)C2CCC(C)(C2)C1O", "SRR"), plus_fenchone=("fenchone", "+", "-", "CC1(C)C2CCC(C)(C2)C1=O", "RS"),
                plus_isomenthol=("isomenthol", "+", "-", "CC(C)C1CCC(C)CC1O", "RRS"), plus_neomenthol=("neomenthol", "+", "-", "CC(C)C1CCC(C)CC1O", "SRS"))


def isomer(flat, letters):
    """The isomer whose stereo centres carry these R/S letters, in the order of the atoms."""
    hits = {Chem.MolToSmiles(m) for m in EnumerateStereoisomers(Chem.MolFromSmiles(flat))
            if "".join(c for _, c in Chem.FindMolChiralCenters(m, useLegacyImplementation=False)) == letters}
    if len(hits) != 1:
        raise ValueError(f"{flat} {letters}: {len(hits)} isomers")
    return hits.pop()


def mirror(smiles):
    return Chem.MolToSmiles(Chem.MolFromSmiles(re.sub("@+", lambda m: "@" if m[0] == "@@" else "@@", smiles)))


def key(smiles):
    return Chem.MolToInchiKey(Chem.MolFromSmiles(smiles))


def solvent(text):
    t = text.lower(); hit = [n for n, p in SOLVENTS if re.search(p, t)]
    if len(set(hit) - {"water"}) > 1 or re.search("nitromethane|ethylene dichloride|ethylene chloride|glycerol|buffer|cyclohexane|tetrahydrofuran|carbon tetra|ccl4", t):
        return "mixed"
    return hit[0] if hit else ""


def number(t):
    return float(re.sub(r"\s", "", t).replace(",", "."))


def rotations(text):
    """Every specific rotation at the sodium line in one PubChem annotation."""
    s = re.sub("[−–]", "-", text.replace("\xad", "")); s = re.sub(r"(?<=\d)-(?=\d)", " to ", s)
    remark = bool(re.search(r"/[A-Za-z(+\-][^/]{3,80}(/|$)", re.sub(r"°\s?C/\S*", "", s))) or bool(re.search(r"chloride\)|sulfate|hydrate|tartrate|isomer|[- ]form\b|\bsalt", s, re.I))
    body = re.split(r"max absorption|uv max|sadtler|molecular rotation", s, flags=re.I)[0]
    start = re.search("rotation", body, re.I); body = body[start.start():] if start else body
    hits = [m for m in re.finditer(SIGNED + r"(?:\s?(?:deg|°)?\s?(?:to|and)\s?" + SIGNED + r")?\s*(?:deg|°|degrees)?(?!\s?(?:mg|g|nm|M|N|%|dm))", body) if not re.search(r"[(/±]\s*$", body[max(0, m.start() - 3):m.start()])]
    out = []
    for i, m in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(body)
        tail = body[m.end():end].split(";")[0]; head = body[(hits[i - 1].end() if i else 0):m.start()].split(";")[-1]; near = head + " | " + tail
        if re.search(r"54\d|365|436|656|/hg|molecular|angular|529", near, re.I):
            continue
        T = re.search(r"(\d+(?:\.\d+)?)\s?(?:°|deg)?\s?C\b", near); c = re.search(r"\bc\s?=\s?(\d*\.?\d+)|(\d*\.?\d+)\s?%", near, re.I)
        out.append(dict(value=round(number(m[1]) if not m[2] else (number(m[1]) + number(m[2])) / 2, 3), temperature=float(T[1]) if T and float(T[1]) < 60 else None, solvent=solvent(tail) or solvent(head), c=float(c[1] or c[2]) if c else None, remark=remark))
    return out


def annotations(folder):
    """One row per published value: (compound number, name, text, reference)."""
    a = json.loads((folder / "annotations.json").read_bytes().decode("utf-8", "replace"))
    for e in a["Annotations"]["Annotation"]:
        for d in e["Data"]:
            for s in d.get("Value", {}).get("StringWithMarkup", []):
                yield (e.get("LinkedRecords", {}).get("CID") or [None])[0], e["Name"], s["String"], "; ".join(d.get("Reference") or []), e["SourceName"]


def table(folder):
    rows = []
    def add(name, other, smiles, value, sol, T, c, source, reference="", note="", group="checked by hand"):
        if key(mirror(smiles)) == key(smiles):
            raise ValueError(name + " is its own mirror image")
        rows.append(dict(name=name, mirror_name=other, inchikey=key(smiles), mirror_inchikey=key(mirror(smiles)), smiles=smiles, rotation=value, solvent=sol or "water", solvent_stated=bool(sol), temperature_C=T, g_per_100mL=c, group=group,
                         note=note, source=source, reference=reference, url=LINK.get(source, "https://pubchem.ncbi.nlm.nih.gov/"), measured=True))
    notes = list(annotations(folder))
    def cited(name, value):
        words = {f"{abs(value):g}", f"{abs(value):.1f}", f"{abs(value):.2f}"}
        return next((r for _, n, t, r, _ in notes if name.split()[0].lstrip("()-+LDRS") in n.lower() and any(re.search(rf"(?<![\d.]){re.escape(w)}(?!\d)", t) for w in words)), "")
    for name, v, sol, T, c in ACIDS:
        add("L-" + name, "D-" + name, isomer(*AMINO[name]), v, sol, T, c, HSDB, cited(name, v), "" if sol else "solvent not stated; the value agrees with water")
    add("L-threonine", "D-threonine", isomer(*AMINO["threonine"]), -28.3, "water", 20, None, EP, "PMC7748027", "middle of the range -27.6 to -29.0")
    for name, v, source, form, printed, smiles in SUGARS:
        other = "L" if form == "D" else "D"
        add(f"{form}-{name}", f"{other}-{name}", Chem.CanonSmiles(smiles), v, "water", 20, None, source, cited(name, v) if source == HSDB else "", "value at rest, after the ring forms have settled" * (name not in ("sucrose", "trehalose")) + "; form not printed, the natural one assumed" * (not printed))
    for name, other, flat, letters, v, sol, T, c, source in OTHER:
        add(name, other, isomer(flat, letters), v, sol, T, c, source, cited(name.split("-")[-1].split(")")[-1], v), ("" if sol else "solvent not stated") + "; middle of the published range -45 to -51 (Hawley's Condensed Chemical Dictionary)" * (name == "(-)-menthol") + "; middle of the range +11.5 to +13.5" * (name == "L-tartaric acid"))
    for r in rows:
        if not r["solvent_stated"] and r["name"] in ("(-)-menthol", "(R)-limonene"):
            r["solvent"] = "not stated"
    done = {r["inchikey"][:14] for r in rows}; names = json.loads((folder / "structures.json").read_text()); found = {}
    for cid, name, text, ref, src in notes:
        p = names.get(str(cid))
        if not p or p["InChIKey"][:14] in done:
            continue
        smiles = next((s for s in p["SMILES"] if Chem.MolFromSmiles(s) and key(s) == p["InChIKey"]), None)
        if not smiles or key(mirror(smiles)) == key(smiles) or any(c == "?" for _, c in Chem.FindMolChiralCenters(Chem.MolFromSmiles(smiles), includeUnassigned=True, useLegacyImplementation=False)):
            continue
        for v in rotations(text):
            if v["solvent"] in ("", "mixed") or v["remark"] or not v["value"]:
                continue
            found.setdefault((p["InChIKey"], v["solvent"]), {})[(v["value"], ref)] = (p["title"], Chem.CanonSmiles(smiles), v, src, ref, text)
    for v in found.values():
        v = list(v.values())
        if len({np.sign(a[2]["value"]) for a in v}) > 1:       # two signs in one solvent: one of them is wrong or belongs to another form
            continue
        for title, smiles, a, src, ref, text in v:
            t = title.title() if title.isupper() else title
            add(t, f"mirror image of {t}", smiles, a["value"], a["solvent"], a["temperature"], a["c"], HSDB if "Hazardous" in src else src + ", through PubChem", ref, "source text: " + " ".join(text.split())[:200], "read by program")
    return pd.DataFrame(rows)


GRID = dict(cd=np.arange(190, 401.), vcd=np.arange(1000, 1801, 2.))


def curves(folder):
    """Shapes only, each scaled to length 1: the sources give no path length or use different scales."""
    meta, Y = [], []
    def put(kind, x, y, name, other, smiles, source, url, authors, note=""):
        g = GRID[kind]; v = np.interp(g, x, y, left=np.nan, right=np.nan)
        meta.append(dict(kind=kind, name=name, mirror_name=other, inchikey=key(smiles), mirror_inchikey=key(mirror(smiles)), source=source, url=url, authors=authors, licence="CC BY 4.0", note=note, measured=True))
        Y.append(np.pad((v / np.sqrt(np.nansum(v ** 2))).astype("float32"), (0, 401 - len(g)), constant_values=np.nan))
    for code, colours in json.loads((folder / "curves.json").read_text()).items():
        form, aa = code.split("-")
        if aa == "Tyr":                 # noise
            continue
        x = np.arange(190, 261); lo = dict(Phe=212, Arg=198).get(aa, 190); name = CODE[aa]; smiles = isomer(*AMINO[name]); pick = (x >= lo)
        y = np.mean([np.array(v) / np.abs(np.array(v)[pick]).max() for k, v in sorted(colours.items()) if aa != "Lys" or k == "purple"], axis=0)
        put("cd", x[pick], y[pick], f"{form}-{name}", f"{'D' if form == 'L' else 'L'}-{name}", smiles if form == "L" else mirror(smiles), "figshare 14123663", "https://doi.org/10.1098/rsos.201963", "Ding, Ying, Zhao", "in water, read off the published figure; mean of the concentrations")
    b = pd.read_excel(folder / "benzoin.xlsx", header=None).iloc[:, :3].apply(pd.to_numeric, errors="coerce").dropna().sort_values(0)
    put("cd", b[0], b[1], "(S)-benzoin", "(R)-benzoin", isomer("O=C(c1ccccc1)C(O)c1ccccc1", "S"), "Zenodo 22236481", "https://zenodo.org/records/22236481", "Salib, Gartshore, Molinski")
    for stem, t in TERPENES.items():
        f = pd.read_csv(folder / "vcd" / f"{stem}_IR_VCD.csv", header=None).to_numpy(float); f = f[np.argsort(f[:, 0])]; name, a, o, flat, letters = t; w = (f[:, 0] > 990) & (f[:, 0] < 1810)
        put("vcd", f[w, 0], f[w, 2], f"({a})-{name}", f"({o})-{name}", isomer(flat, letters), "Zenodo 7875469", "https://zenodo.org/records/7875469", "Vermeyen, Batista, Valverde and others")
    return meta, np.array(Y)


# Measured samples kept apart from the table, to score the reader. form, value, solvent, temperature, source. "" as solvent: not stated on the page.
SAMPLES = [("borneol", "(-)-borneol", -37.7, "ethanol", 20, HSDB), ("methionine", "D-methionine", -21.19, "acid", 25, HSDB), ("methionine", "D-methionine", 8.12, "water", 25, HSDB + "; solvent not stated, read as water"),
           ("asparagine", "D-asparagine", 5.41, "water", 20, HSDB + "; solvent not stated, read as water"), ("arabinose", "L-arabinose", 104.5, "water", 20, BIOSYNTH), ("fucose", "D-fucose", 76.0, "water", 20, CIR),
           ("propoxyphene", "Levopropoxyphene", -68.2, "chloroform", 25, HSDB)]
SAMPLES += [(n, "L-" + n, v, sol, 20, f"EFSA Journal, commercial additive, https://pmc.ncbi.nlm.nih.gov/articles/{pmc}/; solvent not stated on the page, taken from the pharmacopoeia method")
            for n, sol, pmc, vs in (("valine", "acid", "PMC7448097", (28.1, 28.9)), ("valine", "acid", "PMC7659522", (27.7, 28.1)), ("tryptophan", "water", "PMC7009235", (-31.4, -30.8)), ("isoleucine", "acid", "PMC7448080", (38.9, 39.2)),
                                    ("arginine", "acid", "PMC7010197", (27.4, 27.5)), ("arginine", "acid", "PMC11464981", (26.7, 27.2)), ("methionine", "acid", "PMC7008790", (23.3, 23.7)), ("lysine", "acid", "PMC7448060", (21.0, 21.1))) for v in vs]


def tests(folder):
    pd.DataFrame(SAMPLES, columns=["molecule", "form", "rotation", "solvent", "temperature_C", "source"]).to_csv(OUT / "test_rotations.csv", index=False)
    b = pd.read_excel(folder / "benzoin.xlsx", header=None).iloc[:, :3].apply(pd.to_numeric, errors="coerce").dropna().sort_values(0)
    mix = [dict(molecule=CODE[m["aa"]], mM=m["mM"], L=int(m["L_D"].split(":")[0]), y=m["y"]) for m in json.loads((folder / "mixtures.json").read_text())]
    (OUT / "test_curves.json").write_text(json.dumps(dict(about="Circular dichroism, 190 to 260 nm in steps of 1 nm, arbitrary units, read off the figures of Ding, Ying, Zhao 2021 (doi 10.1098/rsos.201963, CC BY 4.0). L: per cent of the L form.",
                                                          mixtures=mix, benzoin_R=dict(about="Salib, Gartshore, Molinski, Zenodo 22236481, CC BY 4.0", x=[float(v) for v in b[0]], y=[round(float(v), 4) for v in b[2]])), separators=(",", ":")))


def main(folder):
    RDLogger.DisableLog("rdApp.*"); OUT.mkdir(parents=True, exist_ok=True)
    t = table(folder); t.to_csv(OUT / "rotations.csv", index=False)
    meta, Y = curves(folder); tests(folder)
    np.savez_compressed(OUT / "curves.npz", y=Y.astype("float32"), meta=json.dumps(meta))
    print(len(t), "rotations of", t.inchikey.nunique(), "forms;", pd.Series([m["kind"] for m in meta]).value_counts().to_dict(), "curves")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
