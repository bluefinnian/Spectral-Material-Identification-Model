"""Molecules for version 7: natural products and more organic molecules, in the columns of agents.molecules (which stays as it is, with its record ids).

python -m agents.molecules7 names     natural_products.parquet: which molecules are natural products, by which list, from which organisms
python -m agents.molecules7 nmr       nmr7.parquet: 1D spectra of natural products
python -m agents.molecules7 wide      nmr7_wide.parquet: every other molecule of NMRexp, one spectrum per nucleus
python -m agents.molecules7 ms        ms7.parquet: MS/MS and electron-impact spectra
python -m agents.molecules7 infrared  infrared7.parquet: infrared spectra of organic molecules

Raw files go to data/raw/<source> by hand (addresses in SOURCES); outputs to data/raw/v7out, which is not in git. Nothing here is computed or simulated: such spectra are left out where a source says so or its numbers show it.
"""
import csv, gzip, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from . import molecules as M
from .harvest import OUT, RAW

DEST = RAW / "v7out"
_z = M._z
SOURCES = {
    "lotus": _z(7534071, "LOTUS, natural products and the organisms they were found in", "Rutz, Bisson, Allard and the LOTUS initiative", files=[r"230106_frozen\.csv\.gz$"], role="index"),
    "coconut": _z(18292369, "COCONUT, release of December 2025, with size-normalised spacial scores", "Magalang, Greiner; COCONUT by Sorokina, Steinbeck and others", role="index",
                  note="A collection of 60 lists. Some of its molecules are synthetic, so the column in_lotus, which names an organism and a paper, is the stricter sign."),
    "msnlib": _z(23494858, "MSnLib, second-stage spectra (version 8, as one table)", "Brungs, Schmid, Pluskal and others; table by Visani", files=[r"msnlib_ms2\.parquet$"],
                 note="Commercial and public compound collections measured on one Orbitrap ID-X. Left out: the drug and bioactive collections (drugs are paused), merged and pseudo spectra, chimeric spectra, and wells that match more than one compound."),
    "gnps": _z(19217442, "GNPS and MoNA spectra, cleaned with matchms", "GNPS and MoNA contributors, named on every spectrum; cleaned by Visani", "per record",
               note="Only the parts that no other source here holds: the reference libraries of GNPS (CC0) and the experimental spectra of MoNA (CC BY 4.0 unless the record says otherwise). Left out: MassBank and MSnLib copies, spectra named by similarity and not with a standard, computed spectra, and drug collections."),
    "flavonoids_ms": _z(16762591, "In-house MS/MS library of flavonoids and prenylated flavonoids", "Rypar, Molčanová, Valkova, Hromadkova and others"),
    "recetox_esi": _z(6325572, "RECETOX Exposome HR-[ESI]-MS library, pesticides", "Biomarker Analytical Laboratories, RECETOX, Masaryk University", "CC-BY-NC-4.0", files=[r"pesticides.*\.msp$"],
                      note="Zenodo's licence field says CC BY 4.0, the description and every record say CC BY-NC. The stricter one is applied. The part on pharmaceuticals was not taken."),
    "etplib_np": _z(22960106, "ETPlib, natural products before oxidation", "Göldner, Niehaves, Groß, Vitale and others", files=[r"NP_pos.*\.mgf$"], note="Only the starting compounds, which have a known structure. The oxidation products have only a formula."),
    "npmrd": dict(kind="by hand", rec="", patterns=[], licence_id="CC-BY-NC-4.0", url="https://np-mrd.org/downloads", title="NP-MRD, assignment tables of natural products", by="NP-MRD depositors and curators",
                  quote='"This work is licensed under a Creative Commons Attribution-NonCommercial 4.0 International License."', note="Only the tables sent in by users. Many of the others repeat shifts across unrelated molecules or give all carbons one shift, and look computed (see ident/structure_test.py)."),
    "chemotion_ir": dict(kind="by hand", rec="", patterns=[], licence_id="CC-BY-SA-4.0", url="https://doi.org/10.22000/OGoEQGlsZGElrgst", title="Chemotion Repository, collection of FT-IR spectra", by="Jung, Tremouilhac, Punjabi and others; the chemist is named on every spectrum", quote='"CC BY-SA 4.0 Attribution-ShareAlike"',
                         note="Downloaded by a person, because the site bars automated downloads."),
}
M.SOURCES.update(SOURCES)


def names():
    """One row per natural product, keyed on the first block of the InChIKey (no stereochemistry)."""
    l = pd.read_csv(next((RAW / "lotus").glob("*.gz")), usecols=["structure_inchikey", "organism_name", "reference_doi"], dtype=str)
    l["k"] = l.structure_inchikey.str[:14]
    g = l.groupby("k")
    lotus = pd.DataFrame(dict(organisms=g.organism_name.nunique(), organism_examples=g.organism_name.agg(lambda v: "; ".join(list(dict.fromkeys(v.dropna()))[:3])), lotus_reference=g.reference_doi.first()))
    want = ["identifier", "canonical_smiles", "standard_inchi_key", "name", "molecular_formula", "np_likeness", "np_classifier_pathway", "np_classifier_superclass", "np_classifier_class"]
    c = pd.read_csv(next((RAW / "coconut").glob("*.csv")), usecols=want, dtype=str)
    c["k"] = c.standard_inchi_key.str[:14]
    c = c.dropna(subset="k").sort_values("name", key=lambda v: v.isna(), kind="stable").drop_duplicates("k").set_index("k")
    d = c.join(lotus, how="outer")
    d["in_coconut"], d["in_lotus"] = d.identifier.notna(), d.organisms.notna()
    d["np_likeness"], d["organisms"] = d.np_likeness.astype(float), d.organisms.fillna(0).astype(int)
    d = d.rename(columns={"identifier": "coconut_id", "canonical_smiles": "smiles", "standard_inchi_key": "inchikey", "molecular_formula": "formula"}).rename_axis("inchikey14").reset_index()
    DEST.mkdir(parents=True, exist_ok=True)
    d.to_parquet(DEST / "natural_products.parquet", compression="zstd", index=False)
    print(len(d), "natural products,", int(d.in_lotus.sum()), "with an organism")
    return d


