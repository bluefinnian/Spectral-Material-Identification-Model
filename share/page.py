"""The list of sources the page shows, split by technique: python -m share.page FOLDER   (after share.export)

Every source of share/sources.csv is there with what it was used for: in the model, for scoring only, as a worked example, or left out and why.
"""
import json, sys
from pathlib import Path

import pandas as pd

from agents.harvest import ROOT
from share import alloys, chiral, nmr
from share.export import credits
from share.licences import EXAMPLES

LIBRARY = [dict(authors="Crystallography Open Database contributors", title="Crystallography Open Database (COD)", url="https://www.crystallography.net/cod/", licence="CC0-1.0", key="c"),
           dict(authors="Choudhary, Kamal", title="JARVIS-DFT 3D dataset", url="https://doi.org/10.6084/m9.figshare.6815699.v11", licence="CC-BY-4.0", key="j"),
           dict(authors="Hollarek, Daniel; Friederich, Pascal", title="opXRD: Open Experimental Powder X-ray Diffraction Database", url="https://zenodo.org/records/15298026", licence="CC-BY-4.0", key="o"),
           dict(authors="Tashiro K; Kusaka K; Yamamoto H; Hosoya T; Okada S; Ohhara T", title="Hybridization of Wide-Angle X-ray and Neutron Diffraction Techniques in the Crystal Structure Analyses of Synthetic Polymers (polyethylene cell)", url="https://doi.org/10.3390/polym15020465", licence="CC-BY-4.0", key="p")]

# Licences read on the source's own page by hand after the model was built; the next build can take these in.
CLEARED = {"cer_sic_neutron": "CC0-1.0"}


TITLES = json.loads((ROOT / "share/mass_titles.json").read_text())     # title, authors and address of the collections of mass spectra


def thermal(out):
    """DSC and TGA: share.thermal wrote which source holds what."""
    from .thermal import EXAMPLES as SHOWN
    s, pages = pd.read_csv(ROOT / "share/thermal_sources.csv"), {}
    c = credits(sorted(s.source_id.unique()))
    for k, q in s.groupby("technique"):
        m = json.loads((out / f"{k}.json").read_text()); used = {x["id"] for x in m["sources"]} | set(m.get("untaught", {}).get("sources", []))
        scored = set(pd.read_csv(ROOT / f"share/held_out_{k}_open.csv").source)
        pages[k] = [dict(id=r.source_id, **c[r.source_id], licence=r.licence, n=int(r.records), use=(u := "Model" if r.source_id in used else "Example" if r.source_id in SHOWN[k] else "Testing" if r.source_id in scored else "Not used"),
                         why="" if u != "Not used" else "no curve suited to the model" if r.shared else r.reason) for r in q.itertuples()]
    return pages


def mass(out):
    """Mass spectra: one line for each laboratory or library of a collection, and licence."""
    from .licences import reason
    from .molecules import EXAMPLE
    s = pd.read_csv(ROOT / "share/mass_sources.csv").fillna("")
    tested = set(pd.read_csv(ROOT / "share/held_out_msms_open.csv").laboratory)
    rows = []
    for r in s.itertuples():
        t = TITLES[r.source_id]; kind = "GC-MS" if r.family == "EI" else "MS/MS"
        use = "Model" if r.shared and r.group != EXAMPLE else "Example" if r.group == EXAMPLE else "Testing" if r.group in tested else "Not used"
        who = r.authors + (f"; and {r.more} more, credited beside each spectrum" if r.more else "")
        rows.append(dict(id=f"{r.source_id}|{r.group}|{r.licence}|{r.family}", authors=who or t.get("authors", ""), title=f"{t['title']}{'' if t.get('whole') else ': ' + r.group.split('/')[-1].replace('_', ' ')} ({kind})", url=t["url"], licence=r.licence.replace("CC BY", "CC-BY"), n=int(r.records), use=use, why="" if r.shared else reason(r.licence.replace(" ", "-"))))
    return rows


def main(out):
    out = Path(out)
    s = pd.read_csv(ROOT / "share/sources.csv")
    c = credits(sorted(s.source_id.unique()))
    row = lambda i, licence, n, use, why="": dict(id=i, **c[i], licence=licence, n=int(n), use=use, why=why)
    pages = {}
    for k in ("infrared", "raman"):
        used = {x["id"] for x in json.loads((out / f"{k}.json").read_text())["sources"]}
        scored = set(pd.read_csv(ROOT / f"share/held_out_{k}_open.csv").source)
        rows = []
        for r in s[s.technique == k].itertuples():
            use = "Model" if r.source_id in used else "Example" if r.source_id in EXAMPLES else "Testing" if r.source_id in scored else "Not used"
            ok = CLEARED.get(r.source_id)
            rows.append(row(r.source_id, ok or r.licence, r.records, use, "" if use != "Not used" else "cleared for the next version" if ok else "no spectrum suited to the model" if r.shared else r.reason))
        pages[k] = rows
    x = json.loads((out / "xrd.json").read_text())
    first = pd.Series([v[:1] for v in x["ref"].split("|")]).value_counts()
    print(first.to_dict())
    lib = [dict(id=q["key"], authors=q["authors"], title=q["title"], url=q["url"], licence=q["licence"], n=int(first.get(q["key"], 0)), use="Model", why="") for q in LIBRARY]
    p = pd.read_csv(ROOT / "results/powder_crystals.csv").source_id.value_counts()
    L = s[s.technique == "xrd"].set_index("source_id").licence
    pages["xrd"] = lib + [row(i, L[i], n, "Testing and example" if i in EXAMPLES else "Testing") for i, n in p.items()]
    pages |= thermal(out) | dict(mass=mass(out), nmr=nmr.sources(), composition=alloys.sources(), form=chiral.sources())
    for k, v in pages.items():
        v.sort(key=lambda r: (["Model", "Example", "Testing and example", "Testing", "Not used"].index(r["use"]), (r["authors"] or r["title"]).lower()))
        print(k, pd.Series([r["use"] for r in v]).value_counts().to_dict(), "without authors:", [r["id"] for r in v if not r["authors"]], "without address:", [r["id"] for r in v if not r["url"]])
    (out / "sources.json").write_text(json.dumps(pages, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
