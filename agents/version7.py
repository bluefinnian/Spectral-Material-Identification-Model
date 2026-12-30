"""Sources collected for version 7.

pa6_pet_edmond: Edmond (Max Planck) refuses scripts, so the project owner downloaded it in a browser. S05_csv.zip is the deposit's S05 without its PDFs.
"""
import io
import re
import numpy as np
import pandas as pd

from .harvest import ADAPTERS, adapter, dec, files, members, table, xy
from .registry import SOURCES

SOURCES["pa6_pet_edmond"] = dict(kind="table", licence_id="CC-BY-4.0", url="https://doi.org/10.17617/3.MEFXPY", status="cleared", paper="10.1021/acs.iecr.5c04861", quote="Licenses/restrictions placed on the data: CC BY 4.0",
                                 authors=["Ruben Goldhahn", "Kai Sundmacher"], laboratory="Max Planck Institute for Dynamics of Complex Technical Systems, Magdeburg")


@adapter("pa6_pet_edmond")
def _(s):
    """Only the runs of polymer without solvent (first sheet of S03 and S04). A file holds the first cooling and the second heating, both at 10 K/min."""
    curves = {n.split("/")[-1][:-4]: b for f in files(s.sid, "S05_csv.zip$") for n, b in members(f, r"csv$")}
    for f, polymer in ((files(s.sid, "S03")[0], "PA6"), (files(s.sid, "S04")[0], "PET")):
        d = pd.read_excel(f, sheet_name=polymer, header=None, engine="calamine")
        head = list(d.iloc[2])
        note = head.index("Comment") if "Comment" in head else None
        for r in d.iloc[3:].itertuples(index=False):
            name, mass = r[0], r[1]
            if name not in curves or not mass:  # blank lines and the empty crucible
                continue
            comment = "" if note is None or r[note] != r[note] else str(r[note]).replace("\n", " ").strip()
            raw = f"{polymer} powder"
            if "Filament" in comment:
                raw = "PA6 filament (Spectrum Nylon Filament)"
            elif comment == "rPA6":
                raw = "PA6, recovered from solution (rPA6)"
            a = pd.read_csv(io.BytesIO(curves[name]), skiprows=2, header=None, names=["T", "heating", "cooling"], encoding="latin1").astype(float)
            for seg in ("heating", "cooling"):
                g = a.dropna(subset=seg)
                x, y = g["T"].to_numpy(), g[seg].to_numpy() / mass  # mW per mg is W/g
                keep = slice(None) if seg == "heating" else slice(None, None, -1)
                c = {"segment": seg, f"{seg}_rate_K_min": 10, "exotherm_direction": "up", "atmosphere": "nitrogen, 30 mL/min", "sample_mass_mg": float(mass), "crucible": "sealed high-pressure steel"}
                if seg == "heating":
                    c["read_from_heat"] = 2
                s.dsc(raw, x[keep], y[keep], label=polymer, family="polymer", instrument="Mettler Toledo DSC3+", sample=name, raw_file=f"S05_csv.zip/{name}.csv#{seg}", prep=comment or None, cond=c)
    d = pd.read_excel(files(s.sid, "S07")[0], header=None, engine="calamine")
    x = d.iloc[2:, 0].astype(float).to_numpy()
    for j in (1, 2, 3):
        n = d.iloc[0, j]
        polymer = "PET" if n == "PETp" else "PA6"
        s.add("PA6, recovered from solution (rPA6)" if n == "rPA6" else f"{polymer} powder", "xrd", x, d.iloc[2:, j].astype(float).to_numpy(), unit="deg 2theta", kind="counts", label=polymer, family="polymer",
              instrument="diffractometer, model not stated (Magdeburg)", sample=n, raw_file=f"S07_XRD.ods#{n}", cond=dict(wavelength_A=1.5406, scan="coupled 2theta/theta"))


# ---- the search of 30 December 2026 ----
def _dep(sid, url, title, authors, laboratory, licence="CC-BY-4.0", **k):
    SOURCES[sid] = dict(kind="table", licence_id=licence, url=url, status="cleared", title=title, authors=authors, laboratory=laboratory, **k)


def _z(sid, rec, *a, **k):
    word = {"CC-BY-4.0": '"license": {"id": "cc-by-4.0"}', "CC0-1.0": '"license": {"id": "cc-zero"}', "no licence stated": "no licence stated"}[k.get("licence", "CC-BY-4.0")]
    _dep(sid, f"https://doi.org/10.5281/zenodo.{rec}", *a, **dict(quote="Zenodo record: " + word) | k)


