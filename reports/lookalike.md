# Two lookalikes settled by an electron micrograph

**Cotton or a bast fibre (flax, hemp, jute): 27 of 42 new images answered, all 27 right. Halloysite or kaolinite: 25 of 38 answered, 24 right. Two other questions were tried and left out. The images were clear ones picked by hand, so expect less from your own.**

The micrograph is a tie-breaker. It is read only after another measurement has narrowed the sample to one of these two pairs, it changes nothing in the ranking, and it never names a material by itself. The main identifiers were not trained on images.

## Why an image

| Pair | What spectra leave open | What the image shows |
|---|---|---|
| cotton or bast | Our infrared model gives one name, cellulose, to cotton, flax, hemp, jute and viscose. The lignin bands of jute help, but flax reads much like cotton, and [a study of these fibres](https://doi.org/10.3390/heritage5040213) advises a microscope beside the infrared | cotton is [a twisted ribbon, flax has nodes](https://www.canada.ca/en/conservation-institute/services/conservation-preservation-publications/canadian-conservation-institute-notes/identification-natural-fibres.html) |
| halloysite or kaolinite | Same formula and same layers. Peak widths and the O-H bands can separate pure samples, but [prismatic halloysite has infrared bands like those of kaolinite](https://eprints.whiterose.ac.uk/110344/1/Hillier%20et-al-2016-as%20accepted%20with%20Figs%20for%20distribution-inc-J.pdf). We did not test how often our own spectra separate them | tubes or plates |

## How it works

Features come from a network trained on everyday photographs (ConvNeXt-tiny, ImageNet weights, not trained further). A small linear model per pair, 24 kB for both, turns them into one name, the other, or "neither". Below a probability of 0.70 the answer is "cannot say". The image is asked only when

- the spectra say cellulose, or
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

Silica failed only on unrelated images, mostly starch and glass beads, which a composition would rule out. The pass mark was not changed after the fact. Every image, its source figure and its answer: [lookalike_trial.csv](../results/lookalike_trial.csv). The images are not in this repository.

## What it can't do

- **Viscose.** It is cellulose too, so it gets past the first step, and 6 of 13 images of it were wrongly called cotton or bast. Rule it out first.
- Flax, hemp and jute are not told apart.
- Metakaolin, mixtures of the two clays and blended fabrics were not tested.
- Two rounds were scored, so the second pass mark had a second chance to be met. Kaolinite rests on 7 answered images.
- The image must show single particles or fibres. Magnification is not checked.

```
python -m ident.identify --ir fibre.txt --sem fibre.png
python -m ident.identify --composition Al=21,Si=22,O=56 --sem clay.png
```
