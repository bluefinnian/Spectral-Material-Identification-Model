# A one-time check on laboratories the tool has never seen

**On 156 infrared and Raman spectra of plastics whose identity was known, the tool named a material for 87 % and was right on 133 of those 135. This is not the blind test, which has not been run.** The rules were [written first](new_labs_rules.md), the tool is the one built on corpus version 3, and each spectrum was given once. Five of the sets have joined the training data since (Mendeley tnzb85wcdh, gx9mbxvnf2, kpygrf9fg6 and s4g2y7c7c7 in corpus version 4, Zenodo 18306167 in version 5), so they can never count as unseen again.

## Known materials

| Set | Spectra / products | Names a material | Right when it names | First guess right | Right one in first five |
|---|---|---|---|---|---|
| PET filaments, infrared (mendeley gx9mbxvnf2) | 10 / 4 | 10 (100 %) | 10 of 10 (100 %) | 100 % | 100 % |
| PET filaments, Raman (mendeley gx9mbxvnf2) | 3 / 3 | 3 (100 %) | 3 of 3 (100 %) | 100 % | 100 % |
| standard plastics, Raman (mendeley kpygrf9fg6 sta) | 17 / 17 | 16 (94 %) | 16 of 16 (100 %) | 94 % | 100 % |
| polypropylene grids, some filled, infrared (mendeley tnzb85wcdh) | 18 / 6 | 12 (67 %) | 12 of 12 (100 %) | 100 % | 100 % |
| polystyrene, Raman (zenodo 18306167) | 1 / 1 | 1 (100 %) | 1 of 1 (100 %) | 100 % | 100 % |
| treated and new LDPE, PET, PP pieces, infrared (zenodo 19407211) | 78 / 3 | 78 (100 %) | 78 of 78 (100 %) | 100 % | 100 % |
| products sold as bioplastics, infrared (zenodo 4004763) | 29 / 29 | 15 (52 %) | 13 of 15 (87 %) | 62 % | 86 % |
| **All** | 156 / 60 | 135 (87 %) | 133 of 135 (99 %) | 92 % | 97 % |

95 % intervals over products: names 72 to 94 %, right when it names 95 to 100 %, first guess 83 to 97 %, first five 93 to 100 %.

- **Half of these spectra come from one laboratory and three plastics.** The bioplastic products are the closest to a customer's part, and there the tool did clearly worse.
- Plastics covered: PA, PC, PE, PET, PLA, PP, PS, PVC, cellulose. Nothing here tests ABS, PMMA or POM.
- **Never taught:** it stayed silent on 12 of 15 spectra of materials it was never taught.
- DSC alone named nothing for the 3 PET filaments, as designed. Its first guess was right for 3.
- Two techniques together (infrared, Raman or DSC in pairs) named PET for 9 of 9 pairs, but all from three filaments of one maker.

Every wrong name in this group:

| Set | Item | Is | Tool said | Stated probability |
|---|---|---|---|---|
| zenodo 4004763 | Cellulose 6 | Cellulose | PET | 73 % |
| zenodo 4004763 | Cellulose 7 | Cellulose | PE | 90 % |
| zenodo 4004763 | PBAT 2 | PBAT | PET | 88 % |
| zenodo 4004763 | Starch 1 | Starch | PP | 99 % |
| zenodo 4004763 | Starch 6 | Starch | PLA | 91 % |

## Materials the authors read from a spectrum themselves

| Set | Spectra / products | Names a material | Right when it names | First guess right | Right one in first five |
|---|---|---|---|---|---|
| shop floorings, infrared | 326 / 102 | 157 (48 %) | 134 of 157 (85 %) | 67 % | 90 % |
| weathered debris, Raman | 147 / 147 | 110 (75 %) | 108 of 110 (98 %) | 90 % | 97 % |

**Floorings are where it failed.** It took 61 PVC spectra for polyurethane at first guess, and named 15 of them so. 60 of the 61 are of the top side, and so are 15 of the 15. A likely reason is that such floorings often carry a thin polyurethane coat, and this kind of infrared sees only the top few micrometres. I did not check that for these products, so they count as wrong. For a real part: measure a fresh cut, not the surface.

Wrong names: 1 PA called PE (debris); 1 PA called PVC (debris); 2 PET called PA (floorings); 1 PET called PVC (floorings); 2 PVC called PET (floorings); 3 PVC called PS (floorings); 15 PVC called PU (floorings). Each one is in `results/new_labs.csv`.

## The same tool on spectra it was trained on

| Technique | Spectra | Names a material | Right when it names | First guess right |
|---|---|---|---|---|
| Infrared | 400 | 85 % | 100 % | 92 % |
| Raman | 355 | 95 % | 100 % | 98 % |

Up to 20 random spectra for each class. The tool holds these very spectra, so this shows memory. It is not a score to quote.
