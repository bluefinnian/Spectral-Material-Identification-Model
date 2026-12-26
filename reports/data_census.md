# Data census

**No measurement type is empty any more, but two are thin in ways the counts hide. EDS has 1,004 spectra, 97% of them from one laboratory. X-ray absorption has 116, too few to be a channel. Measured X-ray diffraction has 3,006 patterns, and 2,116 come from one collection of mostly unique compounds, so only 3 named materials (Al (fcc), PLA, martensite/bainite) can be tested on a second source. There is no DSC or TGA curve for ABS, POM, PTFE. Real polymer blends have 303 infrared and 7 Raman spectra, so a method that separates mixtures can hardly be tested on real ones.**

The corpus holds 46,020 measured records and 36 simulated ones, from 412 sources. Counts are records, not specimens: many sources scanned one specimen several times. Every number here is computed by `agents/census.py`. Sources and licences are in `data/SOURCES.md`.

## Is there enough to learn anything?

A measurement type counts as a channel here when it has at least 200 records **and** at least 3 sources. A class counts as testable when it has 20 or more sound records and at least 5 of them come from a second source.

- **infrared**: yes, there is enough to learn from: 23,244 records from 169 sources, and 22 classes (ABS, HDPE, LDPE, PA (type not stated), PA6, PA66, PC, PE (grade not stated), PET, PLA, PMMA, POM, PP, PS, PTFE, PU, PVC, calcite, cellulose, epoxy, iron oxide, silicone) can be tested on a source left out of training. All of these can be held; SDBS, NIST WebBook, INFRA-ART, IRUG and the paid libraries can only be looked at, or used after permission.
- **infrared_near** is not a channel: 891 records from 1 source. There are enough records, but with so few sources nothing can be tested on an instrument it has not seen. All of these can be held.
- **raman**: yes, there is enough to learn from: 8,546 records from 50 sources, and 17 classes (ABS, HDPE, LDPE, PA (type not stated), PA6, PC, PE (grade not stated), PET, PLA, PMMA, PP, PS, PTFE, PU, PVC, calcite, cellulose) can be tested on a source left out of training. All of these can be held; RRUFF can be looked at but not kept until its owners answer; the Miller 2022 set (CC BY 4.0) came by hand.
- **reflectance**: yes, there is enough to learn from: 4,871 records from 6 sources, and 5 classes (HDPE, LDPE, PET, PP, PVC) can be tested on a source left out of training. All of these can be held; ECOSTRESS can only be looked at.
- **DSC/TGA, polymer**: yes, there is enough to learn from: 2,485 records from 113 sources, and 7 classes (HDPE, LDPE, PE (grade not stated), PET, PLA, PP, epoxy) can be tested on a source left out of training. All of these can be held; NETZSCH Identify / KIMW, ATHAS and the figures in papers can only be looked at.
- **DSC/TGA, metal** is not a channel: 141 records from 3 sources. One source, `dsc_al6xxx`, holds 77% of it. All of these can be held.
- **XRD**: yes, there is enough to learn from: 3,006 records from 140 sources, and 3 classes (Al (fcc), PLA, martensite/bainite) can be tested on a source left out of training. One source, `opxrd`, holds 70% of it. All of these can be held; the ICDD Powder Diffraction File is sold under licence and can only be looked at where the university has it.
- **EDS**: 1,004 records from 4 sources, but no class can be tested on a second source, so it can support matching against references and not much learning. One source, `eds_nist`, holds 97% of it. All of these can be held.
- **XRF**: 1,310 records from 3 sources, but no class can be tested on a second source, so it can support matching against references and not much learning. One source, `xrf_infraart`, holds 92% of it. All of these can be held, but INFRA-ART's deposit stays out of the public repository, as agreed.
- **XPS**: 406 records from 14 sources, but only 1 class (Cu) can be tested on a second source, so it can support matching against references and not much learning. All of these can be held; the NIST XPS database has line positions and not spectra, so it can only be looked at.
- **X-ray absorption (XANES and EXAFS)** is not a channel: 116 records from 7 sources. All of these can be held.
- **XRD, SIMULATED**: 36 calculated patterns; no instrument measured any of them, so they are a lookup table and not data to learn from.

