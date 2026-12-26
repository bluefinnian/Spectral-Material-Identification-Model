# Data census

**No measurement type is empty any more, but two are thin in ways the counts hide. EDS has 1,129 spectra, 87% of them from one laboratory. X-ray absorption has 116, too few to be a channel. Measured X-ray diffraction has 4,593 patterns, and 2,116 come from one collection of mostly unique compounds, so only 10 named materials (Al (fcc), NASICON-type solid electrolyte, PLA, cellulose, clay mineral / raw clay, fired clay ceramic (pottery), hydrated cement paste, mortar or concrete, lithium garnet LLZO, martensite/bainite, zirconia) can be tested on a second source. There is no DSC or TGA curve for ABS, POM, PTFE. Real polymer blends have 321 infrared and 7 Raman spectra, so a method that separates mixtures can hardly be tested on real ones.**

The corpus holds 53,575 measured records and 36 simulated ones, from 719 sources. Counts are records, not specimens: many sources scanned one specimen several times. Every number here is computed by `agents/census.py`. Sources and licences are in `data/SOURCES.md`.

## Is there enough to learn anything?

A measurement type counts as a channel here when it has at least 200 records **and** at least 3 sources. A class counts as testable when it has 20 or more sound records and at least 5 of them come from a second source.

- **infrared**: yes, there is enough to learn from: 25,889 records from 255 sources, and 33 classes (ABS, HDPE, LDPE, PA (type not stated), PA6, PA66, PC, PE (grade not stated), PET, PLA, PMMA, POM, PP, PS, PTFE, PU, PVC, acrylic coating, calcite, cellulose, clay mineral / raw clay, collagen or gelatin, epoxy, hydrated cement paste, mortar or concrete, hydroxyapatite / calcium phosphate, iron oxide, keratin (wool, hair, feather), lignin, manganese dioxide, oil paint, silicone, silk, wood) can be tested on a source left out of training. All of these can be held; SDBS, NIST WebBook, INFRA-ART, IRUG and the paid libraries can only be looked at, or used after permission.
- **infrared_near**: 2,191 records from 9 sources, but only 2 classes (cellulose, wood) can be tested on a second source, so it can support matching against references and not much learning. All of these can be held.
- **raman**: yes, there is enough to learn from: 9,555 records from 110 sources, and 21 classes (ABS, HDPE, LDPE, PA (type not stated), PA6, PC, PE (grade not stated), PET, PLA, PMMA, PP, PS, PTFE, PU, PVC, calcite, cellulose, diamond, hard carbon, silicate glass, silicon carbide) can be tested on a source left out of training. All of these can be held; RRUFF can be looked at but not kept until its owners answer; the Miller 2022 set (CC BY 4.0) came by hand.
- **reflectance**: yes, there is enough to learn from: 4,871 records from 6 sources, and 5 classes (HDPE, LDPE, PET, PP, PVC) can be tested on a source left out of training. All of these can be held; ECOSTRESS can only be looked at.
- **DSC/TGA, polymer**: yes, there is enough to learn from: 3,016 records from 145 sources, and 10 classes (HDPE, LDPE, PE (grade not stated), PET, PLA, PP, cellulose, collagen or gelatin, epoxy, silicone) can be tested on a source left out of training. All of these can be held; NETZSCH Identify / KIMW, ATHAS and the figures in papers can only be looked at.
- **DSC/TGA, metal** is not a channel: 141 records from 3 sources. One source, `dsc_al6xxx`, holds 77% of it. All of these can be held.
- **DSC/TGA, inorganic**: 326 records from 29 sources, but only 1 class (hydrated cement paste, mortar or concrete) can be tested on a second source, so it can support matching against references and not much learning. All of these can be held.
- **XRD**: yes, there is enough to learn from: 4,593 records from 321 sources, and 10 classes (Al (fcc), NASICON-type solid electrolyte, PLA, cellulose, clay mineral / raw clay, fired clay ceramic (pottery), hydrated cement paste, mortar or concrete, lithium garnet LLZO, martensite/bainite, zirconia) can be tested on a source left out of training. All of these can be held; the ICDD Powder Diffraction File is sold under licence and can only be looked at where the university has it.
- **Neutron powder diffraction** is not a channel: 6 records from 1 source. All of these can be held.
- **EDS**: 1,129 records from 5 sources, but no class can be tested on a second source, so it can support matching against references and not much learning. One source, `eds_nist`, holds 87% of it. All of these can be held.
- **XRF**: 1,310 records from 3 sources, but no class can be tested on a second source, so it can support matching against references and not much learning. One source, `xrf_infraart`, holds 92% of it. All of these can be held, but INFRA-ART's deposit stays out of the public repository, as agreed.
- **XPS**: 432 records from 18 sources, but only 2 classes (Cu, MoS2) can be tested on a second source, so it can support matching against references and not much learning. All of these can be held; the NIST XPS database has line positions and not spectra, so it can only be looked at.
- **X-ray absorption (XANES and EXAFS)** is not a channel: 116 records from 7 sources. All of these can be held.
- **XRD, SIMULATED**: 36 calculated patterns; no instrument measured any of them, so they are a lookup table and not data to learn from.

