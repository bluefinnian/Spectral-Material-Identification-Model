"""Authors and titles of the deposits that our own records don't name, asked from DataCite: python -m tools.credits. Writes data/credits.json."""
import html
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agents import adapters, deposits, gaps6, handover, literature, papers, version4, version5, version6, version7, version8  # noqa: E402,F401
from agents.registry import SOURCES  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "data/credits.json"


def doi(url):
    m = re.search(r"10\.\d{4,9}/[^\s?#]+", url or "")
    if m:
        return m[0].rstrip("/.")
    m = re.search(r"zenodo\.org/(?:records?|api/records)/(\d+)", url or "")
    if m:
        return f"10.5281/zenodo.{m[1]}"
    m = re.search(r"data\.mendeley\.com/datasets/(\w+)(?:/(\d+))?", url or "")
    if m:
        return f"10.17632/{m[1]}" + (f".{m[2]}" if m[2] else "")
    m = re.search(r"figshare\.com/.*?/(\d{6,})", url or "")
    if m:
        return f"10.6084/m9.figshare.{m[1]}"
    m = re.search(r"/(PMC\d+)", url or "")
    return m[1] if m else None


def pmc(d):
    """Title and DOI are in the licence record we saved, the authors at the top of the article's XML."""
    try:
        m = json.loads((OUT.parent / f"licences/pmc_{d[3:]}.json").read_text())
        t = urllib.request.urlopen(urllib.request.Request("https://pmc-oa-opendata.s3.amazonaws.com/" + m["xml_url"].split("pmc-oa-opendata/")[1].split("?")[0], headers={"Range": "bytes=0-60000"}), timeout=20).read().decode("utf8", "ignore").split("</contrib-group>")[0]
        a = [f"{html.unescape(g)} {html.unescape(n)}" for n, g in re.findall(r"<name[^>]*><surname>([^<]+)</surname><given-names[^>]*>([^<]+)", t)]
        return dict(doi=m["doi"], title=re.sub(r"<[^>]+>", "", m["title"]), authors=a)
    except Exception as e:
        return dict(doi=d, error=str(e)[:60])


def ask(d):
    if d.startswith("PMC"):
        return pmc(d)
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request("https://api.datacite.org/dois/" + d, headers={"User-Agent": "mmi-harvester/0.1 (research; low-rate)"}), timeout=20))
        a = r["data"]["attributes"]
        return dict(doi=d, title=a["titles"][0]["title"], authors=[c["name"] for c in a["creators"]])
    except Exception as e:
        try:  # some records carry another archive's DOI, so ask the archive itself
            get = lambda u: json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "mmi-harvester/0.1 (research; low-rate)"}), timeout=20))  # noqa: E731
            if "zenodo" in d:
                r = get("https://zenodo.org/api/records/" + d.split(".")[-1])
                return dict(doi=r.get("doi", d), title=r["metadata"]["title"], authors=[c["name"] for c in r["metadata"]["creators"]])
            if "figshare" in d:
                r = get("https://api.figshare.com/v2/articles/" + d.split(".")[-1])
                return dict(doi=r["doi"], title=r["title"], authors=[c["full_name"] for c in r["authors"]])
        except Exception as e2:
            e = e2
        return dict(doi=d, error=str(e)[:60])


if __name__ == "__main__":
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    want = {k: doi(s["url"]) for k, s in SOURCES.items() if s["status"] == "cleared" and not (s.get("authors") and s.get("title")) and k not in old}
    todo = sorted({d for d in want.values() if d})
    got = dict(zip(todo, ThreadPoolExecutor(6).map(ask, todo)))
    old.update({k: {a: got[d][a] for a in ("doi", "title", "authors")} for k, d in want.items() if d and "title" in got[d]})
    OUT.write_text(json.dumps(old, indent=0, ensure_ascii=False, sort_keys=True))
    print(len(want), "sources asked,", len(old), "known; not found:", [k for k, d in want.items() if k not in old and not print(k, d, got.get(d, {}).get("error"))])
