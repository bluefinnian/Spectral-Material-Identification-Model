"""Sources added in version 5: more laboratories for the plastics already held, and the corrected labels.

Importing this module adds the sources to the registry and their readers to the harvester.
"""
import io, re
import numpy as np, pandas as pd

from .harvest import adapter, dec, files, members, num, ramps, xy
from .literature import sheets
from .registry import SOURCES, zen
from .version4 import METALS as METALS_4, NOT_STATED, books, exo, men, metal, pairs, segments

SOURCES.update({
    # --- plastics of known identity, several techniques
    "treat_polymers": zen(4568684, r"commodityPolymers", state=dict(form="particle")),
    "asr_ftir": men("9639ptm44g", 1, r"zip$", state=dict(form="shredder residue")),
    # --- Raman
    "plastictrace_fraunhofer": zen(17079480, r"01_Spectra", lic=NOT_STATED, public_ok=False, state=dict(form="particle")),
    "plastictrace_parma": dict(kind="table", part_of="plastictrace_fraunhofer", licence_id=NOT_STATED, public_ok=False, url="https://zenodo.org/records/17079480", status="cleared", state=dict(form="particle")),
    "plastictrace_inrim": dict(kind="table", part_of="plastictrace_fraunhofer", licence_id=NOT_STATED, public_ok=False, url="https://zenodo.org/records/17079480", status="cleared", state=dict(form="particle")),
    "nanoplastics_raman": dict(kind="figshare", rec="22682512", patterns=[r"zip$"], licence_id="CC-BY-4.0", url="https://doi.org/10.6084/m9.figshare.22682512", status="cleared", state=dict(form="nanoparticle")),
    "ps_electro": zen(18306167, r"^Raman", state=dict(form="particle")),
    # --- melting curves
    "hdpe_keto": zen(16736507, r"FigS3\.csv$"),
    "hdpe_annealed": dict(kind="figshare", rec="30316660", patterns=[r"Surrey"], licence_id="CC-BY-4.0", url="https://doi.org/10.6084/m9.figshare.30316660", status="cleared", state=dict(form="film")),
    "pp_labware": zen(19370161, r"^DSC\.zip$"),
    "pet_textile_dsc": zen(19218215, r"DSC", state=dict(form="textile")),
    "petg_recycled": zen(17095619, r"zip$"),
    "pa6_tio2": zen(16983100, r"^dsc.*zip$", state=dict(form="fibre")),
    "plla_peo": zen(15056467, r"^DSC\.zip$"),
    "pla_cu": zen(20645239, r"^(purepla|sonuc).*xlsx$"),
    # --- both
    "pla_pbs_nfc": zen(15181676, r"^(XRD|FTIR|DSC)\.xlsx$", state=dict(form="film")),
    "pla_peaz": zen(15235199, r"^(XRD|FTIR|DSC|TGA)\.xlsx$"),
    "plla_pcl_cha": zen(20824751, r"^(DSC|FTIR).*(txt|csv)$", state=dict(form="filament")),
    "pe_weathered_film": zen(6907026, r"^(TGA|FTIR)", state=dict(form="film")),
    "pe_tire": zen(7385328, r"^(TGA|FTIR)"),
    "mulch_slovenia": zen(21530733, r"csv$", r"PBAT-PLA_FTIR\.xlsx$", state=dict(form="film")),
    # --- infrared
    "pet_mp_aged": zen(19238518, r"^FTIR"),
    "baby_bottles": zen(18471282, r"^FTIR", lic=NOT_STATED, public_ok=False),
    "mp_sorption": zen(13364659, r"^ATR", state=dict(form="particle")),
})

METALS = {
    "al_cu_li": ("cc-by-4.0", "https://zenodo.org/records/17847594"),
    "al_heat_resistant": ("cc-by-4.0", "https://doi.org/10.6084/m9.figshare.31553704"),
    "al_mo_nb_ti_zr": ("cc-by-4.0", "https://zenodo.org/records/15480835"),
    "al_ti_weld": ("cc-by-4.0", "https://zenodo.org/records/19471500"),
    "cr_nb_ti_zr": ("cc-by-4.0", "https://zenodo.org/records/16343902"),
    "cr_nb_ti_zr_2": ("cc-by-4.0", "https://zenodo.org/records/15424511"),
    "h13_printed": ("cc-by-4.0", "https://zenodo.org/records/19551684"),
    "hea_co_free": ("cc-by-4.0", "https://zenodo.org/records/15259664"),
    "hea_eutectic_mn": ("cc-by-4.0", "https://zenodo.org/records/17851234"),
    "heaf_b2": ("cc-by-4.0", "https://zenodo.org/records/4623002"),
    "martensitic_powder": ("cc-by-4.0", "https://zenodo.org/records/5070929"),
    "ni_foam": ("cc-by-4.0", "https://zenodo.org/records/13884418"),
    "ss304l_h2": ("cc-by-4.0", "https://zenodo.org/records/21398969"),
    "steel_40kh": ("cc-by-4.0", "https://zenodo.org/records/23077867"),
    "tc6_polished": ("cc-by-4.0", "https://zenodo.org/records/21991150"),
    "ti15mo": ("cc-by-4.0", "https://zenodo.org/records/14653251"),
    "ti5553_mo": ("cc-zero", "https://zenodo.org/records/10457934"),
    "zn_mg": ("cc-by-4.0", "https://zenodo.org/records/10371468"),
}
assert not set(METALS) & set(METALS_4)
SOURCES.update({f"metal_{k}": dict(kind="table", licence_id=lic, url=url, status="cleared", state=dict(phase="crystalline", form="metal")) for k, (lic, url) in METALS.items()})
adapter(*(f"metal_{k}" for k in METALS))(metal)


