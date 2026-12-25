"""More techniques: pyrolysis GC-MS, EELS, atomic emission, optical constants, wide-angle X-ray scattering, GPC and NMR of plastics.

usage: python -m agents.techniques [fetch|build]      (no argument = both)

corpus/techniques/<technique>.parquet, one row per spectrum or curve:
    x, y         the curve; y2 is the extinction coefficient k where y is the refractive index n
    material     what the source calls the material, in one spelling; material_label is the coarse class of agents/vocab.py (blank when no rule fits)
    formula      chemical formula, where the source gives one
    composition  JSON, weight per cent, where the source gives one
    specimen     spectra of the same piece of material share it
    laboratory   who measured it; splits never put one laboratory on both sides
    public_ok    False: for training here only, never in the public repository
    measured     False: calculated or taken from a model, not a measurement
Raw files are read from the deposits' own zip files in data/raw and never changed.
"""
import csv, html, io, json, re, sys, zipfile
import numpy as np, pandas as pd, yaml
from scipy.ndimage import maximum_filter1d, minimum_filter1d

from .fetch import fetch_file, plan
from .harvest import OUT, RAW
from .molecules import _z, pyrolysis_spectra
from .vocab import classify

DEST = OUT / "techniques"
SOURCES = {
    "pe_soil_pygcms": _z(12697969, "Pyrolysis GC-MS of eight plastics, for microplastics in soil", "Bartnick, Rodionov, Oster, Löder, Lehndorff", "none stated", files=[r"Data\.zip$"], public=False,
                         note="The record states no licence. For training here only (Finn, 25 December 2026), never shared. The detector was overloaded in about a quarter of the scans; single products are read on the clean flank of their peak."),
    "nrel_pygcms": dict(kind="figshare", rec=24463669, url="https://figshare.com/articles/dataset/24463669", licence_id="none stated", public=False, by="National Renewable Energy Laboratory (deposit author: Material Characterization)",
                        title="Pyrolysis GC-MS of 58 research plastics", note="The record states no licence. For training here only (Finn, 25 December 2026), never shared. Paper: Green Chem. 2024, 26, 7067."),
    "agri_plastics": _z(13980629, "Plastic films and nets used in farming: pyrolysis GC-MS, MALDI-TOF, GPC", "Institute of Polymers, Composites and Biomaterials", files=[r"MS RAW|MALDI|GPC"],
                        note="Total ion curves only: the deposit leaves out the masses."),
    "pu_foam": _z(23689334, "Aliphatic polyurethane foam aged 0 to 8 years: pyrolysis GC-MS, MALDI-TOF, solid-state NMR, WAXS",
                  "Sklenickova, Abbrent, Kockova, Mahun, Kobera, Pokorný, Hodan, Medeiros, Bala, Oga, Kubatova, Beneš", files=[r"Raw_Data"]),
    "purdue_dart": dict(kind="web", url="https://purr.purdue.edu/publications/3127", licence_id="CC0-1.0", title="Pyrolysis-DART mass spectra of PE, PP, PS, PVC and three waste plastics (10.4231/h8nn-ca98)", by="Halpern, Laskin", files={}),
    "eelsdb": dict(kind="web", url="https://eelsdb.eu", licence_id="ODbL-1.0", title="EELS Data Base", by="named per spectrum", files={},
                   note="Open Database License: name the database (Ewels et al. 2016, 10.1017/S1431927616000179) and the paper of each spectrum; a database made from it keeps the same licence (https://eelsdb.eu/license/)."),
    "libs_aged_mp": _z(16902857, "LIBS of PE, PS and PVC microplastics, new and aged, with and without Cd, Cr, Pb", "Kočenda, Modlitbová, Holub, Kalčikova, Janja, Mark, Ula, Brunnbauer, Limbeck, Pořízka, Kaiser", files=[r"LIBS|README"]),
    "libs_pe_tissue": _z(10794134, "LIBS of polyethylene particles", "Parobková, Holub, Kizovský, Kalčíková, Rozman, Urík, Novotný, Samek, Zikmund, Kaiser, Pořízka"),
    "libs_steel": _z(22040754, "LIBS of rusted certified alloy steels", "Sun", note="The deposit numbers the seven steels but doesn't name them."),
    "libs_lithium": _z(21805551, "Handheld LIBS of lithium minerals, 52 specimens", "Paxton, Kessinger, Beck, Wallace, Hermes, Jupalli, Kellar, Diwakar"),
    "libs_mhc": _z(10287455, "Mount Holyoke LIBS library, rock and mineral powders with known oxide content, in air", "Lepore, Dyar, Ytsma", files=[r"EARTH.*3\.2mJ\.csv$"]),
    "gdoes_alloys": _z(23728703, "Glow-discharge emission spectra of certified Al-Si and Cu-Zn alloys", "Bittermann, Battistella, Hoffmann, Richter, Riedel, Recknagel, Abad", note="Averaged over the discharge time."),
    "refractiveindex": dict(kind="web", url="https://refractiveindex.info", licence_id="CC0-1.0", title="refractiveindex.info database of optical constants", by="Polyanskiy (database); the paper is named per curve",
                            files={}, note="The shelf of optical-glass makers' catalogues is left out: its glasses have trade names, not compositions. Cite 10.1038/s41597-023-02898-2."),
    "uvvis_pla": _z(15863720, "UV-Vis transmittance of PLA and PLA with lignin", "Terzopoulou"),
    "uvvis_pmma": _z(17435008, "UV-Vis transmittance of PMMA and PMMA with palladium", "Cutroneo"),
    "furanoate": _z(19743408, "WAXS of furanoate polyesters and copolyesters", "Olsen, Rutledge", files=[r"XTAL|SIDataSet1"]),
    "waxs_pla_pe": _z(20466241, "WAXS of PLA/PE blend films", "Impéror-Clerc, Rouzière, Bodin, Ilavsky", files=[r"WAXS_films"], note="The deposit doesn't give the blend ratios."),
    "waxs_gypsum": _z(21849209, "WAXS of gypsum, stucco and contaminants such as asbestos", "Wilhelm, Lotter, Engelmann",
                      note="The name is the deposit's; the formula follows the lines in each pattern, because many samples called stucco show gypsum and some called gypsum show the hemihydrate. The wavelength isn't stated; gypsum's lines fall at 11.6, 20.7 and 29.1 degrees, which is copper K-alpha."),
    "gpc_pla": _z(17306416, "GPC of poly(lactic acid) in THF and DMF", "Bacova, Asenjo-Sanz, Maturi, Molina", files=[r"GPC_DMF"]),
    "gpc_pdlla": _z(17294879, "GPC of poly(D,L-lactide)", "Bacova, García Laynez, Vlassopoulos, Molina"),
    "polymer_nmr": _z(11393067, "13C NMR of ABS and polypropylene grafted with maleic anhydride", "Lorber, Slapnik, Pulko, Nardin, Pušnik Črešnar, Glamočak, Slatinek, Petrič", files=[r"\.csv$"]),
}
NOT_USED = {
    "Zenodo 14049442 (UV-Vis spectra of dyes)": "The file is named \"Eastman Confidential\". Not downloaded.",
    "Mendeley cz6grt32vp (pyrolysis GC-MS of plastic mixtures)": "CC BY 4.0, but the instrument files are damaged in the deposit: every zero byte was replaced by a space.",
    "Zenodo 19649186, figshare 11861664 (pyrolysis GC-MS of microplastics)": "Runs that record only one or a few chosen ions. They measure amounts and are no fingerprint.",
    "Zenodo 17431535, 10932395; Bologna 9040": "Result tables, no spectra.",
    "Zenodo 4840613 (EELS of plastics)": "The same seven spectra are in the EELS Data Base; one copy is kept.",
    "Zenodo 22807188, 18802205 (LIBS of PP, PLA, polyimide)": "Only a window of 22 nm or less around one or two lines.",
    "Zenodo 19891045 (pyrolysis GC-MS of plaque)": "No files.",
    "Auger electron spectra": "No open set of measured spectra of solids was found. NIST's Auger data are Standard Reference Data and may not be stored.",
    "Atomic absorption (AAS)": "Published as concentrations, not as spectra. An elemental analysis can be compared with the known compositions of alloys and fillers instead.",
    "Small-angle X-ray and neutron scattering, micro-CT": "Open sets are about shape and structure of one sample, not a library of named materials.",
    "EBSD": "Open sets are large and cover a handful of phases (nickel, silicon, aluminium, steel, zirconium hydrides, quartz). EBSD names a phase by matching a pattern to a crystal structure, for which the structure library is there.",
}
COLUMNS = ["record_id", "source_id", "technique", "material", "material_label", "material_family", "formula", "composition", "sample", "specimen", "laboratory", "conditions", "instrument",
           "authors", "publication", "licence_id", "url", "public_ok", "measured", "notes", "x_unit", "y_unit", "x", "y", "y2"]


