"""Second laboratories and missing classes for version 6: minerals, pigments, paints and one melt-spun blend. All from Zenodo, CC BY 4.0.

Importing this module adds the sources to the registry and their readers to the harvester.
"""
import io, re, zipfile
import numpy as np
import pandas as pd
from scipy.signal import find_peaks

from .harvest import adapter, files
from .registry import SOURCES
from .version4 import NOT_STATED, exo

ZENODO = {"ilmenite_raman": 10210991, "silicate_grain_raman": 11246682, "amphibole_raman": 15783284, "pigments_qcl": 20845670, "phosphate_rock": 25135711, "hdpe_pla_fibre": 18175778, "paint_fusion": 17887460}
SOURCES.update({sid: dict(kind="table", licence_id="CC-BY-4.0", url=f"https://zenodo.org/records/{i}", status="cleared", quote='"license": {"id": "cc-by-4.0"} in the Zenodo record') for sid, i in ZENODO.items()})
PARADIM = "https://data.paradim.org/doi/x11r-nk70/"
SOURCES["rpp_compatibilised"] = dict(kind="web", status="cleared", licence_id=NOT_STATED, public_ok=False, url=PARADIM, licence_url=PARADIM, licence_ext=".html", state={}, files={n: PARADIM + "FTIR/" + n.replace(" ", "%20") for n in ("All FTIR .xlsx", "FTIR second scan.xlsx")})
BRAVO = "Bruker BRAVO (Mount Holyoke mineral library)"


def one(sid, pat):
    return files(sid, pat)[0]


@adapter("ilmenite_raman")
def _(s):
    meta = pd.read_csv(one(s.sid, "metadata")).set_index("pkey")
    f = one(s.sid, "spectra")
    d = pd.read_csv(f, index_col=0)
    for k in d:
        m = meta.loc[int(k)]
        il = float(m["%ilmenite"])
        name = "ilmenite" if il >= 50 else "geikielite"
        s.raman(name, d.index, d[k], family="crystalline", instrument=BRAVO, sample=str(m["Vial Name"]), raw_file=f"{f.name}#{k}", form="powder", phase=f"solid solution, {il:g} % ilmenite and {100 - il:g} % geikielite")


@adapter("silicate_grain_raman")
def _(s):
    meta = pd.read_csv(one(s.sid, "metadata"), encoding="utf-8-sig").set_index("pkey")
    f = one(s.sid, "spectra")
    d = pd.read_csv(f, encoding="utf-8-sig", index_col=0)
    for k in d:
        m = meta.loc[k]
        s.raman(str(m["Mineral Name"]).lower().split("_")[0], d.index, d[k], family="crystalline", instrument=BRAVO, sample=re.sub(r"_[\d<>-]+$", "", k), raw_file=f"{f.name}#{k}", form="powder", prep=f"grain size {m.iloc[1]} micrometres")


@adapter("amphibole_raman")
def _(s):
    f = one(s.sid, "Table2")
    d = pd.read_csv(f, encoding="utf-8-sig", skiprows=1, index_col=0)
    t = pd.read_csv(one(s.sid, "Table1"), encoding="utf-8-sig", skiprows=1).set_index("pkey")
    for k, r in d.iterrows():
        group = str(t["Sub-Group"].get(k, "")).strip()
        s.raman("amphibole" + (f" ({group.lower()})" if group and group != "nan" else ""), d.columns.astype(float), pd.to_numeric(r, errors="coerce"), family="crystalline", kind="intensity, normalised",
                instrument=BRAVO, sample=str(k), raw_file=f"{f.name}#{k}", form="powder")


CI = {"PB": "Pigment Blue", "PG": "Pigment Green", "PV": "Pigment Violet", "PR": "Pigment Red", "PO": "Pigment Orange", "PY": "Pigment Yellow", "PBr": "Pigment Brown"}


@adapter("pigments_qcl")
def _(s):
    f = one(s.sid, "zip$")
    z = zipfile.ZipFile(f)
    n = next(x for x in z.namelist() if "native" in x)
    d = pd.read_csv(io.BytesIO(z.read(n)))
    for _, r in d.iterrows():
        code, no = re.match(r"([A-Za-z]+)(\d*)", r["identifier"]).groups()
        s.ir(f"{CI[code]} {no}" if no else "carbon black", d.columns[4:].astype(float), r.iloc[4:].astype(float), family="pigment or paint", instrument="quantum cascade laser infrared microscope (pigment library)", sample=r["identifier"],
             raw_file=f"{f.name}::{n}#{r['identifier']}", cond=dict(mode="microscope, averaged over the pixels of the grain", pixels=int(r["count"])))


