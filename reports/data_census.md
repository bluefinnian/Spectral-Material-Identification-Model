# Data census

**No measurement type is empty any more, but two are thin in ways the counts hide. EDS has 1,129 spectra, 87% of them from one laboratory. X-ray absorption has 116, too few to be a channel. Measured X-ray diffraction has 4,527 patterns, and 2,116 come from one collection of mostly unique compounds, so only 9 named materials (Al (fcc), NASICON-type solid electrolyte, PLA, clay mineral / raw clay, fired clay ceramic (pottery), hydrated cement paste, mortar or concrete, lithium garnet LLZO, martensite/bainite, zirconia) can be tested on a second source. There is no DSC or TGA curve for ABS, POM, PTFE. Real polymer blends have 317 infrared and 7 Raman spectra, so a method that separates mixtures can hardly be tested on real ones.**

The corpus holds 51,645 measured records and 36 simulated ones, from 678 sources. Counts are records, not specimens: many sources scanned one specimen several times. Every number here is computed by `agents/census.py`. Sources and licences are in `data/SOURCES.md`.

## Is there enough to learn anything?

A measurement type counts as a channel here when it has at least 200 records **and** at least 3 sources. A class counts as testable when it has 20 or more sound records and at least 5 of them come from a second source.

- **infrared**: yes, there is enough to learn from: 25,418 records from 233 sources, and 31 classes (ABS, HDPE, LDPE, PA (type not stated), PA6, PA66, PC, PE (grade not stated), PET, PLA, PMMA, POM, PP, PS, PTFE, PU, PVC, acrylic coating, calcite, cellulose, clay mineral / raw clay, epoxy, hydrated cement paste, mortar or concrete, hydroxyapatite / calcium phosphate, iron oxide, keratin (wool, hair, feather), manganese dioxide, oil paint, silicone, silk, wood) can be tested on a source left out of training. All of these can be held; SDBS, NIST WebBook, INFRA-ART, IRUG and the paid libraries can only be looked at, or used after permission.
- **infrared_near** is not a channel: 1,035 records from 2 sources. There are enough records, but with so few sources nothing can be tested on an instrument it has not seen. One source, `os_nist_textiles`, holds 86% of it. All of these can be held.
- **raman**: yes, there is enough to learn from: 9,530 records from 109 sources, and 21 classes (ABS, HDPE, LDPE, PA (type not stated), PA6, PC, PE (grade not stated), PET, PLA, PMMA, PP, PS, PTFE, PU, PVC, calcite, cellulose, diamond, hard carbon, silicate glass, silicon carbide) can be tested on a source left out of training. All of these can be held; RRUFF can be looked at but not kept until its owners answer; the Miller 2022 set (CC BY 4.0) came by hand.
- **reflectance**: yes, there is enough to learn from: 4,871 records from 6 sources, and 5 classes (HDPE, LDPE, PET, PP, PVC) can be tested on a source left out of training. All of these can be held; ECOSTRESS can only be looked at.
- **DSC/TGA, polymer**: yes, there is enough to learn from: 2,809 records from 132 sources, and 8 classes (HDPE, LDPE, PE (grade not stated), PET, PLA, PP, epoxy, silicone) can be tested on a source left out of training. All of these can be held; NETZSCH Identify / KIMW, ATHAS and the figures in papers can only be looked at.
- **DSC/TGA, metal** is not a channel: 141 records from 3 sources. One source, `dsc_al6xxx`, holds 77% of it. All of these can be held.
- **DSC/TGA, inorganic**: 326 records from 29 sources, but only 1 class (hydrated cement paste, mortar or concrete) can be tested on a second source, so it can support matching against references and not much learning. All of these can be held.
- **XRD**: yes, there is enough to learn from: 4,527 records from 310 sources, and 9 classes (Al (fcc), NASICON-type solid electrolyte, PLA, clay mineral / raw clay, fired clay ceramic (pottery), hydrated cement paste, mortar or concrete, lithium garnet LLZO, martensite/bainite, zirconia) can be tested on a source left out of training. All of these can be held; the ICDD Powder Diffraction File is sold under licence and can only be looked at where the university has it.
- **Neutron powder diffraction** is not a channel: 6 records from 1 source. All of these can be held.
- **EDS**: 1,129 records from 5 sources, but no class can be tested on a second source, so it can support matching against references and not much learning. One source, `eds_nist`, holds 87% of it. All of these can be held.
- **XRF**: 1,310 records from 3 sources, but no class can be tested on a second source, so it can support matching against references and not much learning. One source, `xrf_infraart`, holds 92% of it. All of these can be held, but INFRA-ART's deposit stays out of the public repository, as agreed.
- **XPS**: 427 records from 16 sources, but only 2 classes (Cu, MoS2) can be tested on a second source, so it can support matching against references and not much learning. All of these can be held; the NIST XPS database has line positions and not spectra, so it can only be looked at.
- **X-ray absorption (XANES and EXAFS)** is not a channel: 116 records from 7 sources. All of these can be held.
- **XRD, SIMULATED**: 36 calculated patterns; no instrument measured any of them, so they are a lookup table and not data to learn from.

