"""Mass spectra and NMR spectra of molecules: read each cleared source into two tables, with the source and the authors on every row.

usage: python -m agents.molecules [fetch|ms|nmr|links]      (no argument = everything)

corpus/molecules/ms.parquet         one row per mass spectrum (stick spectrum: mz[], intensity[])
corpus/molecules/nmr.parquet        one row per one-dimensional NMR spectrum (peak list: shift_ppm[], multiplicity[], coupling_hz[], atoms[])
corpus/molecules/links.parquet      which corpus material goes with which molecule, and how (the substance itself, monomer, additive, ...)
corpus/molecules/molecules.parquet  one row per molecule: name, structure, PubChem number, how many spectra

A molecule is recognised by its InChIKey. Its first block (inchikey14) is the skeleton without stereochemistry; links use it, because NMR and mass
spectra of mirror images are the same and many sources leave the stereochemistry out.
Two-dimensional NMR is left out. Computed spectra are left out: nmrshiftdb2 stores predictions beside the measured ones and says which program made them.
"""
import ast, json, re, sys, zipfile
from collections import defaultdict
import numpy as np, pandas as pd
from scipy.ndimage import maximum_filter1d, minimum_filter1d

from .agilent import read_run
from .fetch import fetch_file, plan
from .harvest import OUT, RAW, ROOT

DATA, DEST = ROOT / "data/molecules", OUT / "molecules"


def _z(rec, title, by, lic="CC-BY-4.0", quote=None, files=None, **kw):
    return dict(kind="zenodo", rec=str(rec), patterns=files or [], licence_id=lic, url=f"https://zenodo.org/records/{rec}", title=title, by=by, quote=quote, **kw)


SOURCES = {
    "massbank": _z(24082491, "MassBank, release 2026.11", "MassBank consortium; every record names its own authors", "per record",
                   note="Licence is per record: CC BY, CC0, CC BY-SA, CC BY-NC, CC BY-NC-SA, dl-de/by-2-0. CC BY-NC-ND: for training only, never shared in any changed form."),
    "massbank_pubchem": _z(24100740, "MassBank to PubChem deposition files", "LCSB-ECI, PubChem and the MassBank consortium", files=[r"MSMS_20261109\.csv$"], role="index",
                           note="The list from which MassBank spectra are put into PubChem. Used to check that a spectrum here is one PubChem shows."),
    "pubchemlite": _z(24777699, "PubChemLite for Exposomics, 27 November 2026", "LCSB-ECI and PubChem", role="index",
                      note="About half a million PubChem compounds with number, name and structure. Gives the PubChem numbers that MassBank does not."),
    "recetox_exposome": _z(14285896, "RECETOX Exposome HR-[EI+]-MS library", "Price et al., RECETOX, Masaryk University", "CC-BY-NC-4.0",
                           note="Zenodo's licence field says CC BY 4.0, the description and every record say CC BY-NC. The stricter one is applied."),
    "recetox_metabolome": _z(14291323, "RECETOX Metabolome HR-[EI+]-MS library", "Biomarker Analytical Laboratories, RECETOX, Masaryk University", "CC-BY-NC-4.0",
                             note="Same licence conflict, same choice. Most of these are silylated derivatives, not the free molecule; the structure given is the derivative's."),
    "plastic_migrants": _z(20276854, "Mass spectral library of plastic migrants (GC-DBDI-HRMS)", "Blázquez-Martín, Jiménez-Salcedo, García-Barrasa, Tena", files=[r"\.msp$"]),
    "polymer_oligomer_ms": _z(13134611, "HPLC-MS and MS/MS of PLA, PCL and PET oligomers", "Douki"),
    "tattoo_pigment_ms": _z(4998084, "Pyrolysis GC-MS libraries of tattoo pigments and polymers", "Schreiver, Hutzler, Luch", "CC0-1.0", files=[r"\.MSP$"]),
    "alm_pygcms": _z(17401864, "Thermodesorption and pyrolysis GC-MS of PS and PVC", "Luthi-Maire, Rondinelli, Kaur, diCenzo, Greener, Gigault", files=["^$"],
                     note="8.7 GB of raw runs. 18 pyrolysis runs were taken out of the two zip files, one or two per temperature."),
    "nmrshiftdb2": dict(kind="web", url="https://nmrshiftdb.nmr.uni-koeln.de", licence_id="nmrshiftdb2 Database License", title="nmrshiftdb2, files of 2026-03-15",
                        by="nmrshiftdb2 contributors; submitter and literature reference on every spectrum",
                        licence_url="https://huggingface.co/datasets/structure-epflai/experimental-nmr-ms-pairings/raw/main/licenses/nmrshiftdb2-data-license.txt", licence_ext=".txt",
                        files={f: f"https://sourceforge.net/projects/nmrshiftdb2/files/data/{f}/download" for f in ("nmrshiftdb2withsignals.sd", "nmrshiftdb2.nmredata.sd")},
                        note="The open database licence (ODbL) plus one condition: software that relies on the data must be under an OSI-approved open-source licence. "
                             "A database made from it stays under the same licence. The spectra submitted under the name sdbs are left out: they come from the "
                             "Japanese SDBS database, whose own terms forbid bulk reuse, and this licence says it does not cover the contents."),
    "nmrexp": _z(17296666, "NMRexp, experimental NMR data read from supporting information, 2010 to 2024", "Wang, Zhu; the paper is named on every spectrum", files=[r"_1004\.parquet$"],
                 note="Peak lists that software read out of papers. The authors checked samples of it and report 98 % of the structures right, so about 1 in 50 is on the wrong molecule."),
}
SOURCES["mona"] = dict(kind="by hand", rec="", patterns=[], licence_id="CC-BY-4.0", url="https://mona.fiehnlab.ucdavis.edu", title="MoNA, seven electron-impact spectra", by="named per spectrum", quote=None,
                       note="Read in a browser on 25 December 2026 for molecules that no other source had. Peaks below 0.5 % of the largest were dropped and m/z is rounded to 0.1. PubChem gives the licence as CC BY 4.0. "
                            "MoNA's computed spectra were not taken, although PubChem lists some of them as experimental.")