Alloy matching from EDS was tested on simulated spectra only (`reports/eds_test.md`); the measured EDS spectra came later and have not been scored with it.

## Per measurement type

| measurement type | records | distinct materials | distinct specimens | instruments | sources | median records per material | mixtures | unmapped |
|---|---|---|---|---|---|---|---|---|
| infrared | 23,244 | 29 | 12,403 | 173 | 169 | 171 | 957 | 2,289 |
| infrared_near | 891 | 3 | 891 | 1 | 1 | 140 | 167 | 0 |
| raman | 8,546 | 29 | 5,118 | 68 | 50 | 286 | 204 | 577 |
| reflectance | 4,871 | 22 | 2,270 | 9 | 6 | 9 | 569 | 1,066 |
| DSC/TGA, polymer | 2,485 | 18 | 1,314 | 132 | 113 | 28 | 1,013 | 79 |
| DSC/TGA, metal | 141 | 3 | 85 | 3 | 3 | 26 | 0 | 0 |
| xrd | 3,006 | 25 | 2,950 | 137 | 140 | 8 | 569 | 3 |
| eds | 1,004 | 7 | 252 | 7 | 4 | 6 | 0 | 0 |
| xrf | 1,310 | 7 | 1,239 | 2 | 3 | 9 | 0 | 24 |
| xps | 406 | 6 | 68 | 9 | 14 | 25 | 0 | 11 |
| xas | 116 | 7 | 80 | 7 | 7 | 3 | 0 | 7 |
| xrd, SIMULATED | 36 | 16 | 36 | 1 | 2 | 2 | 0 | 0 |

"Instruments" counts distinct instrument descriptions. Several sources do not name theirs, and each of those counts as one.

## Per material family

| family | records | distinct materials | distinct specimens | instruments | sources | median records per material | mixtures | unmapped |
|---|---|---|---|---|---|---|---|---|
| polymer | 32,160 | 22 | 15,094 | 380 | 273 | 748 | 2,832 | 0 |
| crystalline | 8,461 | 19 | 6,561 | 170 | 140 | 36 | 647 | 0 |
| unmapped | 3,547 | 0 | 2,602 | 52 | 39 | 0 | 0 | 3,547 |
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
| infrared | PP: 2,791 (24), other polymer: 2,681 (85), PS: 2,379 (20), PET: 2,288 (21), PE (grade not stated): 1,952 (22), LDPE: 1,543 (12), HDPE: 1,503 (11), other crystalline: 1,321 (15), PVC: 1,017 (17), ABS: 442 (9) |
| infrared_near | cellulose: 499 (1), other polymer: 140 (1), PA (type not stated): 85 (1) |
| raman | other crystalline: 1,113 (14), PVC: 614 (13), PS: 602 (17), PP: 601 (18), other polymer: 580 (21), PET: 559 (16), PTFE: 552 (7), PE (grade not stated): 453 (12), HDPE: 405 (10), ABS: 369 (11) |
| reflectance | other crystalline: 1,254 (2), PVC: 571 (5), PP: 311 (4), PS: 304 (3), HDPE: 227 (3), PET: 214 (5), LDPE: 206 (3), iron oxide: 59 (1), calcite: 26 (1), talc: 15 (1) |
| DSC/TGA, polymer | other polymer: 361 (43), LDPE: 226 (7), PLA: 206 (24), PMMA: 151 (2), PP: 122 (13), epoxy: 69 (3), PET: 60 (8), HDPE: 45 (6), PC: 32 (2), PVC: 25 (1) |
| DSC/TGA, metal | Al 6xxx alloy: 108 (1), Ni superalloy: 26 (1), low-alloy steel: 7 (1) |
| xrd | other crystalline: 2,097 (68), PLA: 64 (11), martensite/bainite: 59 (2), other polymer: 54 (22), Al (fcc): 30 (7), ferrite: 18 (5), alpha-Ti: 17 (6), beta-Ti: 14 (6), iron oxide: 14 (7), Ni superalloy: 10 (2) |
| eds | other crystalline: 760 (3), Cu: 145 (1), silicate glass: 87 (1), iron oxide: 6 (1), TiO2 rutile: 2 (1), Zn: 2 (1), calcite: 2 (1) |
| xrf | pigment or paint: 1,207 (2), other crystalline: 46 (1), silicate glass: 9 (1), iron oxide: 9 (1), calcite: 6 (1), quartz: 6 (1), talc: 3 (1) |
| xps | other crystalline: 282 (9), other polymer: 51 (2), TiO2 rutile: 26 (1), Cu: 24 (2), PTFE: 8 (1), PVC: 4 (1) |
| xas | other crystalline: 89 (6), Cu: 11 (2), TiO2 anatase: 3 (1), iron oxide: 3 (2), TiO2 rutile: 1 (1), calcite: 1 (1), ferrite: 1 (1) |
| xrd, SIMULATED | ferrite: 4 (1), cementite: 3 (1), Mg2Si: 3 (1), Al (fcc): 3 (1), TiO2 anatase: 3 (1), TiO2 rutile: 3 (1), quartz: 2 (1), Cu: 2 (1), talc: 2 (1), austenite: 2 (1) |

