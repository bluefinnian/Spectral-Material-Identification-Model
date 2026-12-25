# A one-time check on laboratories the tool has never seen: the rules

Written before the tool was run on any of these spectra. This is **not** the blind test. It uses published spectra, not parts whose identity was hidden from us, and Claude, an AI model, chose the sets. The blind test in `blind/PROTOCOL.md` is still to be done.

**Tool.** `models/identify.pkl` as it was built on corpus version 3, unchanged. No threshold, class or rule may be changed because of the result. Each spectrum is given once. The unit (absorbance or transmittance) is read from the file, as a user would do.

**Sets.** All are CC BY 4.0, and none is in the corpus. Each spectrum is also compared with the corpus by value, and a copy is left out.

| Set | What it is | How the material is known |
|---|---|---|
| zenodo 19407211 | infrared of LDPE, PET and PP pieces, new or treated with ultraviolet light, peroxide and titania | the experimenter chose the plastic |
| zenodo 4004763 | infrared of products sold as bioplastics | the product's stated material |
| mendeley tnzb85wcdh | infrared of polypropylene grids, new and weathered, some with filler | the maker's recipe |
| mendeley gx9mbxvnf2 | infrared, Raman and DSC of PET filaments; the Raman map is averaged over its brighter half | the maker's recipe |
| zenodo 18306167 | Raman of polystyrene, only the untreated sample | the experimenter chose the plastic |
| mendeley kpygrf9fg6, `sta` files | Raman of standard plastics | bought or named as standards |
| mendeley s4g2y7c7c7 | infrared of floorings from shops | **read from a spectrum by the authors** |
| mendeley kpygrf9fg6, `wea` files | Raman of weathered debris | **read from a spectrum by the authors**, mostly by a commercial library search |

The first six are the main result. The last two are reported apart, because their labels come from the same kind of evidence that the tool uses.

**Left out before the run:** the PET/PA6 core-sheath filaments (two materials), floorings labelled "other" or "wood", debris without a label, bamboo (plant or cellulose is unclear), treated polystyrene (the four curves are the same curve scaled, so they add nothing), and duplicate files.

**Classes.** LDPE counts as PE, and any nylon as PA. A plastic with filler counts as the plastic. PHA, PBS, PBAT, starch, nitrocellulose and titania (in infrared) were never taught, so the only right answer is silence.

**What is counted.**
1. How often the tool names a material, and how often that name is right.
2. How often its first guess is right if it is forced to answer, and how often the right one is among its first five.
3. How often it stays silent on untaught materials.

Intervals (95 %) are bootstrapped over products or recipes, not over spectra, because scans of one plastic are not independent. Every wrong name is listed.

**Comparison.** The same tool is run on up to 20 random spectra of each class that it was trained on (seed 0). That figure says how well it remembers, not how well it works.
