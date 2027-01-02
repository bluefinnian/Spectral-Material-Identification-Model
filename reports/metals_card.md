# Metals and alloys: what the tool can name, 25 December 2026

Every score here is on measured data unless it says SIMULATED or nominal. The settings were chosen on 6 sources ("tuning"); the other 21 were scored once, afterwards. Rows per pattern: `results/metals_xrd.csv`; per source: `results/metals_xrd_by_source.csv`.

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
- **Two more aluminium alloys**, supplied after this card was written and scored once with nothing changed: AA2024 chips and milled powder (5 patterns) and cast B319 with 0 to 1 % cerium (4). All 9 got the right structure without elements, and "aluminium alloy" first with the main elements given. They come from two deposits on Mendeley Data (10.17632/zx3nwcmd8h.1 and 10.17632/cvxgw3mm9w.1, both CC BY 4.0) and aren't in the table above.
  - The answer depends on how many elements you give. With iron and manganese added, as a real measurement of these alloys would show, one B319 pattern got no answer and two patterns (one AA2024, one B319) got metal phases that nothing supports.
  - Diffraction can't tell 2024 from B319 as metals: both are fcc with a cell near 4.05 A. B319's silicon can, but the search for compounds stays a hint: with the main elements it named silicon in 2 of the 4 B319 patterns and Al2Cu in 1, with the longer list silicon in 3 and Al2Cu in none. The strongest lines of Al2Cu can be read by eye in 3 (20.7 and 42.6 degrees). No cerium compound was named either.
- **Second search, 26 December**: 18 more deposits (89 patterns), among them the first 304L, H13 and 5140 steels, zinc alloys, an aluminium-lithium alloy and the high-entropy alloys CoCrFeNi and CoCrFeMnNi. Their labels were written first, then they were scored once with nothing changed.
  - 80 patterns have a known structure. The tool answered 72 without elements, and 66 of those were right. The right family came first in 37 of 38 patterns where it applies, elements given.
  - All 6 wrong answers are one alloy system from one laboratory: Cr-Nb-Ti-Zr, a bcc metal with a cubic Laves phase, called hcp. With the elements given, all 6 came out bcc. **An intermetallic with many lines can pass for hcp when the elements aren't known.**
  - 15 of the 72 are sieve sizes of one steel powder, and 10 are zinc samples of one laboratory. Count sources, not patterns. Four of the 18 deposits come from one university in Prague.
  - The other 9 patterns (Ti-15Mo held at 550 C, welds, films) have no settled structure and aren't counted.
