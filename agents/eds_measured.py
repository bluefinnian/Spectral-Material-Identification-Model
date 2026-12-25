"""The element finder of agents/eds.py, unchanged, on MEASURED spectra: NIST data set mds2-3244 (Newbury and Ritchie, doi:10.18434/mds2-3244), 5 keV.

    python -m agents.eds_measured      needs data/raw/eds_nist (the unpacked zip and Accuracy_5keV_Table-1.csv)

The thresholds were set on simulated 20 keV spectra. At 5 keV the K lines of Cr, Mn, Fe, Ni, Cu and Zn are not excited and their L lines lie below the 0.9 keV
where the finder starts, so an alloy grade cannot be named from these spectra. What can be scored is whether each element that has a usable line is found.
"""
import csv
import re

import numpy as np, pandas as pd

from .eds import CANDIDATES, EV, WIDER, identify_and_quantify, lines
from .harvest import ROOT

RAW = ROOT / "data/raw/eds_nist"
E0 = 5.0
ALIAS = {  # name in the file -> name in the table, where the two differ
    "123xtal": "yba2cu3o7", "20au80ag": "srm481au20ag80", "40au60ag": "srm481au40ag60", "60au40ag": "srm481au60ag40", "80au20ag": "srm481au80ag20", "20au80cu": "srm482au20cu80",
    "40au60cu": "srm482au40cu60", "60au40cu": "srm482au60cu40", "80au20cu": "srm482au80cu20", "c71300": "cu75ni25", "coal": "co4al", "cocr": "co77cr23", "cota": "co50ta50", "wco": "co50w50",
    "nial": "ni8al", "nicr": "ni75cr25", "nita": "ni80ta20", "niw": "ni13w", "vsi": "v3si", "tini": "niti", "srm479": "srm479stainlesssteel", "sanbornite": "basi2o5sanbornite", "50fe50crplas": "50fe50cr",
    "kyamite": "kyanite", "molybdenite": "mos2molybdenite", "celestite": "srso4celestite", "zircon": "zirconzrsio4", "willemite": "willemitezn2sio4", "wollastonite": "wollastonitecasio3",
    "fluorapatite": "fluorapatiteca5p3o12f", "calcite": "calcitecaco3", "rhodonite": "rhodonitemnsio3", "pentlandite": "pentlanditefe4ni5s8", "albite": "albitenaalsi3o8", "scheelite": "scheelitecawo4", "dolomite": "dolomitecamgc2o6"}


def table():
    out = {}
    for r in csv.DictReader(open(RAW / "Accuracy_5keV_Table-1.csv", encoding="utf-8-sig")):
        name = re.sub(r"_?5k[ev]v?a?$", "", r["Material "].strip(), flags=re.I)
        out.setdefault(re.sub(r"[^a-z0-9]", "", name.lower()), {})[r["Element"].strip()] = 100 * float(r["Known mass conc"])
    return out


def material(name, known):
    s = re.sub(r"^(SP28|SP63|GLR504|SRM-glasses|STDC|StdC|SRM470)[ _]", "", name)
    s = re.split(r"(?<=[A-Za-z0-9])(?=\[)|_(?=\d+_|\d+__|\d+\[|\d+kV|5keV|5kV|GLR|StdC|Std|HiTc|ChMxd|Dale|DN|MMmin|Glr|EU|BR|dk|GlMt|TESCAN|repol)|-(?=\d_|BR)", s)[0]
    s = re.sub(r"_\d+$", "", s)
    s = re.sub(r"[^a-z0-9]", "", s.lower())
    for k in (s, ALIAS.get(s), re.sub(r"\d+$", "", s), ALIAS.get(re.sub(r"\d+$", "", s))):
        if k in known:
            return k
        if k and re.fullmatch(r"k4\d\d", k):
            return next((q for q in known if k in q), None)
        hit = [q for q in known if k and len(k) > 4 and q.startswith(k)]
        if hit:
            return hit[0]
    return None


def read(path):
    head, rows, on = {}, [], False
    for ln in path.read_text(encoding="latin1").splitlines():
        if ln.startswith("#"):
            k, _, v = ln.partition(":")
            on = k.strip().upper().startswith("#SPECTRUM") or on
            head[k.strip("# ").upper()] = v.strip()
        elif on:
            rows += [float(v) for v in re.split(r"[,\s]+", ln.strip()) if v]
    num = lambda k: float(re.findall(r"-?[\d.]+(?:[eE]-?\d+)?", head[k])[0])
    y = np.array(rows)
    e = num("OFFSET") + num("XPERCHAN") * (np.arange(len(y)) + .5)
    if num("XPERCHAN") < 1:
        e = 1000 * e  # keV files
    b = np.histogram(e, np.arange(0, 20480 + EV, EV) - EV / 2, weights=y)[0]  # counts are summed into 10 eV channels, never interpolated
    return b, num("BEAMKV")


def usable(el):
    """The element's strongest line at 5 keV lies in the window the finder uses."""
    ls = [q for q in lines(el, E0) if .95 < q[0] < .9 * E0]
    return bool(ls)


SETTINGS = {  # the second one was put together after seeing the first fail, looking at the two JEOL instruments; the TESCAN rows are the cleaner check
    "as tested on simulated spectra": (dict(), CANDIDATES),
    "detector fitted per spectrum, more elements": (dict(fit_detector=True, elements=WIDER), WIDER)}


def run():
    known, rows, lost = table(), [], []
    for f in sorted(RAW.glob("*/*selected_spectra/*.msa")):
        m = material(f.stem, known)
        if m is None:
            lost.append(f.name); continue
        y, kv = read(f)
        assert abs(kv - E0) < .1, f
        for name, (opts, els) in SETTINGS.items():
            comp, _, _ = identify_and_quantify(y, e0=E0, **opts)
            want = {e for e in known[m] if e in els and usable(e)}
            rows.append(dict(setting=name, file=f.name, microscope=f.parts[-3].split("_")[0].replace("8500f", ""), material=m, scoreable=sorted(want), found={e: round(v, 1) for e, v in comp.items()},
                             missed=sorted(want - set(comp)), false_any=sorted(set(comp) - set(known[m])), false_5=sorted(e for e, v in comp.items() if v >= 5 and e not in known[m])))
    return pd.DataFrame(rows), lost


if __name__ == "__main__":
    d, lost = run()
    d.to_csv(ROOT / "results/eds_measured_5keV.csv", index=False)
    n = lambda c: d[c].map(len)
    s = d.assign(elements=n("scoreable"), found_right=n("scoreable") - n("missed"), any_false=n("false_any") > 0, false_above_5=n("false_5") > 0).groupby(["setting", "microscope"]).agg(
        spectra=("file", "size"), materials=("material", "nunique"), elements=("elements", "sum"), found=("found_right", "sum"), spectra_with_a_false_element=("any_false", "sum"), spectra_with_a_false_element_above_5_percent=("false_above_5", "sum")).reset_index()
    s.to_csv(ROOT / "results/eds_measured_summary.csv", index=False)
    print(s.to_string(), "\nnot matched to the table:", lost)
