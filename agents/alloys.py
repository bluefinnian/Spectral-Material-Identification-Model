"""Published composition ranges (wt %) for common alloy grades, one citation per grade -> data/alloys.csv.

(lo, hi) is a stated range, (0, hi) a stated maximum, "bal" the balance element. Where a sheet prints a single figure instead of a
range the entry is marked nominal=True and gets the stated value plus or minus 10 % (at least 0.1 wt %), which is this file's own
widening and not a published limit.
"""
import csv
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
    "2205": ("stainless", "Fe", dict(Mn=(0, 2), Si=(0, 1), P=(0, .03), S=(0, .02), Cr=(22, 22), Ni=(6, 6), Mo=(3.1, 3.1), N=(.17, .17)), CLF + "10508/file/CLF_ProductData_2205Duplex_052021.pdf", True),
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
            w.writerow([g, fam, bal, "", "", "balance", url])
    print(len(GRADES), "grades")


if __name__ == "__main__":
    main()
