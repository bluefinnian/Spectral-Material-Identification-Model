"""Six more techniques: near-infrared reflectance, dynamic mechanical analysis (DMA), evolved gas (TGA with infrared), density, CHNS analysis, ToF-SIMS.

usage: python -m agents.six_techniques [fetch|build]      (no argument = both)

corpus/techniques/near_infrared, dma, evolved_gas .parquet   curves, in the columns of agents/techniques.py
    near-infrared  x in nm, y the reflectance
    DMA            x in C, y the storage modulus in MPa, y2 the loss factor (tan delta)
    evolved gas    infrared absorbance of the gas at each weight loss, and the weight curve
corpus/techniques/sims.parquet, vibrational.parquet          ToF-SIMS peaks, and infrared and Raman of the RAMSES pieces, from agents/supplied.py
corpus/techniques/density.parquet, chns.parquet              one row per value; measured = False means calculated
data/raw/hand_values/*.csv holds the values read from papers. It stays out of the public repository.
"""
import csv, io, json, re, sys, tempfile, zipfile
import numpy as np, pandas as pd

from . import techniques as T
from .harvest import OUT, RAW
from . import supplied
from .molecules import _z
from .techniques import DEST, members, nrel, numbers, sheets, stem


def _m(rec, title, by, **k):
    api = "https://data.mendeley.com/public-api"
    return dict(kind="web", url=f"https://data.mendeley.com/datasets/{rec}/1", licence_url=f"{api}/datasets/{rec}/snapshot/1", licence_id="CC-BY-4.0", title=title, by=by,
                files={f"{rec}.zip": f"{api}/zip/{rec}/download/1"}) | k


def _nrel(rec, title):
    return dict(kind="figshare", rec=rec, url=f"https://figshare.com/articles/dataset/{rec}", licence_id="none stated", public=False, title=title, by="National Renewable Energy Laboratory (deposit author: Material Characterization)",
                note="The record states no licence. For training here only (Finn, 25 December 2026), never shared. Paper: Green Chem. 2024, 26, 7067.")


