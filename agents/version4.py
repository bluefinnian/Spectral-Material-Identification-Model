"""Sources added in version 4: polymer blends of stated composition, grades that look alike in one spectrum, and more laboratories per material.

Importing this module adds the sources to the registry and their readers to the harvester. The metals patterns come from the tables of agents/metals.py.
"""
import io, re, subprocess, urllib.parse
import numpy as np, pandas as pd

from .fetch import ROOT
from .harvest import adapter, dec, dsc_cond, files, members, netzsch, num, ramps, xy
from .literature import mettler, sheets
from .registry import SOURCES, zen

NOT_STATED = "no licence stated"


def men(rec, version, *patterns, lic="CC-BY-4.0", **kw):
    """Mendeley Data set; patterns are regexes on folder/file."""
    return dict(kind="mendeley", rec=rec, version=version, patterns=list(patterns), licence_id=lic, url=f"https://data.mendeley.com/datasets/{rec}/{version}",
                status="cleared", **kw)


def umn(handle, *patterns, **kw):
    return dict(kind="dspace", host="conservancy.umn.edu", handle=handle, patterns=list(patterns), licence_id="CC0-1.0", url=f"https://hdl.handle.net/{handle}", status="cleared", **kw)


NZEH = """
Figure 6-7 (DSC)/PP1 film.csv
Figure 6-7 (DSC)/PP1/Blue/Blue 1st heating.csv
Figure 6-7 (DSC)/PP1/Blue/Blue 2nd heating.csv
Figure 6-7 (DSC)/PP1/Blue/Blue cooling.csv
Figure 6-7 (DSC)/PP1/Brown/Brown 1st heating.csv
Figure 6-7 (DSC)/PP1/Brown/Brown 2nd heating.csv
Figure 6-7 (DSC)/PP1/Brown/Brown cooling.csv
Figure 6-7 (DSC)/PP1/Deep black/Deep black 1st heating.csv
Figure 6-7 (DSC)/PP1/Deep black/Deep black 2nd heating.csv
Figure 6-7 (DSC)/PP1/Deep black/Deep black cooling.csv
Figure 6-7 (DSC)/PP1/Deep white/Deep white 1st heating.csv
Figure 6-7 (DSC)/PP1/Deep white/Deep white 2nd heating.csv
Figure 6-7 (DSC)/PP1/Deep white/Deep white cooling.csv
Figure 6-7 (DSC)/PP1/Green/Green 1st heating.csv
Figure 6-7 (DSC)/PP1/Green/Green 2nd heating.csv
Figure 6-7 (DSC)/PP1/Green/Green cooling.csv
Figure 6-7 (DSC)/PP1/Grey/Grey 1st heating.csv
Figure 6-7 (DSC)/PP1/Grey/Grey 2nd heating.csv
Figure 6-7 (DSC)/PP1/Grey/Grey cooling.csv
Figure 6-7 (DSC)/PP1/Light white/Light white 1st heating.csv
Figure 6-7 (DSC)/PP1/Light white/Light white 2nd heating.csv
Figure 6-7 (DSC)/PP1/Light white/Light white cooling.csv
Figure 6-7 (DSC)/PP1/PP1 film 1st heating.csv
Figure 6-7 (DSC)/PP1/PP1 film 2nd heating.csv
Figure 6-7 (DSC)/PP1/PP1 film cooling.csv
Figure 6-7 (DSC)/PP2 film.csv
Figure 6-7 (DSC)/PP2/PP2 film 1st heating.csv
Figure 6-7 (DSC)/PP2/PP2 film 2nd heating.csv
Figure 6-7 (DSC)/PP2/PP2 film cooling.csv
Figure 8 (TGA)/TGA PP1 10.csv
Figure 8 (TGA)/TGA PP1-1 100.csv
Figure 8 (TGA)/TGA PP1-2 100.csv
Figure 8 (TGA)/TGA PP2 10.csv
Figure 8 (TGA)/TGA PP2-1 100.csv
Figure 8 (TGA)/TGA PP2-2 100.csv
Figure 9-10 (FTIR)/PP1 1 ATR.CSV
Figure 9-10 (FTIR)/PP1 1.CSV
Figure 9-10 (FTIR)/PP1 2 ATR.CSV
Figure 9-10 (FTIR)/PP1 2.CSV
Figure 9-10 (FTIR)/PP1 3 ATR.CSV
Figure 9-10 (FTIR)/PP1 3.CSV
Figure 9-10 (FTIR)/PP2 1 ATR.CSV
Figure 9-10 (FTIR)/PP2 1.CSV
Figure 9-10 (FTIR)/PP2 2 ATR.CSV
Figure 9-10 (FTIR)/PP2 2.CSV
Figure 9-10 (FTIR)/PP2 3 ATR.CSV
Figure 9-10 (FTIR)/PP2 3.CSV
""".strip().splitlines()

