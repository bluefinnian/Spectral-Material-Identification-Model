# Data census

**No measurement type is empty any more, but two are thin in ways the counts hide. EDS has 1,129 spectra, 87% of them from one laboratory. X-ray absorption has 116, too few to be a channel. Measured X-ray diffraction has 6,162 patterns, and 2,116 come from one collection of mostly unique compounds, so only 21 named materials (Al (fcc), Cu, MXene, NASICON-type solid electrolyte, PLA, TiO2 anatase, alkali-activated binder / geopolymer, barium titanate family, beta-Ti, boron, calcium sulfoaluminate / belite cement (unhydrated), cellulose, clay mineral / raw clay, fired clay ceramic (pottery), hydrated cement paste, mortar or concrete, iron oxide, layered sodium oxide, lithium garnet LLZO, martensite/bainite, vanadium pentoxide, zirconia) can be tested on a second source. There is no DSC or TGA curve for POM, PTFE. Real polymer blends have 357 infrared and 14 Raman spectra, so a method that separates mixtures can hardly be tested on real ones.**

The corpus holds 63,810 measured records and 36 simulated ones, from 1094 sources. Counts are records, not specimens: many sources scanned one specimen several times. Every number here is computed by `agents/census.py`. Sources and licences are in `data/SOURCES.md`.

## Is there enough to learn anything?

A measurement type counts as a channel here when it has at least 200 records **and** at least 3 sources. A class counts as testable when it has 20 or more sound records and at least 5 of them come from a second source.

- **infrared**: yes, there is enough to learn from: 30,332 records from 359 sources, and 49 classes (ABS, HDPE, LDPE, PA (type not stated), PA6, PA66, PC, PE (grade not stated), PET, PLA, PMMA, POM, PP, PS, PTFE, PU, PVC, acrylic coating, alkali-activated binder / geopolymer, alumina, bioactive glass, biochar, bitumen, bone, tooth or antler, calcite, cellulose, clay mineral / raw clay, collagen or gelatin, epoxy, fat, oil or fatty acid, fired clay ceramic (pottery), gypsum, hydrated cement paste, mortar or concrete, hydroxyapatite / calcium phosphate, iron oxide, keratin (wool, hair, feather), lignin, manganese dioxide, oil paint, photocured acrylate, pollen or spores, pressure-sensitive adhesive, quartz, silicone, silk, talc, tape, wax or natural resin, wood) can be tested on a source left out of training. All of these can be held; SDBS, NIST WebBook, INFRA-ART, IRUG and the paid libraries can only be looked at, or used after permission.
- **infrared_near**: 2,191 records from 9 sources, but only 2 classes (cellulose, wood) can be tested on a second source, so it can support matching against references and not much learning. All of these can be held.
- **raman**: yes, there is enough to learn from: 11,042 records from 187 sources, and 30 classes (ABS, HDPE, LDPE, MXene, MoS2, PA (type not stated), PA6, PC, PE (grade not stated), PET, PLA, PMMA, PP, PS, PTFE, PU, PVC, TiO2 anatase, WSe2, amino acid or peptide, calcite, cellulose, diamond, fat, oil or fatty acid, hard carbon, iron oxide, quartz, silicate glass, silicon carbide, sugar) can be tested on a source left out of training. All of these can be held; RRUFF can be looked at but not kept until its owners answer; the Miller 2022 set (CC BY 4.0) came by hand.
- **reflectance**: yes, there is enough to learn from: 5,413 records from 10 sources, and 5 classes (HDPE, LDPE, PET, PP, PVC) can be tested on a source left out of training. All of these can be held; ECOSTRESS can only be looked at.
- **DSC/TGA, polymer**: yes, there is enough to learn from: 4,932 records from 202 sources, and 20 classes (ABS, HDPE, LDPE, PA6, PA66, PC, PE (grade not stated), PET, PLA, PMMA, PP, PS, PU, PVC, carbon fibre composite, cellulose, collagen or gelatin, epoxy, silicone, wax or natural resin) can be tested on a source left out of training. All of these can be held; NETZSCH Identify / KIMW, ATHAS and the figures in papers can only be looked at.
- **DSC/TGA, metal** is not a channel: 141 records from 3 sources. One source, `dsc_al6xxx`, holds 77% of it. All of these can be held.
- **DSC/TGA, inorganic**: 599 records from 62 sources, but only 2 classes (biochar, hydrated cement paste, mortar or concrete) can be tested on a second source, so it can support matching against references and not much learning. All of these can be held.
- **XRD**: yes, there is enough to learn from: 6,162 records from 522 sources, and 21 classes (Al (fcc), Cu, MXene, NASICON-type solid electrolyte, PLA, TiO2 anatase, alkali-activated binder / geopolymer, barium titanate family, beta-Ti, boron, calcium sulfoaluminate / belite cement (unhydrated), cellulose, clay mineral / raw clay, fired clay ceramic (pottery), hydrated cement paste, mortar or concrete, iron oxide, layered sodium oxide, lithium garnet LLZO, martensite/bainite, vanadium pentoxide, zirconia) can be tested on a source left out of training. All of these can be held; the ICDD Powder Diffraction File is sold under licence and can only be looked at where the university has it.
- **Neutron powder diffraction** is not a channel: 11 records from 2 sources. All of these can be held.
- **EDS**: 1,129 records from 5 sources, but no class can be tested on a second source, so it can support matching against references and not much learning. One source, `eds_nist`, holds 87% of it. All of these can be held.
- **XRF**: 1,310 records from 3 sources, but no class can be tested on a second source, so it can support matching against references and not much learning. One source, `xrf_infraart`, holds 92% of it. All of these can be held, but INFRA-ART's deposit stays out of the public repository, as agreed.
- **XPS**: 432 records from 18 sources, but only 2 classes (Cu, MoS2) can be tested on a second source, so it can support matching against references and not much learning. All of these can be held; the NIST XPS database has line positions and not spectra, so it can only be looked at.
- **X-ray absorption (XANES and EXAFS)** is not a channel: 116 records from 7 sources. All of these can be held.
- **XRD, SIMULATED**: 36 calculated patterns; no instrument measured any of them, so they are a lookup table and not data to learn from.