SOURCES = {
    "nir_recycling_plant": _m("jg2z4g6pdh", "Near-infrared reflection spectrum of plastics, from a camera in a working recycling plant", "Jeon, Yoo, Um",
                              note="Raw detector counts. The deposit has no white reference, so the lamp and the detector are still in the curves: compare them with each other only. The high-noise test set isn't used."),
    "nir_farm_film": _z(21062866, "Reflectance of farm films on two soils, outdoors", "Fabrizi, Fiener, Van Oost, Wilken", files=[r"ESR02_21"]),
    "nir_hsi_types": _z(21237043, "Hyperspectral images of plastics", "Arbash, de Lima Ribeiro, Rizaldy, Fuchs, Ghamisi, Scheunders, Gloaguen",
                        note="The scene HSI_im is left out: its classes 7 and 8 aren't explained."),
    "dma_petpc": _z(19372767, "DMA of PET, PBT, PC and their blends", "Andrzejewski, Gosławska, Salamaga, Zgoła, Barczewski", files=["dmta"]),
    "dma_pla_phsq": _z(18939740, "DMA of PLA with phenyl silsesquioxane", "Barczewski, Paszkiewicz, Cañavate, Aniśko, Hejna, Piasecki, Dudziec", files=["DMA"]),
    "dma_pa66_ps": _z(7257481, "DMA of PA66 and PS over frequency and temperature", "Chrysochoos, Arnould"),
    "dma_pla_chitin": _z(6584923, "DMA of PLA with starch and chitin", "Olaiya, Obaseki, Mersal, Ibrahim, Hessien, Olaiya, Afzal, Khanam, Rashedi", "CC0-1.0", files=["DMA", "README"]),
    "dma_irradiated": _z(4574259, "Storage modulus of PP and HDPE before and after electron irradiation", "Svoboda, Trivedi, Stoklasa, Svobodova, Ougizawa", "CC0-1.0"),
    "dma_pmma_ldpe2": _z(25598987, "DMA of PMMA, LDPE and their blends, with and without carbon nanotubes", "Roman, Garcia Morales, Olariu, McNally", "none stated", public=False,
                         note="The record states no licence. For training here only, never shared."),
    "dma_extrusion": _z(11386754, "DMA of PP and ABS vitrimers", "named in the record", note="The deposit doesn't say how the numbered samples differ. Vitrimers are crosslinked, so they aren't filed as PP or ABS."),
    "dma_pla_fbg": _z(17475652, "DMA of printed PLA", "Mieloszyk", files=["DMA", "descr"]),
    "dma_ep5089": _m("k6pggf8zxw", "DMA of the epoxy adhesive Teroson EP 5089", "Agha"),
    "dma_pc_pcabs": _m("k2m7mjb8mc", "DMA of PC and PC/ABS", "Mu"),
    "nrel_ega": _nrel(24595695, "Infrared spectra of the gas given off by 28 heated plastics, with weight curves"),
    "polymer_density": _m("mpx684tzm6", "Measured densities of 305 polymers by chemical formula, collected from handbooks", "Shahrousvand, Keshavarz",
                          note="The structures are pictures, so a polymer is named only where its formula belongs to one common plastic."),
    "glass_density": _z(17387446, "Composition and density of silicate glasses", "Gong, Olivetti", note="Values from molecular dynamics are marked as calculated."),
    "ea_ps_pe": _z(14860269, "Carbon content of PS and PE microplastics", "Medina Faull, Taylor, Beaupré"),
    "hand_values": dict(kind="web", url="", files={}, licence_id="see each row", public=False, title="Densities and CHNS analyses read from tables in papers and application notes", by="named per row"),
} | supplied.SOURCES
NOT_USED = {
    "Other ToF-SIMS": "No open set of plastics was found; the open deposits are cells, fossils, inks and thin films. The two papers in agents/supplied.py were handed over as PDF, so their spectra are read off figures; the electronic files are still missing.",
    "Zenodo 11392841": "DMA of samples known only by number.",
    "Zenodo 25599402": "Melt rheology, not DMA.",
    "Zenodo 18864159": "Elemental analysis of sulfonated plastics, which are no longer the plastic itself.",
    "Zenodo 13377060": "River plastics whose number codes couldn't be matched to a material.",
    "Zenodo 23040141": "DMA of an epoxy resin; access to the files is restricted. One curve was read off the figure of its paper instead (epoxy_fatigue).",
    "NREL thermal analysis (figshare 24462004, 24593118, 24595626)": "Files of the instrument maker's own format (.tri).",
    "MDPI Polymers 18, 2628": "Its table gives PVC 68.5 % carbon and PP 73.7 %, which doesn't fit the formulas (38.4 and 85.6 %).",
}


# ---- near-infrared ----

PLANT = {1: ("PE", "PE (grade not stated)"), 2: ("PP", "PP"), 3: ("PET", "PET"), 4: ("PS", "PS"), 5: ("PVC", "PVC")}


def nir_recycling_plant(block=50):
    def rows(sheet):
        rest = b""
        with book.open(sheet) as f:
            while chunk := f.read(1 << 24):
                *done, rest = (rest + chunk).split(b"</row>")
                for r in done:
                    v = re.findall(rb"<v>([^<]+)</v>", r)
                    if len(v) == 227 and b't="s"' not in r:
                        yield v
    with zipfile.ZipFile(RAW / "nir_recycling_plant/jg2z4g6pdh.zip") as z, tempfile.TemporaryDirectory() as tmp:
        book = zipfile.ZipFile(z.extract(next(n for n in z.namelist() if n.endswith(".xlsx")), tmp))
        names = re.findall(r'<sheet [^>]*name="([^"]+)"', book.read("xl/workbook.xml").decode())
        page = lambda n: f"xl/worksheets/sheet{names.index(n) + 1}.xml"
        plain = lambda n: [[float(c) for c in re.findall(rb"<v>([^<]+)</v>", r)] for r in book.read(page(n)).split(b"</row>") if b't="s"' not in r]
        nm = np.array([r[1] for r in plain("wavelength") if len(r) >= 2])
        dark = np.array([r[-224:] for r in plain("darkcurrent") if len(r) >= 224]).mean(0)
        assert len(nm) == 224 and nm[0] < nm[-1]
        for name in ("trainSet", "testSetLowNoise"):
            held = {}
            for v in rows(page(name)):
                c = int(float(v[0]))
                held.setdefault(c, []).append(np.array(v[3:], float))
                if len(held[c]) == block:
                    material, label = PLANT[c]
                    yield dict(technique="Near-infrared, raw counts", material=material, material_label=label, sample=f"{name}, {material}", specimen=f"{name} {material}", laboratory="recycling plant (Jeon)",
                               instrument="Specim FX17e", conditions=f"mean of {block} pixels that follow each other, dark current taken off", x_unit="nm", y_unit="counts", x=nm, y=np.mean(held.pop(c), 0) - dark)


