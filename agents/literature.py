"""Adapters for data published with a paper: supplementary files on Figshare and Zenodo deposits that name their article.

Same rules as adapters.py. The state of the specimen (phase, form, solvent, temperature, preparation) comes from the file, the
deposit's own text or the paper; where all specimens of a source share it, it sits in registry.py under "state".
"""
import io, re, zipfile
import numpy as np, pandas as pd
from .harvest import adapter, dec, dsc_cond, files, members, netzsch, num, ramps, table, xy
from .adapters import stem, xl

sheets = lambda p: pd.read_excel(p, sheet_name=None, header=None, engine="calamine")
clean = lambda n: re.sub(r"\\[+-]\(([^)]*)\)", r"\1", str(n)).strip()  # Origin's sub/superscript codes


def curves(d, r, body):
    """(name, x, y) from a sheet where some columns are axes and others signals; r is the row that names the signals."""
    x = None
    for j in range(d.shape[1]):
        v = d.iloc[body:, j].map(num).to_numpy()
        ok = v[np.isfinite(v)]
        if len(ok) < 20:
            continue
        s = np.diff(ok)
        if (s > 0).all() or (s < 0).all():
            x = v
        elif x is not None:
            yield clean(d.iat[r, j]), x, v


def mettler(text):
    """(curve name, column names, array) of each curve in a Mettler Toledo STARe text export."""
    for part in re.split(r"(?:Kurvenname|Curve Name):", text)[(1 if "urvenname:" in text or "Curve Name:" in text else 0):]:
        head = re.search(r"^\s*Index\s+(.*)$", part, re.M)
        if head:
            name = next((ln.strip() for ln in part.splitlines() if ln.strip()), "")
            yield name, head[1].split(), table(part[head.end():])


def runs(s, raw, T, y, t=None, rate=None, cond=None, sample=None, raw_file=None, **k):
    """A DSC programme cut into heating and cooling ramps; t in minutes."""
    n = 0
    for d, i, r in ramps(T, y, t):
        n += d == "heating"
        r = rate or (round(r, 1) if r else None)
        s.dsc(raw, T[i], y[i], sample=sample, raw_file=f"{raw_file}#ramp{i[0]}", **k,
              cond={**(cond or {}), d + "_rate_K_min": r, "segment": d, "read_from_heat": n if d == "heating" else None})


# ================================================================ thermogravimetry
@adapter("tga_textiles")
def _(s):
    long = dict(cotton="cellulose", polyester="PET", polyamide="PA", elastane="elastane", wool="wool", polyacryle="PAN", bamboo="cellulose (bamboo)")
    for f in files(s.sid, r"txt$"):
        m, cols, a = netzsch(dec(f.read_bytes()))
        n = stem(f.name).replace("_", " ")
        comp = {}
        for w, c in re.findall(r"(\d+) (?:r-)?([a-z]+)", n):
            comp[long[c]] = comp.get(long[c], 0) + float(w)
        c = dsc_cond(m)
        s.tga(n, a[:, 0], a[:, cols.index("Mass/%")], comp=comp or None, mix="polymer_blend" if comp else None, sample=n, raw_file=f.name,
              label={"Tencel": "cellulose", "Polyacryle": "polyacrylonitrile", "polester polyuretane coated": "polyester coated with polyurethane"}.get(n, re.sub(r"Nylon (\S+)", r"nylon \1", n)),
              instrument="NETZSCH STA 449F3", cond={q: c.get(q) for q in ("heating_rate_K_min", "sample_mass_mg", "atmosphere", "gas_flow_ml_min", "pan_type")})


@adapter("tga_plapbsu")
def _(s):
    f = files(s.sid)[0]
    for sh, d in sheets(f).items():
        for j in range(0, d.shape[1] - 1, 4) if sh.startswith("data") else ():
            n = clean(d.iat[0, j])
            s.tga(n, d.iloc[2:, j].map(num), d.iloc[2:, j + 1].map(num), label="PLA" if re.fullmatch(r"PLA_\d", n) else "PLA-co-PBSu copolymer", sample=f"{sh}-{n}",
                  raw_file=f"{f.name}#{sh}/{n}", instrument="TGA, model not stated (PLA-co-PBSu study)", cond=dict(copolymer="PBSu" in n, atmosphere=None))


@adapter("tga_biochar")
def _(s):
    f = files(s.sid)[0]
    for sh, d in sheets(f).items():
        for j in range(0, d.shape[1] - 1, 3) if "Mass" in sh else ():
            pla(s, "tga", clean(d.iat[0, j]), d.iloc[3:, j].map(num), d.iloc[3:, j + 1].map(num), f"{f.name}#{sh}/{j}", "TGA, model not stated (biochar composite study)")


def pla(s, how, n, x, y, rf, inst, **k):
    """PLA and PLA with the filler and weight percentage named in the label."""
    m = re.search(r"([\d.]+) ?%", n)
    w = float(m[1]) if m else 0
    fill = re.search(r"SWP\d+|OBSBM8|OBS|LDH", n)
    fill = {"OBS": "organosolv lignin", "OBSBM8": "organosolv lignin, ball-milled 8 h", "LDH": "layered double hydroxide"}.get(fill and fill[0], f"biochar {fill[0]}" if fill else None)
    bare = fill and not w and "PLA" not in n  # the filler measured on its own
    getattr(s, how)(n, x, y, label=fill if bare else "PLA", comp={"PLA": 100 - w, fill: w} if w else None, mix="filled_polymer" if w else None, sample=n, raw_file=rf, instrument=inst, **k)