Alloy matching from EDS was tested on simulated spectra only (`reports/eds_test.md`); the measured EDS spectra came later and have not been scored with it.

## Per measurement type

| measurement type | records | distinct materials | distinct specimens | instruments | sources | median records per material | mixtures | unmapped |
|---|---|---|---|---|---|---|---|---|
| infrared | 30,332 | 127 | 16,960 | 313 | 359 | 18 | 1,377 | 2,386 |
| infrared_near | 2,191 | 5 | 2,119 | 8 | 9 | 140 | 225 | 0 |
| raman | 11,042 | 126 | 6,933 | 205 | 187 | 8 | 271 | 623 |
| reflectance | 5,413 | 45 | 2,575 | 14 | 10 | 6 | 769 | 987 |
| DSC/TGA, polymer | 4,932 | 39 | 2,215 | 200 | 202 | 41 | 1,296 | 206 |
| DSC/TGA, metal | 141 | 3 | 85 | 3 | 3 | 26 | 0 | 0 |
| DSC/TGA, inorganic | 599 | 35 | 508 | 48 | 62 | 3 | 0 | 60 |
| xrd | 6,162 | 176 | 5,948 | 369 | 522 | 6 | 628 | 342 |
| neutron | 11 | 2 | 8 | 2 | 2 | 5 | 0 | 0 |
| eds | 1,129 | 30 | 377 | 8 | 5 | 6 | 0 | 0 |
| xrf | 1,310 | 13 | 1,239 | 2 | 3 | 6 | 0 | 24 |
| xps | 432 | 13 | 94 | 11 | 18 | 8 | 16 | 7 |
| xas | 116 | 12 | 80 | 7 | 7 | 1 | 0 | 4 |
| xrd, SIMULATED | 36 | 16 | 36 | 1 | 2 | 2 | 0 | 0 |

"Instruments" counts distinct instrument descriptions. Several sources do not name theirs, and each of those counts as one.

## Per material family

| family | records | distinct materials | distinct specimens | instruments | sources | median records per material | mixtures | unmapped |
|---|---|---|---|---|---|---|---|---|
| polymer | 36,790 | 32 | 16,384 | 491 | 392 | 387 | 3,303 | 82 |
| crystalline | 12,747 | 145 | 10,076 | 434 | 513 | 12 | 827 | 146 |
| unmapped | 3,644 | 0 | 2,704 | 93 | 81 | 0 | 0 | 3,644 |
| pigment or paint | 2,432 | 7 | 1,628 | 12 | 6 | 9 | 255 | 0 |
| wood and bark | 2,098 | 3 | 1,820 | 26 | 28 | 19 | 136 | 5 |
| adhesive or coating | 1,624 | 9 | 1,134 | 37 | 37 | 127 | 50 | 45 |
| inorganic | 1,445 | 22 | 1,213 | 70 | 90 | 12 | 0 | 51 |
| biological molecule | 801 | 8 | 747 | 51 | 32 | 54 | 0 | 4 |
| biological material | 504 | 4 | 500 | 23 | 20 | 127 | 0 | 4 |
| animal fibre and hide | 491 | 3 | 217 | 37 | 30 | 108 | 3 | 2 |
| vegetation | 285 | 0 | 285 | 3 | 1 | 0 | 0 | 285 |
| soil or rock mixture | 283 | 5 | 173 | 5 | 3 | 4 | 0 | 224 |
| carbon | 248 | 12 | 222 | 51 | 48 | 16 | 0 | 3 |
| fibre composite | 146 | 3 | 117 | 7 | 6 | 31 | 8 | 0 |
| bituminous | 127 | 1 | 102 | 8 | 9 | 127 | 0 | 0 |
| composite | 68 | 0 | 50 | 5 | 3 | 0 | 0 | 68 |
| liquid | 28 | 0 | 25 | 5 | 2 | 0 | 0 | 28 |
| reference sample | 24 | 0 | 24 | 1 | 1 | 0 | 0 | 24 |
| organic compound | 19 | 1 | 11 | 5 | 4 | 1 | 0 | 18 |
| substrate | 6 | 0 | 6 | 1 | 1 | 0 | 0 | 6 |

Measured records only.