FILM = {"LDPE1": ("LDPE", "LDPE", "black film 1, 20 µm"), "LDPE2": ("LDPE", "LDPE", "black film 2, 20 µm"), "Bio": ("biodegradable film, plastic not stated", "", "black film, 15 µm"),
        "Transparent": ("farm film, plastic not stated", "", "transparent film, 180 µm"), "Transluncent": ("farm film, plastic not stated", "", "translucent film, 180 µm"), "Soil": ("soil", "", "bare soil")}
FILM |= {f"{c}{i}": ("farm film, plastic not stated", "", f"black and white film, {t} µm, {side} side") for c, side in (("BW", "black"), ("WB", "white")) for i, t in ((1, 100), (2, 150))}


def nir_farm_film():
    d = pd.read_csv(RAW / "nir_farm_film/ESR02_21.csv", sep=";", encoding="utf-8-sig")
    for (film, soil, crumpled, dirty), g in d.groupby(["Type", "SoilT", "Crumpling", "Dirtiness"]):
        if film in FILM:  # "Holes" isn't explained in the deposit
            g = g[g.refl_mean > -1]
            m, label, what = FILM[film]
            yield dict(technique="Near-infrared reflectance", material=m, material_label=label, sample=what, specimen=film, laboratory="Universität Augsburg (Fabrizi)", instrument="ASD FieldSpec 3",
                       conditions=f"outdoors on soil {soil}" + ("; crumpled" if crumpled == 1 else "") + ("; soiled" if dirty == 1 else ""), x_unit="nm", y_unit="reflectance", x=g.Wavelength, y=g.refl_mean)


SCENE = {1: ("PP", "PP"), 2: ("black plastic, kind not stated", ""), 3: ("PVC", "PVC"), 4: ("PET", "PET"), 5: ("ABS", "ABS"), 6: ("PE", "PE (grade not stated)")}  # order in the record; it fits the pieces drawn in its label files


def nir_hsi_types():
    from PIL import Image
    from scipy.ndimage import label as pieces
    z = zipfile.ZipFile(RAW / "nir_hsi_types/Dataset.zip")

    def cube(path):
        head = z.read(path + ".hdr").decode("latin-1")
        get = lambda k: re.search(rf"^{k}\s*=\s*(.*)", head, re.M)[1].strip()
        nm = np.array([float(v) for v in re.search(r"wavelength = \{([^}]*)\}", head)[1].split(",")])
        assert get("data type") == "12" and get("interleave") == "bsq"
        return nm, np.frombuffer(z.read(path + ".dat"), "<u2").reshape(len(nm), int(get("lines")), int(get("samples"))) / 65535
    base = dict(technique="Near-infrared reflectance", laboratory="Helmholtz Institute Freiberg", instrument="AsiaFENIX camera", x_unit="nm", y_unit="reflectance")
    for path, m, label in (("PC/PC", "PC", "PC"), ("PE/PE_HD", "HDPE", "HDPE"), ("PE/PE_LD", "LDPE", "LDPE"), ("PE/PE_UHMW", "UHMWPE", "HDPE"), ("PP/PP", "PP", "PP"), ("PET/PET", "PET", "PET")):
        nm, c = cube(f"training (ref)/{path}_std1_VNIR_SWIR")
        y = c[:, c.max(0) > 0].mean(1)
        yield dict(base, material=m, material_label=label, sample=f"{m} standard", specimen=f"{m} standard", conditions="mean of the piece", x=nm, y=y)
    train = "training (ref)/HSI_im"
    for name, path, truth in (("scene 2", train + "2/Plastics_5_5.0_6.0_refl.FENIX", ""), ("scene 3", train + "3/RAMSES_5_5.0_6.0_refl.FENIX", ""), ("mixed scene", "test (mixed)/mixed_FENIX_crop", "test (mixed)/Test_GT.png")):
        nm, c = cube(path)
        gt = np.array(Image.open(io.BytesIO(z.read(truth or path + ".png"))))
        for k, (m, label) in SCENE.items():
            part, n = pieces(gt == k, np.ones((3, 3)))
            for i in range(1, n + 1):
                if (part == i).sum() > 8:
                    yield dict(base, material=m, material_label=label, sample=f"{name}, {m}, piece {i}", specimen=f"{name} {m} {i}", conditions=f"mean of {(part == i).sum()} pixels", x=nm, y=c[:, part == i].mean(1))


