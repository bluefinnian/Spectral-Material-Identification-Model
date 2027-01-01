# Identification card

**Infrared and visible-laser Raman are usable on laboratories the tool has never seen, and combining them helps. The trained model does not clearly beat a plain library search in either. DSC now has a fair search baseline and the model still beats it, but neither is often sure enough to name a material. The tool answers only when model and search agree. On held-out infrared that is 73 % of the records, and 99 % of those answers are right. One spectrum is best read as a shortlist: infrared and Raman of the same plastic together put the right one first in 97 % of the held-out cases, and in 97 % without EVA, which Raman takes for PE. Retraining on corpus version 7 did not make the model better: on the same held-out spectra it went from 81 % to 77 % in infrared, from 87 % to 88 % in Raman and from 86 % to 89 % in DSC, all within what one laboratory can move. The tool now orders its list by model and search together, which puts the right one first in 82 % and 91 %. What version 7 adds is materials: acrylic coatings and silicon carbide can be named, bitumen and other new classes can be looked up, and the molecule library doubled. Powder diffraction is scored beside the other techniques now: on 201 patterns of minerals and compounds it had never seen, the pattern alone puts the right one in the first ten 69 % of the time, and with the elements the tool named 93 and was right on 89.**

Corpus: version 7 of 2026-12-30 (42741 split records, ccb0bbbfeeb0). All tables below are written by `ident/card.py` from the files in `results/`. Most numbers are one run with seed 0 on one 4-core machine. The SYNTHETIC infrared limits (three seeds each), the five-seed table and the full sweep come from a computing cluster and used version 6. The SIMULATED alloy limits come from there too and used version 3.

## Old corpus against new

The identifier as delivered on version 6 against this one, on the same held-out records. An answer means that model and search agree. The rule about untaught materials (see "Calibration") is left out here, because both versions have it.

| Channel | What | Records / sources | Version 6 | Version 7 (95 % interval of the change) |
|---|---|---|---|---|
| Infrared | Library search, right if forced | 3,672 / 60 | 83 % | 81 % (-3.0 to +0.2 points) |
| Infrared | Trained model, right if forced | 3,672 / 60 | 81 % | 77 % (-5.9 to +0.9 points) |
| Infrared | **The list the tool shows, right one first** | 3,672 / 60 | 81 % | 82 % (-2.6 to +9.0 points) |
| Infrared | Answers | 3,672 / 60 | 77 % | 76 % |
| Infrared | Right when it answers | 3,672 / 60 | 99 % | 99 % |
| Infrared | Wrong names | 3,672 / 60 | 35 | 33 |
| Infrared | Materials it may not name: names one anyway | 1,042 / 55 | 20 % | 24 % |
| Raman | Library search, right if forced | 1,531 / 12 | 86 % | 86 % (-0.9 to +0.2 points) |
| Raman | Trained model, right if forced | 1,531 / 12 | 87 % | 88 % (-1.1 to +1.5 points) |
| Raman | **The list the tool shows, right one first** | 1,531 / 12 | 87 % | 91 % (+2.4 to +5.1 points) |
| Raman | Answers | 1,531 / 12 | 73 % | 74 % |
| Raman | Right when it answers | 1,531 / 12 | 99 % | 98 % |
| Raman | Wrong names | 1,531 / 12 | 14 | 18 |
| Raman | Materials it may not name: names one anyway | 1,164 / 9 | 14 % | 20 % |
| Reflectance | Library search, right if forced | 42 / 3 | 76 % | 76 % (+0.0 to +0.0 points) |
| Reflectance | Trained model, right if forced | 42 / 3 | 69 % | 67 % (-7.5 to +0.0 points) |
| Reflectance | Answers | 42 / 3 | 40 % | 31 % |
| Reflectance | Right when it answers | 42 / 3 | 94 % | 100 % |
| Reflectance | Wrong names | 42 / 3 | 1 | 0 |
| Reflectance | Materials it may not name: names one anyway | 1,299 / 2 | 2 % | 1 % |
| DSC | Library search, right if forced | 144 / 22 | 60 % | 60 % (-1.5 to +3.3 points) |
| DSC | Trained model, right if forced | 144 / 22 | 86 % | 89 % (-0.7 to +6.3 points) |
| DSC | Answers | 144 / 22 | 0 % | 0 % |
| DSC | Right when it answers | 144 / 22 | n/a | n/a |
| DSC | Wrong names | 144 / 22 | 0 | 0 |
| DSC | Materials it may not name: names one anyway | 40 / 13 | 0 % | 0 % |

**The infrared drop of version 7 is repaired in the list the tool shows.** The model alone goes from 81 % to 77 %, a change of -3.2 points (-5.9 to +0.9), and most of that is one laboratory, `ps_lids`, whose polystyrene is read as ABS. The search does not make that mistake, so the list is now ordered by the mean of the two probabilities. That puts the right material first in 82 % of these records, and 91 % in Raman. In the version 6 column the list is the model's own order, because that is what the tool showed then. The next section has the details.

**The rule for giving a name did not change**, so neither do its figures: wrong names went from 35 to 33 in infrared and from 14 to 18 in Raman. DSC gains 2.8 points (-0.7 to +6.3). **Materials the tool may not name get a name more often than before**, 24 % instead of 20 % in infrared and 20 % instead of 14 % in Raman, before the rule about untaught materials is applied. The random start alone moves the infrared and Raman models by about 2 points. Infrared with Raman puts the right one first in 97 % of the assembled cases of the 15 materials both versions were tested on, 98 % on version 6. Iron oxide joined that test in version 7, and only 29 % of its pairs put it first, so the average over all materials further down is lower. The cases are assembled again for each version, so part of that is chance. The scores further down hold more laboratories and materials than this table, so don't compare them with the version 6 card.

### The order of the list

| Channel | Laboratories | Ranked by | Records / sources | Right one first | average laboratory | In the first five |
|---|---|---|---|---|---|---|
| Infrared | development, each left out in turn | library search | 12,862 / 76 | 82 % | 78 % | 92 % |
| Infrared | development, each left out in turn | trained model | 12,862 / 76 | 85 % | 82 % | 91 % |
| Infrared | development, each left out in turn | **both together** | 12,862 / 76 | 87 % | 81 % | 93 % |
| Infrared | held out | library search | 3,684 / 66 | 81 % | 84 % | 91 % |
| Infrared | held out | trained model | 3,684 / 66 | 77 % | 85 % | 88 % |
| Infrared | held out | **both together** | 3,684 / 66 | 82 % | 87 % | 89 % |
| Raman | development, each left out in turn | library search | 4,101 / 27 | 90 % | 87 % | 96 % |
| Raman | development, each left out in turn | trained model | 4,101 / 27 | 88 % | 83 % | 96 % |
| Raman | development, each left out in turn | **both together** | 4,101 / 27 | 90 % | 86 % | 97 % |
| Raman | held out | library search | 1,566 / 15 | 86 % | 79 % | 96 % |
| Raman | held out | trained model | 1,566 / 15 | 88 % | 93 % | 98 % |
| Raman | held out | **both together** | 1,566 / 15 | 91 % | 94 % | 98 % |

The model and the search make different mistakes. Ordering by the mean of their probabilities was chosen on the development laboratories, with equal weights and nothing tuned. Three random starts averaged, and a training 2.4 times as long, were tried there as well. They added little or nothing on top, so the model was not retrained. The held-out rows were looked at once, after that choice. It was a further look at laboratories this card had already scored, so read them as a check and not as a fresh test. Reflectance keeps the model's order, because the mean was worse there. A fusion of several techniques still uses the model's probabilities.

The table leaves out the nitrile line, which the tool also reads. With it the right one comes first in 84 % of the held-out infrared records and 91 % of the Raman ones. For the polystyrene of `ps_lids` that is 99 %, where the model alone had 89 %.

### New laboratories, looked at once

This is the cleanest test in this card. Before any training on them, the version 6 tool was given every new source of version 7 with an infrared, Raman, DSC or TGA record, with its own thresholds. Nobody had scored these laboratories before, and the tool had never been changed because of them. The table shows the materials the tool had been taught:

| Measurement | New source | Spectra | Search, right one first | Model, right one first | In the first five | Named | Right when named |
|---|---|---|---|---|---|---|---|
| DSC | `exeter_filaments` | 1 | 0 % | 0 % | 100 % | 0 | 0 |
| DSC | `nrel_dsc` | 684 | 67 % | 68 % | 92 % | 21 | 21 |
| DSC | `pa6_pet_edmond` | 58 | 24 % | 34 % | 91 % | 0 | 0 |
| DSC | `pla_drawn` | 7 | 0 % | 29 % | 100 % | 0 | 0 |
| DSC | `pmma_ldpe_dsc` | 2 | 100 % | 100 % | 100 % | 0 | 0 |
| DSC | `polyolefin_bitumen_dsc` | 6 | 100 % | 100 % | 100 % | 0 | 0 |
| Infrared | `batt_textile_carbon` | 4 | 100 % | 100 % | 100 % | 4 | 4 |
| Infrared | `bed_minerals` | 28 | 64 % | 57 % | 82 % | 4 | 4 |
| Infrared | `curtin_filaments` | 70 | 100 % | 99 % | 100 % | 55 | 55 |
| Infrared | `fdm_aged` | 12 | 67 % | 83 % | 100 % | 7 | 6 |
| Infrared | `implanted_films` | 3 | 100 % | 100 % | 100 % | 0 | 0 |
| Infrared | `lignin_birch` | 1 | 0 % | 100 % | 100 % | 0 | 0 |
| Infrared | `mars_salts` | 3 | 67 % | 67 % | 100 % | 0 | 0 |
| Infrared | `mask_fabrics` | 4 | 100 % | 100 % | 100 % | 4 | 4 |
| Infrared | `pigments_granada` | 2 | 100 % | 100 % | 100 % | 0 | 0 |
| Infrared | `pmc_10761815` | 2 | 100 % | 100 % | 100 % | 2 | 2 |
| Infrared | `pmc_11624205` | 1 | 100 % | 100 % | 100 % | 1 | 1 |
| Infrared | `pmc_12820368` | 5 | 100 % | 100 % | 100 % | 5 | 5 |
| Infrared | `pmc_13186944` | 4 | 100 % | 100 % | 100 % | 4 | 4 |
| Infrared | `pmc_13323342` | 2 | 100 % | 100 % | 100 % | 0 | 0 |
| Infrared | `pmc_13838207` | 1 | 0 % | 0 % | 100 % | 0 | 0 |
| Infrared | `pmc_8539077` | 4 | 75 % | 100 % | 100 % | 3 | 3 |
| Infrared | `pmc_9824361` | 10 | 100 % | 60 % | 100 % | 4 | 4 |
| Infrared | `tartu_atr` | 15 | 87 % | 93 % | 100 % | 14 | 13 |
| Infrared | `tpu_cnf` | 1 | 100 % | 100 % | 100 % | 1 | 1 |
| Infrared | `uftir_tamu` | 1080 | 94 % | 90 % | 99 % | 850 | 848 |
| Raman | `cer_coesite` | 3 | 67 % | 67 % | 100 % | 2 | 2 |
| Raman | `cer_quartz_garnet` | 15 | 20 % | 100 % | 100 % | 3 | 3 |
| Raman | `fdm_aged` | 18 | 89 % | 89 % | 89 % | 14 | 14 |
| Raman | `lunar_minerals_must` | 1 | 100 % | 100 % | 100 % | 1 | 1 |
| Raman | `mars_salts` | 1 | 0 % | 0 % | 100 % | 0 | 0 |
| Raman | `pmc_13469936` | 1 | 100 % | 100 % | 100 % | 1 | 1 |
| Raman | `semi_bdd_raman` | 13 | 31 % | 92 % | 100 % | 1 | 1 |
| TGA | `nrel_tga` | 64 | 72 % | 61 % | 97 % | 4 | 4 |
| TGA | `nrel_tga_air` | 4 | 25 % | 25 % | 50 % | 0 | 0 |
| TGA | `rubber_nr_cellulose` | 2 | 50 % | 100 % | 100 % | 0 | 0 |

- **Infrared named 958 of 1,252 spectra of materials it knows, and 954 were right**, from 20 laboratories. That is mostly one of them: `uftir_tamu` (microscope infrared of consumer plastics) has 1,080 of the spectra on only 82 specimens, 850 named and 848 right. The other 19 laboratories have 172 spectra, 108 named and 106 right. The mistakes are two polycarbonates called epoxy, an ABS called PMMA and a cellulose called PA.
- **DSC names little and TGA next to nothing.** DSC named 21 of 758 curves, 21 right. Its first guess was right on 492, and TGA's on 42 of 70. Most of the DSC curves are repeats: `nrel_dsc` ran each of its specimens several times.
- **A material it does not know still gets a name too often.** It named 108 of 946 infrared spectra of such materials, against 930 of 2,258 one version earlier. 25 of those are electrical tapes called PVC, which is what most such tapes are made of, and 26 are pigments and paints that got the name of a filler, fibre or binder. In Raman it named 23 of 227.
- **Raman named 22 of 52 spectra of materials it knows, and 22 were right.** The search did badly there (diamond films and quartz inside garnet), the model did not.
- The same look one version earlier: 136 names on 167 infrared and 31 on 196 Raman spectra, 134 and 31 of them right.

