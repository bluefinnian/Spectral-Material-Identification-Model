# Material identification

One table of public measurements paired with what the material is, for plastics, crystals, metals, rubbers, coatings, composites, wood, leather, ceramics, cement, semiconductors and battery materials: infrared, Raman, reflectance, DSC/TGA, X-ray diffraction, EDS, XRF, XPS and X-ray absorption curves. Beside it are a table of published values to compare a curve against, and a library of SIMULATED diffraction patterns. Every record keeps its source, licence and file. The first half collects and counts (`agents/`). The second half identifies: `ident/` turns a measurement into a ranked answer, proportions, or ABSTAIN.

Start with [reports/data_census.md](reports/data_census.md): what there is, what there is not, and which measurement types have enough data to learn from.

## Identify a sample

```
python -m ident.identify --ir film.csv --dsc run.csv --mass 5.2 --rate 10 --exo down
python -m ident.identify --powder pattern.xy --elements Ti,O
python -m ident.identify --msms peaks.txt --precursor 195.0877     # mass spectra and NMR name a molecule
python -m ident.identify --gcms peaks.txt --c13 "128.4 129.4 130.2 133.7 172.7" --h1 "8.12 7.62 7.48"
python -m ident.identify --proposed "COC(=O)c1ccccc1" --c13 "167.1, 132.9, 130.2, 129.6, 128.4, 52.1" --h1 "8.04 (d, 2H), 7.55 (t, 1H), 7.43 (t, 2H), 3.91 (s, 3H)"     # does this structure agree?
python -m ident.identify --index 2.61 --elements Ti,O     # refractive index, EELS, DMA, evolved gas: a shortlist
python -m ident.identify --raman film.txt --density 1.38   # a density or --chns C=62.5,H=4.2 settles a shortlist
python -m ident.identify --powder steel.xy --tube Co --composition Fe=66,Cr=17,Ni=12,Mo=2.5     # metals and alloys: structure, cell, family, grade
python -m ident.assay results.xlsx --instrument "handheld XRF"     # composition files: the grades that fit, and what to measure next
python -m ident.identify --graphite-image polished.png --composition Fe=93.6,C=3.5,Si=2.5     # cast iron only: ductile, or grey/compacted
python -m ident.identify --ir fibre.txt --natural-fibre --sem fibre.png     # only once the spectrum says cellulose: cotton, or flax/hemp/jute
python -m ident.identify --raman powder.txt --sem powder.png     # only once the spectrum shows carbon: nanotubes, graphite or carbon black
python -m ident.identify --powder pattern.xy --eds spot.msa --ebsd map.ctf     # elements and crystal system narrow the phases
python -m ident.identify --pygcms sum.txt --pyproducts peaks.txt --density 1.19     # a pyrolysis run
python -m ident.identify --molecule alanine --rotation 13.9 --at "solvent=1 M HCl"     # L or D? Also --cd curve.csv or a chiral column
```

It takes any subset of infrared, Raman, reflectance, DSC, TGA and powder diffraction files. Single-crystal diffraction is a separate technique, which the corpus has no measurements of and the tool doesn't read. Peak lists of mass spectra (one peak per line: m/z and height) and NMR shifts name a molecule, listed beside the material answer and never combined with it. One spectrum gives a name when it is clear and a shortlist when it isn't. Two kinds of spectrum of one sample give a combined ranking. A refractive index, an EELS spectrum, a DMA curve, an evolved gas spectrum, a ToF-SIMS spectrum or a pyrolysis run gives a shortlist and never a name; the main elements (`--elements`) shorten the first two. A density or an elemental analysis changes the order of a shortlist and never makes a name. Mirror-image forms (L and D sugars or amino acids) look the same to all of these; an optical rotation, a circular dichroism curve or the peaks of a chiral column tell them apart, see [reports/chiral_card.md](reports/chiral_card.md). When a sample stays open, the tool says what to measure next. How far to trust each one is in [reports/ident_card.md](reports/ident_card.md). The trained files `models/identify.pkl`, `models/molecules.pkl` and `models/techniques.pkl` are not in git, because they hold spectra under non-commercial licences. Build it from the corpus:

