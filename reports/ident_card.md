# Identification card

**Infrared and visible-laser Raman are usable on laboratories the tool has never seen, and combining them helps. The trained model does not clearly beat a plain library search in either. DSC now has a fair search baseline and the model still beats it, but neither is sure enough to name a material. The tool answers only when model and search agree. On held-out infrared that is 72 % of the records, and 99 % of those answers are right. One spectrum is best read as a shortlist: infrared and Raman of the same plastic together put the right one first in 95 % of the held-out cases. Corpus version 3 barely changed the accuracy, but it showed that the answering threshold was fragile, and that is fixed.**

Corpus: version 3 of 2026-12-25 (29421 split records, 9c545164c330). All tables below are written by `ident/card.py` from the files in `results/`. Most numbers are one run with seed 0 on one 4-core machine. The SIMULATED alloy limits, the SYNTHETIC infrared limits (three seeds each) and the five-seed table come from a computing cluster.

## Old corpus against new

Version 3 added mostly other measurement types: diffraction, EDS, XRF and XPS. For the channels that are scored here it changed little. Same method and same held-out records, trained once on version 2's sources and once on all of version 3's:

| Channel | Method | Held-out sources | Records / sources | Trained on version 2 | Trained on version 3 | Gain, points (95 % interval) |
|---|---|---|---|---|---|---|
| DSC | library search | in version 2 | 97 / 11 | 60 % | 60 % | +0.0 (+0.0 to +0.0) |
| DSC | trained model | in version 2 | 97 / 11 | 76 % | 75 % | -1.0 (-3.3 to +0.0) |
| Infrared | library search | in version 2 | 3,279 / 39 | 82 % | 82 % | +0.3 (+0.1 to +0.7) |
| Infrared | trained model | in version 2 | 3,279 / 39 | 76 % | 76 % | -0.2 (-0.6 to +0.4) |
| Infrared | library search | added in version 3 | 25 / 2 | 44 % | 40 % | -4.0 (-12.0 to +0.0) |
| Infrared | trained model | added in version 3 | 25 / 2 | 32 % | 28 % | -4.0 (-12.0 to +0.0) |

Training records: DSC went from 557 to 629 records and from 35 to 36 sources, Infrared went from 13,328 to 13,410 records and from 60 to 63 sources. Raman and reflectance got no new record, so their scores can only change through the answering threshold.

**What changed is how fragile the answering threshold was.** It was set so that 90 % of the material in unseen sources is covered, with every development source counting equally. There are only 9 such sources in infrared, so the threshold hung on the worst one. Adding one clean source of 60 records lowered it, and the model then answered 86 % of the held-out infrared records and was right on 86 % of those, against 68 % and 99 % before. The accuracy had not changed at all. The threshold must now hold with any one development source left out, which is the more cautious choice. The model then answers 76 % and is right on 93 % of those. Of its 168 wrong answers, 149 come from one source, described below, and without it the figure is 99 %. I made this change after seeing the held-out result, so the answer columns below are a second look. **Read "right when it answers" as a figure that one odd laboratory can move by ten points.**

## The score table

Three ways of scoring the same identifier. Quote the bold column.

- *Within source*: new specimens, but the instrument was seen in training.
- *Held-out sources*: every laboratory in the test is new. No model or threshold was tuned on it. Three rules were added after the first look, and each is marked where it appears.
- *Leaked random split*: scans of the same specimen sit on both sides. It is here to show how flattering it is.

| Channel | Method | Within source | Held-out sources (95 % interval) | Leaked random split | Held-out, mean over classes | Held-out records / specimens / sources |
|---|---|---|---|---|---|---|
| Infrared | library search | 94 % | **82 %** (65 to 92) | 98 % | 54 % | 3,304 / 1,147 / 41 |
| Infrared | trained model | 95 % | **76 %** (57 to 88) | 95 % | 43 % | 3,304 / 1,147 / 41 |
| Raman | library search | 91 % | **68 %** (62 to 74) | 93 % | 81 % | 462 / 317 / 7 |
| Raman | trained model | 93 % | **75 %** (69 to 81) | 97 % | 84 % | 462 / 317 / 7 |
| Reflectance | library search | 97 % | **78 %** (63 to 90) | 99 % | 81 % | 41 / 37 / 3 |
| Reflectance | trained model | 97 % | **66 %** (50 to 80) | 99 % | 78 % | 41 / 37 / 3 |
| DSC | library search | 88 % | **60 %** (50 to 70) | 86 % | 67 % | 98 / 73 / 12 |
| DSC | trained model | 93 % | **74 %** (66 to 82) | 92 % | 60 % | 98 / 73 / 12 |
| TGA | library search | not possible | **64 %** (51 to 79) | not possible | 59 % | 50 / 41 / 22 |
| TGA | trained model | not possible | **56 %** (40 to 74) | not possible | 56 % | 50 / 41 / 22 |

Intervals are bootstrapped over specimens, because repeat scans of one piece are not independent. They do not cover the choice of laboratories, which is the larger unknown: 5 of the 7 Raman and 33 of the 41 infrared test sources hold fewer than 25 records, and reflectance has 3 sources in all. TGA has 50 pure curves in the scored set, so each source was left out in turn and neither of the other two scores exists.

