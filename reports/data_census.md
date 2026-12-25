# Data census

**No measurement type is empty any more, but two are thin in ways the counts hide. EDS has 1,004 spectra, 97% of them from one laboratory. X-ray absorption has 116, too few to be a channel. Measured X-ray diffraction has 2,636 patterns, and 2,116 come from one collection of mostly unique compounds, so only 1 named material (PLA) can be tested on a second source. There is no DSC or TGA curve for PS, ABS, POM, PTFE. Real polymer blends have 38 infrared and 7 Raman spectra, so a method that separates mixtures can hardly be tested on real ones.**

The corpus holds 42,017 measured records and 36 simulated ones, from 317 sources. Counts are records, not specimens: many sources scanned one specimen several times. Every number here is computed by `agents/census.py`. Sources and licences are in `data/SOURCES.md`.

## Is there enough to learn anything?

A measurement type counts as a channel here when it has at least 200 records **and** at least 3 sources. A class counts as testable when it has 20 or more sound records and at least 5 of them come from a second source.

- **infrared**: yes, there is enough to learn from: 21,786 records from 143 sources, and 20 classes (ABS, HDPE, LDPE, PA (type not stated), PC, PE (grade not stated), PET, PLA, PMMA, POM, PP, PS, PTFE, PU, PVC, calcite, cellulose, epoxy, iron oxide, silicone) can be tested on a source left out of training. All of these can be held; SDBS, NIST WebBook, INFRA-ART, IRUG and the paid libraries can only be looked at, or used after permission.
- **infrared_near** is not a channel: 891 records from 1 source. There are enough records, but with so few sources nothing can be tested on an instrument it has not seen. All of these can be held.
- **raman**: yes, there is enough to learn from: 6,956 records from 40 sources, and 15 classes (ABS, HDPE, LDPE, PA (type not stated), PC, PE (grade not stated), PET, PLA, PMMA, PP, PS, PTFE, PU, PVC, cellulose) can be tested on a source left out of training. All of these can be held; RRUFF can be looked at but not kept until its owners answer, and the Miller 2022 set may be held (CC BY 4.0) but has not been downloaded.
- **reflectance**: yes, there is enough to learn from: 4,849 records from 5 sources, and 4 classes (HDPE, LDPE, PET, PVC) can be tested on a source left out of training. All of these can be held; ECOSTRESS can only be looked at.
- **DSC/TGA, polymer**: yes, there is enough to learn from: 1,922 records from 83 sources, and 5 classes (LDPE, PET, PLA, PP, epoxy) can be tested on a source left out of training. All of these can be held; NETZSCH Identify / KIMW, ATHAS and the figures in papers can only be looked at.
- **DSC/TGA, metal** is not a channel: 141 records from 3 sources. One source, `dsc_al6xxx`, holds 77% of it. All of these can be held.
- **XRD**: 2,636 records from 89 sources, but only 1 class (PLA) can be tested on a second source, so it can support matching against references and not much learning. One source, `opxrd`, holds 80% of it. All of these can be held; the ICDD Powder Diffraction File is sold under licence and can only be looked at where the university has it.
- **EDS**: 1,004 records from 4 sources, but no class can be tested on a second source, so it can support matching against references and not much learning. One source, `eds_nist`, holds 97% of it. All of these can be held.
- **XRF**: 1,310 records from 3 sources, but no class can be tested on a second source, so it can support matching against references and not much learning. One source, `xrf_infraart`, holds 92% of it. All of these can be held, but INFRA-ART's deposit stays out of the public repository, as agreed.
- **XPS**: 406 records from 14 sources, but only 1 class (Cu) can be tested on a second source, so it can support matching against references and not much learning. All of these can be held; the NIST XPS database has line positions and not spectra, so it can only be looked at.
- **X-ray absorption (XANES and EXAFS)** is not a channel: 116 records from 7 sources. All of these can be held.
- **XRD, SIMULATED**: 36 calculated patterns; no instrument measured any of them, so they are a lookup table and not data to learn from.

Alloy matching from EDS was tested on simulated spectra only (`reports/eds_test.md`); the measured EDS spectra came later and have not been scored with it.

## Per measurement type