SOURCES["eliquid_ms"] = dict(kind="by hand", rec="7738079", patterns=[], licence_id="CC-BY-4.0", url="https://zenodo.org/records/7738079", title="Electron-impact spectra of compounds in e-liquids", by="Rodriguez, Cobo Golpe, Ramil", quote='"license": {"id": "cc-by-4.0"}',
                              note="Added in version 6 by agents/tables6.py. Named by library match, not with pure standards.")
SOURCES["hmdb"] = dict(kind="by hand", rec="", patterns=[], licence_id="HMDB terms (non-commercial)", url="https://hmdb.ca", title="Human Metabolome Database, NMR line lists as PubChem shows them", by="Human Metabolome Database (no person named)", quote=None,
                       note="Read in a browser on 25 December 2026 for molecules without a 1H or 13C spectrum. Free to use; commercial use needs permission. For training only, not for sharing: the instruments suggest that most came from SDBS. "
                            "1H lists hold every line of a multiplet, not its centre. Lines below 2 % were dropped.")

HELD = {
    "SpectraBase (Wiley)": "PubChem shows pictures of and links to its spectra. Its agreement (section 4e) forbids machine learning use, so it is out even for private training.",
    "SDBS": "Terms cap downloads per day and forbid bulk collection. View only.",
    "NIST WebBook and NIST mass spectral library": "Standard Reference Data. NIST's notice forbids storing it in a retrieval system without permission, so it is out even for private training. The copy on Zenodo (12786324) is not used either.",
    "BMRB metabolomics": "The data policy says free of charge, but gives no licence.",
    "NP-MRD": '"Creative Commons Attribution-NonCommercial 4.0 International License" (its About page). Used only to test the structure check on isolated natural products, never shared. Many of its assignment tables repeat the same shifts across unrelated molecules and look computed, though nothing in them says so; ident/structure_test.py leaves those out.',
    'Chemotion infrared collection': '(10.22000/OGoEQGlsZGElrgst): "Creative Commons Attribution Share Alike 4.0 International", 4,183 measured spectra of organic compounds. Downloaded by hand on 26 December 2026; sets and tests the infrared limits of the structure check. Not in the repository.',
    'Chemotion mass spectrometry collection': '(10.35097/1663): "Creative Commons Attribution Non Commercial Share Alike 4.0 International", 599 sets. Downloaded by hand on 30 December 2026 and prepared for corpus version 7, see SOURCES_7.md.',
    "Zenodo 18386647 (pyrolysis GC-MS of pristine and aged polymers)": "CC BY-NC-SA 4.0, but the deposit holds one small PDF and no spectra.",
    "Zenodo 12697969 (pyrolysis of plastics in soil)": "No licence in the record. Used for training only, in the techniques tables (agents/techniques.py), never shared.",
}
MS_COLUMNS = ["record_id", "source_id", "accession", "inchikey", "name", "smiles", "formula", "pubchem_cid", "material_label", "sample", "technique", "ms_level", "ion_mode", "ionisation",
              "collision_energy", "precursor_mz", "adduct", "instrument", "instrument_type", "chromatography", "retention_time", "retention_index", "splash",
              "contributor", "authors", "publication", "licence_id", "url", "measured", "derivative", "notes", "mz", "intensity"]


def text(v):
    return re.sub(r"\s+", " ", str(v)).strip() if v is not None else ""


def technique(kind, level):
    """One word for how the spectrum was made, from MassBank's instrument type (separation-ionisation-analyser)."""
    k = kind.upper()
    msms = level not in ("MS", "")
    if k.startswith("GC"):
        return "GC-MS (EI)" if "-EI-" in k else "GC-MS/MS (soft ionisation)" if msms else "GC-MS (soft ionisation)"
    if k.startswith(("LC", "CE")):
        return "LC-MS/MS" if msms else "LC-MS"
    if k.startswith("MALDI"):
        return "MALDI-MS"
    if k.startswith("EI"):
        return "EI-MS (direct inlet)"
    return "MS/MS (direct infusion)" if msms else "MS (soft ionisation, direct)"


def number(v):
    m = re.search(r"-?\d+(\.\d+)?", str(v or ""))
    return float(m[0]) if m else np.nan


