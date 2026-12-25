"""Adapters for version 3: more thermal, infrared, Raman and diffraction deposits, and the element methods (EDS, XRF, XPS, X-ray absorption).

Same rules as adapters.py. For the element methods the useful label is the composition, so it is kept in the conditions
("composition_wt_pct" when the source gives numbers, "elements_expected" when it only gives a formula or a name).
"""
import io, json, re, zipfile
import numpy as np, pandas as pd

from .adapters import stem
from .harvest import ROOT, adapter, dec, files, members, netzsch, num, ramps, xy
from .literature import mettler, runs, sheets
from .registry import SOURCES
from .vocab import classify

HC = 12.39842


def elements(formula):
    """Elements of a plain chemical formula, or None when the text is not one."""
    f = re.sub(r"[\s·.,()\[\]{}+\-\d]|x(?=\d|$)", "", str(formula))
    e = re.findall(r"[A-Z][a-z]?", f)
    return sorted(set(e)) if e and "".join(e) == f and set(e) <= ELEMENTS else None


ELEMENTS = set("H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba "
               "La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Th U".split())


# ================================================================ thermal analysis
@adapter("macfp_pmma")
def _(s):
    full = dict(DBI="DBI / Lund University", HKPolyU="Hong Kong Polytechnic University")
    for f in files(s.sid, r"zip$"):
        for n, b in members(f, r"/PMMA/Calibration_Data/[^/]+/[^/]*_(TGA|DSC)_[^/]*csv$"):
            m = re.match(r"(.+?)_(TGA|DSC)_(N2|Ar|O2-\d+)_([\d-]+)K(?:_(\d+))?$", stem(n))
            if not m:
                print(s.sid, "name not understood:", n)
                continue
            lab, kind, gas, rate, _ = m.groups()
            rows = [ln.split(",") for ln in dec(b).splitlines()]
            a = np.array([[num(x) for x in (r + [""] * 3)[:3]] for r in rows[2:]])
            a = a[np.isfinite(a).all(1)]
            if len(a) < 20:
                continue
            c = dict(atmosphere={"N2": "nitrogen", "Ar": "argon"}.get(gas, f"{gas[3:]} % oxygen" if gas.startswith("O2") else gas), heating_rate_K_min=float(rate.replace("-", ".")), segment="heating")
            k = dict(instrument=f"thermal analyser of {full.get(lab, lab)} (MaCFP round robin)", sample=f"{lab}-{stem(n)}", raw_file=f"{f.name}::{n}", cond=c)
            T = a[:, 1] - 273.15
            if kind == "TGA":
                y = a[:, 2]
                s.tga("PMMA", T, 100 * y / np.median(y[:5]), **k | dict(cond=c | dict(mass_scaled_to_first_points=True)))
            elif (np.maximum.accumulate(T) - T).max() > 5:  # a programme with cooling in it
                runs(s, "PMMA", T, a[:, 2], a[:, 0] / 60, **k | dict(cond={q: v for q, v in c.items() if q == "atmosphere"}))
            else:
                s.dsc("PMMA", T, a[:, 2], **k | dict(cond=c | dict(read_from_heat=1)))


@adapter("tga_ldpe_pvoh")
def _(s):
    for f in files(s.sid, r"DETAIL"):
        x, y = xy(dec(f.read_bytes()))
        s.tga(stem(f.name).split("-")[0], x, y, label="LDPE" if "LDPE" in f.name else "PVOH", instrument="TA Instruments TGA, model not stated (LDPE/PVOH film study)", form="pellet", sample=stem(f.name), raw_file=f.name)
    for f in files(s.sid, r"(LDPE-|Bynel|BYNEL)"):
        t = dec(f.read_bytes())
        rows = [ln.split(",") for ln in t.splitlines()]
        i = next((i for i, r in enumerate(rows) if any(re.fullmatch(r"\W*Temperature.*", q.strip()) for q in r) and any("eight" in q or "Mass" in q for q in r)), None)
        if i is None:
            print(s.sid, "no table:", f.name)
            continue
        jT = next(j for j, q in enumerate(rows[i]) if "Temperature" in q)
        jW = next(j for j, q in enumerate(rows[i]) if ("eight" in q or "Mass" in q) and "Deriv" not in q)
        pc = [j for j in range(len(rows[i])) if len(rows) > i + 1 and j < len(rows[i + 1]) and "%" in rows[i + 1][j] and "/" not in rows[i + 1][j]]
        jW = pc[0] if pc else jW
        a = np.array([[num(r[jT]), num(r[jW])] for r in rows[i + 1:] if len(r) > max(jT, jW)])
        a = a[np.isfinite(a).all(1)]
        n = stem(f.name)
        pv = "PVOH" in n
        s.tga(re.sub(r"_\d+$", "", n), a[:, 0], a[:, 1] / (1 if pc else a[0, 1] / 100), comp={"LDPE": None, **({"PVOH": None} if pv else {}), **({"maleic anhydride grafted PE (Bynel)": None} if "ynel" in n.lower() else {})},
              mix="polymer_blend", instrument="TA Instruments TGA, model not stated (LDPE/PVOH film study)", form="multilayer film, coextruded" if pv else "blend", sample=n, raw_file=f.name)


@adapter("tga_pu_lignin", "tga_pu_bio")
def _(s):
    f = files(s.sid, r"xlsx$")[0]
    for sh, d in sheets(f).items():
        h = next((i for i in range(min(8, len(d))) if "Temperature" in str(d.iat[i, 0])), None)
        if h is None:
            continue
        for j in range(1, d.shape[1]):
            T, y = d.iloc[h + 2:, 0].map(num).to_numpy(), d.iloc[h + 2:, j].map(num).to_numpy()
            nm = str(d.iat[h, j]).strip()
            fil = "lignin" if "lignin" in sh.lower() else nm if "iochar" in nm else None
            raw = f"PU foam {sh}" + (f" {nm}" if fil and fil != "lignin" else "")
            s.tga(raw, T, y, label="PU", comp={"PU": None, fil: None} if fil else None, mix="filled_polymer" if fil else None,
                  instrument="TGA, model not stated (MOST Spoke 11 polyurethane foams)", sample=f"{sh}-{nm}", raw_file=f"{f.name}#{sh}/col{j}")


