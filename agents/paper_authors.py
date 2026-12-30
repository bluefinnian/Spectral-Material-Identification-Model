"""Look up the authors and title of the papers behind the NMRexp spectra by DOI: PubMed first, Crossref for the rest. Writes data/molecules/paper_authors.csv.

usage: python -m agents.paper_authors [nmr table]      (skips DOIs already in the file; PubMed allows 3 requests a second)
"""
import json, sys, time, urllib.error, urllib.parse, urllib.request
import pandas as pd

from .fetch import UA
from .molecules import DATA, DEST

BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"


def ask(tool, **q):
    for k in range(5):
        time.sleep(0.4)
        try:
            r = urllib.request.Request(BASE + tool + ".fcgi", urllib.parse.urlencode(dict(q, db="pubmed", retmode="json")).encode(), UA)
            return json.load(urllib.request.urlopen(r, timeout=60))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            time.sleep(3 * (k + 1))
    raise OSError(f"PubMed did not answer {tool}")


def crossref(dois):
    q = urllib.parse.urlencode({"filter": ",".join("doi:" + d for d in dois), "rows": len(dois), "select": "DOI,author,title,container-title,issued"})
    for k in range(5):
        time.sleep(1)
        try:
            items = json.load(urllib.request.urlopen(urllib.request.Request("https://api.crossref.org/works?" + q, headers=UA), timeout=90))["message"]["items"]
            break
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            time.sleep(4 * (k + 1))
    else:
        return []
    first = lambda v: (v or [""])[0]
    return [(i["DOI"].lower(), "; ".join(f"{a.get('family') or a.get('name', '')} {a.get('given', '')}".strip() for a in i["author"]), first(i.get("container-title")),
             str(i["issued"]["date-parts"][0][0]), first(i.get("title"))) for i in items if i.get("author")]


def main(table=DEST / "nmr.parquet", batch=100):
    p = DATA / "paper_authors.csv"
    n = pd.read_parquet(table, columns=["source_id", "publication"])
    want = {d.lower() for d in n[n.source_id == "nmrexp"].publication.unique() if d.startswith("10.")}
    have = pd.read_csv(p) if p.exists() else pd.DataFrame(columns=["doi", "authors", "journal", "year", "title"])
    todo, rows = sorted(want - set(have.doi)), []
    for i in range(0, len(todo), batch):
        part = todo[i:i + batch]
        ids = ask("esearch", term=" OR ".join(f'"{d}"[AID]' for d in part), retmax=batch * 2)["esearchresult"]["idlist"]
        if not ids:
            continue
        for r in ask("esummary", id=",".join(ids))["result"].values():
            if not isinstance(r, dict):
                continue
            d = next((a["value"].lower() for a in r.get("articleids", []) if a["idtype"] == "doi"), "")
            if d in part:
                rows.append((d, "; ".join(a["name"] for a in r["authors"]), r["source"], r["pubdate"][:4], r["title"]))
    left = sorted(set(todo) - {r[0] for r in rows})
    for i in range(0, len(left), 40):
        rows += crossref(left[i:i + 40])
    out = pd.concat([have, pd.DataFrame(rows, columns=have.columns)]).drop_duplicates("doi").sort_values("doi")
    out.to_csv(p, index=False)
    print(f"{len(want & set(out.doi))} of {len(want)} papers found")


if __name__ == "__main__":
    main(*sys.argv[1:2])