# ================================================================ spectra drawn in a document
def scale(words, rounding=0.0):
    """Slope and offset that turn a position on the page into the value printed there; words: [(position, value)], values rounded to `rounding`."""
    p, v = np.array(words, float).T
    a = np.polyfit(p, v, 1)
    assert np.abs(np.polyval(a, p) - v).max() < .02 * np.ptp(v) + rounding, f"axis labels do not lie on a line: {words}"
    return a


def polyline(paths):
    """One curve from consecutive drawn paths: its points, one per position."""
    p = np.array([(q.x, q.y) for d in paths for it in d["items"] for q in it[1:3]], float)
    x, i = np.unique(np.round(p[:, 0], 3), return_inverse=True)
    return x, np.bincount(i, p[:, 1]) / np.bincount(i)


def trace(img, rgb):
    """Heights of the curve drawn in one colour of a screenshot: (column, row) where it is visible."""
    hit = (np.abs(img.astype(int) - rgb) < 40).all(2)
    col = np.flatnonzero(hit.any(0))
    return col, hit[:, col].argmax(0)


TREAT = {"Water control": "kept in water (control)", "H2O2 Fe uncooled": "Fenton's reagent, uncooled", "H2O2 Fe cooled": "Fenton's reagent, cooled", "KOH + NaClO": "KOH and NaClO", "Pentane": "pentane",
         "H2O2 LT": "hydrogen peroxide, long term", "SPT": "sodium polytungstate"}


@adapter("treat_polymers")
def _(s):
    """The infrared spectra are drawn as lines in the file, so every point is recovered. The Raman spectra are screenshots: a curve is read off by its colour, with about 4.5 cm-1 per pixel."""
    import pymupdf
    f = files(s.sid, r"pdf$")[0]
    doc, seen = pymupdf.open(f), set()
    for page in doc:
        spans = [t for b in page.get_text("dict")["blocks"] for ln in b.get("lines", []) for t in ln["spans"]]
        # legend entries: "ABS_REF", "ABS ref 532 nm", "ABS_Water control_2"
        legend = {}
        for t in spans:
            m = re.match(r"\s*(PA ?6\.6|PA ?66|PA ?6|PA ?12|[A-Z]+)[_ ](.+)$", t["text"].strip())
            if m and re.search(r"ref\b|_\d$", t["text"].strip(), re.I) and t["bbox"][0] < 330:
                legend[t["color"]] = (m[1].replace(" ", "").replace("PA6.6", "PA66"), m[2])
        if len(legend) < 3 or len({v[0] for v in legend.values()}) != 1:
            continue
        pol = next(iter(legend.values()))[0]
        text = page.get_text()

        def out(name, kind, x, y, **cond):
            ref = bool(re.match(r"ref", name, re.I))
            if ref and (pol, kind) in seen:  # the reference is repeated on every page
                return
            what, rep = ("reference", "") if ref else re.match(r"(.+?)_(\d)$", name).groups()
            k = dict(sample=f"{pol} {what} {rep}".strip(), raw_file=f"{f.name}#page{page.number + 1}/{name}", prep=None if ref else "treated: " + TREAT.get(what.strip(), what.strip()))
            ok = s.ir(pol, x, y, instrument="PerkinElmer Spotlight 400 FTIR, ATR (microplastic treatment study)", kind="absorbance (ATR)", cond=dict(mode="ATR", **cond), **k) if kind == "ir" else \
                s.raman(pol, x, y, instrument="Raman microscope, 532 nm (microplastic treatment study)", cond=dict(laser_nm=532, **cond), **k)
            if ref and ok:
                seen.add((pol, kind))
        curves = [d for d in page.get_drawings() if len(d["items"]) > 1000]
        if curves:
            mid = lambda t, a: (t["bbox"][a] + t["bbox"][a + 2]) / 2
            nums = [(t, num(t["text"])) for t in spans]
            left = next(t for t, v in nums if v == 4000)  # the label at the left end of the wavenumber axis
            xs = scale([(mid(t, 0), v) for t, v in nums if 500 <= v <= 4000 and abs(mid(t, 1) - mid(left, 1)) < 2])
            ys = scale([(mid(t, 1), v) for t, v in nums if abs(v) < 5 and "," in t["text"] and t["bbox"][2] < mid(left, 0)], rounding=.01)
            for d in curves:
                c = sum(round(v * 255) << (16 - 8 * i) for i, v in enumerate(d["color"]))
                if c in legend:
                    x, y = polyline([d])
                    out(legend[c][1], "ir", np.polyval(xs, x), np.polyval(ys, y), read_from="line drawing in the deposited PDF")
        elif re.search(r"^Raman$", text, re.M) and page.get_images():
            im = max(page.get_images(), key=lambda q: q[2] * q[3])
            px = pymupdf.Pixmap(doc, im[0])
            if px.n != 3:
                px = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.Pixmap(px, 0) if px.alpha else px)
            img = np.frombuffer(px.samples, "u1").reshape(px.h, px.w, 3)
            axis = raster_axis(img)
            if axis is None:
                continue
            x0, y0, slope, offset = axis
            for c, (_, name) in legend.items():
                rgb = np.array([c >> 16, c >> 8 & 255, c & 255])
                area = img[:y0 - 1, x0 + 2:]
                col, row = trace(area, rgb)
                x = (col + x0 + 2) * slope + offset
                w = (x > 300) & (x < 3150)
                col, row, x = col[w], row[w], x[w]
                full = np.arange(np.ceil((300 - offset) / slope), np.floor((3150 - offset) / slope)) - x0 - 2
                if len(col) < .8 * len(full) or np.diff(col).max() > 25:
                    continue  # too much of it lies behind the other curves
                out(name, "raman", full * slope + (x0 + 2) * slope + offset, y0 - np.interp(full, col, row), read_from="screenshot in the deposited PDF, 4.5 cm-1 per pixel",
                    hidden_share=round(1 - len(col) / len(full), 2))


