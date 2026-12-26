# Grey or ductile cast iron, from an image

**An optical image of the polished metal told grey from ductile iron in 51 of 51 cases, from 22 papers and 18 laboratories. These were clean images picked by hand, so expect less from your own. It can't tell compacted iron from grey, and it can't tell whether the sample is cast iron at all.**

The other images the tool reads are electron micrographs of two lookalike pairs: [lookalike.md](lookalike.md). The two irons hold nearly the same elements (Fe-3.2C-2.5Si, and in ductile iron [0.05 % magnesium](https://www.phase-trans.msm.cam.ac.uk/2001/adi/cast.iron.html) besides), and what differs is the shape of the graphite. That spectra miss this is taken from those compositions. It was not tested, because the corpus holds no cast iron.

## How it works

There is no trained model. Dark particles are cut out, and N is the share of the graphite area in particles with a roundness of at least 0.6.

| N | Answer |
|---|---|
| 50 % or more | ductile |
| 20 % or less | not ductile: grey or compacted |
| between | cannot say |

These limits were written down before any image was measured, and the trial was run once.

## The trial

| Stated in the paper | Images / papers / laboratories | N | Ductile | Not ductile | Cannot say |
|---|---|---|---|---|---|
| Ductile | 28 / 15 / 12 | 54 to 99 % | 28 | 0 | 0 |
| Grey | 23 / 9 / 8 | 0 to 10 % | 0 | 23 | 0 |
| Compacted | 4 / 4 / 4 | 1 to 32 % | 0 | 2 | 2 |

Every image, its source figure, crop and licence: [graphite_trial.csv](../results/graphite_trial.csv). The images are not in this repository. Two papers show both grey and ductile iron, and two laboratories supplied both, so the rows add up to more than the totals.

## What it does to the grades

`--composition` lists the cast iron grades that fit. With an image that says "not ductile" the ductile grades are taken off that list, and with "ductile" the grey ones. The output names the grades it took away. If none is left, the answer is "no answer": the image rules grades out and never puts another one forward. "Cannot say" changes nothing. An etched ductile iron can read as "not ductile" (see below), and then the right grade is dropped, so use an unetched section.

## What it can't do

- **Etched samples.** Of 13 crops from etched images, 7 were in line with the paper, 2 ductile irons came out as "not ductile", and 4 got no answer. Use an unetched section.
- **Anything that isn't cast iron.** Of 200 images of fracture surfaces measured without a composition, 120 came out as "not ductile" and 80 got no answer. So the tool asks for a composition that is mostly iron, and refuses if carbon is given and lies outside 2 to 5 %.
- **Rough images.** The trial images were chosen for being clean, polished and unetched. Several come from the same paper.
- Scale bars and labels count as dark particles. Crop them off.

The limits on carbon, on the number of particles (at least 10) and on the dark share of the image (2 to 25 %) are our own and were added after the trial. All 55 trial answers stayed the same with the last two.

```
python -m ident.identify --graphite-image polished.png --composition Fe=93.6,C=3.5,Si=2.5
```
