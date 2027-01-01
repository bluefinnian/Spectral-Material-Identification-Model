"""Measured diffraction patterns of metals and alloys, from open deposits on Zenodo, Figshare and Mendeley Data and from the corpus.

usage: python -m agents.metals [fetch|build|add]      (no argument = fetch and build)

corpus/metals/xrd.parquet    one row per pattern: x is 2theta in degrees, y the intensity, wavelength_A the wavelength
    alloy, base              what the deposit says the sample is, and its main element
    composition, comp_unit   nominal or measured composition as the source gives it (JSON)
    matrix                   structure types of the metal phases: fcc, bcc, hcp, B2, separated by "+". Blank where neither the source nor the alloy's name settles it
    matrix_basis             "source" where the deposit or its title states it, "alloy" where it is the normal structure of that alloy at room temperature (our entry)
    other_phases             further phases the source names
    lattice_A                lattice parameter of the matrix where the source publishes one
corpus/metals/xps.parquet    XPS spectra of alloys: x is the binding energy in eV as measured, region names the scan
corpus/metals/census.csv
Everything here is measured. Nothing in corpus/ goes in the public repository.
"""
import csv, io, json, re, struct, sys, time, urllib.request, zipfile
from xml.etree import ElementTree
import numpy as np, pandas as pd

from . import metals_phases as phases
from . import metals_third as third
from .harvest import RAW, ROOT

third.THIRD |= phases.PHASES          # fetched and read in the same way

DEST = ROOT / "corpus/metals"
CU, CO, MO = 1.5418, 1.7902, .7107   # weighted mean of K-alpha 1 and 2; both lines are in every unfiltered pattern
# The tube is not stated for ss316l_oxid and ti64_cu (cobalt) nor for fecral_ods, ti834_laser, alsi10mg, w_hea and ti64_anodised (copper): read from the strongest line.

# record: (base element, title, authors, licence, files to fetch)
SOURCES = {
    "in718_powder": (23383351, "Inconel 718 powder through 13 printing jobs", r"\.zip$|README"),
    "ss316l_oxid": (17579440, "316L stainless steel, printed, ground, polished and oxidised", r"."),
    "ti_hydrogen": (10405938, "Titanium grades 1, 2, 5 and Ti-5553, before and after milling in hydrogen", r"."),
    "ti_nitride": (18504063, "Titanium grade 1, Ti-6Al-4V and Ti-5553, before and after milling in nitrogen", r"."),
    "m300_aged": (21371647, "18Ni-300 maraging steel after solution treatment and ageing", r"."),
    "maraging_powder": (14626460, "Maraging steel powders and compacts", r"."),
    "ti_nb_fe_sn": (21993514, "Beta titanium alloys Ti-Nb-Fe-Sn", r"."),
    "ca60_nitrided": (24510895, "CA-60 reinforcing steel, plain and plasma nitrided", r"."),
    "duplex_neutron": (24750547, "Super duplex stainless steel, neutron diffraction", r"."),
    "cu_al_ni": (17776653, "Cu-Al-Ni shape-memory alloy, printed", r"."),
    "hea_mn_al": (14726536, "CoCrFeNiMn(20-x)Al(x)", r"."),
    "ta_ti_v_w": (20704112, "Ta-Ti-V-W alloys", r"."),
    "fecral_ods": (10468686, "FeCrAl steels with dispersed yttria", r"."),
    "ti64_cu": (15061711, "Copper powder, Ti-6Al-4V, and the two melted together", r"."),
    "ti834_laser": (20666990, "Timetal 834 after laser treatment", r"."),
    "al_cu_mn": (24167240, "Al-5Cu-0.8Mn castings", r"."),
    "alsi10mg": (11548743, "Printed AlSi10Mg after laser peening", r"."),
    "w_hea": (16916478, "Tungsten with AlFeCoCrNi2.1", r"."),
    "femnsicu": (14672893, "FeMnSiCu biodegradable alloy", r"."),
    "al_cu_fe_ce": (4757483, "Al-Cu-Fe quasicrystal alloys with cerium", r"."),
    "feconi_bsibe": (20464467, "FeCoNiB0.7Si0.3Be", r"."),
    "hea_be": (21206290, "CoCrFeNiMnBe", r"."),
    "noble_films": (17525327, "Ir-Pd-Pt-Rh-Ru, Ag-Au-Pd-Pt-Ru and Ag-Au-Cu-Pd-Pt films", r"."),
    "ti64_anodised": (7155318, "Anodised Ti-6Al-4V", r"."),
}
# Second search, 26 December: more laboratories for metals that were thin. The labels below were written before the identifier saw a pattern.
# The tube is not stated for martensitic_powder, tc6_polished, al_cu_li, al_ti_weld, zn_mg, ti5553_mo and hea_eutectic_mn (copper) nor for ti15mo and cr_nb_ti_zr_2 (molybdenum): read from the strongest line.
MORE = {
    "ss304l_h2": (21398969, "304L stainless steel, wrought and printed", r"/XRD/.*\.xy$"),
    "h13_printed": (19551684, "H13 tool steel, printed on a heated plate", r"^XRD.*\.txt$"),
    "steel_40kh": (23077867, "40Kh steel (5140), untreated and laser hardened", r"^01_XRD/(\d|Initial)\.TXT$"),
    "martensitic_powder": (5070929, "Martensitic stainless steel powder, five sieve sizes", r"^xrd_\d"),
    "tc6_polished": (21991150, "TC6 titanium alloy after plasma polishing", r"^TC6_XRD/.*\.xy$"),
    "ti5553_mo": (10457934, "Ti-5553 printed with 0 to 5 % added molybdenum", r"Fig\._5B\.xlsx$"),
    "ti15mo": (14653251, "Ti-15Mo, solution treated and held at 550 C", r"^XRD_pattern"),
    "zn_mg": (10371468, "Zinc and Zn-Mg-Si, powders and compacts", r"Diffractograms.*\.xlsx$"),
    "al_cu_li": (17847594, "Al-Cu-Li, powder compacts and severely deformed", r"^XRD/1\d+\.ASC$"),
    "al_ti_weld": (19471500, "Al-Mg sheet, Ti-6Al-4V and their spot welds", r"Conventional XRD/.*001_exported\.xy$"),
    "ni_foam": (13884418, "Nickel foam", r"^XRD_Ni Foam_exported\.xy$"),
    "hea_co_free": (15259664, "CoCrFeNi, CoCrFeMnNi and two V-Cr-Fe-Mn-Ni alloys", r"^XRD_\d\.txt$"),
    "hea_eutectic_mn": (17851234, "Eutectic Al0.75Mn0.25CoCrFeNi, printed and annealed", r"XRD.*\.txt$"),
    "heaf_b2": (4623002, "AlCoCrFeNi films", r"-bb\.raw$"),
    "al_mo_nb_ti_zr": (15480835, "Al-Mo-Nb-Ti-Zr alloys, quenched", r"quenched\.asc$"),
    "cr_nb_ti_zr": (16343902, "Cr-Nb-Ti-Zr, printed, copper tube", r"^Fig\.7_XRD"),
    "cr_nb_ti_zr_2": (15424511, "Cr-Nb-Ti-Zr, printed, second set", r"^XRD_patterns"),
    "niti_hvaf": (21101822, "NiTi coatings, sprayed", r"(Fig 2/.*\.(dat|txt)|Tables\.docx)$"),
}
FIGSHARE = {"al_heat_resistant": (31553704, "Printed heat-resistant aluminium alloy", r"\.xlsx$")}
XPS = {
    "xps_316l": (20493900, "316L polished and laser textured in air and argon", r"."),
    "xps_in718": (24399683, "Inconel 718 powder, fresh and used seven times", r"xps_|eds_|README|\.zip$"),
    "xps_ti": (18278016, "Titanium 99.99 %, grade 2 and Ti-Nb-Ta-Zr", r"xps|\.zip$"),
}
# Mendeley Data asks for a human check, so these are downloaded in a browser and put into data/raw/metals_<name>/ with a _record.json (title, license id, creators) like Zenodo's.
HAND = {
    "aa2024_chips": ("https://doi.org/10.17632/zx3nwcmd8h.1", "Aluminium 2024: chips and the powders milled from them"),
    "b319_ce": ("https://doi.org/10.17632/cvxgw3mm9w.1", "Aluminium casting alloy B319 with 0 to 1 % cerium"),
    "alcocrfeni_mo": ("https://doi.org/10.18150/OAK1NJ", "High-entropy alloy AlCoCrFeNi with 0 to 5 % molybdenum"),
    "niti_etched": ("https://doi.org/10.18150/68SKRY", "NiTi, etched in four baths for 15, 30 and 60 minutes"),
    "cofeni_coating": ("https://doi.org/10.18150/SIOWH6", "Cobalt-iron-nickel coating on copper"),
    "cu_mg": ("https://doi.org/10.18150/NRVM7R", "Copper-magnesium compounds Cu2Mg and CuMg2"),
    "ag_ti": ("https://doi.org/10.18150/6RMDSQ", "Silver with 57 % titanium, straight after synthesis"),
    "pd_os": ("https://doi.org/10.18150/WZO3HE", "Palladium-osmium films, in helium and in hydrogen"),
    "cu_porous": ("https://doi.org/10.18150/CUO29S", "Porous copper films on silicon"),
    "high_mn_steel": ("https://doi.org/10.18150/WBWRXJ", "Two high-manganese austenitic steels"),
    "bainitic_steel": ("https://doi.org/10.17632/7y2p3w6s5w.1", "Low-carbon bainitic steel, austempered in four ways"),
    "cocrfemnni_coating": ("https://doi.org/10.17632/rbmxf6dg2w.1", "High-entropy CoCrFeMnNi coatings on copper and steel, and their substrates"),
}
# Iron-cobalt samples for laser sparks: figshare 21984989, put by hand into data/raw/metals_libs_feco (the record's interface gives no licence value: training only, not shared).
dec = lambda s: float(str(s).replace(",", "."))