def members(sid, pattern, name=r"\.zip$"):
    """(path inside the zip, bytes) of every file whose path matches, straight from the deposit's zip files; a zip inside a zip is opened too."""
    def walk(z):
        for n in sorted(z.namelist()):
            if n.lower().endswith(".zip"):
                yield from walk(zipfile.ZipFile(io.BytesIO(z.read(n))))
            elif re.search(pattern, n):
                yield n, z.read(n)
    for p in sorted((RAW / sid).iterdir()):
        if re.search(name, p.name):
            yield from walk(zipfile.ZipFile(p))


def numbers(b, encoding="utf-8", comma=False, sep=None, columns=2):
    """The first columns of every line that is made of numbers."""
    out = []
    for line in b.decode(encoding, "replace").splitlines():
        try:
            v = [float(c.replace(",", ".") if comma else c) for c in line.split(sep) if c.strip()]
        except ValueError:
            continue
        if len(v) >= columns:
            out.append(v[:columns])
    return np.array(out).T


def stem(n):
    return re.sub(r"\.\w+$", "", n.split("/")[-1]).strip()


# ---- pyrolysis and other mass spectra of plastics ----

def chemstation(b):
    """(time in minutes, m/z, scans x unit masses) of an Agilent ChemStation DATA.MS file: a scan index is not needed, the records follow each other."""
    o = int.from_bytes(b[266:268], "big") * 2 - 2
    t, xs, ys = [], [], []
    while o + 18 < len(b):
        size, n = int.from_bytes(b[o:o + 2], "big") * 2, int.from_bytes(b[o + 12:o + 14], "big")
        if size < 18:
            break
        a = np.frombuffer(b, ">u2", 2 * n, o + 18).reshape(-1, 2).astype(int)
        t.append(int.from_bytes(b[o + 2:o + 6], "big") / 60000)
        xs.append(np.rint(a[:, 0] / 20).astype(int))
        ys.append((a[:, 1] & 16383) * 8.0 ** (a[:, 1] >> 14))  # 14-bit mantissa, 2-bit power of eight
        o += size
    lo, hi = min(x.min() for x in xs if len(x)), max(x.max() for x in xs if len(x))
    M = np.zeros((len(t), hi - lo + 1), "f4")
    for i, (x, y) in enumerate(zip(xs, ys)):
        np.add.at(M[i], x - lo, y)
    return np.array(t), np.arange(lo, hi + 1.), M


SOIL = {"PE": ("LDPE", "Lupolen 1800P-1"), "PS": ("PS", "PS 158 N-L"), "PET": ("PET", "CleanPET WF"), "PA": ("PA66", "Ultramid A27 E"), "PP": ("PP", "Moplen HP526J"),
        "PMMA": ("PMMA", "PMMA granulate"), "PLA": ("PLA", "Ingeo 7001D"), "PBAT": ("PBAT", "M-VERA B5026"), "50 ug": ("mixture", "mixture of the plastics, 50 ug")}


SILOXANES = {73, 147, 207, 221, 267, 281, 327, 341, 355, 415, 429}  # from the column and the septum, not from the plastic
CEILING = 2e6  # counts. Up to here the ratios of neighbouring ions hold (styrene 78 to 104, PET 149 to 150); above it strong ions stop at about 3.4 million and the weaker ones catch up