def massbank():
    path = next((RAW / "massbank").glob("*.zip"))
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if not n.endswith(".txt"):
                continue
            t = z.read(n).decode("utf8", "replace")
            if not t.startswith("ACCESSION:") or "\nDEPRECATED:" in t[:400]:
                continue
            head, _, peaks = t.partition("PK$PEAK:")
            f, sub = {}, {}
            for line in head.splitlines():
                k, _, v = line.partition(": ")
                f.setdefault(k, v)
                if k in ("AC$MASS_SPECTROMETRY", "AC$CHROMATOGRAPHY", "MS$FOCUSED_ION", "CH$LINK"):
                    a, _, b = v.partition(" ")
                    sub.setdefault(a, b)
            p = np.array([[float(x) for x in l.split()[:2]] for l in peaks.splitlines()[1:] if l.startswith("  ")])
            if not len(p):
                continue
            acc, level, kind = f["ACCESSION"], sub.get("MS_TYPE", ""), f.get("AC$INSTRUMENT_TYPE", "")
            cid = re.search(r"CID:(\d+)", sub.get("PUBCHEM", ""))
            na = lambda v: "" if v in (None, "N/A", "NA") else v
            yield dict(accession=acc, inchikey=na(sub.get("INCHIKEY")), inchi=na(f.get("CH$IUPAC")), name=f.get("CH$NAME", ""), smiles=na(f.get("CH$SMILES")), formula=na(f.get("CH$FORMULA")),
                       pubchem_cid=int(cid[1]) if cid else None, technique=technique(kind, level), ms_level=level, ion_mode=sub.get("ION_MODE", "").lower(),
                       ionisation=sub.get("IONIZATION", kind), collision_energy=sub.get("COLLISION_ENERGY") or sub.get("IONIZATION_ENERGY", ""),
                       precursor_mz=number(sub.get("PRECURSOR_M/Z")), adduct=sub.get("PRECURSOR_TYPE", ""), instrument=f.get("AC$INSTRUMENT", ""), instrument_type=kind,
                       chromatography=sub.get("COLUMN_NAME", ""), retention_time=sub.get("RETENTION_TIME", ""), retention_index=number(sub.get("KOVATS_RTI")),
                       splash=f.get("PK$SPLASH", ""), contributor=acc.split("-")[1], authors=f.get("AUTHORS", ""), publication=f.get("PUBLICATION", ""), licence_id=f["LICENSE"],
                       url=f"https://massbank.eu/MassBank/RecordDisplay?id={acc}", mz=p[:, 0], intensity=p[:, 1])


def msp(path):
    """NIST-style text library: one block per spectrum."""
    for block in re.split(r"(?im)^(?=name:)", path.read_text(encoding="utf8", errors="replace")):
        lines = block.strip().splitlines()
        f, p = {}, []
        for l in lines:
            m = re.match(r"^\s*(-?\d+(?:\.\d+)?)[\s;]+(\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)", l)
            if m and "num peaks" in f:
                p.append((float(m[1]), float(m[2])))
            elif ":" in l:
                k, _, v = l.partition(":")
                f[k.strip().lower()] = v.strip()
        if p:
            p = np.array(p)
            yield f, p[p[:, 1] > 0]


def recetox(sid):
    for f, p in msp(next((RAW / sid).glob("*.msp"))):
        yield dict(accession=f"{sid}:{f['name']}", inchikey=f.get("inchikey", ""), name=f["name"], smiles=f.get("smiles", ""), formula=f.get("formula", ""), technique="GC-MS (EI)",
                   ms_level="MS", ion_mode="positive", ionisation="EI", collision_energy="70 eV", precursor_mz=number(f.get("precursormz")), adduct=f.get("precursortype", ""),
                   instrument=f.get("instrument", ""), instrument_type="GC-EI-Orbitrap", retention_time=f"{f.get('retentiontime', '')} min", retention_index=number(f.get("retentionindex")),
                   contributor="RECETOX", authors=f.get("authors", ""), mz=p[:, 0], intensity=p[:, 1])


def plastic_migrants():
    for f, p in msp(next((RAW / "plastic_migrants").glob("*.msp"))):
        yield dict(accession=f"plastic_migrants:{f['name']}", inchikey=f.get("inchikey", ""), name=f["name"], smiles=f.get("smiles", ""), formula=f.get("formula", ""),
                   technique="GC-MS (soft ionisation)", ms_level="MS", ion_mode="positive", ionisation="DBDI", instrument="GC-DBDI-Q-Orbitrap", instrument_type="GC-DBDI-Orbitrap",
                   retention_time=f"{f.get('retentiontime', '')} min", contributor="Universidad de La Rioja", mz=p[:, 0], intensity=p[:, 1])


def polymer_oligomer_ms():
    """Sheets are named by polymer and number of units, e.g. "spec ms2 PLA4 pos add NH4+". Two sheets hold a chromatogram under a spectrum's header; both start at 0 minutes."""
    for path in sorted((RAW / "polymer_oligomer_ms").glob("*.xlsx")):
        for sheet, d in pd.read_excel(path, sheet_name=None, header=None, engine="openpyxl").items():
            p = d.apply(pd.to_numeric, errors="coerce").dropna().to_numpy(float)
            poly = re.search(r"P(LA|CL|ET)", sheet + path.name)[0]
            if p[0, 0] < 1:
                print("polymer_oligomer_ms: not a mass spectrum, left out:", sheet)
                continue
            units = re.search(r"P(?:LA|CL|ET)(\d)", sheet)
            neg, level = "neg" in path.name, "MS2" if "ms2" in path.name else "MS"
            scan = "neutral-loss scan 72" if "NL72" in path.name else "precursor-ion scan" if "precusor" in path.name else "product-ion scan" if level == "MS2" else "full scan"
            add = re.search(r"add (Na|NH4)\+", sheet)
            yield dict(accession=f"polymer_oligomer_ms:{sheet.strip()}", name=f"{poly} oligomer" + (f", {units[1]} units" if units else ""), material_label={"PLA": "PLA", "PET": "PET", "PCL": "other polymer"}[poly],
                       sample=f"{poly} soluble oligomers from aged nanoplastic", technique="LC-MS/MS" if scan != "full scan" else "LC-MS", ms_level=level, ion_mode="negative" if neg else "positive",
                       ionisation="ESI", adduct=f"[M+{add[1]}]+" if add else "", instrument="triple quadrupole (HPLC-MS/MS)", instrument_type="LC-ESI-QQQ", contributor="CEA Grenoble (Douki)",
                       notes=f"{scan}; profile data, not peak-picked; {sheet.strip()}", mz=p[:, 0], intensity=p[:, 1])


