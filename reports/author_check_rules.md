# Our fracture labels against the source papers: the rules

Written before the comparison. No second person labels the crops: a fracture surface can't be judged reliably without training. So label 1, made by Claude (an AI model), is compared with what each source says about its own images. **This is not Cohen's kappa with a second labeller and is never reported as one.** The two sides look at different things: a label describes one crop, an author describes a figure or a specimen.

**What counts as a statement.** For figures from papers: the caption, and the sentences of the article that cite the figure. Claude reads them with label 1 hidden and writes one class, or none, with the words it rests on, in `data/fracture/author_statements.csv`. For the steel deposit (zenodo 15510590): the depositors' own label of the specimen, "Ductile" or "Brittle".

| The authors say | Class |
|---|---|
| dimples, microvoid coalescence, or ductile fracture of a metal | dimple |
| cleavage, quasi-cleavage, transgranular facets | cleavage |
| intergranular fracture | intergranular |
| fatigue striations or beach marks visible in the figure | fatigue |
| plastic: brittle, smooth or glassy fracture, crazing, hackle, river lines | plastic, brittle |
| plastic: ductile, drawn or torn matrix, fibrils from yielding | plastic, ductile |

**No statement** is written when the source names two modes for the same picture, or gives different modes for different panels and the panel of our crop can't be told, or says only "brittle" of a metal, or only names the test.

**What is counted.**
1. Of the crops where the authors state a mode and label 1 names one, how often the two are the same, by class, with a 95 % interval bootstrapped over papers or specimens.
2. How often label 1 says "cannot tell" where the authors state a mode.
3. Every disagreement is listed. No label is changed because of this comparison.

**Weakness known beforehand.** For some doubtful crops from papers, Claude had read the caption when it made label 1, and which ones was not recorded. So the agreement on papers is flattered by an unknown amount. The steel deposit is the cleaner half.