@adapter("tga_pla_stearate")
def _(s):
    names = {"Ca": "calcium stearate", "Zn": "zinc stearate", "GO": "graphene oxide"}
    for f in files(s.sid, r"csv$"):
        n = re.search(r"PLA_?(.*?)\.\w+$", f.name)[1]
        a = table(dec(f.read_bytes()), ";")
        m = re.match(r"([\d.]+)(Ca|Zn|GO)", n)
        s.tga(f"PLA {n}", a[:, 0], a[:, 2], label="PLA", comp={"PLA": 100 - float(m[1]), names[m[2]]: float(m[1])} if m else None, mix="filled_polymer" if m else None, sample=n,
              raw_file=f.name, instrument="TA Instruments SDT, model not stated (PLA stearate study)")


@adapter("tga_polyisoprene")
def _(s):
    f = files(s.sid)[0]
    for n, b in members(f, r"weight \(%\)\.txt$"):
        if "erivative" in n:
            continue
        code, r = n.split("/")[-2], re.search(r"(\d+)'", n)[1]
        s.tga(f"polyisoprene {code}", *xy(dec(b), 3), sample=code, raw_file=f"{f.name}::{n}", instrument="PerkinElmer STA (.stad files), model not stated",
              cond=dict(heating_rate_K_min=float(r), atmosphere="nitrogen", architecture="hyperbranched" if code.startswith("H") else "linear"))


@adapter("thermal_pha")
def _(s):
    f = files(s.sid)[0]
    for n, b in members(f, r"(TGA|DSC)/.*xlsx$"):
        d = pd.read_excel(io.BytesIO(b), header=None)
        a = d.iloc[2:].map(num).to_numpy(float)
        ox = re.search(r"Ox-\d+", n)
        raw = f"{ox[0]} (PHBV / P(3HB-co-4HB) series)" if ox else "poly(5-hydroxyvalerate)" if "P5HV" in n else "poly(3-hydroxy-2,2-dimethylbutyrate)"
        k = dict(label=None if not ox else "PHA", comp={"PHBV": None, "P(3HB-co-4HB)": None} if ox else None, mix="polymer_blend" if ox else None, sample=ox[0] if ox else raw)
        if "/TGA/" in n:
            s.tga(raw, a[:, 1], a[:, 2], raw_file=f"{f.name}::{n}", instrument="TA Instruments TGA, model not stated (PHA fabrication study)", **k)
        else:
            runs(s, raw, a[:, 1], a[:, 2], a[:, 0], raw_file=f"{f.name}::{n}", instrument="TA Instruments DSC, model not stated (PHA fabrication study)", **k)


SOFT = {"Dragon Skin": "silicone", "Ecoflex": "silicone", "Mold Max": "silicone", "Mold Star": "silicone", "Filaflex": "TPU", "NinjaFlex": "TPU", "Cheetah": "TPU"}


@adapter("thermal_softrobotics")
def _(s):
    for f in files(s.sid, r"zip$"):
        for n, b in members(f, r"csv$"):
            nm = stem(n)
            k = dict(label=next((v for p, v in SOFT.items() if nm.startswith(p)), None), sample=nm, raw_file=f"{f.name}::{n}")
            a = pd.read_csv(io.BytesIO(b), encoding="utf-8", encoding_errors="replace").to_numpy(float)
            if "degradation" in f.name:
                a = a[~((a[:, 0] == 2) & (a[:, 1] == 0))]  # a marker row the instrument wrote between two program steps
                s.tga(nm, a[:, 0], a[:, 1], instrument="TGA, model not stated (soft robotics elastomer study)", **k)
            else:
                runs(s, nm, a[:, 1], a[:, 2], a[:, 0], instrument="DSC, model not stated (soft robotics elastomer study)", **k)


@adapter("thermal_plastarch")
def _(s):
    blend = lambda n: dict(label="PLA", comp={"PLA": None, "starch": None, **({"chitin" + (", phthalic-modified" if "MCH" in n else ""): None} if "CHITIN" in n else {})} if "STARCH" in n else None,
                           mix="polymer_blend" if "STARCH" in n else None, sample=n.replace("/", "-"))
    f = files(s.sid, r"^tga")[0]
    d = xl(f, sheet_name="Sheet1")
    r = next(i for i in range(20) if "Sample Temp" in str(d.iat[i, 0]))
    T = d.iloc[r + 1:, 0].map(num).to_numpy()
    for j in range(1, 5):
        y = d.iloc[r + 1:, j].map(num).to_numpy()
        n = d.iat[r, j].strip()
        s.tga(n, T, 100 * y / np.nanmax(y[:50]), raw_file=f"{f.name}#{n}", instrument="TA Instruments Q500", cond=dict(heating_rate_K_min=10.0, sample_mass_mg=round(float(np.nanmax(y[:50])), 2), atmosphere="air"), **blend(n))
    for f in files(s.sid, r"^DSC"):
        a = table(dec(f.read_bytes()))
        n = stem(f.name)[4:]
        runs(s, n, a[:, 1], a[:, 2], a[:, 0], raw_file=f.name, instrument="PerkinElmer DSC 6", kind="heat flow mW", **blend(n))


