# Sources of the added techniques

Written by `python -m agents.technique_report`. The spectra are not in the public repository.

| source | what | by | licence | shared publicly allowed |
|---|---|---|---|---|
| [pe_soil_pygcms](https://zenodo.org/records/12697969) | Pyrolysis GC-MS of eight plastics, for microplastics in soil. The record states no licence. For training here only (Finn, 25 December 2026), never shared. The detector was overloaded in about a quarter of the scans; single products are read on the clean flank of their peak. | Bartnick, Rodionov, Oster, Löder, Lehndorff | none stated | no |
| [agri_plastics](https://zenodo.org/records/13980629) | Plastic films and nets used in farming: pyrolysis GC-MS, MALDI-TOF, GPC. Total ion curves only: the deposit leaves out the masses. | Institute of Polymers, Composites and Biomaterials | CC-BY-4.0 | yes |
| [pu_foam](https://zenodo.org/records/23689334) | Aliphatic polyurethane foam aged 0 to 8 years: pyrolysis GC-MS, MALDI-TOF, solid-state NMR, WAXS.  | Sklenickova, Abbrent, Kockova, Mahun, Kobera, Pokorný, Hodan, Medeiros, Bala, Oga, Kubatova, Beneš | CC-BY-4.0 | yes |
| [purdue_dart](https://purr.purdue.edu/publications/3127) | Pyrolysis-DART mass spectra of PE, PP, PS, PVC and three waste plastics (10.4231/h8nn-ca98).  | Halpern, Laskin | CC0-1.0 | yes |
| [eelsdb](https://eelsdb.eu) | EELS Data Base. Open Database License: name the database (Ewels et al. 2016, 10.1017/S1431927616000179) and the paper of each spectrum; a database made from it keeps the same licence (https://eelsdb.eu/license/). | named per spectrum | ODbL-1.0 | yes |
| [libs_aged_mp](https://zenodo.org/records/16902857) | LIBS of PE, PS and PVC microplastics, new and aged, with and without Cd, Cr, Pb.  | Kočenda, Modlitbová, Holub, Kalčikova, Janja, Mark, Ula, Brunnbauer, Limbeck, Pořízka, Kaiser | CC-BY-4.0 | yes |
| [libs_pe_tissue](https://zenodo.org/records/10794134) | LIBS of polyethylene particles.  | Parobková, Holub, Kizovský, Kalčíková, Rozman, Urík, Novotný, Samek, Zikmund, Kaiser, Pořízka | CC-BY-4.0 | yes |
| [libs_steel](https://zenodo.org/records/22040754) | LIBS of rusted certified alloy steels. The deposit numbers the seven steels but doesn't name them. | Sun | CC-BY-4.0 | yes |
| [libs_lithium](https://zenodo.org/records/21805551) | Handheld LIBS of lithium minerals, 52 specimens.  | Paxton, Kessinger, Beck, Wallace, Hermes, Jupalli, Kellar, Diwakar | CC-BY-4.0 | yes |
| [libs_mhc](https://zenodo.org/records/10287455) | Mount Holyoke LIBS library, rock and mineral powders with known oxide content, in air.  | Lepore, Dyar, Ytsma | CC-BY-4.0 | yes |
| [gdoes_alloys](https://zenodo.org/records/23728703) | Glow-discharge emission spectra of certified Al-Si and Cu-Zn alloys. Averaged over the discharge time. | Bittermann, Battistella, Hoffmann, Richter, Riedel, Recknagel, Abad | CC-BY-4.0 | yes |
| [refractiveindex](https://refractiveindex.info) | refractiveindex.info database of optical constants. The shelf of optical-glass makers' catalogues is left out: its glasses have trade names, not compositions. Cite 10.1038/s41597-023-02898-2. | Polyanskiy (database); the paper is named per curve | CC0-1.0 | yes |
| [uvvis_pla](https://zenodo.org/records/15863720) | UV-Vis transmittance of PLA and PLA with lignin.  | Terzopoulou | CC-BY-4.0 | yes |
| [uvvis_pmma](https://zenodo.org/records/17435008) | UV-Vis transmittance of PMMA and PMMA with palladium.  | Cutroneo | CC-BY-4.0 | yes |
| [furanoate](https://zenodo.org/records/19743408) | WAXS of furanoate polyesters and copolyesters.  | Olsen, Rutledge | CC-BY-4.0 | yes |
| [waxs_pla_pe](https://zenodo.org/records/20466241) | WAXS of PLA/PE blend films. The deposit doesn't give the blend ratios. | Impéror-Clerc, Rouzière, Bodin, Ilavsky | CC-BY-4.0 | yes |
| [waxs_gypsum](https://zenodo.org/records/21849209) | WAXS of gypsum, stucco and contaminants such as asbestos. The name is the deposit's; the formula follows the lines in each pattern, because many samples called stucco show gypsum and some called gypsum show the hemihydrate. The wavelength isn't stated; gypsum's lines fall at 11.6, 20.7 and 29.1 degrees, which is copper K-alpha. | Wilhelm, Lotter, Engelmann | CC-BY-4.0 | yes |
| [gpc_pla](https://zenodo.org/records/17306416) | GPC of poly(lactic acid) in THF and DMF.  | Bacova, Asenjo-Sanz, Maturi, Molina | CC-BY-4.0 | yes |
| [gpc_pdlla](https://zenodo.org/records/17294879) | GPC of poly(D,L-lactide).  | Bacova, García Laynez, Vlassopoulos, Molina | CC-BY-4.0 | yes |
| [polymer_nmr](https://zenodo.org/records/11393067) | 13C NMR of ABS and polypropylene grafted with maleic anhydride.  | Lorber, Slapnik, Pulko, Nardin, Pušnik Črešnar, Glamočak, Slatinek, Petrič | CC-BY-4.0 | yes |

The pyrolysis runs of the two sources alm_pygcms and tattoo_pigment_ms are copied from the mass spectrum table; see data/molecules/SOURCES.md.

## Looked at and not used

- **Zenodo 14049442 (UV-Vis spectra of dyes)**: The file is named "Eastman Confidential". Not downloaded.
- **Mendeley cz6grt32vp (pyrolysis GC-MS of plastic mixtures)**: CC BY 4.0, but the instrument files are damaged in the deposit: every zero byte was replaced by a space.
- **Zenodo 19649186, figshare 11861664 (pyrolysis GC-MS of microplastics)**: Runs that record only one or a few chosen ions. They measure amounts and are no fingerprint.
- **Zenodo 17431535, 10932395; Bologna 9040**: Result tables, no spectra.
- **Zenodo 4840613 (EELS of plastics)**: The same seven spectra are in the EELS Data Base; one copy is kept.
- **Zenodo 22807188, 18802205 (LIBS of PP, PLA, polyimide)**: Only a window of 22 nm or less around one or two lines.
- **Zenodo 19891045 (pyrolysis GC-MS of plaque)**: No files.
- **Auger electron spectra**: No open set of measured spectra of solids was found. NIST's Auger data are Standard Reference Data and may not be stored.
- **Atomic absorption (AAS)**: Published as concentrations, not as spectra. An elemental analysis can be compared with the known compositions of alloys and fillers instead.
- **Small-angle X-ray and neutron scattering, micro-CT**: Open sets are about shape and structure of one sample, not a library of named materials.
- **EBSD**: Open sets are large and cover a handful of phases (nickel, silicon, aluminium, steel, zirconium hydrides, quartz). EBSD names a phase by matching a pattern to a crystal structure, for which the structure library is there.
