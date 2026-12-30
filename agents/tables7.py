"""Add the version 7 rows to the side tables, after agents.tables6. Running it twice changes nothing.

usage: python -m agents.tables7

techniques/  dma, waxs (wet hide), chns, nmr_plastics and inorganics grow; single_crystal_xrd.parquet, metals_xps.parquet and metals_xrf.parquet are tables of their own.
             Single-crystal scans are never put with powder patterns.
molecules/   ms and nmr grow; infrared.parquet and natural_products.parquet are new.
tables/      hide_curves.parquet, hide_values.csv: temperature at which wet hide denatures, by tanning agent.
"""
import json
import shutil

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from .harvest import OUT, RAW, ROOT
from . import tables6
from . import molecules
from .tables6 import add

NEW = RAW / "handover/tables7"
T, M = OUT / "techniques", OUT / "molecules"


def _src():
    """The new sources, in the form data/techniques/SOURCES.md lists them."""
    names = ("dma_soft", "dma_next", "hide_curves", "chns", "nmr_plastics", "inorganics_3", "inorganics_4", "inorganics_5", "single_crystal_xrd", "xps", "xrf")
    t = pd.concat([pd.read_parquet(NEW / f"{n}.parquet") for n in names])[["source_id", "url", "authors", "licence_id", "public_ok", "technique"]] if NEW.exists() else pd.DataFrame(columns=["source_id"])
    return {s: dict(url=g.url.iloc[0], title=" and ".join(sorted(g.technique.unique())) + " added in version 7", by=g.authors.iloc[0], licence_id=g.licence_id.iloc[0], public=str(g.public_ok.iloc[0]) != "False")
            for s, g in t.groupby("source_id") if s not in tables6.SOURCES}


SOURCES = _src()
molecules.SOURCES.update(json.loads((ROOT / "data/molecules/sources_7.json").read_text()))  # mass spectra, NMR and infrared of molecules, collected by agents/molecules7.py


def flags(d):
    for c in ("measured", "public_ok"):
        if c in d:
            d[c] = d[c].astype(str).eq("True")
    return d


def positive(t):
    """Six direct-probe spectra hold a point at m/z 0."""
    d = t.select(["mz", "intensity"]).to_pandas()
    bad = {i for i, x in enumerate(d.mz) if (x <= 0).any()}
    mz, y = ([v[x > 0] if i in bad else v for i, (v, x) in enumerate(zip(d[c], d.mz))] for c in ("mz", "intensity"))
    for c, v in (("mz", mz), ("intensity", y)):
        t = t.set_column(t.schema.get_field_index(c), c, pa.array(v, pa.list_(pa.float32())))
    return t


def append(path, new, fix=lambda t: t):
    """Add rows to a table too large for pandas; the older rows are untouched."""
    old, extra = pq.read_table(path), fix(pq.read_table(new))
    old = old.filter(pc.invert(pc.is_in(old["record_id"], extra["record_id"].combine_chunks())))
    schema = pa.schema([pa.field(f.name, pa.list_(pa.float32()) if pa.types.is_list(f.type) and pa.types.is_floating(f.type.value_type) and f.name in ("mz", "intensity") else f.type) for f in old.schema])
    out = pa.concat_tables([old.cast(schema), extra.select(schema.names).cast(schema)])
    assert pc.count_distinct(out["record_id"]).as_py() == out.num_rows
    pq.write_table(out, path, compression="zstd")
    print(f"{path.name}: {old.num_rows} rows before, {out.num_rows} now")


def main():
    def read(n):
        d = flags(pd.read_parquet(NEW / f"{n}.parquet"))
        if "x" in d:  # some tables run from high to low
            o = [np.argsort(x, kind="stable") for x in d.x]
            for c in ("y", "y2", "x"):
                if c in d:
                    d[c] = [np.asarray(v)[i] if v is not None and not isinstance(v, float) else None for v, i in zip(d[c], o)]
        return d

    hide = read("hide_curves")  # its two damping curves of collagen in a solvent have no stiffness, so they stay in tables/hide_curves.parquet
    held = set(pd.read_parquet(T / "dma.parquet", columns=["record_id"]).record_id)
    soft = read("dma_soft")
    add(T / "dma.parquet", pd.concat([soft[~soft.record_id.isin(held)], read("dma_next")]))
    add(T / "waxs.parquet", hide[hide.technique.eq("SAXS")])
    add(T / "chns.parquet", read("chns"))
    add(T / "nmr_plastics.parquet", read("nmr_plastics"))
    add(T / "inorganics.parquet", pd.concat([read("inorganics_3"), read("inorganics_4"), read("inorganics_5"), hide[hide.technique.str.contains("NMR")].replace({"technique": {"27Al solid-state NMR": "NMR of a solid, 27Al"}})]))
    for n, to in (("single_crystal_xrd", "single_crystal_xrd"), ("xps", "metals_xps"), ("xrf", "metals_xrf")):
        shutil.copy(NEW / f"{n}.parquet", T / f"{to}.parquet")
    append(M / "ms.parquet", NEW / "ms7.parquet", positive)
    append(M / "nmr.parquet", NEW / "nmr7.parquet")
    shutil.copy(NEW / "infrared7.parquet", M / "infrared.parquet")
    shutil.copy(NEW / "natural_products.parquet", M / "natural_products.parquet")
    shutil.copy(NEW / "hide_curves.parquet", OUT / "tables/hide_curves.parquet")
    shutil.copy(NEW / "hide_values.csv", OUT / "tables/hide_values.csv")


if __name__ == "__main__":
    main()