Alloy matching from EDS was tested on simulated spectra only (`reports/eds_test.md`); the measured EDS spectra came later and have not been scored with it.

## Per measurement type

| measurement type | records | distinct materials | distinct specimens | instruments | sources | median records per material | mixtures | unmapped |
|---|---|---|---|---|---|---|---|---|
| infrared | 25,889 | 88 | 14,500 | 233 | 255 | 23 | 1,104 | 2,239 |
| infrared_near | 2,191 | 5 | 2,119 | 8 | 9 | 140 | 225 | 0 |
| raman | 9,555 | 83 | 5,940 | 123 | 110 | 8 | 204 | 590 |
| reflectance | 4,871 | 32 | 2,270 | 9 | 6 | 5 | 569 | 1,065 |
| DSC/TGA, polymer | 3,016 | 32 | 1,635 | 158 | 145 | 25 | 1,175 | 85 |
| DSC/TGA, metal | 141 | 3 | 85 | 3 | 3 | 26 | 0 | 0 |
| DSC/TGA, inorganic | 326 | 13 | 290 | 26 | 29 | 2 | 0 | 0 |
| xrd | 4,593 | 118 | 4,468 | 284 | 321 | 6 | 601 | 42 |
| neutron | 6 | 1 | 3 | 1 | 1 | 6 | 0 | 0 |
| eds | 1,129 | 26 | 377 | 8 | 5 | 6 | 0 | 0 |
| xrf | 1,310 | 12 | 1,239 | 2 | 3 | 6 | 0 | 24 |
| xps | 432 | 12 | 94 | 11 | 18 | 10 | 16 | 11 |
| xas | 116 | 8 | 80 | 7 | 7 | 2 | 0 | 7 |
| xrd, SIMULATED | 36 | 16 | 36 | 1 | 2 | 2 | 0 | 0 |

"Instruments" counts distinct instrument descriptions. Several sources do not name theirs, and each of those counts as one.

## Per material family

| family | records | distinct materials | distinct specimens | instruments | sources | median records per material | mixtures | unmapped |
|---|---|---|---|---|---|---|---|---|
| polymer | 32,807 | 31 | 15,585 | 414 | 315 | 385 | 3,060 | 0 |
| crystalline | 9,926 | 89 | 7,932 | 306 | 289 | 14 | 647 | 20 |
| unmapped | 3,527 | 0 | 2,631 | 63 | 47 | 0 | 0 | 3,527 |
| wood and bark | 2,094 | 3 | 1,817 | 22 | 25 | 19 | 136 | 5 |
| pigment or paint | 1,909 | 7 | 1,407 | 8 | 4 | 9 | 0 | 0 |
| adhesive or coating | 1,120 | 9 | 832 | 22 | 22 | 89 | 43 | 0 |
| inorganic | 1,060 | 17 | 941 | 47 | 63 | 13 | 0 | 0 |
| animal fibre and hide | 328 | 3 | 139 | 24 | 21 | 92 | 0 | 0 |
| vegetation | 285 | 0 | 285 | 3 | 1 | 0 | 0 | 285 |
| soil or rock mixture | 206 | 4 | 150 | 3 | 1 | 11 | 0 | 150 |
| carbon | 142 | 8 | 133 | 27 | 25 | 15 | 0 | 1 |
| fibre composite | 95 | 3 | 77 | 3 | 3 | 31 | 8 | 0 |
| liquid | 28 | 0 | 25 | 5 | 2 | 0 | 0 | 28 |
| reference sample | 24 | 0 | 24 | 1 | 1 | 0 | 0 | 24 |
| organic compound | 18 | 1 | 11 | 3 | 4 | 1 | 0 | 17 |
| substrate | 6 | 0 | 6 | 1 | 1 | 0 | 0 | 6 |