The laboratories have since been used as the corpus split says: some train the tool, the rest are held out in the tables below. For the held-out ones this was a first look, so the tables below are a second.

### What changed in the training

- **New materials had to earn their name.** Version 6 brought 121 new classes and version 7 another 27. A technique got a new class only if its development part has at least 5 records of it from at least 2 laboratories. Then each laboratory was left out in turn (`ident/teach.py`). The rule, set before looking on version 6 and kept: found in at least two unseen laboratories, at least half the time in the average one, and nine in ten of the spectra given that name really are it.

| Channel | New material | Records / laboratories | Found, average unseen laboratory | Laboratories where it is found | Really it, when called so | Decision |
|---|---|---|---|---|---|---|
| Infrared | acrylic coating | 523 / 3 | 72 % | 3 | 98 % | **taught** |
| Infrared | alumina | 1 / 1 | 0 % | 0 | 0 % | looked up |
| Infrared | bioactive glass | 27 / 2 | 22 % | 0 | 21 % | looked up |
| Infrared | biochar | 21 / 5 | 0 % | 0 | 0 % | looked up |
| Infrared | bitumen | 1 / 1 | 100 % | 1 | 100 % | looked up |
| Infrared | clay mineral / raw clay | 39 / 4 | 49 % | 2 | 85 % | looked up |
| Infrared | collagen or gelatin | 27 / 3 | 56 % | 2 | 64 % | looked up |
| Infrared | graphene oxide | 13 / 3 | 67 % | 2 | 77 % | looked up |
| Infrared | hydrated cement paste, mortar or concrete | 34 / 3 | 9 % | 0 | 86 % | looked up |
| Infrared | hydroxyapatite / calcium phosphate | 22 / 6 | 61 % | 4 | 67 % | looked up |
| Infrared | keratin (wool, hair, feather) | 144 / 6 | 84 % | 5 | 100 % | **taught** |
| Infrared | lignin | 26 / 4 | 99 % | 4 | 100 % | **taught** |
| Infrared | manganese dioxide | 22 / 2 | 0 % | 0 | 0 % | looked up |
| Infrared | natural rubber or polyisoprene | 2 / 1 | 0 % | 0 | 0 % | looked up |
| Infrared | oil paint | 151 / 3 | 25 % | 0 | 6 % | looked up |
| Infrared | tyre rubber | 15 / 2 | 0 % | 0 | none got it | looked up |
| Infrared | wax or natural resin | 34 / 3 | 54 % | 1 | 41 % | looked up |
| Infrared | wood | 372 / 5 | 69 % | 3 | 97 % | **taught** |
| Infrared | zirconia | 10 / 2 | 0 % | 0 | 0 % | looked up |
| Raman | MXene | 11 / 3 | 6 % | 0 | none got it | looked up |
| Raman | MoS2 | 6 / 3 | 100 % | 3 | 75 % | looked up |
| Raman | SBR | 1 / 1 | 100 % | 1 | 100 % | looked up |
| Raman | WSe2 | 1 / 1 | 100 % | 1 | 100 % | looked up |
| Raman | ceria | 7 / 2 | 50 % | 1 | 100 % | looked up |
| Raman | diamond | 45 / 4 | 75 % | 3 | 100 % | **taught** |
| Raman | graphene oxide | 7 / 5 | 80 % | 4 | 56 % | looked up |
| Raman | hard carbon | 35 / 3 | 61 % | 2 | 96 % | **taught** |
| Raman | silicate glass | 196 / 4 | 92 % | 4 | 99 % | **taught** |
| Raman | silicon carbide | 39 / 3 | 84 % | 3 | 90 % | **taught** |
| Raman | tungsten trioxide | 1 / 1 | 100 % | 1 | 100 % | looked up |
| TGA | biochar | 2 / 1 | 50 % | 1 | none got it | looked up |
| TGA | hydrated cement paste, mortar or concrete | 313 / 14 | 98 % | 14 | 100 % | **taught** |
| TGA | keratin (wool, hair, feather) | 1 / 1 | 100 % | 1 | 33 % | looked up |
| TGA | wood | 12 / 3 | 0 % | 0 | 0 % | looked up |

- **Acrylic coatings are new in infrared and silicon carbide in Raman.** MoS2 and ceria passed on version 6 and fail now, so they are looked up by name again. Silicon carbide failed then. One or two spectra decide each of these three, so read them as borderline.
- **The materials that failed are not taught.** Teaching all the infrared candidates made the library search worse on the materials taught before (85 % to 80 % in the average laboratory), because oil paint, biochar, zirconia and others took spectra away without being found themselves. They are looked up by name instead, and can hold a wrong name back.
- **Rubbers still can't be taught.** Natural rubber and tyre rubber were not recognised in any laboratory left out, and nitrile rubber comes from one laboratory. Infrared and Raman of SBR and EPDM have not been found openly.
- **Bitumen and most other new classes of version 7 rest on one or two sources.** About 50 classes in all have a single source. They are in the lookup list, and no score shows that they are recognised.
- **Repeats count once.** `nrel_dsc` has about 18 curves of each specimen and `uftir_tamu` about 12 spectra. At most 6 and 4 per specimen are kept, so that one laboratory doesn't outweigh the rest.
- Two infrared sources are left out: `bed_minerals` is thermal emission, which dips where absorption peaks, and `pmc_9824361` is external reflection, whose bands are shaped like a derivative. So is `wood_beech_oak`, which can be read only from 1,100 to 1,800 cm-1.
- **Labels.** 856 infrared labels were found wrong or doubtful on version 4: 673 have a new label, 183 are left out, and the source's label is kept in [label_proposals.csv](../data/label_proposals.csv) (`ident/label_check.py`, `ident/relabel.py`). The same check on version 7's new spectra found no further doubts.
- **Some plastics are listed and never named**: ASA, EVOH, PAN, PBAT, PBT, PEI, PHB, PVA, PVDF and SAN in infrared, silk beside them, PBT and PEG in Raman and PCL in DSC. On version 4 each was recognised in at most a tenth of the spectra from a laboratory left out. In the tables they count as materials it may not name.
- **EVA is taught in infrared and not in Raman**, see "Channel by channel".

### How the answering threshold is set

It is set so that 90 % of the material in unseen sources is covered, with every development source counting equally. There are few such sources, so the threshold hangs on the worst one: on version 3, one added source of 60 clean records made the model answer 86 % of the held-out infrared records and be right on 86 % of those, against 68 % and 99 % before. Since then the threshold must also hold with any one development source left out. I made that change after seeing the held-out result, so the answer columns below are a second look. The model alone now answers 84 % and is right on 90 % of those. Of its 301 wrong answers, 203 come from one source, described below, and without it the figure is 96 %. **Read "right when it answers" as a figure that one odd laboratory can move by ten points.**

## The score table

Three ways of scoring the same identifier. Quote the bold column.

- *Within source*: new specimens, but the instrument was seen in training.
- *Held-out sources*: every laboratory in the test is new. No model or threshold was tuned on it. Three rules were added after the first look, and each is marked where it appears.
- *Leaked random split*: scans of the same specimen sit on both sides. It is here to show how flattering it is.

| Channel | Method | Within source | Held-out sources (95 % interval) | Leaked random split | Held-out, mean over classes | Held-out records / specimens / sources |
|---|---|---|---|---|---|---|
| Infrared | library search | 95 % | **81 %** (69 to 89) | 99 % | 69 % | 3,684 / 1,509 / 66 |
| Infrared | trained model | 95 % | **77 %** (65 to 86) | 95 % | 68 % | 3,684 / 1,509 / 66 |
| Raman | library search | 92 % | **86 %** (83 to 88) | 95 % | 81 % | 1,566 / 1,421 / 15 |
| Raman | trained model | 95 % | **88 %** (86 to 90) | 97 % | 90 % | 1,566 / 1,421 / 15 |
| Reflectance | library search | 97 % | **63 %** (53 to 73) | 99 % | 66 % | 101 / 79 / 3 |
| Reflectance | trained model | 99 % | **55 %** (46 to 66) | 98 % | 63 % | 101 / 79 / 3 |
| DSC | library search | 77 % | **47 %** (40 to 54) | 79 % | 36 % | 238 / 174 / 29 |
| DSC | trained model | 86 % | **76 %** (71 to 80) | 88 % | 64 % | 238 / 174 / 29 |
| TGA | library search | not possible | **79 %** (75 to 83) | not possible | 54 % | 580 / 502 / 68 |
| TGA | trained model | not possible | **76 %** (72 to 80) | not possible | 50 % | 580 / 502 / 68 |

Powder diffraction can't be scored this way for most solids, because nearly every one comes from a single source. Its three tests are under "Powder diffraction".

Intervals are bootstrapped over specimens, because repeat scans of one piece are not independent. They do not cover the choice of laboratories, which is the larger unknown: 11 of the 15 Raman and 55 of the 66 infrared test sources hold fewer than 25 records, and reflectance has 3 sources in all. TGA has 580 pure curves in the scored set, so each source was left out in turn and neither of the other two scores exists.

**The infrared number is really two numbers.** One source, `ftir_filter`, makes up 900 of the 3,684 held-out records, on 13 materials, and it was recorded with a filter membrane in the beam. On it the search gets 42 % and the model 27 %. On the other 65 sources together the search gets 94 % and the model 94 %. The headline keeps the bad source in, because it was in the test from the start.

Infrared, sources with 20 records or more:

| Held-out source | Records | Search | Model |
|---|---|---|---|
| `ps_lids` | 1127 | 93 % | 89 % |
| `ftir_filter` | 900 | 42 % | 27 % |
| `os_adamopoulou` | 452 | 98 % | 99 % |
| `os_davidson` | 300 | 98 % | 99 % |
| `dsc_biolldpe` | 192 | 100 % | 100 % |
| `treat_polymers` | 179 | 98 % | 99 % |
| `textile_fibres_kcl` | 109 | 91 % | 94 % |
| `aged_env_ftir` | 102 | 100 % | 100 % |
| `dsc_pepp_env` | 49 | 88 % | 98 % |
| `ftir_metalloid` | 48 | 88 % | 88 % |
| `mnhn` | 34 | 53 % | 62 % |
| `blop` | 22 | 86 % | 86 % |
| `nylon6_yarn` | 21 | 100 % | 100 % |

**So is the Raman number.** `raman_duv` was excited at 248.6 nm, and every other source used visible or near-infrared light where it is stated. On its 202 records the search gets 36 % and the model 57 %. On the other 11 sources they get 93 % and 92 %. **Don't use this tool on deep-ultraviolet Raman spectra.**

| Held-out source | Records | Search | Model |
|---|---|---|---|
| `nanoplastics_raman` | 997 | 95 % | 92 % |
| `raman_duv` | 202 | 36 % | 57 % |
| `os_slopp` | 199 | 89 % | 94 % |
| `plastictrace_inrim` | 40 | 98 % | 80 % |
| `rod` | 24 | 62 % | 100 % |
| `ramses_vib` | 23 | 91 % | 96 % |
| `pmc_12201965` | 22 | 91 % | 86 % |
| `blop` | 21 | 86 % | 86 % |
| `cer_sic_neutron` | 16 | 100 % | 100 % |
| `semi_bdd_raman` | 13 | 38 % | 100 % |
| `ps_electro` | 4 | 100 % | 100 % |
| `baby_bottles` | 2 | 100 % | 100 % |
| `pmc_13469936` | 1 | 100 % | 100 % |
| `pmc_13534651` | 1 | 0 % | 100 % |
| `pmc_9842651` | 1 | 100 % | 100 % |

## Calibration and the right to say nothing

The operating point is set on development sources only: a 90 % conformal set, answered only when one material is left in it, and 5 % of known material allowed to be rejected as unfamiliar. Its levels were fixed before the held-out sources were opened. The leave-one-source-out rule described above came after.