@adapter("cellulose_ma")
def _(s):
    def what(n):
        n = n.strip()
        w = re.match(r"(\d+)% MA", n)
        if w:
            return dict(comp={"cellulose": 100 - float(w[1]), "myristic acid": float(w[1])}, mix="filled_polymer")
        return dict(label="cellulose") if "ellulose" in n else dict(label="myristic acid", family="liquid") if n == "MA" else dict(label="cellulose ester")
    ins = "{}, model not stated (myristic acid textile study)"
    for f in files(s.sid, r"xlsx$"):
        k = f.name.split(".")[0]
        d = next(iter(sheets(f).values()))
        name = None
        for j in range(0, d.shape[1] - 1, 2):
            name = str(d.iat[0, j]) if str(d.iat[0, j]) not in ("nan", "None") else name
            x, y = d.iloc[2:, j].map(num).to_numpy(), d.iloc[2:, j + 1].map(num).to_numpy()
            ok = np.isfinite(x) & np.isfinite(y)
            x, y = x[ok], y[ok]
            q = dict(what(name), sample=name.strip(), raw_file=f"{f.name}#col{j}")
            if len(x) < 50:
                continue
            if k == "FTIR":
                s.ir(name, x, y, kind="transmittance %", instrument=ins.format("FTIR spectrometer"), **q)
            elif k == "TGA":
                s.tga(name, x, y, instrument=ins.format("TGA"), **q)
            else:
                up = x[-1] > x[0]
                s.dsc(name, x, y, instrument=ins.format("DSC"), cond=dict(segment="heating" if up else "cooling"), **q)


@adapter("pvc_waste")
def _(s):
    f = files(s.sid, r"zip$")[0]
    for n, b in members(f, r"001_(DSC|TGA|FTIR)\.xlsx$"):
        kind = n.split("/")[-2]
        waste = "Crushed_waste" in n
        for sh, d in sheets(io.BytesIO(b)).items():
            if sh in ("DSC", "TGA", "FTIR"):  # the summary sheet
                continue
            h = re.match(r"p_(\d+)h", sh)
            prep = "crushed waste" if waste or sh == "crushed_waste" else "extruded filament" if sh == "filament" else f"3D printed from recycled filament, degraded for {h[1]} h" if h else sh
            v = d.iloc[2:].map(num).to_numpy(float)
            k = dict(label="PVC", sample=("waste-" if waste else "") + sh, raw_file=f"{f.name}::{n}#{sh}", prep=prep, form="granulate" if "waste" in prep else "filament" if "filament" == sh else "printed part")
            raw = "PVC waste (recycled material, may hold PVAc)" if k["form"] == "granulate" else "PVC filament from waste (may hold PVAc)"
            if kind == "FTIR":
                v = v[v[:, 0] >= 600]  # below the detector's cut-off the export is filled with zeros
                s.ir(raw, v[:, 0], v[:, 1], instrument="Thermo FTIR spectrometer (.SPA), model not stated (PVC waste study)", **k)
            elif kind == "TGA":
                s.tga(raw, v[:, 1], v[:, 3], instrument="TA Instruments TGA (.tri), model not stated (PVC waste study)", **k)
            else:
                v = v[np.isfinite(v).all(1)]
                runs(s, raw, v[:, 1], v[:, 2], v[:, 0], instrument="TA Instruments DSC (.tri), model not stated (PVC waste study)", **k)


# ================================================================ infrared
@adapter("microwpc_ftir")
def _(s):
    f = files(s.sid)[0]
    for sh, d in sheets(f).items():
        if "kop" in sh:  # "together": repeats the other sheets
            continue
        m = re.match(r"\s*(LLDPE|LDPE|HDPE|PP|PE|\w+)\s*(?:(\d+)\s*h)?", sh)
        for j in range(1, min(d.shape[1], 4)):  # the last column is the mean of the three
            s.ir(m[1], d.iloc[:, 0].map(num), d.iloc[:, j].map(num), instrument="ATR-FTIR, model not stated (MicroWPC project)", sample=sh.strip(), raw_file=f"{f.name}#{sh}/col{j}",
                 prep=f"ultraviolet exposure {m[2]} h" if m[2] else "not exposed", cond=dict(uv_exposure_h=float(m[2] or 0)))


def jcamp(t):
    """(header, x, y) of a JCAMP-DX file with (X++(Y..Y)) data in plain packed numbers."""
    h = {k.strip(): v.strip() for k, v in re.findall(r"^##([^=\n]+)=(.*)$", t, re.M)}
    body = t.split("##XYDATA=", 1)[1].split("\n", 1)[1].split("##", 1)[0]
    y = []
    for ln in body.splitlines():
        v = re.findall(r"[+-]?\d+\.?\d*", ln)
        y += [float(q) for q in v[1:]]
    y = np.array(y) * float(h["YFACTOR"])
    return h, np.linspace(float(h["FIRSTX"]), float(h["LASTX"]), len(y)), y


@adapter("mnhn")
def _(s):
    info = pd.read_excel(files(s.sid, r"xlsx$")[0], sheet_name="Samples", dtype=str)
    info.columns = [c.strip() for c in info.columns]
    by = {r["ID Sample"].strip(): r for _, r in info.dropna(subset="ID Sample").iterrows()}
    f = files(s.sid, r"zip$")[0]
    n_bad = 0
    for n, b in members(f, r"(\.dx|/RAW/.*\.xy)$"):
        i = re.search(r"MNHN_(\d+)", n)
        r = by.get(i[1]) if i else None
        if r is None:
            if "/MIN/" not in n:
                print(s.sid, "not in the sample table:", n)
                continue
            # five diffraction files of minerals are missing from the table; their names carry the mineral
            r = {"Nature/Composition": n.split("/")[-1].split("_MNHN")[0], "Spectral Database Category": "Min"}
            i = re.search(r"MNHN_(\d+)", n)
        raw, cat = str(r["Nature/Composition"]).strip(), r["Spectral Database Category"].strip()
        mx = re.match(r"Mixture-Quartz(\d+)-Calcite(\d+)", raw)
        clean = lambda v: None if str(v).strip() in ("nan", "-", "") else str(v).strip()
        c = dict(composition=clean(r.get("Theorical composition", "-")), comment=clean(r.get("Comment on composition", "-")), origin=clean(r.get("Geographical origin", "-")))
        k = dict(sample=i[1], raw_file=f"{f.name}::{n}", cond=c, family="crystalline" if cat == "Min" or mx else None,
                 **(dict(comp={"quartz": float(mx[1]), "calcite": float(mx[2])}, mix="mineral_mixture") if mx else {}))
        if n.endswith(".xy"):
            x, y = xy(dec(b))
            s.add(raw, "xrd", x, y, unit="deg 2theta", kind="counts", instrument="Bruker D2 Phaser (MNHN)", form="powder", **k | dict(cond=c | dict(radiation="Cu Ka", wavelength_A=1.5406)))
            continue
        try:
            h, x, y = jcamp(b.decode("latin1"))
        except (KeyError, IndexError, ValueError):
            n_bad += 1
            continue
        if abs(len(y) - int(h["NPOINTS"])) > 1:
            n_bad += 1
            continue
        p = str(r["ATR Spectral acquisition parameters"])
        s.ir(raw, x, y, instrument=("Bruker Vertex 70, ATR (MNHN)" if "Vertex" in p else f"{p.split('-')[0].strip() or 'FTIR'} ATR (MNHN)"), **k)
    if n_bad:
        print(s.sid, n_bad, "JCAMP files not readable")