def unsaturated(t, M, B, apex, reach, limit=CEILING, scans=3):
    """Spectrum of one product from the flank of its peak, as (y, how), or None when no scan there is clean.

    A strongly overloaded product can stay at the ceiling for half a minute, so the flank may lie up to `reach` scans away. M holds the raw counts and B the same without the slow background. A flank is the nearest run of scans beside the top whose largest ion stays below the limit.
    Its largest ion must be a strong one at the top too; otherwise the flank already belongs to a neighbour."""
    if M[apex].max() < limit:
        return B[apex], "top of the peak"
    best = None
    for step in (-1, 1):
        i = apex
        while 0 <= i < len(M) and abs(i - apex) <= reach and M[i].max() >= limit:
            i += step
        k = [j for j in range(i, i + scans * step, step) if 0 <= j < len(M) and abs(j - apex) <= reach and M[j].max() < limit]
        if not k:
            continue
        y = B[k].sum(0)
        c = int(np.argmax(y))
        if B[k].max() >= 0.1 * limit and M[apex, c] >= 0.5 * M[apex].max() and (best is None or y.sum() > best[0].sum()):
            best = y, f"{len(k)} scan(s) on the {'leading' if step < 0 else 'trailing'} flank, {min(abs(t[j] - t[apex]) for j in k) * 60:.1f} s from the top, because the top is overloaded"
    return best


def shared_products(rows):
    """Say in the notes when a product turns up at the same time, with a like spectrum, in the runs of three or more other plastics: it doesn't tell plastics apart."""
    X = np.zeros((len(rows), 1000))
    for i, r in enumerate(rows):
        X[i, r["x"].astype(int)] = np.sqrt(r["y"])
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    tr = np.array([r["eluted"] for r in rows])
    for i, r in enumerate(rows):
        others = {rows[j]["material"] for j in np.flatnonzero((abs(tr - tr[i]) < 0.05) & (X @ X[i] > 0.8))} - {r["material"], "mixture"}
        r["notes"] = f"also in the runs of {len(others)} other plastics (" + ", ".join(sorted(others)) + "), so probably an impurity of the set-up" if len(others) >= 3 else ""
        del r["eluted"]
    return rows


def agilent_run(b, base, run, products=None):
    """Average and total ion curve of one pyrolysis run; its single products, read on the clean flank of overloaded peaks, go into `products`."""
    t, mz, M = chemstation(b)
    dt = float(np.median(np.diff(t)))
    step = lambda minutes: max(2, round(minutes / dt))
    wide, near = step(0.22) | 1, step(0.08)
    (_, x, y), *peaks = pyrolysis_spectra(t, mz, M, block=1, wide=wide, near=near, top=40)
    B = M - maximum_filter1d(minimum_filter1d(M, wide, axis=0), wide, axis=0)
    over = int((M.max(1) >= CEILING).sum())
    distorted = f"; the detector was overloaded in {over} of {len(t)} scans, so strong ions are too low against weak ones" if over else ""
    base = dict(base, x_unit="m/z", y_unit="counts")
    yield dict(base, technique="Py-GC-MS, average of the run", conditions=f"run {run}", x=x, y=y, notes=(base["notes"] + distorted).lstrip("; "))
    yield dict(base, technique="Py-GC-MS, total ion curve", conditions=f"run {run}", x_unit="min", x=t, y=M.sum(1), notes=(base["notes"] + distorted).lstrip("; "))
    seen = []
    for tr, _, _ in [] if products is None else peaks:
        clean = unsaturated(t, M, B, int(np.argmin(abs(t - tr))), step(0.4))
        if clean:
            y, how = clean
            if int(mz[np.argmax(y)]) in SILOXANES or any(np.array_equal(y, v) for v in seen):  # two tops can share a flank
                continue
            seen.append(y)
            k = y > 0.002 * y.max()
            products.append(dict(base, eluted=tr, technique="Py-GC-MS, one pyrolysis product", conditions=f"run {run}; eluted at {tr:.2f} min; {how}", x=mz[k], y=y[k]))


def pe_soil_pygcms():
    products = []
    for n, b in members("pe_soil_pygcms", r"Scan[^/]*\.D/DATA\.MS$|/Scan/(blanks/)?[^/]+\.D/DATA\.MS$"):
        run = n.split("/")[-2][:-2]
        blank = "/blanks/" in n
        material, grade = SOIL[re.sub(r"[ _](Scan)?_?(blank\d)?$", "", run)]
        base = dict(material="blank" if blank else material, sample=f"empty run after {material}" if blank else grade, specimen=run,
                    instrument="Agilent GC-MS with thermal desorption, unit masses", laboratory="Bayreuth (Bartnick)",
                    notes="" if blank else "straight-chain hydrocarbons (m/z 57, 71, 85) show in every run of this set, also where the plastic can't give them")
        yield from agilent_run(b, base, run, None if blank else products)
    yield from shared_products(products)


NREL = {"EVA": ("EVA", "other polymer"), "EVOH": ("EVOH", "other polymer"), "NYLON6": ("PA6", "PA6"), "NYLON66": ("PA66", "PA66"), "PAN": ("PAN", "other polymer"), "PHB": ("PHB", "other polymer"),
        "PBT": ("PBT", "other polymer"), "PU": ("PU", "PU"), "PVAC": ("PVAc", "other polymer"), "PVOH": ("PVOH", "other polymer"), "SAN": ("SAN", "other polymer"), "PE": ("PE", "PE (grade not stated)"),
        "PE4": ("LDPE", "LDPE"), "PE5": ("LDPE", "LDPE"), "PE8": ("LDPE", "LDPE"), "PE9": ("LDPE", "LDPE"), "PE6": ("HDPE", "HDPE"), "PE10": ("HDPE", "HDPE"), "PE11": ("HDPE", "HDPE"),
        "PE1": ("HDPE", "HDPE"), "PE2": ("HDPE", "HDPE"), "PE7": ("HDPE", "HDPE"), "PK": ("polyketone", "other polymer")}  # grades as in Table 1 of its paper; PE-2 (NIST SRM 1475) by its melting point, 136 C


def nrel(name):
    """(material, label) of a sample code of the NREL plastics library, such as PE-10 or NYLON-66."""
    code = re.sub(r"[^A-Z0-9]", "", name.upper())
    kind = re.sub(r"(?<!NYLON)(?<!NYLON6)\d+$", "", code).removesuffix("NEW")
    return NREL.get(code) or NREL.get(kind) or (kind, kind)