TATTOO_POLYMERS = {"Silicon Oil": "silicone", "Polyethylene glycol 200": "other polymer", "Polyvinylpyrrolidone": "other polymer"}


def tattoo_pigment_ms():
    for path in sorted((RAW / "tattoo_pigment_ms").glob("*.MSP")):
        whole = "AMS" in path.name  # AMS = average mass spectrum of a whole pyrogram; the other library holds single pyrolysis products
        seen = defaultdict(int)
        for f, p in msp(path):
            n = text(f["name"])
            if n == "deleted":
                continue
            seen[n] += 1
            yield dict(accession=f"tattoo_pigment_ms:{'run' if whole else 'product'}:{n}:{seen[n]}", name=n, material_label=TATTOO_POLYMERS.get(n, "pigment or paint" if "igment" in n else None),
                       sample=n, technique="Py-GC-MS (EI), average of the run" if whole else "Py-GC-MS (EI), one pyrolysis product", ms_level="MS", ion_mode="positive", ionisation="EI",
                       collision_energy="70 eV", instrument="GC-MS with pyrolyser (see paper)", instrument_type="Py-GC-EI-Q", contributor="BfR Berlin (Schreiver)",
                       notes="unidentified pyrolysis product" if "unknown prod" in n else "", mz=p[:, 0], intensity=p[:, 1])


ALM = [  # run name -> what was pyrolysed, taken from the authors' read-me
    (r"^PS_1_50", "PS", "polystyrene", None), (r"^PVCj", "PVC", "PVC (code PVCj)", None), (r"_bsPVC_", "PVC", "PVC (code bsPVC)", None),
    (r"_PP_2-3_100_PS_3-2_20", "mixture", "PP 100 ng + PS 20 ng", {"PP": 100, "PS": 20}), (r"^cupVide|^Blc_", "blank", "empty cup or solvent blank", None)]


def pyrolysis_spectra(t, mz, M, block=5, wide=41, near=15, top=12):
    """Background-corrected sum spectrum of a full-scan pyrolysis run, then the spectra at its largest chromatogram peaks, as (retention time or None, m/z, intensity).

    M has one row per scan and one column per unit mass. `block` scans are averaged first; a background that lasts longer than `wide` of those steps is taken off,
    and two peaks lie at least `near` steps apart. The defaults are for about 15 scans a second: 0.3 s, 13 s and 5 s."""
    n = len(M) // block
    B, tb = M[:n * block].reshape(n, block, -1).mean(1), t[:n * block].reshape(n, block).mean(1)
    B = B - maximum_filter1d(minimum_filter1d(B, wide, axis=0), wide, axis=0)  # column bleed (m/z 207, 281) rises through the run
    tic, s = B.sum(1), B.sum(0)
    out = [(None, mz[s > 0], s[s > 0])]
    free = np.ones(n, bool)
    for _ in range(top):
        i = int(np.argmax(np.where(free, tic, -1)))
        if tic[i] < 0.01 * tic.max():
            break
        free[max(0, i - near):i + near + 1] = False
        p = np.clip(B[i] - np.minimum(B[max(0, i - near)], B[min(n - 1, i + near)]), 0, None)
        if p.max() <= 0:
            continue
        k = p > 0.002 * p.max()
        out.append((tb[i], mz[k], p[k]))
    return out


def alm_pygcms(top=12):
    """Each run gives its background-corrected sum spectrum and the spectra at its largest chromatogram peaks. Unit mass resolution (triple quadrupole, full scan)."""
    for sf in sorted((RAW / "alm_pygcms").glob("*MSScan.bin")):
        run = sf.name.split("__")[0]
        lab, what, mix = next((a, b, c) for rx, a, b, c in ALM if re.search(rx, run))
        temp = re.search(r"p2-\d+-(\d+)_|_320_(\d+)_|pyQ_(\d+)_", run)
        pre = re.search(r"p2-(\d+)-|pyQ_(\d+)_", run)
        scans, spectrum = read_run(sf, sf.with_name(run + "__MSPeak.bin"))
        lo, hi = int(scans["mz_min"][0]), int(scans["mz_max"][0])
        M = np.zeros((len(scans), hi - lo + 2), "f4")
        for i, s in enumerate(scans):
            x, y = spectrum(s)
            np.add.at(M[i], np.clip(np.rint(x).astype(int) - lo, 0, hi - lo + 1), y)
        (_, mz, s), *peaks = pyrolysis_spectra(scans["time_min"], np.arange(lo, hi + 2.), M, top=top)
        base = dict(material_label=lab, sample=what, ms_level="MS", ion_mode="positive", ionisation="EI", collision_energy="70 eV", instrument="Agilent GC/MS triple quadrupole with pyrolyser",
                    instrument_type="Py-GC-EI-QQQ", contributor="Université Laval (Gigault)", chromatography="Agilent 122-5562UI",
                    name=what, authors="Adèle Luthi-Maire, Mia Rondinelli, Sabhjeet Kaur, George C. diCenzo, Jesse Greener, Julien Gigault")
        note = f"run {run}" + (f"; heated before pyrolysis to {next(filter(None, pre.groups()))} C" if pre else "") + (f"; pyrolysed at {next(filter(None, temp.groups()))} C" if temp and "pyQ" not in run else "")
        if lab == "PVC" and "PVCj" in run:
            note += "; the largest peak is styrene, which plain PVC hardly gives, so this PVC is not pure or carries over from another sample"
        if re.search(r"^D_|_deut_|_d8_|^Blc", run):
            note += "; m/z 112 and 84 belong to the deuterated styrene of the internal standard"
        note += "" if mix is None else "; nominal amounts " + json.dumps(mix)
        yield dict(base, accession=f"alm_pygcms:{run}:run", technique="Py-GC-MS (EI), average of the run", notes=note, mz=mz, intensity=s)
        if lab == "blank":
            continue
        for tr, x, p in peaks:
            product, smi = pyrolysis_product(x, p) if lab in ("PS", "PVC") else ("", "")
            yield dict(base | ({"name": product, "smiles": smi} if product else {}), accession=f"alm_pygcms:{run}:{tr:.2f}", technique="Py-GC-MS (EI), one pyrolysis product", retention_time=f"{tr:.2f} min", notes=note + (f"; {product} named by us from its ions, not checked against a standard" if product else ""), mz=x, intensity=p)


