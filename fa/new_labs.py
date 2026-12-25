"""One-time check on laboratories the tool has never seen. Rules: reports/new_labs_rules.md.

python -m fa.new_labs run FOLDER     FOLDER holds the downloaded sets, unpacked, one folder for each id
python -m fa.new_labs trained        the same tool on spectra it was trained on
python -m fa.new_labs report         writes reports/new_labs.md from the two result files
"""
import csv, re, sys
from pathlib import Path

import numpy as np, pandas as pd

from ident.identify import Identifier, read_file

from .fracture import ROOT
from .guard import curve_key

RES = ROOT / "results"
MAIN, READ = "known", "read from a spectrum"
T, A = "transmittance", "absorbance"
UNTAUGHT = "untaught"


def row(source, channel, item, group, said, truth, xy, basis=MAIN, unit=None):
    return dict(source=source, channel=channel, item=item, group=f"{source}/{group}", said=said, truth=truth, basis=basis, unit=unit, xy=xy)


def degraded(f):
    seen = set()
    for p in sorted(f.rglob("*.csv")):
        h = p.read_bytes()
        if h in seen:
            continue
        seen.add(h); w = p.name.lower()
        said = "TiO2" if w.startswith("tio2") else "LDPE" if w[:4] in ("ldpe", "ldep") else w[:3].strip().upper()
        yield row("zenodo 19407211", "infrared", p.stem, said, said, {"LDPE": "PE", "TiO2": UNTAUGHT}.get(said, said), read_file(p), unit=T)


def bioplastics(f):
    to = {"Bio-PE": "PE", "Bio-PET": "PET", "PLA": "PLA", "Cellulose": "cellulose", "PHA": UNTAUGHT, "PBS": UNTAUGHT, "PBAT": UNTAUGHT, "Starch": UNTAUGHT}
    for p in sorted(f.rglob("*.csv")):
        said = p.stem.rsplit(" ", 1)[0]
        if said in to and p.name[0] != ".":
            yield row("zenodo 4004763", "infrared", p.stem, p.stem, said, to[said], read_file(p), unit=T)


def grids(f):
    for p in sorted(f.rglob("FTIR_Results/*.csv")):
        yield row("mendeley tnzb85wcdh", "infrared", p.stem, p.stem.split()[0].upper(), "PP", "PP", read_file(p), unit=T)


def opus(p):
    from brukeropusreader import read_file as ro
    o = ro(str(p)); y = np.asarray(o["AB"], float); x = np.asarray(o.get_range("AB"), float); n = min(len(x), len(y))
    return x[:n], y[:n]


def dsc_curve(p):
    v = np.array([[float(q) for q in l.split(";")[:3]] for l in p.read_text("latin1").splitlines() if re.match(r"\s*\d+\.\d+;", l)])
    return v[:v[:, 0].argmax() + 1, [0, 2]].T


def raman_map(folder, name):
    """Mean spectrum of the brighter half of a map. The export gives nm for a 488 nm laser, and is 200 to 700 MB, so the mean is stored once."""
    z = np.load(folder / f"raman_{name}.npz"); return z["x"], z["y"]


def filaments(f):
    s = "mendeley gx9mbxvnf2"
    for p in sorted(f.rglob("*.0")):
        g = p.stem.split("_")[0]
        yield row(s, "infrared", p.name, g, "PET", "PET", opus(p), unit=A)
    for p in sorted(f.rglob("raman_DR*.npz")):
        yield row(s, "raman", p.stem, p.stem[-3:], "PET", "PET", raman_map(p.parent, p.stem[-3:]))
    for p in sorted(f.rglob("ExpDat_DR*.txt")):
        yield row(s, "dsc", p.stem, p.stem[7:10], "PET", "PET", dsc_curve(p))


def polystyrene(f):
    d = pd.read_excel(next(f.rglob("Raman*.xlsx")), header=None).iloc[2:, :2].astype(float).dropna()
    yield row("zenodo 18306167", "raman", "untreated", "PS", "PS", "PS", (d[0].to_numpy(), d[1].to_numpy()))


def debris(f):
    d = pd.read_excel(next(f.rglob("content.xlsx")), header=None).iloc[2:]
    for i, said in zip(d[0].astype(str), d[1].astype(str)):
        if re.match(r"(sta|wea)-\d+$", i) and said not in ("/", "nan"):
            yield row("mendeley kpygrf9fg6 " + i[:3], "raman", i, i, said, UNTAUGHT if said == "NC" else said, read_file(next(f.rglob(i + ".txt"))), MAIN if i[:3] == "sta" else READ)


