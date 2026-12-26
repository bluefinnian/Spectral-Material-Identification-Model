"""Do Russian steel names lead to the right grade? Nominal compositions, so this tests the grade table and not a measurement.

usage: python -m ident.steel_names <database_classification.csv>      Korotaev 2022, 10.17632/mfhvdv4b8z.1, CC BY 4.0; writes results/steel_names.csv
The first composition listed under each name is used. EQUIVALENT is our entry: the usual counterpart of a Russian name, not a statement of the data set.
"""
import sys
import pandas as pd

from agents.harvest import ROOT

from .grade import verdict

EQUIVALENT = {"10": "1010", "20": "1020", "08X18N10": "304", "08X18N10T": "321", "12X18N10T": "321", "08X18N12B": "347", "08X13": "410", "12X13": "410", "20X13": "420", "30X13": "420", "40X13": "420", "12X17": "430",
              "95X18": "440C", "10X23N18": "310S", "20X23N18": "310S", "03X17N14M3": "316", "03N18K9M5T": "Maraging 300", "17X18N9": "301"}
ELEMENTS = "Fe Cr Ni Mo Mn C Ti Si Nb V P B Al N S Co Cu W".split()


def main(path):
    d = pd.read_csv(path).drop_duplicates("Name"); out = []
    for q in d.to_dict("records"):
        v = verdict({e: float(q[e]) for e in ELEMENTS if e in q and q[e] == q[e]}); g = [n for n, _ in v["grades"]]; e = EQUIVALENT.get(q["Name"], "")
        out.append(dict(name=q["Name"], equivalent=e, answer=v["answer"], grades="; ".join(g[:6]), right="" if not e else "first" if g[:1] == [e] else "listed" if e in g else "no"))
    out = pd.DataFrame(out); out.to_csv(ROOT / "results/steel_names.csv", index=False)
    print(out.groupby([out.equivalent != "", "answer", "right"]).size().to_string())


if __name__ == "__main__":
    main(sys.argv[1])