class Remote(io.RawIOBase):
    """A file on a server that is read in pieces, so that a few patterns can be taken out of a large archive."""
    def __init__(self, url, size):
        self.url, self.size, self.at = url, size, 0
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.at
    def seek(self, n, whence=0):
        self.at = n + (0, self.at, self.size)[whence]; return self.at
    def readinto(self, b):
        k = min(len(b), self.size - self.at)
        if k <= 0:
            return 0
        for wait in (2, 6, 15, None):
            try:
                q = urllib.request.urlopen(urllib.request.Request(self.url, headers={"User-Agent": "python", "Range": f"bytes={self.at}-{self.at + k - 1}"}), timeout=60)
                d = q.read(); break
            except OSError:
                if wait is None:
                    raise
                time.sleep(wait)
        if q.status != 206:
            raise OSError("the server doesn't send parts of a file")
        b[:len(d)] = d; self.at += len(d); return len(d)


def fetch_more():
    """MORE and FIGSHARE: only the diffraction files, also out of archives."""
    for name, (rec, _, want) in (MORE | FIGSHARE).items():
        d = RAW / f"metals_{name}"; d.mkdir(parents=True, exist_ok=True); j = d / "_record.json"; fig = name in FIGSHARE
        if not j.exists():
            b = urllib.request.urlopen(f"https://api.figshare.com/v2/articles/{rec}" if fig else f"https://zenodo.org/api/records/{rec}", timeout=60).read()
            if fig:                    # brought into the shape of a Zenodo record
                q = json.loads(b)
                b = json.dumps(dict(metadata=dict(title=q["title"], license=dict(id=q["license"]["name"].lower().replace(" ", "-")), creators=[dict(name=a["full_name"]) for a in q["authors"]]),
                                    files=[dict(key=f["name"], size=f["size"], links=dict(self=f["download_url"])) for f in q["files"]])).encode()
            j.write_bytes(b)
        for f in json.loads(j.read_text())["files"]:
            u = f["links"]["self"]
            if f["key"].lower().endswith(".zip"):
                with zipfile.ZipFile(io.BufferedReader(Remote(u, f["size"]), 1 << 18)) as z:
                    for n in z.namelist():
                        q = (d / n).resolve()
                        if re.search(want, n) and d.resolve() in q.parents and not q.exists():
                            q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(z.read(n))
            elif re.search(want, f["key"]) and not (d / f["key"]).exists():
                (d / f["key"]).write_bytes(urllib.request.urlopen(u, timeout=300).read())


def fetch():
    """Download each deposit into data/raw/metals_<name>/ with its Zenodo record. Archives are unpacked by the reader, in memory or beside the file."""
    for name, (rec, _, want) in (SOURCES | XPS).items():
        d = RAW / f"metals_{name}"; d.mkdir(parents=True, exist_ok=True)
        j = d / "_record.json"
        if not j.exists():
            j.write_bytes(urllib.request.urlopen(f"https://zenodo.org/api/records/{rec}", timeout=60).read())
        for f in json.loads(j.read_text())["files"]:
            if re.search(want, f["key"]) and f["size"] < 4e8 and not (d / f["key"]).exists() and not re.search(r"(?i)\.(tiff?|png|jpe?g|mp4)$", f["key"]):
                p = d / f["key"]; p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(urllib.request.urlopen(f["links"]["self"], timeout=600).read())
                if p.suffix == ".zip":
                    unzip(p, d)


def unzip(p, d):
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            q = (d / n).resolve()
            if d.resolve() in q.parents and not n.endswith("/") and not re.search(r"(?i)\.(tiff?|png|jpe?g)$", n):
                q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(z.read(n))


def rigaku(p):
    """Binary .raw. Rigaku, format "FI": start, stop and step as float32 at byte 2962, the number of points at 3154, the intensities from 3158."""
    b = p.read_bytes()
    if b[:7] == b"RAW1.01":      # Bruker: 712 bytes of file header, then one range header
        i = lambda o: int(np.frombuffer(b, "<i4", 1, 712 + o)[0]); f = lambda o: float(np.frombuffer(b, "<f8", 1, 712 + o)[0])
        n = i(4); y = np.frombuffer(b, "<f4", n, 712 + i(0) + i(256)).astype(float)
        return f(16) + f(176) * np.arange(n), y
    a, z, s = np.frombuffer(b, "<f4", 3, 2962); n = int(np.frombuffer(b, "<i4", 1, 3154)[0])
    y = np.frombuffer(b, "<f4", n, 3158).astype(float); x = a + s * np.arange(n)
    if not (0 < a < z < 180 and abs(x[-1] - z) < 2 * s and np.isfinite(y).all()):
        raise ValueError(f"not a Rigaku FI file: {p.name}")
    return x, y