@adapter("thermal_rcf_tape")
def _(s):
    for f in files(s.sid, r"zip$"):
        for n, b in members(f, r"csv$"):
            _, cols, a = next(mettler("Curve Name:\n x\n" + dec(b)))
            T, y = a[:, 1 + cols.index("Ts")], a[:, -1]
            k = dict(comp={"PA6": None, "recycled carbon fibre": None}, mix="filled_polymer", label="PA6", raw_file=f"{f.name}::{n}", sample=stem(n))
            if "TGA" in f.name:
                fil = "Wrapping" in n
                s.tga("PA6 wrapping filament" if fil else "recycled carbon staple fibre with PA6", T, y, instrument="Mettler Toledo TGA, model not stated (rCF tape study)", form="fibre", **(k | dict(comp=None, mix=None) if fil else k))
            else:
                runs(s, "PA6 / recycled carbon fibre tape", T, y, a[:, 1] / 60, instrument="Mettler Toledo DSC 3", kind="heat flow mW", prep="consolidated at " + n.split("/")[-2].replace("_", ", "), **k)


@adapter("nanocellulose")
def _(s):
    f = files(s.sid, r"zip$")[0]
    for n, b in members(f, r"csv$"):
        nm = stem(n)
        k = dict(label="cellulose" if nm.endswith("BNC") else "cellulose ester", sample=nm.split(" ", 1)[1], raw_file=f"{f.name}::{n}")
        if b[:2] == b"PK":  # an Excel workbook saved under a .csv name
            d = pd.read_excel(io.BytesIO(b), header=None)
            a = d.map(num).to_numpy(float)
        else:
            a = table(dec(b), ",")
        raw = nm.split(" ", 1)[1].replace("BNC", "bacterial nanocellulose")
        if nm.startswith("TGA"):
            s.tga(raw, a[:, 0], a[:, 1], instrument="TGA, model not stated (nanocellulose study)", **k)
        elif nm.startswith("FTIR"):
            s.ir(raw, a[:, 0], a[:, 1], kind=ir_kind(a[:, 1]), instrument="FTIR, model not stated (nanocellulose study)", **k)


def ir_kind(y):
    """% transmittance sits near 100 between bands, absorbance near 0."""
    return "transmittance %" if np.nanmedian(y) > 20 else "transmittance" if np.nanmedian(y) > .6 and np.nanmax(y) < 1.3 else "absorbance"


# ================================================================ calorimetry
@adapter("dsc_pbt_sspc", "dsc_ptt_sspc")
def _(s):
    p = "PBT" if "pbt" in s.sid else "PTT"
    for f in files(s.sid, r"(PBT|PTT).*txt$"):
        for i, (n, cols, a) in enumerate(mettler(dec(f.read_bytes()))):
            code = stem(f.name).lstrip("^")
            cat = re.search(r"Oct|SnO|Zr", code)
            ann = re.search(r"(\d\d)-(\d+)", code)
            runs(s, f"{p} {code}", a[:, 1 + cols.index("Ts")], a[:, -1], a[:, 1] / 60, label={"PBT": "PBT", "PTT": "poly(trimethylene terephthalate)"}[p], kind="heat flow mW", sample=code, raw_file=f"{f.name}#{i}",
                 instrument="Mettler Toledo DSC (STARe export), model not stated (Kricheldorf/Weidner)", cond=dict(annealing_code=ann[0] if ann else None, catalyst_code=cat[0] if cat else None),
                 prep="as received" if "or" in code.split("-")[0].split() else "annealed in the solid state (code in conditions)")


@adapter("dsc_azo")
def _(s):
    for f in files(s.sid, r"C-min"):
        m = re.match(r"(Azo-FPAE-\d+) \((\d+) 0C-min\)_(1st|2nd) (UV)?", f.name)
        x, y = xy(dec(f.read_bytes()))
        s.dsc(m[1], x, y, label="azobenzene polyether", kind="heat flow, unit not stated", sample=m[1] + ("-UV" if m[4] else ""), raw_file=f.name, instrument="DSC, model not stated (azobenzene polymer study)",
              prep="irradiated with UV light" if m[4] else "pristine", cond=dict(heating_rate_K_min=float(m[2]), segment="heating", read_from_heat=1 if m[3] == "1st" else 2))


@adapter("pet_powder")
def _(s):
    f = files(s.sid)[0]
    for n, b in members(f, r"raw/(DSC|Raman)/.*txt$"):
        if "/DSC/" in n:
            t = dec(b)
            m, cols, a = netzsch(t)
            c, seg = dsc_cond(m), int(re.search(r"-(\d)\.txt", n)[1])
            c["read_from_heat"] = {1: 1, 4: 2}.get(seg)
            s.dsc("PET", a[:, 0], a[:, next(i for i, q in enumerate(cols) if q.startswith("DSC"))], kind="heat flow mW/mg", sample=re.search(r"PET \d", n)[0], raw_file=f"{f.name}::{n}", instrument="NETZSCH DSC 204F1 Phoenix", cond=c)
        else:
            s.raman("PET", *xy(dec(b)), sample="Raman " + stem(n)[:7], raw_file=f"{f.name}::{n}", instrument="Raman, model not stated (Jangseong PET study)", cond=dict(grating="600 gr/mm"))


