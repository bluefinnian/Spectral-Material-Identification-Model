"""Sources collected for version 6. RepOD refuses scripts, so the project owner downloads these sets in a browser; DOI 10.18150/<name of the zip>.

Importing this module adds the sources to the registry and their readers to the harvester.
"""
import io, re, subprocess, tempfile, zipfile
import numpy as np
import pandas as pd

from .harvest import adapter, files, members
from .literature import sheets
from .registry import SOURCES
from .version4 import exo, pairs

OWNER = "no licence in the files; the project owner read the pages and reports CC BY 4.0 or CC0 1.0 for this group of sets (the stricter one is recorded)"
SOURCES.update({
    "hdpe_tire_carbon": dict(kind="table", licence_id="CC-BY-4.0", url="https://doi.org/10.18150/V0RYZL", status="cleared", quote="Creative Commons Attribution (CC BY)", state=dict(form="moulded part")),
    "pp_ps_hpt": dict(kind="table", licence_id="CC-BY-4.0", url="https://doi.org/10.18150/PU2SMX", status="cleared", paper="10.1021/acsmacrolett.4c00601",
                      quote="no licence in the files; the project owner read the page: CC BY 4.0"),
    "pbat_lignin": dict(kind="table", licence_id="CC-BY-4.0", url="https://doi.org/10.18150/SE1VBI", status="cleared", quote=OWNER),
    "pla_biopa": dict(kind="table", licence_id="CC-BY-4.0", url="https://doi.org/10.18150/UGIU0J", status="cleared", paper="10.3390/polym16172413", quote=OWNER),
    "recycled_blends": dict(kind="table", licence_id="CC-BY-4.0", url="https://doi.org/10.18150/KFCEFQ", status="cleared", paper="10.1021/acssuschemeng.4c04557", quote=OWNER),
    "sponge_silica": dict(kind="table", licence_id="CC-BY-4.0", url="https://doi.org/10.18150/OHXJXK", status="cleared", quote=OWNER),
    "ldpe_modifiers": dict(kind="table", licence_id="CC0-1.0", url="https://doi.org/10.18150/JDUM3G", status="cleared", paper="10.3390/molecules29204950", quote="Licenses/restrictions placed on the data: CC0 - Creative Commons Zero 1.0"),
})
CARBON = {"G": "graphite nanoplatelets", "EG": "expandable graphite", "SH": "shungite"}


def ta_q(b):
    """(header, one column per signal) of a TA Instruments Q-series file: UTF-16 text, then rows of 32-bit floats."""
    end = b.index("OrgMethod".encode("utf-16-le"))
    end = b.index("\r\n".encode("utf-16-le"), end) + 4
    head = b[:end].decode("utf-16")
    n = int(re.search(r"Nsig (\d+)", head)[1])
    size = float(re.search(r"Size\s+([\d.]+)\s*mg", head)[1])
    for k in range(0, 400):  # the rows start after a short binary mark
        a = np.frombuffer(b[end + k:len(b) - (len(b) - end - k) % (4 * n)], "<f4").reshape(-1, n)
        w = a[:50]
        if np.isfinite(w).all() and (abs(w[:, 0]) < 5).all() and (np.diff(w[:, 0]) >= 0).all() and ((w[:, 1] > 10) & (w[:, 1] < 60)).all() and (abs(w[:, 2] / size - 1) < .1).all():
            good = np.isfinite(a).all(1) & (a[:, 1] > 0) & (a[:, 1] < 1100) & (a[:, 2] > -1) & (a[:, 2] < 2 * size)
            return head, a[good]
    raise ValueError("no rows of numbers found")


def mix_of(name):
    """rHDPE with 10 % tyre rubber is the matrix; the carbon share is of the whole."""
    m = re.match(r"(\d+)_(E?G|Sh)$", name, re.I)
    c = float(m[1]) if m else 0
    comp = {"HDPE": 90 * (100 - c) / 100, "tyre rubber": 10 * (100 - c) / 100} | ({CARBON[m[2].upper()]: c} if m else {})
    return dict(raw="recycled HDPE with tyre rubber" + (f" and {c:g} % {CARBON[m[2].upper()]}" if m else ""), comp=comp, mix="filled_polymer" if m else "polymer_blend")