NREL_BY = ["Material Characterization (name of the depositing group)"]
NREL_LAB = "National Renewable Energy Laboratory, Golden"
NREL_QUOTE = "DataCite record of the deposit: Creative Commons Attribution 4.0 International"
_dep("nrel_dsc", "https://doi.org/10.6084/m9.figshare.24462004", "DSC raw data files", NREL_BY, NREL_LAB, quote=NREL_QUOTE, paper="10.1039/D4GC00659C")
_dep("nrel_tga", "https://doi.org/10.6084/m9.figshare.24593118", "TGA under nitrogen raw data files", NREL_BY, NREL_LAB, quote=NREL_QUOTE, paper="10.1039/D4GC00659C")
_dep("nrel_tga_air", "https://doi.org/10.6084/m9.figshare.24595626", "TGA under air raw data files", NREL_BY, NREL_LAB, quote=NREL_QUOTE, paper="10.1039/D4GC00659C")
_dep("exeter_paek", "https://doi.org/10.6084/m9.figshare.29664659", "Dataset related to Thermal Behaviour and Crystallisation of Polymers via DSC, SN protocol, and SSA", ["Monis Luqman Mohammed", "Nan Yi", "Melany McBean", "Kenneth Evans", "Adam Chaplin"], "University of Exeter", quote=NREL_QUOTE)
_dep("exeter_filaments", "https://doi.org/10.6084/m9.figshare.32578791", "How temperature affects extensional viscosity of high-performance semicrystalline filaments", ["Melany McBean", "Monis Luqman Mohammed", "Nan Yi", "Adam Chaplin", "Oana Ghita"], "University of Exeter", quote=NREL_QUOTE)
_z("eva_can", 16863562, "Recyclable Ethylene-Vinyl Acetate Covalent Adaptable Networks and Their Structure-Property Relationships", ["Logan Fenimore", "Mathew Suazo", "Boran Chen", "et al."], "laboratory not stated")
_z("tpu_cnf", 1098206, "Facile Fabrication of Porous Conductive Thermoplastic Polyurethane Nanocomposite Films via Solution Casting", ["Tongfei Wu", "Biqiong Chen"], "University of Sheffield", paper="10.1038/s41598-017-17647-w")
_z("pmma_ldpe_dsc", 25599402, "On the phase affinity of multi-walled carbon nanotubes in PMMA:LDPE immiscible polymer blends", ["Claudia Roman", "Moises Garcia Morales", "Jaipal Gupta", "Tony McNally"], "University of Huelva and University of Warwick", licence="no licence stated", public_ok=False)
_z("polyolefin_bitumen_dsc", 25599198, "Linear rheology of bituminous mastics modified with various polyolefins", ["Claudia Roman", "Moises Garcia Morales"], "University of Huelva", licence="no licence stated", public_ok=False, paper="10.1617/s11527-016-0963-0")
_z("abs_alnp", 4002693, "Synthesis of a novel aluminum salt of nitrogen-containing alkylphosphinate with high char formation to flame retard acrylonitrile-butadiene-styrene", ["Xueqing Liu", "Xue Yang", "Hao Wang", "et al."], "Jianghan University", licence="CC0-1.0")
_z("pva_gly_tga", 18394963, "Raw TGA-DTA data for PVA and PVA/glycerol films under different heating rates", ["Ganna Kovtun", "Teresa Cuberes"], "University of Castilla-La Mancha")
_z("pcl_clay", 10953819, "Comprehensive study of antimicrobial polycaprolactone/clay nanocomposite films", ["Sylva Holešová", "Karla Čech Barabaszová", "Marianna Hudánková", "et al."], "VSB - Technical University of Ostrava", paper="10.1002/pc.28409")
_z("pcl_taurine", 20774730, "Mass Uptake, Thermal Behavior, and Release Kinetics of Surface-Localized Taurine in Electrospun PCL Reservoir", ["Christian Chapa"], "Autonomous University of Ciudad Juárez")
_z("pp_flax_basalt", 25517214, "Mechanical, thermal and combustion data for rice-husk and rice-husk-eggshell pyrolyzed fillers in flax/basalt/polypropylene composites", ["Thanh Mai Nguyen Tran", "Jung-il Song"], "Changwon National University")
_z("pp_basalt_silica", 25560741, "Peak heat release scales with polypropylene content in basalt fiber hybrids filled with rice husk biochar and reclaimed silica gel", ["Thanh Mai Nguyen Tran", "Jung-il Song"], "Changwon National University")
_z("implanted_films", 14627133, "Tailoring electrochemical properties of polymers via multi-energy ion implantation", ["Eva Štěpanovská", "Josef Novák", "Petr Malinsky", "et al."], "Nuclear Physics Institute, Řež")
_z("alginate_pva", 5791529, "Effects of poly(vinyl alcohol) blending with Ag/alginate solutions to form nanocomposite fibers", ["Bojana Obradovic", "Srdjan Vidovic", "Jasmina Stojkovska", "et al."], "University of Belgrade", licence="CC0-1.0")
_z("mask_fabrics", 5392755, "Electrocharging face masks with corona discharge treatment", ["Mahesh Bandi", "Noriko Ishizu", "Hyung-Been Kang"], "Okinawa Institute of Science and Technology", licence="CC0-1.0")
_z("mars_salts", 7671724, "A Spectroscopic Study of Mars-Analog Materials with Amorphous Sulfate and Chloride Phases", ["Reed J. Hopkins", "Elizabeth C. Sklute", "M. Darby Dyar", "et al."], "Mount Holyoke College and Stony Brook University")
_z("glass_lightning", 8048524, "A Raman Spectroscopic Study of Lightning-Induced Glass Produced from Five Mineral Phases", ["Taylor Woods", "Kim Genareau", "Chanyeop Park"], "University of Alabama")
_z("olivine_pressure", 24313035, "High-pressure Raman spectra of the forsterite-fayalite solid solution", ["Cheng Sien", "Xu Jingui", "Ye Zhilin", "et al."], "Institute of Geochemistry, Chinese Academy of Sciences")


def nrel_name(file, sample):
    """(what it is, how it was prepared) from the file's code and the operator's sample name. NC: as received, C: ground at liquid nitrogen temperature."""
    from .techniques import nrel
    code = re.sub(r"(?i)[-_ ]+(ar|cryo|cyro)\b.*$|(?i:\.tri$)", "", file)
    n = nrel(code)
    says = re.sub(r"[-,]?(NC|C)?[-,]*\d?R?D?$", "", sample).strip("- ,")
    prep = "ground cold (cryo-milled)" if re.search(r"cryo|cyro", file, re.I) else "as received"
    if "dried" in file.lower():
        prep += ", dried before the run"
    if "low density" in sample.lower():
        n = ("LDPE", "LDPE")
    if m := re.match(r"(?i)nylon(66?)", code):
        n = ("PA" + m[1],) * 2
    return n[0], n[1], says.replace("GF", "Goodfellow"), prep, code


@adapter("nrel_dsc")
def _(s):
    """Bought plastics. Each file has three pieces run together; first and second heating and the first cooling are kept."""
    d = pd.read_parquet(files(s.sid, "parquet$")[0])
    for r in d[d.step.isin([0, 2, 4])].itertuples():
        name, label, says, prep, code = nrel_name(r.file, r.sample)
        seg = "cooling" if r.step == 2 else "heating"
        c = {"segment": seg, f"{seg}_rate_K_min": r.rate, "exotherm_direction": "up", "sample_mass_mg": r.mass_mg, "crucible": r.pan, "program": r.program}
        if seg == "heating":
            c["read_from_heat"] = 1 + r.step // 4
        s.dsc(f"{name} ({says})", r.x[5:], r.y[5:], label=name if label == "other polymer" else label, family="polymer", instrument="TA Instruments Discovery X3 DSC (NREL)", sample=code, prep=prep, raw_file=f"{r.file}#{r.step}{r.piece}", cond=c)