Alloy matching from EDS was tested on simulated spectra only (`reports/eds_test.md`); the measured EDS spectra came later and have not been scored with it.

## Per measurement type

| measurement type | records | distinct materials | distinct specimens | instruments | sources | median records per material | mixtures | unmapped |
|---|---|---|---|---|---|---|---|---|
| infrared | 25,418 | 86 | 14,208 | 227 | 233 | 22 | 1,068 | 2,239 |
| infrared_near | 1,035 | 4 | 963 | 2 | 2 | 142 | 167 | 0 |
| raman | 9,530 | 82 | 5,915 | 122 | 109 | 8 | 204 | 590 |
| reflectance | 4,871 | 32 | 2,270 | 9 | 6 | 5 | 569 | 1,065 |
| DSC/TGA, polymer | 2,809 | 30 | 1,511 | 152 | 132 | 22 | 1,124 | 81 |
| DSC/TGA, metal | 141 | 3 | 85 | 3 | 3 | 26 | 0 | 0 |
| DSC/TGA, inorganic | 326 | 13 | 290 | 26 | 29 | 2 | 0 | 0 |
| xrd | 4,527 | 115 | 4,402 | 281 | 310 | 6 | 578 | 42 |
| neutron | 6 | 1 | 3 | 1 | 1 | 6 | 0 | 0 |
| eds | 1,129 | 26 | 377 | 8 | 5 | 6 | 0 | 0 |
| xrf | 1,310 | 12 | 1,239 | 2 | 3 | 6 | 0 | 24 |
| xps | 427 | 10 | 89 | 11 | 16 | 18 | 15 | 11 |
| xas | 116 | 8 | 80 | 7 | 7 | 2 | 0 | 7 |
| xrd, SIMULATED | 36 | 16 | 36 | 1 | 2 | 2 | 0 | 0 |

"Instruments" counts distinct instrument descriptions. Several sources do not name theirs, and each of those counts as one.

## Per material family

| family | records | distinct materials | distinct specimens | instruments | sources | median records per material | mixtures | unmapped |
|---|---|---|---|---|---|---|---|---|
| polymer | 32,559 | 31 | 15,367 | 409 | 297 | 385 | 2,963 | 0 |
| crystalline | 9,917 | 89 | 7,923 | 305 | 288 | 14 | 647 | 20 |
| unmapped | 3,523 | 0 | 2,629 | 62 | 46 | 0 | 0 | 3,523 |
| pigment or paint | 1,909 | 7 | 1,407 | 8 | 4 | 9 | 0 | 0 |
| adhesive or coating | 1,119 | 9 | 831 | 21 | 21 | 89 | 43 | 0 |
| inorganic | 1,060 | 17 | 941 | 47 | 63 | 13 | 0 | 0 |
| wood and bark | 601 | 3 | 518 | 10 | 12 | 6 | 72 | 5 |
| vegetation | 285 | 0 | 285 | 3 | 1 | 0 | 0 | 285 |
| soil or rock mixture | 206 | 4 | 150 | 3 | 1 | 11 | 0 | 150 |
| animal fibre and hide | 194 | 2 | 79 | 15 | 13 | 97 | 0 | 0 |
| carbon | 142 | 8 | 133 | 27 | 25 | 15 | 0 | 1 |
| fibre composite | 54 | 1 | 54 | 1 | 1 | 54 | 0 | 0 |
| liquid | 28 | 0 | 25 | 5 | 2 | 0 | 0 | 28 |
| reference sample | 24 | 0 | 24 | 1 | 1 | 0 | 0 | 24 |
| organic compound | 18 | 1 | 11 | 3 | 4 | 1 | 0 | 17 |
| substrate | 6 | 0 | 6 | 1 | 1 | 0 | 0 | 6 |