def raster_axis(img):
    """(column of the y axis, row of the x axis, cm-1 per column, offset) of a WITec screenshot; long ticks stand every 500 cm-1, the first at 500."""
    dark = (img < 60).all(2)
    y0 = int(np.argmax(dark.sum(1)))
    x0 = int(np.argmax(dark[:y0].sum(0)))
    if dark[y0].sum() < .6 * img.shape[1] or dark[:y0, x0].sum() < .6 * y0:
        return None
    below = dark[y0 + 1:y0 + 14]
    length = np.array([np.argmin(np.r_[c, False]) for c in below.T])
    t = np.flatnonzero(length >= max(length[x0:].max() - 1, 4))
    t = t[t > x0 + 5]
    t = t[np.r_[True, np.diff(t) > 3]]
    if len(t) not in (6, 7) or np.ptp(np.diff(t)) > 3:
        return None
    a = np.polyfit(t, 500 * np.arange(1, len(t) + 1), 1)
    return x0, y0, a[0], a[1]


@adapter("asr_ftir")
def _(s):
    """Print-outs of library searches. Only the measured spectrum is read, never the commercial library spectra printed below it.
    The depositor's name for a piece rests on that search, so it is a library match unless the plastic's own bands are there."""
    import pymupdf
    for f in files(s.sid, r"zip$"):
        for n, b in members(f, r"\.xps$"):
            m = re.match(r"(\d+)[- ]*(.+?)(?: ?maybe\.?)?\.xps$", n.split("/")[-1], re.I)
            if not m or "maybe" in n:
                continue
            page = pymupdf.open(stream=b, filetype="xps")[0]
            long = [d for d in page.get_drawings() if len(d["items"]) > 20 and d["type"] == "s"]
            if not long:
                continue
            first = [d for d in long if d["color"] == long[0]["color"] and d["rect"].y1 < 150]  # the top panel
            words = [w for w in page.get_text("words")]
            xs = [((w[0] + w[2]) / 2, float(w[4])) for w in words if re.fullmatch(r"[1-3][05]00", w[4]) and w[1] < 400]
            ys = [((w[1] + w[3]) / 2, float(w[4])) for w in words if re.fullmatch(r"-?\d+\.\d+", w[4]) and w[0] < 66 and 60 < (w[1] + w[3]) / 2 < 143]
            if not first or len(xs) < 4 or len(ys) < 2:
                continue
            x, y = polyline(first)
            x, y = np.polyval(scale(xs), x), np.polyval(scale(ys, rounding=.01 if ys[0][1] % .1 or max(v for _, v in ys) < .3 else .05), y)
            piece = m[2].strip().upper()
            raw = {"PO": "polyolefin", "PP+PE": "PP/PE mixture", "PE+PP": "PP/PE mixture", "66": "PA66", "POLYO": "polyolefin"}.get(piece, piece)
            seen = bands_say(piece, x, y)
            mix = "PP+PE" in piece or "PE+PP" in piece
            s.ir(raw, x, y, mix="polymer_blend" if mix else None, comp={"PP": None, "PE": None} if mix else None, instrument="Thermo Nicolet FTIR, ATR (automotive shredder residue study)",
                 sample="/".join(n.split("/")[-2:])[:-4], raw_file=f"{f.name}::{n}", kind="absorbance (ATR)", basis="expert_assignment" if seen else "library_match",
                 cond=dict(mode="ATR", read_from="line drawing in the deposited print-out", own_bands_present=seen))