@adapter("nrel_tga")
def _(s, air=False):
    for r in pd.read_parquet(files(s.sid, "parquet$")[0]).itertuples():
        name, label, says, prep, code = nrel_name(r.file, r.sample)
        s.tga(f"{name} ({says})", r.x, r.y, label=name if label == "other polymer" else label, family="polymer", instrument=f"TA Instruments {r.instrument} (NREL)", sample=code, prep=prep, raw_file=r.file,
              cond=dict(program=r.program, atmosphere="air" if air else "nitrogen", sample_mass_mg=r.mass_mg, crucible=r.pan))


@adapter("nrel_tga_air")
def _(s):
    ADAPTERS["nrel_tga"](s, air=True)


def sheets(f, **k):
    return pd.read_excel(f, sheet_name=None, header=None, engine="calamine", **k)


def cols(d, i, j, start):
    a = d.iloc[start:, [i, j]].apply(pd.to_numeric, errors="coerce").dropna()
    return a.iloc[:, 0].to_numpy(), a.iloc[:, 1].to_numpy()


@adapter("exeter_paek")
def _(s):
    """Only the plain heating and cooling runs. The self-nucleation series is shifted by hand for the figures, so it is left out."""
    d = next(iter(sheets(files(s.sid, "^DSC data")[0]).values()))
    for i, name, seg in ((0, "PEEK (Victrex 450G)", "heating"), (3, "PEEK (Victrex 450G)", "cooling"), (6, "PAEK (Victrex AM 200)", "heating"), (9, "PAEK (Victrex AM 200)", "cooling")):
        s.dsc(name, *cols(d, i, i + 1, 6), label=name.split()[0], family="polymer", instrument="DSC, Mettler Toledo format (Exeter)", sample=name, raw_file=f"DSC data.xlsx#{i}", cond=dict(segment=seg, exotherm_direction="up"))


@adapter("exeter_filaments")
def _(s):
    names = {"ABS": ("ABS filament", "ABS"), "Nylon": ("nylon filament (type not stated)", "nylon"), "PAEK AM 200": ("PAEK (Victrex AM 200)", "PAEK"), "PAEK-CF10": ("PAEK with 10 % carbon fibre", "PAEK")}
    for n, d in sheets(files(s.sid, "^Standard")[0]).items():
        raw, lab = names[n.strip()]
        T, y = cols(d, 3, 4, 2)
        k = np.flatnonzero(np.diff(T) > 0)  # drop the wait at the start
        T, y = T[k[0]:], y[k[0]:]
        top = int(T.argmax())
        s.dsc(raw, T[:top + 1], y[:top + 1], label=lab, family="polymer", instrument="DSC, Mettler Toledo format (Exeter)", sample=n, raw_file=f"Standard DSC.xlsx#{n}", cond=dict(segment="heating", exotherm_direction="up"),
              **(dict(comp={"PAEK": 90.0, "carbon fibre": 10.0}, mix="filled_polymer") if "CF" in n else {}))


@adapter("eva_can")
def _(s):
    """EVA-28-6: 28 % vinyl acetate, melt index 6. The file runs hold a cooling from 150 deg C and the next heating."""
    d = sheets(files(s.sid, "DSC")[0])["Curves"]
    for j in range(0, d.shape[1], 4):
        n = str(d.iloc[0, j])
        va = int(re.search(r"EVA-(\d+)", n)[1])
        T, y = cols(d, j + 1, j + 2, 3)
        T, y = T[::4], y[::4]
        k = int(T.argmin())
        for seg, a in (("cooling", slice(0, k)), ("heating", slice(k, None))):
            if np.ptp(T[a]) > 60:
                x, v = T[a], y[a]
                if seg == "cooling":
                    b = np.flatnonzero(x < x[0] - 1)[0]
                    x, v = x[b:], v[b:]
                s.dsc(f"EVA with {va} % vinyl acetate" + (", crosslinked (dynamic network)" if "CAN" in n else ""), x, v, label="EVA", family="polymer", instrument="TA Instruments DSC (EVA networks)", sample=n, raw_file=f"DSC.xlsx#{j}{seg[0]}", cond={"segment": seg, "exotherm_direction": "up", "read_from_heat": 2 if seg == "heating" else None})


@adapter("tpu_cnf")
def _(s):
    d = sheets(files(s.sid, "xlsx")[0])["1. FTIR"]
    head = {str(v): j for j, v in enumerate(d.iloc[2]) if isinstance(v, str)}
    for n, j in head.items():
        if n == "TPU" or re.fullmatch(r"TPU\d+", n):
            c = float(n[3:] or 0)
            s.ir("TPU" + (f" with {c:g} % carbon nanofibres" if c else ""), *cols(d, j, j + 1, 4), kind="transmittance %", label="TPU", family="polymer", instrument="PerkinElmer Frontier, ATR", sample=n, raw_file=f"FTIR#{n}", cond=dict(mode="ATR"),
                 **(dict(comp={"TPU": 100 - c, "carbon nanofibre": c}, mix="filled_polymer") if c else {}))


@adapter("pmma_ldpe_dsc")
def _(s):
    b = sheets(files(s.sid, "xlsx")[0])
    for sh, seg in (("Fig.6", "cooling"), ("Supplementary", "heating")):
        d = b[sh]
        for t0, cnt in ((0, 0.0), (8, 2.0)):
            for j in range(t0 + 1, t0 + 8):
                m = re.search(r"(\d+):(\d+)", str(d.iloc[4, j])) if j < d.shape[1] else None
                if not m:
                    continue
                p, l = float(m[1]), float(m[2])
                mix = "filled_polymer" if cnt else ("polymer_blend" if p and l else None)
                comp = {k: v * (1 - cnt / 100) for k, v in (("PMMA", p), ("LDPE", l)) if v} | ({"carbon nanotubes": cnt} if cnt else {})
                name = f"PMMA/LDPE {p:g}/{l:g}" if p and l else ("PMMA" if p else "LDPE")
                s.dsc(name + (" with 2 % carbon nanotubes" if cnt else ""), *cols(d, t0, j, 6), label=name, family="polymer", instrument="DSC, model not stated (Huelva)", sample=f"{m[0]} {cnt:g}", raw_file=f"{sh}#{j}", comp=comp if mix else None, mix=mix, prep="melt mixed", cond=dict(segment=seg, exotherm_direction="up"))