Measured records only.

## Ten most common classes, per measurement type

| measurement type | class: records (sources) |
|---|---|
| infrared | PP: 2,800 (26), other polymer: 2,483 (82), PS: 2,387 (22), PET: 2,305 (22), PE (grade not stated): 1,955 (24), LDPE: 1,544 (13), HDPE: 1,505 (12), other crystalline: 1,142 (12), PVC: 1,023 (18), acrylic coating: 521 (3) |
| infrared_near | cellulose: 499 (1), wood: 144 (1), other polymer: 140 (1), PA (type not stated): 85 (1) |
| raman | other crystalline: 1,208 (10), PVC: 614 (13), PS: 602 (17), PP: 601 (18), other polymer: 567 (20), PET: 559 (16), PTFE: 552 (7), PE (grade not stated): 453 (12), HDPE: 405 (10), ABS: 369 (11) |
| reflectance | other crystalline: 1,181 (2), PVC: 571 (5), PP: 311 (4), PS: 304 (3), HDPE: 227 (3), PET: 214 (5), LDPE: 206 (3), iron oxide: 59 (1), clay mineral / raw clay: 37 (1), calcite: 26 (1) |
| DSC/TGA, polymer | other polymer: 332 (41), LDPE: 232 (8), PLA: 212 (26), PMMA: 151 (2), epoxy: 124 (5), PP: 122 (13), PET: 60 (8), carbon fibre composite: 54 (1), HDPE: 53 (7), silicone: 43 (2) |
| DSC/TGA, metal | Al 6xxx alloy: 108 (1), Ni superalloy: 26 (1), low-alloy steel: 7 (1) |
| DSC/TGA, inorganic | hydrated cement paste, mortar or concrete: 284 (17), basalt fibre: 10 (1), glass fibre: 10 (1), clay mineral / raw clay: 5 (1), hard carbon: 3 (1), manganese dioxide: 3 (1), Prussian blue analogue: 2 (2), alkali-activated binder / geopolymer: 2 (1), cordierite: 2 (1), graphene oxide: 2 (1) |
| xrd | other crystalline: 2,117 (64), hydrated cement paste, mortar or concrete: 276 (25), fired clay ceramic (pottery): 243 (7), clay mineral / raw clay: 89 (11), NASICON-type solid electrolyte: 84 (4), Li-excess disordered rocksalt oxide: 76 (1), lithium garnet LLZO: 71 (2), PLA: 64 (11), martensite/bainite: 63 (3), other polymer: 56 (24) |
| neutron | layered sodium oxide: 6 (1) |
| eds | other crystalline: 628 (3), Cu: 145 (1), pigment or paint: 125 (1), silicate glass: 87 (1), zinc sulfide: 16 (1), silicon nitride: 13 (1), silicon carbide: 13 (1), alumina: 12 (1), copper oxide: 10 (1), gallium arsenide: 10 (1) |
| xrf | pigment or paint: 1,194 (2), other crystalline: 40 (1), silicate glass: 9 (1), iron oxide: 9 (1), wax or natural resin: 7 (1), calcite: 6 (1), quartz: 6 (1), graphite: 5 (1), collagen or gelatin: 3 (1), alkyd coating: 3 (1) |
| xps | MoS2: 161 (2), other crystalline: 109 (7), other polymer: 51 (2), TiO2 rutile: 26 (1), Cu: 24 (2), TiO2 (phase not stated): 12 (1), PTFE: 8 (1), oil paint: 4 (1), PVC: 4 (1), cyanoacrylate: 2 (1) |
| xas | other crystalline: 88 (6), Cu: 11 (2), TiO2 anatase: 3 (1), iron oxide: 3 (2), TiO2 rutile: 1 (1), calcite: 1 (1), cadmium oxide: 1 (1), ferrite: 1 (1) |
| xrd, SIMULATED | ferrite: 4 (1), cementite: 3 (1), Mg2Si: 3 (1), Al (fcc): 3 (1), TiO2 anatase: 3 (1), TiO2 rutile: 3 (1), quartz: 2 (1), Cu: 2 (1), talc: 2 (1), austenite: 2 (1) |

