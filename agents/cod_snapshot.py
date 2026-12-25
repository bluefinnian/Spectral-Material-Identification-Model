"""Take the inorganic entries of the Crystallography Open Database out of a public full snapshot.

usage: python -m agents.cod_snapshot

www.crystallography.net drops connections from this machine, so the CIF files come from a CC0 copy of the whole database on
Hugging Face (one 30 GB parquet file). Only the row groups that hold most inorganic entries are read, about 2.5 GB over the network,
and only the selected entries are kept: data/raw/cod_snapshot/cod_selected.parquet with the CIF text unchanged.
"""
import datetime as dt, hashlib, io, json, re, time, urllib.request
import pyarrow as pa, pyarrow.parquet as pq

from .fetch import MANIFEST, RAW, UA, licence_record
from .registry import SOURCES

SID = "cod_snapshot"
URL = f"https://huggingface.co/datasets/{SOURCES[SID]['repo']}/resolve/main/cod_full.parquet"
MAX_GROUP_MB = 290  # row groups above this are nearly all organic crystals with their reflection lists
META = ["file", "vol", "celltemp", "diffrtemp", "cellpressure", "diffrpressure", "formula", "mineral", "commonname", "chemname", "status", "flags",
        "duplicateof", "doi", "year"]


class Remote(io.RawIOBase):
    """A seekable view of a file on the web, read by byte ranges."""
    def __init__(self, url):
        self.url, self.pos = url, 0
        self.n = int(urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers=UA), timeout=60).headers["Content-Length"])

    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos

    def seek(self, o, w=0):
        self.pos = o if w == 0 else self.pos + o if w == 1 else self.n + o
        return self.pos

    def read(self, k=-1):
        k = self.n - self.pos if k < 0 else k
        for a in range(6):
            try:
                rq = urllib.request.Request(self.url, headers={**UA, "Range": f"bytes={self.pos}-{self.pos + k - 1}"})
                b = urllib.request.urlopen(rq, timeout=300).read() if k else b""
                break
            except OSError:
                if a == 5:
                    raise
                time.sleep(3 * (a + 1))
        self.pos += len(b)
        return b


def wanted(r):
    """A sound inorganic structure near room temperature and pressure, or one of the named phases."""
    if r["file"] in KEEP:
        return True
    el = set(re.findall(r"[A-Z][a-z]?", r["formula"] or ""))
    T = [t for t in (r["celltemp"], r["diffrtemp"]) if t]
    P = [p for p in (r["cellpressure"], r["diffrpressure"]) if p]
    return (bool(el) and not {"C", "H"} <= el and not r["status"] and "has coordinates" in (r["flags"] or "") and not r["duplicateof"]
            and all(250 <= t <= 330 for t in T) and all(p < 1000 for p in P) and 0 < (r["vol"] or 0) <= 2500)


KEEP = {int(i) for i in SOURCES[SID]["ids"]}


def main():
    out = RAW / SID / "cod_selected.parquet"
    if out.exists():
        return print("cached")
    licence_record(SID, SOURCES[SID])
    out.parent.mkdir(parents=True, exist_ok=True)
    f = pq.ParquetFile(Remote(URL), pre_buffer=True)
    j = f.schema_arrow.names.index("cif_text")
    parts = []
    for g in range(f.metadata.num_row_groups):
        if f.metadata.row_group(g).column(j).total_compressed_size > MAX_GROUP_MB * 1e6:
            continue
        m = f.read_row_group(g, columns=META)
        keep = [i for i, r in enumerate(m.to_pylist()) if wanted(r)]
        if keep:
            t = f.read_row_group(g, columns=["cif_text"])
            parts.append(m.append_column("cif_text", t["cif_text"].cast(pa.large_string())).take(pa.array(keep)))
        print(g, len(keep), flush=True)
    t = pa.concat_tables(parts)
    pq.write_table(t, out, compression="zstd")
    rec = dict(source_id=SID, file=out.name, url=URL + " (selected rows, see agents/cod_snapshot.py)", bytes=out.stat().st_size, sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
               publisher_md5_ok=None, retrieved_at=dt.datetime.now(dt.UTC).isoformat(timespec="seconds"))
    with open(MANIFEST, "a") as m:
        m.write(json.dumps(rec) + "\n")
    print(len(t), "structures")


if __name__ == "__main__":
    main()