@adapter("feldspar_vtir")
def _(s):
    f = files(s.sid, r"zip$")[0]
    xr = {}
    for n, b in members(f, r"final-spectra-txt/.*txt$"):
        t = dec(b)
        h = dict(re.findall(r"^([^:\n]+):\s*(.*)$", t, re.M))
        cat, grain, nm = re.match(r"(\d+)-(\d+)-(.+)$", stem(n)).groups()
        xr[cat] = nm
        x, y = xy(t.split("\n\n")[-1] if "\n\n" in t else t.split("\r\n\r\n")[-1])
        lo = x <= 2.5
        k = dict(family="crystalline", sample=cat, raw_file=f"{f.name}::{n}", form="powder", cond=dict(grain_size_um=float(grain)))
        s.add(nm, "reflectance", x[lo] * 1000, y[lo], unit="nm", kind="reflectance %", instrument="ASD field spectrometer (Caltech/NHM)", **k)
        x, y = x[x > 3.51], y[x > 3.51]  # the published curve jumps at 2.5 and at 3.5 micrometres, where pieces were joined
        # minerals reflect most at their bands near 1000 1/cm; here the values dip there, so they are emissivities although the header says reflectance
        s.ir(nm, 1e4 / x, y, kind="emissivity %", instrument="Nicolet FTIR (Caltech/NHM)",
             **k | dict(raw_file=f"{f.name}::{n}#infrared", cond=k["cond"] | dict(geometry="thermal emission or 100 minus reflectance; the header says reflectance", axis_suspect=True)))
    for n, b in members(f, r"raw-xye/.*xye$"):
        cat = re.search(r"_(\d+)(?:\(\d\))?\.xye$", n)[1]
        cat = {"11613": "16113", "14667": "19667"}.get(cat, cat)  # two file names carry a slip; the catalogue has no such numbers
        x, y = xy(dec(b), 1)
        s.add(xr.get(cat, cat), "xrd", x, y, unit="deg 2theta", kind="counts per second", instrument="powder diffractometer, Cu Ka1 (Caltech/NHM)", family="crystalline", form="powder", sample=cat, raw_file=f"{f.name}::{n}",
              cond=dict(radiation="Cu Ka1", wavelength_A=1.540593, catalogue_number_read_from_file_name=True))


@adapter("ftir_prezero")
def _(s):
    what = {"ExxonMobil": ("LLDPE with CaCO3 (ExxonMobil)", dict(comp={"LDPE": None, "calcite": None}, mix="filled_polymer")), "Hifax": ("Hifax (thermoplastic polyolefin)", dict(label="ethylene propylene copolymer")),
            "06HH06": ("PreZero recyclate 06HH06T10", dict(label="not stated")), "06MT05": ("PreZero recyclate 06MT05C15", dict(label="not stated"))}
    for f in files(s.sid, r"txt$"):
        raw, k = next(v for a, v in what.items() if a in f.name)
        x, y = xy(dec(f.read_bytes()))
        s.ir(raw, x, y, instrument="ATR-FTIR, model not stated (PreZero recyclate study)", sample=stem(f.name), raw_file=f.name, **k)


@adapter("tahoe_litter")
def _(s):
    f = files(s.sid, r"xlsx$")[0]
    lab = {"PET/PEST": "PET", "PA6/PA66": "polyamide", "PS/EPS": "PS", "Alkyd Resin": "alkyd resin polyester"}
    for sh, d in sheets(f).items():
        if len(d) < 1000 or "Litter code" not in str(d.iat[0, 0]):
            continue
        x = d.iloc[3:, 0].map(num).to_numpy()
        for j in range(1, d.shape[1]):
            p = str(d.iat[1, j]).strip()
            s.ir(p, x, d.iloc[3:, j].map(num).to_numpy(), label=lab.get(p, p), kind="transmittance %", basis="library_match", instrument="ATR-FTIR, model not stated (Lake Tahoe litter)", sample=f"{sh}-{j}", raw_file=f"{f.name}#{sh}/col{j}",
                 cond=dict(site=sh, litter_code=str(d.iat[0, j]), label_from="spectral library search by the authors"))


@adapter("pasuruan")
def _(s):
    f = files(s.sid)[0]
    z = {n: b for n, b in members(f, r"(raw_instrument_export_txt/.*txt|metadata/samples\.csv)$")}
    meta = pd.read_csv(io.BytesIO(next(b for n, b in z.items() if n.endswith("csv")))).astype(str)
    col = next(c for c in meta.columns if re.search(r"polymer|class", c, re.I))
    who = dict(zip(meta.iloc[:, 0], meta[col]))
    for n, b in z.items():
        if n.endswith("txt"):
            i = n.split("/")[-1][:3]
            x, y = xy(re.sub(r"^##.*$", "", dec(b), flags=re.M))
            s.ir(who[i], x, y, kind="transmittance %", basis="expert_assignment", instrument="Shimadzu IRSpirit-T, ATR", sample=i, raw_file=f"{f.name}::{n}", cond=dict(scaling="each spectrum rescaled by the instrument software so that it runs from 10 to 100 %T"))


# ================================================================ Raman and diffraction of minerals
@adapter("raman_minerals_mix")
def _(s):
    f = files(s.sid, r"Mineral_Mixtures.*xlsx$")[0]
    done = set()
    for sh, d in sheets(f).items():
        h = [str(v).strip() for v in d.iloc[0]]
        jx = [j for j, v in enumerate(h) if num(v) == num(v)]
        x = np.array([num(h[j]) for j in jx])
        names = [j for j in range(h.index("gr_size") + 1, jx[0])] if "gr_size" in h else []
        for i in range(1, len(d)):
            key = str(d.iat[i, 0])
            if key in done or key == "nan" or not names:
                continue
            done.add(key)
            comp = {h[j]: num(d.iat[i, j]) for j in names if num(d.iat[i, j]) > 0}
            y = d.iloc[i, jx].map(num).to_numpy(float)
            k = dict(comp=comp, mix="mineral_mixture") if len(comp) > 1 else {}
            raw = next(iter(comp)) if len(comp) == 1 else str(d.iat[i, h.index("superman_id")])
            s.raman(raw, x, y, family="crystalline", form="powder", sample=str(d.iat[i, h.index("vial_name")]), raw_file=f"{f.name}#{sh}/{key}", instrument="Raman spectrometer, model not stated (Mount Holyoke mineral mixtures)",
                    cond=dict(grain_size_um=str(d.iat[i, h.index("gr_size")]), composition_basis="volume %"), **k)


