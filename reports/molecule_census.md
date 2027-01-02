# Mass spectra and NMR spectra: what is there

Written by `python -m agents.molecule_report`. All spectra are measured; computed ones were left out.

**358,632 mass spectra** of 53,885 molecules and **164,296 one-dimensional NMR spectra** of 63,669 molecules (11,725 of the NMR rows repeat another row's peak list for the same molecule and are marked).

These identify molecules: monomers, additives, solvents, breakdown and pyrolysis products. They do not identify a plastic directly, because a solid polymer has to be dissolved, extracted or pyrolysed first. The table of polymer spectra below shows how few spectra were taken on a polymer itself.

1,661 electron-impact spectra are marked `derivative`: they show a strong ion heavier than the molecule they are filed under, because the sample was silylated or similar first. They are left out of the splits, the search and the counts per molecule.

Spectra from HMDB, MoNA and the no-derivatives part of MassBank, like all others here, are for private training and are not in the public repository.

## By technique

| technique | spectra | molecules | laboratories |
|---|---|---|---|
| LC-MS/MS | 328390 | 44032 | 104 |
| EI-MS (direct inlet) | 11825 | 8200 | 8 |
| LC-MS | 6417 | 1849 | 14 |
| MS/MS (direct infusion) | 5546 | 1733 | 13 |
| GC-MS (EI) | 3650 | 2154 | 11 |
| MS (soft ionisation, direct) | 1062 | 849 | 4 |
| EI-MS (direct probe) | 566 | 535 | 1 |
| GC-MS/MS (soft ionisation) | 475 | 96 | 1 |
| Py-GC-MS (EI), one pyrolysis product | 328 | 10 | 2 |
| GC-MS (soft ionisation) | 191 | 127 | 2 |
| Py-GC-MS (EI), average of the run | 90 | 0 | 2 |
| MALDI-MS | 76 | 52 | 3 |
| MS (FAB, direct probe) | 16 | 16 | 1 |

| nucleus | spectra | molecules | sources |
|---|---|---|---|
| 13C | 76529 | 37742 | 14815 |
| 1H | 71270 | 25396 | 18642 |
| 31P | 14483 | 13602 | 181 |
| 19F | 1463 | 1046 | 316 |
| 11B | 317 | 293 | 9 |
| 29Si | 71 | 60 | 20 |
| 195Pt | 68 | 60 | 2 |
| 17O | 56 | 54 | 2 |
| 73Ge | 18 | 17 | 1 |
| 15N | 13 | 13 | 4 |
| 33S | 8 | 7 | 1 |

## Spectra taken on a polymer or a pigment itself

| material_label | source_id | technique | spectra |
|---|---|---|---|
| PET | polymer_oligomer_ms | LC-MS | 3 |
| PLA | polymer_oligomer_ms | LC-MS | 12 |
| PLA | polymer_oligomer_ms | LC-MS/MS | 32 |
| PS | alm_pygcms | Py-GC-MS (EI), average of the run | 5 |
| PS | alm_pygcms | Py-GC-MS (EI), one pyrolysis product | 60 |
| PVC | alm_pygcms | Py-GC-MS (EI), average of the run | 8 |
| PVC | alm_pygcms | Py-GC-MS (EI), one pyrolysis product | 96 |
| blank | alm_pygcms | Py-GC-MS (EI), average of the run | 2 |
| mixture | alm_pygcms | Py-GC-MS (EI), average of the run | 3 |
| mixture | alm_pygcms | Py-GC-MS (EI), one pyrolysis product | 36 |
| other polymer | polymer_oligomer_ms | LC-MS | 5 |
| other polymer | polymer_oligomer_ms | LC-MS/MS | 4 |
| other polymer | tattoo_pigment_ms | Py-GC-MS (EI), average of the run | 2 |
| pigment or paint | tattoo_pigment_ms | Py-GC-MS (EI), average of the run | 63 |
| pigment or paint | tattoo_pigment_ms | Py-GC-MS (EI), one pyrolysis product | 107 |
| silicone | tattoo_pigment_ms | Py-GC-MS (EI), average of the run | 1 |

Eight 13C spectra of plastics themselves (ABS, polypropylene, a polyurethane) were found later. They are in corpus/techniques/nmr_plastics.parquet; see technique_census.md.

## By material

Molecules tied to each material and how many of them have at least one spectrum. EI = the GC-MS kind that pyrolysis gives.

| material | molecules | with_EI | with_any_MS | with_1H | with_13C |
|---|---|---|---|---|---|
| ABS | 5 | 3 | 3 | 4 | 5 |
| HDPE | 1 | 0 | 0 | 0 | 0 |
| LDPE | 1 | 0 | 0 | 0 | 0 |
| PA (type not stated) | 4 | 3 | 4 | 2 | 2 |
| PA6 | 3 | 1 | 2 | 2 | 2 |
| PA66 | 4 | 3 | 3 | 3 | 3 |
| PC | 6 | 4 | 4 | 6 | 6 |
| PE (grade not stated) | 16 | 9 | 13 | 11 | 12 |
| PET | 10 | 5 | 6 | 7 | 9 |
| PLA | 3 | 2 | 2 | 2 | 4 |
| PMMA | 2 | 2 | 2 | 2 | 2 |
| POM | 2 | 1 | 1 | 2 | 3 |
| PP | 3 | 1 | 3 | 2 | 2 |
| PS | 8 | 8 | 8 | 7 | 7 |
| PTFE | 4 | 1 | 2 | 0 | 0 |
| PU | 10 | 4 | 7 | 5 | 8 |
| PVC | 18 | 16 | 18 | 12 | 12 |
| any plastic | 25 | 20 | 24 | 13 | 12 |
| cellulose | 5 | 3 | 5 | 5 | 5 |
| epoxy | 7 | 2 | 6 | 4 | 5 |
| other polymer: EVA | 3 | 2 | 2 | 2 | 2 |
| other polymer: PAN | 1 | 1 | 1 | 1 | 1 |
| other polymer: PBAT | 3 | 3 | 3 | 2 | 3 |
| other polymer: PBS | 2 | 2 | 2 | 1 | 2 |
| other polymer: PBT | 2 | 2 | 2 | 1 | 2 |
| other polymer: PCL | 2 | 1 | 2 | 2 | 2 |
| other polymer: PEEK | 2 | 1 | 2 | 2 | 2 |
| other polymer: PEG/PEO | 4 | 3 | 4 | 4 | 4 |
| other polymer: PES/PSU | 2 | 1 | 2 | 2 | 2 |
| other polymer: PHB | 2 | 1 | 2 | 2 | 2 |
| other polymer: PVA | 1 | 1 | 1 | 1 | 1 |
| other polymer: PVDF | 1 | 1 | 1 | 0 | 0 |
| other polymer: PVP | 1 | 1 | 1 | 1 | 1 |
| other polymer: acrylics | 6 | 6 | 6 | 5 | 6 |
| other polymer: aramid | 2 | 2 | 2 | 2 | 2 |
| other polymer: chitin/chitosan | 2 | 1 | 2 | 2 | 2 |
| other polymer: lignin | 4 | 4 | 4 | 4 | 4 |
| other polymer: melamine-formaldehyde | 2 | 0 | 1 | 1 | 2 |
| other polymer: natural rubber | 2 | 2 | 2 | 2 | 2 |
| other polymer: polydopamine | 1 | 0 | 1 | 1 | 1 |
| other polymer: polyimide | 2 | 0 | 1 | 1 | 0 |
| other polymer: silk | 4 | 2 | 4 | 4 | 4 |
| other polymer: synthetic rubber | 9 | 4 | 8 | 6 | 5 |
| silicone | 4 | 4 | 4 | 4 | 4 |

Corpus samples that are a single molecule (mostly the USGS library): 137 molecules, of which 108 have a mass spectrum, 112 a 1H and 120 a 13C spectrum.

No spectrum at all: 2,6-diaminopurine, 2-aminopurine, 5-aminoorotic acid, 6-cyanopurine, acetylene, hexatriacontane, ethylene, pentacene, oleylamine, styrene trimer (2,4,6-triphenyl-1-hexene), PA6 cyclic dimer, PA66 cyclic monomer, tetrafluoroethylene, hexafluoropropylene, 2,6-TDI, chloroprene.

PubChem numbers: 288 of 290 molecules ({'PubChemLite': 280, 'PubChemLite, same skeleton with other or no stereochemistry': 8}).

Of the 144,692 MassBank spectra, 144,692 are in the file from which MassBank's spectra are put into PubChem.

## Who measured them

Every row has `authors`, `publication`, `licence_id` and `url`. Mass spectra: 100.0% name authors.
NMRexp spectra: 99.5% give the paper's DOI, 80.2% also list the authors. nmrshiftdb2 spectra: 11.3% give a literature reference; the rest name only the submitter, often an institute's account (mainz, bulkload) and not a person.

## Does a plain search work

The most similar training spectrum gives the answer; nothing is trained. Only test spectra whose molecule is in the library count.

| spectra | split | test spectra | molecules in the library | best match is the right molecule, % |
|---|---|---|---|---|
| EI | grouped | 242 | 8735 | 55.8 |
| EI | random (leaked) | 695 | 7525 | 71.7 |
| MS/MS | grouped | 1000 | 42847 | 51.6 |
| MS/MS | random (leaked) | 1000 | 42560 | 55.9 |
| 13C | grouped | 1000 | 34313 | 85.2 |
| 13C | random (leaked) | 1000 | 29962 | 83.8 |
| 1H | grouped | 1000 | 22660 | 69.6 |
| 1H | random (leaked) | 1000 | 20661 | 70.4 |

The grouped rows are the ones to quote.

## Licences

| source_id | licence_id | spectra |
|---|---|---|
| alm_pygcms | CC-BY-4.0 | 210 |
| bio_ms_endogenous | CC-BY-4.0 | 2289 |
| chemotion_ms | CC-BY-NC-SA-4.0 | 582 |
| eliquid_ms | CC-BY-4.0 | 191 |
| etplib_np | CC-BY-4.0 | 8 |
| flavonoids_ms | CC-BY-4.0 | 1821 |
| gnps | CC-BY-4.0 | 30755 |
| gnps | CC-BY-NC-SA-4.0 | 49 |
| gnps | CC0-1.0 | 73208 |
| inertcap_gcms | CC-BY-SA-4.0 | 494 |
| massbank | CC BY | 72073 |
| massbank | CC BY-NC | 8432 |
| massbank | CC BY-NC-ND | 149 |
| massbank | CC BY-NC-SA | 33476 |
| massbank | CC BY-SA | 23543 |
| massbank | CC0 | 7019 |
| mona | CC-BY-4.0 | 7 |
| msnlib | CC-BY-4.0 | 102510 |
| plastic_migrants | CC-BY-4.0 | 52 |
| polymer_oligomer_ms | CC-BY-4.0 | 56 |
| recetox_drugs | CC-BY-NC-4.0 | 205 |
| recetox_esi | CC-BY-NC-4.0 | 153 |
| recetox_exposome | CC-BY-NC-4.0 | 434 |
| recetox_metabolome | CC-BY-NC-4.0 | 353 |
| swgdrug_ms | not stated; training only, under the project owner's decision of 2027-01-01, never shared | 355 |
| tattoo_pigment_ms | CC0-1.0 | 208 |

| source_id | licence_id | spectra |
|---|---|---|
| hmdb | HMDB terms (non-commercial) | 25 |
| nmrexp | CC-BY-4.0 | 103211 |
| nmrshiftdb2 | nmrshiftdb2 Database License | 60424 |
| npmrd | CC-BY-NC-4.0 | 636 |