## Ten most common classes, per measurement type

| measurement type | class: records (sources) |
|---|---|
| infrared | PP: 2,971 (30), other polymer: 2,781 (89), PS: 2,533 (26), PET: 2,514 (28), PE (grade not stated): 2,094 (28), HDPE: 1,602 (15), LDPE: 1,581 (16), other crystalline: 1,539 (22), PVC: 1,100 (22), wood: 708 (12) |
| infrared_near | wood: 1,178 (6), cellulose: 555 (3), other polymer: 140 (1), PA (type not stated): 85 (1), PET: 8 (1) |
| raman | other crystalline: 1,394 (19), PP: 763 (19), PET: 661 (17), PS: 632 (18), other polymer: 574 (21), PTFE: 552 (7), PVC: 541 (14), PE (grade not stated): 509 (13), ABS: 450 (12), HDPE: 442 (12) |
| reflectance | other crystalline: 1,316 (5), PVC: 571 (5), PP: 311 (4), PS: 304 (3), HDPE: 227 (3), PET: 214 (5), LDPE: 206 (3), pigment or paint: 164 (1), iron oxide: 62 (2), clay mineral / raw clay: 37 (1) |
| DSC/TGA, polymer | other polymer: 717 (56), LDPE: 330 (14), PMMA: 281 (6), PP: 250 (19), PLA: 241 (30), HDPE: 181 (12), epoxy: 142 (9), PET: 136 (14), PS: 118 (6), acrylic coating: 117 (1) |
| DSC/TGA, metal | Al 6xxx alloy: 108 (1), Ni superalloy: 26 (1), low-alloy steel: 7 (1) |
| DSC/TGA, inorganic | hydrated cement paste, mortar or concrete: 359 (23), biochar: 24 (3), hydrated calcium sulfoaluminate / belite cement: 24 (1), vanadium pentoxide: 13 (4), activated / porous carbon: 13 (1), clay mineral / raw clay: 11 (3), alkali-activated binder / geopolymer: 10 (2), basalt fibre: 10 (1), glass fibre: 10 (1), Portland cement or clinker (unhydrated): 7 (2) |
| xrd | other crystalline: 2,469 (116), hydrated cement paste, mortar or concrete: 369 (30), fired clay ceramic (pottery): 243 (7), beta-Ti: 107 (20), layered sodium oxide: 105 (4), clay mineral / raw clay: 93 (12), PLA: 88 (12), NASICON-type solid electrolyte: 84 (4), Li-excess disordered rocksalt oxide: 76 (1), lithium garnet LLZO: 71 (2) |
| neutron | layered sodium oxide: 6 (1), spinel MgAl2O4-Mg2TiO4: 5 (1) |
| eds | other crystalline: 596 (3), Cu: 145 (1), pigment or paint: 125 (1), silicate glass: 87 (1), magnesium oxide: 18 (1), zinc sulfide: 16 (1), silicon nitride: 13 (1), silicon carbide: 13 (1), alumina: 12 (1), copper oxide: 10 (1) |
| xrf | pigment or paint: 1,194 (2), other crystalline: 39 (1), silicate glass: 9 (1), iron oxide: 9 (1), wax or natural resin: 7 (1), calcite: 6 (1), quartz: 6 (1), graphite: 5 (1), collagen or gelatin: 3 (1), alkyd coating: 3 (1) |
| xps | MoS2: 161 (2), other crystalline: 109 (7), other polymer: 51 (2), TiO2 rutile: 26 (1), Cu: 24 (2), TiO2 (phase not stated): 12 (1), PTFE: 8 (1), oil paint: 4 (1), PVC: 4 (1), DNA, RNA or nucleobase: 4 (1) |
| xas | other crystalline: 86 (6), Cu: 11 (2), TiO2 anatase: 3 (1), iron oxide: 3 (2), plant gum, pectin or alginate: 2 (1), sodium niobate: 1 (1), TiO2 rutile: 1 (1), pyrite: 1 (1), DNA, RNA or nucleobase: 1 (1), calcite: 1 (1) |
| xrd, SIMULATED | ferrite: 4 (1), cementite: 3 (1), Mg2Si: 3 (1), Al (fcc): 3 (1), TiO2 anatase: 3 (1), TiO2 rutile: 3 (1), quartz: 2 (1), Cu: 2 (1), talc: 2 (1), austenite: 2 (1) |

## Classes added since version 6

198 of the 204 new classes have records: 9,871 in all. 57 of them rest on a single source, so they can't be tested on another laboratory: a tool may list them but has not shown that it recognises them.