SOURCES.update({
    # --- blends
    "umn_hdpe_ipp": umn("11299/255641", r"rar$", state=dict(prep="melt blended at 190 C in a twin-screw microcompounder")),
    "umn_hdpe_ipp2": umn("11299/271650", r"zip$", state=dict(prep="melt blended in a twin-screw microcompounder")),
    "umn_ipp_ps": umn("11299/277781", r"zip$", state=dict(prep="melt blended in a twin-screw microcompounder")),
    "pcl_peo_peg": men("777jmn49br", 1, r"xlsx$"),
    "phbv_eva": men("t9mwy5vm3v", 1, r"FTIR", r"DSC", state=dict(prep="extruded")),
    "phbv_eva_xrd": men("wbk7z53pnk", 1, r"X-ray.*TXT$", state=dict(prep="melt extruded")),
    "textile_ftir": zen(18478872, r"csv$", state=dict(form="fibre")),
    "pla_peg_smp": zen(18456739, r"zip$", lic="CC0-1.0", state=dict(form="injection-moulded part")),
    # --- grades that look alike, and more laboratories
    "hips_yogurt": men("6kws9nhrgj", 1, r"FTIR|DSC|TGA"),
    "fdm_space": zen(25635305, r"zip$", state=dict(form="printed part")),
    "pom_aged": zen(4968928, r"docx$", lic="CC0-1.0"),
    "nylon6_yarn": men("t8j4fnmwww", 1, r"FTIR\.xlsx$", state=dict(form="fibre")),
    "hdpe_waste": zen(18416672, r"zip$"),
    "pp_recycled_nzeh": dict(kind="web", status="cleared", licence_id=NOT_STATED, public_ok=False, url="https://data.paradim.org/doi/k1mm-cf38/",
                             files={n: "https://data.paradim.org/doi/k1mm-cf38/" + urllib.parse.quote(n) for n in NZEH}, licence_url="https://data.paradim.org/doi/k1mm-cf38/", licence_ext=".html", state={}),
    "pp_grid": men("tnzb85wcdh", 1, r"FTIR_Results/.*csv$", r"\.xy$", r"TGA.*\.txt$", state=dict(form="moulded part")),
    "pla_annealed": men("tmt5x98p8h", 5, r"ExpDat.*txt$", r"XRD/.*\.TXT$", state=dict(form="printed part")),
    "pla_dsc_rates": men("5xry9k47b3", 1),
    "pla_printed_waxs": men("cpcx98z8bp", 2, r"DSC|WAXS", state=dict(form="printed part")),
    "pbat_tdca": men("bgsfv5w7sr", 1, r"zip$"),
    "p3hb_fibres": men("cpdyrdfx9y", 1, r"^DSC/.*txt$", r"^ATR-FTIR/", state=dict(form="fibre")),
    "pcl_polymer": men("rb64282x5p", 2, r"PCL_Polymer_(DSC|TGA)"),
    "pet_pa6_fil": men("gx9mbxvnf2", 2, r"^ATR-FTIR/", state=dict(form="fibre")),
    "raman_weathered_mp": men("kpygrf9fg6", 2, r"txt$", r"content\.xlsx$", state=dict(form="particle")),
    "pvc_flooring": men("s4g2y7c7c7", 2, r"ATR-FTIR\.zip$", state=dict(form="floor covering")),
    "sequential_poly": zen(17583703, r"^(DSC|TGA|IR)\.zip$"),
    "nrel_ftir": dict(kind="figshare", rec="24593022", patterns=[r"csv$"], licence_id="CC-BY-4.0", quote="DataCite record of the deposit: Creative Commons Attribution 4.0 International", url="https://figshare.com/articles/dataset/_/24593022", status="cleared"),
    "ramses_vib": dict(kind="table", licence_id="CC-BY-4.0", url="https://rodare.hzdr.de/record/2448", status="cleared"),
})

# Diffraction patterns of alloys, read by agents/metals.py into one table; every deposit is a source of its own here.
METALS = {
    "aa2024_chips": ("cc-by-4.0", "https://doi.org/10.17632/zx3nwcmd8h.1"),
    "al_cu_fe_ce": ("cc-zero", "https://zenodo.org/records/4757483"),
    "al_cu_mn": ("cc-by-4.0", "https://zenodo.org/records/24167240"),
    "alsi10mg": ("cc-by-4.0", "https://zenodo.org/records/11548743"),
    "b319_ce": ("cc-by-4.0", "https://doi.org/10.17632/cvxgw3mm9w.1"),
    "ca60_nitrided": ("cc-by-4.0", "https://zenodo.org/records/24510895"),
    "cu_al_ni": ("cc-by-4.0", "https://zenodo.org/records/17776653"),
    "duplex_neutron": ("cc-by-4.0", "https://zenodo.org/records/24750547"),
    "feconi_bsibe": ("cc-by-4.0", "https://zenodo.org/records/20464467"),
    "fecral_ods": ("odc-odbl", "https://zenodo.org/records/10468686"),
    "femnsicu": ("cc-by-4.0", "https://zenodo.org/records/14672893"),
    "hea_be": ("cc-by-4.0", "https://zenodo.org/records/21206290"),
    "hea_mn_al": ("cc-by-4.0", "https://zenodo.org/records/14726536"),
    "in718_powder": ("cc-by-4.0", "https://zenodo.org/records/23383351"),
    "m300_aged": ("cc-zero", "https://zenodo.org/records/21371647"),
    "maraging_powder": ("cc-by-4.0", "https://zenodo.org/records/14626460"),
    "ss316l_oxid": ("cc-by-4.0", "https://zenodo.org/records/17579440"),
    "ta_ti_v_w": ("cc-by-4.0", "https://zenodo.org/records/20704112"),
    "ti64_anodised": ("cc-by-4.0", "https://zenodo.org/records/7155318"),
    "ti64_cu": ("cc-zero", "https://zenodo.org/records/15061711"),
    "ti834_laser": ("cc-zero", "https://zenodo.org/records/20666990"),
    "ti_hydrogen": ("cc-zero", "https://zenodo.org/records/10405938"),
    "ti_nb_fe_sn": ("cc-by-4.0", "https://zenodo.org/records/21993514"),
    "ti_nitride": ("cc-zero", "https://zenodo.org/records/18504063"),
    "w_hea": ("cc-by-4.0", "https://zenodo.org/records/16916478"),
}
SOURCES.update({f"metal_{k}": dict(kind="table", licence_id=lic, url=url, status="cleared", state=dict(phase="crystalline", form="metal")) for k, (lic, url) in METALS.items()})


# ================================================================ readers
def ta(b):
    """(kind, header conditions, time, temperature, heat flow) of a TA Instruments DSC text export, in W/g where the file gives the sample mass."""
    t = b.decode("utf-16") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else b.replace(b"\0", b"").decode("latin1")
    rows, cond = [], dict(atmosphere="nitrogen", exotherm_direction="down")
    for ln in t.splitlines():
        v = [num(x) for x in ln.split()]
        if len(v) >= 5 and all(x == x for x in v):
            rows.append(v[:3])
        elif m := re.match(r"Size\s+([\d.]+)\s+mg", ln):
            cond["sample_mass_mg"] = float(m[1])
        elif m := re.match(r"Exotherm\s+(UP|DOWN)", ln):
            cond["exotherm_direction"] = m[1].lower()
    a = np.array(rows)
    a = a[a[:, 0] >= 0]  # negative times mark the ends of cycles
    mass = cond.get("sample_mass_mg")
    return "heat flow W/g" if mass else "heat flow mW", cond, a[:, 0], a[:, 1], a[:, 2] / (mass or 1)


def opus(b, quantity=4):
    """(wavenumber, absorbance) of a Bruker OPUS file; quantity 6 reads Kubelka-Munk values instead."""
    n = int.from_bytes(b[20:24], "little")
    at = int.from_bytes(b[12:16], "little")
    blocks = {}
    for k in range(n):
        e = b[at + 12 * k:at + 12 * k + 12]
        blocks[int.from_bytes(e[:4], "little") & 0x3FFFFFFF] = (int.from_bytes(e[8:12], "little"), int.from_bytes(e[4:8], "little") * 4)

    def par(block):
        o, size = block
        out, p = {}, o
        while p < o + size:
            name, typ, words = b[p:p + 3].decode("latin1"), int.from_bytes(b[p + 4:p + 6], "little"), int.from_bytes(b[p + 6:p + 8], "little")
            if name == "END":
                break
            raw = b[p + 8:p + 8 + 2 * words]
            out[name] = int.from_bytes(raw[:4], "little") if typ == 0 else float(np.frombuffer(raw[:8], "<f8")[0]) if typ == 1 else raw.split(b"\0")[0].decode("latin1")
            p += 8 + 2 * words
        return out
    data = [k for k in blocks if k & 0xFF == 0x0F and (k >> 10) & 0x3F == quantity or k & 0xFFFF == 4111]
    for k in data:
        info = par(blocks[k + 16]) if k + 16 in blocks else None
        if info and "NPT" in info:
            o, size = blocks[k]
            y = np.frombuffer(b[o:o + 4 * info["NPT"]], "<f4").astype(float) * info.get("CSF", 1.0)
            return np.linspace(info["FXV"], info["LXV"], info["NPT"]), y
    raise ValueError("no absorbance block")