| measurement type | records | distinct materials | distinct specimens | instruments | sources | median records per material | mixtures | unmapped |
|---|---|---|---|---|---|---|---|---|
| infrared | 21,786 | 28 | 10,981 | 149 | 143 | 136 | 283 | 2,228 |
| infrared_near | 891 | 3 | 891 | 1 | 1 | 140 | 167 | 0 |
| raman | 6,956 | 28 | 3,562 | 56 | 40 | 132 | 204 | 536 |
| reflectance | 4,849 | 19 | 2,248 | 8 | 5 | 15 | 569 | 1,066 |
| DSC/TGA, polymer | 1,922 | 16 | 987 | 98 | 83 | 28 | 783 | 79 |
| DSC/TGA, metal | 141 | 3 | 85 | 3 | 3 | 26 | 0 | 0 |
| xrd | 2,636 | 18 | 2,585 | 91 | 89 | 3 | 549 | 3 |
| eds | 1,004 | 7 | 252 | 7 | 4 | 6 | 0 | 0 |
| xrf | 1,310 | 7 | 1,239 | 2 | 3 | 9 | 0 | 24 |
| xps | 406 | 6 | 68 | 9 | 14 | 25 | 0 | 11 |
| xas | 116 | 7 | 80 | 7 | 7 | 3 | 0 | 7 |
| xrd, SIMULATED | 36 | 16 | 36 | 1 | 2 | 2 | 0 | 0 |

"Instruments" counts distinct instrument descriptions. Several sources do not name theirs, and each of those counts as one.

## Per material family

| family | records | distinct materials | distinct specimens | instruments | sources | median records per material | mixtures | unmapped |
|---|---|---|---|---|---|---|---|---|
| polymer | 28,551 | 21 | 12,041 | 301 | 221 | 495 | 1,910 | 0 |
| crystalline | 8,169 | 15 | 6,270 | 129 | 96 | 38 | 645 | 0 |
| unmapped | 3,445 | 0 | 2,481 | 47 | 36 | 0 | 0 | 3,445 |
| pigment or paint | 1,286 | 7 | 1,215 | 2 | 2 | 9 | 0 | 0 |
| vegetation | 285 | 0 | 285 | 3 | 1 | 0 | 0 | 285 |
| soil or rock mixture | 206 | 4 | 150 | 3 | 1 | 11 | 0 | 150 |
| liquid | 28 | 0 | 25 | 5 | 2 | 0 | 0 | 28 |
| reference sample | 24 | 0 | 24 | 1 | 1 | 0 | 0 | 24 |
| organic compound | 17 | 1 | 10 | 2 | 3 | 1 | 0 | 16 |
| substrate | 6 | 0 | 6 | 1 | 1 | 0 | 0 | 6 |

Measured records only.

## Ten most common classes, per measurement type

| measurement type | class: records (sources) |
|---|---|
| infrared | PS: 2,589 (15), PP: 2,544 (19), other polymer: 2,493 (75), PET: 2,294 (14), PE (grade not stated): 1,863 (16), LDPE: 1,526 (10), HDPE: 1,483 (8), other crystalline: 1,321 (15), PVC: 1,151 (14), PA (type not stated): 309 (7) |
| infrared_near | cellulose: 499 (1), other polymer: 140 (1), PA (type not stated): 85 (1) |
| raman | other crystalline: 1,110 (13), other polymer: 526 (17), PP: 526 (10), PET: 429 (9), HDPE: 384 (6), PS: 370 (10), PVC: 369 (7), ABS: 350 (6), PTFE: 349 (4), LDPE: 345 (4) |
| reflectance | other crystalline: 1,254 (2), PVC: 568 (4), PP: 308 (3), PS: 303 (2), HDPE: 223 (2), PET: 212 (4), LDPE: 205 (2), iron oxide: 59 (1), calcite: 26 (1), talc: 15 (1) |
| DSC/TGA, polymer | LDPE: 226 (7), other polymer: 192 (31), PMMA: 151 (2), PLA: 146 (15), PP: 85 (7), epoxy: 69 (3), PET: 59 (7), PC: 32 (2), PVC: 25 (1), silicone: 19 (1) |
| DSC/TGA, metal | Al 6xxx alloy: 108 (1), Ni superalloy: 26 (1), low-alloy steel: 7 (1) |
| xrd | other crystalline: 1,966 (44), other polymer: 36 (18), PLA: 24 (7), iron oxide: 14 (7), Cu: 9 (7), PP: 6 (2), calcite: 6 (3), TiO2 anatase: 4 (2), cellulose: 4 (4), quartz: 3 (2) |
| eds | other crystalline: 760 (3), Cu: 145 (1), silicate glass: 87 (1), iron oxide: 6 (1), TiO2 rutile: 2 (1), Zn: 2 (1), calcite: 2 (1) |
| xrf | pigment or paint: 1,207 (2), other crystalline: 46 (1), silicate glass: 9 (1), iron oxide: 9 (1), calcite: 6 (1), quartz: 6 (1), talc: 3 (1) |
| xps | other crystalline: 282 (9), other polymer: 51 (2), TiO2 rutile: 26 (1), Cu: 24 (2), PTFE: 8 (1), PVC: 4 (1) |
| xas | other crystalline: 89 (6), Cu: 11 (2), TiO2 anatase: 3 (1), iron oxide: 3 (2), TiO2 rutile: 1 (1), calcite: 1 (1), ferrite: 1 (1) |
| xrd, SIMULATED | ferrite: 4 (1), cementite: 3 (1), Mg2Si: 3 (1), Al (fcc): 3 (1), TiO2 anatase: 3 (1), TiO2 rutile: 3 (1), quartz: 2 (1), Cu: 2 (1), talc: 2 (1), austenite: 2 (1) |

