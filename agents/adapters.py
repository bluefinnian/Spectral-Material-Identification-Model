"""One adapter per source. Each reads raw files and calls Sink.ir/raman/dsc/tga/add."""
import csv, io, json, re, zipfile, zlib
from pathlib import Path
import numpy as np, pandas as pd
from .registry import SOURCES
from .vocab import classify
from .harvest import RAW, adapter, dec, dsc_cond, files, members, netzsch, num, ramps, table, xy

xl = lambda p, **k: pd.read_excel(p, header=None, **k)
stem = lambda p: re.sub(r"(\.(txt|csv|dpt|xlsx?|json))+$", "", str(p).split("/")[-1], flags=re.I)


def wide(df, start, header):
    """(column, x, y) for sheets holding x/y pairs side by side; header row carries the sample name over x."""
    for j in range(df.shape[1] - 1):
        name = df.iat[header, j]
        if isinstance(name, str) and name.strip():
            yield name.strip(), df.iloc[start:, j].map(num).to_numpy(), df.iloc[start:, j + 1].map(num).to_numpy()


# ================================================================ infrared
@adapter("ftir_plastics")
def _(s):
    for res in (8, 4):
        z = zipfile.ZipFile(files(s.sid)[0])
        name = f"FTIR-PLASTIC-c{res}/FTIR_PLASTIC_c{res}.csv"
        d = pd.read_csv(z.open(name))
        X, Y = d.iloc[:, 6::2].to_numpy(float), d.iloc[:, 7::2].to_numpy(float)
        for i, (ide, pol, smp) in enumerate(d[["IDE", "Polymer", "Sample"]].itertuples(index=False)):
            # both resolutions scan the same numbered sample, so they share a sample_id
            s.ir(pol, X[i], Y[i], kind="transmittance %", instrument="Jasco FT/IR PRO 4X", sample=f"{pol}-{smp}",
                 raw_file=f"{files(s.sid)[0].name}::{name}#{ide}", cond=dict(resolution_cm1=res, scans=32))