def exo(T, y, seg="heating", lo=None, hi=None):
    """Which way heat release points, read from the largest peak: a melting peak on heating, a crystallisation peak on cooling."""
    T, y = np.asarray(T, float), np.asarray(y, float)
    w = np.isfinite(T) & np.isfinite(y)
    span = np.ptp(T[w])
    w &= (T > (lo if lo is not None else T[w].min() + .1 * span)) & (T < (hi if hi is not None else T[w].max() - .03 * span))
    r = y[w] - np.polyval(np.polyfit(T[w], y[w], 1), T[w])
    up = r.max() > -r.min()
    return ("down" if up else "up") if seg == "heating" else ("up" if up else "down")


def segments(s, raw, T, y, t=None, lo=None, hi=None, cond=None, raw_file="", **k):
    """Every heating and cooling ramp of a run, with the exotherm direction read from its peaks."""
    n = 0
    for seg, i, r in ramps(T, y, t):
        n += seg == "heating"
        c = {**(cond or {}), "segment": seg, "exotherm_direction": (cond or {}).get("exotherm_direction") or exo(T[i], y[i], seg, lo, hi if seg == "heating" else None)}
        if r:
            c[f"{seg}_rate_K_min"] = round(r, 1)
        if seg == "heating":
            c["read_from_heat"] = n
        s.dsc(raw, T[i], y[i], raw_file=f"{raw_file}#ramp{i[0]}", cond=c, **k)


def pairs(d, first, j=0):
    """Numeric columns j and j + 1 of a sheet from row `first`, without the empty tail."""
    a = d.iloc[first:, [j, j + 1]].map(num).to_numpy(float)
    return a[np.isfinite(a).all(1)].T


def books(sid, pat):
    for f in files(sid, r"zip$|rar$|7z$"):
        if f.suffix == ".zip":
            yield from ((f.name, n, b) for n, b in members(f, pat))
        else:
            names = subprocess.run(["bsdtar", "-tf", f], capture_output=True, check=True, text=True).stdout.splitlines()
            for n in names:
                if re.search(pat, n, re.I) and not n.endswith("/"):
                    yield f.name, n, subprocess.run(["bsdtar", "-xOf", f, n], capture_output=True, check=True).stdout


# ================================================================ blends
PE, PP = "HDPE", "PP"


@adapter("umn_hdpe_ipp")
def _(s):
    ins = "TA Instruments Q1000 DSC (Minnesota)"
    for zf, n, b in books(s.sid, r"Fig\. S(13|17|18|20) .*xlsx$"):
        d = next(iter(sheets(io.BytesIO(b)).values()))
        fig, seg = re.search(r"S\d+ \([a-d]\)", n)[0], "cooling" if "cooling scan" in n else "heating"
        cooled = re.search(r"cooled at (\d+)C", n)
        for j in range(d.shape[1] - 1):
            if not re.match(r"T \(", str(d.iat[1, j])):
                continue
            name = str(d.iat[0, j]).strip()
            T, y = pairs(d, 2, j)
            comp, mix = None, "polymer_blend"
            if fig.startswith("S13"):
                a = 70 if "PE rich" in n else 30
                extra = "" if "no BCP" in name else name
                comp = {PE: a, PP: 100 - a}
                raw = f"HDPE/iPP {a}/{100 - a}" + (f" with a little {extra} block copolymer" if extra else "")
            elif name in ("PE", "iPP"):
                raw, mix = {"PE": "HDPE", "iPP": "PP"}[name], None
            elif re.fullmatch(r"E\d+", name):
                raw, mix = f"hydrogenated polybutadiene {name}", None
            else:  # HDPE with hydrogenated polybutadiene
                e = re.search(r"PE_(E\d+)", n)[1]
                m = re.search(r"(\d+)[ :](\d+)", name.replace("E35", "").replace("E65", ""))
                raw, comp = f"HDPE/{e} {m[1]}/{m[2]}", {PE: float(m[1]), f"hydrogenated polybutadiene {e}": float(m[2])}
            s.dsc(raw, T, y, comp=comp, mix=mix, label="other polymer" if raw.startswith("hydro") else None, instrument=ins, sample=f"{fig} {name}", raw_file=f"{zf}::{n}#col{j}",
                  cond=dict(segment=seg, exotherm_direction=exo(T, y, seg), atmosphere="nitrogen", previous_cooling_K_min=float(cooled[1]) if cooled else None))


@adapter("umn_hdpe_ipp2")
def _(s):
    ins = "TA Instruments Q1000 DSC (Minnesota)"
    for zf, n, b in books(s.sid, r"Figures? S(12|13|15|20|21|22|23)\b.*(txt|xlsx)$"):
        base = n.split("/")[-1]
        if n.endswith("txt"):
            kind, cond, t, T, y = ta(b)
            m = re.match(r"PE70PP30(?:-1%(EXE\d+))?", base)
            raw = {"PE": "HDPE", "PP": "PP"}.get(base[:2]) if not m else "HDPE/iPP 70/30" + (f" with 1 wt% {m[1]} block copolymer" if m[1] else "")
            comp = None if not m else {PE: 70, PP: 30} if not m[1] else {PE: 69.3, PP: 29.7, f"block copolymer {m[1]}": 1}
            segments(s, raw, T, y, t, kind=kind, comp=comp, mix="polymer_blend" if m else None, instrument=ins, sample=base[:-4], raw_file=f"{zf}::{n}", cond=cond)
            continue
        for sh, d in sheets(io.BytesIO(b)).items():
            T, y = pairs(d, 1)
            m = re.match(r"(\d+)PE_(\d+)(E\d+)", sh)
            if "cooled at" in sh:
                continue  # composition of these PE/E10 runs is not in the file
            raw = "HDPE" if sh == "PE" else f"HDPE/{m[3]} {m[1]}/{m[2]}" if m else f"hydrogenated polybutadiene {sh}"
            segments(s, raw, T, y, comp={PE: float(m[1]), f"hydrogenated polybutadiene {m[3]}": float(m[2])} if m else None, mix="polymer_blend" if m else None,
                     label="other polymer" if raw.startswith("hydro") else None, instrument=ins, sample=f"{base[:-5]} {sh}", raw_file=f"{zf}::{n}#{sh}", cond=dict(atmosphere="nitrogen"))


