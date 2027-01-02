"""Splits, a plain library-search check, and the coverage report for the mass spectra and NMR spectra.

usage: python -m agents.molecule_report

splits/molecules_ms.csv, splits/molecules_nmr.csv   record_id, group, part, random_part, known
    part         grouped: a laboratory (mass spectra) or a paper (NMR) is wholly in train, validation or test. Report this one.
    random_part  spectra shuffled one by one: the leaked baseline.
    known        the molecule also has a training spectrum of the same technique or nucleus, so a library search can answer.
splits/molecules_baseline.csv   how often the most similar training spectrum is the right molecule. Nothing is trained.
reports/molecule_census.md
"""
import re, zlib
import numpy as np, pandas as pd, scipy.sparse as sp

from .harvest import RAW, ROOT
from . import tables7, tables8  # noqa: F401  add the sources of versions 7 and 8
from .molecules import DATA, DEST, HELD, SOURCES

SPLITS, FAMILY = ROOT / "splits", {"GC-MS (EI)": "EI", "EI-MS (direct inlet)": "EI", "LC-MS/MS": "MS/MS", "MS/MS (direct infusion)": "MS/MS", "GC-MS/MS (soft ionisation)": "MS/MS"}
SHARE = {"test": 0.15, "validation": 0.10}


def laboratory(c):
    """Contributor names that are one laboratory."""
    for rx, g in ((r"^(Eawag|CASMI)", "Eawag"), (r"^RIKEN", "RIKEN"), (r"^(LCSB|ENTACT)", "LCSB"), (r"^nmrshiftdb2/", None)):
        if g and re.match(rx, c):
            return g
    return c


def split(d, table, seed=0):
    """Give whole groups to test and validation, in random order, until each family has its share; no group may hold more than 40 % of a family there."""
    rng = np.random.default_rng(seed)
    size = d.groupby(["family", "group"]).size().unstack(0, fill_value=0)
    order = rng.permutation(size.index)
    p = DATA / "split_groups.csv"  # groups that were placed before stay where they are; new ones go to training
    old = pd.read_csv(p).query("table == @table") if p.exists() else pd.DataFrame(columns=["group", "part"])
    placed = {g: w for g, w in zip(old.group, old.part) if w != "train"}
    for name, share in ({} if len(old) else SHARE).items():
        have = pd.Series(0, size.columns)
        for g in order:
            if g in placed:
                continue
            s = size.loc[g]
            if ((have + s)[s > 0] <= share * 1.4 * size.sum()[s > 0]).all():
                placed[g], have = name, have + s
            if (have >= share * size.sum()).all():
                break
    part = d.group.map(placed).fillna("train")
    r = rng.random(len(d))
    seen = {f: set(x.inchikey14) for f, x in d[part == "train"].groupby("family")}
    known = [k in seen.get(f, ()) for k, f in zip(d.inchikey14, d.family)]
    return d.assign(part=part, random_part=np.where(r < 0.15, "test", np.where(r < 0.25, "validation", "train")), known=known)


def vectors(xs, ys, lo, hi, step, spread=0):
    """Unit-length sparse vectors on a grid; spread also fills the neighbouring cells, so that small shifts still match."""
    rows, cols, vals = [], [], []
    for i, (x, y) in enumerate(zip(xs, ys)):
        c = np.floor((np.asarray(x, float) - lo) / step).astype(int)
        for k in range(-spread, spread + 1):
            ok = (c + k >= 0) & (c + k < (hi - lo) / step)
            rows.append(np.full(ok.sum(), i)); cols.append(c[ok] + k); vals.append(np.asarray(y, float)[ok] * (1 - abs(k) / (spread + 1)))
    m = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), (len(xs), int((hi - lo) / step)))
    n = np.sqrt(np.asarray(m.multiply(m).sum(1))).ravel()
    return sp.diags(1 / np.maximum(n, 1e-12)) @ m


def search(d, X, col, n=1000, seed=0):
    """Share of test spectra whose best match in the training spectra is the same skeleton, on molecules that have a training spectrum."""
    tr = np.flatnonzero(d[col] == "train")
    te = np.flatnonzero((d[col] == "test") & d.inchikey14.isin(set(d.inchikey14.iloc[tr])))
    if len(te) < 20:
        return None
    te = np.random.default_rng(seed).permutation(te)[:n]
    T = X[tr].T.tocsr()
    best = np.concatenate([np.asarray((X[te[i:i + 50]] @ T).argmax(1)).ravel() for i in range(0, len(te), 50)])
    return len(te), float((d.inchikey14.to_numpy()[tr][best] == d.inchikey14.to_numpy()[te]).mean()), d.inchikey14.iloc[tr].nunique()


