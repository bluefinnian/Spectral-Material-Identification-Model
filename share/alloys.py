"""The alloy grade table for the page: python -m share.alloys FOLDER

The page repeats ident/grade.py and ident/assay.py in the browser, so the table, the allowances and the errors all come from there. Every grade keeps the address its limits were read at.
Only table("public") may be used here: table(True) also reads copyrighted lists where somebody has made them.
python -m share.alloys score FOLDER PAPERS      scores that table on measured and simulated compositions: share/alloy_scores.json. FOLDER: Rodare record 957, PAPERS: Zenodo 24231683
"""
import json, re, sys
from pathlib import Path

import numpy as np, pandas as pd

from agents.harvest import ROOT
from ident import assay
from ident.grade import IRON, MINOR, RESIDUAL, plain, table

OPEN = ("data/alloys.csv", "data/alloys_steel.csv")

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
    "www.laxconsteels.com": ("Laxcon Steels Limited", "Steel grade reference, reshaped"), "en.wikipedia.org": ("Wikipedia contributors", "Duplex stainless steel"), "www.smithshp.com": ("Smiths High Performance", "Ti-6Al-4V grade 5"), "www.makeitfrom.com": ("MakeItFrom", "Material properties"), "www.myalro.com": ("Alro Steel", "Grade information"),
}
TESTED = dict(id="rodare_957", authors="Seidel, Peter", title="Data for: Comparison of Elemental Analysis Techniques for the Characterization of Commercial Alloys", url="https://doi.org/10.14278/rodare.957", licence="CC-BY-4.0", n=41, use="Testing and example", why="")
PAPERS = dict(id="zenodo_24231683", authors="Taniushkina, Daria; Kozhukhov, Alexander; Savelyeva, Sofya; Kovalchuk, Maria; Veretennikov, Dmitrii; Zazulin, Konstantin; Kuzin, Mikhail; Sultimov, Roman; Volkov, Aleksandr; Maximov, Yury", title="Steel process–property dataset: composition, heat treatment and mechanical properties of steel material states", url="https://doi.org/10.5281/zenodo.24231683", licence="CC-BY-4.0", n=35, use="Testing", why="")

EDS = [dict(id="xraylib", authors="Golosio, Bruno; Brunetti, Antonio; Sanchez del Rio, Manuel; Schoonjans, Tom; Ikonen, Teemu", title="xraylib: X-ray line energies, yields and absorption, for raw EDS spectra", url="https://github.com/tschoonj/xraylib", licence="BSD-3-Clause", n=44, use="Model", why=""),
       dict(id="eds_nist", authors="National Institute of Standards and Technology", title="Measured EDS spectra of reference materials", url="https://data.nist.gov/od/id/mds2-3244", licence="US public domain", n=224, use="Testing", why="")]


def publisher(url):
    return PUBLISHER[max((k for k in PUBLISHER if url.split("//")[1].startswith(k)), key=len)]


def cited():
    """grade of the public table -> its addresses, the one behind most limits first."""
    d = pd.concat(pd.read_csv(ROOT / p, dtype={"grade": str}).assign(path=p) for p in OPEN); by = {k: q.citation.value_counts().index.tolist() for k, q in d[d.basis != "no published limits"].groupby(["path", "grade"], sort=False)}
    return {g: by.get((OPEN[0] if t["common"] else OPEN[1], g)) or by[OPEN[1], g.split(" ", 1)[1]] for g, t in table("public").items()}


def names(g, t):
    """ident.grade.aliases, from the public table alone."""
    return sorted({plain(n) for n in g.split(" / ")} | {plain(n.strip()) for n in t["same"].split("·") if n.strip() and n != "inactive"})


def sources():
    c, rows = cited(), {}
    for g, urls in c.items():
        for u in urls:
            rows.setdefault(u, []).append(g)
    out = []
    for u, g in rows.items():
        who, what = publisher(u)
        out.append(dict(id=u, authors=who, title=what + (f": {', '.join(g)}" if len(g) <= 2 else ""), url=u, licence="CC-BY-4.0" if "laxcon" in u else "Published limits, cited", n=len(g), use="Model", why=""))
    return out + [TESTED, PAPERS, *EDS]


