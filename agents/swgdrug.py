"""Infrared and electron-impact mass spectra of medicines from SWGDRUG, the forensic working group on seized drugs.

python -m agents.swgdrug      swgdrug_infrared.parquet and swgdrug_ms.parquet, in the columns of molecules/infrared.parquet and molecules/ms.parquet

LICENCE: none is stated ("All rights Reserved"; the libraries are "available for download"). The project owner decided on 2027-01-01 to train on them privately
and to ask for permission. So they stay out of the public repository and out of any model that is shared (public_ok is False on every row).
Taken: the common drugs of data/drugs/common_drugs.csv and the other medicines of MSnLib's drug collection. The many designer drugs are left out.
A name is turned into a structure only when it equals a listed name; for mass spectra the formula in the file must agree as well.
"""
import re, zipfile

import numpy as np
import pandas as pd

from .drugs import DEST, common, wanted
from .harvest import OUT, RAW
from .molecules7 import tidy

LICENCE = "not stated; training only, under the project owner's decision of 2027-01-01, never shared"
SALT = r"di-?hcl|mono-?hydrochloride|dimesylate|dipotassium|pentahydrate|hemipentahydrate|hexahydrate|hemifumarate|levulinate|hydrochloride|hydrobromide|hcl|hbr|sulfate|sulphate|phosphate|dibasic|monobasic|tartrate|bitartrate|maleate|fumarate|succinate|citrate|oxalate|mesylate|sodium|potassium|calcium|hemihydrate|monohydrate|dihydrate|trihydrate|hydrate|anhydrous|base|salt|hemi|free|acid form"
# "acetate" is not in the list: testosterone acetate is an ester, another molecule
SALTS = re.compile(rf"(?<![\w-])(?:{SALT})(?![\w-])", re.I)


def clean(n):
    return re.sub(r"\s+", " ", re.sub(r"[()\[\],;]+\s*$", "", n.strip().lower())).strip()


def lookup():
    """name -> (key, smiles) for the wanted molecules; our own list first, then the one preferred name PubChemLite has."""
    p = pd.read_csv(RAW / "pubchemlite/p.csv", dtype=str, usecols=["InChIKey", "SMILES", "Synonym"]).dropna()
    p["key"] = p.InChIKey.str[:14]
    p = p[p.key.isin(wanted()[1])]
    more = {"5,5-diphenylhydantoin": "phenytoin", "amoxycillin": "amoxicillin", "lysergic acid diethylamide": "lsd", "gamma-hydroxybutyric acid": "ghb", "pcp": "phencyclidine", "norephedrine": "phenylpropanolamine"}
    d = {clean(n): (k, s) for n, k, s in zip(p.Synonym, p.key, p.SMILES)}
    for r in common().itertuples():
        for n in [r.name, *r.aliases.split("|")]:
            if n:
                d[clean(n)] = (r.key, r.smiles)
    d.update({a: d[b] for a, b in more.items() if b in d})
    return d


def find(name, table):
    """The molecule of a name as written, or without its salt and the sign of its mirror image."""
    n = clean(name)
    bare = clean(SALTS.sub(" ", n))
    for q in (n, bare, re.sub(r"^(?:\((?:\d+[a-z]?[rs],?)+\)-?|\(?[+-]\)?-|\(?±\)?-?|d,?l-|[dl]-|(?:r|s)-|\([rs]\)-?|racemic )+", "", bare)):
        if q in table:
            return table[clean(q)]


def asdf(text):
    """(x, y) of an evenly spaced JCAMP block with plain numbers."""
    head = dict(re.findall(r"^##([A-Z]+)=\s*([-\d.E+]+)\s*$", text, re.M))
    body = text.split("##XYDATA=(X++(Y..Y))", 1)[1].split("##END", 1)[0]
    y, starts = [], []
    for line in body.strip().splitlines():
        v = re.findall(r"[+-]?[\d.]+(?:E[+-]?\d+)?", line)
        starts.append((float(v[0]), len(y)))
        y += map(float, v[1:])
    x = np.linspace(float(head["FIRSTX"]), float(head["LASTX"]), int(head["NPOINTS"]))
    assert len(y) == len(x), (len(y), len(x))
    assert max(abs(x[i] - a) for a, i in starts if i < len(x)) < 1
    return x, np.array(y) * float(head["YFACTOR"])


