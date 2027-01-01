# Telling L from D

**Give the tool an optical rotation, a circular dichroism curve or the peaks of a chiral column and it says which mirror-image form you have. On the measured data below it named no wrong form. Infrared, Raman, mass spectra and ordinary NMR are the same for both forms, and the tool now says so when one of those puts a chiral molecule from its table first.**

Code: `ident/chiral.py`. Every number here comes from `python -m ident.chiral_test`. Sources and licences: [SOURCES.md](../data/chirality/SOURCES.md).

## Optical rotation

| Test | Cases | Right form | Abstains | Wrong |
|---|---|---|---|---|
| A published value read against the other published values of that molecule and solvent | 49 | 43 | 6 | 0 |
| Opposite forms with a published value of their own (D-methionine, D-asparagine, L-arabinose, D-fucose, (-)-borneol, levopropoxyphene) | 7 | 7 | 0 | 0 |
| Commercial amino acids from EFSA opinions, 8 products | 16 values | 16 | 0 | 0 |

- The tolerances were set while looking at the published values, so the first row is not an unseen test. The EFSA pages don't state the solvent; it was taken from the pharmacopoeia method. For D-methionine in water and D-asparagine the source doesn't state it either. Opposite forms often come from the same handbook as the reference.
- The sign changes between solvents for 12 of 42 molecules that have more than one. L-leucine is negative in water and positive in hydrochloric acid. So the tool wants the solvent and won't use a value from another one.
- It abstains when the pure form turns light by less than 5 degrees. L-alanine in water gives +2.4 to +2.8; in acid it works.
- How much of each form there is comes as a range, because published values of one pure form differ by up to about 20 %, and for a few by more. A pure form can read as 80 %. For an exact figure use a chiral column.
- Glucose, galactose and mannose share their bonds and are not mirror images. Other spectra can tell them apart; the tool lists which pure forms would also fit. Their rotation drifts after dissolving, so let the reading settle.

## Circular dichroism

| Test | Cases | Right form | Abstains | Wrong |
|---|---|---|---|---|
| Measured L/D mixtures of methionine and proline, 20 to 80 % L | 24 | 24 | 0 | 0 |
| Amino acid not in the library and not named, as measured and turned over | 38 | 34 | 4 | 0 |
| Both forms measured: tryptophan, benzoin | 3 | 3 | 0 | 0 |

- With a pure form measured the same way (`--chiral-reference`), the L share of the 24 mixtures was off by 3 points at most.
- Nearly all the amino acid curves come from one laboratory and were read off its figures. Expect less from another instrument. Turned over means multiplied by -1, not measured.
- Most amino acids have the same curve, so it gives the form and not which amino acid it is. Histidine, proline and tryptophan look different.

## Vibrational circular dichroism

28 terpenes, each measured in one form only. The other form is taken as the exact opposite. **There is no second measurement to test the form against, so this part is untested.** No curve was accepted as another terpene in 750 tries.

## Not covered

- Raman optical activity: no open measurements of pure forms were found. It works only against a pure form of your own.
- Chiral columns: the tool needs the time of a pure standard on the same column.
- Molecules outside the table: give the rotation of a pure form with `--reference-rotation`.
- Racemates of some solids have another crystal form and so another infrared, Raman or diffraction pattern than the pure form. The tool doesn't use this.
- Molecules that are chiral without a stereo centre.
