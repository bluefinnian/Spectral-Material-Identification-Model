# Educated guess for a material outside the library

When `python -m ident.identify` can't name a sample, it now reasons from the chemistry and prints an educated guess, marked as one. It never turns into a name. `--no-guess` switches it off. It covers plastics (infrared, Raman) and crystals (powder diffraction). It doesn't propose structures of small molecules. It is on the command line only.

## How it reasons

**Plastics.** Infrared and Raman spectra are read for chemical groups (C=O, benzene ring, N-H and others) and for which known plastics they resemble. That is compared with 134 plastics described by their repeat unit ([data/plastics_chemistry.csv](../data/plastics_chemistry.csv)), many with no spectrum on file. Elements, and the glass transition and melting point from DSC, narrow the list further. A family such as "polyamide" is stated from 80 % probability, and never from Raman alone.

**Crystals.** This needs the elements. Known structures of related compounds are taken, elements of the same column are exchanged, the cell may stretch by up to 5 %, and the calculated (SIMULATED) lines are compared with the pattern. HfO2, for example, is found as "like ZrO2".

## Plastics: hidden under all their names, in laboratories the reader had not seen

Settings were chosen on development laboratories. The held-out laboratories were scored once. Every material counts the same.

| Clues (same 20 materials) | Right one first | In the first five | Family first |
|---|---|---|---|
| elements alone | 5 % | 25 % | 25 % |
| Raman | 3 % | 30 % | 29 % |
| infrared | 8 % | 49 % | 48 % |
| infrared and Raman | 13 % | 49 % | 51 % |
| infrared, Raman and elements | 29 % | 67 % | 61 % |
| the same with Tg and Tm | 50 % | 80 % | 72 % |

With infrared, Raman and elements a family was stated for 25 % of the cases and was right in 95 % of those; with Tg and Tm as well, 45 % and 93 %. On the 62 development materials the last two rows were 20, 59 and 58 %, and 32, 70 and 62 %. All 45 infrared materials: 7 % first, 33 % in five; with elements 20 and 60 %.

## Crystals: the substance taken out of the structure list in every form

| Patterns | Number | Right structure type first | In the first five | Crystal system right | Plain search, first |
|---|---|---|---|---|---|
| new in corpus version 8, looked at once | 13 | 46 % | 69 % | 62 % | 0 % |
| minerals | 108 | 34 % | 55 % | 51 % | 6 % |
| development (opXRD) | 158 | 25 % | 37 % | 52 % | 1 % |

A guess was called "likely" 1, 19 and 18 times, and was right 0, 13 and 12 times. So even "likely" is wrong about one time in three. The one among the new materials was NaTaO3, a distorted perovskite placed fourth.

## What to keep in mind

- The elements in the plastics test come from the ideal formula, not from a measurement. Fillers and additives will make real samples harder.
- Tg and Tm are published values standing in for a DSC run of the same sample.
- Spectra of different techniques were paired by material, not by specimen.
- The final sets are small: 20 plastics and 13 crystals. One material moves the score by 5 to 8 points.
- Of 17 materials set aside for the crystal test ([data/outside_final.csv](../data/outside_final.csv)), 4 had no pattern or comparison structure to score.
- Raman alone may no longer state a family. This was changed after the final test, where such statements were right only half the time; it makes the tool more cautious and changes none of the rankings above.
- A plastic whose repeat unit isn't among the 134 can only be placed by family. Mixtures aren't covered.

## Repeat it

```
python -m ident.outside_test dev      # plastics, then `final`
python -m ident.isotype dev           # crystals, then `new` and `minerals`
python -m ident.outside               # builds models/outside.pkl, which the tool needs for plastics (two to three minutes)
```

`models/outside.pkl` holds training spectra, so it isn't in the repository. Scores are in `results/outside_*.csv`.
