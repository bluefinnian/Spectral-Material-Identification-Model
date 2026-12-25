# EDS matcher on SIMULATED spectra

All spectra here were simulated with DTSA-II (NIST's EPQ library), 20 keV, 130 eV SDD. No measured spectrum is in this test, so the numbers are an upper bound. The 400 grade spectra use compositions drawn from the same published ranges the matcher knows, so this checks the physics and the peak separation, not whether real parts stay inside their ranges. The thresholds were set on a different random draw (seed 0) of the same grades and compounds.

- True grade among the grades returned: 376 of 400.
- True grade returned alone: 338 of 400.

## Overlapping lines

| Test | Right elements found | No false element from the overlap | Typical estimate, wt % (oxygen not counted) |
|---|---|---|---|
| MoS2 (S K / Mo L) | 10 of 10 | 10 of 10 | Mo 65.6, S 34.4 |
| Mo metal (S K / Mo L) | 10 of 10 | 10 of 10 | Mo 100.0 |
| FeS2 (S K / Mo L) | 10 of 10 | 10 of 10 | S 53.8, Fe 46.2 |
| BaTiO3 (Ti K / Ba L) | 10 of 10 | 10 of 10 | Ba 78.3, Ti 21.7 |
| TiO2 (Ti K / Ba L) | 10 of 10 | 10 of 10 | Ti 100.0 |
| BaSO4 (Ti K / Ba L) | 10 of 10 | 10 of 10 | Ba 84.2, S 15.8 |
| PbS (Pb M / S K) | 10 of 10 | 10 of 10 | Pb 85.2, S 14.1, Cl 0.7 |
| Pb metal (Pb M / S K) | 10 of 10 | 10 of 10 | Pb 98.4, Cl 0.8, Cd 0.8 |
| PbMoO4 (Pb M / Mo L) | 10 of 10 | 8 of 10 | Pb 65.3, Mo 34.1, Cl 0.7 |

## Error of the standardless estimate

| True amount, wt % | Elements | Median absolute error, wt % | Missed completely |
|---|---|---|---|
| 0 to 0.1 | 791 | 0.03 | 99 % |
| 0.1 to 0.5 | 609 | 0.11 | 48 % |
| 0.5 to 2 | 380 | 0.10 | 2 % |
| 2 to 10 | 312 | 0.44 | 0 % |
| 10 to 100 | 554 | 0.59 | 0 % |

## Per grade

| Grade | True grade returned | Usually returned together with |
|---|---|---|
| 1100 | 10 of 10 | nothing |
| 2024 | 10 of 10 | nothing |
| 3003 | 10 of 10 | nothing |
| 5052 | 10 of 10 | nothing |
| 5083 | 10 of 10 | nothing |
| 6061 | 10 of 10 | nothing |
| 6063 | 10 of 10 | nothing |
| 6082 | 10 of 10 | nothing |
| 7050 | 10 of 10 | nothing |
| 7075 | 10 of 10 | nothing |
| A380 | 10 of 10 | nothing |
| 1018 | 10 of 10 | 1045 |
| 1045 | 10 of 10 | 1018 |
| 1095 | 10 of 10 | 1018, 1045 |
| 4130 | 3 of 10 | 52100 |
| 4140 | 9 of 10 | nothing |
| 4340 | 10 of 10 | nothing |
| 8620 | 10 of 10 | 4140 |
| 52100 | 6 of 10 | nothing |
| 304 | 10 of 10 | nothing |
| 316 | 10 of 10 | nothing |
| 430 | 10 of 10 | nothing |
| 17-4 PH | 10 of 10 | nothing |
| 2205 | 10 of 10 | nothing |
| C23000 | 10 of 10 | nothing |
| C26000 | 10 of 10 | nothing |
| C28000 | 10 of 10 | nothing |
| C36000 | 9 of 10 | nothing |
| C51000 | 10 of 10 | nothing |
| C61400 | 10 of 10 | nothing |
| C65500 | 10 of 10 | nothing |
| Ti-6Al-4V | 10 of 10 | nothing |
| Ti grade 2 | 10 of 10 | nothing |
| Monel 400 | 9 of 10 | nothing |
| Inconel 600 | 10 of 10 | nothing |
| Inconel 625 | 10 of 10 | nothing |
| Inconel 718 | 10 of 10 | nothing |
| Zamak 3 | 0 of 10 | nothing |
| Zamak 5 | 10 of 10 | nothing |
| AZ91D | 10 of 10 | nothing |

Carbon is not measured, so plain carbon steels that differ only in carbon (1018 and 1045) cannot be separated by this method at all.