# Molecules that show plainly in the pyrolysis runs of PS and PVC: largest ion, then the least and most that other ions may have relative to it. Our reading, no standard was run.
PYROLYSIS = [("styrene", "C=Cc1ccccc1", 104, {103: (.3, .7), 78: (.25, .7), 118: (0, .02)}),
             ("toluene", "Cc1ccccc1", 91, {92: (.5, .8), 104: (0, .03), 106: (0, .03)}),
             ("benzene", "c1ccccc1", 78, {52: (.08, .3), 77: (.1, .35), 104: (0, .02), 91: (0, .03)}),
             ("ethylbenzene", "CCc1ccccc1", 91, {106: (.2, .5), 105: (0, .12), 120: (0, .02)}),
             ("alpha-methylstyrene", "CC(=C)c1ccccc1", 118, {117: (.5, 1), 103: (.3, .8), 132: (0, .05)}),
             ("cumene", "CC(C)c1ccccc1", 105, {120: (.15, .4), 104: (0, .1)}),
             ("bibenzyl", "c1ccc(CCc2ccccc2)cc1", 91, {182: (.2, .5), 104: (0, .1)}),
             ("styrene dimer (2,4-diphenyl-1-butene)", "C=C(CCc1ccccc1)c1ccccc1", 91, {104: (.2, .7), 130: (.15, .6), 208: (.1, .5)}),
             ("naphthalene", "c1ccc2ccccc2c1", 128, {127: (.05, .25), 129: (.05, .2), 102: (.02, .15), 142: (0, .03)}),
             ("biphenyl", "c1ccc(-c2ccccc2)cc1", 154, {153: (.2, .6), 152: (.1, .45), 168: (0, .05)})]


def pyrolysis_product(mz, y):
    v = dict(zip(np.rint(mz).astype(int), y / y.max()))
    hit = [(n, s) for n, s, top, rest in PYROLYSIS if v.get(top, 0) > 0.98 and all(lo <= v.get(k, 0) <= hi for k, (lo, hi) in rest.items())]
    return hit[0] if len(hit) == 1 else ("", "")


def mona():
    """Spectra copied from MoNA by hand: InChIKey | id | authors | instrument | m/z:height ..."""
    p, mol = RAW / "mona/lines.txt", pd.read_csv(DATA / "molecules.csv").set_index("inchikey")
    for l in p.read_text().splitlines() if p.exists() else []:
        key, acc, who, inst, peaks = l.split("|")
        known = dict(name=mol.molecule[key], smiles=mol.smiles[key]) if key in mol.index else {}
        p = np.array([x.split(":") for x in peaks.split()], float)
        p = p[np.argsort(p[:, 0])]
        yield dict(known, accession=acc, inchikey=key, technique="GC-MS (EI)", ms_level="MS", ion_mode="positive", ionisation="EI", instrument=inst, contributor="MoNA", authors=who,
                   url=f"https://mona.fiehnlab.ucdavis.edu/spectra/display/{acc}", mz=p[:, 0], intensity=p[:, 1])


def hmdb():
    """NMR line lists copied from PubChem by hand: PubChem number | nucleus | spectrum | HMDB id | instrument | frequency | solvent | ppm:height ..."""
    if not (RAW / "hmdb/lines.txt").exists():
        return
    mol = pd.read_parquet(DEST / "molecules.parquet").dropna(subset="pubchem_cid").set_index("pubchem_cid")
    for l in (RAW / "hmdb/lines.txt").read_text().splitlines():
        cid, nuc, num, hid, inst, mhz, solvent, peaks = l.split("|")
        m, x = mol.loc[int(cid)], sorted(float(q.split(":")[0]) for q in peaks.split())
        yield dict(accession=f"{hid}_nmr_one_{num}", inchikey=m.inchikey, name=m.molecule, smiles=m.smiles, nucleus=nuc, frequency_mhz=float(mhz.split()[0]) if mhz else None,
                   solvent=solvent, contributor="HMDB", publication="", url=f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}", shift_ppm=x, multiplicity=[""] * len(x), coupling_hz=[""] * len(x), atoms=[""] * len(x),
                   notes="instrument " + inst + "; every line listed" + ("" if inst == "Bruker" else "; the instrument suggests that it came from SDBS"))


def derivatives(d):
    """Electron-impact spectra with a strong ion heavier than the molecule: the molecule was measured as a silylated or similar derivative but filed under its own structure."""
    from rdkit import Chem
    from rdkit.Chem.Descriptors import ExactMolWt
    ei = d.technique.str.contains("(EI", regex=False) | d.technique.str.startswith("EI-MS")
    w = {}
    for s in d[ei].smiles.unique():
        m = Chem.MolFromSmiles(s) if s else None
        w[s] = ExactMolWt(m) if m else np.inf
    return [bool(e) and bool((y[x > w[s] + 12] >= 0.1 * y.max()).any()) for e, s, x, y in zip(ei, d.smiles, d.mz, d.intensity)]


