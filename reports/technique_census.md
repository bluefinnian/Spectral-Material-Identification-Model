# More techniques: what there is and what it can be used for

Written by `python -m agents.technique_report`.

**17,695 spectra and curves** from 119 sources. 55 optical curves are calculated or come from a model and are marked `measured = false`; everything else is measured.

Nothing usable was found for Auger electron spectra. Atomic absorption, neutron scattering, micro-CT and EBSD have no table either; the reasons are in data/techniques/SOURCES.md.

## Use of each technique

`use` is our judgement from what the technique measures; the ranking test further down covers only some of them. Density and CHNS analysis give single values; they have their own table below.

| technique | records | materials | laboratories | testable | use | why |
|---|---|---|---|---|---|---|
| Atomic emission, LIBS | 2299 | 10 | 5 | 0 | gives elements | Good for minerals, metals and fillers. PE, PP and PS look alike; PVC shows weak chlorine. |
| Atomic emission, glow discharge | 41 | 11 | 1 | 0 | gives elements | Alloy family and, with calibration, the grade. The records have certified compositions. |
| DMA | 224 | 37 | 22 | 101 | narrows | Shows the glass transition as a drop in stiffness and a peak in the loss factor, also where DSC hardly sees it. Fillers, blends and ageing shift it. PE and PP melt instead. |
| EDS | 4 | 3 | 3 | 0 | gives elements | One spectrum here; the others are in the main corpus. |
| EELS, core loss | 188 | 93 | 33 | 62 | narrows | Gives the elements and how they are bonded in a spot of a few nanometres. Strong for oxides and ceramics; plastics all show carbon, with small differences. |
| EELS, low loss | 80 | 47 | 20 | 38 | narrows | Gives the elements and how they are bonded in a spot of a few nanometres. Strong for oxides and ceramics; plastics all show carbon, with small differences. |
| Evolved gas, infrared | 55 | 14 | 1 | 0 | names some plastics | Names the gas a plastic gives off, such as hydrogen chloride from PVC and acetic acid from EVA. PE and PP both give plain hydrocarbons. |
| Evolved gas, weight curve | 27 | 14 | 1 | 0 | narrows | An ordinary TGA curve, taken together with the gas. |
| GPC | 24 | 2 | 2 | 0 | describes the sample | Molar mass distribution. Tells grades or degradation apart, not materials. |
| Infrared reflectance | 23 | 9 | 1 | 0 | names a plastic | The same bands as infrared absorption, with distorted shapes. Joins the main corpus with version 4. |
| MALDI-TOF MS | 8 | 2 | 2 | 0 | supports | Repeat-unit mass of polyesters and polyurethanes that dissolve. Two materials here. |
| NMR of a plastic, 13C | 17 | 6 | 3 | 0 | names a plastic | Carbon shifts give the repeat unit directly. Only ABS, PP and one polyurethane here. |
| NMR of a plastic, 1H | 4 | 2 | 1 | 0 | supports | Needs a dissolved sample; four curves from one laboratory, all of nitrile rubber. |
| NMR of a solid, 11B | 4 | 1 | 1 | 0 | names some materials | The silicon and aluminium shifts tell clays, calcium silicate hydrate and cement clinker apart. |
| NMR of a solid, 13C | 5 | 1 | 1 | 0 | names some materials | The silicon and aluminium shifts tell clays, calcium silicate hydrate and cement clinker apart. |
| NMR of a solid, 27Al | 33 | 7 | 4 | 0 | names some materials | The silicon and aluminium shifts tell clays, calcium silicate hydrate and cement clinker apart. |
| NMR of a solid, 29Si | 67 | 7 | 5 | 58 | names some materials | The silicon and aluminium shifts tell clays, calcium silicate hydrate and cement clinker apart. |
| NMR of a solid, 29Si, cross-polarisation | 8 | 1 | 1 | 0 | names some materials | The silicon and aluminium shifts tell clays, calcium silicate hydrate and cement clinker apart. |
| Near-infrared reflectance | 2777 | 25 | 10 | 2312 | narrows | Fast and needs no contact, the method of recycling plants. Carbon black can hide the bands; the black pieces here were recognised about as often as the others, but one laboratory supplied most of them. |
| Near-infrared, raw counts | 2995 | 5 | 1 | 0 | training only | Real recycling plant, but without a white reference, so it can't be compared with other instruments. |
| Near-infrared, wet or in water | 1708 | 8 | 3 | 1275 | training only | Water absorbs most of the light beyond 1400 nm, so the bands of the plastic fade with depth. Shows what a dry library can't recognise. |
| Optical constants (n, k) | 1689 | 462 | 355 | 1213 | narrows | The refractive index rules most materials out, but several share any one value. |
| Py-GC-MS, average of the run | 173 | 72 | 4 | 57 | names a plastic | Each plastic breaks into its own small molecules; also works on black, filled or tiny samples. PE and PP need the chromatogram as well as the masses, because both give hydrocarbons. |
| Py-GC-MS, one pyrolysis product | 2316 | 113 | 4 | 1344 | names a plastic | Each plastic breaks into its own small molecules; also works on black, filled or tiny samples. PE and PP need the chromatogram as well as the masses, because both give hydrocarbons. |
| Py-GC-MS, total ion curve | 148 | 22 | 4 | 80 | names a plastic | The chromatogram alone, without masses. |
| Pyrolysis-DART MS | 70 | 4 | 1 | 0 | names a plastic | Same idea without the chromatograph. One laboratory so far, so it can't be tested yet. |
| Raman | 23 | 9 | 1 | 0 | names a plastic | Joins the main corpus with version 4. |
| SAXS | 22 | 3 | 2 | 0 | describes the sample | Spacing of the crystal layers in a plastic. Tells how it was cooled or filled, not what it is. |
| ToF-SIMS, negative ions | 14 | 13 | 1 | 0 | names a plastic | The fragments of the outermost layers show the repeat unit. Sensitive to any film of dirt or additive; ion source and polarity change the pattern. Read off printed figures here. |
| ToF-SIMS, positive ions | 39 | 33 | 2 | 11 | names a plastic | The fragments of the outermost layers show the repeat unit. Sensitive to any film of dirt or additive; ion source and polarity change the pattern. Read off printed figures here. |
| UV-Vis | 117 | 23 | 21 | 35 | narrows | The absorption edge gives the band gap of a semiconductor or oxide; film thickness and particle size shift the curve. |
| UV-Vis transmittance | 11 | 2 | 2 | 0 | supports | Clear plastics hardly absorb in the visible. Shows colourants, ageing and absorbing additives; the curve depends on thickness. |
| UV-visible-near-infrared reflectance | 12 | 1 | 1 | 0 | supports | Colour and pigment absorption of a paint film, with weak bands of the binder beyond 1100 nm. One laboratory so far, so it can't be tested yet. |
| WAXS | 2174 | 18 | 4 | 0 | names a crystalline material | The same measurement as powder diffraction, so it can use the existing pattern library. Amorphous plastics give only a broad hump. |
| X-ray absorption (EELS Data Base) | 21 | 15 | 3 | 0 | narrows | Same edges as EELS. |
| XPS | 275 | 29 | 29 | 38 | gives elements | Elements and their bonding in the outermost few nanometres. |

