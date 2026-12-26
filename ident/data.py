"""Load one spectral channel with its census split. Every record is preprocessed by preprocess.process and by nothing else."""
import dataclasses, hashlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np, pandas as pd, pyarrow.parquet as pq

from agents.harvest import OUT, ROOT
from agents.splits import MERGE

from .preprocess import SPECS, process

CACHE = ROOT / "cache"
# Grab-bags of many substances. They are never trained as a class: they serve as materials the identifier has not seen.
UNSEEN = {"other polymer", "other crystalline", "pigment or paint"}

# Plastics the corpus files under "other polymer" with their own name in the `grade` column. A channel teaches one as a class when its development part has at least 5 records of
# it from at least 2 laboratories; the held-out part was not looked at for this. `python -m ident.data` lists the counts.
# EVA is not taught in Raman: on the development sources the trained model knew 6 of 15 EVA spectra and called 8 of polyethylene EVA. ident/names.py keeps its spectra for the search.
NAMED = {"infrared": ("EVA", "EVOH", "PAN", "PBAT", "PBT", "PEI", "PHB", "PVA", "PVDF", "SAN", "wool"), "raman": ("PBT", "PEG"), "dsc": ("PCL",)}
# Of these, only EVA was recognised in laboratories the training had not seen (development sources, each left out in turn; the others 0 to 10 % of the time or one spectrum).
# The rest are taught so that they show up in a shortlist and are not mistaken for a relative (PBAT was named PET before). They are never named, and set no limit.
THIN = {c for v in NAMED.values() for c in v} - {"EVA"} | {"silk"}
# Aliphatic nylons the corpus files under "other polymer" since only PA6 and PA66 have a class there. The identifier has one class for all nylons, so they belong to it.
NYLONS = {"PA11", "PA12", "PA69", "PA612"}
SHORT = {"PVA (polyvinyl alcohol)": "PVA"}


def label(channel, material, grade):
    """Class names for one channel: PE grades are one class, nylons are one, and the plastics in NAMED go by their own name."""
    g = pd.Series(grade).replace(SHORT).to_numpy()
    m = pd.Series(material).replace(MERGE).to_numpy()
    m = np.where((m == "other polymer") & np.isin(g.astype(str), list(NYLONS)), "PA", m)
    return np.where((m == "other polymer") & np.isin(g.astype(str), NAMED.get(channel, ())), g, m)


def grades():
    """{record_id: grade} over the whole corpus."""
    out = []
    for f in sorted(OUT.glob("*.parquet")):
        if "grade" in pq.read_schema(f).names:
            out.append(pq.read_table(f, columns=["record_id", "grade"]).to_pandas().dropna())
    return pd.concat(out).set_index("record_id").grade


def _one(a):
    try:
        return process(*a)
    except ValueError as e:
        return str(e)


def load(channel, spec=None, doubts=True):
    """DataFrame (record_id, part, source, specimen, y, known) with arrays X, M. y uses the merged classes: PE grades are one class, nylons are one.
    doubts: leave out the training labels that the spectrum itself contradicts."""
    spec = spec or SPECS[channel]
    g = pd.read_csv(ROOT / "splits" / f"grouped_{channel}.csv")
    ids = hashlib.md5("".join(g.record_id).encode()).hexdigest()  # record ids are digests of the curves, so a new corpus version gets a new cache file
    key = hashlib.md5(repr((channel, dataclasses.astuple(spec), 3, ids)).encode()).hexdigest()[:10]
    f = CACHE / f"{channel}_{key}.npz"
    r = pd.read_csv(ROOT / "splits" / f"random_{channel}.csv").set_index("record_id").part
    g["random_part"] = g.record_id.map(r)
    if f.exists():
        z = np.load(f)
        X, M, ok = z["X"], z["M"], z["ok"]
    else:
        raw = {}
        for sid in g.source_id.unique():
            t = pq.read_table(OUT / f"{sid}.parquet", columns=["record_id", "axis", "values", "value_kind"]).to_pandas()
            raw |= {a.record_id: (np.asarray(a.axis), np.asarray(a.values), channel, a.value_kind, spec)
                    for a in t[t.record_id.isin(set(g.record_id))].itertuples()}
        with ProcessPoolExecutor() as ex:
            res = list(ex.map(_one, [raw[i] for i in g.record_id], chunksize=64))
        ok = np.array([not isinstance(v, str) for v in res])
        X, M = (np.stack([v[k] for v in res if not isinstance(v, str)]) for k in (0, 1))
        CACHE.mkdir(exist_ok=True)
        np.savez(f, X=X, M=M, ok=ok)
    d = g[ok].reset_index(drop=True)
    d["grade"] = d.record_id.map(grades())
    d["y"] = label(channel, d.material_label, d.grade)
    d["specimen"], d["source"] = d.sample_id, d.source_id
    d["dev"] = d.part != "test"
    f = ROOT / "data/label_doubts.csv"
    if doubts and f.exists():       # see ident/label_check.py
        k = ~d.record_id.isin(pd.read_csv(f).record_id).to_numpy()
        d, X, M = d[k].reset_index(drop=True), X[k], M[k]
    return d, X, M


def seen(d, train):
    """Classes that training holds, without the grab-bags."""
    return sorted(set(d.y[train]) - UNSEEN)


if __name__ == "__main__":
    G = grades().replace(SHORT)
    for c in ("infrared", "raman", "reflectance", "dsc_tga_polymer"):
        t = pd.read_csv(ROOT / f"splits/grouped_{c}.csv")
        t["grade"] = t.record_id.map(G)
        t = t[(t.material_label == "other polymer") & (t.part != "test")].groupby("grade").agg(records=("record_id", "size"), laboratories=("group", "nunique"))
        print(c, t[(t.records >= 5) & (t.laboratories >= 2)].to_string(), sep="\n")
