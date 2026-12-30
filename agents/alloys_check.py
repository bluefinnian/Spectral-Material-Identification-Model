"""Second published source for a sample of the grade limits in agents/alloys.py -> data/alloys_check.csv, one row per element that both sources limit.

python -m agents.alloys_check      prints every difference
A difference isn't always an error: standards bodies and editions differ. REASON says what was decided where the gap is large enough to matter.
"""
import csv
from pathlib import Path

from .alloys import GRADES, limits, ranges

WIKI = "https://en.wikipedia.org/wiki/"
SECOND = [
    (WIKI + "Aluminium_alloy", """
1050: Si<.25 Fe<.4 Cu<.05 Mn<.05 Mg<.05
1060: Si<.25 Fe<.35 Cu<.05 Mn<.028 Mg<.03 Zn<.05 Ti<.028
1100: Cu.05-.2 Mn<.05 Zn<.1
2014: Si.5-1.2 Fe<.7 Cu3.9-5 Mn.4-1.2 Mg.2-.8 Cr<.1 Zn<.25 Ti<.15
2024: Si<.5 Fe<.5 Cu3.8-4.9 Mn.3-.9 Mg1.2-1.8 Cr<.1 Zn<.25 Ti<.15
2219: Si<.2 Fe<.3 Cu5.8-6.8 Mn.2-.4 Mg<.02 Zn<.1 Ti.02-.1 Zr.1-.25
3003: Si<.6 Fe<.7 Cu.05-.2 Mn1-1.5 Zn<.1
3004: Si<.3 Fe<.7 Cu<.25 Mn1-1.5 Mg.8-1.3 Zn<.25
4043: Si4.5-6 Fe<.8 Cu<.3 Mn<.05 Mg<.05 Zn<.1 Ti<.2
5005: Si<.3 Fe<.7 Cu<.2 Mn<.2 Mg.5-1.1 Cr<.1 Zn<.25
5052: Si<.25 Fe<.4 Cu<.1 Mn<.1 Mg2.2-2.8 Cr.15-.35 Zn<.1
5083: Si<.4 Fe<.4 Cu<.1 Mn.4-1 Mg4-4.9 Cr.05-.25 Zn<.25 Ti<.15
5086: Si<.4 Fe<.5 Cu<.1 Mn.2-.7 Mg3.5-4.5 Cr.05-.25 Zn<.25 Ti<.15
5154: Si<.25 Fe<.4 Cu<.1 Mn<.1 Mg3.1-3.9 Cr.15-.35 Zn<.2 Ti<.2
5454: Si<.25 Fe<.4 Cu<.1 Mn.5-1 Mg2.4-3 Cr.05-.2 Zn<.25 Ti<.2
5456: Si<.25 Fe<.4 Cu<.1 Mn.5-1 Mg4.7-5.5 Cr.05-.2 Zn<.25 Ti<.2
5754: Si<.4 Fe<.4 Cu<.1 Mn<.5 Mg2.6-3.6 Cr<.3 Zn<.2 Ti<.15
6060: Si.3-.6 Fe.1-.3 Cu<.1 Mn<.1 Mg.35-.6 Cr<.05 Zn<.15 Ti<.1
6061: Si.4-.8 Fe<.7 Cu.15-.4 Mn<.15 Mg.8-1.2 Cr.04-.35 Zn<.25 Ti<.15
6063: Si.2-.6 Fe<.35 Cu<.1 Mn<.1 Mg.45-.9 Cr<.1 Zn<.1 Ti<.1
6082: Si.7-1.3 Fe<.5 Cu<.1 Mn.4-1 Mg.6-1.2 Cr<.25 Zn<.2 Ti<.1
6262: Si.4-.8 Fe<.7 Cu.15-.4 Mn<.15 Mg.8-1.2 Cr.04-.14 Zn<.25 Ti<.15 Bi.4-.7 Pb.4-.7
7075: Si<.4 Fe<.5 Cu1.2-2 Mn<.3 Mg2.1-2.9 Cr.18-.28 Zn5.1-6.1 Ti<.2"""),
    ("https://www.industry.gov.au/sites/default/files/adc/public-record/non-confidential_attachments_a-3.3.4_-_capral-alloyspec-brochure_may2019.pdf", """
1350: Si<.1 Fe<.4 Cu<.05 Mn<.01 Cr<.01 Zn<.05
2011: Si<.4 Fe<.7 Cu5-6 Zn<.3
6005A: Si.5-.9 Fe<.35 Cu<.3 Mn<.5 Mg.4-.7 Cr<.3 Zn<.2 Ti<.1
6101: Si.3-.7 Fe<.5 Cu<.1 Mn<.03 Mg.35-.8 Cr<.03 Zn<.1
6351: Si.7-1.3 Fe<.5 Cu<.1 Mn.4-.8 Mg.4-.8 Zn<.2 Ti<.2"""),
    ("https://www.azom.com/article.aspx?ArticleID=6695", """
319.0: Si5.5-6.5 Fe<1 Cu3-4 Mn<.5 Mg<.1 Ni<.35 Zn<1 Ti<.25
332.0: Si8.5-10.5 Fe<1.2 Cu2-4 Mn<.5 Mg.5-1.5 Ni<.5 Zn<1 Ti<.25
356.0: Si6.5-7.5 Fe<.6 Cu<.25 Mn<.35 Mg.2-.45 Zn<.35 Ti<.25
A356.0: Si6.5-7.5 Fe<.2 Cu<.2 Mn<.1 Mg.25-.45 Zn<.1 Ti<.2
A357.0: Si6.5-7.5 Fe<.2 Cu<.2 Mn<.1 Mg.4-.7 Zn<.1 Ti.04-.2
443.0: Si4.5-6 Fe<.8 Cu<.6 Mn<.5 Mg<.05 Cr<.25 Zn<.5 Ti<.25
535.0: Si<.15 Fe<.15 Cu<.05 Mn.1-.25 Mg6.2-7.5 Ti.1-.25"""),
    ("https://summitsteel.com/steel-resources_summit-steel-corp/chemical-ranges/alloy-steel/", """
1008: C<.1 Mn.3-.5
1010: C.08-.13 Mn.3-.6
1018: C.15-.2 Mn.6-.9
1020: C.18-.23 Mn.3-.6
1045: C.43-.5 Mn.6-.9
SAE 1060: C.55-.65 Mn.6-.9
1080: C.75-.88 Mn.6-.9
1095: C.9-1.03 Mn.3-.5
1117: C.14-.2 Mn1.3-1.6 S.08-.13
1144: C.4-.48 Mn1.35-1.65 S.24-.33
1215: C<.09 Mn.75-1.05 P.04-.09 S.26-.35
1541: C.36-.44 Mn1.35-1.65"""),
    ("https://tubingchina.com/Chemical-Analysis-of-Alloy-Steel.htm", """
4130: C.28-.33 Mn.4-.6 Si.2-.35 Cr.8-1.1 Mo.15-.25
4140: C.38-.43 Mn.75-1 Si.2-.35 Cr.8-1.1 Mo.15-.25
4150: C.48-.53 Mn.75-1 Si.2-.35 Cr.8-1.1 Mo.15-.25
4320: C.17-.22 Mn.45-.65 Si.2-.35 Ni1.65-2 Cr.4-.6 Mo.2-.3
4340: C.38-.43 Mn.6-.8 Si.2-.35 Ni1.65-2 Cr.7-.9 Mo.2-.3
4620: C.17-.22 Mn.45-.65 Si.2-.35 Ni1.65-2 Mo.2-.3
4820: C.18-.23 Mn.5-.7 Si.2-.35 Ni3.25-3.75 Mo.2-.3
5120: C.17-.22 Mn.7-.9 Si.2-.35 Cr.7-.9
5140: C.38-.43 Mn.7-.9 Si.2-.35 Cr.7-.9
6150: C.48-.53 Mn.7-.9 Si.2-.35 Cr.8-1.1
8620: C.18-.23 Mn.7-.9 Si.2-.35 Ni.4-.7 Cr.4-.6 Mo.15-.25
8640: C.38-.43 Mn.75-1 Si.2-.35 Ni.4-.7 Cr.4-.6 Mo.15-.25
8740: C.38-.43 Mn.75-1 Si.2-.35 Ni.4-.7 Cr.4-.6 Mo.2-.3
9260: C.56-.64 Mn.75-1 Si1.8-2.2"""),
    (WIKI + "SAE_steel_grades", """
201: C<.15 Mn5.5-7.5 Cr16-18 Ni3.5-5.5 N<.25
301: C<.15 Mn<2 Cr16-18 Ni6-8
303: C<.15 Mn<2 Cr17-19 Ni8-10 Mo<.6
304: C<.08 Mn<2 Si<.75 Cr18-20 Ni8-10.5 N<.1
316: C<.08 Mn<2 Si<.75 Cr16-18 Ni10-14 Mo2-3 N<.1
321: C<.08 Mn<2 Cr17-19 Ni9-12 N<.1
347: C<.08 Mn<2 Cr17-19 Ni9-13
409: Mn<1 Cr10.5-11.75 Ni<.5
410: Mn<1 Cr11.5-13.5 Ni<.75
416: C<.15 Mn<1.25 Cr12-14
420: Mn<1 Cr12-14
430: C<.12 Mn<1 Si<1 Cr16-18 Ni<.75
440C: C.95-1.2 Mn<1 Cr16-18 Mo<.75
17-4 PH: C<.07 Mn<1 Si<1 Cr15-17 Ni3-5 Cu3-5"""),
    (WIKI + "Duplex_stainless_steel", """
2304: Mn<2 Cr22-24.5 Ni3.5-5.5 Mo.1-.6 Cu.1-.6 N.05-.2
2507: Mn<2 Cr24-26 Ni6-8 Mo3-4.5 N.24-.35"""),
    ("https://www.atimaterials.com/Products/Documents/datasheets/stainless-specialty-steel/superaustenitic/ati_904l_tds_en_v1.pdf", """
904L: C<.02 Mn<2 Si<1 Cr19-23 Ni23-28 Mo4-5 Cu1-2"""),
    ("https://www.azom.com/article.aspx?ArticleID=6138", """
A2: C.95-1.05 Mn<1 Si<.5 Cr4.75-5.5 Ni<.3 Mo.9-1.4 V.15-.5
A6: C.65-.75 Mn1.8-2.5 Si<.5 Cr.9-1.2 Ni<.3 Mo.9-1.4
D2: C1.4-1.6 Mn<.6 Si<.6 Cr11-13 Ni<.3 Mo.7-1.2 V<1.1
H11: C.33-.43 Mn.2-.5 Si.8-1.2 Cr4.75-5.5 Mo1.1-1.6 V.3-.6
H13: C.32-.45 Mn.2-.5 Si.8-1.2 Cr4.75-5.5 Mo1.1-1.75 V.8-1.2
M2: C.78-.88 Mn.15-.4 Si.2-.45 Cr3.75-4.5 Ni<.3 Mo4.5-5.5 V1.75-2.2 W5.5-6.75
O1: C.85-1 Mn1-1.4 Si<.5 Cr.4-.6 Ni<.3 W.4-.6 V<.3
S7: C.45-.55 Mn.2-.9 Si.2-1 Cr3-3.5 Mo1.3-1.8"""),
    ("https://www.concast.com/files/wrought_chem_comp.pdf", """
C26000: Cu68.5-71.5 Pb<.07 Fe<.05
C31400: Cu87.5-90.5 Pb1.3-2.5 Fe<.1
C46400: Cu59-62 Pb<.2 Fe<.1 Sn.5-1
C51000: Sn4.2-5.8 Pb<.05 Zn<.3 Fe<.1 P.03-.35
C52100: Sn7-9 Pb<.05 Zn<.2 Fe<.1 P.03-.35
C54400: Sn3.5-4.5 Pb3-4 Zn1.5-4.5 Fe<.1 P.01-.5
C64200: Al6.3-7.6 Fe<.3 Ni<.25 Sn<.2 Zn<.5 Pb<.05"""),
    ("https://www.azom.com/article.aspx?ArticleID=6789", """
C21000: Cu94-96 Fe<.05 Pb<.05
C22000: Cu89-91 Fe<.05 Pb<.05
C23000: Cu84-86 Fe<.05 Pb<.06"""),
    ("https://hghouston.com/archive/material-property-data/copper-and-copper-alloys/downhole-environments/table-1", """
C18200: Cr.6-1.2
C36000: Cu60-63 Pb2.5-3.7
C44300: Cu70-73 Sn.9-1.2 As.02-.1
C70600: Fe1-1.8 Ni9-11 Zn<1 Pb<.05 Mn<1
C71000: Fe<1 Ni19-23 Zn<1 Pb<.05 Mn<1
C71500: Fe.4-.7 Ni29-33 Zn<1 Pb<.05 Mn<1"""),
    ("https://continentalsteel.com/wp-content/uploads/nickel-and-high-temp-alloys-letter-1.pdf", """
Inconel 600: Cr14.7-17 Fe6-10 Mn<1 Si<.5
Inconel 601: Al1-1.7 Cr21-25 Ni58-63 Mn<1
Inconel 617: Co10-15 Cr20-24 Mo8-10 Al.8-1.5 Fe<3
Inconel 625: Cr20-23 Nb3.15-4.15 Fe<5
Inconel 718: Cr17-21 Ni50-55 Nb4.75-5.5 Mo2.8-3.3 Ti.65-1.15 Al.2-.8
Inconel X-750: Cr14-17 Fe5-9 Ti2.25-2.75 Nb.7-1.2 Al.4-1
Alloy C-276: Cr14.5-16.5 Mo15-17 Fe4-7 W3-4.5 Co<2.5
Hastelloy X: Cr20.5-23 Fe17-20 Mo8-10 Co.5-2.5 W.2-1
Incoloy 825: Cr19.5-23.5 Ni38-46 Mo2.5-3.5 Cu1.5-3 Ti.6-1.2"""),
    ("https://www.azom.com/article.aspx?ArticleID=6280", """
C27000: Cu63-68.5 Pb<.09 Fe<.07
C27200: Cu62-65 Pb<.07 Fe<.07
C28000: Cu59-63 Pb<.09 Fe<.07"""),
    ("https://www.concast.com/files/wrought_chem_comp.pdf", """
C24000: Cu78.5-81.5 Pb<.05 Fe<.05"""),
    ("https://www.azom.com/article.aspx?ArticleID=6287", """
C33000: Cu65-68 Pb.25-.7 Fe<.07
C35300: Cu60-63 Pb1.5-2.5 Fe<.15
C37700: Cu58-61 Pb1.5-2.5 Fe<.3
C38000: Cu55-60 Pb1.5-2.5 Fe<.35 Al<.5 Sn<.3
C38500: Cu55-59 Pb2.5-3.5 Fe<.35"""),
    ("https://www.azom.com/article.aspx?ArticleID=6274", """
C93200: Cu81-85 Sn6.3-7.5 Pb6-8 Zn1-4 Fe<.2 Ni<1
C93700: Cu78-82 Sn9-11 Pb8-11 Zn<.8 Ni<.5"""),
    ("https://www.concast.com/files/C90300.pdf", """
C90300: Cu86-89 Pb<.3 Sn7.5-9 Zn3-5 Fe<.2 Ni<1"""),
    ("https://www.azom.com/article.aspx?ArticleID=6419", """
C52400: Sn9-11 P.03-.35 Zn<.2 Fe<.1 Pb<.05"""),
    ("https://www.azom.com/article.aspx?ArticleID=6743", """
5160: C.56-.64 Mn.75-1 Si.15-.3 Cr.7-.9"""),
    ("https://www.azom.com/article.aspx?ArticleID=6704", """
52100: C.98-1.1 Mn.25-.45 Si.15-.3 Cr1.3-1.6"""),
    ("https://www.azom.com/article.aspx?ArticleID=6768", """
4118: C.18-.23 Mn.7-.9 Si.15-.35 Cr.4-.6 Mo.08-.15"""),
    ("https://www.azom.com/article.aspx?ArticleID=6748", """
1340: C.38-.43 Mn1.6-1.9 Si.15-.35"""),
    ("https://doi.org/10.5281/zenodo.17704410", """
309S: C<.08 Mn<2 Si<.75 Cr22-24 Ni12-15
310S: C<.08 Mn<2 Si<1.5 Cr24-26 Ni19-22
317L: C<.03 Mn<2 Si<.75 Cr18-20 Ni11-15 Mo3-4 N<.1"""),
    ("https://www.azom.com/article.aspx?ArticleID=6617", """
2618: Cu1.9-2.7 Si<.25 Fe.9-1.3 Mg1.3-1.8 Ti.04-.1 Ni.9-1.2"""),
    ("https://www.nipponsteel.com/en/product/titan/feature/pdf/T001en_16-23.pdf", """
Ti grade 1: C<.08 O<.18 N<.03 Fe<.2
Ti grade 2: C<.08 O<.25 N<.03 Fe<.3
Ti grade 4: C<.08 O<.4 N<.05 Fe<.5
Ti-6Al-4V: Al5.5-6.75 V3.5-4.5 Fe<.4 O<.2 N<.05 C<.08
Ti-3Al-2.5V: Al2.5-3.5 V2-3 Fe<.25 O<.15 N<.03 C<.08"""),
    # an older handbook of the same maker: catches a misreading, but isn't an independent source
    ("https://ncsx.pppl.gov/NCSX_Engineering/CloseOut_Documentation/Kalish/Job1354/Backup_Documentation/Materials/HuntingtonAlloys%20Part%201.pdf", """
Nickel 200: Cu<.25 Fe<.4 Mn<.35 Si<.35
Monel 400: Cu28-34 Fe<2.5 Mn<2 C<.3 Si<.5
Monel K-500: Cu27-33 Al2.3-3.15 Ti.35-.85 Fe<2 C<.25 Mn<1.5 Si<.5
Inconel 690: Cr27-31 Fe7-11 C<.05 Mn<.5 Si<.5 Cu<.5
Incoloy 800: Ni30-35 Cr19-23 C<.1 Mn<1.5 Si<1 Cu<.75 Al.15-.6 Ti.15-.6
Incoloy 903: Ni36-40 Co13-17 Al.3-1.15 Ti1.2-1.85 Nb2.4-3.5"""),
    ("https://archive.tms.org/Communities/FTAttachments/superalloystable_wroughtcomp.pdf", """
Waspaloy: Fe<2 Cr18-21 Ti2.75-3.25 Co12-15 Mo3.5-5 C.02-.1 Mn<1 Si<.75 Al1.2-1.6 Cu<.5"""),
    (WIKI + "Zamak", """
Zamak 2: Al3.5-4.3 Cu2.6-2.9 Mg.025-.05 Fe<.1
Zamak 3: Al3.5-4.3 Cu<.25 Mg.025-.05 Fe<.1
Zamak 5: Al3.5-4.3 Cu.75-1.25 Mg.03-.06 Fe<.1
Zamak 7: Al3.5-4.3 Cu<.25 Mg.005-.02 Fe<.075"""),
    ("https://cmpgroup.net/?p=4249", """
ZA-8: Al8-8.8 Mg.015-.03 Cu.8-1.3 Fe<.075"""),
    ("https://www.azom.com/article.aspx?ArticleID=6741", """
AZ31B: Al2.5-3.5 Zn.6-1.4
AM50A: Al4.4-5.4 Mn.26-.6 Zn<.22 Si<.1
AM60B: Al5.5-6.5 Mn.25-.6 Zn<.22 Si<.1
AS41B: Al3.5-5 Zn<.12 Si.5-1.5"""),
]
REASON = {
    ("1117", "Mn"): "kept: the second page prints the manganese of 1118",
    ("304", "Ni"): "kept: the maker's sheet allows 12, newer editions 10.5",
}


def compare():
    for url, block in SECOND:
        for line in block.strip().splitlines():
            g, text = line.split(": "); ours = ranges(g)
            for e, b in limits(text).items():
                if e in ours:
                    a = ours[e]; gap = max(abs(a[0] - b[0]), abs(a[1] - b[1]))
                    yield dict(grade=g, element=e, min_used=a[0], max_used=a[1], min_second=b[0], max_second=b[1], same=gap <= .0051, note=REASON.get((g, e), ""), second_source=url)


def main():
    rows = list(compare())
    with open(Path(__file__).parents[1] / "data/alloys_check.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
    for r in rows:
        if not r["same"]:
            print(*list(r.values())[:6], r["note"])
    print(len({r["grade"] for r in rows}), "of", len(GRADES), "grades,", len(rows), "limits,", sum(r["same"] for r in rows), "the same")


if __name__ == "__main__":
    main()
