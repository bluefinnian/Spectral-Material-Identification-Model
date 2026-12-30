"""Published composition ranges (wt %) for common alloy grades, one citation per grade -> data/alloys.csv.

(lo, hi) is a stated range, (0, hi) a stated maximum, "bal" the balance element. Where a sheet prints a single figure instead of a
range the entry is marked nominal=True and gets the stated value plus or minus 10 % (at least 0.1 wt %), which is this file's own
widening and not a published limit. The grades in BLOCKS were read from the cited sheets through a page reader and
checked for plausibility; agents/alloys_check.py compares about half of the table with a second source.
"""
import csv, re
from pathlib import Path

TEAL = "https://www.aluminum.org/sites/default/files/2021-11/TealSheet.pdf"
BAR = "https://timkensteel.com/what-we-make/high-performance-steel/-/media/Files/Practical_Data_Metallurgists.ashx.pdf"
CLF = "https://d1io3yog0oux5.cloudfront.net/_7ce3a04c09e74bf31ff5f89fc888db25/clevelandcliffs/db/1190/"
SMC = "https://www.specialmetals.com/documents/nickel-alloy-handbook.pdf"
BRASS = "https://datasheets.copper.org/wrought-brasses.pdf"
BRONZE = "https://uns.copper.org/wrought/bronzes.php"
DIE = "https://www.dynacast.com/die-cast-metal-properties"
_ST = dict(P=(0, .040), S=(0, .050))
_AL = dict(P=(0, .035), S=(0, .040), Si=(.15, .35))