Measured records only.

## Ten most common classes, per measurement type

| measurement type | class: records (sources) |
|---|---|
| infrared | PP: 2,800 (26), other polymer: 2,484 (83), PS: 2,387 (22), PET: 2,305 (22), PE (grade not stated): 1,955 (24), LDPE: 1,544 (13), HDPE: 1,505 (12), other crystalline: 1,142 (12), PVC: 1,023 (18), wood: 706 (11) |
| infrared_near | wood: 1,178 (6), cellulose: 555 (3), other polymer: 140 (1), PA (type not stated): 85 (1), PET: 8 (1) |
| raman | other crystalline: 1,208 (10), PVC: 614 (13), PS: 602 (17), PP: 601 (18), other polymer: 567 (20), PET: 559 (16), PTFE: 552 (7), PE (grade not stated): 453 (12), HDPE: 405 (10), ABS: 369 (11) |
| reflectance | other crystalline: 1,181 (2), PVC: 571 (5), PP: 311 (4), PS: 304 (3), HDPE: 227 (3), PET: 214 (5), LDPE: 206 (3), iron oxide: 59 (1), clay mineral / raw clay: 37 (1), calcite: 26 (1) |
| DSC/TGA, polymer | other polymer: 332 (41), LDPE: 233 (9), PLA: 212 (26), PMMA: 151 (2), epoxy: 125 (6), PP: 123 (14), collagen or gelatin: 64 (2), PET: 61 (9), carbon fibre composite: 54 (1), HDPE: 54 (8) |
| DSC/TGA, metal | Al 6xxx alloy: 108 (1), Ni superalloy: 26 (1), low-alloy steel: 7 (1) |
| DSC/TGA, inorganic | hydrated cement paste, mortar or concrete: 284 (17), basalt fibre: 10 (1), glass fibre: 10 (1), clay mineral / raw clay: 5 (1), hard carbon: 3 (1), manganese dioxide: 3 (1), Prussian blue analogue: 2 (2), alkali-activated binder / geopolymer: 2 (1), cordierite: 2 (1), graphene oxide: 2 (1) |
| xrd | other crystalline: 2,124 (65), hydrated cement paste, mortar or concrete: 276 (25), fired clay ceramic (pottery): 243 (7), clay mineral / raw clay: 89 (11), NASICON-type solid electrolyte: 84 (4), Li-excess disordered rocksalt oxide: 76 (1), lithium garnet LLZO: 71 (2), PLA: 64 (11), martensite/bainite: 63 (3), other polymer: 56 (24) |
| neutron | layered sodium oxide: 6 (1) |
| eds | other crystalline: 628 (3), Cu: 145 (1), pigment or paint: 125 (1), silicate glass: 87 (1), zinc sulfide: 16 (1), silicon nitride: 13 (1), silicon carbide: 13 (1), alumina: 12 (1), copper oxide: 10 (1), gallium arsenide: 10 (1) |
| xrf | pigment or paint: 1,194 (2), other crystalline: 40 (1), silicate glass: 9 (1), iron oxide: 9 (1), wax or natural resin: 7 (1), calcite: 6 (1), quartz: 6 (1), graphite: 5 (1), collagen or gelatin: 3 (1), alkyd coating: 3 (1) |
| xps | MoS2: 161 (2), other crystalline: 109 (7), other polymer: 51 (2), TiO2 rutile: 26 (1), Cu: 24 (2), TiO2 (phase not stated): 12 (1), PTFE: 8 (1), oil paint: 4 (1), PVC: 4 (1), cellulose: 3 (1) |
| xas | other crystalline: 88 (6), Cu: 11 (2), TiO2 anatase: 3 (1), iron oxide: 3 (2), TiO2 rutile: 1 (1), calcite: 1 (1), cadmium oxide: 1 (1), ferrite: 1 (1) |
| xrd, SIMULATED | ferrite: 4 (1), cementite: 3 (1), Mg2Si: 3 (1), Al (fcc): 3 (1), TiO2 anatase: 3 (1), TiO2 rutile: 3 (1), quartz: 2 (1), Cu: 2 (1), talc: 2 (1), austenite: 2 (1) |