def finish(d, sid):
    s = SOURCES[sid]
    d["source_id"] = sid
    d["record_id"] = [f"{sid}-{i:06d}" for i in range(len(d))]
    for c, v in (("authors", s["by"]), ("licence_id", s["licence_id"]), ("url", s["url"])):
        d[c] = d[c].replace("", None).fillna(v) if c in d else v
    d["measured"] = True
    return d


def structures(d):
    """Fill InChIKeys that a source leaves out from its own InChI or SMILES."""
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    out = {}

    def key(r):
        k = (r.inchi, r.smiles)
        if k not in out:
            m = None
            if isinstance(r.inchi, str) and r.inchi.startswith("InChI="):
                out[k] = Chem.InchiToInchiKey(r.inchi) or ""
                return out[k]
            m = Chem.MolFromSmiles(r.smiles) if isinstance(r.smiles, str) and r.smiles else None
            out[k] = (Chem.MolToInchiKey(m) if m else "") or ""
        return out[k]
    bad = ~d.inchikey.fillna("").str.fullmatch(r"[A-Z]{14}-[A-Z]{10}-[A-Z]")
    d.loc[bad, "inchikey"] = [key(r) for r in d.loc[bad, ["inchi", "smiles"]].itertuples()]
    return d


def build_ms():
    parts = []
    for sid, rows in (("massbank", massbank()), ("recetox_exposome", recetox("recetox_exposome")), ("recetox_metabolome", recetox("recetox_metabolome")), ("plastic_migrants", plastic_migrants()),
                      ("polymer_oligomer_ms", polymer_oligomer_ms()), ("tattoo_pigment_ms", tattoo_pigment_ms()), ("alm_pygcms", alm_pygcms()), ("mona", mona())):
        rows = pd.DataFrame(rows)
        if sid == "massbank":  # the no-derivatives records last, so that record ids of the others stay as they were
            rows = rows.iloc[np.argsort(rows.licence_id.str.contains(r"ND\b"), kind="stable")].reset_index(drop=True)
        parts.append(finish(rows, sid))
        print(sid, len(parts[-1]), flush=True)
    d = pd.concat(parts, ignore_index=True)
    d = structures(d.assign(inchi=d.get("inchi")))
    for c in MS_COLUMNS:
        if c not in d:
            d[c] = None
        if not pd.api.types.is_numeric_dtype(d[c]) and c not in ("mz", "intensity"):
            d[c] = d[c].fillna("") if c not in ("pubchem_cid", "material_label") else d[c]
    d["mz"], d["intensity"] = [np.asarray(v, "f4") for v in d.mz], [np.asarray(v, "f4") for v in d.intensity]
    d["pubchem_cid"] = d.pubchem_cid.astype("Int64")
    d["derivative"] = derivatives(d)
    d = d[MS_COLUMNS].assign(inchikey14=d.inchikey.str[:14])
    DEST.mkdir(parents=True, exist_ok=True)
    d.to_parquet(DEST / "ms.parquet", compression="zstd", index=False)
    return d


# ---- NMR ----

def indexed(v):
    """nmrshiftdb2 writes one value per spectrum: "0:298 1:Unreported"."""
    return {int(m[1]): text(m[2]) for m in re.finditer(r"(?:^|\s)(\d+):(.*?)(?=\s\d+:|$)", text(v))}


def sdf(path):
    with open(path, encoding="utf8", errors="replace") as fh:
        block = []
        for line in fh:
            if line.startswith("$$$$"):
                f = {}
                for m in re.finditer(r"^> *<([^>]+)>[^\n]*\n(.*?)(?=^> *<|\Z)", "".join(block), re.M | re.S):
                    f[m[1]] = m[2].strip()
                yield f
                block = []
            else:
                block.append(line)