GRADES = {  # grade: (family, balance element, ranges, citation, nominal)
    "1100": ("Al", "Al", dict(Cu=(.05, .20), Mn=(0, .05), Zn=(0, .10), Si=(0, .95), Fe=(0, .95)), TEAL),
    "2024": ("Al", "Al", dict(Si=(0, .5), Fe=(0, .5), Cu=(3.8, 4.9), Mn=(.3, .9), Mg=(1.2, 1.8), Cr=(0, .1), Zn=(0, .25), Ti=(0, .15)), TEAL),
    "3003": ("Al", "Al", dict(Si=(0, .6), Fe=(0, .7), Cu=(.05, .2), Mn=(1.0, 1.5), Zn=(0, .1)), TEAL),
    "5052": ("Al", "Al", dict(Si=(0, .25), Fe=(0, .4), Cu=(0, .1), Mn=(0, .1), Mg=(2.2, 2.8), Cr=(.15, .35), Zn=(0, .1)), TEAL),
    "5083": ("Al", "Al", dict(Si=(0, .4), Fe=(0, .4), Cu=(0, .1), Mn=(.4, 1.0), Mg=(4.0, 4.9), Cr=(.05, .25), Zn=(0, .25), Ti=(0, .15)), TEAL),
    "6061": ("Al", "Al", dict(Si=(.4, .8), Fe=(0, .7), Cu=(.15, .4), Mn=(0, .15), Mg=(.8, 1.2), Cr=(.04, .35), Zn=(0, .25), Ti=(0, .15)), TEAL),
    "6063": ("Al", "Al", dict(Si=(.2, .6), Fe=(0, .35), Cu=(0, .1), Mn=(0, .1), Mg=(.45, .9), Cr=(0, .1), Zn=(0, .1), Ti=(0, .1)), TEAL),
    "6082": ("Al", "Al", dict(Si=(.7, 1.3), Fe=(0, .5), Cu=(0, .1), Mn=(.4, 1.0), Mg=(.6, 1.2), Cr=(0, .25), Zn=(0, .2), Ti=(0, .1)), TEAL),
    "7050": ("Al", "Al", dict(Si=(0, .12), Fe=(0, .15), Cu=(2.0, 2.6), Mn=(0, .1), Mg=(1.9, 2.6), Cr=(0, .04), Zn=(5.7, 6.7), Ti=(0, .06)), TEAL),
    "7075": ("Al", "Al", dict(Si=(0, .4), Fe=(0, .5), Cu=(1.2, 2.0), Mn=(0, .3), Mg=(2.1, 2.9), Cr=(.18, .28), Zn=(5.1, 6.1), Ti=(0, .2)), TEAL),
    "A380": ("Al", "Al", dict(Cu=(3.0, 4.0), Si=(7.5, 9.5), Mg=(0, .1), Fe=(0, 1.3), Mn=(0, .5), Ni=(0, .5), Sn=(0, .35), Zn=(0, 3.0)), DIE),
    "1018": ("steel", "Fe", dict(C=(.15, .20), Mn=(.6, .9), **_ST), BAR),
    "1045": ("steel", "Fe", dict(C=(.43, .50), Mn=(.6, .9), **_ST), BAR),
    "1095": ("steel", "Fe", dict(C=(.90, 1.03), Mn=(.3, .5), **_ST), BAR),
    "4130": ("steel", "Fe", dict(C=(.28, .33), Mn=(.4, .6), Cr=(.8, 1.1), Ni=(0, .25), Mo=(.15, .25), **_AL), BAR),
    "4140": ("steel", "Fe", dict(C=(.38, .43), Mn=(.75, 1.0), Cr=(.8, 1.1), Ni=(0, .25), Mo=(.15, .25), **_AL), BAR),
    "4340": ("steel", "Fe", dict(C=(.38, .43), Mn=(.6, .8), Cr=(.7, .9), Ni=(1.65, 2.0), Mo=(.2, .3), **_AL), BAR),
    "8620": ("steel", "Fe", dict(C=(.18, .23), Mn=(.7, .9), Cr=(.4, .6), Ni=(.4, .7), Mo=(.15, .25), **_AL), BAR),
    "52100": ("steel", "Fe", dict(C=(.93, 1.05), Mn=(.25, .45), Cr=(1.35, 1.6), P=(0, .025), S=(0, .015)), BAR),
    "304": ("stainless", "Fe", dict(C=(0, .08), Mn=(0, 2), P=(0, .045), S=(0, .03), Si=(0, .75), Cr=(18, 20), Ni=(8, 12), N=(0, .1)), CLF + "10510/file/CLF_ProductData_304-304LSS_052021.pdf"),
    "316": ("stainless", "Fe", dict(C=(0, .08), Mn=(0, 2), P=(0, .045), S=(0, .03), Si=(0, .75), Cr=(16, 18), Ni=(10, 14), Mo=(2, 3), N=(0, .1)),
            "https://d1io3yog0oux5.cloudfront.net/_464c1f648dd1e0c96c45d68cdce1cf31/clevelandcliffs/db/1190/10513/file/CLF_ProductData_316-316LSS_052021.pdf"),
    "430": ("stainless", "Fe", dict(C=(0, .12), Mn=(0, 1), P=(0, .04), S=(0, .03), Si=(0, 1), Cr=(16, 18), Ni=(0, .75)),
            "https://www.clevelandcliffs.com/_assets/_799e54d4b8d0adcdcf958072b7e97a72/clevelandcliffs/db/1190/11606/file/CLF_ProductData_Ferritic+Automotive+Trim_022025.pdf"),
    "17-4 PH": ("stainless", "Fe", dict(C=(0, .07), Mn=(0, 1), P=(0, .04), S=(0, .03), Si=(0, 1), Cr=(15, 17.5), Ni=(3, 5), Cu=(3, 5), Nb=(.15, .45)), CLF + "10503/file/CLF_ProductData_17-4-PHSS_052021.pdf"),
    "2205": ("stainless", "Fe", dict(C=(0, .03), Mn=(0, 2), Si=(0, 1), Cr=(21, 23), Ni=(4.5, 6.5), Mo=(2.5, 3.5), N=(.1, .22)), "https://en.wikipedia.org/wiki/Duplex_stainless_steel"),
    "C23000": ("copper", "Zn", dict(Cu=(84, 86), Pb=(0, .05), Fe=(0, .05)), BRASS),
    "C26000": ("copper", "Zn", dict(Cu=(68.5, 71.5), Pb=(0, .07), Fe=(0, .05)), BRASS),
    "C28000": ("copper", "Zn", dict(Cu=(59, 63), Pb=(0, .09), Fe=(0, .07)), BRASS),
    "C36000": ("copper", "Zn", dict(Cu=(60, 63), Pb=(2.5, 3.0), Fe=(0, .35)), BRASS),
    "C51000": ("copper", "Cu", dict(Sn=(4.2, 5.8), Fe=(0, .1), Zn=(0, .3), Pb=(0, .05), P=(.03, .35)), BRONZE),
    "C61400": ("copper", "Cu", dict(Al=(6, 8), Fe=(1.5, 3.5), Pb=(0, .01), P=(0, .015)), BRONZE),
    "C65500": ("copper", "Cu", dict(Si=(2.8, 3.8), Ni=(0, .6), Fe=(0, .8), Mn=(.5, 1.3), Pb=(0, .05), Zn=(0, 1.5)), BRONZE),
    "Ti-6Al-4V": ("titanium", "Ti", dict(Al=(5.5, 6.75), V=(3.5, 4.5), Fe=(0, .3), O=(0, .2), C=(0, .08), N=(0, .05)), "https://www.smithshp.com/pdf/ti-6al-4v-grade-5.pdf"),
    "Ti grade 2": ("titanium", "Ti", dict(Fe=(0, .3), O=(0, .25), C=(0, .1), N=(0, .03)), "https://titanium.com/wp-content/uploads/2018/09/Alloy-Datasheet-Guidebook-09-20181.pdf"),
    "Monel 400": ("nickel", "Ni", dict(Cu=(28, 34), Fe=(0, 2.5), Mn=(0, 2), C=(0, .3), Si=(0, .5)), SMC),
    "Inconel 600": ("nickel", "Ni", dict(Cr=(14, 17), Fe=(6, 10), C=(0, .15), Mn=(0, 1), Si=(0, .5), Cu=(0, .5)), SMC),
    "Inconel 625": ("nickel", "Ni", dict(Cr=(20, 23), Mo=(8, 10), Nb=(3.15, 4.15), Fe=(0, 5), Co=(0, 1), Mn=(0, .5), Si=(0, .5), Al=(0, .4), Ti=(0, .4)), SMC),
    "Inconel 718": ("nickel", "Fe", dict(Ni=(50, 55), Cr=(17, 21), Nb=(4.75, 5.5), Mo=(2.8, 3.3), Ti=(.65, 1.15), Al=(.2, .8), Co=(0, 1), Mn=(0, .35), Si=(0, .35)), SMC),
    "Zamak 3": ("zinc", "Zn", dict(Al=(3.5, 4.3), Cu=(0, .25), Mg=(.02, .05), Fe=(0, .1)), DIE),
    "Zamak 5": ("zinc", "Zn", dict(Al=(3.5, 4.3), Cu=(.75, 1.25), Mg=(.03, .08), Fe=(0, .1)), DIE),
    "AZ91D": ("magnesium", "Mg", dict(Al=(8.3, 9.7), Zn=(.35, 1.0), Mn=(.15, .5), Si=(0, .1)), DIE),
}