## Classes added in version 6

117 of the 123 new classes have records: 4,859 in all. 40 of them rest on a single source, so they can't be tested on another laboratory: a tool may list them but has not shown that it recognises them.

| material_label | records | sources | measurement types |
|---|---|---|---|
| hydrated cement paste, mortar or concrete | 593 | 31 | infrared, tga, xrd |
| acrylic coating | 522 | 4 | infrared, raman |
| wood | 516 | 10 | infrared, infrared_near, reflectance, tga, xrd |
| fired clay ceramic (pottery) | 271 | 7 | infrared, xrd |
| MoS2 | 205 | 16 | eds, infrared, raman, xps, xrd |
| clay mineral / raw clay | 178 | 12 | infrared, reflectance, tga, xrd |
| keratin (wool, hair, feather) | 159 | 8 | infrared, raman, tga, xrd |
| alkyd coating | 157 | 4 | infrared, raman, xrf |
| oil paint | 144 | 3 | infrared, xps |
| tape | 102 | 3 | infrared, xrd |
| pressure-sensitive adhesive | 89 | 1 | infrared |
| Li-excess disordered rocksalt oxide | 76 | 1 | xrd |
| NASICON-type solid electrolyte | 75 | 3 | raman, xrd |
| lithium garnet LLZO | 71 | 2 | xrd |
| hydroxyapatite / calcium phosphate | 65 | 13 | eds, infrared, raman, reflectance, xrd |
| silicon | 64 | 4 | eds, infrared, raman |
| EPDM | 61 | 2 | infrared, raman |
| zirconia | 61 | 6 | infrared, raman, xrd |
| natural rubber or polyisoprene | 59 | 4 | infrared, raman, tga |
| alumina | 58 | 8 | eds, infrared, raman, reflectance, xrd |
| silicon carbide | 56 | 5 | eds, raman, xrd |
| carbon fibre composite | 54 | 1 | dsc |
| zinc sulfide | 50 | 5 | eds, infrared, reflectance, xrd |
| diamond | 46 | 5 | infrared, raman |
| graphite | 38 | 8 | infrared, raman, xrd, xrf |
| hard carbon | 38 | 3 | raman, tga |
| polymer electrolyte (PEO with salt) | 37 | 2 | dsc, tga, xrd |
| tin-based chalcohalide | 36 | 1 | xrd |
| tin dioxide | 33 | 7 | infrared, raman, reflectance, xrd |
| manganese dioxide | 32 | 6 | infrared, reflectance, tga, xrd, xrf |
| TiO2 (phase not stated) | 31 | 9 | eds, raman, tga, xps, xrd |
| tricalcium silicate (alite) | 29 | 4 | raman, xrd |
| graphene oxide | 28 | 7 | infrared, raman, tga, xrd |
| copper oxide | 26 | 8 | eds, infrared, raman, reflectance, xrd |
| bioactive glass | 24 | 1 | infrared, xrd |
| graphene / few-layer graphite | 24 | 5 | infrared, raman, xrd |
| photocured acrylate | 24 | 1 | infrared, tga, xrd |
| wax or natural resin | 22 | 5 | infrared, raman, tga, xrf |
| alkali-activated binder / geopolymer | 22 | 4 | infrared, tga, xrd |
| barium titanate family | 22 | 5 | raman, xrd |
| autoclaved aerated concrete | 22 | 1 | xrd |
| nickel oxide | 22 | 3 | eds, infrared, xrd |
| lignin | 22 | 9 | infrared, raman, reflectance, tga, xrd |
| silicon nitride | 21 | 2 | eds, raman |
| tyre rubber | 20 | 4 | infrared, tga |
| ceria | 19 | 7 | raman, xrd |
| antifluorite nitride electrolyte (Li-N-S-Cl-Br) | 18 | 1 | xrd |
| Portland cement or clinker (unhydrated) | 18 | 7 | infrared, tga, xrd |
| spinel ZnFe2O4-ZnAl2O4 | 17 | 3 | infrared, xrd |
| calcium sulfoaluminate / belite cement (unhydrated) | 17 | 3 | xrd |
| titanium carbide | 16 | 2 | eds, raman |
| Si-Ge-Sn alloy | 15 | 1 | raman |
| tungsten trioxide | 15 | 5 | raman, xrd |
| MXene | 14 | 4 | infrared, raman, xrd |
| cordierite | 14 | 4 | infrared, raman, tga, xrd |
| calcined clay / metakaolin | 14 | 4 | infrared, xrd |
| kesterite / chalcopyrite absorber | 14 | 3 | raman, xrd |
| lime mortar or paste | 13 | 1 | xrd |
| ultra-high-temperature boride ceramic | 13 | 3 | eds, xrd |
| zinc oxide | 12 | 9 | infrared, raman, xrd |
| germanium | 12 | 4 | eds, raman, xrd |
| basalt fibre | 12 | 1 | infrared, tga |
| layered lithium oxide (LiCoO2, NMC, NCA) | 11 | 3 | infrared, xrd |
| glass fibre | 11 | 1 | tga, xrd |
| tin sulfide / selenide | 11 | 2 | eds, xrd |
| gallium arsenide | 11 | 2 | eds, xrd |
| indium oxide | 11 | 4 | raman, xrd |
| hemicellulose | 10 | 2 | infrared, raman, tga, xrd |
| layered sodium oxide | 10 | 1 | neutron, xrd |
| MAX phase carbide | 10 | 4 | infrared, raman, xrd |
| boron nitride | 9 | 4 | eds, infrared, raman, xrd |
| nitrocellulose | 9 | 1 | infrared |
| molybdenum trioxide | 9 | 2 | raman, xrd |
| strontium titanate | 9 | 3 | eds, xrd |
| SBR | 8 | 4 | infrared, raman, reflectance |
| silicon oxynitride Si2N2O | 8 | 1 | raman |
| fly ash | 8 | 5 | infrared, xrd |
| zirconium carbide | 7 | 1 | raman, xrd |
| vanadium pentoxide | 7 | 1 | xrd |
| collagen or gelatin | 7 | 4 | infrared, xrf |
| Li-Mn spinel LiMn2O4 | 7 | 2 | raman, xrd |
| antimony selenide | 7 | 1 | xrd |
| cadmium sulfide | 7 | 3 | eds, infrared, xrd |
| fluorinated carbon | 6 | 1 | raman, xrd |
| asbestos cement | 6 | 1 | infrared, xrd |
| silver indium sulfide | 6 | 1 | xrd |
| plant husk or coir | 6 | 2 | infrared, tga |
| bismuth vanadate | 5 | 2 | xrd |
| SiOC | 5 | 1 | xrd |
| Prussian blue analogue | 5 | 3 | tga, xrd |
| lithium niobate | 5 | 1 | xrd |
| garnet YAG | 5 | 2 | xrd |
| calcium silicate hydrate (C-S-H) | 5 | 1 | xrd |
| mullite | 4 | 2 | xrd |
| polyether block amide | 4 | 1 | infrared |
| C/SiC composite | 4 | 1 | xrd |
| MoSe2 | 4 | 3 | raman, xrd |
| blast furnace or steel slag | 4 | 2 | xrd |
| diamond-like / amorphous carbon coating | 4 | 1 | raman |
| battery salt | 4 | 2 | infrared, raman, xrd |
| lithium titanate Li4Ti5O12 | 4 | 2 | xrd |
| rare-earth zirconate | 4 | 1 | xrd |
| WS2 | 3 | 2 | raman |
| WSe2 | 2 | 1 | raman |
| iron phosphate FePO4 | 2 | 1 | xrd |
| cadmium oxide | 2 | 2 | xas, xrd |
| bamboo | 2 | 1 | infrared, raman |
| carbon black | 2 | 2 | infrared, xrd |
| cyanoacrylate | 2 | 1 | xps |
| niobium diselenide family | 2 | 1 | xrd |
| biochar | 1 | 1 | xrd |
| ReS2 | 1 | 1 | raman |
| NBR | 1 | 1 | raman |
| carbon nitride | 1 | 1 | xrd |
| lithium iron phosphate LiFePO4 | 1 | 1 | xrd |
| molybdenum disilicide | 1 | 1 | tga |
| rare-earth niobate | 1 | 1 | xrd |

