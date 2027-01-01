"""python -m agents.drug_report FOLDER     coverage.csv (which common drug has which technique, in version 7 and after) and SOURCES.md for the hand-over"""
import sys
from pathlib import Path

import pandas as pd

from .drug_spectra import SOURCES as CURVES
from .drugs import DEST, SOURCES, common
from .harvest import OUT

NAMES = {"infrared": "infrared", "Raman": "Raman", "near-infrared": "near-infrared", "DSC": "DSC", "TGA": "weight loss", "powder XRD": "powder diffraction, measured", "NMR of a solid, 13C": "13C of the solid"}


def main(folder):
    folder = Path(folder)
    c = common()[["name", "group", "key"]].reset_index(drop=True)
    ms = lambda f: pd.read_parquet(f, columns=["inchikey14", "ionisation"])
    old, new = ms(OUT / "molecules/ms.parquet"), ms(DEST / "ms8_drugs.parquet")
    n0, n1 = (pd.read_parquet(f, columns=["inchikey14", "nucleus"]) for f in (OUT / "molecules/nmr.parquet", DEST / "nmr8_drugs.parquet"))
    sw = [pd.read_parquet(DEST / f"swgdrug_{q}.parquet", columns=["inchikey14"]).inchikey14 for q in ("infrared", "ms")]       # private training only
    sp = pd.read_parquet(DEST / "drug_spectra.parquet", columns=["inchikey14", "technique", "role"])
    x = pd.read_parquet(DEST / "drug_xrd_SIMULATED.parquet", columns=["inchikey14"])
    count = lambda s: c.key.map(s.value_counts()).fillna(0).astype(int)
    ei = lambda d: d.ionisation.str.contains(r"(?:^|-)EI(?:$|-)")
    c["ms_ms_before"], c["ms_ms_added"] = count(old.inchikey14[~ei(old)]), count(new.inchikey14[~ei(new)])
    c["gc_ms_before"], c["gc_ms_added"] = count(old.inchikey14[ei(old)]), count(new.inchikey14[ei(new)])
    c["swgdrug_infrared_added_PRIVATE"], c["swgdrug_gc_ms_added_PRIVATE"] = count(sw[0]), count(sw[1])
    for q in ("1H", "13C"):
        c[f"nmr_{q}_before"], c[f"nmr_{q}_added"] = count(n0.inchikey14[n0.nucleus == q]), count(n1.inchikey14[n1.nucleus == q])
    one = sp[sp.role.isin(["drug", "medicine", "seized sample"])]
    for t, n in NAMES.items():
        c[n.replace(" ", "_").replace(",", "") + "_added"] = count(one.inchikey14[one.technique == t])
    c["powder_diffraction_SIMULATED_added"] = count(x.inchikey14)
    c.to_csv(folder / "coverage.csv", index=False)
    k = [q for q in c.columns if q.endswith(("_before", "_added", "_PRIVATE"))]
    u = c.drop_duplicates("key")
    print(len(u), "different skeletons"), print((u[k] > 0).sum().to_string())
    for a, b in (("ms_ms_before", "ms_ms_added"), ("nmr_1H_before", "nmr_1H_added"), ("nmr_13C_before", "nmr_13C_added")):
        print(a[:-7], int((u[a] > 0).sum()), "->", int((u[a] + u[b] > 0).sum()))
    print("no data at all:", u.name[(u[k].sum(axis=1) == 0)].tolist())
    print("no mass spectrum:", u.name[(u[[q for q in k if "ms" in q.split("_")]].sum(axis=1) == 0)].tolist())
    t = ["| source | what | authors | licence | address |", "|---|---|---|---|---|"]
    for i, s in {**SOURCES, **CURVES}.items():
        t.append(f"| {i} | {s['title']}{'. ' + s['note'] if s.get('note') else ''} | {s.get('authors') or s.get('by')} | {s['licence_id']} | {s['url']} |")
    t.append("| cod | Crystallography Open Database, structures behind drug_xrd_SIMULATED; each row names its entry and paper | the authors of each entry | CC0-1.0 (public domain) | https://www.crystallography.net/cod/ |")
    t.append("| swgdrug_ir, swgdrug_ms | SWGDRUG infrared library 3.1 and mass spectral library 3.14 | SWGDRUG | none stated: private training only, never shared | https://www.swgdrug.org |")
    (folder / "SOURCES.md").write_text("# Sources of the common-drug records\n\n" + "\n".join(t) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