def floorings(f):
    d = pd.read_excel(next(f.rglob("FTIR_readings.xlsx")))
    for r in d.itertuples():
        if r.Material in ("PVC", "PET"):
            n = r.Sample_id if not isinstance(r.Side, str) else f"{r.Sample_id}-{r.Side}"
            p = next(iter(f.rglob(re.sub("^g0", "g", n) + ".csv")), None)
            if p is None:
                print("no file for", n); continue
            yield row("mendeley s4g2y7c7c7", "infrared", n, r.Sample_id.split("-")[0], r.Material, r.Material, read_file(p), READ, A)


SETS = dict(z19407211=degraded, z4004763=bioplastics, mtnzb=grids, mgx9=filaments, z18306167=polystyrene, mkpyg=debris, ms4g2=floorings)
DSC = dict(rate=10, exo="down", segment="heating", unit="heat flow W/g")


def ask(tool, r):
    o = dict(ir_kind=r["unit"] or "auto", dsc=DSC)
    a = tool.case({r["channel"]: r["xy"]}, **o)
    rank = [m for m, _ in a["ranked"]]; q = a["per_channel"][r["channel"]]
    return dict({k: r[k] for k in ("source", "channel", "item", "group", "basis", "said", "truth")}, answer=a["answer"], first=rank[0] if rank else "", probability=a["ranked"][0][1] if rank else "",
                first_five="|".join(rank), search=q["library_search"][0][0] if q.get("library_search") else "", reason=q.get("reason", ""))


def save(rows, name):
    with (RES / name).open("w", newline="") as h:
        w = csv.DictWriter(h, list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)


def corpus_keys():
    out = set()
    for p in sorted((ROOT / "corpus").glob("*.parquet")):
        d = pd.read_parquet(p, columns=["measurement_type", "axis", "values"])
        for a, v in zip(d["axis"], d["values"]):
            if len(a) > 20 and np.ndim(a) == 1:
                out.add(curve_key(a, v)[2:])
    return out


def run(folder):
    if (RES / "new_labs.csv").exists():
        raise SystemExit("results/new_labs.csv exists: this check is run once")
    rows = [r for k, f in SETS.items() for r in f(Path(folder) / k)]
    keys = corpus_keys(); copies = [r["item"] for r in rows if curve_key(*r["xy"])[2:] in keys]
    print(len(rows), "spectra;", len(copies), "copies of corpus curves left out", copies)
    rows = [r for r in rows if r["item"] not in copies]; tool = Identifier()
    save([ask(tool, r) for r in rows], "new_labs.csv")
    pairs = []
    for g in ("DR1", "DR2", "DR4"):
        c = {}
        for r in rows:
            if r["group"] == f"mendeley gx9mbxvnf2/{g}":
                c.setdefault(r["channel"], r["xy"])
        for two in (("infrared", "raman"), ("infrared", "dsc"), ("raman", "dsc")):
            a = tool.case({k: c[k] for k in two}, ir_kind=A, dsc=DSC)
            pairs.append(dict(filament=g, measurements=" + ".join(two), truth="PET", answer=a["answer"], first=a["ranked"][0][0] if a["ranked"] else "", probability=a["ranked"][0][1] if a["ranked"] else ""))
    save(pairs, "new_labs_pairs.csv")


def trained():
    from ident.data import MERGE
    tool = Identifier(); out = []
    for ch in ("infrared", "raman"):
        g = pd.read_csv(ROOT / "splits" / f"grouped_{ch}.csv"); g["y"] = g.material_label.replace(MERGE)
        g = g[g.y.isin([str(c) for c in tool.b["channels"][ch]["fitted"].classes])]
        g = g.groupby("y", group_keys=False)[list(g)].apply(lambda d: d.sample(min(20, len(d)), random_state=0))
        for s, d in g.groupby("source_id"):
            t = pd.read_parquet(ROOT / "corpus" / f"{s}.parquet", columns=["record_id", "axis", "values", "value_kind"]).set_index("record_id")
            for r in d.itertuples():
                q = t.loc[r.record_id]
                out.append(ask(tool, row(s, ch, r.record_id, r.sample_id, r.y, r.y, (np.asarray(q["axis"], float), np.asarray(q["values"], float)), "trained on", T if str(q.value_kind).startswith("trans") else A)))
    save(out, "new_labs_trained.csv")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "run":
        run(a[1])
    elif a[0] == "trained":
        trained()
    else:
        from .new_labs_report import main
        main()