def main(out):
    c = cited(); urls = sorted({u for v in c.values() for u in v}); T = table("public")
    G = [dict(name=g, family=t["family"], balance=t["balance"], limits=t["limits"], ids=names(g, t), cited=[urls.index(u) for u in c[g]], **{k: 1 for k in ("common", "inactive") if t.get(k)}) for g, t in T.items()]
    assert all(len(v) == 2 and v[0] == v[0] and v[1] == v[1] for g in G for v in g["limits"].values())
    (Path(out) / "alloys.json").write_text(json.dumps(dict(grades=G, minor=sorted(MINOR), residual=RESIDUAL, light=sorted(assay.LIGHT), names=assay.NAMES, errors=assay.ERRORS, blind={k: sorted(v) for k, v in assay.BLIND.items()}, cited=[dict(url=u, by=publisher(u)[0]) for u in urls]), ensure_ascii=False, separators=(",", ":")))
    print(len(G), "grades,", len(urls), "addresses")


def place(comp, want, instrument, measured):
    """(place of the right grade, grades that fit, name of the first). want: names, any of which is right."""
    from ident.grade import rank
    r = rank(comp, instrument, measured, top=10 ** 6, more="public")
    if r["answer"] != "fits":
        return 0, 0, ""
    hit = lambda g: bool({plain(n) for x in (g["name"], *g["also"]) for n in names(x, T[x])} & want)
    return next((i + 1 for i, g in enumerate(r["grades"]) if hit(g)), 0), r["total"], r["grades"][0]["name"]


T = table("public")


def simulated(n=2, seed=0):
    """SIMULATED: drawn inside each grade's limits, read by a laboratory XRF (no carbon) or by spark emission, with errors half as large as the allowance. Then again with the grade, and its other names, out of the table."""
    import ident.grade as G
    rng = np.random.default_rng(seed); out = {}; full = table("public"); real = G.table
    for kind in ("laboratory XRF", "spark emission"):
        tol = assay.tolerance(kind); rows = []
        for g, t in full.items():
            want = set(names(g, t)); rest = {k: v for k, v in full.items() if not set(names(k, v)) & want}
            for _ in range(n):
                c = {e: rng.uniform(lo, hi) for e, (lo, hi) in t["limits"].items()}
                if t["balance"]:
                    c[t["balance"]] = max(100 - sum(c.values()), 0)
                c = {e: max(v + tol(e, v) / 2 * rng.normal(), 0) for e, v in c.items() if e not in assay.BLIND[kind]}
                where, total, _ = place(c, want, kind, None)
                tols = tol; hidden = {e for q in rest.values() for e in q["limits"]} & assay.BLIND[kind] - set(c)
                rows.append((where, total, any(G.misfit(c, q, tols, hidden) <= 1 for q in rest.values())))
        a = np.array(rows, float); k = a[:, 1] == 1
        out[kind] = dict(compositions=len(a), first=(a[:, 0] == 1).mean(), three=((a[:, 0] >= 1) & (a[:, 0] <= 3)).mean(), listed=(a[:, 0] > 0).mean(), alone=k.mean(), alone_right=(a[k, 0] == 1).mean(), missing_fits=a[:, 2].mean())
    return out


def score(folder, papers=None):
    """Commercial alloys on four kinds of instrument; they set the error ranges, so they are not an unseen test. Steels from open papers: the first look at them changed the allowance for residuals."""
    from ident.grade_test import SOLD, rows
    of = {"pXRF": "handheld XRF", "WDXRF": "laboratory XRF", "LIBS": "LIBS", "spark-OES": "spark emission"}; L = []
    for alloy, m, lab, c in rows(folder):
        want = {plain(SOLD[alloy])} if SOLD[alloy] else set(); w, n, first = place(c, want, of[m], set(c)); L.append(dict(set="instruments", sample=alloy, grade=SOLD[alloy] or "", method=of[m], laboratory=lab, place=w, fit=n, first=first))
    if papers:
        from ident.grade_papers import samples
        seen = set()
        for q in samples(papers):
            k = (q["source"], tuple(sorted(q["label"])))
            if k not in seen:
                seen.add(k); w, n, first = place(q["comp"], {plain(x) for g in q["label"] for x in g.split(" / ")}, "spark emission", set(q["comp"])); L.append(dict(set="papers", sample=q["designation"], grade="; ".join(sorted(q["label"])), method=q["method"], laboratory=q["source"], place=w, fit=n, first=first))
    d = pd.DataFrame(L); d.to_csv(ROOT / "share/alloy_scores.csv", index=False); s = simulated(); (ROOT / "share/alloy_simulated.json").write_text(json.dumps(s, indent=1))
    for k, q in d[d.grade != ""].groupby("set"):
        print(k, len(q), "first", (q.place == 1).sum(), "three", q.place.between(1, 3).sum(), "listed", (q.place > 0).sum(), "fits nothing", (q.fit == 0).sum(), "one alone", (q.fit == 1).sum(), "of them right", ((q.fit == 1) & (q.place == 1)).sum())
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    score(*sys.argv[2:]) if sys.argv[1] == "score" else main(sys.argv[1])