@adapter("pc_fibres")
def _(s):
    f = files(s.sid, "FTIR")[0]
    for n, b in members(f, r"raw/.*FTIR\.csv$"):
        a = np.loadtxt(io.BytesIO(b), delimiter=",")[1:]
        s.ir("PC", a[:, 0], a[:, 1], kind="absorbance", sample=stem(n)[:-5], raw_file=f"{f.name}::{n}", instrument="Thermo Nicolet iS5", cond=dict(scans=32, resolution_cm1=4), prep="electrospun at " + ("+31 kV" if "PC+" in n else "-31 kV"))
    f = files(s.sid, "DSC")[0]
    for n, b in members(f, r"raw/.*DSC\.txt$"):
        for i, (c, cols, a) in enumerate(mettler(dec(b))):
            runs(s, "PC", a[:, 1], a[:, 2], rate=10.0, kind="heat flow mW", sample=stem(n)[:-4], raw_file=f"{f.name}::{n}#{i}", instrument="Mettler Toledo DSC 3", prep="electrospun at " + ("+31 kV" if "PC+" in n else "-31 kV"))


# ================================================================ several techniques on one set of specimens
@adapter("piezo_pla")
def _(s):
    k = lambda g, q: dict(label="PLA", sample=f"{g}-draw{q}", form="film", prep=f"extruded film, drawn in the machine direction to ratio {q}" if str(q) != "0" else "extruded film, undrawn")
    for f in files(s.sid, r"DSC|FTIR non"):
        for sh, d in sheets(f).items():
            for j in range(0, d.shape[1] - 2, 3):
                g, q = str(d.iat[0, j]).replace(" ", "").replace("PLA", "PLA "), re.search(r"\d+", str(d.iat[1, j]))[0]
                x, y = d.iloc[1:, j + 1].map(num), d.iloc[1:, j + 2].map(num)
                if "DSC" in f.name:
                    s.dsc(g, x, y, raw_file=f"{f.name}#{sh}/{j}", instrument="DSC, model not stated (BIOHARV)", cond=dict(segment="heating"), **k(g, q))
                else:
                    s.ir(g, x, y, kind="absorbance", raw_file=f"{f.name}#{sh}/{j}", instrument="FTIR, model not stated (BIOHARV)", cond=dict(mode="transmission, unpolarised"), **k(g, q))
    f = files(s.sid, "WAXS")[0]
    for sh, d in sheets(f).items():
        for n, x, y in curves(d, 0, 2):
            q = re.search(r"ratio (\d)", n)
            g = re.search(r"PLA \d+D", n)[0]
            s.add(g, "xrd", x, y, unit="deg 2theta", kind="intensity", raw_file=f"{f.name}#{sh}/{n}", instrument="WAXS, model not stated (BIOHARV)", cond=dict(radiation=None), **k(g, q[1] if q else "0"))


@adapter("xrd_plapbsu", "ftir_plapbsu", "xrd_plalignin", "ftir_plalignin", "ftir_biochar")
def _(s):
    f = files(s.sid)[0]
    study = {"xrd_plapbsu": "PLA-co-PBSu study", "ftir_plapbsu": "PLA-co-PBSu study", "ftir_biochar": "biochar composite study"}.get(s.sid, "PLA/lignin study")
    for sh, d in sheets(f).items():
        r = next(i for i in range(8) if any(re.match(r"PLA( neat)?$", str(v)) for v in d.iloc[i]))
        body = next(i for i in range(r, 12) if num(d.iat[i, 0]) == num(d.iat[i, 0]))
        if s.sid == "ftir_biochar":
            it = [(clean(d.iat[r, j]), d.iloc[body:, j].map(num), d.iloc[body:, j + 1].map(num)) for j in range(0, d.shape[1] - 1, 3)]
        else:
            it = curves(d, r, body)
        for n, x, y in it:
            if n == "nan":
                continue
            rf = f"{f.name}#{sh}/{n}"
            prep = "quenched from the melt" if "quenched" in sh else "annealed" if "annealed" in sh else None
            kw = dict(prep=prep)
            if s.sid.startswith("xrd"):
                kw |= dict(mtype="xrd", unit="deg 2theta", kind="counts, some curves shifted for plotting", cond=dict(radiation="Cu Ka (assumed from the PLA peak at 16.5 deg)"))
                add = lambda raw, xx, yy, **q: s.add(raw, q.pop("mtype"), xx, yy, **q)
            else:
                kw |= dict(kind="absorbance")
                add = s.ir
            inst = ("XRD" if s.sid.startswith("xrd") else "FTIR") + f", model not stated ({study})"
            if "PBSu" in n:
                pure = not n.startswith("PLA")
                add(n, x, y, label="PBSu" if pure else "PLA-co-PBSu copolymer", sample=f"{sh}-{n}", raw_file=rf, instrument=inst, **kw)
            else:
                s.__dict__["_lit"] = lambda raw, xx, yy, **q: add(raw, xx, yy, **q)
                pla(s, "_lit", n, x, y, rf, inst, **kw)