| material_label | records | sources | measurement types |
|---|---|---|---|
| wood | 1,932 | 23 | dsc, infrared, infrared_near, raman, reflectance, tga, xrd |
| hydrated cement paste, mortar or concrete | 761 | 39 | infrared, tga, xrd |
| acrylic coating | 672 | 7 | dsc, infrared, raman |
| keratin (wool, hair, feather) | 309 | 16 | dsc, infrared, raman, tga, xrd |
| fired clay ceramic (pottery) | 282 | 8 | infrared, xrd |
| fat, oil or fatty acid | 265 | 7 | infrared, raman |
| DNA, RNA or nucleobase | 244 | 5 | infrared, raman, reflectance, xas, xps |
| MoS2 | 209 | 18 | eds, infrared, raman, xps, xrd |
| clay mineral / raw clay | 209 | 18 | infrared, reflectance, tga, xrd |
| wax or natural resin | 200 | 13 | dsc, infrared, raman, tga, xrf |
| bone, tooth or antler | 175 | 6 | infrared, raman |
| oil paint | 173 | 5 | infrared, xps |
| pollen or spores | 163 | 2 | infrared, raman |
| alkyd coating | 157 | 4 | infrared, raman, xrf |
| tape | 127 | 4 | infrared, xrd |
| bitumen | 127 | 9 | infrared, raman, xrf |
| pressure-sensitive adhesive | 114 | 2 | infrared |
| collagen or gelatin | 108 | 14 | dsc, infrared, raman, tga, xrd, xrf |
| layered sodium oxide | 106 | 3 | neutron, xrd |
| carbon fibre composite | 105 | 4 | dsc, infrared, tga |
| gypsum | 93 | 13 | infrared, raman, reflectance, tga, xrd |
| protein | 89 | 9 | infrared, raman, reflectance |
| silicon carbide | 80 | 7 | eds, infrared, raman, xrd |
| hydroxyapatite / calcium phosphate | 77 | 16 | eds, infrared, raman, reflectance, xrd |
| Li-excess disordered rocksalt oxide | 76 | 1 | xrd |
| NASICON-type solid electrolyte | 75 | 3 | raman, xrd |
| zirconia | 73 | 7 | infrared, raman, xrd |
| lithium garnet LLZO | 71 | 2 | xrd |
| alkali-activated binder / geopolymer | 71 | 6 | infrared, raman, tga, xrd |
| photocured acrylate | 69 | 2 | infrared, tga, xrd |
| amino acid or peptide | 67 | 4 | raman, reflectance, tga |
| alumina | 67 | 11 | eds, infrared, raman, reflectance, xrd |
| silicon | 64 | 4 | eds, infrared, raman |
| niobium molybdenum tungsten oxide | 63 | 1 | xrd |
| biochar | 63 | 15 | infrared, raman, tga, xrd |
| diamond | 62 | 7 | infrared, raman |
| EPDM | 61 | 2 | infrared, raman |
| natural rubber or polyisoprene | 59 | 4 | infrared, raman, tga |
| zinc sulfide | 50 | 5 | eds, infrared, reflectance, xrd |
| MXene | 49 | 7 | infrared, raman, tga, xrd |
| vanadium pentoxide | 46 | 11 | dsc, infrared, tga, xrd |
| lignin | 46 | 15 | dsc, infrared, raman, reflectance, tga, xrd |
| bioactive glass | 43 | 2 | dsc, infrared, xrd |
| pyrite | 42 | 6 | infrared, raman, reflectance, tga, xas, xrd |
| sugar | 41 | 5 | infrared, raman, reflectance |
| tin dioxide | 41 | 8 | infrared, raman, reflectance, xrd |
| hard carbon | 40 | 4 | raman, tga, xrd |
| graphite | 40 | 10 | infrared, raman, tga, xrd, xrf |
| other biomolecule | 38 | 4 | infrared, raman, reflectance |
| polymer electrolyte (PEO with salt) | 37 | 2 | dsc, tga, xrd |
| tin-based chalcohalide | 36 | 1 | xrd |
| copper oxide | 36 | 9 | eds, infrared, raman, reflectance, xrd |
| WSe2 | 36 | 3 | raman |
| manganese dioxide | 33 | 7 | infrared, reflectance, tga, xrd, xrf |
| ceria | 32 | 9 | raman, xrd |
| carbon nitride | 32 | 7 | infrared, tga, xrd |
| glass fibre composite | 31 | 1 | dsc, tga |
| TiO2 (phase not stated) | 31 | 9 | eds, raman, tga, xps, xrd |
| graphene oxide | 29 | 8 | infrared, raman, tga, xrd |
| plant gum, pectin or alginate | 29 | 11 | infrared, raman, reflectance, tga, xas, xrd |
| tricalcium silicate (alite) | 29 | 4 | raman, xrd |
| Portland cement or clinker (unhydrated) | 27 | 9 | infrared, tga, xrd |
| potassium sodium niobate | 26 | 3 | infrared, raman, xrd |
| barium titanate family | 26 | 6 | raman, xrd |
| boron | 25 | 7 | infrared, raman, xrd |
| graphene / few-layer graphite | 24 | 5 | infrared, raman, xrd |
| germanium | 24 | 5 | eds, raman, xrd |
| hydrated calcium sulfoaluminate / belite cement | 24 | 1 | tga |
| nickel oxide | 23 | 4 | eds, infrared, xrd |
| activated / porous carbon | 22 | 3 | raman, tga, xrd |
| autoclaved aerated concrete | 22 | 1 | xrd |
| calcium sulfoaluminate / belite cement (unhydrated) | 22 | 5 | xrd |
| germanium dioxide | 22 | 4 | eds, raman, xrd |
| silicon nitride | 21 | 2 | eds, raman |
| magnesium oxide | 20 | 3 | eds, xrd |
| tyre rubber | 20 | 4 | infrared, tga |
| double perovskite tellurate | 20 | 2 | infrared, raman, xrd |
| vanadium sesquioxide | 19 | 7 | dsc, infrared, raman, tga, xrd |
| bamboo | 19 | 3 | infrared, raman, xps, xrd |
| chitin or chitosan | 18 | 11 | infrared, raman |
| WS2 | 18 | 5 | raman, xrd |
| antifluorite nitride electrolyte (Li-N-S-Cl-Br) | 18 | 1 | xrd |
| vanadium dioxide | 18 | 7 | dsc, infrared, raman, tga, xrd |
| zinc oxide | 18 | 11 | infrared, raman, xrd |
| bismuth sodium titanate | 17 | 1 | raman, xrd |
| MAX phase carbide | 17 | 8 | infrared, raman, tga, xrd |
| spinel ZnFe2O4-ZnAl2O4 | 17 | 3 | infrared, xrd |
| tungsten trioxide | 16 | 6 | raman, xrd |
| starch or glycogen | 16 | 6 | infrared, raman, reflectance, tga, xrd |
| titanium carbide | 16 | 2 | eds, raman |
| caesium lead bromide | 16 | 4 | raman, xrd |
| bismuth vanadate | 16 | 6 | xrd |
| gallium nitride | 15 | 4 | eds, infrared, raman |
| Si-Ge-Sn alloy | 15 | 1 | raman |
| cordierite | 15 | 5 | infrared, raman, tga, xrd |
| kesterite / chalcopyrite absorber | 14 | 3 | raman, xrd |
| calcined clay / metakaolin | 14 | 4 | infrared, xrd |
| ultra-high-temperature boride ceramic | 13 | 3 | eds, xrd |
| lime mortar or paste | 13 | 1 | xrd |
| molybdenum trioxide | 13 | 5 | raman, xrd |
| vanadium oxide xerogel | 12 | 3 | dsc, infrared, tga, xrd |
| tin sulfide / selenide | 12 | 3 | eds, xrd |
| basalt fibre | 12 | 1 | infrared, tga |
| calcium sulfate hemihydrate | 12 | 4 | infrared, reflectance, xrd |
| magnesium potassium phosphate cement | 12 | 1 | xrd |
| stannite-type sulfide Cu2(Fe,Mn)SnS4 | 12 | 1 | raman, xrd |
| rare-earth niobate | 12 | 2 | xrd |
| glass fibre | 11 | 1 | tga, xrd |
| gallium arsenide | 11 | 2 | eds, xrd |
| indium oxide | 11 | 4 | raman, xrd |
| hemicellulose | 11 | 3 | infrared, raman, tga, xrd |
| layered lithium oxide (LiCoO2, NMC, NCA) | 11 | 3 | infrared, xrd |
| chromium oxide | 11 | 3 | eds, raman, xrd |
| NBR | 11 | 2 | dsc, infrared, raman, tga |
| aluminium hydroxide | 11 | 3 | infrared, reflectance, tga, xrd |
| nitrocellulose | 10 | 2 | infrared |
| lithiated graphite | 10 | 1 | raman |
| coesite | 10 | 2 | raman |
| bioactive glass ceramic | 10 | 1 | infrared, xrd |
| antimony selenide | 10 | 2 | raman, xrd |
| strontium titanate | 9 | 3 | eds, xrd |
| boron nitride | 9 | 4 | eds, infrared, raman, xrd |
| fly ash | 9 | 6 | infrared, xrd |
| ettringite / monosulfate | 9 | 1 | infrared, tga, xrd |
| fayalite | 8 | 3 | infrared, raman, tga |
| silicon oxynitride Si2N2O | 8 | 1 | raman |
| garnet YAG | 8 | 3 | xrd |
| leather | 8 | 3 | infrared, xrd |
| SBR | 8 | 4 | infrared, raman, reflectance |
| fluorinated carbon | 8 | 2 | raman, xrd |
| Li-Mn spinel LiMn2O4 | 7 | 2 | raman, xrd |
| blast furnace or steel slag | 7 | 4 | infrared, xrd |
| SiOC | 7 | 2 | raman, tga, xrd |
| calcium silicate hydrate (C-S-H) | 7 | 2 | xrd |
| cadmium sulfide | 7 | 3 | eds, infrared, xrd |
| amorphous silica | 7 | 3 | infrared, xrd |
| zirconium carbide | 7 | 1 | raman, xrd |
| bismuth oxide | 7 | 4 | raman, xrd |
| hafnium dioxide | 7 | 2 | xrd |
| silver indium sulfide | 6 | 1 | xrd |
| MoSe2 | 6 | 4 | raman, xrd |
| asbestos cement | 6 | 1 | infrared, xrd |
| plant husk or coir | 6 | 2 | infrared, tga |
| hausmannite | 6 | 2 | infrared, raman |
| lithium niobate | 6 | 2 | xrd |
| sodium tantalate | 6 | 1 | xrd |
| Prussian blue analogue | 5 | 3 | tga, xrd |
| manganese ruthenium oxide | 5 | 1 | xrd |
| rare-earth zirconate | 5 | 2 | xrd |
| spinel MgAl2O4-Mg2TiO4 | 5 | 1 | neutron |
| polyether block amide | 4 | 1 | infrared |
| niobium pentoxide | 4 | 3 | xrd |
| vanadium oxide V6O13 | 4 | 2 | xrd |
| todorokite / birnessite | 4 | 2 | infrared, raman, xrd |
| manganese sesquioxide | 4 | 2 | xrd |
| diamond-like / amorphous carbon coating | 4 | 1 | raman |
| lithium titanate Li4Ti5O12 | 4 | 2 | xrd |
| mullite | 4 | 2 | xrd |
| bismuth antimony telluride | 4 | 1 | xrd |
| battery salt | 4 | 2 | infrared, raman, xrd |
| ammonium metavanadate | 4 | 1 | infrared, xrd |
| C/SiC composite | 4 | 1 | xrd |
| uranium oxide U3O8 | 3 | 1 | xrd |
| antimony | 3 | 1 | xrd |
| calcium oxide | 3 | 1 | xrd |
| alluaudite sodium iron sulfate | 3 | 1 | infrared, raman, xrd |
| strontium tungstate | 3 | 1 | xrd |
| sulfur | 3 | 2 | reflectance, tga |
| sodium niobate | 3 | 2 | xas, xrd |
| gadolinium oxide | 3 | 2 | xrd |
| nickel zinc ferrite | 3 | 1 | infrared, xrd |
| expandable graphite | 2 | 1 | tga |
| cadmium tungstate | 2 | 1 | xrd |
| carbon black | 2 | 2 | infrared, xrd |
| cadmium oxide | 2 | 2 | xas, xrd |
| natural fibre composite | 2 | 1 | infrared |
| niobium diselenide family | 2 | 1 | xrd |
| selenium | 2 | 1 | raman |
| iron phosphate FePO4 | 2 | 1 | xrd |
| high-entropy spinel oxide | 2 | 1 | xrd |
| cyanoacrylate | 2 | 1 | xps |
| gallium sulfide | 2 | 1 | raman |
| ruthenium dioxide | 2 | 2 | xrd |
| molybdenum dioxide | 2 | 2 | raman, xrd |
| lithium iron phosphate LiFePO4 | 2 | 2 | xrd |
| bismuth oxychloride | 1 | 1 | xrd |
| antimony sulfide | 1 | 1 | raman |
| ReS2 | 1 | 1 | raman |
| bismuth telluride | 1 | 1 | xrd |
| antimony telluride | 1 | 1 | xrd |
| butyl rubber | 1 | 1 | tga |
| lanthanum hydroxide | 1 | 1 | infrared |
| gallium selenide | 1 | 1 | raman |
| glassy carbon | 1 | 1 | tga |
| molybdenum disilicide | 1 | 1 | tga |
| potassium niobate | 1 | 1 | xrd |
| selenium dioxide | 1 | 1 | xrd |
| tricalcium aluminate | 1 | 1 | xrd |

