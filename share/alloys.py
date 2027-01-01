"""The alloy grade table for the page: python -m share.alloys FOLDER

The page repeats ident/grade.py in the browser, so the table, the allowances and the measuring error all come from there. Every grade keeps the address its limits were read at.
"""
import json, sys
from pathlib import Path

import pandas as pd

from agents.harvest import ROOT
from ident.grade import IRON, MINOR, RESIDUAL, table

# Who published the limits, by address; the longest match counts
PUBLISHER = {
    "www.aluminum.org/sites/default/files/2021-11": ("The Aluminum Association", "International alloy designations and chemical composition limits for wrought aluminum"),
    "www.aluminum.org/sites/default/files/2025-10": ("The Aluminum Association", "Designations and chemical composition limits for aluminum castings and ingot"),
    "timkensteel.com": ("TimkenSteel", "Practical data for metallurgists"), "datasheets.copper.org": ("Copper Development Association", "Wrought brasses"),
    "uns.copper.org/wrought/bronzes": ("Copper Development Association", "Wrought bronzes"), "uns.copper.org/cast/bronzes": ("Copper Development Association", "Cast bronzes"), "uns.copper.org/wrought/high-copper": ("Copper Development Association", "Wrought high-copper alloys"),
    "archive.copper.org": ("Copper Development Association", "Alloy data sheets"), "www.ssina.com": ("Specialty Steel Industry of North America", "Stainless steel composition"),
    "www.specialmetals.com": ("Special Metals", "Nickel alloy handbook"), "www.dynacast.com": ("Dynacast", "Die cast metal properties"), "www.hoganas.com": ("Höganäs", "Portfolio for additive manufacturing"),
    "www.alro.com": ("Alro Steel", "Tool and die steel guidebook"), "titanium.com": ("Titanium Industries", "Alloy datasheet guidebook"), "www.haynesintl.com": ("Haynes International", "Alloy nominal compositions"),
    "archive.tms.org/Communities/FTAttachments/Diecasting": ("The Minerals, Metals & Materials Society", "Magnesium die casting compositions"), "archive.tms.org/Communities/FTAttachments/superalloys": ("The Minerals, Metals & Materials Society", "Wrought superalloy compositions"),
    "archive.tms.org/Communities/FTAttachments/Sheet": ("The Minerals, Metals & Materials Society", "Magnesium sheet and plate compositions"), "archive.tms.org/Communities/FTAttachments/Extrusion": ("The Minerals, Metals & Materials Society", "Magnesium extrusion compositions"),
    "www.azom.com": ("AZoM", "Alloy composition"), "d1io3yog0oux5.cloudfront.net": ("Cleveland-Cliffs", "Product data bulletin"), "www.clevelandcliffs.com": ("Cleveland-Cliffs", "Product data bulletin"),
    "en.wikipedia.org": ("Wikipedia contributors", "Duplex stainless steel"), "www.smithshp.com": ("Smiths High Performance", "Ti-6Al-4V grade 5"), "www.makeitfrom.com": ("MakeItFrom", "Material properties"), "www.myalro.com": ("Alro Steel", "Grade information"),
}
TESTED = dict(id="rodare_957", authors="Seidel, Peter", title="Data for: Comparison of Elemental Analysis Techniques for the Characterization of Commercial Alloys", url="https://doi.org/10.14278/rodare.957", licence="CC-BY-4.0", n=41, use="Testing and example", why="")


def publisher(url):
    return PUBLISHER[max((k for k in PUBLISHER if url.split("//")[1].startswith(k)), key=len)]


def cited():
    """grade -> its addresses, the one behind most limits first."""
    d = pd.read_csv(ROOT / "data/alloys.csv")
    return {g: q.citation.value_counts().index.tolist() for g, q in d[d.basis != "no published limits"].groupby("grade", sort=False)}


def sources():
    c, rows = cited(), {}
    for g, urls in c.items():
        for u in urls:
            rows.setdefault(u, []).append(g)
    out = []
    for u, g in rows.items():
        who, what = publisher(u)
        out.append(dict(id=u, authors=who, title=what + (f": {', '.join(g)}" if len(g) <= 2 else ""), url=u, licence="Published limits, cited", n=len(g), use="Model", why=""))
    return out + [TESTED]


def main(out):
    c = cited(); urls = sorted({u for v in c.values() for u in v})
    G = [dict(name=g, family=t["family"], balance=t["balance"], limits=t["limits"], cited=[urls.index(u) for u in c[g]]) for g, t in table().items()]
    assert all(len(v) == 2 and v[0] == v[0] and v[1] == v[1] for g in G for v in g["limits"].values())
    (Path(out) / "alloys.json").write_text(json.dumps(dict(grades=G, minor=sorted(MINOR), residual=RESIDUAL, iron=IRON, rel=.08, floor=.1, cited=[dict(url=u, by=publisher(u)[0]) for u in urls]), ensure_ascii=False))
    print(len(G), "grades,", len(urls), "addresses")


if __name__ == "__main__":
    main(sys.argv[1])
