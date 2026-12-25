"""Sources whose files were handed over by hand, because their hosts don't let a program download them.

Read by agents/six_techniques.py. The files belong in data/raw/<source>/, which stays out of the public repository.

    kern2019, abmayr2006   ToF-SIMS spectra read off the figures of two papers: x is the nominal mass, y the peak height, strongest peak = 100
    ramses                 23 plastics with infrared reflectance, Raman and near-infrared of the same piece
    madlib                 reflectance of marine litter, dry, wet, floating and submerged
    epoxy_fatigue          one DMA curve read off a figure
"""
import re, unicodedata
import numpy as np, pandas as pd

from .harvest import RAW

SOURCES = {
    "kern2019": dict(kind="web", url="https://doi.org/10.1116/1.5096485", files={}, licence_id="copyright AVS", public=False, title="ToF-SIMS reference spectra of 14 plastics, positive and negative ions", by="Kern, Kern, Rohnke",
                     note="Surface Science Spectra 26, 025003. Read off the figures; for training here only, never shared."),
    "abmayr2006": dict(kind="web", url="Surface Science Spectra 13, 117 (2006)", files={}, licence_id="copyright AVS", public=False, title="ToF-SIMS spectra of 25 polyolefins and other polymers, positive ions", by="Abmayr",
                       note="Read off the figures, masses up to 200; for training here only, never shared."),
    "ramses": dict(kind="web", url="https://doi.org/10.14278/rodare.2448", files={}, licence_id="CC-BY-4.0", title="Multi-sensor spectral database of WEEE polymers (RAMSES polymer library)",
                   by="de Lima Ribeiro, Fuchs, Lorenz, Röder, Heitmann, Gloaguen",
                   note="Its FX50 camera images (2.7 to 5.3 µm) are left out: the infrared spectrometer covers that range on the same pieces. Six of its 23 FENIX images are already in nir_hsi_types."),
    "madlib": dict(kind="web", url="https://doi.org/10.4121/059551d3-2383-4e20-af2d-011c9a59d3ac", files={}, licence_id="none found", public=False, title="MADLib, marine debris reflectance collected from 13 data sets", by="Ohall, Bisson, Garaba, Rivero-Calle and the authors of the 13 sets",
                   note="Its readme and record page state no licence, so for training here only, never shared. Paper: Earth Syst. Sci. Data 17, 7293 (2025)."),
    "epoxy_fatigue": dict(kind="web", url="Eur. J. Mech. A 2025, S0997-7538(25)00075-0", files={}, licence_id="CC-BY-4.0", title="DMA of a DGEBA epoxy, read off Fig. 9 of the paper", by="named in the paper"),
}


# ---- ToF-SIMS ----

