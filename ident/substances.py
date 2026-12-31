"""Which entries are one substance written in different ways? python -m ident.substances   (needs rdkit, which nothing else here does)

A salt, a charged form and a tautomer have their own InChIKey, and an MS/MS spectrum cannot tell them from the parent molecule. This writes data/molecules/same_substance.csv: each such key and the key
that stands for it, the one with most spectra. Metal complexes and entries without a usable structure are left as they are.
"""
from multiprocessing import Pool
import pandas as pd

from agents.harvest import ROOT

DATA, FILE = ROOT / "corpus/molecules", ROOT / "data/molecules/same_substance.csv"
METAL = r"\[[^\]]*(?:Pt|Pd|Ni|Cu|Fe|Co|Zn|Ru|Rh|Ir|Au|Ag|Sn|Hg|Mg|Al|Ti|Zr|Mo|W|Cr|Mn|Hf|Re|Os|Sb|Bi|Pb|Ge)"
_tools = None


def standard(smiles):
    """First InChIKey block of the largest organic part, uncharged, without mirror-image marks, in rdkit's standard tautomer."""
    global _tools
    from rdkit import Chem, RDLogger
    from rdkit.Chem.MolStandardize import rdMolStandardize as R
    if _tools is None:
        RDLogger.DisableLog("rdApp.*")
        p = R.CleanupParameters(); p.maxTautomers = 100; p.maxTransforms = 100
        _tools = R.TautomerEnumerator(p), R.Uncharger(), R.LargestFragmentChooser(preferOrganic=True)
    try:
        m = _tools[2].choose(Chem.MolFromSmiles(smiles))
        if m.GetNumHeavyAtoms() < 4:
            return None
        Chem.RemoveStereochemistry(m)
        m = _tools[1].uncharge(m)
        return Chem.MolToInchiKey(_tools[0].Canonicalize(m) if m.GetNumHeavyAtoms() <= 90 else m)[:14] or None
    except Exception:       # a structure rdkit cannot read stays its own substance
        return None


def main():
    every = pd.concat([pd.read_parquet(DATA / f"{k}.parquet", columns=["inchikey14", "smiles"]) for k in ("ms", "nmr")])
    n = every.inchikey14.value_counts()
    a = every.dropna()[lambda d: (d.smiles != "") & (d.inchikey14 != "")].drop_duplicates("inchikey14")
    a = a[~a.smiles.str.contains(METAL)]
    with Pool() as p:
        a["same"] = p.map(standard, a.smiles.tolist(), chunksize=200)
    a = a.dropna(subset=["same"])
    a = a[a.groupby("same").inchikey14.transform("nunique") > 1].assign(n=lambda d: d.inchikey14.map(n)).sort_values(["same", "n", "inchikey14"], ascending=[True, False, True])
    a["key"] = a.groupby("same").inchikey14.transform("first")
    a[a.key != a.inchikey14][["inchikey14", "key"]].to_csv(FILE, index=False)


if __name__ == "__main__":
    main()
