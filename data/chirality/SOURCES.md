# Sources: telling mirror-image forms apart

Checked 2027-01-01. Everything here was measured. Nothing is simulated. Where only one form was measured, the tool takes the other as its exact opposite and says so.

| File | Holds |
|---|---|
| `rotations.csv` | 329 published specific rotations of 255 pure forms at the sodium line, one row per value, each with solvent, source and reference |
| `curves.npz` | shapes of 20 circular dichroism curves (18 amino acids, tryptophan in both forms, benzoin) and 28 vibrational ones (terpenes), scaled to the same length; source, authors and licence sit beside each |
| `test_rotations.csv`, `test_curves.json` | measurements used only to score the reader |

Build: `agents/chirality_curves.py` reads the figures, `agents/chirality.py` makes the files. Structures of the hand-checked rows and the terpenes were written by hand from their R/S names and compared with PubChem and COCONUT keys where those had one.

## Used

| Source | What | Licence or terms, quoted |
|---|---|---|
| Hazardous Substances Data Bank, National Library of Medicine, [through PubChem](https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/annotations/heading/JSON?heading_type=Compound&heading=Optical%20Rotation&page=1) | most rotations, each with the handbook it comes from | "Works produced by the U.S. government are not subject to copyright protection in the United States." and "NLM cannot guarantee the copyright status for any item." Credit: Source: National Library of Medicine |
| Regulation (EU) 231/2012, through the same PubChem list | tartaric acid | EU law |
| [Cosmetic Ingredient Review, 2014](https://www.cir-safety.org/sites/default/files/monsac032014FR.pdf), Table 2 | 12 sugars, and D-fucose as a test | no open licence found. Only the numbers are taken, with the citation |
| Biosynth, Monosaccharides Toolbox | D- and L-arabinose | no open licence found. Only the two numbers are taken, with the citation |
| [EFSA Journal opinions](https://pmc.ncbi.nlm.nih.gov/articles/PMC7748027/) on amino acid feed additives | threonine reference; eight products as a test | numbers only, each with its article |
| [figshare 14123663](https://doi.org/10.1098/rsos.201963) | circular dichroism of amino acids and L/D mixtures. Ding, Ying, Zhao, R. Soc. Open Sci. 2021 | CC BY 4.0. Read off the figures; changed: scaled |
| [Zenodo 22236481](https://zenodo.org/records/22236481) | circular dichroism of (S)- and (R)-benzoin. Salib, Gartshore, Molinski | CC BY 4.0 |
| [Zenodo 7875469](https://zenodo.org/records/7875469) | vibrational circular dichroism of terpenes. Vermeyen, Batista, Valverde and others | CC BY 4.0. Changed: scaled, 1000 to 1800 cm-1 |

Values left out because they contradict the others: phenylalanine "+70 in water", aspartic acid "-2.0 in 5 N HCl", asparagine "-635". Rows read by program need a stated solvent and a complete structure, and are dropped when one solvent has two signs; their source text is in the table.

## Not used

| Source | Why |
|---|---|
| Zenodo 25474047, circular dichroism of tiafenacil | the two curves in the file are exact negatives of each other, so they can't test anything, and which is R was not measured independently |
| Zenodo 21419320, BINOL films | the two forms are not mirror images in these files |
| Zenodo 7228748, 1-indanol crystals | solid samples: the two forms don't mirror each other (correlation 0.05) |
| Zenodo 8142819, figshare 28805909, 13380412 and 23642412 | computed, not measured |
| Zenodo 23418267, 77 measured circular dichroism spectra of natural products | files on request only |
| Measured Raman optical activity | no open set found |
| Retention on chiral columns | a time holds for one column and method only, so the tool asks for a standard |