KERN = ["ABS", "PA6", "PA66", "PC", "HDPE", "LDPE", "PET", "PMMA", "POM", "PP", "PS", "PTFE", "PU", "PVC"]
# One row per figure (positive and negative ions of each plastic in turn), one entry per panel: (highest label of the y axis, power of ten, its height above zero in pixels)
KERN_AXES = """
3 4 258|3 4 252|1 4 261|2 3 240|5 2 153|2 2 244
2 6 195|1.5 5 242|2 4 260|4 3 242|1 3 235|1 3 230
4 4 190|6 3 247|2 3 241|1.5 2 230|60 0 221|20 0 240
1 6 254|1 5 191|2 4 134|2 4 233|6 3 236|1.5 4 232
2 4 221|2 4 242|1 3 192|1 2 193|2 2 209|20 0 207
.5 7 137|2 5 183|6 4 239|2 4 230|1 4 177|5 3 153
1.5 4 227|1.5 4 242|1 4 205|6 3 267|1 3 193|4 2 209
1 6 202|6 5 239|4 5 234|4 4 241|6 5 255|4 3 217
4 4 234|3 4 217|5 2 154|1 2 207|40 0 262|30 0 245
1 6 179|6 4 259|3 3 253|5 2 173|2 3 235|5 2 170
4 4 194|4 4 205|1 3 242|50 0 173|40 0 218|30 0 236
1.5 6 238|6 4 242|2 3 134|2 3 264|4 3 219|2 3 264
6 4 265|1 4 246|3 3 227|1.5 2 233|1 2 225|30 0 236
5 5 150|2 5 242|2 5 261|1.5 4 219|4 3 180|1.5 4 241
5 4 145|4 4 230|1 4 179|2 3 263|4 2 267|5 2 144
1 6 135|2 6 240|2 5 194|2 5 217|2 4 201|1 4 216
2 5 257|1 5 206|2 4 246|1 4 190|5 3 163|2 3 139
.5 7 134|5 5 169|2 5 187|6 4 228|4 4 244|2 4 212
1 5 244|5 4 147|1 4 235|3 3 236|60 0 244|50 0 160
2 6 182|1 6 194|1 6 219|2 4 246|1 4 256|4 4 186
6 3 265|4 4 180|1 4 209|4 3 203|1.5 3 266|3 2 244
2 6 228|4 5 252|6 4 235|5 3 169|2 3 209|4 2 185
1 5 255|5 4 176|4 4 238|1 4 221|2 3 193|.5 3 136
3 6 228|4 5 260|.5 5 140|3 4 229|1 4 186|1 4 235
5 5 146|1 6 255|1 5 241|1 4 238|1 4 134|5 3 148
5 5 164|1.5 5 236|4 4 266|1 5 263|2 4 211|4 3 212
1.5 6 240|1 6 211|6 5 252|1 5 139|4 4 212|3 4 235
1 7 253|4 5 203|1.5 4 232|3 4 208|4 4 221|6 3 235"""
KERN_FIRST = (10, 60, 110, 160, 210, 260)  # the first labelled mass of each panel


def _runs(v, least, gap=0):
    """(first, last) of each stretch of True values; holes of up to `gap` are bridged."""
    i = np.flatnonzero(v)
    if not len(i):
        return []
    return [(a[0], a[-1]) for a in np.split(i, np.flatnonzero(np.diff(i) > gap + 1) + 1) if a[-1] - a[0] >= least]


def kern_panels(image):
    """The six frames of a figure as (left, right, bottom), in the order of rising mass."""
    line = image < 225
    out = []
    for lo, hi in ((0.03, 0.06), (0.53, 0.57)):
        found = {}
        for x in range(int(lo * image.shape[1]), int(hi * image.shape[1])):
            for top, bottom in _runs(line[:, x], 260 * image.shape[1] / 1800, 3):
                if not any(abs(bottom - b) < 9 for b in found):
                    found[bottom] = x
        for b, x in sorted(found.items()):  # the axis is the fullest row near the end of the frame's side
            rows = line[b - 10: b + 4, x + 3: x + 750].sum(1)
            out.append((x, b - 10 + int(rows.argmax())))
    assert len(out) == 6, out
    return out


def kern_ticks(image, left, bottom, scale):
    """Pixel of the first labelled mass and pixels per mass unit, from the long ticks below the axis."""
    below = image[bottom + round(9 * scale), left + 2: left + round(795 * scale)] < 225
    x = np.array([left + 2 + (a + b) / 2 for a, b in _runs(below, 0)])
    step = np.median(np.diff(x))
    assert len(x) >= 5 and np.all(abs(np.diff(x) - step) < 3), x
    return x[0], step / 10