@adapter("ftir_filter")
def _(s):
    names = ["Acrylic", "Cellulose", "ENR", "EPDM", "HDPE", "LDPE", "Nylon", "PBAT", "PBS", "PC", "PEEK", "PEI", "PET", "PLA", "PMMA", "POM",
             "PP", "PS", "PTFE", "PU", "PVA", "PVC"]
    f = files(s.sid, r"Dataset.*csv")[0]
    Y = np.loadtxt(f, delimiter=",", dtype="f4")
    assert Y.shape == (1320, 6700)
    x = 650 + 0.5 * np.arange(6700)
    for i, y in enumerate(Y):
        # individual specimens are not identified, so all 60 spectra of a type share one sample_id
        s.ir(names[i // 60], x, y, instrument="Thermo Nicolet iS5 (iD7 ATR)", sample=names[i // 60], raw_file=f"{f.name}#row{i+1}",
             cond=dict(mode="ATR", interference="membrane filter in the beam path (Cytiva Whatman 0.45 um); its bands at 1646, 1280 and 836 cm-1 are those of cellulose nitrate and are stronger than the particle's"))


@adapter("ftir_platereader")
def _(s):
    f = files(s.sid, "databasedata")[0]
    z = zipfile.ZipFile(f)
    m = pd.read_csv(z.open("databasedata/Metadata_raw.csv"), encoding="utf-8", encoding_errors="replace", low_memory=False).drop_duplicates("SpectrumID").set_index("SpectrumID")
    d = pd.read_csv(z.open("databasedata/spread_os.csv"))
    x = d.iloc[:, 0].to_numpy(float)
    for c in d.columns[1:]:
        if c not in m.index:
            s.dups.append(("no metadata", c, f.name))
            continue
        r = m.loc[c]
        mode = c.split("_")[0]
        inst = {"ATR": "Bruker FTIR, ATR accessory", "Reflectance": "Bruker FTIR + HTS-XT plate reader, reflectance", "Transmission": "Bruker FTIR + HTS-XT plate reader, transmission"}[mode]
        known = str(r.get("Notes", "")) + str(r.get("Source", ""))
        s.ir(r.SpectrumIdentity, x, d[c].to_numpy(float), kind={"ATR": "absorbance (ATR)", "Reflectance": "absorbance (transflectance)", "Transmission": "absorbance"}[mode],
             instrument=inst, sample=f"particle-{r['ID']}", raw_file=f"{f.name}::databasedata/spread_os.csv#{c}", cond=dict(mode=mode, colour=r.get("Color") if isinstance(r.get("Color"), str) else None),
             basis="known_material" if "nan" != known.replace("nan", "", 1) and isinstance(r.get("Source"), str) else "expert_assignment")


@adapter("ftir_agri")
def _(s):
    f = files(s.sid)[0]
    # The metadata sheet lists matches by an upload index ("0.csv"), not by spectrum file, so labels cannot be tied to
    # spectra. The spectra enter unlabelled rather than with a guessed identity.
    for n, b in members(f, r"\.csv$"):
        x, y = xy(dec(b), 1)
        s.ir("not stated (file cannot be linked to its library match)", x, y, kind="transmittance %", instrument="FTIR, model not stated (agricultural microplastics study)", sample=stem(n),
             raw_file=f"{f.name}::{n}", basis="library_match", cond=dict(mode="ATR", matrix=n.split("/")[1]))


@adapter("ftir_rusanda")
def _(s):
    f = files(s.sid)[0]
    lab = {}
    for n, b in members(f, "top matches"):
        d = pd.read_csv(io.BytesIO(b))
        lab |= {str(a).replace("_0000.csv", ""): (i, v) for a, i, v in zip(d.file_name, d.spectrum_identity, d.match_val)}
    for n, b in members(f, r"_processed\.csv$"):
        x, y = xy(dec(b), 1)
        i, v = lab.get(stem(n).replace("_processed", ""), ("not stated", None))
        s.ir(re.sub(r"^\(.*?\)\s*|__.*", "", str(i)), x, y, kind="processed by Open Specy (baseline, min-max)", instrument="ATR-FTIR, model not stated (Rusanda study)", sample=stem(n),
             raw_file=f"{f.name}::{n}", basis="library_match", cond=dict(mode="ATR", library_match_correlation=v))


@adapter("ftir_metalloid")
def _(s):
    f = files(s.sid)[0]
    d = xl(f)
    h = next(i for i in range(6) if "Wavenumber" in str(d.iat[i, 1]))
    x = d.iloc[h + 1:, 1].map(num).to_numpy()
    for j in range(2, d.shape[1]):
        n = d.iat[h, j]
        if isinstance(n, str):
            s.ir(n.split("_")[0], x, d.iloc[h + 1:, j].map(num).to_numpy(), kind="absorbance, scaled to maximum", instrument="FTIR, model not stated (metal(loid) study)", sample=n,
                 raw_file=f"{f.name}#{n}", cond=dict(form={"MAT": "finished material", "PEL": "pellet", "RPEL": "recycled pellet"}.get(n.split("_")[1])))


@adapter("ftir_pllatap")
def _(s):
    for f in files(s.sid, r"FTIR Data"):
        tap = re.search(r"TAP(\d+)", f.name)
        w = {"01": .1, "02": .2, "04": .4, "06": .6, "08": .8, "1": 1.0}[tap[1]] if tap else 0
        x, y = xy(dec(f.read_bytes()), 2)
        s.ir("PLLA", x, y, label="PLA", kind="transmittance %", instrument="PerkinElmer FTIR (Spectrum export)", sample=f"TAP{w}", raw_file=f.name, cond=dict(additive="TAP nucleating agent", additive_level_from_file_name=w))


# ================================================================ raman
@adapter("raman_raspi")
def _(s):
    m = pd.read_csv(files(s.sid, "metadata")[0], encoding="utf-8-sig").set_index("Spectra ID")
    f = files(s.sid, "raw")[0]
    rows = list(csv.reader(open(f, encoding="utf-8-sig")))[1:]
    for a, b in zip(rows[::2], rows[1::2]):
        r = m.loc[a[0]] if a[0] in m.index else None
        las = None if r is None else r["Laser (nm)"]
        pol = re.sub(r"poly ?\((.*?)\)", r"poly(\1)", r["Plastic Type"]) if r is not None else re.match(r"[A-Za-z]+", a[0])[0]
        s.raman(pol, [num(v) for v in a[2:]], [num(v) for v in b[2:]], instrument=f"Renishaw inVia-type microscope, {las} nm", sample=re.sub(r"[a-z]+$", "", a[0]), raw_file=f"{f.name}#{a[0]}",
                cond=dict(laser_nm=las, grating=None if r is None else r["Diffraction Grating (mm/line)"], colour=None if r is None else r["Colour"], origin=None if r is None else r["Origin"]))


@adapter("raman_agh")
def _(s):
    for f in files(s.sid, r"zip$"):
        pol = f.stem.split("-", 1)[1]
        for n, b in members(f, r"\.txt$"):
            t = dec(b)
            a = table(t[t.index("Pixel;"):].split("\n", 1)[1], ";")
            g = lambda k: (re.search(k + r";([^\n\r]*)", t) or [0, ""])[1]
            s.raman(pol, a[:, 3], a[:, 7], kind="counts, dark subtracted", instrument="B&W Tek BWS465-785S (785 nm handheld)", sample=stem(n).split("_")[0], raw_file=f"{f.name}::{n}",
                    cond=dict(laser_nm=785, laser_power_pct=num(g("laser_powerlevel")), integration_ms=num(g("intigration times\\(us\\)")) / 1000))


@adapter("raman_mpsl")
def _(s):
    f = files(s.sid)[0]
    for n, b in members(f, r"(?<!Read me -)\.txt$"):
        x, y = xy(dec(b))
        s.raman(stem(n), x, y, kind="processed (library spectrum)", instrument="Raman, model not stated (Microplastic Solution Library)", sample=stem(n), raw_file=f"{f.name}::{n}")


@adapter("raman_selfbuilt")
def _(s):
    solvents = {"aceton": "acetone", "chloroform": "chloroform", "cyclohexan": "cyclohexane", "etanol": "ethanol", "methanol": "methanol"}
    inst = "self-built Raman spectrometer (Zenodo 21536105)"
    for f in files(s.sid, r"\.(csv|txt)$"):
        n = re.sub(r"-[\d!].*|-baseline", "", stem(f))
        x, y = xy(dec(f.read_bytes()), 1 if f.suffix == ".csv" else 0)
        s.raman(solvents.get(n, n), x, y, label={"ultra.high.PE": "UHMWPE"}.get(n), instrument=inst, sample=n.upper(), raw_file=f.name)
    for f in files(s.sid, r"xlsx$"):
        for n, d in pd.read_excel(f, sheet_name=None, header=None).items():
            if d.empty:
                continue
            s.raman(n, d.iloc[:, 0].map(num), d.iloc[:, 1].map(num), instrument=inst, sample=n.upper(), raw_file=f"{f.name}#{n}")


@adapter("rod")
def _(s):
    for f in files(s.sid, r"rod$"):
        t = f.read_text(encoding="utf-8", errors="replace")
        g = lambda k: next((a or b or c for a, b, c in re.findall(r"^" + re.escape(k) + r"\s+(?:'([^']*)'|\"([^\"]*)\"|(\S+))", t, re.M)), None)
        blk = re.search(r"loop_\s+((?:_raman_spectrum\.\S+\s+)+)([\s\S]*?)(?=\n(?:loop_|_|#|data_)|\Z)", t)
        if not blk:
            s.dups.append(("no spectrum block", f.stem, f.name))
            continue
        cols = blk[1].split()
        a = np.array([num(v) for v in blk[2].split()])
        a = a[:len(a) // len(cols) * len(cols)].reshape(-1, len(cols))
        name = next((v.strip() for v in map(g, ("_chemical_name_mineral", "_chemical_name_common", "_chemical_name_systematic", "_chemical_formula_sum")) if v and v not in ("?", ";", ".")), f.stem)
        sim = (g("_raman_determination_method") or "").lower() not in ("experimental", "")
        las = g("_raman_measurement_device.excitation_laser_wavelength")
        s.raman(name, a[:, cols.index("_raman_spectrum.raman_shift")], a[:, cols.index("_raman_spectrum.intensity")],
                instrument=" ".join(v for v in (g("_raman_measurement_device.company"), g("_raman_measurement_device.model")) if v and v != "?") + f" @ {g('_raman_measurement_device.location') or 'location not stated'}",
                sample=f.stem, raw_file=f.name, simulated=sim, basis="known_material", family="crystalline", cond=dict(laser_nm=num(las) if las else None, formula=g("_chemical_formula_sum"), doi=g("_journal_paper_doi"), method=g("_raman_determination_method")))


# ================================================================ reflectance (never mixed with transmission IR)
@adapter("usgs_splib07")
def _(s):
    f = files(s.sid)[0]
    z = zipfile.ZipFile(f)
    n = [i for i in z.namelist() if i.endswith(".txt")]
    rd = lambda i: np.array([num(v) for v in z.read(i).decode("latin1").splitlines()[1:]])
    wl = {}
    for i in n:
        m = re.search(r"splib07a_Wavelengths_(ASD|AVIRIS|BECK|NIC4)", i)
        if m:
            wl[m[1]] = rd(i)
    fam = dict(ChapterM_Minerals="crystalline", ChapterA_ArtificialMaterials=None, ChapterC_Coatings=None, ChapterO_OrganicCompounds=None, ChapterS_SoilsAndMixtures="soil or rock mixture", ChapterV_Vegetation="vegetation", ChapterL_Liquids="liquid")
    full = dict(BECK="Beckman 5270", ASD="ASD FieldSpec", NIC4="Nicolet Magna 760 FTIR", AVIRIS="AVIRIS")
    for i in n:
        ch = i.split("/")[1]
        if ch not in fam:
            continue
        m = re.match(r"splib07a_(.*)_(BECK|ASD|NIC4|AVIRIS)([A-Z]*)([a-z]+)_([AR]REF|RTGC|TRAN)", stem(i))
        if not m:
            s.dups.append(("name not parsed", stem(i), f.name)); continue
        y = rd(i)
        x = wl[m[2]]
        y = np.where(y < -1e30, np.nan, y)
        nm = m[1].replace("Plastic_", "").split("_")[0] if m[1].startswith("Plastic_") else re.split(r"[_ ]", m[1])[0]
        s.add(m[1], "reflectance", x * 1000, y, label=nm, family=fam[ch], unit="nm", kind={"AREF": "absolute reflectance", "RREF": "relative reflectance"}.get(m[5], m[5]), instrument=full[m[2]], sample=m[1],
              raw_file=f"{f.name}::{i}", cond=dict(chapter=ch, conversion="none: kept as reflectance, wavelength in nm; deleted channels removed", purity_code=m[4]))


@adapter("refl_vnir_mp")
def _(s):
    for f in files(s.sid, r"csv$"):
        d = pd.read_csv(f)
        for k, g in d.groupby(["plastic_type", "color", "fraction", "measurement_id"], sort=False):
            s.add(k[0], "reflectance", g.wavelength, g.reflectance, unit="nm", kind="reflectance", instrument="VIS-NIR-SWIR spectroradiometer, model not stated (MSAA3)", sample=f"{k[0]}-{k[1]}-{k[2]}", raw_file=f"{f.name}#{'/'.join(map(str, k))}",
                  cond=dict(colour=k[1], size_fraction=k[2], conversion="none"))


SUBSTRATE = dict(Bu5="soil Bu5", TG="soil TG", W6="soil W6", C="concrete", V="oak leaves", DIW="deionised water")


@adapter("refl_mixtures")
def _(s):
    f = files(s.sid, "Reflectance")[0]
    d = pd.read_csv(f)
    for c in d.columns[1:]:
        p = c.split("_")
        k = dict(unit="nm", kind="reflectance, continuum removed, mean of 30", instrument="ASD FSP 350-2500P", raw_file=f"{f.name}#{c}", cond=dict(conversion="none", concentration_basis="w/w"))
        w = num(p[-1].replace("X", ".")) if len(p) > 1 else np.nan
        if len(p) == 3 and w == w and 0 < w < 100 and p[0] in SUBSTRATE:
            s.add(c, "reflectance", d.wavelength, d[c], comp={p[1]: w, SUBSTRATE[p[0]]: 100 - w}, mix="plastic_in_substrate", sample=c, **k)
        else:
            pol = next((q for q in p if q in ("PE", "PET", "PLA", "PP", "PVC", "SBR")), None)
            s.add(c, "reflectance", d.wavelength, d[c], label=pol or "substrate only", family=None if pol else "substrate", sample=c, **k)


@adapter("refl_soil_mp")
def _(s):
    f = files(s.sid, "zip")[0]
    n = next(i for i, _ in members(f, r"splice_corrected_reflectance\.csv"))
    d = pd.read_csv(zipfile.ZipFile(f).open(n), sep=";")
    sp = [c for c in d.columns if c.startswith("spc.")]
    x = np.array([float(c[4:]) for c in sp])
    for r in d.itertuples(index=False):
        r = dict(zip(d.columns, r))
        k = dict(unit="nm", kind="reflectance, splice corrected", instrument="ASD FieldSpec 4 High Resolution", sample=r["SAMPLE_CODE"].rsplit("_", 1)[0], raw_file=f"{f.name}::{n}#{r['SAMPLE_ID']}",
                 cond=dict(size_mm=str(r["SIZE_INTERVALS_mm"]), polymer_mass_mg=num(r["MASS_mg"]), replicate=r["REPLICATE"], conversion="none"))
        y = [num(r[c]) for c in sp]
        if num(r["MASS_mg"]) > 0 and r["POLYMER"] != "ALL":
            s.add(r["POLYMER"], "reflectance", x, y, comp={r["POLYMER"]: None, "soil": None}, mix="plastic_in_substrate", **k)
        elif r["POLYMER"] == "ALL":
            s.add("ALL (five-polymer mix in soil)", "reflectance", x, y, comp={"PP": None, "PVC": None, "PET": None, "PE": None, "soil": None}, mix="plastic_in_substrate", **k)
        else:
            s.add(r["POLYMER"], "reflectance", x, y, **k)


# ================================================================ battery-phase reference set
@adapter("seidb")
def _(s):
    for f, typ in [(files(s.sid, "ATR")[0], "infrared"), (files(s.sid, "Raman")[0], "raman"), (files(s.sid, "XRD")[0], "xrd")]:
        for n, d in pd.read_excel(f, sheet_name=None, header=None).items():
            if "all" in n.lower():
                continue
            x, y = d.iloc[1:, 0].map(num), d.iloc[1:, 1].map(num)
            name = "poly(ethylene oxide)" if "PEO" in n else n
            s.add(name, typ, x, y, unit="deg 2theta" if typ == "xrd" else "cm-1", kind="raw", instrument=f"{typ}, model not stated (battery interphase database)", sample=n, raw_file=f"{f.name}#{n}", cond=dict(simulated=False),
                  family=None if "PEO" in n else "crystalline")


# ================================================================ thermal analysis
def rate(c, d, r):
    return {**c, ("heating_rate_K_min" if d == "heating" else "cooling_rate_K_min"): round(float(r), 1) if r else None, "segment": d}


def ta(s, raw, text, rf, sample, mass_norm=True, **k):
    """TA Instruments Universal Analysis text export, whole programme split into ramps."""
    h = dict(ln.split("\t", 1) for ln in text.splitlines()[:90] if "\t" in ln and not ln.startswith(("OrgMethod", "Xcomment", "Sig")))
    m = num((h.get("Size") or "nan").split("\t")[0])
    prog = [ln.split("\t", 1)[1] for ln in text.splitlines()[:120] if ln.startswith("OrgMethod")]
    pan = re.search(r"Pan: (.*)", text)
    flow = next((float(v[1]) for p in prog if (v := re.search(r"Mass flow ([\d.]+)", p)) and float(v[1]) > 0), None)
    a = table("\n".join(ln for ln in text.splitlines() if re.match(r"^-?[\d.]+(E-?\d+)?[ \t]", ln)))
    c = dict(sample_mass_mg=m, pan_type=pan[1].strip() if pan else None, atmosphere="nitrogen" if "Gas1: Nitrogen" in text else None, gas_flow_ml_min=flow, program="; ".join(prog), modulated="Modulated" in text[:400],
             exotherm_direction=(h.get("Exotherm") or "").strip().lower() or None)
    nth = 0
    for d, i, r in ramps(a[:, 1], a[:, 2], a[:, 0]):
        nth += d == "heating"
        cc = rate(c, d, r)
        cc["read_from_heat"] = nth if d == "heating" else None
        s.dsc(raw, a[i, 1], a[i, 2] / m if m == m else a[i, 2], kind="heat flow W/g" if m == m else "heat flow mW", instrument="TA Instruments " + re.sub(r"\s*V[\d.]+.*", "", h.get("Instrument", "DSC")), sample=sample, raw_file=rf, cond=cc, **k)


@adapter("dsc_al6xxx")
def _(s):
    f = files(s.sid)[0]
    d = json.load(zipfile.ZipFile(f).open("dscorr/6xxx.json"))
    for k, (curve, mech) in d.items():
        s.dsc(f"Al {k.split('_')[0]}", [float(t) for t in curve], list(curve.values()), instrument="DSC, model not stated (DSCorr study)", sample=re.sub(r"-0\d$|_0\d(?=_)", "", k), raw_file=f"{f.name}::dscorr/6xxx.json#{k}",
              cond=dict(segment="heating", temper_code=k.split("_", 1)[1], mechanical_properties=mech))


def _pa(n):
    w = 1 if "CNT" in n else 0
    m = re.search(r"PA66PA6-(\d\d)(\d\d)", n)
    if m:
        return {"PA66": float(m[1]), "PA6": float(m[2])}, w
    m = re.search(r"DE-(\d\d) ?% PA6", n)
    if m:
        return {"PA6": float(m[1]), "PA66": 100 - float(m[1])}, w
    if "MB" in n:
        w = 15
    return {"PA66" if re.search("pa66", n, re.I) else "PA6": 100.0}, w


@adapter("dsc_pa6pa66")
def _(s):
    for f in files(s.sid, "zip$"):
        for n, b in members(f, r"\.txt$"):
            meta, cols, a = netzsch(dec(b))
            comp, cnt = _pa(stem(n))
            c = dsc_cond(meta)
            c["read_from_heat"] = 2 if c.get("program_segment") == 7 else None
            if cnt:
                comp = {k: round(v * (100 - cnt) / 100, 2) for k, v in comp.items()} | {"carbon nanotubes": cnt}
            pure = len(comp) == 1
            s.dsc(next(iter(comp)) if pure else stem(n).replace("ExpDat_", ""), a[:, 0], a[:, 2], instrument=meta["INSTRUMENT"], sample=re.sub(r"-\d$", "", stem(n)), raw_file=f"{f.name}::{n}", cond=c,
                  comp=None if pure else comp, mix=None if pure else "polymer_blend" if {"PA6", "PA66"} <= comp.keys() else "filled_polymer")


@adapter("dsc_pcl")
def _(s):
    for f in files(s.sid, "txt$"):
        ta(s, "PCL", dec(f.read_bytes()), f.name, "PCL")


@adapter("dsc_pla_stereo")
def _(s):
    for f in files(s.sid, "zip$"):
        for n, b in members(f, r"\.txt$"):
            ta(s, "_".join(stem(n).split("_")[:2]), dec(b), f"{f.name}::{n}", "_".join(stem(n).split("_")[:2]), label="PLA")


@adapter("dsc_pdlla15k")
def _(s):
    for n, b in members(files(s.sid)[0], r"DSC_.*\.txt$"):
        ta(s, "PDLLA 15k", dec(b), f"{files(s.sid)[0].name}::{n}", "PDLLA_15K", label="PLA")


@adapter("dsc_p3ht")
def _(s):
    f = files(s.sid)[0]
    for n, seg in (("Data/Figure 2/Figure 2a/Figure 2a.csv", None), ("Data/Figure S2/Figure S2.csv", None)):
        t = dec(zipfile.ZipFile(f).read(n))
        names = [v for v in t.splitlines()[0].split(";") if v.strip()]
        a = pd.read_csv(io.StringIO("\n".join(t.splitlines()[3:])), sep=";", header=None).map(num).to_numpy()
        for j, nm in enumerate(names):
            m = re.search(r"(\d+) ?wt%", nm)
            w = float(m[1]) if m else 0
            s.dsc(nm, a[:, 2 * j], a[:, 2 * j + 1], label="P3HT", comp={"P3HT": 100 - w, "PCBM": w} if w else None, mix="polymer_blend" if w else None, instrument="DSC, model not stated (P3HT/PCBM study)", sample=nm, raw_file=f"{f.name}::{n}#{nm}")


def mettler(text):
    """(curve name, column names, array) for each curve in a Mettler STARe text export."""
    parts = re.split(r"Curve Name:", text)
    for p in parts[1:] if len(parts) > 1 else parts:
        ls = p.splitlines()
        h = next((i for i, ln in enumerate(ls) if re.search(r"\bIndex\b", ln)), None)
        if h is None:
            continue
        cols = re.sub(r"Heat Flow( \.\.\.)?", "HF", ls[h]).split()
        a = table("\n".join(ls[h + 2:]))
        name = next((ln.strip() for ln in ls[:h] if ln.strip() and "Values" not in ln), "")
        yield name, cols, a


def _temp(cols):
    return cols.index("Ts") if "Ts" in cols else cols.index("Tr")


def env(s, f, pol, inst, sample, cond=None):
    t = dec(f.read_bytes())
    # every "Index ..." line starts a curve and the line under it gives the units; a TGA export holds the heat flow too
    heads = list(re.finditer(r"^[ \t]*Index[ \t]+(.*)\r?\n.*\[(.+)\][ \t]*\r?$", t, re.M))
    for h, end in zip(heads, [m.start() for m in heads[1:]] + [len(t)]):
        cols, u, a = ["Index", *h[1].split()], h[2], table(t[h.end():end])
        T, y = a[:, _temp(cols)], a[:, cols.index("Value")]
        if "[%]" in t[:1500] and u != "%":
            continue
        if u == "%":
            back = np.flatnonzero(np.diff(T) < -100) + 1  # several runs follow each other in one export
            for j, i in enumerate(np.split(np.arange(len(T)), back)):
                s.tga(pol, T[i], y[i], instrument=inst, sample=sample, raw_file=f.name, cond=dict(cond or {}, run_in_file=j + 1))
        else:
            tt = a[:, cols.index("t")] / 60 if "t" in cols else None
            nth = 0
            for d, i, r in ramps(T, y, tt):
                nth += d == "heating"
                s.dsc(pol, T[i], y[i], kind="heat flow mW", instrument=inst, sample=sample, raw_file=f.name, cond=rate(dict(cond or {}, read_from_heat=nth if d == "heating" else None), d, r))


@adapter("dsc_pepp_env")
def _(s):
    i = "Mettler Toledo (STARe export), environmental PE/PP study"
    for f in files(s.sid, r"^(DSC|TGA).*txt$"):
        pol = "PP" if "PP" in f.name else "PE"
        env(s, f, pol, i, re.sub(r"^(DSC|TGA)_| \d+K_min", "", stem(f)))
    for f in files(s.sid, r"^FTIR.*xlsx$"):
        for n, d in pd.read_excel(f, sheet_name=None, header=None).items():
            s.ir("PP" if "PP" in f.name else "PE", d.iloc[:, 0].map(num), d.iloc[:, 1].map(num), instrument="FTIR, model not stated (environmental PE/PP study)", sample=f"{stem(f)[5:]}-{n}", raw_file=f"{f.name}#{n}", cond=dict(weathered=True))


@adapter("dsc_cups")
def _(s):
    for f in files(s.sid, r"^(DSC|TGA).*txt$"):
        env(s, f, "PLA" if "PLA" in f.name else "PP", "Mettler Toledo (STARe export), cup ageing study", re.sub(r"^(DSC|TGA)_", "", stem(f)))
    for f in files(s.sid, r"^FTIR"):
        a = table(dec(f.read_bytes()), ";")
        s.ir("PLA" if "PLA" in f.name else "PP", a[:, 0], a[:, 1], kind="transmittance %", instrument="FTIR, model not stated (cup ageing study)", sample=stem(f)[5:].strip(), raw_file=f.name)


@adapter("dsc_pet_enz")
def _(s):
    for f in files(s.sid, "txt$"):
        t = dec(f.read_bytes()).splitlines()
        a = pd.read_csv(io.StringIO("\n".join(t[3:])), sep="\t", header=None).map(num).to_numpy()
        for j, (d, h) in enumerate([("heating", 1), ("cooling", None), ("heating", 2)]):
            if a.shape[1] > 2 * j + 1:
                s.dsc("PET", a[:, 2 * j], a[:, 2 * j + 1], kind="heat flow, unit not stated", instrument="DSC, model not stated (PET enzymatic study)", sample=stem(f), raw_file=f"{f.name}#{j}", cond=dict(segment=d, read_from_heat=h))


@adapter("dsc_sodis_pp")
def _(s):
    f = files(s.sid)[0]
    for n, b in members(f, r"\.csv$"):
        d = pd.read_csv(io.StringIO(dec(b)))
        c = {k.lower(): k for k in d.columns}
        t = next((v for k, v in c.items() if "temp" in k), None)
        if t:
            y = d.columns[-1]
            for g, q in d.groupby([k for k in d.columns if k not in (t, y)]):
                s.dsc("PP", q[t], q[y], kind="heat flow, unit not stated", instrument="DSC, model not stated (SODIS PP study)", sample=str(g), raw_file=f"{f.name}::{n}#{g}")


@adapter("dsc_ftpo_rex", "dsc_ftpo_kneader")
def _(s):
    for f in files(s.sid, "txt$"):
        a = table(dec(f.read_bytes()))
        T, y, t = a[:, 3], a[:, 2], a[:, 1] / 60
        nth = 0
        smp = re.sub(r"FTPO_\d+_DSC_|_V\d+$", "", stem(f))
        for d, i, r in ramps(T, y, t):
            nth += d == "heating"
            s.dsc(f"not stated: sample {smp}", T[i], y[i], instrument="Mettler Toledo DSC 2 (Faculty of Polymer Technology)", sample=smp, raw_file=f"{f.name}#{d}{i[0]}", cond=rate(dict(read_from_heat=nth if d == "heating" else None), d, r))


@adapter("dsc_plapha")
def _(s):
    for f in files(s.sid, r"^DSC"):
        seg, h = ("cooling", None) if "cooling" in f.name else ("heating", 1 if "1st" in f.name else 2)
        t = dec(f.read_bytes()).splitlines()
        mat, temp = t[0].split("\t")[1:], t[1].split("\t")[1:]
        a = pd.read_csv(io.StringIO("\n".join(t[3:])), sep="\t", header=None).map(num).to_numpy()
        for j, (m, q) in enumerate(zip(mat, temp)):
            bl = "PHA" in m  # the record does not give the blend ratio in the data file
            side = "bottom" if "bottom" in f.name else "top"
            s.dsc(m, a[:, 0], a[:, j + 1], comp={"PLA": None, "PHA": None} if bl else None, mix="polymer_blend" if bl else None, instrument="NETZSCH DSC (PLA/PHA printing study)", sample=f"{m.strip()}-{q}-{side}", raw_file=f"{f.name}#{j}",
                  cond=dict(segment=seg, read_from_heat=h, bed_temperature=q))
    for f in files(s.sid, r"^XRD"):
        d = pd.read_csv(io.StringIO(dec(f.read_bytes())), sep="\t", header=None)
        for n, x, y in wide(d, 2, 0):
            bl = "PHA" in n
            s.add(n, "xrd", x, y, unit="deg 2theta", kind="counts", comp={"PLA": None, "PHA": None} if bl else None, mix="polymer_blend" if bl else None, instrument="XRD, model not stated (PLA/PHA printing study)", sample=n + ("-bottom" if "bottom" in f.name else "-top"), raw_file=f"{f.name}#{n}")
    f = files(s.sid, r"^TGA")[0]
    a = pd.read_csv(io.StringIO("\n".join(dec(f.read_bytes()).splitlines()[3:])), sep="\t", header=None).map(num).to_numpy()
    s.tga("PLA", a[:, 0], a[:, 1], instrument="TGA, model not stated (PLA/PHA printing study)", sample="PLA", raw_file=f"{f.name}#PLA")
    s.tga("PLA/PHA", a[:, 4], a[:, 5], comp={"PLA": None, "PHA": None}, mix="polymer_blend", instrument="TGA, model not stated (PLA/PHA printing study)", sample="PLA-PHA", raw_file=f"{f.name}#PLA-PHA")


@adapter("dsc_plaphsq")
def _(s):
    def comp(n):
        w = float(m[1].replace("-", ".")) if (m := re.search(r"_([\d-]+)phSQ", n)) else 0
        return ({"PLA": 100 - w, "phSQ": w}, "filled_polymer") if w else (None, None)
    for f in files(s.sid, r"^DSC.*txt$"):
        c, m = comp(f.name)
        a = netzsch(dec(f.read_bytes()))[2]
        if "NONISO" not in f.name and a[0, 0] < 0:  # whole programme exported: keep the hold segment only
            a = a[np.abs(a[:, 0] - num(re.search(r"ISO_(\d+)", f.name)[1])) < 1.0]
        smp = re.search(r"DSC_(.*?)_(ISO|NONISO)", f.name)[1]
        k = dict(comp=c, mix=m, instrument="NETZSCH DSC (PLA/phSQ study)", sample=smp)
        if "NONISO" in f.name:
            for j, (d, h) in enumerate([("heating", 1), ("cooling", None), ("heating", 2)]):
                s.dsc(smp, a[:, 0], a[:, j + 1], raw_file=f"{f.name}#{j}", cond=dict(segment=d, read_from_heat=h, **{("heating" if d == "heating" else "cooling") + "_rate_K_min": 10.0}), **k)
        else:
            s.add(smp, "dsc_isothermal", a[:, 1], a[:, 2], unit="min", kind="heat flow W/g", raw_file=f.name, cond=dict(hold_temperature_C=num(re.search(r"ISO_(\d+)", f.name)[1])), **k)
    for f in files(s.sid, r"^TGA.*txt$"):
        c, m = comp(f.name)
        a = table(dec(f.read_bytes()), ";")
        smp = f.name.split("_")[1]
        s.tga(smp, a[:, 0], a[:, 2 if a.shape[1] > 2 else 1], comp=c, mix=m, instrument="NETZSCH TGA (PLA/phSQ study)", sample=smp, raw_file=f.name, cond=dict(atmosphere="nitrogen", heating_rate_K_min=10.0))


@adapter("dsc_pefpbf")
def _(s):
    def comp(n):
        m = re.search(r"(PEF|PBF)[-_ ]*(?:Kepox|epNR|eK)[-_ ]*(\d+)[-_](\d+)", n, re.I)
        if m:
            return m[1], {m[1]: float(m[2]), "epoxidised natural rubber": float(m[3])}, "polymer_blend"
        m = re.search(r"PEF|PBF", n)
        return (m[0], None, None) if m else ("ENR", None, None)
    for f in files(s.sid, r"^ExpDat"):
        meta, cols, a = netzsch(dec(f.read_bytes()))
        r, c, m = comp(f.name.replace(" - ", "-"))
        cc = dsc_cond(meta)
        cc["read_from_heat"] = 2 if "2gie" in f.name else None
        s.dsc(r, a[:, 0], a[:, 2], comp=c, mix=m, instrument=meta["INSTRUMENT"], sample=re.sub(r"ExpDat_|_2gie.*|_chlod.*|_JS", "", stem(f)), raw_file=f.name, cond=cc)
    for f in files(s.sid, r"dpt$"):
        r, c, m = comp(f.name)
        rows = [re.match(r"([\d]+\.\d+)[.,\s;]+(-?[\d.]+)", ln) for ln in dec(f.read_bytes()).splitlines()]
        a = np.array([[float(q[1]), float(q[2])] for q in rows if q])
        s.ir(r, a[:, 0], a[:, 1], comp=c, mix=m, instrument="Bruker FTIR (OPUS export), PEF/PBF study", sample=stem(f), raw_file=f.name)
    for f in files(s.sid, r"^TGA"):
        r, c, m = comp(f.name.replace(" - ", "-"))
        a = table(dec(f.read_bytes()), "\t")
        s.tga(r, a[:, 0], a[:, 2], comp=c, mix=m, instrument="NETZSCH TGA (PEF/PBF study)", sample=f.name.split("_")[1], raw_file=f.name, cond=dict(atmosphere="nitrogen", heating_rate_K_min=10.0))


def pairs_csv(f, start, header):
    d = pd.read_csv(io.StringIO(dec(f.read_bytes())), header=None, low_memory=False)
    return wide(d, start, header)


@adapter("dsc_rpp")
def _(s):
    for f in files(s.sid, "DSC"):
        h = 1 if "1st" in f.name else 2
        d = pd.read_csv(io.StringIO(dec(f.read_bytes())), header=None, low_memory=False)
        for j in [j for j in range(d.shape[1] - 1) if "Temp" in str(d.iat[3, j])]:  # the name is above either column of its pair
            n = next(str(v).strip() for v in (d.iat[2, j], d.iat[2, j + 1]) if isinstance(v, str))
            x, y = d.iloc[4:, j].map(num), d.iloc[4:, j + 1].map(num)
            s.dsc(f"rPP {n}", x, y, label="PP", kind="heat flow mW/g (as stated)", instrument="DSC, model not stated (recycled PP printing study)", sample=n.replace("rPP ", ""), raw_file=f"{f.name}#{n}", cond=dict(segment="heating", read_from_heat=h))
    for f in files(s.sid, "Raman"):
        d = pd.read_csv(io.StringIO(dec(f.read_bytes())), header=None, low_memory=False)
        for j in range(1, d.shape[1]):
            if isinstance(d.iat[0, j], str):  # names sit above the intensity column
                s.raman("PP", d.iloc[2:, j - 1].map(num), d.iloc[2:, j].map(num), instrument="Raman, model not stated (recycled PP printing study)", sample=d.iat[0, j].replace("rPP ", ""), raw_file=f"{f.name}#{d.iat[0, j]}", cond=dict(recycled=True))


@adapter("dsc_petpc")
def _(s):
    f = files(s.sid)[0]
    for sh, d in pd.read_excel(f, sheet_name=None, header=None).items():
        T, name = None, None
        for j in range(d.shape[1]):
            if isinstance(d.iat[2, j], str) and "temp" in d.iat[2, j].lower():
                T, name0 = d.iloc[3:, j].map(num).to_numpy(), d.iat[0, j]
                name = name0.strip(" .") if isinstance(name0, str) else name
                continue
            if isinstance(d.iat[0, j], str):
                name = d.iat[0, j].strip(" .")
            if not isinstance(d.iat[1, j], str) or T is None:
                continue
            seg = d.iat[1, j].strip()
            p = [q for q in re.split(r"[- ]", name) if q in ("PET", "PBT", "PC")]
            comp = dict.fromkeys(p) | ({"basalt fibre": None} if "BF" in name or "prepreg" in name else {})
            s.dsc(name, T, d.iloc[3:, j].map(num), comp=comp if len(comp) > 1 else None, mix="polymer_blend" if len(comp) > 1 else None, instrument="DSC, model not stated (PET/PC overmoulding study)", sample=f"{name}-{sh.split()[0]}", raw_file=f"{f.name}#{sh}/{name}/{seg}",
                  cond=dict(segment="cooling" if "cool" in seg else "heating", read_from_heat=1 if "1st" in seg else 2 if "2nd" in seg else None))


@adapter("dsc_epoxy_wind")
def _(s):
    for f in files(s.sid, "csv$"):
        meta, cols, a = netzsch(re.sub(r"[‘›]", "°", dec(f.read_bytes())))
        yj = next(i for i, c in enumerate(cols) if c.startswith("DSC"))
        c = dsc_cond(meta)
        for k in ("heating_rate_K_min", "cooling_rate_K_min", "segment"):
            c.pop(k, None)
        tj = next(i for i, q in enumerate(cols) if q.startswith("Time"))
        k = dict(instrument=meta.get("INSTRUMENT", "NETZSCH DSC 214"), sample=meta.get("SAMPLE", stem(f)))
        if "Isotherm" in f.name:
            s.add("epoxy (curing)", "dsc_isothermal", a[:, tj], a[:, yj], unit="min", kind="heat flow W/g", raw_file=f.name, cond=dict(c, hold_temperature_C=num(re.search(r"ISO(\d+)", f.name)[1])), **k)
            continue
        nth = 0
        for d, i, r in ramps(a[:, 0], a[:, yj], a[:, tj]):
            nth += d == "heating"
            s.dsc("epoxy", a[i, 0], a[i, yj], raw_file=f"{f.name}#{d}{i[0]}", cond=rate(dict(c, read_from_heat=nth if d == "heating" else None, curing="Dynamic" in f.name), d, r), **k)


@adapter("dsc_trex")
def _(s):
    f = files(s.sid, "DSC")[0]
    for n, b in members(f, r"\.xls$"):
        nth = 0
        for sh, d in pd.read_excel(io.BytesIO(b), sheet_name=None, header=None).items():
            m = re.match(r"Ramp ([\d,]+) .*to (-?[\d,]+)", sh)
            if sh == "Details":
                det = {str(q[0]).strip().lower(): q[1] for q in d.values.tolist()}
            if m:
                a = d.iloc[3:].map(num).to_numpy()
                h = a[-1, 1] > a[0, 1]
                nth += h
                mass = next((v for q, v in det.items() if "mass" in q and "pan" not in q), None)
                s.dsc(stem(n), a[:, 1], a[:, 2], label="PET", instrument="TA Instruments Discovery DSC2A-00651", sample=stem(n), raw_file=f"{f.name}::{n}#{sh}",
                      cond=dict({("heating" if h else "cooling") + "_rate_K_min": num(m[1])}, segment="heating" if h else "cooling", read_from_heat=nth if h else None, sample_mass_mg=num(re.sub(r"[^\d.,]", "", str(mass)) or "nan"), exotherm_direction=str(det.get("exotherm direction", det.get("exo", ""))) or None))
    f = files(s.sid, "FTIR")[0]
    for n, b in members(f, r"csv$"):
        x, y = xy(dec(b))
        p = stem(n).split("_")[0]
        s.ir(p, x, y, kind="transmittance %", instrument="FTIR, model not stated (T-REX textiles)", sample=stem(n), raw_file=f"{f.name}::{n}", cond=dict(form="fibre"))


@adapter("dsc_epoxy_film")
def _(s):
    runs = pd.read_csv(files(s.sid, "dsc_runs")[0]).set_index("file")
    for f in files(s.sid, r"dsc_(dyn|iso)"):
        d, r = pd.read_csv(f), runs.loc[f.name]
        c = dict(sample_mass_mg=float(r.sample_mass_mg), pan_type=r["pan"], exotherm_direction="up", curing=True)
        k = dict(comp={"epoxy": 37.0, "silica": 63.0}, mix="filled_polymer", instrument="TA Instruments Q2000", sample="build-up film", raw_file=f.name)
        if "iso" in f.name:
            s.add("epoxy film", "dsc_isothermal", d.time_min, d.heat_flow_mW / r.sample_mass_mg, unit="min", kind="heat flow W/g", cond=dict(c, hold_temperature_C=100.0), **k)
        else:
            s.dsc("epoxy film", d.sample_temperature_C, d.heat_flow_mW / r.sample_mass_mg, cond=dict(c, segment="heating", read_from_heat=1, heating_rate_K_min=float(re.search(r"(\d+)Kmin", f.name)[1])), **k)


@adapter("dsc_epoxy_mnp")
def _(s):
    for f in files(s.sid, "txt$"):
        for name, cols, a in mettler(dec(f.read_bytes())):
            if "Ts" not in cols:  # conversion-versus-time curves derived from the runs, not measurements
                continue
            m = re.search(r"EP-MNP-(\w+)-([\d,]+)_(\d+)", name)
            w = num(m[2]) if m else None
            s.dsc("EP-MNP", a[:, _temp(cols)], a[:, cols.index("Value")], kind="heat flow mW", comp={"epoxy": 100 - w, f"magnetic nanoparticles ({m[1]})": w} if m else None, mix="filled_polymer" if m else None, instrument="Mettler Toledo (STARe export), AITIIP",
                  sample=f"{m[1]}-{m[2]}" if m else name, raw_file=f"{f.name}#{name}", cond=dict(segment="heating", heating_rate_K_min=float(m[3]) if m else None, curing=True))


@adapter("dsc_ebeam")
def _(s):
    f = files(s.sid)[0]
    x = pd.read_excel(f, sheet_name=None, header=None)
    for n, a, b in wide(x["Fig04"], 2, 0):
        s.ir(n.split("-")[0], a, b, instrument="FTIR, model not stated (e-beam PP/HDPE study)", sample=n, raw_file=f"{f.name}#Fig04/{n}", cond=dict(dose=n.split("-")[1]))
    for sh in ("Fig14", "Fig15"):
        for n, a, b in wide(x[sh], 2, 0):
            s.add(n.split("-")[0], "xrd", a, b, unit="deg 2theta", kind="counts", instrument="XRD, model not stated (e-beam PP/HDPE study)", sample=n, raw_file=f"{f.name}#{sh}/{n}", cond=dict(dose=n.split("-")[1]))


@adapter("dsc_plapbsu")
def _(s):
    f = files(s.sid)[0]
    for sh, d in pd.read_excel(f, sheet_name=None, header=None).items():
        for j in range(0, d.shape[1] - 1, 2):
            nm = re.sub(r"\\[+-]\(([^)]*)\)", r"\1", str(d.iat[2, j]))
            s.dsc(nm, d.iloc[3:, j].map(num), d.iloc[3:, j + 1].map(num), label="PLA" if nm == "PLA" else "PLA-co-PBSu copolymer", instrument="PerkinElmer-type DSC, model not stated (PLA-co-PBSu study)", sample=f"{sh}-{nm}", raw_file=f"{f.name}#{sh}/{j}",
                  cond=dict(segment="heating", exotherm_direction="down", copolymer=nm != "PLA"))


@adapter("dsc_papado1", "dsc_papado3")
def _(s):
    f = files(s.sid)[0]
    for sh, d in pd.read_excel(f, sheet_name=None, header=None).items():
        for n, x, y in wide(d, 3, 0):
            m = re.search(r"([\d.]+) ?%", n)
            base = "PLA" if n.startswith("PLA") else "PBSu"
            w = float(m[1]) if m else 0
            filler = "biochar" if base == "PBSu" else "biochar (softwood pellet, " + (re.search(r"SWP\d+", n) or [""])[0] + ")"
            s.dsc(n, x, y, label=base, kind="heat flow, normalised", comp={base: 100 - w, filler: w} if w else None, mix="filled_polymer" if w else None, instrument="DSC, model not stated (biochar composite study)", sample=n, raw_file=f"{f.name}#{sh}/{n}",
                  cond=dict(segment="heating", exotherm_direction="down", read_from_heat=1 if "scan 1" in sh else 2 if "scan 2" in sh else None))


def jasco(text):
    return xy(text.split("XYDATA")[-1])


@adapter("dsc_blacktea")
def _(s):
    comp = lambda n: ({"LDPE": 100 - float(m[1]), "black tea waste": float(m[1])}, "filled_polymer") if (m := re.search(r"_(\d+)CBTW", n)) else (None, None)
    for f in files(s.sid, r"^DSC_.*csv$"):
        t = dec(f.read_bytes())
        d = pd.read_csv(io.StringIO(t), sep=";", header=None, names=range(12))
        start = d.index[d[0].astype(str).str.startswith("##")][0]
        c, m = comp(f.name)
        for j in range(d.shape[1]):
            if str(d.at[start, j]).startswith("##"):
                meta = {str(k)[1:]: str(v) for k, v in zip(d.loc[:start, j], d.loc[:start, j + 1]) if str(k).startswith("#")}
                cc = dsc_cond(meta)
                cc["read_from_heat"] = 2 if cc.get("segment") == "heating" else None
                s.dsc(stem(f)[4:], d.loc[start + 1:, j].map(num), d.loc[start + 1:, j + 1].map(num), label="LDPE", comp=c, mix=m, instrument="NETZSCH DSC 204F1 Phoenix", sample=stem(f)[4:], raw_file=f"{f.name}#{j}", cond=cc)
    f = files(s.sid, "FTIR")[0]
    for n, b in members(f, r"txt$"):
        c, m = comp(n)
        s.ir(stem(n)[13:], *jasco(dec(b)), label="black tea waste" if "_BTW" in n else "LDPE", comp=c, mix=m, instrument="Jasco FTIR (Gdansk, biobased LDPE studies)", sample=stem(n)[13:], raw_file=f"{f.name}::{n}")


@adapter("dsc_biolldpe")
def _(s):
    smp = lambda n: re.sub(r"^(DSC_OOT|DSC|FTIR_spectra)_|_[HC]?_?\d( \(\d\))?\.*$", "", stem(n))
    for z, typ in (("^DSC.zip", "dsc"), ("^DSC_OOT", "dsc_oxidation")):
        f = files(s.sid, z)[0]
        for n, b in members(f, r"txt$"):
            meta, cols, a = netzsch(dec(b))
            c = dsc_cond(meta)
            c["read_from_heat"] = 2 if c.get("program_segment") == 7 else None
            yj = next(i for i, q in enumerate(cols) if q.startswith("DSC"))
            s.dsc("LDPE", a[:, 0], a[:, yj], mtype=typ, kind="heat flow W/g" if "mW" in cols[yj] else "DSC signal uV/mg", instrument="NETZSCH DSC 204F1 Phoenix", sample=smp(n), raw_file=f"{f.name}::{n}", cond=c)
    f = files(s.sid, "^FTIR")[0]
    for n, b in members(f, r"txt$"):
        s.ir("LDPE", *jasco(dec(b)), instrument="Jasco FTIR (Gdansk, biobased LDPE studies)", sample=smp(n), raw_file=f"{f.name}::{n}", cond=dict(thermally_aged=not smp(n).endswith("_0")))


@adapter("dsc_pine")
def _(s):
    def comp(n):
        m = re.search(r"(\d+)(FN|PN)", n)
        return ({"PLA": 100 - float(m[1]), {"FN": "fir needles", "PN": "pine needles"}[m[2]]: float(m[1])}, "filled_polymer") if m else (None, None)
    f = files(s.sid, "^DSC")[0]
    for n, b in members(f, r"txt$"):
        c, m = comp(n)
        a = table(dec(b).split("\n", 1)[1], "\t")
        for j, (d, h) in enumerate([("heating", 1), ("cooling", None), ("heating", 2)]):
            s.dsc(stem(n)[4:], a[:, 0], a[:, j + 1], label="PLA", comp=c, mix=m, instrument="NETZSCH DSC (PLA needle-filler study)", sample=stem(n)[4:], raw_file=f"{f.name}::{n}#{j}", cond=dict(segment=d, read_from_heat=h))


@adapter("dsc_pllatap")
def _(s):
    f = files(s.sid)[0]
    d = pd.read_csv(io.StringIO(dec(f.read_bytes())), sep="\t", header=None, low_memory=False)
    for j in range(0, d.shape[1] - 1, 2):
        s.dsc(d.iat[0, j + 1], d.iloc[1:, j].map(num), d.iloc[1:, j + 1].map(num), label="PLA", instrument="DSC, model not stated (PLLA/TAP study)", sample=str(d.iat[0, j + 1]), raw_file=f"{f.name}#{j}", cond=dict(segment="cooling", cooling_rate_K_min=5.0, additive="TAP nucleating agent"))


@adapter("dsc_vitrimer")
def _(s):
    f = files(s.sid)[0]
    for n, b in members(f, r"FigA1[abc]\.csv$"):
        d = pd.read_csv(io.StringIO(dec(b)), header=None, low_memory=False)
        for j in range(0, d.shape[1] - 1, 2):
            s.dsc("polyethylene-like vitrimer", d.iloc[3:, j].map(num), d.iloc[3:, j + 1].map(num), label="vitrimer", instrument="DSC, model not stated (vitrimer study)", sample=f"{stem(n)}-{d.iat[2, j + 1]}", raw_file=f"{f.name}::{n}#{j}",
                  cond=dict(segment="heating", heating_rate_K_min={"a": 1.0, "b": 5.0, "c": 20.0}[stem(n)[-1]], heating_rate_basis="panel order matched to Fig4 rates, not stated in file"))


@adapter("dsc_pa6can")
def _(s):
    f = files(s.sid)[0]
    d = xl(f, sheet_name="DSC of P-CANs")
    T = None
    for j in range(d.shape[1]):
        h = str(d.iat[7, j])
        if h.startswith("##"):
            T = d.iloc[8:, j].map(num).to_numpy()
        elif h.startswith("DSC") and T is not None:
            y, nth = d.iloc[8:, j].map(num).to_numpy(), 0
            ok = np.isfinite(T) & np.isfinite(y)
            for way, i, _r in ramps(T[ok], y[ok], min_pts=20):
                nth += way == "heating"
                s.dsc(f"polyamide covalent adaptable network {d.iat[6, j]}", T[ok][i], y[ok][i], label="PA covalent network", instrument="NETZSCH DSC (PA6 covalent network study)", sample=str(d.iat[6, j]), raw_file=f"{f.name}#{j}",
                      cond=dict(segment=way, read_from_heat=nth if way == "heating" else None))


@adapter("dsc_plamwcnt")
def _(s):
    f = files(s.sid)[0]
    d = xl(f, sheet_name="PLA (semana 4)")
    for j in range(1, d.shape[1]):
        w = num(str(d.iat[0, j]).split()[-1])
        s.ir(d.iat[0, j], d.iloc[1:, 0].map(num), d.iloc[1:, j].map(num), label="PLA", kind="transmittance %", comp={"PLA": 100 - w, "carbon nanotubes": w} if w == w else None, mix="filled_polymer" if w == w else None, instrument="FTIR, model not stated (PLA/MWCNT study)", sample=f"{d.iat[0, j]}-day28", raw_file=f"{f.name}#{j}")
    d = xl(f, sheet_name="PLA D0 D28")
    s.ir("PLA", d.iloc[1:, 0].map(num), d.iloc[1:, 1].map(num), kind="transmittance %", instrument="FTIR, model not stated (PLA/MWCNT study)", sample="PLA-day0", raw_file=f"{f.name}#day0")


@adapter("dsc_ldpefill")
def _(s):
    f = files(s.sid)[0]
    z = zipfile.ZipFile(f)
    B = "LDPE_Diatomite_MCC_Data/"
    def comp(c):
        m = re.match(r"PE-(\d+)([MD])", c)
        return ({"LDPE": 100 - float(m[1]), {"M": "cellulose", "D": "diatomite"}[m[2]]: float(m[1])}, "filled_polymer") if m else (None, None)
    for r in pd.read_csv(z.open(B + "FTIR/point_export_index.csv")).itertuples():
        a = pd.read_csv(z.open(B + "FTIR/open_point_exports/" + r.open_filename)).to_numpy(float)
        c, m = comp(r.manuscript_sample_code)
        s.ir(r.manuscript_sample_code, a[:, 0], a[:, 1], label="LDPE", comp=c, mix=m, kind="transmittance %", instrument="ATR-FTIR, model not stated (LDPE diatomite/MCC study)", sample=r.manuscript_sample_code, raw_file=f"{f.name}::{r.open_filename}")
    for r in pd.read_csv(z.open(B + "thermal/export_index.csv")).itertuples():
        n = next(i for i in z.namelist() if i.endswith(r.open_filename))
        a = pd.read_csv(z.open(n)).to_numpy(float)
        c, m = comp(r.sample_code)
        k = dict(label="LDPE", comp=c, mix=m, instrument="NETZSCH STA (LDPE diatomite/MCC study)", sample=r.sample_code, raw_file=f"{f.name}::{n}", cond=dict(sample_mass_mg=num(r.source_sample_mass_mg), heating_rate_K_min=10.0, segment="heating", read_from_heat=1, note="heated through degradation to 600 C"))
        if r.signal == "DSC":
            s.dsc(r.sample_code, a[:, 0], a[:, 2], **k)
        elif r.signal == "TG_percent":
            s.tga(r.sample_code, a[:, 0], a[:, 2], **k)


@adapter("dsc_ppcf")
def _(s):
    f = files(s.sid)[0]
    COMP = {"PP-CF20": {"PP": 80.0, "carbon fibre": 20.0}, "PPV-CF20": {"PP": 80.0, "carbon fibre": 20.0}}
    for n, b in members(f, r"data/(DSC|FTIR|TGA|Microscopy)/"):
        smp = re.split(r"_AM(?:DSC|FTIR|TGA|Microscopy)_", stem(n))[1]
        code = re.sub(r"_(heating|cooling)|-(\dh|baseline).*", "", smp)
        c = COMP.get(code)
        k = dict(label="PP", comp=c, mix="filled_polymer" if c else None, sample=code, raw_file=f"{f.name}::{n}")
        if "/DSC/" in n:
            a = table(dec(b))
            h = "heating" in n
            s.dsc(code, a[:, 3], a[:, 2], instrument="Mettler Toledo DSC 2 (Faculty of Polymer Technology)", cond=dict({("heating" if h else "cooling") + "_rate_K_min": 10.0}, segment="heating" if h else "cooling", atmosphere="nitrogen", gas_flow_ml_min=20.0, pan_type="aluminium 40 ul"), **k)
        elif "/FTIR/" in n:
            s.ir(code, *xy(dec(b), 2), kind="transmittance %", instrument="PerkinElmer FTIR (Faculty of Polymer Technology)", **k)
        elif "/TGA/" in n:
            a = table(dec(b))
            s.tga(code, a[:, 1], a[:, 4], instrument="Mettler Toledo TGA (Faculty of Polymer Technology)", **k)


@adapter("dsc_steel_dta")
def _(s):
    f = files(s.sid, "xlsx")[0]
    d = xl(f, sheet_name="Fig. 2")
    for n, x, y in wide(d, 3, 1):
        s.dsc("low-alloy steel (Fe-C-O-Cr-Ni)", x, y, instrument="NETZSCH power-compensated DSC (Ostrava)", sample="Fe-C-O-Cr-Ni", raw_file=f"{f.name}#Fig2/{n}", cond=dict(segment="heating", heating_rate_K_min=num(n.split()[0])))


@adapter("dsc_ni_super")
def _(s):
    for f in files(s.sid, "zip$"):
        for n, b in members(f, r"/DSC/.*txt$"):
            meta, cols, a = netzsch(dec(b))
            yj = next(i for i, q in enumerate(cols) if q.startswith("DSC"))
            c = dsc_cond(meta)
            c["segment"] = "cooling" if "cooling" in n else "heating"
            s.dsc(f"Ni superalloy {stem(n).split('_')[0]}", a[:, 0], a[:, yj], kind=cols[yj], instrument=meta.get("INSTRUMENT", "NETZSCH STA 409"), sample=stem(n).split("_")[0], raw_file=f"{f.name}::{n}", cond=c)


@adapter("dsc_agriplast")
def _(s):
    # DSC sheets lost their decimal marks on export (e.g. 2021763), so only the FTIR and TGA text files are usable.
    import tempfile, subprocess, pathlib
    f = files(s.sid)[0]
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["bsdtar", "-xf", str(f), "-C", t], capture_output=True)
        lab = lambda n: ("PE", None) if re.search(r"PE", n) else ("biodegradable mulch film, composition not stated", None)
        for p in sorted(pathlib.Path(t).rglob("*")):
            if "FTIR" in p.parent.name and p.stat().st_size > 1000:
                x, y = xy(dec(p.read_bytes()))
                s.ir(lab(p.name)[0], x, y, kind="transmittance %", instrument="FTIR, model not stated (mulch film study)", sample=stem(p.name), raw_file=f"{f.name}::{p.name}", cond=dict(form="mulch film"))
            if "TGA" in p.parent.name and not p.name.startswith("DTG"):
                for _, cols, a in mettler(dec(p.read_bytes())):
                    s.tga(lab(p.name)[0], a[:, _temp(cols)], a[:, cols.index("Value")], instrument="Mettler Toledo TGA (mulch film study)", sample=stem(p.name), raw_file=f"{f.name}::{p.name}")


@adapter("dsc_plaphbv")
def _(s):
    f = files(s.sid)[0]
    b = next(b for n, b in members(f, r"XRD\.zip$"))
    for n, q in members(io.BytesIO(b), r"\.xy$"):
        s.add("PLA/PHBV multilayer", "xrd", *xy(dec(q)), unit="deg 2theta", kind="counts", comp={"PLA": None, "PHBV": None}, mix="polymer_blend", instrument="XRD, model not stated (PLA/PHBV film study)", sample=stem(n), raw_file=f"{f.name}::XRD.zip/{n}")


@adapter("dsc_pcl_np")
def _(s):
    for f in files(s.sid):
        ta(s, "PCL", dec(f.read_bytes()), f.name, stem(f.name).replace("DSC_", ""))


@adapter("dsc_pha_unsat")
def _(s):
    f = files(s.sid)[0]
    ta(s, "PHA with 10% unsaturations", dec(f.read_bytes()), f.name, "PHA-10-unsat", label="PHA")


@adapter("dsc_microwpc")
def _(s):
    for f in files(s.sid):
        for sh, d in pd.read_excel(f, sheet_name=None, header=None).items():
            if "kop" in sh:  # "together": a summary sheet that repeats the other sheets
                continue
            for j in [j for j in range(d.shape[1] - 1) if str(d.iat[0, j]).strip() == "Tr" and "eat" in str(d.iat[0, j + 1])]:
                m = next((num(d.iat[0, c + 1]) for c in range(j, min(j + 8, d.shape[1] - 1)) if "Iesvars" in str(d.iat[0, c])), np.nan)
                T, y = d.iloc[2:, j].map(num).to_numpy(), d.iloc[2:, j + 1].map(num).to_numpy()
                t = d.iloc[2:, j - 1].map(num).to_numpy()
                name, age = sh.split()[0], (re.search(r"(\d+)h", sh) or [None, None])[1]
                s.dsc(name, T, y / m if m == m else y, label=re.sub(r"\d$", "", name), kind="heat flow W/g" if m == m else "heat flow mW", instrument="Mettler Toledo (STARe export), MicroWPC project",
                      sample=f"{stem(f.name)[:8]}-{sh}-{j}", raw_file=f"{f.name}#{sh}/col{j}",
                      cond=dict(segment="cooling" if T[~np.isnan(T)][0] > T[~np.isnan(T)][-1] else "heating", sample_mass_mg=m, uv_exposure_h=num(age) if age else None,
                                cooling_rate_K_min=round(abs(np.nanmedian(np.diff(T) / np.diff(t))) * 60, 1)))


@adapter("dsc_mulch_uv")
def _(s):
    f = files(s.sid)[0]
    for n, b in members(f, r"\.txt$"):
        x, y = xy(dec(b))
        s.dsc("biodegradable mulch film (commercial, blend not stated)", x, y, kind="heat flow, unit not stated", instrument="DSC, model not stated (biodegradable mulch film study)",
              sample=stem(n), raw_file=f"{f.name}::{n}", cond=dict(segment="heating"))


CH_BANDS = dict(PE=[1465, 2848, 2916], PP=[1376, 1456, 2838, 2918, 2950])


def axis_scale(x, y, bands):
    """Factor by which the wavenumber axis is off, from the CH bands of a known PE or PP; 1.0 is a correct axis."""
    from scipy.ndimage import uniform_filter1d
    h = y - uniform_filter1d(y, 25)  # 25 points of 6 cm-1: removes the baseline, keeps the bands
    f = np.arange(0.965, 1.0151, 0.001)
    t = [sum(np.exp(-0.5 * ((x - b * k) / 8) ** 2) for b in bands) for k in f]
    return round(float(f[np.argmax([np.dot(h, v) for v in t])]), 3)


def open_specy(s):
    """One contributor's part of the Lugh library. Spectra are on Open Specy's 6 cm-1 grid, which is coarser than the instruments'."""
    import sqlite3
    who = SOURCES[s.sid]["contributor"]
    db = sqlite3.connect(f"file:{files('lugh', 'sqlite$')[0]}?mode=ro", uri=True)
    q = db.execute("select id, source_id, name, technique, y_quantity, x_kind, x_start, x_step, n, x_blob, y_blob from spectra where attribution = ?", (who,))
    for i, col, name, tech, yq, xk, x0, dx, n, xb, yb in q.fetchall():
        det = dict(db.execute("select key, value from details where spectrum_id = ?", (i,)))
        name = name.replace(f" ({who})", "").strip()
        arr = lambda b: np.frombuffer(b := zlib.decompress(b), "<f4" if len(b) == 4 * n else "<f8")
        y, x = arr(yb), x0 + dx * np.arange(n) if xk == "grid" else arr(xb)
        cls = det.get("open_specy_class", "")
        abbr = re.search(r"\(([A-Z]{2,5}\d?)\)", name)  # the abbreviation is cleaner than the long name
        lab, comp = (abbr[1] if abbr else name), None
        if "PET/PEST" in name:
            lab = "polyester"  # the source does not say which
        elif "PA6/PA66" in name:
            lab = "nylon"
        elif who == "FLOPP" and not classify(lab)[0]:
            lab = re.split(r"[,(]", name)[0]
        if name.lower() == "ps-pvc":  # two plastics in one specimen, amounts not stated
            comp = {"PS": None, "PVC": None}
        w = [v for v in ("cotton", "polyester", "rayon", "spandex", "nylon", "acrylic", "wool", "linen", "silk", "lyocell", "modal") if v in name.lower()]
        if who == "NIST" and len(w) > 1:
            comp = dict.fromkeys(w)
        if yq == "transmittance" and who in ("Davidson et al.", "FLOPP"):
            yq = "absorbance-like, offset (source says transmittance, but bands point up)"
        off = axis_scale(x, y, CH_BANDS[lab]) if who == "Adamopoulou" and lab in CH_BANDS else 1.0
        kind = {"FTIR": "infrared", "Raman": "raman", "NIR": "infrared_near"}[tech]
        s.add(name, kind, x, y, label=lab, comp=comp, mix=None if not comp else "textile_blend" if w else "polymer_blend", unit="cm-1", kind=yq or "intensity, quantity not stated",
              instrument=det.get("instrument") or f"not stated ({who}, via Open Specy)", sample=col or f"lugh-{i}", raw_file=f"Lugh-library.sqlite#spectra.id={i}",
              cond=dict(mode=det.get("ir_mode"), laser_nm=det.get("laser_nm"), open_specy_class=cls or None, grid="6 cm-1, resampled by Open Specy" if col else None,
                        **({"axis_suspect": True, "axis_scale_seen": off} if abs(off - 1) > 0.008 else {})))


for _k in [k for k, v in SOURCES.items() if v["kind"] == "part"]:
    adapter(_k)(open_specy)