def raw4(p):
    """Bruker .raw, version 4, one range: after the scan's name come the start and the step as doubles and the number of points; the counts are the last numbers in the file."""
    b = p.read_bytes(); o = b.index(b"Locked Coupled")
    for k in range(o + 14, o + 80):
        a, s, n = struct.unpack_from("<ddI", b, k)
        if 0 < a < 170 and .001 < s < .2 and 100 < n < 20000 and a + s * n < 181 and len(b) > 4 * n:
            return a + s * np.arange(n), np.frombuffer(b, "<f4", n, len(b) - 4 * n).astype(float)
    raise ValueError(f"no range found: {p.name}")


def comma(p, cols=(0, 1)):
    """Columns separated by tabs, numbers with a decimal comma."""
    d = pd.read_csv(p, sep="\t", decimal=",", header=None, skiprows=1, usecols=cols, encoding="latin1")
    return d.apply(pd.to_numeric, errors="coerce").dropna().to_numpy(float).T


def beside(d):
    """Pairs of columns, angle and counts, in a table without gaps between the pairs' order."""
    d = d.apply(pd.to_numeric, errors="coerce").dropna(axis=1, how="all")
    return [d.iloc[:, [j, j + 1]].dropna().to_numpy(float).T for j in range(0, d.shape[1] - 1, 2)]


def two(p, cols=(0, 1)):
    """Two columns of numbers from a text file; every other line is skipped."""
    b = p.read_bytes()
    t = b.decode("utf-16" if b[:2] in (b"\xff\xfe", b"\xfe\xff") else "latin1")
    out = []
    for ln in t.splitlines():
        v = re.split(r"[;\s]+", ln.strip()) if "," not in ln or ";" in ln else re.split(r"[,;\s]+", ln.strip())
        try:
            out.append([dec(v[c]) for c in cols])
        except (ValueError, IndexError):
            pass
    return np.array(out).T


def uxd(p):
    """Bruker text file: header lines start with _ or ;, then angle and counts."""
    return np.array([[float(v) for v in ln.split()] for ln in p.read_text("cp1251").splitlines() if re.match(r"\s*\d", ln)]).T


def rasc(p):
    t = p.read_text(errors="replace")
    g = lambda k: float(re.search(rf"\*{k}\s*=\s*([-\d.]+)", t)[1])
    y = np.array([float(v) for ln in t[t.index("*COUNT"):].splitlines()[1:] if not ln.startswith("*") for v in ln.replace(",", " ").split()])
    return g("START") + g("STEP") * np.arange(len(y)), y


def pairs(p, sheet, head):
    d = pd.read_excel(p, sheet_name=sheet, header=None)
    for j in range(d.shape[1] - 1):
        n = d.iat[head, j]
        if isinstance(n, str) and n.strip():
            q = d.iloc[head + 1:, [j, j + 1]].apply(pd.to_numeric, errors="coerce").dropna()
            if len(q) > 200:
                yield n.strip(), q.iloc[:, 0].to_numpy(float), q.iloc[:, 1].to_numpy(float)


# The raw label inside each AA2024 file, which decides: file numbers 3 and 4 are swapped against the regime numbers of the deposit. PAV is stearic acid, added so that the powder doesn't weld.
AA2024 = {"chips": "chips, as cut", "No1": "milled 100 min", "No2": "milled 10 min, then 90 min with stearic acid", "No3": "milled 100 min with stearic acid (regime 4)", "No4": "milled 30 min, then 70 min with stearic acid (regime 3a)"}
IN718 = {"Ni": 52.5, "Cr": 19, "Fe": 18.5, "Nb": 5.1, "Mo": 3, "Ti": .9, "Al": .5}
S316 = {"Fe": 66, "Cr": 17, "Ni": 12, "Mo": 2.5, "Mn": 1.5}
M300 = {"Fe": 67, "Ni": 18.5, "Co": 9, "Mo": 4.8, "Ti": .7}
TI = {"TiGd1": ("Ti grade 1", {"Ti": 100}, "hcp"), "Ti64": ("Ti-6Al-4V", {"Ti": 90, "Al": 6, "V": 4}, "hcp"), "Ti5553": ("Ti-5553", {"Ti": 82, "Al": 5, "V": 5, "Mo": 5, "Cr": 3}, "bcc")}


def parse(formula):
    return {m[0]: float(m[1] or 1) for m in re.findall(r"([A-Z][a-z]?)([\d.]*)", formula)}