def limits(text):
    """'Si<.25 Cu3.8-4.9 Cr22' -> {'Si': (0, .25), 'Cu': (3.8, 4.9), 'Cr': (22, 22)}; a single figure is nominal."""
    out = {}
    for e, sign, a, b in re.findall(r"([A-Z][a-z]?)(<?)([\d.]+)(?:-([\d.]+))?", text):
        out[e] = (0, float(a)) if sign else (float(a), float(b or a))
    return out


PINK = "https://www.aluminum.org/sites/default/files/2025-10/Pink%20Sheets%202025.pdf"
CAST = "https://uns.copper.org/cast/bronzes.php"
HIGH = "https://uns.copper.org/wrought/high-copper-alloys.php"
CUNI = "https://archive.copper.org/resources/properties/db/datasheets/all-alloys.pdf"
SSINA = "https://www.ssina.com/?p=1291"
TOOL = "https://www.alro.com/dataCatalog/ToolDieSteelGuidebook.pdf"
HOG = "https://www.hoganas.com/globalassets/downloads/libary/additive-manufacturing_hoganas-portfolio-for-additive-manufacturing_2853hog.pdf"
HAYNES = "https://www.haynesintl.com/alloys/alloy-portfolio_/alloy-nominal-compositions"
TI = "https://titanium.com/wp-content/uploads/2018/09/Alloy-Datasheet-Guidebook-09-20181.pdf"
MIF = "https://www.makeitfrom.com/material-properties/"
TMS = "https://archive.tms.org/Communities/FTAttachments/"

