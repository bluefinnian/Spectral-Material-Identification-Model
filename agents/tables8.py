"""Add the version 8 rows to the side tables, after agents.tables7. Running it twice changes nothing.

usage: python -m agents.tables8

techniques/  inorganics (X-ray photoelectron, UV-Vis and EDS curves of oxides, metalloids and silicon carbide), optical (paint reflectance) and metals_xps grow.
molecules/   ms, nmr and infrared grow. drug_curves.parquet is new: measured curves of medicines, excipients, solvents and seized samples, whatever the technique; column `role` says which ones are a pure compound.
             drug_xrd_SIMULATED.parquet is new: powder lines CALCULATED from measured crystal structures, never put with measured patterns.
tables/      pyrolysis_markers_fhnw.csv (products by which plastics are told apart), sterilised_values.csv (values read from a paper's tables).
SWGDRUG's tables state no licence: they train the private tool only and never go into the repository or a shared model.
"""
import json
import shutil

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from scipy.signal import find_peaks

from . import molecules
from .harvest import OUT, RAW, ROOT
from .tables6 import add
from .tables7 import append, flags, positive

NEW = RAW / "handover/tables8"
T, M = OUT / "techniques", OUT / "molecules"
TECH = ("inorganics_5", "inorganics_6", "inorganics_7", "paint_reflectance")


def _src():
    """The new sources, in the form data/techniques/SOURCES.md lists them."""
    t = pd.concat([flags(pd.read_parquet(NEW / f"{n}.parquet")) for n in TECH])[["source_id", "url", "authors", "licence_id", "public_ok", "technique"]] if NEW.exists() else pd.DataFrame(columns=["source_id"])
    return {s: dict(url=g.url.iloc[0], title=" and ".join(sorted(g.technique.unique())) + (" added in version 7" if s == "cer_sic_neutron" else " added in version 8"), by=g.authors.iloc[0], licence_id=g.licence_id.iloc[0], public=bool(g.public_ok.iloc[0])) for s, g in t.groupby("source_id")}


SOURCES = _src()
molecules.SOURCES.update(json.loads((ROOT / "data/molecules/sources_8.json").read_text()))


def like(path, d):
    """Curves as the older table stores them, in 32 or 64 bits."""
    for f in pq.read_schema(path):
        if f.name in ("x", "y", "y2") and f.name in d and pa.types.is_list(f.type):
            kind = "f4" if f.type.value_type == pa.float32() else "f8"
            d[f.name] = [None if v is None or isinstance(v, float) else np.asarray(v, kind) for v in d[f.name]]
    return d


def infrared(d):
    """Measured curves in the columns of molecules/infrared.parquet."""
    rows = []
    for r in d.itertuples():
        x, y = np.asarray(r.x, "f4"), np.asarray(r.y, "f4")
        g = np.arange(np.ceil(x.min() / 4) * 4, x.max(), 4, dtype="f4")
        v = np.interp(g, x, y)
        top, _ = find_peaks(v, prominence=.05 * np.ptp(v))
        rows.append(dict(authors=r.authors, instrument=r.instrument or "not stated", sampling="not stated", sample=r.sample, source_id=r.source_id, accession=r.record_id, name=r.compound, smiles=r.smiles, inchikey=r.inchikey14, formula="", wavenumber=g, absorbance=v.astype("f4"),
                         bands_cm1=g[top].astype(float), bands_strength=np.array(["s" if v[i] > .66 * v.max() else "m" if v[i] > .33 * v.max() else "w" for i in top], dtype=object), record_id=r.record_id, inchikey14=r.inchikey14, technique="infrared", measured=True, licence_id=r.licence_id, url=r.url))
    return pd.DataFrame(rows)


def grow(path, new):
    """append() for rows held in memory: types of the older table win."""
    old = pq.read_table(path)
    t = pa.Table.from_pandas(new.reindex(columns=old.schema.names), preserve_index=False)
    keep = ~old["record_id"].to_pandas().isin(set(new.record_id)).to_numpy()
    out = pa.concat_tables([old.filter(pa.array(keep)), t.cast(old.schema)])
    pq.write_table(out, path, compression="zstd")
    print(f"{path.name}: {int(keep.sum())} rows before, {out.num_rows} now")


def electron(t):
    """The older tables name the ionisation in the technique."""
    name = pa.array(["GC-MS (EI)" if v == "GC-MS" else v for v in t["technique"].to_pylist()], t.schema.field("technique").type)
    return positive(t.set_column(t.schema.get_field_index("technique"), "technique", name))


def main():
    add(T / "inorganics.parquet", like(T / "inorganics.parquet", pd.concat([flags(pd.read_parquet(NEW / f"{n}.parquet")) for n in TECH[:3]], ignore_index=True)))
    add(T / "optical.parquet", like(T / "optical.parquet", flags(pd.read_parquet(NEW / "paint_reflectance.parquet"))))
    shutil.copy(NEW / "xps.parquet", T / "metals_xps.parquet")
    for n in ("ms8_drugs", "ms_metabolites", "gcms_inertcap", "swgdrug_ms"):
        append(M / "ms.parquet", NEW / f"{n}.parquet", electron if n in ("gcms_inertcap", "swgdrug_ms") else positive)
    append(M / "nmr.parquet", NEW / "nmr8_drugs.parquet")
    c = pd.concat([pd.read_parquet(NEW / f"{n}.parquet") for n in ("drug_spectra", "antibiotics")], ignore_index=True)
    assert c.record_id.is_unique and not c.simulated_flag.any()
    c.assign(measured=True).drop(columns="simulated_flag").to_parquet(M / "drug_curves.parquet", compression="zstd", index=False)
    print("drug_curves.parquet:", len(c), c.technique.value_counts().to_dict())
    pure = c[c.technique.eq("infrared") & c.role.isin(["drug", "excipient", "solvent"])]
    grow(M / "infrared.parquet", pd.concat([infrared(pure), pd.read_parquet(NEW / "swgdrug_infrared.parquet")]))
    shutil.copy(NEW / "drug_xrd_SIMULATED.parquet", M / "drug_xrd_SIMULATED.parquet")
    for n in ("pyrolysis_markers_fhnw.csv", "sterilised_values.csv"):
        shutil.copy(NEW / n, OUT / "tables" / n)


if __name__ == "__main__":
    main()