## Classes added in version 6

120 of the 123 new classes have records: 6,477 in all. 41 of them rest on a single source, so they can't be tested on another laboratory: a tool may list them but has not shown that it recognises them.

| material_label | records | sources | measurement types |
|---|---|---|---|
| wood | 1,928 | 20 | dsc, infrared, infrared_near, raman, reflectance, tga, xrd |
| hydrated cement paste, mortar or concrete | 593 | 31 | infrared, tga, xrd |
| acrylic coating | 522 | 4 | infrared, raman |
| fired clay ceramic (pottery) | 271 | 7 | infrared, xrd |
| MoS2 | 205 | 16 | eds, infrared, raman, xps, xrd |
| keratin (wool, hair, feather) | 199 | 10 | dsc, infrared, raman, tga, xrd |
| clay mineral / raw clay | 178 | 12 | infrared, reflectance, tga, xrd |
| alkyd coating | 157 | 4 | infrared, raman, xrf |
| oil paint | 144 | 3 | infrared, xps |
| tape | 102 | 3 | infrared, xrd |
| collagen or gelatin | 92 | 8 | dsc, infrared, tga, xrf |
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
| lignin | 43 | 13 | dsc, infrared, raman, reflectance, tga, xrd |
| graphite | 38 | 8 | infrared, raman, xrd, xrf |
| hard carbon | 38 | 3 | raman, tga |
| polymer electrolyte (PEO with salt) | 37 | 2 | dsc, tga, xrd |
| tin-based chalcohalide | 36 | 1 | xrd |
| tin dioxide | 33 | 7 | infrared, raman, reflectance, xrd |
| manganese dioxide | 32 | 6 | infrared, reflectance, tga, xrd, xrf |
| TiO2 (phase not stated) | 31 | 9 | eds, raman, tga, xps, xrd |
| glass fibre composite | 31 | 1 | dsc, tga |
| tricalcium silicate (alite) | 29 | 4 | raman, xrd |
| graphene oxide | 28 | 7 | infrared, raman, tga, xrd |
| copper oxide | 26 | 8 | eds, infrared, raman, reflectance, xrd |
| photocured acrylate | 24 | 1 | infrared, tga, xrd |
| bioactive glass | 24 | 1 | infrared, xrd |
| graphene / few-layer graphite | 24 | 5 | infrared, raman, xrd |
| wax or natural resin | 23 | 6 | infrared, raman, tga, xrf |
| barium titanate family | 22 | 5 | raman, xrd |
| autoclaved aerated concrete | 22 | 1 | xrd |
| alkali-activated binder / geopolymer | 22 | 4 | infrared, tga, xrd |
| nickel oxide | 22 | 3 | eds, infrared, xrd |
| silicon nitride | 21 | 2 | eds, raman |
| tyre rubber | 20 | 4 | infrared, tga |
| ceria | 19 | 7 | raman, xrd |
| bamboo | 19 | 3 | infrared, raman, xps, xrd |
| Portland cement or clinker (unhydrated) | 18 | 7 | infrared, tga, xrd |
| antifluorite nitride electrolyte (Li-N-S-Cl-Br) | 18 | 1 | xrd |
| spinel ZnFe2O4-ZnAl2O4 | 17 | 3 | infrared, xrd |
| calcium sulfoaluminate / belite cement (unhydrated) | 17 | 3 | xrd |
| titanium carbide | 16 | 2 | eds, raman |
| tungsten trioxide | 15 | 5 | raman, xrd |
| Si-Ge-Sn alloy | 15 | 1 | raman |
| kesterite / chalcopyrite absorber | 14 | 3 | raman, xrd |
| MXene | 14 | 4 | infrared, raman, xrd |
| cordierite | 14 | 4 | infrared, raman, tga, xrd |
| calcined clay / metakaolin | 14 | 4 | infrared, xrd |
| ultra-high-temperature boride ceramic | 13 | 3 | eds, xrd |
| lime mortar or paste | 13 | 1 | xrd |
| zinc oxide | 12 | 9 | infrared, raman, xrd |
| germanium | 12 | 4 | eds, raman, xrd |
| basalt fibre | 12 | 1 | infrared, tga |
| tin sulfide / selenide | 11 | 2 | eds, xrd |
| layered lithium oxide (LiCoO2, NMC, NCA) | 11 | 3 | infrared, xrd |
| gallium arsenide | 11 | 2 | eds, xrd |
| indium oxide | 11 | 4 | raman, xrd |
| glass fibre | 11 | 1 | tga, xrd |
| layered sodium oxide | 10 | 1 | neutron, xrd |
| hemicellulose | 10 | 2 | infrared, raman, tga, xrd |
| MAX phase carbide | 10 | 4 | infrared, raman, xrd |
| boron nitride | 9 | 4 | eds, infrared, raman, xrd |
| nitrocellulose | 9 | 1 | infrared |
| leather | 9 | 2 | infrared, xrd |
| strontium titanate | 9 | 3 | eds, xrd |
| molybdenum trioxide | 9 | 2 | raman, xrd |
| fly ash | 8 | 5 | infrared, xrd |
| SBR | 8 | 4 | infrared, raman, reflectance |
| silicon oxynitride Si2N2O | 8 | 1 | raman |
| zirconium carbide | 7 | 1 | raman, xrd |
| Li-Mn spinel LiMn2O4 | 7 | 2 | raman, xrd |
| vanadium pentoxide | 7 | 1 | xrd |
| cadmium sulfide | 7 | 3 | eds, infrared, xrd |
| antimony selenide | 7 | 1 | xrd |
| fluorinated carbon | 6 | 1 | raman, xrd |
| asbestos cement | 6 | 1 | infrared, xrd |
| silver indium sulfide | 6 | 1 | xrd |
| plant husk or coir | 6 | 2 | infrared, tga |
| Prussian blue analogue | 5 | 3 | tga, xrd |
| SiOC | 5 | 1 | xrd |
| garnet YAG | 5 | 2 | xrd |
| lithium niobate | 5 | 1 | xrd |
| calcium silicate hydrate (C-S-H) | 5 | 1 | xrd |
| bismuth vanadate | 5 | 2 | xrd |
| rare-earth zirconate | 4 | 1 | xrd |
| blast furnace or steel slag | 4 | 2 | xrd |
| MoSe2 | 4 | 3 | raman, xrd |
| C/SiC composite | 4 | 1 | xrd |
| battery salt | 4 | 2 | infrared, raman, xrd |
| diamond-like / amorphous carbon coating | 4 | 1 | raman |
| mullite | 4 | 2 | xrd |
| lithium titanate Li4Ti5O12 | 4 | 2 | xrd |
| polyether block amide | 4 | 1 | infrared |
| WS2 | 3 | 2 | raman |
| iron phosphate FePO4 | 2 | 1 | xrd |
| niobium diselenide family | 2 | 1 | xrd |
| cadmium oxide | 2 | 2 | xas, xrd |
| WSe2 | 2 | 1 | raman |
| carbon black | 2 | 2 | infrared, xrd |
| cyanoacrylate | 2 | 1 | xps |
| natural fibre composite | 2 | 1 | infrared |
| biochar | 1 | 1 | xrd |
| ReS2 | 1 | 1 | raman |
| NBR | 1 | 1 | raman |
| carbon nitride | 1 | 1 | xrd |
| lithium iron phosphate LiFePO4 | 1 | 1 | xrd |
| molybdenum disilicide | 1 | 1 | tga |
| rare-earth niobate | 1 | 1 | xrd |

