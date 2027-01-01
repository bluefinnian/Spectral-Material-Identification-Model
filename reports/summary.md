# Material and failure identification: summary

**The blind test has not been run: no part has been collected or measured, so there is no accuracy on real parts to report.** The protocol, the metrics, the answer key form and the scoring script are fixed and in the repo. Until the 20 parts are scored, nothing below shows that the tool works on a real broken part.

## Identification on instruments it has never seen

| Measurement | Library search | Trained model | Held-out records / specimens / sources |
|---|---|---|---|
| Infrared | 81 % (69 to 89) | 77 % (65 to 86) | 3,684 / 1,509 / 66 |
| Raman | 86 % (83 to 88) | 88 % (86 to 90) | 1,566 / 1,421 / 15 |
| Reflectance | 63 % (53 to 73) | 55 % (46 to 66) | 101 / 79 / 3 |
| DSC | 47 % (40 to 54) | 76 % (71 to 80) | 238 / 174 / 29 |
| TGA | 79 % (75 to 83) | 76 % (72 to 80) | 580 / 502 / 68 |

Accuracy if forced to answer, on laboratories the tool never saw, with 95 % intervals. For TGA each source was left out in turn. 313 of the 580 TGA curves are cement, which is easy to tell: without them the search is right on 54 % and the model on 48 %. The model is clearly better than the search in DSC. In the other channels their intervals overlap. The list the tool shows orders infrared and Raman by both together, and puts the right material first in 82 % and 91 %. For spectra the tool answers only where both agree and no material it wasn't taught lies closer: it then answers 73 % of held-out infrared and 64 % of Raman cases, right on 99 % and 99 % of those. That rule was set after a first look at these laboratories, and one odd laboratory can move the figure by ten points. Without a spectrum, DSC never names a material and TGA names only hydrated cement. Materials it was never taught are its weak spot: it stays silent on 84 % of them in infrared and 90 % in Raman, and gives the rest another name, often a close relative's. **A one-time check of the version 3 identifier on 6 new published sets** gave 156 spectra of known plastics: it named 87 %, 133 of 135 right, but on shop products sold as bioplastics only 52 %, 13 of 15 right ([details](new_labs.md)). Most of these sets have since joined the training data. Corpus version 7 (2026-12-30, 42,741 split records, ccb0bbbfeeb0).

## Fracture mode

661 crops from 188 specimens, papers or test series, five folds with none of them on both sides. Forced to choose, the classifier is right on 75 % (71 to 79 %). Allowed to abstain, it names a mode for 38 % of the crops that show one and is right 90 % of the time when it does. **On a laboratory it had never seen it did much worse:** on 36 nylon crops the earlier model was right on 33 % when forced, and on 3 of the 6 it named. Those crops are now in the training set. Fine-tuning brought no gain: a simple classifier on the untouched network gets 76 %. It stays silent on 95 % of 1,681 off-topic SEM images. Label 1 was made by Claude, an AI model, and no second person has checked it, so there is no Cohen's kappa. Where a source paper states a mode and the label names one, they are the same for 86 of 99 crops: 69 of 71 for the metal modes, but only 17 of 28 for brittle against ductile plastic ([details](author_check.md)). This is agreement with the authors' own words, not with a second labeller, and it is flattered because some captions had been read when labelling.

| Label \ answer | dimple | cleavage | intergranular | fatigue | plastic, brittle | plastic, ductile | cannot tell | recall, forced |
|---|---|---|---|---|---|---|---|---|
| dimple (148) | 94 | 0 | 0 | 0 | 0 | 0 | 54 | 94 % |
| cleavage (55) | 1 | 11 | 0 | 0 | 0 | 0 | 43 | 78 % |
| intergranular (22) | 0 | 0 | 10 | 0 | 0 | 0 | 12 | 86 % |
| fatigue (53) | 0 | 0 | 0 | 11 | 0 | 0 | 42 | 81 % |
| plastic, brittle (57) | 0 | 0 | 0 | 0 | 10 | 0 | 47 | 65 % |
| plastic, ductile (49) | 0 | 0 | 0 | 0 | 0 | 10 | 39 | 73 % |
| cannot tell (277) | 6 | 4 | 0 | 1 | 1 | 4 | 261 | 65 % |

Classes and sources overlap: most intergranular, fatigue and brittle-plastic crops come from papers, so part of the score may be the look of the source. The average gap between stated and true probability is 6 points. Details: [fracture_card.md](fracture_card.md).

## How much of a second material it can see

| main \ second | PE | PP | PS | PET | PVC | PA | PLA | PC | PU | calcite | talc | quartz |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PE |  | > 50 | 50 | > 50 | > 50 | 40 | 50 | > 50 | > 50 | 30 | 40 | > 50 |
| PP | > 50 |  | 40 | > 50 | > 50 | > 50 | 50 | > 50 | > 50 |  |  |  |
| PS | > 50 | > 50 |  | 40 | > 50 | > 50 | 50 | > 50 | > 50 | 20 | 40 | > 50 |
| PET | > 50 | 40 | > 50 |  | > 50 | 30 | > 50 | 40 | > 50 | 50 | 40 | > 50 |
| PVC | > 50 | > 50 | 30 | > 50 |  | 40 | 50 | > 50 | > 50 | 40 | > 50 | > 50 |
| PA | > 50 | 50 | 40 | > 50 | > 50 |  | > 50 | > 50 | > 50 |  |  |  |
| PLA | > 50 | 40 | 30 | > 50 | > 50 | 40 |  | > 50 | > 50 |  |  |  |
| PC | > 50 | > 50 | 30 | 40 | 40 | 50 | 30 |  | > 50 |  |  |  |
| PU | 40 | 50 | 30 | 50 | > 50 | 40 | 40 | 40 |  |  |  |  |

Smallest share of the column material found in the row material in 95 % of mixtures, in per cent of the infrared signal, one spectrum, components unknown. **All of it is SYNTHETIC**: mixed on a computer from pure spectra of corpus version 3, 1,500 mixtures for each share and pair on each instrument (500 for PC on one). The filler spectra were taken in reflection, so the last three columns say nothing about ATR. A single spectrum of a real blend will usually name only the main component.

## Three worked cases

| Case | Material | Failure mode | Likely cause | Confidence |
|---|---|---|---|---|
| C1: Plastic test bars, cracked in a plasticiser oil | PC, over 99 % | crazing-led brittle fracture of a plastic, 92 % | Environmental stress cracking | MODERATE |
| C2: Locking pin from a 600 MW steam turbine, broken in service | H11 tool steel (ASTM A681) (stated, not identified) | intergranular fracture, 95 % | Stress corrosion cracking of hard steel in wet steam, often from a fretting pit | LOW |
| C3: Coated technical fabric of unknown make | cannot tell | cannot tell | no cause given | LOW |

Built from published data and marked as demonstrations. Their spectra are in the corpus, so C1 and C3 use an identifier built without those two studies, and the fracture model never saw the images. I picked the cases to show three different outcomes, so they say nothing about how often the tool is right. C3, a lignin-coated PET fabric, had exposed a fault: two weak hints added up to polypropylene. The identifier now answers only when at least one measurement names a material by itself.

## What is still open

**The blind test**, whenever an instrument is available: collect 20 known plastic parts, fill in the answer key, freeze, and only then break and measure them. Two or three filled or blended parts test the matrix above.