## Real mixtures

3,479 measured records are of real mixtures, on 2,530 specimens. By kind:

| mixture_kind | measurement_type | records | specimens | sources |
|---|---|---|---|---|
| filled_polymer | dsc | 537 | 216 | 19 |
| filled_polymer | dsc_isothermal | 13 | 5 | 2 |
| filled_polymer | dsc_oxidation | 6 | 6 | 1 |
| filled_polymer | infrared | 649 | 608 | 26 |
| filled_polymer | raman | 6 | 4 | 1 |
| filled_polymer | tga | 58 | 51 | 14 |
| filled_polymer | xrd | 93 | 69 | 14 |
| layered | infrared | 1 | 1 | 1 |
| mineral_mixture | infrared | 4 | 4 | 1 |
| mineral_mixture | raman | 197 | 197 | 1 |
| mineral_mixture | xrd | 444 | 444 | 1 |
| phase_mixture | xrd | 2 | 2 | 1 |
| plastic_in_substrate | reflectance | 569 | 304 | 2 |
| polymer_blend | dsc | 336 | 191 | 19 |
| polymer_blend | infrared | 303 | 297 | 15 |
| polymer_blend | raman | 1 | 1 | 1 |
| polymer_blend | tga | 63 | 61 | 8 |
| polymer_blend | xrd | 30 | 30 | 7 |
| textile_blend | infrared_near | 167 | 167 | 1 |

For separating phases in a spectrum, the ones that matter are blends and filled polymers in infrared (952), Raman (7) and diffraction (123). The near-infrared textile blends name their fibres but not the percentages. The plastic-in-soil and plastic-on-sediment spectra are reflectance and give the plastic's share. The PA6/PA66 set has 45 mixture curves with known composition, all DSC, none of them a spectrum.

## Thermal analysis

**Raw polymer DSC curves that may be held: 2,112** (2,012 temperature scans, 23 isothermal, 77 oxidation runs), from 93 deposits and 1066 specimens. A curve is one heating or cooling ramp, so one run can give several. TGA adds 373 curves from 46 sources, and metals 141 DSC or DTA curves. The largest class is other polymer, and 130 of the scans come from one LLDPE study (LLDPE is counted under LDPE).

What ASTM D3418 and ISO 11357 ask to be reported, and how often the sources say it:

| condition | curves that state it | share |
|---|---|---|
| heating_rate_K_min | 996 | 50 % |
| cooling_rate_K_min | 506 | 25 % |
| sample_mass_mg | 481 | 24 % |
| atmosphere | 328 | 16 % |
| gas_flow_ml_min | 76 | 4 % |
| pan_type | 363 | 18 % |
| segment | 1,992 | 99 % |
| read_from_heat | 1,187 | 59 % |
| tg_convention | 0 | 0 % |
| exotherm_direction | 895 | 44 % |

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
| HDPE | 1,503 | 405 | 44 | 1 | 2 |
| LDPE | 1,543 | 355 | 152 | 3 | 0 |
| PP | 2,791 | 601 | 104 | 18 | 8 |
| PS | 2,379 | 602 | 18 | 6 | 2 |
| PET | 2,288 | 559 | 59 | 1 | 0 |
| PVC | 1,017 | 614 | 13 | 12 | 2 |
| PMMA | 171 | 286 | 73 | 78 | 0 |
| PC | 162 | 347 | 32 | 0 | 0 |
| ABS | 442 | 369 | 0 | 0 | 0 |
| PA6 | 106 | 23 | 5 | 2 | 0 |
| PA66 | 76 | 11 | 2 | 1 | 0 |
| POM | 88 | 25 | 0 | 0 | 4 |
| PTFE | 120 | 552 | 0 | 0 | 0 |
| PU | 304 | 65 | 6 | 8 | 2 |
| PLA | 253 | 322 | 186 | 17 | 64 |
| epoxy | 48 | 12 | 62 | 0 | 1 |
| silicone | 51 | 26 | 12 | 7 | 0 |
| cellulose | 253 | 293 | 2 | 6 | 4 |

Neat materials only; blends and filled polymers are under Real mixtures. No dsc record for ABS, POM, PTFE. No tga record for PC, ABS, POM, PTFE, epoxy. No xrd record for LDPE, PET, PMMA, PC, ABS, PA6, PA66, PTFE, silicone.

## State of the specimen

How many measured records say what state the specimen was in. A blank means the source does not say; nothing was filled in by assumption. For DSC and TGA the temperature is the axis, so `temperature_C` is left empty.

| measurement type | records | phase | form | solvent | temperature_C | preparation | paper |
|---|---|---|---|---|---|---|---|
| DSC/TGA, metal | 141 | 0 | 0 | 0 | 0 | 0 | 26 |
| DSC/TGA, polymer | 2,485 | 146 | 1,111 | 5 | 0 | 1,530 | 813 |
| eds | 1,004 | 0 | 2 | 0 | 0 | 0 | 0 |
| infrared | 23,244 | 1,473 | 5,173 | 6 | 39 | 2,622 | 3,439 |
| infrared_near | 891 | 0 | 0 | 0 | 0 | 0 | 0 |
| raman | 8,546 | 1,381 | 2,926 | 0 | 261 | 323 | 5,019 |
| reflectance | 4,871 | 1,316 | 27 | 0 | 0 | 0 | 365 |
| xas | 116 | 0 | 58 | 0 | 61 | 0 | 0 |
| xps | 406 | 0 | 0 | 0 | 0 | 0 | 0 |
| xrd | 3,006 | 2,746 | 2,751 | 0 | 0 | 354 | 195 |
| xrf | 1,310 | 0 | 1,202 | 0 | 0 | 0 | 0 |

9,857 records are tied to a paper (204 papers). All records of one paper stay on the same side of a split.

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
- 1,825 records were rejected on reading as exact copies, constant signals or unreadable names, each listed in `reports/exact_duplicates.csv`.

## What is missing and how to get it

- **Standards** (ISO 11357-1:2023, ASTM D3418, ASTM E1252): sold only, and not needed. They describe how to measure and hold no spectra.
- **RRUFF, and INFRA-ART's infrared and Raman spectra**: waiting for permission. **IRUG**: downloads need 10 accepted spectra of your own, and its terms rule out use on another website.
- **EDS from a second laboratory, diffraction of metals, X-ray absorption, and DSC or TGA of the plastics with no curve above**: the department's own instruments would fill these fastest.

## Vocabulary