@adapter("umn_ipp_ps")
def _(s):
    for zf, n, b in books(s.sid, r"Figure S17.*xlsx$"):
        for sh, d in sheets(io.BytesIO(b)).items():
            part = when = ""
            for j in range(d.shape[1] - 1):
                heads = [str(d.iat[i, j]) for i in range(4)]
                part = next((h for h in heads if "wt%" in h), part)
                when = next((h for h in heads if "tensile" in h), when)
                if "Temperature" not in heads:
                    continue
                T, y = pairs(d, heads.index("Temperature") + 2, j)
                w = float(re.match(r"[\d.]+", part)[0]) if part else 0
                comp = None if sh == "iPP" else {PP: 80 * (1 - w / 100), "PS": 20 * (1 - w / 100)} | ({f"block copolymer {sh}": w} if w else {})
                raw = "PP" if sh == "iPP" else "iPP/PS 80/20" + (f" with {w:g} wt% {sh} block copolymer" if w else "")
                s.dsc(raw, T, y, comp=comp, mix="polymer_blend" if comp else None, instrument="TA Instruments Discovery 2500 DSC (Minnesota)", sample=f"{sh} {part}".strip(),
                      raw_file=f"{zf}::{n}#{sh}/col{j}", prep="melt blended; " + when.lower() if comp else when.lower(),
                      cond=dict(segment="heating", heating_rate_K_min=10.0, exotherm_direction=exo(T, y), atmosphere="nitrogen"))


@adapter("pcl_peo_peg")
def _(s):
    MIX = {"PCL-PEG": {"PCL": 75, "PEG": 25}, "PCL-PEO": {"PCL": 75, "PEO": 25}, "PCL-PEO-PEG": {"PCL": 67, "PEO": 16.5, "PEG": 16.5}}
    PREP = {"BME": "melt mixed", "AME": "melt electrospun"}

    def what(n):
        n = n.upper()
        return dict(comp=MIX.get(n), mix="polymer_blend" if n in MIX else None)
    for f in files(s.sid, r"xlsx$"):
        for sh, d in sheets(f).items():
            if "Defin" in sh:
                continue
            for j in range(d.shape[1] - (0 if "FTIR" in f.name else 1)):
                h = str(d.iat[0, j]).strip()
                if h in ("nan", "None", "") or (j == 0 and "FTIR" in f.name):
                    continue
                k = dict(raw_file=f"{f.name}#{sh}/col{j}")
                if "FTIR" in f.name:
                    m = re.match(r"([a-z-]+?)(?:\(.*\))?-(AME|BME)", h, re.I)
                    a = d.iloc[2:, [0, j]].map(num).to_numpy(float)
                    s.ir(m[1].upper(), a[:, 0], a[:, 1], instrument="FTIR, model not stated (PCL/PEO/PEG study)", sample=f"{m[1].upper()} {m[2]}", prep=PREP[m[2]], **what(m[1]), **k)
                elif "XRD" in f.name:
                    m = re.match(r"([A-Z-]+?)-(AME|BME)", h)
                    x, y = pairs(d, 2, j)
                    s.add(m[1], "xrd", x, y, unit="deg 2theta", kind="counts", instrument="XRD, model not stated (PCL/PEO/PEG study)", sample=f"{m[1]} {m[2]}", prep=PREP[m[2]],
                          cond=dict(wavelength_assumed="Cu K-alpha"), **what(m[1]), **k)
                else:
                    T, y = pairs(d, 2, j)
                    seg = "cooling" if "Cooling" in f.name else "heating"
                    s.dsc(h, T, y, instrument="DSC, model not stated (PCL/PEO/PEG study)", sample=f"{h} {sh}", prep=PREP[sh], **what(h), **k,
                          cond=dict(segment=seg, read_from_heat=1 if seg == "heating" else None, exotherm_direction=exo(T, y, seg)))


def phbv(code):
    """Components from the sample code: P is PHBV, E is EVA, B72, B55 and B27 are 75:25, 50:50 and 25:75. The amount of plasticiser is not in the deposit."""
    c = {"72": (75, 25), "55": (50, 50), "27": (25, 75)}.get(code[1:3])
    if code == "P" or code == "E":
        return dict(raw={"P": "PHBV", "E": "EVA"}[code])
    return dict(raw=f"PHBV/EVA {c[0]}/{c[1]}" + (" with rGO-ZnO" if "C" in code else ""), comp={"PHBV": c[0], "EVA": c[1]}, mix="polymer_blend")


@adapter("phbv_eva")
def _(s):
    for f in files(s.sid):
        m = re.search(r"(FTIR|DSC) for (B\d\d(?:C[\d.]+)?|P|E)C? sample", f.name)
        if not m:
            continue
        w = phbv(m[2])
        raw = w.pop("raw")
        if m[1] == "FTIR":
            x, y = xy(dec(f.read_bytes()))
            s.ir(raw, x, y, kind="transmittance %", instrument="PerkinElmer FTIR, KBr pellet (PHBV/EVA study)", sample=m[2], raw_file=f.name, cond=dict(mode="transmission, KBr"), **w)
        else:
            kind, cond, t, T, y = ta(f.read_bytes())
            segments(s, raw, T, y, t, kind=kind, instrument="TA Instruments Q1000 DSC (PHBV/EVA study)", sample=m[2], raw_file=f.name, cond=cond, **w)


@adapter("phbv_eva_xrd")
def _(s):
    for f in files(s.sid, r"TXT$"):
        n = f.name.split("__")[-1][:-4]
        x, y = xy(dec(f.read_bytes()))
        ok = x >= 1.5
        w = dict(comp={"PHBV": 50, "EVA": 50}, mix="polymer_blend") if n.startswith("B") else {}
        raw = "PHBV/EVA 50/50 (sample " + n + ")" if w else {"P": "PHBV", "PC": "PHBV with rGO-ZnO", "E": "EVA", "EC": "EVA with rGO-ZnO"}[n]
        s.add(raw, "xrd", x[ok], y[ok], unit="deg 2theta", kind="counts", instrument="Rigaku diffractometer (PHBV/EVA study)", sample=n, raw_file=f.name, cond=dict(wavelength_assumed="Cu K-alpha"), **w)


