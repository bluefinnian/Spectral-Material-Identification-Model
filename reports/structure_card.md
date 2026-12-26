# Checking a proposed structure

For a chemist who made something and wants to know whether the spectra agree with the structure on paper. `python -m ident.structure SMILES --c13 ... --h1 ... --mz ...`, or `--proposed SMILES` in `ident.identify`. The compound does not have to be in any library.

**What it says.** CONSISTENT: it fits and none of the close isomers the tool makes fits nearly as well. CONSISTENT, NOT SETTLED: it fits, and here are the isomers that fit too. ANOTHER FITS BETTER. DOESN'T FIT. CAN'T TELL. Every measured signal is listed with the predicted one, and the answer ends with what to measure next. It never says "proven".

## Tested on papers it had not seen

4,000 published molecules from 1,648 papers from 2010 to 2024, each with its 13C and 1H list as printed. None of these papers was used to teach or tune anything, and neither was any spectrum of these molecules from another source (compared without stereochemistry). Related compounds can still be in the training set.

This is the second round. The first, on 6,000 other molecules of the same papers, asked only about isomers. A check by hand then showed that it accepted benzoic acid for the spectra of its methyl ester, so structures with a group missing or too many were added, the limits were set again on the validation papers, and the numbers below come from molecules no earlier round had used. They were scored once.

**The finished tool, with both spectra.** It was asked about 2,000 of these molecules, first with the right structure and then with wrong ones, without being told the right one:

| Structure proposed | Asked | CONSISTENT | NOT SETTLED | CAN'T TELL | ANOTHER FITS BETTER | DOESN'T FIT | Right one named as fitting better |
|---|---|---|---|---|---|---|---|
| **the right one** | 2,000 | 60.7 % | 28.0 % | 7.8 % | 1.2 % | 2.2 % |  |
| a random real molecule of the same formula | 1,643 | 0.2 % | 0.4 % | 3.3 % | 2.0 % | 94.0 % | 2 % |
| the most similar real molecule of the same formula | 1,776 | 1.5 % | 4.1 % | 13.0 % | 14.4 % | 67.0 % | 15 % |
| ester turned round | 484 | 0.0 % | 1.2 % | 2.5 % | 33.9 % | 62.4 % | 95 % |
| amide turned round | 161 | 0.0 % | 4.3 % | 3.1 % | 46.0 % | 46.6 % | 91 % |
| a group moved to the next atom | 1,174 | 0.2 % | 4.9 % | 4.3 % | 48.9 % | 41.7 % | 87 % |
| a group moved on an aromatic ring | 1,504 | 0.1 % | 7.6 % | 6.9 % | 71.4 % | 13.9 % | 83 % |
| the other E/Z isomer (without the coupling rule) | 205 | 0.0 % | 51.2 % | 13.7 % | 32.7 % | 2.4 % | 33 % |
| a group missing (another formula) | 1,938 | 1.7 % | 1.7 % | 12.8 % | 0.4 % | 83.5 % | 0 % |
| a group too many (another formula) | 1,931 | 0.1 % | 0.8 % | 6.0 % | 0.7 % | 92.5 % | 0 % |

Read the first row for false alarms and the others for misses. For the made isomers the test is easier than life in one way: the right structure is one step away from the wrong one, so it is among the isomers the tool tries. The rows of real isomers and of another formula don't have that help. An exact mass (`--mz`) settles another formula at once; it was left out here.

**What each spectrum adds**, for all 4,000 molecules:

| Answer for the right structure | 13C | 1H | both |
|---|---|---|---|
| CONSISTENT | 49 % | 20 % | 60 % |
| CONSISTENT, NOT SETTLED | 37 % | 37 % | 28 % |
| CAN'T TELL | 9 % | 40 % | 9 % |
| ANOTHER FITS BETTER (wrong answer) | 1 % | 1 % | 1 % |
| DOESN'T FIT (wrong answer) | 3 % | 2 % | 2 % |

| Wrong structure put forward | Structures | DOESN'T FIT, from 13C | from 1H | from both | Right one fits better, both | clearly (95 %), both | wrong one clearly better, both |
|---|---|---|---|---|---|---|---|
| a random real molecule of the same formula | 3,319 | 94 % | 86 % | 94 % | 100 % | 99 % | 0 % |
| the most similar real molecule of the same formula | 3,551 | 70 % | 56 % | 67 % | 98 % | 92 % | 0 % |
| ester turned round | 1,108 | 56 % | 36 % | 54 % | 99 % | 96 % | 0 % |
| amide turned round | 356 | 39 % | 29 % | 39 % | 97 % | 88 % | 0 % |
| a group moved to the next atom | 9,332 | 27 % | 22 % | 29 % | 98 % | 87 % | 0 % |
| a group moved on an aromatic ring | 11,413 | 29 % | 8 % | 16 % | 96 % | 81 % | 1 % |
| the other E/Z isomer (shifts alone, without the coupling) | 492 | 4 % | 5 % | 3 % | 83 % | 33 % | 1 % |
| a group missing (another formula) | 7,547 | 39 % | 89 % | 89 % | 98 % | 89 % | 0 % |
| a group too many (another formula) | 7,676 | 25 % | 92 % | 93 % | 98 % | 84 % | 0 % |

"Right one fits better" compares the two directly, for the same spectra. A random pick would give 50 %. The tool makes 6 isomers for an average molecule, and with both spectra the right structure comes first among all of them 89 % of the time.