def nrel_pygcms():
    products = []
    for n, b in members("nrel_pygcms", r"(?i)/data\.ms$"):
        code = re.sub(r"(?i)\.d$", "", n.split("/")[-2])
        material, label = nrel(code)
        yield from agilent_run(b, dict(material=material, material_label=label, sample=code, specimen=code, instrument="Agilent GC-MS, unit masses", laboratory="NREL", notes=""), code, products)
    yield from shared_products(products)


def earlier_pygcms():
    """Pyrolysis runs that are already in the mass spectrum table, so that all of them can be searched in one place."""
    d = pd.read_parquet(OUT / "molecules/ms.parquet", filters=[("source_id", "in", ["alm_pygcms", "tattoo_pigment_ms"])])
    for r in d[d.technique.str.startswith("Py-GC-MS") & (d.material_label != "")].itertuples():
        run = r.accession.split(":")[1] if r.source_id == "alm_pygcms" else r.accession
        yield dict(record_id=r.record_id, source_id=r.source_id, authors=r.authors, licence_id=r.licence_id, url=r.url, public_ok=False, publication=r.publication, material=r.sample if r.source_id == "tattoo_pigment_ms" else r.material_label,
                   material_label=r.material_label if r.material_label not in ("blank", "mixture") else "", sample=r.sample, specimen=run, x_unit="m/z", y_unit="relative", instrument=r.instrument, laboratory=r.contributor,
                   technique="Py-GC-MS, " + r.technique.split(", ")[1], conditions=r.notes, x=r.mz, y=r.intensity)


FARM = [(r"BIO", "biodegradable film (PBAT based by its use, not stated)", "other polymer"), (r"PP(EL|DE)", "PP", "PP"), (r"PE(EL|DE|FI|IT)", "PE", "PE (grade not stated)")]


def agri_plastics():
    lab = "Institute of Polymers, Composites and Biomaterials"
    for n, b in members("agri_plastics", r"Py-?GC-?MS/.*\.txt$", "MS RAW"):
        run = stem(n).replace("\xb0", "")
        temp = re.search(r"[_-](\d{3})(\D*C?)$", run)
        what, label = next(((m, l) for rx, m, l in FARM if re.search(rx, run)), ("", ""))
        x, y = numbers(b.split(b"Ret.Time", 1)[1], "latin-1", columns=3)[:2]
        yield dict(technique="Py-GC-MS, total ion curve", material=what, material_label=label, sample=run, specimen=run[:temp.start()] if temp else run, laboratory=lab, instrument="Shimadzu pyrolysis GC-MS",
                   conditions=f"pyrolysed at {temp[1]} C" if temp else "", x_unit="min", y_unit="counts", x=x, y=y)
    for n, b in members("agri_plastics", r"\.txt$", "MALDI"):
        x, y = numbers(b)
        yield dict(technique="MALDI-TOF MS", material=FARM[0][1], material_label="other polymer", sample=stem(n), specimen=stem(n).split("_")[0], laboratory=lab, x_unit="m/z", y_unit="counts", x=x, y=y)
    for n, b in members("agri_plastics", r"\.txt$", "GPC"):
        rows = [l.split() for l in b.decode("latin-1").split("Primary File")[2].splitlines()[1:] if l.strip()]
        v = np.array([[float(c.replace(",", ".")) for c in r[-5:-2]] for r in rows if len(r) > 8])  # M, logM, dW/dlogM
        yield dict(technique="GPC", material=FARM[0][1], material_label="other polymer", sample=stem(n), specimen=re.split(r"_(BIS_)?\d\d_\d\d_20", stem(n))[0], laboratory=lab,
                   conditions="molar mass distribution", x_unit="g/mol", y_unit="dW/dlogM", x=v[:, 0], y=v[:, 2])


def pu_foam():
    for n, b in members("pu_foam", r"(TD-Py|NMR|WAXS|MALDI).*\.txt$"):
        s = stem(n)
        age = re.search(r"(\d) ?years", s)[1]
        base = dict(material="PU", sample=f"aliphatic polyurethane foam, {age} years old", specimen=f"PU foam {age} years", laboratory="Institute of Macromolecular Chemistry, Prague")
        if "TD-Py" in s:
            x, y = numbers(b, comma=True, columns=3)[1:]
            yield dict(base, technique="Py-GC-MS, total ion curve", conditions="heated in steps, this one " + re.search(r"\d+-\d+C", s)[0], x_unit="min", y_unit="counts", x=x, y=y)
        elif "NMR" in s:
            _, y, _, x = numbers(b, sep=",", columns=4)
            yield dict(base, technique="NMR of a plastic, 13C", conditions="solid, magic-angle spinning", x_unit="ppm", y_unit="counts", x=x, y=y)
        elif "WAXS" in s:
            x, y = numbers(b)
            yield dict(base, technique="WAXS", x_unit="2theta (deg)", y_unit="counts", x=x, y=y)
        else:
            x, y = numbers(b)
            yield dict(base, technique="MALDI-TOF MS", x_unit="m/z", y_unit="counts", x=x, y=y)


def sheets(b):
    import openpyxl
    for s in openpyxl.load_workbook(b if not isinstance(b, bytes) else io.BytesIO(b), read_only=True, data_only=True):
        yield s.title, [list(r) for r in s.iter_rows(values_only=True)]


def purdue_dart():
    for n, b in members("purdue_dart", r"Tanimoto (pos|neg)\.xlsx$|DART temperature range peaks\.xlsx$"):
        sign = "negative" if "neg" in n else "positive"
        for title, rows in sheets(b):
            head = [i for i, r in enumerate(rows[:3]) if any(str(c).strip().lower() == "m/z" for c in r)]
            if not head:
                continue
            h = [str(c).strip().lower() for c in rows[head[0]]]
            starts = [i for i, c in enumerate(h) if c == "m/z"]
            for k in starts:
                j = next(i for i in range(max(0, k - 2), len(h)) if h[i] == "intensity" and abs(i - k) <= 2)
                v = np.array([(r[k], r[j]) for r in rows[head[0] + 1:] if len(r) > max(j, k) and isinstance(r[k], (int, float)) and isinstance(r[j], (int, float))], float)
                if len(v) < 5:
                    continue
                v = v[np.argsort(v[:, 0])]
                heat = next((str(c) for c in rows[0][max(0, k - 1):k + 3] if c and re.match(r"\d+-\d+$", str(c).strip())), "") if head[0] else "all temperatures together"
                name = title.strip()
                known = name.upper() in ("PE", "PP", "PS", "PVC")
                yield dict(technique="Pyrolysis-DART MS", material=name if known else "unknown waste plastic", sample=name, specimen=name, laboratory="Purdue (Laskin)", instrument="high-resolution mass spectrometer, no chromatography",
                           conditions=f"{sign} ions; {heat}{' C' if heat[:1].isdigit() else ''}", x_unit="m/z", y_unit="counts", x=v[:, 0], y=v[:, 1])