@adapter("polyolefin_bitumen_dsc")
def _(s):
    """Only the plastics without bitumen (recycled pellets)."""
    d = sheets(files(s.sid, "xlsx")[0])["Fig.1"]
    lab = None
    for j in range(13, d.shape[1], 2):
        lab = d.iloc[5, j].strip() if isinstance(d.iloc[5, j], str) else lab
        heat = (j - 13) // 2 % 2
        x, y = cols(d, j, j + 1, 7)
        s.dsc(f"{lab}, recycled", x, y, label=lab, family="polymer", instrument="DSC, model not stated (Huelva)", sample=lab, raw_file=f"Fig.1#{j}", cond=dict(segment="heating" if heat else "cooling", exotherm_direction="up"))


@adapter("abs_alnp")
def _(s):
    b = sheets(files(s.sid, "xls")[0])
    d = b["Figure 7-TG"]
    for j in range(3, 7):
        n = str(d.iloc[0, j])
        c = float(re.search(r"\d+$", n)[0]) if "/" in n else 0.0
        s.tga("ABS" + (f" with {c:g} % aluminium phosphinate flame retardant" if c else ""), *cols(d, 2, j, 1), label="ABS", family="polymer", instrument="TGA, model not stated (Jianghan)", sample=n, raw_file=f"TG#{n}",
              comp={"ABS": 100 - c, "aluminium phosphinate": c} if c else None, mix="filled_polymer" if c else None)


@adapter("pva_gly_tga")
def _(s):
    for f in files(s.sid, "xlsx"):
        g = re.match(r"PVA(?:-(\d+)GLY)?_(\d+)Cmin_(\w+?)(_stepwise)?\.xlsx", f.name)
        if not g or g[4]:
            continue
        d = next(iter(sheets(f).values()))
        c = float(g[1] or 0)
        T, w = cols(d, 1, 2, 1)
        w = w + 100 if w[:20].max() < 20 else w  # some files give the change in mass
        s.tga("PVA film" + (f" with {c:g} % glycerol" if c else ""), T, w, label="PVA", family="polymer", instrument="TGA-DTA, model not stated (Castilla-La Mancha)", sample=f"PVA {c:g}", raw_file=f.name, form="film", prep="cast from water",
              comp={"PVA": 100 - c, "glycerol": c} if c else None, mix="plasticised_polymer" if c else None, cond={"heating_rate_K_min": float(g[2]), "atmosphere": g[3]})


def setaram(b, k):
    """Columns temperature and k of a Setaram text export."""
    L = dec(b).splitlines()
    i = next(i for i, l in enumerate(L) if l.startswith("Index"))
    h = re.split(r"\s{2,}|(?<=\)) ", L[i].strip())
    a = np.array([[float(v) for v in l.split()] for l in L[i + 1:] if len(l.split()) >= 4])
    return a, h


@adapter("pcl_clay")
def _(s):
    """Plain PCL only gets the name; films with clay are mixtures. The files cut after 5 to 45 V soaking in body fluid keep that in prep."""
    for f in files(s.sid, r"^PCL.*\.csv$|^CNT21\d+_PCL.*\.csv$"):
        core = re.sub(r"^CNT\d+_|\.csv$", "", f.name, flags=re.I)
        v = re.search(r"_(\d+)V$", core)
        clay = core.replace(v[0] if v else "", "") != "PCL"
        k = dict(label="PCL", family="polymer", sample=core, raw_file=f.name, form="film", prep=f"cast film{f', {v[1]} days in simulated body fluid' if v else ''}", mix="filled_polymer" if clay else None)
        raw = "PCL" + (f" with 3 % vermiculite clay filler ({core.split('_', 1)[1]})" if clay else "")
        a, h = setaram(f.read_bytes(), 0)
        if f.name.startswith("CNT"):
            s.tga(raw, a[::5, 2], a[::5, 3], instrument="Setaram TGA (Ostrava)", **k)
        else:
            T, y = a[::10, 3], a[::10, 4]
            m = re.search(r"Initial Mass : ([\d.]+)", dec(f.read_bytes()))
            up = slice(int(T.argmin()), int(T.argmax()) + 1)
            s.dsc(raw, T[up], y[up] / float(m[1]), instrument="Setaram DSC (Ostrava)", cond=dict(segment="heating", exotherm_direction=None, sample_mass_mg=float(m[1])), **k)


@adapter("pcl_taurine")
def _(s):
    for f in files(s.sid, r"^PCL (nanofibers|para prisma)$"):
        t = f.read_bytes().decode("latin1")
        sig = [re.split(r"\t", l)[1] for l in t.splitlines() if re.match(r"Sig\d+\t", l)]
        a = table(t[t.index("OrgFile"):].split("\n", 1)[1])
        T, w = a[:, next(i for i, n in enumerate(sig) if n.startswith("Temperature"))], a[:, next(i for i, n in enumerate(sig) if n.startswith("Weight"))]
        s.tga("PCL, " + ("electrospun fibres" if "nano" in f.name else "as supplied"), T[::3], 100 * w[::3] / w[0], label="PCL", family="polymer", instrument="TA Instruments SDT Q600 (Ciudad Juárez)", sample=f.name, raw_file=f.name, cond=dict(atmosphere="nitrogen"))


FLAX = "25 phr flax fabric, 20 phr basalt fibre, 6 phr maleated PP"


@adapter("pp_flax_basalt")
def _(s):
    for f, what in ((files(s.sid, "Composite_FTIR")[0], "ir"), (files(s.sid, "Composite_XRD")[0], "xrd"), (files(s.sid, "TGA_Curves")[0], "tga")):
        for n, g in pd.read_csv(f, encoding="utf-8-sig").groupby("sample_label"):
            c = float(re.search(r"\d+$", n)[0])
            tot = 151 + c
            comp = {"PP": 106 / tot * 100, "flax": 25 / tot * 100, "basalt fibre": 20 / tot * 100, "biochar filler": c / tot * 100}
            k = dict(label="PP", family="polymer", sample=n, raw_file=f"{f.name}#{n}", comp={a: round(b, 1) for a, b in comp.items()}, mix="filled_polymer", prep="hot pressed")
            raw = f"PP with {FLAX}, {c:g} phr " + ("rice husk and eggshell char" if "ES" in n else "rice husk biochar")
            x, y = g.x_native.to_numpy(), g.y_native.to_numpy()
            if what == "ir":
                s.ir(raw, x, y, kind="transmittance %", instrument="FTIR, model not stated (Changwon)", **k)
            elif what == "xrd":
                s.add(raw, "xrd", x, y, unit="deg 2theta", kind="counts", instrument="diffractometer, model not stated (Changwon)", cond=dict(wavelength_A=None, scan="coupled 2theta/theta"), **k)
            else:
                s.tga(raw, x, y, instrument="TGA, model not stated (Changwon)", **k)