# family, balance, citation, extra limits for the whole block (a grade's own figure wins), then one grade per line; "~" marks sheets with nominal figures.
# Upper manganese limits of AZ61A, AZ80A, upper sulphur of 303, 416 and upper zirconium of ZK60A are ours, the sheets give a minimum only.
# Limits that are a formula in the sheet are written as figures: 321 Ti at least 5 x (C+N), 347 Nb at least 10 x C, 409 Ti at least 6 x (C+N), 6150 V at least .15.
BLOCKS = [
    ("Al", "Al", TEAL, "", """
1050: Si<.25 Fe<.4 Cu<.05 Mn<.05 Mg<.05 Zn<.05 Ti<.03
1060: Si<.25 Fe<.35 Cu<.05 Mn<.03 Mg<.03 Zn<.05 Ti<.03
1350: Si<.1 Fe<.4 Cu<.05 Mn<.01 Cr<.01 Zn<.05
2011: Si<.4 Fe<.7 Cu5-6 Zn<.3 Bi.2-.6 Pb.2-.6
2014: Si.5-1.2 Fe<.7 Cu3.9-5 Mn.4-1.2 Mg.2-.8 Cr<.1 Zn<.25 Ti<.15
2017: Si.2-.8 Fe<.7 Cu3.5-4.5 Mn.4-1 Mg.4-.8 Cr<.1 Zn<.25 Ti<.15
2124: Si<.2 Fe<.3 Cu3.8-4.9 Mn.3-.9 Mg1.2-1.8 Cr<.1 Zn<.25 Ti<.15
2219: Si<.2 Fe<.3 Cu5.8-6.8 Mn.2-.4 Mg<.02 Zn<.1 Ti.02-.1 Zr.1-.25
2618: Si.1-.25 Fe.9-1.3 Cu1.9-2.7 Mg1.3-1.8 Ni.9-1.2 Zn<.1 Ti.04-.1
3004: Si<.3 Fe<.7 Cu<.25 Mn1-1.5 Mg.8-1.3 Zn<.25
3105: Si<.6 Fe<.7 Cu<.3 Mn.3-.8 Mg.2-.8 Cr<.2 Zn<.4 Ti<.1
4032: Si11-13.5 Fe<1 Cu.5-1.3 Mg.8-1.3 Cr<.1 Ni.5-1.3 Zn<.25
4043: Si4.5-6 Fe<.8 Cu<.3 Mn<.05 Mg<.05 Zn<.1 Ti<.2
4047: Si11-13 Fe<.8 Cu<.3 Mn<.15 Mg<.1 Zn<.2
5005: Si<.3 Fe<.7 Cu<.2 Mn<.2 Mg.5-1.1 Cr<.1 Zn<.25
5086: Si<.4 Fe<.5 Cu<.1 Mn.2-.7 Mg3.5-4.5 Cr.05-.25 Zn<.25 Ti<.15
5154: Si<.25 Fe<.4 Cu<.1 Mn<.1 Mg3.1-3.9 Cr.15-.35 Zn<.2 Ti<.2
5182: Si<.2 Fe<.35 Cu<.15 Mn.2-.5 Mg4-5 Cr<.1 Zn<.25 Ti<.1
5454: Si<.25 Fe<.4 Cu<.1 Mn.5-1 Mg2.4-3 Cr.05-.2 Zn<.25 Ti<.2
5456: Si<.25 Fe<.4 Cu<.1 Mn.5-1 Mg4.7-5.5 Cr.05-.2 Zn<.25 Ti<.2
5754: Si<.4 Fe<.4 Cu<.1 Mn<.5 Mg2.6-3.6 Cr<.3 Zn<.2 Ti<.15
6005A: Si.5-.9 Fe<.35 Cu<.3 Mn<.5 Mg.4-.7 Cr<.3 Zn<.2 Ti<.1
6016: Si1-1.5 Fe<.5 Cu<.2 Mn<.2 Mg.25-.6 Cr<.1 Zn<.2 Ti<.15
6060: Si.3-.6 Fe.1-.3 Cu<.1 Mn<.1 Mg.35-.6 Cr<.05 Zn<.15 Ti<.1
6101: Si.3-.7 Fe<.5 Cu<.1 Mn<.03 Mg.35-.8 Cr<.03 Zn<.1
6262: Si.4-.8 Fe<.7 Cu.15-.4 Mn<.15 Mg.8-1.2 Cr.04-.14 Zn<.25 Ti<.15 Bi.4-.7 Pb.4-.7
6351: Si.7-1.3 Fe<.5 Cu<.1 Mn.4-.8 Mg.4-.8 Zn<.2 Ti<.2
7020: Si<.35 Fe<.4 Cu<.2 Mn.05-.5 Mg1-1.4 Cr.1-.35 Zn4-5 Zr.08-.2
7085: Si<.06 Fe<.08 Cu1.3-2 Mn<.04 Mg1.2-1.8 Cr<.04 Zn7-8 Ti<.06 Zr.08-.15
7175: Si<.15 Fe<.2 Cu1.2-2 Mn<.1 Mg2.1-2.9 Cr.18-.28 Zn5.1-6.1 Ti<.1
7475: Si<.1 Fe<.12 Cu1.2-1.9 Mn<.06 Mg1.9-2.6 Cr.18-.25 Zn5.2-6.2 Ti<.06
8011: Si.5-.9 Fe.6-1 Cu<.1 Mn<.2 Mg<.05 Cr<.05 Zn<.1 Ti<.08"""),
    ("Al", "Al", PINK, "", """
206.0: Si<.1 Fe<.15 Cu4.2-5 Mn.2-.5 Mg.15-.35 Ni<.05 Zn<.1 Ti.15-.3
319.0: Si5.5-6.5 Fe<1 Cu3-4 Mn<.5 Mg<.1 Ni<.35 Zn<1 Ti<.25
332.0: Si8.5-10.5 Fe<1.2 Cu2-4 Mn<.5 Mg.5-1.5 Ni<.5 Zn<1 Ti<.25
356.0: Si6.5-7.5 Fe<.6 Cu<.25 Mn<.35 Mg.2-.45 Zn<.35 Ti<.25
A356.0: Si6.5-7.5 Fe<.2 Cu<.2 Mn<.1 Mg.25-.45 Zn<.1 Ti<.2
A357.0: Si6.5-7.5 Fe<.2 Cu<.2 Mn<.1 Mg.4-.7 Zn<.1 Ti.04-.2
360.0: Si9-10 Fe<2 Cu<.6 Mn<.35 Mg.4-.6 Ni<.5 Zn<.5 Sn<.15
443.0: Si4.5-6 Fe<.8 Cu<.6 Mn<.5 Mg<.05 Cr<.25 Zn<.5 Ti<.25
535.0: Si<.15 Fe<.15 Cu<.05 Mn.1-.25 Mg6.2-7.5 Ti.1-.25"""),
    ("Al", "Al", DIE, "", """
383: Cu2-3 Si9.5-11.5 Mg<.1 Fe<1.3 Mn<.5 Ni<.3 Sn<.15 Zn<3
B390: Cu4-5 Si16-18 Mg.45-.65 Fe<1.3 Mn<.5 Ni<.1 Zn<1.5
A413: Cu<1 Si11-13 Mg<.1 Fe<1.3 Mn<.35 Ni<.5 Sn<.15 Zn<.5"""),
    ("steel", "Fe", BAR, "P<.04 S<.05", """
1008: C<.1 Mn.3-.5
1010: C.08-.13 Mn.3-.6
1020: C.18-.23 Mn.3-.6
SAE 1060: C.55-.65 Mn.6-.9
1080: C.75-.88 Mn.6-.9
1117: C.14-.2 Mn1-1.3 S.08-.13
1144: C.4-.48 Mn1.35-1.65 S.24-.33
1215: C<.09 Mn.75-1.05 P.04-.09 S.26-.35
1541: C.36-.44 Mn1.35-1.65"""),
    ("steel", "Fe", BAR, "Si.15-.35 P<.035 S<.04 Ni<.25 Cr<.2 Mo<.06", """
1340: C.38-.43 Mn1.6-1.9
4027: C.25-.3 Mn.7-.9 Mo.2-.3
4118: C.18-.23 Mn.7-.9 Cr.4-.6 Mo.08-.15
4150: C.48-.53 Mn.75-1 Cr.8-1.1 Mo.15-.25
4320: C.17-.22 Mn.45-.65 Ni1.65-2 Cr.4-.6 Mo.2-.3
4620: C.17-.22 Mn.45-.65 Ni1.65-2 Mo.2-.3
4820: C.18-.23 Mn.5-.7 Ni3.25-3.75 Mo.2-.3
5120: C.17-.22 Mn.7-.9 Cr.7-.9
5140: C.38-.43 Mn.7-.9 Cr.7-.9
5160: C.56-.64 Mn.75-1 Cr.7-.9
6150: C.48-.53 Mn.7-.9 Cr.8-1.1 V.15-.3
8640: C.38-.43 Mn.75-1 Ni.4-.7 Cr.4-.6 Mo.15-.25
8740: C.38-.43 Mn.75-1 Ni.4-.7 Cr.4-.6 Mo.2-.3
9260: C.56-.64 Mn.75-1 Si1.8-2.2
9310: C.08-.13 Mn.45-.65 Ni3-3.5 Cr1-1.4 Mo.08-.15"""),
    ("stainless", "Fe", SSINA, "Si<1", """
201: C<.15 Mn5.5-7.5 Cr16-18 Ni3.5-5.5 N<.25
301: C<.15 Mn<2 Cr16-18 Ni6-8 N<.1
303: C<.15 Mn<2 S.15-.4 Cr17-19 Ni8-10 Mo<.6
309S: C<.08 Mn<2 Cr22-24 Ni12-15
310S: C<.08 Mn<2 Si<1.5 Cr24-26 Ni19-22
317L: C<.03 Mn<2 Cr18-20 Ni11-15 Mo3-4 N<.1
321: C<.08 Mn<2 Cr17-19 Ni9-12 Ti.15-.7 N<.1
347: C<.08 Mn<2 Cr17-19 Ni9-13 Nb.2-1
409: C<.03 Mn<1 Cr10.5-11.7 Ni<.5 Ti.1-.5 Nb<.17
410: C.08-.15 Mn<1 Cr11.5-13.5 Ni<.75
416: C<.15 Mn<1.25 S.15-.4 Cr12-14 Mo<.6
420: C.15-.4 Mn<1 Cr12-14 Mo<.5
440C: C.95-1.2 Mn<1 Cr16-18 Mo<.75
2304: C<.03 Mn<2.5 Cr21.5-24.5 Ni3-5.5 Mo.05-.6 Cu.05-.6 N.05-.2
2507: C<.03 Mn<1.2 Cr24-26 Ni6-8 Mo3-5 Cu<.5 N.24-.32
904L: C<.02 Mn<2 Cr19-23 Ni23-28 Mo4-5 Cu1-2 N<.1"""),
    ("stainless", "Fe", HOG, "", """
15-5 PH: C<.07 Mn<1 Si<1 Cr14-15.5 Ni3.5-5.5 Cu2.5-4.5 Nb.15-.45"""),
    ("tool steel", "Fe", TOOL, "Ni<.3", """
A2: C.95-1.05 Mn<1 Si<.5 Cr4.75-5.5 Mo.9-1.4 V.15-.5
A6: C.65-.75 Mn1.8-2.5 Si<.5 Cr.9-1.2 Mo.9-1.4
D2: C1.4-1.6 Mn<.6 Si<.6 Cr11-13 Mo.7-1.2 V<1.1 Co<1
M2: C.78-.88 Mn.15-.4 Si.2-.45 Cr3.75-4.5 Mo4.5-5.5 V1.75-2.2 W5.5-6.75
O1: C.85-1 Mn1-1.4 Si<.5 Cr.4-.6 W.4-.6 V<.3
S7: C.45-.55 Mn.2-.8 Si.2-1 Cr3-3.5 Mo1.3-1.8 V<.3"""),
    ("tool steel", "Fe", HOG, "", """
H11: C.33-.41 Mn.25-.5 Si.8-1.2 Cr4.8-5.5 Mo1.1-1.5 V.3-.5
H13: C.3-.4 Mn.2-.4 Si.8-1.2 Cr4.75-5.5 Mo1.25-1.75 V.8-1.2
16MnCr5: C.13-.2 Mn.95-1.35 Si.2-.5 Cr.75-1.15 P<.035 S<.04
Maraging 300: Ni17-19 Co8.5-10 Mo4.5-5.2 Ti.5-1 Al.05-.15 Si<.1 Mn<.15 C<.03"""),
    ("copper", "Zn", BRASS, "", """
C21000: Cu94-96 Pb<.05 Fe<.05
C22000: Cu89-91 Pb<.05 Fe<.05
C24000: Cu78.5-81.5 Pb<.05 Fe<.05
C27000: Cu63-68.5 Pb<.09 Fe<.07
C27200: Cu62-65 Pb<.07 Fe<.07
C31400: Cu87.5-90.5 Pb1.3-2.5 Fe<.1 Ni<.7
C33000: Cu65-68 Pb.25-.7 Fe<.07
C35300: Cu60-63 Pb1.5-2.5 Fe<.15
C37700: Cu58-61 Pb1.5-2.5 Fe<.3
C38000: Cu55-60 Pb1.5-2.5 Fe<.35 Sn<.3 Al<.5
C38500: Cu55-59 Pb2.5-3.5 Fe<.35
C44300: Cu70-73 Pb<.07 Fe<.06 Sn.8-1.2 As.02-.06
C46400: Cu59-62 Pb<.2 Fe<.1 Sn.5-1
C48500: Cu59-62 Pb1.3-2.2 Fe<.1 Sn.5-1"""),
    ("copper", "Cu", BRONZE, "", """
C50500: Sn1-1.7 Pb<.05 Zn<.3 Fe<.1 P.03-.35
C51900: Sn5-7 Pb<.05 Zn<.3 Fe<.1 P.03-.35
C52100: Sn7-9 Pb<.05 Zn<.2 Fe<.1 P.03-.35
C52400: Sn9-11 Pb<.05 Zn<.2 Fe<.1 P.03-.35
C54400: Sn3.5-4.5 Pb3-4 Zn1.5-4.5 Fe<.1 P.01-.5
C63200: Al8.7-9.5 Fe3.5-4.3 Ni4-4.8 Mn1.2-2 Pb<.02 Si<.1
C64200: Al6.3-7.6 Si1.5-2.2 Fe<.3 Ni<.25 Sn<.2 Zn<.5 Pb<.05 Mn<.1 As<.09"""),
    ("copper", "Cu", HIGH, "", """
C18200: Cr.6-1.2 Fe<.1 Si<.1 Pb<.05"""),
    ("copper", "Cu", CAST, "", """
C90300: Sn7.5-9 Zn3-5 Pb<.3 Fe<.2 Ni<1 P<.05
C90500: Sn9-11 Zn1-3 Pb<.3 Fe<.2 Ni<1 P<.05
C92200: Sn5.5-6.5 Zn3-5 Pb1-2 Fe<.25 Ni<1
C93200: Sn6.3-7.5 Zn1-4 Pb6-8 Fe<.2 Ni<1
C93700: Sn9-11 Zn<.8 Pb8-11 Fe<.7 Ni<.5
C95200: Al8.5-9.5 Fe2.5-4
C95400: Al10-11.5 Fe3-5 Ni<1.5 Mn<.5
C95500: Al10-11.5 Fe3-5 Ni3-5.5 Mn<3.5
C95800: Al8.5-9.5 Fe3.5-4.5 Ni4-5 Mn.8-1.5 Pb<.03"""),
    ("copper", "Cu", CUNI, "", """
C70600: Ni9-11 Fe1-1.8 Zn<1 Mn<1 Pb<.05
C71000: Ni19-23 Fe<1 Zn<1 Mn<1 Pb<.05
C71500: Ni29-33 Fe.4-1 Zn<1 Mn<1 Pb<.05"""),
    ("copper", "Zn", CUNI, "Fe<.25 Mn<.5", """
C74500: Cu63.5-66.5 Ni9-11 Pb<.09
C75200: Cu63-66.5 Ni16.5-19.5 Pb<.05
C75700: Cu63.5-66.5 Ni11-13 Pb<.05
C77000: Cu53.5-56.5 Ni16.5-19.5 Pb<.05"""),
    ("nickel", "Ni", SMC, "", """
Nickel 200: Cu<.25 Fe<.4 Mn<.35 C<.15 Si<.35 S<.01
Monel K-500: Cu27-33 Al2.3-3.15 Ti.35-.85 Fe<2 Mn<1.5 C<.25 Si<.5 S<.01
Inconel 617: Cr20-24 Co10-15 Mo8-10 Al.8-1.5 Fe<3 Ti<.6 Mn<1 Si<1 Cu<.5 C.05-.15
Inconel 690: Cr27-31 Fe7-11 Mn<.5 Si<.5 Cu<.5 C<.05
Inconel X-750: Cr14-17 Fe5-9 Ti2.25-2.75 Al.4-1 Nb.7-1.2 Mn<1 Si<.5 Cu<.5 Co<1 C<.08
Alloy C-276: Mo15-17 Cr14.5-16.5 Fe4-7 W3-4.5 Co<2.5 V<.35 Mn<1 Si<.08 C<.01"""),
    ("nickel", "Fe", SMC, "", """
Inconel 601: Ni58-63 Cr21-25 Al1-1.7 Mn<1 Si<.5 Cu<1 C<.1
Incoloy 800: Ni30-35 Cr19-23 Al.15-.6 Ti.15-.6 Mn<1.5 Si<1 Cu<.75 C<.1
Incoloy 825: Ni38-46 Cr19.5-23.5 Mo2.5-3.5 Cu1.5-3 Ti.6-1.2 Al<.2 Mn<1 Si<.5 C<.05
Incoloy 903: Ni36-40 Co13-17 Al.3-1.15 Ti1-1.85 Nb2.4-3.5"""),
    ("nickel", "Ni", HOG, "", """
Hastelloy X: Cr20.5-23 Fe17-20 Mo8-10 Co.5-2.5 W.2-1 Si<1 Mn<1 Al<.5 Ti<.5 C.05-.1
Haynes 230: Cr20-24 W13-15 Mo1-3 Mn.3-1 Si.25-.75 Al.2-.5 Co<5 Fe<3 C.05-.15
Alloy 939: Cr21-23 Co18-20 Ti3-4.5 W1-3 Al1.5-2.5 Ta1-2 Nb.5-1.5 Mn<.2 C<.25
Alloy 738 LC: Cr15.7-16.3 Co8-9 Al3.2-3.7 Ti3.2-3.7 W2.4-2.8 Mo1.5-2 Ta1.5-2 Nb.6-1.1 C.06-.13
Alloy 247 LC: W9.3-9.7 Co9-9.5 Cr8-8.5 Al5.3-5.8 Ta3-3.4 Hf1.2-1.6 Ti.6-.9 Mo.4-.6 C.05-.1"""),
    ("nickel", "Ni", HAYNES, "~", """
Alloy C-22: Cr22 Mo13 W3 Fe3 Co<2.5 Mn<.5 Si<.08 V<.35 Cu<.5 C<.01
Haynes 282: Cr20 Co10 Mo8.5 Ti2.1 Al1.5 Fe<1.5 Mn<.3 Si<.15 C.06"""),
    ("nickel", "Ni", TMS + "superalloystable_wroughtcomp.pdf", "", """
Waspaloy: Cr18-21 Co12-15 Mo3.5-5 Ti2.75-3.25 Al1.2-1.6 Fe<2 Mn<1 Si<.75 Cu<.5 Zr.02-.12 C.02-.1"""),
    ("cobalt", "Co", HAYNES, "~", """
Haynes 25: Cr20 W15 Ni10 Fe3 Mn1.5 Mo<1 Si<.4 C.1
Haynes 188: Ni22 Cr22 W14 Fe<3 Mn<1.25 Si.35 C.1"""),
    ("cobalt", "Co", HOG, "", """
CoCrMo F75: Cr27-30 Mo5-7 Ni<.1 Fe<.75 Si<1 Mn<1 W<.2 Al<.1 Ti<.1 C<.02"""),
    ("titanium", "Ti", TI, "", """
Ti grade 1: Fe<.2 O<.18 C<.08 N<.03
Ti grade 4: Fe<.5 O<.4 C<.1 N<.05"""),
    ("titanium", "Ti", TI, "~", """
Ti-3Al-2.5V: Al3 V2.5 Fe<.2 O<.15 C<.05 N<.03
Ti-10V-2Fe-3Al: V10 Fe1.9 Al3 O<.13 C<.05 N<.05"""),
    ("zinc", "Zn", DIE, "", """
Zamak 2: Al3.5-4.3 Cu2.5-3 Mg.02-.05 Fe<.1
Zamak 7: Al3.5-4.3 Cu<.25 Mg.005-.02 Fe<.075
ZA-8: Al8-8.8 Cu.8-1.3 Mg.015-.03 Fe<.075
ACuZinc5: Al2.8-3.3 Cu5-6 Mg.025-.05 Fe<.075"""),
    ("magnesium", "Mg", TMS + "SheetandPlateCompositionsREV.pdf", "", """
AZ31B: Al2.5-3.5 Zn.7-1.3 Mn.2-1"""),
    ("magnesium", "Mg", TMS + "ExtrusionCompositionsREV.pdf", "", """
ZK60A: Zn4.8-6.2 Zr.45-1"""),
    ("magnesium", "Mg", "https://www.azom.com/article.aspx?ArticleID=6741", "Si<.1 Cu<.05", """
AZ61A: Al5.8-7.2 Zn.4-1.5 Mn.15-.5
AZ80A: Al7.8-9.2 Zn.2-.8 Mn.12-.5"""),
    ("magnesium", "Mg", TMS + "DiecastingCompositionsREV.pdf", "", """
AM50A: Al4.5-5.3 Zn<.2 Mn.28-.5 Si<.05
AM60B: Al5.6-6.4 Zn<.2 Mn.26-.5 Si<.05
AS41B: Al3.7-4.8 Zn<.1 Mn.35-.6 Si.6-1.4"""),
    # Cast irons. Most of their standards set strength and leave the composition open. Molybdenum of D-2 and D-3 is written as optional, up to 1: the sheet gives .7-1.0
    # with no note, but the D-2C and D-5 sheets have none, so we read it as an addition and not a requirement (our reading).
    ("grey iron", "Fe", MIF + "ASTM-A436-Type-1-L-NiCuCr-15-6-2-F41000-Cast-Iron", "", """
Ni-Resist 1: C<3 Si1-2.8 Mn.5-1.5 Ni13.5-17.5 Cu5.5-7.5 Cr1.5-2.5 S<.12"""),
    ("grey iron", "Fe", MIF + "ASTM-A436-Type-2-L-NiCr-20-2-F41002-Cast-Iron", "", """
Ni-Resist 2: C<3 Si1-2.8 Mn.5-1.5 Ni18-22 Cu<.5 Cr1.5-2.5 S<.12"""),
    ("grey iron", "Fe", MIF + "ASTM-A436-Type-3-L-NiCr-30-3-F41004-Cast-Iron", "", """
Ni-Resist 3: C<2.6 Si1-2 Mn.5-1.5 Ni28-32 Cu<.5 Cr2.5-3.5 S<.12"""),
    ("ductile iron", "Fe", MIF + "ASTM-Grade-60-40-18-SAE-D4018-ISO-400-18-EN-JS-1025-Ductile-Cast-Iron", "", """
60-40-18: C3-3.5 Si1.5-2.8 P<.08"""),
    ("ductile iron", "Fe", MIF + "ASTM-A439-Type-D-2-S-NiCr-20-2-F43000-Cast-Iron", "", """
Ni-Resist D-2: C<3 Si1.5-3 Mn.7-1.3 Ni18-22 Cr1.8-2.8 Mo<1 P<.08"""),
    ("ductile iron", "Fe", MIF + "ASTM-A439-Type-D-2C-F43002-Cast-Iron", "", """
Ni-Resist D-2C: C<2.9 Si1-3 Mn1.8-2.4 Ni21-24 Cr<.5 P<.08"""),
    ("ductile iron", "Fe", MIF + "ASTM-A439-Type-D-3-S-NiCr-30-3-F43003-Cast-Iron", "", """
Ni-Resist D-3: C<2.6 Si1-2.8 Mn<1 Ni28-32 Cr2.5-3.5 Mo<1 P<.08"""),
    ("ductile iron", "Fe", MIF + "ASTM-A439-Type-D-5-S-Ni-35-F43006-Cast-Iron", "", """
Ni-Resist D-5: C<2.4 Si1-2.8 Mn<1 Ni34-36 Cr<.1 P<.08"""),
    ("ductile iron", "Fe", MIF + "ASTM-A439-Type-D-5S-Cast-Iron", "", """
Ni-Resist D-5S: C<2.3 Si4.9-5.5 Mn<1 Ni34-37 Cr1.8-2.3 P<.08"""),
    # No limits: two sellers print different ranges for G2 and neither calls them limits; SinterCast calls its compacted iron figures typical. Listed by name only, never proposed.
    ("grey iron", "Fe", "https://www.myalro.com/gradeinfo/Metals_Gridpt.aspx?gp=0142", "", """
Dura-Bar G2:"""),
    ("compacted iron", "Fe", "https://www.sintercast.com/media/2278/cgi-material-data-sheet-v2.pdf", "", """
GJV 400:
GJV 450:"""),
]
for fam, bal, url, extra, lines in BLOCKS:
    for line in lines.strip().splitlines():
        name, text = line.split(":", 1)
        assert name not in GRADES, name
        GRADES[name] = (fam, bal, {**limits(extra), **limits(text)}, url) + ((True,) if extra == "~" else ())


def ranges(grade):
    r, nominal = dict(GRADES[grade][2]), len(GRADES[grade]) > 4
    if nominal:
        r = {e: ((lo - max(.1 * lo, .1), hi + max(.1 * hi, .1)) if lo == hi else (lo, hi)) for e, (lo, hi) in r.items()}
    return r


def main():
    out = Path(__file__).parents[1] / "data/alloys.csv"
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("grade family element min_wt_pct max_wt_pct basis citation".split())
        for g, (fam, bal, _, url, *nom) in GRADES.items():
            for e, (lo, hi) in ranges(g).items():
                w.writerow([g, fam, e, round(lo, 4), round(hi, 4), "nominal figure, widened here" if nom else "published limit", url])
            w.writerow([g, fam, bal, "", "", "balance" if ranges(g) else "no published limits", url])
    print(len(GRADES), "grades")


if __name__ == "__main__":
    main()