def earlier_nir():
    """Reflectance of plain plastics that the main corpus already holds, so that all of it can be searched in one place."""
    for sid in ("refl_vnir_mp", "refl_soil_mp", "refl_mixtures", "usgs_splib07"):
        d = pd.read_parquet(OUT / f"{sid}.parquet")
        lic = dict(by={"usgs_splib07": "Kokaly et al., U.S. Geological Survey"}.get(sid, "see the corpus SOURCES.md"))
        for r in d[(d.material_family == "polymer") & (d.material_label != "mixture") & (d.measurement_type == "reflectance")].itertuples():
            if r.axis[-1] < 1700 or r.axis_unit != "nm":
                continue
            yield dict(record_id=r.record_id, source_id=sid, authors=lic["by"], licence_id=r.licence_id, url="see the corpus SOURCES.md", technique="Near-infrared reflectance", material="styrene-butadiene rubber" if "SBR" in r.material_raw else r.material_label,
                       material_label=r.material_label, sample=r.sample_id, specimen=r.sample_id, laboratory=sid, instrument=r.instrument, conditions=r.conditions, notes="copied from the main corpus", x_unit="nm", y_unit="reflectance", x=r.axis, y=r.values)


# ---- dynamic mechanical analysis ----

def dma(material, x, storage, tan, unit=1.0, **k):
    """One temperature sweep; `unit` turns the source's modulus into MPa."""
    x, storage, tan = (np.array([float(v) if isinstance(v, (int, float, np.number)) else np.nan for v in c]) for c in (x, storage, tan if tan is not None else [None] * len(x)))
    ok = np.isfinite(x) & np.isfinite(storage) & (storage * unit > 1e-3)  # below 1 kPa the specimen has melted or broken
    return dict(technique="DMA", material=material, x_unit="C", y_unit="MPa", x=x[ok], y=storage[ok] * unit, y2=tan[ok], **k)


def dma_petpc():
    for f, state in (("dmta molded.xlsx", "as moulded"), ("dmta annealed.xlsx", "annealed")):
        for _, rows in sheets(RAW / "dma_petpc" / f):
            for c in range(0, len(rows[0]) - 2, 4):
                name = rows[0][c]
                x, y, t = zip(*[(r + [None] * 3)[c:c + 3] for r in rows[3:]])
                if name and any(isinstance(v, (int, float)) for v in y):
                    m = {"PBT-PC(50-50": "PBT-PC(50-50)"}.get(str(name).strip(), str(name).strip())
                    plain = m in ("PET", "PBT", "PC")
                    yield dma(m if plain else m + " blend", x, y, t, 1e-6, material_label={"PET": "PET", "PC": "PC"}.get(m, "other polymer"), sample=f"{m}, {state}", specimen=f"{m} {state}", laboratory="Poznan (Andrzejewski)", conditions=state)


def dma_pla_phsq():
    for p in sorted((RAW / "dma_pla_phsq").glob("DMA_*.txt")):
        x, storage, _, tan = numbers(p.read_bytes(), "latin-1", comma=True, sep="\t", columns=4)
        part = p.stem[4:].replace("phSQ", "").replace("-", ".")
        yield dma("PLA" if part == "PLA" else f"PLA with {part} % phenyl silsesquioxane", x, storage, tan, 1e-6, material_label="PLA", sample=p.stem, specimen=p.stem, laboratory="Poznan (Barczewski)")


def dma_pa66_ps():
    for p in sorted((RAW / "dma_pa66_ps").glob("*.csv")):
        f, k, storage, loss = numbers(p.read_bytes(), "utf-8-sig", sep=";", columns=4)
        one = np.isclose(f, 1)
        m = p.stem.split("_")[0]
        yield dma(m, k[one] - 273.15, storage[one], loss[one] / storage[one], material_label=m, sample=m, specimen=m, laboratory="Montpellier (Chrysochoos)", conditions="1 Hz, read from the frequency sweeps")