@adapter("pla_ldh")
def _(s):
    C = lambda w: dict(label="PLA", comp={"PLA": 100 - w, "layered double hydroxide": w} if w else None, mix="filled_polymer" if w else None) if w is not None else \
        dict(label="PLA", comp={"PLA": None, "layered double hydroxide": None}, mix="filled_polymer")
    load = lambda n: float(m[1].replace(",", ".")) if (m := re.search(r"([\d,]+) ?_?(?:ldh|gdh)", n, re.I)) else None
    for f in files(s.sid, r"^tga.*Air\.txt$"):
        m = re.match(r"tga_(\d+)LDH_PLA_(\d+)_?Kmin_(n?g)_", f.name)
        _, cols, a = next(mettler(dec(f.read_bytes())))
        s.tga(stem(f.name)[4:], a[:, 1 + cols.index("Ts")], a[:, -1], sample=f"{m[1]}LDH-{m[3]}", raw_file=f.name, instrument="Mettler Toledo TGA, model not stated (PLA/LDH study)",
              cond=dict(heating_rate_K_min=float(m[2]), atmosphere="air", sample_code=m[3]), **C(float(m[1])))
    seen = set()
    for f in files(s.sid, r"^(dsc|ftir).*xlsx$"):
        for sh, d in sheets(f).items():
            w = load(sh)
            fil = "filament" in f.name
            k = dict(sample=f"{'filament' if fil else 'part'}-{stem(f.name).split('_')[1]}-{sh.split('.')[0]}", raw_file=f"{f.name}#{sh}", form="filament" if fil else "printed part", prep="extruded filament" if fil else "fused deposition modelling")
            if f.name.startswith("ftir"):
                if re.match(r"ldh", sh):
                    s.ir("layered double hydroxide", d.iloc[1:, 0].map(num), d.iloc[1:, 1].map(num), kind="absorbance", instrument="Bruker FTIR (.dpt export), model not stated (PLA/LDH study)", family="crystalline", **(k | dict(form="powder", prep=None)))
                else:
                    s.ir(f"PLA/LDH {sh}", d.iloc[1:, 0].map(num), d.iloc[1:, 1].map(num), kind="absorbance", instrument="Bruker FTIR (.dpt export), model not stated (PLA/LDH study)", **C(w), **k)
            else:
                a = d.iloc[1:].map(num).to_numpy(float)
                a = a[np.isfinite(a[:, 1])]
                if d.shape[1] < 6:  # time, temperature, W/g: block 2 was run on another instrument
                    runs(s, f"PLA/LDH {sh}", a[:, 1], a[:, 2], a[:, 0], instrument="TA Instruments DSC, model not stated (PLA/LDH study)", **C(w), **k)
                else:
                    runs(s, f"PLA/LDH {sh}", a[:, 5], a[:, 2], a[:, 1], kind="heat flow mW, baseline not subtracted", instrument="PerkinElmer DSC, model not stated (PLA/LDH study)", **C(w), **k)
    for f in files(s.sid, r"^xrd"):
        for sh, d in sheets(f).items():
            for r in (0,):
                for n, x, y in curves(d.ffill(axis=1) if f.name.endswith("t.xlsx") and "comparison" in f.name else d, r, 2 if "2theta" not in str(d.iat[0, 0]).lower() else 1):
                    if n == "nan":  # the name sits over the axis column of the pair
                        j = next(j for j in range(d.shape[1]) if d.iloc[2:, j].map(num).equals(pd.Series(y, index=d.index[2:])))
                        n = clean(d.iat[0, j - 1])
                    if re.search("powder|velle", n):
                        s.add("layered double hydroxide", "xrd", x, y, unit="deg 2theta", kind="counts", sample="LDH powder", raw_file=f"{f.name}#{sh}/{n}", instrument="XRD, model not stated (PLA/LDH study)", family="crystalline", form="powder")
                    else:
                        s.add(n, "xrd", x, y, unit="deg 2theta", kind="counts", sample=n, raw_file=f"{f.name}#{sh}/{n}", instrument="XRD, model not stated (PLA/LDH study)", **C(load(n)))