- **Third search, 30 December**: 31 more deposits (240 patterns), 17 of them from the University of Cambridge archive. New here: titanium with niobium, tin, gold or cobalt, Ni-Ti-Nb, a copper-nickel-tin spring alloy, cobalt superalloys, chromium-molybdenum-silicon, magnesium-yttrium and gold-copper-nickel-palladium-platinum alloys. Labels were written first, then the patterns were scored once with nothing changed.
  - 167 patterns from 26 deposits have a known structure. The tool answered 154 without elements, and **all 154 had the right main structure** (102 of them are labelled by the source, 52 by us from the alloy's usual structure). Four also listed a phase nobody reports.
  - The right family is in the list for 146 of 160 patterns with the elements given, but first in only 93. Cobalt superalloys, repaired Inconel 718 and the AlCoCrCuFeNi alloys are listed behind a neighbouring family. The table has no family for chromium-rich Cr-Mo-Si, so five of seven of those, and the Cr-Mo ones, get none.
  - Many patterns of one laboratory look alike: 20 are one spring alloy at different ageing times and 19 one alloy measured from 42 to 52 degrees only. Count the 26 deposits. The Cambridge ones share a laboratory.
  - **First measured nickel-titanium martensite**: six Ni-Ti-Nb alloys cooled to -150 or -175 C. Without elements, five are called hcp and one bcc, which is wrong for monoclinic martensite: the tool has no such structure in that step. With the elements, four of the six are reported as holding martensite and two get nothing. The deposit doesn't state the phase of the cold patterns, so they aren't in the 167.
- **Seven sets downloaded from Mendeley Data, 30 December**: 27 patterns, treated the same way.
  - 12 have a known structure. The tool answered 10 and all 10 were right, with the right family in the list each time and first in all of them: magnesium-calcium, silicon steel, a nickel-aluminium bronze coating and 316L in five states of cold work. It also reported the bcc phase that the source found in 316L after 20 and 30 % rolling, but not the smaller amounts after 10 % or in the received steel. No answer for the cobalt implant alloy ISO 5832-7, whose lines are shifted.
  - **Tin was a gap, now closed.** A tin-silver solder was measured from 30 to 180 C and back. White tin is tetragonal, which the tool didn't know, so it called three of the five scans with solid tin hcp and gave no answer for two. Tin (bct) is now one of the structures it tries. All five read as tin, and the family is "tin or tin-based solder". This was built on these scans, so they are no test.
  - The test: two measured tin patterns of another laboratory (HKUST Guangzhou, in opXRD, CC BY 4.0), one pure tin and one solder on titanium. Before, the answers were hcp+bcc and hcp+fcc+bcc, both wrong. Now both read as tin.
  - In the four scans at 120 C and below on cooling, the strong lines are those of Ag3Sn, by our reading, whose atoms sit close to an hcp lattice. The tool says hcp and names that compound as the family. The solid tin in them shows no lines we could settle. The two hottest scans get no answer.
  - All 1,052 metal patterns were scored again: apart from the solder no answer changed, with or without the elements. One CuMg2 pattern now gets the solder compound as a possible family when the elements aren't known.
  - Cu-Al-Be shape-memory alloys got four different answers (hcp twice, bcc, none). The source doesn't say which phase they are.
- **Zirconium with 0 to 9 % gadolinium, 1 January 2027**: six patterns of one laboratory, the first zirconium alloys here, scored once with nothing changed. All six were named hcp, and the zirconium or hafnium family was the only one listed, with and without the elements. Gadolinium itself isn't seen. Each piece has its grains lined up (the 002 line is the highest).
- **Correction, 26 December: the Cr-Nb-Ti-Zr mix-up.** The six wrong answers above had a general cause. The search kept only its six best partial answers, and near copies of one hcp cell filled all six places, so bcc was never compared. It also accepted a pattern whose highest peak was more than 100 times higher than the hcp cell allows. Now every kind of structure keeps a place in the comparison, and such a mismatch costs an answer points. The lead an answer needs was lowered from 3.0 to 1.5 (log odds), because the rivals are now really counted.

| All patterns with a known structure, no elements given | patterns | answered before | right before | answered now | right now |
|---|---|---|---|---|---|
| Cr-Nb-Ti-Zr | 6 | 6 | 0 | 4 | 4 |
| opXRD films | 304 | 167 | 164 | 250 | 246 |
| Everything else | 287 | 232 | 224 | 242 | 234 |

  - **The new numbers aren't a test.** The fix was chosen on these same patterns. No readable measured pattern of a similar alloy was found that the tool hadn't seen: the closest (Zenodo 20382640, Nb-Ti-Zr-Cr-Mo) comes only as an Origin file. The scores elsewhere in this card are from before the fix, each taken once on unseen data. `results/metals_xrd.csv` has the new ones.
  - The other two Cr-Nb-Ti-Zr patterns now get no answer. With the elements given, all 6 are bcc, as before.
  - One new wrong answer appeared among the films and one in an Al-Mo-Nb-Ti-Zr alloy. Right family first, elements given: 200 of 219 answered, before 196 of 213.
- **AlCoCrFeNi with 0 to 5 % molybdenum, 26 December** (Rzeszow University of Technology, 6 patterns, labels written first, then scored once; the score below is the strict one). **The tool did not name this alloy without its elements.**
  - 5 patterns are counted as bcc, as the paper says. It named 3 of them, all as fcc aluminium, and none is counted as right. It abstained on the other 2. With the elements given, the molybdenum-free alloy came out bcc and high-entropy, 2 abstained, and 2 were still called aluminium.
  - From 2 % molybdenum on, the strong lines at 38.4 and 78.2 degrees fit aluminium metal. The sample holder is our guess; the paper doesn't mention one. So the tool read a metal that seems to be in the beam, but not the alloy. **A holder that shows through can hide the sample.**
  - The 1 % pattern has no line near 44.6 degrees, where bcc is strongest, so it doesn't match the paper's structure and isn't counted.
  - The first run counted the 3 aluminium answers as right, because aluminium was listed as also present. That was too kind, and the label was made stricter.
  - The same deposit has glow-discharge optical emission. The molybdenum signal rises in a straight line with the measured content: each alloy, predicted from the other five, comes out within 0.5 at % (typically 0.2). That holds for one instrument and one alloy, not in general.
- **Etched NiTi and a cobalt-iron-nickel coating, 26 December** (2 more deposits, 14 patterns, grazing incidence and an ordinary scan, scored once).
  - NiTi: 13 surfaces, 12 of them etched. Without elements the tool answered 9, all with the right cubic lattice, and added a second metal that isn't known to be there in 1. It abstained on 4 etched surfaces, where most peaks come from the etching products. With nickel and titanium given, it said B2 for 11 of 13 and abstained on 2. The cell came out near 3.01 A. The deposit doesn't name the structure, so B2 is our label.
  - At that first look the list of families had no entry for NiTi. It has one now (next point), and all 11 patterns answered with elements get it first. That is a repeat on patterns already seen, not a test.
  - The coating: it abstained. The copper plate underneath gives the strongest peak, more than ten times the other one.
- **Shape-memory alloys, 26 December.** A nickel-titanium family was added: B2, 2.995 to 3.035 A, from four measured cells in the Crystallography Open Database. It needs both nickel and titanium. The settings were fixed first, then tested once.
  - **Test: 4 sprayed NiTi coatings of a laboratory not used before** (Zenodo 21101822, Institute of Physics, Prague, CC BY 4.0). All 4 got the right lattice, and the shape-memory family first, both with and without the elements. The cells are within 0.003 A of the published ones. These are 4 coatings of one laboratory, so a small test. On coatings 3 and 4 an fcc metal was listed too, which the deposit doesn't name.
  - **Martensite.** With nickel and titanium given, the tool also looks for the cold form (martensite, B19') and the R phase, by comparing the pattern with the SIMULATED library. It finds them in SIMULATED patterns, made from that same library, so that only shows the code works. In the 4 coatings, which hold 8 to 16 wt % martensite beside austenite, it found it in none. No measured pattern of mostly martensite has been tested.
  - **Copper shape-memory alloys** (Cu-Al-Ni, Cu-Zn-Al) share their cubic form with beta brass, so that family is now called "beta brass or copper shape-memory alloy". Their martensite isn't recognised: the 8 Cu-Al-Ni patterns we hold are read as ordinary copper. Fe-Mn-Si shape-memory steels have the same lattice as other high-manganese steels.
- **Five more sources from RepOD, 26 December** (37 patterns, labels written first, scored once).
  - Two high-manganese steels (21Mn-4Al and 23Mn-1Al, Silesian University of Technology): both right, fcc, with the right family first. The deposit holds these patterns only as drawings, so the curves were read from the drawings' lines.
  - Low-carbon bainitic steel (Yazdani, Mendeley 7y2p3w6s5w, 4 patterns): no answer for all four. They cover only 42 to 53 degrees, which holds one ferrite line, and the tool wants more lines before it names a structure. Its first guess, given iron and carbon, was right each time: bcc, ferritic or martensitic steel. The 8 to 15 % austenite the source reports was not mentioned.
- **High-entropy CoCrFeMnNi coatings on copper and steel, 26 December** (Jarząbek and Włoczewski, Mendeley rbmxf6dg2w, CC BY 4.0, 9 patterns, labels written first, scored once). All 9 were named fcc, which is right by our labels: the files name no structure.
  - Bare copper and nickel-plated copper got the right family first.
  - **For the 6 coatings the right family, high-entropy, was in the list every time but never first**, even with the elements given. The cells (3.57 to 3.62 A) are shared by cobalt and nickel alloys and austenitic steels. The amounts of the elements are needed to tell them apart.
  - **The amounts came later, from the deposit's X-ray fluorescence spectra, and they speak against that label for the coating as a whole** (`python -m agents.xrf_metals`, `results/metals_xrf.csv`). The deposit holds spectra and plots but no table, so the amounts are our own estimate, without standards. On copper: about 55 atomic percent nickel and 10 to 12 each of chromium, manganese, iron and cobalt. On steel: about 79 nickel and 4 to 6 of each of the others. That fits CoCrFeMnNi powder held in plated nickel. After 12 h at 1120 C the steel sample reads as iron, nickel and chromium with almost no manganese.
  - Given the as-coated amounts, the tool drops the high-entropy family and lists nickel alloys only (a second look at patterns already scored, so not a new score). The scores above keep the label they were scored with. The spectra are matched to the patterns by substrate only, because their names give no sample number. The copper sample is near the 50 % nickel limit of the high-entropy rule.
  - One rough check: the bare steel reads 21 chromium, 67 iron, 7 nickel and 2 manganese, as an 18-8 stainless steel would within a few percent, though its grade isn't given.
  - In 009b copper's own lines sit beside the coating's (3.613 and about 3.60 A). The tool reported one fcc metal and put copper first. Two fcc metals with nearly the same cell are not told apart.
  - Cu2Mg and CuMg2 (3 patterns, Polish Academy of Sciences) are compounds, not simple metals, and the tool rightly gave no metal structure. With copper and magnesium given, the search for compounds put the right one first in all 3 and named it in 2.
  - 25 porous copper films on silicon, one laboratory: no answer for any. The wafer's line drowns the film. **A film on a wafer has to be measured with the wafer's line avoided.**
  - Palladium-osmium films (6): the tool found fcc with a cell of 4.08 A. That is gold, probably the electrode underneath, and not the film (3.87 to 3.89 A in helium). Not counted. The labels first counted this as right, because palladium is fcc too; that was changed.
  - Silver with 57 % titanium (1): read as silver, 4.086 A. The source names no phase, so it isn't counted.
- **Two phases.** In 18Ni-300 steel (tuning source) the austenite that forms on ageing shows up in all 6 samples aged at 550 or 600 C. In nitrided rebar steel the nitride's fcc metal lattice was seen next to ferrite in 6 of 8 patterns.
- **Small amounts of compounds**, with elements given, searched in the SIMULATED library: Al2Cu and Al3Zr found in 6 of 8 Al-Cu castings (tuning source). On sources not seen before it is weak: silicon in AlSi10Mg missed in all 4, Fe4N named in 1 of 8. Treat it as a hint.
- It answers nothing for a quasicrystal alloy (5 of 5), which is right; with the elements given it called one of them bcc.

## Emission

One laboratory each, every specimen predicted from the others, so this describes a calibrated instrument.
- Glow discharge, 41 certified specimens: base metal right 41 of 41. Median error in wt %: aluminium alloys Si 0.31 (range 0 to 13.3), Cu 0.11, Mg 0.14, Fe 0.04; copper alloys Zn 0.82 (0 to 40), Sn 0.07, Pb 0.03.
- Laser sparks, 11 iron-cobalt samples in steps of 10 %: median error 1.0 and 1.1 wt % on two instruments.

## Grade

A grade needs the composition; diffraction can't tell 304 from 316. The table has 218 grades with limits: carbon, alloy, stainless and tool steels, grey and ductile cast irons, aluminium, copper, nickel, cobalt, titanium, magnesium and zinc alloys, each with the sheet it comes from. Limits were read from those sheets through a page reader.

**Second source**: 153 of the 218 grades, 773 limits, were compared with another published table (`python -m agents.alloys_check`, `data/alloys_check.csv`). 705 matched. Two were misreadings and are fixed: titanium in Inconel X-750 (2.75, not 3.75) and manganese in tool steel M2 (0.40, not 0.88). The other differences are small ones between editions or makers, such as nickel in 304 up to 12 or 10.5, and one error in the second table (manganese of 1117). Duplex 2205, magnesium AZ61A and AZ80A and Waspaloy now have published limits instead of widened nominal figures. The other 65 grades have one source only; among them are the cast irons, most cobalt alloys, the cast bronzes and nickel silvers, and the die casting aluminium alloys.

**Cast irons**: 9 of the 218. Most cast iron standards set strength and leave the composition open, so only 60-40-18 ductile iron and eight nickel-rich ones have limits here. Dura-Bar G2 (grey) and GJV 400 and 450 (compacted) are in the file without limits and are never proposed. Composition can't tell grey, ductile and compacted iron apart, and the answer says so. The molybdenum of Ni-Resist D-2 and D-3 is read as optional, which is our reading. No measured cast iron was used to test this.

The tool gives one of three answers:

- **fits**: inside the limits, give or take the measuring error. All grades that fit are listed, because many overlap.
- **close to**: the nearest grade, but the sample is outside its limits. Not a name.
- **no answer**: nothing in the table is near.

**Measured by another laboratory**: 11 commercial alloys on up to four kinds of instrument, 41 compositions (Seidel et al. 2021, Rodare record 957, CC BY 4.0).

| Table | Alloys in it | Right grade among those that fit | Right, but only "close to" | Wrong | Alloys not in it |
|---|---|---|---|---|---|
| first 40 grades, old ranking; an unseen test | 5 | right grade ranked first 14 of 17, always listed | | | 24 compositions: 10 without an answer, 14 given a neighbour |
| 209 grades with the three answers; not an unseen test | 10 | 29 of 37 (the only one that fits: 14) | 4 | 4 | 45NiCrMo16, 4 compositions: none said to fit |

The second row is not a fair test: the residuals steel may hold and the three answers were set after the first row was known, and the added grades include those these alloys needed. Three of the four wrong answers come from the portable X-ray instrument (in 5083, for example, it read 6.2 % magnesium where the others read 4.1 to 5.0); the fourth puts 4130 before 4140. Rows: `results/metals_grades.csv`; rerun with `python -m ident.grade_test <folder>`.

**SIMULATED** compositions, 40 per grade, drawn inside the limits with 5 % error and without carbon: the right grade is among those that fit in 98 %, and is the only one in 59 %. With the grade taken out of the table, the tool wrongly says that another one fits in 39 %. These are mostly twins such as 304 and 303 or 6082 and 6351, so "fits" means "this or a near twin that may not be in the table".

**Russian steel names**: 175 names with nominal compositions (Korotaev 2022, 10.17632/mfhvdv4b8z.1, CC BY 4.0). Nothing in it is measured, so this tests the table only. For 18 names we entered the usual western counterpart ourselves. The right grade came first for 15, and 20X23N18 was "close to" 310S. Two were called 321: 08X18N10 (304), which the data set lists with 0.5 % titanium, and 17X18N9 (301), also listed with titanium. Of the other 157 names, 100 got no answer, 32 "close to" and 25 "fits"; most of the 25 are relatives of 304, 316, 321, 410 and 420. Rows: `results/steel_names.csv`; rerun with `python -m ident.steel_names <file>`.

**Glow discharge** specimens (41, one laboratory): the certificate fits a grade for 13, and the spectrum gave one of those first for 8. Of the 28 that fit none, 7 were said to fit one anyway.

4130 and 4140 differ mainly in carbon, which X-ray instruments don't report; the tool says so when carbon is missing.

### Naming the exact grade, January 2027

**More grades.** `python -m agents.more_grades` adds three published lists to the 218 hand-checked grades: 547 steels, nickel alloys and titanium grades from [Laxcon Steels' grade reference](https://www.laxconsteels.com/grades/data/) (CC BY 4.0, `data/alloys_steel.csv`), the Aluminum Association's wrought alloys and the Copper Development Association's alloys. Without repeats that makes 2,064. The aluminium and copper lists are copyrighted and we found no terms for reuse, so they aren't in this repo; without them the table holds 693 grades. Read by machine and compared with the 89 aluminium and copper grades that had been entered by hand, 513 limits agree and none differs; the other 12 belong to two steels that share their number with an aluminium alloy.

**Instrument files.** `python -m ident.assay FILE --instrument "handheld XRF"` reads result tables of handheld XRF and LIBS, laboratory XRF, spark emission printouts and EDS quantification tables. Tried on real exports of a handheld and a laboratory XRF instrument; the EDS and spark layouts only on examples we wrote. Each kind of instrument has its own error and its own blind spots (`ident/assay.py`). The errors of EDS and ICP are assumptions. A value for an element the instrument can't see, such as carbon typed beside a handheld XRF reading, gets the error of spark emission. Carbon and oxygen in an EDS table count as not measured, because they are mostly surface dirt; this was tried on one written example, not on measured EDS files.

**Ranking.** `ident.grade.rank` lists every grade that fits, likeliest first, and names the element whose measurement would narrow the list most, such as carbon for 4130 against 4140. Everyday grades count ten times. If nothing fits, it lists the nearest grades and the element that is out.

| Test | Samples | Right grade first | In the first three | Listed | Nothing fits |
|---|---|---|---|---|---|
| Steels from open papers ([Taniushkina et al. 2026](https://doi.org/10.5281/zenodo.24231683), CC BY 4.0), first look | 35 | 18 | 21 | 22 | 8 |
| the same, after the allowance for residuals was changed to EN 10020 | 35 | 20 | 23 | 25 | 6 |
| the same without carbon, nitrogen and boron | 35 | 20 | 25 | 30 | 4 |
| Commercial alloys on four kinds of instrument (seen before, and used to set the errors) | 37 | 22 | 30 | 35 | |

Only the first row is an unseen test. Several of the steels that fit nothing are outside their own sheet in the paper: a 2507 with 0.8 % tungsten, a 34CrNiMo6 with 0.345 % carbon read against 4340. 45NiCrMo16, which is in no table, is given a neighbour such as EN 39 B on all four instruments, because carbon wasn't used: "fits" means this grade or a near twin.

### More from diffraction

**Phase amounts** (`ident/amounts.py`): volume per cent of fcc, bcc and hcp phases by direct comparison of line areas, as in ASTM E975. On four bainitic steels (Yazdani, Mendeley 7y2p3w6s5w, CC BY 4.0), where the authors give 15, 12, 10 and 8 % austenite, it gave 15, 12, 12 and 13 %, each time with the authors' figure inside its range. That is one laboratory and one kind of steel. Mixtures of other metals were only checked on a simulated pattern.

**Dissolved metal from the cell** (`ident/solute.py`): for two known metals in one phase, a rough share of the second. On the database's own two-metal cells, each left out in turn, it answers 188 of 503; half are within 3 at %, one in ten is off by more than 11, and the range holds the truth in 84 %. It is a hint, not an analysis.

### Phases that are no simple metal structure, January 2027

Most metals are built like one of three simple crystals: fcc, bcc or hcp. Some parts aren't. Steel hardened with much carbon is bcc stretched in one direction (martensite). Titanium alloys can turn into an orthorhombic martensite when quenched, or grow omega, a brittle phase inside the cubic one. Other alloys are mostly one compound, such as titanium aluminide or sigma. `ident/special.py` looks for these **when the elements are given**, and the result lists them under `special`. If a compound or a martensite is the main phase, the structure answer is withdrawn with the reason, instead of naming the nearest simple structure.

**Data for it.** A fourth search (`agents/metals_phases.py`) added 213 patterns from 24 deposits: 21 from the University of Cambridge archive and 3 from Zenodo (Cambridge again, Charles University in Prague, CNRS in Thiais). They hold titanium-niobium alloys with omega or orthorhombic martensite, high-entropy alloys with sigma, a chromium-tantalum Laves alloy, refractory and nickel superalloys with ordered phases, Ta-Ti-V-W alloys and hydrogen storage alloys built on TiFe. Eight sets don't state the wavelength; it was set from the first line of the main phase, so their cell sizes prove nothing.

**Before anything was taught**, the tool as it was answered 117 of the 132 labelled patterns in the first 21 sets (elements given) and 116 had the right main structure. The wrong one is mostly sigma and was called hcp with fcc. It named none of the special phases. The last three sets were scored once with the new code: 37 of 38 right, and one answer withdrawn by mistake (TiFe beside TiFe2), fixed since.

| Phase | Tuned on | Not seen before, scored once |
|---|---|---|
| Orthorhombic titanium martensite | found in the fast-quenched Ti-24Nb and Ti-24Nb-4Zr-8Sn | Ti-Nb-O alloys: 4 found. Of the six whose authors call them martensite alone, 3 found; one is read as hcp and two show omega lines instead. No false call on the two cubic ones |
| Omega | Ti-18Nb, Ti-24Nb | Ti-Nb-Zr aged to grow omega: 4 of 20, three of them after 100 h; Ti-15Mo: 3 of 4, both aged at 550 C among them. No call in about 46 other titanium alloy patterns |
| Compounds | sigma in CrMnFeCo (3 of 3), TaCr2 (2 of 2) | Cu2Mg and CuMg2 (3 of 3). Missed: Cr2Zr beside bcc, magnesium-platinum compounds, small amounts of sigma |
| Tetragonal martensite of steel | SIMULATED patterns only | no open measured pattern with split lines was found. No false call on the steels tried |

**False calls.** All 561 older and new alloy patterns with known elements were run again. The first version withdrew 21 good answers, because ordered iron-nickel and iron nitride have the lines of plain fcc: duplex and maraging steels and mixed fcc and bcc alloys were "mostly Fe2Ni2". That was fixed by giving a compound no credit for lines that a cubic phase in the fit already explains. After the fix all 21 are back and no right answer of the earlier runs changed. Two compound calls remain that nothing confirms, both on patterns without an answer anyway: AlCu4 in an Al-Cu-Fe quasicrystal and sigma in one high-entropy film. The cold Ni-Ti-Nb alloy that was called hcp with bcc now gets its monoclinic martensite by name.

**Seven more sets, 2 January 2027** (25 patterns from Mendeley Data, for corpus version 9): cobalt-nickel and CrCoNi superalloys, printed 316L, an aluminium alloy with quasicrystals, hydrogen-charged zirconium, a refractory superalloy from a second laboratory, and four titanium carbonitride cutting tools. Scored once without elements: 16 of the 21 alloy patterns answered, 16 with the right main structure; the four zirconium patterns and one superalloy got no answer. With the elements, two superalloys were withdrawn as "mostly Co3W". Co3W is real there (the authors report a phase of this type, D019 chi), but it is the smaller part. Since then the larger cubic metal keeps the answer and the compound is listed beside it. The cutting tools are **called fcc, with a cell near 4.31 A, although they are a ceramic**: titanium carbonitride has the lines of fcc. Two of these sets are CC BY-NC 3.0 and used for training only.

**Limits.** The compound library is SIMULATED from known crystal structures. Ordered versions of fcc, hcp and bcc (Ni3Al, Ti3Al, TiFe) keep the lines of the simple structure, so the answer stays the simple one. The sigma entry is an iron-chromium crystal: it says "sigma", not the exact metals. Omega in small amounts is missed more often than found, so no mention of omega doesn't mean there is none. The carbon content from the stretch of martensite uses c/a = 1 + 0.045 x wt % and is unchecked on real steel.

## XPS and Auger

Surveys not seen before: main metal found in 13 of 14 (4 sources; three of them are pure metals or a simple alloy from similar experiments), but 6 of 14 also got an element that isn't there, all small peaks. XPS sees the outer few nanometres: fresh Inconel 718 powder showed oxygen, carbon and niobium, and no nickel. It supports the other techniques and never names a grade. The Auger lines inside the survey give the X-ray source away: some 316L files that state aluminium radiation only make sense with magnesium radiation. No open set of Auger spectra of metals was found, also not on 30 December. Since then 38 scans of printed and cast Ti-Nb-Ta-Sn were added; they are not scored. Six surveys of zirconium-gadolinium, 1 January 2027, looked at once: zirconium found in all six, gadolinium in none of the five that hold it (1 to 9 %), and a small false metal in four.

## Atomic absorption

No open spectra found, only concentrations. Those can go straight into `--composition`.

## Watch out

- Give the X-ray tube. For 7 sources it isn't stated and was read from the strongest line; see `agents/metals.py`.
- Heights are ignored because rolled, printed and cast metal has preferred orientation. Phase shares are peak-height shares, not weight per cent.
- Martensite, omega and compounds are looked for only when the elements are given. Without them, such a metal may be called by the nearest simple structure.
- Two patterns that the corpus files as Au and Cu (`pmc_13176337`) both show a cell of 3.53 A, which is nickel. Probably a coating on nickel; the label needs a check.
- After the scores were known, one line was changed: solid hydrogen no longer appears among the compounds. No other setting was touched.
- The label of the duplex steel was corrected after scoring: its deposit names ferrite only, and we had first expected austenite as well.
