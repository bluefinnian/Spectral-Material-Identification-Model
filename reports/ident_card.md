# Identification card

**Infrared and visible-laser Raman are usable on laboratories the tool has never seen, and combining them helps. The trained model does not clearly beat a plain library search in either. DSC now has a fair search baseline and the model still beats it, but neither is often sure enough to name a material. The tool answers only when model and search agree. On held-out infrared that is 76 % of the records, and 99 % of those answers are right. One spectrum is best read as a shortlist: infrared and Raman of the same plastic together put the right one first in 97 % of the held-out cases, and in 97 % without EVA, which Raman takes for PE. Corpus version 5 changed the accuracy of single spectra little, and wrong infrared names fell from 37 to 26. Powder diffraction is scored beside the other techniques now: on 201 patterns of minerals and compounds it had never seen, the pattern alone puts the right one in the first ten 69 % of the time, and with the elements the tool named 93 and was right on 89.**

Corpus: version 5 of 2026-12-26 (32017 split records, 06f0f0da2b42). All tables below are written by `ident/card.py` from the files in `results/`. Most numbers are one run with seed 0 on one 4-core machine. The SIMULATED alloy limits, the SYNTHETIC infrared limits (three seeds each) and the five-seed table come from a computing cluster and used version 3.

## Old corpus against new

The identifier as delivered on version 4 against this one, on the same held-out records. An answer means that model and search agree.

| Channel | What | Records / sources | Version 4 | Version 5 (95 % interval of the change) |
|---|---|---|---|---|
| Infrared | Library search, right if forced | 3,335 / 47 | 82 % | 82 % (+0.1 to +0.4 points) |
| Infrared | Trained model, right if forced | 3,335 / 47 | 76 % | 78 % (-0.1 to +5.7 points) |
| Infrared | Answers | 3,335 / 47 | 75 % | 75 % |
| Infrared | Right when it answers | 3,335 / 47 | 99 % | 99 % |
| Infrared | Wrong names | 3,335 / 47 | 37 | 26 |
| Infrared | Materials it may not name: names one anyway | 932 / 40 | 26 % | 28 % |
| Raman | Library search, right if forced | 485 / 8 | 70 % | 68 % (-3.6 to -0.2 points) |
| Raman | Trained model, right if forced | 485 / 8 | 76 % | 76 % (-2.1 to +3.4 points) |
| Raman | Answers | 485 / 8 | 50 % | 50 % |
| Raman | Right when it answers | 485 / 8 | 99 % | 99 % |
| Raman | Wrong names | 485 / 8 | 2 | 2 |
| Raman | Materials it may not name: names one anyway | 1,168 / 8 | 11 % | 8 % |
| Reflectance | Library search, right if forced | 42 / 3 | 76 % | 76 % (+0.0 to +0.0 points) |
| Reflectance | Trained model, right if forced | 42 / 3 | 69 % | 69 % (+0.0 to +0.0 points) |
| Reflectance | Answers | 42 / 3 | 40 % | 40 % |
| Reflectance | Right when it answers | 42 / 3 | 94 % | 94 % |
| Reflectance | Wrong names | 42 / 3 | 1 | 1 |
| Reflectance | Materials it may not name: names one anyway | 1,357 / 2 | 2 % | 2 % |
| DSC | Library search, right if forced | 120 / 16 | 62 % | 62 % (+0.0 to +0.0 points) |
| DSC | Trained model, right if forced | 120 / 16 | 78 % | 79 % (-3.2 to +6.8 points) |
| DSC | Answers | 120 / 16 | 3 % | 4 % |
| DSC | Right when it answers | 120 / 16 | 100 % | 100 % |
| DSC | Wrong names | 120 / 16 | 0 | 0 |
| DSC | Materials it may not name: names one anyway | 57 / 14 | 0 % | 0 % |

**On the same held-out records version 5 is a small step.** In infrared the tool names as many spectra as before and makes fewer mistakes, 26 instead of 37. The model's gain there, and every change in Raman and DSC, is within the error. The random start alone moves the model by 2 to 5 points. Infrared with Raman puts the right one first in 96 % of the cases, against 90 % on version 4. Those cases are assembled again for each version and now include the new held-out laboratories, so I can't say how much of that gain is the training. The scores further down hold more laboratories than this table, so don't compare them with the version 4 card.

### New laboratories, looked at once

This is the cleanest test in this card. Before any training on them, the version 4 tool was given every new polymer source of version 5, with its own thresholds. Nobody had scored these laboratories before, and the tool had never been changed because of them.

| Measurement | New source | Spectra | Search, right one first | Model, right one first | In the first five | Named | Right when named |
|---|---|---|---|---|---|---|---|
| DSC | `hdpe_annealed` | 18 | 100 % | 100 % | 100 % | 0 | 0 |
| DSC | `hdpe_keto` | 8 | 38 % | 88 % | 100 % | 0 | 0 |
| DSC | `pa6_tio2` | 1 | 100 % | 100 % | 100 % | 0 | 0 |
| DSC | `pet_textile_dsc` | 1 | 100 % | 100 % | 100 % | 0 | 0 |
| DSC | `pla_pbs_nfc` | 1 | 100 % | 100 % | 100 % | 1 | 1 |
| DSC | `pla_peaz` | 5 | 80 % | 80 % | 100 % | 2 | 2 |
| DSC | `plla_peo` | 13 | 0 % | 31 % | 100 % | 0 | 0 |
| DSC | `pp_labware` | 4 | 100 % | 100 % | 100 % | 0 | 0 |
| Infrared | `asr_ftir` | 215 | 52 % | 88 % | 97 % | 114 | 107 |
| Infrared | `mp_sorption` | 3 | 100 % | 100 % | 100 % | 3 | 3 |
| Infrared | `mulch_slovenia` | 9 | 100 % | 100 % | 100 % | 9 | 9 |
| Infrared | `pe_tire` | 2 | 100 % | 100 % | 100 % | 2 | 2 |
| Infrared | `pe_weathered_film` | 9 | 100 % | 100 % | 100 % | 9 | 9 |
| Infrared | `pet_mp_aged` | 2 | 100 % | 100 % | 100 % | 2 | 2 |
| Infrared | `pla_pbs_nfc` | 3 | 100 % | 100 % | 100 % | 3 | 3 |
| Infrared | `pla_peaz` | 1 | 100 % | 100 % | 100 % | 1 | 1 |
| Infrared | `treat_polymers` | 166 | 98 % | 97 % | 100 % | 157 | 157 |
| Raman | `baby_bottles` | 2 | 100 % | 100 % | 100 % | 2 | 2 |
| Raman | `nanoplastics_raman` | 997 | 98 % | 90 % | 98 % | 651 | 651 |
| Raman | `plastictrace_fraunhofer` | 49 | 94 % | 100 % | 100 % | 46 | 46 |
| Raman | `plastictrace_inrim` | 40 | 100 % | 78 % | 95 % | 24 | 24 |
| Raman | `plastictrace_parma` | 49 | 92 % | 76 % | 84 % | 32 | 32 |
| Raman | `ps_electro` | 4 | 100 % | 100 % | 100 % | 4 | 4 |
| Raman | `treat_polymers` | 145 | 93 % | 97 % | 100 % | 134 | 132 |
| TGA | `pe_tire` | 2 | 100 % | 100 % | 100 % | 0 | 0 |
| TGA | `pe_weathered_film` | 3 | 100 % | 100 % | 100 % | 0 | 0 |
| TGA | `pla_cu` | 1 | 0 % | 100 % | 100 % | 0 | 0 |
| TGA | `pla_peaz` | 1 | 0 % | 0 % | 100 % | 0 | 0 |

- **Raman named 893 of 1,286 spectra, and 891 of those names were right.** They come from 7 laboratories, but 997 of the spectra are one study of nanoplastics.
- **Infrared named 186 of 195 spectra, and 186 were right.** 8 laboratories, most of the spectra from one of them. The table's `asr_ftir` is left out of this count: its spectra were kept because they show the plastic's own bands, and still the tool did worst there, on black car parts. It named none of the 66 ABS parts correctly.
- **The search had the right one first more often than the model in Raman**, 97 % against 90 %. Both must agree for a name, so the model mostly costs answers here and not mistakes.
- **The melting point told HDPE from LDPE in 22 of 22 heating ramps**, all HDPE, from 2 new laboratories. The infrared lean spoke on 20 of 26 spectra of HDPE and LDPE and was right on 20, all from one laboratory.
- **It gave 20 of 35 infrared and Raman spectra of plastics it did not know a wrong name.** 13 of them are nylon 12 called PA, which is right as far as it goes. Since this look nylons 11, 12, 69 and 612 belong to the class PA.
- The same kind of look one version earlier, version 3's tool on version 4's laboratories, gave 82 names on 90 infrared spectra, all 82 right.

The laboratories have since been used as the corpus split says: some train the tool, the rest are held out in the tables below.

### What changed in the training

- **606 infrared labels were wrong or doubtful.** 292 were labelled PS and lack the ring line of styrene at 698 cm-1. 317 were labelled PS or PVC and show the nitrile line of ABS or SAN. 513 come from `ftir_plastics` and 89 from `ftir_platereader`. The rules are band assignments and not a model (`ident/label_check.py`), and only development sources were checked. 498 have a new label now, and the other 108 are left out. A label was changed only when the identifier, trained without that laboratory, named the material as it would for a user, and the lines of that material are there: 215 from PS to PP, 161 from PVC to ABS, 96 from PS to ABS, 26 from PS to PE. The label of the source is kept in [label_proposals.csv](../data/label_proposals.csv). On version 4 the new labels changed next to nothing in laboratories left out in turn: the model was right on 84.9 % instead of 85.0 % of the spectra nobody doubts.
- **More plastics by name.** EVA is a class of its own. Ten more in infrared (EVOH, PAN, PBAT, PBT, PEI, PHB, PVA, PVDF, SAN, wool, and silk beside them), PBT and PEG in Raman and PCL in DSC are taught too, but on version 4 each was recognised in at most a tenth of the spectra from a laboratory left out, or could be tested on one spectrum at most. The tool may put them on a shortlist and never names them. In the tables they count as materials it may not name.
- **EVA is taught in infrared and not in Raman.** All 16 held-out infrared spectra are read as EVA, from three laboratories. In Raman it was taught at first and did harm, see "Channel by channel".

### How the answering threshold is set

It is set so that 90 % of the material in unseen sources is covered, with every development source counting equally. There are only about ten such sources in infrared, so the threshold hangs on the worst one: on version 3, one added source of 60 clean records made the model answer 86 % of the held-out infrared records and be right on 86 % of those, against 68 % and 99 % before. Since then the threshold must also hold with any one development source left out. I made that change after seeing the held-out result, so the answer columns below are a second look. The model alone now answers 85 % and is right on 90 % of those. Of its 297 wrong answers, 243 come from one source, described below, and without it the figure is 98 %. **Read "right when it answers" as a figure that one odd laboratory can move by ten points.**

## The score table

Three ways of scoring the same identifier. Quote the bold column.

- *Within source*: new specimens, but the instrument was seen in training.
- *Held-out sources*: every laboratory in the test is new. No model or threshold was tuned on it. Three rules were added after the first look, and each is marked where it appears.
- *Leaked random split*: scans of the same specimen sit on both sides. It is here to show how flattering it is.

| Channel | Method | Within source | Held-out sources (95 % interval) | Leaked random split | Held-out, mean over classes | Held-out records / specimens / sources |
|---|---|---|---|---|---|---|
| Infrared | library search | 95 % | **83 %** (68 to 92) | 99 % | 60 % | 3,531 / 1,372 / 53 |
| Infrared | trained model | 95 % | **79 %** (63 to 89) | 95 % | 51 % | 3,531 / 1,372 / 53 |
| Raman | library search | 90 % | **87 %** (84 to 90) | 94 % | 82 % | 1,528 / 1,383 / 12 |
| Raman | trained model | 94 % | **88 %** (85 to 90) | 97 % | 88 % | 1,528 / 1,383 / 12 |
| Reflectance | library search | 97 % | **76 %** (62 to 89) | 98 % | 68 % | 42 / 38 / 3 |
| Reflectance | trained model | 99 % | **69 %** (55 to 83) | 98 % | 68 % | 42 / 38 / 3 |
| DSC | library search | 86 % | **64 %** (55 to 72) | 85 % | 67 % | 126 / 95 / 19 |
| DSC | trained model | 92 % | **80 %** (73 to 87) | 89 % | 55 % | 126 / 95 / 19 |
| TGA | library search | not possible | **66 %** (54 to 77) | not possible | 60 % | 61 / 52 / 29 |
| TGA | trained model | not possible | **59 %** (46 to 72) | not possible | 54 % | 61 / 52 / 29 |

Powder diffraction can't be scored this way for most solids, because nearly every one comes from a single source. Its three tests are under "Powder diffraction".

Intervals are bootstrapped over specimens, because repeat scans of one piece are not independent. They do not cover the choice of laboratories, which is the larger unknown: 8 of the 12 Raman and 44 of the 53 infrared test sources hold fewer than 25 records, and reflectance has 3 sources in all. TGA has 61 pure curves in the scored set, so each source was left out in turn and neither of the other two scores exists.

**The infrared number is really two numbers.** One source, `ftir_filter`, makes up 900 of the 3,531 held-out records, on 13 materials, and it was recorded with a filter membrane in the beam. On it the search gets 43 % and the model 28 %. On the other 52 sources together the search gets 97 % and the model 96 %. The headline keeps the bad source in, because it was in the test from the start.