No record yet: barium ferrite perovskite, black phosphorus, silica fume.

## Real mixtures

3,894 measured records are of real mixtures, on 2,868 specimens. By kind:

| mixture_kind | measurement_type | records | specimens | sources |
|---|---|---|---|---|
| filled_polymer | dsc | 603 | 270 | 25 |
| filled_polymer | dsc_isothermal | 13 | 5 | 2 |
| filled_polymer | dsc_oxidation | 6 | 6 | 1 |
| filled_polymer | infrared | 701 | 660 | 30 |
| filled_polymer | raman | 6 | 4 | 1 |
| filled_polymer | tga | 118 | 111 | 21 |
| filled_polymer | xrd | 104 | 80 | 17 |
| layered | infrared | 78 | 78 | 4 |
| layered | xps | 16 | 16 | 2 |
| layered | xrd | 1 | 1 | 1 |
| mineral_mixture | infrared | 4 | 4 | 1 |
| mineral_mixture | raman | 197 | 197 | 1 |
| mineral_mixture | xrd | 444 | 444 | 1 |
| phase_mixture | xrd | 2 | 2 | 1 |
| plastic_in_substrate | reflectance | 569 | 304 | 2 |
| polymer_blend | dsc | 359 | 209 | 22 |
| polymer_blend | infrared | 321 | 311 | 18 |
| polymer_blend | raman | 1 | 1 | 1 |
| polymer_blend | tga | 76 | 74 | 13 |
| polymer_blend | xrd | 49 | 49 | 10 |
| textile_blend | infrared_near | 225 | 225 | 2 |
| textile_blend | xrd | 1 | 1 | 1 |