def dma_pla_chitin():
    import xlrd
    for p in sorted((RAW / "dma_pla_chitin").glob("*.xls")):
        s = xlrd.open_workbook(p).sheet_by_name("raw data")
        head = [str(c).strip() for c in s.row_values(6)]
        ix = [head.index(c) for c in ("Temperature", "Frequency", "Modulus", "Tan Delta")]
        v = np.array([[r[i] for i in ix] for r in (s.row_values(i) for i in range(7, s.nrows)) if all(isinstance(r[i], float) for i in ix)])
        what = p.stem[4:].replace("MCHITIN", "modified chitin").lower().replace("pla", "PLA").replace("-", ", ")
        for f in np.unique(v[:, 1].round(1)):
            k = v[:, 1].round(1) == f
            if k.sum() > 20:
                yield dma(what if what == "PLA" else f"PLA composite ({what})", v[k, 0], v[k, 2], v[k, 3], 1e-6, material_label="PLA", sample=what, specimen=p.stem, laboratory="Akure (Olaiya)", conditions=f"{f:g} Hz")


def dma_irradiated():
    rows = dict(sheets(next((RAW / "dma_irradiated").glob("*.xlsx"))))["Fig03"]
    curve = lambda c: np.array([(r[c], r[c + 1]) for r in rows[2:] if isinstance(r[c], (int, float)) and isinstance(r[c + 1], (int, float))], float).T
    at = {(name, rows[1][c + 1]): curve(c) for c, name in enumerate(rows[0]) if name}
    for (name, what), (x, y) in at.items():
        if what == "modulus":
            m, dose = name.split("-")
            tan = at.get((name, "tan delta"))
            yield dma(m, x, y, None if tan is None else np.interp(x, *tan), 1e-6, material_label=m, sample=name, specimen=name, laboratory="Zlin (Svoboda)",
                      conditions="not irradiated" if dose == "0kGy" else f"irradiated with {dose[:-3]} kGy")


def dma_pmma_ldpe2():
    rows = dict(sheets(next((RAW / "dma_pmma_ldpe2").glob("*.xlsx"))))["Fig.2"]
    for first, filler in ((0, "2 % carbon nanotubes"), (10, "")):
        for c in range(first + 1, first + 9, 2):
            blend = re.search(r"(\d+):(\d+)", rows[4][c][9:])
            m = {"100": "PMMA", "0": "LDPE"}.get(blend[1], f"PMMA/LDPE {blend[0]} blend")
            v = [(r[first], r[c], r[c + 1]) for r in rows[6:] if all(isinstance(q, (int, float)) for q in (r[first], r[c], r[c + 1]))]
            x, g1, g2 = np.array(v, float).T
            yield dma(m, x, g1, g2 / g1, 1e-6, material_label=m if len(m) == 4 else "other polymer", sample=f"{m} {filler}".strip(), specimen=f"{m} {filler}".strip(), laboratory="Huelva (Roman)", conditions="shear modulus" + (f"; with {filler}" if filler else ""))


def dma_extrusion():
    for p in sorted((RAW / "dma_extrusion").glob("*.xlsx")):
        kind = "PP" if "PP vit" in p.name else "ABS"
        for title, rows in sheets(p):
            head = [str(c).strip() for c in rows[0]] if rows[0][0] == "Time" else head  # one sheet lacks its header row; its neighbours have the same columns
            i = [head.index(c) for c in ("Sample Temperature", "Storage Modulus", "Tan Delta")]
            x, y, t = zip(*[[r[k] for k in i] for r in rows if isinstance(r[i[0]], (int, float))])
            note = ""
            if min(x) == max(x):  # the thermometer reading never changed in one run
                x, note = [r[head.index("Program Temperature")] for r in rows if isinstance(r[i[0]], (int, float))], "the sample thermometer was stuck, so this is the programmed temperature"
            yield dma(f"{kind} vitrimer", x, y, t, 1e-6, material_label="other polymer", sample=f"{kind} vitrimer {title}", specimen=title, laboratory="vitrimer extrusion project", conditions="1 Hz", notes=note)


