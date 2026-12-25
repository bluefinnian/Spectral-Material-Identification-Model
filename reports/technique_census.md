# More techniques: what there is and what it can be used for

Written by `python -m agents.technique_report`.

**7,363 spectra and curves** from 22 sources. 55 optical curves are calculated or come from a model and are marked `measured = false`; everything else is measured.

Nothing usable was found for Auger electron spectra. Atomic absorption, small-angle scattering, neutron scattering, micro-CT and EBSD have no table either; the reasons are in data/techniques/SOURCES.md.

## Use of each technique

`use` is our judgement from what the technique measures; the ranking test further down covers only four of them.

| technique | records | materials | laboratories | testable | use | why |
|---|---|---|---|---|---|---|
| Atomic emission, LIBS | 2272 | 8 | 4 | 0 | gives elements | Good for minerals, metals and fillers. PE, PP and PS look alike; PVC shows weak chlorine. |
| Atomic emission, glow discharge | 41 | 11 | 1 | 0 | gives elements | Alloy family and, with calibration, the grade. The records have certified compositions. |
| EELS, core loss | 188 | 93 | 33 | 62 | narrows | Gives the elements and how they are bonded in a spot of a few nanometres. Strong for oxides and ceramics; plastics all show carbon, with small differences. |
| EELS, low loss | 80 | 47 | 20 | 38 | narrows | Gives the elements and how they are bonded in a spot of a few nanometres. Strong for oxides and ceramics; plastics all show carbon, with small differences. |
| GPC | 24 | 2 | 2 | 0 | describes the sample | Molar mass distribution. Tells grades or degradation apart, not materials. |
| MALDI-TOF MS | 8 | 2 | 2 | 0 | supports | Repeat-unit mass of polyesters and polyurethanes that dissolve. Two materials here. |
| NMR of a plastic, 13C | 8 | 3 | 2 | 0 | names a plastic | Carbon shifts give the repeat unit directly. Only ABS, PP and one polyurethane here. |
| Optical constants (n, k) | 1689 | 462 | 355 | 1213 | narrows | The refractive index rules most materials out, but several share any one value. |
| Py-GC-MS, average of the run | 115 | 61 | 3 | 6 | names a plastic | Each plastic breaks into its own small molecules; also works on black, filled or tiny samples. PE and PP need the chromatogram as well as the masses, because both give hydrocarbons. |
| Py-GC-MS, one pyrolysis product | 572 | 102 | 3 | 91 | names a plastic | Each plastic breaks into its own small molecules; also works on black, filled or tiny samples. PE and PP need the chromatogram as well as the masses, because both give hydrocarbons. |
| Py-GC-MS, total ion curve | 90 | 11 | 3 | 18 | names a plastic | The chromatogram alone, without masses. |
| Pyrolysis-DART MS | 70 | 4 | 1 | 0 | names a plastic | Same idea without the chromatograph. One laboratory so far, so it can't be tested yet. |
| UV-Vis transmittance | 11 | 2 | 2 | 0 | supports | Clear plastics hardly absorb in the visible. Shows colourants, ageing and absorbing additives; the curve depends on thickness. |
| WAXS | 2174 | 18 | 4 | 0 | names a crystalline material | The same measurement as powder diffraction, so it can use the existing pattern library. Amorphous plastics give only a broad hump. |
| X-ray absorption (EELS Data Base) | 21 | 15 | 3 | 0 | narrows | Same edges as EELS. |

`testable` counts the records of materials that at least two laboratories measured. Without that, a test would only show that a laboratory can be recognised.

## How far one spectrum narrows it down

Each measured record was compared with all records of the other laboratories, and the materials were ranked by likeness. Only records whose material another laboratory has are counted. This is a plain comparison, not a trained model.

| technique | records | materials_tested | materials_compared | first | in_first_5 | in_first_10 |
|---|---|---|---|---|---|---|
| EELS, core loss | 56 | 12 | 31.0 | 25 % | 57 % | 62 % |
| EELS, low loss | 37 | 10 | 46.0 | 30 % | 51 % | 59 % |
| Optical constants (n, k) | 613 | 111 | 342.0 | 48 % | 71 % | 78 % |
| Py-GC-MS, average of the run | 6 | 1 | 60.0 | 50 % | 83 % | 100 % |

Pyrolysis: polystyrene is the only plastic that two laboratories measured with full masses, so that line says little about other plastics. EELS: only records whose energy ranges overlap are compared, so the operator's choice of range already gives away part of the answer, and the number of materials compared is small.

## Plastics