For separating phases in a spectrum, the ones that matter are blends and filled polymers in infrared (1,022), Raman (7) and diffraction (153). The near-infrared textile blends name their fibres but not the percentages. The plastic-in-soil and plastic-on-sediment spectra are reflectance and give the plastic's share. The PA6/PA66 set has 45 mixture curves with known composition, all DSC, none of them a spectrum.

## Thermal analysis

**Raw polymer DSC curves that may be held: 2,462** (2,362 temperature scans, 23 isothermal, 77 oxidation runs), from 112 deposits and 1275 specimens. A curve is one heating or cooling ramp, so one run can give several. TGA adds 554 curves from 70 sources, and metals 141 DSC or DTA curves. The largest class is other polymer, and 130 of the scans come from one LLDPE study (LLDPE is counted under LDPE).

What ASTM D3418 and ISO 11357 ask to be reported, and how often the sources say it:

| condition | curves that state it | share |
|---|---|---|
| heating_rate_K_min | 1,181 | 50 % |
| cooling_rate_K_min | 545 | 23 % |
| sample_mass_mg | 593 | 25 % |
| atmosphere | 387 | 16 % |
| gas_flow_ml_min | 76 | 3 % |
| pan_type | 363 | 15 % |
| segment | 2,342 | 99 % |
| read_from_heat | 1,223 | 52 % |
| tg_convention | 0 | 0 % |
| exotherm_direction | 1,221 | 52 % |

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
| HDPE | 1,505 | 405 | 50 | 4 | 2 |
| LDPE | 1,544 | 355 | 157 | 5 | 1 |
| PP | 2,800 | 601 | 104 | 19 | 8 |
| PS | 2,387 | 602 | 18 | 7 | 2 |
| PET | 2,305 | 559 | 59 | 2 | 0 |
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
| epoxy | 62 | 12 | 114 | 4 | 1 |
| silicone | 51 | 26 | 36 | 7 | 0 |
| cellulose | 335 | 293 | 2 | 25 | 26 |

Neat materials only; blends and filled polymers are under Real mixtures. No dsc record for ABS, POM, PTFE. No tga record for PC, ABS, POM, PTFE. No xrd record for PET, PMMA, PC, ABS, PA6, PA66, PTFE, silicone.

## State of the specimen

How many measured records say what state the specimen was in. A blank means the source does not say; nothing was filled in by assumption. For DSC and TGA the temperature is the axis, so `temperature_C` is left empty.