@adapter("pp_basalt_silica")
def _(s):
    """Only composites; the thirteen mixed designs and the three with one filler."""
    m = pd.read_csv(files(s.sid, "^01_")[0], encoding="utf-8-sig", dtype={"sample": str}).set_index("sample")
    d = pd.read_csv(files(s.sid, "^10_XRD")[0], encoding="utf-8-sig", dtype={"sample": str})
    for n, g in d.groupby("sample"):
        r = m.loc[n]
        comp = {"PP": r.PP_wt_pct, "basalt fibre": r.BF_wt_pct, "rice husk biochar": r.RHBP_wt_pct, "silica gel": r.SGB_wt_pct}
        comp = {a: round(float(b), 1) for a, b in comp.items() if b > 0}
        s.add("PP with " + ", ".join(f"{b:g} % {a}" for a, b in comp.items() if a != "PP"), "xrd", g.iloc[:, 1].to_numpy(), g.iloc[:, 2].to_numpy(), unit="deg 2theta", kind="counts", label="PP", family="polymer", instrument="diffractometer, model not stated (Changwon)",
              sample=n, raw_file=f"10_XRD#{n}", comp=comp, mix="filled_polymer", cond=dict(wavelength_A=None, scan="coupled 2theta/theta"))


@adapter("implanted_films")
def _(s):
    """Ions char the surface the infrared looks at. Compared with the untouched film, only PMMA at the lowest dose still looks the same (correlation 0.99), so every other implanted film is marked doubtful."""
    for f in files(s.sid, "FTIR.zip"):
        for n, b in members(f, r"(?i)csv$"):
            c = n.split("/")[-1][:-4]
            p, *rest = c.split("_")
            x, y = xy(dec(b))
            s.ir({"PI": "polyimide film (Kapton)", "PMMA": "PMMA film"}[p], x, y, kind="absorbance" if np.median(y) < 20 else "transmittance %", label={"PI": "polyimide", "PMMA": "PMMA"}[p], family="polymer", instrument="FTIR (Řež)", sample=p, raw_file=n,
                 prep="as made" if rest == ["pristine"] else f"surface implanted with {rest[0]} ions, {rest[1]} per cm2",
                 basis="known_material" if rest == ["pristine"] or (p == "PMMA" and rest[-1] == "1E12") else "doubtful")


@adapter("alginate_pva")
def _(s):
    d = next(iter(sheets(files(s.sid, "FTIR_data")[0]).values()))
    for j in range(1, d.shape[1]):
        n = str(d.iloc[0, j])
        pva, alg = "PVA" in n, "lginate" in n
        s.ir("PVA fibres" if pva and not alg else n.split(",")[0], *cols(d, 0, j, 1), kind="transmittance %", label="PVA" if not alg else "alginate", family="polymer", instrument="FTIR, model not stated (Belgrade)", sample=n, raw_file=f"FTIR_data#{j}", form="fibre", mix="polymer_blend" if pva and alg else None)


@adapter("mask_fabrics")
def _(s):
    for f in files(s.sid, "FTIR.txt$"):
        cloth, when = f.stem.split("-")[:2]
        a = np.array([[float(v) for v in l.split()] for l in re.split(r"[\r\n]+", dec(f.read_bytes()))[1:] if len(l.split()) == 2])
        s.ir({"Cotton": "cotton fabric", "Polyester": "PET fabric (polyester)", "Silk": "silk fabric"}[cloth], a[:, 0], a[:, 1], label={"Cotton": "cotton", "Polyester": "PET", "Silk": "silk"}[cloth], instrument="FTIR, ATR (Okinawa)", sample=cloth, raw_file=f.name, form="fabric",
             prep="knitted cloth" + (", after corona discharge" if when.startswith("Post") else ""), cond=dict(mode="ATR"))


SALT = {"Hematite": "hematite", "Gypsum": "gypsum", "Non_Nau1": "nontronite", "Magnesite": "magnesite", "Basalt_Hawaii": "basalt (rock)", "Mikasaite": "mikasaite", "Butlerite": "butlerite", "Ferricopiapite": "ferricopiapite", "Metasideronatri": "metasideronatrite", "Botryogen": "botryogen", "Rhomboclase": "rhomboclase",
        "Am. Ferric Sulfate": "amorphous ferric sulfate"}
MARS = {"Bas": "basalt", "Hem": "hematite", "Gyp": "gypsum", "Non": "nontronite", "Mag": "magnesite"}


@adapter("mars_salts")
def _(s):
    """Pure minerals get their name. Codes such as Hem2V are the mineral mixed with amorphous iron sulfate, filed as mixtures."""
    b = sheets(files(s.sid, "xlsx")[0])
    for sh, what in (("Uncorrected Raman", "raman"), ("Uncorrected FTIR", "infrared"), ("Uncorrected VNIR", "reflectance")):
        d = b[sh]
        ax = None
        for j in range(d.shape[1]):
            n = d.iloc[0, j]
            if not isinstance(n, str):
                continue
            if re.match(r"Wave|Raman Shift", n):
                ax = j
                continue
            pure = next((v for k, v in SALT.items() if n.startswith(k)), None)
            m = re.match(r"(Bas|Hem|Gyp|Non|Mag)(\d)([RV]N?)$", n)
            if not pure and not m:
                continue
            x, y = cols(d, ax, j, 1)
            g = re.search(r"<?\d+(-\d+)?$", n) if pure else None
            k = dict(family="crystalline" if pure != "amorphous ferric sulfate" else None, sample=n, raw_file=f"{sh}#{n}", instrument={"raman": "Raman, 1064 nm (Mount Holyoke)", "infrared": "FTIR (Mount Holyoke)", "reflectance": "reflectance, 350 to 2500 nm"}[what],
                     mix=None if pure else "mineral_mixture", form="powder", prep=f"grains {g[0]} um" if g and pure and pure in SALT.values() and "_" in n else None)
            raw = pure or f"{MARS[m[1]]} mixed with amorphous ferric sulfate" + (" and sodium chloride" if m[3].endswith("N") else "")
            if what == "raman":
                s.raman(raw, x, y, label=raw, **k)
            elif what == "infrared":
                s.ir(raw, x, y, label=raw, **k)
            else:
                s.add(raw, "reflectance", x, y, unit="nm", kind="reflectance", label=raw, **k)