@adapter("xrd_minerals3")
def _(s):
    for f in files(s.sid, r"dat$"):
        x, y = xy(dec(f.read_bytes()))
        nm = stem(f.name)
        s.add(nm, "xrd", x, y, unit="deg 2theta", kind="counts", label="quartz" if nm == "Amethyst" else nm, family="crystalline", form="powder", instrument="Bruker D8 (amethyst/calcite/graphite deposit)", sample=nm, raw_file=f.name,
              cond=dict(radiation="Cu Ka", wavelength_A=1.5406))


@adapter("nb_minerals")
def _(s):
    base = {"hematite": "hematite", "goethite": "goethite", "cerianite": "cerianite", "anatase": "anatase", "rutile": "rutile"}
    for f in files(s.sid, r"^XRD.*csv$"):
        t = dec(f.read_bytes())
        head, _, body = t.partition("[Scan points]")
        w = num(re.search(r"K-Alpha1 wavelength,([\d.]+)", head)[1])
        an = re.search(r"Anode material,(\w+)", head)[1]
        x, y = xy(re.sub(r"^Angle.*$", "", body, flags=re.M))
        nm = stem(f.name)[4:]
        p = next((v for k, v in base.items() if k in nm), None)
        s.add(f"{p}, Nb-doped" if p else nm, "xrd", x, y, unit="deg 2theta", kind="counts", label=p or nm, family="crystalline", form="powder", instrument="PANalytical X'Pert Pro, Co anode", sample=nm, raw_file=f.name,
              cond=dict(radiation=f"{an} Ka", wavelength_A=w, sample_note=re.search(r"Sample identification,(.*)", head)[1].strip()))
    long = {"PCL": "pyrochlore", "F-Ca": "pyrochlore", "Hydro": "hydropyrochlore", "Ba": "barium pyrochlore"}
    runs_ = {}
    for f in files(s.sid, r"_\d+\.txt$"):
        runs_.setdefault(re.sub(r"_\d+$", "", stem(f.name)), []).append(f)
    for nm, fs in runs_.items():  # repeated scans of one specimen: the scans are averaged on the first scan's energies
        a = [np.loadtxt(f, comments="#") for f in fs]
        x = a[0][:, 0]
        flu = "diluee" in nm or re.search(r"(hematite|goethite|cerianite|anatase|rutile)", nm)
        j = 3 if flu else 2
        y = np.mean([np.interp(x, q[:, 0], q[:, j]) for q in a if q.shape[1] > j], axis=0)
        p = next((v for k, v in {**base, **long}.items() if nm.startswith(k) or k in nm), nm.split("_")[0].lower())
        s.add(f"{p}, Nb-bearing" if p in base.values() else p, "xas", x, y, unit="eV", kind="fluorescence" if flu else "absorption (transmission)", label=p, family="crystalline", form="powder",
              instrument="synchrotron beamline (niobium in minerals study)", sample=nm, raw_file=f"{fs[0].name} (+{len(fs) - 1} repeats)", cond=dict(edge="Nb K", scans_averaged=len(fs)))


@adapter("opxrd")
def _(s):
    z = zipfile.ZipFile(files(s.sid, r"zip$")[0])
    who = {"CNRS": "laboratory diffractometers, CNRS / PSL (opXRD)", "HKUST-A": "laboratory diffractometer, HKUST Guangzhou (opXRD)", "EMPA": "laboratory diffractometer, Empa (opXRD)", "USC": "laboratory diffractometer, University of Southern California (opXRD)"}
    for n in sorted(z.namelist()):
        m = re.match(r"(?:.*/)?(CNRS|HKUST-A|EMPA|USC)/(pattern_\d+)\.json$", n)
        if not m:
            continue
        d = json.loads(z.read(n))
        L = json.loads(d["label"])
        ph = [json.loads(p) for p in L["phases"]]
        ph = [p for p in ph if p["lattice"] or p["basis"] or p["chemical_composition"] not in (None, "nan")]
        w = json.loads(L["xray_info"])["primary_wavelength"]
        c = dict(wavelength_A=float(w) if w else None, wavelength_note=None if w else "not stated in opXRD")
        names, keep = [], []
        for p in ph:
            q = dict(lattice=p["lattice"], space_group=p["spacegroup"], formula=p["chemical_composition"])
            if p["basis"]:
                q["formula"] = basis_formula(p["basis"])
            if p["lattice"]:
                q["crystal_system"], q["crystal_system_basis"] = cell_system(p["lattice"]), "shape of the published cell"
            names.append(q["formula"] or f"cell {p['lattice']}")
            keep.append(q)
        if not ph:
            continue
        g = m[1]
        two = len(names) > 1
        lab = {"Si": "silicon", "Cu": "Cu", "ZnS": "sphalerite"}.get(names[0])
        s.add(" + ".join(names), "xrd", d["two_theta_values"], d["intensities"], unit="deg 2theta", kind="counts", label=lab or "crystal", family="crystalline", comp={a: None for a in names} if two else None, mix="mineral_mixture" if two else None,
              basis="known_material" if g in ("CNRS", "HKUST-A") else "expert_assignment", instrument=who[g], form="thin film" if g in ("EMPA", "USC") else "powder", sample=f"{g}-{m[2]}", raw_file=f"opxrd.zip::{n}", cond=c | dict(phases=keep))


def basis_formula(b):
    n = {}
    for a in json.loads(b):
        a = json.loads(a)
        e = re.match(r"[A-Z][a-z]?", a["symbol"])[0]
        n[e] = n.get(e, 0) + float(a["occupancy"] or 1)
    k = min(n.values())
    return "".join(f"{e}{n[e]:g}" for e in sorted(n)) if k < 1 else reduced(n)


