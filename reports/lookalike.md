# Lookalikes settled by an electron micrograph

**Three questions are in. Nanotubes, graphite or carbon black: 30 of 42 new images answered, all 30 right. Cotton or a bast fibre (flax, hemp, jute): 45 of 69 answered, 43 right. Halloysite or kaolinite: 25 of 38 answered, 24 right. Diatomite or synthetic silica stays out, by one image. The images were clear ones picked by hand, so expect less from your own.**

The micrograph is a tie-breaker. It is read only after another measurement has narrowed the sample to one of these groups, it changes nothing in the ranking, and it never names a material by itself. The main identifiers were not trained on images.

## Why an image

| Pair | What spectra leave open | What the image shows |
|---|---|---|
| cotton or bast | Our infrared model gives one name, cellulose, to cotton, flax, hemp, jute and viscose. The lignin bands of jute help, but flax reads much like cotton, and [a study of these fibres](https://doi.org/10.3390/heritage5040213) advises a microscope beside the infrared | cotton is [a twisted ribbon, flax has nodes](https://www.canada.ca/en/conservation-institute/services/conservation-preservation-publications/canadian-conservation-institute-notes/identification-natural-fibres.html) |
| halloysite or kaolinite | Same formula and same layers. Peak widths and the O-H bands can separate pure samples, but [prismatic halloysite has infrared bands like those of kaolinite](https://eprints.whiterose.ac.uk/110344/1/Hillier%20et-al-2016-as%20accepted%20with%20Figs%20for%20distribution-inc-J.pdf). We did not test how often our own spectra separate them | tubes or plates |

| nanotubes, graphite or carbon black | All are carbon. Raman says "carbon" and hints at the kind, but nanotubes, soot and ground graphite share the same two broad bands | threads, flakes or clusters of balls |

## How it works

Features come from a network trained on everyday photographs (ConvNeXt-tiny, ImageNet weights, not trained further). A small linear model per question, 43 kB for all three, turns them into one of the names or "neither". Below a probability of 0.70 the answer is "cannot say". The image is asked only when

- the spectra say cellulose and you add `--natural-fibre`, or
- a Raman spectrum shows the bands of elemental carbon and little else, no plastic is named, and no other element makes up 5 % or more, or
- powder diffraction names a kaolin clay, or the composition has aluminium and silicon in about equal numbers (0.7 to 1.3) and at most a tenth as much of anything else besides oxygen, hydrogen and carbon. These limits are our allowance and were not part of the trial.

## The trial

Open access figures (CC BY), one image per paper. The pass mark was written before anything was scored: at least 90 % of the answers right, a lower 95 % bound of 80 %, no class below 85 %, at least 60 % answered, and at most 10 % of unrelated images answered.

Round 1 held out whole laboratories among 211 images. Only the silica question passed. For round 2 one thing was changed: the models learned from all 211, and "neither" also from 200 images of fracture surfaces. They were then scored once on new papers.

| Question, round 2 | Answered | Right | Lower bound | Unrelated images answered | Added |
|---|---|---|---|---|---|
| cotton or bast fibre | 27 of 42 (64 %) | 27 | 88 % | 23 of 305 (8 %) | yes |
| halloysite or kaolinite | 25 of 38 (66 %) | 24 | 80.5 % | 27 of 305 (9 %) | yes, narrowly |
| diatomite or synthetic silica | 31 of 38 (82 %) | 30 | 84 % | 40 of 305 (13 %) | no |
| nanotubes, graphite or carbon black | 33 of 60 (55 %) | 33 | 90 % | 10 of 305 (3 %) | no |

One halloysite image turned out to be the same picture as one from round 1, printed in another paper. It was answered correctly and is not counted. Of the remaining test papers, 5 on clay and 12 on fibres share an institution with a round 1 paper.

Silica failed only on unrelated images, mostly starch and glass beads, which a composition would rule out. The pass mark was not changed after the fact.

### Round 3: the two left out, asked again

Starch and beads were the wrong opponents: any element analysis excludes them before the image is opened. The hard cases are other things made of the same elements, and those had not been tested. So round 3 fixed the scope first and then drew its wrong answers from inside it. All rules were written before the images were collected: the mark above, at most 15 % of the same-element others given a wrong name, and for carbon at least 50 % answered. Half of the papers on the others went into teaching, dealt at random, and the other half into the test. Scored once, on papers not used before.

| Question, round 3 | Answered | Right | Lower bound | Same-element others given a wrong name | Added |
|---|---|---|---|---|---|
| nanotubes, graphite or carbon black | 30 of 42 (71 %) | 30 | 89 % | 2 of 28: activated carbon, biochar, carbon fibre, graphene oxide | yes |
| diatomite or synthetic silica | 22 of 37 (59 %) | 22 | 85 % | 1 of 17: quartz, mesoporous silica, silica fibre | no, 60 % was needed |
| cotton or bast fibre, taught again with viscose | 19 of 27 (70 %) | 17 | 69 % | 2 of 5: viscose | no, the round 2 model stays |

- **Silica missed by one image, on how often it answers and not on how often it is right.** It made no mistake between the two names.
- **Carbon black and graphite rest on 6 answered images each.** Nanotubes make up 18 of the 30.
- **The fibre model in the tool, unchanged, on the same new images:** 18 of 27 answered, 16 right, and 6 of 10 viscose images misread. With round 2 that is 45 of 69 answered, 43 right, and 12 of 23 viscose images misread. No infrared band we tried separated viscose from cotton across laboratories. That is why the tool now asks you to say that the fibre is natural.

**Knowing that it is carbon.** The check looks for a broad band near 1345 cm-1 beside one near 1590, or a sharp one at 1580 with its overtone near 2700, and nothing else. Its limits were set on 6 spectra of one deposit and half of our Raman library. On 29 carbon spectra from six other open deposits it said carbon 29 times. In the other half of the library, 4,709 spectra, it said so 24 times: 8 are bone, ivory, lamp and vine black, which are carbon pigments, and 16 are plastics and others. A deposit whose Raman axis was off by about 45 cm-1 was refused, 27 of 27, so calibrate first. Sources on Zenodo, all open: 6458203, 14173026, 14760446, 17356964, 17565343, 21283859, 25010092 (CC BY 4.0) and 5001067 (CC0).

Every image, its source figure and its answer: [lookalike_trial.csv](../results/lookalike_trial.csv). The images are not in this repository.

## What it can't do

- **Viscose.** It is cellulose too, and about half of its images are called cotton or bast. `--natural-fibre` is your word that it is not viscose; the tool cannot check it.
- **Carbon in a plastic or rubber.** Filled and charred plastics show the same Raman bands. The carbon answer is meant for loose powder. Activated carbon, biochar, carbon fibre and graphene oxide are mostly met with "cannot say".
- Flax, hemp and jute are not told apart.
- Metakaolin, mixtures of the two clays and blended fabrics were not tested.
- Up to three rounds were scored, so a question that failed had another chance to pass. Kaolinite rests on 7 answered images.
- The image must show single particles or fibres. Magnification is not checked.

```
python -m ident.identify --ir fibre.txt --natural-fibre --sem fibre.png
python -m ident.identify --raman powder.txt --sem powder.png
python -m ident.identify --composition Al=21,Si=22,O=56 --sem clay.png
```
