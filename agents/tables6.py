"""Add the version 6 rows to the side tables: DMA, X-ray scattering, density, mass spectra, and a table for the inorganics' UV-Vis, XPS and solid-state NMR.

usage: python -m agents.tables6      (after agents.techniques, agents.six_techniques and agents.molecules; running it twice changes nothing)
"""
import pandas as pd

from .harvest import OUT, RAW
from .handover import PEO

NEW = RAW / "handover/tables"


def _src():
    """{source: how data/techniques/SOURCES.md lists it}, read from the rows themselves."""
    t = pd.concat([pd.read_parquet(NEW / f"{n}.parquet", columns=["source_id", "url", "authors", "licence_id", "public_ok", "technique"]) for n in ("inorganics", "inorganics_2", "dma_soft", "dma_saxs", "libs")]) if NEW.exists() else None
    out = {}
    for sid, g in t.groupby("source_id") if t is not None else []:
        r = g.iloc[0]
        out[sid] = dict(url=r.url, title=" and ".join(sorted(g.technique.unique())) + " added in version 6", by=r.authors, licence_id=r.licence_id, public=bool(r.public_ok))
    return out


SOURCES = _src()
FILES = {"inorganics": "UV-Vis|XPS|NMR"}


def add(path, new):
    old = pd.read_parquet(path)
    new = new.reindex(columns=old.columns)
    for c in ("x", "y", "y2", "mz", "intensity"):
        if c in new:
            new[c] = [None if v is None or isinstance(v, float) else v for v in new[c]]
    text = [c for c in new if c not in ("x", "y", "y2", "mz", "intensity", "density", "low", "high", "sd", "pubchem_cid", "precursor_mz", "retention_index", "measured", "public_ok", "derivative") and not pd.api.types.is_float_dtype(old[c])]
    new[text] = new[text].astype(object).where(new[text].notna(), "")
    assert new.record_id.is_unique
    out = pd.concat([old[~old.record_id.isin(new.record_id)], new], ignore_index=True)
    out.to_parquet(path, compression="zstd", index=False)
    print(f"{path.name}: {len(old)} rows before, {len(out)} now")


def main():
    T, M = OUT / "techniques", OUT / "molecules"
    r = pd.read_parquet(NEW / "dma_saxs.parquet").assign(material_family="polymer")
    dma = r.technique.eq("DMA")
    add(T / "dma.parquet", pd.concat([pd.read_parquet(NEW / "dma_soft.parquet"), r[dma]]))
    add(T / "waxs.parquet", r[~dma])
    add(T / "density.parquet", pd.read_parquet(NEW / "density.parquet"))
    add(M / "ms.parquet", pd.read_parquet(NEW / "ms_eliquid.parquet"))
    libs = pd.read_parquet(NEW / "libs.parquet")
    add(T / "atomic_emission.parquet", libs.assign(material_family="crystalline"))  # the corpus files metals and minerals under crystalline
    i = pd.concat([pd.read_parquet(NEW / f"{n}.parquet") for n in ("inorganics", "inorganics_2")], ignore_index=True)
    assert i.record_id.is_unique
    i["material_label"] = i.material_label.replace({PEO: "other polymer"})
    for c in ("measured", "public_ok"):
        i[c] = i[c].astype(str).eq("True")
    i.to_parquet(T / "inorganics.parquet", compression="zstd", index=False)
    print(f"inorganics.parquet: {len(i)} rows, {i.technique.value_counts().to_dict()}")


if __name__ == "__main__":
    main()