def npmrd():
    """13C and 1H lists of the assignment tables that are not computed. One 13C and one 1H list per table."""
    from rdkit import Chem
    raw = RAW / "npmrd"
    smiles = {r["NP_MRD_ID"]: (r["SMILES"], r["Natural_Products_Name"]) for f in sorted(raw.glob("smiles*.gz")) for r in csv.DictReader(gzip.open(f, "rt", errors="replace"))}
    tables, seen = {}, defaultdict(set)
    for f in sorted((raw / "x_assignment_tables").rglob("*_user_*.txt")):       # the tables sent in by users; the others hold shifts that recur across unrelated molecules
        i = re.search(r"NP\d{7}", f.name)[0]
        rows = [r for r in csv.reader(open(f, errors="replace")) if len(r) >= 4]
        tables[f] = i, {k: [(float(r[2]), r[3].strip(), r[1].strip(), r[4].strip() if len(r) > 4 else "") for r in rows if r[0].strip() == k and re.fullmatch(r"\s*-?\d+(\.\d+)?\s*", r[2])] for k in "CH"}
        for x, *_ in tables[f][1]["C"]:
            seen[round(x, 2)].add(i)
    for f, (i, val) in tables.items():
        if i not in smiles or np.mean([len(seen[round(x, 2)]) >= 10 for x, *_ in val["C"]] or [0]) > .1:
            continue
        mol = Chem.MolFromSmiles(smiles[i][0])
        if mol is None:
            continue
        nc = sum(a.GetAtomicNum() == 6 for a in mol.GetAtoms())
        nh = sum(a.GetTotalNumHs() for a in mol.GetAtoms())
        ch = sum(a.GetTotalNumHs() for a in mol.GetAtoms() if a.GetAtomicNum() == 6)
        for k, nuc in (("C", "13C"), ("H", "1H")):
            p = val[k]
            if not p or len(p) < (.8 * nc if k == "C" else .8 * ch) or len(p) > (nc if k == "C" else nh):       # half-filled tables, or a table that belongs to another structure
                continue
            by = defaultdict(list)
            for x, m, a, j in p:
                by[round(x, 3)].append((m, a, j))
            pk = sorted(by.items())
            yield dict(accession=f"npmrd:{f.stem}:{nuc}", inchikey="", smiles=smiles[i][0], name=smiles[i][1], nucleus=nuc, solvent="", assignment="depositor's table", contributor=f"npmrd/{i}", publication="", url=f"https://np-mrd.org/natural_products/{i}",
                       shift_ppm=[x for x, _ in pk], multiplicity=["" if k == "C" or v[0][0] in ("NA", "") else v[0][0] for _, v in pk], coupling_hz=["" if v[0][2] in ("NA", "") else v[0][2] for _, v in pk],
                       atoms=[(f"{len(v)}H" if k == "H" else ",".join(a for _, a, _ in v)) for _, v in pk], notes="solvent not in the table")


def finish_nmr(d):
    d["inchikey14"] = d.inchikey.fillna("").str[:14]
    ok = [all(M.RANGE.get(n, (-1e9, 1e9))[0] <= x <= M.RANGE.get(n, (-1e9, 1e9))[1] for x in s) for n, s in zip(d.nucleus, d.shift_ppm)]
    return d[np.array(ok) & (d.inchikey14 != "")]


def same(d):
    return d.nucleus + "|" + d.inchikey14 + "|" + [",".join(f"{x:.2f}" for x in s) for s in d.shift_ppm]


def papers(want):
    """Rows of the published table for these molecules."""
    who = pd.read_csv(M.DATA / "paper_authors.csv").set_index("doi").authors
    b = M.finish(pd.DataFrame(M.nmrexp(want)), "nmrexp")
    b["record_id"] = "nmrexp-row" + b.accession.str.split(":").str[1]       # the row of the published table, so ids never clash with the older counted ones
    b["notes"] = b.notes.str.replace(r"\s+nan$", "", regex=True)
    b["authors"] = b.publication.str.lower().map(who).fillna("authors of the paper named in publication")
    return b


def nmr():
    """Every 1D spectrum of a natural product that is not held yet."""
    old = pd.read_parquet(OUT / "molecules/nmr.parquet")
    cols = [c for c in old.columns if c != "duplicate_of"]
    n = pd.read_parquet(DEST / "natural_products.parquet", columns=["inchikey14"])
    a = papers(set(n.inchikey14))
    a = a[~a.accession.isin(set(old.accession))]
    c = M.structures(M.finish(pd.DataFrame(npmrd()), "npmrd").assign(inchi=None)).drop(columns="inchi")
    d = finish_nmr(pd.concat([c, a], ignore_index=True))
    for k in cols:
        if k not in d:
            d[k] = "" if old[k].dtype == object else np.nan
        if old[k].dtype == object and k not in ("shift_ppm", "multiplicity", "coupling_hz", "atoms"):
            d[k] = d[k].fillna("")
    have = set(same(old))
    s = same(d)
    d = d[~s.isin(have)]
    s = s[d.index]
    d["duplicate_of"] = d.record_id.groupby(s).transform("first").where(lambda f: f != d.record_id, "")
    d[cols + ["duplicate_of"]].to_parquet(DEST / "nmr7.parquet", compression="zstd", index=False)
    print("natural products:", len(d), "spectra,", d.inchikey14.nunique(), "molecules;", dict(d.source_id.value_counts()), dict(d.nucleus.value_counts()))