@adapter("textile_ftir")
def _(s):
    long = dict(polyester="PET", wool="wool", polyamide="PA", elastane="elastane", polyacryle="PAN", bamboo="cellulose")
    one = dict(Cotton="cotton", Linen="linen", Poliacryle="polyacrylonitrile", Polyamide="polyamide", Polyester="polyester fibre, polyethylene terephthalate", Tencel="cellulose", Viscose="viscose", Wool="wool")
    for f in files(s.sid, r"csv$"):
        n = f.name[:-4]
        x, y = xy(dec(f.read_bytes()))
        ok = np.arange(len(x)) > 0  # the first point is a filler zero
        comp = {long[c]: float(w) for w, c in re.findall(r"(\d+)_([a-z]+)", n)}
        s.ir(n.replace("_", " "), x[ok], y[ok], label=one.get(n), comp=comp or None, mix="polymer_blend" if comp else None, instrument="FTIR, model not stated (textile solvolysis study)", sample=n, raw_file=f.name)


@adapter("pla_peg_smp")
def _(s):
    for zf, n, b in books(s.sid, r"Figure 1/DSC_raw\.xlsx$"):
        for sh, d in sheets(io.BytesIO(b)).items():
            T, y = pairs(d, 1)
            w = float(sh[3:] or 0)
            segments(s, f"PLA/PEG {100 - w:g}/{w:g}" if w else "PLA", T, y, comp={"PLA": 100 - w, "PEG": w} if w else None, mix="polymer_blend" if w else None, lo=130,
                     instrument="DSC, model not stated (PLA/PEG shape memory study)", sample=sh, raw_file=f"{zf}::{n}#{sh}")


# ================================================================ grades that look alike, more laboratories
@adapter("hips_yogurt")
def _(s):
    def name(h):
        return "HIPS, virgin" if "HIPSv" in h else "HIPS, recycled yogurt cups" if re.search(r"Y$|100", h) else f"HIPS, virgin with {re.search(r'(30|40|50)', h)[1]} wt% recycled"
    form = lambda h: "pellet" if h.startswith("PLT") else "injection-moulded part"
    for f in files(s.sid, r"xlsx$"):
        for sh, d in sheets(f).items():
            if "FTIR" in f.name:
                for j in range(1, d.shape[1]):
                    h = str(d.iat[0, j]).strip()
                    a = d.iloc[2:, [0, j]].map(num).to_numpy(float)
                    s.ir(name(h), a[:, 0], a[:, 1], instrument="FTIR, model not stated (HIPS yogurt cup study)", sample=h, form=form(h), raw_file=f"{f.name}#col{j}")
                continue
            row = next(i for i in range(4) if "HIPS" in str(d.iat[i, 0]))
            for j in range(0, d.shape[1] - 1, 2):
                h = str(d.iat[row, j + 1]).strip()
                T, y = pairs(d, 2, j)
                k = dict(sample=h, form=form(h), raw_file=f"{f.name}#{sh}/col{j}")
                if "TGA" in f.name:
                    s.tga(name(h), T, y, instrument="TGA, model not stated (HIPS yogurt cup study)", **k)
                else:
                    segments(s, name(h), T, y, instrument="Mettler Toledo DSC (HIPS yogurt cup study)", cond=dict(exotherm_direction="up"), **k)


@adapter("fdm_space")
def _(s):
    # The filament sold as PA6 melts at 241 C with a shoulder near 225 C, and PA12-CF has a second peak at 240 C besides its own at 180 C, so both hold another polyamide.
    MAT = {"PA6": dict(raw="polyamide filament sold as PA6, melts at 241 C", label="PA"), "PA6-GF": dict(raw="PA6 with glass fibre", comp={"PA6": None, "glass fibre": None}, mix="filled_polymer"),
           "PA12-CF": dict(raw="PA12 with carbon fibre", comp={"PA12": None, "carbon fibre": None}, mix="filled_polymer"),
           "PETG-CF": dict(raw="PETG with carbon fibre", comp={"PETG": None, "carbon fibre": None}, mix="filled_polymer"),
           "PC": dict(raw="PC/PBT blend", comp={"PC": None, "PBT": None}, mix="polymer_blend")}
    for zf, n, b in books(s.sid, r"(DSC_raw\.(csv|txt)|FTIR_raw\.csv|TGA_raw(_segment1_ramp)?\.csv)$"):
        base = n.split("/")[-1]
        w = dict(MAT[base.split("_")[0]])
        raw, t = w.pop("raw"), dec(b)
        k = dict(sample=base.split("_")[0], raw_file=f"{zf}::{n}", **w)
        rows = [[num(v) for v in ln.split("," if "," in ln else ";" if ";" in ln else None)] for ln in t.splitlines() if not ln.startswith("#")]
        rows = [[v for v in r if v == v] for r in rows]
        width = max(map(len, rows))
        a = np.array([r for r in rows if len(r) == width], float)
        if "FTIR" in base:
            s.ir(raw, a[:, 0], a[:, 1], kind="transmittance %" if np.median(a[:, 1]) > 5 else "transmittance", instrument="Shimadzu FTIR (spacecraft filament study)", **k)
        elif "DSC" in base:
            up = re.search(r"#EXO:\s*,?\s*([+-]?1)", t)
            segments(s, raw, a[:, 0], a[:, 2], a[:, 1], instrument="NETZSCH DSC (spacecraft filament study)", cond=dict(exotherm_direction="down" if up and up[1] == "-1" else "up"), **k)
        elif "segment1" in base:
            s.tga(raw, a[:, 0], a[:, 2], instrument="NETZSCH TGA (spacecraft filament study)", **k)  # the other TGA files give time, not temperature


@adapter("pom_aged")
def _(s):
    import docx
    tables = docx.Document(files(s.sid, r"docx$")[0]).tables
    for i, t in enumerate(tables):
        cells = [c.text for c in t._cells]
        w = len(t.columns)
        d = [cells[k:k + w] for k in range(0, len(cells), w)]
        if len(d) < 1000:
            continue
        k = dict(raw_file=f"Data.docx#table{i + 1}")
        a = np.array([[num(v) for v in r] for r in d[2 if w == 8 else 1:]], float)
        for j in range(4):
            days = [0, 3, 10, 21][j]
            q = dict(sample=f"aged {days} days", prep=f"aged {days} days at 100 C in air" if days else None, **k)
            if w == 8:
                s.add("POM copolymer", "xrd", a[:, 2 * j], a[:, 2 * j + 1], unit="deg 2theta", kind="counts", instrument="WAXD, model not stated (POM ageing study)", cond=dict(wavelength_assumed="Cu K-alpha"), **q)
            else:
                s.ir("POM copolymer", a[:, 0], a[:, j + 1], kind="transmittance %" if np.nanmedian(a[:, j + 1]) > 5 else "absorbance", instrument="FTIR, model not stated (POM ageing study)", **q)