def kern2019():
    import io
    import pymupdf
    from PIL import Image
    pdf = pymupdf.open(RAW / "kern2019/kern2019.pdf")
    pictures = [pdf.extract_image(i[0])["image"] for p in pdf for i in p.get_images() if i[2] > 1500 and i[3] > 1000]
    axes = [[tuple(map(float, c.split())) for c in r.split("|")] for r in KERN_AXES.split("\n")[1:]]
    assert len(pictures) == len(axes) == 28
    for n, (b, rows) in enumerate(zip(pictures, axes)):
        a = np.array(Image.open(io.BytesIO(b)).convert("L"))
        scale = a.shape[1] / 1800
        peaks = {}
        for (left, bottom), (value, power, tall), first in zip(kern_panels(a), rows, KERN_FIRST):
            x0, unit = kern_ticks(a, left, bottom, scale)
            plot = a[bottom - round(286 * scale): bottom - 1, left + 3: left + round(788 * scale)][::-1] < 170  # row 0 stands on the axis

            def height(dark):  # of the unbroken line that stands on the axis; peaks lean, so several columns are taken together
                gap = np.flatnonzero(~dark[2:-2] & ~dark[3:-1] & ~dark[4:])
                return 2 + gap[0] if len(gap) else len(dark)
            for m in range(first - 10, first + 51):
                lo, hi = (round(x0 + (m + d - first) * unit) - left - 3 for d in (-0.35, 0.6))
                if lo >= 0 and hi <= plot.shape[1] + 0.4 * unit:
                    w = plot[:, lo: hi + 1]
                    top = height(w.any(1)) - max(min(height(c) for c in w.T), 2)
                    if top >= 3:
                        peaks[m] = top * value * 10 ** power / tall
        m = KERN[n // 2]
        y = np.array(list(peaks.values()))
        yield dict(technique=f"ToF-SIMS, {'negative' if n % 2 else 'positive'} ions", material=m, material_label=m, sample=f"{m}, accession {1552 + n // 2:05d}", specimen=m, laboratory="Giessen (Kern)", instrument="IONTOF TOF.SIMS 5",
                   conditions="Bi3+ primary ions, 25 keV", notes="read off the figure: heights are good to a few per cent of the panel's strongest peak", x_unit="m/z", y_unit="relative", x=list(peaks), y=100 * y / y.max())


ABMAYR = {"high density polyethylene": ("HDPE", "HDPE"), "polyethylene": ("HDPE", "HDPE"), "polypropylene": ("PP", "PP"), "polystyrene": ("PS", "PS"), "polyethylene terephthalate": ("PET", "PET"), "polytetrafluoroethylene": ("PTFE", "PTFE")}


def abmayr2006():
    import pymupdf
    for page in pymupdf.open(RAW / "abmayr2006/abmayr2006.pdf").pages(25):
        text = [t.strip() for t in page.get_text().split("\n")]
        code = next(t for t in text if re.fullmatch(r"010\d\d-0\d", t))
        name = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text[text.index("Host Material") + 1]))
        words = [((w[0] + w[2]) / 2, (w[1] + w[3]) / 2, float(w[4])) for w in page.get_text("words") if re.fullmatch(r"\d+(\.\d+)?", w[4])]
        curve = max((g for g in page.get_drawings() if g["rect"].y0 < 420), key=lambda g: len(g["items"]))
        p = np.array([(q.x, q.y) for i in curve["items"] if i[0] == "l" for q in i[1:3]])
        zero = np.median(p[:, 1])
        row = max(((y, [(x, v) for x, yy, v in words if abs(yy - y) < 2]) for _, y, _ in words if zero < y < zero + 20), key=lambda r: len(r[1]))[1]
        slope, start = np.polyfit(*np.array(row).T, 1)
        assert np.abs(np.polyval((slope, start), [x for x, _ in row]) - [v for _, v in row]).max() < 0.6, (code, row)
        mass, high = slope * p[:, 0] + start, zero - p[:, 1]
        peaks = {m: high[k].max() for m in range(1, int(max(v for _, v in row)) + 1) if (k := (mass > m - 0.4) & (mass < m + 0.6)).any()}
        # the axis is printed from about mass 4, but the drawing goes on beneath the page: hydrogen is not in the printed spectrum
        peaks = {m: h for m, h in peaks.items() if m > 9}
        x, y = np.array([(m, h) for m, h in peaks.items() if h > 0.002 * max(peaks.values())]).T
        material, label = ABMAYR.get(name.lower(), (name, "other polymer"))
        yield dict(technique="ToF-SIMS, positive ions", material=material, material_label=label, sample=f"{name}, accession {code}", specimen=code, laboratory="Abmayr", instrument="PHI TRIFT-1", conditions="Ga+ primary ions",
                   notes="read off the figure", x_unit="m/z", y_unit="relative", x=x, y=100 * y / y.max())


# ---- RAMSES ----

RAMSES = {"PE_HD": ("HDPE", "HDPE"), "PE_LD": ("LDPE", "LDPE"), "PE_UHMW": ("UHMWPE", "HDPE")}