| Molecules | Tested | Right one kept (not called wrong) | Similar real isomer called DOESN'T FIT | Right one first among the isomers the tool makes |
|---|---|---|---|---|
| all | 4,000 | 97 % | 67 % | 89 % |
| looks like a natural product | 155 | 97 % | 83 % | 86 % |
| more than 35 heavy atoms | 310 | 94 % | 62 % | 69 % |
| up to 20 heavy atoms | 1,666 | 97 % | 68 % | 95 % |

"Looks like a natural product" is a likeness score above 1 (Ertl 2008), not a list of isolated compounds.

**Isolated natural products.** 72 compounds from the Natural Products Magnetic Resonance Database (NP-MRD), none of them taught, solvent not given to the tool. The right structure was CONSISTENT for 36 %, NOT SETTLED for 47 %, CAN'T TELL for 17 % and never turned down. With so few compounds, the true rate of wrong refusals could still be about 4 %. The most similar real natural product of the same formula was called CONSISTENT in 5 of 52 cases, more often than among made compounds. In three of the five a methyl group sits on another nitrogen (relatives of theophylline), in one a double bond sits elsewhere in a long fatty chain. The tool does not make such isomers itself, so give them with `--instead`.

This is the second scoring of that set. In the first, on 171 compounds, 29 % of right structures were refused. The refused ones shared the same shifts across unrelated molecules: exactly 131.13 ppm stands in the tables of 101 of 456 compounds. We take those tables to be computed, though the download does not say so. Tables with many repeated values were then left out, by a rule that does not look at the tool's answers but was written after seeing them.

About 1 in 50 structures in the source is wrong, by its authors' own check, so some of the right structures called wrong may deserve it. The published structure is the authors' claim, not a certainty.

## Predicted shifts

A network of 1.1 million weights reads the bond graph. It learned from 707,555 samples (648,444 molecules). On 49,245 test molecules the typical (median) error is 0.39 ppm for 13C and 0.049 ppm for 1H, the mean error 0.97 and 0.099 ppm. NMRexp does not say which atom a signal belongs to, so signals were paired in order of shift. That makes these errors look somewhat smaller than an atom-by-atom comparison would.

## The other evidence

- **Mass.** An exact mass confirms the formula and nothing more: every isomer has the same one. A mass that is off overrules a good NMR fit.
- **E or Z.** The shifts alone often can't settle it. An H-H coupling of 14 to 18 Hz says E: of 2,111 test spectra with it, 2,068 belong to molecules drawn as E. A coupling near 10 Hz is mentioned and not used. The rule was fixed before this count, the choice to use only its E half after it.
- **MS/MS** is a clue and does not change the answer. Pieces of the right structure explain more of the spectrum than pieces of the most similar isomer in 59 % of 500 cases (equal in 20 %), and more than those of a random isomer in 72 %.
- **Infrared** is a clue and does not change the answer. It was tested on measured spectra of 623 compounds from 24 chemists; the limits were set on 1,148 other compounds from 28 other chemists. Most of both groups worked at one institute. A spectrum speaks against the right structure in 14 % of cases, against a random other molecule in 59 %, and against the most similar published isomer in only 22 % of 86. From a typed band list the figures are 10 %, 39 % and 11 %. So it finds a missing or an unexpected group, and rarely tells isomers apart.

| Group | Molecules with it | Seen when it is there, spectrum | band list | Claimed when it is not there, spectrum | band list |
|---|---|---|---|---|---|
| C=O | 209 | 91 % | 99 % | 2 % | 3 % |
| C=O next to O (ester, acid, lactone, carbamate) | 72 | 94 % | 87 % | 2 % | not claimed |
| nitrile | 29 | 45 % | 41 % | 3 % | 5 % |
| azide | 7 | 86 % | 86 % | 1 % | 3 % |
| terminal alkyne C-H | 6 | 100 % | 71 % | 2 % | not claimed |
| nitro | 16 | 100 % | 96 % | not claimed | not claimed |
| O-H or N-H | 193 | 94 % | 86 % | 2 % | not claimed |

The textbook ranges used before this test did badly: on the same spectra they spoke against 29 % of right structures, partly because they did not count a C=O inside an aromatic ring (coumarins, pyridones), and most asked only for any band at all in a wide range. The nitrile band was missed in more than half of the test compounds that have one, so its absence no longer counts against a structure. That was decided after seeing the test, and the three figures above were counted again with it; before it they were 17, 62 and 22 % for spectra. Groups with few compounds here (azide, alkyne, nitro) are uncertain.

## What it can't do

- Tell diastereomers or enantiomers apart. It reads no stereochemistry except E/Z.
- See a mixture. It names common solvents and impurities, and lists signals it can't explain.
- Judge structures with more than 90 heavy atoms, salts, or most metal complexes. Unusual ring systems and elements are predicted less well, and their error bars should be wider, but this was not tested on its own.
- Read raw spectra. It needs peak lists with the number of hydrogens for 1H.
- Rule out what nobody thought of. It compares with the isomers it makes and those given with `--instead`, not with every possible structure.

## Data and licences

NMRexp (Wang and Zhu, Zenodo 17296666, CC BY 4.0) and nmrshiftdb2 without its SDBS and computed spectra. Contains information from nmrshiftdb2 (www.nmrshiftdb.org), which is made available under the nmrshiftdb2 Database License; that licence asks that software relying on the data be open source, which this is. NP-MRD (np-mrd.org, CC BY-NC 4.0) was used only for the test of natural products, and the Chemotion infrared collection (Jung and others, 10.22000/OGoEQGlsZGElrgst, CC BY-SA 4.0) only to set and test the infrared limits; their data are not in the repository. The files in `data/structure/` are network weights, small tree models and limits. They hold no spectra, so this part of the tool works straight from the repository.