@adapter("hdpe_tire_carbon")
def _(s):
    f = files(s.sid, r"zip$")[0]
    outer = zipfile.ZipFile(f)
    for part in ("DSC.zip", "TGA.zip"):
        inner = zipfile.ZipFile(io.BytesIO(outer.read(part)))
        for n in inner.namelist():
            base = n.split("/")[-1].rsplit(".", 1)[0]
            if not base or n.endswith("/"):
                continue
            w = mix_of(base)
            raw, k = w.pop("raw"), dict(sample=base, raw_file=f"{f.name}::{part}::{n}")
            if part == "DSC.zip":
                for sh, d in sheets(io.BytesIO(inner.read(n))).items():
                    if "Ramp" not in sh:
                        continue
                    T, y = pairs(d, 3, 1)
                    seg = "heating" if T[-1] > T[0] else "cooling"
                    s.dsc(raw, T, y, instrument="TA Instruments Discovery DSC 25P (HDPE/tyre rubber study)", cond=dict(segment=seg, read_from_heat=2 if seg == "heating" else None, exotherm_direction=exo(T, y, seg, lo=60, hi=160),
                          atmosphere="nitrogen", **{f"{seg}_rate_K_min": 5.0}), **{**k, "raw_file": k["raw_file"] + "#" + sh}, **w)
            else:
                head, a = ta_q(inner.read(n))
                s.tga(raw, a[:, 1], a[:, 2] / a[:20, 2].mean() * 100, instrument="TA Instruments TGA Q500 (HDPE/tyre rubber study)",
                      cond=dict(heating_rate_K_min=10.0, atmosphere="nitrogen", sample_mass_mg=float(re.search(r"Size\s+([\d.]+)", head)[1])), **k, **w)


@adapter("pp_ps_hpt")
def _(s):
    """The files are numbered; which one is the blend before and which after high-pressure torsion is not written in them."""
    f = files(s.sid, r"zip$")[0]
    k = dict(comp={"PP": 50.0, "PS": 50.0}, mix="polymer_blend", prep="melt mixed; before or after high-pressure torsion, not said in the file")
    for n, b in members(f, r"(TGA_2|WAXS_\d)\.xlsx$"):  # TG_4 holds the numbers of TGA_2 moved by 5 degrees; TGA_1 and TGA_3 are derivatives
        x, y = pairs(next(iter(sheets(io.BytesIO(b)).values())), 1)
        k2 = dict(sample=n[:-5], raw_file=f"{f.name}::{n}", **k)
        if n.startswith("WAXS"):
            s.add("PP/PS 50/50", "xrd", x, y, unit="deg 2theta", kind="intensity", instrument="Malvern Panalytical Aeris (PP/PS solid state mixing study)", cond=dict(wavelength_assumed="Cu K-alpha"), **k2)
        else:
            s.tga("PP/PS 50/50", x, y, instrument="Rigaku Thermo plus TG 8120 (PP/PS solid state mixing study)", cond=dict(heating_rate_K_min=10.0, atmosphere="nitrogen"), **k2)


def table1(b):
    """The first sheet of a workbook as two numeric rows; header rows drop out."""
    return pairs(next(iter(sheets(io.BytesIO(b)).values())), 0)


def pbat_files():
    f = files("pbat_lignin", r"zip$")[0]
    with tempfile.NamedTemporaryFile(suffix=".7z") as tmp:  # a 7z file has to be read from disk
        tmp.write(zipfile.ZipFile(f).read("New Results.7z"))
        tmp.flush()
        names = subprocess.run(["bsdtar", "-tf", tmp.name], capture_output=True, check=True, text=True).stdout.splitlines()
        for n in names:
            if re.search(r"/(DSC|TGA|WAXS|DMTA)[^/]*xlsx$", n):
                share = re.search(r"([\d.,]+)\s*%", n)
                b = subprocess.run(["bsdtar", "-xOf", tmp.name, n], capture_output=True, check=True).stdout
                yield f"{f.name}::New Results.7z::{n}", n.split("/")[-1][:-5], float(share[1].replace(",", ".")) if share else 0.0, table1(b)


@adapter("pbat_lignin")
def _(s):
    for raw_file, name, c, (x, y) in pbat_files():
        what = {"WAXS LNP": "lignin nanoparticles", "WAXS LP": "lignin powder"}.get(name) or ("PBAT" + (f" with {c:g} % lignin nanoparticles" if c else ""))
        k = dict(sample=name.split(" ", 1)[1], raw_file=raw_file)
        if c:
            k |= dict(comp={"PBAT": 100 - c, "lignin": c}, mix="filled_polymer")
        if name == "DSC PBAT":  # its "temperature" runs from 66 to 97 while the six others run from -97 to 157: not a temperature axis
            continue
        if name.startswith("DSC"):
            s.dsc(what, x, y, instrument="TA Instruments DSC Q20 (PBAT/lignin study)", cond=dict(segment="heating", exotherm_direction="up", note="curves are moved apart vertically"), **k)
        elif name.startswith("TGA"):
            s.tga(what, x, y, instrument="Rigaku Thermo plus TG 8120 (PBAT/lignin study)", cond=dict(heating_rate_K_min=10.0, atmosphere="nitrogen"), **k)
        elif name.startswith("WAXS"):
            s.add(what, "xrd", x, y, unit="deg 2theta", kind="intensity", instrument="Malvern Panalytical Aeris (PBAT/lignin study)", cond=dict(wavelength_assumed="Cu K-alpha"), **k)


