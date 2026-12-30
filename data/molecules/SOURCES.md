# Sources of the mass spectra and NMR spectra

PubChem itself measured none of them: it shows what these and other contributors send in. The spectra were taken from the contributors' own open files.

| source | title | by | licence | note |
|---|---|---|---|---|
| [massbank](https://zenodo.org/records/24082491) | MassBank, release 2026.11 | MassBank consortium; every record names its own authors | per record | Licence is per record: CC BY, CC0, CC BY-SA, CC BY-NC, CC BY-NC-SA, dl-de/by-2-0. CC BY-NC-ND: for training only, never shared in any changed form. |
| [massbank_pubchem](https://zenodo.org/records/24100740) | MassBank to PubChem deposition files | LCSB-ECI, PubChem and the MassBank consortium | CC-BY-4.0 | The list from which MassBank spectra are put into PubChem. Used to check that a spectrum here is one PubChem shows. |
| [pubchemlite](https://zenodo.org/records/24777699) | PubChemLite for Exposomics, 27 November 2026 | LCSB-ECI and PubChem | CC-BY-4.0 | About half a million PubChem compounds with number, name and structure. Gives the PubChem numbers that MassBank does not. |
| [recetox_exposome](https://zenodo.org/records/14285896) | RECETOX Exposome HR-[EI+]-MS library | Price et al., RECETOX, Masaryk University | CC-BY-NC-4.0 | Zenodo's licence field says CC BY 4.0, the description and every record say CC BY-NC. The stricter one is applied. |
| [recetox_metabolome](https://zenodo.org/records/14291323) | RECETOX Metabolome HR-[EI+]-MS library | Biomarker Analytical Laboratories, RECETOX, Masaryk University | CC-BY-NC-4.0 | Same licence conflict, same choice. Most of these are silylated derivatives, not the free molecule; the structure given is the derivative's. |
| [plastic_migrants](https://zenodo.org/records/20276854) | Mass spectral library of plastic migrants (GC-DBDI-HRMS) | Blázquez-Martín, Jiménez-Salcedo, García-Barrasa, Tena | CC-BY-4.0 |  |
| [polymer_oligomer_ms](https://zenodo.org/records/13134611) | HPLC-MS and MS/MS of PLA, PCL and PET oligomers | Douki | CC-BY-4.0 |  |
| [tattoo_pigment_ms](https://zenodo.org/records/4998084) | Pyrolysis GC-MS libraries of tattoo pigments and polymers | Schreiver, Hutzler, Luch | CC0-1.0 |  |
| [alm_pygcms](https://zenodo.org/records/17401864) | Thermodesorption and pyrolysis GC-MS of PS and PVC | Luthi-Maire, Rondinelli, Kaur, diCenzo, Greener, Gigault | CC-BY-4.0 | 8.7 GB of raw runs. 18 pyrolysis runs were taken out of the two zip files, one or two per temperature. |
| [nmrshiftdb2](https://nmrshiftdb.nmr.uni-koeln.de) | nmrshiftdb2, files of 2026-03-15 | nmrshiftdb2 contributors; submitter and literature reference on every spectrum | nmrshiftdb2 Database License | The open database licence (ODbL) plus one condition: software that relies on the data must be under an OSI-approved open-source licence. A database made from it stays under the same licence. The spectra submitted under the name sdbs are left out: they come from the Japanese SDBS database, whose own terms forbid bulk reuse, and this licence says it does not cover the contents. |
| [nmrexp](https://zenodo.org/records/17296666) | NMRexp, experimental NMR data read from supporting information, 2010 to 2024 | Wang, Zhu; the paper is named on every spectrum | CC-BY-4.0 | Peak lists that software read out of papers. The authors checked samples of it and report 98 % of the structures right, so about 1 in 50 is on the wrong molecule. |
| [mona](https://mona.fiehnlab.ucdavis.edu) | MoNA, seven electron-impact spectra | named per spectrum | CC-BY-4.0 | Read in a browser on 25 December 2026 for molecules that no other source had. Peaks below 0.5 % of the largest were dropped and m/z is rounded to 0.1. PubChem gives the licence as CC BY 4.0. MoNA's computed spectra were not taken, although PubChem lists some of them as experimental. |
| [hmdb](https://hmdb.ca) | Human Metabolome Database, NMR line lists as PubChem shows them | Human Metabolome Database (no person named) | HMDB terms (non-commercial) | Read in a browser on 25 December 2026 for molecules without a 1H or 13C spectrum. Free to use; commercial use needs permission. For training only, not for sharing: the instruments suggest that most came from SDBS. 1H lists hold every line of a multiplet, not its centre. Lines below 2 % were dropped. |

Contains information from nmrshiftdb2 (www.nmrshiftdb.org), which is made available under the nmrshiftdb2 Database License.

The structure check (`ident/shifts.py`) learned from about half of the papers in the full NMRexp table of 3.37 million spectra; the corpus tables hold only the molecules other sources have too. No spectrum of it is in the repository.

## Looked at, not used

- **SpectraBase (Wiley)**: PubChem shows pictures of and links to its spectra. Its agreement (section 4e) forbids machine learning use, so it is out even for private training.
- **SDBS**: Terms cap downloads per day and forbid bulk collection. View only.
- **NIST WebBook and NIST mass spectral library**: Standard Reference Data. NIST's notice forbids storing it in a retrieval system without permission, so it is out even for private training. The copy on Zenodo (12786324) is not used either.
- **BMRB metabolomics**: The data policy says free of charge, but gives no licence.
- **NP-MRD**: "Creative Commons Attribution-NonCommercial 4.0 International License" (its About page). Used only to test the structure check on isolated natural products, never shared. Many of its assignment tables repeat the same shifts across unrelated molecules and look computed, though nothing in them says so; ident/structure_test.py leaves those out.
- **Chemotion infrared collection**: (10.22000/OGoEQGlsZGElrgst): "Creative Commons Attribution Share Alike 4.0 International", 4,183 measured spectra of organic compounds. Downloaded by hand on 26 December 2026; sets and tests the infrared limits of the structure check. Not in the repository.
- **Chemotion mass spectrometry collection**: (10.35097/1663): "Creative Commons Attribution Non Commercial Share Alike 4.0 International", 599 sets. Downloaded by hand on 30 December 2026 and prepared for corpus version 7, see SOURCES_7.md.
- **Zenodo 18386647 (pyrolysis GC-MS of pristine and aged polymers)**: CC BY-NC-SA 4.0, but the deposit holds one small PDF and no spectra.
- **Zenodo 12697969 (pyrolysis of plastics in soil)**: No licence in the record.