def wide():
    """Every other molecule of NMRexp with one 1H and one 13C spectrum, the longest list. The address of a paper is https://doi.org/ and its publication column."""
    n = set(pd.read_parquet(DEST / "natural_products.parquet", columns=["inchikey14"]).inchikey14)
    held = set(pd.read_parquet(OUT / "molecules/nmr.parquet", columns=["inchikey14"]).inchikey14)
    cache = pd.read_parquet(RAW / "nmrexp/inchikeys.cache").inchikey.str[:14]       # written by M.nmrexp
    rest = set(cache.dropna()) - n - held - {""}
    keys = sorted(rest)
    total, writer = Counter(), None
    import pyarrow as pa, pyarrow.parquet as pq
    for i in range(0, len(keys), 150_000):
        b = finish_nmr(papers(set(keys[i:i + 150_000])))
        b = b[b.nucleus.isin(["1H", "13C"])]
        size = b.shift_ppm.str.len() + (b.solvent != "") * 3
        b = b.assign(size=size).sort_values("size", ascending=False, kind="stable").drop_duplicates(["inchikey14", "nucleus"]).drop(columns="size")
        b = b[["record_id", "source_id", "inchikey", "smiles", "nucleus", "frequency_mhz", "solvent", "authors", "publication", "licence_id", "measured", "shift_ppm", "multiplicity", "atoms"]]
        b["shift_ppm"] = [np.asarray(v, "f4") for v in b.shift_ppm]
        t = pa.Table.from_pandas(b, preserve_index=False)
        writer = writer or pq.ParquetWriter(DEST / "nmr7_wide.parquet", t.schema, compression="zstd", compression_level=15)
        writer.write_table(t.cast(writer.schema))
        total.update(b.nucleus)
        print("wide", i, dict(total), flush=True)
    writer.close()


# ---- mass spectra ----

PROTON, ELECTRON = 1.007276, 0.000549
ADDUCT = {"[M+H]+": (1, 1.007276), "[M+NA]+": (1, 22.989218), "[M+K]+": (1, 38.963158), "[M+NH4]+": (1, 18.033826), "[M-H]-": (1, -1.007276), "[M+CL]-": (1, 34.969402), "[M+FA]-": (1, 44.998201), "[M+FA-H]-": (1, 44.998201), "[M]+": (1, -ELECTRON),
          "[M]-": (1, ELECTRON), "[M+H-H2O]+": (1, -17.003289), "[M-H2O+H]+": (1, -17.003289), "[M-H2O-H]-": (1, -19.017841), "[2M+H]+": (2, 1.007276), "[2M+NA]+": (2, 22.989218), "[2M-H]-": (2, -1.007276), "[M+H-2H2O]+": (1, -35.013854), "[M-2H2O+H]+": (1, -35.013854)}
# collections of drugs (paused), of spectra named by likeness, computed, or held from their own source
NOT_GNPS = re.compile(r"DRUG|FDA|PRESTWICK|CLINICAL|REFRAME|MMV|NHC|IOBA|PHARM|PROPOG|PROPAG|SUSPECT|DEREPLICATOR|ISDB|INSILICO|IN-SILICO|LIPIDBLAST|NIST|MASSBANK|MONA|HMDB|RESPECT|CASMI|MSNLIB|MULTIPLEX|LYSATE|CRUDE|PNNL", re.I)
COPIED = re.compile(r"\s*(massbank|mona|hmdb|respect|nist)\b", re.I)
FROM_MONA = ("VF-NPL", "RIKENPlaSMA", "MoNA", "NGA", "EMBL-MCF")


def tidy(mz, y, floor=.01, most=100):
    """The peaks above 1 % of the largest, at most 100."""
    mz, y = np.asarray(mz, float), np.asarray(y, float)
    k = y >= floor * y.max()
    mz, y = mz[k], y[k]
    k = np.sort(np.argsort(-y, kind="stable")[:most])
    k = k[np.argsort(mz[k], kind="stable")]
    return mz[k].astype("f4"), (y[k] / y.max()).astype("f4")


def expected(mass, adduct):
    a = ADDUCT.get(re.sub(r"\s", "", str(adduct)).upper())
    return a[0] * mass + a[1] if a and mass else np.nan


def mgf(path, want=lambda f: True):
    f, p = {}, []
    for l in open(path, encoding="utf8", errors="replace"):
        if l[0].isdigit():
            p.append(l)
        elif l.startswith("BEGIN IONS"):
            f, p = {}, []
        elif l.startswith("END IONS"):
            if p and want(f):
                q = np.array([x.split()[:2] for x in p], float)
                q = q[q[:, 1] > 0]
                if len(q):
                    yield f, q
        else:
            m = re.match(r"([A-Za-z_$0-9\[\]+\- ]+?)(?:=|: ?)(.*)", l)
            if m:
                f[m[1].strip().upper()] = m[2].strip()


def base(level="MS2", kind="LC-MS/MS", **kw):
    return dict(dict(technique=kind, ms_level=level, ionisation="ESI"), **kw)


def drugs():
    """First blocks of the InChIKeys in MSnLib's drug collection that no list of natural products with an organism holds."""
    d = pd.read_parquet(RAW / "msnlib/msnlib_ms2.parquet", columns=["inchikey", "source_file"])
    n = pd.read_parquet(DEST / "natural_products.parquet", columns=["inchikey14", "in_lotus"])
    return set(d.inchikey[d.source_file.str.contains("mcedrug")].str[:14]) - set(n.inchikey14[n.in_lotus])


def msnlib(parts=lambda f: ~f.str.contains("mcedrug|mcebio")):
    d = pd.read_parquet(RAW / "msnlib/msnlib_ms2.parquet", filters=[("spectype", "==", "SINGLE_BEST_SCAN"), ("quality_chimeric", "==", "PASSED")])
    d = d[parts(d.source_file) & (d.other_matched_compounds.fillna(0) == 0) & (d.precursor_purity >= .9) & (d.quality_explained_intensity.fillna(0) >= .7)]
    for r in d.itertuples():
        mz, y = (np.array(v.split(","), float) for v in (r.mzs, r.intensities))
        yield base(accession=r.identifier, inchikey=r.inchikey, name=r.name or "", smiles=r.smiles, formula=r.formula, ion_mode=r.ionmode, collision_energy=f"{r.collision_energy} ({r.fragmentation_method})", precursor_mz=r.precursor_mz, adduct=r.adduct,
                   instrument=r.source_instrument, instrument_type="ESI-Orbitrap", retention_time=f"{r.rtinseconds:.0f} s", contributor=f"MSnLib/{r.description}", authors=f"{r.datacollector}, {r.pi}", publication="10.1038/s41592-025-02813-0",
                   sample="pure compound from a purchased or public collection, in solution", parent=r.parent_mass, mz=mz, intensity=y)