@adapter("tpu_lignin")
def _(s):
    f = files(s.sid)[0]
    b = sheets(f)
    kind = {"TcA": "Alcell organosolv hardwood lignin", "TcC": "hydroxypropyl kraft hardwood lignin"}

    def comp(n):
        m = re.match(r"(\d+)(Tc[AC])-(\d+)PU", n)
        return dict(comp={kind[m[2]]: float(m[1]), "TPU": float(m[3])}, mix="polymer_blend", label="TPU") if m else dict(label="TPU" if "PU" in n else "lignin")
    d = b["Sheet1"]
    for x0, cols, r in ((0, range(1, 7), 4), (8, range(9, 16), None)):
        r = r or next(i for i in range(12) if "PU" in str(d.iat[i, 9]))
        for j in cols:
            n = clean(d.iat[r, j])
            if n != "nan":
                s.ir(n, d.iloc[r + 1:, x0].map(num), d.iloc[r + 1:, j].map(num), kind="transmittance %", sample=n, raw_file=f"{f.name}#FTIR/{n}", instrument="FTIR, model not stated (lignin/TPU fibre study)", **comp(n))
    d = b["Sheet6"]
    for j, t in [(0, "TcC"), (3, "TcC"), (6, "TcC"), (10, "TcA"), (13, "TcA"), (16, "TcA")]:
        w = {0: 70, 3: 60, 6: 50, 10: 70, 13: 60, 16: 50}[j]
        n = f"{w}{t}-{100 - w}PU"
        s.tga(n, d.iloc[3:, j].map(num), d.iloc[3:, j + 2].map(num), sample=n, raw_file=f"{f.name}#TGA/{n}", instrument="TGA, model not stated (lignin/TPU fibre study)", **comp(n))


@adapter("pe_rotomould")
def _(s):
    for f in files(s.sid, r"zip$"):
        for n, b in members(f, r"txt$"):
            nm, x = stem(n), "CSG" in n
            k = dict(label="LDPE", comp={"LDPE": 95.0, "coffee grounds": 5.0} if x else None, mix="filled_polymer" if x else None, raw_file=f"{f.name}::{n}", sample=re.sub(r"^(FTIR|OIT|TGA)_", "", nm))
            raw = "PE" + (" with 5 % spent coffee grounds" if x else "")
            m = re.search(r"-RM_(\d+)g-(\d+)oC_?(\S*)", nm)
            prep = f"rotationally moulded at {m[2]} C" + (", aged 100 h under UV" if "AA" in m[3] else "") if m else "powder before moulding"
            form = "moulded part" if m else "powder"
            if "FTIR" in f.name:
                s.ir(raw, *xy(dec(b), 1), kind="absorbance", instrument="FTIR, model not stated (coffee grounds rotomoulding study)", prep=prep, form=form, **k)
            elif "TGA" in f.name and nm.endswith("_TG"):
                k |= dict(label="coffee grounds", comp=None, mix=None) if x else {}
                s.tga("spent coffee grounds" if x else raw, *xy(dec(b), 1), instrument="TGA, model not stated (coffee grounds rotomoulding study)", prep=prep, form=form, **k)
            elif "OIT" in f.name:
                x1, y1 = xy(dec(b), 1)
                s.add(raw, "dsc_oxidation", x1, y1, unit="min", kind="heat flow mW/mg", instrument="NETZSCH-type DSC, model not stated (coffee grounds rotomoulding study)", prep=prep, form=form, **k)


@adapter("peo_pvdfhfp")
def _(s):
    f = files(s.sid)[0]
    for n, b in members(f, r"Fig2b_(PEO|PVDF-HFP)|FigS02_PVDF-HFP"):
        raw = "PEO" if "PEO" in n else "PVDF-HFP"
        k = dict(label="PEO" if raw == "PEO" else "PVDF", sample=raw, raw_file=f"{f.name}::{n}")
        if "Fig2b" in n:
            s.ir(raw, *xy(dec(b), 2), kind="absorbance, normalised", instrument="FTIR, model not stated (solvent-free electrolyte study)", **k)
        else:
            s.dsc(raw, *xy(dec(b), 2), instrument="DSC, model not stated (solvent-free electrolyte study)", cond=dict(segment="heating"), **k)


# ================================================================ infrared
@adapter("blop")
def _(s):
    f = files(s.sid)[0]
    lab = lambda n: next((v for p, v in [("CPLA", "PLA"), ("PLA", "PLA"), ("PHA", "PHA"), ("Mater-Bi", "Mater-Bi (starch blend)"), ("Nature Flex", "cellulose")] if n.startswith(p)), None)
    for n, b in members(f, r"\.(csv|txt)$"):
        nm = stem(n)
        m = re.match(r"(.+?)(?: Bioplastic)? (\d+)\. (.*) (\w+)$", nm)
        if not m:
            s.dups.append(("name not understood", nm, n))
            continue
        k = dict(label=lab(nm) or f"{m[1]} (bioplastic, composition not stated)", sample=f"{m[1]}-{m[2]}", raw_file=f"{f.name}::{n}", form=m[4].lower().replace("fiber", "fibre"), cond=dict(item=m[3]),
                 prep="crystallised PLA (CPLA)" if nm.startswith("CPLA") else None)
        if n.lower().endswith("txt"):
            s.raman(m[1], *xy(dec(b)), instrument="HORIBA Raman (LabSpec 6), model not stated (BLoP library)", **k)
        else:
            a = np.array([[float(v) for v in ln.split(",")[:2]] for ln in dec(b).splitlines() if re.match(r"^[\d.]", ln)])
            a = a[np.argmax(a[:, 1] != 0):]  # the export pads the region below the detector limit with zeros
            s.ir(m[1], a[:, 0], a[:, 1], kind=ir_kind(a[:, 1]), instrument="Thermo Nicolet (OMNIC), micro-ATR, model not stated (BLoP library)", **k)