## Real mixtures

2,555 measured records are of real mixtures, on 1,752 specimens. By kind:

| mixture_kind | measurement_type | records | specimens | sources |
|---|---|---|---|---|
| filled_polymer | dsc | 527 | 206 | 16 |
| filled_polymer | dsc_isothermal | 13 | 5 | 2 |
| filled_polymer | dsc_oxidation | 6 | 6 | 1 |
| filled_polymer | infrared | 241 | 213 | 23 |
| filled_polymer | raman | 6 | 4 | 1 |
| filled_polymer | tga | 43 | 41 | 11 |
| filled_polymer | xrd | 89 | 65 | 13 |
| mineral_mixture | infrared | 4 | 4 | 1 |
| mineral_mixture | raman | 197 | 197 | 1 |
| mineral_mixture | xrd | 444 | 444 | 1 |
| plastic_in_substrate | reflectance | 569 | 304 | 2 |
| polymer_blend | dsc | 134 | 64 | 8 |
| polymer_blend | infrared | 38 | 36 | 6 |
| polymer_blend | raman | 1 | 1 | 1 |
| polymer_blend | tga | 60 | 60 | 7 |
| polymer_blend | xrd | 16 | 16 | 4 |
| textile_blend | infrared_near | 167 | 167 | 1 |

For separating phases in a spectrum, the ones that matter are blends and filled polymers in infrared (279), Raman (7) and diffraction (105). The near-infrared textile blends name their fibres but not the percentages. The plastic-in-soil and plastic-on-sediment spectra are reflectance and give the plastic's share. The PA6/PA66 set has 45 mixture curves with known composition, all DSC, none of them a spectrum.

## Thermal analysis

**Raw polymer DSC curves that may be held: 1,594** (1,494 temperature scans, 23 isothermal, 77 oxidation runs), from 66 deposits and 757 specimens. A curve is one heating or cooling ramp, so one run can give several. TGA adds 328 curves from 36 sources, and metals 141 DSC or DTA curves. The largest class is LDPE, and 130 of the scans come from one LLDPE study (LLDPE is counted under LDPE).

What ASTM D3418 and ISO 11357 ask to be reported, and how often the sources say it:

| condition | curves that state it | share |
|---|---|---|
| heating_rate_K_min | 731 | 49 % |
| cooling_rate_K_min | 437 | 29 % |
| sample_mass_mg | 377 | 25 % |
| atmosphere | 178 | 12 % |
| gas_flow_ml_min | 76 | 5 % |
| pan_type | 331 | 22 % |
| segment | 1,474 | 99 % |
| read_from_heat | 852 | 57 % |
| tg_convention | 0 | 0 % |
| exotherm_direction | 377 | 25 % |

No source states how its glass transition was read (onset, midpoint or inflection), so a Tg quoted from these papers carries that unknown.

Property tables, never pooled across the measured and computed column:

| source_id | value_basis | values | properties | polymers |
|---|---|---|---|---|
| openpoly | computed | 6,498 | 10 | 4,062 |
| openpoly | measured | 14,904 | 28 | 9,593 |
| polyomics | computed | 1,148,290 | 7 | 167,652 |

Many of OpenPoly's measured values were pulled from papers by a language model and averaged, so they are second-hand. PolyID's table is not here because its supporting information has no reuse licence.

## Records per plastic and method

