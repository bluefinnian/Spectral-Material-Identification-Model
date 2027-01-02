"""Fetch raw files: licence record first, then data. Cached, rate-limited, checksummed, never overwrites.

usage: python -m agents.fetch [source_id ...]
"""
import concurrent.futures as cf, datetime as dt, hashlib, json, re, sys, threading, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from .registry import SOURCES

ROOT = Path(__file__).resolve().parents[1]
RAW, LIC = ROOT / "data/raw", ROOT / "data/licences"
MANIFEST = ROOT / "data/manifest.jsonl"
PMC = "https://pmc-oa-opendata.s3.amazonaws.com/"  # the public bucket of the PMC open-access subset
UA = {"User-Agent": "mmi-harvester/0.1 (research; low-rate)"}
MIN_GAP = {"zenodo.org": 1.0, "solsa.crystallography.net": 0.4, "www.crystallography.net": 1.5}
_last, _lock, _mlock = {}, threading.Lock(), threading.Lock()


def _throttle(url):
    host = urllib.parse.urlparse(url).netloc
    with _lock:
        t = max(time.monotonic(), _last.get(host, 0) + MIN_GAP.get(host, 0.3))
        _last[host] = t
    time.sleep(max(0, t - time.monotonic()))


def get(url, tries=6):
    for k in range(tries):
        _throttle(url)
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or k == tries - 1:
                raise
            time.sleep(int(e.headers.get("Retry-After") or 0) or 5 * (k + 1))
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            if k == tries - 1 or "403" in str(e):  # 403 here is the network policy refusing the host
                raise
            time.sleep(3 * (k + 1))


def licence_record(sid, s):
    """Save and return the source's own metadata, which carries its licence."""
    LIC.mkdir(parents=True, exist_ok=True)
    k = s["kind"]
    name, url = {
        "zenodo": lambda: (f"zenodo_{s['rec']}.json", f"https://zenodo.org/api/records/{s['rec']}"),
        "figshare": lambda: (f"figshare_{s['rec']}.json", f"https://api.figshare.com/v2/articles/{s['rec']}"),
        "dataverse": lambda: (f"{sid}.json", f"https://{s['host']}/api/datasets/:persistentId/?persistentId={s['doi']}"),
        "sciencebase": lambda: (f"{sid}.json", "https://api.datacite.org/dois/10.5066/F7RR1WDJ"),
        "hf": lambda: (f"{sid}_README.md", f"https://huggingface.co/datasets/{s['repo']}/raw/main/README.md"),
        "pmc": lambda: (f"{sid}.json", f"{PMC}{s['paper_id']}/{s['paper_id']}.json"),
        "web": lambda: (f"{sid}_licence{s.get('licence_ext', '.json')}", s["licence_url"]),
        "mendeley": lambda: (f"{sid}.json", f"https://data.mendeley.com/public-api/datasets/{s['rec']}"),
        "dspace": lambda: (f"{sid}.json", f"https://{s['host']}/server/api/pid/find?id={s['handle']}"),
        "cod": lambda: (f"{sid}.html", s["url"]), "rod": lambda: (f"{sid}.html", s["url"]),
    }[k]()
    p = LIC / name
    if not p.exists():
        b = get(url).read()
        if k == "dspace":  # without the depositors' contact details
            b = json.dumps({**(j := json.loads(b)), "metadata": {a: v for a, v in j["metadata"].items() if "contact" not in a}}, indent=1).encode()
        p.write_bytes(re.sub(rb"(?is)<script\b.*?</script>", b"", b) if name.endswith(".html") else b)  # page scripts carry the site's own access tokens
    return p