No record yet: barium ferrite perovskite, black phosphorus, glass fibre composite, leather, natural fibre composite, silica fume.

## Real mixtures

3,725 measured records are of real mixtures, on 2,713 specimens. By kind:

| mixture_kind | measurement_type | records | specimens | sources |
|---|---|---|---|---|
| filled_polymer | dsc | 582 | 249 | 23 |
| filled_polymer | dsc_isothermal | 13 | 5 | 2 |
| filled_polymer | dsc_oxidation | 6 | 6 | 1 |
| filled_polymer | infrared | 681 | 640 | 28 |
| filled_polymer | raman | 6 | 4 | 1 |
| filled_polymer | tga | 97 | 90 | 19 |
| filled_polymer | xrd | 100 | 76 | 16 |
| layered | infrared | 66 | 66 | 2 |
| layered | xps | 15 | 15 | 1 |
| mineral_mixture | infrared | 4 | 4 | 1 |
| mineral_mixture | raman | 197 | 197 | 1 |
| mineral_mixture | xrd | 444 | 444 | 1 |
| phase_mixture | xrd | 2 | 2 | 1 |
| plastic_in_substrate | reflectance | 569 | 304 | 2 |
| polymer_blend | dsc | 359 | 209 | 22 |
| polymer_blend | infrared | 317 | 307 | 17 |
| polymer_blend | raman | 1 | 1 | 1 |
| polymer_blend | tga | 67 | 65 | 11 |
| polymer_blend | xrd | 32 | 32 | 8 |
| textile_blend | infrared_near | 167 | 167 | 1 |