def rows(name):
    """Yield dicts for one source. Compositions typed here are nominal, from the alloy's name or grade."""
    d = RAW / f"metals_{name}"
    F = lambda rx: sorted(p for p in d.rglob("*") if p.is_file() and re.search(rx, str(p.relative_to(d))))
    r = lambda x, y, lam, sample, alloy, comp, matrix="", basis="alloy", **k: dict(x=x, y=y, wavelength_A=lam, sample=sample, alloy=alloy, composition=comp, matrix=matrix, matrix_basis=basis if matrix else "", **k)
    if name in third.THIRD:
        yield from (phases if name in phases.PHASES else third).rows(name, d, F, r, sys.modules[__name__])
    elif name == "in718_powder":
        lat = {q["scan"].replace(" ", "_"): float(q["lattice_parameter_A"]) for q in csv.DictReader(open(F(r"xrd_displacement_fit\.csv$")[0])) if float(q["rms_residual_deg"]) < .02}
        for p in F(r"05_xrd/raw/.*job_\d+\.csv$"):
            yield r(*two(p), CU, p.stem, "Inconel 718", IN718, "fcc", "source", lattice_A=lat.get(p.stem), state="powder")
    elif name == "ss316l_oxid":
        for p in F(r"XRD/.*\.xy$"):
            ox = re.search(r"(\d+)C", p.stem)
            yield r(*two(p), CO, p.stem, "316L", S316, "fcc", state=f"oxidised at {ox[1]} C" if ox else "as named", surface=bool(ox))
    elif name == "ti_hydrogen":
        T = {"EXP1": ("Ti grade 2", {"Ti": 100}, "hcp"), "EXP2": TI["Ti64"], "EXP3": TI["TiGd1"], "EXP4": TI["Ti5553"]}
        for p in F(r"XRD/.*\.raw$"):
            a, c, m = T[re.search(r"EXP\d", p.stem)[0]]; milled = "_RM_" in p.stem
            yield r(*rigaku(p), CO, p.stem, a, c, "" if milled else m, state="milled in hydrogen" if milled else "powder as received", surface=milled)
    elif name == "ti_nitride":
        for p in F(r"XRD/.*\.raw$"):
            a, c, m = TI[re.search(r"TiGd1|Ti64|Ti5553", p.stem)[0]]; milled = p.stem.startswith("DC_")
            yield r(*rigaku(p), CO, p.stem, a, c, "" if milled else m, state="milled in nitrogen" if milled else "powder as received", surface=milled)
    elif name == "m300_aged":
        for p in F(r"XRD/.*\.raw$"):       # martensite is in every sample; the austenite left or formed by ageing is in the deposit's Origin files only
            yield r(*rigaku(p), CO, p.stem, "18Ni-300 maraging steel", M300, "bcc", "source", other_phases="austenite (fcc) in some", state=p.stem)
    elif name == "maraging_powder":
        p = F(r"Figure 1\.csv$")[0]
        for j, s in enumerate(["AP powder", "AP", "T4 powder", "T4", "T6 powder", "T6", "T4-T6"], 1):
            yield r(*two(p, (0, j)), CU, s, "maraging steel", M300, "bcc", other_phases="austenite (fcc) possible", state=s)
    elif name == "ti_nb_fe_sn":
        for p in F(r"\.asc$"):
            c = {m[1]: float(m[0]) for m in re.findall(r"(\d+)([A-Z][a-z]?)", p.stem)}; c["Ti"] = 100 - sum(c.values())
            yield r(*rasc(p), MO, p.stem, p.stem, c, "bcc", "source")
    elif name == "ca60_nitrided":
        w = {q["Pattern"]: q for q in csv.DictReader(open(F(r"Table3.*\.csv$")[0], encoding="utf-8-sig"))}
        for p in F(r"01_XRD/.*\.xye$"):
            q = w.get(p.stem.replace("_", " ")); plain = p.stem.startswith("CA-60")
            yield r(*two(p), CU, p.stem, "CA-60 steel", {"Fe": 98.5, "C": .3, "Mn": 1}, "bcc", "source", state="plain" if plain else "plasma nitrided", surface=not plain,
                    other_phases="" if plain else "Fe4N " + str([v for k, v in q.items() if "wt" in k and "Fe3O4" not in k][0]) + " wt %")
    elif name == "duplex_neutron":
        for p in F(r"1_\d\.dat$"):
            yield r(*two(p), 1.46, p.stem, "super duplex stainless steel", {"Fe": 62, "Cr": 25, "Ni": 7, "Mo": 4}, "bcc", "source", probe="neutron", other_phases="austenite (fcc), share not given")   # the deposit names ferrite as the phase it measured; printed duplex steel can hold very little austenite
    elif name == "cu_al_ni":
        for p in F(r"\d+B\.dat$"):
            yield r(*two(p), CU, p.stem, "Cu81.6Al14.4Ni4", {"Cu": 81.6, "Al": 14.4, "Ni": 4}, other_phases="shape-memory martensite, says the deposit")
    elif name == "hea_mn_al":
        for p in F(r"_XRD\.txt$"):
            yield r(*two(p), CO, p.stem, p.stem[:-4], parse(p.stem[:-4].replace("CoCrFeNi", "Co20Cr20Fe20Ni20")), comp_unit="at %")
    elif name == "ta_ti_v_w":
        for p in F(r"\.xy$"):
            yield r(*two(p), CO if "CoK" in p.stem else CU, p.stem, (a := p.stem.split("_")[0].split()[0]), parse(a), "bcc", comp_unit="at %")
    elif name == "fecral_ods":
        for p in F(r"1 XRD/.*\.xy$"):
            yield r(*two(p), CU, p.stem[:12], "FeCrAl with yttria", {"Fe": 80, "Cr": 13, "Al": 5}, "bcc", state="powder" if "powder" in str(p) else "bulk")
    elif name == "ti64_cu":
        for p in F(r"XRD_data/.*\.ASC$"):
            q = {"Cu_powder": ("copper powder", {"Cu": 100}, "fcc"), "Ti6Al4V": TI["Ti64"], "Ti6Al4V_Cu": ("Ti-6Al-4V + Cu", {}, "")}[p.stem]
            yield r(*two(p), CO, p.stem, *q, other_phases="Ti2Cu" if p.stem.endswith("_Cu") else "")
    elif name == "ti834_laser":
        for p in F(r"XRD/.*\.txt$"):
            yield r(*two(p), CU, p.stem, "Timetal 834", {"Ti": 85.1, "Al": 5.8, "Sn": 4, "Zr": 3.5, "Nb": .7, "Mo": .5, "Si": .35}, "hcp", "source", state="laser treated, thin nitrogen-rich surface")
    elif name == "al_cu_mn":
        for p in F(r"X-ray diffraction data/.*\.TXT$"):
            yield r(*two(p), CU, p.stem, "Al-5Cu-0.8Mn", {"Al": 94.2, "Cu": 5, "Mn": .8}, "fcc", "source", other_phases="Al2Cu; Al3Zr where zirconium was added", state="heat treated" if "TO" in p.stem else "as cast")
    elif name == "alsi10mg":
        seen = []
        for n, x, y in pairs(F(r"\.xlsx$")[0], "full scale XRD", 0):
            if not any(np.array_equal(y, q) for q in seen):      # "Naked" and "PAINT" hold the same numbers
                seen.append(y); yield r(x, y, CU, n, "AlSi10Mg", {"Al": 89.7, "Si": 10, "Mg": .3}, "fcc", other_phases="Si")
    elif name == "w_hea":
        for n, x, y in pairs(F(r"XRD\.xlsx$")[0], 0, 0):
            yield r(x, y, CU, n, f"AlFeCoCrNi2.1 + tungsten ({n})", {}, "", other_phases="tungsten")
    elif name == "femnsicu":
        for n, x, y in pairs(F(r"Figure 2 XRD\.xlsx$")[0], 0, 2):
            yield r(x, y, CU, n, "FeMnSiCu", {}, state=n)
    elif name == "al_cu_fe_ce":
        for p in F(r"XRD-.*\.txt$"):
            yield r(*two(p), CU, re.search(r"x___([\d.]+)", p.stem)[1] + " at% Ce", "Al63Cu25Fe12", {"Al": 63, "Cu": 25, "Fe": 12}, "none", "source", comp_unit="at %", other_phases="icosahedral quasicrystal")
    elif name == "feconi_bsibe":
        for p in F(r"\.dat$"):
            yield r(*two(p), CU, p.stem, "FeCoNiB0.7Si0.3Be", parse("FeCoNiB0.7Si0.3Be"), comp_unit="at ratio", state="as cast" if "cast" in p.stem else "melt quenched")
    elif name == "hea_be":
        for p in F(r"\.dat$"):
            yield r(*two(p), CU, p.stem, "CoCrFeNiMnBe", parse("CoCrFeNiMnBe"), "fcc+B2+bcc", "source", comp_unit="at ratio", other_phases="NiBe (B2)", state="as cast" if "cast" in p.stem else "melt quenched, little bcc")
    elif name == "noble_films":
        for p in F(r"^[^/]*_XRD\.csv$"):
            s = p.name[:-8]; d_ = pd.read_csv(p); e = pd.read_csv(p.with_name(s + "_EDX.csv")).set_index("MA")
            for c in d_.columns[1:]:
                if int(c) in e.index:
                    yield r(d_.iloc[:, 0].to_numpy(float), d_[c].to_numpy(float), CU, f"{s} {c}", s, {k: float(v) for k, v in e.loc[int(c)].items()}, comp_unit="at %", state="sputtered film", composition_basis="measured by EDX")
    elif name == "ti64_anodised":
        for p in F(r"XRD/.*\.dat$"):
            yield r(*two(p), CU, p.stem, *TI["Ti64"], state="anodised", surface=True)
    elif name == "aa2024_chips":       # the deposit says AA2024, the files say D16, its Russian counterpart
        for p in F(r"\.uxd$"):
            yield r(*uxd(p), CU, p.stem, "AA2024", {"Al": 93.5, "Cu": 4.4, "Mg": 1.5, "Mn": .6}, "fcc", state=AA2024[p.stem.split("_")[1]])
    elif name == "b319_ce":            # the tube isn't stated: copper, from the aluminium lines
        for p, ce in zip(F(r"Figure 7-[a-d]\.xlsx$"), (0, .1, .3, 1.)):
            q = pd.read_excel(p, header=None).iloc[3:, :2].apply(pd.to_numeric, errors="coerce").dropna().to_numpy(float)
            yield r(*q.T, CU, f"B319 + {ce} % Ce", "B319", {"Al": 90 - ce, "Si": 6, "Cu": 3.5, "Mg": .3} | ({"Ce": ce} if ce else {}), "fcc", state="cast", other_phases="Si and Al2Cu, normal for this alloy")
    elif name == "alcocrfeni_mo":      # structure as in the paper (10.12913/22998624/208491), amounts by EDS (its Table 2)
        d_, e = pd.read_excel(F(r"data_fig_4\.xlsx$")[0]), pd.read_excel(F(r"Table 2\.xlsx$")[0])
        for i, c in enumerate(d_.columns[1:]):
            # Ref+1Mo lacks bcc's strongest line, near 44.6 degrees, so its structure isn't counted. From 2 % Mo on, the lines at 38.4 and 78.2 degrees are those of aluminium metal: probably the holder.
            yield r(d_.iloc[:, 0].to_numpy(float), d_[c].to_numpy(float), CU, c, "AlCoCrFeNi" + (f" + {i} % Mo" if i else ""), {k: float(v) for k, v in e.iloc[i, 1:].items() if v}, "" if i == 1 else "bcc", "" if i == 1 else "source",
                    comp_unit="at %", composition_basis="measured by EDS", state="arc melted", other_phases="" if i < 2 else "aluminium metal, probably the holder; sigma, says the paper" + (", and mu" if i > 3 else ""))
    elif name == "niti_etched":        # grazing incidence at 1 degree. The deposit's text doesn't name the structure: B2 is ours, austenite being the normal form of superelastic NiTi, and the lines fit it
        for p in F(r"\.xrdml$"):
            t = {e.tag.split("}")[1]: e for e in ElementTree.parse(p).getroot().iter()}      # one scan a file
            a = next(e for e in ElementTree.parse(p).getroot().iter() if e.tag.endswith("positions") and e.get("axis") == "2Theta"); y = np.array((t["counts"] if "counts" in t else t["intensities"]).text.split(), float)
            c = p.stem.replace("GIXD_", ""); q = re.match(r"CE_(\d)_(\d+)", c)
            yield r(np.linspace(float(a[0].text), float(a[1].text), len(y)), y, CO, c, "NiTi", {"Ni": 50, "Ti": 50}, "B2", comp_unit="at %", surface=bool(q), state=f"etched, bath {q[1]}, {q[2]} min" if q else "not etched", other_phases="products of etching, not named" if q else "")
    elif name == "cofeni_coating":     # amounts: third area of the deposit's EDX.docx, copper being the plate below
        a = np.array([ln.split()[:2] for ln in F(r"XRD\.dat$")[0].read_text(errors="replace").splitlines() if re.match(r"\s*\d", ln)], float)
        yield r(*a.T, CO, "coating on copper", "CoFeNi", {"Co": 35.4, "Ni": 30.5, "Fe": 25.1, "Cu": 8.9}, "fcc", "source", comp_unit="at %", composition_basis="measured by EDX", state="electrodeposited", other_phases="copper plate (fcc)")

    # Tube not stated for niti_hvaf: copper fits the B2 lines. The labels of the next six were written before the identifier saw a pattern.
    elif name == "niti_hvaf":          # weight shares: Table 2 of the deposit. Its files c and d are taken as samples 3 and 4, in the order of the figure
        for p, i in zip(F(r"Fig\. 2.*\.(dat|txt)$"), (2, 3, 4, 1)):
            m, o = {1: (7.7, 0), 2: (10.57, 0), 3: (15.1, 3.5), 4: (15.8, 3.7)}[i]
            yield r(*two(p), CU, f"coating {i}", "NiTi", {"Ni": 50.2, "Ti": 49.1}, "B2", "source", comp_unit="at %", composition_basis="measured by EDX", lattice_A=3.010 if i < 3 else 3.009, state="sprayed",
                    other_phases=f"{m} wt % martensite (P21/m)" + (f", {o} wt % Ni4Ti3" if o else ""))
    elif name == "cu_mg":              # compounds: none of the simple metal structures
        for p in F(r"\.xy$"):
            f = "Cu2Mg" if "Cu2Mg" in p.stem else "CuMg2"
            yield r(*two(p), CO if f == "Cu2Mg" else CU, p.stem, f, parse(f), "none", "source", comp_unit="at %", state="annealed" if "annealing" in p.stem else "powder", other_phases=f)
    elif name == "ag_ti":              # the source names no phase, so the structure isn't counted
        for p in F(r"XRD.*\.xy$"):
            yield r(*two(p), CU, p.stem, "Ag0.43Ti0.57", {"Ag": 43, "Ti": 57}, comp_unit="at %", state="as synthesised")
    elif name == "pd_os":              # the strongest lines, at 44.2 and 98 degrees, are those of gold: probably the electrode below. Tube not stated: copper fits these lines. Palladium is fcc too, so an answer "fcc" says nothing about the film: not counted
        for p in F(r"XRD_PdOs.*\.xlsx$"):
            q = re.match(r"XRD_PdOs(\d+)_(He?)_(\d)", p.stem); k = pd.read_excel(p).iloc[:, :2].apply(pd.to_numeric, errors="coerce").dropna().to_numpy(float); o = int(q[1]) / 10
            yield r(*k.T, CU, p.stem, "Pd-Os", {"Pd": o, "Os": round(100 - o, 1)}, comp_unit="at %", state=f"electrodeposited, in {'helium' if q[2] == 'He' else 'hydrogen'}", other_phases="gold (fcc), probably the electrode")
    elif name == "cu_porous":          # the silicon wafer gives the strongest line, near 69 degrees
        for p in F(r"_2h\.xy$"):
            yield r(*two(p), CU, p.stem.split("-")[0], "porous copper film", {"Cu": 100}, "fcc", "source", state="sputtered", other_phases="silicon wafer", surface=True)
    elif name == "high_mn_steel":      # the deposit holds the patterns as vector drawings only: x and y were read from the curve, one value for each 0.063 degrees. Cobalt tube: the marked lines fit it
        for k, (n, comp, other) in {"S1": ("21Mn-1.5Si-4Al-Nb-Ti", {"Fe": 73.5, "Mn": 21, "Si": 1.5, "Al": 4}, "ferrite (bcc), marked in the source's figure"), "S2": ("23Mn-1.5Si-1Al-Nb-Ti", {"Fe": 74.5, "Mn": 23, "Si": 1.5, "Al": 1}, "")}.items():
            for p in F(rf"^{k}\.csv$"):
                yield r(*two(p), CO, n, n, comp, "fcc", "source", state="rolled; pattern read from a drawing", other_phases=other)

    elif name == "bainitic_steel":     # 42 to 53 degrees only: one line of the ferrite and two of the austenite. The austenite shares are read off the source's own figure. The sheet gives carbon (0.26 %) and no other element
        for p, v in zip(F(r"sample [A-D]\.raw$"), (15, 12, 10, 8)):
            yield r(*rigaku(p), CU, p.stem, "low-carbon bainitic steel", {}, "bcc", "source", state="austempered", other_phases=f"austenite (fcc), {v} % by the source")
    elif name == "cocrfemnni_coating":  # which sample is which: the labels in the deposit's own figure (xrd.mppz), set beside the curves. 003 and 009 are the ones on copper: 009b shows copper's lines. 003e and 009a are taken as further pieces of 003 and 009; the files don't say so. Structures are ours
        for p in F(r"\.TXT$"):
            if p.stem == "Cu":
                yield r(*two(p), CU, "copper substrate", "copper sheet", {"Cu": 100}, "fcc", state="textured")
            elif p.stem == "Cu+Ni":
                yield r(*two(p), CU, "nickel on copper", "nickel plating", {"Ni": 100}, "fcc", state="electrodeposited")
            elif p.stem == "Fe":       # the file is called Fe only. Its strong lines are austenite's, the weak ones near 44.3 and 81.6 degrees ferrite's or martensite's
                yield r(*two(p), CU, "steel substrate", "steel, grade not given", {}, "fcc", other_phases="ferrite or martensite (bcc)", state="as named")
            else:
                n = p.stem.split()[1]; cu = n[:3] in ("003", "009")
                yield r(*two(p), CU, p.stem, f"CoCrFeMnNi coating on {'copper' if cu else 'steel'}", {}, "fcc", state="co-deposited with nickel; " + ("powder with nickel" if n[:3] in ("003", "017") else "powder without nickel"), other_phases="copper substrate (fcc)" if cu else "weak lines not named")
    elif name == "ss304l_h2":          # 1.4307, equivalent to AISI 304L, says the deposit
        for p in F(r"\.xy$"):
            yield r(*two(p), CU, p.stem.replace("_exported", ""), "304L", {"Fe": 70, "Cr": 18.5, "Ni": 9, "Mn": 1.5}, "fcc", state="wrought, solution annealed" if "Wrought" in p.stem else "printed, solution annealed" if "SA" in p.stem else "as printed")
    elif name == "h13_printed":
        for p in F(r"^XRD"):
            yield r(*two(p), CO, p.stem, "H13 tool steel", {"Fe": 90.5, "Cr": 5.2, "Mo": 1.4, "V": 1, "Si": 1, "C": .4}, "bcc", other_phases="austenite (fcc) possible", state="printed on a plate at " + re.search(r"\d+", p.stem)[0] + " C")
    elif name == "steel_40kh":
        for p in F(r"01_XRD/(\d|Initial)\.TXT$"):
            yield r(*comma(p, (1, 2)), CU, p.stem, "5140", {"Fe": 97.7, "C": .4, "Cr": .95, "Mn": .7, "Si": .25}, "bcc", other_phases="austenite (fcc) possible", state="untreated" if p.stem == "Initial" else f"laser hardened, {p.stem} passes")
    elif name == "martensitic_powder":  # the deposit measures the share of martensite; the grade isn't given
        for p in F(r"^xrd_\d"):
            yield r(*two(p), CU, p.stem.replace("_exported", ""), "martensitic stainless steel", {}, "fcc+bcc", "source", state="powder")
    elif name == "tc6_polished":
        for p in F(r"\.xy$"):
            yield r(*two(p), CU, p.stem, "TC6", {"Ti": 89.2, "Al": 6, "Mo": 2.5, "Cr": 1.5, "Fe": .5, "Si": .3}, "hcp", other_phases="beta titanium (bcc)", state="plasma polished")
    elif name == "ti5553_mo":
        for mo, (x, y) in zip((0, 2.5, 5), beside(pd.read_excel(F(r"5B\.xlsx$")[0], header=None))):
            yield r(x, y, CU, f"Ti-5553 + {mo} Mo", "Ti-5553", {"Ti": 82 - mo, "Al": 5, "V": 5, "Mo": 5 + mo, "Cr": 3}, "bcc", other_phases="alpha titanium (hcp) possible", state="as printed")
    elif name == "ti15mo":             # the intensities are logarithms. Held at 550 C the alloy may hold alpha and omega, so only the solution-treated sample gets a structure
        for p in F(r"^XRD_pattern"):
            x, y = comma(p); s = p.stem[12:]
            yield r(x, 10 ** y, MO, s, "Ti-15Mo", {"Ti": 85, "Mo": 15}, "bcc" if s == "ST" else "", state="solution treated" if s == "ST" else s.replace("_", ", "))
    elif name == "zn_mg":
        for p in F(r"\.xlsx$"):
            for n, s in pd.read_excel(p, sheet_name=None, header=None).items():
                if len(s) > 200:
                    mg, si = ("Mg" in n) * 1, ("Si" in n) * 1
                    yield r(*beside(s)[0], CU, n, "zinc" if not mg else "Zn-1Mg-1Si" if si else "Zn-1Mg", {k: v for k, v in dict(Zn=100 - mg - si, Mg=mg, Si=si).items() if v}, "hcp", state="powder" if "powder" in p.stem else "sintered", other_phases="Mg2Zn11 or Mg2Si possible" if mg else "")
    elif name == "al_cu_li":           # two of the six files are missing from the deposit's list
        what = {"1801202301": "compacted powder", "1801202302": "high-pressure torsion, 2 GPa", "1801202303": "high-pressure torsion, 5 GPa", "1309202404": "friction consolidated"}
        for p in F(r"\.ASC$"):
            yield r(*two(p), CU, p.stem, "Al-4.4Cu-1.6Li", {"Al": 94, "Cu": 4.4, "Li": 1.6}, "fcc", state=what.get(p.stem, "not said"))
    elif name == "al_ti_weld":         # the weld scans look at a joint of two metals: no structure entered
        for p in F(r"\.xy$"):
            al, ti = "1. Al" in str(p), "2. Ti" in str(p)
            q = ("Al-1Mg", {"Al": 99, "Mg": 1}, "fcc") if al else TI["Ti64"] if ti else ("Al-Mg-Si on Ti-6Al-4V", {}, "")
            yield r(*two(p), CU, p.stem.replace("001_exported", ""), *q, state="sheet" if al or ti else "spot weld")
    elif name == "ni_foam":
        for p in F(r"\.xy$"):
            yield r(*two(p), CU, "nickel foam", "Ni", {"Ni": 100}, "fcc", state="foam")
    elif name == "hea_co_free":        # compositions, phases and cells from the paper, arXiv 2504.15652
        for p, f, a in zip(F(r"^XRD"), ("Co25Cr25Fe25Ni25", "Co20Cr20Fe20Mn20Ni20", "V10Co10Cr15Fe35Mn5Ni25", "V10Cr20Fe30Mn10Ni30"), (3.576, 3.596, 3.606, 3.613)):
            yield r(*two(p), CU, "HEA_" + p.stem[-1], f, parse(f), "fcc", "source", comp_unit="at %", lattice_A=a, other_phases="a little bcc" if a == 3.613 else "")
    elif name == "hea_eutectic_mn":
        for p in F(r"\.txt$"):
            t = p.stem.split("-")[-1]
            yield r(*two(p), CU, p.stem, "Al0.75Mn0.25CoCrFeNi", parse("Al0.75Mn0.25CoCrFeNi"), "fcc+B2", comp_unit="at ratio", state="as printed" if t == "0" else f"annealed at {t} C")
    elif name == "heaf_b2":            # structures and cells from the deposit's own table; the cell is that of the main phase
        for p in F(r"\.raw$"):
            q = {"_-600c5m": ("bcc+fcc", 2.8640), "_800c5m": ("bcc+fcc", 2.8640), "_1000C5m": ("bcc+fcc", 2.8616), "ign": ("B2", 2.8798)}
            m, a = next((v for k, v in q.items() if k in p.stem), ("", None))
            yield r(*raw4(p), CU, p.stem[9:-3], "AlCoCrFeNi", parse("AlCoCrFeNi"), m, "source", comp_unit="at ratio", state="film", **(dict(lattice_A=a) if a else {}))
    elif name == "al_mo_nb_ti_zr":
        for p in F(r"\.asc$"):
            yield r(*rasc(p), MO, p.stem, "Al-Mo-Nb-Ti-Zr", {}, "bcc", "source", state="quenched", other_phases="Al-Zr compounds in some")
    elif name in ("cr_nb_ti_zr", "cr_nb_ti_zr_2"):      # bcc and cubic Laves phase, says the paper of the first set (10.3390/ma18153653)
        one = name == "cr_nb_ti_zr"
        for part, (x, y) in zip(("bottom", "middle", "top"), beside(pd.read_csv(F(r"\.csv$")[0], header=None, skiprows=2))):
            yield r(x, y if one else 10 ** y, CU if one else MO, part, "Cr-Nb-Ti-Zr", {}, "bcc", "source", state="as printed", other_phases="cubic Laves phase Cr2Zr", **(dict(lattice_A=3.381) if one else {}))
    elif name == "al_heat_resistant":
        d_ = pd.read_excel(F(r"\.xlsx$")[0], sheet_name="Fig. 1e", header=None)
        yield r(*beside(d_)[0], CU, "Fig. 1e", "heat-resistant aluminium alloy", {}, "fcc", state="as printed")


