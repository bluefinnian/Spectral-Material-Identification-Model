# Material identification: the measurement corpus

One table of public measurements paired with what the material is, for plastics and crystals: infrared, Raman, reflectance, DSC/TGA, X-ray diffraction, EDS, XRF, XPS and X-ray absorption curves. Beside it are a table of published values to compare a curve against, and a library of SIMULATED diffraction patterns. Every record keeps its source, licence and file. This part only collects and counts. No model is trained here.

Start with [reports/data_census.md](reports/data_census.md): what there is, what there is not, and which measurement types have enough data to learn from.

## Rebuild

```
pip install -r requirements.txt
python -m agents.fetch          # downloads about 8 GB once, then uses the cache
tools/rebuild.sh                # data/raw -> corpus/*.parquet, about two minutes
python -m agents.properties     # property tables, measured and computed kept apart
python -m agents.alloys         # composition ranges, one citation per grade
python -m agents.cod_snapshot   # measured crystal structures, about 2.5 GB over the network
python -m agents.xrd_library    # SIMULATED diffraction library, about 35 minutes on four cores
python -m agents.known_values   # published values, one row each
python -m agents.document       # data/SOURCES.md, schema, label lists
python -m agents.eda && python -m agents.splits && python -m agents.census
python -m pytest -q
```

`unar` or `bsdtar` must be installed for the .rar and .7z deposits. Raw files are never changed. A source that is already built is skipped unless `--force` is given.

The EDS test needs Java and NIST's EPQ library: `python -m agents.eds_test "<classpath>"`. Without a classpath it scores the stored simulated spectra.

## Where things are

| Path | What |
|---|---|
| `data/SOURCES.md` | every source, licence quoted, date, count, checksum, and the sources that were not used and why |
| `corpus/*.parquet` | the records, one file per source, format in `schema/record.schema.json` (not in git) |
| `splits/grouped_*.csv` | the split to report: no source, instrument or specimen on both sides |
| `splits/random_*.csv` | leaks on purpose; its score is the leaked baseline |
| `data/papers/*.csv` | the papers used, and which column is which material |
| `data/known_values.csv` | published melting points, glass transitions, enthalpies, decomposition temperatures, band positions and lattice constants, one row per value with its source and how it was read |
| `corpus/tables/xrd_library_SIMULATED.parquet` | calculated diffraction lines of measured and computed crystal structures; not in git |
| `data/alloys.csv` | 40 alloy grades |
| `data/srm_anchors.csv` | certified NIST values to check instruments against, never training data |
| `reports/unmapped_labels.csv` | every source label that fits no class |

## Records from papers

166 PubMed Central papers and 38 deposits belonging to papers are included. `data/papers/papers.csv` lists the PubMed Central papers (DOI, licence, files, methods as the paper states them) and `data/papers/curves.csv` says which columns of which attached file are which material; both were read by hand and checked against known peak positions. `agents/papers.py` turns them into records.

## State of the specimen

`phase`, `form`, `solvent`, `temperature_C` and `preparation` say what the specimen was like when it was measured, and `paper` gives the DOI. Blank means the source does not say. The instrument, laser, radiation, atmosphere and heating rate are in `instrument` and `conditions`. `solvents_named_in_paper` in `conditions` lists solvents the paper mentions anywhere, which is weaker than `solvent`.

## Rules

- Simulated diffraction patterns carry `simulated_flag = true` and an instrument name that starts with SIMULATED. Say "simulated" in any figure title that shows them.
- Property values are `measured` or `computed`. Do not pool them. Known values read by different conventions (onset or midpoint, first or second heating) are not compared with each other.
- INFRA-ART's XRF spectra are for private use here and never go into the repository.
- Reflectance is kept as reflectance and never mixed with absorbance.
- Some sources allow non-commercial use only. Check `licence_id` before reusing a record. `corpus/` and `data/raw/` stay out of the repository.
