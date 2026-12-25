# Blind test protocol

Written before any part was collected or measured. Status: **pending, no part measured yet.**

## Question

Given what the tool can measure on an everyday plastic part, does it name the right plastic, and does it stay silent when it should?

## Parts

- 20 plastic parts whose material is known from a resin code or a datasheet. Aim for two each of PET, HDPE, PVC, LDPE, PP, PS, PC, PMMA, nylon and ABS.
- Up to 10 filled or blended parts (P21 to P30) with a stated composition. They are scored apart from the 20.
- A resin code is weak evidence for "7" and for black or painted parts. For those use a datasheet, or leave the part out.
- Parts are numbered P01 to P30 in random order **before** measuring, so the number says nothing about the material.

## Steps, in this order

1. Fill in `blind/answers.csv`: material, evidence, and how you broke the part. Keep it closed from then on. No code reads it before step 6.
2. Run `python -m fa.blind freeze`. It stores checksums of the models, the rules, the scoring script, this protocol, the detection limits and the answer key. From here nothing may change.
3. Break the parts and measure what you get instrument time for. Put each part in `blind/parts/P01/` with a `case.json` and its files. In `case.json` never write the material, not even in a file name. A measurement you couldn't make is simply absent, and the report then says "not measured".
4. Run `python -m fa.guard`. It checks that no blind file is in any training set.
5. Run `python -m fa.blind predict` once. It writes `blind/predictions.csv` and one report for each part.
6. Run `python -m fa.blind score` once. It refuses if anything changed since step 2, and it refuses a second time.

If a file has to be corrected after step 5 (a wrong export, say), write what and why in `blind/deviations.md` **before** scoring. The summary must repeat it.

## Metrics, fixed now

Counted over the 20 single-material parts:

| Metric | Definition |
|---|---|
| Accuracy on answered cases | right answers / answers given, with a 95 % Wilson interval |
| Abstain rate | (ABSTAIN + CONFLICT) / parts with at least one usable measurement |
| Justified abstentions | abstentions where the first-ranked guess was wrong, or the material was never taught to any channel measured / all abstentions |

- **Right** means the same class as the key: HDPE and LDPE both count as PE, and any nylon counts as PA, because the tool does not separate grades. When DSC was run, its grade hint (HDPE or LDPE, PA6 or PA66) is reported beside the score and never changes it.
- For a CONFLICT the first-ranked guess is that of the most confident single measurement.
- A part with no spectrum or thermal curve is **not measured**. It is listed, and it is in no denominator.
- Every miss is named: part, true material, answer, probability, measurements used.
- The fracture mode is scored as a second result, against how the part was broken: accuracy on answered images and abstain rate. A single overload by hand can give a crazed or a drawn surface in the same plastic, so the key holds the mode **you see**, judged with the labelling rule before step 5.

With 20 parts the interval is wide: 18 of 20 right means 70 to 97 %. The test can show that the tool is bad. It can't show that it is excellent.

## Filled and blended parts

Each has a main and a second component with a stated weight per cent. The table `blind/lod_matrix.csv` holds the detection limit for that pair from the SYNTHETIC benchmark (one infrared spectrum, components unknown). Each part lands in one cell:

| | Second component reported | Not reported |
|---|---|---|
| At or above the limit | limit supported | **limit too optimistic** |
| Below the limit | limit too cautious, or a false alarm | limit supported |

"Reported" means the tool said mixture and named the right second component. For a mineral filler a TGA residue within 5 points of the stated content also counts, and is listed as TGA, not infrared. Limits are shares of the infrared signal and the key is in weight per cent. The two are compared as they are, and the summary says so. A pair with no limit in the table is listed and not scored.

## Rules

- No blind image or spectrum ever enters training, calibration, a threshold or a library, before or after the test.
- One scoring. If the tool is changed later, it needs new parts.
- The result opens the summary, whatever it shows.