# ---- electron energy loss ----

PLASTIC_EELS = {"Polybutylene terephthalate": "PBT"}


def eelsdb():
    seen = set()
    for i in (1, 2, 3):
        for r in json.loads((RAW / f"eelsdb/index_{i}.json").read_text()):
            kind = {"Core Loss": "EELS, core loss", "Low Loss": "EELS, low loss", "X Ray Abs": "X-ray absorption (EELS Data Base)"}.get(r["type"])
            f = next((RAW / "eelsdb/files").glob(f"{r['id']}__*"), None)
            if not kind or f is None or r["id"] in seen:
                continue
            seen.add(r["id"])
            x, y = emsa(f.read_bytes())
            ref = r.get("reference") or {}
            title = html.unescape(r["title"]).strip()
            formula = re.sub(r"[_{}\s]", "", re.sub(r"\(?(alpha|beta|hex|amorphous|anatase|rutile|graphite|6H)\)?|^(a|c)-", "", r.get("formula") or ""))
            cond = {k: r[k] for k in ("beamenergy", "resolution", "monochromated", "acquisition_mode", "convergence", "collection", "probesize", "thickness", "source_purity") if r.get(k)}
            yield dict(technique=kind, material=PLASTIC_EELS.get(title, title), formula=formula, sample=title, specimen=f"{r['author']['name']}: {title}", laboratory=r["author"]["name"],
                       conditions=json.dumps(cond | {"edges": r.get("edges") or []}, ensure_ascii=False), instrument=r.get("microscope") or "", authors=(ref.get("authors") if isinstance(ref, dict) else "") or r["author"]["name"],
                       publication=" ".join(str(ref[k]) for k in ("title", "journal", "year", "doi", "url") if isinstance(ref, dict) and ref.get(k)), url=r["permalink"], x_unit="eV", y_unit="counts or normalised", x=x, y=y)


def emsa(b):
    """An EMSA/MAS file (header lines start with #) or a plain table."""
    s = b.decode("latin-1")
    h = {m[1].strip().upper(): m[2].strip() for m in re.finditer(r"^#([^:\n]+):(.*)$", s, re.M)}
    body = [l for l in s.splitlines() if l.strip() and not l.startswith("#")]
    if h.get("DATATYPE", "XY").upper().startswith("Y"):
        y = np.array([float(v) for l in body for v in re.split(r"[,\s]+", l.strip()) if v])
        return float(h["OFFSET"]) + float(h["XPERCHAN"]) * np.arange(len(y)), y
    rows = []
    for l in body:
        try:
            rows.append([float(v) for v in re.split(r"[;,\s]+", l.strip()) if v][:2])
        except ValueError:
            continue
    v = np.array([r for r in rows if len(r) == 2])
    return v[:, 0], v[:, 1]


# ---- atomic emission ----

def libs_aged_mp():
    for n, b in members("libs_aged_mp", r"\.txt$", "LIBS"):
        v = np.loadtxt(io.BytesIO(b), ndmin=2)
        p, *state = stem(n).split("_")
        metal = next((m for m in ("Cd", "Cr", "Pb") if m in state), None)
        k = v[:, 0] <= 1000
        yield dict(technique="Atomic emission, LIBS", material=p, sample=stem(n), specimen=stem(n), laboratory="CEITEC Brno (Kaiser)", conditions=f"{' '.join(state)}; mean of {v.shape[1] - 1} laser shots",
                   notes=f"left in a {metal} solution" if metal else "", x_unit="nm", y_unit="counts", x=v[k, 0], y=v[k, 1:].mean(1))


def libs_pe_tissue():
    for i, (n, b) in enumerate(members("libs_pe_tissue", r"LIBS/Filters/PE_partcle.*\.txt$")):
        x, y = numbers(b)
        yield dict(technique="Atomic emission, LIBS", material="PE", sample=stem(n), specimen="PE particle", laboratory="CEITEC Brno (Kaiser)", conditions="30 mJ, gate delay 400 ns, in air", x_unit="nm", y_unit="counts", x=x, y=y)


def libs_steel():
    for n, b in members("libs_steel", r"Point\.csv$"):
        rows = [r for r in csv.reader(io.StringIO(b.decode("utf-8-sig"))) if r and re.match(r"\d+\.\d+$", r[0])]
        v = np.array([[float(c or 0) for c in r] for r in rows if len(r) == len(rows[0])])
        shots = v[:, 1:][:, v[:, 1:].any(0)]
        steel, point = re.match(r"(\d+) Sample (\d+)", stem(n)).groups()
        yield dict(technique="Atomic emission, LIBS", material="alloy steel, grade not stated", sample=f"steel {steel}", specimen=f"steel {steel}", laboratory="Sun", conditions=f"point {point}; rusted surface; mean of {shots.shape[1]} pulses at one point",
                   x_unit="nm", y_unit="counts", x=v[:, 0], y=shots.mean(1))


LITHIUM = {"Spodumene": "LiAlSi2O6", "Petalite": "LiAlSi4O10", "Lepidolite": "", "Amblygonite": "LiAlPO4F", "Triphylite": "LiFePO4"}


def libs_lithium():
    z = np.load(RAW / "libs_lithium/spectra_raw.npz", allow_pickle=False)
    _, b = next(members("libs_lithium", r"full_ild_perspectrum_810\.csv$"))
    d = pd.read_csv(io.BytesIO(b))
    w, y = z["wavelengths"], z["intensities"]
    assert len(d) == len(y)
    for (mineral, sample), g in d.groupby(["mineral", "sample_id"]):
        yield dict(technique="Atomic emission, LIBS", material=mineral.lower(), material_label="other crystalline", formula=LITHIUM[mineral], sample=f"{sample}, {g.location.iloc[0]}", specimen=f"{mineral} {sample}", laboratory="South Dakota Mines (Diwakar)",
                   instrument="handheld", conditions=f"mean of {len(g)} spectra", x_unit="nm", y_unit="counts", x=w, y=y[g.spectrum_index.to_numpy()].mean(0))