```
jobs/submit.sh jobs/configs/evaluate.yaml 0      # train, calibrate, score every channel, fuse
jobs/submit.sh jobs/configs/mixtures.yaml 0      # synthetic infrared mixtures
jobs/submit.sh jobs/configs/xrd.yaml 0           # simulated two-phase alloys
python -m ident.xrd_benchmark results            # all seeds of the alloy runs as one table
python -m ident.seeds results                    # several seeds of training, sweep and infrared mixtures as tables
python -m ident.real_mixtures && python -m ident.mix_interval && python -m ident.mix_gate && python -m ident.xrd_measured
for c in infrared raman reflectance; do python -m ident.agree $c; done; python -m ident.raman_background
python -m ident.ranking                          # in which order the materials are listed
python -m ident.versions                         # the tool on corpus version 6 against version 7, same held-out records
python -m ident.label_check                      # training spectra whose own lines contradict a PS or PVC label
python -m ident.relabel                         # new labels proposed for some of them
python -m ident.advice                           # which measurement to take next, checked on held-out cases
python -m ident.grades && python -m ident.nitrile                 # HDPE or LDPE, PA6 or PA66, PET or PBT; the nitrile line of ABS
python -m ident.version4 models/identify_v6.pkl 7   # laboratories new in version 7, scored once with the version 6 model
python -m ident.teach                            # which new materials are recognised in a laboratory the training has not seen
python -m ident.powder                           # powder diffraction beside the other techniques: minerals, metals, named classes
python -m ident.readout && python -m ident.crystal_measured && python -m ident.phase_measured
python -m agents.eds_measured && python -m ident.eds_corpus
python -m ident.miller miller_2022.parquet       # one look at a Raman library nothing was trained on
python -m ident.substances                       # salts and tautomers that count as one molecule (needs rdkit)
for f in EI MS/MS 13C 1H; do python -m ident.molecules $f; done
for p in 13C+1H MS/MS+13C MS/MS+1H EI+13C EI+1H EI+MS/MS materials; do python -m ident.pairs $p; done     # one technique against two
python -m ident.techniques; python -m ident.techniques build      # refractive index, EELS, DMA, evolved gas, WAXS
python -m ident.values; python -m ident.pyrolysis_runs            # density and CHNS as a second measurement; whole pyrolysis runs
python -m ident.new_laboratory; python -m ident.near_infrared     # laboratories the tool has never seen, one look each
python -m ident.molecules build && python -m ident.pyrolysis
python -m agents.metals && python -m agents.metal_cells && python -m ident.metal_report && python -m ident.metal_elements && python -m agents.xrf_metals      # metals and alloys
python -m ident.build && python -m ident.near_infrared && python -m ident.figures && python -m ident.card
```

Each job takes a config file and a seed and writes plain files to `results/`. On a cluster, set `MMI_SCHEDULER=slurm` (or `pbs`), `MMI_CPUS`, `MMI_HOURS` and `MMI_SETUP`, and give several seeds: `jobs/submit.sh jobs/configs/mixtures.yaml "0 1 2 3" --set series=500`. The scheduler lines are all in `jobs/submit.sh`.

### When nothing in the library fits

If the tool can't name a sample, it adds an educated guess, reasoned from the chemistry and always marked as a guess:

- **Any material:** its kind, one of 23 such as silicate, cement, rubber, coating or protein, from infrared, Raman or TGA, and the most similar materials on file. For materials it had never seen, the right kind was first in 46 % of cases from infrared and among three in 67 %; with Raman added, 53 and 77 %. Rubbers, phosphates and sulfides are still mostly missed.
- **Plastics:** a ranking of 134, many with no spectrum on file. With infrared, Raman and elements the right one was first in 45 % and in the first five in 93 %; with Tg and Tm from DSC 73 and 98 %.
- **Crystals:** a related compound with the same structure type, from a powder pattern and the elements. Right for 7 of 13 new crystals, 9 when the amounts are given with `--composition`.
- **Metals:** when a composition fits no grade, the sort of alloy and the closest grades with what differs. The family was right for 96 % of hidden grades.