1,829 source labels (4,056 records) fit no class. All of them are in `reports/unmapped_labels.csv`; the largest groups are listed here, and nothing was guessed.

| source_id | labels | records | examples |
|---|---|---|---|
| usgs_splib07 | 954 | 1,060 | Alunite0.5+Kaol_KGa-1_AMX3; Alunite_NH4+Jaro_NMNH145596A; Chabazite+Thom+Wair_HS193.3B; ClinozoisiteEpidote_HS299.2B |
| ftir_platereader | 44 | 871 | not stated; paint; Other Plastic; Plastic |
| ftir_agri | 1 | 356 | not stated (file cannot be linked to its library match) |
| weddell | 41 | 339 | styrene_butyl_methacrylate; algae_fucus_serratus; crangon _chitin_exuvie; amber |
| raman_aspex | 81 | 298 | rotiprotect Latex Handschuh weiss; PKSD 82 poly(vinyl stearate) powder; Honigwachs weiss Drohnen; Honigwachs ausgebrütet hellbraun |
| mnhn | 203 | 232 | Wood; Amber (Totolapa - Mexico, Miocene); Iron Formation; Amber (Ethiopia, Cenozoic) |
| pet_interlab | 153 | 153 | (F) non-PET CA 01; (F) non-PET CA 02; (F) non-PET CA 03; (F) non-PET CA 04 |
| tahoe_litter | 2 | 119 | Unknown; Poly(vinyl butyral) |
| os_chsos | 117 | 117 | Alizarin 23600 532; Alizarin 23600 785; Azurite10200 532; Bitumen z0098 532 |
| raman_aged | 16 | 96 | PVC, thermally degraded (category 3); PA, thermally degraded (category 3); PET, thermally degraded (category 4); PS, thermally degraded (category 4) |
| asr_ftir | 14 | 83 | polyolefin; TYGON; UK; 2 PE |
| os_moore | 5 | 79 | Alcojet evap solid; Limonite; Opal; Bauxite |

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
| infrared | grouped | 0.628 | 0.446 | 18 | 4,192 | report |
| infrared | random | 0.969 | 0.827 | 22 | 3,473 | LEAKED BASELINE, for comparison only |
| raman | grouped | 0.825 | 0.691 | 16 | 1,593 | report |
| raman | random | 0.954 | 0.869 | 20 | 1,141 | LEAKED BASELINE, for comparison only |
| reflectance | grouped | 0.714 | 0.662 | 6 | 42 | report |
| reflectance | random | 0.968 | 0.858 | 13 | 372 | LEAKED BASELINE, for comparison only |
| DSC/TGA, polymer | grouped | 0.42 | 0.331 | 10 | 207 | report |
| DSC/TGA, polymer | random | 0.851 | 0.824 | 14 | 281 | LEAKED BASELINE, for comparison only |
| xrd | grouped | 0.394 | 0.464 | 13 | 94 | report |
| xrd | random | 0.828 | 0.713 | 16 | 64 | LEAKED BASELINE, for comparison only |

The infrared drop is partly one source: `ftir_filter` scores 18%, and the other test sources together 83%. Small test sets for reflectance and DSC make those two scores rough. The diffraction score rests on a few dozen test patterns, so it is rough too. "Other crystalline" is never scored, because it pools unrelated minerals. Near-infrared has one source and no grouped split. EDS, XRF, XPS and X-ray absorption have too few named materials shared between sources to score. Sources that versions 1 and 2 already had keep the part they had, and `new_source` marks the ones added since, so scores before and after can be compared. Class balance is in `splits/balance.csv`.

## Method

Each source was profiled before it was counted (`agents/eda.py`, `reports/eda_summary.csv`), following the bounded, read-only, no-silent-deletion rules of the exploratory-data-analysis skill. The skill's own scripts were not installed here, so the profile code is this project's. Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026). Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. https://doi.org/10.48550/arXiv.2609.00065 (cited as the skill gives it; arXiv was not reachable to check).