@adapter("pla_biopa")
def _(s):
    """Five numbered DSC files and five samples in the paper; no file says which is which. DSC_1 has no second melting peak and is probably the plain PLA."""
    f = files(s.sid, r"zip$")[0]
    for n, b in members(f, r"^DSC_\d\.xlsx$"):
        T, y = table1(b)
        s.dsc("PLA, plain or with 5 % bio-polyamide (0 to 4 % Joncryl)", T, y, label="PLA", instrument="TA Instruments DSC Q20 (PLA/bio-polyamide study)", sample=n[:-5], raw_file=f"{f.name}::{n}",
              cond=dict(segment="heating", heating_rate_K_min=10.0, exotherm_direction="up", note="curves are moved apart vertically"), prep="melt blended, compression moulded or drawn; file is numbered, sample not named")


# The files are only numbered. Each pair was matched to figures 2a and 3 of the paper by its temperature range, peaks and vertical position:
# (after high-pressure torsion, before). DSC_11, which should be PP/PS after torsion, holds a chromatogram.
HPT_PAIRS = {("ABS", "PET"): (1, 2), ("HDPE", "PS"): (3, 4), ("PET", "PBT"): (5, 6), ("PLA", "PBT"): (7, 10), ("PLA", "PET"): (9, 8), ("PP", "PS"): (None, 12), ("rHDPE", "rPS"): (13, 14), ("rPP", "rPS"): (15, 16)}


@adapter("recycled_blends")
def _(s):
    f = files(s.sid, r"zip$")[0]
    data = {int(re.search(r"\d+", n)[0]): (n, b) for n, b in members(f, r"^DSC_\d+\.xlsx$")}
    for (a, b), pair in HPT_PAIRS.items():
        for i, how in zip(pair, ("mixed as a solid by high-pressure torsion", "3D-printed layers, not mixed further")):
            if not i:
                continue
            n, raw = data[i]
            old = a.startswith("r")
            note = "the paper uses a PET and a glycol-modified PET and calls both PET" if "PET" in (a, b) else None
            s.dsc(f"{a}/{b} 50/50", *table1(raw), comp={a.removeprefix("r"): 50.0, b.removeprefix("r"): 50.0}, mix="polymer_blend", instrument="TA Instruments DSC Q20 (solid phase mixing study)", sample=f"{a}/{b} {'after' if i == pair[0] else 'before'} torsion",
                  raw_file=f"{f.name}::{n}", prep=("each plastic recycled 5 times; " if old else "") + how, cond=dict(segment="heating", read_from_heat=2, heating_rate_K_min=10.0, atmosphere="nitrogen", exotherm_direction="up", note=note))


LDPE_ADD = {"tetra": "tetracosane", "pwax": "paraffin wax", "poil": "paraffin oil"}


def ldpe_files(pat):
    """(raw file, file name, what the readme says it is, additive, wt %, x, y)"""
    f = files("ldpe_modifiers", r"zip$")[0]
    outer = zipfile.ZipFile(f)
    says = dict(re.findall(r"^(\w+_\d+) - .* (?:for|of) (.+?)\s*$", outer.read("Readme.txt").decode("utf-8-sig"), re.M))
    part = next(n for n in outer.namelist() if n.endswith(".zip"))
    inner = zipfile.ZipFile(io.BytesIO(outer.read(part)))
    for n in sorted(inner.namelist()):
        base = n.split("/")[-1][:-5]
        if n.endswith(".xlsx") and re.match(pat, base):
            m = re.search(r"LDPE/(tetra|pwax|poil)([\d.]+)", says[base])
            yield f"{f.name}::{part}::{n}", base, says[base].replace("pure ", ""), m and LDPE_ADD[m[1]], float(m[2]) if m else 0.0, *table1(inner.read(n))


def ldpe_what(says, add, c):
    if not add:
        return says.replace("LDPE after extraction", "LDPE"), {}
    if "after extraction" in says:
        return "LDPE", {}
    return f"LDPE with {c:g} % {add}", dict(comp={"LDPE": 100 - c, add: c}, mix="filled_polymer")