def libs_mhc():
    f = next((RAW / "libs_mhc").glob("*.csv"))
    d = pd.read_csv(f, header=[0, 1], index_col=0)
    comp, w = d["comp"], np.array([float(c) for c in d["wvl"].columns])
    Y = d["wvl"].to_numpy("f4")
    for i, name in enumerate(d["meta"].iloc[:, 0]):
        c = {k.replace(" (wt %)", ""): float(v) for k, v in comp.iloc[i].items() if pd.notna(v)}
        yield dict(technique="Atomic emission, LIBS", material="rock or mineral powder", sample=str(name), specimen=str(name), laboratory="Mount Holyoke College (Dyar)", composition=json.dumps(c), conditions="pressed pellet, 3.2 mJ, in air",
                   x_unit="nm", y_unit="normalised", x=w, y=Y[i])


def gdoes_alloys():
    comp = {}
    for title, rows in sheets(RAW / "gdoes_alloys/RM.xlsx"):
        head = None
        for r in rows:
            if str(r[0]).strip() == "RM":
                head = [str(c or "").strip() for c in r]
            elif head and r[0]:
                c = {e: float(m[1]) for e, v in zip(head[1:], r[1:]) if e and e != "Alloy" and (m := re.search(r"([\d.]+)", str(v or "")))}
                alloy = str(r[1]).strip() if len(head) > 1 and head[1] == "Alloy" and r[1] else ""
                comp[re.sub(r"\W", "", str(r[0])).upper()] = (title, alloy, c)
    for p in sorted((RAW / "gdoes_alloys").glob("*.txt")):
        key = re.sub(r"\W", "", p.stem).upper()
        family, alloy, c = comp.get(key) or next((v for k, v in comp.items() if k.endswith(key) or key.endswith(k)), ("", "", {}))
        lines = p.read_text("utf-16").splitlines()
        v = np.array([[float(c.replace(",", ".")) for c in l.split("\t") if c.strip()] for l in lines[1:] if l.strip()])
        yield dict(technique="Atomic emission, glow discharge", material=alloy or {"Cu-Zn": "brass", "Al-Si": "aluminium alloy"}.get(family, ""), sample=p.stem, specimen=p.stem, laboratory="BAM Berlin (Abad)", composition=json.dumps(c) if c else "",
                   conditions=f"mean of {v.shape[1] - 1} time steps", notes="" if c else "not in the deposit's composition table", x_unit="nm", y_unit="counts", x=v[:, 0], y=v[:, 1:].mean(1))


# ---- ultraviolet, visible, infrared: optical constants and transmittance ----

def dispersion(kind, c, w):
    """Refractive index from the database's own formulas (its document 'Dispersion formulas'); w in micrometres."""
    c = [float(v) for v in c]
    a, r = c[0], c[1:]
    if kind == 1:
        return np.sqrt(1 + a + sum(b * w ** 2 / (w ** 2 - d ** 2) for b, d in zip(r[::2], r[1::2])))
    if kind == 2:
        return np.sqrt(1 + a + sum(b * w ** 2 / (w ** 2 - d) for b, d in zip(r[::2], r[1::2])))
    if kind == 3:
        return np.sqrt(a + sum(b * w ** e for b, e in zip(r[::2], r[1::2])))
    if kind == 4:
        r = r + [0] * (16 - len(r))
        first = sum(b * w ** e / (w ** 2 - d ** f) for b, e, d, f in (r[0:4], r[4:8]) if b)
        return np.sqrt(a + first + sum(b * w ** e for b, e in zip(r[8::2], r[9::2])))
    if kind == 5:
        return a + sum(b * w ** e for b, e in zip(r[::2], r[1::2]))
    if kind == 6:
        return 1 + a + sum(b / (d - w ** -2) for b, d in zip(r[::2], r[1::2]))
    return None


CALCULATED = re.compile(r"\bDFT\b|density.functional|first.principles|ab initio|calculated (from|by|with|using)|theoretical (calc|model|stud)|numerical(ly)? (calc|simul)", re.I)
MODEL = re.compile(r"Brendel.?Bormann|Lorentz.?Drude|Drude", re.I)


def refractiveindex():
    z = zipfile.ZipFile(RAW / "refractiveindex/db.zip")
    names = [n for n in z.namelist() if re.search(r"/database/data/(main|organic|other|glass)/.*\.yml$", n) and not n.endswith("about.yml") and "/n2/" not in n]
    clean = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", str(s or "")))).strip()
    for n in sorted(names):
        d = yaml.safe_load(z.read(n))
        parts = n.split("/database/data/")[1].split("/")
        shelf, book, page = parts[0], parts[-3] if parts[-2] == "nk" else parts[-2], parts[-1][:-4]
        x = y = k = None
        for it in d.get("DATA") or []:
            kind = str(it["type"])
            if kind.startswith("tabulated"):
                v = np.array([[float(c) for c in l.split()] for l in it["data"].strip().splitlines()])
                v = v[np.argsort(v[:, 0], kind="stable")]
                if kind == "tabulated k":
                    k = (v[:, 0], v[:, 1])
                elif kind in ("tabulated nk", "tabulated n"):
                    x, y = v[:, 0], v[:, 1]
                    k = (x, v[:, 2]) if kind == "tabulated nk" else k
            elif re.match(r"formula \d", kind):
                lo, hi = (float(c) for c in str(it["wavelength_range"]).split())
                w = np.geomspace(lo, hi, 200)
                with np.errstate(all="ignore"):
                    v = dispersion(int(kind[8:]), str(it["coefficients"]).split(), w)
                if v is not None:
                    x, y = w, np.asarray(v, float)
        if x is None:  # some pages give only k
            if k is None:
                continue
            x, y = k[0], np.full(len(k[0]), np.nan)
        if len(x) < 3 or not (np.isfinite(y).any() or k):  # single values are not a curve
            continue
        y2 = np.interp(x, *k, left=np.nan, right=np.nan) if k else None
        polymer = re.match(r"\((.+)\)n - (.+)", book)
        pair = book.split(" - ", 1)
        formula, material = (f"({polymer[1]})n", polymer[2]) if polymer else (pair[0], pair[1]) if len(pair) == 2 and shelf == "organic" else (book, book) if shelf == "main" else ("", book)
        label, _ = classify(material.replace("polylactic acid", "PLA"))
        if polymer or parts[1] == "commercial polymers":
            label = label if label and label != "other crystalline" else "other polymer"
        elif shelf == "organic":
            label = ""  # solvents and small molecules
        ref, note = clean(d.get("REFERENCES")), clean(d.get("COMMENTS"))
        yield dict(technique="Optical constants (n, k)", material=material, material_label=label, formula=formula, sample=f"{'/'.join(parts[:-1])}/{page}", specimen=f"{book}/{page}", laboratory=re.split(r"[-_ ]", page)[0],
                   conditions=json.dumps(d.get("CONDITIONS") or d.get("SPECS") or {}, ensure_ascii=False, default=str), notes=note[:400], authors=ref.split(". ")[0][:200] if ref else "see the database page", publication=ref[:500],
                   measured=not (CALCULATED.search(f"{ref} {note}") or MODEL.search(f"{note} {page}")), x_unit="um", y_unit="n (y), k (y2)", x=x, y=y, y2=y2)