| material_label | infrared | raman | dsc | tga | xrd |
|---|---|---|---|---|---|
| HDPE | 1,483 | 384 | 9 | 1 | 2 |
| LDPE | 1,526 | 345 | 152 | 3 | 0 |
| PP | 2,544 | 526 | 70 | 15 | 6 |
| PS | 2,589 | 370 | 0 | 0 | 2 |
| PET | 2,294 | 429 | 58 | 1 | 0 |
| PVC | 1,151 | 369 | 13 | 12 | 2 |
| PMMA | 146 | 70 | 73 | 78 | 0 |
| PC | 126 | 329 | 32 | 0 | 0 |
| ABS | 102 | 350 | 0 | 0 | 0 |
| PA6 | 63 | 3 | 4 | 2 | 0 |
| PA66 | 53 | 1 | 2 | 1 | 0 |
| POM | 84 | 24 | 0 | 0 | 0 |
| PTFE | 120 | 349 | 0 | 0 | 0 |
| PU | 282 | 58 | 6 | 8 | 2 |
| PLA | 249 | 321 | 129 | 14 | 24 |
| epoxy | 48 | 12 | 62 | 0 | 1 |
| silicone | 51 | 26 | 12 | 7 | 0 |
| cellulose | 247 | 293 | 2 | 6 | 4 |

Neat materials only; blends and filled polymers are under Real mixtures. No dsc record for PS, ABS, POM, PTFE. No tga record for PS, PC, ABS, POM, PTFE, epoxy. No xrd record for LDPE, PET, PMMA, PC, ABS, PA6, PA66, POM, PTFE, silicone.

## State of the specimen

How many measured records say what state the specimen was in. A blank means the source does not say; nothing was filled in by assumption. For DSC and TGA the temperature is the axis, so `temperature_C` is left empty.

| measurement type | records | phase | form | solvent | temperature_C | preparation | paper |
|---|---|---|---|---|---|---|---|
| DSC/TGA, metal | 141 | 0 | 0 | 0 | 0 | 0 | 26 |
| DSC/TGA, polymer | 1,922 | 146 | 917 | 5 | 0 | 1,196 | 813 |
| eds | 1,004 | 0 | 2 | 0 | 0 | 0 | 0 |
| infrared | 21,786 | 1,473 | 3,830 | 6 | 39 | 2,357 | 3,439 |
| infrared_near | 891 | 0 | 0 | 0 | 0 | 0 | 0 |
| raman | 6,956 | 1,381 | 1,462 | 0 | 261 | 31 | 4,935 |
| reflectance | 4,849 | 1,316 | 27 | 0 | 0 | 0 | 365 |
| xas | 116 | 0 | 58 | 0 | 61 | 0 | 0 |
| xps | 406 | 0 | 0 | 0 | 0 | 0 | 0 |
| xrd | 2,636 | 2,458 | 2,413 | 0 | 0 | 63 | 195 |
| xrf | 1,310 | 0 | 1,202 | 0 | 0 | 0 | 0 |

9,773 records are tied to a paper (203 papers). All records of one paper stay on the same side of a split.

## Known values to compare a curve against

`data/known_values.csv` has 3,864 values from 810 sources: 3,451 measured, one row per value as the source prints it, and 413 line positions calculated from measured crystal structures. Nothing is averaged. Each row says how the value was read (heating run, rate, onset or midpoint) where the source says so. 286 values were left out, each with its reason, in `data/papers/known_values_left_out.csv`.

| property | value_basis | values | materials | sources |
|---|---|---|---|---|
| Tm | measured | 594 | 30 | 357 |
| Tg | measured | 464 | 36 | 290 |
| band_raman | measured | 463 | 36 | 28 |
| Td | measured | 440 | 31 | 178 |
| dHm100 | measured | 439 | 26 | 431 |
| d_spacing | computed | 413 | 22 | 45 |
| band_infrared | measured | 398 | 29 | 28 |
| dHm | measured | 381 | 25 | 253 |
| lattice_a | measured | 45 | 22 | 45 |
| lattice_alpha | measured | 45 | 22 | 45 |
| lattice_b | measured | 45 | 22 | 45 |
| lattice_beta | measured | 45 | 22 | 45 |
| lattice_gamma | measured | 45 | 22 | 45 |
| lattice_c | measured | 45 | 22 | 45 |
| enthalpy of transition | measured | 1 | 1 | 1 |
| solid-solid transition temperature | measured | 1 | 1 | 1 |