@adapter("weddell")
def _(s):
    f = files(s.sid)[0]
    b = sheets(f)
    m = b["MP Metadata "]
    c = {str(v).strip(): j for j, v in enumerate(m.iloc[0])}
    m = m.iloc[1:].set_index(c["Particle ID"])
    d = b["ATR-FTIR Spectra"]
    x = d.iloc[0, 1:].map(num).to_numpy()
    for i in range(1, len(d)):
        p = d.iat[i, 0]
        if p in m.index:
            r = m.loc[p]
            s.ir(r[c["SiMPle Substance"]], x, d.iloc[i, 1:].map(num).to_numpy(), kind="absorbance (ATR)", sample=f"particle-{p}", raw_file=f"{f.name}#{p}", basis="library_match", instrument="ATR-FTIR, model not stated (Weddell Sea study)",
                 cond=dict(mode="ATR", library_match=num(r[c["Hit quality"]]), colour=r[c["Colour"]]), form=str(r[c["Shape"]]).strip(" -") or None)


@adapter("ps_lids")
def _(s):
    f = files(s.sid)[0]
    d = pd.read_csv(f)
    x = np.array([float(c[3:]) for c in d.columns[1:]])
    for i, r in zip(d.X, d.iloc[:, 1:].to_numpy(float)):
        s.ir("PS", x, r, kind="absorbance (ATR)", sample="lids", raw_file=f"{f.name}#{i}", instrument="ATR-FTIR, model not stated (Sutton Bonington weathering study)", cond=dict(mode="ATR", exposure="0 to 24 months, not given per spectrum"))


@adapter("aged_env_ftir")
def _(s):
    f = files(s.sid)[0]
    d = next(iter(sheets(f).values()))
    x = d.iloc[5:, 0].map(num).to_numpy()
    for j in range(1, d.shape[1]):
        p, t, h, r = d.iloc[:4, j]
        s.ir(p, x, d.iloc[5:, j].map(num).to_numpy(), kind="absorbance", sample=f"{p}-{t}-{h}h-{r}", raw_file=f"{f.name}#col{j}", instrument="FTIR, model not stated (metal sorption ageing study)", prep=str(t) + (f", {h} h" if h else ""))


@adapter("pet_interlab")
def _(s):
    for f in files(s.sid, r" 0[12]_"):
        d = xl(f, sheet_name="insert your data here")
        for j in range(6, d.shape[1]):
            n = d.iat[2, j]
            if isinstance(n, str) and str(d.iat[3, j]).strip() == "T":
                lab = re.match(r"\((\w)\)", n)
                pet = re.sub(r"^\(\w\) ", "", n).startswith("PET")
                s.ir(n, d.iloc[4:, j - 1].map(num), d.iloc[4:, j].map(num), label="PET" if pet else "not PET (" + n + ")", kind="transmittance %", basis="expert_assignment", sample=n, raw_file=f"{f.name}#{n}",
                     instrument=f"micro-FTIR, laboratory {lab[1]} (PlasticTrace)" if lab else "micro-FTIR, laboratory not stated (PlasticTrace)", form="particle")


@adapter("phbv_rhodo")
def _(s):
    for f in files(s.sid, r"^FT-IR"):
        n = stem(f.name)[6:].strip()
        x, y = xy(dec(f.read_bytes()), 1)
        s.ir({"commercial TPA": "terephthalic acid", "TAGs": "bacterial triacylglycerols"}.get(n, n if "REX" not in n else "residue of depolymerised PET"), x, y, kind=ir_kind(y), sample=n, raw_file=f.name,
             instrument="FTIR, model not stated (Rhodococcus PHBV study)")


# ================================================================ raman
@adapter("raman_aged")
def _(s):
    f = files(s.sid)[0]
    for p, d in sheets(f).items():
        x, air, cat = d.iloc[4:, 0].map(num).to_numpy(), None, None
        for j in range(1, d.shape[1]):
            air = d.iat[1, j] if isinstance(d.iat[1, j], str) else air
            cat = d.iat[2, j] if isinstance(d.iat[2, j], str) else cat
            T = float(re.search(r"\d+$", str(d.iat[3, j]).split(".")[0])[0])
            c = int(cat.split()[1])
            # the authors sort the spectra into four categories; from the third on the polymer has turned into something else
            s.raman(p if c < 3 else f"{p}, thermally degraded (category {c})", x, d.iloc[4:, j].map(num).to_numpy(), label={"PAM": "polyacrylamide"}.get(p, p) if c < 3 else "thermal degradation product", temp=T, sample=p,
                    raw_file=f"{f.name}#{p}/{j}", instrument="Raman with heating stage, model not stated (incineration study)", cond=dict(atmosphere="air" if "Air" in air else "nitrogen", authors_category=c))