Build it once with `python -m ident.outside` and `python -m ident.kind build`; leave it out with `--no-guess`. Scores and limits: [reports/outside_card.md](reports/outside_card.md).

### Biological samples

Add `--biological` when the sample is a protein, sugar, fat, nucleic acid, or a material such as wood, silk, leather or bone. The infrared, Raman, DSC and TGA lists then hold only the materials that `data/biological.csv` counts as biological, and a sample that reads as a plastic or a mineral is reported as such. The page has the same choice beside the composition. It never gives a name for now: the present model met 614 infrared and Raman spectra of biological samples for the first time, named 91 and was right on 17 ([results/biological.csv](results/biological.csv), made by `python -m ident.biological`; most errors were fats read as polyethylene, and pollen and collagen read as cellulose, polyurethane or keratin). The next corpus version takes in those spectra (`agents/biology.py`, 1,126 records from 25 sources) and twelve new classes, and the same list marks them for training.

## The drop-a-file page

`share/web/` is the page at https://bluefinnian.github.io/Spectral-Material-Identification-Model/ that does this in a browser: drop in an infrared, Raman, powder diffraction, DSC, TGA or mass spectrum file, type NMR shifts or the composition, add a second measurement, see the shortlist, the closest measured spectrum and how well the tool does. The file never leaves the computer. Its model is trained only on spectra whose licence lets anyone share them with credit (`share/sources.csv` lists every source and the reason it is in or out), so it can be given away. The model and its library are in `share/web/data/`; the spectra in it keep their own licences and are credited on the page. To use it offline, serve the folder: `python -m http.server -d share/web`. To build the model again from the corpus:

```
python -m share.licences                              # which sources are open
python -m share.score infrared open; python -m share.score infrared full; python -m share.score raman open; python -m share.score raman full
python -m share.export share/web/data                 # the shareable model and library
python -m share.thermal fit; python -m share.thermal export share/web/data         # DSC and TGA
python -m share.molecules fit; python -m share.molecules export share/web/data     # mass spectra, a quarter of an hour
for c in infrared raman; do python -m share.minerals $c; done; python -m share.together share/web/data     # minerals by name, and two measurements
python -m share.biological share/web/data             # the names that count as biological
python -m share.alloys share/web/data; python -m share.alloys score RODARE_957 ZENODO_24231683     # the alloy grades and their scores
python -m share.chiral share/web/data                 # mirror-image forms: table, example, scores, and the page's reader against ident/chiral.py
python -m share.nmr fit; python -m share.nmr export share/web/data; python -m share.nmr check share/web/data     # NMR shifts, ten minutes; needs rdkit
python -m share.advice share/web/data                 # what the other spectrum is worth, for the next-test suggestion
python -m share.eds share/web/data                    # X-ray lines for raw EDS spectra, and the page's reader against agents/eds.py; needs xraylib
python -m share.metals share/web/data                 # metal cells for powder patterns, and the page's reader against ident/alloy.py; ten minutes the first time
python -m share.laboratories                          # every laboratory left out in turn
python -m share.scorecard share/web/data              # the figures the page shows
python -m share.page share/web/data                   # the list of sources
python -m share.check share/web/data                  # the page's engine against the Python tool
```

The page also tells L from D (`share/web/chiral.js`, a port of `ident/chiral.py` that gives the same answer on 4,235 of 4,235 test questions): an optical rotation, a circular dichroism curve or the peaks of a chiral column. Raman optical activity, a structure as SMILES and your own reference curve are read by the command line only.