Infrared, sources with 20 records or more:

| Held-out source | Records | Search | Model |
|---|---|---|---|
| `ps_lids` | 1127 | 98 % | 96 % |
| `ftir_filter` | 900 | 43 % | 28 % |
| `os_adamopoulou` | 452 | 98 % | 99 % |
| `os_davidson` | 300 | 98 % | 96 % |
| `dsc_biolldpe` | 192 | 100 % | 100 % |
| `treat_polymers` | 179 | 98 % | 96 % |
| `aged_env_ftir` | 102 | 100 % | 100 % |
| `dsc_pepp_env` | 49 | 88 % | 98 % |
| `ftir_metalloid` | 48 | 88 % | 88 % |
| `mnhn` | 24 | 38 % | 25 % |
| `blop` | 22 | 86 % | 91 % |
| `nylon6_yarn` | 21 | 100 % | 100 % |

**So is the Raman number.** `raman_duv` was excited at 248.6 nm, and every other source used visible or near-infrared light where it is stated. On its 202 records the search gets 42 % and the model 51 %. On the other 11 sources they get 94 % and 93 %. **Don't use this tool on deep-ultraviolet Raman spectra.**

| Held-out source | Records | Search | Model |
|---|---|---|---|
| `nanoplastics_raman` | 997 | 95 % | 93 % |
| `raman_duv` | 202 | 42 % | 51 % |
| `os_slopp` | 199 | 89 % | 94 % |
| `plastictrace_inrim` | 40 | 100 % | 85 % |
| `ramses_vib` | 23 | 91 % | 96 % |
| `pmc_12201965` | 22 | 86 % | 95 % |
| `blop` | 21 | 86 % | 86 % |
| `rod` | 16 | 50 % | 100 % |
| `ps_electro` | 4 | 100 % | 100 % |
| `baby_bottles` | 2 | 100 % | 100 % |
| `pmc_13534651` | 1 | 0 % | 100 % |
| `pmc_9842651` | 1 | 100 % | 100 % |

## Calibration and the right to say nothing

The operating point is set on development sources only: a 90 % conformal set, answered only when one material is left in it, and 5 % of known material allowed to be rejected as unfamiliar. Its levels were fixed before the held-out sources were opened. The leave-one-source-out rule described above came after.

| Channel | Method | Accuracy if forced to answer | Right when it answers | Abstains on known materials | ECE | Abstains on materials it was never taught | Records |
|---|---|---|---|---|---|---|---|
| Infrared | library search | 83 % | 99 % (98 to 100) | 72 % | 0.26 | 92 % of 940 | 3,531 |
| Infrared | trained model | 79 % | 90 % (80 to 95) | 15 % | 0.05 | 51 % of 940 | 3,531 |
| Raman | library search | 87 % | 97 % (96 to 98) | 31 % | 0.14 | 53 % of 1,175 | 1,528 |
| Raman | trained model | 88 % | 99 % (99 to 100) | 34 % | 0.07 | 84 % of 1,175 | 1,528 |
| Reflectance | library search | 76 % | 100 % (100 to 100) | 86 % | 0.34 | 95 % of 1,357 | 42 |
| Reflectance | trained model | 69 % | 94 % (81 to 100) | 60 % | 0.47 | 98 % of 1,357 | 42 |
| DSC | library search | 64 % | n/a | 100 % | 0.42 | 100 % of 57 | 126 |
| DSC | trained model | 80 % | 100 % (100 to 100) | 94 % | 0.19 | 100 % of 57 | 126 |
| TGA | library search | 66 % | 100 % | 92 % | 0.29 | none in the test | 61 |
| TGA | trained model | 59 % | 100 % | 97 % | 0.10 | none in the test | 61 |

![Reliability](figures/reliability.png)

![Trade-off](figures/abstain_tradeoff.png)

- The model's probabilities are well calibrated for infrared and Raman (ECE below 0.1).
- For reflectance, DSC and TGA the ECE rests on 42, 126 and 61 records. Read those reliability plots as sketches.
- When the model does answer on a material it knows, it is right on 90 % of the infrared records and 99 % of the Raman ones. It answers on 85 % of the infrared records and 66 % of the Raman ones.

**Unfamiliar materials are not reliably rejected.** This is the weakest part of the infrared and Raman identifiers. When a class is removed from training and then shown to them, the trained model often names a relative with confidence: polystyrene becomes ABS, for example.

| Channel | Class removed from training | Records / specimens | Search abstains | Model abstains | Both-agree rule abstains | The tool abstains |
|---|---|---|---|---|---|---|
| Infrared | ABS | 24 / 24 | 100 % | 38 % | 96 % | 96 % |
| Infrared | EVA | 16 / 16 | 6 % | 0 % | 0 % | 69 % |
| Infrared | PA | 149 / 90 | 91 % | 90 % | 90 % | 90 % |
| Infrared | PC | 76 / 17 | 100 % | 62 % | 100 % | 100 % |
| Infrared | PE | 907 / 653 | 94 % | 68 % | 84 % | 84 % |
| Infrared | PET | 84 / 25 | 100 % | 69 % | 99 % | 100 % |
| Infrared | PLA | 131 / 72 | 100 % | 93 % | 100 % | 100 % |
| Infrared | PMMA | 133 / 15 | 93 % | 95 % | 95 % | 95 % |
| Infrared | POM | 60 / 1 | 100 % | 98 % | 100 % | 100 % |
| Infrared | PP | 245 / 184 | 100 % | 22 % | 25 % | 25 % |
| Infrared | PS | 1287 / 102 | 99 % | 83 % | 90 % | 90 % |
| Infrared | PTFE | 60 / 1 | 100 % | 100 % | 100 % | 100 % |
| Infrared | PU | 85 / 21 | 100 % | 12 % | 80 % | 84 % |
| Infrared | PVC | 171 / 108 | 66 % | 52 % | 99 % | 99 % |
| Infrared | calcite | 6 / 6 | 83 % | 33 % | 50 % | 100 % |
| Infrared | cellulose | 73 / 13 | 100 % | 84 % | 93 % | 99 % |
| Infrared | iron oxide | 13 / 13 | 92 % | 85 % | 85 % | 85 % |
| Infrared | silicone | 5 / 5 | 100 % | 80 % | 100 % | 100 % |
| Raman | ABS | 13 / 13 | 54 % | 62 % | 62 % | 62 % |
| Raman | PA | 17 / 17 | 6 % | 88 % | 88 % | 88 % |
| Raman | PC | 11 / 11 | 18 % | 100 % | 100 % | 100 % |
| Raman | PE | 325 / 286 | 20 % | 71 % | 71 % | 99 % |
| Raman | PET | 91 / 51 | 74 % | 100 % | 100 % | 100 % |
| Raman | PLA | 19 / 19 | 16 % | 100 % | 100 % | 100 % |
| Raman | PMMA | 206 / 206 | 5 % | 7 % | 9 % | 9 % |
| Raman | PP | 135 / 69 | 86 % | 87 % | 93 % | 93 % |
| Raman | PS | 233 / 233 | 61 % | 5 % | 5 % | 6 % |
| Raman | PTFE | 202 / 202 | 100 % | 100 % | 100 % | 100 % |
| Raman | PU | 12 / 12 | 33 % | 100 % | 100 % | 100 % |
| Raman | PVC | 221 / 221 | 76 % | 97 % | 98 % | 99 % |
| Raman | calcite | 17 / 17 | 53 % | 100 % | 100 % | 100 % |
| Raman | cellulose | 26 / 26 | 38 % | 77 % | 77 % | 92 % |

So the tool uses a second-opinion rule: it answers only when the model is sure *and* the library search names the same material. I added this rule after seeing the failure above, so its held-out numbers are a second look at those sources. The dev rows are the cleaner check.

| Channel | Sources | Answers when | Answers known materials | Right when it answers | Abstains on unfamiliar materials | Abstains or names a close relative |
|---|---|---|---|---|---|---|
| Infrared | dev, one left out in turn | search alone | 33 % | 94 % | 85 % of 2,325 | 95 % |
| Infrared | dev, one left out in turn | model alone | 88 % | 93 % | 69 % of 2,325 | 82 % |
| Infrared | dev, one left out in turn | both agree | 80 % | 97 % | 80 % of 2,325 | 92 % |
| Infrared | dev, one left out in turn | **both agree, and nothing untaught is closer** | 80 % | 97 % | 81 % of 2,325 | 94 % |
| Infrared | held out | search alone | 28 % | 99 % | 92 % of 940 | 95 % |
| Infrared | held out | model alone | 85 % | 90 % | 51 % of 940 | 62 % |
| Infrared | held out | both agree | 76 % | 99 % | 72 % of 940 | 82 % |
| Infrared | held out | **both agree, and nothing untaught is closer** | 76 % | 99 % | 74 % of 940 | 85 % |
| Raman | dev, one left out in turn | search alone | 65 % | 94 % | 48 % of 201 | 69 % |
| Raman | dev, one left out in turn | model alone | 81 % | 91 % | 76 % of 201 | 92 % |
| Raman | dev, one left out in turn | both agree | 78 % | 92 % | 78 % of 201 | 95 % |
| Raman | dev, one left out in turn | **both agree, and nothing untaught is closer** | 78 % | 92 % | 80 % of 201 | 96 % |
| Raman | held out | search alone | 69 % | 97 % | 53 % of 1,175 | 55 % |
| Raman | held out | model alone | 66 % | 99 % | 84 % of 1,175 | 87 % |
| Raman | held out | both agree | 65 % | 99 % | 92 % of 1,175 | 94 % |
| Raman | held out | **both agree, and nothing untaught is closer** | 65 % | 99 % | 93 % of 1,175 | 95 % |
| Reflectance | dev, one left out in turn | search alone | 3 % | 0 % | none there | n/a |
| Reflectance | dev, one left out in turn | model alone | 0 % | n/a | none there | n/a |
| Reflectance | dev, one left out in turn | both agree | 0 % | n/a | none there | n/a |
| Reflectance | held out | search alone | 14 % | 100 % | 95 % of 1,357 | 95 % |
| Reflectance | held out | model alone | 40 % | 94 % | 98 % of 1,357 | 98 % |
| Reflectance | held out | both agree | 40 % | 94 % | 98 % of 1,357 | 98 % |

(This was a separate training run, so the model rows differ from the operating-point table by a point or two.)

**The last row of each block is what the tool does.** The corpus holds spectra of many materials the identifier isn't taught: minerals, pigments, rubbers and rarer plastics. If one of those is closer to the sample than any taught material, the tool gives no name and says which one it is. Close varieties don't count, such as oxidized polyethylene against PE. The rule has no setting. It can only work for a material whose spectrum is on file, so it does little in the table of removed classes, where the removed plastic is on file nowhere.

Agreement helps in both ways and cures neither. **Many of the remaining names for unfamiliar materials are a close relative**, such as an unnamed polyester called PET or a propylene copolymer called PP. The last column doesn't count those as mistakes. The rest are wrong, mostly rubbers called PE and some minerals called a plastic. I tried a stricter limit on how closely the best library spectrum must match. On the development sources, before the rule about untaught materials, asking for 0.60 where the limit is now 0.51 raised the last column of the infrared by 3 points, and in an average laboratory the share of known plastics it names fell from 82 to 74 %. I left the limit where it was. More spectra of rubbers in the training will do more.

On held-out infrared the rule answers 76 % of the records and is right on 99 % of those, and it is the answer the tool prints. It still gives most PP the name of something else in infrared when it was never taught, and about a third of the EVA. In Raman nothing here rejects polystyrene or PMMA once they are missing from training.

**The untaught materials are also offered as a shortlist of names**, never as an answer. The test compares each spectrum with those of other laboratories only, and every name counts once. "With its elements" uses the elements of the ideal formula, so a real EDS or XRF result will do somewhat worse.

| Channel | Untaught materials | Used | Spectra / names / laboratories | Names to choose from | Right one first | In the first five | In the first ten |
|---|---|---|---|---|---|---|---|
| Infrared | rubbers and rarer plastics | spectrum alone | 270 / 12 / 22 | 447 | **7 %** | 17 % | 18 % |
| Infrared | minerals and compounds | spectrum alone | 802 / 37 / 10 | 223 | **12 %** | 25 % | 33 % |
| Infrared | minerals and compounds | with its elements | 773 / 34 / 5 | 223 | **19 %** | 39 % | 54 % |
| Raman | rubbers and rarer plastics | spectrum alone | 77 / 12 / 9 | 544 | **55 %** | 91 % | 100 % |
| Raman | minerals and compounds | spectrum alone | 309 / 72 / 11 | 404 | **56 %** | 68 % | 72 % |
| Raman | minerals and compounds | with its elements | 302 / 70 / 9 | 404 | **68 %** | 86 % | 92 % |

- **Raman with the elements is worth using for minerals.** Infrared is weak: nearly all of its test is one laboratory's reflection spectra against another's ATR spectra, and those two look different for a mineral. Converting the reflection spectra (Kramers-Kronig) made it worse, so nothing is converted.
- Only names measured in two laboratories can be tested, and they are the common ones.

### Five random starts

The same training repeated with five seeds on the held-out sources, lowest to highest. This was run on corpus version 3 and not repeated, so compare it with itself and not with the tables above. The library search has no random part.