def ramses():
    import openpyxl
    top = RAW / "ramses"
    rows = openpyxl.load_workbook(top / "2_Polymer_library_index.xlsx", read_only=True, data_only=True)["Reflectance spectra"].iter_rows(max_col=30, max_row=60, values_only=True)
    about = {str(r[i]): (r[i + 1], r[i + 2]) for r in rows for i in range(len(r) - 2) if re.fullmatch(r"\w+_std\d", str(r[i]))}
    two = lambda p: np.array([[float(v) for v in q.split()[:2]] for q in p.read_text("latin-1").splitlines() if re.match(r"\s*[\d.]+[\s,;]+-?[\d.]", q)]).T
    for folder in sorted((top / "3_Spectral_Polymer_library").iterdir()):
        if not folder.is_dir():
            continue
        kind = folder.name.rsplit("_std", 1)[0]
        m, label = RAMSES.get(kind, (kind, kind))
        colour, supplier = about[folder.name]
        base = dict(material=m, material_label=label, sample=f"{folder.name}, {colour}, {supplier}", specimen=folder.name, laboratory="Helmholtz Institute Freiberg")
        nm, y = two(next(folder.glob("*PSR.sed")))
        yield dict(base, technique="Near-infrared reflectance", instrument="Spectral Evolution PSR 3500", conditions=f"point measurement; {colour}", x_unit="nm", y_unit="reflectance", x=nm, y=y / 100)
        nm, y = two(next(folder.glob("*FTIR.txt")))
        yield dict(base, technique="Infrared reflectance", instrument="Agilent 4300 handheld", conditions=f"reflectance against gold; {colour}", x_unit="cm-1", y_unit="reflectance", x=1e7 / nm, y=y / 100)
        x, y = two(next(p for p in folder.glob("*532nm*.txt")))
        yield dict(base, technique="Raman", instrument="Horiba LabRam ARAMIS", conditions=f"532 nm, 500 ms; {colour}", x_unit="cm-1", y_unit="counts", x=x, y=y)
        if folder.name in ("PC_std1", "PE_HD_std1", "PE_LD_std1", "PE_UHMW_std1", "PP_std1", "PET_std1"):
            continue  # the same images are in nir_hsi_types
        path = next(folder.glob("*VNIR_SWIR_HSI"))
        head = path.with_suffix(".hdr").read_text("latin-1")
        get = lambda k: re.search(rf"^{k}\s*=\s*(.*)", head, re.M)[1].strip()
        nm = np.array([float(v) for v in re.search(r"wavelength = \{([^}]*)\}", head)[1].split(",")])
        assert get("data type") == "12" and get("interleave") == "bsq" and get("byte order") == "0"
        cube = np.fromfile(path, "<u2").reshape(len(nm), -1) / 65535
        yield dict(base, technique="Near-infrared reflectance", instrument="AsiaFENIX camera", conditions=f"mean of the piece; {colour}", x_unit="nm", y_unit="reflectance", x=nm, y=cube[:, cube.max(0) > 0].mean(1))


# ---- MADLib ----

MADLIB = {"PETa": ("PET", "PET"), "PETc": ("PET", "PET"), "PS-XT": ("PS", "PS"), "PA6.6": ("PA66", "PA66"), "PE": ("PE", "PE (grade not stated)"), "HDPE_LDPE": ("PE", "PE (grade not stated)"), "Merlon": ("PC", "PC"),
          "EVA": ("EVA", "other polymer"), "FEP": ("FEP", "other polymer"), "TPE": ("TPE", "other polymer")}
MADLIB_LAB = {1: "Palermo (Corbari)", 13: "Palermo (Corbari)", 4: "South Florida (English)", 6: "VITO and VLIZ (Knaeps, Leone)", 11: "VITO and VLIZ (Knaeps, Leone)", 12: "VITO and VLIZ (Knaeps, Leone)"}
OBJECTS = {"Glass", "Metal", "Can", "Concrete", "Asphalt", "Cork", "Wood"}