def plan(sid, s):
    p = licence_record(sid, s)
    keep = lambda n: not s.get("patterns") or any(re.search(x, n, re.I) for x in s["patterns"])
    if s["kind"] == "zenodo":
        d = json.loads(p.read_text())
        return [(f["key"], f"https://zenodo.org/api/records/{s['rec']}/files/{urllib.parse.quote(f['key'], safe='')}/content",
                 f["checksum"].removeprefix("md5:")) for f in d["files"] if keep(f["key"])]
    if s["kind"] == "figshare":
        d = json.loads(p.read_text())
        return [(f["name"], f["download_url"], f["computed_md5"] or None) for f in d["files"] if keep(f["name"])]
    if s["kind"] == "dataverse":
        fs = json.loads(p.read_text())["data"]["latestVersion"]["files"]
        out = []
        for f in fs:
            full = f"{f.get('directoryLabel') or ''}/{f['dataFile']['filename']}".lstrip("/")
            if keep(full):
                q = "?format=original" if full.endswith(".tab") else ""
                out.append((full, f"https://{s['host']}/api/access/datafile/{f['dataFile']['id']}{q}", None))
        return out
    if s["kind"] == "mendeley":  # every folder is listed on its own; files in folders are named folder/file
        base, v = f"https://data.mendeley.com/public-api/datasets/{s['rec']}", s["version"]
        folders = {f["id"]: f for f in json.load(get(f"{base}/folders/{v}"))}

        def path(i):
            return path(folders[i].get("parent_id")) + folders[i]["name"] + "/" if i in folders else ""
        return [(path(i) + f["filename"], f["content_details"]["download_url"], None) for i in ["root", *folders]
                for f in json.load(get(f"{base}/files?folder_id={i}&version={v}")) if keep(path(i) + f["filename"])]
    if s["kind"] == "dspace":
        api = f"https://{s['host']}/server/api/core"
        item = json.loads(p.read_text())["uuid"]
        return [(f["name"], f"{api}/bitstreams/{f['uuid']}/content", f["checkSum"]["value"] if f["checkSum"]["checkSumAlgorithm"] == "MD5" else None)
                for b in json.load(get(f"{api}/items/{item}/bundles"))["_embedded"]["bundles"] if b["name"] == "ORIGINAL"
                for f in json.load(get(f"{api}/bundles/{b['uuid']}/bitstreams?size=200"))["_embedded"]["bitstreams"] if keep(f["name"])]
    if s["kind"] == "sciencebase":
        d = json.load(get(f"https://www.sciencebase.gov/catalog/item/{s['item']}?format=json"))
        return [(f["name"], f["url"], None) for f in d["files"] if keep(f["name"])]
    if s["kind"] == "rod":
        ids = sorted(set(re.findall(r"\b(\d{7})\b", get(s["url"] + "result.php?format=lst&text=").read().decode("latin1"))))
        return [(f"{i}.rod", f"{s['url']}{i}.rod", None) for i in ids]
    if s["kind"] == "cod":
        return [(f"{i}.cif", f"{s['url']}{i}.cif", None) for i in s["ids"]]
    if s["kind"] == "pmc":
        return [(f, f"{PMC}{s['paper_id']}/{urllib.parse.quote(f)}", None) for f in s["files"]]
    if s["kind"] == "web":
        return [(n, u, None) for n, u in s["files"].items()]
    if s["kind"] == "hf" and "ids" in s:  # a selection of rows, taken by agents/cod_snapshot.py
        return []
    if s["kind"] == "hf":
        return [(f, f"https://huggingface.co/datasets/{s['repo']}/resolve/main/{f}", None) for f in s["files"]]
    return []


def fetch_file(sid, name, url, md5):
    p = RAW / sid / name.replace("/", "__")
    if p.exists():
        return "cached"
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".part")
    for k in range(4):
        h5, h256 = hashlib.md5(), hashlib.sha256()
        try:
            with get(url) as r, open(tmp, "wb") as o:
                while b := r.read(1 << 20):
                    h5.update(b); h256.update(b); o.write(b)
            if md5 and h5.hexdigest() != md5:
                raise OSError(f"checksum mismatch for {name}")
            break
        except (OSError, TimeoutError) as e:
            if k == 3 or "403" in str(e):
                raise
            time.sleep(5 * (k + 1))
    tmp.rename(p)
    rec = dict(source_id=sid, file=p.name, url=url, bytes=p.stat().st_size, sha256=h256.hexdigest(),
               publisher_md5_ok=True if md5 else None, retrieved_at=dt.datetime.now(dt.UTC).isoformat(timespec="seconds"))
    with _mlock, open(MANIFEST, "a") as m:
        m.write(json.dumps(rec) + "\n")
    return "new"


def main(ids):
    from . import gaps6, handover, version4, version5, version6, version7, version8  # noqa: F401  adds their sources
    jobs = []
    for sid in ids or SOURCES:
        s = SOURCES[sid]
        if s["status"] == "cleared" and s["kind"] not in ("part", "text", "table"):
            try:
                jobs += [(sid, *f) for f in plan(sid, s)]
            except Exception as e:
                print("PLAN FAIL", sid, repr(e)[:200], flush=True)
    big = lambda j: SOURCES[j[0]].get("last", False)
    jobs.sort(key=big)
    with cf.ThreadPoolExecutor(6) as ex:
        fut = {ex.submit(fetch_file, *j): j for j in jobs}
        n = {"cached": 0, "new": 0}
        for f in cf.as_completed(fut):
            try:
                n[f.result()] += 1
            except Exception as e:
                print("FAIL", fut[f][:2], repr(e)[:200], flush=True)
    print(n, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