A powder pattern of a metal gives its structure, cell and alloy families (`share/web/metals.js`, a port of `ident/alloy.py`; same answer in 610 of 610 runs on 305 measured patterns), and with the elements also martensite and omega (`ident/special.py`). Compounds, nickel-titanium martensite and phase amounts are read by the command line only.

A raw EDS spectrum (.msa) gives elements (`share/web/eds.js`, a port of `agents/eds.py` and `ident/eds_file.py`). On 235 measured NIST spectra the page and the Python tool gave the same elements for 228; the others differ in a weak element, and in one case in a strong one. Only the names are used, not the amounts.

NMR shifts name a molecule (`share/web/nmr.js`, a port of `ident/molecules.py` and `ident/pairs.py`; same answer on 1,200 of 1,200 test questions). The library is NMRexp alone, 91,241 shift lists of 14,106 molecules under CC BY 4.0; nmrshiftdb2, NP-MRD and HMDB stay out for their licences. On papers it had not seen, for molecules on file, the right one is first for 90 % of 13C lists, 77 % of 1H lists and 92 % with both, and a name is right in 96, 96 and 98 %. Of molecules not on file, 10, 6 and 7 % get the name of another. Software read the lists from papers, and about 1 in 50 belongs to another molecule.

After one undecided infrared or Raman spectrum the page says what the other would be worth (`ident/advice.py`, worked out again for the shareable model). Where it suggests the other spectrum, the right material was first for 48 % (infrared) and 53 % (Raman) of held-out cases before, and for 94 and 98 % after. The estimate it shows was about 60 %, so it is too careful. CHNS, density and refractive index are not on the page: a density made the answers worse, and CHNS was tested on two or three plastics only.

On the same held-out laboratories the shareable model puts the right material first for 87 % of infrared spectra (full model 86 %) and 88 % of Raman spectra (full model 92 %). It names fewer Raman spectra: 35 % against 66 %. With every data set left out in turn (`python -m share.laboratories`) the right material is first for 91 % of infrared and 90 % of Raman spectra, but a few large data sets carry those figures: counting each data set equally it is 79 % and 85 %, and 68 % for DSC. The diffraction lines are SIMULATED.

DSC puts the right plastic first for 61 % of 1,182 curves from 72 data sets, each left out in turn, and never gives a name. The fixed held-out curves were easy ones: 73 % of 249 (full data 71 %). TGA puts cement first for all 267 curves of hydrated cement and names 66 % of them; for 263 curves of plastics and cellulose the right one is first in 53 % and in the first five in 97 %, and it never gives them a name. Each source was left out in turn. None of 276 curves of materials it wasn't taught got a name; the rule that asks for the calcium hydroxide step was chosen with these curves in view, so that is not an unseen test. MS/MS puts the right molecule first for 78 % of 3,593 held-out spectra of molecules on file, names 41 % of them and is right in 99 % of those names. GC-MS has 940 openly licensed spectra of 747 molecules, so most samples won't be on file. The composition box takes elements you are sure of, with or without amounts, or a result table from XRF, LIBS, spark emission or EDS. Without amounts they narrow crystal structures, minerals and molecules. With amounts the page ranks the alloy grades that fit by the rules of `ident/grade.py` and names the next useful test, from the 693 grades that may be published. It puts the right grade first for 23 of 37 measurements of commercial alloys and always in the first three, and for 20 of 35 steels from open papers, 23 in the first three; neither is an unseen test. With the sample's own grade taken out of the table, another one fits 45 to 62 % of SIMULATED compositions, so a fit means that grade or a near twin. The mass library is 32 MB in 33 files by precursor mass, of which the page loads the one or two that can match.

## Check a structure you made

`python -m ident.structure SMILES --c13 LIST --h1 LIST --mz MASS` compares a proposed structure with measured spectra, signal by signal, for compounds that need not be in any library. It answers that the structure is consistent, that it doesn't fit, that another isomer fits better, or that it can't tell, and it names the close isomers the data don't rule out. `--instead SMILES` adds a structure to compare with, such as a side product. It works from the repository alone: `data/structure/` holds weights and limits, no spectra. How often it catches a wrong structure, and what it can't see: [reports/structure_card.md](reports/structure_card.md).