**The infrared number is really two numbers.** One source, `ftir_filter`, makes up 900 of the 3,304 held-out records, on 13 materials, and it was recorded with a filter membrane in the beam. On it the search gets 43 % and the model 20 %. On the other 40 sources together the search gets 96 % and the model 96 %. The headline keeps the bad source in, because it was in the test from the start.

Infrared, sources with 20 records or more:

| Held-out source | Records | Search | Model |
|---|---|---|---|
| `ps_lids` | 1127 | 98 % | 97 % |
| `ftir_filter` | 900 | 43 % | 20 % |
| `os_adamopoulou` | 452 | 96 % | 99 % |
| `os_davidson` | 298 | 97 % | 95 % |
| `dsc_biolldpe` | 192 | 100 % | 100 % |
| `aged_env_ftir` | 102 | 98 % | 100 % |
| `dsc_pepp_env` | 49 | 84 % | 100 % |
| `ftir_metalloid` | 48 | 88 % | 88 % |
| `mnhn` | 24 | 38 % | 25 % |
| `blop` | 22 | 86 % | 91 % |

**So is the Raman number.** `raman_duv` was excited at 248.6 nm, and every other source used visible or near-infrared light where it is stated. On its 202 records the search gets 40 % and the model 50 %. On the other 6 sources they get 90 % and 93 %. **Don't use this tool on deep-ultraviolet Raman spectra.**

| Held-out source | Records | Search | Model |
|---|---|---|---|
| `raman_duv` | 202 | 40 % | 50 % |
| `os_slopp` | 199 | 89 % | 94 % |
| `pmc_12201965` | 22 | 86 % | 91 % |
| `blop` | 21 | 86 % | 86 % |
| `rod` | 16 | 100 % | 100 % |
| `pmc_13534651` | 1 | 100 % | 100 % |
| `pmc_9842651` | 1 | 100 % | 100 % |

## Calibration and the right to say nothing

The operating point is set on development sources only: a 90 % conformal set, answered only when one material is left in it, and 5 % of known material allowed to be rejected as unfamiliar. Its levels were fixed before the held-out sources were opened. The leave-one-source-out rule described above came after.

| Channel | Method | Accuracy if forced to answer | Right when it answers | Abstains on known materials | ECE | Abstains on materials it was never taught | Records |
|---|---|---|---|---|---|---|---|
| Infrared | library search | 82 % | 93 % (76 to 98) | 45 % | 0.28 | 64 % of 929 | 3,304 |
| Infrared | trained model | 76 % | 93 % (83 to 98) | 24 % | 0.09 | 76 % of 929 | 3,304 |
| Raman | library search | 68 % | 95 % (92 to 98) | 60 % | 0.13 | 75 % of 1,173 | 462 |
| Raman | trained model | 75 % | 99 % (99 to 100) | 52 % | 0.04 | 88 % of 1,173 | 462 |
| Reflectance | library search | 78 % | 100 % (100 to 100) | 68 % | 0.18 | 99 % of 1,358 | 41 |
| Reflectance | trained model | 66 % | 100 % (100 to 100) | 71 % | 0.32 | 99 % of 1,358 | 41 |
| DSC | library search | 60 % | n/a | 100 % | 0.34 | 100 % of 39 | 98 |
| DSC | trained model | 74 % | n/a | 100 % | 0.36 | 100 % of 39 | 98 |
| TGA | library search | 64 % | n/a | 100 % | 0.31 | none in the test | 50 |
| TGA | trained model | 56 % | n/a | 100 % | 0.16 | none in the test | 50 |

![Reliability](figures/reliability.png)

![Trade-off](figures/abstain_tradeoff.png)

- The model's probabilities are well calibrated for infrared and Raman (ECE below 0.1).
- For reflectance, DSC and TGA the ECE rests on 41, 98 and 50 records. Read those reliability plots as sketches.
- When the model does answer on a material it knows, it is right on 93 % of the infrared records and more than 99 % of the Raman ones. It answers on 76 % of the infrared records and 48 % of the Raman ones.

**Unfamiliar materials are not reliably rejected.** This is the weakest part of the infrared and Raman identifiers. When a class is removed from training and then shown to them, the trained model often names a relative with confidence: polystyrene becomes ABS, for example.