def corpus_rows():
    """Metals that version 3 of the corpus already has: elements measured in chemistry papers, and opXRD's metal films with their published cells."""
    import pyarrow.parquet as pq
    struct = dict(Cu="fcc", Ag="fcc", Au="fcc", Pt="fcc", Pd="fcc", Rh="fcc", Ni="fcc", Ir="fcc", Al="fcc", Ru="hcp", Ti="hcp")
    for f in sorted((ROOT / "corpus").glob("*.parquet")):
        if not re.match(r"pmc_|opxrd", f.name):
            continue
        t = pq.read_table(f, columns=["material_raw", "sample_id", "conditions", "simulated_flag", "measurement_type", "axis", "values", "licence_id", "paper"]).to_pylist()
        for q in t:
            if q["measurement_type"] != "xrd" or q["simulated_flag"]:
                continue
            m, c = str(q["material_raw"]), json.loads(q["conditions"] or "{}")
            k = dict(x=np.asarray(q["axis"], float), y=np.asarray(q["values"], float), wavelength_A=c.get("wavelength_A") or CU, sample=q["sample_id"], licence_id=q["licence_id"], url=str(q["paper"] or ""))
            if m in struct:
                yield dict(source_id=f.stem, alloy=m, composition={m: 100}, matrix=struct[m], matrix_basis="alloy", state="as in the paper, may be nanoparticles", **k)
            elif "USC-" in q["sample_id"] and (g := re.match(r"cell \(([\d.]+), ([\d.]+), ([\d.]+), 90\.0, 90\.0, 90\.0\)( \+ Al)?$", m)) and g[1] == g[2] == g[3]:
                yield dict(source_id="opxrd_usc", alloy="metal film, composition not given", composition={}, matrix="fcc", matrix_basis="source", lattice_A=round(float(g[1]), 4), other_phases="Al (fcc)" if g[4] else "", state="film", **k)