@adapter("ldpe_modifiers")
def _(s):
    for raw_file, base, says, add, c, x, y in ldpe_files(r"DSC|TGA|FTIR|WAXS"):
        what, k = ldpe_what(says, add, c)
        k |= dict(sample=says, raw_file=raw_file, prep=f"held {c:g} % {add} before it was extracted" if add and what == "LDPE" else "after extraction" if "extraction" in says else None)
        if base.startswith("DSC"):
            s.dsc(what, x, y, kind="heat flow a.u.", instrument="TA Instruments DSC Q20 (LDPE barrier study)", cond=dict(segment="heating", exotherm_direction="up", note="curves are moved apart vertically"), **k)
        elif base == "TGA_7":  # 2.0 % wax: the same numbers as TGA_6, 1.2 % wax
            continue
        elif base.startswith("TGA"):
            s.tga(what, x, y, instrument="TA Instruments Hi-Res TGA 2950 (LDPE barrier study)", **k)
        elif base.startswith("FTIR"):  # the header says nm-1; the numbers are cm-1
            s.ir(what, x, y, instrument="Thermo Nicolet 6700 ATR (LDPE barrier study)", cond=dict(mode="ATR"), **k)
        else:
            s.add(what, "xrd", x, y, unit="deg 2theta", kind="intensity", instrument="DRON diffractometer, Cu source (LDPE barrier study)", cond=dict(wavelength_nm=0.154), **k)


def silica(c):
    """Material and phase of the spicules after heating to c degrees; the phase is read from the deposit's own diffraction patterns."""
    return ("cristobalite", "alpha-cristobalite") if c >= 1000 else ("biogenic silica (sponge spicules)", "amorphous")


def shows_cristobalite(x, y):
    """Whether the band near 230 or 414 cm-1 stands more than three times above the noise beside it."""
    for c in (230, 414):
        near = abs(x - c) < 40
        side = near & (abs(x - c) > 18)
        if side.sum() < 10:
            return False
        r = y - np.polyval(np.polyfit(x[side], y[side], 1), x)
        if r[abs(x - c) < 9].max() > 3 * r[side].std():
            return True
    return False


@adapter("sponge_silica")
def _(s):
    f = files(s.sid, r"zip$")[0]
    outer = zipfile.ZipFile(f)

    def put(add, name, x, y, raw_file, **k):
        m = re.search(r"(\d{3,4})", re.sub(r"^MK \d+ ", "", name))
        if re.search("cr[iy]stobalite", name, re.I):
            what, phase, prep = "cristobalite", "alpha-cristobalite", "reference material"
        elif re.search("quartz", name, re.I):
            what, phase, prep = "quartz", "alpha-quartz", "reference material"
        else:
            c = int(m[1]) if m else 0
            (what, phase), prep = silica(c), f"freshwater sponge spicules, heated to {c} C" if c else "freshwater sponge spicules, not heated"
        if part == "Raman.zip" and phase == "alpha-cristobalite" and not shows_cristobalite(x, y):
            k["basis"] = "doubtful"  # kept, but not usable: luminescence hides the bands, or the window starts above them
        add(what, x, y, sample=name, raw_file=raw_file, phase=phase, prep=prep, family="crystalline" if phase != "amorphous" else None, **k)

    for part in ("FTIR.zip", "Raman.zip", "XRD.zip"):
        seen = set()
        for i in (inner := zipfile.ZipFile(io.BytesIO(outer.read(part)))).infolist():
            n, base = i.filename, i.filename.split("/")[-1].rsplit(".", 1)[0]
            if i.is_dir() or "readme" in n.lower():
                continue
            text, where = inner.read(n).decode("utf-8-sig"), f"{f.name}::{part}::{n}"
            if part == "FTIR.zip":
                a = np.array([[float(v) for v in r.split(";")] for r in text.replace(",", ".").split()])[1:]  # the first row is a zero
                put(s.ir, base, *a.T, where, kind="transmittance %", instrument="FTIR (sponge silica study)")
            elif part == "Raman.zip":
                a = np.loadtxt(io.StringIO(text))
                for j in range(1, a.shape[1]):
                    folder = n.split("/")[-2]
                    put(s.raman, (folder if folder != "raw" else base) + f" / {base} / {j}", a[:, 0], a[:, j], where + f"#{j}", instrument="Raman microscope (sponge silica study)")
            else:
                names = text.splitlines()[0].split("\t")
                a = pd.read_csv(io.StringIO(text), sep="\t", header=None, skiprows=2)
                for j in range(0, a.shape[1] - 1, 2):
                    if names[j].startswith("0006_Scan") or names[j] in seen:  # the scan without a name is the 2000 C scan again, cut short
                        continue
                    seen.add(names[j])
                    x, y = a.iloc[:, [j, j + 1]].dropna().to_numpy(float).T
                    put(lambda *q, **k: s.add(q[0], "xrd", *q[1:], unit="deg 2theta", kind="intensity cps", **k), names[j].split("_")[0], x, y, where + "#" + names[j], instrument="X-ray diffractometer (sponge silica study)", cond=dict(wavelength_assumed="Cu K-alpha"))