| measurement type | records | phase | form | solvent | temperature_C | preparation | paper |
|---|---|---|---|---|---|---|---|
| DSC/TGA, inorganic | 326 | 0 | 136 | 0 | 0 | 0 | 16 |
| DSC/TGA, metal | 141 | 0 | 0 | 0 | 0 | 0 | 26 |
| DSC/TGA, polymer | 3,016 | 214 | 1,286 | 5 | 0 | 1,571 | 865 |
| eds | 1,129 | 0 | 127 | 0 | 0 | 0 | 0 |
| infrared | 25,889 | 1,462 | 6,770 | 6 | 39 | 2,628 | 3,479 |
| infrared_near | 2,191 | 0 | 411 | 0 | 0 | 0 | 0 |
| neutron | 6 | 0 | 6 | 0 | 0 | 0 | 0 |
| raman | 9,555 | 1,551 | 3,779 | 0 | 261 | 408 | 5,118 |
| reflectance | 4,871 | 1,316 | 27 | 0 | 0 | 0 | 365 |
| xas | 116 | 0 | 58 | 0 | 61 | 0 | 0 |
| xps | 432 | 0 | 24 | 0 | 0 | 0 | 0 |
| xrd | 4,593 | 2,831 | 3,979 | 0 | 0 | 442 | 329 |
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
- 1,824 records were rejected on reading as exact copies, constant signals or unreadable names, each listed in `reports/exact_duplicates.csv`.

## What is missing and how to get it

- **Standards** (ISO 11357-1:2023, ASTM D3418, ASTM E1252): sold only, and not needed. They describe how to measure and hold no spectra.
- **RRUFF, and INFRA-ART's infrared and Raman spectra**: waiting for permission. **IRUG**: downloads need 10 accepted spectra of your own, and its terms rule out use on another website.
- **EDS from a second laboratory, diffraction of metals, X-ray absorption, DSC of ceramics and semiconductors, and DSC or TGA of the plastics with no curve above**: the department's own instruments would fill these fastest.

## Vocabulary

1,892 source labels (4,063 records) fit no class. All of them are in `reports/unmapped_labels.csv`; the largest groups are listed here, and nothing was guessed.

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
| infrared | grouped | 0.519 | 0.374 | 35 | 4,706 | report |
| infrared | random | 0.962 | 0.788 | 61 | 3,975 | LEAKED BASELINE, for comparison only |
| raman | grouped | 0.778 | 0.662 | 25 | 1,615 | report |
| raman | random | 0.949 | 0.753 | 48 | 1,243 | LEAKED BASELINE, for comparison only |
| reflectance | grouped | 0.714 | 0.662 | 6 | 42 | report |
| reflectance | random | 0.969 | 0.855 | 19 | 383 | LEAKED BASELINE, for comparison only |
| DSC/TGA, polymer | grouped | 0.356 | 0.251 | 14 | 236 | report |
| DSC/TGA, polymer | random | 0.791 | 0.744 | 23 | 354 | LEAKED BASELINE, for comparison only |
| DSC/TGA, inorganic | grouped | 0.756 | 0.388 | 2 | 41 | report |
| DSC/TGA, inorganic | random | 0.958 | 0.533 | 5 | 71 | LEAKED BASELINE, for comparison only |
| xrd | grouped | 0.255 | 0.327 | 51 | 447 | report |
| xrd | random | 0.836 | 0.676 | 76 | 359 | LEAKED BASELINE, for comparison only |

The infrared drop is partly one source: `ftir_filter` scores 9%, and the other test sources together 67%. Small test sets for reflectance and DSC make those two scores rough. The diffraction score rests on a few dozen test patterns, so it is rough too. "Other crystalline" is never scored, because it pools unrelated minerals. Near-infrared has one source and no grouped split. EDS, XRF, XPS and X-ray absorption have too few named materials shared between sources to score. Sources that versions 1 and 2 already had keep the part they had, and `new_source` marks the ones added since, so scores before and after can be compared. Class balance is in `splits/balance.csv`.

## Method

Each source was profiled before it was counted (`agents/eda.py`, `reports/eda_summary.csv`), following the bounded, read-only, no-silent-deletion rules of the exploratory-data-analysis skill. The skill's own scripts were not installed here, so the profile code is this project's. Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026). Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. https://doi.org/10.48550/arXiv.2609.00065 (cited as the skill gives it; arXiv was not reachable to check).
