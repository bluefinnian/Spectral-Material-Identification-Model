# Lookalikes and blends

Written by `python -m agents.lookalikes`. Measured records only; spectra whose label comes from a library match are left out.

## Grades: records (laboratories)

A grade is counted only where the source names it. Sources stand for laboratories, except where several are known to share one.

| grade | infrared | Raman | DSC | TGA | diffraction |
|---|---|---|---|---|---|
| HDPE | 1,567 (13) | 424 (11) | 161 (8) | 18 (4) | 3 (2) |
| LDPE | 1,493 (15) | 325 (8) | 233 (8) | 15 (7) | 2 (2) |
| LLDPE | 42 (2) | 1 (1) | 11 (2) |  |  |
| MDPE | 35 (2) |  |  |  |  |
| ULDPE | 43 (2) |  |  |  |  |
| UHMWPE | 25 (2) | 5 (2) | 1 (1) | 1 (1) |  |
| PP | 2,922 (23) | 698 (19) | 216 (12) | 34 (6) | 9 (4) |
| PA6 | 141 (8) | 23 (5) | 81 (4) | 4 (3) | 2 (1) |
| PA66 | 111 (5) | 11 (3) | 38 (2) | 3 (2) |  |
| PA11 | 20 (2) | 1 (1) |  |  |  |
| PA12 | 45 (3) | 12 (3) |  |  |  |
| PET | 2,424 (24) | 646 (17) | 124 (10) | 12 (4) | 2 (2) |
| PETG | 62 (3) | 5 (3) | 63 (1) |  |  |
| PBT | 48 (3) | 6 (4) | 27 (4) | 3 (1) |  |
| PBAT | 90 (4) | 2 (2) | 21 (1) | 1 (1) | 1 (1) |
| PS | 2,082 (20) | 628 (18) | 83 (2) | 11 (2) | 3 (3) |
| HIPS | 8 (1) |  | 18 (1) | 6 (1) |  |
| ABS | 454 (11) | 427 (11) | 55 (2) | 8 (2) |  |
| SAN | 55 (3) | 2 (2) | 18 (1) | 2 (1) |  |
| PC | 220 (8) | 246 (9) | 50 (3) | 3 (1) |  |
| EVA | 253 (9) | 20 (4) | 83 (4) | 7 (1) | 2 (1) |

## Largest melting peak on heating, C

One value per laboratory (the median of its runs), read by a program: largest endothermic peak above a straight line. Where the source does not say which way heat release points, the largest peak of either direction is taken. That can pick up cold crystallisation (PET near 129 C) or cooling, so read the median, not the ends. Amorphous plastics have none, so PS, ABS, PC, PETG are left out.

| grade | laboratories | lowest | median | highest |
|---|---|---|---|---|
| HDPE | 7 | 131 | 132 | 134 |
| LDPE | 6 | 110 | 112 | 116 |
| LLDPE | 1 | 119 | 119 | 119 |
| UHMWPE | 1 | 134 | 134 | 134 |
| PP | 10 | 142 | 163 | 168 |
| PA6 | 3 | 204 | 220 | 222 |
| PA66 | 2 | 260 | 262 | 264 |
| PET | 10 | 129 | 248 | 254 |
| PBT | 4 | 222 | 224 | 227 |
| PBAT | 1 | 85 | 85 | 85 |

## Polymer blends with stated weight fractions