def bands_say(name, x, y):
    """Whether a spectrum shows the bands that belong to the named plastic, and not those of its nearest look-alike."""
    o = np.argsort(x)
    x, y = x[o], y[o]
    if x[0] > 700 or x[-1] < 3000:
        return False
    ref = max(np.ptp(y[(x > 700) & (x < 3100)]), 1e-9)

    def band(c, w=8, off=22):
        near = lambda q: np.interp(q, x, y)
        return (near(np.arange(c - w, c + w + 1)).max() - (near(c - off) + near(c + off)) / 2) / ref
    ring = band(699) > .15 and band(1493, 6, 14) > .03
    return bool({"ABS": lambda: ring and band(2237) > .01, "PS": lambda: ring and band(2237) < .004,
                 "PC": lambda: band(1770, 12, 40) > .2 and band(1504) > .15, "PA": lambda: band(1640, 12, 50) > .2 and band(1540, 14, 50) > .15,
                 "PMMA": lambda: band(1725, 12, 40) > .2 and band(1145, 14, 60) > .2 and not ring, "PE": lambda: band(2915, 10, 45) > .3 and band(719, 12, 25) > .05 and band(1376, 5, 12) < .03}.get(name, lambda: False)())


# ================================================================ Raman
@adapter("plastictrace_fraunhofer", "plastictrace_parma", "plastictrace_inrim")
def _(s):
    f = files("plastictrace_fraunhofer", r"xlsx$")[0]
    d = sheets(f)["Spectra selection"]
    names = d.iloc[10].astype(str)
    x = d.iloc[12:, 10].map(num).to_numpy(float)
    lab = {"plastictrace_fraunhofer": "F", "plastictrace_parma": "UP", "plastictrace_inrim": "I"}[s.sid]
    ins = {"F": "Raman microscope of Fraunhofer (PlasticTrace)", "UP": "Raman microscope of the University of Parma (PlasticTrace)", "I": "Raman microscope of INRIM (PlasticTrace)"}[lab]
    for j in range(11, 206):
        m = re.fullmatch(r"([A-Za-z-]+?)(\d*) ([WM]?)([\d_]+) \((F|UP|I)(-LW|-HG)?\)", names[j].strip()) or re.fullmatch(r"(PA)(\d+) ()(\d+) \((UP)()\)", names[j].strip())
        if not m or m[5] != lab or m[1] == "no-PET":  # the "no-PET" particles are not named
            continue
        y = np.nan_to_num(d.iloc[12:, j].map(num).to_numpy(float))
        end = np.flatnonzero(np.diff(y))[-1] + 1  # filled with one value where the instrument did not measure
        if names[j].startswith("PE 02 (UP)"):
            continue  # filed as polyethylene, but its lines (1612, 1725, 3079) are PET's
        s.raman(m[1] + m[2], x[:end], y[:end], instrument=ins, sample=names[j].strip(), raw_file=f"{f.name}#col{j}",
                cond=dict(setting={"-LW": "quality index 40 to 60", "-HG": "quality index 60 to 100"}.get(m[6] or "")))


@adapter("nanoplastics_raman")
def _(s):
    for f in files(s.sid, r"zip$"):
        for n, b in members(f, r"txt$"):
            pol = n.split("/")[-2]
            if pol != "BLANK":  # the bare substrate
                x, y = xy(dec(b))
                s.raman(pol, x, y, instrument="Raman microscope, model not in the deposit (nanoplastics study)", sample=n.split("/")[-1][:-4], raw_file=f"{f.name}::{n}")


@adapter("ps_electro")
def _(s):
    f = files(s.sid, r"xlsx$")[0]
    d = next(iter(sheets(f).values()))
    x = d.iloc[2:, 0].map(num).to_numpy(float)
    for j in range(1, 5):
        h = num(d.iat[0, j])
        s.raman("PS", x[x > 100], d.iloc[2:, j].map(num).to_numpy(float)[x > 100], instrument="Raman, model not stated (polystyrene electro-oxidation study)", sample=f"{h:g} h", raw_file=f"{f.name}#col{j}",
                prep=f"electrochemically oxidised for {h:g} h" if h else "untreated")