| Channel | Method | Accuracy if forced to answer | Right when it answers | Abstains on known materials | ECE | Abstains on materials it was never taught | Records |
|---|---|---|---|---|---|---|---|
| Infrared | library search | 81 % | 96 % (91 to 99) | 76 % | 0.26 | 80 % of 1,171 | 3,684 |
| Infrared | trained model | 77 % | 90 % (83 to 95) | 16 % | 0.08 | 59 % of 1,171 | 3,684 |
| Raman | library search | 86 % | 96 % (95 to 97) | 39 % | 0.12 | 47 % of 1,191 | 1,566 |
| Raman | trained model | 88 % | 96 % (95 to 97) | 20 % | 0.03 | 43 % of 1,191 | 1,566 |
| Reflectance | library search | 63 % | 96 % (88 to 100) | 74 % | 0.23 | 88 % of 1,299 | 101 |
| Reflectance | trained model | 55 % | 100 % (100 to 100) | 87 % | 0.30 | 99 % of 1,299 | 101 |
| DSC | library search | 47 % | n/a | 100 % | 0.32 | 100 % of 74 | 238 |
| DSC | trained model | 76 % | n/a | 100 % | 0.29 | 100 % of 74 | 238 |
| TGA | library search | 79 % | 99 % (99 to 100) | 49 % | 0.06 | 85 % of 280 | 580 |
| TGA | trained model | 76 % | 100 % (100 to 100) | 61 % | 0.08 | 100 % of 280 | 580 |

![Reliability](figures/reliability.png)

![Trade-off](figures/abstain_tradeoff.png)

- The model's probabilities are well calibrated for infrared and Raman (ECE below 0.1).
- For reflectance, DSC and TGA the ECE rests on 101, 238 and 580 records. Read those reliability plots as sketches.
- When the model does answer on a material it knows, it is right on 90 % of the infrared records and 96 % of the Raman ones. It answers on 84 % of the infrared records and 80 % of the Raman ones.

**Don't trust a name for a biological sample yet.** 614 spectra of biological materials, collected for version 8, were shown to this version 7 tool before any training on them. Infrared gave 54 of 282 a name and 17 were right. Raman gave 37 of 332 a name and none was right. Among the infrared errors, collagen was called keratin and pollen cellulose. The 99 % quoted for named spectra holds for the materials the tool was taught, not for these.

**Unfamiliar materials are not reliably rejected.** This is the weakest part of the infrared and Raman identifiers. When a class is removed from training and then shown to them, the trained model often names a relative with confidence: polystyrene becomes ABS, for example.

| Channel | Class removed from training | Records / specimens | Search abstains | Model abstains | Both-agree rule abstains | The tool abstains |
|---|---|---|---|---|---|---|
| Infrared | ABS | 24 / 24 | 100 % | 67 % | 96 % | 96 % |
| Infrared | EVA | 16 / 16 | 6 % | 6 % | 6 % | 69 % |
| Infrared | PA | 167 / 107 | 29 % | 86 % | 90 % | 100 % |
| Infrared | PC | 76 / 17 | 100 % | 97 % | 100 % | 100 % |
| Infrared | PE | 909 / 655 | 91 % | 70 % | 97 % | 97 % |
| Infrared | PET | 103 / 41 | 85 % | 100 % | 100 % | 100 % |
| Infrared | PLA | 130 / 71 | 91 % | 95 % | 98 % | 98 % |
| Infrared | PMMA | 133 / 15 | 77 % | 62 % | 73 % | 94 % |
| Infrared | POM | 60 / 1 | 100 % | 100 % | 100 % | 100 % |
| Infrared | PP | 252 / 191 | 99 % | 27 % | 29 % | 29 % |
| Infrared | PS | 1287 / 102 | 98 % | 67 % | 92 % | 92 % |
| Infrared | PTFE | 60 / 1 | 100 % | 100 % | 100 % | 100 % |
| Infrared | PU | 86 / 22 | 94 % | 16 % | 96 % | 96 % |
| Infrared | PVC | 171 / 108 | 50 % | 42 % | 95 % | 100 % |
| Infrared | calcite | 6 / 6 | 33 % | 33 % | 50 % | 100 % |
| Infrared | cellulose | 126 / 58 | 55 % | 52 % | 57 % | 57 % |
| Infrared | iron oxide | 16 / 16 | 88 % | 88 % | 88 % | 94 % |
| Infrared | keratin (wool, hair, feather) | 28 / 24 | 64 % | 75 % | 82 % | 96 % |
| Infrared | lignin | 6 / 6 | 67 % | 83 % | 100 % | 100 % |
| Infrared | silicone | 8 / 8 | 100 % | 100 % | 100 % | 100 % |
| Infrared | wood | 14 / 14 | 57 % | 14 % | 43 % | 64 % |
| Raman | ABS | 13 / 13 | 8 % | 8 % | 8 % | 38 % |
| Raman | PA | 17 / 17 | 6 % | 6 % | 6 % | 65 % |
| Raman | PC | 11 / 11 | 18 % | 91 % | 100 % | 100 % |
| Raman | PE | 325 / 286 | 25 % | 31 % | 41 % | 99 % |
| Raman | PET | 91 / 51 | 87 % | 99 % | 100 % | 100 % |
| Raman | PLA | 19 / 19 | 16 % | 42 % | 47 % | 53 % |
| Raman | PMMA | 206 / 206 | 2 % | 2 % | 3 % | 7 % |
| Raman | PP | 135 / 69 | 64 % | 65 % | 73 % | 76 % |
| Raman | PS | 233 / 233 | 1 % | 2 % | 2 % | 23 % |
| Raman | PTFE | 202 / 202 | 100 % | 100 % | 100 % | 100 % |
| Raman | PU | 12 / 12 | 58 % | 42 % | 67 % | 75 % |
| Raman | PVC | 221 / 221 | 66 % | 66 % | 94 % | 98 % |
| Raman | calcite | 17 / 17 | 82 % | 71 % | 88 % | 94 % |
| Raman | cellulose | 26 / 26 | 38 % | 23 % | 42 % | 92 % |
| Raman | diamond | 13 / 13 | 54 % | 77 % | 92 % | 92 % |
| Raman | iron oxide | 13 / 13 | 31 % | 54 % | 85 % | 92 % |
| Raman | silicon carbide | 19 / 19 | 68 % | 95 % | 100 % | 100 % |

So the tool uses a second-opinion rule: it answers only when the model is sure *and* the library search names the same material. I added this rule after seeing the failure above, so its held-out numbers are a second look at those sources. The dev rows are the cleaner check.

| Channel | Sources | Answers when | Answers known materials | Right when it answers | Abstains on unfamiliar materials | Abstains or names a close relative |
|---|---|---|---|---|---|---|
| Infrared | dev, one left out in turn | search alone | 43 % | 93 % | 75 % of 3,686 | 83 % |
| Infrared | dev, one left out in turn | model alone | 85 % | 95 % | 66 % of 3,686 | 77 % |
| Infrared | dev, one left out in turn | both agree | 76 % | 97 % | 79 % of 3,686 | 87 % |
| Infrared | dev, one left out in turn | **both agree, and nothing untaught is closer** | 75 % | 98 % | 81 % of 3,686 | 89 % |
| Infrared | held out | search alone | 24 % | 96 % | 80 % of 1,171 | 85 % |
| Infrared | held out | model alone | 83 % | 90 % | 60 % of 1,171 | 69 % |
| Infrared | held out | both agree | 74 % | 99 % | 74 % of 1,171 | 82 % |
| Infrared | held out | **both agree, and nothing untaught is closer** | 73 % | 99 % | 84 % of 1,171 | 92 % |
| Raman | dev, one left out in turn | search alone | 61 % | 96 % | 50 % of 965 | 54 % |
| Raman | dev, one left out in turn | model alone | 90 % | 94 % | 54 % of 965 | 59 % |
| Raman | dev, one left out in turn | both agree | 85 % | 97 % | 77 % of 965 | 81 % |
| Raman | dev, one left out in turn | **both agree, and nothing untaught is closer** | 84 % | 98 % | 81 % of 965 | 85 % |
| Raman | held out | search alone | 61 % | 96 % | 47 % of 1,191 | 49 % |
| Raman | held out | model alone | 81 % | 96 % | 44 % of 1,191 | 47 % |
| Raman | held out | both agree | 75 % | 99 % | 80 % of 1,191 | 82 % |
| Raman | held out | **both agree, and nothing untaught is closer** | 64 % | 99 % | 90 % of 1,191 | 92 % |
| Reflectance | dev, one left out in turn | search alone | 7 % | 53 % | 99 % of 246 | 99 % |
| Reflectance | dev, one left out in turn | model alone | 0 % | n/a | 100 % of 246 | 100 % |
| Reflectance | dev, one left out in turn | both agree | 0 % | n/a | 100 % of 246 | 100 % |
| Reflectance | held out | search alone | 26 % | 96 % | 88 % of 1,299 | 88 % |
| Reflectance | held out | model alone | 13 % | 100 % | 99 % of 1,299 | 99 % |
| Reflectance | held out | both agree | 13 % | 100 % | 99 % of 1,299 | 99 % |

(This was a separate training run, so the model rows differ from the operating-point table by a point or two.)

**The last row of each block is what the tool does.** The corpus holds spectra of many materials the identifier isn't taught: minerals, pigments, rubbers and rarer plastics. If one of those is closer to the sample than any taught material, the tool gives no name and says which one it is. Close varieties don't count, such as oxidized polyethylene against PE. The rule has no setting. It can only work for a material whose spectrum is on file, so it does little in the table of removed classes, where the removed plastic is on file nowhere.

Agreement helps in both ways and cures neither. **Many of the remaining names for unfamiliar materials are a close relative**, such as an unnamed polyester called PET or a propylene copolymer called PP. The last column doesn't count those as mistakes. The rest are wrong, mostly rubbers called PE and some minerals called a plastic. I tried a stricter limit on how closely the best library spectrum must match. On the development sources, before the rule about untaught materials, asking for 0.60 where the limit is now 0.51 raised the last column of the infrared by 3 points, and in an average laboratory the share of known plastics it names fell from 82 to 74 %. I left the limit where it was. On held-out infrared the tool now names nothing for more of the materials it wasn't taught than on version 5, where the last two columns stood at 74 and 85 %. Wood is taught now, and paints and minerals of version 6 are on file. The set of such materials has grown too, so part of the change is the set. In Raman the rule costs known plastics: paints on file look like the plastic that binds them. On the development sources the rule paid for itself, so it stays.

On held-out infrared the rule answers 73 % of the records and is right on 99 % of those, and it is the answer the tool prints. It still gives seven in ten of the PP spectra the name of something else in infrared when it was never taught, about a third of the EVA, and it calls cellulose wood when it doesn't know cellulose. In Raman nothing here rejects polystyrene or PMMA once they are missing from training.

**The untaught materials are also offered as a shortlist of names**, never as an answer. The test compares each spectrum with those of other laboratories only, and every name counts once. "With its elements" uses the elements of the ideal formula, so a real EDS or XRF result will do somewhat worse.

**Minerals are now compared in a way of their own** ([ident/minerals.py](../ident/minerals.py)). "Before" is the comparison made for plastics, asked the same questions. The new one starts at lower wavenumbers (400 cm-1 in infrared, 100 in Raman), compares the square root of the intensity so that one strong band cannot decide alone, and lets a Raman curve slide by up to 8 cm-1. Names for one substance, such as red lead and minium, now count as one; that alone moved infrared from 16 to 19 % right first, and hardly touched Raman. The rule that holds back a plastic's name was not touched.

| Channel | Untaught materials | Used | Spectra / names / laboratories | Names to choose from | Right one first, before / now | In the first five, before / now | In the first ten, before / now |
|---|---|---|---|---|---|---|---|
| Infrared | rubbers and rarer plastics | spectrum alone | 992 / 25 / 58 | 613 | 16 % / **16 %** | 33 % / **34 %** | 42 % / **41 %** |
| Infrared | minerals and compounds | spectrum alone | 1279 / 71 / 56 | 336 | 19 % / **21 %** | 31 % / **33 %** | 37 % / **39 %** |
| Infrared | minerals and compounds | with its elements | 950 / 47 / 22 | 336 | 23 % / **25 %** | 35 % / **36 %** | 39 % / **41 %** |
| Raman | rubbers and rarer plastics | spectrum alone | 104 / 13 / 11 | 617 | 48 % / **53 %** | 81 % / **82 %** | 92 % / **92 %** |
| Raman | minerals and compounds | spectrum alone | 455 / 86 / 46 | 498 | 51 % / **68 %** | 69 % / **83 %** | 73 % / **87 %** |
| Raman | minerals and compounds | with its elements | 384 / 74 / 19 | 470 | 62 % / **77 %** | 77 % / **87 %** | 81 % / **88 %** |

I chose the comparison on half of the mineral names and then scored the other half. The gain in Raman holds on names it was not chosen on. In infrared the gain there is too small to count. The infrared average of old and new comparison was settled after I had seen the second half once with the new comparison alone.