def uvvis_pla():
    for title, rows in sheets(next((RAW / "uvvis_pla").glob("*.xlsx"))):
        v = np.array([[c if isinstance(c, (int, float)) else np.nan for c in r] for r in rows[3:] if isinstance(r[0], (int, float))], float)
        for j, name in enumerate(rows[2][1:], 1):
            if name:
                filled = re.search(r"\bN?L\b", name)
                yield dict(technique="UV-Vis transmittance", material="PLA with lignin" if filled else "PLA", material_label="PLA", sample=name.strip(), specimen=name.strip(), laboratory="Terzopoulou", conditions=f"made by {title}",
                           notes="holds lignin or nanolignin (L, NL)" if filled else "", x_unit="nm", y_unit="%", x=v[:, 0], y=v[:, j])


def uvvis_pmma():
    v = numbers(next((RAW / "uvvis_pmma").glob("*UVVIS.txt")).read_bytes(), columns=4)
    for j, pd_ in enumerate((0, 1, 5), 1):
        yield dict(technique="UV-Vis transmittance", material="PMMA" if not pd_ else "PMMA with palladium", material_label="PMMA", sample=f"PMMA + {pd_} % Pd", specimen=f"PMMA {pd_} Pd", laboratory="Cutroneo", x_unit="nm", y_unit="%", x=v[0], y=v[j])


# ---- X-ray scattering ----

def furanoate():
    d = pd.read_csv(RAW / "furanoate/SIDataSet1.csv", encoding="utf-8-sig")
    info = {re.sub(r"\W", "", str(r["Sample_Name"])).upper(): r for r in d.to_dict("records")}
    for n, b in members("furanoate", r"\.csv$", "XTAL"):
        v = numbers(b, "utf-8-sig", sep=",")
        s = stem(n)
        r = info.get(re.sub(r"\W", "", s).upper(), {})
        big = next((str(r[c]) for c in r if "BIGSMILES" in c.upper() and pd.notna(r[c])), "")
        diols = [str(r.get(c)) for c in ("Majority Diol or FDCA/FDMC", "Minority Monomer or Homopolyester Diol ") if pd.notna(r.get(c)) and r.get(c)]
        yield dict(technique="WAXS", material="furanoate polyester", material_label="other polymer", sample=s, specimen=s, laboratory="MIT (Olsen, Rutledge)", conditions="; ".join(dict.fromkeys(diols)), notes=big, x_unit="2theta (deg), wavelength not stated",
                   y_unit="counts", x=v[0], y=v[1])


def waxs_pla_pe():
    for n, b in members("waxs_pla_pe", r"radial_output/.*\.dat$"):
        x, y = numbers(b)
        yield dict(technique="WAXS", material="PLA/PE blend", sample=stem(n), specimen=stem(n).split("_")[0], laboratory="Laboratoire de Physique des Solides, Orsay", conditions="wavelength 1.541 A; blend ratio not stated", x_unit="q (1/A)", y_unit="counts", x=x, y=y)


GYPSUM = {"natural_gypsum": "gypsum", "rc_gypsum": "gypsum, recycled", "fdg_gypsum": "gypsum, from flue gas", "stucco": "stucco", "rc_stucco": "stucco, recycled"}


def sulfate_phase(x, y):
    """Formula of the calcium sulfate that a pattern shows: gypsum's line at 11.6 degrees against the hemihydrate's at 14.7. Blank when both or neither are there."""
    def height(c):
        away = abs(x - c)
        return y[away < 0.45].max() - np.median(y[(away > 0.65) & (away < 1.25)])
    g, h = height(11.6), height(14.75)
    top = y[(x > 8) & (x < 60)].max()
    if max(g, h) < 0.05 * top:
        return "", "neither gypsum's nor the hemihydrate's first line"
    if min(g, h) > 0.1 * max(g, h):
        return "", "both gypsum and the hemihydrate"
    return ("CaSO4.2H2O", "gypsum") if g > h else ("CaSO4.0.5H2O", "calcium sulfate hemihydrate")


def waxs_gypsum():
    _, b = next(members("waxs_gypsum", r"supplement_file\.xlsx$"))
    rows = next(sheets(b))[1][1:]
    meta = {r[1]: r[2:] for r in rows}
    for n, b in members("waxs_gypsum", r"WAXS/Sample_\d+\.dat$"):
        base, extra, share = meta[n.split("/")[-1]]
        if base == "Empty":
            continue
        x, y = numbers(b)
        pure = extra in (None, "None") or not share
        m = GYPSUM.get(base.lower(), base.lower().replace("_", " "))
        formula, shows = sulfate_phase(x, y) if re.search("gypsum|stucco", m) else ("", "")
        expected = "CaSO4.2H2O" if "gypsum" in m else "CaSO4.0.5H2O"
        yield dict(technique="WAXS", material=m if pure else f"{m} + {extra.replace('_', ' ').lower()}", material_label="other crystalline" if re.search("gypsum|stucco|amosite|crocidolite|chrysotile|siderite", m) else "", formula=formula, notes=f"pattern shows {shows}" + ("" if formula == expected else ", not what the name says; the deposit gives no reason") if shows else "",
                   sample=stem(n), specimen=f"{base}|{extra}|{share}", composition="" if pure else json.dumps({extra: share}), laboratory="Würzburg-Schweinfurt (Engelmann)", x_unit="2theta (deg)", y_unit="counts", x=x, y=y,
                   conditions="wavelength not stated, copper K-alpha by its gypsum lines")