@adapter("raman_aspex")
def _(s):
    f = files(s.sid)[0]
    b = pd.read_excel(f, sheet_name=["Spectra+ID", "Raman Database"], header=None)
    short = lambda n: re.sub(r"^(P[SK]{2}D ?\d+|PKSD \d+|RSH Polymere|P\S+tz Folien|Kunstfaser|Naturfaser|Tierfaser|Betec|BIOMER|Alroko)\s+", "", str(n)).strip()
    inst = "micro-Raman, model not stated (ASPEx study)"
    d = b["Raman Database"]
    x = d.iloc[0, 1:].map(num).to_numpy()
    for i in range(1, len(d)):
        s.raman(d.iat[i, 0], x, d.iloc[i, 1:].map(num).to_numpy(), label=short(d.iat[i, 0]), sample=f"reference-{d.iat[i, 0]}", raw_file=f"{f.name}#database/{i}", instrument=inst, kind="intensity, baseline removed by the authors")
    d = b["Spectra+ID"]
    c = next(j for j in range(5, 60) if num(d.iat[0, j]) == num(d.iat[0, j]))
    x = d.iloc[0, c:].map(num).to_numpy()
    for i in range(1, len(d)):
        s.raman(d.iat[i, 0], x, d.iloc[i, c:].map(num).to_numpy(), label=short(d.iat[i, 0]), sample=f"particle-{i}", basis="library_match", raw_file=f"{f.name}#spectra/{i}", instrument=inst, form="particle", cond=dict(match_quality=num(d.iat[i, 2])))


@adapter("raman_duv")
def _(s):
    for f in files(s.sid, r"^(F2|F3|S1|S2|S3)"):
        for n, b in members(f, r"\.(asc|txt)$"):
            nm = stem(n.replace(".asc", ".txt"))
            m = re.search(r"\b(HDPE|LDPE|PP|PE|PET)\b", nm)
            if not m or "sleeve inside" in nm:
                s.dups.append(("object without a stated polymer, left out", nm, f.name))
                continue
            vis = "532" in nm
            s.raman(m[1], *xy(dec(b)), sample=re.sub(r"\s*-?\s*(\d+)?\s*-?\s*(Moving|Static|Lab)?$", "", nm).lower(), raw_file=f"{f.name}::{n}", instrument="532 nm Raman microscope (NTCP study)" if vis else "deep-UV Raman, 248.6 nm (NTCP study)",
                    form="packaging", cond=dict(laser_nm=532 if vis else 248.6, object=nm, belt="moving" if "oving" in n else "static"))


@adapter("raman_peg")
def _(s):
    f = files(s.sid)[0]
    d = xl(f, sheet_name="unprocessed-normalized")
    x = d.iloc[0, 1:].map(num).to_numpy()
    for i in range(1, len(d)):
        n = str(d.iat[i, 0])
        s.raman(n, x, d.iloc[i, 1:].map(num).to_numpy(), label="polyethylene glycol", sample=n, raw_file=f"{f.name}#{i}", kind="intensity, normalised", instrument="confocal Raman microscope, 633 nm (PEG study)",
                cond=dict(laser_nm=633, molar_mass_kg_mol=int(re.search(r"PEG(\d+)k", n)[1]), averaged=True))


# ================================================================ diffraction
@adapter("xrd_pvdf_nax", "xrd_epoxy_y2o3")
def _(s):
    f = files(s.sid)[0]
    epoxy = "epoxy" in s.sid
    for n, b in members(f, r"05_Organized/.*\.txt$" if not epoxy else r"DATA/.*(ras|csv)$"):
        t = dec(b)
        if n.endswith("ras"):
            t = t[t.index("*RAS_INT_START"):]
        a = table("\n".join(ln.rstrip(",") for ln in t.splitlines() if re.match(r"^\s*[\d.]", ln)), "," if n.endswith("csv") else None)
        base, fill = ("epoxy", "yttrium oxide") if epoxy else ("PVDF", "zeolite NaX")
        w = re.search(r"NaX_(\d+)pct|(\d+)% ?Y2O3", n)
        w = float(w[1] or w[2]) if w else 0.0
        s.add(f"{base}" + (f" + {w:g} % {fill}" if w else ""), "xrd", a[:, 0], a[:, 1], unit="deg 2theta", kind="counts", label=base, comp={base: 100 - w, fill: w} if w else None, mix="filled_polymer" if w else None, sample=f"{fill}-{w:g}",
              raw_file=f"{f.name}::{n}", instrument="Rigaku SmartLab", cond=dict(radiation="Cu Ka"), prep=None if epoxy else "baked at 100 C for 24 h" if "/After" in n else "before baking")


@adapter("waxs_plape")
def _(s):
    f = files(s.sid)[0]
    for n, b in members(f, r"radial_output/.*dat$"):
        a = table("\n".join(ln for ln in dec(b).splitlines() if not ln.startswith("#")))
        q = a[:, 0]
        th = 2 * np.degrees(np.arcsin(np.clip(q * 1.541 / (4 * np.pi), 0, 1)))
        s.add("PLA/PE blend", "xrd", th, a[:, 1], unit="deg 2theta", kind="intensity", comp={"PLA": None, "PE": None}, mix="polymer_blend", sample=stem(n.replace(".dat", "")), raw_file=f"{f.name}::{n}",
              instrument="MAR 2300 image plate, Cu Ka (Laboratoire de Physique des Solides)", cond=dict(radiation="Cu Ka", axis_converted_from="q in 1/A, wavelength 1.541 A"))