# ================================================================ melting curves
@adapter("hdpe_keto")
def _(s):
    f = files(s.sid)[0]
    d = pd.read_csv(f, header=None, encoding="utf-8-sig", low_memory=False)
    for j in range(1, d.shape[1], 2):
        m = re.match(r"(HDPE-77|K([\d.]+)-\d+) (Cooling|Heating)", str(d.iat[0, j]).strip())
        if m:
            T, y = pairs(d, 2, j - 1)
            seg = m[3].lower()
            raw = "HDPE" if m[1] == "HDPE-77" else f"HDPE with {m[2]} % keto groups in the chain"
            s.dsc(raw, T, y, kind="heat capacity signal J/(g K)", instrument="DSC, model not stated (keto polyethylene study)", sample=m[1], raw_file=f"{f.name}#col{j}",
                  cond=dict(segment=seg, exotherm_direction=exo(T, y, seg)))


@adapter("hdpe_annealed")
def _(s):
    for f in files(s.sid, r"zip$"):
        for n, b in members(f, r"DSC raw data\.xlsx$"):
            for sh, d in sheets(io.BytesIO(b)).items():
                for j in range(d.shape[1] - 1):
                    if str(d.iat[2, j]).strip() != "Temperature":
                        continue
                    h = str(d.iat[1, j]).strip()
                    m = re.search(r"(\d+) h, (\d+) oC", h)
                    T, y = pairs(d, 4, j)
                    segments(s, "HDPE", T, y, instrument="TA Instruments DSC (Surrey, HDPE film study)", sample=h, raw_file=f"{f.name}::{n}#{sh}/col{j}", lo=60,
                             prep=f"annealed {m[1]} h at {m[2]} C" if m else "as received")


@adapter("pp_labware")
def _(s):
    for f in files(s.sid, r"zip$"):
        for n, b in members(f, r"txt$"):
            seg = "heating" if "heating" in n else "cooling"
            a = re.findall(r"^\s*\d+\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s*$", dec(b), re.M)
            a = np.array([[num(v) for v in r] for r in a], float)
            segments(s, "PP" + (", recycled" if "REG" in n else ""), a[:, 2], a[:, 1], a[:, 0] / 60, instrument="Mettler Toledo DSC (laboratory plastics recycling study)", sample=n.split("/")[-1][:-4].rsplit("_", 1)[0],
                     raw_file=f"{f.name}::{n}", lo=80, form="recycled pellet" if "REG" in n else "pellet")


@adapter("pet_textile_dsc")
def _(s):
    f = files(s.sid, r"csv$")[0]
    a = np.array([[num(v) for v in ln.split(";")[2:4]] for ln in dec(f.read_bytes()).splitlines()[1:]], float)
    a = a[np.isfinite(a).all(1)]
    a = a[a[:, 0] > 5]  # without the starting jump
    s.dsc("PET", a[:, 0], a[:, 1], instrument="DSC, model not stated (metal coated PET textile study)", sample="PET textile", raw_file=f.name,
          cond=dict(segment="heating", heating_rate_K_min=10.0, read_from_heat=2, exotherm_direction=exo(a[:, 0], a[:, 1], lo=150)))


@adapter("petg_recycled")
def _(s):
    brand = dict(P="Polymaker", O="Overture", H="Hatchbox")
    for f in files(s.sid, r"zip$"):
        for n, b in members(f, r"DSC data\.xlsx$"):
            for sh, d in sheets(io.BytesIO(b)).items():
                m = re.fullmatch(r"([POH])(\d)", sh.strip())
                if not m:
                    continue
                row = next(i for i in range(4) if str(d.iat[i, 0]).strip() == "Time")
                for k, j in enumerate((0, 3, 6)):
                    a = d.iloc[row + 2:, [j, j + 1, j + 2]].map(num).to_numpy(float)
                    a = a[np.isfinite(a).all(1)]
                    seg = ("heating", "cooling", "heating")[k]
                    r = [q for q in ramps(a[:, 1], a[:, 2], a[:, 0]) if q[0] == seg]
                    if r:
                        i = max(r, key=lambda q: len(q[1]))
                        T, y = a[i[1], 1], a[i[1], 2]
                        on = (T > T.min() + 4) & (T < T.max() - 4)  # without the starting and ending jumps
                        s.dsc("PETG", T[on], y[on], instrument="TA Instruments DSC (PETG recycling study)", sample=f"{brand[m[1]]}, recycled {m[2]} times", form="filament", raw_file=f"{f.name}::{n}#{sh}/col{j}",
                              cond=dict(segment=seg, read_from_heat={0: 1, 2: 2}.get(k), exotherm_direction="up", **{f"{seg}_rate_K_min": round(i[2], 1)}))