| Channel | Minerals, spectrum alone | Spectra / names / laboratories | Right one first, before / now | In the first five, before / now | In the first ten, before / now |
|---|---|---|---|---|---|
| Infrared | names the comparison was chosen on | 716 / 37 / 37 | 24 % / **28 %** | 39 % / **44 %** | 46 % / **48 %** |
| Infrared | names only scored | 563 / 34 / 23 | 14 % / **14 %** | 22 % / **21 %** | 28 % / **29 %** |
| Infrared | contact or transmission, the same on file | 393 / 40 / 53 | 46 % / **54 %** | 66 % / **73 %** | 74 % / **80 %** |
| Infrared | contact or transmission, only reflection on file | 52 / 31 / 2 | 9 % / **5 %** | 19 % / **14 %** | 23 % / **21 %** |
| Infrared | reflection from powder | 834 / 50 / 3 | 9 % / **8 %** | 15 % / **15 %** | 19 % / **19 %** |
| Raman | names the comparison was chosen on | 240 / 45 / 28 | 54 % / **75 %** | 73 % / **88 %** | 77 % / **93 %** |
| Raman | names only scored | 215 / 41 / 26 | 48 % / **60 %** | 65 % / **77 %** | 68 % / **79 %** |

- **What holds infrared back is how the spectrum was measured, not the comparison.** Two in three of the infrared test spectra are light reflected from powder, nearly all from one laboratory, and the same minerals are otherwise on file as ATR spectra from another. The two kinds look different for a mineral. Where another laboratory measured the mineral in contact or transmission too, infrared does far better. I also tried to compute the reflection of a powder from the ATR spectra (Kramers-Kronig, then Hapke's scattering), and it did not help.
- **More minerals with a second laboratory would help most.** Only names measured in two laboratories can be tested, and most minerals on file come from one.
- "Contact or transmission" means every spectrum not marked as reflection; many sources do not say how they measured.

**Infrared and Raman of one mineral go into one list.** The likenesses are added. These pairs are put together from different spectra of the same mineral, not measured on one sample, and spectra marked as reflection are left out of the infrared half. There are few minerals to test this on, so take the figures as a direction.

| Measured | Used | Pairs / names | Right one first, before / now | In the first five, before / now | In the first ten, before / now |
|---|---|---|---|---|---|
| infrared | spectra alone | 672 / 19 | 34 % / **42 %** | 50 % / **55 %** | 51 % / **57 %** |
| infrared | with its elements | 542 / 16 | 38 % / **45 %** | 54 % / **56 %** | 59 % / **58 %** |
| Raman | spectra alone | 672 / 19 | 40 % / **57 %** | 69 % / **79 %** | 75 % / **83 %** |
| Raman | with its elements | 542 / 16 | 49 % / **66 %** | 77 % / **88 %** | 77 % / **90 %** |
| infrared and Raman | spectra alone | 672 / 19 | 52 % / **64 %** | 75 % / **81 %** | 79 % / **86 %** |
| infrared and Raman | with its elements | 542 / 16 | 63 % / **77 %** | 81 % / **88 %** | 82 % / **92 %** |

### Five random starts

The same training repeated with five seeds on the held-out sources, lowest to highest. This was run on corpus version 6, so compare it with itself and not with the tables above, which are version 7. The library search has no random part.

| Channel | Answer from | Right if forced | Answers | Right when it answers |
|---|---|---|---|---|
| DSC | trained model alone | 85 % to 86 % | 0 % to 1 % | 100 % |
| Infrared | trained model alone | 79 % to 81 % | 80 % to 84 % | 92 % to 94 % |
| Infrared | model and search agree | n/a | 75 % to 78 % | 99 % |
| Raman | trained model alone | 88 % to 90 % | 75 % to 80 % | 95 % to 98 % |
| Raman | model and search agree | n/a | 72 % to 75 % | 99 % |
| Reflectance | trained model alone | 62 % to 69 % | 2 % to 55 % | 100 % |
| Reflectance | model and search agree | n/a | 2 % to 55 % | 100 % |
| TGA | trained model alone | 91 % | 73 % to 75 % | 99 % to 100 % |
| TGA | model and search agree | n/a | 73 % to 75 % | 99 % to 100 % |
| infrared + raman + reflectance + dsc | all four spectra together | 98 % to 99 % | 94 % to 97 % | 99 % |

- **The rule that both must agree is what holds.** Alone, the infrared model is right on 92 to 94 % of its answers. With the search as a second opinion it is right on 99 % with every random start, in Raman too.
- Differences of about 2 points between infrared or Raman models are the random start, not progress. DSC and TGA move by less than 1 point.

### Other laboratories held out

The scores in this card come from one fixed set of held-out laboratories. To see what that choice does, all laboratories were dealt into five parts at random, each part was held out once, and this was repeated four times, 20 runs in all (`results/laboratory_draws.csv`, corpus version 7). For infrared and Raman only the library search was run, because it needs no training. The trained models follow on the cluster with version 8.

| Channel | Method | Fixed held-out set | All laboratories, average of 4 rounds | Lowest and highest round | Lowest and highest single run |
|---|---|---|---|---|---|
| Infrared | library search | 78 % | **80 %** | 77 % to 81 % | 44 % to 92 % |
| Raman | library search | 86 % | **88 %** | 87 % to 89 % | 78 % to 96 % |
| DSC | library search | 49 % | **51 %** | 48 % to 56 % | 28 % to 70 % |
| DSC | trained model | 75 % | **62 %** | 55 % to 65 % | 24 % to 92 % |

- **Which laboratories are held out matters far more than the random start.** One run can land anywhere in the range shown. A single large laboratory can decide it.
- **The DSC score further down is on the lucky side.** Averaged over all laboratories, the model is right about 62 % of the time, and not 75 % as on the fixed set. Infrared and Raman search come out close to their fixed set.
- These runs also hold out laboratories that the settings were chosen on, so they show the spread and are not a fresh test.

The full sweep, scored on development sources only:

| Channel | Settings tried | Setting in use, dev sources | Best setting, dev sources | Best setting |
|---|---|---|---|---|
| Infrared | 12 | 87 % | 88 % | cnn {'width': 64, 'epochs': 30} |
| Raman | 12 | 88 % | 89 % | cnn {'dropout': 0.5, 'smoothing': 0.1} |
| DSC | 5 | 57 % | 60 % | boosting |

The settings stay as they are. For infrared and Raman the best setting is 1 to 2 points above the one in use, which is what the random start alone moves them. For DSC, boosting looks 2 points better on the development sources. Averaged with the trees, it did not hold on the held-out ones, see the DSC section.

## Channel by channel

### Infrared

Classes (16,611 training records): ABS, ASA, EVA, EVOH, PA, PAN, PBAT, PBT, PC, PE, PEI, PET, PHB, PLA, PMMA, POM, PP, PS, PTFE, PU, PVA, PVC, PVDF, SAN, acrylic coating, calcite, cellulose, epoxy, iron oxide, keratin (wool, hair, feather), lignin, quartz, silicone, silk, talc, wood.

Five most common confusions:

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PS | ABS | 113 | 1 | `ps_lids` | Too few specimens to say |
| PE | silicone | 63 | 2 | `ftir_filter` | The same membrane bands |
| PMMA | silicone | 60 | 2 | `ftir_filter` | The same membrane bands |
| PC | silicone | 60 | 1 | `ftir_filter` | The same membrane bands |
| PET | silicone | 60 | 1 | `ftir_filter` | The same membrane bands |

Nearly all of these come from the one filter source. Those spectra are mostly the membrane under the particle: the bands at 1646, 1280 and 836 cm-1 are those of cellulose nitrate, and they are there whatever the particle is. The first of them sits on the amide I band (about 1640) that marks a polyamide. The corpus notes call the membrane "cellulose-type", and the nitrate is my reading of the bands. Subtracting a blank-filter spectrum, or lifting particles off the filter, would do more than any change to the model. Without that source, the most common confusions are these:

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PS | ABS | 113 | 1 | `ps_lids` | Too few specimens to say |
| PE | PP | 8 | 8 | `ftir_metalloid`, `os_adamopoulou`, `os_davidson` | Shared C-H bands near 2850 to 2920 and 1460 cm-1; a weak methyl band at 1377 decides |
| cellulose | wood | 3 | 3 | `blop`, `pmc_9334262`, `textile_fibres_kcl` | Too few specimens to say |
| iron oxide | cellulose | 3 | 3 | `mars_salts`, `mnhn` | Too few specimens to say |
| iron oxide | quartz | 3 | 3 | `mars_salts`, `mnhn` | Too few specimens to say |

HDPE and LDPE are one class here, and so are PA6 and PA66; the next section tells them apart. The band table has 38 bands with assignments and how often each is really seen: [bands_infrared.csv](bands_infrared.csv).

#### The second step: which grade?

Once a sample is named PE, nylon or PET, a second step looks for the grade. "Says" is how often it commits itself.

| Read from | Question | Tested on | Records / laboratories | Right if forced | Says | Right when it says |
|---|---|---|---|---|---|---|
| DSC, heating | HDPE or LDPE/LLDPE | windows set beforehand | 155 / 13 | 95 % | 95 % | 100 % |
| DSC, heating | PA6 or PA66 | windows set beforehand | 46 / 3 | 100 % | 100 % | 100 % |
| DSC, heating | PET or PBT | windows set beforehand | 69 / 11 | 90 % | 93 % | 97 % |
| Infrared | HDPE or LDPE/LLDPE | held out | 344 / 7 | 81 % | 65 % | 73 % |
| Infrared | HDPE or LDPE/LLDPE | dev, one laboratory left out | 2,704 / 9 | 71 % | 60 % | 83 % |
| Infrared | PA6 or PA66 | dev, one laboratory left out | 143 / 4 | 56 % | 48 % | 63 % |
| Infrared | PA6 or PA66 | held out | 64 / 3 | 100 % | 91 % | 100 % |
| Raman | HDPE or LDPE/LLDPE | dev, one laboratory left out | 634 / 5 | 73 % | 58 % | 80 % |
| Raman | HDPE or LDPE/LLDPE | held out | 64 / 3 | 53 % | 69 % | 64 % |
| Raman | PA6 or PA66 | dev, one laboratory left out | 34 / 5 | 97 % | 68 % | 96 % |

- **The melting point is the way to do it.** Of 155 heating ramps of polyethylene, 148 came out right and none wrong. The other 7, all HDPE from one laboratory, melted between the two limits (126 and 129 degC), and the tool says it can't decide. 45 of 46 nylon ramps came out right. The lower limit for PA6 went from 212 to 192 degC in version 7, because films cast from solution melt that low by their source's own account, so the 20 ramps of that source are no test of it. Two of 69 polyester ramps got the wrong grade: a badly degraded PET melting at 223 degC reads as PBT, and one PBT reads as PET.
- **Infrared only leans.** Between HDPE and LDPE it is right about 5 times in 6 in a laboratory left out, and it fails on the filter source, where it called all 60 LDPE spectra HDPE. The tool prints it as a lean. Without the filter source it made no mistake on the held-out records it spoke on, but these are nearly all one LDPE study.
- **Raman does not separate HDPE from LDPE between laboratories,** and neither infrared nor Raman has enough laboratories for PA6 against PA66, so the tool says nothing there. The held-out nylon spectra that came out right are one yarn study and one polymer library.
- A density settles PE as well: from 0.941 g/cm3 it is HDPE, up to 0.925 LDPE or LLDPE. These are the usual classes for unfilled material, and this step was not tested.

#### The nitrile line

ABS, ASA and SAN hold acrylonitrile, polystyrene does not, and the rest of their spectra is nearly the same. The line near 2237 cm-1 sits in the region that preprocessing removes, so it is read separately, from the raw file, and only shifts the weight between PS, ABS, ASA and SAN.

| Channel | Sources | Material | Records / sources | Model right, without the line | with it | Named right / wrong, without the line | with it |
|---|---|---|---|---|---|---|---|
| Raman | dev, one left out in turn | ABS | 414 / 9 | 63 % | **71 %** | 207 / 24 | **264 / 43** |
| Raman | dev, one left out in turn | PS | 366 / 10 | 77 % | **88 %** | 262 / 15 | **299 / 5** |
| Raman | held out | PS | 233 / 7 | 90 % | **90 %** | 155 / 8 | **156 / 7** |
| Raman | held out | ABS | 13 / 2 | 92 % | **100 %** | 11 / 1 | **13 / 0** |
| Infrared | dev, one left out in turn | ABS | 413 / 8 | 81 % | **84 %** | 77 / 18 | **265 / 16** |
| Infrared | dev, one left out in turn | PS | 916 / 13 | 89 % | **89 %** | 733 / 35 | **780 / 20** |
| Infrared | held out | PS | 1,287 / 6 | 88 % | **91 %** | 1101 / 2 | **1132 / 2** |
| Infrared | held out | ABS | 24 / 2 | 92 % | **96 %** | 13 / 0 | **16 / 0** |

"Search and model agree" is counted before and after. A clear line rules polystyrene out. Its absence means little in infrared, where about a quarter of the development spectra of ABS and SAN do not show it, and much in Raman, where 4 % do not. The limits were set on development sources. **The development rows for infrared ABS flatter the line since version 5:** 257 of those spectra got the label ABS because they show it. The held-out rows are free of that. The line also appears in some PU and PVC infrared spectra, so it is not used outside these three. In Raman the check also has a cost: of the ABS spectra it now names more, but 52 of 247 wrongly instead of 28 of 166, nearly all from one laboratory whose nitrile line is weak or missing.

### Raman

Classes (5,153 training records): ABS, PA, PBT, PC, PE, PEG, PET, PLA, PMMA, POM, PP, PS, PTFE, PU, PVC, calcite, cellulose, diamond, hard carbon, quartz, silicate glass, silicon carbide, silicone.

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PE | PP | 39 | 34 | `nanoplastics_raman`, `raman_duv` | Not looked into |
| PP | PE | 28 | 9 | `raman_duv` | Excited at 248.6 nm. No training spectrum was, and the band heights change with the laser wavelength |
| PE | PA | 22 | 22 | `nanoplastics_raman`, `raman_duv` | Not looked into |
| PS | ABS | 16 | 16 | `nanoplastics_raman`, `plastictrace_inrim`, `pmc_12201965` | ABS is about half styrene, so the ring lines are the same (Raman 1002, 1032, 1603; infrared 694, 1492, 1601 cm-1). The nitrile line at 2237 that separates them is read on its own, after this step (see "The nitrile line") |
| PET | PE | 14 | 7 | `raman_duv` | Excited at 248.6 nm. No training spectrum was, and the band heights change with the laser wavelength |

**EVA is looked up here and not taught.** It is mostly ethylene, so its Raman spectrum is nearly that of PE. When it was taught, from 15 spectra, the model called 74 held-out polyethylene spectra EVA. I decided on development sources: there the trained model knew 6 of 15 EVA spectra and called 8 of PE EVA. Its spectra are now among the untaught materials that can hold a name back (see "Calibration"), and there the plain comparison found 11 of the 15. The held-out rows below are a second look at those sources. That the laser wavelength causes the misread rows from `raman_duv` is my reading and was not tested. I did test the usual suspect, fluorescence: background height hardly separates the misread spectra from the others (AUC 0.66, where 0.5 is chance; 12 misread of 199). So it is not the main cause in this set. Band table, 35 bands: [bands_raman.csv](bands_raman.csv). Without `raman_duv` the most common confusions are these:

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PE | PP | 27 | 27 | `nanoplastics_raman` | Not looked into |
| PE | PA | 20 | 20 | `nanoplastics_raman` | Not looked into |
| PS | ABS | 16 | 16 | `nanoplastics_raman`, `plastictrace_inrim`, `pmc_12201965` | ABS is about half styrene, so the ring lines are the same (Raman 1002, 1032, 1603; infrared 694, 1492, 1601 cm-1). The nitrile line at 2237 that separates them is read on its own, after this step (see "The nitrile line") |
| PS | hard carbon | 6 | 6 | `nanoplastics_raman` | Too few specimens to say |
| PVC | PE | 5 | 5 | `nanoplastics_raman` | Too few specimens to say |

**One more test, taken once.** [Miller 2022](https://osf.io/7cqv4) (CC BY 4.0) is a Raman library of microplastics that nothing here was trained or tuned on. The corpus notes had checked each spectrum's bands against its label before this test:

| Miller 2022 | Spectra / specimens | Materials | Library search | Trained model | Both agree and answer | Of those, right |
|---|---|---|---|---|---|---|
| The spectrum shows the labelled material | 24 / 23 | 9 | 100 % | 100 % | 22 | 22 |
| Every label the tool knows, right or not | 38 / 37 | 14 | 63 % | 63 % | 27 | 22 |
| Materials never taught | 17 / 16 |  |  |  | 6 | 0 |

Where the spectrum shows the material it is labelled as, both methods named every one of the 24 spectra correctly. That is a small set of clear spectra (85 to 100 % at 95 % confidence for a set this size). Most of the other labels are not what the spectrum shows, so the lower score on them says as much about the labels as about the tool. This was measured with version 3. Miller 2022 is part of the training set now, so the test cannot be repeated. The weak point is the last row: 6 of 17 spectra of materials the tool was never taught still got a name.

### Reflectance (101 held-out records)

Classes: ABS, PE, PET, PP, PS, PVC, iron oxide. Nearly all its training data comes from one source.

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| iron oxide | PE | 19 | 16 | `usgs_splib07` | Not looked into |
| PE | PVC | 9 | 9 | `usgs_splib07` | Shared C-H overtones near 1200, 1400 and 1730 nm. PVC differs by small shifts, and thick or coloured pieces flatten the bands |
| iron oxide | PVC | 4 | 4 | `usgs_splib07` | Too few specimens to say |
| iron oxide | ABS | 3 | 3 | `usgs_splib07` | Too few specimens to say |
| iron oxide | PET | 3 | 3 | `usgs_splib07` | Too few specimens to say |

### DSC (238 held-out records)

Classes: ABS, PA, PC, PCL, PE, PET, PLA, PMMA, PP, PS, PU, PVC, epoxy, silicone.

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PA | PET | 12 | 12 | `fdm_space`, `pa6_pet_edmond` | Not looked into |
| PA | PLA | 6 | 6 | `pa6_pet_edmond` | Too few specimens to say |
| PLA | epoxy | 6 | 6 | `pla_drawn`, `thermal_plastarch` | Cooling ramps with a weak crystallisation near 96 degC. PLA crystallises slowly, so the ramp is almost flat, like an epoxy that has only a glass transition |
| PVC | PS | 6 | 6 | `pvc_waste` | Too few specimens to say |
| PLA | PP | 4 | 4 | `pla_dsc_rates` | Both melt between 160 and 180 degC |

- **It narrows a family and does not name a grade.** Its 90 % set nearly always held more than one material, so it abstained 100 % of the time. Forced to guess, the model is right 76 % of the time and the curve search 47 %.
- **Run heating ramps.** Forced to guess, the model is right on 63 of 91 cooling ramps, 110 of 139 heating ramps, 8 of 8 ramps without a stated direction.
- **Where it does reach a grade:** a melting point separates HDPE from LDPE (about 130 against 110 degC) and PA6 from PA66 (about 220 against 260 degC). The scores are in the section on grades above.
- Tg is always read as the midpoint at half step height (ISO 11357-2), and Tm and Tc as peak temperatures (ISO 11357-3). The code refuses to subtract two values read by different conventions. How few published values that leaves is said below.
- **PVC and polyurethane are its weak spot.** In the held-out set it puts PVC first on 6 of 13 curves, and polyurethane on none of 6, though both are in the first five on nearly all. Neither shows a clear melting peak, so all there is to read is a small glass-transition step. PVC has 25 development and test curves and polyurethane 12, each from two laboratories, so the tool learns from one and is tested on the other.
- **A better reading of that step did not help.** I added the temperatures and strengths of the steepest rises and falls, and averaged the trees with boosting. On the development laboratories the average laboratory went from 57 to 62 %. On the held-out records (one more look, three random starts) the overall score did not rise, 74 to 73 %, and PVC fell to none. So the tool keeps the old reading. On the new laboratories in the table under TGA it again missed both PVC curves and 15 of 16 of polyurethane. Most of those polyurethanes melt near 40 degC, which is their polyethylene glycol, and the tool takes them for polycaprolactone. What it needs is heating runs of PVC, polyurethane, ABS, PC, PMMA and silicone from more laboratories.
- Per cent crystallinity uses literature melting enthalpies: [TA Instruments TN048](https://www.tainstruments.com/pdf/literature/TN048.pdf), and 93 J/g for PLA (Fischer 1973). The 5 % standard uncertainty on them is my allowance for the spread in the literature.

**What this does that NETZSCH Identify does not, and what it does not.** The idea that Identify handles only single polymers is out of date, so please don't use it in the write-up. Its KIMW library covers [1,250 measurements on 174 polymer types](https://analyzing-testing.netzsch.com/en/products/software/identify) and [includes blends](https://analyzing-testing.netzsch.com/en/application-literature/polymer-identification-by-means-of-kimw-database-and-identify). NETZSCH has [quantified HDPE and PP in recyclate](https://analyzing-testing.netzsch.com/en/application-literature/netzsch-tools-to-identify-and-quantify-different-plastic-compositions-in-the-recycling-stream), and sells [Proteus Now Quantify](https://analyzing-testing.netzsch.com/en/application-literature/using-dsc-to-quantify-polymer-mixtures-possiblities-and-challenges) for mixtures, PA6 with PA66 included. Curve search is not new here either. What can be claimed: open data and code, spectra and thermal curves in one tool, accuracy on instruments never seen, published detection limits, and an answer that can be ABSTAIN or CONFLICT.

### TGA (580 records)

Classes: ABS, PA, PC, PE, PET, PLA, PMMA, PP, PS, PU, PVC, cellulose, epoxy, hydrated cement paste, mortar or concrete, silicone, silk.

| True | Called | Records | Specimens | Source | Physical cause |
|---|---|---|---|---|---|
| PMMA | PLA | 57 | 57 | `macfp_pmma`, `pmc_11099186` | Not looked into |
| PP | PE | 16 | 9 | `nrel_tga`, `pp_grid`, `pp_recycled_nzeh` | Too few specimens to say |
| PS | PP | 11 | 7 | `hips_yogurt`, `nrel_tga` | Too few specimens to say |
| PE | PP | 8 | 8 | `dsc_agriplast`, `ldpe_modifiers`, `pe_rotomould`, `plastics_tga_gdansk`, `pmc_11004134`, `tga_ldpe_pvoh` | Too few specimens to say |
| PMMA | PP | 5 | 5 | `macfp_pmma`, `nrel_tga` | Too few specimens to say |

Version 1 had three plastics and 20 curves, and both methods were right on 90 % or more. With 16 classes and 68 sources the score is 79 % for the search and 76 % for the model, but more than half of the curves are now hydrated cement, which is easy: every one was found in a laboratory left out. **On the other 267 curves the search is right on 54 % and the model on 48 %. The list that the tool prints, the mean of the two, has the right plastic first on 53 % and in the first five on 96 %.**

**Cement is the only material TGA may name.** Until 2027-01-01 the tool also gave that name to ceramics, fibres and carbons, because anything that keeps most of its mass looked like cement to it. It now reads the whole mass curve and its rate of loss instead of four numbers, learns the materials it isn't taught as one class of their own, and compares curves by distance. It names cement only if that is more likely than not, the search agrees, the sample loses more than 2 % of its mass by 540 degC, and the curve shows the sharp loss of calcium hydroxide near 450 degC. A flatter curve is reported as a ceramic, a glass, a metal, unhydrated cement or the like.

| What | Curves | Before | Now |
|---|---|---|---|
| plastics: right material first | 267 | 123 | 141 |
| plastics: named | 267 | 0 | 0 |
| hydrated cement: named | 313 | 276 | 227 |
| other cements and alkali-activated binders: named hydrated cement | 39 | 31 | 0 |
| other untaught materials: named hydrated cement | 241 | 25 | 0 |

Every source was left out in turn. The features and the other conditions were chosen on half of the sources and checked on the other half.

**The calcium hydroxide step was added after a test on new laboratories.** 176 TGA and DSC curves that had just been collected for version 8 were shown to the tool before any training on them. Three TGA curves were too short to read. Of the 114 readable TGA curves of materials it isn't taught, the old tool called 61 cement, and the new one without the calcium hydroxide condition still called 46 cement: activated carbon, biochar, clays and clays cured with sodium hydroxide. With the condition it is none. The limit, twice the loss just before and after the step, was set with both sets in view, so that none is not a fresh test. In the sources left out in turn no other material named cement came above 1.0, and in the new ones none came above 1.9. The price is that pastes without the step, such as some with much fly ash, calcined clay or gypsum, are no longer named. They are listed first instead.

| Measurement | Material | Curves | Sources | First before | First now | In the first five now | Named before | Named now |
|---|---|---|---|---|---|---|---|---|
| TGA | PE | 6 | 1 | 3 | 4 | 6 | 0 | 0 |
| TGA | PET | 2 | 1 | 1 | 0 | 2 | 0 | 0 |
| TGA | PU | 8 | 3 | 0 | 1 | 4 | 0 | 0 |
| TGA | PVC | 4 | 1 | 4 | 4 | 4 | 0 | 0 |
| TGA | cellulose | 1 | 1 | 0 | 1 | 1 | 0 | 0 |
| TGA | untaught | 114 | 8 |  |  |  | 61 | 0 |
| DSC | PE | 4 | 1 | 4 | 4 | 4 | 0 | 0 |
| DSC | PET | 2 | 1 | 2 | 2 | 2 | 0 | 0 |
| DSC | PP | 2 | 1 | 2 | 2 | 2 | 0 | 0 |
| DSC | PS | 2 | 1 | 0 | 0 | 1 | 0 | 0 |
| DSC | PU | 16 | 3 | 1 | 1 | 8 | 0 | 0 |
| DSC | PVC | 2 | 1 | 0 | 0 | 0 | 0 | 0 |
| DSC | untaught | 10 | 3 |  |  |  | 0 | 0 |

The curves are by Dittmann and others (Zenodo 3716316), Shuzhuang Wu (Zenodo 20739985), Alastair Marsh (University of Bath 00565, 00590, 00591), Raghav and others (figshare 34696410), Aleksandra Lawniczak (10.34808/xmfc-b438), Ritzen and others (10.4121/13603775), Gotti and others (10.6092/unibo/amsacta/6358), Hejna and others (Zenodo 18978654), Jiang and others (figshare 6797828), Divan Coetzee (Zenodo 20298865), the Ithaka Institute (Zenodo 12076799) and Ren and others (Zenodo 5012837).

Naming plastics from TGA alone was tried and gave 8 to 30 wrong names whatever the rule. What would help: curves to 800 degC or more, of plastics and of unhydrated clinker, from more laboratories.

Its other real use is the residue, which weighs a mineral or carbon filler directly: PP with 20 % carbon fibre leaves 17.5 to 18 %.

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
| Infrared | 15 | 3,463 / 50 | 81 % | 73 % | 97 % | 85 % | 80 % |
| Raman | 14 | 1,528 / 12 | 73 % | 63 % | 93 % | 86 % | 88 % |

It abstained on 74 % of 1,392 of the infrared records and 82 % of 1,229 of the Raman records of materials it does not list. The larger table names more materials than the short list did and is a little less often right, mostly because papers also list weak bands. The tool prints this as a third opinion beside the answer.

**Tg and Tm: the table exists, but hardly any of it may be used.** Of 594 published melting points, 7 say how they were read (peak or onset). Of 464 glass transitions, 66 do. Values read in different ways are never compared here, so the rest are left out. What remains answers 5 of 198 held-out heating curves. That is too thin to use, and the tool does not show it.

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

- **Structure.** On 65 measured patterns from 20 sources not seen before it answered 59, and the main structure was right in 59. The phase search had named 10 of them.
- **Alloy family.** With the elements known, the right family came first for 50 of 56. Without them several families stay open. Austenitic steel and nickel superalloy share the same cells.
- **Grade.** Diffraction cannot tell 304 from 316, the composition can (`--composition`). Of 37 compositions measured by another laboratory, the right grade was among those that fit in 29 and the only one in 14. This was not an unseen test. "Fits" means this grade or a near twin, so the tool prints all of them. 209 grades are in the table, and maraging steels are not.
- **XPS** (`--xps`) found the main metal in 13 of 14 surveys, but 6 of 14 also got an element that is not there. It supports the others, and its elements are not passed on.
- Give the X-ray tube (`--tube`). With the wrong one every cell is wrong. Compounds in small amounts are a hint only.
- If a pattern does not belong to a simple metal structure, the tool says so and uses the phase search.

## Molecules: mass spectra and NMR

These two measurements name a molecule, not a plastic: a monomer, a solvent, an additive, a breakdown product. A solid plastic must be dissolved, extracted or heated until it breaks before either works. So the answers are listed beside the material answer and never combined with it.

The library search compares the peak list with every library spectrum. The trained model takes the search's twenty best molecules and re-ranks them on how the peaks agree, how far ahead the best one is and how much there is to compare. It was trained on spectra from laboratories (mass spectra) or papers (NMR) left out in turn. The limit for answering was set there too, at 95 % right with molecules missing from the library counted as errors. The test below was used once per method, except for GC-MS type spectra, as noted below. MS/MS was run again after a speed fix, and once more after the changes described below. Right means the right connectivity: mirror images count as the same molecule.

| Spectrum | Method | Spectra / molecules / laboratories or papers | Right molecule (95 % interval) | In the first five | Right formula | Answers | Right when it answers | Abstains when the molecule is not in the library | Right, all answers |
|---|---|---|---|---|---|---|---|---|---|
| Mass spectrum, GC-MS type (EI) | library search | 237 / 203 / 5 | **73 %** (68 to 91) | 88 % | 84 % | 0 % | n/a | 100 % of 776 | n/a |
| Mass spectrum, GC-MS type (EI) | trained model | 237 / 203 / 5 | **73 %** (68 to 91) | 88 % | 84 % | 0 % | n/a | 100 % of 776 | n/a |
| Mass spectrum, MS/MS | library search | 3,708 / 1,526 / 24 | **69 %** (55 to 76) | 81 % | 76 % | 0 % | n/a | 100 % of 2,292 | n/a |
| Mass spectrum, MS/MS | trained model | 3,708 / 1,526 / 24 | **76 %** (64 to 82) | 83 % | 83 % | 32 % | 99 % | 99 % of 2,292 | 97 % |
| 13C NMR | library search | 4,618 / 2,331 / 1,587 | **86 %** (82 to 90) | 90 % |  | 81 % | 96 % | 95 % of 1,382 | 94 % |
| 13C NMR | trained model | 4,618 / 2,331 / 1,587 | **87 %** (83 to 91) | 91 % |  | 87 % | 96 % | 94 % of 1,382 | 94 % |
| 1H NMR | library search | 4,890 / 2,254 / 1,904 | **72 %** (67 to 75) | 81 % |  | 0 % | n/a | 100 % of 1,110 | n/a |
| 1H NMR | trained model | 4,890 / 2,254 / 1,904 | **74 %** (69 to 77) | 82 % |  | 60 % | 96 % | 96 % of 1,110 | 95 % |

- **The fragment-spectra (MS/MS) drop of version 7 is mostly repaired.** The library had grown from 7,230 to about 41,500 molecules, with many more look-alikes, and the tool named 14 % of the known molecules. It now names 32 %, and 99 % of those names are right. The right molecule comes first in 76 %. The table below has the same spectra in three versions.
- **What changed for MS/MS:** the model now looks at all of a candidate's spectra and not only the best one, and once more without the precursor peak. It also counts how many laboratories measured the candidate and how many known molecules share its formula, because about four in five confident mistakes were isomers. Salts and tautomers of one substance count as one, since their spectra are the same (680 entries). It was trained on 20,000 development questions, where 6,000 were used before. All of this was chosen on development laboratories. The test laboratories were then looked at once more, so read that as a check and not as a fresh test.
- **A name can still be an isomer.** Positional isomers such as 2,4- and 2,5-dichlorophenol give nearly the same fragments. A second technique, best NMR, settles that.
- **Left out:** 2.56 million more NMR spectra of 1.43 million other molecules, read by software from papers. They would make the NMR search about eleven times as large and mostly add molecules far from materials.
- **Library sizes:** GC-MS type 11,528 spectra of 8,448 molecules, MS/MS 270,116 spectra of 41,538 molecules, 13C 53,852 spectra of 34,285 molecules, 1H 45,234 spectra of 22,620 molecules.
- **Gain of the model over the search:** GC-MS type +0.0 points (+0.0 to +0.0), MS/MS +6.7 points (+5.2 to +9.2), 13C +1.3 points (+0.9 to +1.8), 1H +2.1 points (+1.6 to +2.6), with 95 % intervals over laboratories or papers.
- **GC-MS type spectra never get a name, only a ranked list.** Too few development spectra had their molecule in the library (225) to set a limit that holds. Isomers and relatives also look alike: most phthalates share one main peak at m/z 149.
- **I set aside GC-MS spectra that belong to another substance.** Metabolites are often measured as trimethylsilyl derivatives and filed under the free molecule, so the spectrum has ions heavier than the molecule. The rule is physical and applied to every part, but I found it on development spectra after an earlier run had scored the test, so this row is a second look. The scores are therefore not comparable with the plain search in the corpus census.
- NMR input is a list of shifts. Raw NMR curves are not read, because the corpus has none to test on. About 1 in 50 of the spectra that software read out of papers sits on the wrong molecule, which caps the score.
- **Every match names its source, authors and licence**, as the spectrum's record gives them. 20,350 of the 164,167 NMR spectra name the paper by its DOI, because no author list was found for it.
- MS/MS needs the precursor mass (`--precursor`).

MS/MS, the 2,196 test spectra that all three versions were scored on and whose molecule all three libraries hold:

| Tool | Molecules in the library | Right one first | Names | Right when it names | Wrong names |
|---|---|---|---|---|---|
| Version 6 | 7,230 | 78 % | 43 % | 99 % | 5 |
| Version 7 as first delivered | 41,704 | 79 % | 18 % | 99 % | 1 |
| Version 7 now | 41,538 | 81 % | 39 % | 99 % | 4 |

The combinations of MS/MS with NMR or GC-MS further down were not part of this change.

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
| infrared + raman | infrared | 15 | **89 %** (87 to 92 %) | 91 % | 91 % | 88 % | 99 % | 0 % |
|  | raman | 15 | **90 %** (86 to 93 %) | 96 % | 97 % | 89 % | 95 % | 0 % |
|  | **both** | 15 | **97 %** (95 to 99 %) | 99 % | 99 % | 97 % | 99 % | 3 % |
| infrared + reflectance | infrared | 7 | **86 %** (81 to 93 %) | 92 % | 96 % | 82 % | 98 % | 0 % |
|  | reflectance | 7 | **61 %** (52 to 71 %) | 78 % | 85 % | 37 % | 99 % | 0 % |
|  | **both** | 7 | **90 %** (87 to 96 %) | 96 % | 99 % | 79 % | 98 % | 1 % |
| infrared + dsc | infrared | 11 | **96 %** (93 to 99 %) | 97 % | 97 % | 95 % | 99 % | 0 % |
|  | dsc | 11 | **64 %** (59 to 68 %) | 84 % | 90 % | 19 % | 100 % | 0 % |
|  | **both** | 11 | **95 %** (92 to 97 %) | 99 % | 99 % | 92 % | 99 % | 0 % |
| raman + reflectance | raman | 6 | **90 %** (84 to 95 %) | 98 % | 99 % | 86 % | 96 % | 0 % |
|  | reflectance | 6 | **65 %** (51 to 75 %) | 79 % | 83 % | 40 % | 100 % | 0 % |
|  | **both** | 6 | **94 %** (90 to 98 %) | 99 % | 100 % | 87 % | 97 % | 0 % |
| raman + dsc | raman | 10 | **87 %** (82 to 93 %) | 95 % | 97 % | 86 % | 95 % | 0 % |
|  | dsc | 10 | **60 %** (56 to 65 %) | 84 % | 89 % | 17 % | 100 % | 0 % |
|  | **both** | 10 | **92 %** (89 to 96 %) | 98 % | 98 % | 84 % | 97 % | 0 % |
| reflectance + dsc | reflectance | 5 | **58 %** (43 to 67 %) | 74 % | 78 % | 28 % | 100 % | 0 % |
|  | dsc | 5 | **65 %** (57 to 72 %) | 79 % | 79 % | 25 % | 100 % | 0 % |
|  | **both** | 5 | **78 %** (74 to 80 %) | 79 % | 99 % | 23 % | 100 % | 0 % |

**EVA.** It is no longer taught in Raman, so where it appears here Raman knows nothing of it. Without it the pair puts the right one first in 97 % of the cases, names 97 % and is right on 99 % of those.

Infrared's first-five figure is low because of one source of particles on a filter, where the filter is what the spectrum shows. A shortlist cannot repair that. Without it and the deep-ultraviolet Raman source:

| Pair | Used | Materials | Right one first (95 % interval) | In the first three | In the first five | Named | Right when named | Conflict |
|---|---|---|---|---|---|---|---|---|
| infrared + raman | infrared | 14 | **97 %** (96 to 99 %) | 98 % | 98 % | 96 % | 99 % | 0 % |
|  | raman | 14 | **91 %** (88 to 95 %) | 97 % | 98 % | 92 % | 96 % | 0 % |
|  | **both** | 14 | **97 %** (96 to 99 %) | 99 % | 99 % | 97 % | 99 % | 3 % |

**Molecules.** The library holds thousands of them. Carbon and proton NMR were taken from the same paper, so usually the same sample. The other pairs join spectra of different samples. Only pairs whose molecule is in both libraries count, except in the last column.

| Pair | Used | Pairs of spectra / molecules | Right one first (95 % interval) | In the first five | In the first ten | Named | Right when named | Abstains when neither library has it |
|---|---|---|---|---|---|---|---|---|
| 13C + 1H | 13C search | 1,954 / 1,483 | **87 %** (85 to 88) | 91 % | 92 % |  |  |  |
|  | 1H search |  | **75 %** (73 to 77) | 83 % | 85 % |  |  |  |
|  | both, scores added |  | **88 %** (87 to 90) | 92 % | 93 % | 79 % | 97 % | 93 % of 393 |
|  | both, trained model |  | **91 %** (90 to 92) | 95 % | 95 % | 88 % | 97 % | 92 % of 393 |
| MS/MS + 13C | MS/MS search | 389 / 251 | **64 %** (59 to 70) | 85 % | 88 % |  |  |  |
|  | 13C search |  | **73 %** (68 to 78) | 77 % | 79 % |  |  |  |
|  | both, scores added |  | **88 %** (85 to 91) | 92 % | 93 % | 55 % | 100 % | 97 % of 31 |
|  | both, trained model |  | **92 %** (89 to 95) | 97 % | 97 % | 72 % | 99 % | 97 % of 31 |
| MS/MS + 1H | MS/MS search | 442 / 262 | **63 %** (58 to 68) | 85 % | 87 % |  |  |  |
|  | 1H search |  | **54 %** (48 to 59) | 62 % | 64 % |  |  |  |
|  | both, scores added |  | **79 %** (75 to 83) | 87 % | 89 % | 46 % | 98 % | 100 % of 32 |
|  | both, trained model |  | **83 %** (79 to 86) | 95 % | 96 % | 54 % | 94 % | 100 % of 32 |
| EI + 13C | GC-MS type search | 60 / 55 | **80 %** (69 to 90) | 95 % | 98 % |  |  |  |
|  | 13C search |  | **80 %** (69 to 89) | 83 % | 83 % |  |  |  |
|  | both, scores added |  | **88 %** (79 to 95) | 93 % | 95 % | 0 % | n/a | 100 % of 20 |
| EI + 1H | GC-MS type search | 53 / 46 | **79 %** (68 to 90) | 96 % | 98 % |  |  |  |
|  | 1H search |  | **66 %** (54 to 78) | 72 % | 75 % |  |  |  |
|  | both, scores added |  | **83 %** (73 to 92) | 85 % | 89 % | 0 % | n/a | 100 % of 29 |
| EI + MS/MS | GC-MS type search | 57 / 46 | **81 %** (68 to 91) | 88 % | 91 % |  |  |  |
|  | MS/MS search |  | **63 %** (51 to 75) | 82 % | 82 % |  |  |  |
|  | both, scores added |  | **86 %** (77 to 95) | 93 % | 96 % | 0 % | n/a | 100 % of 19 |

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
| DMA | the curve | 101 / 5 | 35 | **15 %** (1 to 48) | 44 % | 56 % |  |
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
| infrared | PS | 1227 | 2 | 90 % | 99 % | 94 % | 100 % |
| infrared | silicone | 8 | 3 | 100 % | 100 % | 100 % | 100 % |
| raman | PC | 11 | 2 | 100 % | 100 % | 100 % | 100 % |
| raman | PMMA | 206 | 5 | 97 % | 99 % | 99 % | 100 % |
| raman | PS | 233 | 2 | 90 % | 100 % | 100 % | 100 % |

This says little yet. The spectra alone were already right on most of these. The library has no index at 589 nm for PE, PP, PA, ABS or PTFE, so for those an index changes nothing. PS and PC lie within 0.01 of each other, so it cannot separate them. The tool shows the re-weighed order beside the answer and never turns it into an answer. The least spread assumed for a plastic (0.01) was set after a first run was too sure of silicone.

**WAXS is powder diffraction and goes through that search.** On 102 gypsum board patterns of one laboratory, with the elements given, the tool named 97 and was right on 97. Without the elements it ranked the right phase first on 102 and named 0. The right phase here is gypsum or the hemihydrate, read from the pattern's own first line, because many of the deposit's names contradict the pattern. So this checks that the search agrees with that line. It covers one mineral system and is a demonstration.

Atomic emission (LIBS, glow discharge) gives elements, which go in with `--elements`. UV-Vis, MALDI-TOF and GPC describe a sample and have no route here. Auger, atomic absorption, small-angle scattering, neutron scattering, micro-CT and EBSD have no usable open data, or describe one specimen and not a material.

## A second number: density and CHNS

A density or an elemental analysis cannot name a plastic, but it can settle a shortlist. Here each held-out spectrum is joined with the number that yet another laboratory measured on the same plastic. Densities are compared with the values of the other laboratories, analyses with the composition calculated from the repeat unit. The rows average over plastics, so a plastic with many spectra doesn't dominate.

| Spectrum | Number | Plastics | Held-out spectra | Right one first: alone | with the number | In the first three: alone | with the number |
|---|---|---|---|---|---|---|---|
| infrared | CHNS | ABS, EVA, PA, PC, PE, PET, PLA, PMMA, PP, PS, PU, PVC | 2,634 | 98 % | **98 %** | 99 % | 99 % |
| infrared | density | ABS, PA, PC, PE, PET, PLA, PMMA, PP, PS, PU, PVC, silicone | 2,626 | 98 % | **98 %** | 99 % | 99 % |
| raman | CHNS | ABS, PA, PC, PE, PET, PLA, PMMA, PP, PS, PU, PVC | 1,283 | 85 % | **90 %** | 95 % | 99 % |
| raman | density | ABS, PA, PC, PE, PET, PLA, PMMA, PP, PS, PTFE, PU, PVC | 1,485 | 86 % | **91 %** | 96 % | 98 % |
| reflectance | CHNS | ABS, PE, PET, PP, PS, PVC | 42 | 66 % | **78 %** | 79 % | 99 % |
| reflectance | density | ABS, PE, PET, PP, PS, PVC | 42 | 66 % | **68 %** | 79 % | 100 % |

- **A density helps Raman most.** With it, PET rises from 63 % to 80 % and PP from 72 % to 80 %. Infrared is already right on most of these plastics.
- **It can also mislead.** PVC falls from 96 % to 97 %, because its density depends on the recipe and only two laboratories gave one. Glass fibre, plasticiser and foam shift a density too, and those samples are left out of the table.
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
| infrared as read | 23 | 30 % | 43 % | 1 | 1 | 0 |
| infrared, converted | 23 | 52 % | 78 % | 1 | 1 | 0 |
| Raman | 23 | 100 % | 100 % | 23 | 23 | 0 |
| near-infrared | 18 | 72 % | 72 % | 14 | 12 | 0 |
| infrared as read + Raman | 23 | 100 % | 100 % | 18 | 18 | 5 |
| infrared as read + near-infrared | 18 | 61 % | 61 % | 6 | 6 | 8 |
| infrared, converted + Raman | 23 | 100 % | 100 % | 23 | 23 | 0 |
| infrared, converted + near-infrared | 18 | 83 % | 100 % | 13 | 12 | 3 |
| Raman + near-infrared | 18 | 100 % | 100 % | 19 | 19 | 4 |

- **No piece got a wrong name, in any row.** Raman alone nearly settles these clean pieces. Raman could not name two black ABS pieces, and no pair could either.
- **Infrared reflected off the surface is not the infrared the tool was taught.** Read as it is, it is weak. A Kramers-Kronig transform turns a mirror-like reflection into an absorption and helps (`--ir-kind reflectance`), but a normal ATR spectrum is far better. Both readings were fixed before looking.
- Near-infrared scores cover fewer pieces, because the tool was never taught near-infrared of PC, PMMA and PTFE.

**Near-infrared of plastics and litter, dry.**

| Laboratory | Curves | Right one first | In the first three | Named | Right when named |
|---|---|---|---|---|---|
| MADLib, Oldenburg (Garaba) | 162 | 53 % | 73 % | 58 | 52 |
| MADLib, Palermo (Corbari) | 32 | 100 % | 100 % | 32 | 32 |
| MADLib, VITO and VLIZ (Knaeps, Leone) | 186 | 92 % | 97 % | 152 | 152 |
| farm film, thin and black | 16 | 12 % | 69 % | 1 | 0 |
| sorting laboratory, pieces | 54 | 74 % | 74 % | 48 | 38 |

Of 450 curves of plastics it knows, it named 291 and was right on 274. Of 14 curves of plastics it was never taught, it named 7, all of them PE. It took 11 pieces of ABS for PS, which ABS is partly made of. The first version of the tool, scored here before it had seen any of these laboratories, named fewer curves (126) and made no mistake on them. Version 6 brought no new reflectance spectra, so this is the same result as on version 5. Thin black film defeats it. MADLib is dominated by a few sample sets, and many curves are the same material aged in different ways.

**ToF-SIMS** (`--sims`) has two laboratories, read off printed figures, with five plastics in common. Of 11 spectra the right plastic comes first in 5 and in the first five in 8. PE fails in one direction. It gives a shortlist only.

### Ruled out

XRF (1,310 spectra) and XPS (406) are in the corpus now, but hardly any material in them comes from a second source, so an identifier could not be tested. X-ray absorption has 116 spectra. Near-infrared and metal DSC come from too few sources to test.

## Images, as a second opinion only

An image never names a material here. It settles a few pairs that spectra can't separate, once another measurement has narrowed the case down.

- An optical image of a polished, unetched section tells ductile from grey cast iron: 51 of 51 images right, from 22 papers and 18 laboratories, with limits set beforehand. The images were clean ones picked by hand, compacted iron can't be told from grey, and the check doesn't show that a sample is cast iron.
- An electron micrograph (`--sem`) told cotton from a bast fibre on the 27 of 42 new images it answered, all right, and halloysite from kaolinite on 24 of the 25 of 38 it answered. It called 6 of 13 viscose images cotton or bast, so it is no use on viscose. Details: [lookalike.md](lookalike.md).

## Mixtures

Percentages for spectra are shares of the *signal*, not weight. Turning one into the other needs the ratio of absorption strengths, which one weighed blend per pair would give.

### Limit of detection: two polymers by infrared, SYNTHETIC

Smallest share of the minor component found in 95 % of 1500 series (three seeds together), with 5 % false alarms, for the worse of two instruments. Mixtures bend: part of each sample is patchy, strong bands saturate, bands shift, baselines drift, and the unmixing references come from other laboratories.

One spectrum, components not known:

| major \ minor | PE | PP | PS | PET | PVC | PA | PLA | PC | PU |
|---|---|---|---|---|---|---|---|---|---|
| **PE** |  | > 50 | 50 | > 50 | > 50 | 40 | 50 | > 50 | > 50 |
| **PP** | > 50 |  | 40 | > 50 | > 50 | > 50 | 50 | > 50 | > 50 |
| **PS** | > 50 | > 50 |  | 40 | > 50 | > 50 | 50 | > 50 | > 50 |
| **PET** | > 50 | 40 | > 50 |  | > 50 | 30 | > 50 | 40 | > 50 |
| **PVC** | > 50 | > 50 | 30 | > 50 |  | 40 | 50 | > 50 | > 50 |
| **PA** | > 50 | 50 | 40 | > 50 | > 50 |  | > 50 | > 50 | > 50 |
| **PLA** | > 50 | 40 | 30 | > 50 | > 50 | 40 |  | > 50 | > 50 |
| **PC** | > 50 | > 50 | 30 | 40 | 40 | 50 | 30 |  | > 50 |
| **PU** | 40 | 50 | 30 | 50 | > 50 | 40 | 40 | 40 |  |

A series of nine blends of the same two materials, both known:

| major \ minor | PE | PP | PS | PET | PVC | PA | PLA | PC | PU |
|---|---|---|---|---|---|---|---|---|---|
| **PE** |  | > 50 | 15 | 15 | 15 | 15 | 15 | 30 | 15 |
| **PP** | > 50 |  | 20 | 20 | 20 | 20 | 20 | 50 | 15 |
| **PS** | 30 | 30 |  | 15 | 15 | > 50 | 15 | > 50 | 15 |
| **PET** | 20 | 30 | 30 |  | 15 | 15 | 30 | 10 | 20 |
| **PVC** | 15 | 15 | 15 | > 50 |  | 10 | > 50 | 30 | 15 |
| **PA** | 20 | 20 | 50 | 30 | 30 |  | 30 | 15 | 15 |
| **PLA** | 30 | 30 | 30 | > 50 | 40 | 30 |  | > 50 | 20 |
| **PC** | 15 | 15 | 15 | 10 | 20 | 30 | 15 |  | 20 |
| **PU** | 10 | 10 | 10 | > 50 | 20 | 15 | > 50 | 50 |  |

### Polymer with mineral filler by infrared, SYNTHETIC

Every calcite, talc and quartz spectrum in the corpus is a reflection spectrum from one source. These limits hold for reflection and say nothing about ATR.

One spectrum, components not known:

| major \ minor | calcite | talc | quartz |
|---|---|---|---|
| **PE** | 30 | 40 | > 50 |
| **PS** | 20 | 40 | > 50 |
| **PET** | 50 | 40 | > 50 |
| **PVC** | 40 | > 50 | > 50 |

A series, both known:

| major \ minor | calcite | talc | quartz |
|---|---|---|---|
| **PE** | 10 | 20 | 50 |
| **PS** | 10 | 15 | > 50 |
| **PET** | 20 | 15 | > 50 |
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
| polymer pair | least squares, identity unknown | 80 of 128 | 30 % | 5 | 11 | 18 |
| polymer pair | least squares, pair known | 85 of 128 | 40 % | 11 | 11 | 13 |
| polymer pair | curve resolution (MCR-ALS), pair known | 116 of 128 | 15 % | 5 | 10 | 19 |
| polymer pair | matrix factorisation (NMF), pair known | 122 of 128 | 20 % | 7 | 9 | 19 |
| mineral filler | least squares, identity unknown | 7 of 12 | 40 % | 4 | 12 | 19 |
| mineral filler | least squares, pair known | 7 of 12 | 40 % | 10 | 11 | 12 |
| mineral filler | curve resolution (MCR-ALS), pair known | 7 of 12 | 15 % | 7 | 13 | 29 |
| mineral filler | matrix factorisation (NMF), pair known | 7 of 12 | 15 % | 7 | 11 | 29 |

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
| infrared | 3400 | 86 % (83 to 88) | 99 % | 15 % | 0 % |
| raman | 3000 | 90 % (87 to 94) | 97 % | 11 % | 0 % |
| reflectance | 1400 | 63 % (51 to 70) | 99 % | 60 % | 0 % |
| dsc | 2200 | 65 % (59 to 69) | 100 % | 79 % | 0 % |
| infrared + raman | 3400 | 94 % (91 to 96) | 99 % | 8 % | 2 % |
| infrared + reflectance | 3400 | 88 % (85 to 91) | 99 % | 16 % | 0 % |
| infrared + dsc | 3400 | 86 % (83 to 88) | 99 % | 17 % | 0 % |
| raman + reflectance | 3200 | 91 % (86 to 94) | 96 % | 13 % | 0 % |
| raman + dsc | 3200 | 94 % (91 to 97) | 97 % | 14 % | 0 % |
| reflectance + dsc | 2600 | 71 % (67 to 74) | 99 % | 72 % | 0 % |
| infrared + raman + reflectance | 3400 | 96 % (93 to 98) | 99 % | 7 % | 2 % |
| infrared + raman + dsc | 3400 | 94 % (92 to 96) | 99 % | 7 % | 1 % |
| infrared + reflectance + dsc | 3400 | 87 % (84 to 90) | 98 % | 16 % | 0 % |
| raman + reflectance + dsc | 3400 | 93 % (90 to 95) | 97 % | 15 % | 0 % |
| infrared + raman + reflectance + dsc | 3400 | 96 % (94 to 98) | 99 % | 7 % | 1 % |

### Several measurements, one of them odd

One measurement that contradicts the others used to turn the whole answer into CONFLICT, however many agreed. Now it is set aside when it is the only one that contradicts, at least two of the others put the same material first by themselves, and those others would give an answer without it. The tool then says which measurement it set aside and what that one points to. The test swaps one measurement for that of another material, as if a sample had been mixed up. **The swaps are SIMULATED, the spectra are measured.** The rule was chosen on the development sources, out of four versions of it.

| Sources | Measurements | Cases | Number | Named right / wrong, before | Named right / wrong, now | CONFLICT | No name | Odd one named, when the answer is right |
|---|---|---|---|---|---|---|---|---|
| development | 2 | all of one material | 5,040 | 64 % / 2 % | **64 %** / 2 % | 5 % | 29 % |  |
| development | 3 | all of one material | 3,720 | 76 % / 1 % | **82 %** / 1 % | 5 % | 12 % |  |
| development | 4 | all of one material | 1,440 | 82 % / 0 % | **94 %** / 0 % | 4 % | 2 % |  |
| development | 5 | all of one material | 240 | 85 % / 0 % | **98 %** / 0 % | 2 % | 0 % |  |
| development | 2 | one swapped (SIMULATED) | 5,040 | 21 % / 21 % | **21 %** / 21 % | 26 % | 32 % | 66 % |
| development | 3 | one swapped (SIMULATED) | 3,720 | 35 % / 11 % | **49 %** / 12 % | 25 % | 14 % | 75 % |
| development | 4 | one swapped (SIMULATED) | 1,440 | 45 % / 6 % | **71 %** / 7 % | 18 % | 3 % | 80 % |
| development | 5 | one swapped (SIMULATED) | 240 | 49 % / 1 % | **85 %** / 1 % | 14 % | 0 % | 82 % |
| held out | 2 | all of one material | 3,240 | 83 % / 1 % | **83 %** / 1 % | 0 % | 16 % |  |
| held out | 3 | all of one material | 1,560 | 94 % / 1 % | **94 %** / 1 % | 0 % | 5 % |  |
| held out | 4 | all of one material | 300 | 98 % / 1 % | **98 %** / 1 % | 0 % | 1 % |  |
| held out | 2 | one swapped (SIMULATED) | 3,240 | 26 % / 28 % | **26 %** / 28 % | 28 % | 18 % | 84 % |
| held out | 3 | one swapped (SIMULATED) | 1,560 | 40 % / 14 % | **63 %** / 14 % | 18 % | 5 % | 89 % |
| held out | 4 | one swapped (SIMULATED) | 300 | 42 % / 5 % | **80 %** / 6 % | 13 % | 2 % | 89 % |

- **Two measurements can't settle a contradiction.** With one of two swapped, the tool often still gives a name, because a weak technique rarely contradicts openly. A third measurement is what makes a mix-up visible.
- **Two against two stays a CONFLICT.**
- The last column counts the swapped technique as named when the tool lists it as pointing elsewhere or against the answer.
- Everything that isn't combined is held against the answer instead (`ident/together.py`): density, refractive index, elemental analysis, elements from EDS or XRF, DMA, evolved gas, ToF-SIMS, pyrolysis and EELS. The tool prints how many measurements back the answer and which speak against it, for example PVC without chlorine. That list never changes the answer, and it was checked in unit tests only.

What each channel adds to the other three:

| Channel added last | Gain, points (95 % interval) | Cases that have it |
|---|---|---|
| Infrared | +3.4 (+1.2 to +5.5) | 3400 |
| Raman | +9.9 (+6.9 to +12.7) | 3000 |
| Reflectance | +5.0 (+0.0 to +8.6) | 1400 |
| DSC | +0.7 (-0.4 to +2.5) | 2200 |

**Infrared with Raman is the pair that pays. Reflectance and DSC add almost nothing, so leave them out of the fusion when you have both spectra.** They stay in the tool for cases with nothing else. Its most common wrong names, all four together: ABS called PS (14 cases) and iron oxide called PE (12 cases). The nitrile check was not part of this table, and the ABS cases called PS are the ones it is meant for. Fusion was not tested on unfamiliar materials, so the warning above applies to it too.

Samples that really were measured by two or more methods, each predicted without its own source:

| Channels | Material | Samples | Fused best guess right | Each channel alone right | Answered | Answered and right | Conflict |
|---|---|---|---|---|---|---|---|
| dsc + tga | PE | 13 | 12 | dsc 12; tga 6 | 1 | 1 | 0 |
| dsc + tga | PLA | 7 | 7 | dsc 7; tga 6 | 4 | 4 | 0 |
| dsc + tga | PP | 4 | 1 | dsc 2; tga 1 | 0 | 0 | 0 |
| infrared + dsc | PE | 66 | 66 | infrared 66; dsc 60 | 66 | 66 | 0 |
| infrared + dsc + tga | PE | 1 | 1 | infrared 1; dsc 0; tga 1 | 1 | 1 | 0 |
| infrared + dsc + tga | PP | 4 | 4 | infrared 4; dsc 1; tga 3 | 4 | 4 | 0 |
| raman + dsc | PP | 9 | 9 | raman 9; dsc 9 | 9 | 9 | 0 |

This is the harder test, because real channels share a sample and so share its problems. With a spectrum present, all 80 samples are right, but 65 of those are one polyethylene study. **DSC with TGA and no spectrum is still not safe to answer from**: its best guess was right on 20 of 24, with DSC alone right on 21 and TGA alone on 13. Before the change to TGA on 2027-01-01 those were 20, 21 and 16: the new model reads the whole mass curve, and the polyethylene with fillers in this set now often looks like PET to it. With a limit of its own the pair would answer five of the 24, all rightly. That is too few to trust, so the tool gives no name on that pair and prints both opinions. In version 1 it answered all 24 and was wrong on 9. No real sample triggered CONFLICT, so that path is tested on assembled cases and in the unit tests only.

## What to measure next

When the tool can't name a sample, it now says which measurement would help most. For each one not taken yet it works out how often the right material would then come first, from the current ranking and from what that technique said about each candidate in laboratories it had not seen. Tested on held-out cases that one measurement had left open, with at least two others to choose from:

| Measured first | Cases / materials | Right one first now | After the advised measurement | After one picked at random | The tool's own estimate |
|---|---|---|---|---|---|
| DSC | 1,632 / 10 | 51 % | **93 %** | 90 % | 45 % |
| Infrared | 145 / 10 | 42 % | **89 %** | 77 % | 47 % |
| Raman | 280 / 9 | 48 % | **95 %** | 85 % | 64 % |
| Reflectance | 707 / 5 | 38 % | **93 %** | 86 % | 59 % |

- **The advice is worth following after an infrared or a Raman spectrum.** After DSC or near-infrared any spectrum helps about as much, and the advice was no better than taking either.
- The tool's own estimate is cautious: the right material came first more often than it said, in every row.
- These cases are assembled from different specimens, like those under "Fusion", and there are only 6 to 8 materials in each row.
- **Spectra beat simple numbers.** A density and a CHNS analysis of the same plastic, measured in other laboratories, were tried as the next step as well, where the tool expected them to help:

| Measured first | Then | Cases / materials | Right one first now | With the number |
|---|---|---|---|---|
| DSC | density | 1,249 / 9 | 43 % | **41 %** |
| Infrared | density | 98 / 8 | 55 % | **42 %** |
| Raman | density | 194 / 6 | 42 % | **80 %** |
| Reflectance | density | 477 / 4 | 49 % | **64 %** |
| DSC | CHNS | 204 / 2 | 82 % | **86 %** |
| Infrared | CHNS | 14 / 3 | 93 % | **100 %** |
| Raman | CHNS | 82 / 3 | 49 % | **66 %** |
| Reflectance | CHNS | 189 / 2 | 52 % | **64 %** |

  A density after infrared or DSC made the list worse, because most plastics have a density from only one or two laboratories here. So the tool doesn't suggest one, except for the grade of PE. It suggests CHNS after the best spectrum, which helped in every row, on 2 or 3 materials each. This choice was made after seeing the table, so it needs a fresh test.
- **Elements** (EDS or XRF) are suggested when a candidate must hold one that the others don't need, such as chlorine in PVC. That part follows from the formulas and was not tested on spectra.
- **Powder patterns, molecules and metals get a suggestion as well.** A powder pattern that names nothing asks for the elements and says which ones split the first five candidates. A mass spectrum or a proton NMR asks for carbon NMR, and carbon NMR for proton NMR, with the scores of measured pairs from above. A metal pattern asks for the composition.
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
- The mixture, older diffraction, EDS and pyrolysis sections were scored on version 3 and not repeated: versions 4 to 7 added little pure material to them, apart from powder diffraction, which has new tests.
- 80 held-out infrared records are labelled "PET or polyester" and count as an unfamiliar material. The tool calls most of them PET, so its rate of false names is overstated by about that much.
- The corpus labels cellulose acetate as cellulose, and one PS and PVC blend as PS. Both show up as "errors" in Raman.
- Search or model was chosen on dev sources, where the model looked slightly better. On the held-out sources the search leads in infrared, reflectance and TGA and the model in Raman and DSC. I have not switched, because choosing on the test set would spoil it.

Statistics and uncertainty handling followed Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026), *Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents*, [arXiv:2609.00065](https://doi.org/10.48550/arXiv.2609.00065).