No record yet: barium ferrite perovskite, black phosphorus, cobalt oxide Co3O4, iridium oxide, seaweed or algae, silica fume.

## Real mixtures

4,582 measured records are of real mixtures, on 3,203 specimens. By kind:

| mixture_kind | measurement_type | records | specimens | sources |
|---|---|---|---|---|
| fibre blend | infrared | 9 | 9 | 1 |
| filled_polymer | dsc | 645 | 307 | 28 |
| filled_polymer | dsc_isothermal | 13 | 5 | 2 |
| filled_polymer | dsc_oxidation | 6 | 6 | 1 |
| filled_polymer | infrared | 754 | 693 | 38 |
| filled_polymer | raman | 13 | 11 | 2 |
| filled_polymer | tga | 156 | 134 | 27 |
| filled_polymer | xrd | 114 | 90 | 19 |
| layered | infrared | 78 | 78 | 4 |
| layered | xps | 16 | 16 | 2 |
| layered | xrd | 1 | 1 | 1 |
| mineral_mixture | infrared | 64 | 64 | 2 |
| mineral_mixture | raman | 257 | 257 | 2 |
| mineral_mixture | reflectance | 60 | 60 | 1 |
| mineral_mixture | xrd | 444 | 444 | 1 |
| other | dsc | 2 | 2 | 1 |
| other | xrd | 1 | 1 | 1 |
| paint | infrared | 48 | 48 | 1 |
| phase_mixture | xrd | 2 | 2 | 1 |
| pigment_mixture | infrared | 67 | 67 | 1 |
| pigment_mixture | reflectance | 140 | 70 | 1 |
| plastic_in_substrate | reflectance | 569 | 304 | 2 |
| plasticised_polymer | tga | 5 | 3 | 1 |
| polymer_blend | dsc | 381 | 226 | 24 |
| polymer_blend | infrared | 357 | 347 | 22 |
| polymer_blend | raman | 1 | 1 | 1 |
| polymer_blend | tga | 88 | 86 | 14 |
| polymer_blend | xrd | 65 | 65 | 12 |
| textile_blend | infrared_near | 225 | 225 | 2 |
| textile_blend | xrd | 1 | 1 | 1 |