@adapter("pa6_tio2")
def _(s):
    for f in files(s.sid, r"zip$"):
        for n, b in members(f, r"curves_de\d+/.*csv$"):
            m = re.search(r"/([^/]+)_de(\d+)\.csv$", n)
            d = pd.read_csv(io.BytesIO(b))
            c = m[1]
            w = re.search(r"([\dp]+)wt", c)
            wt = float(w[1].replace("p", ".")) if w else 0
            T, y = d["Temperature_C"].to_numpy(float)[::-1], d.iloc[:, 2].to_numpy(float)[::-1]
            s.dsc("PA6" if not wt else f"PA6 with {wt:g} wt% TiO2", T, y, comp={"PA6": 100 - wt, "TiO2": wt} if wt else None, mix="filled_polymer" if wt else None, instrument="DSC, model not stated (PA6/TiO2 fibre study)",
                  sample=c, raw_file=f"{f.name}::{n}", cond=dict(segment="cooling", cooling_rate_K_min=float(m[2]), exotherm_direction=exo(T, y, "cooling"), note="baseline corrected by the authors"))


@adapter("plla_peo")
def _(s):
    for f in files(s.sid, r"zip$"):
        for n, b in members(f, r"txt$"):
            m = re.search(r"/(\d+)_(\d+)[_ ](unannealed|annealed|eluted)_+(\d)", n)
            a = re.findall(r"^\s*\d+\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s*$", dec(b), re.M)
            a = np.array([[num(v) for v in r] for r in a], float)
            p, q, eluted = float(m[1]), float(m[2]), m[3] == "eluted"
            raw = "PLLA" if q == 0 else "PEO" if p == 0 else f"PLLA/PEO {p:g}/{q:g}" + (", PEO washed out" if eluted else "")
            two = p and q
            segments(s, raw, a[:, 2], a[:, 1], a[:, 0] / 60, comp=({"PLLA": p, "PEO": q} if not eluted else {"PLLA": None, "PEO": None}) if two else None, mix="polymer_blend" if two else None,
                     instrument="Mettler Toledo DSC (Eustachian tube stent study)", sample=f"{m[1]}/{m[2]} {m[3]} {m[4]}", raw_file=f"{f.name}::{n}", lo=30, prep=m[3], cond=dict(exotherm_direction="up"))


def hitachi(f):
    """(header, column names, array) of a Hitachi thermal analysis sheet."""
    d = next(iter(sheets(f).values()))
    row = next(i for i in range(40) if str(d.iat[i, 0]).strip() == "Time")
    head = {str(d.iat[i, 0]).strip(): d.iat[i, 1] for i in range(row)}
    a = d.iloc[row + 2:].map(num).to_numpy(float)
    return head, [str(c).strip() for c in d.iloc[row]], a[np.isfinite(a[:, :4]).all(1)]


@adapter("pla_cu")
def _(s):
    for f in files(s.sid, r"xlsx$"):
        head, cols, a = hitachi(f)
        code, mass = str(head["Sample Name"]), num(head["Sample Weight"])
        w = {} if code == "purepla" else dict(comp={"PLA": None, "Cu": None}, mix="filled_polymer")
        raw = "PLA with copper, share not in the file" if w else "PLA"
        k = dict(sample=code, raw_file=f.name, **w)
        if "TG" in cols:
            y = a[:, cols.index("TG")]
            y = y / y[:20].mean() * 100 if y[0] > 1000 else 100 + (y - y[0]) / mass / 10  # micrograms, counted from the sample mass or from zero
            s.tga(raw, a[:, 1], y, instrument="Hitachi STA (PLA/copper study)", cond=dict(sample_mass_mg=mass), **k)
        else:
            segments(s, raw, a[:, 1], a[:, 2] / 1000 / mass, a[:, 0], instrument="Hitachi DSC (PLA/copper study)", cond=dict(sample_mass_mg=mass), lo=120, **k)


# ================================================================ several techniques
def nfc(name):
    """Components of the PLA/PBS sheets. The shares are in the paper, not in the deposit."""
    if name in ("PLA", "PBS"):
        return dict(raw=name)
    c = {"PLA": None, "PBS": None} | ({"nanofibrillated cellulose": None} if "NFC" in name else {})
    return dict(raw="PLA/PBS blend" + (" with nanocellulose" if "NFC" in name else "") + (", compatibilised" if "comp" in name else ""), comp=c, mix="polymer_blend")