For separating phases in a spectrum, the ones that matter are blends and filled polymers in infrared (998), Raman (7) and diffraction (132). The near-infrared textile blends name their fibres but not the percentages. The plastic-in-soil and plastic-on-sediment spectra are reflectance and give the plastic's share. The PA6/PA66 set has 45 mixture curves with known composition, all DSC, none of them a spectrum.

## Thermal analysis

**Raw polymer DSC curves that may be held: 2,353** (2,253 temperature scans, 23 isothermal, 77 oxidation runs), from 105 deposits and 1210 specimens. A curve is one heating or cooling ramp, so one run can give several. TGA adds 456 curves from 58 sources, and metals 141 DSC or DTA curves. The largest class is other polymer, and 130 of the scans come from one LLDPE study (LLDPE is counted under LDPE).

What ASTM D3418 and ISO 11357 ask to be reported, and how often the sources say it:

| condition | curves that state it | share |
|---|---|---|
| heating_rate_K_min | 1,113 | 49 % |
| cooling_rate_K_min | 523 | 23 % |
| sample_mass_mg | 505 | 22 % |
| atmosphere | 369 | 16 % |
| gas_flow_ml_min | 76 | 3 % |
| pan_type | 363 | 16 % |
| segment | 2,233 | 99 % |
| read_from_heat | 1,223 | 54 % |
| tg_convention | 0 | 0 % |
| exotherm_direction | 1,112 | 49 % |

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
| HDPE | 1,505 | 405 | 50 | 3 | 2 |
| LDPE | 1,544 | 355 | 157 | 4 | 1 |
| PP | 2,800 | 601 | 104 | 18 | 8 |
| PS | 2,387 | 602 | 18 | 6 | 2 |
| PET | 2,305 | 559 | 59 | 1 | 0 |
| PVC | 1,023 | 614 | 13 | 12 | 2 |
| PMMA | 177 | 286 | 73 | 78 | 0 |
| PC | 162 | 347 | 32 | 0 | 0 |
| ABS | 442 | 369 | 0 | 0 | 0 |
| PA6 | 116 | 23 | 5 | 2 | 0 |
| PA66 | 83 | 11 | 2 | 1 | 0 |
| POM | 88 | 25 | 0 | 0 | 4 |
| PTFE | 120 | 552 | 0 | 0 | 0 |
| PU | 304 | 65 | 6 | 8 | 2 |
| PLA | 254 | 322 | 192 | 17 | 64 |
| epoxy | 60 | 12 | 114 | 3 | 1 |
| silicone | 51 | 26 | 36 | 7 | 0 |
| cellulose | 316 | 293 | 2 | 9 | 11 |