def madlib():
    about = pd.read_csv(RAW / "madlib/MADLibMetaData.csv").rename(columns={"DataSetNumber": "DatasetNumber"})
    d = pd.concat(c[c.DataType.isin(["Mean", "Single"])] for c in pd.read_csv(RAW / "madlib/MADLibSpectralData.csv", chunksize=1500, low_memory=False))
    band = [c for c in d if re.fullmatch(r"x\d+", c)]
    nm = np.array([int(c[1:]) for c in band])
    near = (nm >= 1000) & (nm <= 1700)
    for r, y in zip(d.drop(columns=band).merge(about, on=["DatasetNumber", "SampleNumber"], how="left", validate="1:1").to_dict("records"), d[band].to_numpy(float)):
        if np.isfinite(y[near]).mean() < 0.8:
            continue
        said = lambda k: "" if pd.isna(r[k]) else str(r[k]).strip()
        plastic, thing, water = said("Polymer Type"), said("Object Type"), said("Aqueous State")
        if thing in ("Background", "Reference"):
            continue
        m, label = MADLIB.get(plastic, (plastic, plastic)) if plastic else ({"Can": "metal"}.get(thing, thing.lower()) if thing in OBJECTS else "litter, plastic not stated", "")
        colour = next((c.lower() for c in ("Black", "White", "Transparent", "Gray", "Blue", "Green", "Red", "Orange", "Yellow", "Brown", "Purple", "Multi") if r[c] == 1), "colour not stated")
        depth = said("Submergence Depth (mm)")
        note = [colour, thing.lower(), said("Weathering State").lower(), said("Lab Weathering Type").lower(), water.lower() + (f" {depth} mm deep" if depth else "")]
        yield dict(technique="Near-infrared reflectance" if water == "Dry" else "Near-infrared, wet or in water", material=m, material_label=label, sample=f"set {r['DatasetNumber']}, sample {r['SampleNumber']}", specimen=f"set {r['DatasetNumber']}, {m}, {thing}, {colour}",
                   laboratory=MADLIB_LAB.get(r["DatasetNumber"], "Oldenburg (Garaba)"), instrument=said("Instrument"), conditions="; ".join(v for v in note if v), notes=f"set {r['DatasetNumber']} of MADLib" + (f"; listed as {plastic}" if plastic and plastic != m else ""),
                   x_unit="nm", y_unit="reflectance", x=nm, y=y)


# ---- epoxy DMA ----

def epoxy_fatigue():
    """Storage modulus and loss factor of the untreated epoxy, from the picture of Fig. 9 (1000 x 641 pixels)."""
    import io
    import pymupdf
    from PIL import Image
    from .six_techniques import dma
    pdf = pymupdf.open(RAW / "epoxy_fatigue/epoxy_fatigue.pdf")
    a = np.array(Image.open(io.BytesIO(pdf.extract_image(pdf[7].get_images()[0][0])["image"])).convert("RGB")).astype(int)
    assert a.shape[:2] == (641, 1000)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    blue, green = (b > 200) & (r < 110) & (g > 110), (g > 90) & (r < 90) & (b < 90)
    for mask in (blue, green):
        mask[:, :100] = mask[:, 803:] = False
        mask[330:460, 95:395] = False  # the legend
    x = np.arange(104, 801)
    middle = lambda mask: pd.Series([np.flatnonzero(mask[:, i]).mean() if mask[:, i].any() else np.nan for i in x]).interpolate(limit=12).to_numpy()
    kelvin = 280 + (x - 148) / 5.7706
    modulus = 10 ** (3 - (middle(blue) - 189) / 224)
    tan = (561.5 - middle(green)) / 525.5
    keep = slice(None, None, 4)
    yield dma("epoxy", kelvin[keep] - 273.15, modulus[keep], tan[keep], material_label="epoxy", sample="DGEBA epoxy, not fatigued", specimen="DGEBA epoxy", laboratory="epoxy fatigue study", conditions="1 Hz, 2 K/min", notes="read off Fig. 9")


READERS = [kern2019, abmayr2006, ramses, madlib, epoxy_fatigue]
FILES = {"sims": "ToF-SIMS", "vibrational": "^Infrared reflectance|^Raman"}