For separating phases in a spectrum, the ones that matter are blends and filled polymers in infrared (1,111), Raman (14) and diffraction (179). The near-infrared textile blends name their fibres but not the percentages. The plastic-in-soil and plastic-on-sediment spectra are reflectance and give the plastic's share. The PA6/PA66 set has 45 mixture curves with known composition, all DSC, none of them a spectrum.

## Thermal analysis

**Raw polymer DSC curves that may be held: 3,967** (3,867 temperature scans, 23 isothermal, 77 oxidation runs), from 141 deposits and 1630 specimens. A curve is one heating or cooling ramp, so one run can give several. TGA adds 965 curves from 109 sources, and metals 141 DSC or DTA curves. The largest class is other polymer, and 130 of the scans come from one LLDPE study (LLDPE is counted under LDPE).

What ASTM D3418 and ISO 11357 ask to be reported, and how often the sources say it:

| condition | curves that state it | share |
|---|---|---|
| heating_rate_K_min | 2,045 | 53 % |
| cooling_rate_K_min | 956 | 25 % |
| sample_mass_mg | 1,745 | 45 % |
| atmosphere | 462 | 12 % |
| gas_flow_ml_min | 76 | 2 % |
| pan_type | 363 | 9 % |
| segment | 3,718 | 96 % |
| read_from_heat | 1,976 | 51 % |
| tg_convention | 0 | 0 % |
| exotherm_direction | 2,662 | 69 % |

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
| HDPE | 1,602 | 442 | 162 | 19 | 3 |
| LDPE | 1,581 | 361 | 244 | 15 | 2 |
| PP | 2,971 | 763 | 216 | 34 | 9 |
| PS | 2,533 | 632 | 101 | 17 | 3 |
| PET | 2,514 | 661 | 124 | 12 | 2 |
| PVC | 1,100 | 541 | 46 | 23 | 5 |
| PMMA | 256 | 310 | 172 | 109 | 0 |
| PC | 222 | 247 | 50 | 3 | 0 |
| ABS | 490 | 450 | 55 | 8 | 0 |
| PA6 | 141 | 23 | 81 | 4 | 2 |
| PA66 | 119 | 11 | 38 | 3 | 0 |
| POM | 100 | 25 | 0 | 0 | 4 |
| PTFE | 120 | 552 | 0 | 0 | 0 |
| PU | 387 | 65 | 44 | 54 | 6 |
| PLA | 416 | 334 | 218 | 20 | 88 |
| epoxy | 64 | 12 | 127 | 8 | 1 |
| silicone | 68 | 26 | 42 | 13 | 0 |
| cellulose | 360 | 293 | 2 | 29 | 27 |