def dma_pla_fbg():
    x, storage, _, tan = numbers((RAW / "dma_pla_fbg/DMA_data_m.txt").read_bytes(), columns=4)
    yield dma("PLA", x, storage, tan, material_label="PLA", sample="printed PLA", specimen="printed PLA", laboratory="Gdansk (Mieloszyk)")


def dma_ep5089():
    _, b = next(members("dma_ep5089", r"\.xlsx$"))
    rows = [r for r in next(sheets(b))[1][1:] if all(isinstance(r[i], (int, float)) for i in (0, 2, 3, 5))]
    d = pd.DataFrame([[r[0], r[2], r[3], r[5]] for r in rows], columns=["w", "T", "G", "tan"])
    d = d[np.isclose(d.w, 6.3096, rtol=0.02)].sort_values("T")
    yield dma("epoxy", d["T"], d.G, d.tan, material_label="epoxy", sample="Henkel Teroson EP 5089", specimen="Teroson EP 5089", laboratory="Clemson (Agha)", conditions="shear modulus, 6.3 rad/s (1 Hz), read from the frequency sweeps")


def dma_pc_pcabs():
    for n, b in members("dma_pc_pcabs", r"DMA data.*\.xlsx$"):
        rows = next(sheets(b))[1]
        curves, part = {}, ""
        for c in range(len(rows[0])):
            part = str(rows[0][c] or part)
            if rows[1][c]:
                v = [(r[c], r[c + 1]) for r in rows[3:] if c + 1 < len(r) and isinstance(r[c], (int, float)) and isinstance(r[c + 1], (int, float))]
                curves.setdefault(str(rows[1][c]).strip(), {})[part.split(" Mod")[0].strip()] = np.array(v, float).T
        for name, v in curves.items():
            m, _, f = name.partition(" ")
            if "frequence" in n and f == "1Hz":  # the same run as in the other file
                continue
            x, y = v["Storage"]
            tan = np.interp(x, *v["Loss"][:, np.argsort(v["Loss"][0])]) / y
            yield dma(m if m == "PC" else "PC/ABS 70:30 blend", x, y, tan, material_label="PC" if m == "PC" else "other polymer", sample=name, specimen=m, laboratory="Xi'an (Mu)", conditions=f.replace("Hz", " Hz") or "1 Hz")


# ---- evolved gas ----

def nrel_ega():
    match = {}  # temperature of a weight loss: what the depositors' search found in the gas
    for title, rows in sheets(RAW / "nrel_ega/EGA Library Results2.xlsx"):
        if title == "Sheet1":
            for r in rows[1:]:
                for v in (r[2], r[4]):
                    if isinstance(v, (int, float)):
                        match[round(v, 2)] = r[8]
    for p in sorted((RAW / "nrel_ega").glob("*.csv")):
        rows = list(csv.reader(io.StringIO(p.read_text("utf-8-sig"))))
        code = p.stem.split()[0]
        m, label = nrel(code)
        base = dict(material=m, material_label=label, sample=code, specimen=code, laboratory="NREL")
        column = lambda c: np.array([(float(r[c]), float(r[c + 1])) for r in rows[2:] if len(r) > c + 1 and r[c].strip() and r[c + 1].strip()]).T
        for c, head in enumerate(rows[0]):
            if head.startswith("FTIR"):
                x, y = column(c)
                at = float(re.search(r"\(([\d.]+)", head)[1])
                gas = match.get(round(at, 2))
                yield dict(base, technique="Evolved gas, infrared", conditions=f"gas from the weight loss that starts at {at:g} C", notes=f"the depositors' library search gave: {gas}" if gas else "",
                           x_unit="cm-1", y_unit="absorbance", x=x, y=-np.log10(np.clip(y, 0.01, None) / 100))
            elif head.startswith("TGA"):
                x, y = column(c)
                yield dict(base, technique="Evolved gas, weight curve", x_unit="C", y_unit="weight %", x=x, y=y)


READERS = [nir_recycling_plant, nir_farm_film, nir_hsi_types, earlier_nir, dma_petpc, dma_pla_phsq, dma_pa66_ps, dma_pla_chitin, dma_irradiated, dma_pmma_ldpe2, dma_extrusion, dma_pla_fbg, dma_ep5089, dma_pc_pcabs, nrel_ega, *supplied.READERS]
FILES = {"near_infrared": "Near-infrared", "dma": "DMA", "evolved_gas": "Evolved gas"} | supplied.FILES


