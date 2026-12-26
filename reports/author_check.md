# Our fracture labels against what the sources state

**Where a paper states a fracture mode and our label names one, the two are the same for 86 of 99 crops (87 %, 78 to 94 %). For 43 % of the crops with a stated mode, our label says "cannot tell".** **The gap is in the plastics: 69 of 71 are the same for the four metal modes, but only 17 of 28 for brittle against ductile plastic.** In the steel deposit they are the same for 148 of 148, and our label says "cannot tell" for 19 %.

This is agreement with the authors' own words about their figures, by the [rules](author_check_rules.md) written before the comparison. **It is not a second labeller and not Cohen's kappa.** No second person has labelled the crops.

| Authors state | Crops | Papers or test series | Same, of those our label names | Agreement (95 % interval) | Our label: cannot tell |
|---|---|---|---|---|---|
| **Papers, all** | 175 | 93 | 86 of 99 | 87 % (78 to 94) | 76 (43 %) |
| dimple | 27 | 19 | 16 of 17 | 94 % (80 to 100) | 10 (37 %) |
| cleavage | 10 | 4 | 6 of 6 | 100 % (100 to 100) | 4 (40 %) |
| intergranular | 22 | 13 | 10 of 11 | 91 % (70 to 100) | 11 (50 %) |
| fatigue | 61 | 29 | 37 of 37 | 100 % (100 to 100) | 24 (39 %) |
| plastic, brittle | 31 | 25 | 11 of 16 | 69 % (44 to 93) | 15 (48 %) |
| plastic, ductile | 24 | 16 | 6 of 12 | 50 % (17 to 82) | 12 (50 %) |
| **Steel deposit** (ductile or brittle) | 182 | 10 | 148 of 148 | 100 % (100 to 100) | 34 (19 %) |

Splitting plastics from metals was decided after seeing the table. The metal modes include a few ceramics. Intervals are bootstrapped over papers or test series. An interval of 100 to 100 only says that no disagreement was seen.

## Papers: stated mode against our label

| Authors \ our label | dimple | cleavage | intergranular | fatigue | plastic, brittle | plastic, ductile | cannot tell |
|---|---|---|---|---|---|---|---|
| dimple | 16 | 0 | 1 | 0 | 0 | 0 | 10 |
| cleavage | 0 | 6 | 0 | 0 | 0 | 0 | 4 |
| intergranular | 0 | 1 | 10 | 0 | 0 | 0 | 11 |
| fatigue | 0 | 0 | 0 | 37 | 0 | 0 | 24 |
| plastic, brittle | 0 | 1 | 0 | 0 | 11 | 4 | 15 |
| plastic, ductile | 0 | 0 | 0 | 0 | 6 | 6 | 12 |

## Every disagreement

| Source | Image | Authors | Our label | What the statement rests on |
|---|---|---|---|---|
| PMC7078803 | PMC7078803__materials-13-00819-g009_p0 | plastic, brittle | plastic, ductile | craze formation observed on the fracture surface |
| PMC11340943 | PMC11340943__pone.0307485.g014_p5 | plastic, ductile | plastic, brittle | ductile fracture of the PA6 samples with the rough surface |
| PMC7835918 | PMC7835918__materials-14-00466-g011_p2 | plastic, brittle | plastic, ductile | failed in a 'ductile' manner (1st); brittle fracture mechanism (3rd and 6th) |
| PMC7078803 | PMC7078803__materials-13-00819-g009_p1 | plastic, brittle | plastic, ductile | craze formation observed on the fracture surface |
| PMC10995670 | PMC10995670__d4ra00757c-f9_p2 | plastic, ductile | plastic, brittle | relatively flat, brittle fracture (a); ductile fracture and wire drawing (blends) |
| PMC8434476 | PMC8434476__materials-14-04946-g006_p1 | intergranular | cleavage | showing an intergranular fracture |
| PMC10995670 | PMC10995670__d4ra00757c-f9_p1 | plastic, ductile | plastic, brittle | relatively flat, brittle fracture (a); ductile fracture and wire drawing (blends) |
| PMC11596402 | PMC11596402__materials-17-05667-g016_p4 | dimple | intergranular | (b) intergranular creep failure; (c) ductile creep fracture; (e) ductile fracture |
| PMC9099483 | PMC9099483__materials-15-03191-g005_p3 | plastic, brittle | plastic, ductile | brittle fracture surface |
| PMC11340943 | PMC11340943__pone.0307485.g014_p7 | plastic, ductile | plastic, brittle | ductile fracture of the PA6 samples with the rough surface |
| PMC13028022 | PMC13028022__micromachines-17-00303-g005_p3 | plastic, ductile | plastic, brittle | dimple structures, hallmarks of ductile fracture |
| PMC12296061 | PMC12296061__gels-11-00482-g009_p1 | plastic, ductile | plastic, brittle | smooth, brittle fracture planes (a); transition from brittle to ductile failure (b) |
| PMC13302347 | PMC13302347__jfb-17-00297-g013_p0 | plastic, brittle | cleavage | Classic Mirror-Mist-Hackle |

No label was changed because of this comparison.

## What this can't show

- **The agreement on papers is flattered.** For some doubtful crops Claude had read the caption when it made the label, and which ones was not recorded. The steel deposit's own labels were in the same table as the crops, but were not used for labelling.
- **One reader on both sides.** Claude made the labels and also read the statements, with the labels hidden. Many statements are shortened in the file, not quoted word for word.
- **An author describes a figure or a specimen, and a label describes one crop.** A crop can miss the feature the authors mean.
- **Brittle against ductile plastic is the weakest pair of labels.** The authors' words are loose there too: crazing leaves drawn fibrils, and a rough surface is called ductile in some papers. Treat the classifier's answer on plastics with matching care.
- **Only 175 of 350 paper crops have a usable statement.** The others show panels the authors don't describe, name two modes, or only name the test.
- **The steel deposit says only ductile or brittle.** It can't check any finer distinction, and "brittle" was read as cleavage.