`testable` counts the records of materials that at least two laboratories measured. Without that, a test would only show that a laboratory can be recognised.

## How far one spectrum narrows it down

Each measured record was compared with all records of the other laboratories, and the materials were ranked by likeness. Only records whose material another laboratory has are counted. This is a plain comparison, not a trained model.

| technique | records | materials_tested | materials_compared | first | in_first_5 | in_first_10 |
|---|---|---|---|---|---|---|
| CHNS analysis, against calculated compositions | 67 | 16 | 34.0 | 37 % | 99 % | 99 % |
| DMA | 101 | 5 | 35.0 | 15 % | 44 % | 56 % |
| Density | 26 | 11 | 34.0 | 31 % | 88 % | 96 % |
| EELS, core loss | 56 | 12 | 31.0 | 25 % | 57 % | 62 % |
| EELS, low loss | 37 | 10 | 46.0 | 30 % | 51 % | 59 % |
| Evolved gas, infrared | 38 | 5 | 14.0 | 68 % | 95 % | 97 % |
| Near-infrared reflectance | 2312 | 9 | 25.0 | 80 % | 99 % | 99 % |
| Optical constants (n, k) | 613 | 111 | 342.0 | 48 % | 71 % | 78 % |
| Py-GC-MS, average of the run | 57 | 8 | 61.0 | 21 % | 60 % | 86 % |
| ToF-SIMS, positive ions | 11 | 5 | 25.0 | 45 % | 73 % | 82 % |