def technique_rows():
    """DMA and small-angle scattering, in the table format of six_techniques; kept beside the corpus."""
    url = lambda sid: dict(source_id=sid, url=SOURCES[sid]["url"], licence_id=SOURCES[sid]["licence_id"], public_ok=True, measured=True)
    q800 = "TA Instruments DMA Q800"
    for raw_file, name, c, (x, y) in pbat_files():
        if name.startswith("DMTA"):
            what = "PBAT" + (f" with {c:g} % lignin nanoparticles" if c else "")
            yield dict(technique="DMA", material=what, material_label="other polymer", sample=what, specimen=what, x_unit="C", y_unit="MPa", x=x, y=y, y2=np.full(len(x), np.nan), instrument=q800, notes="storage modulus", laboratory="Lodz (Galeski)", authors="Galeski", raw_file=raw_file, **url("pbat_lignin"))
    curves = {}
    for raw_file, base, says, add, c, x, y in ldpe_files(r"DMTA|SAXS"):
        what, _ = ldpe_what(says, add, c)
        k = dict(material=what, material_label="LDPE", sample=says, specimen=says, laboratory="Lodz (Rozanski)", authors="Safandowska, Makarewicz, Rozanski", raw_file=raw_file, **url("ldpe_modifiers"))
        if base.startswith("SAXS"):
            ok = x > 0
            yield dict(technique="SAXS", x_unit="q (1/A)", y_unit="I q^2 (a.u.)", x=x[ok], y=y[ok], y2=np.full(ok.sum(), np.nan), instrument="2D SAXS, one lab", notes="intensity times q squared, as deposited", **k)
        else:
            curves.setdefault(says, {})[int(base[5:]) % 2] = (x, y, k)  # odd files storage, even files loss modulus
    for says, c in curves.items():
        if says in ("LDPE/pwax2.0", "LDPE/pwax4.7"):  # the same numbers as LDPE/pwax1.2
            continue
        (x, storage, k), (xl, loss, _) = c[1], c[0]
        if says == "LDPE/poil8.3":  # the two files are swapped
            x, storage, xl, loss = xl, loss, x, storage
        if says == "LDPE/pwax9.1":  # its loss file holds the storage curve of plain LDPE
            loss = np.full(len(loss), np.nan)
        if says == "LDPE/pwax1.2":
            k |= dict(material="LDPE with paraffin wax", sample="LDPE/pwax 1.2, 2.0 or 4.7 (one curve deposited for all three)", specimen="LDPE/pwax")
        yield dict(technique="DMA", x_unit="C", y_unit="MPa", x=x, y=storage, y2=np.interp(x, xl, loss) / storage, instrument=q800, notes="tan delta is loss over storage modulus", **k)
    f = files("pla_biopa", r"zip$")[0]
    for n, b in members(f, r"DMA_Storage_modulus_[123]\.xlsx$"):  # number 4 is a straight filled-in line up to about 40 C; the tan delta files sit at 0.46 where glassy PLA is near 0.02
        x, y = pairs(next(iter(sheets(io.BytesIO(b)).values())), 0, 14)
        yield dict(technique="DMA", material="PLA, plain or with 5 % bio-polyamide", material_label="PLA", sample=n[:-5], specimen=n[:-5], x_unit="C", y_unit="MPa", x=x, y=y, y2=np.full(len(x), np.nan), instrument=q800, conditions="2 K/min",
                   notes="file is numbered, sample not named", laboratory="Lodz (Hosseinnezhad)", authors="Hosseinnezhad, Bondarenko, Voznyak", raw_file=f"{f.name}::{n}", **url("pla_biopa"))


if __name__ == "__main__":
    import sys
    d = pd.DataFrame(technique_rows()).fillna({"conditions": ""})
    d.insert(0, "record_id", [f"{a.lower()}_{b}-{i:05d}" for i, (a, b) in enumerate(zip(d.technique, d.source_id))])
    d.to_parquet(sys.argv[1], index=False)
    print(d.groupby(["source_id", "technique"]).size().to_string())