Neat materials only; blends and filled polymers are under Real mixtures. No dsc record for POM, PTFE. No tga record for POM, PTFE. No xrd record for PMMA, PC, ABS, PA66, PTFE, silicone.

## State of the specimen

How many measured records say what state the specimen was in. A blank means the source does not say; nothing was filled in by assumption. For DSC and TGA the temperature is the axis, so `temperature_C` is left empty.

| measurement type | records | phase | form | solvent | temperature_C | preparation | paper |
|---|---|---|---|---|---|---|---|
| DSC/TGA, inorganic | 599 | 0 | 365 | 0 | 0 | 30 | 39 |
| DSC/TGA, metal | 141 | 0 | 0 | 0 | 0 | 0 | 26 |
| DSC/TGA, polymer | 4,932 | 214 | 1,630 | 5 | 0 | 2,920 | 2,177 |
| eds | 1,129 | 0 | 127 | 0 | 0 | 0 | 0 |
| infrared | 30,332 | 2,069 | 9,699 | 9 | 339 | 4,648 | 4,044 |
| infrared_near | 2,191 | 0 | 411 | 0 | 0 | 0 | 0 |
| neutron | 11 | 0 | 11 | 0 | 0 | 0 | 0 |
| raman | 11,042 | 1,731 | 4,348 | 0 | 355 | 818 | 5,410 |
| reflectance | 5,413 | 1,543 | 566 | 0 | 0 | 324 | 680 |
| xas | 116 | 0 | 58 | 0 | 61 | 0 | 0 |
| xps | 432 | 0 | 24 | 0 | 0 | 0 | 0 |
| xrd | 6,162 | 3,319 | 5,458 | 0 | 30 | 970 | 338 |
| xrf | 1,310 | 0 | 1,202 | 0 | 0 | 0 | 0 |

12,714 records are tied to a paper (267 papers). All records of one paper stay on the same side of a split.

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
- 45 diffraction patterns of the inorganic sources state no wavelength. They stay in the corpus with a flag and are not used in the splits.
- The Cowger and Primpke part of Open Specy holds the same specimens as `ftir_platereader`. It was left out, or 4,606 spectra would have counted twice.
- `ftir_filter` was measured on particles lying on a filter, and the filter's own bands (1646, 1280 and 836 cm-1, those of cellulose nitrate) are stronger than the particle's. `ftir_platereader` has 288 spectra that hit the detector limit.
- `ftir_agri` (356 spectra) lists its materials but not which file is which, so all of it is unmapped. `ftir_rusanda` labels come from a library search and are not used as truth.
- The spectra taken through Open Specy (`os_*`) sit on a 6 cm-1 grid, coarser than the instruments measured.
- 1,867 records were rejected on reading as exact copies, constant signals or unreadable names, each listed in `reports/exact_duplicates.csv`.

