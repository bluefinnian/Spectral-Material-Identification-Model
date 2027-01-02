# Educated guess for a material outside the library

When `python -m ident.identify` can't name a sample, it reasons from the chemistry and prints an educated guess, marked as one. It never turns into a name. `--no-guess` switches it off. It now covers every kind of material the corpus holds: the kind itself (infrared, Raman, TGA), single plastics (infrared, Raman), crystals (powder diffraction with the elements) and metals (the composition). It doesn't propose structures of small molecules. It is on the command line only.

Version 2, January 2, 2027. Settings were chosen on development data. The sets for kinds and alloys were put aside before the work began and scored once. **The plastics and crystal sets had already been scored once with version 1, so their new scores are a second look**; nothing was tuned on them.

## How it reasons

**Kind of material** ([ident/kind.py](../ident/kind.py)). 873 materials are sorted into 23 kinds, from silicate and cement to rubber and protein ([data/material_kinds.csv](../data/material_kinds.csv)). Half the answer is a regression on the whole curve, half the likeness to the closest curves of each kind. Given elements rule kinds in or out. It also lists the most similar materials on file.

**Plastics** ([ident/outside.py](../ident/outside.py)). For each of 134 plastics, described by their repeat unit, the reader predicts a spectrum from its structural pieces and compares it with the measured one, beside the chemical groups it reads and the known plastics it resembles. Elements, a CHNS analysis (`--chns`), density, and Tg and Tm from DSC narrow the list. Where no Tg is published it is predicted from 7,060 measured polymers (mean error 21 K).

**Crystals** ([ident/isotype.py](../ident/isotype.py)). Known structures of related compounds are taken, elements of the same column exchanged, and the calculated (SIMULATED) lines compared with the pattern. New: formulas whose charges don't balance lose, and with `--composition` the proportions of the elements count.

**Metals** ([ident/family.py](../ident/family.py)). When a composition fits no grade, the tool says what sort of alloy it is by the trade's definitions, for example "austenitic stainless steel", and lists the closest grades with what differs.

## Plastics: hidden under all their names, in laboratories the reader had not seen

| Clues (same 20 materials) | Right one first, before | now | In the first five, before | now | Family first, now |
|---|---|---|---|---|---|
| infrared | 8 % | 29 % | 49 % | 59 % | 52 % |
| Raman | 3 % | 16 % | 30 % | 47 % | 45 % |
| infrared and Raman | 13 % | 23 % | 49 % | 70 % | 58 % |
| infrared, Raman and elements | 29 % | **45 %** | 67 % | **93 %** | 71 % |
| the same with Tg and Tm | 50 % | **73 %** | 80 % | **98 %** | 88 % |

On the 62 development materials the last two rows went from 20 to 41 % and from 32 to 55 % first. With measured CHNS, 10 materials: infrared 28 to 63 %, Raman 22 to 76 % first. Measured density adds little: 36 to 42 % first with infrared and elements (13 materials). A family was stated for 33 % of the cases with infrared, Raman and elements, and was right in 92 % of those; with Tg and Tm 52 % and 98 %.

## Kinds: the material and the laboratory hidden

| Clues | Final materials | Right kind first | In the first three | Development, first | in three |
|---|---|---|---|---|---|
| infrared | 120 | 46 % | 67 % | 47 % | 66 % |
| Raman | 130 | 32 % | 57 % | 36 % | 56 % |
| TGA | 28 | 37 % | 78 % | 52 % | 82 % |
| infrared and Raman | 38 | 53 % | 77 % | 60 % | 79 % |
| infrared and TGA | 20 | 62 % | 81 % | 65 % | 85 % |

Plastics, silicates and oxides are read well from infrared (62 to 64 % first). **Rubbers, phosphates, carbides, sulfides, nitrates, borates and halides are mostly missed**: in the final test the first place was right for 0 to 33 % of them. Counting every kind alike instead of every material, infrared is right for 27 % and infrared with Raman for 36 %. A kind is called "probably" for 13 % of the infrared cases (82 % right) and 42 % with Raman added (79 % right). Elements were not part of this test, because for most minerals they would settle the kind by themselves.

## Metals: the grade hidden under all its names

| Instrument (SIMULATED readings within the published limits) | Final grades | Alloy family right | Sort right, where the grade's number tells it | Closest grade in the family |
|---|---|---|---|---|
| spark emission | 176 | 96 % | 90 % (55 grades) | 92 % |
| handheld XRF, no carbon | 176 | 93 % | 86 % (55 grades) | 91 % |

The weak spot is tool steel, called a low-alloy or stainless steel for a quarter to a third of its grades. Much of the family follows from the base element, so the sort is the harder test.

## Crystals: the substance taken out of the structure list in every form

| Patterns | Number | Right structure type first, before | now | now with amounts | In the first five, with amounts |
|---|---|---|---|---|---|
| new in corpus version 8 | 13 | 46 % | 54 % | 69 % | 77 % |
| minerals | 108 | 34 % | 38 % | 43 % | 57 % |
| development (opXRD) | 158 | 25 % | 26 % | 34 % | 46 % |

The amounts are ideal ones with 10 % random error added. A guess was called "likely" 1, 17 and 19 times with amounts, and was right 0, 12 and 16 times, so about one in four is wrong. For a third to a half of the patterns no related structure is on file, and no ranking can find those.

## What to keep in mind

- Elements in the plastics test come from the ideal formula, and Tg and Tm are published values. Fillers and additives will make real samples harder.
- Spectra of different techniques were paired by material, not by specimen.
- The final sets are small: 20 plastics and 13 crystals. One material moves the score by 5 to 8 points.
- Changed after the final test, both towards caution and without touching a ranking: a single technique without elements or DSC values no longer states a plastic's family (from infrared alone it was right 6 % of the time), and TGA alone no longer states a kind (right half the time). The `stated` columns of the final results still show the old rule.
- A plastic whose repeat unit isn't among the 134 can only be placed by family. Mixtures aren't covered.
- These final sets are now used up. The next score needs new materials.

## Repeat it

```
python -m ident.outside_test          # plastics, then `final`; `weights` fits the settings
python -m ident.kind dev              # kinds, then `final`
python -m ident.family                # metals, then `final`
python -m ident.isotype dev           # crystals, then `new` and `minerals`
python -m ident.outside_values        # the plastics' Tg, Tm, composition and density table
python -m ident.outside; python -m ident.kind build       # the two files the tool needs, three minutes
```

`models/outside.pkl` and `models/kinds.pkl` hold training spectra, so they aren't in the repository. Metals and crystals need neither. Scores are in `results/outside_*.csv`.