| blend | weight % tried | infrared | Raman | DSC | TGA | diffraction | laboratories |
|---|---|---|---|---|---|---|---|
| ABS + PET | 50/50 |  |  | 2 |  |  | 1 |
| Alcell organosolv hardwood lignin + TPU | 50/50, 60/40, 65/35, 70/30, 80/20, 85/15, 90/10 | 4 |  |  | 3 |  | 1 |
| EVA + PHBV | 25/75, 50/50, 75/25 | 9 |  | 45 |  | 6 | 1 |
| HDPE + PLA | 30/70, 50/50 | 1 |  | 6 | 2 |  | 1 |
| HDPE + PP | 30/70, 45/55, 69/30, 70/30 | 2 |  | 24 |  |  | 2 |
| HDPE + PS | 50/50 |  |  | 4 |  |  | 1 |
| HDPE + hydrogenated polybutadiene E12 | 50/50, 75/25 |  |  | 2 |  |  | 1 |
| HDPE + hydrogenated polybutadiene E19 | 50/50, 75/25 |  |  | 2 |  |  | 1 |
| HDPE + hydrogenated polybutadiene E30 | 50/50, 75/25 |  |  | 2 |  |  | 1 |
| HDPE + hydrogenated polybutadiene E35 | 50/50, 75/25 |  |  | 3 |  |  | 1 |
| HDPE + hydrogenated polybutadiene E65 | 50/50, 75/25 |  |  | 3 |  |  | 1 |
| HDPE + tyre rubber | 90/10 |  |  | 2 | 1 |  | 1 |
| LDPE + PMMA | 20/80, 40/60, 50/50, 60/40, 80/20 |  |  | 10 |  |  | 1 |
| P3HT + PCBM | 70/30, 80/20, 85/15, 90/10, 95/5 |  |  | 10 |  |  | 1 |
| PA + cellulose + elastane | 36/57/7 |  |  |  | 1 |  | 1 |
| PA + elastane | 90/10, 92/8, 95/5 | 3 |  |  | 4 |  | 2 |
| PA6 + PA66 | 10/90, 20/80, 30/70, 40/60, 50/50, 60/40, 70/30, 80/20, 90/10 |  |  | 19 |  |  | 1 |
| PA6 + PA66 + carbon nanotubes | 10/89/1, 20/79/1, 30/69/1, 40/59/1, 50/50/1, 59/40/1, 69/30/1, 79/20/1, 89/10/1 |  |  | 14 |  |  | 1 |
| PAN + cellulose | 80/20 | 1 |  |  |  |  | 1 |
| PAN + cellulose (bamboo) | 80/20 |  |  |  | 1 |  | 1 |
| PBF + epoxidised natural rubber | 50/50, 75/25, 90/10 | 3 |  | 6 | 3 |  | 1 |
| PBT + PET | 50/50 |  |  | 2 |  |  | 1 |
| PBT + PLA | 50/50 |  |  | 2 |  |  | 1 |
| PCL + PEG | 75/25 | 2 |  | 4 |  | 1 | 1 |
| PCL + PEG + PEO | 67/16/16 | 2 |  | 4 |  | 1 | 1 |
| PCL + PEO | 75/25 | 2 |  | 4 |  | 1 | 1 |
| PEF + epoxidised natural rubber | 50/50, 75/25, 90/10 | 3 |  | 3 | 3 |  | 1 |
| PEG + PLA | 10/90, 6/94, 8/92 |  |  | 3 |  |  | 1 |
| PEO + PLLA | 10/90, 15/85, 20/80, 25/75, 30/70 |  |  | 50 |  |  | 1 |
| PET + PLA | 50/50 |  |  | 2 |  |  | 1 |
| PET + PP | 25/75 |  |  |  |  | 4 | 1 |
| PET + cellulose | 20/80 |  |  |  | 1 |  | 1 |
| PET + wool | 58/42 | 1 |  |  | 1 |  | 2 |
| PP + PS | 50/50, 76/19, 78/19, 78/20, 79/20, 80/20 |  |  | 35 | 1 | 2 | 2 |
| SBS + cellulose nanocrystals | 85/15, 90/10, 95/5 | 11 |  |  |  |  | 1 |
| TPU + hydroxypropyl kraft hardwood lignin | 10/90, 15/85, 20/80, 30/70, 35/65, 40/60, 50/50 | 5 |  |  | 3 |  | 1 |
| cellulose + silk | 100/0, 27/73, 49/51, 50/50, 71/29, 80/20, 85/15, 90/10, 95/5, 97/3 |  |  |  | 5 | 17 | 2 |

373 records. Another 301 records are blends whose fractions the source does not give.