Neat materials only; blends and filled polymers are under Real mixtures. No dsc record for ABS, POM, PTFE. No tga record for PC, ABS, POM, PTFE. No xrd record for PET, PMMA, PC, ABS, PA6, PA66, PTFE, silicone.

## State of the specimen

How many measured records say what state the specimen was in. A blank means the source does not say; nothing was filled in by assumption. For DSC and TGA the temperature is the axis, so `temperature_C` is left empty.

| measurement type | records | phase | form | solvent | temperature_C | preparation | paper |
|---|---|---|---|---|---|---|---|
| DSC/TGA, inorganic | 326 | 0 | 136 | 0 | 0 | 0 | 16 |
| DSC/TGA, metal | 141 | 0 | 0 | 0 | 0 | 0 | 26 |
| DSC/TGA, polymer | 2,809 | 214 | 1,248 | 5 | 0 | 1,571 | 865 |
| eds | 1,129 | 0 | 127 | 0 | 0 | 0 | 0 |
| infrared | 25,418 | 1,462 | 6,718 | 6 | 39 | 2,628 | 3,479 |
| infrared_near | 1,035 | 0 | 144 | 0 | 0 | 0 | 0 |
| neutron | 6 | 0 | 6 | 0 | 0 | 0 | 0 |
| raman | 9,530 | 1,551 | 3,779 | 0 | 261 | 408 | 5,118 |
| reflectance | 4,871 | 1,316 | 27 | 0 | 0 | 0 | 365 |
| xas | 116 | 0 | 58 | 0 | 61 | 0 | 0 |
| xps | 427 | 0 | 21 | 0 | 0 | 0 | 0 |
| xrd | 4,527 | 2,822 | 3,932 | 0 | 0 | 433 | 329 |
| xrf | 1,310 | 0 | 1,202 | 0 | 0 | 0 | 0 |

10,198 records are tied to a paper (243 papers). All records of one paper stay on the same side of a split.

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
- `os_adamopoulou`: 346 of 798 spectra have a wavenumber axis about 2.3 % too low, so the CH2 band sits near 2,850 instead of 2,916 cm-1. They stay in the corpus with a flag, uncorrected, and are out of the splits.
- 41 diffraction patterns of the inorganic sources state no wavelength. They stay in the corpus with a flag and are not used in the splits.
- The Cowger and Primpke part of Open Specy holds the same specimens as `ftir_platereader`. It was left out, or 4,606 spectra would have counted twice.
- `ftir_filter` was measured on particles lying on a filter, and the filter's own bands (1646, 1280 and 836 cm-1, those of cellulose nitrate) are stronger than the particle's. `ftir_platereader` has 288 spectra that hit the detector limit.
- `ftir_agri` (356 spectra) lists its materials but not which file is which, so all of it is unmapped. `ftir_rusanda` labels come from a library search and are not used as truth.
- The spectra taken through Open Specy (`os_*`) sit on a 6 cm-1 grid, coarser than the instruments measured.
- 1,861 records were rejected on reading as exact copies, constant signals or unreadable names, each listed in `reports/exact_duplicates.csv`.

