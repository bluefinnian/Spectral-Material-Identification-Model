# Mass spectra and NMR spectra: what is there

Written by `python -m agents.molecule_report`. All spectra are measured; computed ones were left out.

**145,856 mass spectra** of 18,897 molecules and **114,540 one-dimensional NMR spectra** of 54,891 molecules (8,134 of the NMR rows repeat another row's peak list for the same molecule and are marked).

These identify molecules: monomers, additives, solvents, breakdown and pyrolysis products. They do not identify a plastic directly, because a solid polymer has to be dissolved, extracted or pyrolysed first. The table of polymer spectra below shows how few spectra were taken on a polymer itself.

## By technique

| technique | spectra | molecules | laboratories |
|---|---|---|---|
| LC-MS/MS | 117243 | 9170 | 51 |
| EI-MS (direct inlet) | 11825 | 8200 | 8 |
| LC-MS | 6417 | 1849 | 14 |
| MS/MS (direct infusion) | 5546 | 1733 | 13 |
| GC-MS (EI) | 2603 | 1658 | 7 |
| MS (soft ionisation, direct) | 1062 | 849 | 4 |
| GC-MS/MS (soft ionisation) | 475 | 96 | 1 |
| Py-GC-MS (EI), one pyrolysis product | 328 | 0 | 2 |
| GC-MS (soft ionisation) | 191 | 127 | 2 |
| Py-GC-MS (EI), average of the run | 90 | 0 | 2 |
| MALDI-MS | 76 | 52 | 3 |

| nucleus | spectra | molecules | sources |
|---|---|---|---|
| 13C | 54436 | 30334 | 7927 |
| 1H | 43825 | 16152 | 10253 |
| 31P | 14311 | 13532 | 86 |
| 19F | 1426 | 1027 | 285 |
| 11B | 310 | 290 | 5 |
| 29Si | 69 | 58 | 18 |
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

No NMR spectrum of a polymer itself was found under a usable licence.

## By material

Molecules tied to each material and how many of them have at least one spectrum. EI = the GC-MS kind that pyrolysis gives.

| material | molecules | with_EI | with_any_MS | with_1H | with_13C |
|---|---|---|---|---|---|
| ABS | 5 | 2 | 3 | 3 | 5 |
| HDPE | 1 | 0 | 0 | 0 | 0 |
| LDPE | 1 | 0 | 0 | 0 | 0 |
| PA (type not stated) | 4 | 3 | 4 | 2 | 2 |
| PA6 | 3 | 2 | 2 | 2 | 2 |
| PA66 | 4 | 3 | 3 | 3 | 3 |
| PC | 6 | 4 | 4 | 6 | 6 |
| PE (grade not stated) | 16 | 7 | 12 | 11 | 12 |
| PET | 10 | 5 | 6 | 7 | 9 |
| PLA | 3 | 2 | 2 | 2 | 4 |
| PMMA | 2 | 2 | 2 | 2 | 2 |
| POM | 2 | 1 | 1 | 2 | 1 |
| PP | 3 | 1 | 3 | 2 | 2 |
| PS | 8 | 5 | 7 | 7 | 7 |
| PTFE | 4 | 1 | 2 | 0 | 0 |
| PU | 10 | 3 | 6 | 3 | 7 |
| PVC | 18 | 16 | 18 | 8 | 8 |
| any plastic | 25 | 20 | 24 | 11 | 10 |
| cellulose | 5 | 5 | 5 | 5 | 5 |
| epoxy | 7 | 1 | 5 | 4 | 5 |
| other polymer: EVA | 3 | 2 | 2 | 2 | 2 |
| other polymer: PAN | 1 | 1 | 1 | 1 | 1 |
| other polymer: PBAT | 3 | 3 | 3 | 2 | 3 |
| other polymer: PBS | 2 | 2 | 2 | 1 | 2 |
| other polymer: PBT | 2 | 2 | 2 | 1 | 2 |
| other polymer: PCL | 2 | 1 | 2 | 2 | 2 |
| other polymer: PEEK | 2 | 1 | 2 | 2 | 2 |
| other polymer: PEG/PEO | 4 | 3 | 4 | 3 | 3 |
| other polymer: PES/PSU | 2 | 1 | 2 | 2 | 2 |
| other polymer: PHB | 2 | 2 | 2 | 2 | 2 |
| other polymer: PVA | 1 | 1 | 1 | 1 | 1 |
| other polymer: PVDF | 1 | 1 | 1 | 0 | 0 |
| other polymer: PVP | 1 | 1 | 1 | 1 | 1 |
| other polymer: acrylics | 6 | 6 | 6 | 5 | 6 |
| other polymer: aramid | 2 | 2 | 2 | 2 | 2 |
| other polymer: chitin/chitosan | 2 | 2 | 2 | 2 | 2 |
| other polymer: lignin | 4 | 4 | 4 | 4 | 4 |
| other polymer: melamine-formaldehyde | 2 | 0 | 1 | 1 | 0 |
| other polymer: natural rubber | 2 | 2 | 2 | 2 | 2 |
| other polymer: polydopamine | 1 | 1 | 1 | 1 | 1 |
| other polymer: polyimide | 2 | 0 | 1 | 1 | 0 |
| other polymer: silk | 4 | 4 | 4 | 4 | 4 |
| other polymer: synthetic rubber | 9 | 3 | 8 | 5 | 5 |
| silicone | 4 | 4 | 4 | 4 | 4 |

Corpus samples that are a single molecule (mostly the USGS library): 137 molecules, of which 109 have a mass spectrum, 108 a 1H and 118 a 13C spectrum.

No spectrum at all: 2-aminopurine, 5-aminoorotic acid, 6-cyanopurine, acetylene, dotriacontane, hexatriacontane, ethylene, pentacene, oleylamine, styrene trimer (2,4,6-triphenyl-1-hexene), PA6 cyclic dimer, PA66 cyclic monomer, tetrafluoroethylene, hexafluoropropylene, 4,4'-MDI, 2,6-TDI, chloroprene.

PubChem numbers: 288 of 290 molecules ({'PubChemLite': 280, 'PubChemLite, same skeleton with other or no stereochemistry': 8}).

Of the 144,543 MassBank spectra, 144,543 are in the file from which MassBank's spectra are put into PubChem.

## Who measured them

Every row has `authors`, `publication`, `licence_id` and `url`. Mass spectra: 100.0% name authors.
NMRexp spectra: 99.6% give the paper's DOI, 63.3% also list the authors. nmrshiftdb2 spectra: 11.3% give a literature reference; the rest name only the submitter, often an institute's account (mainz, bulkload) and not a person.

## Does a plain search work

The most similar training spectrum gives the answer; nothing is trained. Only test spectra whose molecule is in the library count.

| spectra | split | test spectra | molecules in the library | best match is the right molecule, % |
|---|---|---|---|---|
| EI | grouped | 778 | 8510 | 57.3 |
| EI | random (leaked) | 868 | 7558 | 65.4 |
| MS/MS | grouped | 1000 | 7230 | 49.5 |
| MS/MS | random (leaked) | 1000 | 9575 | 63.5 |
| 13C | grouped | 1000 | 27694 | 85.1 |
| 13C | random (leaked) | 1000 | 23645 | 85.1 |
| 1H | grouped | 1000 | 14274 | 71.0 |
| 1H | random (leaked) | 1000 | 12880 | 72.8 |

The grouped rows are the ones to quote.

## Licences

| source_id | licence_id | spectra |
|---|---|---|
| alm_pygcms | CC-BY-4.0 | 210 |
| massbank | CC BY | 72073 |
| massbank | CC BY-NC | 8432 |
| massbank | CC BY-NC-SA | 33476 |
| massbank | CC BY-SA | 23543 |
| massbank | CC0 | 7019 |
| plastic_migrants | CC-BY-4.0 | 52 |
| polymer_oligomer_ms | CC-BY-4.0 | 56 |
| recetox_exposome | CC-BY-NC-4.0 | 434 |
| recetox_metabolome | CC-BY-NC-4.0 | 353 |
| tattoo_pigment_ms | CC0-1.0 | 208 |

| source_id | licence_id | spectra |
|---|---|---|
| nmrexp | CC-BY-4.0 | 54116 |
| nmrshiftdb2 | nmrshiftdb2 Database License | 60424 |