# ---- density and CHNS: one value per row ----

MASS = {"C": 12.011, "H": 1.008, "N": 14.007, "O": 15.999, "S": 32.06, "Cl": 35.45, "F": 18.998, "Si": 28.085}
ONE_PLASTIC = {"C2H4": ("PE", "PE (grade not stated)"), "C3H6": ("PP", "PP"), "C8H8": ("PS", "PS"), "C2H3Cl": ("PVC", "PVC"), "C2F4": ("PTFE", "PTFE"), "CH2O": ("POM", "POM"), "C16H14O3": ("PC", "PC"), "C3H3N": ("PAN", "other polymer")}
REPEAT = {  # repeat units for the calculated composition
    "HDPE": ("C2H4", "HDPE"), "LDPE": ("C2H4", "LDPE"), "PP": ("C3H6", "PP"), "PS": ("C8H8", "PS"), "PET": ("C10H8O4", "PET"), "PBT": ("C12H12O4", "other polymer"), "PVC": ("C2H3Cl", "PVC"), "PMMA": ("C5H8O2", "PMMA"),
    "PC": ("C16H14O3", "PC"), "PA6": ("C6H11NO", "PA6"), "PA66": ("C12H22N2O2", "PA66"), "PA12": ("C12H23NO", "other polymer"), "PA11": ("C11H21NO", "other polymer"), "POM": ("CH2O", "POM"), "PTFE": ("C2F4", "PTFE"),
    "PVDF": ("C2H2F2", "other polymer"), "PLA": ("C3H4O2", "PLA"), "PHB": ("C4H6O2", "other polymer"), "PCL": ("C6H10O2", "other polymer"), "PVAc": ("C4H6O2", "other polymer"), "PVOH": ("C2H4O", "other polymer"),
    "PEO": ("C2H4O", "other polymer"), "PAN": ("C3H3N", "other polymer"), "cellulose": ("C6H10O5", "cellulose"), "silicone (PDMS)": ("C2H6OSi", "silicone"), "PEEK": ("C19H12O3", "other polymer"),
    "PPS": ("C6H4S", "other polymer"), "polysulfone": ("C27H22O4S", "other polymer"), "polyimide (Kapton)": ("C22H10N2O5", "other polymer"), "polyisoprene": ("C5H8", "other polymer"), "polybutadiene": ("C4H6", "other polymer"),
    "polychloroprene": ("C4H5Cl", "other polymer"), "polyketone": ("C3H4O", "other polymer"), "PPO": ("C8H8O", "other polymer"), "aramid (Kevlar)": ("C14H10N2O2", "other polymer")}


def weights(formula):
    """Weight per cent of each element."""
    n = {}
    for e, k in re.findall(r"([A-Z][a-z]?)(\d*)", formula):
        n[e] = n.get(e, 0) + int(k or 1)
    total = sum(MASS[e] * k for e, k in n.items())
    return {e: 100 * MASS[e] * k / total for e, k in n.items()}


def by_hand(name):
    d = pd.read_csv(RAW / f"hand_values/{name}.csv", dtype=str, keep_default_na=False)
    common = [c for c in ("laboratory", "method", "source", "url", "licence") if c in d]
    d[common] = d[common].where(d.laboratory != "").ffill()  # a blank laboratory means: as the row above
    num = [c for c in ("low", "high", "density", "sd", "C", "H", "N", "S", "O") if c in d]
    d[num] = d[num].apply(pd.to_numeric)
    d["licence_id"] = d.pop("licence") if "licence" in d else "none stated"
    return d.rename(columns={"label": "material_label", "source": "publication"}).assign(source_id="hand_values", public_ok=False, measured=True)


