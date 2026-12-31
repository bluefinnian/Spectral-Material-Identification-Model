# Sources of the molecule data added for version 7

Written by `python -m agents.molecules7 sources`. Every spectrum also carries its own licence, authors and address. None of the spectra are in this repository.

| source | title | by | licence | note |
|---|---|---|---|---|
| [lotus](https://zenodo.org/records/7534071) | LOTUS, natural products and the organisms they were found in | Rutz, Bisson, Allard and the LOTUS initiative | CC-BY-4.0 |  |
| [coconut](https://zenodo.org/records/18292369) | COCONUT, release of December 2025, with size-normalised spacial scores | Magalang, Greiner; COCONUT by Sorokina, Steinbeck and others | CC-BY-4.0 | A collection of 60 lists. Some of its molecules are synthetic, so the column in_lotus, which names an organism and a paper, is the stricter sign. |
| [msnlib](https://zenodo.org/records/23494858) | MSnLib, second-stage spectra (version 8, as one table) | Brungs, Schmid, Pluskal and others; table by Visani | CC-BY-4.0 | Commercial and public compound collections measured on one Orbitrap ID-X. Left out: the drug and bioactive collections (drugs are paused), merged and pseudo spectra, chimeric spectra, and wells that match more than one compound. |
| [gnps](https://zenodo.org/records/19217442) | GNPS and MoNA spectra, cleaned with matchms | GNPS and MoNA contributors, named on every spectrum; cleaned by Visani | per record | Only the parts that no other source here holds: the reference libraries of GNPS (CC0) and the experimental spectra of MoNA (CC BY 4.0 unless the record says otherwise). Left out: MassBank and MSnLib copies, spectra named by similarity and not with a standard, computed spectra, and drug collections. |
| [flavonoids_ms](https://zenodo.org/records/16762591) | In-house MS/MS library of flavonoids and prenylated flavonoids | Rypar, Molčanová, Valkova, Hromadkova and others | CC-BY-4.0 |  |
| [recetox_esi](https://zenodo.org/records/6325572) | RECETOX Exposome HR-[ESI]-MS library, pesticides | Biomarker Analytical Laboratories, RECETOX, Masaryk University | CC-BY-NC-4.0 | Zenodo's licence field says CC BY 4.0, the description and every record say CC BY-NC. The stricter one is applied. The part on pharmaceuticals was not taken. |
| [etplib_np](https://zenodo.org/records/22960106) | ETPlib, natural products before oxidation | Göldner, Niehaves, Groß, Vitale and others | CC-BY-4.0 | Only the starting compounds, which have a known structure. The oxidation products have only a formula. |
| [npmrd](https://np-mrd.org/downloads) | NP-MRD, assignment tables of natural products | NP-MRD depositors and curators | CC-BY-NC-4.0<br>"This work is licensed under a Creative Commons Attribution-NonCommercial 4.0 International License." | Only the tables sent in by users. Many of the others repeat shifts across unrelated molecules or give all carbons one shift, and look computed (see ident/structure_test.py). |
| [chemotion_ir](https://doi.org/10.22000/OGoEQGlsZGElrgst) | Chemotion Repository, collection of FT-IR spectra | Jung, Tremouilhac, Punjabi and others; the chemist is named on every spectrum | CC-BY-SA-4.0<br>"CC BY-SA 4.0 Attribution-ShareAlike" | Downloaded by a person, because the site bars automated downloads. |
| [liquid_ir](https://zenodo.org/records/25138987) | Liquid-phase infrared spectra for the identification of compounds in mixtures, measured part | Melle, Nguyen, Lopez, Schwalbe-Koda | CC-BY-4.0 | Only the pure liquids. The ten mixtures and the files EMS, TTE, TFA and EDA, whose short names are not explained in the deposit, are left out. The rest of the deposit is computed and was not taken. |
| [alberts_ir](https://zenodo.org/records/15496312) | Measured spectra of 16 molecules, data for a paper on automated structure elucidation | Alberts, Hartrampf, Laino | CC-BY-4.0 | Infrared only. The 1H and 13C spectra are raw instrument files without peak lists. |
| [chemotion_ms](https://doi.org/10.35097/1663) | Chemotion Repository, mass spectrometry data | Bräse, Jung, Huang, Lin; the chemist is named on every spectrum | CC-BY-NC-SA-4.0<br>"CC BY-NC-SA 4.0 Attribution-NonCommercial-ShareAlike" | Downloaded by a person. The archive's own description and its DOI record name the same licence. The compounds were put on a heated probe as made, so residues and calibration ions can show. The m/z of these scans read about 0.04 % too high (0.1 at m/z 300): compare them at unit mass. |
| [nmrexp](https://zenodo.org/records/17296666) | NMRexp, experimental NMR data read from supporting information, 2010 to 2024 | Wang, Zhu; the paper is named on every spectrum | CC-BY-4.0 | Peak lists that software read out of papers. The authors checked samples of it and report 98 % of the structures right, so about 1 in 50 is on the wrong molecule. |

Where no words are quoted, the licence is the one in the licence field of the Zenodo record.

## Looked at, not used

- **CH-NMR-NP (JEOL), also inside the MARINA deposit (Zenodo 23467495)**: "the copyright of database is held by Dr. Kikuko Hayamizu", "charge free service for all users". No permission to copy is stated, so it waits for one.
- **NAPROC-13**: "No license is needed for academic, nonprofit, and personal use." Nothing is said about taking the whole database, so it waits for a permission.
- **UCB-GLOBES (Zenodo 18176761, CC BY 4.0)**: Electron-impact spectra of compounds in outdoor air and oxidation experiments. Not one of its 25,689 entries has the field for a confirmed match filled in, so the names are likely matches at best.
- **Fluorinated compounds (Zenodo 17744900, CC BY 4.0)**: Mostly copies of GNPS spectra.
- **Plastics from electronic waste (Zenodo 10045296, CC BY 4.0)**: A binary instrument format; compounds were named by a match with the NIST library, not with a standard.
- **MSnLib, drug and bioactive collections**: Drugs are paused.
- **GNPS multiplex synthesis library (about 280,000 spectra after the cap)**: Made by running many reactions in one pot; each product is named by its expected mass and was never isolated, so it does not belong in a reference library.
- **RIKEN plant metabolites, MassBank and other libraries inside the GNPS file**: Held already or taken from their own source; only spectra that differ from the ones held are added.
- **Computed sets (Zenodo 11076756, 16417648, 14770232, 24927199, 25224925, ISDB, the computed part of MARINA)**: Computed, not measured.
- **Copies of NIST data (Zenodo 12786324, 7530397)**: NIST's terms.
- **GNPS suspect and propagated libraries (Zenodo 8282733)**: Named by likeness and not with a standard.
- **WUR Mass Spectral Library (Zenodo 20552933, CC BY 4.0)**: The record lists no files to a program.
- **ATR-FTIR of fuels and 104 pure components (Zenodo 24155485, CC BY-NC 4.0)**: Under embargo.
- **Neuroactive compounds (Zenodo 17039263) and LC-MS of pharmaceuticals (1322488)**: Drugs are paused.