def reduced(n):
    from math import gcd
    if all(abs(v - round(v)) < .02 for v in n.values()):
        g = gcd(*[int(round(v)) for v in n.values()])
        return "".join(e + (str(int(round(n[e])) // g) if round(n[e]) != g else "") for e in sorted(n))
    return "".join(f"{e}{n[e]:.3g}" for e in sorted(n))


def cell_system(t):
    """Crystal system that the shape of the cell allows. The true one can be lower."""
    a, b, c, al, be, ga = [float(v) for v in re.findall(r"[-\d.eE]+", t)[:6]]
    eq = lambda p, q: abs(p - q) < 2e-3 * max(p, q)
    r = [abs(v - 90) < .02 for v in (al, be, ga)]
    if all(r):
        n = eq(a, b) + eq(b, c) + eq(a, c)
        return "cubic" if n == 3 else "tetragonal" if n else "orthorhombic"
    if eq(a, b) and r[0] and r[1] and abs(ga - 120) < .02:
        return "hexagonal or trigonal"
    if eq(a, b) and eq(b, c) and eq(al, be) and eq(be, ga):
        return "trigonal"
    return "monoclinic" if sum(r) == 2 else "triclinic"


# ================================================================ EDS
def emsa(t):
    """(header, energy in keV, counts) of an EMSA/MAS spectrum."""
    h = {}
    for k, v in re.findall(r"^#+\s*([A-Z0-9_]+)[^:\n]*:[ \t]*(.*)$", t, re.M):
        h.setdefault(k.strip(), v.strip())
    body = re.split(r"^#SPECTRUM.*$", t, maxsplit=1, flags=re.M)[1].split("#ENDOFDATA")[0]
    rows = [[num(q) for q in re.split(r"[,\s]+", ln.strip().strip(",")) if q] for ln in body.splitlines() if ln.strip()]
    k = 1000 if h.get("XUNITS", "eV").lower() == "ev" else 1
    if h.get("DATATYPE") == "XY":
        a = np.array([r[:2] for r in rows if len(r) >= 2])
        return h, a[:, 0] / k, a[:, 1]
    y = np.array([v for r in rows for v in r])
    return h, (num(h.get("OFFSET", 0)) + num(h["XPERCHAN"]) * np.arange(len(y))) / k, y


def eds(s, raw, h, x, y, comp=None, **k):
    kv = num(h.get("BEAMKV", "nan"))
    keep = (x >= 0.1) & (x <= (kv if 0 < kv < 30 else 20))
    c = dict(beam_kV=kv, live_time_s=num(h.get("LIVETIME", "nan")), probe_current_nA=num(h.get("PROBECUR", "nan")), composition_wt_pct=comp, **k.pop("cond", {}))
    return s.add(raw, "eds", x[keep], y[keep], unit="keV", kind="counts", cond=c, **k)


@adapter("eds_nist")
def _(s):
    t = pd.read_csv(files(s.sid, r"csv$")[0], encoding="utf-8-sig")
    t.columns = [c.strip() for c in t.columns]
    known = {}
    for r in t.itertuples(index=False):
        e, w = str(r[2]).strip(), num(r[3])
        if e in ELEMENTS and w == w:
            known.setdefault(str(r[0]).strip(), {})[e] = round(100 * w, 4)
    key = lambda q: re.sub(r"[^a-z0-9]", "", re.sub(r"(?i)_?5ke?v.*|SP\d+|GLR?\d+|EDAX|NIST-?|xtal.*", "", q).lower())
    table_of = {key(k): v for k, v in known.items()}
    f = files(s.sid, r"zip$")[0]
    left = {}
    for n, b in members(f, r"\.msa$"):
        part = n.split("/")
        plat = next((p for p in part if p.startswith(("TESCAN", "JEOL"))), None)
        if re.search(r"resid|strip|dummy|O-fit", n, re.I):  # what is left after a fit, or edited spectra
            left["fit residue or edited"] = left.get("fit residue or edited", 0) + 1
            continue
        txt = b.decode("latin1")
        h, x, y = emsa(txt)
        if re.search(r"\]\[(Mon|Tue|Wed|Thu|Fri|Sat|Sun) .*\]\[\d\]", h.get("TITLE", "")):  # one of the detectors whose sum is also there
            left["single detector of a sum"] = left.get("single detector of a sum", 0) + 1
            continue
        folder = part[part.index(plat) + 1]
        m = re.search(r"^##D2STDCMP\s*:\s*(.*)$", txt, re.M)
        name, comp, how = None, None, None
        if m:
            comp = {e: float(w) for e, w in re.findall(r"\(([A-Z][a-z]?):([\d.]+)\)", m[1])}
            name, how = m[1].split(",(")[0].strip(), "composition in the file header"
        elif len(part) - part.index(plat) == 3:  # directly in the folder of one material
            tok = re.split(r"[_\- ]", folder.replace("NIST-", ""))[0]
            if key(tok) and key(tok)[:6] in key(part[-1]) or key(folder.split("_")[0])[:5] in key(h.get("TITLE", "")):
                name, how = re.sub(r"_?5keV.*|_SP\d+.*|_GLR\d+", "", folder), "folder name"
                comp = table_of.get(key(folder)) or next((v for k, v in table_of.items() if k and (k.startswith(key(name)) or key(name).startswith(k))), None)
        if not name:
            left["material not certain"] = left.get("material not certain", 0) + 1
            continue
        if name.startswith("Cu_calib"):
            name, comp = "Cu", {"Cu": 100.0}
        if re.search(r"-(alloys|compounds)$", name):  # one folder for several materials: the file name tells which
            name, comp, how = re.sub(r"_+\d+(_.*|$)", "", stem(n)), None, "file name"
        glass = re.match(r"K\d{3}|SRM-?(18|470)", name)
        eds(s, name, h, x, y, comp=comp or None, label="silicate glass" if glass else name, family="crystalline", instrument=f"{plat.replace('_', ' ')} (NIST)", sample=f"{plat}-{key(name)}", raw_file=f"{f.name}::{n}",
            cond=dict(material_from=how, elements_expected=sorted(comp) if comp else elements(name)))
    print(s.sid, "left out:", left)


@adapter("eds_jewel", "eds_mo", "eds_bam_tio2")
def _(s):
    if s.sid == "eds_jewel":
        f = files(s.sid, r"zip$")[0]
        for n, b in members(f, r"\.msa$"):
            h, x, y = emsa(b.decode("latin1"))
            eds(s, "early medieval jewellery alloy", h, x, y, label="not stated", family="crystalline", instrument="SEM-EDS, model not stated (medieval jewellery study)", sample=n.split("/")[-2] + "-" + stem(n), raw_file=f"{f.name}::{n}", cond=dict(note="the deposit gives no composition"))
    for f in files(s.sid, r"(txt|msa)$"):
        h, x, y = emsa(dec(f.read_bytes()))
        if s.sid == "eds_mo":
            eds(s, "molybdenum", h, x, y, label="Mo metal", family="crystalline", instrument="Oxford Instruments SEM-EDS (molybdenum deposit)", sample="Mo", raw_file=f.name, cond=dict(elements_expected=["Mo"], note="iron lines are also present and the deposit does not explain them"))
        else:
            eds(s, "Al-coated TiO2 nanoparticles " + f.name[:10], h, x, y, label="rutile", family="crystalline", instrument="Bruker XFlash 5010 (BAM)", sample=f.name[:10], form="nanoparticles", raw_file=f.name, cond=dict(elements_expected=["Al", "O", "Ti"]))


# ================================================================ XRF
@adapter("xrf_infraart")
def _(s):
    f = files(s.sid, r"zip$")[0]
    z = zipfile.ZipFile(f)
    meta = pd.read_csv(io.BytesIO(z.read(next(n for n in z.namelist() if n.endswith("/metadata.csv")))), sep=";", encoding="cp1252", dtype=str)
    at = {n.split("/")[-1].lower(): n for n in z.namelist() if n.lower().endswith(".csv") and "/spectra/" in n}
    miss = 0
    for r in meta.itertuples(index=False):
        n = at.get(str(r[5]).strip().lower())
        if not n:
            miss += 1
            continue
        t = re.sub(r'"', "", z.read(n).decode("latin1")).replace("\r", "\n")
        ev = num(re.search(r"eV per channel,([\d.]+)", t)[1])
        a = np.array([[num(p), num(q)] for p, q in re.findall(r"^(\d+),(\d+)\s*$", t.split("Channel#", 1)[1], re.M)])
        chem = str(r[4]).strip()
        lt = re.search(r"Live Time,([\d.]+)", t)
        x = a[:, 0] * ev / 1000
        k = (x > 0.3) & (x <= 40)
        s.add(str(r[0]), "xrf", x[k], a[k, 1], unit="keV", kind="counts", family="pigment or paint", instrument="Bruker handheld XRF spectrometer (INFRA-ART)", sample=str(r[1]), form=str(r[3]).strip()[:80], raw_file=f"{f.name}::{n}",
              cond=dict(chemical_information=chem, elements_expected=elements(chem), live_time_s=num(lt[1]) if lt else None))
    print(s.sid, miss, "rows without a file")


@adapter("xrf_accu", "xrf_ink")
def _(s):
    for f in files(s.sid, r"spx$"):
        t = f.read_bytes().decode("cp1252")
        g = lambda k: num(re.search(rf"<{k}>([^<]*)", t)[1])
        y = np.array([num(v) for v in re.search(r"<Channels>([^<]*)", t)[1].split(",")])
        x = g("CalibAbs") + g("CalibLin") * np.arange(len(y))
        k = (x > 0.3) & (x <= 40)
        nm = stem(f.name).replace("Accu_Line ", "")
        c = dict(tube_kV=g("HighVoltage"), tube_current_uA=g("TubeCurrent"), anode="Mo" if g("Anode") == 42 else None)
        if s.sid == "xrf_accu":
            e, w = nm.split()
            raw = f"{e} calibration sample {w.replace('_', '.').replace(',', '.')}"
            c |= dict(elements_expected=[e], level=num(w.replace("_", ".")), level_note="amount as in the file name; the deposit does not give its unit")
        else:
            raw = "paper of a manuscript" if "paper" in nm else "ink line on paper"
            c |= dict(document=re.sub(r" (line|paper).*", "", nm))
        s.add(raw, "xrf", x[k], y[k], unit="keV", kind="counts", label="not stated", family="pigment or paint" if s.sid == "xrf_ink" else "reference sample", instrument="Bruker micro-XRF, Mo tube, 0.06 mm lens (Azzolino study)", sample=c.get("document") or nm, raw_file=f.name, cond=c)


# ================================================================ XPS
def vamas(t):
    """Complete blocks of a VAMAS file; a file that ends inside a block is reported and its complete blocks are kept."""
    g = _vamas(t)
    while True:
        try:
            yield next(g)
        except StopIteration:
            return
        except RuntimeError as e:
            print("VAMAS file ends early:", e)
            return


def _vamas(t):
    """Blocks of a VAMAS (ISO 14976) file: dicts with block, sample, comments, technique, hv, species, x, y, start, step, abscissa."""
    L = iter(t.replace("\r", "").split("\n"))
    nx = lambda: next(L).strip()
    I = lambda: int(float(nx()))
    for _ in range(5):
        nx()
    for _ in range(I()):
        nx()
    mode, scan = nx(), nx()
    if mode in ("MAP", "MAPDP", "NORM", "SDP"):
        nx()
    if mode in ("MAP", "MAPDP"):
        nx(), nx(), nx()
    var = [(nx(), nx()) for _ in range(I())]
    inc = I()
    inc = [nx() for _ in range(abs(inc))]
    for _ in range(I()):
        nx()
    up, upb = I(), I()
    for _ in range(up):
        nx()
    if inc:
        raise ValueError("parameter inclusion list is not supported")
    for _ in range(I()):
        d = dict(block=nx(), sample=nx())
        for _ in range(7):
            nx()
        d["comments"] = [nx() for _ in range(I())]
        d["technique"] = nx()
        if mode in ("MAP", "MAPDP"):
            nx(), nx()
        d["vars"] = {a: num(nx()) for a, _ in var}
        d["source"] = nx()
        if mode in ("MAPDP", "MAPSVDP", "SDP", "SDPSV"):
            for _ in range(7):
                nx()
        d["hv"] = num(nx())
        nx(), nx(), nx()
        if mode in ("MAP", "MAPDP", "MAPSV", "MAPSVDP", "SEM"):
            nx(), nx()
        nx(), nx()
        d["analyser"], d["pass_eV"] = nx(), num(nx())
        for _ in range(7):
            nx()
        d["species"], d["transition"] = nx(), nx()
        nx()
        if scan == "REGULAR":
            d["abscissa"], _, d["start"], d["step"] = nx(), nx(), num(nx()), num(nx())
        nv = I()
        d["corr"] = [(nx(), nx()) for _ in range(nv)]
        nx(), nx(), nx(), nx()
        if mode in ("MAPDP", "MAPSVDP", "SDP", "SDPSV") and d["technique"] in ("AES diff", "AES dir", "EDX", "ELS", "UPS", "XPS", "XRF"):
            for _ in range(7):
                nx()
        nx(), nx(), nx()
        for _ in range(I()):
            nx(), nx(), nx()
        for _ in range(upb):
            nx()
        n = I()
        for _ in range(nv):
            nx(), nx()
        v = np.array([num(nx()) for _ in range(n)])[:n // nv * nv].reshape(-1, nv)
        d["y"], d["x"] = v[:, 0], d["start"] + d["step"] * np.arange(len(v))
        yield d


XPS_WHAT = {  # source: (instrument, {pattern in file or sample name: (raw name, label, elements)}); the first pattern that fits counts
    "xps_polymers": (None, {r"ptfe": ("PTFE", "PTFE", "C F"), r"pvdcl": ("poly(vinylidene chloride)", "polyvinylidene chloride", "C H Cl"), r"pvdf": ("PVDF", "PVDF", "C F H"), r"pvc": ("PVC", "PVC", "C Cl H"),
                            r"pvf": ("poly(vinyl fluoride)", "polyvinyl fluoride", "C F H"), r"pvp": ("PVP", "PVP", "C H N O"), r"ppg": ("polypropylene glycol", "polypropylene glycol", "C H O"), r"pc4s": ("PC4S (as the file is named)", "not stated", "")}),
    "xps_tio2": ("Kratos Axis (Montpellier)", {r"foil": ("Ti foil", "Ti metal, oxidised surface", "Ti O"), r"ald": ("TiO2 membrane, ALD", "TiO2", "Ti O"), r"memb": ("TiO2 membrane", "TiO2", "Ti O")}),
    "xps_agpd": ("SPECS near-ambient-pressure XPS (Ag, Pd, Au, Cu series)", {r"0\.98": ("Ag0.98Pd0.02", "Ag alloy", "Ag Pd"), r"0\.95": ("Ag0.95Pd0.05", "Ag alloy", "Ag Pd")}),
    "xps_pdo": ("SPECS near-ambient-pressure XPS (Ag, Pd, Au, Cu series)", {r"": ("PdO", "PdO", "O Pd")}),
    "xps_pd_ox": ("SPECS near-ambient-pressure XPS (Ag, Pd, Au, Cu series)", {r"": ("Pd, oxidised in the instrument", "Pd metal", "O Pd")}),
    "xps_metals_o2": ("SPECS near-ambient-pressure XPS (Ag, Pd, Au, Cu series)", {r"\bCu\b": ("Cu", "Cu", "Cu"), r"\bAu\b": ("Au", "Au metal", "Au"), r"\bAg\b": ("Ag", "Ag metal", "Ag")}),
    "xps_metals_he": ("SPECS near-ambient-pressure XPS (Ag, Pd, Au, Cu series)", {r"\bCu\b": ("Cu", "Cu", "Cu"), r"\bAu\b": ("Au", "Au metal", "Au"), r"\bAg\b": ("Ag", "Ag metal", "Ag")}),
    "xps_uracil": ("Kratos Axis (organic references)", {r"": ("uracil", "uracil", "C H N O")}),
    "xps_asolectin": ("Kratos Axis (organic references)", {r"": ("soy phospholipids (asolectin)", "asolectin", "C H N O P")}),
    "xps_sns": ("XPS, model not stated (tin sulfide films)", {r"": ("tin sulfide film", "tin sulfide", "S Sn")}),
    "xps_mos2_pld": ("Scienta R3000, BACH beamline, Elettra", {r"Ref": ("MoS2 powder", "molybdenite", "Mo S"), r"": ("Li-doped MoS2 film", "molybdenite", "Li Mo S")}),
    "xps_mos2": ("Scienta R3000, BACH beamline, Elettra", {r"": ("Li-doped MoS2 film", "molybdenite", "Li Mo S")}),
    "xps_bam_tio2": ("Kratos Axis (BAM)", {r"": ("Al-coated TiO2 nanoparticles", "rutile", "Al O Ti")}),
    "xps_pda": ("XPS, model not stated (polydopamine study)", {r"CuFe": ("polydopamine with Cu and Fe", "polydopamine", "C Cu Fe N O"), r"": ("polydopamine", "polydopamine", "C N O")}),
}


@adapter(*XPS_WHAT)
def _(s):
    ins0, what = XPS_WHAT[s.sid]
    organic = s.sid in ("xps_uracil", "xps_asolectin")
    src = [(f.name, f.read_bytes(), f.name) for f in files(s.sid, r"vms$")] + [(f"{f.name}::{n}", b, n) for f in files(s.sid, r"zip$") for n, b in members(f, r"vms$")]
    for rf, b, n in src:
        seen = {}
        for d in vamas(b.decode("latin1")):
            if d["technique"] != "XPS" or "y" not in d:
                continue
            key = d["sample"] if s.sid in ("xps_agpd", "xps_metals_o2", "xps_metals_he") else n.split("/")[-1]
            hit = next(((r, w) for r, w in what.items() if re.search(r, key, re.I)), None)
            if not hit:
                print(s.sid, "sample not in the table:", key)
                continue
            raw, lab, el = hit[1]
            x = d["x"] if "inding" in d["abscissa"] else d["hv"] - d["x"]
            region = " ".join(q for q in (d["species"], d["transition"]) if q and q not in ("-1", "None")) or d["block"]
            seen[region] = seen.get(region, 0) + 1
            if s.sid == "xps_polymers" and seen[region] > 1:  # hundreds of scans that follow the damage by the X-ray beam: only the fresh surface is kept
                continue
            o = np.argsort(x)
            ins = ins0 or n.split("/")[0].replace("Thermo KAlpha", "Thermo K-Alpha")
            s.add(raw, "xps", x[o], d["y"][o], unit="eV", kind="counts", label=lab, family=None if s.sid in ("xps_polymers", "xps_pda") else "organic compound" if organic else "crystalline", instrument=ins,
                  sample=f"{n.split('/')[0] + '-' if '/' in n else ''}{key}", raw_file=f"{rf}#{d['block']}/{seen[region]}",
                  cond=dict(region=region, photon_energy_eV=d["hv"], pass_energy_eV=d["pass_eV"] if d["pass_eV"] < 1e4 else None, scan_number=seen[region], elements_expected=el.split() or None, sample_note=d["sample"],
                            energy_axis="binding energy = photon energy - kinetic energy, no charge correction applied here"))


# ================================================================ X-ray absorption
def xas(s, raw, x, y, edge, **k):
    c = dict(edge=edge, elements_expected=k.pop("el", None), **k.pop("cond", {}))
    return s.add(raw, "xas", x, y, unit="eV", kind=k.pop("kind", "absorption"), cond=c, **k)


@adapter("xas_lisa")
def _(s):
    f = files(s.sid, r"zip$")[0]
    for n, b in members(f, r"xdi$"):
        t = dec(b)
        h = dict(re.findall(r"^# ([\w.]+):\s*(.*)$", t, re.M))
        a = np.array([[num(q) for q in ln.split()] for ln in t.splitlines() if ln.strip() and not ln.startswith("#")])
        cols = [h[f"Column.{i}"].split()[0] for i in range(1, a.shape[1] + 1)]
        fo = h["Sample.formula"].strip()
        T = re.search(r"_(\d+)K", n)
        for nm in [c for c in cols[1:] if c != "murefer"][:1]:
            xas(s, h["Sample.name"].strip(), a[:, 0], a[:, cols.index(nm)], f"{h['Element.symbol'].strip()} {h['Element.edge'].strip()}", el=elements(fo), label={"Cu": "Cu", "Fe": "ferrite", "Fe2O3": "hematite"}.get(fo, fo), family="crystalline",
                instrument="ESRF BM08 LISA beamline", temp=float(T[1]) - 273.15 if T else 20.0, sample=stem(n), raw_file=f"{f.name}::{n}", cond=dict(formula=fo))


@adapter("xas_cd", "xas_as", "xas_foils", "xas_p", "xas_c1s")
def _(s):
    if s.sid == "xas_cd":
        for f in files(s.sid, r"txt$"):
            nm = re.sub(r"^mu\(x\)_+|^mu_x_+| avg of.*|_?merge.*|_\d+$", "", stem(f.name)).strip("_ ")
            a = np.loadtxt(io.StringIO(dec(f.read_bytes())), comments="#")
            sc = re.search(r"avg of (\d+)", f.name)
            xas(s, nm, a[:, 0], a[:, 1], "Cd K", el=["Cd"], label="cadmium compound", family="crystalline", instrument="SOLEIL SAMBA beamline", sample=nm, raw_file=f.name, cond=dict(scans_averaged=int(sc[1]) if sc else None))
    elif s.sid == "xas_as":
        for f in files(s.sid, r"dat$"):
            nm = f.name[:-4].replace("_XANES", "")
            rows = [re.findall(r"[-+]?\d+\.\d+(?:E[-+]?\d+)?", ln) for ln in dec(f.read_bytes()).splitlines() if not re.match(r"\s*#", ln)]  # some files are saved as rich text
            a = np.array([[float(q) for q in r[:2]] for r in rows if len(r) >= 2])
            nm = {"As_K_fds": "K-feldspar with As", "As_biotite": "biotite with As", "As_tourmaline": "tourmaline with As"}.get(nm, nm)
            xas(s, nm, a[:, 0] * (1000 if a[0, 0] < 100 else 1), a[:, 1], "As K", el=["As"], family="crystalline", kind="fluorescence", instrument="synchrotron beamline (arsenic reference minerals)", sample=nm, raw_file=f.name)
    elif s.sid == "xas_foils":
        f = files(s.sid, r"zip$")[0]
        for n, b in members(f, r"dat$"):
            e, T = re.match(r"(\w+?)_foil_(\d+)K", stem(n)).groups()
            rows = [[num(q) for q in ln.split()] for ln in dec(b).splitlines() if ln.strip() and not ln.startswith("#")]
            a = np.array([r for r in rows if len(r) == len(rows[-1]) and r[0] == r[0]])
            e = e.split("_")[-1]
            s.add(f"{e} foil", "xas", a[:, 0], a[:, 1], unit="1/angstrom", kind="EXAFS chi(k)", cond=dict(edge="W L3" if e == "W" else f"{e} K", elements_expected=[e], processed="background removed by the authors"), label="Cu" if e == "Cu" else f"{e} metal", family="crystalline", form="foil", temp=float(T) - 273.15, instrument="synchrotron beamline (temperature-dependent metal foils)", sample=f"{e} foil", raw_file=f"{f.name}::{n}")
    elif s.sid == "xas_p":
        for f in files(s.sid, r"txt$"):
            n = stem(f.name)
            aq = n.startswith("aqueous")
            nm = re.sub(r"^aqueous_|^[a-i]_|_exp.*", "", n).replace("_", " ")
            nm = "red phosphorus" if nm.lower() == "redp" else nm
            a = np.loadtxt(io.StringIO(dec(f.read_bytes())), comments="#")
            xas(s, nm + (" in water" if aq else ""), a[:, 0], a[:, 1], "P L2,3" if "PL23" in n else "P K", el=["P"], label="phosphorus compound", family="liquid" if aq else "crystalline", phase="solution" if aq else None, solvent="water" if aq else None, kind="fluorescence",
                instrument="BESSY II beamline (phosphorus compounds)", sample=nm, raw_file=f.name)
    else:
        f = files(s.sid, r"xlsx$")[0]
        sh = sheets(f)
        key = next(d for n, d in sh.items() if n.startswith("key"))
        what = {str(r[0]).strip(): str(r[1]) for r in key.iloc[1:].values.tolist()}
        d = next(d for n, d in sh.items() if "export" in n)
        for j in range(0, d.shape[1] - 1):
            nm = str(d.iat[0, j]).strip()
            if nm in ("nan", "None", ""):
                continue
            xas(s, nm, d.iloc[2:, j].map(num), d.iloc[2:, j + 1].map(num), "C K", el=["C"], label=nm if nm != "PE-lipid" else "lipid", family="organic compound", instrument="ALS beamline 5.3.2.2 STXM", sample=nm, raw_file=f"{f.name}#col{j}", cond=dict(description=what.get(nm)))


@adapter("miller_2022")
def _(s):
    """Raw spectra where the deposit has them, the authors' processed ones for the other specimens. data/miller_2022_labels.csv holds what the paper
    calls each specimen and whether its spectrum shows that material. Specimens whose spectrum does not are kept, but unmapped."""
    what = pd.read_csv(ROOT / "data/miller_2022_labels.csv").set_index("particle")
    only = {("BIOL012", "532"): "not visible", ("PLAS259", "532"): "not visible"}
    z, seen = files(s.sid, r"zip$")[0], set()

    def put(p, x, y, laser, raw_file, instrument, kind, **cond):
        w = what.loc[p]
        check = only.get((p, laser), w.label_check)
        ok = check in ("agrees", "library match")
        s.raman(w.name_in_paper, x, y, label=w.classify_as if ok else "claimed, not confirmed", basis="library_match" if check == "library match" else "known_material", sample=p,
                raw_file=raw_file, instrument=instrument, kind=kind, form=None, cond=dict(laser_nm=int(laser) if laser else None, object=w.object, claimed_label=classify(w.classify_as)[0], label_check=check, label_check_reason=w.reason, **cond))
        seen.add(p)

    for n, b in sorted(members(z, r"csv$"), key=lambda q: "24544" in q[0]):  # 33 files are in the zip twice, under a second name
        k, num_, laser = re.search(r"(PLAS|BIOL) (\d+) (\d+) nm", n).groups()
        a = np.array([[float(q) for q in ln.split(",")[:2]] for ln in dec(b).splitlines()[2:] if ln.strip(", ")])
        shift = dict(axis_note="lines read about 6 to 8 cm-1 low against the 532 nm spectra of the same specimens; not corrected. The paper gives the laser as 785 nm") if laser == "780" else {}
        put(k + num_, a[:, 0], a[:, 1], laser, f"{z.name}::{n}", "HORIBA XploRA PLUS (S&N Labs)" if laser == "780" else "Thermo Scientific DXR Raman microscope (S&N Labs)", "intensity", **shift)
    f = files(s.sid, r"csv$")[0]
    for p, d in pd.read_csv(f).groupby("PARTICLE"):
        if p not in seen:
            put(p, d.WAVE, d.INTENSITY, None, f"{f.name}#{p}", "Raman microscope, one of two (S&N Labs)", "relative intensity 0-1, baseline removed and smoothed by the authors", laser_note="532 or 785 nm; the file does not say which")