def gnps(skip=NOT_GNPS):
    def want(f):
        i, lib = f.get("SPECTRUM_ID", ""), " ".join(f.get(k, "") for k in ("ORIGIN", "ORGANISM_NAME", "FILE_NAME", "COMPOUND_SOURCE"))
        if not (i.startswith("CCMSLIB") or i.startswith(FROM_MONA)) or f.get("MS_LEVEL", "2").strip("MS") not in ("2", ""):
            return False
        return not i.startswith("CCMSLIB") or not (skip.search(lib) or COPIED.match(f.get("COMPOUND_NAME", "")))
    for f, p in mgf(next((RAW / "gnps").glob("*.mgf")), want):
        i = f["SPECTRUM_ID"]
        ccms = i.startswith("CCMSLIB")
        lib = f.get("ORIGIN") or f.get("ORGANISM_NAME") or ""
        who = f.get("AUTHOR") or "; ".join(dict.fromkeys(x for x in (f.get("PRINCIPAL_INVESTIGATOR"), f.get("DATA_COLLECTOR")) if x and x not in ("PI", "Data Collector")))
        lic = f.get("LICENSE", "")
        lic = "CC0-1.0" if ccms else ("CC-BY-NC-SA-4.0" if "SA" in lic and "NC" in lic else "CC-BY-SA-4.0" if "SA" in lic else "CC-BY-NC-4.0" if "NC" in lic else "CC-BY-4.0")
        name = f.get("COMPOUND_NAME", "").strip('"')
        ion = f.get("ION_SOURCE") or f.get("IONIZATION") or f.get("INSTRUMENT_TYPE") or "ESI"
        yield base(accession=i, inchikey=f.get("INCHIKEY", ""), inchi=f.get("INCHI", ""), name=re.split(r"\s*CollisionEnergy:", name)[0], smiles=f.get("SMILES", ""), formula=f.get("FORMULA", ""), ion_mode=f.get("IONMODE", "").lower(),
                   ionisation="APCI" if "APCI" in ion.upper() else "ESI", collision_energy=f.get("COLLISION_ENERGY") or (re.findall(r"CollisionEnergy:(\S+)", name) or [""])[0], precursor_mz=M.number(f.get("PRECURSOR_MZ")), adduct=f.get("ADDUCT", ""), instrument=f.get("INSTRUMENT", ""), instrument_type=f.get("INSTRUMENT_TYPE", ""),
                   retention_time=f.get("RETENTION_TIME", ""), splash=f.get("SPLASH", ""), contributor=f"GNPS/{lib or 'library'}" if ccms else f"MoNA/{re.split('[0-9]', i)[0].strip('-_')}", authors=who or f"GNPS contributors, {lib}",
                   licence_id=lic, url=f"https://gnps.ucsd.edu/ProteoSAFe/gnpslibraryspectrum.jsp?SpectrumID={i}" if ccms else f"https://mona.fiehnlab.ucdavis.edu/spectra/display/{i}",
                   sample=f.get("COMPOUND_SOURCE", ""), parent=M.number(f.get("PARENT_MASS")), mz=p[:, 0], intensity=p[:, 1])


def flavonoids():
    for f, p in mgf(next((RAW / "flavonoids_ms").glob("*.mgf"))):
        yield base(accession=f.get("FEATURE_ID", ""), inchikey=f.get("INCHIKEY", ""), inchi=f.get("INCHI", ""), name=f.get("NAME", ""), smiles=f.get("SMILES", ""), formula=f.get("FORMULA", ""), ion_mode={"+": "positive", "-": "negative"}.get(f.get("IONMODE", ""), f.get("IONMODE", "").lower()),
                   collision_energy=f.get("COLLISION_ENERGY", ""), precursor_mz=M.number(f.get("PEPMASS", "").split()[0] if f.get("PEPMASS") else None), adduct=f.get("ADDUCT", ""), instrument=f.get("INSTRUMENT", ""), instrument_type="LC-ESI-Orbitrap", retention_time=f.get("CHROM_RT", ""),
                   authors=f.get("AUTHORS", ""), contributor="BOKU iBAM", sample=f.get("COMPOUND_CLASS", ""), parent=M.number(f.get("EXACTMASS")), notes=re.sub(r";INTERNAL_ID \d+", "", f.get("COMMENT", "")), mz=p[:, 0], intensity=p[:, 1])


def recetox_esi():
    for g in sorted((RAW / "recetox_esi").glob("*.msp")):
        for f, p in M.msp(g):
            yield base(accession=f"recetox_esi:{f['name']}:{f.get('ionmode', '')}:{f.get('scannumber', '')}", inchikey=f.get("inchikey", ""), name=f["name"], smiles=f.get("smiles", ""), formula=f.get("formula", ""), ion_mode=f.get("ionmode", "").lower(), collision_energy=f.get("collisionenergy", ""),
                       precursor_mz=M.number(f.get("precursormz")), adduct=f.get("precursortype", ""), instrument=f.get("instrument", ""), instrument_type=f.get("instrumenttype", ""), retention_time=f"{f.get('retentiontime', '')} min", contributor="RECETOX", authors=f.get("authors", ""),
                       sample="pesticide standard", mz=p[:, 0], intensity=p[:, 1])