| Channel | Class removed from training | Records / specimens | Search abstains | Model abstains | Both-agree rule abstains |
|---|---|---|---|---|---|
| Infrared | ABS | 11 / 11 | 100 % | 18 % | 18 % |
| Infrared | PA | 88 / 29 | 70 % | 99 % | 100 % |
| Infrared | PC | 66 / 7 | 53 % | 100 % | 100 % |
| Infrared | PE | 869 / 615 | 88 % | 68 % | 76 % |
| Infrared | PET | 69 / 10 | 77 % | 90 % | 94 % |
| Infrared | PLA | 128 / 69 | 81 % | 96 % | 100 % |
| Infrared | PMMA | 120 / 2 | 87 % | 100 % | 100 % |
| Infrared | POM | 60 / 1 | 100 % | 98 % | 98 % |
| Infrared | PP | 228 / 169 | 99 % | 17 % | 40 % |
| Infrared | PS | 1274 / 89 | 96 % | 18 % | 97 % |
| Infrared | PTFE | 60 / 1 | 100 % | 100 % | 100 % |
| Infrared | PU | 72 / 8 | 89 % | 100 % | 100 % |
| Infrared | PVC | 158 / 95 | 27 % | 97 % | 100 % |
| Infrared | calcite | 6 / 6 | 33 % | 83 % | 83 % |
| Infrared | cellulose | 71 / 11 | 75 % | 100 % | 100 % |
| Infrared | iron oxide | 13 / 13 | 85 % | 85 % | 85 % |
| Infrared | silicone | 5 / 5 | 80 % | 100 % | 100 % |
| Raman | ABS | 10 / 10 | 100 % | 40 % | 40 % |
| Raman | PA | 17 / 17 | 24 % | 59 % | 59 % |
| Raman | PC | 9 / 9 | 89 % | 100 % | 100 % |
| Raman | PE | 116 / 77 | 57 % | 90 % | 90 % |
| Raman | PET | 69 / 29 | 75 % | 88 % | 88 % |
| Raman | PLA | 19 / 19 | 79 % | 95 % | 95 % |
| Raman | PMMA | 5 / 5 | 20 % | 40 % | 40 % |
| Raman | PP | 125 / 59 | 92 % | 82 % | 91 % |
| Raman | PS | 23 / 23 | 30 % | 4 % | 4 % |
| Raman | PU | 12 / 12 | 58 % | 83 % | 83 % |
| Raman | PVC | 14 / 14 | 64 % | 100 % | 100 % |
| Raman | calcite | 17 / 17 | 71 % | 76 % | 82 % |
| Raman | cellulose | 26 / 26 | 46 % | 62 % | 62 % |

So the tool uses a second-opinion rule: it answers only when the model is sure *and* the library search names the same material. I added this rule after seeing the failure above, so its held-out numbers are a second look at those sources. The dev rows are the cleaner check.

| Channel | Sources | Answers when | Answers known materials | Right when it answers | Abstains on unfamiliar materials |
|---|---|---|---|---|---|
| Infrared | dev, one left out in turn | search alone | 44 % | 91 % | 69 % of 2,352 |
| Infrared | dev, one left out in turn | model alone | 81 % | 91 % | 81 % of 2,352 |
| Infrared | dev, one left out in turn | **both agree** | 77 % | 94 % | 83 % of 2,352 |
| Infrared | held out | search alone | 55 % | 93 % | 64 % of 929 |
| Infrared | held out | model alone | 76 % | 93 % | 76 % of 929 |
| Infrared | held out | **both agree** | 72 % | 99 % | 80 % of 929 |
| Raman | dev, one left out in turn | search alone | 56 % | 94 % | 60 % of 166 |
| Raman | dev, one left out in turn | model alone | 83 % | 91 % | 76 % of 166 |
| Raman | dev, one left out in turn | **both agree** | 81 % | 92 % | 77 % of 166 |
| Raman | held out | search alone | 40 % | 95 % | 75 % of 1,173 |
| Raman | held out | model alone | 49 % | 99 % | 88 % of 1,173 |
| Raman | held out | **both agree** | 48 % | 99 % | 91 % of 1,173 |
| Reflectance | dev, one left out in turn | search alone | 92 % | 100 % | none there |
| Reflectance | dev, one left out in turn | model alone | 91 % | 100 % | none there |
| Reflectance | dev, one left out in turn | **both agree** | 91 % | 100 % | none there |
| Reflectance | held out | search alone | 32 % | 100 % | 99 % of 1,358 |
| Reflectance | held out | model alone | 24 % | 100 % | 100 % of 1,358 |
| Reflectance | held out | **both agree** | 24 % | 100 % | 100 % of 1,358 |

(This was a separate training run, so the model rows differ from the operating-point table by a point or two.)

It helps in both ways and cures neither. On held-out infrared the rule answers 72 % of the records and is right on 99 % of those, and it is the answer the tool prints. It still names ABS as something else when ABS was never taught, and often PP too. In Raman nothing here rejects polystyrene, ABS or PMMA well once they are missing from training.

### Five random starts

The same training repeated with five seeds on the held-out sources, lowest to highest. The library search has no random part.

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

Classes (13,410 training records): ABS, PA, PC, PE, PET, PLA, PMMA, POM, PP, PS, PTFE, PU, PVC, calcite, cellulose, epoxy, iron oxide, quartz, silicone, talc.

Five most common confusions:

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PE | PA | 119 | 2 | `ftir_filter` | The 1646 cm-1 band of the cellulose nitrate membrane, read as amide I |
| cellulose | PA | 61 | 2 | `ftir_filter`, `pmc_10480443` | The 1646 cm-1 band of the cellulose nitrate membrane, read as amide I |
| PC | PA | 60 | 1 | `ftir_filter` | The 1646 cm-1 band of the cellulose nitrate membrane, read as amide I |
| PTFE | PA | 60 | 1 | `ftir_filter` | The 1646 cm-1 band of the cellulose nitrate membrane, read as amide I |
| POM | PA | 59 | 1 | `ftir_filter` | The 1646 cm-1 band of the cellulose nitrate membrane, read as amide I |