To rebuild it: put the full NMRexp table and nmrshiftdb2's file in `data/raw/` (`python -m agents.molecules` reads the same two), then `python -m ident.shifts prepare`, `train` and `export`, then `python -m ident.structure_test setup`, `test`, `msms`, `double` and `card`. About two hours on four cores, most of it training.

## From a broken part to a report

```
python -m fa.report cases/C1-cracked-bar     # case folder in, report.pdf out
python -m fa.fracture image.jpg           # fracture mode of one image
python -m fa.score && python -m fa.summary
```

Start with [reports/summary.md](reports/summary.md). `fa/` holds the application:

| Path | What |
|---|---|
| `reports/labelling_rule.pdf` | one page, one example image for each fracture class |
| `data/fracture/` | the labelled crops, what the source papers state about them (`author_statements.csv`), and an optional page for a trained second labeller |
| `reports/fracture_card.md` | recall, confusion matrix, calibration, off-topic test |
| `fa/rules.csv` | the root cause rules, each with its source and a quote. The 17 PubMed Central quotes were compared with the article text. The quotes of R01, R03, R04 and R14 were read through a web page reader and not compared with the original file. Edit it in a spreadsheet |
| `cases/` | three demonstration cases. `case.json` says what the submitter told us, `analysis/trace.csv` ties every claim to a file |
| `reports/new_labs.md` | a one-time check on published spectra from new laboratories. It is not the blind test |
| `blind/PROTOCOL.md` | the blind test. Read it before measuring anything |

Train the classifier: put the NFFA-EUROPE images in a folder, then `python -m fa.train --offtopic FOLDER` (about 7 minutes on 4 cores) and `python -m fa.train --final --holdout PMC12525770,PMC9459718`. `models/` is not in git. The spectra of cases C1 and C3 are in the corpus, so their reports use an identifier built without those two studies: `python -m ident.build --without pc_fibres,pmc_13280842 --out models/identify_demo.pkl`. After new identifiers, run `python -m fa.ident_facts`, `fa.score`, `fa.report` for each case and `fa.summary`, all before the blind test is frozen.
The labels have no second labeller. `python -m fa.author_check` compares them with what the source papers state ([result](reports/author_check.md)), which is not a kappa. If someone trained in fractography ever labels the 50 kit crops: save the file as `data/fracture/second_labels.csv`, then `python -m fa.labelling kappa && python -m fa.score && python -m fa.summary`.
`tools/fracture_harvest/` holds the scripts that found and cut the images, as they were run, with paths of that machine.

## Rebuild the corpus

```
pip install -r requirements.txt
python -m agents.fetch          # downloads about 8 GB once, then uses the cache
tools/rebuild.sh                # data/raw -> corpus/*.parquet, about four minutes
python -m agents.properties     # property tables, measured and computed kept apart
python -m agents.alloys         # composition ranges, one citation per grade
python -m agents.more_grades FOLDER     # more grade lists; the aluminium and copper ones are copyrighted and stay on your computer
python -m agents.cod_snapshot   # measured crystal structures, about 2.5 GB over the network
python -m agents.xrd_library    # SIMULATED diffraction library, about 35 minutes on four cores
python -m agents.known_values   # published values, one row each
python -m agents.molecules      # mass and NMR spectra of molecules, separate tables
python -m agents.molecules7     # additions for version 7 (names, nmr, wide, ms, infrared, sources)
python -m agents.drugs ms            # common drugs for version 8 (also: agents.drugs nmr, agents.drug_spectra measured, agents.drug_crystals, agents.drug_report FOLDER)
python -m agents.molecule_report
tools/after_harvest.sh          # source list, diffraction types, side tables, splits, census, then the tests
```

`unar` or `bsdtar` must be installed for the .rar and .7z deposits. Raw files are never changed. A source that is already built is skipped unless `--force` is given.

