# Fracture classifier card

**Forced to choose, it is right on 75 % of 661 crops from specimens it has never seen (71 to 79 %). When it names a mode it is right 90 % of the time (81 to 96 %). It names one for 38 % of the crops that show one. It stays silent on 95 % of 1,681 pictures that aren't fracture surfaces.**

Kappa with a second person: **none. No second person has labelled the crops, so every score here measures agreement with one labeller**. Label 1 was made by Claude, an AI model, by looking at the crops twice (the unclear nylon crops added later only once). For some doubtful crops from papers it also read the caption, so label 1 is not fully independent of the authors' own wording.

**Against the authors' own words:** Where a source paper states a mode and the label names one, they are the same for 86 of 99 crops: 69 of 71 for the metal modes, but only 17 of 28 for brittle against ductile plastic. For 43 % of the 175 crops with a stated mode, the label says cannot tell. This is not a kappa: [author_check.md](author_check.md) has the rules, every disagreement and why the figure is flattered.

**On a new laboratory it does much worse.** Before the irradiated nylon 12 set was added, the earlier model (621 crops) was tried on it: 36 crops, 12 specimens, half of them fibre-filled, from a laboratory and a microscope it had never seen. Forced to choose, it was right on 33 %. It named a mode for 6 crops and was right on 3. The set is small and I chose its crops, but this is the better guess for a part from your bench. Those crops have since been added to the training set, so there is no untouched laboratory left until the blind test.

## Per-class recall

| Class | Crops | Specimens or papers | Recall, forced (95 % interval) | Recall, may abstain | Recall, no fine-tuning | Right when named |
|---|---|---|---|---|---|---|
| ductile overload (dimples) | 148 | 33 | 94 % (85 to 99) | 64 % | 93 % | 93 % |
| cleavage | 55 | 13 | 78 % (47 to 91) | 20 % | 65 % | 73 % |
| intergranular fracture | 22 | 13 | 86 % (68 to 97) | 45 % | 68 % | 100 % |
| fatigue (striations or beach marks) | 53 | 25 | 81 % (69 to 91) | 21 % | 74 % | 92 % |
| crazing-led brittle fracture of a plastic | 57 | 31 | 65 % (51 to 78) | 18 % | 68 % | 91 % |
| ductile tearing of a plastic | 49 | 31 | 73 % (60 to 85) | 20 % | 76 % | 71 % |
| cannot tell | 277 | 124 | 65 % (58 to 73) | 94 % | 71 % | 52 % |

Five folds, and no specimen, paper or test series is on both sides. "No fine-tuning" is a logistic regression on the frozen network. It reaches 76 % overall against 75 %, so **fine-tuning the last stage brought no gain here**. The fine-tuned model stays the main one, because that was fixed before the first run. Always saying the largest class gives 42 %.

## Confusion matrix

![Confusion matrix](figures/fracture_confusion.png)

| Label 1 \ answer | dimple | cleavage | intergranular | fatigue | plastic, brittle | plastic, ductile | cannot tell |
|---|---|---|---|---|---|---|---|
| dimple | 94 | 0 | 0 | 0 | 0 | 0 | 54 |
| cleavage | 1 | 11 | 0 | 0 | 0 | 0 | 43 |
| intergranular | 0 | 0 | 10 | 0 | 0 | 0 | 12 |
| fatigue | 0 | 0 | 0 | 11 | 0 | 0 | 42 |
| plastic, brittle | 0 | 0 | 0 | 0 | 10 | 0 | 47 |
| plastic, ductile | 0 | 0 | 0 | 0 | 0 | 10 | 39 |
| cannot tell | 6 | 4 | 0 | 1 | 1 | 4 | 261 |

## Calibration

![Calibration](figures/fracture_calibration.png)

Expected calibration error 0.06. Eight equal groups of crops, bars are 95 % intervals. For each fold the temperature, the probability limit (between 0.87 and 0.92) and the distance limit come from the other four folds. The models that made those four folds' predictions had seen this fold's crops, a small leak into three numbers.

## Pictures it must not answer

NFFA-EUROPE SEM set, 1,681 of about 22,000 images in 10 categories, never used in training or for a limit. Average over the five models.

| Category | Images | Abstains |
|---|---|---|
| Particles | 180 | 80 % |
| Biological | 125 | 88 % |
| Films Coated Surface | 90 | 92 % |
| Porous Sponge | 65 | 95 % |
| Nanowires | 180 | 95 % |
| Fibres | 55 | 95 % |
| Powder | 86 | 96 % |
| Patterned surface | 495 | 99 % |
| MEMS devices and electrodes | 270 | 99 % |
| Tips | 135 | 100 % |

When it does answer, it most often says plastic, brittle (85 %) or intergranular (9 %).

## What to distrust

| Source | Crops | Specimens or papers | Right if forced | Right when it names a mode | Names a visible mode |
|---|---|---|---|---|---|
| nylon 12, irradiated | 36 | 12 | 39 % | 56 % | 25 % |
| figures from papers | 350 | 154 | 75 % | 96 % | 24 % |
| steel tests in hydrogen | 206 | 10 | 80 % | 90 % | 60 % |
| Ti-6Al-4V fatigue | 47 | 4 | 79 % | 75 % | 17 % |
| polyamide 12 | 22 | 8 | 95 % | n/a | 0 % |

- **Class and source go together.** 88 % of the intergranular, fatigue and brittle-plastic crops come from papers, and most dimple and cleavage crops come from one steel deposit. Part of the score may be the look of a source. All crops are brought to the same brightness and contrast to weaken that.
- **"Specimen" is coarse.** For the steel it means one alloy in one gas, because the files don't name specimens. For figures it means one paper.
- **The steel deposit has labels of its own.** On the 148 crops where I say dimple or cleavage and its authors say ductile or brittle, we agree on 100 %. That is a check of my labels, not the second-person kappa.
- **Ti-6Al-4V fatigue is mostly unusable for this.** Striations are rarely visible at the resolution of those scans, so only 6 of its 47 crops are labelled fatigue, whatever the test was.
- **Paper figures show textbook examples.** A photo of a real broken part is harder.

Depositor labels against label 1 for the steel crops:

| Label 1 | Brittle | Ductile | Mixed |
|---|---|---|---|
| cannot tell | 26 | 8 | 15 |
| cleavage | 39 | 0 | 4 |
| dimple | 0 | 109 | 5 |