@adapter("glass_lightning")
def _(s):
    """Codes 25 and 40 are minerals struck by a 25 or 40 kA discharge: glassy, so they are not filed as the mineral. Only unstruck powder gets the name."""
    for sh, d in sheets(files(s.sid, "xlsx")[0]).items():
        if d.shape[0] < 100:
            continue
        i = next(i for i in range(8) if any(str(v).strip() == "Iobs" for v in d.iloc[i]))
        mineral, name = sh.split()[0].lower(), None
        for j in range(d.shape[1]):
            if isinstance(d.iloc[i - 1, j], str):
                name = d.iloc[i - 1, j]
            if str(d.iloc[i, j]).strip() == "v" and name:
                struck = re.search(r"(25|40)", name)
                s.raman(f"{mineral}, struck by a {struck[1]} kA discharge" if struck else mineral, *cols(d, j, j + 1, i + 1), label=mineral, family="crystalline", instrument="Raman microscope (Alabama)", sample=name, raw_file=f"{sh}#{name}", basis="doubtful" if struck else "known_material", prep=f"struck by a {struck[1]} kA discharge" if struck else "powder, not struck")


@adapter("olivine_pressure")
def _(s):
    """Lines move with pressure, so only runs below 2 GPa stand for the mineral in air; the others are left out."""
    for n, b in members(files(s.sid, "zip$")[0], r"GPa.*\.txt$"):
        g = re.search(r"(Fo(\d+))?(Fa(\d+))?_(\d+\.\d+)GPa", n)
        if float(g[5]) > 2:
            continue
        fo = float(g[2] or 0)
        s.raman("forsterite" if fo == 100 else "fayalite" if fo == 0 else f"olivine Fo{fo:g}", *xy(dec(b)), label="forsterite" if fo == 100 else "fayalite" if fo == 0 else "olivine", family="crystalline", instrument="Raman in a diamond cell", sample=f"Fo{fo:g}", raw_file=n.split("/")[-1], cond=dict(pressure_GPa=float(g[5])))


_z("fdm_aged", 20392350, "Depth-resolved photo-oxidation of 3D printed polymers PLA, ABS, PETG, HIPS and PC", ["Jan Tomáštík"], "Czech Academy of Sciences")
_z("pla_drawn", 15237061, "Unveiling the Amorphous Phase Contribution to Shear Piezoelectric Properties of Polylactide (GENEPI project, data set 1)", ["Hui Shen", "Sébastien Charlon", "Cédric Samuel"], "IMT Nord Europe")
_z("wpc_outdoor", 14603552, "Changes in Wood Plastic Composite Properties (MicroWPC project)", ["Lotārs Olivers Vasiļjevs", "Roze Zabarovska", "Eva Guļevska", "Dace Cirule", "Errj Sansonetti", "et al."], "Latvian State Institute of Wood Chemistry")
_z("pbt_annealed", 20339374, "Synthesis of high-Tm poly(butylene terephthalate)s", ["Steffen Weidner", "Hans R. Kricheldorf", "Paul Buijsen"], "BAM, Berlin")
_z("regolith_midir", 13308246, "Mid-Infrared Reflectance and Emissivity Spectra of High Porosity Regoliths", ["Audrey Martin", "Joshua Emery", "Mark Loeffler", "Kerri Donaldson Hanna"], "University of Central Florida and Northern Arizona University")
_z("pyroxene_relab", 7805671, "Intermediate Infrared Spectroscopy of Pyroxene", ["Christopher H. Kremer", "John F. Mustard", "Carle M. Pieters"], "RELAB, Brown University")


@adapter("fdm_aged")
def _(s):
    """White and black printing filament, new and after 3872 or 7744 h under ultraviolet light. Read out of the Origin projects with tools/opj_dump.cpp."""
    for r in pd.read_parquet(files(s.sid, "curves")[0]).itertuples():
        p = {"PLA": "PLA", "ABS": "ABS", "ASA": "ASA", "PETG": "PETG"}[r.polymer]
        k = dict(label=p, family="polymer", sample=f"{p} {r.colour}", raw_file=f"{r.kind}#{r.sheet}", form="printed part", prep=f"{r.colour} filament, 3D printed" + (f", light aged {r.hours} h" if r.hours else ""))
        c = dict(baseline="subtracted by the source")
        if r.kind == "infrared":
            s.ir(f"{p}, {r.colour}", r.x, r.y, instrument="FTIR, ATR (Czech Academy of Sciences)", cond=dict(mode="ATR", correction="advanced ATR", **c), **k)
        else:
            s.raman(f"{p}, {r.colour}", r.x, r.y, instrument="Raman (Czech Academy of Sciences)", cond=dict(laser_power_mW=r.power_mW, **c), **k)


@adapter("pla_drawn")
def _(s):
    """Amorphous PLA stretched above its glass transition."""
    b = sheets(files(s.sid, "raw datas")[0])
    for sh in ("DSC data", "FTIR data"):
        d = b[sh]
        for j in range(2, d.shape[1]):
            e = re.search(r"=([\d.]+)", str(d.iloc[1, j]))[1]
            k = dict(label="PLA", family="polymer", sample=f"PLA {e}", raw_file=f"{sh}#{j}", form="film", prep="amorphous film" if e == "1.00" else f"amorphous film stretched {e} times")
            x, y = cols(d, 1, j, 2)
            if sh.startswith("DSC"):
                s.dsc("PLA film", x, y, kind="heat flow, unit not stated", instrument="DSC, model not stated (IMT)", cond=dict(segment="heating", exotherm_direction=None), **k)
            else:
                s.ir("PLA film", x, y, instrument="FTIR, transmission (IMT)", **k)