The EDS test needs Java and NIST's EPQ library: `python -m agents.eds_test "<classpath>"`. Without a classpath it scores the stored simulated spectra.

## Where things are

| Path | What |
|---|---|
| `data/SOURCES.md` | every source, licence quoted, date, count, checksum, and the sources that were not used and why |
| `corpus/*.parquet` | the records, one file per source, format in `schema/record.schema.json` (not in git) |
| `splits/grouped_*.csv` | the split to report: no source, instrument or specimen on both sides |
| `splits/random_*.csv` | leaks on purpose; its score is the leaked baseline |
| `data/papers/*.csv` | the papers used, and which column is which material |
| `data/known_values.csv` | published melting points, glass transitions, enthalpies, decomposition temperatures, band positions and lattice constants, one row per value with its source and how it was read |
| `corpus/tables/xrd_library_SIMULATED.parquet` | calculated diffraction lines of measured and computed crystal structures; not in git |
| `data/alloys.csv` | composition limits of 218 alloy grades, one citation each, and 3 cast irons listed without limits because none are published |
| `data/alloys_steel.csv` | limits of 547 more steels, nickel alloys and titanium grades: Laxcon Steels Limited, Steel grade reference, https://www.laxconsteels.com/grades/data/, CC BY 4.0, reshaped by us |
| `data/alloys_check.csv` | 618 of those limits beside a second published source |
| `data/srm_anchors.csv` | certified NIST values to check instruments against, never training data |
| `reports/unmapped_labels.csv` | every source label that fits no class |

## Lookalikes and blends

`material_label` is the class that one spectrum can support. The `grade` column keeps the exact name where the source gives it (HDPE, LLDPE, PA6, PA66, PBT, PETG, HIPS, SAN and others). [reports/lookalikes_and_blends.md](reports/lookalikes_and_blends.md) counts them by technique and laboratory, gives their melting peaks, and lists every blend with stated weight fractions.

## Classes

`data/classes.csv` lists the classes added in versions 6 and 7 and, for the soft materials, the words that find them in a source's own name. A few have records in the side tables only. Many rest on one laboratory: [reports/data_census.md](reports/data_census.md) says which can be tested on a laboratory that was left out. Some deposits' own names were not checked against the pattern; `label_basis` and `conditions` say so where it is known.

## Corrected labels

In three sources, `ftir_plastics`, `ftir_platereader` and `raman_agh`, some spectra show another plastic than their name says. `label_basis` is `relabelled` for the 673 where the evidence agreed on the other plastic (its lines, a search and, in the first two sources, a trained model), and `doubtful` for the 183 where they did not: those stay in the corpus but are not used for training or testing. `material_raw` keeps the source's own name, `conditions` gives the reason, and `data/label_proposals.csv` is the full list. The model that helped to choose was trained on this corpus, so scores on relabelled records are not evidence; none is in a held-out part.

## Powder and single-crystal diffraction

`data/diffraction_type.csv` says for every diffraction record whether the source calls it powder, grazing-incidence or single-crystal diffraction, or does not say (`method`), and whether the specimen was a powder or a solid piece, film or fibre (`specimen`). Of 5,458 measured patterns 4,124 are powder diffraction, 10 are grazing-incidence scans of surfaces and 1,324 do not name the method. Eleven neutron powder patterns are kept apart (`measurement_type` neutron). None is single-crystal diffraction: twelve scans of single-crystal gallium nitride films are in a table of their own (`corpus/techniques/single_crystal_xrd.parquet`). Built by `python -m agents.diffraction`.

## Mass spectra and NMR spectra

These identify molecules, not solid plastics, so they have their own tables: `corpus/molecules/ms.parquet`, `nmr.parquet`, `molecules.parquet` (with PubChem numbers) and `links.parquet` (which class goes with which monomer, additive or breakdown product). Every spectrum keeps its source, authors, licence and link. [reports/molecule_census.md](reports/molecule_census.md) says what there is and what is missing, `data/molecules/SOURCES.md` lists the licences, and `splits/molecules_*.csv` hold the splits. The spectra are not in git. nmrshiftdb2's licence asks that software relying on its data be open source.

