# Metals and alloys: what the tool can name, 25 December 2026

Every score here is on measured data. The settings were chosen on 6 sources ("tuning"); the other 21 were scored once, afterwards. Rows per pattern: `results/metals_xrd.csv`; per source: `results/metals_xrd_by_source.csv`.

## Diffraction

| | patterns | sources | answered | main structure right | nothing wrong listed |
|---|---|---|---|---|---|
| Alloys and pure metals, not seen before | 65 | 20 | 54 | 53 | 51 |
| Metal films from opXRD, not seen before | 304 | 1 | 167 | 164 | 164 |
| Tuning sources | 89 | 6 | 85 | 85 | 83 |

"Structure" is fcc, bcc or hcp. The route the tool had before, a lookup of fixed cells, named 10 of the 65 even with the elements given: an alloy's cell isn't the pure metal's.

- **Family.** With the elements known (we used the nominal ones, as EDS or XRF would give them), the right alloy family was first in the list for 46 of 51 patterns not seen before. The misses: 3 patterns where a nitride layer outweighs the steel, and 2 with a doubtful label (below).
- **Without the elements** structure and cell leave several families open. Austenitic steel, nickel superalloy and mixed fcc alloys share cells of 3.57 to 3.62 A; aluminium, silver and gold share 4.03 to 4.09 A.
- **Cell size.** opXRD films: median 0.007 A from the published cell, 122 of 164 within 0.01 A. Noble-metal films, 47 of 103 answered: all within 1 % of the cell expected from their measured composition, median 0.1 %.
- **Two phases.** In 18Ni-300 steel (tuning source) the austenite that forms on ageing shows up in all 6 samples aged at 550 or 600 C. In nitrided rebar steel the nitride's fcc metal lattice was seen next to ferrite in 6 of 8 patterns.
- **Small amounts of compounds**, with elements given, searched in the SIMULATED library: Al2Cu and Al3Zr found in 6 of 8 Al-Cu castings (tuning source). On sources not seen before it is weak: silicon in AlSi10Mg missed in all 4, Fe4N named in 1 of 8. Treat it as a hint.
- It answers nothing for a quasicrystal alloy (5 of 5), which is right; with the elements given it called one of them bcc.

## Emission

One laboratory each, every specimen predicted from the others, so this describes a calibrated instrument.
- Glow discharge, 41 certified specimens: base metal right 41 of 41. Median error in wt %: aluminium alloys Si 0.31 (range 0 to 13.3), Cu 0.11, Mg 0.14, Fe 0.04; copper alloys Zn 0.82 (0 to 40), Sn 0.07, Pb 0.03.
- Laser sparks, 11 iron-cobalt samples in steps of 10 %: median error 1.0 and 1.1 wt % on two instruments.

## Grade

A grade needs the composition; diffraction can't tell 304 from 316. Our table has 40 grades. Only 4 of the 41 certified specimens fall inside one of them; the spectrum gave the right grade first for 3. Of the 37 that fit none, 4 got a grade anyway: brasses within a few per cent zinc of one. 

The fair test came last: 11 commercial alloys whose compositions another laboratory measured with up to four kinds of instrument (Seidel et al. 2021, Rodare record 957, CC BY 4.0). The table and the settings were fixed before the deposit was opened.

| | Measured compositions | Result |
|---|---|---|
| 5 alloys our table has (5083, 6082, 304, 4140, Zamak 5) | 17 | right grade first 14 times, always in the list; all 3 misses put 4130 ahead of 4140 |
| 6 alloys it lacks | 24 | no grade 10 times; a neighbour 14 times (1100 for Al 99.5, C36000 for CuZn39Pb3, C51000 for CuSn8) |

Only right grades came out at misfit 0, inside every limit. All neighbours had a misfit above 0, but so did 11 of the 17 answers for alloys in the table, so read a misfit above 0 as "this or something close". 4130 and 4140 differ mainly in carbon, which these instruments don't report. Every row is in `results/metals_grades.csv`; rerun with `python -m ident.grade_test <folder>`.

## XPS and Auger

Surveys not seen before: main metal found in 13 of 14 (4 sources; three of them are pure metals or a simple alloy from similar experiments), but 6 of 14 also got an element that isn't there, all small peaks. XPS sees the outer few nanometres: fresh Inconel 718 powder showed oxygen, carbon and niobium, and no nickel. It supports the other techniques and never names a grade. The Auger lines inside the survey give the X-ray source away: some 316L files that state aluminium radiation only make sense with magnesium radiation. No open set of Auger spectra of metals was found.

## Atomic absorption

No open spectra found, only concentrations. Those can go straight into `--composition`.

## Watch out

- Give the X-ray tube. For 7 sources it isn't stated and was read from the strongest line; see `agents/metals.py`.
- Heights are ignored because rolled, printed and cast metal has preferred orientation. Phase shares are peak-height shares, not weight per cent.
- Tetragonal martensite, omega phase and other structures outside fcc, bcc, hcp and B2 are not fitted.
- Two patterns that the corpus files as Au and Cu (`pmc_13176337`) both show a cell of 3.53 A, which is nickel. Probably a coating on nickel; the label needs a check.
- After the scores were known, one line was changed: solid hydrogen no longer appears among the compounds. No other setting was touched.
- The label of the duplex steel was corrected after scoring: its deposit names ferrite only, and we had first expected austenite as well.