@adapter("pla_pbs_nfc")
def _(s):
    for f in files(s.sid, r"xlsx$"):
        for sh, d in sheets(f).items():
            if sh.strip() in ("NFC", "f-NFC"):
                w = dict(raw="nanofibrillated cellulose", label="cellulose")
            else:
                w = nfc(sh.strip())
            x, y = pairs(d, 2)
            k = dict(sample=sh.strip().replace("NFC comp", "comp NFC").replace("f-comp", "comp f-"), raw_file=f"{f.name}#{sh}")
            raw = w.pop("raw")
            if "XRD" in f.name:
                s.add(raw, "xrd", x, y, unit="deg 2theta", kind="counts per second", instrument="Rigaku MiniFlex (Thessaloniki, PLA/PBS study)", cond=dict(wavelength_assumed="Cu K-alpha"), **k, **w)
            elif "FTIR" in f.name:
                s.ir(raw, x, y, instrument="FTIR of the Thessaloniki PLA/PBS study", **k, **w)
            else:
                s.dsc(raw, x, y, instrument="PerkinElmer DSC (Thessaloniki, PLA/PBS study)", cond=dict(segment="heating", exotherm_direction="down"), **k, **w)


@adapter("pla_peaz")
def _(s):
    HEAT = {"as received": ("heating", 1), "quenched": ("heating", 2), "cooling": ("cooling", None), "slow heating": ("heating", 3), "annealed": ("heating", 4)}

    def name(sh):
        m = re.search(r"([\d.]+)-([\d.]+)$", sh)
        if not m:
            return dict(raw="PLA") if sh.strip() == "PLA" else dict(raw="poly(ethylene azelate)", label="other polymer")
        return dict(raw=f"block copolyester of PLA and poly(ethylene azelate) {m[1]}/{m[2]}", label="other polymer")
    for f in files(s.sid, r"xlsx$"):
        for sh, d in sheets(f).items():
            w = name(sh.strip())
            raw = w.pop("raw")
            k = dict(sample=sh.strip(), **w)
            ins = "Thessaloniki, PLA/PEAz study"
            if "FTIR" in f.name:
                x, y = pairs(d, 2)
                s.ir(raw, x, y, instrument=f"FTIR ({ins})", raw_file=f"{f.name}#{sh}", **k)
            elif "TGA" in f.name:
                T, y = pairs(d, 1)
                s.tga(raw, T, y, instrument=f"TGA ({ins})", raw_file=f"{f.name}#{sh}", **k)
            elif "XRD" in f.name:
                for j in range(0, d.shape[1] - 1, 2):
                    x, y = pairs(d, 2, j)
                    s.add(raw, "xrd", x, y, unit="deg 2theta", kind="counts", instrument=f"diffractometer ({ins})", raw_file=f"{f.name}#{sh}/col{j}", prep="annealed" if j else "as received", cond=dict(wavelength_assumed="Cu K-alpha"), **k)
            else:
                for j in range(0, d.shape[1] - 1, 2):
                    h = str(d.iat[0, j]).strip()
                    key = next((q for q in HEAT if h.startswith(q)), None)
                    if key:
                        T, y = pairs(d, 3, j)
                        seg, heat = HEAT[key]
                        s.dsc(raw, T, y, instrument=f"DSC ({ins})", raw_file=f"{f.name}#{sh}/col{j}", prep=key if key in ("as received", "quenched", "annealed") else None,
                              cond=dict(segment=seg, read_from_heat=heat, exotherm_direction="down"), **k)


@adapter("plla_pcl_cha")
def _(s):
    for f in files(s.sid, r"(txt|csv)$"):
        m = re.search(r"-(\d+)CHA", f.name)
        w = float(m[1]) if m else 0
        raw = "PLLA/PCL blend" + (f" with {w:g} % carbonated apatite" if w else "")
        k = dict(comp={"PLLA": None, "PCL": None} | ({"apatite": None} if w else {}), mix="polymer_blend", sample=f.name.split("-", 1)[1].rsplit(".", 1)[0], raw_file=f.name)
        t = f.read_bytes().decode("latin1")
        if f.name.startswith("DSC"):
            a = np.array([[num(v) for v in ln.split("\t")[:3]] for ln in t.split("[Data]")[1].splitlines()[3:] if ln.count("\t") >= 2], float)
            segments(s, raw, a[:, 1], a[:, 2], a[:, 0] / 60, kind="heat flow mW", instrument="Shimadzu DSC (PLLA/PCL apatite study)", lo=130, cond=dict(atmosphere="nitrogen"), **k)
        else:
            x, y = xy(t)
            ok = (x > 405) & (y != 0)
            s.ir(raw, x[ok], y[ok], kind="transmittance %" if np.median(y[ok]) > 5 else "absorbance", instrument="Shimadzu FTIR (PLLA/PCL apatite study)", **k)