def etplib():
    natural = pd.read_parquet(DEST / "natural_products.parquet", columns=["inchikey14", "in_lotus"])
    natural = set(natural.inchikey14[natural.in_lotus])
    for f, p in mgf(next((RAW / "etplib_np").glob("*.mgf"))):
        key = f.get("INCHIAUX", "")
        if key[:14] in natural and "SAME_ENERGY" in f.get("SPECTYPE", "SAME_ENERGY"):
            yield base(accession=f"etplib_np:{f.get('SPECTRUMID') or f.get('FEATURE_ID')}", inchikey=key, inchi=f.get("INCHI", ""), name=f.get("NAME", ""), smiles=f.get("SMILES", ""), formula=f.get("FORMULA", ""), ion_mode=f.get("IONMODE", "").lower(), collision_energy=f.get("COLLISION_ENERGY", "").strip("[]"),
                       precursor_mz=M.number(f.get("PEPMASS")), adduct=f.get("ADDUCT", ""), instrument=f.get("SOURCE_INSTRUMENT", ""), instrument_type="LC-ESI-Orbitrap", retention_time=f"{f.get('RTINSECONDS', '')} s", contributor="ETPlib", authors=", ".join(dict.fromkeys(f[k] for k in ("DATACOLLECTOR", "PI") if f.get(k))),
                       sample="standard in solution", parent=M.number(f.get("EXACTMASS")), mz=p[:, 0], intensity=p[:, 1])


PFK = [68.9947, 92.9947, 99.9936, 118.9915, 130.9915, 142.9915, 168.9883, 180.9883, 192.9883, 204.9883, 218.9851, 230.9851, 242.9851, 254.9851, 268.9819, 280.9819, 292.9819, 304.9819, 318.9787, 330.9787, 342.9787, 354.9787, 380.9755, 392.9755, 404.9755, 416.9755, 430.9723, 442.9723, 454.9723]


MAIN = np.array([68.9947, 118.9915, 130.9915, 168.9883, 180.9883, 218.9851, 230.9851])


def reference(x):
    """Which peaks belong to perfluorokerosene. The survey scans read up to 0.05 % too high, so the same relative shift is looked for in at least five of its seven main ions."""
    shifts = np.arange(-200, 701, 20) * 1e-6
    n = [(np.abs(x[:, None] - MAIN * (1 + s)).min(axis=0) < .008).sum() for s in shifts]
    if max(n) < 5:
        return np.zeros(len(x), bool)
    return np.abs(x[:, None] / (1 + shifts[int(np.argmax(n))]) - np.array(PFK)).min(axis=1) < .012


def chemotion(stats=None):
    """Direct-probe spectra of compounds made in university laboratories. Every file holds some twenty scans while the probe warms up; the one that agrees best with the peak list the chemist typed is used.

    Two things in the preparation would mislead a search, so both are looked for: ions of the reference compound perfluorokerosene, let in for the mass calibration (taken out by exact mass, unless the molecule has
    fluorine), and a matrix (3-nitrobenzyl alcohol: 136, 137, 154), which means fast-atom bombardment and not electron impact, whatever the text says.
    """
    from rdkit import Chem, RDLogger
    from rdkit.Chem.Descriptors import ExactMolWt
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    RDLogger.DisableLog("rdApp.*")
    stats = Counter() if stats is None else stats
    z = RAW / "chemotion_ms/z"
    for m in json.loads((z / "msei_final.txt").read_text()):
        text, mol = m["content"] or "", Chem.MolFromMolBlock(m["molfile"] or "")
        if mol is None or not mol.GetNumAtoms() or any(a.GetAtomicNum() == 0 for a in mol.GetAtoms()):
            stats["no readable structure"] += 1
            continue
        smiles, mass = Chem.MolToSmiles(mol), ExactMolWt(mol)
        fluor, best = any(a.GetSymbol() == "F" for a in mol.GetAtoms()), None
        # typed list: "354/352 (100/89)" or "226 (100)"; the exact-mass sentence after HRMS is left aside
        typed = {}
        for a, b in re.findall(r"(\d{2,4}(?:\.\d+)?(?:/\d{2,4}(?:\.\d+)?)*)\s*\((\d{1,3}(?:/\d{1,3})*)(?:\s*%)?\)", re.split(r"HR-?MS|HRMS", text)[0]):
            for x, y in zip(a.split("/"), b.split("/")):
                typed[int(float(x) + .3)] = float(y)
        for g in sorted((z / str(m["analysis_id"])).rglob("*.jdx")):
            for k, page in enumerate(re.split(r"^##PAGE=", g.read_text(errors="replace"), flags=re.M)[1:], 1):
                p = np.array(re.findall(r"^\s*(\d+\.?\d*)\s*,\s*(\d+\.?\d*(?:[eE][+-]?\d+)?)\s*$", page, re.M), float)
                if len(p) < 5:
                    continue
                p = p[p[:, 1] > 0]
                pfk = reference(p[:, 0])
                share = p[pfk, 1].sum() / p[:, 1].sum()
                if not fluor:
                    p = p[~pfk]
                if len(p) < 5:
                    continue
                u = defaultdict(float)
                for x, y in p:
                    u[int(x + .3)] = max(u[int(x + .3)], y)
                keys = [q for q in typed if q >= p[0, 0] - 1]
                a, b = np.array([typed[q] for q in keys]), np.array([u.get(q, 0) for q in keys])
                fit = float((a ** .5 @ b ** .5) / (np.sqrt(a.sum() * max(sum(u.values()), 1e-9)))) if len(keys) >= 3 else np.nan
                order = (fit if fit == fit else 0, p[:, 1].sum() * 1e-15)
                if best is None or order > best[0]:
                    best = order, fit, p, u, share, g.name, k
        if best is None:
            stats["no peaks"] += 1
            continue
        _, fit, p, u, share, name, scan = best
        top = p[:, 1].max()
        matrix = sum(u.get(q, 0) for q in (154, 136, 137)) > .8 * top and u.get(154, 0) > .15 * top and u.get(136, 0) > .15 * top and abs(mass - 153.04) > 2
        whole = [ExactMolWt(q) for q in Chem.GetMolFrags(mol, asMols=True)] + [mass]       # a salt shows only its organic part
        # the survey scans read about 0.04 % too high, so a unit mass is all that can be asked
        near, plus = (max([p[np.abs(p[:, 0] - (w + h) * 1.0002) < .3 + .0002 * w, 1].max(initial=0) for w in whole if w > 40]) for h in (0, 1.0073))
        seen = "molecular ion seen" if near > .005 * top else "only the protonated molecule seen" if plus > .005 * top else "no molecular ion"
        fab = matrix or "FAB" in text and "EI" not in text
        if seen == "no molecular ion" and not fit >= .5:
            stats["neither the molecular ion nor the typed peaks"] += 1       # nothing ties the file to the structure
            continue
        heat = re.search(r"(\d{2,3})\s*°\s*C", text)
        stats["FAB, by its matrix peaks" if matrix else "EI"] += 1
        stats[seen] += 1
        yield base("MS", "MS (FAB, direct probe)" if fab else "EI-MS (direct probe)", accession=f"chemotion_ms:{m['analysis_id']}", inchikey="", smiles=smiles, name="", formula=CalcMolFormula(mol), ion_mode="positive", ionisation="FAB" if fab else "EI", collision_energy="" if fab else "70 eV" if "70 eV" in text else "",
                   instrument=m["instruments"] or "", instrument_type="direct probe, double-focusing sector", contributor="Chemotion", authors=m["authors"], parent=mass,
                   sample="made in a university laboratory; put on the probe as a solid or oil" + (f", probe at {heat[1]} °C" if heat else ""),
                   notes="; ".join(x for x in (seen, f"scan {scan} of {name}", f"agreement with the chemist's typed peaks {fit:.2f}" if fit == fit else "no typed peaks to compare with",
                                               f"calibration ions of perfluorokerosene {'left in, the molecule has fluorine' if fluor else 'taken out'} ({share:.0%} of the signal)" if share > .01 else "",
                                               "peaks of a 3-nitrobenzyl alcohol matrix: fast-atom bombardment, filed as EI by its authors" if matrix else "") if x),
                   mz=p[:, 0], intensity=p[:, 1])
    print("chemotion_ms", dict(stats))