def table(df):
    df = df.reset_index() if df.index.name or isinstance(df.index, pd.MultiIndex) else df
    return ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * df.shape[1]] + ["| " + " | ".join("" if v is None else str(v) for v in r) + " |" for r in df.itertuples(index=False)]


def main():
    ms, nmr = pd.read_parquet(DEST / "ms.parquet"), pd.read_parquet(DEST / "nmr.parquet")
    mol, link = pd.read_parquet(DEST / "molecules.parquet"), pd.read_parquet(DEST / "links.parquet")
    a = ms[(ms.inchikey14 != "") & ~ms.derivative & ms.technique.isin(FAMILY)].reset_index(drop=True)
    a = a[~a.duplicated(["inchikey14", "splash"]) | (a.splash == "")].reset_index(drop=True)
    a = split(a.assign(family=a.technique.map(FAMILY), group=a.contributor.map(laboratory)), "ms")
    b = nmr[nmr.nucleus.isin(["1H", "13C"]) & (nmr.duplicate_of == "")].reset_index(drop=True)
    ref = np.where((b.source_id == "nmrshiftdb2") & (b.publication != ""), "nmrshiftdb2/" + b.publication, b.contributor)
    b = split(b.assign(family=b.nucleus, group=[r if len(r) < 60 else f"{r[:40]}~{zlib.crc32(r.encode()):08x}" for r in ref]), "nmr")
    SPLITS.mkdir(exist_ok=True)
    for n, d in (("ms", a), ("nmr", b)):
        d[["record_id", "family", "group", "part", "random_part", "known"]].to_csv(SPLITS / f"molecules_{n}.csv", index=False)
    rows = []
    for fam in ("EI", "MS/MS", "13C", "1H"):
        d = (a if fam in ("EI", "MS/MS") else b)
        d = d[d.family == fam].reset_index(drop=True)
        if fam in ("EI", "MS/MS"):
            X = vectors(d.mz, [np.sqrt(np.asarray(y, float) / max(y.max(), 1e-12)) for y in d.intensity], 0, 1500, 1.0 if fam == "EI" else 0.05)
        else:
            X = vectors(d.shift_ppm, [np.ones(len(x)) for x in d.shift_ppm], *((-20, 260, 0.5, 2) if fam == "13C" else (-2, 18, 0.05, 2)))
        for col, name in (("part", "grouped"), ("random_part", "random (leaked)")):
            r = search(d, X, col)
            if r:
                rows.append((fam, name, r[0], r[2], round(100 * r[1], 1)))
    base = pd.DataFrame(rows, columns=["spectra", "split", "test spectra", "molecules in the library", "best match is the right molecule, %"])
    base.to_csv(SPLITS / "molecules_baseline.csv", index=False)

    L = ["# Mass spectra and NMR spectra: what is there", "", "Written by `python -m agents.molecule_report`. All spectra are measured; computed ones were left out.", ""]
    L += [f"**{len(ms):,} mass spectra** of {ms[ms.inchikey14 != ''].inchikey14.nunique():,} molecules and **{len(nmr):,} one-dimensional NMR spectra** of {nmr.inchikey14.nunique():,} molecules "
          f"({(nmr.duplicate_of != '').sum():,} of the NMR rows repeat another row's peak list for the same molecule and are marked).", "",
          "These identify molecules: monomers, additives, solvents, breakdown and pyrolysis products. They do not identify a plastic directly, because a solid polymer has to be dissolved, "
          "extracted or pyrolysed first. The table of polymer spectra below shows how few spectra were taken on a polymer itself.", ""]
    L += [f"{ms.derivative.sum():,} electron-impact spectra are marked `derivative`: they show a strong ion heavier than the molecule they are filed under, because the sample was silylated or similar first. They are left out of the splits, the search and the counts per molecule.", "",
          "Spectra from HMDB, MoNA and the no-derivatives part of MassBank, like all others here, are for private training and are not in the public repository.", ""]
    L += ["## By technique", ""] + table(ms.groupby("technique").agg(spectra=("record_id", "size"), molecules=("inchikey14", lambda v: v[v != ""].nunique()), laboratories=("contributor", "nunique")).sort_values("spectra", ascending=False))
    L += [""] + table(nmr.groupby("nucleus").agg(spectra=("record_id", "size"), molecules=("inchikey14", "nunique"), sources=("contributor", "nunique")).sort_values("spectra", ascending=False))
    pol = ms[ms.material_label.notna() & (ms.material_label != "")]
    L += ["", "## Spectra taken on a polymer or a pigment itself", ""] + table(pol.groupby(["material_label", "source_id", "technique"]).size().rename("spectra").reset_index())
    L += ["", "Eight 13C spectra of plastics themselves (ABS, polypropylene, a polyurethane) were found later. They are in corpus/techniques/nmr_plastics.parquet; see technique_census.md.", ""]
    L += ["## By material", "", "Molecules tied to each material and how many of them have at least one spectrum. EI = the GC-MS kind that pyrolysis gives.", ""]
    cl = link[link.match_on == "class"]
    L += table(cl.assign(EI=cl.ei_spectra > 0, MS=cl.ms_spectra > 0, H=cl["nmr_1H"] > 0, C=cl["nmr_13C"] > 0).groupby("material").agg(
        molecules=("molecule", "nunique"), with_EI=("EI", "sum"), with_any_MS=("MS", "sum"), with_1H=("H", "sum"), with_13C=("C", "sum")))
    direct = link[link.match_on == "raw name"].drop_duplicates("molecule")
    L += ["", f"Corpus samples that are a single molecule (mostly the USGS library): {len(direct)} molecules, of which {(direct.ms_spectra > 0).sum()} have a mass spectrum, "
          f"{(direct['nmr_1H'] > 0).sum()} a 1H and {(direct['nmr_13C'] > 0).sum()} a 13C spectrum.", ""]
    none = mol[(mol.ms_spectra == 0) & (mol.nmr_1H == 0) & (mol.nmr_13C == 0)].molecule
    L += ["No spectrum at all: " + ", ".join(none) + ".", "", f"PubChem numbers: {mol.pubchem_cid.notna().sum()} of {len(mol)} molecules ({mol.cid_from[mol.cid_from != ''].value_counts().to_dict()}).", ""]
    idx = pd.read_csv(next((RAW / "massbank_pubchem").glob("*.csv")), usecols=["ACCESSION"]).ACCESSION
    mb = ms[ms.source_id == "massbank"]
    L += [f"Of the {len(mb):,} MassBank spectra, {mb.accession.isin(set(idx)).sum():,} are in the file from which MassBank's spectra are put into PubChem.", ""]
    L += ["## Who measured them", "", f"Every row has `authors`, `publication`, `licence_id` and `url`. Mass spectra: {(ms.authors != '').mean():.1%} name authors."]
    x = nmr[nmr.source_id == "nmrexp"]
    L += [f"NMRexp spectra: {x.publication.str.startswith('10.').mean():.1%} give the paper's DOI, {(~x.authors.str.startswith('authors of')).mean():.1%} also list the authors. "
          f"nmrshiftdb2 spectra: {(nmr[nmr.source_id == 'nmrshiftdb2'].publication != '').mean():.1%} give a literature reference; the rest name only the submitter, "
          "often an institute's account (mainz, bulkload) and not a person.", ""]
    L += ["## Does a plain search work", "", "The most similar training spectrum gives the answer; nothing is trained. Only test spectra whose molecule is in the library count.", ""] + table(base)
    L += ["", "The grouped rows are the ones to quote.", "", "## Licences", ""] + table(ms.groupby(["source_id", "licence_id"]).size().rename("spectra").reset_index()) + [""]
    L += table(nmr.groupby(["source_id", "licence_id"]).size().rename("spectra").reset_index())
    (ROOT / "reports/molecule_census.md").write_text("\n".join(L) + "\n")

    S = ["# Sources of the mass spectra and NMR spectra", "", "PubChem itself measured none of them: it shows what these and other contributors send in. "
         "The spectra were taken from the contributors' own open files.", "", "| source | title | by | licence | note |", "|---|---|---|---|---|"]
    S += [f"| [{k}]({s['url']}) | {s['title']} | {s['by']} | {s['licence_id']} | {s.get('note') or ''} |" for k, s in SOURCES.items()]
    S += ["", "Contains information from nmrshiftdb2 (www.nmrshiftdb.org), which is made available under the nmrshiftdb2 Database License.", "", 'The structure check (`ident/shifts.py`) learned from about half of the papers in the full NMRexp table of 3.37 million spectra; the corpus tables hold only the molecules other sources have too. No spectrum of it is in the repository. NP-MRD and the Chemotion infrared spectra also test the check.', "", "## Looked at, not used", ""] + [f"- **{k}**: {v}" for k, v in HELD.items()]
    (ROOT / "data/molecules/SOURCES.md").write_text("\n".join(S) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