Near-infrared by laboratory and colour:

| laboratory | black | records | first | in_first_3 |
|---|---|---|---|---|
| Helmholtz Institute Freiberg | black | 10 | 40 % | 70 % |
| Helmholtz Institute Freiberg | other colours | 81 | 74 % | 99 % |
| Oldenburg (Garaba) | other colours | 163 | 76 % | 86 % |
| Palermo (Corbari) | other colours | 32 | 97 % | 100 % |
| Universität Augsburg (Fabrizi) | black | 16 | 50 % | 100 % |
| VITO and VLIZ (Knaeps, Leone) | other colours | 186 | 85 % | 100 % |
| refl_mixtures | other colours | 4 | 100 % | 100 % |
| refl_soil_mp | other colours | 12 | 100 % | 100 % |
| refl_vnir_mp | black | 120 | 55 % | 91 % |
| refl_vnir_mp | other colours | 1662 | 81 % | 98 % |
| usgs_splib07 | black | 4 | 75 % | 75 % |
| usgs_splib07 | other colours | 22 | 100 % | 100 % |

Read the first columns with the number of materials compared: among 10 materials, a place in the first 10 says nothing. PE of any grade counts as one material, except for density. Evolved gas comes from one laboratory only; there, other samples of the same plastic stand in for other laboratories, so that line is optimistic. CHNS analyses are compared with compositions calculated from the formula. EELS: only records whose energy ranges overlap are compared, so the operator's choice of range already gives away part of the answer, and the number of materials compared is small.

## Single values

| technique | source_id | measured | values | laboratories |
|---|---|---|---|---|
| CHNS analysis | ea_ps_pe | True | 4 | 1 |
| CHNS analysis | hand_values | True | 77 | 6 |
| CHNS analysis | nbr_standrews | True | 1 | 1 |
| CHNS analysis | repeat_unit | False | 35 | 1 |
| Density | data_sheets | True | 10 | 8 |
| Density | glass_density | False | 133 | 1 |
| Density | glass_density | True | 1893 | 1 |
| Density | hand_values | True | 40 | 3 |
| Density | polymer_density | True | 321 | 1 |

Calculated values are marked `measured = false`. Densities of 77,934 crystal structures, all calculated, are in the simulated diffraction library.

## Plastics