# ---- GPC and NMR ----

PLA_KIND = {"DL": "poly(D,L-lactide)", "LL": "poly(L-lactide)", "PDLA": "poly(D-lactide)", "PLA3D850": "PLA 3D850"}


def gpc_pla():
    for n, b in members("gpc_pla", r"GPC_DMF/tables/Mw_distribution.*\.xlsx$"):
        for title, rows in sheets(b):
            if not title.endswith("_table"):
                continue
            h = [str(c).strip() for c in rows[0]]
            v = np.array([[float(r[h.index(c)]) for c in ("Molecular Weight", "Height")] for r in rows[1:] if r[0] is not None])
            s = title[:-6]
            yield dict(technique="GPC", material="PLA", sample=f"{next((w for k, w in PLA_KIND.items() if s.startswith(k)), 'PLA')}, {s}", specimen=s, laboratory="Molina, Cádiz", conditions="in DMF, polystyrene standards", x_unit="g/mol", y_unit="detector height", x=v[:, 0], y=v[:, 1])


def gpc_pdlla():
    for n, b in members("gpc_pdlla", r"GPC/.*\.xlsx$"):
        _, rows = next(sheets(b))
        v = np.array([[float(c) for c in r[1:4]] for r in rows[1:] if r[0] is not None])
        yield dict(technique="GPC", material="PLA", sample="poly(D,L-lactide), 15 kg/mol", specimen="PDLLA15k", laboratory="Molina, Cádiz", conditions="in DMF", x_unit="g/mol", y_unit="detector height", x=v[:, 0], y=v[:, 2])


GRAFTED = {"ABS-MAH": ("ABS grafted with maleic anhydride", "ABS"), "PP-DA": ("PP grafted, code DA", "PP"), "PP-g-MA-Exxelor": ("PP grafted with maleic anhydride, Exxelor", "PP"), "PP-g-MA-Graftabond": ("PP grafted with maleic anhydride, Graftabond", "PP")}


def polymer_nmr():
    for p in sorted((RAW / "polymer_nmr").glob("*.csv")):
        code = p.stem.split("NMR_")[1].rsplit("_V", 1)[0]
        x, y = numbers(p.read_bytes())
        yield dict(technique="NMR of a plastic, 13C", material=GRAFTED[code][0], material_label=GRAFTED[code][1], sample=code, specimen=code, laboratory="FTPO Slovenj Gradec", conditions="sample state and solvent not stated", x_unit="ppm", y_unit="relative", x=x, y=y)


READERS = [pe_soil_pygcms, nrel_pygcms, earlier_pygcms, agri_plastics, pu_foam, purdue_dart, eelsdb, libs_aged_mp, libs_pe_tissue, libs_steel, libs_lithium, libs_mhc, gdoes_alloys, refractiveindex, uvvis_pla, uvvis_pmma,
           furanoate, waxs_pla_pe, waxs_gypsum, gpc_pla, gpc_pdlla, polymer_nmr]
FILES = {"pyrolysis": "Py-GC-MS|DART", "maldi": "MALDI", "eels": "EELS", "atomic_emission": "Atomic", "optical": "Optical|UV-Vis", "waxs": "WAXS", "gpc": "GPC", "nmr_plastics": "NMR"}


def rows_of(read, sources=SOURCES):
    sid = read.__name__
    s = sources.get(sid, {})
    for i, r in enumerate(read()):
        r = dict(record_id=f"{sid}-{i:05d}", source_id=sid, licence_id=s.get("licence_id"), public_ok=s.get("public", True), measured=True) | r
        r["url"], r["authors"] = r.get("url") or s["url"], r.get("authors") or s["by"]
        label = r.get("material_label")
        if label is None:
            label = "" if r["material"] in ("blank", "mixture", "rock or mineral powder", "unknown waste plastic", "PLA/PE blend") else classify(r["material"])[0] or ""
        x, y = np.asarray(r["x"], float), np.asarray(r["y"], float)
        k = np.isfinite(x) & (np.isfinite(y) | (r.get("y2") is not None))
        if k.sum() < 3 or len(x) != len(y):
            raise ValueError(f"{r['record_id']}: {len(x)} x, {len(y)} y")
        o = np.argsort(x[k], kind="stable")
        r |= dict(material_label=label, x=x[k][o].astype("f4"), y=y[k][o].astype("f4"), y2=None if r.get("y2") is None else np.asarray(r["y2"], float)[k][o].astype("f4"))
        yield r


def build(readers=None, sources=SOURCES, files=None):
    from .vocab import POLYMERS
    parts = []
    for read in readers or READERS:
        d = pd.DataFrame(list(rows_of(read, sources)))
        print(f"{read.__name__}: {len(d)}", flush=True)
        parts.append(d)
    d = pd.concat(parts, ignore_index=True)
    for c in COLUMNS:
        if c not in d:
            d[c] = ""
        if c not in ("x", "y", "y2", "public_ok", "measured"):
            d[c] = d[c].fillna("").astype(str)
    d["material_family"] = ["" if not v else "polymer" if v in POLYMERS else "crystalline" for v in d.material_label]
    d = d[COLUMNS]
    DEST.mkdir(parents=True, exist_ok=True)
    for name, rx in (files or FILES).items():
        d[d.technique.str.contains(rx) | ((name == "eels") & d.technique.str.startswith("X-ray abs"))].to_parquet(DEST / f"{name}.parquet", compression="zstd", index=False)
    return d


def fetch(sources=SOURCES):
    for sid, s in sources.items():
        if s["kind"] in ("zenodo", "figshare") or s.get("files"):
            for f in plan(sid, s):
                print(sid, f[0], fetch_file(sid, *f))


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step in ("fetch", "all"):
        fetch()
    if step in ("build", "all"):
        d = build()
        print(d.groupby(["technique", "source_id"]).size())
        print("No class for:", d[(d.material_label == "") & ~d.technique.str.contains("Optical|EELS|X-ray")].material.value_counts().to_dict())