def nmrshiftdb2(stats):
    who = defaultdict(list)  # molecule number, nucleus -> [(sorted shifts, submitter, literature, names, solvent, smiles)]
    for f in sdf(RAW / "nmrshiftdb2/nmrshiftdb2.nmredata.sd"):
        i = re.search(r"DB_ID=(\d+)", f["NMREDATA_ID"])[1]
        for k, v in f.items():
            m = re.match(r"NMREDATA_1D_([0-9A-Za-z]+)", k)
            if m:
                sh = tuple(sorted(round(float(x), 2) for x in re.findall(r"^(-?\d+(?:\.\d+)?)(?=,)", v, re.M)))
                who[i, m[1]].append((sh, text(f.get("AUTHOR_SUBMITTER")).rstrip("\\ "), text(f.get("AUTHOR_LITERATURE")), text(f.get("CHEMNAME")), f.get("NMREDATA_SMILES", "")))
    for f in sdf(RAW / "nmrshiftdb2/nmrshiftdb2withsignals.sd"):
        i = f["nmrshiftdb2 ID"]
        prog = {**indexed(f.get("Program", "")), **indexed(f.get("NMRProgram", "")), **indexed(f.get("NMRMethod", "")), **indexed(f.get("GeomMethod", ""))}
        solv, temp, field, assign = (indexed(f.get(k, "")) for k in ("Solvent", "Temperature [K]", "Field Strength [MHz]", "Assignment Method"))
        for k, v in f.items():
            m = re.fullmatch(r"Spectrum (\d+[A-Z][a-z]?) (\d+)", k)
            if not m:
                stats["two-dimensional or other experiment"] += k.startswith("Spectrum ")
                continue
            nuc, j = m[1], int(m[2])
            if prog.get(j):
                stats["computed"] += 1
                continue
            peaks = [p.split(";") for p in v.split("|") if p.strip()]
            peaks = [(float(p[0]), re.sub(r"[\d.\s-]", "", p[1]) if len(p) > 1 else "", p[2] if len(p) > 2 else "") for p in peaks]
            sh = tuple(sorted(round(p[0], 2) for p in peaks))
            cand = who.get((i, nuc), [])
            hit = [c for c in cand if c[0] == sh] or [c for c in cand if set(c[0]) == set(sh)] or (cand if len({c[1] for c in cand}) == 1 else [])
            by = hit[0] if hit else None
            if by is None:
                stats["submitter not found"] += 1
            if by and by[1].startswith("sdbs"):
                stats["from SDBS"] += 1
                continue
            if by and by[1].startswith("spartan"):
                stats["computed"] += 1
                continue
            un = lambda d: "" if re.match(r"unreported|unknown", d.get(j, "unknown"), re.I) else d.get(j, "")
            if not peaks:
                stats["empty"] += 1
                continue
            peaks.sort()
            yield dict(accession=f"nmrshiftdb2:{i}:{nuc}:{j}", inchikey=f["INChI key"], name=by[3].split(";")[0] if by else "", smiles=by[4] if by else "", nucleus=nuc, frequency_mhz=number(un(field)),
                       solvent=un(solv), temperature_K=number(un(temp)), assignment=un(assign), authors=f"submitted by {by[1]}" if by and by[1] else "submitter not given",
                       publication=by[2] if by else "", contributor=f"nmrshiftdb2/{by[1] if by and by[1] else 'unknown'}", url=f"https://nmrshiftdb.nmr.uni-koeln.de/molecule/{i}",
                       shift_ppm=[p[0] for p in peaks], multiplicity=[p[1].lower() for p in peaks], coupling_hz=[""] * len(peaks), atoms=[p[2] for p in peaks])


def doi(name):
    if re.match(r"10\.\d{4,5}_", name):
        return re.sub(r"_(sm|si|suppl)?_?\d*$", "", name.replace("_", "/", 1)) if not name.startswith("10.1021") else name.replace("_", "/", 1)
    m = re.match(r"(anie|chem|adsc|ajoc|cctc|ejoc|asia|cjoc|adma)\.?(20\d{7})", name)
    return f"10.1002/{m[1]}.{m[2]}" if m else ""


def nmrexp(want):
    """Only molecules in `want` (InChIKey first blocks): the full table has 3.4 million rows, most of them molecules made once."""
    import multiprocessing as mp
    import pyarrow.parquet as pq
    path = next((RAW / "nmrexp").glob("*.parquet"))
    cache = RAW / "nmrexp/inchikeys.cache"
    d = pq.read_table(path, columns=["Filename", "SMILES", "Page_in_file_para", "NMR_type", "NMR_frequency", "NMR_solvent", "NMR_shift_text", "NMR_note", "NMR_processed"]).to_pandas()
    if not cache.exists():
        u = pd.DataFrame({"SMILES": d.SMILES.dropna().unique()})
        with mp.Pool() as p:
            u["inchikey"] = p.map(_key, u.SMILES, chunksize=5000)
        u.to_parquet(cache)
    d["inchikey"] = d.SMILES.map(pd.read_parquet(cache).set_index("SMILES").inchikey)
    d = d[d.inchikey.str[:14].isin(want)].reset_index()
    for r in d.itertuples():
        m = re.search(r"(\d+)\s*(H|C|F|P|B|Si)\b|\b(B|P|Si) NMR", r.NMR_type)
        nuc = m[1] + m[2] if m[1] else {"B": "11B", "P": "31P", "Si": "29Si"}[m[3]]
        try:
            raw = ast.literal_eval(r.NMR_processed)
            if nuc == "1H":  # (multiplicity, [couplings], "2H", high edge, low edge)
                pk = [((a[3] + a[4]) / 2, a[0] or "", ", ".join(a[1] or []), a[2] or "") for a in raw]
            else:  # (shift or [edge, edge], multiplicity, couplings)
                pk = [(float(np.mean(a[0])), a[1] or "", ", ".join(a[2]) if isinstance(a[2], (list, tuple)) else text(a[2] or ""), "") for a in raw]
        except (ValueError, SyntaxError, TypeError, IndexError):
            continue
        pk = sorted((p for p in pk if p[0] == p[0]), key=lambda p: p[0])
        if not pk:
            continue
        ref = doi(r.Filename)
        yield dict(accession=f"nmrexp:{r.index}", inchikey=r.inchikey, name="", smiles=r.SMILES, nucleus=nuc, frequency_mhz=number(r.NMR_frequency), solvent=text(r.NMR_solvent or ""), temperature_K=np.nan,
                   assignment="", authors="", publication=ref or r.Filename, contributor=f"nmrexp/{ref or r.Filename}", url=f"https://doi.org/{ref}" if ref else SOURCES["nmrexp"]["url"],
                   notes=" ".join(x for x in (f"page {r.Page_in_file_para} of the supporting information", text(r.NMR_note or "")) if x and x != "none"),
                   shift_ppm=[p[0] for p in pk], multiplicity=[p[1] for p in pk], coupling_hz=[p[2] for p in pk], atoms=[p[3] for p in pk])


def _key(s):
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    try:
        m = Chem.MolFromSmiles(s)
        return (Chem.MolToInchiKey(m) or "") if m else ""
    except Exception:
        return ""