| material_label | Atomic emission, LIBS | DMA | EELS, core loss | Evolved gas, infrared | Evolved gas, weight curve | GPC | Infrared reflectance | MALDI-TOF MS | NMR of a plastic, 13C | NMR of a plastic, 1H | Near-infrared reflectance | Near-infrared, raw counts | Near-infrared, wet or in water | Optical constants (n, k) | Py-GC-MS, average of the run | Py-GC-MS, one pyrolysis product | Py-GC-MS, total ion curve | Pyrolysis-DART MS | Raman | SAXS | ToF-SIMS, negative ions | ToF-SIMS, positive ions | UV-Vis transmittance | WAXS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ABS | 0 | 0 | 1 | 0 | 0 | 0 | 3 | 0 | 1 | 0 | 22 | 0 | 0 | 0 | 3 | 118 | 3 | 0 | 3 | 0 | 1 | 1 | 0 | 0 |
| HDPE | 0 | 2 | 1 | 2 | 1 | 0 | 5 | 0 | 0 | 0 | 280 | 0 | 160 | 0 | 6 | 69 | 6 | 0 | 5 | 0 | 1 | 2 | 0 | 0 |
| LDPE | 0 | 13 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 253 | 0 | 29 | 0 | 5 | 74 | 5 | 0 | 1 | 17 | 1 | 1 | 0 | 0 |
| NBR | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| PA (type not stated) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| PA6 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 5 | 0 | 61 | 0 | 1 | 33 | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 0 |
| PA66 | 0 | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 2 | 57 | 2 | 0 | 0 | 0 | 1 | 1 | 0 | 0 |
| PC | 0 | 2 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 5 | 0 | 0 | 2 | 1 | 21 | 1 | 0 | 2 | 0 | 1 | 1 | 0 | 0 |
| PE (grade not stated) | 19 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 48 | 637 | 141 | 2 | 2 | 27 | 23 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| PET | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 289 | 581 | 346 | 1 | 4 | 145 | 4 | 0 | 2 | 0 | 1 | 2 | 0 | 0 |
| PLA | 0 | 17 | 1 | 0 | 0 | 12 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 2 | 65 | 2 | 0 | 0 | 0 | 0 | 0 | 8 | 0 |
| PMMA | 0 | 2 | 0 | 10 | 5 | 0 | 1 | 0 | 0 | 0 | 3 | 0 | 0 | 10 | 7 | 224 | 7 | 0 | 1 | 0 | 1 | 1 | 3 | 0 |
| POM | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 |
| PP | 0 | 2 | 1 | 0 | 0 | 0 | 3 | 0 | 3 | 0 | 419 | 545 | 308 | 0 | 8 | 306 | 25 | 10 | 3 | 0 | 1 | 2 | 0 | 0 |
| PS | 17 | 1 | 0 | 2 | 1 | 0 | 1 | 0 | 0 | 0 | 391 | 589 | 228 | 5 | 11 | 232 | 6 | 10 | 1 | 0 | 1 | 2 | 0 | 0 |
| PTFE | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 1 | 2 | 0 | 0 |
| PU | 0 | 0 | 0 | 2 | 1 | 0 | 0 | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 12 | 0 | 0 | 0 | 1 | 1 | 0 | 4 |
| PVC | 17 | 0 | 0 | 5 | 2 | 0 | 3 | 0 | 0 | 0 | 597 | 643 | 63 | 1 | 10 | 145 | 2 | 10 | 3 | 0 | 1 | 1 | 0 | 0 |
| SBR | 0 | 31 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| cellulose | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| epoxy | 0 | 36 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| mixture | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| natural rubber or polyisoprene | 0 | 28 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| other polymer | 0 | 52 | 3 | 32 | 15 | 12 | 0 | 4 | 0 | 0 | 18 | 0 | 6 | 63 | 19 | 598 | 31 | 0 | 0 | 0 | 0 | 20 | 0 | 249 |
| silicone | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| unmapped | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Sources