Nearly all of these come from the one filter source. Those spectra are mostly the membrane under the particle: the bands at 1646, 1280 and 836 cm-1 are those of cellulose nitrate, and they are there whatever the particle is. The first of them sits on the amide I band (about 1640) that marks a polyamide. The corpus notes call the membrane "cellulose-type", and the nitrate is my reading of the bands. Subtracting a blank-filter spectrum, or lifting particles off the filter, would do more than any change to the model. Without that source, the most common confusions are these:

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PS | PP | 21 | 1 | `ps_lids` | Too few specimens to say |
| ABS | PS | 8 | 8 | `os_davidson` | ABS is about half styrene, so the ring lines are the same (Raman 1002, 1032, 1603; infrared 694, 1492, 1601 cm-1). The nitrile band at 2237 that separates them lies in the 1850 to 2700 gap that preprocessing cuts out |
| PE | PP | 8 | 8 | `ftir_metalloid`, `os_adamopoulou`, `os_davidson` | Shared C-H bands near 2850 to 2920 and 1460 cm-1; a weak methyl band at 1377 decides |
| PS | ABS | 5 | 1 | `ps_lids` | Too few specimens to say |
| iron oxide | PE | 4 | 4 | `mnhn` | Too few specimens to say |

HDPE and LDPE are one class here, and so are PA6 and PA66: their spectra differ by less than two instruments do. The band table has 38 bands with assignments and how often each is really seen: [bands_infrared.csv](bands_infrared.csv).

### Raman

Classes (3,782 training records): ABS, PA, PC, PE, PET, PLA, PMMA, POM, PP, PS, PTFE, PU, PVC, calcite, cellulose, silicone.

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PP | PE | 27 | 11 | `raman_duv` | Excited at 248.6 nm. No training spectrum was, and the band heights change with the laser wavelength |
| PET | PE | 14 | 7 | `raman_duv` | Excited at 248.6 nm. No training spectrum was, and the band heights change with the laser wavelength |
| PE | PP | 10 | 5 | `raman_duv` | Excited at 248.6 nm. No training spectrum was, and the band heights change with the laser wavelength |
| PP | silicone | 6 | 5 | `raman_duv` | Excited at 248.6 nm. No training spectrum was, and the band heights change with the laser wavelength |
| PET | PU | 5 | 5 | `raman_duv` | Excited at 248.6 nm. No training spectrum was, and the band heights change with the laser wavelength |

All five come from the deep-ultraviolet source. That the laser wavelength is the cause is my reading and was not tested. I did test the usual suspect, fluorescence: background height hardly separates the misread spectra from the others (AUC 0.6, where 0.5 is chance; 12 misread of 199). So it is not the main cause in this set. Band table, 35 bands: [bands_raman.csv](bands_raman.csv). Without `raman_duv` the most common confusions are these:

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PLA | PET | 2 | 2 | `blop` | Too few specimens to say |
| PA | PE | 1 | 1 | `pmc_12201965` | Too few specimens to say |
| PMMA | PA | 1 | 1 | `pmc_12201965` | Too few specimens to say |
| PP | PC | 1 | 1 | `os_slopp` | No shared line explains it. The search names PP for one of the two, so I suspect the model |
| PP | PET | 1 | 1 | `os_slopp` | Too few specimens to say |