## What is missing and how to get it

- **Standards** (ISO 11357-1:2023, ASTM D3418, ASTM E1252): sold only, and not needed. They describe how to measure and hold no spectra.
- **RRUFF, and INFRA-ART's infrared and Raman spectra**: waiting for permission. **IRUG**: downloads need 10 accepted spectra of your own, and its terms rule out use on another website.
- **EDS from a second laboratory, diffraction of metals, X-ray absorption, DSC of ceramics and semiconductors, and DSC or TGA of the plastics with no curve above**: the department's own instruments would fill these fastest.

## Vocabulary

1,888 source labels (4,059 records) fit no class. All of them are in `reports/unmapped_labels.csv`; the largest groups are listed here, and nothing was guessed.

| source_id | labels | records | examples |
|---|---|---|---|
| usgs_splib07 | 953 | 1,059 | Alunite0.5+Kaol_KGa-1_AMX3; Alunite_NH4+Jaro_NMNH145596A; Chabazite+Thom+Wair_HS193.3B; ClinozoisiteEpidote_HS299.2B |
| ftir_platereader | 37 | 812 | not stated; paint; Other Plastic; Plastic |
| ftir_agri | 1 | 356 | not stated (file cannot be linked to its library match) |
| weddell | 40 | 338 | styrene_butyl_methacrylate; algae_fucus_serratus; crangon _chitin_exuvie; amber |
| raman_aspex | 80 | 295 | rotiprotect Latex Handschuh weiss; PKSD 82 poly(vinyl stearate) powder; Honigwachs weiss Drohnen; Honigwachs ausgebrütet hellbraun |
| mnhn | 198 | 218 | Amber (Totolapa - Mexico, Miocene); Iron Formation; Amber (Ethiopia, Cenozoic); Amber (Oise-France, Lower Eocene) |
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
| infrared | grouped | 0.553 | 0.409 | 33 | 4,840 | report |
| infrared | random | 0.962 | 0.806 | 60 | 3,880 | LEAKED BASELINE, for comparison only |
| raman | grouped | 0.77 | 0.659 | 25 | 1,615 | report |
| raman | random | 0.948 | 0.748 | 47 | 1,237 | LEAKED BASELINE, for comparison only |
| reflectance | grouped | 0.714 | 0.662 | 6 | 42 | report |
| reflectance | random | 0.969 | 0.855 | 19 | 383 | LEAKED BASELINE, for comparison only |
| DSC/TGA, polymer | grouped | 0.39 | 0.296 | 12 | 236 | report |
| DSC/TGA, polymer | random | 0.804 | 0.787 | 20 | 331 | LEAKED BASELINE, for comparison only |
| DSC/TGA, inorganic | grouped | 0.829 | 0.425 | 2 | 41 | report |
| DSC/TGA, inorganic | random | 0.958 | 0.533 | 5 | 71 | LEAKED BASELINE, for comparison only |
| xrd | grouped | 0.288 | 0.295 | 35 | 313 | report |
| xrd | random | 0.807 | 0.619 | 68 | 347 | LEAKED BASELINE, for comparison only |

The infrared drop is partly one source: `ftir_filter` scores 9%, and the other test sources together 72%. Small test sets for reflectance and DSC make those two scores rough. The diffraction score rests on a few dozen test patterns, so it is rough too. "Other crystalline" is never scored, because it pools unrelated minerals. Near-infrared has one source and no grouped split. EDS, XRF, XPS and X-ray absorption have too few named materials shared between sources to score. Sources that versions 1 and 2 already had keep the part they had, and `new_source` marks the ones added since, so scores before and after can be compared. Class balance is in `splits/balance.csv`.

## Method

Each source was profiled before it was counted (`agents/eda.py`, `reports/eda_summary.csv`), following the bounded, read-only, no-silent-deletion rules of the exploratory-data-analysis skill. The skill's own scripts were not installed here, so the profile code is this project's. Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026). Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. https://doi.org/10.48550/arXiv.2609.00065 (cited as the skill gives it; arXiv was not reachable to check).