def infrared(table):
    from rdkit.Chem import MolFromSmiles
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    z, rows, missed = zipfile.ZipFile(RAW / "swgdrug/ir.zip"), [], []
    for n in sorted(z.namelist()):
        text = z.read(n).decode("latin1").replace("\r\n", "\n")
        title = re.search(r"##TITLE=(.*)", text)[1].strip()
        name = re.sub(r"\s*\(Lot.*$", "", title, flags=re.I)
        hit = find(name, table)
        if not hit:
            missed.append(name)
            continue
        assert re.search(r"##YUNITS=(.*)", text)[1].strip().upper() == "ABSORBANCE", n
        x, y = asdf(text)
        g = np.arange(max(600, 4 * np.ceil(x.min() / 4)), 3801, 4.0)
        rows.append(dict(authors="SWGDRUG", instrument=(re.search(r"##SPECTROMETER/DATA SYSTEM=(.*)", text) or ["", ""])[1].strip(), sampling="ATR", sample=title, source_id="swgdrug_ir", accession="swgdrug_ir:" + n[1:4], name=name, smiles=hit[1], inchikey=hit[0],
                         formula=CalcMolFormula(MolFromSmiles(hit[1])) if hit[1] else "", wavenumber=np.float32(g), absorbance=np.float32(np.interp(g, x, y)), bands_cm1=np.array([]), bands_strength=np.array([], str), record_id=f"swgdrug_ir-{n[1:4]}", inchikey14=hit[0],
                         technique="infrared", measured=True, licence_id=LICENCE, url="https://www.swgdrug.org/ir.htm", public_ok=False))
    return pd.DataFrame(rows), missed


def mass(table):
    from rdkit.Chem import MolFromSmiles
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    z = zipfile.ZipFile(RAW / "swgdrug/ms.zip")
    cols = pd.read_parquet(OUT / "molecules/ms.parquet", filters=[("ionisation", "==", "EI-B")]).columns
    rows, wrong = [], []
    for text in re.split(r"(?=##TITLE=)", z.read(z.namelist()[0]).decode("latin1").replace("\r\n", "\n"))[1:]:
        f = lambda k: (re.search(rf"^##{re.escape(k)}=(.*)$", text, re.M) or ["", ""])[1].strip()
        name, hit = f("CAS NAME"), None
        hit = find(name, table)
        if not hit or not hit[1]:
            continue
        m = CalcMolFormula(MolFromSmiles(hit[1]))
        same = lambda q: sorted((e, int(k or 1)) for e, k in re.findall(r"([A-Z][a-z]?)(\d*)", q))
        if same(m.split("+")[0].split("-")[0]) != same(f("MOLFORM")):
            wrong.append((name, f("MOLFORM"), m))
            continue
        p = np.array([q.split() for q in text.split("##XYDATA=(XY..XY)", 1)[1].split("##", 1)[0].strip().splitlines()], float)
        mz, inten = tidy(p[:, 0], p[:, 1])
        i = re.search(r"##TITLE=(?:Library Entry )?(\S.*)", text)[1].strip()
        rows.append(dict(dict.fromkeys(cols, ""), record_id=f"swgdrug_ms-{i:0>4}", source_id="swgdrug_ms", accession=f"swgdrug_ms:{i}", inchikey=hit[0], inchikey14=hit[0], name=name, smiles=hit[1], formula=m, pubchem_cid=np.nan, material_label=None, technique="GC-MS", ms_level="MS",
                         ion_mode="positive", ionisation="EI", collision_energy="70 eV", precursor_mz=np.nan, retention_index=np.nan, contributor="SWGDRUG", authors="SWGDRUG, library 3.14", licence_id=LICENCE, url="https://www.swgdrug.org/ms.htm", measured=True, derivative=False,
                         notes="collision energy is the usual one, the file does not state it", mz=mz, intensity=inten, public_ok=False))
    return pd.DataFrame(rows), wrong


def main():
    t, c = lookup(), set(common().key)
    d, missed = infrared(t)
    m, wrong = mass(t)
    old = pd.read_parquet(OUT / "molecules/ms.parquet", columns=["inchikey14", "ionisation"])
    ei = set(old.inchikey14[old.ionisation.str.contains(r"(?:^|-)EI(?:$|-)")])
    for n, q in (("swgdrug_infrared", d), ("swgdrug_ms", m)):
        q["common_drug"] = q.inchikey14.isin(c)
        q = q.drop_duplicates("record_id")
        q.to_parquet(DEST / f"{n}.parquet", compression="zstd", index=False)
        print(n, len(q), "spectra,", q.inchikey14.nunique(), "molecules,", q.inchikey14[q.common_drug].nunique(), "common drugs")
    print("common drugs with GC-MS:", len(ei & c), "->", len((ei | set(m.inchikey14)) & c))
    print("formula disagrees:", len(wrong), wrong[:12])
    return d, m, missed


if __name__ == "__main__":
    main()