def density():
    import docx
    parts = [by_hand("density")]
    _, b = next(members("polymer_density", r"\.docx$"))
    rows = []
    for t in docx.Document(io.BytesIO(b)).tables[:3]:
        for r in t.rows[2:]:
            c = [q.text for q in r.cells]
            f = re.search(r"\(\s*([A-Z][A-Za-z0-9\s]*?)\s*\)\s*n", c[1])
            try:
                v = float(c[2])
            except ValueError:
                continue
            f = re.sub(r"\s", "", f[1]) if f else ""
            m, label = ONE_PLASTIC.get(f if (f, v) != ("C8H8", 1.24) else "", ("polymer known by formula only", ""))  # C8H8 is also poly(p-xylylene)
            rows.append(dict(material=m, material_label=label, formula=f, density=v, sample=f"table row {c[0]}"))
    parts.append(pd.DataFrame(rows).assign(source_id="polymer_density", laboratory="handbooks (Shahrousvand)", method="collected from handbooks, mostly for the amorphous plastic", measured=True, public_ok=True))
    rows, paper = [], ""
    ox = ["SiO2", "Al2O3", "CaO", "MgO", "TiO2", "FeO", "Fe2O3", "MnO", "Na2O", "K2O"]
    for r in next(sheets(next((RAW / "glass_density").glob("*.xlsx"))))[1][7:]:
        paper = r[1] or paper
        if isinstance(r[15], (int, float)):
            calc = str(paper).startswith("MD simulations")
            rows.append(dict(material="silicate glass", formula="", density=r[15], sample=f"{r[3]} {r[4]}", publication=str(paper), measured=not calc, composition=json.dumps({k: round(float(v), 4) for k, v in zip(ox, r[5:15]) if v})))
    parts.append(pd.DataFrame(rows).assign(source_id="glass_density", laboratory="papers collected by Gong", method="as in each paper; composition is in moles", material_label="silicate glass", public_ok=True))
    return parts


def chns():
    ref = pd.DataFrame([dict(material=m, material_label=label, formula=f, sample="repeat unit", **weights(f)) for m, (f, label) in REPEAT.items()]).fillna({e: 0 for e in MASS})
    ref = ref.assign(source_id="repeat_unit", laboratory="calculated", method="weight per cent from the repeat unit", measured=False, public_ok=True, licence_id="none needed", url="none")
    book = dict(sheets(next((RAW / "ea_ps_pe").glob("*.xlsx"))))
    pe = [(str(r[2]), r[5]) for r in book["Isotope data"] if len(r) > 5 and str(r[2]).startswith("Pure plastic")]
    ps = [(str(r[0]), r[4]) for r in book["Summary"] if str(r[0]) in ("B1", "B2", "B3") and isinstance(r[4], (int, float))]
    rows = [dict(material=m, material_label=label, C=c, sample=k, note="only carbon was measured") for m, label, v in (("PE", "PE (grade not stated)", pe), ("PS", "PS", ps)) for k, c in v]
    return [by_hand("chns"), ref, pd.DataFrame(rows).assign(source_id="ea_ps_pe", laboratory="Stony Brook (Medina Faull)", method="elemental analyser", measured=True, public_ok=True)]


VALUE_COLUMNS = ["record_id", "source_id", "technique", "material", "material_label", "formula", "composition", "sample", "laboratory", "method", "publication", "licence_id", "url", "public_ok", "measured", "note"]


def values(name, parts, columns):
    d = pd.concat(parts, ignore_index=True)
    d["technique"] = {"density": "Density", "chns": "CHNS analysis"}[name]
    d["record_id"] = [f"{name}-{s}-{i:05d}" for i, s in enumerate(d.source_id)]
    for c in VALUE_COLUMNS + columns:
        if c not in d:
            d[c] = "" if c in VALUE_COLUMNS else np.nan
    for i, s in enumerate(d.source_id):
        if s in SOURCES and s != "hand_values":
            d.loc[i, ["licence_id", "url"]] = SOURCES[s]["licence_id"], SOURCES[s]["url"]
    d[VALUE_COLUMNS] = d[VALUE_COLUMNS].fillna("")
    d = d[VALUE_COLUMNS + columns].astype({"public_ok": bool, "measured": bool})
    d.to_parquet(DEST / f"{name}.parquet", index=False)
    return d


def build():
    d = T.build(READERS, SOURCES, FILES)
    a = values("density", density(), ["density", "low", "high", "sd"])
    b = values("chns", chns(), ["C", "H", "N", "S", "O", "Cl", "F", "Si"])
    return d, a, b


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step in ("fetch", "all"):
        T.fetch(SOURCES)
    if step in ("build", "all"):
        for d in build():
            print(d.groupby(["technique", "source_id", "measured"]).size().to_string())
