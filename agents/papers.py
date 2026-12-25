"""Curves from the supplementary files of open-access papers on PubMed Central.

data/papers/papers.csv has one row per paper: licence, files, and what the paper's text says about its instruments.
data/papers/curves.csv has one row per curve: file, sheet, columns, and what was measured. Both were read by hand from the files and
figure captions; a curve whose material could not be told was left out. Each paper is a source of its own ("pmc_<number>").
"""
import csv, functools, io, json, zipfile
import numpy as np
from python_calamine import CalamineWorkbook
from .harvest import RAW, ROOT, adapter, num
from .literature import runs
from .registry import SOURCES

TABLES = ROOT / "data/papers"
PAPERS = {r["paper"]: r for r in csv.DictReader(open(TABLES / "papers.csv"))}
CURVES = {}
for r in csv.DictReader(open(TABLES / "curves.csv")):
    CURVES.setdefault(r["paper"], []).append(r)


@functools.lru_cache(4)
def rows(path, member, sheet):
    data = zipfile.ZipFile(path).read(member) if member else path.read_bytes()
    return CalamineWorkbook.from_filelike(io.BytesIO(data)).get_sheet_by_name(sheet).to_python(skip_empty_area=False)


def column(sheet, first, j):
    return np.array([num(r[j]) if j < len(r) else np.nan for r in sheet[first:]], float)


def percent(y, header):
    """Mass as a percentage of the starting mass."""
    top = np.nanmax(y)
    return y * 100 if top <= 1.2 else y if 90 < top < 115 and " mg" not in header else y / y[np.flatnonzero(np.isfinite(y))[0]] * 100


SAYS_ABSORBANCE_BUT_DIPS = {"10.3389/fchem.2021.740191"}  # the column is headed absorbance, but every band points down from a flat top


def ir_kind(header, x, y, doi):
    """What the file calls the signal. If it only says "intensity": 1900-2200 cm-1 is free of bands in these materials, so a level there near the
    top of the curve means transmittance."""
    if doi in SAYS_ABSORBANCE_BUT_DIPS:
        return "transmittance"
    h, quiet = header.lower(), y[(x > 1900) & (x < 2200) & np.isfinite(y)]
    mid = np.median(quiet) if len(quiet) else np.nanmedian(y)
    down = "transm" in h or "%t" in h or ("absorb" not in h and np.nanmax(y) - mid < mid - np.nanmin(y))
    return "absorbance" if not down else "transmittance %" if mid > 5 else "transmittance"


def conditions(method, p):
    m = json.loads(p["methods"]).get(method, {})
    c = {k: m[k] for k in ("mode", "laser_nm", "radiation", "wavelength_A") if k in m}
    if method in ("dsc", "tga"):
        c["atmosphere"] = m.get("gas")
    if p["solvents_named"]:
        c["solvents_named_in_paper"] = p["solvents_named"].split("|")
    return m, c


def build(s):
    p = PAPERS[s.s["paper_id"]]
    for r in CURVES[p["paper"]]:
        sheet = rows(RAW / s.sid / r["file"], r["member"], r["sheet"])
        first = int(r["first_row"])
        x, y = column(sheet, first, int(r["x_col"])), column(sheet, first, int(r["y_col"]))
        gap = np.flatnonzero(~np.isfinite(x))  # another table may follow further down
        if len(gap) and gap[0] > 50:
            x, y = x[:gap[0]], y[:gap[0]]
        m, cond = conditions(r["method"], p)
        if r["kelvin"]:
            x = x - 273.15
        name = r["material"] if r["series"].lower() in r["material"].lower() else f"{r['material']} [{r['series']}]"
        k = dict(instrument=f"{m.get('instrument') or 'not stated'} ({p['doi']})", sample=f"{r['material']} | {r['series'] or r['sheet']}", label=r["material"], cond=cond,
                 raw_file="::".join(filter(None, [r["file"], r["member"], r["sheet"]])) + f"#col{r['y_col']}",
                 mix=r["mixture"] or None, comp=json.loads(r["components"]) if r["components"] else None, basis=r["label_basis"], family=r["family"] or None,
                 **{a: r[b] or None for a, b in (("phase", "phase"), ("form", "form"), ("solvent", "solvent"), ("prep", "preparation"))},
                 temp=float(r["temperature_C"]) if r["temperature_C"] else None)
        if r["method"] == "ir":
            s.ir(name, x, y, ir_kind(r["header"], x, y, p["doi"]), **k)
        elif r["method"] == "raman":
            s.raman(name, x, y, **k)
        elif r["method"] == "xrd":
            s.add(name, "xrd", x, y, unit="deg 2theta", kind="intensity", **k)
        elif r["method"] == "tga":
            if m.get("rate"):
                cond["heating_rate_K_min"] = m["rate"]
            s.tga(name, x, percent(y, r["header"]), **k)
        else:
            raw_file = k.pop("raw_file")
            runs(s, name, x, y, rate=m.get("rate"), raw_file=raw_file, **k)


for _sid, _s in SOURCES.items():
    if _s["kind"] == "pmc":
        adapter(_sid)(build)