## More techniques

`corpus/techniques/*.parquet` hold 19,826 further spectra and curves (1,842 of them copied from the main corpus): pyrolysis GC-MS, near-infrared, DMA, infrared of evolved gas, ToF-SIMS, MALDI, electron energy loss, atomic emission, optical constants and UV-Vis, wide-angle X-ray scattering, GPC, carbon NMR of plastics, and UV-Vis, XPS and solid-state NMR of inorganic materials. [reports/technique_census.md](reports/technique_census.md) says what each one can be used for and how far a single spectrum narrows a material down. `density.parquet` and `chns.parquet` hold single values, measured and calculated ones marked. `agents/techniques.py`, `agents/six_techniques.py` and `agents/supplied.py` read the sources, `data/techniques/SOURCES.md` lists the licences, `splits/techniques.csv` holds the groups. The spectra are not in git. The electron energy loss spectra come from the [EELS Data Base](https://eelsdb.eu) under the Open Database License, which also applies to a database made from them.

## Metals and alloys

`agents/metals.py`, `agents/metals_third.py` and `agents/metals_phases.py` fetch 2,194 measured diffraction patterns and 171 XPS scans of metals from open deposits; none of them is in this repository. `ident/alloy.py` fits the cell freely instead of looking up a fixed one, because an alloy's cell moves with its composition. Scores on sources it had not seen, and what it can't do: [reports/metals_card.md](reports/metals_card.md).

Grey and ductile cast iron differ in the shape of their graphite and hardly in their elements, so this one question is answered from an optical image (`ident/graphite.py`). The trial and its limits: [reports/graphite.md](reports/graphite.md).

An electron micrograph settles three more groups, cotton or bast fibre, halloysite or kaolinite, and nanotubes, graphite or carbon black. It is read only when another measurement has already narrowed the sample to one of them (`ident/lookalike.py`). It never names a material by itself, and the main identifiers are not trained on images. Scores, and the question that failed: [reports/lookalike.md](reports/lookalike.md).

EDS and EBSD from the same microscope narrow the phases of a powder pattern (`ident/eds_file.py`, `ident/ebsd.py`). What they add and what they don't: [reports/microscope.md](reports/microscope.md).

## Records from papers

166 PubMed Central papers and 38 deposits belonging to papers are included. `data/papers/papers.csv` lists the PubMed Central papers (DOI, licence, files, methods as the paper states them) and `data/papers/curves.csv` says which columns of which attached file are which material; both were read by hand and checked against known peak positions. `agents/papers.py` turns them into records.

## State of the specimen

`phase`, `form`, `solvent`, `temperature_C` and `preparation` say what the specimen was like when it was measured, and `paper` gives the DOI. Blank means the source does not say. The instrument, laser, radiation, atmosphere and heating rate are in `instrument` and `conditions`. `solvents_named_in_paper` in `conditions` lists solvents the paper mentions anywhere, which is weaker than `solvent`.

## Rules

- Simulated diffraction patterns carry `simulated_flag = true` and an instrument name that starts with SIMULATED. Say "simulated" in any figure title that shows them.
- Property values are `measured` or `computed`. Do not pool them. Known values read by different conventions (onset or midpoint, first or second heating) are not compared with each other.
- INFRA-ART's XRF spectra are for private use here and never go into the repository.
- Reflectance is kept as reflectance and never mixed with absorbance.
- Some sources allow non-commercial use only. Check `licence_id` before reusing a record. `corpus/` and `data/raw/` stay out of the repository.

## Licence

The code is under the [MIT licence](LICENSE). It does not cover the spectra in `share/web/data/` or `share/web/examples/`, nor data, images or text taken from other sources: those keep their own licences, listed in `data/SOURCES.md` and `data/molecules/SOURCES.md` and beside the files.