| Channel | Answer from | Right if forced | Answers | Right when it answers |
|---|---|---|---|---|
| DSC | trained model alone | 74 % to 79 % | never answers | n/a |
| Infrared | trained model alone | 75 % to 77 % | 70 % to 79 % | 91 % to 99 % |
| Infrared | model and search agree | n/a | 69 % to 72 % | 99 % |
| Raman | trained model alone | 72 % to 76 % | 49 % to 50 % | 99 % |
| Raman | model and search agree | n/a | 48 % to 49 % | 99 % |
| Reflectance | trained model alone | 66 % to 71 % | 29 % to 32 % | 100 % |
| Reflectance | model and search agree | n/a | 29 % to 32 % | 100 % |
| TGA | trained model alone | 52 % to 56 % | never answers | n/a |
| infrared + raman + reflectance + dsc | all four spectra together | 95 % to 97 % | 84 % to 90 % | 99 % |

- **The rule that both must agree is what holds.** Alone, the infrared model is right on 91 to 99 % of its answers, depending only on the random start. With the search as a second opinion it stays at 99 % every time.
- Differences of 2 to 4 points between models are the random start, not progress.

The full sweep, scored on development sources only:

| Channel | Settings tried | Setting in use, dev sources | Best setting, dev sources | Best setting |
|---|---|---|---|---|
| Infrared | 12 | 89 % | 89 % | cnn {'width': 40, 'epochs': 18} |
| Raman | 12 | 86 % | 86 % | cnn |
| DSC | 5 | 48 % | 51 % | boosting |

The settings stay as they are. For infrared and Raman the setting in use is the best or within half a point of it. For DSC, boosting looks 3 points better, about what the random start alone moves it (4 points on the held-out set), and it is slightly worse on the mean over classes.

## Channel by channel

### Infrared

Classes (13,665 training records): ABS, EVA, EVOH, PA, PAN, PBAT, PBT, PC, PE, PEI, PET, PHB, PLA, PMMA, POM, PP, PS, PTFE, PU, PVA, PVC, PVDF, SAN, calcite, cellulose, epoxy, iron oxide, quartz, silicone, silk, talc, wool.

Five most common confusions:

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PET | silicone | 60 | 1 | `ftir_filter` | The same membrane bands |
| PTFE | silicone | 60 | 1 | `ftir_filter` | The same membrane bands |
| PU | PA | 60 | 1 | `ftir_filter` | The 1646 cm-1 band of the cellulose nitrate membrane, read as amide I |
| PVC | silicone | 60 | 1 | `ftir_filter` | The same membrane bands |
| PMMA | silicone | 59 | 2 | `ftir_filter` | The same membrane bands |

Nearly all of these come from the one filter source. Those spectra are mostly the membrane under the particle: the bands at 1646, 1280 and 836 cm-1 are those of cellulose nitrate, and they are there whatever the particle is. The first of them sits on the amide I band (about 1640) that marks a polyamide. The corpus notes call the membrane "cellulose-type", and the nitrate is my reading of the bands. Subtracting a blank-filter spectrum, or lifting particles off the filter, would do more than any change to the model. Without that source, the most common confusions are these:

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PS | EVA | 29 | 1 | `ps_lids` | Too few specimens to say |
| PE | PP | 8 | 8 | `ftir_metalloid`, `os_adamopoulou`, `os_davidson` | Shared C-H bands near 2850 to 2920 and 1460 cm-1; a weak methyl band at 1377 decides |
| PVC | PVA | 7 | 7 | `os_davidson` | Too few specimens to say |
| PS | ABS | 6 | 1 | `ps_lids` | Too few specimens to say |
| ABS | PS | 4 | 4 | `treat_polymers` | ABS is about half styrene, so the ring lines are the same (Raman 1002, 1032, 1603; infrared 694, 1492, 1601 cm-1). The nitrile line at 2237 that separates them is read on its own, after this step (see "The nitrile line") |

HDPE and LDPE are one class here, and so are PA6 and PA66; the next section tells them apart. The band table has 38 bands with assignments and how often each is really seen: [bands_infrared.csv](bands_infrared.csv).

#### The second step: which grade?

Once a sample is named PE, nylon or PET, a second step looks for the grade. "Says" is how often it commits itself.

| Read from | Question | Tested on | Records / laboratories | Right if forced | Says | Right when it says |
|---|---|---|---|---|---|---|
| DSC, heating | HDPE or LDPE/LLDPE | windows set beforehand | 99 / 8 | 100 % | 100 % | 100 % |
| DSC, heating | PA6 or PA66 | windows set beforehand | 3 / 1 | 100 % | 100 % | 100 % |
| DSC, heating | PET or PBT | windows set beforehand | 40 / 8 | 90 % | 92 % | 97 % |
| Infrared | HDPE or LDPE/LLDPE | held out | 343 / 6 | 83 % | 73 % | 76 % |
| Infrared | HDPE or LDPE/LLDPE | dev, one laboratory left out | 2,678 / 7 | 88 % | 58 % | 85 % |
| Infrared | PA6 or PA66 | dev, one laboratory left out | 127 / 3 | 65 % | 26 % | 82 % |
| Infrared | PA6 or PA66 | held out | 47 / 2 | 100 % | 72 % | 100 % |
| Raman | HDPE or LDPE/LLDPE | dev, one laboratory left out | 634 / 5 | 73 % | 58 % | 80 % |
| Raman | HDPE or LDPE/LLDPE | held out | 64 / 3 | 53 % | 69 % | 64 % |
| Raman | PA6 or PA66 | dev, one laboratory left out | 34 / 5 | 97 % | 68 % | 96 % |

- **The melting point is the way to do it.** All 99 heating ramps of polyethylene came out right, among them all 29 of HDPE from laboratories that were not looked at when the limits (126 and 129 degC) were set. The two nylons have 3 ramps from one laboratory. PET that has degraded badly melts as low as 223 degC and then reads as PBT, which happened once.
- **Infrared only leans.** Between HDPE and LDPE it is right about 5 times in 6 in a laboratory left out, and it fails on the filter source, where it called all 60 LDPE spectra HDPE. The tool prints it as a lean. Without the filter source it made no mistake on the held-out records it spoke on, but these are nearly all one LDPE study.
- **Raman does not separate HDPE from LDPE between laboratories,** and neither infrared nor Raman has enough laboratories for PA6 against PA66, so the tool says nothing there. The held-out nylon spectra that came out right are one yarn study and one polymer library.
- A density settles PE as well: from 0.941 g/cm3 it is HDPE, up to 0.925 LDPE or LLDPE. These are the usual classes for unfilled material, and this step was not tested.

#### The nitrile line

ABS and SAN hold acrylonitrile, polystyrene does not, and the rest of their spectra is nearly the same. The line near 2237 cm-1 sits in the region that preprocessing removes, so it is read separately, from the raw file, and only shifts the weight between PS, ABS and SAN.

| Channel | Sources | Material | Records / sources | Model right, without the line | with it | Named right / wrong, without the line | with it |
|---|---|---|---|---|---|---|---|
| Raman | dev, one left out in turn | PS | 366 / 10 | 88 % | **90 %** | 270 / 0 | **288 / 1** |
| Raman | dev, one left out in turn | ABS | 333 / 8 | 48 % | **62 %** | 90 / 20 | **177 / 36** |
| Raman | held out | PS | 233 / 7 | 95 % | **95 %** | 127 / 1 | **128 / 1** |
| Raman | held out | ABS | 13 / 2 | 85 % | **100 %** | 7 / 1 | **9 / 0** |
| Infrared | dev, one left out in turn | ABS | 382 / 5 | 85 % | **87 %** | 94 / 20 | **271 / 16** |
| Infrared | dev, one left out in turn | PS | 876 / 10 | 87 % | **88 %** | 699 / 37 | **750 / 26** |
| Infrared | held out | PS | 1,287 / 6 | 95 % | **95 %** | 1188 / 5 | **1202 / 5** |
| Infrared | held out | ABS | 24 / 2 | 71 % | **83 %** | 12 / 0 | **14 / 0** |

"Search and model agree" is counted before and after. A clear line rules polystyrene out. Its absence means little in infrared, where about a quarter of the development spectra of ABS and SAN do not show it, and much in Raman, where 4 % do not. The limits were set on development sources. **The development rows for infrared ABS flatter the line since version 5:** 257 of those spectra got the label ABS because they show it. The held-out rows are free of that. The line also appears in some PU and PVC infrared spectra, so it is not used outside these three. In Raman the check also has a cost: of the ABS spectra it now names more, but 34 of 211 wrongly instead of 21 of 121, nearly all from one laboratory whose nitrile line is weak or missing.

### Raman

Classes (4,111 training records): ABS, PA, PBT, PC, PE, PEG, PET, PLA, PMMA, POM, PP, PS, PTFE, PU, PVC, calcite, cellulose, silicone.

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PE | PP | 42 | 36 | `nanoplastics_raman`, `raman_duv` | Not looked into |
| PP | PE | 33 | 11 | `raman_duv` | Excited at 248.6 nm. No training spectrum was, and the band heights change with the laser wavelength |
| PET | PE | 19 | 9 | `raman_duv` | Excited at 248.6 nm. No training spectrum was, and the band heights change with the laser wavelength |
| PE | PA | 13 | 13 | `nanoplastics_raman` | Not looked into |
| PS | ABS | 11 | 11 | `nanoplastics_raman`, `plastictrace_inrim` | ABS is about half styrene, so the ring lines are the same (Raman 1002, 1032, 1603; infrared 694, 1492, 1601 cm-1). The nitrile line at 2237 that separates them is read on its own, after this step (see "The nitrile line") |

**EVA is looked up here and not taught.** It is mostly ethylene, so its Raman spectrum is nearly that of PE. When it was taught, from 15 spectra, the model called 74 held-out polyethylene spectra EVA. I decided on development sources: there the trained model knew 6 of 15 EVA spectra and called 8 of PE EVA. Its spectra are now among the untaught materials that can hold a name back (see "Calibration"), and there the plain comparison found 11 of the 15. The held-out rows below are a second look at those sources. That the laser wavelength causes the misread rows from `raman_duv` is my reading and was not tested. I did test the usual suspect, fluorescence: background height hardly separates the misread spectra from the others (AUC 0.54, where 0.5 is chance; 11 misread of 199). So it is not the main cause in this set. Band table, 35 bands: [bands_raman.csv](bands_raman.csv). Without `raman_duv` the most common confusions are these:

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PE | PP | 31 | 31 | `nanoplastics_raman` | Not looked into |
| PE | PA | 13 | 13 | `nanoplastics_raman` | Not looked into |
| PS | ABS | 11 | 11 | `nanoplastics_raman`, `plastictrace_inrim` | ABS is about half styrene, so the ring lines are the same (Raman 1002, 1032, 1603; infrared 694, 1492, 1601 cm-1). The nitrile line at 2237 that separates them is read on its own, after this step (see "The nitrile line") |
| PMMA | PP | 6 | 6 | `nanoplastics_raman` | Too few specimens to say |
| PVC | PE | 5 | 5 | `nanoplastics_raman` | Too few specimens to say |