def mark(d):
    """What makes two spectra the same: the molecule and its five largest peaks."""
    out = []
    for k, x, y in zip(d.inchikey14, d.mz, d.intensity):
        x, y = np.asarray(x), np.asarray(y)
        out.append(k + "|" + ",".join(f"{v:.2f}" for v in np.sort(x[np.argsort(-y, kind="stable")[:5]])))
    return pd.Series(out, d.index)


def sift(sid, rows, have, splash, keep, per=4):
    """The spectra of one source whose molecule passes `keep`, whose ion fits the structure and that are not in `have` yet: at most `per` of a molecule for one ion and one laboratory, spread over the collision energies."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem.Descriptors import ExactMolWt
    RDLogger.DisableLog("rdApp.*")
    d = pd.DataFrame([dict(r, **dict(zip(("mz", "intensity"), tidy(r["mz"], r["intensity"])))) for r in rows])
    n = [len(d)]
    if "inchi" not in d:
        d["inchi"] = ""
    d = M.structures(d.reset_index(drop=True))
    d["inchikey14"] = d.inchikey.fillna("").str[:14]
    d = d[(d.inchikey14 != "") & keep(d.inchikey14)]
    n.append(len(d))
    w = {}
    for s in d.smiles.unique():
        m = Chem.MolFromSmiles(s) if s else None
        w[s] = ExactMolWt(m) if m else np.nan
    d["parent"] = d.smiles.map(w).fillna(d["parent"] if "parent" in d else np.nan)
    e = np.array([expected(a, b) for a, b in zip(d.parent, d.adduct if "adduct" in d else [""] * len(d))])
    off = np.abs(e - d.get("precursor_mz", pd.Series(np.nan, d.index)).astype(float)) > .6
    d = d[~off & (d.mz.str.len() >= 3)]
    n.append(len(d))
    k = mark(d)
    d = d[~k.isin(have) & ~k.duplicated() & ~d.get("splash", pd.Series("", d.index)).isin(splash)]
    n.append(len(d))
    if sid not in ("chemotion_ms",):       # spread over the energies: one per energy first, the richest spectrum of each
        d = d.assign(rich=-d.mz.str.len()).sort_values("rich", kind="stable")
        g = ["inchikey14", "adduct", "ion_mode", "contributor"]
        d["turn"] = d.groupby(g + ["collision_energy"]).cumcount()
        d = d.sort_values(["turn", "rich"], kind="stable")
        d = d[d.groupby(g).cumcount() < per].sort_index()
    have |= set(mark(d))
    print(sid, "read, with a wanted structure, ion fits the structure, not held yet, kept:", *n, len(d), flush=True)
    return M.finish(d.reset_index(drop=True), sid)


def whole(parts):
    """One table in the columns of the corpus."""
    from rdkit import Chem
    d = pd.concat(parts, ignore_index=True)
    for c in M.MS_COLUMNS:
        if c not in d:
            d[c] = None
        if c not in ("mz", "intensity", "pubchem_cid", "material_label") and not pd.api.types.is_numeric_dtype(d[c]):
            d[c] = d[c].fillna("")
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    f = {s: CalcMolFormula(m) if (m := Chem.MolFromSmiles(s)) else "" for s in d.smiles[d.formula == ""].unique()}
    d["formula"] = d.formula.where(d.formula != "", d.smiles.map(f)).fillna("")
    d["precursor_mz"], d["retention_index"] = d.precursor_mz.astype(float), np.nan
    d["pubchem_cid"] = pd.Series(pd.NA, d.index, dtype="Int64")
    d["derivative"] = M.derivatives(d)
    d = d[M.MS_COLUMNS + ["inchikey14"]]
    return d


def ms(per=4):
    """ms7.parquet, without the drug collections."""
    stop, parts = drugs(), []
    old = pd.read_parquet(OUT / "molecules/ms.parquet", columns=["inchikey14", "splash", "mz", "intensity"])
    have, splash = set(mark(old)), set(old.splash) - {""}
    print("held", len(old), flush=True)
    del old
    for sid, rows in (("flavonoids_ms", flavonoids()), ("etplib_np", etplib()), ("recetox_esi", recetox_esi()), ("chemotion_ms", chemotion()), ("msnlib", msnlib()), ("gnps", gnps())):
        parts.append(sift(sid, rows, have, splash, lambda k: ~k.isin(stop), per))
    d = whole(parts)
    d.to_parquet(DEST / "ms7.parquet", compression="zstd", compression_level=15, index=False)
    print(len(d), "spectra,", d.inchikey14.nunique(), "molecules")


# ---- infrared ----

LIQUIDS = {"DOL": ("1,3-dioxolane", "C1COCO1"), "DME": ("1,2-dimethoxyethane", "COCCOC"), "C6F6": ("hexafluorobenzene", "Fc1c(F)c(F)c(F)c(F)c1F"), "DMC": ("dimethyl carbonate", "COC(=O)OC"), "VC": ("vinylene carbonate", "O=c1occo1"), "EC": ("ethylene carbonate", "O=C1OCCO1"),
           "EMC": ("ethyl methyl carbonate", "CCOC(=O)OC"), "FEC": ("fluoroethylene carbonate", "O=C1OCC(F)O1"), "Tert-amyl_ethyl_ether": ("tert-amyl ethyl ether", "CCOC(C)(C)CC"), "1-1-3-3-tetramethoxypropane": ("1,1,3,3-tetramethoxypropane", "COC(OC)CC(OC)OC"),
           "acetonitrile": ("acetonitrile", "CC#N"), "1-4-bis-trifluoromethyl-benzene": ("1,4-bis(trifluoromethyl)benzene", "FC(F)(F)c1ccc(cc1)C(F)(F)F"), "3-butoxypropionitrile": ("3-butoxypropionitrile", "CCCCOCCC#N"), "Bis-2-2-2-trifluoroethyl-ether": ("bis(2,2,2-trifluoroethyl) ether", "FC(F)(F)COCC(F)(F)F"),
           "Tert-butyl_methyl_ether": ("tert-butyl methyl ether", "COC(C)(C)C"), "propylene_carbonate": ("propylene carbonate", "CC1COC(=O)O1")}
SOURCES["liquid_ir"] = _z(25138987, "Liquid-phase infrared spectra for the identification of compounds in mixtures, measured part", "Melle, Nguyen, Lopez, Schwalbe-Koda", files=[r"experimental-ir\.zip$"],
                          note="Only the pure liquids. The ten mixtures and the files EMS, TTE, TFA and EDA, whose short names are not explained in the deposit, are left out. The rest of the deposit is computed and was not taken.")
SOURCES["alberts_ir"] = _z(15496312, "Measured spectra of 16 molecules, data for a paper on automated structure elucidation", "Alberts, Hartrampf, Laino", files=[r"Experimental Data\.zip$"], note="Infrared only. The 1H and 13C spectra are raw instrument files without peak lists.")
SOURCES["chemotion_ms"] = dict(kind="by hand", rec="", patterns=[], licence_id="CC-BY-NC-SA-4.0", url="https://doi.org/10.35097/1663", title="Chemotion Repository, mass spectrometry data", by="Bräse, Jung, Huang, Lin; the chemist is named on every spectrum",
                               quote='"CC BY-NC-SA 4.0 Attribution-NonCommercial-ShareAlike"', note="Downloaded by a person. The archive's own description and its DOI record name the same licence. The compounds were put on a heated probe as made, so residues and calibration ions can show. The m/z of these scans read about 0.04 % too high (0.1 at m/z 300): compare them at unit mass.")
M.SOURCES.update(SOURCES)


def xlsx(path):
    """Rows of the first sheet, as dictionaries by column letter."""
    import zipfile
    from xml.etree import ElementTree as E
    n = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    z = zipfile.ZipFile(path)
    words = ["".join(t.text or "" for t in s.iter(n + "t")) for s in E.fromstring(z.read("xl/sharedStrings.xml"))]
    for r in E.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(n + "row"):
        yield {re.sub(r"\d", "", c.get("r")): words[int(c.find(n + "v").text)] if c.get("t") == "s" else c.find(n + "v").text for c in r if c.find(n + "v") is not None}


def infrared():
    """One spectrum per measurement, absorbance on 4 cm-1 steps with the baseline removed (ident.structure.trace), and the bands the chemist typed."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    from ident import structure as S
    RDLogger.DisableLog("rdApp.*")
    rows, stats = [], Counter()

    def add(sid, acc, smiles, curve, name="", bands=(), **kw):
        mol = Chem.MolFromSmiles(smiles)
        x, y = curve
        k = np.isfinite(y)
        rows.append(dict(kw, source_id=sid, accession=f"{sid}:{acc}", name=name, smiles=Chem.MolToSmiles(mol), inchikey=Chem.MolToInchiKey(mol), formula=CalcMolFormula(mol), wavenumber=np.asarray(x[k], "f4"), absorbance=np.asarray(y[k], "f4"), bands_cm1=[float(b[0]) for b in bands], bands_strength=[b[1] for b in bands]))
    raw = RAW / "chemotion_ir"
    for m in json.loads(next(raw.rglob("meta_data.json")).read_text()):
        mol = Chem.MolFromSmiles(m["cano_smiles"] or "")
        if mol is None or "." in m["cano_smiles"] or not mol.GetNumAtoms() or any(a.GetAtomicNum() == 0 for a in mol.GetAtoms()):
            stats["no single, complete structure"] += 1
            continue
        try:
            text = "".join(o["insert"] for o in json.loads(m["content"])["ops"] if isinstance(o.get("insert"), str))
        except (ValueError, KeyError, TypeError):
            text = ""
        try:
            bands = S.read_ir(text.split("=", 1)[-1])
        except ValueError:
            bands = []
        done = False
        for d in m["datasets"]:
            for a in d["attacments"]:
                f = raw / "exp" / a["identifier"].split("/")[-1]
                if done or not f.is_file():
                    continue
                try:
                    c = S.read_ir(str(f))
                except (ValueError, KeyError, IndexError):
                    continue
                if not isinstance(c, tuple) or np.isfinite(c[1]).sum() < 300:
                    continue
                head, inst = text[:80] + " " + (d["instrument"] or ""), d["instrument"] or ""
                add("chemotion_ir", m["analysis_id"], m["cano_smiles"], c, bands=bands if isinstance(bands, list) and len(bands) >= 3 else [], authors="; ".join(x["name"] for x in m["authors"]), instrument=inst.strip(),
                    sampling="ATR" if re.search("ATR", head) else "KBr pellet" if "KBr" in head else "film" if re.search("film", head, re.I) else "not stated", sample="made in a university laboratory")
                done = True
        stats["read" if done else "no readable curve"] += 1
    who = SOURCES["liquid_ir"]["by"]
    for f in sorted((RAW / "v7/liquid_ir").rglob("*.csv")):
        if f.stem in LIQUIDS:
            q = pd.read_csv(f)
            add("liquid_ir", f.stem, LIQUIDS[f.stem][1], S.trace(q.iloc[:, 0], q.iloc[:, 1], False), name=LIQUIDS[f.stem][0], authors=who, instrument="", sampling="ATR", sample="pure liquid")
    root = next((RAW / "v7/alberts").glob("Exp*"))
    table = [r for r in xlsx(root / "Reference.xlsx")]
    head = {v.strip(): k for k, v in table[0].items()}
    for r in table[1:]:
        f = next(iter((root / r[head["ID"]]).glob("*IR.csv")), None) if head["ID"] in r else None
        if f:
            q = pd.read_csv(f, sep=";", skiprows=1, encoding="utf-8-sig")
            add("alberts_ir", r[head["ID"]], r[head["Smiles"]], S.trace(q.iloc[:, 0], q.iloc[:, 1], True), name=r[head["Name"]], authors=SOURCES["alberts_ir"]["by"], instrument="", sampling="not stated", sample="purchased compound")
    d = pd.DataFrame(rows)
    d = d[d.inchikey != ""].reset_index(drop=True)
    d["record_id"] = d.groupby("source_id").cumcount().map("{:06d}".format)
    d["record_id"] = d.source_id + "-" + d.record_id
    d["inchikey14"], d["technique"], d["measured"] = d.inchikey.str[:14], "infrared", True
    d["licence_id"], d["url"] = d.source_id.map(lambda s: SOURCES[s]["licence_id"]), d.source_id.map(lambda s: SOURCES[s]["url"])
    d.to_parquet(DEST / "infrared7.parquet", compression="zstd", index=False)
    print(len(d), "spectra,", d.inchikey14.nunique(), "molecules;", dict(d.source_id.value_counts()), dict(d.sampling.value_counts()), dict(stats))