## What is missing and how to get it

- **Standards** (ISO 11357-1:2023, ASTM D3418, ASTM E1252): sold only, and not needed. They describe how to measure and hold no spectra.
- **RRUFF, and INFRA-ART's infrared and Raman spectra**: waiting for permission. **IRUG**: downloads need 10 accepted spectra of your own, and its terms rule out use on another website.
- **EDS from a second laboratory, diffraction of metals, X-ray absorption, DSC of ceramics and semiconductors, and DSC or TGA of the plastics with no curve above**: the department's own instruments would fill these fastest.

## Vocabulary

2,348 source labels (4,639 records) fit no class. All of them are in `reports/unmapped_labels.csv`; the largest groups are listed here, and nothing was guessed.

| source_id | labels | records | examples |
|---|---|---|---|
| usgs_splib07 | 894 | 980 | Alunite0.5+Kaol_KGa-1_AMX3; Alunite_NH4+Jaro_NMNH145596A; Chabazite+Thom+Wair_HS193.3B; ClinozoisiteEpidote_HS299.2B |
| ftir_platereader | 31 | 764 | not stated; paint; Other Plastic; Plastic |
| ftir_agri | 1 | 356 | not stated (file cannot be linked to its library match) |
| raman_aspex | 76 | 288 | rotiprotect Latex Handschuh weiss; PKSD 82 poly(vinyl stearate) powder; Honigwachs weiss Drohnen; Honigwachs ausgebrütet hellbraun |
| weddell | 28 | 211 | styrene_butyl_methacrylate; amber; hydroxypropyl_cellulose; sealing_ring_Gardena_2824_small |
| mnhn | 181 | 200 | Amber (Totolapa - Mexico, Miocene); Iron Formation; Amber (Ethiopia, Cenozoic); Amber (Oise-France, Lower Eocene) |
| pet_interlab | 153 | 153 | (F) non-PET CA 01; (F) non-PET CA 02; (F) non-PET CA 03; (F) non-PET CA 04 |
| tahoe_litter | 2 | 119 | Unknown; Poly(vinyl butyral) |
| os_chsos | 115 | 115 | Alizarin 23600 532; Alizarin 23600 785; Azurite10200 532; Blue bice10184 532 |
| cer_corundum_quartz | 16 | 112 | mixture of alumina, quartz and amorphous silica 1:1:1 by weight; mixture of alumina, quartz and amorphous silica 20:20:60 by weight; mixture of alumina, quartz and amorphous silica 20:60:20 by weight; mixture of alumina, quartz and amorphous silica 60:20:20 by weight |
| raman_aged | 16 | 96 | PVC, thermally degraded (category 3); PA, thermally degraded (category 3); PET, thermally degraded (category 4); PS, thermally degraded (category 4) |
| asr_ftir | 14 | 83 | polyolefin; TYGON; UK; 2 PE |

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
| infrared | grouped | 0.549 | 0.403 | 55 | 4,944 | report |
| infrared | random | 0.962 | 0.761 | 81 | 4,656 | LEAKED BASELINE, for comparison only |
| raman | grouped | 0.658 | 0.491 | 45 | 1,742 | report |
| raman | random | 0.935 | 0.8 | 77 | 1,475 | LEAKED BASELINE, for comparison only |
| reflectance | grouped | 0.682 | 0.567 | 7 | 44 | report |
| reflectance | random | 0.962 | 0.73 | 25 | 422 | LEAKED BASELINE, for comparison only |
| DSC/TGA, polymer | grouped | 0.336 | 0.266 | 19 | 550 | report |
| DSC/TGA, polymer | random | 0.814 | 0.741 | 30 | 692 | LEAKED BASELINE, for comparison only |
| DSC/TGA, inorganic | grouped | 0.536 | 0.162 | 6 | 56 | report |
| DSC/TGA, inorganic | random | 0.88 | 0.416 | 15 | 108 | LEAKED BASELINE, for comparison only |
| xrd | grouped | 0.271 | 0.317 | 74 | 569 | report |
| xrd | random | 0.799 | 0.696 | 111 | 513 | LEAKED BASELINE, for comparison only |

The infrared drop is partly one source: `ftir_filter` scores 9%, and the other test sources together 70%. Small test sets for reflectance and DSC make those two scores rough. The diffraction score rests on a few dozen test patterns, so it is rough too. "Other crystalline" is never scored, because it pools unrelated minerals. Near-infrared has one source and no grouped split. EDS, XRF, XPS and X-ray absorption have too few named materials shared between sources to score. Sources that versions 1 and 2 already had keep the part they had, and `new_source` marks the ones added since, so scores before and after can be compared. Class balance is in `splits/balance.csv`.

## Method

Each source was profiled before it was counted (`agents/eda.py`, `reports/eda_summary.csv`), following the bounded, read-only, no-silent-deletion rules of the exploratory-data-analysis skill. The skill's own scripts were not installed here, so the profile code is this project's. Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026). Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. https://doi.org/10.48550/arXiv.2609.00065 (cited as the skill gives it; arXiv was not reachable to check).