| material_label | Atomic emission, LIBS | EELS, core loss | GPC | MALDI-TOF MS | NMR of a plastic, 13C | Optical constants (n, k) | Py-GC-MS, average of the run | Py-GC-MS, one pyrolysis product | Py-GC-MS, total ion curve | Pyrolysis-DART MS | UV-Vis transmittance | WAXS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ABS | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| HDPE | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| LDPE | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 23 | 1 | 0 | 0 | 0 |
| PA66 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 19 | 1 | 0 | 0 | 0 |
| PC | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| PE (grade not stated) | 19 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 21 | 10 | 0 | 0 |
| PET | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 28 | 1 | 0 | 0 | 0 |
| PLA | 0 | 1 | 12 | 0 | 0 | 1 | 1 | 26 | 1 | 0 | 8 | 0 |
| PMMA | 0 | 0 | 0 | 0 | 0 | 10 | 1 | 34 | 1 | 0 | 3 | 0 |
| PP | 0 | 1 | 0 | 0 | 3 | 0 | 1 | 26 | 18 | 10 | 0 | 0 |
| PS | 17 | 0 | 0 | 0 | 0 | 5 | 6 | 91 | 1 | 10 | 0 | 0 |
| PU | 0 | 0 | 0 | 4 | 4 | 0 | 0 | 0 | 12 | 0 | 0 | 4 |
| PVC | 17 | 0 | 0 | 0 | 0 | 1 | 8 | 96 | 0 | 10 | 0 | 0 |
| cellulose | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| other polymer | 0 | 3 | 12 | 4 | 0 | 63 | 3 | 27 | 15 | 0 | 0 | 249 |
| silicone | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |

## Sources

| technique | source_id | licence_id | records |
|---|---|---|---|
| Atomic emission, LIBS | libs_aged_mp | CC-BY-4.0 | 51 |
| Atomic emission, LIBS | libs_lithium | CC-BY-4.0 | 52 |
| Atomic emission, LIBS | libs_mhc | CC-BY-4.0 | 2146 |
| Atomic emission, LIBS | libs_pe_tissue | CC-BY-4.0 | 2 |
| Atomic emission, LIBS | libs_steel | CC-BY-4.0 | 21 |
| Atomic emission, glow discharge | gdoes_alloys | CC-BY-4.0 | 41 |
| EELS, core loss | eelsdb | ODbL-1.0 | 188 |
| EELS, low loss | eelsdb | ODbL-1.0 | 80 |
| GPC | agri_plastics | CC-BY-4.0 | 12 |
| GPC | gpc_pdlla | CC-BY-4.0 | 1 |
| GPC | gpc_pla | CC-BY-4.0 | 11 |
| MALDI-TOF MS | agri_plastics | CC-BY-4.0 | 4 |
| MALDI-TOF MS | pu_foam | CC-BY-4.0 | 4 |
| NMR of a plastic, 13C | polymer_nmr | CC-BY-4.0 | 4 |
| NMR of a plastic, 13C | pu_foam | CC-BY-4.0 | 4 |
| Optical constants (n, k) | refractiveindex | CC0-1.0 | 1689 |
| Py-GC-MS, average of the run | alm_pygcms | CC-BY-4.0 | 18 |
| Py-GC-MS, average of the run | pe_soil_pygcms | none stated | 25 |
| Py-GC-MS, average of the run | tattoo_pigment_ms | CC0-1.0 | 72 |
| Py-GC-MS, one pyrolysis product | alm_pygcms | CC-BY-4.0 | 192 |
| Py-GC-MS, one pyrolysis product | pe_soil_pygcms | none stated | 244 |
| Py-GC-MS, one pyrolysis product | tattoo_pigment_ms | CC0-1.0 | 136 |
| Py-GC-MS, total ion curve | agri_plastics | CC-BY-4.0 | 53 |
| Py-GC-MS, total ion curve | pe_soil_pygcms | none stated | 25 |
| Py-GC-MS, total ion curve | pu_foam | CC-BY-4.0 | 12 |
| Pyrolysis-DART MS | purdue_dart | CC0-1.0 | 70 |
| UV-Vis transmittance | uvvis_pla | CC-BY-4.0 | 8 |
| UV-Vis transmittance | uvvis_pmma | CC-BY-4.0 | 3 |
| WAXS | furanoate | CC-BY-4.0 | 249 |
| WAXS | pu_foam | CC-BY-4.0 | 4 |
| WAXS | waxs_gypsum | CC-BY-4.0 | 1916 |
| WAXS | waxs_pla_pe | CC-BY-4.0 | 5 |
| X-ray absorption (EELS Data Base) | eelsdb | ODbL-1.0 | 21 |