**One more test, taken once.** [Miller 2022](https://osf.io/7cqv4) (CC BY 4.0) is a Raman library of microplastics that nothing here was trained or tuned on. The corpus notes had checked each spectrum's bands against its label before this test:

| Miller 2022 | Spectra / specimens | Materials | Library search | Trained model | Both agree and answer | Of those, right |
|---|---|---|---|---|---|---|
| The spectrum shows the labelled material | 24 / 23 | 9 | 100 % | 100 % | 22 | 22 |
| Every label the tool knows, right or not | 38 / 37 | 14 | 63 % | 63 % | 27 | 22 |
| Materials never taught | 17 / 16 |  |  |  | 6 | 0 |

Where the spectrum shows the material it is labelled as, both methods named every one of the 24 spectra correctly. That is a small set of clear spectra (85 to 100 % at 95 % confidence for a set this size). Most of the other labels are not what the spectrum shows, so the lower score on them says as much about the labels as about the tool. The weak point is the last row: 6 of 17 spectra of materials the tool was never taught still got a name.

### Reflectance (41 held-out records)

Classes: PE, PET, PP, PS, PVC. All its training data comes from one source.

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PE | PVC | 10 | 10 | `usgs_splib07` | Shared C-H overtones near 1200, 1400 and 1730 nm. PVC differs by small shifts, and thick or coloured pieces flatten the bands |
| PET | PVC | 2 | 2 | `refl_soil_mp`, `usgs_splib07` | PET is marked by a narrow aromatic overtone near 1660 nm, which is lost first in dirty or thick pieces |
| PVC | PE | 2 | 2 | `refl_soil_mp`, `usgs_splib07` | Shared C-H overtones near 1200, 1400 and 1730 nm |

### DSC (98 held-out records)

Classes: PA, PC, PE, PET, PLA, PMMA, PP, epoxy, silicone.

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PE | PP | 12 | 12 | `dsc_microwpc`, `pmc_12658212` | Cooling ramps. PE crystallises at 117 degC here and PP between 108 and 126, so the peaks overlap. On heating they melt 40 degC apart |
| PP | PE | 4 | 4 | `dsc_microwpc` | Cooling ramps. PE crystallises at 117 degC here and PP between 108 and 126, so the peaks overlap. On heating they melt 40 degC apart |
| PP | PLA | 3 | 3 | `dsc_rpp` | Both melt between 160 and 180 degC |
| PLA | PC | 2 | 2 | `dsc_pine` | Too few specimens to say |
| PC | PLA | 1 | 1 | `dsc_petpc` | Too few specimens to say |

- **It narrows a family and does not name a grade.** Its 90 % set always held more than one material, so it abstained every time. Forced to guess, the model is right 74 % of the time and the curve search 60 %.
- **Run heating ramps.** The forced guess is right on 32 of 39 heating ramps and 33 of 51 cooling ramps. The other 8, one PP study, do not state a direction, and all are right.
- **Where it does reach a grade:** a melting point separates HDPE from LDPE (about 130 against 110 degC) and PA6 from PA66 (about 220 against 260 degC). The tool prints that as a hint and not as an identification, because the corpus has too few of each to score.
- Tg is always read as the midpoint at half step height (ISO 11357-2), and Tm and Tc as peak temperatures (ISO 11357-3). The code refuses to subtract two values read by different conventions. How few published values that leaves is said below.
- Per cent crystallinity uses literature melting enthalpies: [TA Instruments TN048](https://www.tainstruments.com/pdf/literature/TN048.pdf), and 93 J/g for PLA (Fischer 1973). The 5 % standard uncertainty on them is my allowance for the spread in the literature.

**What this does that NETZSCH Identify does not, and what it does not.** The idea that Identify handles only single polymers is out of date, so please don't use it in the write-up. Its KIMW library covers [1,250 measurements on 174 polymer types](https://analyzing-testing.netzsch.com/en/products/software/identify) and [includes blends](https://analyzing-testing.netzsch.com/en/application-literature/polymer-identification-by-means-of-kimw-database-and-identify). NETZSCH has [quantified HDPE and PP in recyclate](https://analyzing-testing.netzsch.com/en/application-literature/netzsch-tools-to-identify-and-quantify-different-plastic-compositions-in-the-recycling-stream), and sells [Proteus Now Quantify](https://analyzing-testing.netzsch.com/en/application-literature/using-dsc-to-quantify-polymer-mixtures-possiblities-and-challenges) for mixtures, PA6 with PA66 included. Curve search is not new here either. What can be claimed: open data and code, spectra and thermal curves in one tool, accuracy on instruments never seen, published detection limits, and an answer that can be ABSTAIN or CONFLICT.

### TGA (50 records)

Classes: PA, PE, PET, PLA, PMMA, PP, PU, PVC, cellulose, silicone.

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PLA | PMMA | 5 | 5 | `dsc_cups`, `pla_ldh`, `tga_biochar`, `tga_pla_stearate` | Too few specimens to say |
| PP | PA | 5 | 4 | `dsc_cups`, `dsc_pepp_env`, `dsc_ppcf` | Too few specimens to say |
| PP | silicone | 4 | 1 | `dsc_pepp_env` | Too few specimens to say |
| PLA | PVC | 2 | 2 | `tga_plapbsu` | Too few specimens to say |
| PU | PMMA | 2 | 2 | `thermal_softrobotics` | Too few specimens to say |

Version 1 had three plastics and 20 curves, and both methods were right on 90 % or more. With 10 classes and 22 sources the task is harder and the score is 64 % for the search and 56 % for the model. Eleven of the records are one study of weathered PE and PP, where both methods are right on 4. It never answers now, because its limit has to hold with any one source left out. Its real use is the residue, which weighs a mineral or carbon filler directly: PP with 20 % carbon fibre leaves 17.5 to 18 %.

### Diffraction (520 measured patterns, not a trained channel)

Nothing is trained or calibrated here, and diffraction never enters the fusion. The patterns come from many papers with a few each. The tool does three things with a pattern:

1. **Crystal system from the peak positions alone, with no library.** It looks for a unit cell that explains the lines, as instrument software does. It never answers for monoclinic or triclinic cells, and says nothing about most of them.
2. **Phase search against 77,934 SIMULATED patterns.** They are calculated from published crystal structures (Crystallography Open Database, measured cells) and from computed ones (JARVIS). Line positions cannot tell one compound from another with the same structure type, so the tool names a phase only when you give the elements with `--elements`, which EDS or XRF provides. The named phase must hold all of them. Without elements it lists candidates.
3. **Full-pattern fit** with SIMULATED references, reported as R_wp and the Smith-Snyder figure F_N. It named 19 of the 520 patterns. Some of those names are wrong, for silver, gold and similar metals taken for aluminium or austenite, because the right phase was not in the library.

Both were scored on [opXRD](https://zenodo.org/records/15298026)'s measured patterns, whose phases the depositors state:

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

## Reading values and comparing them with a table

This route uses no example spectra. It reads values off the curve and compares them with published ones. For band positions the table now holds 398 infrared and 463 Raman values from papers, beside the short list used before. The search and the model are scored on the same held-out records.

| Channel | Materials in the table | Records / sources | Table lookup, forced | Table lookup answers | Right when it answers | Library search | Trained model |
|---|---|---|---|---|---|---|---|
| Infrared | 14 | 3,151 / 33 | 80 % | 74 % | 98 % | 85 % | 79 % |
| Raman | 15 | 476 / 7 | 47 % | 37 % | 86 % | 66 % | 72 % |

It abstained on 76 % of 1,082 of the infrared records and 82 % of 1,159 of the Raman records of materials it does not list. The larger table names more materials than the short list did and is a little less often right, mostly because papers also list weak bands. The tool prints this as a third opinion beside the answer.

**Tg and Tm: the table exists, but hardly any of it may be used.** Of 594 published melting points, 7 say how they were read (peak or onset). Of 464 glass transitions, 66 do. Values read in different ways are never compared here, so the rest are left out. What remains answers 2 of 83 held-out heating curves. That is too thin to use, and the tool does not show it.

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

The idea to test: one spectrum narrows the sample to five or ten candidates and sometimes names it, and a second kind of spectrum settles it. **It mostly holds, best for infrared with Raman. A second spectrum always left some samples as a shortlist, and infrared with DSC gained little.** It assumes the library contains the material and the two spectra are of different kinds. Every record below comes from a source, laboratory or paper that the identifier never saw.

**Plastics.** Only cases with both measurements are counted, so the numbers differ from the fusion table further down. The two records are from different specimens of the same material, because very few samples were measured both ways. There are at most 20 materials to choose from, so a place in the first five is easier here than for molecules.

| Pair | Used | Materials | Right one first (95 % interval) | In the first three | In the first five | Named | Right when named | Conflict |
|---|---|---|---|---|---|---|---|---|
| infrared + raman | infrared | 13 | **76 %** (70 to 84 %) | 86 % | 87 % | 53 % | 99 % | 0 % |
|  | raman | 13 | **87 %** (82 to 93 %) | 92 % | 95 % | 84 % | 96 % | 0 % |
|  | **both** | 13 | **95 %** (92 to 98 %) | 97 % | 98 % | 85 % | 99 % | 8 % |
| infrared + reflectance | infrared | 5 | **96 %** (92 to 99 %) | 97 % | 98 % | 72 % | 99 % | 0 % |
|  | reflectance | 5 | **77 %** (63 to 88 %) | 82 % | 82 % | 39 % | 100 % | 0 % |
|  | **both** | 5 | **98 %** (97 to 100 %) | 98 % | 99 % | 95 % | 99 % | 0 % |
| infrared + dsc | infrared | 6 | **83 %** (74 to 92 %) | 84 % | 84 % | 68 % | 100 % | 0 % |
|  | dsc | 6 | **62 %** (54 to 67 %) | 98 % | 100 % | 28 % | 72 % | 0 % |
|  | **both** | 6 | **85 %** (77 to 94 %) | 94 % | 99 % | 84 % | 97 % | 0 % |
| raman + reflectance | raman | 5 | **83 %** (76 to 90 %) | 92 % | 98 % | 75 % | 98 % | 0 % |
|  | reflectance | 5 | **78 %** (62 to 88 %) | 82 % | 82 % | 39 % | 100 % | 0 % |
|  | **both** | 5 | **98 %** (94 to 100 %) | 98 % | 99 % | 76 % | 100 % | 0 % |
| raman + dsc | raman | 6 | **88 %** (77 to 91 %) | 94 % | 95 % | 81 % | 97 % | 0 % |
|  | dsc | 6 | **60 %** (53 to 68 %) | 99 % | 100 % | 26 % | 69 % | 0 % |
|  | **both** | 6 | **93 %** (85 to 97 %) | 99 % | 100 % | 74 % | 99 % | 0 % |
| reflectance + dsc | reflectance | 3 | **77 %** (65 to 89 %) | 83 % | 83 % | 33 % | 100 % | 0 % |
|  | dsc | 3 | **78 %** (67 to 87 %) | 98 % | 100 % | 24 % | 92 % | 0 % |
|  | **both** | 3 | **87 %** (81 to 93 %) | 98 % | 100 % | 33 % | 100 % | 0 % |

Infrared's first-five figure is low because of one source of particles on a filter, where the filter is what the spectrum shows. A shortlist cannot repair that. Without it and the deep-ultraviolet Raman source:

| Pair | Used | Materials | Right one first (95 % interval) | In the first three | In the first five | Named | Right when named | Conflict |
|---|---|---|---|---|---|---|---|---|
| infrared + raman | infrared | 12 | **84 %** (79 to 89 %) | 94 % | 94 % | 57 % | 99 % | 0 % |
|  | raman | 12 | **92 %** (89 to 95 %) | 96 % | 98 % | 94 % | 96 % | 0 % |
|  | **both** | 12 | **97 %** (94 to 99 %) | 98 % | 99 % | 90 % | 98 % | 4 % |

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
| infrared | PC | 6 | 2 | 100 % | 100 % | 100 % | 100 % |
| infrared | PS | 1214 | 2 | 97 % | 99 % | 99 % | 99 % |
| infrared | silicone | 5 | 3 | 100 % | 100 % | 100 % | 100 % |
| raman | PC | 9 | 2 | 100 % | 100 % | 100 % | 100 % |
| raman | PMMA | 5 | 5 | 80 % | 80 % | 80 % | 100 % |
| raman | PS | 23 | 2 | 96 % | 100 % | 100 % | 100 % |

This says little yet. The spectra alone were already right on most of these. The library has no index at 589 nm for PE, PP, PA, ABS or PTFE, so for those an index changes nothing. PS and PC lie within 0.01 of each other, so it cannot separate them. The tool shows the re-weighed order beside the answer and never turns it into an answer. The least spread assumed for a plastic (0.01) was set after a first run was too sure of silicone.

**WAXS goes through the diffraction search.** On 102 gypsum board patterns of one laboratory, with the elements given, the tool named 97 and was right on 97. Without the elements it ranked the right phase first on 102 and named 0. The right phase here is gypsum or the hemihydrate, read from the pattern's own first line, because many of the deposit's names contradict the pattern. So this checks that the search agrees with that line. It covers one mineral system and is a demonstration.

Atomic emission (LIBS, glow discharge) gives elements, which go in with `--elements`. UV-Vis, MALDI-TOF and GPC describe a sample and have no route here. Auger, atomic absorption, small-angle scattering, neutron scattering, micro-CT and EBSD have no usable open data, or describe one specimen and not a material.

## A second number: density and CHNS

A density or an elemental analysis cannot name a plastic, but it can settle a shortlist. Here each held-out spectrum is joined with the number that yet another laboratory measured on the same plastic. Densities are compared with the values of the other laboratories, analyses with the composition calculated from the repeat unit. The rows average over plastics, so a plastic with many spectra doesn't dominate.

| Spectrum | Number | Plastics | Held-out spectra | Right one first: alone | with the number | In the first three: alone | with the number |
|---|---|---|---|---|---|---|---|
| infrared | CHNS | ABS, PA, PC, PE, PET, PLA, PP, PS, PU, PVC | 2,363 | 89 % | **93 %** | 99 % | 99 % |
| infrared | density | ABS, PA, PC, PE, PET, PP, PS, PVC | 2,283 | 88 % | **89 %** | 99 % | 99 % |
| raman | CHNS | ABS, PA, PC, PE, PET, PLA, PMMA, PP, PS, PU, PVC | 419 | 82 % | **90 %** | 90 % | 99 % |
| raman | density | ABS, PA, PC, PE, PET, PP, PS, PVC | 383 | 84 % | **89 %** | 92 % | 99 % |
| reflectance | CHNS | PE, PET, PP, PS, PVC | 41 | 78 % | **89 %** | 91 % | 91 % |
| reflectance | density | PE, PET, PP, PS, PVC | 41 | 78 % | **80 %** | 91 % | 91 % |

- **A density helps Raman most.** With it, PET rises from 49 % to 78 % and PP from 58 % to 72 %. Infrared is already right on most of these plastics.
- **It can also mislead.** PVC falls from 86 % to 71 %, because its density depends on the recipe and only two laboratories gave one. Glass fibre, plasticiser and foam shift a density too, and those samples are left out of the table.
- **These plastics are the easy ones, because they have a reference value.** PLA, PTFE and silicone have no usable density in the library and get an average chance. So a wrong candidate without a value is pushed down, and that flatters the scores.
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

Without `--components`, the tool only says "mixture" when the second share is above 36 % and no single material was named. Lower limits called too many pure samples mixtures.

| Spectrum | Spectra | Tool says mixture | Tool names one material |
|---|---|---|---|
| pure, as recorded | 443 | 0 % | 88 % |
| pure, through the SYNTHETIC distortions | 768 | 0 % | 80 % |
| SYNTHETIC blend, 10 % minor | 768 | 0 % | 79 % |
| SYNTHETIC blend, 20 % minor | 768 | 1 % | 72 % |
| SYNTHETIC blend, 30 % minor | 768 | 1 % | 54 % |
| SYNTHETIC blend, 50 % minor | 768 | 16 % | 29 % |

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

Any subset of channels can be combined. Each contributes calibrated probabilities. If two channels each rule out what the other still allows, at 95 %, the answer is CONFLICT and the tool names the measurement to repeat. The answering limit is set per combination on dev cases. I changed it from one shared limit after the first run answered too readily from DSC with TGA. A combination also needs at least one measurement that names a material by itself. When I added that rule, on version 2's dev cases, combinations without one were right 80 % of the time when they answered, and the others 99 %. The rule was prompted by one wrong case from a held-out source, so the held-out numbers below are a second look.

These cases are **assembled**: one record per channel, same material, different physical samples, all from held-out sources.

| Channels | Cases | Accuracy if forced | Right when it answers | No answer | of which CONFLICT |
|---|---|---|---|---|---|
| infrared | 2600 | 77 % (68 to 84) | 99 % | 45 % | 0 % |
| raman | 2600 | 87 % (82 to 92) | 96 % | 16 % | 0 % |
| reflectance | 1000 | 76 % (60 to 87) | 100 % | 62 % | 0 % |
| dsc | 1200 | 61 % (52 to 66) | 70 % | 72 % | 0 % |
| infrared + raman | 2600 | 94 % (90 to 98) | 99 % | 14 % | 7 % |
| infrared + reflectance | 2600 | 78 % (69 to 84) | 99 % | 36 % | 0 % |
| infrared + dsc | 2600 | 78 % (69 to 85) | 97 % | 38 % | 0 % |
| raman + reflectance | 2600 | 86 % (81 to 92) | 96 % | 17 % | 0 % |
| raman + dsc | 2600 | 90 % (86 to 95) | 96 % | 18 % | 0 % |
| reflectance + dsc | 1600 | 68 % (58 to 74) | 82 % | 67 % | 0 % |
| infrared + raman + reflectance | 2600 | 94 % (90 to 98) | 99 % | 14 % | 7 % |
| infrared + raman + dsc | 2600 | 94 % (90 to 98) | 99 % | 14 % | 7 % |
| infrared + reflectance + dsc | 2600 | 79 % (70 to 85) | 98 % | 35 % | 0 % |
| raman + reflectance + dsc | 2600 | 91 % (86 to 95) | 97 % | 18 % | 0 % |
| infrared + raman + reflectance + dsc | 2600 | 95 % (90 to 98) | 99 % | 14 % | 7 % |

What each channel adds to the other three:

| Channel added last | Gain, points (95 % interval) | Cases that have it |
|---|---|---|
| Infrared | +3.3 (-1.7 to +7.4) | 2600 |
| Raman | +16.0 (+10.5 to +24.0) | 2600 |
| Reflectance | +0.5 (+0.0 to +1.6) | 1000 |
| DSC | +0.5 (+0.0 to +2.4) | 1200 |

**Infrared with Raman is the pair that pays. Reflectance and DSC add almost nothing, so leave them out of the fusion when you have both spectra.** They stay in the tool for cases with nothing else. Fusion was not tested on unfamiliar materials, so the warning above applies to it too.

Samples that really were measured by two or more methods, each predicted without its own source:

| Channels | Material | Samples | Fused best guess right | Each channel alone right | Answered | Answered and right | Conflict |
|---|---|---|---|---|---|---|---|
| dsc + tga | PE | 13 | 10 | dsc 9; tga 13 | 0 | 0 | 0 |
| dsc + tga | PLA | 7 | 7 | dsc 6; tga 5 | 0 | 0 | 0 |
| dsc + tga | PP | 4 | 2 | dsc 1; tga 2 | 0 | 0 | 0 |
| infrared + dsc | PE | 66 | 66 | infrared 66; dsc 60 | 66 | 66 | 0 |
| infrared + dsc + tga | PE | 1 | 1 | infrared 1; dsc 0; tga 1 | 1 | 1 | 0 |
| infrared + dsc + tga | PP | 4 | 4 | infrared 4; dsc 0; tga 3 | 4 | 4 | 0 |
| raman + dsc | PP | 9 | 9 | raman 9; dsc 6 | 9 | 9 | 0 |

This is the harder test, because real channels share a sample and so share its problems. With a spectrum present, all 80 samples are right, but 65 of those are one polyethylene study. **DSC with TGA and no spectrum doesn't pay**: its best guess was right on 19 of 24, while TGA alone was right on 20. In version 1 the same pair answered all 24 and was wrong on 9. Until a larger test shows it is safe, the tool abstains on that pair and prints both opinions. No real sample triggered CONFLICT, so that path is tested on assembled cases and in the unit tests only.

## Using it

```
python -m ident.identify --ir film.csv --raman film.txt
python -m ident.identify --ir blend.csv --components PE,PP
python -m ident.identify --xrd pattern.xy --elements Ti,O
python -m ident.identify --xrd steel.xy --tube Co --composition Fe=66,Cr=17,Ni=12,Mo=2.5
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
- Preprocessing cuts 1850 to 2700 cm-1 to remove CO2, and the nitrile band at 2237 goes with it. That band is what separates ABS from PS.
- The corpus labels cellulose acetate as cellulose, and one PS and PVC blend as PS. Both show up as "errors" in Raman.
- Search or model was chosen on dev sources, where the model looked slightly better. On the held-out sources the search leads in infrared, reflectance and TGA and the model in Raman and DSC. I have not switched, because choosing on the test set would spoil it.

Statistics and uncertainty handling followed Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026), *Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents*, [arXiv:2609.00065](https://doi.org/10.48550/arXiv.2609.00065).