def xps_rows():
    """(source, alloy, sample, region, binding energy, counts, state)"""
    d = RAW / "metals_xps_316l"
    for p in sorted(d.rglob("*.txt")):
        v = [ln.split("\t") for ln in p.read_text(errors="replace").splitlines()]
        a = np.array([[float(q[3]), float(q[4])] for q in v if len(q) >= 5 and re.match(r"\d", q[0])])
        if len(a) > 20:
            code, region = p.stem.split(" ", 1)
            yield "xps_316l", "316L", f"{p.parent.name} {code}", region, *a.T, {"01": "polished", "02": "laser textured in air", "03": "laser textured in argon"}[p.relative_to(d / "02 Surface chemistry").parts[0][:2]]
    for p in sorted((RAW / "metals_xps_in718").rglob("xps_S*_spectra.csv")):
        a = pd.read_csv(p, skiprows=16, header=None).apply(pd.to_numeric, errors="coerce")
        for j in range(0, 20, 2):
            q = a[[j, j + 1]].dropna().to_numpy()
            yield "xps_in718", "Inconel 718", p.stem[4:6], "Survey" if j == 0 else f"{q[:, 0].min():.0f}-{q[:, 0].max():.0f} eV", *q.T, "powder, fresh" if "S0" in p.stem else "powder, used seven times"
    yield from third.xps(RAW)
    for s, x in pd.read_excel(next((RAW / "metals_xps_ti").rglob("Ti_TNTZ.xlsx")), sheet_name=None, header=None).items():
        n = x.apply(pd.to_numeric, errors="coerce"); seen = set()
        for j in range(x.shape[1] - 1):               # an axis column goes down in even steps of 0.1 eV; the counts are the next full column
            v = n[j].dropna().to_numpy()
            if len(v) > 100 and np.allclose(np.diff(v[-100:]), -.1, atol=.005):
                k = next((c for c in range(j + 1, min(j + 4, x.shape[1])) if n[c].dropna().shape[0] > 100 and n[c].max() > 1000 and not np.allclose(np.diff(n[c].dropna().to_numpy()[-100:]), -.1, atol=.005)), None)
                if k is not None and round(v[-1]) not in seen:          # a second axis column is the same scan after charge correction
                    seen.add(round(v[-1])); q = n[[j, k]].dropna().to_numpy(); q = q[-len(v):]
                    yield "xps_ti", {"TNT": "Ti-Nb-Ta-Zr", "TiG": "Ti grade 2", "Ti ": "Ti grade 2" if "Grade" in s else "Ti 99.99 %"}[s[:3]], s, f"{q[:, 0].min():.0f}-{q[:, 0].max():.0f} eV", *q.T, "sheet " + s