@adapter("phosphate_rock")
def _(s):
    prep = {"RP": "natural rock, untreated", "AP": "annealed at 900 C and acid-leached", "TP": "acid vapour, annealed at 900 C and acid-leached"}
    for k, how in prep.items():
        what = "fluorapatite (Tunisian phosphate rock)"
        f = one(s.sid, f"Raman-{k}")
        s.raman(what, *np.loadtxt(f, encoding="latin-1").T[:2], family="crystalline", instrument="FT-Raman (Tunisian phosphate study)", sample=k, raw_file=f.name, prep=how)
        f = one(s.sid, f"XRD-{k}")
        t = f.read_text("utf-8")
        a, b = (float(re.search(rf'axis="2Theta".*?<{p}Position>([\d.]+)', t, re.S)[1]) for p in ("start", "end"))
        y = np.array(re.search(r"<(?:intensities|counts)[^>]*>([^<]+)<", t)[1].split(), float)
        s.add(what, "xrd", np.linspace(a, b, len(y)), y, unit="deg 2theta", kind="counts", family="crystalline", instrument="PANalytical X'Pert PRO (Tunisian phosphate study)", sample=k, raw_file=f.name, prep=how, cond=dict(radiation="Cu K-alpha"))


@adapter("hdpe_pla_fibre")
def _(s):
    """The workbooks number the fibres 1 to 4; DSCCalculations.xlsx says what they are. The nominal blend is HDPE/PLA 30/70."""
    what = {1: ("HDPE", 1000), 2: ("HDPE/PLA 30/70", 1000), 3: ("HDPE/PLA 30/70", 2000), 4: ("HDPE", 2000)}

    def k(i):
        raw, speed = what[i]
        return raw, dict(sample=f"PE-PLA-{i}", prep=f"melt spun at {speed} m/min", form="fibre", **(dict(comp={"HDPE": 30.0, "PLA": 70.0}, mix="polymer_blend") if "/" in raw else {}))

    f = one(s.sid, "Dsc_info")
    for sheet, d in pd.read_excel(f, sheet_name=None, header=None).items():
        if not sheet.startswith("PE-PLA"):
            continue
        raw, kw = k(int(sheet[-1]))
        n = d.apply(pd.to_numeric, errors="coerce")
        heats = 0
        for j in range(d.shape[1] - 1):
            if "Temperature" in [str(v) for v in d.iloc[131:136, j]]:
                T, y = n.iloc[136:, [j, j + 1]].dropna().to_numpy().T
                seg = "heating" if T[-1] > T[0] else "cooling"
                heats += seg == "heating"
                s.dsc(raw, T, y, instrument="TA Instruments DSC2 (HDPE/PLA fibre study)", raw_file=f"{f.name}#{sheet}/{j}", cond={"segment": seg, "read_from_heat": heats if seg == "heating" else None, f"{seg}_rate_K_min": 20.0 if seg == "heating" else 10.0, "exotherm_direction": "up"}, **kw)
    f = one(s.sid, "TGA_data")
    n = pd.read_excel(f, header=None).apply(pd.to_numeric, errors="coerce")
    for i, c in enumerate((1, 10, 19, 28), 1):
        raw, kw = k(i)
        T, w = n[[c, c + 6]].dropna().to_numpy().T
        s.tga(raw, T, w, instrument="TGA (HDPE/PLA fibre study)", raw_file=f"{f.name}#{i}", cond=dict(heating_rate_K_min=10.0), **kw)
    f = one(s.sid, "FTIR_data")
    d = pd.read_excel(f, sheet_name="E2_Normalize", header=None)
    for j, raw in d.iloc[0].items():  # the other columns are the same curves moved apart; sheet E4 holds unnamed samples
        name = {"HDPE/A": "HDPE", "HDPE/NA": "HDPE", "PLA": "PLA", "HDPE/PLA (50/50)": "HDPE/PLA 50/50", "HDPE/PLA (70/30)": "HDPE/PLA"}.get(str(raw).strip())
        if name:
            x, y = d.iloc[2:, [0, j]].apply(pd.to_numeric, errors="coerce").dropna().to_numpy().T
            mix = {"HDPE/PLA 50/50": dict(comp={"HDPE": 50.0, "PLA": 50.0}, mix="polymer_blend"), "HDPE/PLA": dict(mix="polymer_blend")}.get(name, {})  # 70/30 here, 30/70 in the other workbook: no share recorded
            s.ir(name, x, y * 100, kind="transmittance %", instrument="FTIR (HDPE/PLA fibre study)", sample=str(raw), raw_file=f"{f.name}#{raw}", form="fibre", **mix)