@adapter("nylon6_yarn")
def _(s):
    for f in files(s.sid, r"xlsx$"):
        for sh, d in sheets(f).items():
            for j in range(1, d.shape[1]):
                h = str(d.iat[0, j]).strip()
                a = d.iloc[2:, [0, j]].map(num).to_numpy(float)
                w = re.search(r"(\d) ?we", h)[1]
                s.ir("PA6 dyed yarn" + (", hydrophobic coating" if sh == "Dry" else ""), a[:, 0], a[:, 1], label="PA6", instrument="FTIR, model not stated (dyed nylon 6 yarn study)", sample=h, raw_file=f"{f.name}#{sh}/col{j}",
                     prep=f"weathered {w} weeks" if w != "0" else "not weathered")


@adapter("hdpe_waste")
def _(s):
    for zf, n, b in books(s.sid, r"wHDPE/.*(FTIR|DSC)?.*reciclado producto\.xlsx?$"):
        d = max(sheets(io.BytesIO(b)).values(), key=len)
        a = d.iloc[:, :3].map(num).to_numpy(float)
        a = a[np.isfinite(a[:, :2]).all(1)]
        if "FTIR" in n:
            a = a[a[:, 0] > 390]
            s.ir("HDPE, recycled packaging waste", a[:, 0], a[:, 1], kind="transmittance %" if np.median(a[:, 1]) > 5 else "absorbance", label="HDPE", instrument="FTIR, model not stated (Subtech polyolefin waste study)", sample="recycled product", raw_file=f"{zf}::{n}")


@adapter("pp_recycled_nzeh")
def _(s):
    for f in files(s.sid, r"csv$"):
        n = f.name
        lot = "PP1" if "PP1" in n else "PP2"
        raw = f"PP, industrial recyclate {lot} (may hold some PE)"
        t = dec(f.read_bytes())
        k = dict(label="PP", raw_file=f.name)
        if lot == "PP2" or "Light white" in n:  # a second melting peak near 128 C, that of polyethylene, in the second heating
            raw = f"PP with PE, industrial recyclate {lot}"
            k = dict(comp={"PP": None, "PE": None}, mix="polymer_blend", raw_file=f.name)
        if "FTIR" in n:
            x, y = xy(t)
            atr = "ATR" in n
            s.ir(raw, x[1:], y[1:], instrument="Thermo Nicolet FTIR (recycled polypropylene study)", sample=lot + (" film" if not atr else ""), cond=dict(mode="ATR" if atr else "transmission"), **k)
        elif "TGA" in n:
            x, y = xy(t)
            r = re.search(r" (\d+)\.csv", n, re.I)[1]
            s.tga(raw, x, y, instrument="TGA, model not stated (recycled polypropylene study)", sample=lot, cond=dict(heating_rate_K_min=float(r)), **k)
        elif m := re.search(r"(?:PP1__(\w[\w ]*)__.*?|PP\d film )(1st heating|2nd heating|cooling)\.csv", n):
            a = np.array([[num(v) for v in ln.split(",")] for ln in t.splitlines()[2:]], float)
            seg = "cooling" if m[2] == "cooling" else "heating"
            s.dsc(raw + (f", {m[1].lower()} flakes" if m[1] else ", film"), a[:, 1], a[:, 2], instrument="Mettler Toledo DSC (recycled polypropylene study)", sample=f"{lot} {m[1] or 'film'}",
                  cond=dict(segment=seg, read_from_heat=int(m[2][0]) if seg == "heating" else None, exotherm_direction="up"), **k)


@adapter("pp_grid")
def _(s):
    def what(code):
        c = re.match(r"(VP|RPC|RPG|RP)(\d*)", code)
        if c[1] in ("VP", "RP"):
            return dict(raw="PP" if c[1] == "VP" else "PP, recycled", label="PP")
        return dict(raw=f"PP, recycled, with the filler coded {c[1][2]}{c[2]}", comp={"PP": None, f"filler coded {c[1][2]}": None}, mix="filled_polymer")
    for f in files(s.sid):
        n = f.name.split("__")[-1]
        if not re.match(r"(VP|RP)", n):
            continue
        w = what(n)
        raw, t = w.pop("raw"), dec(f.read_bytes())
        k = dict(sample=re.split(r"[ @.]|3m|UV", n)[0], prep=("aged under UV" if re.search(r"3 ?M|6M|3m|UV", n) else None), raw_file=f.name, **w)
        if n.endswith("csv"):
            x, y = xy(t)
            s.ir(raw, x, y, kind="transmittance %", instrument="PerkinElmer Frontier FTIR (polypropylene grid study)", **k)
        elif n.endswith("xy"):
            x, y = xy(t)
            s.add(raw, "xrd", x, y, unit="deg 2theta", kind="counts", instrument="Bruker D8 (polypropylene grid study)", cond=dict(wavelength_assumed="Cu K-alpha"), **k)
        elif "Unsubtracted" in t:
            a = np.array([r for ln in t.splitlines() if len(r := [num(v) for v in ln.split()]) == 7 and all(v == v for v in r)])
            m0 = a[a[:, 4] < 60, 1].max()
            s.tga(raw, a[:, 4], a[:, 1] / m0 * 100, instrument="PerkinElmer TGA (polypropylene grid study)", cond=dict(heating_rate_K_min=10.0, atmosphere="nitrogen"), **k)