Transition temperatures come from tables in open papers and were collected by rule, with a plausible range per polymer, so an unusual but correct value may be among those left out. The papers' specimens include blends' parent polymers and processed parts, so expect a spread, not one number.

## SIMULATED diffraction library

`corpus/tables/xrd_library_SIMULATED.parquet` has calculated line positions and intensities for 77,934 crystal structures (51,793 formulas). No instrument measured any of these patterns. The structures behind them are measured or computed, and the two are kept apart:

| source_id | structure_basis | structures | formulas |
|---|---|---|---|
| cod | measured | 37 | 13 |
| cod_snapshot | measured | 48,215 | 38,124 |
| huan_2016 | computed | 34 | 27 |
| jarvis | computed | 28,931 | 22,451 |
| opxrd | measured | 717 | 487 |

| crystal system | structures |
|---|---|
| cubic | 17,728 |
| orthorhombic | 15,236 |
| monoclinic | 14,005 |
| tetragonal | 11,767 |
| hexagonal | 8,837 |
| trigonal | 7,094 |
| triclinic | 3,267 |

The computed polymer crystals are 10 to 17 % too dense, so their lines sit up to about 3 degrees too high; the computed inorganic cells are within about 1 %. The library is a table to look patterns up in. It is not counted in any total above.

## Problems found in the data

- FTIR-Plastics (`ftir_plastics`) is published as 6,000 spectra. 961 are exact copies of another spectrum in the same set. The corpus keeps 5,039.
- `os_adamopoulou`: 373 of 798 spectra have a wavenumber axis about 2.3 % too low, so the CH2 band sits near 2,850 instead of 2,916 cm-1. They stay in the corpus with a flag, uncorrected, and are out of the splits.
- The Cowger and Primpke part of Open Specy holds the same specimens as `ftir_platereader`. It was left out, or 4,606 spectra would have counted twice.
- `ftir_filter` was measured on particles lying on a filter, and the filter's own bands (1646, 1280 and 836 cm-1, those of cellulose nitrate) are stronger than the particle's. `ftir_platereader` has 288 spectra that hit the detector limit.
- `ftir_agri` (356 spectra) lists its materials but not which file is which, so all of it is unmapped. `ftir_rusanda` labels come from a library search and are not used as truth.
- The spectra taken through Open Specy (`os_*`) sit on a 6 cm-1 grid, coarser than the instruments measured.
- 1,776 records were rejected on reading as exact copies, constant signals or unreadable names, each listed in `reports/exact_duplicates.csv`.

## What is missing and how to get it

- **Raman of plastics, Miller 2022** (CC BY 4.0): download `Data1_raw_csv.zip` and `Data2_processed.csv` from https://osf.io/7cqv4 by hand. OSF refuses this machine.
- **Nylon crystal structures**: no open structure of PA6 or PA66 was found. The source papers are Holmes, Bunn and Smith 1955 (PA6) and Bunn and Garner 1947 (PA66), both behind a paywall. PE, PP and PET came from Huan et al. 2016.
- **Standards**: ISO 11357-1:2023, ASTM D3418 and ASTM E1252 in full. Only the public previews were read.
- **RRUFF, and INFRA-ART's infrared and Raman spectra**: waiting for permission. **IRUG**: has to say who may download.
- **EDS from a second laboratory, diffraction of metals, X-ray absorption, and DSC or TGA of the plastics with no curve above**: the department's own instruments would fill these fastest.

## Vocabulary

1,791 source labels (3,954 records) fit no class. All of them are in `reports/unmapped_labels.csv`; the largest groups are listed here, and nothing was guessed.