| technique | source_id | licence_id | records |
|---|---|---|---|
| Atomic emission, LIBS | libs_aged_mp | CC-BY-4.0 | 51 |
| Atomic emission, LIBS | libs_coupons | cc-by-nc-3.0 | 27 |
| Atomic emission, LIBS | libs_lithium | CC-BY-4.0 | 52 |
| Atomic emission, LIBS | libs_mhc | CC-BY-4.0 | 2146 |
| Atomic emission, LIBS | libs_pe_tissue | CC-BY-4.0 | 2 |
| Atomic emission, LIBS | libs_steel | CC-BY-4.0 | 21 |
| Atomic emission, glow discharge | gdoes_alloys | CC-BY-4.0 | 41 |
| DMA | adh_blade_dma | CC-BY-4.0 | 30 |
| DMA | adh_ep5089_dma | CC-BY-4.0 | 1 |
| DMA | adh_epoxy_aging_dma | CC-BY-4.0 | 2 |
| DMA | coating_latex_dsc | CC-BY-4.0 | 32 |
| DMA | dma_ep5089 | CC-BY-4.0 | 1 |
| DMA | dma_extrusion | CC-BY-4.0 | 17 |
| DMA | dma_irradiated | CC0-1.0 | 4 |
| DMA | dma_pa66_ps | CC-BY-4.0 | 2 |
| DMA | dma_pc_pcabs | CC-BY-4.0 | 4 |
| DMA | dma_petpc | CC-BY-4.0 | 21 |
| DMA | dma_pla_chitin | CC0-1.0 | 8 |
| DMA | dma_pla_fbg | CC-BY-4.0 | 1 |
| DMA | dma_pla_phsq | CC-BY-4.0 | 5 |
| DMA | dma_pmma_ldpe2 | none stated | 8 |
| DMA | epoxy_fatigue | CC-BY-4.0 | 1 |
| DMA | epoxy_pes_scidb | CC-BY-NC-ND-4.0 | 5 |
| DMA | ldpe_modifiers | CC0-1.0 | 11 |
| DMA | myrcene_vitrimer | CC-BY-NC-ND-4.0 | 3 |
| DMA | pbat_lignin | CC-BY-4.0 | 6 |
| DMA | pla_biopa | CC-BY-4.0 | 3 |
| DMA | rubber_ssbr_ldh | CC-BY-4.0 | 56 |
| DMA | sbr_membrane_dma | CC-BY-4.0 | 3 |
| EDS | cer_max_ti3alc2 | CC-BY-4.0 | 1 |
| EDS | cer_sic_nanowire | CC-BY-4.0 | 1 |
| EDS | ox_irox | CC-BY-4.0 | 2 |
| EELS, core loss | eelsdb | ODbL-1.0 | 188 |
| EELS, low loss | eelsdb | ODbL-1.0 | 80 |
| Evolved gas, infrared | nrel_ega | none stated | 55 |
| Evolved gas, weight curve | nrel_ega | none stated | 27 |
| GPC | agri_plastics | CC-BY-4.0 | 12 |
| GPC | gpc_pdlla | CC-BY-4.0 | 1 |
| GPC | gpc_pla | CC-BY-4.0 | 11 |
| Infrared reflectance | ramses | CC-BY-4.0 | 23 |
| MALDI-TOF MS | agri_plastics | CC-BY-4.0 | 4 |
| MALDI-TOF MS | pu_foam | CC-BY-4.0 | 4 |
| NMR of a plastic, 13C | nbr_standrews | CC-BY-4.0 | 9 |
| NMR of a plastic, 13C | polymer_nmr | CC-BY-4.0 | 4 |
| NMR of a plastic, 13C | pu_foam | CC-BY-4.0 | 4 |
| NMR of a plastic, 1H | nbr_standrews | CC-BY-4.0 | 4 |
| NMR of a solid, 11B | semi_bgcn | CC-BY-4.0 | 4 |
| NMR of a solid, 13C | semi_bgcn | CC-BY-4.0 | 5 |
| NMR of a solid, 27Al | cem_amines_csic | not stated | 5 |
| NMR of a solid, 27Al | cem_cash_nmr | CC-BY-4.0 | 10 |
| NMR of a solid, 27Al | cem_isotopic_csic | not stated | 2 |
| NMR of a solid, 27Al | cem_lc3_co2_csic | CC-BY-4.0 | 8 |
| NMR of a solid, 27Al | cer_kaolinite_milled | CC-BY-4.0 | 5 |
| NMR of a solid, 27Al | leather_zeolite | CC-BY-4.0 | 3 |
| NMR of a solid, 29Si | cem_cash_nmr | CC-BY-4.0 | 5 |
| NMR of a solid, 29Si | cem_csh_dnp | CC-BY-4.0 | 16 |
| NMR of a solid, 29Si | cem_isotopic_csic | not stated | 19 |
| NMR of a solid, 29Si | cem_lc3_co2_csic | CC-BY-4.0 | 8 |
| NMR of a solid, 29Si | cem_malaga_belite | CC-BY-4.0 | 4 |
| NMR of a solid, 29Si | cem_malaga_silica_fume | CC-BY-4.0 | 10 |
| NMR of a solid, 29Si | cer_kaolinite_milled | CC-BY-4.0 | 5 |
| NMR of a solid, 29Si, cross-polarisation | cem_isotopic_csic | not stated | 8 |
| Near-infrared reflectance | madlib | none found | 752 |
| Near-infrared reflectance | nir_farm_film | CC-BY-4.0 | 74 |
| Near-infrared reflectance | nir_hsi_types | CC-BY-4.0 | 69 |
| Near-infrared reflectance | ramses | CC-BY-4.0 | 40 |
| Near-infrared reflectance | refl_mixtures | CC-BY-4.0 | 6 |
| Near-infrared reflectance | refl_soil_mp | CC-BY-4.0 | 12 |
| Near-infrared reflectance | refl_vnir_mp | CC-BY-4.0 | 1782 |
| Near-infrared reflectance | usgs_splib07 | CC0-1.0 | 42 |
| Near-infrared, raw counts | nir_recycling_plant | CC-BY-4.0 | 2995 |
| Near-infrared, wet or in water | madlib | none found | 1708 |
| Optical constants (n, k) | refractiveindex | CC0-1.0 | 1689 |
| Py-GC-MS, average of the run | alm_pygcms | CC-BY-4.0 | 18 |
| Py-GC-MS, average of the run | nrel_pygcms | none stated | 58 |
| Py-GC-MS, average of the run | pe_soil_pygcms | none stated | 25 |
| Py-GC-MS, average of the run | tattoo_pigment_ms | CC0-1.0 | 72 |
| Py-GC-MS, one pyrolysis product | alm_pygcms | CC-BY-4.0 | 192 |
| Py-GC-MS, one pyrolysis product | nrel_pygcms | none stated | 1744 |
| Py-GC-MS, one pyrolysis product | pe_soil_pygcms | none stated | 244 |
| Py-GC-MS, one pyrolysis product | tattoo_pigment_ms | CC0-1.0 | 136 |
| Py-GC-MS, total ion curve | agri_plastics | CC-BY-4.0 | 53 |
| Py-GC-MS, total ion curve | nrel_pygcms | none stated | 58 |
| Py-GC-MS, total ion curve | pe_soil_pygcms | none stated | 25 |
| Py-GC-MS, total ion curve | pu_foam | CC-BY-4.0 | 12 |
| Pyrolysis-DART MS | purdue_dart | CC0-1.0 | 70 |
| Raman | ramses | CC-BY-4.0 | 23 |
| SAXS | ldpe_modifiers | CC0-1.0 | 17 |
| SAXS | leather_zeolite | CC-BY-4.0 | 5 |
| ToF-SIMS, negative ions | kern2019 | copyright AVS | 14 |
| ToF-SIMS, positive ions | abmayr2006 | copyright AVS | 25 |
| ToF-SIMS, positive ions | kern2019 | copyright AVS | 14 |
| UV-Vis | cem_white_csic | not stated | 1 |
| UV-Vis | cer_ha_mxene | CC0-1.0 | 1 |
| UV-Vis | cer_mxene_ti3c2 | CC-BY-4.0 | 3 |
| UV-Vis | cer_srtio3_ga | CC-BY-4.0 | 6 |
| UV-Vis | cer_yag_cr | CC-BY-4.0 | 3 |
| UV-Vis | gd_0app | CC-BY-4.0 | 5 |
| UV-Vis | ox_bi2o3_biocl | CC-BY-4.0 | 2 |
| UV-Vis | ox_ge_hyper | CC-BY-4.0 | 2 |
| UV-Vis | ox_nio_battery | CC-BY-4.0 | 2 |
| UV-Vis | semi_agins2_zns | CC-BY-4.0 | 47 |
| UV-Vis | semi_bgcn | CC-BY-4.0 | 5 |
| UV-Vis | semi_black_phosphorus | CC0-1.0 | 1 |
| UV-Vis | semi_gan_nw_tio2 | CC-BY-4.0 | 1 |
| UV-Vis | semi_gcn_coo | CC0-1.0 | 5 |
| UV-Vis | semi_gcn_exfol | CC-BY-4.0 | 6 |
| UV-Vis | semi_ge_laser | CC-BY-4.0 | 12 |
| UV-Vis | semi_ltio2_gcn | CC-BY-4.0 | 3 |
| UV-Vis | semi_moo3_film | CC-BY-4.0 | 2 |
| UV-Vis | semi_sno2_cr | CC-BY-4.0 | 6 |
| UV-Vis | semi_tio2_facet_gd | CC-BY-4.0 | 3 |
| UV-Vis | semi_zno_shilajit | CC-BY-4.0 | 1 |
| UV-Vis transmittance | uvvis_pla | CC-BY-4.0 | 8 |
| UV-Vis transmittance | uvvis_pmma | CC-BY-4.0 | 3 |
| UV-visible-near-infrared reflectance | paint_acrylic_lagos | CC-BY-4.0 | 12 |
| WAXS | furanoate | CC-BY-4.0 | 249 |
| WAXS | pu_foam | CC-BY-4.0 | 4 |
| WAXS | waxs_gypsum | CC-BY-4.0 | 1916 |
| WAXS | waxs_pla_pe | CC-BY-4.0 | 5 |
| X-ray absorption (EELS Data Base) | eelsdb | ODbL-1.0 | 21 |
| XPS | batt_biochar_tobacco | CC-BY-4.0 | 13 |
| XPS | batt_si_siox | CC-BY-NC-3.0 | 1 |
| XPS | cem_aab_oxyanion | CC-BY-4.0 | 4 |
| XPS | cem_basalt_fibre | CC-BY-4.0 | 5 |
| XPS | cer_al2o3_film_chem | CC-BY-4.0 | 2 |
| XPS | cer_al2o3_film_xps | CC-BY-4.0 | 12 |
| XPS | cer_glassceramic_waste | CC-BY-4.0 | 5 |
| XPS | cer_ha_mxene | CC0-1.0 | 1 |
| XPS | cer_mxene_acetic | CC-BY-4.0 | 2 |
| XPS | cer_mxene_mo | CC-BY-4.0 | 7 |
| XPS | cer_mxene_ti3c2 | CC-BY-4.0 | 1 |
| XPS | cer_sic_nanoparticle | CC-BY-4.0 | 5 |
| XPS | cer_sic_nanowire | CC-BY-4.0 | 20 |
| XPS | gd_d5qw | CC-BY-4.0 | 5 |
| XPS | gd_x1q5 | CC-BY-4.0 | 4 |
| XPS | ox_bath_fe_membrane | CC-BY-4.0 | 1 |
| XPS | ox_co3o4_bam | not stated | 86 |
| XPS | ox_ge_hyper | CC-BY-4.0 | 6 |
| XPS | ox_ge_porous | CC-BY-4.0 | 3 |
| XPS | ox_hfo2_ald | CC-BY-4.0 | 9 |
| XPS | ox_irox | CC-BY-4.0 | 10 |
| XPS | ox_mnruo2 | CC-BY-4.0 | 3 |
| XPS | ox_nio_oer | CC-BY-4.0 | 3 |
| XPS | ox_oes_xps | CC-BY-4.0 | 3 |
| XPS | ox_ruo2_xps | CC-BY-4.0 | 1 |
| XPS | ox_vo2b | CC-BY-4.0 | 4 |
| XPS | semi_czts_al | CC-BY-4.0 | 20 |
| XPS | semi_gan_as | CC-BY-4.0 | 10 |
| XPS | semi_gcn_coo | CC0-1.0 | 4 |
| XPS | semi_gnp_bam | not stated | 5 |
| XPS | semi_sns_snse | CC-BY-4.0 | 2 |
| XPS | semi_zno_pt | CC-BY-4.0 | 18 |
