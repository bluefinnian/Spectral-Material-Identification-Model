"""Common drugs for version 8 of the corpus: the molecules of data/drugs/common_drugs.csv, and the other medicines that MSnLib's drug collection holds.

python -m agents.drugs ms         ms8_drugs.parquet: MS/MS spectra from the drug collections that version 7 left out
python -m agents.drugs nmr        nmr8_drugs.parquet: 1H, 13C and 19F peak lists read out of papers (NMRexp)
python -m agents.drug_spectra measured   drug_spectra.parquet: infrared, Raman, near-infrared, DSC, weight loss, diffraction and solid 13C NMR, all measured
python -m agents.drug_crystals           drug_xrd_SIMULATED.parquet: powder lines calculated from measured crystal structures. No instrument measured them.
python -m agents.drug_report FOLDER      coverage.csv and SOURCES.md

Columns of the molecule tables are those of agents.molecules. Raw files go to data/raw/<source> by hand, addresses in SOURCES. Outputs go to data/raw/v8drugs.
The list of common drugs is our own choice (everyday prescriptions, over-the-counter medicines, essential medicines, and the controlled substances that
forensic laboratories meet most). Names were turned into structures with PubChemLite; the first block of the InChIKey is the key, so a mirror image or
a salt partner counts as the same drug (ofloxacin and levofloxacin, for instance, cannot be told apart by any of these spectra).
"""
import io, json, re, sys, zipfile
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from . import molecules as M
from . import molecules7 as M7
from .harvest import OUT, RAW, ROOT

DEST = RAW / "v8drugs"
LIST = ROOT / "data/drugs/common_drugs.csv"
_z = M._z
SOURCES = {
    "msnlib": dict(M7.SOURCES["msnlib"], note="Version 8 adds the drug collection, and from the bioactive collection the common drugs."),
    "gnps": dict(M7.SOURCES["gnps"], note="Version 8 adds the drug collections of GNPS (FDA-approved, Prestwick, NIH clinical and pharmacologically active, and others)."),
    "recetox_drugs": _z(6325572, "RECETOX Exposome HR-[ESI]-MS library, pharmaceuticals", "Biomarker Analytical Laboratories, RECETOX, Masaryk University", "CC-BY-NC-4.0",
                        note="Zenodo's licence field says CC BY 4.0, the description and every record say CC BY-NC. The stricter one is applied."),
    "nmrexp": M.SOURCES["nmrexp"],
}
M.SOURCES.update(SOURCES)
# what M7 left out because it names a drug collection; copies, computed spectra and spectra named by likeness stay out
NOT_GNPS = re.compile(r"PROPOG|PROPAG|SUSPECT|DEREPLICATOR|ISDB|INSILICO|IN-SILICO|LIPIDBLAST|NIST\d|NIST(?!.*NIH)|MASSBANK|MONA|HMDB|RESPECT|CASMI|MSNLIB|MULTIPLEX|LYSATE|CRUDE|PNNL", re.I)


def common():
    c = pd.read_csv(LIST, dtype=str).fillna("")
    return c[c.key != ""]


def wanted():
    """(common drugs, every drug): the second adds the molecules of MSnLib's drug collection."""
    d = pd.read_parquet(RAW / "msnlib/msnlib_ms2.parquet", columns=["inchikey", "source_file"])
    c = set(common().key)
    return c, c | set(d.inchikey[d.source_file.str.contains("mcedrug")].str[:14])


def recetox():
    for g in sorted((RAW / "recetox_drugs").glob("*.msp")):
        for f, p in M.msp(g):
            yield M7.base(accession=f"recetox_drugs:{f['name']}:{f.get('ionmode', '')}:{f.get('scannumber', '')}", inchikey=f.get("inchikey", ""), name=f["name"], smiles=f.get("smiles", ""), formula=f.get("formula", ""), ion_mode=f.get("ionmode", "").lower(),
                          collision_energy=f.get("collisionenergy", ""), precursor_mz=M.number(f.get("precursormz")), adduct=f.get("precursortype", ""), instrument=f.get("instrument", ""), instrument_type=f.get("instrumenttype", ""),
                          retention_time=f"{f.get('retentiontime', '')} min", contributor="RECETOX", authors=f.get("authors", ""), sample="pharmaceutical standard", mz=p[:, 0], intensity=p[:, 1])


def mark_common(d):
    d["common_drug"] = d.inchikey14.isin(set(common().key))
    return d


def ms(per=4):
    few, every = wanted()
    old = pd.read_parquet(OUT / "molecules/ms.parquet", columns=["inchikey14", "splash", "mz", "intensity"])
    have, splash = set(M7.mark(old)), set(old.splash) - {""}
    del old
    keep = lambda k: k.isin(every)
    parts = [M7.sift("recetox_drugs", recetox(), have, splash, keep, per),
             M7.sift("msnlib", M7.msnlib(lambda f: f.str.contains("mcedrug|mcebio")), have, splash, keep, per),
             M7.sift("gnps", M7.gnps(NOT_GNPS), have, splash, keep, per)]
    d = mark_common(M7.whole(parts))
    d["record_id"] = "d8-" + d.record_id       # version 7 numbered the same sources from 0
    d.to_parquet(DEST / "ms8_drugs.parquet", compression="zstd", compression_level=15, index=False)
    print(len(d), "spectra,", d.inchikey14.nunique(), "molecules,", d.inchikey14[d.common_drug].nunique(), "of them common drugs")
    print(d.contributor.value_counts().head(25).to_string())


def nmr():
    """All spectra of common drugs, and of other drugs, that the corpus does not hold."""
    old = pd.read_parquet(OUT / "molecules/nmr.parquet")
    cols = [c for c in old.columns if c != "duplicate_of"]
    d = M7.papers(wanted()[1])
    d = M7.finish_nmr(d[~d.accession.isin(set(old.accession)) & ~d.record_id.isin(set(old.record_id))].reset_index(drop=True))
    for k in cols:
        if k not in d:
            d[k] = "" if old[k].dtype == object else np.nan
        if old[k].dtype == object and k not in ("shift_ppm", "multiplicity", "coupling_hz", "atoms"):
            d[k] = d[k].fillna("")
    s = M7.same(d)
    k = ~s.isin(set(M7.same(old)))
    d, s = d[k], s[k]
    d["duplicate_of"] = d.record_id.groupby(s).transform("first").where(lambda f: f != d.record_id, "")
    d = mark_common(d[cols + ["duplicate_of"]].copy())
    d.to_parquet(DEST / "nmr8_drugs.parquet", compression="zstd", index=False)
    print(len(d), "spectra,", d.inchikey14.nunique(), "molecules,", d.inchikey14[d.common_drug].nunique(), "of them common drugs;", dict(d.nucleus.value_counts()))


if __name__ == "__main__":
    DEST.mkdir(parents=True, exist_ok=True)
    globals()[sys.argv[1]]()