@adapter("pe_weathered_film", "pe_tire")
def _(s):
    ins = "(Ljubljana, polyethylene weathering)"
    for f in files(s.sid):
        items = list(members(f, r"(txt|ASC)$")) if f.suffix == ".zip" else [(f.name, f.read_bytes())]
        for n, b in items:
            base = n.split("/")[-1].rsplit(".", 1)[0]
            aged = "weathered" if re.search("Weathered|Degraded|1000h", base) else "new"
            if s.sid == "pe_tire" and not re.search(r"PE|Tire", base):
                continue
            raw, lab = ("tyre rubber", "other polymer") if "Tire" in base or "Michein" in base else ("PE with pro-oxidant", None) if "OXO" in base else ("PE", None)
            k = dict(label=lab, sample=base.split("_", 1)[-1] if f.suffix != ".zip" else base, raw_file=f"{f.name}::{n}" if f.suffix == ".zip" else n, prep=aged)
            if n.endswith("xlsx"):
                d = next(iter(sheets(io.BytesIO(b)).values()))
                off = {1: 0, 2: .1, 3: .2, 4: .3}
                for j in range(1, d.shape[1]):
                    x, y = pairs(d.iloc[:, [0, j]], 1)
                    if len(x):
                        y = np.where(y > 100, y / 1e4, y)  # the sheet lost the decimal point of absorbances above 1
                        s.ir(raw, x, y, instrument=f"FTIR, ATR {ins}", **{**k, "sample": f"{k['sample']} curve {j}", "raw_file": f"{n}#col{j}", "prep": "weathering stage %d of the deposit" % j}, cond=dict(mode="ATR", note="shifted upwards by the authors for plotting"))
            elif "TGA" in f.name:
                rows = [ln.split() for ln in dec(b).splitlines() if re.match(r"\s*\d+(\s+[-\d.,e+]+){2,}\s*$", ln)]
                a = np.array([[num(r[1]), num(r[4 if len(r) == 6 else 2])] for r in rows], float)  # index, temperature, weight; or index, temperature, time, heat flow, weight, set point
                y = a[:, 1]
                s.tga(raw, a[:, 0], y if np.nanmax(y) > 50 else y * 100, instrument=f"Mettler Toledo TGA {ins}", **k)
            else:
                x, y = xy(dec(b).split("#DATA")[-1])
                s.ir(raw, x, y, kind="transmittance %", instrument=f"FTIR, ATR {ins}", cond=dict(mode="ATR"), **k)


@adapter("mulch_slovenia")
def _(s):
    # "zag" films were aged in the laboratory, "soil" films were buried in the field
    state = dict(new="new", zag="aged in the laboratory", soil="buried in agricultural soil")
    for f in files(s.sid, r"csv$"):
        m = re.match(r"(PE|multibio)_(new|zag|soil)_(\d)_", f.name)
        if m:  # the other brands are starch blends whose make-up the deposit does not give
            x, y = xy(dec(f.read_bytes()))
            w = {} if m[1] == "PE" else dict(comp={"PBAT": None, "PLA": None}, mix="polymer_blend")
            s.ir("PE" if m[1] == "PE" else "PBAT/PLA mulch film", x, y, kind="transmittance %", instrument="FTIR, ATR (Slovenian mulch film study)", sample=f"{m[1]} {m[2]} {m[3]}", raw_file=f.name, prep=state[m[2]], cond=dict(mode="ATR"), **w)


@adapter("pet_mp_aged")
def _(s):
    for f in files(s.sid, r"zip$"):
        for n, b in members(f, r"csv$"):
            day = re.search(r"Day (\d+)", n)[1]
            x, y = xy(dec(b))
            if np.abs(y).max() > .2:
                continue  # days 0 and 30: spoilt by clipped points tens of times above the spectrum
            s.ir("PET", x, y, instrument="FTIR, ATR (PET microplastic degradation study)", sample=f"day {day}", raw_file=f"{f.name}::{n}", prep=f"degraded for {day} days" if day != "0" else "new", form="particle", cond=dict(mode="ATR"))


@adapter("baby_bottles")
def _(s):
    for zf, n, b in books(s.sid, r"txt$"):
        base = n.split("/")[-1][:-4]
        x, y = xy(dec(b))
        raw, k = ("PP", {}) if base.startswith("PP") else ("polyamide bottle with aromatic ring lines", dict(label="other polymer"))
        s.raman(raw, x, y, **k, cond=dict(note="lines stand about 10 cm-1 below their usual places"), instrument="vibrational spectrometer, model not stated (infant bottle study)", sample=base, raw_file=f"{zf}::{n}", form="bottle" if "bottle" in base else "particle")


@adapter("mp_sorption")
def _(s):
    for zf, n, b in books(s.sid, r"Microplastics.*xlsx$"):
        d = next(iter(sheets(io.BytesIO(b)).values()))
        for j in range(d.shape[1] - 1):
            if str(d.iat[3, j]).startswith("Wavenumber"):
                x, y = pairs(d, 4, j)
                raw = str(d.iat[2, j]).strip()
                s.ir(raw, x, y, kind="transmittance %" if np.median(y) > 5 else "absorbance", instrument="FTIR, ATR (pesticide sorption study)", sample=raw, raw_file=f"{zf}::{n}#col{j}", cond=dict(mode="ATR"))