@adapter("wpc_outdoor")
def _(s):
    """Wood and polypropylene; the wood was heat treated (HT) or not (UT), rPP is recycled."""
    for sh, d in sheets(files(s.sid, "ATR_FTIR")[0]).items():
        g = re.match(r"(HT1|HT2|UT)-(r?)PP (\d) year", sh)
        for j in (1, 2, 3):
            state = str(d.iloc[1, j])
            if state == "nan":
                state = str(d.iloc[1, j - 1])
            side = {1: "new", 2: "north side", 3: "south side"}[j]
            s.ir(f"wood and {'recycled ' if g[2] else ''}polypropylene composite", *cols(d, 0, j, 2), family="polymer", instrument="FTIR, ATR (Riga)", sample=f"{g[1]} {g[2]}PP", raw_file=f"{sh}#{j}", mix="filled_polymer", comp={"PP": None, "wood": None},
                 prep=("heat treated wood" if g[1] != "UT" else "untreated wood") + (f", {g[3]} years outdoors, {side}" if j > 1 else ", new"), cond=dict(mode="ATR"))


@adapter("pbt_annealed")
def _(s):
    """PBT made in the laboratory and annealed as powder, so it can melt above the usual 223 deg C."""
    for f in files(s.sid, r"\.txt$"):
        t = f.read_bytes().decode("latin1")
        if "Kurvenwerte" not in t:
            continue
        a = np.array([[float(v.replace(",", ".")) for v in l.split()] for l in t.splitlines() if re.match(r"\s+\d+\s+\d+\s+-?[\d,]+\s+-?[\d,]+\s+-?[\d,E-]+\s*$", l)])
        m = re.search(r"([\d,]+) mg", t)
        m = float(m[1].replace(",", ".")) if m else np.nan
        T, y = a[:, 2], a[:, 4] / m
        turn = [0] + [i for i in range(1, len(T) - 1) if (a[i, 3] - a[i - 1, 3]) * (a[i + 1, 3] - a[i, 3]) < 0] + [len(T)]
        n = 0
        for i, j in zip(turn, turn[1:]):
            if j - i > 200 and abs(T[j - 1] - T[i]) > 60:
                up = T[j - 1] > T[i]
                n += up
                s.dsc(f"PBT ({f.stem})", T[i + 20:j], y[i + 20:j], label="PBT", family="polymer", instrument="Mettler Toledo DSC (BAM)", sample=f.stem, raw_file=f"{f.name}#{i}", prep="own synthesis, annealed in the solid state",
                      cond={"segment": "heating" if up else "cooling", "exotherm_direction": "up", "read_from_heat": n if up else None, "sample_mass_mg": m})


@adapter("regolith_midir")
def _(s):
    """Mineral powders diluted with salt grains to make them porous; measured warm, so emissivity goes in as its own kind."""
    for f in files(s.sid, r"^(OLV|PYX).*_[ra]\.txt$"):
        m, lo, hi, por, w = f.stem.split("_")
        a = table(dec(f.read_bytes()))
        name = {"OLV": "olivine", "PYX": "pyroxene"}[m]
        s.ir(name, 1e4 / a[:, 0], a[:, 1], kind="reflectance" if w == "r" else "emissivity", label=name, family="crystalline", instrument="FTIR, " + ("reflection" if w == "r" else "emission"), sample=f"{m} {lo}-{hi} {por}", raw_file=f.name, form="powder", prep=f"grains {lo}-{hi} um, bed porosity {por} %", cond=dict(mode="surface reflection" if w == "r" else "emission"))


@adapter("pyroxene_relab")
def _(s):
    """Meteorite and earth pyroxenes and synthetic ones; joined spectra where the source has them. The USGS sheets are left out, we hold that library."""
    for f in files(s.sid, r"txt$"):
        t = dec(f.read_bytes())
        a = table(t)
        name = f.stem.split("__")
        s_id = re.search(r"Spectrum\s+(\S+)/(\S+)", t)
        if s_id is None or len(a) < 50:
            continue
        s.add("pyroxene, " + ("synthetic" if name[0] == "Synthetic" else name[1].lower() if name[1] != "Terrestrial" else {"CPX": "clinopyroxene", "OPX": "orthopyroxene"}[name[2]]), "reflectance", a[:, 0] * 1000, a[:, 1], unit="nm", kind="reflectance", label="pyroxene", family="crystalline",
              instrument="RELAB (Brown University)", sample=s_id[1], raw_file=f.name, form="powder")


_dep("hdpe_raman_surrey", "https://doi.org/10.6084/m9.figshare.28816238", "Raman microscopy of high-density polyethylene: rapid mapping of crystallinity domains", ["Sian Franklin", "Henryk Herman", "Rachida Bance-Soualhi", "Carol Crean", "John Varcoe"], "University of Surrey", quote=NREL_QUOTE)


@adapter("hdpe_raman_surrey")
def _(s):
    """One HDPE at four laser colours and four powers. The maps are left out: thousands of spots on the same piece."""
    for n, b in members(files(s.sid, "Figure 2")[0], r"\d+ - LP\d+( RPT)?\.txt$"):
        g = re.search(r"(\d+) - LP(\d+)", n)
        s.raman("HDPE", *xy(dec(b)), label="HDPE", family="polymer", instrument=f"Renishaw Raman microscope, {g[1]} nm", sample="HDPE", raw_file=n.split("/")[-1], cond=dict(laser_wavelength_nm=float(g[1]), laser_power_percent=float(g[2])))


_dep("pigments_granada", "https://doi.org/10.6084/m9.figshare.28639103", "Database of DRIFTS and hyperspectral imaging spectra of pigments and dyes for historical document analysis", ["Anna Sofia Reichert", "Ana Belén López-Baldomero", "Francisco Moronta-Montero", "Ana López-Montes", "Eva María Valero", "Carolina Cardell"], "University of Granada", quote=NREL_QUOTE, paper="10.1007/s00216-025-05948-3")
_dep("bed_minerals", "https://doi.org/10.6084/m9.figshare.1536469", "BED Emissivity Spectral Library", ["Alessandro Maturilli"], "German Aerospace Center (DLR), Berlin", quote=NREL_QUOTE)

BINDER = {"GA": "gum arabic", "EG": "egg glair"}