| source_id | labels | records | examples |
|---|---|---|---|
| usgs_splib07 | 954 | 1,060 | Alunite0.5+Kaol_KGa-1_AMX3; Alunite_NH4+Jaro_NMNH145596A; Chabazite+Thom+Wair_HS193.3B; ClinozoisiteEpidote_HS299.2B |
| ftir_platereader | 47 | 895 | not stated; paint; Other Plastic; Plastic |
| ftir_agri | 1 | 356 | not stated (file cannot be linked to its library match) |
| weddell | 41 | 339 | styrene_butyl_methacrylate; algae_fucus_serratus; crangon _chitin_exuvie; amber |
| raman_aspex | 88 | 306 | rotiprotect Latex Handschuh weiss; PKSD 82 poly(vinyl stearate) powder; Honigwachs weiss Drohnen; Honigwachs ausgebrütet hellbraun |
| mnhn | 203 | 232 | Wood; Amber (Totolapa - Mexico, Miocene); Iron Formation; Amber (Ethiopia, Cenozoic) |
| pet_interlab | 153 | 153 | (F) non-PET CA 01; (F) non-PET CA 02; (F) non-PET CA 03; (F) non-PET CA 04 |
| tahoe_litter | 2 | 119 | Unknown; Poly(vinyl butyral) |
| os_chsos | 117 | 117 | Alizarin 23600 532; Alizarin 23600 785; Azurite10200 532; Bitumen z0098 532 |
| raman_aged | 16 | 96 | PVC, thermally degraded (category 3); PA, thermally degraded (category 3); PET, thermally degraded (category 4); PS, thermally degraded (category 4) |
| os_moore | 5 | 79 | Alcojet evap solid; Limonite; Opal; Bauxite |
| dsc_ftpo_kneader | 27 | 27 | not stated: sample Sample 1; not stated: sample Sample 13; not stated: sample Sample 15; not stated: sample Sample 19 |

Pairs that these measurements cannot separate, whatever the amount of data:

- **HDPE and LDPE**, infrared/Raman: Same repeat unit, so the bands are the same. Only weak methyl/branching bands near 1377 cm-1 and crystallinity-dependent intensities differ, and these also move with ageing, additives and ATR contact. Treat a call between them as low confidence; melting point (DSC) separates them better.
- **PA6 and PA66**, infrared/Raman: Same amide groups and CH2 chains, near-identical spectra. The melting point separates them (about 220 vs 260 C).
- **PET and other polyesters (PBT, PET-G, PES fibre)**, infrared/Raman: Shared terephthalate ester bands.
- **cellulose and cotton, viscose, paper, wood**, infrared/Raman: Same polymer; origin is not a chemical identity.
- **ferrite and low-carbon martensite**, powder diffraction: Tetragonal splitting is not resolved at low carbon; both index as bcc.
- **Al (fcc) and any dilute Al alloy**, powder diffraction: The matrix pattern is the same within normal line shifts; the alloy series needs composition.

## Splits and the leaked baseline

`splits/grouped_*.csv` keeps every source, instrument and specimen on one side. `splits/random_*.csv` shuffles records and leaks on purpose. No model was trained. The score is a nearest-neighbour lookup: the most similar training record gives the label. PE grades count as one class, and so do the nylons.

| channel | split | accuracy | mean_class_recall | classes_tested | test_records | use |
|---|---|---|---|---|---|---|
| infrared | grouped | 0.612 | 0.372 | 17 | 3,954 | report |
| infrared | random | 0.962 | 0.789 | 22 | 3,361 | LEAKED BASELINE, for comparison only |
| raman | grouped | 0.572 | 0.654 | 15 | 526 | report |
| raman | random | 0.936 | 0.848 | 20 | 865 | LEAKED BASELINE, for comparison only |
| reflectance | grouped | 0.732 | 0.794 | 5 | 41 | report |
| reflectance | random | 0.976 | 0.787 | 11 | 368 | LEAKED BASELINE, for comparison only |
| DSC/TGA, polymer | grouped | 0.391 | 0.354 | 9 | 156 | report |
| DSC/TGA, polymer | random | 0.828 | 0.805 | 13 | 215 | LEAKED BASELINE, for comparison only |
| xrd | grouped | 0.382 | 0.498 | 7 | 34 | report |
| xrd | random | 0.72 | 0.684 | 9 | 25 | LEAKED BASELINE, for comparison only |

The infrared drop is partly one source: `ftir_filter` scores 18%, and the other test sources together 83%. Small test sets for reflectance and DSC make those two scores rough. The diffraction score rests on a few dozen test patterns, so it is rough too. "Other crystalline" is never scored, because it pools unrelated minerals. Near-infrared has one source and no grouped split. EDS, XRF, XPS and X-ray absorption have too few named materials shared between sources to score. Sources that versions 1 and 2 already had keep the part they had, and `new_source` marks the ones added since, so scores before and after can be compared. Class balance is in `splits/balance.csv`.

## Method

Each source was profiled before it was counted (`agents/eda.py`, `reports/eda_summary.csv`), following the bounded, read-only, no-silent-deletion rules of the exploratory-data-analysis skill. The skill's own scripts were not installed here, so the profile code is this project's. Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026). Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. https://doi.org/10.48550/arXiv.2609.00065 (cited as the skill gives it; arXiv was not reachable to check).