def build_xps():
    out = []
    for s, alloy, sample, region, x, y, state in xps_rows():
        j = json.loads((RAW / f"metals_{s}/_record.json").read_text())["metadata"]
        out.append(dict(record_id=f"metals-{s}-{sample}-{region}", source_id=s, technique="XPS", alloy=alloy, sample=sample, region=region, state=state, x_unit="binding energy, eV", x=np.asarray(x, float), y=np.asarray(y, float), measured=True,
                        licence_id=j["license"]["id"], url=third.url(s) if s in third.THIRD else f"https://zenodo.org/records/{XPS[s][0]}", authors="; ".join(dict.fromkeys(c["name"].strip() for c in j["creators"] if c["name"].strip()))))
    d = pd.DataFrame(out); assert d.record_id.is_unique, d.record_id[d.record_id.duplicated()].tolist()[:4]
    d.to_parquet(DEST / "xps.parquet", index=False); print("xps", d.groupby(["source_id", "alloy"]).size().to_dict())


def libs_coupons():
    """Averaged laser-spark spectra of nine steel coupons and 18 emeralds (Mendeley m93gd27cdj, CC BY-NC 3.0: training only) -> corpus/metals/libs.parquet, in the columns of the other emission spectra.
    The deposit gives makers as numbers and no steel grade. Its treatments H900 and H1150 are those of precipitation-hardening stainless steels, and copper, chromium and nickel lines show: our reading, not the source's."""
    p = RAW / "metals_libs_coupons/Quantagenetics paper data.xlsx"; out = []
    s = pd.read_excel(p, sheet_name="LIBS Spectra Steel Coupons", header=None); a = s.iloc[3:, :10].apply(pd.to_numeric, errors="coerce").to_numpy(float)
    for c in range(1, 10):
        maker, heat = s.iat[0, c], s.iat[2, c]; n = f"maker {maker}, {'untreated' if heat == 'None' or heat != heat else heat}"
        out.append(dict(material="stainless steel, grade not stated", material_label="", material_family="metal", formula="", sample=n, specimen=n, notes="Steel type inferred by us from the treatments and the lines; the deposit names no grade.", x=a[:, 0], y=a[:, c]))
    s = pd.read_excel(p, sheet_name="LIBS Spectra Colombian Emeralds", header=None); a = s.iloc[3:, :19].apply(pd.to_numeric, errors="coerce").to_numpy(float); a = a[np.isfinite(a[:, 0])]
    for c in range(1, 19):
        n = f"mine {s.iat[0, c]}, {s.iat[1, c]}"
        out.append(dict(material="beryl", material_label="other crystalline", material_family="mineral", formula="Be3Al2Si6O18", sample=n, specimen=n, notes="Emerald, Colombia.", x=a[:, 0], y=a[:, c]))
    d = pd.DataFrame(out); d.insert(0, "record_id", [f"libs_coupons-{i:05d}" for i in range(len(d))])
    d = d.assign(source_id="libs_coupons", technique="Atomic emission, LIBS", composition="", laboratory="McMillan", conditions="average of several shots, numbers not given", instrument="", authors="McMillan, Nancy", publication="10.1016/j.sab.2018.04.010",
                 licence_id="cc-by-nc-3.0", url="https://doi.org/10.17632/m93gd27cdj.1", public_ok=False, measured=True, x_unit="nm", y_unit="intensity, scale not given")
    assert all(np.isfinite(q.x).all() and np.isfinite(q.y).all() and (np.diff(q.x) > 0).all() for q in d.itertuples())
    d.to_parquet(DEST / "libs.parquet", index=False); print("libs", d.groupby("material").size().to_dict())