LEFT_OUT = {
    "CH-NMR-NP (JEOL), also inside the MARINA deposit (Zenodo 23467495)": '"the copyright of database is held by Dr. Kikuko Hayamizu", "charge free service for all users". No permission to copy is stated, so it waits for one.',
    "NAPROC-13": '"No license is needed for academic, nonprofit, and personal use." Nothing is said about taking the whole database, so it waits for a permission.',
    "UCB-GLOBES (Zenodo 18176761, CC BY 4.0)": "Electron-impact spectra of compounds in outdoor air and oxidation experiments. Not one of its 25,689 entries has the field for a confirmed match filled in, so the names are likely matches at best.",
    "Fluorinated compounds (Zenodo 17744900, CC BY 4.0)": "Mostly copies of GNPS spectra.",
    "Plastics from electronic waste (Zenodo 10045296, CC BY 4.0)": "A binary instrument format; compounds were named by a match with the NIST library, not with a standard.",
    "MSnLib, drug and bioactive collections": "Drugs are paused.",
    "GNPS multiplex synthesis library (about 280,000 spectra after the cap)": "Made by running many reactions in one pot; each product is named by its expected mass and was never isolated, so it does not belong in a reference library.",
    "RIKEN plant metabolites, MassBank and other libraries inside the GNPS file": "Held already or taken from their own source; only spectra that differ from the ones held are added.",
    "Computed sets (Zenodo 11076756, 16417648, 14770232, 24927199, 25224925, ISDB, the computed part of MARINA)": "Computed, not measured.",
    "Copies of NIST data (Zenodo 12786324, 7530397)": "NIST's terms.",
    "GNPS suspect and propagated libraries (Zenodo 8282733)": "Named by likeness and not with a standard.",
    "WUR Mass Spectral Library (Zenodo 20552933, CC BY 4.0)": "The record lists no files to a program.",
    "ATR-FTIR of fuels and 104 pure components (Zenodo 24155485, CC BY-NC 4.0)": "Under embargo.",
    "Neuroactive compounds (Zenodo 17039263) and LC-MS of pharmaceuticals (1322488)": "Drugs are paused.",
}


def sources():
    """data/molecules/SOURCES_7.md"""
    L = ["# Sources of the molecule data added for version 7", "", "Written by `python -m agents.molecules7 sources`. Every spectrum also carries its own licence, authors and address. None of the spectra are in this repository.", "", "| source | title | by | licence | note |", "|---|---|---|---|---|"]
    L += [f"| [{k}]({s['url']}) | {s['title']} | {s['by']} | {s['licence_id']}{'<br>' + s['quote'] if s.get('quote') else ''} | {s.get('note') or ''} |" for k, s in {**SOURCES, "nmrexp": M.SOURCES["nmrexp"]}.items()]
    L += ["", "Where no words are quoted, the licence is the one in the licence field of the Zenodo record.", "", "## Looked at, not used", ""] + [f"- **{k}**: {v}" for k, v in LEFT_OUT.items()]
    (M.DATA / "SOURCES_7.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    {"names": names, "nmr": nmr, "wide": wide, "ms": ms, "infrared": infrared, "sources": sources}[sys.argv[1]]()
