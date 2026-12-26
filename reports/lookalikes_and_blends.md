# Lookalikes and blends

Written by `python -m agents.lookalikes`. Measured records only; spectra whose label comes from a library match are left out.

## Grades: records (laboratories)

A grade is counted only where the source names it. Sources stand for laboratories, except where several are known to share one.

| grade | infrared | Raman | DSC | TGA | diffraction |
|---|---|---|---|---|---|
| HDPE | 1,492 (9) | 387 (9) | 43 (4) |  | 2 (1) |
| LDPE | 1,455 (11) | 319 (7) | 141 (4) | 3 (3) |  |
| LLDPE | 42 (2) | 1 (1) | 11 (2) |  |  |
| MDPE | 35 (2) |  |  |  |  |
| ULDPE | 43 (2) |  |  |  |  |
| UHMWPE | 1 (1) | 5 (2) | 1 (1) | 1 (1) |  |
| PP | 2,742 (18) | 536 (18) | 104 (9) | 18 (4) | 8 (3) |
| PA6 | 106 (5) | 23 (5) | 5 (2) | 2 (2) |  |
| PA66 | 68 (3) | 11 (3) | 2 (1) | 1 (1) |  |
| PA11 | 8 (1) | 1 (1) |  |  |  |
| PA12 | 21 (2) | 12 (3) |  |  |  |
| PET | 2,198 (17) | 544 (16) | 59 (7) | 1 (1) |  |
| PETG | 35 (1) | 2 (2) | 63 (1) |  |  |
| PBT | 36 (2) | 6 (4) | 5 (2) |  |  |
| PBAT | 90 (4) | 2 (2) | 21 (1) |  |  |
| PS | 1,928 (15) | 598 (17) |  |  | 2 (2) |
| HIPS | 8 (1) |  | 18 (1) | 6 (1) |  |
| ABS | 406 (7) | 346 (10) |  |  |  |
| SAN | 31 (2) | 2 (2) |  |  |  |
| PC | 160 (7) | 346 (9) | 32 (2) |  |  |
| EVA | 145 (8) | 20 (4) | 9 (2) |  | 2 (1) |

## Largest melting peak on heating, C

One value per laboratory (the median of its runs), read by a program: largest endothermic peak above a straight line. Where the source does not say which way heat release points, the largest peak of either direction is taken. That can pick up cold crystallisation (PET near 129 C) or cooling, so read the median, not the ends. Amorphous plastics have none, so PS, ABS, PC, PETG are left out.

| grade | laboratories | lowest | median | highest |
|---|---|---|---|---|
| HDPE | 3 | 131 | 131 | 134 |
| LDPE | 2 | 111 | 111 | 111 |
| LLDPE | 1 | 119 | 119 | 119 |
| UHMWPE | 1 | 134 | 134 | 134 |
| PP | 7 | 142 | 164 | 168 |
| PA6 | 1 | 222 | 222 | 222 |
| PA66 | 1 | 264 | 264 | 264 |
| PET | 7 | 129 | 247 | 254 |
| PBT | 2 | 222 | 224 | 226 |
| PBAT | 1 | 85 | 85 | 85 |

## Polymer blends with stated weight fractions

| blend | weight % tried | infrared | Raman | DSC | TGA | diffraction | laboratories |
|---|---|---|---|---|---|---|---|
| Alcell organosolv hardwood lignin + TPU | 50/50, 60/40, 65/35, 70/30, 80/20, 85/15, 90/10 | 4 |  |  | 3 |  | 1 |
| EVA + PHBV | 25/75, 50/50, 75/25 | 9 |  | 45 |  | 6 | 1 |
| HDPE + PP | 30/70, 69/30, 70/30 |  |  | 24 |  |  | 1 |
| HDPE + hydrogenated polybutadiene E12 | 50/50, 75/25 |  |  | 2 |  |  | 1 |
| HDPE + hydrogenated polybutadiene E19 | 50/50, 75/25 |  |  | 2 |  |  | 1 |
| HDPE + hydrogenated polybutadiene E30 | 50/50, 75/25 |  |  | 2 |  |  | 1 |
| HDPE + hydrogenated polybutadiene E35 | 50/50, 75/25 |  |  | 3 |  |  | 1 |
| HDPE + hydrogenated polybutadiene E65 | 50/50, 75/25 |  |  | 3 |  |  | 1 |
| P3HT + PCBM | 70/30, 80/20, 85/15, 90/10, 95/5 |  |  | 10 |  |  | 1 |
| PA + cellulose + elastane | 36/57/7 |  |  |  | 1 |  | 1 |
| PA + elastane | 90/10, 92/8, 95/5 | 3 |  |  | 4 |  | 2 |
| PA6 + PA66 | 10/90, 20/80, 30/70, 40/60, 50/50, 60/40, 70/30, 80/20, 90/10 |  |  | 19 |  |  | 1 |
| PA6 + PA66 + carbon nanotubes | 10/89/1, 20/79/1, 30/69/1, 40/59/1, 50/50/1, 59/40/1, 69/30/1, 79/20/1, 89/10/1 |  |  | 14 |  |  | 1 |
| PAN + cellulose | 80/20 | 1 |  |  |  |  | 1 |
| PAN + cellulose (bamboo) | 80/20 |  |  |  | 1 |  | 1 |
| PBF + epoxidised natural rubber | 50/50, 75/25, 90/10 | 3 |  | 6 | 3 |  | 1 |
| PCL + PEG | 75/25 | 2 |  | 4 |  | 1 | 1 |
| PCL + PEG + PEO | 67/16/16 | 2 |  | 4 |  | 1 | 1 |
| PCL + PEO | 75/25 | 2 |  | 4 |  | 1 | 1 |
| PEF + epoxidised natural rubber | 50/50, 75/25, 90/10 | 3 |  | 3 | 3 |  | 1 |
| PEG + PLA | 10/90, 6/94, 8/92 |  |  | 3 |  |  | 1 |
| PEO + PLLA | 10/90, 15/85, 20/80, 25/75, 30/70 |  |  | 50 |  |  | 1 |
| PET + cellulose | 20/80 |  |  |  | 1 |  | 1 |
| PET + wool | 58/42 | 1 |  |  | 1 |  | 2 |
| PP + PS | 76/19, 78/19, 78/20, 79/20, 80/20 |  |  | 32 |  |  | 1 |
| SBS + cellulose nanocrystals | 85/15, 90/10, 95/5 | 11 |  |  |  |  | 1 |
| TPU + hydroxypropyl kraft hardwood lignin | 10/90, 15/85, 20/80, 30/70, 35/65, 40/60, 50/50 | 5 |  |  | 3 |  | 1 |

305 records. Another 210 records are blends whose fractions the source does not give.