def build(add=False):
    """add=True keeps the rows already in xrd.parquet and reads in only the sources of agents/metals_third.py: enough where the other raw files and the corpus aren't at hand."""
    out = []
    for name, url in [(k, f"https://zenodo.org/records/{v[0]}") for k, v in (SOURCES | MORE).items()] + [(k, f"https://doi.org/10.6084/m9.figshare.{v[0]}") for k, v in FIGSHARE.items()] + [(k, v[0]) for k, v in HAND.items()] + [(k, third.url(k)) for k in third.THIRD]:
        if add and name not in third.THIRD:
            continue
        j = json.loads((RAW / f"metals_{name}/_record.json").read_text())["metadata"]
        got = list(rows(name))
        for q in got:
            out.append(dict(source_id=name, licence_id=j["license"]["id"], url=url, authors="; ".join(dict.fromkeys(c["name"].strip() for c in j["creators"] if c["name"].strip())),
                            laboratory=next((c["affiliation"] for c in j["creators"] if c.get("affiliation")), "")) | q)
        print(f"{name:18s} {len(got):5d}", flush=True)
    if not add:
        c = list(corpus_rows()); print("corpus", len(c)); out += c
    for n, q in enumerate(out):
        x, y = np.asarray(q["x"], float), np.asarray(q["y"], float); o = np.argsort(x, kind="stable"); x, y = x[o], y[o]
        x, i = np.unique(x, return_index=True); q["x"], q["y"] = x, y[i]
        comp = q.get("composition") or {}
        q.update(record_id=f"metals-{q['source_id']}-{q['sample']}", composition=json.dumps(comp), base=max(comp, key=comp.get) if comp else "", comp_unit=q.get("comp_unit") or ("wt %" if comp else ""),
                 composition_basis=q.get("composition_basis") or ("nominal" if comp else ""), probe=q.get("probe") or "X-ray", surface=bool(q.get("surface")), measured=True, technique="Diffraction")
    d = pd.DataFrame(out)
    if add:
        old = pd.read_parquet(DEST / "xrd.parquet"); d = pd.concat([old[~old.source_id.isin(third.THIRD)], d], ignore_index=True)
    for c in ("matrix", "matrix_basis", "other_phases", "state", "laboratory", "authors"):
        d[c] = d[c].fillna("")
    assert d.record_id.is_unique, d.record_id[d.record_id.duplicated()].tolist()[:5]
    DEST.mkdir(parents=True, exist_ok=True); d.to_parquet(DEST / "xrd.parquet", index=False)
    s = d.groupby("source_id", sort=False).agg(patterns=("sample", "size"), alloys=("alloy", "nunique"), base=("base", lambda v: " ".join(sorted(set(v) - {""}))), matrix=("matrix", lambda v: " ".join(sorted(set(v) - {""}))), licence=("licence_id", "first"), url=("url", "first"), laboratory=("laboratory", "first"))
    s.to_csv(DEST / "census.csv")
    return d


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "both"
    if a in ("both", "fetch"):
        fetch(); fetch_more(); third.fetch(RAW)
    if a == "add":
        build(add=True)
    if a in ("both", "build"):
        build(); build_xps(); libs_coupons()