**One more test, taken once.** [Miller 2022](https://osf.io/7cqv4) (CC BY 4.0) is a Raman library of microplastics that nothing here was trained or tuned on. The corpus notes had checked each spectrum's bands against its label before this test:

| Miller 2022 | Spectra / specimens | Materials | Library search | Trained model | Both agree and answer | Of those, right |
|---|---|---|---|---|---|---|
| The spectrum shows the labelled material | 24 / 23 | 9 | 100 % | 100 % | 22 | 22 |
| Every label the tool knows, right or not | 38 / 37 | 14 | 63 % | 63 % | 27 | 22 |
| Materials never taught | 17 / 16 |  |  |  | 6 | 0 |

Where the spectrum shows the material it is labelled as, both methods named every one of the 24 spectra correctly. That is a small set of clear spectra (85 to 100 % at 95 % confidence for a set this size). Most of the other labels are not what the spectrum shows, so the lower score on them says as much about the labels as about the tool. This was measured with version 3. Miller 2022 is part of the training set now, so the test cannot be repeated. The weak point is the last row: 6 of 17 spectra of materials the tool was never taught still got a name.

### Reflectance (42 held-out records)

Classes: ABS, PE, PET, PP, PS, PVC. All its training data comes from one source.

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PE | PVC | 9 | 9 | `usgs_splib07` | Shared C-H overtones near 1200, 1400 and 1730 nm. PVC differs by small shifts, and thick or coloured pieces flatten the bands |
| PVC | PE | 2 | 2 | `refl_soil_mp`, `usgs_splib07` | Shared C-H overtones near 1200, 1400 and 1730 nm |
| ABS | PE | 1 | 1 | `usgs_splib07` | Too few specimens to say |
| PET | PVC | 1 | 1 | `usgs_splib07` | PET is marked by a narrow aromatic overtone near 1660 nm, which is lost first in dirty or thick pieces |

### DSC (126 held-out records)

Classes: PA, PC, PCL, PE, PET, PLA, PMMA, PP, PS, epoxy, silicone.

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PE | PP | 8 | 8 | `dsc_microwpc`, `pmc_12658212` | Cooling ramps. PE crystallises at 117 degC here and PP between 108 and 126, so the peaks overlap. On heating they melt 40 degC apart |
| PLA | PP | 4 | 4 | `pla_dsc_rates` | Both melt between 160 and 180 degC |
| PP | PE | 3 | 3 | `dsc_microwpc` | Cooling ramps. PE crystallises at 117 degC here and PP between 108 and 126, so the peaks overlap. On heating they melt 40 degC apart |
| PP | PLA | 3 | 3 | `dsc_rpp` | Both melt between 160 and 180 degC |
| PA | PET | 1 | 1 | `fdm_space` | Too few specimens to say |

- **It narrows a family and does not name a grade.** Its 90 % set nearly always held more than one material, so it abstained 94 % of the time. Forced to guess, the model is right 80 % of the time and the curve search 64 %.
- **Run heating ramps.** Forced to guess, the model is right on 40 of 58 cooling ramps, 53 of 60 heating ramps, 8 of 8 ramps without a stated direction.
- **Where it does reach a grade:** a melting point separates HDPE from LDPE (about 130 against 110 degC) and PA6 from PA66 (about 220 against 260 degC). The scores are in the section on grades above.
- Tg is always read as the midpoint at half step height (ISO 11357-2), and Tm and Tc as peak temperatures (ISO 11357-3). The code refuses to subtract two values read by different conventions. How few published values that leaves is said below.
- Per cent crystallinity uses literature melting enthalpies: [TA Instruments TN048](https://www.tainstruments.com/pdf/literature/TN048.pdf), and 93 J/g for PLA (Fischer 1973). The 5 % standard uncertainty on them is my allowance for the spread in the literature.

**What this does that NETZSCH Identify does not, and what it does not.** The idea that Identify handles only single polymers is out of date, so please don't use it in the write-up. Its KIMW library covers [1,250 measurements on 174 polymer types](https://analyzing-testing.netzsch.com/en/products/software/identify) and [includes blends](https://analyzing-testing.netzsch.com/en/application-literature/polymer-identification-by-means-of-kimw-database-and-identify). NETZSCH has [quantified HDPE and PP in recyclate](https://analyzing-testing.netzsch.com/en/application-literature/netzsch-tools-to-identify-and-quantify-different-plastic-compositions-in-the-recycling-stream), and sells [Proteus Now Quantify](https://analyzing-testing.netzsch.com/en/application-literature/using-dsc-to-quantify-polymer-mixtures-possiblities-and-challenges) for mixtures, PA6 with PA66 included. Curve search is not new here either. What can be claimed: open data and code, spectra and thermal curves in one tool, accuracy on instruments never seen, published detection limits, and an answer that can be ABSTAIN or CONFLICT.

### TGA (61 records)

Classes: PA, PE, PET, PLA, PMMA, PP, PS, PU, PVC, cellulose, silicone.

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PP | PE | 5 | 4 | `dsc_pepp_env`, `pp_grid`, `pp_recycled_nzeh` | Too few specimens to say |
| PLA | PMMA | 3 | 3 | `pla_peaz`, `tga_biochar`, `tga_pla_stearate` | Too few specimens to say |
| PU | PMMA | 3 | 3 | `tga_pu_bio`, `thermal_softrobotics` | Too few specimens to say |
| PP | PS | 3 | 2 | `dsc_pepp_env`, `dsc_ppcf` | Too few specimens to say |
| PE | PP | 2 | 2 | `pe_rotomould`, `tga_ldpe_pvoh` | Too few specimens to say |

Version 1 had three plastics and 20 curves, and both methods were right on 90 % or more. With 11 classes and 29 sources the task is harder and the score is 66 % for the search and 59 % for the model. It almost never answers, because its limit has to hold with any one source left out. Its real use is the residue, which weighs a mineral or carbon filler directly: PP with 20 % carbon fibre leaves 17.5 to 18 %.

## Powder diffraction

A powder pattern is intensity against angle from many small crystals at once. It is its own technique here, apart from single-crystal diffraction (next section). The corpus has 3,006 measured patterns: 2,485 are powder diffraction by the source's own words or because the specimen was a powder, 516 come from sources that don't name the method, and 5 are grazing-incidence scans of a surface. Diffraction never enters the fusion, and its answer stands beside the others.

| Question | Read by | Patterns / sources | Right one first | In the first five | In the first ten | Named | Right when named |
|---|---|---|---|---|---|---|---|
| mineral or compound | phase search, pattern alone | 201 / 6 | 52 % | 65 % | 69 % | 0 | 0 |
| mineral or compound | phase search, pattern and elements | 201 / 6 | 69 % | 81 % | 82 % | 93 | 89 |
| main structure of a metal | free cell fit, pattern alone | 147 / 38 |  |  |  | 128 | 119 |
| named class | library search | 82 / 32 | 67 % | 87 % | 91 % | 58 | 47 |
| named class | trained model | 82 / 32 | 68 % | 93 % | 99 % | 58 | 47 |

- **Minerals and compounds: this is a clean test.** Most of the patterns are the mineral collection of the Paris natural history museum (MNHN), new in version 5, and the search was not changed for them. It compares with 77,934 SIMULATED patterns, and any of them may win. The pattern alone gives a shortlist and never a name, because compounds of one structure type look alike. With the elements it names. Of its 4 other names, two are magnetite given a distorted form of the same Fe3O4, one is mimetite called clinomimetite, its close variant, and one is analcime called a chabazite.
- **The elements were taken from the ideal formula.** EDS or XRF will sometimes miss one or add one, so expect less. 60 patterns whose mineral or compound has no entry of that name in the library are not counted.
- **Metals: not an unseen test any more.** These are 147 patterns from 38 sources that were not used for tuning, but most were scored once before. "Right" is the main structure (fcc, bcc or hcp), not the alloy. Six of the wrong names are one Cr-Nb-Ti-Zr alloy system from one laboratory.
- **Named classes: the measured patterns of other laboratories are not enough to learn from.** Library search and trained model were tried here exactly as for infrared, on 13 classes (Al (fcc), Cu, HDPE, Ni superalloy, PLA, PP, PU, alpha-Ti, austenite, beta-Ti, cellulose, iron oxide, martensite/bainite), and they are right 67 % and 68 % of the time. Even when both agree, 47 of 58 names are right. **So the tool doesn't use them.** Many of the mistakes are between metals that share a line: the second line of aluminium and the first of iron both lie near 44.7 degrees. The fitted cell answers a simpler question, which structure it is, and is right far more often.

By what the source says about the method and the specimen (in a solid piece or a film the grains can line up and change the peak heights):

| Question | Read by | Group | Patterns / sources | Right one first | In the first five | In the first ten | Named | Right when named |
|---|---|---|---|---|---|---|---|---|
| mineral or compound | phase search, pattern alone | method: not stated | 24 / 3 | 21 % | 33 % | 38 % | 0 | 0 |
| mineral or compound | phase search, pattern and elements | method: not stated | 24 / 3 | 38 % | 46 % | 46 % | 9 | 9 |
| mineral or compound | phase search, pattern alone | method: powder | 177 / 3 | 56 % | 69 % | 73 % | 0 | 0 |
| mineral or compound | phase search, pattern and elements | method: powder | 177 / 3 | 73 % | 85 % | 87 % | 84 | 80 |
| mineral or compound | phase search, pattern alone | specimen: not stated | 24 / 3 | 21 % | 33 % | 38 % | 0 | 0 |
| mineral or compound | phase search, pattern and elements | specimen: not stated | 24 / 3 | 38 % | 46 % | 46 % | 9 | 9 |
| mineral or compound | phase search, pattern alone | specimen: powder | 177 / 3 | 56 % | 69 % | 73 % | 0 | 0 |
| mineral or compound | phase search, pattern and elements | specimen: powder | 177 / 3 | 73 % | 85 % | 87 % | 84 | 80 |
| main structure of a metal | free cell fit, pattern alone | method: grazing incidence | 5 / 2 |  |  |  | 2 | 0 |
| main structure of a metal | free cell fit, pattern alone | method: not stated | 93 / 30 |  |  |  | 82 | 76 |
| main structure of a metal | free cell fit, pattern alone | method: powder | 49 / 11 |  |  |  | 44 | 43 |
| main structure of a metal | free cell fit, pattern alone | specimen: not stated | 15 / 9 |  |  |  | 9 | 9 |
| main structure of a metal | free cell fit, pattern alone | specimen: powder | 36 / 7 |  |  |  | 36 | 36 |
| main structure of a metal | free cell fit, pattern alone | specimen: solid | 96 / 27 |  |  |  | 83 | 74 |
| named class | library search | method: grazing incidence | 1 / 1 | 100 % | 100 % | 100 % | 0 | 0 |
| named class | trained model | method: grazing incidence | 1 / 1 | 0 % | 100 % | 100 % | 0 | 0 |
| named class | library search | method: not stated | 61 / 25 | 66 % | 89 % | 92 % | 43 | 33 |
| named class | trained model | method: not stated | 61 / 25 | 69 % | 97 % | 100 % | 43 | 33 |
| named class | library search | method: powder | 20 / 8 | 70 % | 80 % | 90 % | 15 | 14 |
| named class | trained model | method: powder | 20 / 8 | 70 % | 80 % | 95 % | 15 | 14 |
| named class | library search | specimen: not stated | 17 / 13 | 76 % | 94 % | 100 % | 13 | 10 |
| named class | trained model | specimen: not stated | 17 / 13 | 65 % | 94 % | 100 % | 13 | 10 |
| named class | library search | specimen: powder | 17 / 5 | 65 % | 76 % | 88 % | 12 | 11 |
| named class | trained model | specimen: powder | 17 / 5 | 65 % | 76 % | 94 % | 12 | 11 |
| named class | library search | specimen: solid | 48 / 17 | 65 % | 88 % | 90 % | 33 | 26 |
| named class | trained model | specimen: solid | 48 / 17 | 71 % | 98 % | 100 % | 33 | 26 |

### How the search does it, and older tests

1. **Crystal system from the peak positions alone, with no library.** It looks for a unit cell that explains the lines, as instrument software does. It never answers for monoclinic or triclinic cells, and says nothing about most of them.
2. **Phase search against the SIMULATED patterns.** They are calculated from published crystal structures (Crystallography Open Database, measured cells) and from computed ones (JARVIS). The named phase must hold all the elements given with `--elements`.
3. **Full-pattern fit** with SIMULATED references, reported as R_wp and the Smith-Snyder figure F_N. It named 19 of 520 patterns from papers. Some of those names are wrong, for silver, gold and similar metals taken for aluminium or austenite, because the right phase was not in its small library.

The first two were scored on [opXRD](https://zenodo.org/records/15298026)'s measured patterns, whose phases the depositors state:

| Question | Patterns | Number | Answered | Right | Near relative | Best guess right | Right one in the first five |
|---|---|---|---|---|---|---|---|
| Crystal system | all | 830 | 242 | 169 |  | 289 |  |
| Crystal system | papers, 43 simple solids | 76 | 13 | 13 |  | 45 |  |
| Crystal system | CNRS, compounds | 682 | 234 | 161 |  | 233 |  |
| Crystal system | HKUST, simple solids | 14 | 8 | 8 |  | 12 |  |
| Crystal system | USC, metal films | 134 | 0 | 0 |  | 44 |  |
| Phase | lines only; phase in the library | 133 | 0 | 0 | 0 | 62 | 91 |
| Phase | lines only; phase NOT in the library | 700 | 0 | 0 | 0 | 0 | 0 |
| Phase | lines and elements; phase in the library | 133 | 90 | 85 | 2 | 102 | 113 |
| Phase | lines and elements; phase NOT in the library | 700 | 50 | 0 | 25 | 0 | 0 |

- "In the library" means a structure with the same composition, cell volume and crystal system is there. Rows made from opXRD's own cells were left out, because they are the answers. Some of the other rows may still come from the same published structure, so expect a bit less on a new sample.
- The limits were set on a fifth of the patterns, which are not in this table. The first limits, set by hand on 76 patterns from papers, had looked better than they were: on opXRD about 4 in 10 crystal systems named were wrong. With the new ones it is still 73 of 242, all of them on the CNRS compounds. **Treat a crystal system from lines alone as a hint, except for simple solids.**
- When the true phase is not in the library, the tool should name nothing. It named one for 50 of 700, and half of those were near relatives: the same structure with one metal partly replaced.
- The computed polymer cells are 10 to 17 % too dense, so they are left out of the search. Polyethylene is in, with its measured cell. **Plastics are better named by infrared.**

### Single-crystal X-ray diffraction

This is a separate technique: one crystal is turned in the beam, and the result is a list of reflections and a solved structure, not a curve. **The corpus holds no measured single-crystal data, so there is no score, and the tool doesn't read it.** `--powder` refuses the usual single-crystal files (.cif, .hkl and others). The published crystal structures behind the SIMULATED powder patterns were mostly solved from single crystals, but here they serve only to calculate powder patterns.

## Reading values and comparing them with a table

This route uses no example spectra. It reads values off the curve and compares them with published ones. For band positions the table now holds 398 infrared and 463 Raman values from papers, beside the short list used before. The search and the model are scored on the same held-out records.

| Channel | Materials in the table | Records / sources | Table lookup, forced | Table lookup answers | Right when it answers | Library search | Trained model |
|---|---|---|---|---|---|---|---|
| Infrared | 15 | 3,365 / 45 | 81 % | 74 % | 97 % | 86 % | 82 % |
| Raman | 16 | 1,542 / 12 | 74 % | 63 % | 93 % | 86 % | 87 % |

It abstained on 76 % of 1,106 of the infrared records and 82 % of 1,161 of the Raman records of materials it does not list. The larger table names more materials than the short list did and is a little less often right, mostly because papers also list weak bands. The tool prints this as a third opinion beside the answer.

**Tg and Tm: the table exists, but hardly any of it may be used.** Of 594 published melting points, 7 say how they were read (peak or onset). Of 464 glass transitions, 66 do. Values read in different ways are never compared here, so the rest are left out. What remains answers 3 of 114 held-out heating curves. That is too thin to use, and the tool does not show it.

## Elements from EDS

The element finder was first tried on simulated spectra only. It has now been scored on every EDS spectrum in the corpus with a stated composition: 753 spectra from one laboratory, NIST ([dataset](https://data.nist.gov/od/id/mds2-3244)), on four detectors. Repeats of one material on one detector are averaged first.

| Detector | Beam, keV | Spectra | Materials | Elements found | Materials with a false element above 5 % |
|---|---|---|---|---|---|
| JEOL8500f Bruker QUAD | 5 | 104 | 26 | 88 % | 28 % |
| JEOL8500f Bruker QUAD | 20 | 59 | 1 | 100 % | 5 % |
| JEOL8500f Bruker2019 | 5 | 205 | 44 | 91 % | 20 % |
| JEOL8500f Bruker2019 | 20 | 47 | 1 | 100 % | 11 % |
| TESCAN EDAX | 5 | 170 | 44 | 98 % | 23 % |
| TESCAN EDAX | 15 | 13 | 1 | 100 % | 15 % |
| TESCAN PulseTor | 5 | 142 | 53 | 91 % | 19 % |

- **It finds nine elements in ten, and about one material in four gets a false element above 5 %.** Check a surprising element by eye before using it.
- **It cannot test alloy grades.** Nearly all spectra are at 5 keV, where the K lines of chromium, iron, nickel and copper are not excited. The ones at 10 to 20 keV are pure copper. Alloy matching has still seen simulated spectra only.
- EDS cannot separate one hydrocarbon plastic from another. Its best use here is to give the diffraction search its elements.

## Metals and alloys

An alloy keeps the simple structure of its main metal, while its cell stretches with the composition. The phase search above looks for fixed cells, so it is the wrong tool for alloys. When all `--elements` are metals, or with `--metal`, a pattern now goes to a route that fits the cell freely. Methods, sources and limits are in [metals_card.md](metals_card.md).

- **Structure.** On 65 measured patterns from 20 sources not seen before it answered 54, and the main structure was right in 53. The phase search had named 10 of them.
- **Alloy family.** With the elements known, the right family came first for 46 of 51. Without them several families stay open. Austenitic steel and nickel superalloy share the same cells.
- **Grade.** Diffraction cannot tell 304 from 316, the composition can (`--composition`). Of 37 compositions measured by another laboratory, the right grade was among those that fit in 29 and the only one in 14. This was not an unseen test. "Fits" means this grade or a near twin, so the tool prints all of them. 209 grades are in the table, and maraging steels are not.
- **XPS** (`--xps`) found the main metal in 13 of 14 surveys, but 6 of 14 also got an element that is not there. It supports the others, and its elements are not passed on.
- Give the X-ray tube (`--tube`). With the wrong one every cell is wrong. Compounds in small amounts are a hint only.
- If a pattern does not belong to a simple metal structure, the tool says so and uses the phase search.

## Molecules: mass spectra and NMR

These two measurements name a molecule, not a plastic: a monomer, a solvent, an additive, a breakdown product. A solid plastic must be dissolved, extracted or heated until it breaks before either works. So the answers are listed beside the material answer and never combined with it.

The library search compares the peak list with every library spectrum. The trained model takes the search's twenty best molecules and re-ranks them on how the peaks agree, how far ahead the best one is and how much there is to compare. It was trained on spectra from laboratories (mass spectra) or papers (NMR) left out in turn. The limit for answering was set there too, at 95 % right with molecules missing from the library counted as errors. The test below was used once per method, except for GC-MS type spectra, as noted below. MS/MS was run a second time after a speed fix, with the same method. Right means the right connectivity: mirror images count as the same molecule.

| Spectrum | Method | Spectra / molecules / laboratories or papers | Right molecule (95 % interval) | In the first five | Right formula | Answers | Right when it answers | Abstains when the molecule is not in the library | Right, all answers |
|---|---|---|---|---|---|---|---|---|---|
| Mass spectrum, GC-MS type (EI) | library search | 236 / 202 / 5 | **74 %** (69 to 91) | 88 % | 84 % | 0 % | n/a | 100 % of 777 | n/a |
| Mass spectrum, GC-MS type (EI) | trained model | 236 / 202 / 5 | **74 %** (69 to 91) | 89 % | 84 % | 0 % | n/a | 100 % of 777 | n/a |
| Mass spectrum, MS/MS | library search | 3,047 / 1,224 / 23 | **72 %** (55 to 79) | 81 % | 77 % | 0 % | n/a | 100 % of 2,953 | n/a |
| Mass spectrum, MS/MS | trained model | 3,047 / 1,224 / 23 | **75 %** (57 to 83) | 83 % | 81 % | 40 % | 99 % | 99 % of 2,953 | 96 % |
| 13C NMR | library search | 4,512 / 1,818 / 1,609 | **84 %** (77 to 89) | 88 % |  | 78 % | 96 % | 94 % of 1,488 | 93 % |
| 13C NMR | trained model | 4,512 / 1,818 / 1,609 | **86 %** (80 to 91) | 90 % |  | 85 % | 97 % | 95 % of 1,488 | 95 % |
| 1H NMR | library search | 4,762 / 1,598 / 2,019 | **71 %** (66 to 76) | 81 % |  | 0 % | n/a | 100 % of 1,238 | n/a |
| 1H NMR | trained model | 4,762 / 1,598 / 2,019 | **74 %** (68 to 78) | 83 % |  | 60 % | 96 % | 98 % of 1,238 | 95 % |

- **Library sizes:** GC-MS type 11,337 spectra of 8,417 molecules, MS/MS 78,251 spectra of 7,230 molecules, 13C 38,289 spectra of 27,694 molecules, 1H 25,911 spectra of 14,274 molecules.
- **Gain of the model over the search:** GC-MS type +0.0 points (+0.0 to +0.0), MS/MS +3.3 points (+1.8 to +4.2), 13C +2.4 points (+1.8 to +3.0), 1H +2.4 points (+1.9 to +2.9), with 95 % intervals over laboratories or papers.
- **GC-MS type spectra never get a name, only a ranked list.** Too few development spectra had their molecule in the library (85) to set a limit that holds. Isomers and relatives also look alike: most phthalates share one main peak at m/z 149.
- **I set aside GC-MS spectra that belong to another substance.** Metabolites are often measured as trimethylsilyl derivatives and filed under the free molecule, so the spectrum has ions heavier than the molecule. The rule is physical and applied to every part, but I found it on development spectra after an earlier run had scored the test, so this row is a second look. The scores are therefore not comparable with the plain search in the corpus census.
- NMR input is a list of shifts. Raw NMR curves are not read, because the corpus has none to test on. About 1 in 50 of the spectra that software read out of papers sits on the wrong molecule, which caps the score.
- **Every match names its source, authors and licence**, as the spectrum's record gives them. 19,873 of the 114,565 NMR spectra name the paper by its DOI, because no author list was found for it.
- MS/MS needs the precursor mass (`--precursor`).

**From molecule back to plastic, tried on real heated samples.** The Py-GC-MS runs of two laboratories were looked up product by product, and each recognised product gave a point to the plastics it is known to come from:

| Laboratory | Plastic | Specimen | Runs | Right one ranked first | Tie | Wrong one first | Nothing recognised |
|---|---|---|---|---|---|---|---|
| first | PS | polystyrene | 5 | 3 | 1 | 1 | 0 |
| first | PVC | PVC (code PVCj) | 6 | 3 | 2 | 1 | 0 |
| first | PVC | PVC (code bsPVC) | 2 | 2 | 0 | 0 | 0 |
| first | mixture | PP 100 ng + PS 20 ng | 3 | 0 | 0 | 0 | 3 |
| second | PA | PA66 | 1 | 0 | 0 | 0 | 1 |
| second | PBAT | PBAT | 1 | 0 | 0 | 0 | 1 |
| second | PE | LDPE | 1 | 0 | 0 | 0 | 1 |
| second | PET | PET | 1 | 0 | 0 | 0 | 1 |
| second | PLA | PLA | 1 | 0 | 0 | 0 | 1 |
| second | PMMA | PMMA | 1 | 0 | 0 | 0 | 1 |
| second | PP | PP | 1 | 0 | 0 | 0 | 1 |
| second | PS | PS | 1 | 0 | 0 | 0 | 1 |
| second | mixture | mixture | 1 | 0 | 0 | 0 | 1 |

The first laboratory's products are recognised well: benzene, toluene, naphthalene, ethylbenzene, alpha-methylstyrene and bibenzyl all match at 0.9 or better. **Naming the plastic from them is not reliable yet.** Polystyrene and PVC both give benzene, toluene and naphthalene. The library has no GC-MS spectrum of styrene from any other source, and styrene is the product that would settle it. The second PVC specimen (code PVCj) also gives styrene as its largest peak, so it isn't clean PVC, and the mistakes on it say little about the method. **At the second laboratory no product that counts was recognised, for any of its eight plastics or its mixture.** Two causes are likely. The library has no spectrum of styrene, methyl methacrylate or lactide from another source, and it probably lacks the larger fragments in these runs too. The detector was also overloaded, so each product had to be read from the flank of its peak. I did not tune the rule on any of these runs. The local tool now knows styrene from the first laboratory's runs, named from its ions without a standard, so it cannot be scored on them. The tool prints which plastics a molecule belongs to and leaves the conclusion to you.

## One spectrum for a shortlist, two for a name

The idea to test: one spectrum narrows the sample to five or ten candidates and sometimes names it, and a second kind of spectrum settles it. **It mostly holds, best for infrared with Raman. A second spectrum always left some samples as a shortlist, and EVA stays a problem, because Raman can't tell it from PE.** It assumes the library contains the material and the two spectra are of different kinds. Every record below comes from a source, laboratory or paper that the identifier never saw.

**Plastics.** Only cases with both measurements are counted, so the numbers differ from the fusion table further down. The two records are from different specimens of the same material, because very few samples were measured both ways. There are at most 20 materials to choose from, so a place in the first five is easier here than for molecules.

| Pair | Used | Materials | Right one first (95 % interval) | In the first three | In the first five | Named | Right when named | Conflict |
|---|---|---|---|---|---|---|---|---|
| infrared + raman | infrared | 14 | **82 %** (78 to 87 %) | 87 % | 87 % | 83 % | 97 % | 0 % |
|  | raman | 14 | **90 %** (87 to 94 %) | 97 % | 98 % | 94 % | 94 % | 0 % |
|  | **both** | 14 | **97 %** (95 to 99 %) | 99 % | 99 % | 94 % | 99 % | 3 % |
| infrared + reflectance | infrared | 6 | **91 %** (86 to 97 %) | 98 % | 99 % | 94 % | 95 % | 0 % |
|  | reflectance | 6 | **64 %** (59 to 74 %) | 78 % | 83 % | 0 % | n/a | 0 % |
|  | **both** | 6 | **92 %** (88 to 97 %) | 99 % | 99 % | 94 % | 95 % | 0 % |
| infrared + dsc | infrared | 7 | **98 %** (91 to 99 %) | 98 % | 98 % | 98 % | 100 % | 0 % |
|  | dsc | 7 | **57 %** (47 to 67 %) | 100 % | 100 % | 40 % | 82 % | 0 % |
|  | **both** | 7 | **98 %** (94 to 100 %) | 100 % | 100 % | 98 % | 99 % | 0 % |
| raman + reflectance | raman | 6 | **88 %** (81 to 93 %) | 97 % | 99 % | 93 % | 92 % | 0 % |
|  | reflectance | 6 | **66 %** (54 to 78 %) | 79 % | 83 % | 0 % | n/a | 0 % |
|  | **both** | 6 | **92 %** (88 to 98 %) | 99 % | 100 % | 82 % | 98 % | 0 % |
| raman + dsc | raman | 7 | **90 %** (86 to 94 %) | 96 % | 98 % | 91 % | 95 % | 0 % |
|  | dsc | 7 | **57 %** (47 to 66 %) | 100 % | 100 % | 38 % | 80 % | 0 % |
|  | **both** | 7 | **95 %** (92 to 98 %) | 99 % | 99 % | 76 % | 100 % | 0 % |
| reflectance + dsc | reflectance | 3 | **83 %** (71 to 92 %) | 90 % | 100 % | 0 % | n/a | 0 % |
|  | dsc | 3 | **85 %** (76 to 96 %) | 100 % | 100 % | 46 % | 95 % | 0 % |
|  | **both** | 3 | **94 %** (91 to 99 %) | 100 % | 100 % | 53 % | 99 % | 0 % |

**EVA.** It is no longer taught in Raman, so where it appears here Raman knows nothing of it. Without it the pair puts the right one first in 97 % of the cases, names 94 % and is right on 99 % of those.

Infrared's first-five figure is low because of one source of particles on a filter, where the filter is what the spectrum shows. A shortlist cannot repair that. Without it and the deep-ultraviolet Raman source:

| Pair | Used | Materials | Right one first (95 % interval) | In the first three | In the first five | Named | Right when named | Conflict |
|---|---|---|---|---|---|---|---|---|
| infrared + raman | infrared | 13 | **90 %** (87 to 95 %) | 96 % | 96 % | 91 % | 97 % | 0 % |
|  | raman | 13 | **91 %** (89 to 95 %) | 98 % | 99 % | 98 % | 92 % | 0 % |
|  | **both** | 13 | **98 %** (95 to 99 %) | 99 % | 99 % | 95 % | 99 % | 3 % |

**Molecules.** The library holds thousands of them. Carbon and proton NMR were taken from the same paper, so usually the same sample. The other pairs join spectra of different samples. Only pairs whose molecule is in both libraries count, except in the last column.

| Pair | Used | Pairs of spectra / molecules | Right one first (95 % interval) | In the first five | In the first ten | Named | Right when named | Abstains when neither library has it |
|---|---|---|---|---|---|---|---|---|
| 13C + 1H | 13C search | 2,022 / 1,210 | **89 %** (87 to 90) | 93 % | 94 % |  |  |  |
|  | 1H search |  | **74 %** (72 to 76) | 84 % | 86 % |  |  |  |
|  | both, scores added |  | **89 %** (88 to 90) | 93 % | 94 % | 71 % | 97 % | 94 % of 367 |
|  | both, trained model |  | **92 %** (91 to 94) | 96 % | 96 % | 89 % | 98 % | 93 % of 367 |
| MS/MS + 13C | MS/MS search | 364 / 231 | **66 %** (61 to 72) | 81 % | 83 % |  |  |  |
|  | 13C search |  | **64 %** (59 to 70) | 70 % | 71 % |  |  |  |
|  | both, scores added |  | **79 %** (75 to 84) | 86 % | 87 % | 48 % | 100 % | 98 % of 46 |
|  | both, trained model |  | **88 %** (84 to 91) | 94 % | 94 % | 66 % | 99 % | 96 % of 46 |
| MS/MS + 1H | MS/MS search | 395 / 227 | **63 %** (58 to 70) | 81 % | 83 % |  |  |  |
|  | 1H search |  | **50 %** (45 to 56) | 59 % | 63 % |  |  |  |
|  | both, scores added |  | **77 %** (73 to 82) | 83 % | 86 % | 42 % | 99 % | 100 % of 47 |
|  | both, trained model |  | **81 %** (77 to 85) | 93 % | 94 % | 47 % | 96 % | 100 % of 47 |
| EI + 13C | GC-MS type search | 59 / 54 | **81 %** (71 to 90) | 95 % | 98 % |  |  |  |
|  | 13C search |  | **78 %** (67 to 88) | 81 % | 85 % |  |  |  |
|  | both, scores added |  | **86 %** (77 to 95) | 92 % | 95 % | 0 % | n/a | 100 % of 22 |
| EI + 1H | GC-MS type search | 51 / 44 | **80 %** (68 to 90) | 96 % | 98 % |  |  |  |
|  | 1H search |  | **53 %** (40 to 65) | 63 % | 67 % |  |  |  |
|  | both, scores added |  | **76 %** (66 to 88) | 82 % | 86 % | 0 % | n/a | 100 % of 32 |
| EI + MS/MS | GC-MS type search | 51 / 40 | **80 %** (68 to 92) | 88 % | 92 % |  |  |  |
|  | MS/MS search |  | **71 %** (58 to 82) | 80 % | 80 % |  |  |  |
|  | both, scores added |  | **94 %** (86 to 100) | 96 % | 100 % | 0 % | n/a | 100 % of 22 |

- **Two techniques seem to help most when they see different things.** This is my reading, not a separate test. MS/MS gives the mass and pieces, and NMR gives the skeleton. Carbon and proton NMR of one sample overlap more, so the gain is smaller.
- **Pairs with a GC-MS type spectrum have about 50 test pairs each, too few to trust.** They have no trained model and never give a name. A first version did train one, on development pairs in which the GC-MS library mostly lacked the molecule. It fell from 80 to 57 % with 1H and rose from 81 to 90 % with 13C. I then applied the rule already used for GC-MS alone, that the laboratory holding most of the library asks no questions. It leaves about 25 usable development pairs, so the plain sum is used instead. That is a second look at these test pairs. The two pairs with 13C were also run again under that rule, because one contributor holds over half of the 13C library.
- The plastics numbers reuse held-out records that were already scored above, with nothing changed in the method.

## More techniques: refractive index, EELS, DMA, evolved gases, WAXS

These were added for a second measurement, not for a name. Each record is compared with the records of all other laboratories. Nothing is trained.

| Technique | Used | Records / materials | Materials to choose from | Right one first (95 % interval) | In the first five | In the first ten | By the elements alone |
|---|---|---|---|---|---|---|---|
| Refractive index | one value, n at 589 nm | 613 / 111 | 342 | **22 %** (16 to 27) | 46 % | 62 % |  |
| Refractive index | one value, n at 589 nm and the elements | 137 / 25 | 3 | **82 %** (72 to 90) | 98 % | 100 % | 27 % |
| Refractive index | the curve | 613 / 111 | 342 | **48 %** (39 to 55) | 71 % | 78 % |  |
| Refractive index | the curve and the elements | 137 / 25 | 3 | **82 %** (70 to 91) | 98 % | 100 % | 27 % |
| EELS, core loss | the curve | 56 / 12 | 31 | **25 %** (14 to 39) | 57 % | 62 % |  |
| EELS, core loss | the curve and the elements | 16 / 5 | 2 | **44 %** (0 to 71) | 100 % | 100 % | 38 % |
| EELS, low loss | the curve | 37 / 10 | 46 | **30 %** (11 to 52) | 51 % | 59 % |  |
| Py-GC-MS, average of the run | the curve | 57 / 8 | 61 | **21 %** (5 to 42) | 60 % | 86 % |  |
| DMA | the curve | 22 / 4 | 24 | **59 %** (0 to 89) | 73 % | 73 % |  |
| Evolved gas, infrared | the curve | 38 / 5 | 14 | **68 %** (45 to 84) | 95 % | 97 % |  |
| ToF-SIMS, positive ions | the curve | 11 / 5 | 25 | **45 %** (20 to 73) | 73 % | 82 % |  |

- **The elements plus one refractive index value are a strong pair for inorganic solids.** The table's rows with elements count only materials that share their elements with another material on the list. Where no other material has the same elements, the elements have already settled it. The elements were taken from the formula, so this assumes that EDS or XRF found exactly the right ones, which it often doesn't (see the EDS section). A single value from a refractometer does as well here as the whole curve.
- **EELS alone gives a shortlist.** The records share few materials, so its rows are thin.
- **DMA and evolved gases are thin.** The DMA records that can be tested are nearly all PLA. The evolved gas spectra come from one laboratory, so other samples stand in for other laboratories and the row is optimistic.
- The pyrolysis row is the plain comparison of summed spectra. A better way is in the next section.

**Refractive index beside an infrared or Raman spectrum.** Four plastics have an index at 589 nm from two or more laboratories. The index of one laboratory is weighed against the others' values. The filter source is left out, because there the spectrum shows the filter.

| Spectrum | Plastic | Held-out spectra | Laboratories for the index | Spectrum alone, first | With the index, first | Spectrum alone, first three | With the index, first three |
|---|---|---|---|---|---|---|---|
| infrared | PC | 16 | 2 | 100 % | 100 % | 100 % | 100 % |
| infrared | PMMA | 13 | 5 | 100 % | 100 % | 100 % | 100 % |
| infrared | PS | 1227 | 2 | 96 % | 99 % | 99 % | 99 % |
| infrared | silicone | 5 | 3 | 100 % | 100 % | 100 % | 100 % |
| raman | PC | 11 | 2 | 100 % | 100 % | 100 % | 100 % |
| raman | PMMA | 206 | 5 | 96 % | 99 % | 99 % | 100 % |
| raman | PS | 233 | 2 | 95 % | 100 % | 100 % | 100 % |

This says little yet. The spectra alone were already right on most of these. The library has no index at 589 nm for PE, PP, PA, ABS or PTFE, so for those an index changes nothing. PS and PC lie within 0.01 of each other, so it cannot separate them. The tool shows the re-weighed order beside the answer and never turns it into an answer. The least spread assumed for a plastic (0.01) was set after a first run was too sure of silicone.

**WAXS is powder diffraction and goes through that search.** On 102 gypsum board patterns of one laboratory, with the elements given, the tool named 97 and was right on 97. Without the elements it ranked the right phase first on 102 and named 0. The right phase here is gypsum or the hemihydrate, read from the pattern's own first line, because many of the deposit's names contradict the pattern. So this checks that the search agrees with that line. It covers one mineral system and is a demonstration.

Atomic emission (LIBS, glow discharge) gives elements, which go in with `--elements`. UV-Vis, MALDI-TOF and GPC describe a sample and have no route here. Auger, atomic absorption, small-angle scattering, neutron scattering, micro-CT and EBSD have no usable open data, or describe one specimen and not a material.

## A second number: density and CHNS

A density or an elemental analysis cannot name a plastic, but it can settle a shortlist. Here each held-out spectrum is joined with the number that yet another laboratory measured on the same plastic. Densities are compared with the values of the other laboratories, analyses with the composition calculated from the repeat unit. The rows average over plastics, so a plastic with many spectra doesn't dominate.

| Spectrum | Number | Plastics | Held-out spectra | Right one first: alone | with the number | In the first three: alone | with the number |
|---|---|---|---|---|---|---|---|
| infrared | CHNS | ABS, EVA, PA, PC, PE, PET, PLA, PMMA, PP, PS, PU, PVC | 2,588 | 94 % | **95 %** | 99 % | 99 % |
| infrared | density | ABS, PA, PC, PE, PET, PP, PS, PVC | 2,463 | 95 % | **95 %** | 99 % | 99 % |
| raman | CHNS | ABS, PA, PC, PE, PET, PLA, PMMA, PP, PS, PU, PVC | 1,283 | 86 % | **87 %** | 96 % | 99 % |
| raman | density | ABS, PA, PC, PE, PET, PP, PS, PVC | 1,046 | 84 % | **92 %** | 95 % | 99 % |
| reflectance | CHNS | ABS, PE, PET, PP, PS, PVC | 42 | 68 % | **78 %** | 79 % | 99 % |
| reflectance | density | ABS, PE, PET, PP, PS, PVC | 42 | 68 % | **63 %** | 79 % | 100 % |

- **A density helps Raman most.** With it, PET rises from 63 % to 85 % and PP from 61 % to 78 %. Infrared is already right on most of these plastics.
- **It can also mislead.** PVC falls from 96 % to 93 %, because its density depends on the recipe and only two laboratories gave one. Glass fibre, plasticiser and foam shift a density too, and those samples are left out of the table.
- **A plastic without a reference value keeps the chance it had.** PLA, PTFE and silicone have no usable density in the library. Until version 5 they got an average chance, which pushed them down when they were wrong and flattered these scores. Now a number says nothing about them.
- CHNS cannot separate PE from PP, nor PA6 from PA66, because they have the same composition.
- The least spread assumed for a density (0.02 g/cm3) was chosen before the first run and not changed after it.

**Whole pyrolysis runs.** Instead of naming each product, the tool can compare a run with whole runs of other laboratories:

| What is compared | Runs | Plastics to choose from | Right one first | In the first five | In the first ten |
|---|---|---|---|---|---|
| sum of the run | 57 | 9 | **26 %** | 65 % | 91 % |
| separate products | 57 | 9 | **44 %** | 88 % | 100 % |
| both | 57 | 9 | **46 %** | 93 % | 100 % |
| both, impurities of the set-up left in | 57 | 9 | **37 %** | 91 % | 100 % |

Matching the separate products beats matching the sum. With only 9 to 20 plastics to choose from, a place in the first ten says little. The last row shows what happens when nobody removes the peaks that also turn up in runs of other plastics. With a number from another laboratory:

| Number | Runs | Right one first: run alone | with the number | In the first five: run alone | with the number |
|---|---|---|---|---|---|
| CHNS | 57 | 46 % | **86 %** | 93 % | 99 % |
| density | 48 | 44 % | **85 %** | 94 % | 100 % |

A run with a density is the strongest new pair, but it rests on three laboratories and a few plastics, and the caution about reference values applies here as well.

## New laboratories, one look

The tool was run as built, with its own thresholds, on laboratories it had never seen. Nothing was changed afterwards.

**The same 23 plastic pieces with several techniques** (RAMSES, Helmholtz Institute Freiberg). Here two spectra really come from one piece. "Pieces" counts those whose plastic every measurement in the row was taught, and the two scores next to it use those. The named columns count all 23 pieces.

| Measurement | Pieces | Right one first | In the first three | Named | Right when named | Conflict reported |
|---|---|---|---|---|---|---|
| infrared as read | 23 | 30 % | 30 % | 3 | 3 | 0 |
| infrared, converted | 23 | 57 % | 87 % | 4 | 4 | 0 |
| Raman | 23 | 91 % | 100 % | 21 | 21 | 0 |
| near-infrared | 15 | 87 % | 87 % | 9 | 9 | 0 |
| infrared as read + Raman | 23 | 96 % | 100 % | 16 | 16 | 5 |
| infrared as read + near-infrared | 15 | 87 % | 87 % | 11 | 11 | 0 |
| infrared, converted + Raman | 23 | 91 % | 100 % | 21 | 21 | 0 |
| infrared, converted + near-infrared | 15 | 87 % | 87 % | 12 | 12 | 0 |
| Raman + near-infrared | 15 | 100 % | 100 % | 21 | 21 | 0 |

- **No piece got a wrong name, in any row.** Raman alone nearly settles these clean pieces. Raman could not name two black ABS pieces, and no pair could either.
- **Infrared reflected off the surface is not the infrared the tool was taught.** Read as it is, it is weak. A Kramers-Kronig transform turns a mirror-like reflection into an absorption and helps (`--ir-kind reflectance`), but a normal ATR spectrum is far better. Both readings were fixed before looking.
- Near-infrared scores cover fewer pieces, because the tool was never taught near-infrared of ABS, PC, PMMA and PTFE.

**Near-infrared of plastics and litter, dry.**

| Laboratory | Curves | Right one first | In the first three | Named | Right when named |
|---|---|---|---|---|---|
| MADLib, Oldenburg (Garaba) | 161 | 48 % | 83 % | 9 | 9 |
| MADLib, Palermo (Corbari) | 32 | 100 % | 100 % | 20 | 20 |
| MADLib, VITO and VLIZ (Knaeps, Leone) | 186 | 94 % | 95 % | 76 | 76 |
| farm film, thin and black | 16 | 6 % | 50 % | 0 | 0 |
| sorting laboratory, pieces | 40 | 98 % | 100 % | 21 | 21 |

Of 435 curves of plastics it knows, it named 126 and was right on 126. Of 29 curves of plastics it was never taught, it named 2, and both are EVA called PE, which is mostly ethylene. It names few curves and is careful. Thin black film defeats it. MADLib is dominated by a few sample sets, and many curves are the same material aged in different ways.

**ToF-SIMS** (`--sims`) has two laboratories, read off printed figures, with five plastics in common. Of 11 spectra the right plastic comes first in 5 and in the first five in 8. PE fails in one direction. It gives a shortlist only.

### Ruled out

XRF (1,310 spectra) and XPS (406) are in the corpus now, but hardly any material in them comes from a second source, so an identifier could not be tested. X-ray absorption has 116 spectra. Micrographs were dropped as a category. Near-infrared and metal DSC come from too few sources to test.

## Mixtures

Percentages for spectra are shares of the *signal*, not weight. Turning one into the other needs the ratio of absorption strengths, which one weighed blend per pair would give.

### Limit of detection: two polymers by infrared, SYNTHETIC

Smallest share of the minor component found in 95 % of 1500 series (three seeds together), with 5 % false alarms, for the worse of two instruments. One seed alone had PC on the second instrument, so those cells rest on 500 series there. Mixtures bend: part of each sample is patchy, strong bands saturate, bands shift, baselines drift, and the unmixing references come from other laboratories.

One spectrum, components not known:

| major \ minor | PE | PP | PS | PET | PVC | PA | PLA | PC | PU |
|---|---|---|---|---|---|---|---|---|---|
| **PE** |  | > 50 | > 50 | > 50 | > 50 | 40 | 50 | 40 | 50 |
| **PP** | > 50 |  | > 50 | > 50 | > 50 | 40 | 50 | 30 | > 50 |
| **PS** | > 50 | > 50 |  | 50 | > 50 | > 50 | > 50 | 40 | > 50 |
| **PET** | > 50 | 40 | > 50 |  | > 50 | 40 | > 50 | 40 | > 50 |
| **PVC** | > 50 | > 50 | > 50 | > 50 |  | 40 | 50 | > 50 | > 50 |
| **PA** | > 50 | > 50 | > 50 | > 50 | > 50 |  | > 50 | 40 | > 50 |
| **PLA** | > 50 | 40 | > 50 | > 50 | > 50 | 40 |  | 30 | > 50 |
| **PC** | > 50 | > 50 | > 50 | 30 | > 50 | 50 | 30 |  | > 50 |
| **PU** | 40 | > 50 | 50 | 50 | > 50 | 40 | 50 | 30 |  |

A series of nine blends of the same two materials, both known:

| major \ minor | PE | PP | PS | PET | PVC | PA | PLA | PC | PU |
|---|---|---|---|---|---|---|---|---|---|
| **PE** |  | > 50 | 20 | 15 | 15 | 15 | 15 | 20 | 15 |
| **PP** | > 50 |  | 30 | 15 | 30 | 15 | 20 | 30 | 15 |
| **PS** | 50 | > 50 |  | 15 | 15 | 20 | 20 | 30 | 20 |
| **PET** | 20 | 30 | 30 |  | 15 | 20 | 30 | 10 | 20 |
| **PVC** | 20 | 20 | 15 | > 50 |  | 15 | > 50 | 30 | 30 |
| **PA** | 20 | 15 | 40 | > 50 | 30 |  | 30 | 15 | 15 |
| **PLA** | 20 | 30 | 30 | > 50 | 30 | 30 |  | > 50 | 15 |
| **PC** | 20 | 20 | 30 | 50 | 30 | 30 | > 50 |  | 15 |
| **PU** | 10 | 15 | 15 | > 50 | 20 | 15 | 20 | 15 |  |

### Polymer with mineral filler by infrared, SYNTHETIC

Every calcite, talc and quartz spectrum in the corpus is a reflection spectrum from one source. These limits hold for reflection and say nothing about ATR.

One spectrum, components not known:

| major \ minor | calcite | talc | quartz |
|---|---|---|---|
| **PE** | 30 | 40 | > 50 |
| **PS** | 30 | 30 | > 50 |
| **PET** | 50 | 40 | > 50 |
| **PVC** | 40 | > 50 | > 50 |

A series, both known:

| major \ minor | calcite | talc | quartz |
|---|---|---|---|
| **PE** | 10 | 30 | 50 |
| **PS** | 10 | 10 | > 50 |
| **PET** | 15 | 20 | > 50 |
| **PVC** | > 50 | > 50 | > 50 |

### Two-phase alloys by diffraction, SIMULATED

Smallest weight per cent of the minor phase that is found in 95 % of the series. 1,500 series per pair, 3 seeds together. Where the seeds alone give different limits, their range is in brackets. No measured series with known weight fractions exists in the corpus. Al2Cu has one structure in the database, so there the fit had the exact answer available and its row is optimistic.

| major | minor | full pattern fit | MCR-ALS | NMF |
|---|---|---|---|---|
| Al (fcc) | Al2Cu | 2 | 5 | 5 |
| Al (fcc) | Mg2Si | 5 (2 to 5) | 5 | 10 (5 to 10) |
| Al2Cu | Al (fcc) | 10 | 2 | 2 |
| Mg2Si | Al (fcc) | 5 | 5 | 10 (5 to 10) |
| alpha-Ti | beta-Ti | 20 | 10 | 10 |
| austenite | ferrite | 5 | 5 | 5 |
| beta-Ti | alpha-Ti | 5 | 10 | 20 |
| cementite | ferrite | 20 | 10 (5 to 10) | 5 |
| ferrite | austenite | 5 | 5 (5 to 10) | 20 (10 to 20) |
| ferrite | cementite | 20 | 50 (30 to 50) | > 50 |

The limits can only fall on the tested steps (0.5, 1, 2, 5, 10, 20, 30, 40 and 50 %), so a one-step difference says little. The full-pattern fit has the lower limit in three pairs, MCR-ALS in three, and they are level in four. NMF is worse than both in five. Cementite in ferrite is the weak case: its lines crowd around the strongest ferrite line near 45 degrees, so the full-pattern fit needs 20 wt %, MCR-ALS needs 50 and NMF fails. An earlier run with 60 series gave the same picture.

### Which method wins

| Mixture | Method | Pairs found at 50 % or below | Median limit, where found | Median rms error at 5 % | at 20 % | at 50 % |
|---|---|---|---|---|---|---|
| polymer pair | least squares, identity unknown | 74 of 128 | 40 % | 5 | 12 | 20 |
| polymer pair | least squares, pair known | 81 of 128 | 40 % | 12 | 12 | 12 |
| polymer pair | curve resolution (MCR-ALS), pair known | 115 of 128 | 15 % | 6 | 10 | 21 |
| polymer pair | matrix factorisation (NMF), pair known | 116 of 128 | 20 % | 8 | 10 | 22 |
| mineral filler | least squares, identity unknown | 7 of 12 | 40 % | 4 | 12 | 18 |
| mineral filler | least squares, pair known | 6 of 12 | 40 % | 9 | 13 | 13 |
| mineral filler | curve resolution (MCR-ALS), pair known | 7 of 12 | 15 % | 7 | 12 | 30 |
| mineral filler | matrix factorisation (NMF), pair known | 6 of 12 | 17.5 % | 8 | 11 | 27 |

- **Curve resolution (MCR-ALS) wins below about 20 %**, with matrix factorisation (NMF) close behind. Both need a series of blends and the names of the two materials.
- **Least squares with the pair known is better near 50:50**, where the other two let the components drift into each other. It is also the only one of the three that works on a single spectrum.
- **PE with PP is the pair to worry about.** On the worse of the two instruments no method finds one in the other reliably, even at 50 %. DSC separates them on melting point.

The tool runs least squares, and its intervals show the cost: half of them are wider than 84 points when the components are unknown, and 45 points when you name them with `--components`. Coverage on synthetic mixtures kept aside was 90 % and 90 % for a 90 % target. 

Without `--components`, the tool only says "mixture" when the second share is above 32 % and no single material was named. Lower limits called too many pure samples mixtures.

| Spectrum | Spectra | Tool says mixture | Tool names one material |
|---|---|---|---|
| pure, as recorded | 449 | 0 % | 92 % |
| pure, through the SYNTHETIC distortions | 768 | 0 % | 90 % |
| SYNTHETIC blend, 10 % minor | 768 | 0 % | 91 % |
| SYNTHETIC blend, 20 % minor | 768 | 1 % | 86 % |
| SYNTHETIC blend, 30 % minor | 768 | 3 % | 72 % |
| SYNTHETIC blend, 50 % minor | 768 | 20 % | 49 % |

**So a single infrared spectrum usually misses a blend and names its main component.** If you suspect a blend, name the components, or run DSC on a heating ramp.

### Real mixtures

| Real mixture | Channel | Method | Curves / specimens | Rank correlation | Mean error, points | Rms error, points |
|---|---|---|---|---|---|---|
| LDPE + cellulose | infrared | least squares | 20 / 6 | 0.01 | -2 | 6 |
| LDPE + cellulose | infrared | curve resolution (MCR-ALS) | 20 / 6 | -0.01 | 12 | 30 |
| LDPE + cellulose | infrared | matrix factorisation (NMF) | 20 / 6 | -0.00 | 12 | 29 |
| LDPE + cellulose | infrared | least squares, identity unknown | 20 / 6 | -0.03 | -4 | 6 |
| LDPE + diatomite | infrared | unexplained by the polymer, no reference for the filler | 18 / 6 | 0.40 | 19 | 26 |
| PEF + epoxidised natural rubber | infrared | least squares | 3 / 3 | 1.00 | -4 | 6 |
| PEF + epoxidised natural rubber | infrared | curve resolution (MCR-ALS) | 3 / 3 | 1.00 | -5 | 8 |
| PEF + epoxidised natural rubber | infrared | matrix factorisation (NMF) | 3 / 3 | 1.00 | -1 | 8 |
| PBF + epoxidised natural rubber | infrared | least squares | 3 / 3 | 1.00 | -18 | 22 |
| PBF + epoxidised natural rubber | infrared | curve resolution (MCR-ALS) | 3 / 3 | 1.00 | -21 | 24 |
| PBF + epoxidised natural rubber | infrared | matrix factorisation (NMF) | 3 / 3 | 1.00 | -4 | 6 |
| PA6 + PA66 with 1 % or more carbon nanotubes | DSC, cooling | least squares | 17 / 17 | 0.95 | 10 | 19 |
| PA6 + PA66 with 1 % or more carbon nanotubes | DSC, cooling | curve resolution (MCR-ALS) | 17 / 17 | 0.93 | 10 | 20 |
| PA6 + PA66 with 1 % or more carbon nanotubes | DSC, cooling | matrix factorisation (NMF) | 17 / 17 | 0.93 | 11 | 20 |
| PA6 + PA66 | DSC, cooling | least squares | 12 / 12 | 0.85 | -12 | 20 |
| PA6 + PA66 | DSC, cooling | curve resolution (MCR-ALS) | 12 / 12 | 0.92 | -9 | 17 |
| PA6 + PA66 | DSC, cooling | matrix factorisation (NMF) | 12 / 12 | 0.95 | -8 | 16 |
| PA6 + PA66 with 1 % or more carbon nanotubes | DSC, heating | least squares | 9 / 9 | 0.87 | -1 | 7 |
| PA6 + PA66 with 1 % or more carbon nanotubes | DSC, heating | curve resolution (MCR-ALS) | 9 / 9 | 0.95 | -1 | 8 |
| PA6 + PA66 with 1 % or more carbon nanotubes | DSC, heating | matrix factorisation (NMF) | 9 / 9 | 0.86 | -1 | 8 |
| PA6 + PA66 | DSC, heating | least squares | 13 / 13 | 0.98 | 3 | 18 |
| PA6 + PA66 | DSC, heating | curve resolution (MCR-ALS) | 13 / 13 | 0.98 | 2 | 18 |
| PA6 + PA66 | DSC, heating | matrix factorisation (NMF) | 13 / 13 | 0.98 | 2 | 18 |
| PA6 + PA66 with 1 % or more carbon nanotubes | DSC, heating | area above and below 235 degC, no reference curves | 9 / 9 | 0.86 | -2 | 6 |
| PA6 + PA66 | DSC, heating | area above and below 235 degC, no reference curves | 13 / 13 | 0.94 | 3 | 15 |
| PE in substrate | reflectance | least squares | 36 / 36 | 0.70 | 28 | 39 |
| PET in substrate | reflectance | least squares | 36 / 36 | 0.85 | 17 | 28 |
| PLA in substrate | reflectance | least squares | 36 / 36 | 0.78 | 17 | 29 |
| PP in substrate | reflectance | least squares | 36 / 36 | 0.71 | 32 | 45 |
| PVC in substrate | reflectance | least squares | 36 / 36 | 0.78 | 16 | 28 |
| SBR in substrate | reflectance | least squares | 36 / 36 | 0.44 | -1 | 18 |

- PA6 with PA66 by DSC is the only sizeable real test. The ranking is right and the numbers are 7 to 20 points off.
- 1 to 10 % cellulose in LDPE is not seen by infrared at all, in line with synthetic limits of 10 % and up for every pair.
- The rubber blends have three spectra each. They show that the method runs and nothing more.
- Version 2 added about 200 more infrared curves of filled plastics and blends, mostly PLA with layered hydroxides or lignin and PE with fillers. They are not unmixed yet, because the corpus has no pure spectrum of most of those fillers.

### Blends worth your instrument time

Melt-mix them (or press pellets together twice) and measure three spots or pieces each. Weigh the pellets. Loose pellets in a cup don't count, because ATR sees only the top micrometre or two.

1. **HDPE with PP at 0, 5, 10, 20, 50 and 100 wt %, by infrared and DSC.** The commonest recycling blend, the hardest pair above, and a direct test of the claim that DSC rescues infrared.
2. **PP with calcium carbonate at 0, 5, 10, 20 and 40 wt %, by ATR infrared and TGA.** The corpus has no ATR filler data, and the TGA residue gives the true loading.
3. **PET with PP at 5, 10, 20 and 50 wt %, by infrared.** An easy pair. If this fails, the fault is in the method and not the pair.

Skip PA6 with PA66 unless you have the time: 45 real curves exist already.

## Fusion

Any subset of channels can be combined. Each contributes calibrated probabilities. If two channels each rule out what the other still allows, at 95 %, the answer is CONFLICT and the tool names the measurement to repeat. With three or more, one that contradicts the rest is set aside and named, see below. The answering limit is set per combination on dev cases. I changed it from one shared limit after the first run answered too readily from DSC with TGA. A combination also needs at least one measurement that names a material by itself. When I added that rule, on version 2's dev cases, combinations without one were right 80 % of the time when they answered, and the others 99 %. The rule was prompted by one wrong case from a held-out source, so the held-out numbers below are a second look.

These cases are **assembled**: one record per channel, same material, different physical samples, all from held-out sources.

| Channels | Cases | Accuracy if forced | Right when it answers | No answer | of which CONFLICT |
|---|---|---|---|---|---|
| infrared | 2800 | 82 % (77 to 87) | 97 % | 18 % | 0 % |
| raman | 2800 | 91 % (87 to 95) | 94 % | 5 % | 0 % |
| reflectance | 1200 | 66 % (57 to 75) | n/a | 100 % | 0 % |
| dsc | 1400 | 57 % (46 to 66) | 83 % | 61 % | 0 % |
| infrared + raman | 2800 | 97 % (95 to 99) | 99 % | 5 % | 2 % |
| infrared + reflectance | 2800 | 82 % (77 to 87) | 97 % | 18 % | 0 % |
| infrared + dsc | 2800 | 83 % (78 to 87) | 97 % | 18 % | 0 % |
| raman + reflectance | 2800 | 93 % (89 to 97) | 96 % | 9 % | 0 % |
| raman + dsc | 2800 | 94 % (90 to 98) | 96 % | 12 % | 0 % |
| reflectance + dsc | 2000 | 57 % (49 to 65) | 84 % | 72 % | 0 % |
| infrared + raman + reflectance | 2800 | 97 % (95 to 99) | 99 % | 5 % | 2 % |
| infrared + raman + dsc | 2800 | 97 % (95 to 99) | 99 % | 4 % | 2 % |
| infrared + reflectance + dsc | 2800 | 83 % (78 to 88) | 97 % | 18 % | 0 % |
| raman + reflectance + dsc | 2800 | 94 % (90 to 98) | 97 % | 12 % | 0 % |
| infrared + raman + reflectance + dsc | 2800 | 97 % (95 to 99) | 99 % | 4 % | 2 % |

### Several measurements, one of them odd

One measurement that contradicts the others used to turn the whole answer into CONFLICT, however many agreed. Now it is set aside when it is the only one that contradicts, at least two of the others put the same material first by themselves, and those others would give an answer without it. The tool then says which measurement it set aside and what that one points to. The test swaps one measurement for that of another material, as if a sample had been mixed up. **The swaps are SIMULATED, the spectra are measured.** The rule was chosen on the development sources, out of four versions of it.

| Sources | Measurements | Cases | Number | Named right / wrong, before | Named right / wrong, now | CONFLICT | No name | Odd one named, when the answer is right |
|---|---|---|---|---|---|---|---|---|
| development | 2 | all of one material | 3,180 | 70 % / 2 % | **70 %** / 2 % | 2 % | 26 % |  |
| development | 3 | all of one material | 1,980 | 81 % / 0 % | **83 %** / 0 % | 3 % | 13 % |  |
| development | 4 | all of one material | 720 | 87 % / 0 % | **95 %** / 0 % | 2 % | 3 % |  |
| development | 5 | all of one material | 120 | 86 % / 0 % | **99 %** / 0 % | 1 % | 0 % |  |
| development | 2 | one swapped (SIMULATED) | 3,180 | 21 % / 23 % | **21 %** / 23 % | 30 % | 27 % | 69 % |
| development | 3 | one swapped (SIMULATED) | 1,980 | 38 % / 8 % | **53 %** / 9 % | 24 % | 14 % | 80 % |
| development | 4 | one swapped (SIMULATED) | 720 | 50 % / 2 % | **77 %** / 3 % | 16 % | 5 % | 78 % |
| development | 5 | one swapped (SIMULATED) | 120 | 54 % / 0 % | **86 %** / 0 % | 14 % | 0 % | 77 % |
| held out | 2 | all of one material | 2,580 | 86 % / 1 % | **86 %** / 1 % | 1 % | 12 % |  |
| held out | 3 | all of one material | 1,140 | 94 % / 1 % | **94 %** / 1 % | 1 % | 5 % |  |
| held out | 4 | all of one material | 180 | 98 % / 1 % | **98 %** / 1 % | 0 % | 1 % |  |
| held out | 2 | one swapped (SIMULATED) | 2,580 | 29 % / 26 % | **29 %** / 26 % | 28 % | 16 % | 82 % |
| held out | 3 | one swapped (SIMULATED) | 1,140 | 45 % / 10 % | **70 %** / 10 % | 14 % | 5 % | 89 % |
| held out | 4 | one swapped (SIMULATED) | 180 | 47 % / 1 % | **79 %** / 2 % | 16 % | 4 % | 85 % |

- **Two measurements can't settle a contradiction.** With one of two swapped, the tool often still gives a name, because a weak technique rarely contradicts openly. A third measurement is what makes a mix-up visible.
- **Two against two stays a CONFLICT.**
- The last column counts the swapped technique as named when the tool lists it as pointing elsewhere or against the answer.
- Everything that isn't combined is held against the answer instead (`ident/together.py`): density, refractive index, elemental analysis, elements from EDS or XRF, DMA, evolved gas, ToF-SIMS, pyrolysis and EELS. The tool prints how many measurements back the answer and which speak against it, for example PVC without chlorine. That list never changes the answer, and it was checked in unit tests only.

What each channel adds to the other three:

| Channel added last | Gain, points (95 % interval) | Cases that have it |
|---|---|---|
| Infrared | +3.5 (+0.1 to +7.2) | 2800 |
| Raman | +14.5 (+10.1 to +19.4) | 2800 |
| Reflectance | +0.1 (-1.3 to +1.3) | 1200 |
| DSC | +0.3 (+0.0 to +1.1) | 1400 |

**Infrared with Raman is the pair that pays. Reflectance and DSC add almost nothing, so leave them out of the fusion when you have both spectra.** They stay in the tool for cases with nothing else. Its most common wrong names, all four together: ABS called PS (16 cases) and cellulose called PU (7 cases). The nitrile check was not part of this table, and the ABS cases called PS are the ones it is meant for. Fusion was not tested on unfamiliar materials, so the warning above applies to it too.

Samples that really were measured by two or more methods, each predicted without its own source:

| Channels | Material | Samples | Fused best guess right | Each channel alone right | Answered | Answered and right | Conflict |
|---|---|---|---|---|---|---|---|
| dsc + tga | PE | 13 | 13 | dsc 12; tga 12 | 1 | 1 | 0 |
| dsc + tga | PLA | 7 | 7 | dsc 7; tga 6 | 0 | 0 | 0 |
| dsc + tga | PP | 4 | 3 | dsc 3; tga 2 | 0 | 0 | 0 |
| infrared + dsc | PE | 66 | 66 | infrared 66; dsc 60 | 66 | 66 | 0 |
| infrared + dsc + tga | PE | 1 | 1 | infrared 1; dsc 0; tga 1 | 1 | 1 | 0 |
| infrared + dsc + tga | PP | 4 | 4 | infrared 4; dsc 1; tga 3 | 4 | 4 | 0 |
| raman + dsc | PP | 9 | 9 | raman 9; dsc 9 | 9 | 9 | 0 |

This is the harder test, because real channels share a sample and so share its problems. With a spectrum present, all 80 samples are right, but 65 of those are one polyethylene study. **DSC with TGA and no spectrum is still not safe to answer from**: its best guess was right on 23 of 24, with DSC alone right on 22 and TGA alone on 20, but on version 3 the same samples gave 19. In version 1 the same pair answered all 24 and was wrong on 9. Until a larger test shows it is safe, the tool abstains on that pair and prints both opinions, unless DSC names the material by itself, which it did once, rightly. No real sample triggered CONFLICT, so that path is tested on assembled cases and in the unit tests only.

## What to measure next

When the tool can't name a sample, it now says which measurement would help most. For each one not taken yet it works out how often the right material would then come first, from the current ranking and from what that technique said about each candidate in laboratories it had not seen. Tested on held-out cases that one measurement had left open, with at least two others to choose from:

| Measured first | Cases / materials | Right one first now | After the advised measurement | After one picked at random | The tool's own estimate |
|---|---|---|---|---|---|
| DSC | 843 / 7 | 40 % | **95 %** | 95 % | 70 % |
| Infrared | 136 / 8 | 31 % | **91 %** | 70 % | 64 % |
| Raman | 132 / 5 | 42 % | **94 %** | 87 % | 69 % |
| Reflectance | 1,200 / 6 | 64 % | **92 %** | 92 % | 67 % |

- **The advice is worth following after an infrared or a Raman spectrum.** After DSC or near-infrared any spectrum helps about as much, and the advice was no better than taking either.
- The tool's own estimate is cautious: the right material came first more often than it said, in every row.
- These cases are assembled from different specimens, like those under "Fusion", and there are only 6 to 8 materials in each row.
- A few fixed rules cover what a ranking can't show, and they were not tested: DSC for the grade of PE, nylon or PET, infrared when Raman says PE (EVA looks the same there), DSC when the infrared reads as a mixture, Raman to settle ABS against polystyrene, and pyrolysis GC-MS or EDS with diffraction for a sample unlike anything known.

## Using it

```
python -m ident.identify --ir film.csv --raman film.txt
python -m ident.identify --ir blend.csv --components PE,PP
python -m ident.identify --powder pattern.xy --elements Ti,O
python -m ident.identify --powder steel.xy --tube Co --composition Fe=66,Cr=17,Ni=12,Mo=2.5
python -m ident.identify --gcms product.txt
python -m ident.identify --index 2.61 --elements Ti,O
python -m ident.identify --raman film.txt --density 1.19 --index 1.49
python -m ident.identify --pygcms sum.txt --pyproducts peaks.txt --chns C=60,H=8.1,N=0
python -m ident.identify --msms scan.txt --precursor 279.159
python -m ident.identify --c13 "171.1 60.4 21.0 14.2" --solvent CDCl3
python -m ident.identify --dsc run.csv --mass 5.2 --rate 10 --exo down
```

An answer can carry a low probability, because the 90 % set can hold one material that is itself unlikely. The tool then prints "weak". With version 2's model, one polymer it was never taught (PEF, a relative of PET) came out this way, as PET at 30 %.

The shipped model is trained on every source, held-out ones included. The accuracy to quote is the one above, measured before that.

## Limits of this card

- The model in the tool is one random start (seed 0). "Five random starts" shows how far others differ.
- The mixture, older diffraction, EDS, pyrolysis and molecule sections were scored on version 3 and not repeated: versions 4 and 5 added no pure material to them that would change the result, apart from powder diffraction, which has new tests.
- 80 held-out infrared records are labelled "PET or polyester" and count as an unfamiliar material. The tool calls most of them PET, so its rate of false names is overstated by about that much.
- The corpus labels cellulose acetate as cellulose, and one PS and PVC blend as PS. Both show up as "errors" in Raman.
- Search or model was chosen on dev sources, where the model looked slightly better. On the held-out sources the search leads in infrared, reflectance and TGA and the model in Raman and DSC. I have not switched, because choosing on the test set would spoil it.

Statistics and uncertainty handling followed Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026), *Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents*, [arXiv:2609.00065](https://doi.org/10.48550/arXiv.2609.00065).