@adapter("paint_fusion")
def _(s):
    """Paints with their brand and colour; what the binder is isn't stated. Repeat readings of one paint are averaged. The visible-light spectra are left out."""
    colour = dict(B="blue", R="red", G="green", Y="yellow", S="silver", W="white", K="black")
    brand = dict(Ace="Ace", Bhr="Behr", Csh="Colorshot", Kr="Krylon", Rol="Rust-Oleum")
    got = {}
    for f in files(s.sid, r"^s[1-4].*csv$"):
        kind = re.search(r"FTIR|EDS|Raman532|Raman785|Raman|MSP", f.name)[0]
        if kind == "MSP":
            continue
        d = pd.read_csv(f, header=0, dtype=str, encoding="latin-1")
        num = [c for c in d.columns if re.fullmatch(r"X?\d+(\.\d+)?", c)]
        x = np.array([float(c.lstrip("X")) for c in num])
        y = d[num].apply(pd.to_numeric, errors="coerce").to_numpy()
        for name, row in zip(d.iloc[:, 0], y):
            name = str(name)
            if f.name.startswith("s1"):
                name = name[-len(name) + re.search(r"(bs|mx)", name).start() + 2:-1]
            got.setdefault((f.name[:2], kind, name.strip(), len(x), x[0], x[-1]), (f.name, x, []))[2].append(row)
    seen = set()
    for (part, kind, name, *_), (fn, x, rows) in got.items():
        y = np.nanmean(rows, axis=0)
        if (part, kind, y.astype("f4").tobytes()) in seen:  # the deposit repeats some Raman readings on an axis shifted by 0.1 cm-1
            continue
        seen.add((part, kind, y.astype("f4").tobytes()))
        m = re.fullmatch(r"([BRGYSWK])([BRGYSWK])(\d\d)(\d\d)", name)
        if part in ("s1", "s2"):
            c = f"{m[3]} % {colour[m[1]]} and {m[4]} % {colour[m[2]]}" if m else colour[name[0]]
            raw = ("automotive basecoat paint" if part == "s1" else "interior wall paint") + ", " + c
        elif part == "s3":
            raw = f"spray paint, {brand.get(name[:-1], name[:-1])} {colour[name[-1]]}"
        else:
            raw = "automotive clearcoat, " + name.replace("_", " ")
        kw = dict(family="pigment or paint", sample=f"{part} {name}", raw_file=f"{fn}#{name}", form="paint", cond=dict(averaged_readings=len(rows)))
        if kind == "FTIR":
            s.ir(raw, x, y, instrument="FTIR (paint comparison study)", kind="absorbance, normalised", **kw)
        elif kind == "EDS":
            s.add(raw, "eds", x, y, unit="keV", kind="intensity, normalised", instrument="SEM-EDS (paint comparison study)", **kw)
        else:
            ok = np.isfinite(y)
            bands = find_peaks(y[ok], prominence=.03 * np.ptp(y[ok]), width=4)[0]
            if not len(bands):  # only the slope of the luminescence
                kw["basis"] = "doubtful"
            s.raman(raw, x, y, instrument=f"Raman {kind[5:] or '785'} nm (paint comparison study)" if kind != "Raman" else "Raman (paint comparison study)", kind="intensity, normalised", **kw)


@adapter("rpp_compatibilised")
def _(s):
    """Recycled PP with about 45 % HDPE by the producer's figure, and the same with 10 % of a compatibiliser. The CSV files repeat the first workbook, so only the two workbooks are read."""
    base = "PP/HDPE 55/45, commercial recyclate"
    blend = dict(comp={"PP": None, "PE": None}, mix="polymer_blend")
    what = {"rpp2": (base, dict(comp={"PP": 55.0, "HDPE": 45.0}, mix="polymer_blend")), "epb": ("ethylene-propylene copolymer", dict(label="other polymer")), "pema": ("PE grafted with maleic anhydride", dict(label="PE")), "ppma": ("PP grafted with maleic anhydride", dict(label="PP")),
            "10epb": (base + ", with 10 % ethylene-propylene copolymer", blend), "10pema": (base + ", with 10 % PE grafted with maleic anhydride", blend), "10ppma": (base + ", with 10 % PP grafted with maleic anhydride", blend),
            "soo": (base + ", with compatibilisers, recipe for yield stress", blend), "moo": (base + ", with compatibilisers, recipe for several properties", blend)}
    for name, scan in (("All FTIR", 1), ("second scan", 2)):
        f = one(s.sid, name)
        d = pd.read_excel(f, header=None)
        head = next(r for r in (0, 1) if "rPP2" in list(d.iloc[r]))
        n = d.iloc[2:].apply(pd.to_numeric, errors="coerce")
        for j in range(1, d.shape[1]):
            k = re.sub(r"[ %]|_.*", "", str(d.iat[head, j])).lower()
            raw, kw = what[{"singleobj": "soo", "multipleobj": "moo"}.get(k, k)]
            x, y = n[[0, j]].dropna().to_numpy().T
            if scan == 2:
                x, y = x[1:], y[1:]  # the first point is a filler zero
            s.ir(raw, x, y, instrument="FTIR, model not stated (compatibilised recycled polypropylene study)", sample=k, raw_file=f"{f.name}#{d.iat[head, j]}", cond=dict(scan=scan), **kw)