# Shifts outside these limits are misreadings, not chemistry (ppm).
RANGE = {"1H": (-30, 25), "13C": (-60, 420), "19F": (-400, 450), "31P": (-450, 700), "29Si": (-400, 250), "11B": (-130, 130)}


def build_nmr(ms):
    stats = defaultdict(int)
    a = finish(pd.DataFrame(nmrshiftdb2(stats)), "nmrshiftdb2")
    print("nmrshiftdb2", len(a), dict(stats), flush=True)
    mine = pd.read_csv(DATA / "molecules.csv").inchikey.str[:14]
    b = finish(pd.DataFrame(nmrexp(set(mine) | set(ms.inchikey14) - {""})), "nmrexp")
    p = DATA / "paper_authors.csv"
    who = pd.read_csv(p).set_index("doi").authors if p.exists() else pd.Series(dtype=object)
    b["authors"] = b.publication.str.lower().map(who).fillna("authors of the paper named in publication")
    print("nmrexp", len(b), flush=True)
    d = pd.concat([a, b, finish(pd.DataFrame(hmdb()), "hmdb")], ignore_index=True)
    d["inchikey14"] = d.inchikey.str[:14]
    ok = [all(RANGE.get(n, (-1e9, 1e9))[0] <= x <= RANGE.get(n, (-1e9, 1e9))[1] for x in s) for n, s in zip(d.nucleus, d.shift_ppm)]
    print("shifts outside the possible range, left out:", len(d) - sum(ok))
    d = d[ok]
    same = [n + "|" + k + "|" + ",".join(f"{x:.2f}" for x in s) for n, k, s in zip(d.nucleus, d.inchikey14, d.shift_ppm)]
    d["duplicate_of"] = d.record_id.groupby(pd.Series(same, d.index)).transform("first").where(lambda f: f != d.record_id, "")
    for c in ("notes", "publication", "assignment", "solvent", "name", "smiles"):
        d[c] = d[c].fillna("")
    d.to_parquet(DEST / "nmr.parquet", compression="zstd", index=False)
    return d


# ---- links to the corpus ----

def build_links(ms, nmr):
    mol = pd.read_csv(DATA / "molecules.csv")
    mol["inchikey14"] = mol.inchikey.str[:14]
    ms = ms[~ms.derivative]
    cid = ms.dropna(subset="pubchem_cid").groupby("inchikey14").pubchem_cid.agg(lambda v: v.mode()[0])
    lite = pd.read_csv(next((RAW / "pubchemlite").glob("*.csv")), usecols=["Identifier", "Related_CIDs", "InChIKey", "CompoundName"], dtype=str)
    exact = lite.drop_duplicates("InChIKey").set_index("InChIKey")
    lite = lite.assign(k=lite.InChIKey.str[:14]).drop_duplicates("k").set_index("k")
    mol["pubchem_cid"] = pd.to_numeric(mol.inchikey.map(exact.Identifier)).astype("Int64")
    mol["cid_from"] = np.where(mol.pubchem_cid.notna(), "PubChemLite", "")
    mol["pubchem_name"] = mol.inchikey14.map(lite.CompoundName).fillna("")
    near = pd.to_numeric(mol.inchikey14.map(lite.Identifier)).astype("Int64")
    use = mol.pubchem_cid.isna() & near.notna()
    mol.loc[use, "pubchem_cid"], mol.loc[use, "cid_from"] = near[use], "PubChemLite, same skeleton with other or no stereochemistry"
    alt = mol.inchikey14.map(cid).astype("Int64")
    use = mol.pubchem_cid.isna() & alt.notna()
    mol.loc[use, "pubchem_cid"], mol.loc[use, "cid_from"] = alt[use], "MassBank record"
    n = ms[ms.inchikey14 != ""].pivot_table(index="inchikey14", columns="technique", values="record_id", aggfunc="size", fill_value=0)
    single = nmr[nmr.duplicate_of == ""]
    q = single.pivot_table(index="inchikey14", columns="nucleus", values="record_id", aggfunc="size", fill_value=0)
    mol["ms_spectra"] = mol.inchikey14.map(n.sum(axis=1)).fillna(0).astype(int)
    mol["ei_spectra"] = mol.inchikey14.map(n[[c for c in n if "(EI" in c or c.startswith("EI-MS")]].sum(axis=1)).fillna(0).astype(int)
    for k in ("1H", "13C"):
        mol[f"nmr_{k}"] = mol.inchikey14.map(q[k]).fillna(0).astype(int)
    link = pd.read_csv(DATA / "material_molecules.csv").merge(mol, on="molecule", validate="many_to_one")
    link.to_parquet(DEST / "links.parquet", index=False)
    mol.to_parquet(DEST / "molecules.parquet", index=False)
    return mol, link


def fetch():
    for sid, s in SOURCES.items():
        if s["kind"] == "by hand":
            continue
        for f in plan(sid, s):
            print(sid, f[0], fetch_file(sid, *f))


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step in ("fetch", "all"):
        fetch()
    ms = build_ms() if step in ("ms", "all") else pd.read_parquet(DEST / "ms.parquet", columns=["record_id", "inchikey14", "pubchem_cid", "technique", "derivative"])
    nmr = build_nmr(ms) if step in ("nmr", "all") else None
    if step in ("links", "all"):
        nmr = nmr if nmr is not None else pd.read_parquet(DEST / "nmr.parquet", columns=["record_id", "inchikey14", "nucleus", "duplicate_of"])
        mol, link = build_links(ms, nmr)
        print(mol[["ms_spectra", "ei_spectra", "nmr_1H", "nmr_13C"]].gt(0).sum())
