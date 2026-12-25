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


def _one(a):
    try:
        return process(*a)
    except ValueError as e:
        return str(e)


def load(channel, spec=None):
    """DataFrame (record_id, part, source, specimen, y, known) with arrays X, M. y uses the merged classes: PE grades are one class, nylons are one."""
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
    d["y"] = d.material_label.replace(MERGE)
    d["specimen"], d["source"] = d.sample_id, d.source_id
    d["dev"] = d.part != "test"
    return d, X, M


def seen(d, train):
    """Classes that training holds, without the grab-bags."""
    return sorted(set(d.y[train]) - UNSEEN)
