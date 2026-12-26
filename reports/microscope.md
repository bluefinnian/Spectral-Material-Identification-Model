# What comes with an electron microscope: EDS, EBSD and Auger

**EDS and EBSD are worth having beside a powder pattern. With the right elements the tool names 93 of 201 measured patterns and 89 are right. With the crystal system from EBSD as well, 93 are named and 92 are right. A wrong crystal system stops the name instead of changing it.** The patterns are measured, but the EDS and EBSD answers in this test are SIMULATED from each mineral's formula, because no open set has all three for the same sample.

| Technique | What it gives here | What it does not do |
|---|---|---|
| EDS, `--eds spot.msa` | the elements, passed on to powder diffraction, EBSD and the image questions | name an alloy grade or a plastic; judge C, N, O and lighter |
| EBSD, `--ebsd map.ctf` or `--ebsd cubic` | the crystal system, which chooses between phases that fit about equally well | name a phase; overrule the pattern |
| Auger | nothing of its own. Its elements can be typed with `--elements` | we found no open Auger spectra to build or test a reader on. It sees only the outer few nanometres |
| Image, `--sem` | settles three groups of lookalikes, see [lookalike.md](lookalike.md) | anything else |

## Scores on 201 measured powder patterns

| Given beside the pattern | Right one first | In the first ten | Named | Right when named |
|---|---|---|---|---|
| crystal system only | 105 | 140 | 0 | 0 |
| exact elements | 138 | 165 | 93 | 89 |
| exact elements and crystal system | 139 | 165 | 93 | 92 |
| exact elements and a wrong crystal system | 138 | 164 | 2 | 1 |
| only the elements EDS can see | 130 | 158 | 86 | 82 |
| the same and crystal system | 131 | 158 | 86 | 85 |
| EDS elements with errors | 101 | 127 | 61 | 56 |
| the same and crystal system | 102 | 127 | 56 | 56 |

- **The gain from EBSD is in trust more than in reach.** It removes wrong names and hardly adds new ones.
- **Agreement can also cost a name.** Twice a right name was withheld, for BiVO4 and lithium carbonate. The test used the commonest crystal form of each compound, and the pattern fits another one.
- "With errors" misses 8.5 % of the elements and adds a false one to 21 % of the samples, about what our finder does (below). That costs a third of the names, so check the elements by eye.
- The limits of the search were not changed for this test. The patterns were scored before, see [ident_card.md](ident_card.md).

Without a pattern, EDS and EBSD together give a shortlist only. For the 146 minerals in this test the library of 77,934 structures holds a median of 24 phases with exactly the right elements, and 7 with the crystal system too. With the light elements unknown, as after EDS, it is 77 and 17.

## How EDS is read

The file is `.msa` (EMSA) or two columns, energy and counts. The finder is the old one, `agents/eds.py`. What is new is that its result is split in two:

- **sure**: at least 5 % by weight, a main peak with at least 0.5 % of all counts, and not within 70 eV of a stronger element's line. A phase must hold all of these.
- **perhaps**: the rest, and the light elements. A phase may hold these.
- **not judged**: metals whose usable lines need more voltage than the beam had. At 5 kV these are titanium to copper and barium, at 10 kV nickel and copper, at 15 kV and above none. A phase may hold these too, and the output names them.

Rare earths, Hf, Re, Ru, Ir, Rb, Cs, I, Tl, Th and U are not looked for at any voltage. The output says so. Give `--elements` if one of them may be there. Before low voltage was handled, a phase with an element that the beam could not show was ruled out: 96 of the 224 test materials below, among them every iron and copper compound. Now none is.

On 224 measured NIST spectra (one per material, detector and voltage, nearly all 5 kV) 83 % of the elements that have a usable line are among the sure ones, and 93 % are sure or perhaps. A false sure element turns up in 6 % of the spectra. The 5 % and 70 eV limits were chosen on these same spectra, so they flatter it a little.

An element is sure only if its main peak also holds 0.5 % of all counts. That limit was set on the 104 spectra of one microscope, where false elements fell from 21 spectra to 9. On the 120 spectra of the other microscope, looked at afterwards, they fell from 20 to 9. The price is that 3 % of the elements move from sure to perhaps.

Below 10 kV zinc and sodium share one peak. If sodium would fill it three times over, zinc is only "perhaps". This removed the five sodium minerals that were read as zinc, and two spectra of zinc sulfide lost their "sure". The limit was chosen after seeing these seven, so it is not an independent score. What is left is mostly tantalum read in silicon compounds, again at 5 kV.

Three spectra of molybdenum from another laboratory gave molybdenum and iron. Iron's peaks are really there, probably from the holder. If you give `--elements` as well, yours are used.

EDS does not judge oxygen, so iron alone may be rust. The tool therefore doesn't switch to its metals route on EDS alone: add `--metal`.

## How EBSD is read

A Channel text file (`.ctf`) lists the phases the operator chose beforehand and gives one of them to each point. So the names in it are a guess made before measuring. The tool prints them as that and uses only the crystal system. Phases under 5 % of the indexed points are left out. Other software: type the crystal system or the space group number. Tried on one real map, an amphibole with quartz ([Zenodo 17478083](https://zenodo.org/records/17478083), CC BY 4.0). Raw diffraction patterns (Kikuchi) are not read.

## Many measurements at once

- Infrared, Raman, reflectance, DSC and TGA still make the ranking alone. EDS, EBSD and the image are kept out of it, so they cannot push a plastic up or down: the same cotton spectrum with and without all three gives the same answer and the same probabilities.
- Where they do act, on powder diffraction and on the image questions, agreement narrows the list. A contradiction is printed and nothing is named.

```
python -m ident.identify --powder pattern.xy --eds spot.msa --ebsd map.ctf
python -m ident.identify --eds spot.msa --ebsd tetragonal
python -m ident.microscope_score          # both tables of this page, about 3 minutes on 4 cores
```