@adapter("pigments_granada")
def _(s):
    """Pigment powders, and the same pigments painted with a binder on paper or parchment: the binder and the sheet show in the spectrum too, so both stay in prep and a painted mineral is filed as paint, not as the mineral."""
    for n, b in members(files(s.sid, "spectra.zip$")[0], r"(?i)csv$"):
        f = n.split("/")[-1][:-4]
        t = dec(b)
        x, y = xy(t.replace(",", ".").replace(";", " ") if ";" in t else t.replace(",", " "))
        g = re.match(r"(\d+)([AB])-(DRIFTS|HSI_VNIR|HSI_SWIR)-(.*?)(?:-(GA|EG))?-(Paper|Parchment)$", f)
        if g:
            name, sheet = g[4], g[6].lower()
            only = name in ("Egg glair", "Gum arabic")
            prep = f"on {sheet}" if only or not g[5] else f"painted with {BINDER[g[5]]} on {sheet}"
        else:
            name, prep = re.sub(r"^(Pigment|Dye)_|-(Paper|Parchment)$", "", f), "dry powder"
        mixed = re.match(r"(Mixture|Superposition) of ", name)
        base = re.sub(r"[ -]*\(?(extra )?(coarse|medium|fine)\)?$|\(type i\)", "", name.lower()).strip().replace("lead tin", "lead-tin")
        k = dict(label="paint layer" if g and not only else base, family="binder" if g and only else "pigment or paint", sample=f"{name} {prep}", raw_file=n, mix="pigment_mixture" if mixed else None, form="powder" if not g else "paint layer", prep=prep + (f", {m[0]} grains" if (m := re.search(r"(extra )?(coarse|medium|fine)", name.lower())) else ""))
        if g and g[3].startswith("HSI"):
            s.add(name, "reflectance", x, y, unit="nm", kind="reflectance", instrument=f"hyperspectral camera, {g[3][4:]} (Granada)", **k)
        else:
            s.ir(name, x, y, kind="diffuse reflectance, scale not stated", instrument="FTIR, diffuse reflection (Granada)", cond=dict(mode="diffuse reflection"), **k)


@adapter("bed_minerals")
def _(s):
    """Heat given off by warm mineral powders. Emission dips where absorption peaks, so these don't match absorbance spectra."""
    for n, b in members(files(s.sid, "zip$")[0], r"emiss_.*txt$"):
        g = re.match(r"emiss_(.*?)_?(180c)?_?(\d+)_(\d+)\.txt$", n.split("/")[-1])
        if not g:
            continue
        a = table(dec(b))
        ok = a[:, 0] > 200
        name = re.sub(r"(_[ab]|_grey|_red|_white|_brown|_green|_k1|_mk1|_common|_basaltic|\d+)$", "", g[1]).replace("_", " ").replace("mellilite", "melilite").replace("hyperstene", "hypersthene")
        rock = re.match(r"anorthosite|.*glass|leucitite|neph.*-|nephelinite|palagonite|salten|tektite|mel.*-|peridote", name)
        s.ir(name, a[ok, 0], a[ok, 2], kind="emissivity", label=name, family="crystalline" if not rock else "soil or rock mixture", instrument="FTIR, emission (DLR Berlin)", sample=g[1], raw_file=n.split("/")[-1], form="powder", prep=f"grains {g[3]}-{g[4]} um", temp=180 if g[2] else None, cond=dict(mode="emission"))


_dep("uftir_tamu", "https://doi.org/10.6084/m9.figshare.29911817", "Microplastic Micro-FTIR Spectra (Adaptable Microplastics Classification Using Similarity Learning)", ["Justin Smolen", "Gavin Moore", "Nicholas D. Perez", "Karen L. Wooley"], "Texas A&M University", quote=NREL_QUOTE)
SHORT = {"Ethylene-vinyl acetate": "EVA", "Polyethylene": "PE", "Polypropylene": "PP", "Polyurethane": "PU", "Nylon": "nylon (type not stated)", "Polymethyl methacrylate": "PMMA", "Polystyrene": "PS", "Polycarbonate": "PC", "Polyvinyl chloride": "PVC", "Phenoxy resin": "phenoxy resin", "Polylactic acid": "PLA",
         "Polyphenylene sulfide": "PPS", "Silicone": "silicone", "Polyoxymethylene": "POM", "Cellulose acetate": "cellulose acetate", "Polyethylene/butylene terephthalate": "PET"}


@adapter("uftir_tamu")
def _(s):
    """Ground plastic on a filter, seen by an infrared camera; each record is the mean of a twelfth of a group's pixels (tools/uftir_means.py)."""
    t = pd.read_csv(files(s.sid, "sample_types")[0]).drop_duplicates("sample_name").set_index("sample_name")
    for r in pd.read_parquet(files(s.sid, "parquet$")[0]).itertuples():
        q = t.loc[r.file]
        d = re.sub(r" run\d$|^\w+(?: \w+)? #\d+$", "", q.details).strip()
        name = SHORT.get(q.ptype) or {"BSF_fragments": "insect fragments", "Cotton": "cotton", "Sand_large": "sand", "Sand_small": "sand"}.get(r.file, d)
        for w, e in ((r"(?i)nylon 6/6", "PA66"), (r"(?i)nylon 6/12", "PA612"), (r"(?i)nylon 11", "PA11"), (r"(?i)nylon 12", "PA12"), (r"(?i)nylon 6$", "PA6"), (r"HDPE", "HDPE"), (r"LDPE", "LDPE"), (r"UHMW", "UHMWPE"), (r"PETG", "PETG"), (r"^PBT", "PBT"), (r"CPVC", "CPVC"),
                     (r"Styrene/Acrylonitrile", "SAN"), (r"^ABS", "ABS"), (r"^ASA", "ASA"), (r"TPU", "TPU")):
            if re.search(w, str(q.details)):
                name = e
                break
        aged = "UV" if "UV_deg" in r.file else "heat" if "therm" in r.file else None
        s.ir(f"{name} ({q.details})", r.x, r.y, label=name, family=None if q.ptype == "Non-Plastic" else "polymer", instrument="infrared microscope with camera (Texas A&M)", sample=re.sub(r"-\d$", "", r.file), raw_file=f"{r.file}#{r.part}", form="fibre" if "fiber" in r.file.lower() or r.file == "Cotton" else "particle",
             prep="small pieces on a filter" + (", strong filter background" if q.filter_type.startswith("high") else "") + (f", aged by {aged}" if aged else ""), cond=dict(mode="transmission through a filter, as far as stated", pixels_averaged=r.pixels))
