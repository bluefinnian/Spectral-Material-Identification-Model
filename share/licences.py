"""Which spectra may go into the model that is given away: python -m share.licences

A record is in only when its own licence lets anyone share it and what is made from it, with credit as the only duty: CC0, public domain, CC BY, ODC-By, Apache.
Left out: non-commercial, no-derivatives, share-alike (ODbL too), and every source without a clear licence.
Writes share/sources.csv, one row per source and technique with the reason.
"""
import re

import pandas as pd, pyarrow.parquet as pq

from agents.harvest import OUT, ROOT

OPEN = re.compile(r"^(CC0(-1\.0)?|CC-ZERO|CC-BY-\d\.\d(-[A-Z]{2})?|ODC-BY-1\.0|APACHE-2\.0|US-PUBLIC-DOMAIN)$")
WHY = [("-NC", "non-commercial"), ("-ND", "no derivatives"), ("-SA", "share-alike"), ("ODBL", "share-alike"), ("NC-AUTHORS", "non-commercial, authors' own terms"), ("NO LICENCE", "no licence stated"), ("OTHER", "licence not clear enough")]
# The page's worked examples. Their laboratories are left out of the shipped model, so that an example shows what a stranger's file would give.
EXAMPLES = ("fdm_aged", "seidb", "mars_salts")
CHANNELS = ("infrared", "raman", "xrd")


def is_open(licence):
    return bool(OPEN.match(str(licence).strip().upper()))


def reason(licence):
    s = str(licence).upper()
    return "open" if is_open(licence) else ", ".join(dict.fromkeys(w for k, w in WHY if k in s)) or "licence not clear enough"


def licences(channel):
    """{record_id: licence} for the records of one channel."""
    g = pd.read_csv(ROOT / f"splits/grouped_{channel}.csv", usecols=["record_id", "source_id"], low_memory=False)
    out = {}
    for s in g.source_id.unique():
        t = pq.read_table(OUT / f"{s}.parquet", columns=["record_id", "licence_id"])
        out |= dict(zip(t["record_id"].to_pylist(), t["licence_id"].to_pylist()))
    return g.record_id.map(out).set_axis(g.record_id)


def restrict(ch):
    """The same channel with an open development part. The held-out part stays whole: scoring a model on a record doesn't put the record in it."""
    ok = ch.d.record_id.map(licences(ch.name)).map(is_open).to_numpy(bool)
    ch.open = ok
    ch.dev = ch.dev[ok[ch.dev]]
    return ch


def table():
    rows = []
    for c in CHANNELS:
        g = pd.read_csv(ROOT / f"splits/grouped_{c}.csv", low_memory=False)
        g["licence"] = g.record_id.map(licences(c))
        for (s, l), q in g.groupby(["source_id", "licence"]):
            rows.append(dict(technique=c, source_id=s, licence=l, shared=is_open(l), reason=reason(l), records=len(q), part="/".join(sorted(q.part.unique()))))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    t = table()
    t.to_csv(ROOT / "share/sources.csv", index=False)
    print(t.groupby(["technique", "reason"]).agg(sources=("source_id", "nunique"), records=("records", "sum")).to_string())