@adapter("pla_annealed")
def _(s):
    HEAT = dict(A="as printed", B="60 C 6400 s", G="110 C 50 s", C="110 C 100 s", D="110 C 200 s", **{"1": "110 C 400 s", "3": "150 C 200 s", "2": "150 C 400 s"}, E="110 C 800 s", F="110 C 3200 s", H="110 C 6400 s",
                I="150 C 800 s", J="150 C 6400 s")
    XRD = {"2": "as printed", "3": "60 C 800 s", "4": "60 C 6400 s", "5": "110 C 50 s", "6": "110 C 100 s", "7": "110 C 200 s", "8-1": "110 C 400 s", "9": "110 C 800 s", "10": "110 C 3200 s", "11": "110 C 6400 s",
           "20": "150 C 50 s", "21": "150 C 100 s", "22": "150 C 200 s", "23": "150 C 400 s", "19": "150 C 800 s", "24": "150 C 3200 s", "25": "150 C 6400 s"}
    for f in files(s.sid):
        n = f.name.split("__")[-1]
        if m := re.match(r"ExpDat_(\w)-(\d)", n):
            meta, cols, a = netzsch(dec(f.read_bytes()))
            seg = "heating" if a[-1, 0] > a[0, 0] else "cooling"
            s.dsc("PLA", a[:, 0], a[:, 2], instrument="NETZSCH DSC 204F1 Phoenix (printed PLA annealing study)", sample=m[1], prep="printed; annealed " + HEAT[m[1]] if m[1] != "A" else "as printed", raw_file=f.name,
                  cond=dsc_cond(meta) | dict(segment=seg, read_from_heat=(int(m[2]) + 3) // 4 if seg == "heating" else None))
        elif n.endswith("TXT") and n[:-4] in XRD:
            x, y = xy(dec(f.read_bytes()))
            ok = x > 3
            s.add("PLA", "xrd", x[ok], y[ok], unit="deg 2theta", kind="counts", instrument="Rigaku diffractometer (printed PLA annealing study)", sample="x" + n[:-4], raw_file=f.name,
                  prep="as printed" if n[0] == "2" and n[1] == "." else "printed; annealed " + XRD[n[:-4]], cond=dict(wavelength_assumed="Cu K-alpha"))


@adapter("pla_dsc_rates")
def _(s):
    f = files(s.sid, r"xlsx$")[0]
    d = next(iter(sheets(f).values()))
    for at, seg in ((0, "heating"), (7, "cooling")):
        for j in range(1, 5):
            a = d.iloc[2:, [at, at + j]].map(num).to_numpy(float)
            a = a[np.isfinite(a).all(1)]
            if len(a) > 50:
                r = num(str(d.iat[1, at + j]).split()[0])
                s.dsc("PLA", a[:, 0], a[:, 1], kind="heat flow, arbitrary units", instrument="DSC, model not stated (PLA heating rate study)", sample=f"PLA {r:g} K/min", raw_file=f"{f.name}#col{at + j}",
                      cond={"segment": seg, f"{seg}_rate_K_min": r, "exotherm_direction": exo(a[:, 0], a[:, 1], seg, lo=130 if seg == "heating" else None)})


@adapter("pla_printed_waxs")
def _(s):
    for f in files(s.sid, r"xlsx$"):
        for sh, d in sheets(f).items():
            if "DSC" in f.name and sh == "DSC thermograms":
                for j in range(0, d.shape[1] - 1, 2):
                    T, y = pairs(d, 1, j)
                    if m := re.match(r"PLA(\d+)", str(d.iat[0, j + 1])):
                        s.dsc("PLA", T, y, kind="heat flow, arbitrary units", instrument="DSC, model not stated (printed PLA condensed structure study)", sample=f"PLA{m[1]}", prep=f"printed; cold crystallised {int(m[1]) / 60:g} h" if m[1] != "0" else "printed",
                              raw_file=f"{f.name}#{sh}/col{j}", cond=dict(segment="heating", read_from_heat=1, exotherm_direction=exo(T, y, lo=130)), form="filament")
            elif "WAXS-" in sh and "planes" not in sh:
                for j in range(0, d.shape[1] - 1):
                    if not str(d.iat[1, j]).startswith("q("):
                        continue
                    q, y = pairs(d, 2, j)
                    tt = 2 * np.degrees(np.arcsin(np.clip(q * 1.5406 / 4 / np.pi, 0, 1)))
                    ok = tt > 3
                    s.add("PLA", "xrd", tt[ok], y[ok], unit="deg 2theta", kind="intensity", instrument="WAXS, model not stated (printed PLA condensed structure study)", sample=f"{d.iat[0, j]} {sh}", raw_file=f"{f.name}#{sh}/col{j}",
                          cond=dict(wavelength_A=1.5406, axis_from="q in 1/angstrom, converted to Cu K-alpha angles", texture="cut along one direction of an oriented filament"))


@adapter("pbat_tdca")
def _(s):
    for zf, n, b in books(s.sid, r"(DSC|FTIR)/.*\.txt$"):
        k = re.search(r"(\d+)\.txt$", n)[1]
        raw = f"PBAT or a copolymer of it with thiophenedicarboxylic acid (sample {k}; ratio not in the file)"
        q = dict(label="PBAT", sample=k, raw_file=f"{zf}::{n}")
        if "FTIR" in n:
            x, y = xy("\n".join(ln for ln in dec(b).splitlines() if not ln.startswith("#")))
            s.ir(raw, x, y, instrument="Shimadzu FTIR (PBAT copolyester study)", **q)
        else:
            a = np.array([r for ln in dec(b).splitlines() if len(r := [num(v) for v in ln.split()]) == 5 and all(v == v for v in r)])
            segments(s, raw, a[:, 2], a[:, 4], a[:, 1] / 60, instrument="Mettler Toledo DSC (PBAT copolyester study)", cond=dict(exotherm_direction="up"), **q)


@adapter("p3hb_fibres")
def _(s):
    for f in files(s.sid):
        n = f.name.split("__")[-1]
        if f.name.startswith("DSC"):
            meta, cols, a = netzsch(dec(f.read_bytes()))
            if len(a) > 50:
                segments(s, "PHB", a[:, 0], a[:, 2], a[:, 1], instrument="NETZSCH DSC (Empa fibres)", sample=n[:-4], raw_file=f.name, prep="melt-spun, stress-annealed", cond=dsc_cond(meta))
        elif not re.search(r"pol|vert|135|45\.|\.(txt|xlsx|dat)$", n):  # polarised spectra of a fibre are not comparable with ordinary ones
            x, y = opus(f.read_bytes())
            s.ir("PHB", x, y, instrument="Bruker FTIR, ATR (Empa fibres)", sample=re.split(r"-unpol|\.\d+$", n)[0], raw_file=f.name, prep="melt-spun, stress-annealed", cond=dict(mode="ATR"))


@adapter("pcl_polymer")
def _(s):
    for f in files(s.sid):
        if "DSC" in f.name:
            meta, cols, a = netzsch(dec(f.read_bytes()))
            segments(s, "PCL", a[:, 0], a[:, 2], a[:, 1], instrument="NETZSCH DSC (Empa fibres)", sample="PCL granulate", raw_file=f.name, cond=dict(exotherm_direction=dsc_cond(meta).get("exotherm_direction")))
        else:
            d = next(iter(sheets(f).values()))
            T, y = pairs(d, 0)
            s.tga("PCL", T, y, instrument="NETZSCH TGA (Empa fibres)", sample="PCL granulate", raw_file=f.name)


@adapter("pet_pa6_fil")
def _(s):
    for f in files(s.sid):
        n = f.name.split("__")[-1]
        x, y = opus(f.read_bytes())
        pet = n.startswith("DR")
        s.ir("PET" if pet else "PET/PA6 core-sheath filament", x, y, comp=None if pet else {"PET": None, "PA6": None}, mix=None if pet else "layered", instrument="Bruker FTIR, ATR (Empa fibres)",
             sample=n.split(".")[0].rsplit("_", 1)[0], raw_file=f.name, cond=dict(mode="ATR"))


@adapter("raman_weathered_mp")
def _(s):
    d = next(iter(sheets(files(s.sid, r"xlsx$")[0]).values()))
    kind = {str(r[0]).strip(): (str(r[1]).strip(), str(r[5])) for r in d.itertuples(index=False)}
    for f in files(s.sid, r"txt$"):
        n = f.name.split("__")[-1][:-4]
        what, note = kind.get(n, ("", ""))
        if not re.fullmatch(r"[A-Z]{2,4}\d*", what) or what == "NC":
            continue
        x, y = xy(dec(f.read_bytes()))
        std = n.startswith("sta")
        s.raman(what + ("" if std else ", weathered microplastic"), x, y, label=what, instrument="Raman microscope (Laizhou microplastics)", sample=n, raw_file=f.name,
                basis="known_material" if std else "library_match", prep=None if std else "weathered in sediment")


@adapter("pvc_flooring")
def _(s):
    for zf, n, b in books(s.sid, r"\.(csv|txt|dpt|asc|\d)$"):
        base = n.split("/")[-1]
        try:
            x, y = opus(b) if re.search(r"\.\d$", n) else xy(dec(b))
        except (ValueError, IndexError, KeyError):
            continue
        if len(x) > 500 and x.max() > 2500 and x.min() < 1200:
            s.ir("PVC flooring (plasticised, filled)", x, y, kind="transmittance %" if np.median(y) > 5 else "absorbance", comp={"PVC": None, "plasticiser": None, "filler": None}, mix="filled_polymer",
                 instrument="FTIR, ATR (PVC flooring study)", sample=re.sub(r"[_-]?(rep)?\d?\.\w+$", "", base), raw_file=f"{zf}::{n}", cond=dict(mode="ATR"))


@adapter("sequential_poly")
def _(s):
    NAME = dict(PLA="PLA", PPDL="poly(pentadecalactone)", PDTC="poly(2,2-dimethyltrimethylene carbonate)")
    for zf, n, b in books(s.sid, r"(DSC (PLA|PPDL|PDTC).*homopoly.*\.txt|(PLA|PPDL|PDTC) Homo TGA\.txt|IR_Spectra_All_Samples_FIXED\.xlsx)$"):
        if n.endswith("xlsx"):
            sh = sheets(io.BytesIO(b))
            for k in NAME:
                x, y = pairs(sh[k], 1)
                s.ir(NAME[k], x, y, kind="transmittance %", label=k if k == "PLA" else "other polymer", instrument="PerkinElmer FTIR (EPFL sequential polymerisation)", sample=k, raw_file=f"{zf}::{n}#{k}")
            continue
        k = re.search(r"PLA|PPDL|PDTC", n)[0]
        q = dict(label=k if k == "PLA" else "other polymer", sample=k, raw_file=f"{zf}::{n}")
        curves = list(mettler(dec(b)))
        for name, cols, a in curves[:1]:
            cols = [c for c in cols if not c.startswith("*")]  # "*..." is a unit
            T, y = a[:, 1 + cols.index("Ts")], a[:, 1 + cols.index("Weight" if "TGA" in n else "Heatflow")]
            if "TGA" in n:
                s.tga(NAME[k], T, y / np.nanmax(y) * 100, instrument="Mettler Toledo TGA (EPFL sequential polymerisation)", **q)
            else:
                seg = "cooling" if "Cooling" in n else "heating"
                s.dsc(NAME[k], T, y, instrument="Mettler Toledo DSC (EPFL sequential polymerisation)", cond=dict(segment=seg, exotherm_direction=exo(T, y, seg)), **q)


@adapter("nrel_ftir")
def _(s):
    from .techniques import nrel
    for f in files(s.sid, r"csv$"):
        code = f.name[:-4]
        name = nrel(code)
        x, y = xy(dec(f.read_bytes()))
        s.ir(name[0] if isinstance(name, tuple) else name, x, y, kind="transmittance %", instrument="FTIR, ATR (NREL plastics)", sample=code, raw_file=f.name, cond=dict(mode="ATR"))


# ================================================================ tables made elsewhere in this project
@adapter("ramses_vib")
def _(s):
    d = pd.read_parquet(ROOT / "corpus/techniques/vibrational.parquet")
    for r in d.itertuples():
        k = dict(label=r.material, instrument=f"{r.instrument} (RAMSES)", sample=r.specimen or r.sample, raw_file="techniques/vibrational.parquet#" + r.record_id)
        if r.technique == "Raman":
            s.raman(r.material, r.x, r.y, cond=dict(laser_nm=532), **k)
        else:  # light reflected from the surface: bands look like derivatives, unlike ATR
            s.add(r.material, "reflectance", r.x, r.y, unit="cm-1", kind="reflectance", cond=dict(mode="surface reflection"), **k)


LABEL = {("Al", "fcc"): "Al (fcc)", ("Fe", "bcc"): "ferrite", ("Fe", "fcc"): "austenite", ("Ni", "fcc"): "Ni superalloy", ("Ti", "hcp"): "alpha-Ti", ("Ti", "bcc"): "beta-Ti", ("Cu", "fcc"): "Cu"}
MARTENSITE = {"bainitic_steel", "m300_aged", "maraging_powder", "martensitic_powder"}


def metal(s):
    """Copies from version 3 are dropped. The 1,026 spots on three film wafers stay in metals/xrd.parquet: they are three samples and name no single material."""
    dep = s.sid.removeprefix("metal_")
    d = pd.read_parquet(ROOT / "data/raw/metals_xrd/xrd.parquet", filters=[("source_id", "==", dep)])
    for r in d.itertuples():
        lab = LABEL.get((r.base, r.matrix), "other crystalline")
        if dep in MARTENSITE and r.matrix == "bcc":
            lab = "martensite/bainite"
        if r.surface:  # the treated layer, not the metal, gives the pattern
            lab = "other crystalline"
        s.add(r.alloy, "xrd", r.x, r.y, unit="deg 2theta", kind="intensity", label=lab, family="crystalline", instrument=f"diffractometer, model not in the table ({r.laboratory or dep})", sample=r.sample,
              raw_file=f"xrd.parquet#{r.record_id}", prep=r.state or None,
              cond=dict(wavelength_A=float(r.wavelength_A), probe=r.probe, composition=r.composition, composition_unit=r.comp_unit, composition_basis=r.composition_basis, matrix=r.matrix, matrix_basis=r.matrix_basis,
                        surface_layer=bool(r.surface), authors=r.authors))


adapter(*(f"metal_{k}" for k in METALS))(metal)
