"""Rubbers, adhesives, coatings, fibre composites, wood, leather and natural fibres, collected for version 6.

Importing this module adds the sources to the registry and their readers to the harvester.
usage: python -m agents.soft_materials fetch | build
"""
import io, json, re, sys, zipfile
import numpy as np
import pandas as pd

from .harvest import OUT, RAW, adapter, dec, files, members, num, xy
from .literature import sheets
from .registry import SOURCES, dv, fig, zen
from .version4 import NOT_STATED, books, exo, men, opus, pairs, ramps, segments, ta



def doi(name, lic="CC-BY-4.0", **kw):
    """A deposit known by its DOI alone; the harvester has no fetcher for these archives."""
    return dict(kind="doi", rec=name, patterns=[], licence_id=lic, url=f"https://doi.org/{name}", status="cleared", **kw)


NC3 = dict(lic="CC-BY-NC-3.0")
SOFT = {
    # adhesives
    "tapes_dubai": men("47kwp3szsj", 2, r"zip$", r"metadata", r"README", state=dict(form="tape")),
    "adh_ep5089_dsc": men("tt87pfzkkg", 1),
    "adh_paleo_tga": men("z69zs69mpg", 1, r"TGA", **NC3),
    "adh_prisma": zen(17349648),
    "adh_cyanoacrylate": zen(5105578, r"Raw"),
    "adh_dicy_epoxy": men("d2k394wjfb", 1, r"txt$"),
    "tapes_xrd": men("h6b36vt4st", 2, r"\.txt$", r"xls|csv|pdf|docx"),
    "wood_nonwood_plasma": zen(16570914, r"FTIR", r"XPS"),
    # coatings and paints
    "paint_acrylic_bilbao1": men("486sbrfttr", 1, **NC3),
    "paint_acrylic_bilbao2": men("7gpc6c6b63", 2, **NC3),
    "lacquer_nitrocellulose": zen(7355017, r"FTIR"),
    "paint_photocurable": zen(17696014),
    "paint_oil_cadmium": zen(21652776),
    "paint_oil_oslo": zen(13359559, r"FTIR", lic="CC-BY-NC-ND-4.0", public_ok=False),
    "lacquer_kuancai": zen(23971563, r"data\.zip", r"README"),
    "coating_wood_weathering": zen(22971354),
    "coating_radical_scavenger": zen(18402662, r"ATR", r"README"),
    # rubbers and elastomers
    "tyre_pyrolysis": men("m72tyjb8nr", 2, r"xls", r"csv$", r"TG", r"docx|txt$"),
    "silicone_curing": men("pndj7x373y", 1, r"DSC", r"Aging"),
    "sbr_membrane_dma": zen(23663324),
    "tpae_pa1012": men("bh85967jdz", 1),
    "myrcene_vitrimer": dv("borealisdata.ca", "doi:10.5683/SP3/0ZYXDP", lic="CC-BY-NC-ND-4.0", public_ok=False),
    # fibre composites
    "cfrp_prepreg_tga": zen(14797115),
    "smc_50007150": zen(10401362), "smc_50009092": zen(10401961),
    "blade_gfrp_tga": zen(17295153, r"TGA"),
    "cf_lmpaek": men("wh9w9gysd6", 2),
    "adh_blade_dma": men("5rgwzw6jn3", 1, r"DMA"),
    "adh_epoxy_aging_dma": men("b7hyvbc2t5", 2, r"DMA"),
    "adh_ep5089_dma": men("k6pggf8zxw", 1),
    "pla_hemp": men("f2jt9sfxmf", 1, r"DSC Data"),
    "pla_jute": zen(4015439, lic="CC0-1.0"),
    # wood, bamboo and lignin
    "wood_acetylated": zen(12570844, r"Unproc", r"Mass"),
    "wood_rot_nir1": zen(7980675, r"csv$"), "wood_rot_nir2": zen(15828807, r"csv$"),
    "wood_fire": zen(21368109), "wood_glulam_nir": zen(4736103), "wood_waste_nir": zen(4896523),
    "wood_pine_raman": zen(4094665, r"Native", r"wavenumbers"),
    "wood_beech_oak": fig(12024840),  # figshare gives no licence; the DOI record at DataCite says CC BY 4.0
    "wood_pulp_tga": fig(31268203, r"ASC$", r"Raw_TGA", r"FTIR\.csv$"),
    "wood_myrtle": men("696pvskktv", 1, r"txt$"),
    "wood_amazon_nir": men("ftmr7ryjrk", 1),
    "wood_historical": men("nhjwh4srb3", 1),
    "wood_minicor": zen(15274693, lic=NOT_STATED, public_ok=False),
    "wood_medieval": zen(18430797, r"FTIR"),
    "wood_mycelium": zen(21275038),
    "wood_coir_silk": men("dw9mrddpbf", 1, r"FTIR|TGA"),
    "bamboo_naoh": zen(5218787, lic="CC0-1.0"), "bamboo_zno": zen(5008813, r"zip$", lic="CC0-1.0"),
    "lignin_organosolv": zen(15863753), "lignin_kraft_fractions": zen(21259994, r"^FTIR", r"^Py-GCMS\.zip"),
    "lignin_carbon_precursor": zen(3631576, r"xlsx$"), "lignin_poznan": zen(14801975, r"AR-FT"),
    "pulp_kraft": zen(21789850),
    # leather, collagen, animal and plant fibres
    "leather_vegetable_tga": zen(8303239, r"TGA", r"README", lic="CC0-1.0"),
    "leather_vasa1": zen(10572840, r"FTIR", r"Raman"), "leather_vasa2": zen(17358227, r"FTIR", r"Raman"),
    "collagen_carp": men("spn7rg5b3x", 2, r"xlsx"),
    "keratin_feathers": men("mvkmykn2j6", 1, r"csv$", r"XRD"),
    "textile_fibres_kcl": men("rx3fjgz96x", 3, r"csv$|xlsx$|txt$|md$|zip$"),
    "textiles_workwear_nir": zen(18269172, r"csv$"),
    "silk_weighted": zen(13387213, r"csv$"), "silk_spider_colour": zen(4961735, r"XRD", lic="CC0-1.0"),
    "hemp_nanocellulose": zen(4715737, r"TGA", r"XRD", r"FTIR"), "hemp_antibacterial": zen(4134643, lic="CC0-1.0"),
    "hemp_thailand": men("bhctw4ddkc", 1), "jute_geotextile": zen(25003288),
    "textiles_archaeological": zen(3712368, r"FTIR"),
    "coffee_husk_lignin": men("hvr3k6kwf2", 2, r"FTIR"),
    # university archives and Science Data Bank: fetched file by file, the licence is in each DOI record or on the deposit's page
    "hair_yarn_leeds": doi("10.5518/1620"), "hemp_wool_leeds": doi("10.5518/1779"), "silk_cellulose_leeds1": doi("10.5518/1677"), "silk_cellulose_leeds2": doi("10.5518/1751"),
    "collagen_bovine_ftir": doi("10.34808/ckd4-3p13", "CC0-1.0"), "collagen_fish_ftir": doi("10.34808/jwbd-w837", "CC0-1.0"), "collagen_bovine_thermal": doi("10.34808/8kvz-f135", "CC0-1.0"),
    "collagen_fish_thermal": doi("10.34808/66bx-zk67", "CC0-1.0"), "keratin_gdansk": doi("10.34808/rjz9-te21"), "plastics_tga_gdansk": doi("10.34808/hp69-zd20"), "rubber_carbon_fabric": doi("10.57760/sciencedb.j00125.0009n"),
    "wood_nir_ningbo": doi("10.57760/sciencedb.38207", "CC-BY-NC-ND-4.0", public_ok=False), "hide_tanning_scidb": doi("10.57760/sciencedb.37259", "CC-BY-NC-ND-4.0", public_ok=False),
    "adh_morin_cave": doi("10.4121/fc28fa90-cba2-485a-9221-033be73a0e04"),
    "coating_latex_dsc": doi("10.4121/622a18aa-6712-459e-b4e5-0c66bc98cfdd"),
    # rubber, for the version after corpus version 6
    "nbr_standrews": doi("10.17630/1055803e-69dd-42f1-a3e0-d0fdd75983a1"),
    "epoxy_pes_scidb": doi("10.57760/sciencedb.j00125.00036", "CC-BY-NC-ND-4.0", public_ok=False),
}
SOURCES.update(SOFT)


# ---------------------------------------------------------------- proposed classes
# label: (family, words that name it in material_raw). The adapters set the label themselves, since many sources name samples by code.
CLASSES = {
    "wood": ("wood and bark", r"^(?!.*(lignin|xylan|cellulose|\btar\b|\bresin\b|apples|copper|yellow|bamboo|filled|composite|coating))(?=.*(\bwood\b|\b(spruce|beech|oak|pine|birch|larch|fir|eucalyptus|poplar)\b))"),
    "plant husk or coir": ("wood and bark", r"\bcoir\b|coconut (fib|husk)|\bhusks?\b"),
    "bamboo": ("wood and bark", r"\bbamboo\b"),
    "lignin": ("polymer", r"^(?!.*arboform)(?=.*\blignin\b)"),
    "hemicellulose": ("polymer", r"\bxylan\b|hemicellulose"),
    "leather": ("animal fibre and hide", r"\bleather\b|\bparchment\b|\brawhide\b"),
    "collagen or gelatin": ("animal fibre and hide", r"\bcollagen\b|\bgelatin|\b(hide|bone|animal) glue\b"),
    "keratin (wool, hair, feather)": ("animal fibre and hide", r"^(?!.*(polyester|polyurethane|\d+ \w+ \d+))(?=.*(\bwool|\bkeratin\b|\bhair\b|\bfeather|mohair|cashmere|alpaca|angora))"),
    "natural rubber or polyisoprene": ("polymer", r"natural ?rubber|polyisopren"),
    "tyre rubber": ("polymer", r"\bt[iy]re\b|crumb rubber"),
    "SBR": ("polymer", r"\bl?-?sbr\b|styrene.?butadiene.?rubber"),
    "NBR": ("polymer", r"\bh?nbr\b|nitrile.?(butadiene.?)?rubber"),
    "EPDM": ("polymer", r"\be/?pdm\b"),
    "polyether block amide": ("polymer", r"\btpae\b|\bpeba\b|polyether.?block.?amide"),
    "cyanoacrylate": ("adhesive or coating", r"cyano-?acrylat"),
    "pressure-sensitive adhesive": ("adhesive or coating", r"adhesive (layer|side)|pressure.?sensitive"),
    "tape": ("adhesive or coating", r"^(?!.*carbon fib)(?=.*\btape\b)"),
    "wax or natural resin": ("adhesive or coating", r"beeswax|\brosin\b|birch (bark )?tar|(pine|natural) resin|\bcopal\b|\bshellac\b"),
    "alkyd coating": ("adhesive or coating", r"\balkyd\b"),
    "acrylic coating": ("adhesive or coating", r"acrylic (paint|coating|dispersion|varnish)"),
    "oil paint": ("adhesive or coating", r"oil paint|linseed oil|tung oil"),
    "nitrocellulose": ("adhesive or coating", r"nitrocellulose|cellulose nitrate|zapon"),
    "photocured acrylate": ("adhesive or coating", r"^(?!pu\b)(?=.*(photocur|uv.?cured))"),
    "carbon fibre composite": ("fibre composite", r"\bcfrp\b|carbon.?fib(re|er).{0,30}(epoxy|peek|paek|polyester|composite|prepreg)"),
    "glass fibre composite": ("fibre composite", r"\bgfrp\b|glass.?fib(re|er).{0,30}(epoxy|polyester|vinyl|composite)|\bsmc\b"),
    "natural fibre composite": ("fibre composite", r"(hemp|jute|flax|wood|coir).{0,12}(/|filled|reinforced|composite)"),
}
ACR = "acrylic coating"


def put(s, cls, raw, mtype, x, y, *, unit=None, kind=None, **k):
    """Add one curve and give it the class the source supports; `cls` may also be a class the vocabulary already has."""
    unit = unit or {"infrared": "cm-1", "infrared_near": "cm-1", "raman": "cm-1", "xrd": "deg 2theta", "xps": "eV"}.get(mtype, "degC")
    kind = kind or {"infrared": "absorbance", "infrared_near": "absorbance", "dsc": "heat flow W/g", "tga": "mass %"}.get(mtype, "counts" if mtype in ("xrd", "xps") else "intensity")
    fam = CLASSES[cls][0] if cls in CLASSES else k.pop("family", None)
    k.pop("family", None)
    done = s.add(raw, mtype, x, y, unit=unit, kind=kind, family=fam, label=None if cls in CLASSES else cls, **k)
    if done and cls in CLASSES and not k.get("mix"):
        s.rows[-1] |= dict(material_label=cls, material_family=fam, grade=None)
    return done


def percent(t):
    """Transmittance or reflectance in percent to absorbance; points at or below zero carry no information."""
    t = np.asarray(t, float)
    return -np.log10(np.where(t > 0, t, np.nan) / 100)


def sp(b):
    """(wavenumber, values, unit) of a PerkinElmer .sp file: nested blocks of id, length, value."""
    if b[:4] != b"PEPE":
        raise ValueError("not a PerkinElmer spectrum")
    out, i, end = {}, 50, len(b)  # 44 bytes of header, then the data-set block of 6 bytes
    while i + 6 <= end:
        kind, size = int.from_bytes(b[i:i + 2], "little", signed=True), int.from_bytes(b[i + 2:i + 6], "little", signed=True)
        out[kind & 0xFFFF] = b[i + 6:i + 6 + size]
        i += 6 + size
    x0, x1 = np.frombuffer(out[35698][2:18], "<f8")
    y = np.frombuffer(out[35708][6:], "<f8")
    return np.linspace(x0, x1, len(y)), y, out[35705][4:].decode("latin1").strip("\0 ")


# ================================================================ adhesives
@adapter("tapes_dubai")
def _(s):
    meta = next(iter(sheets(files(s.sid, "metadata")[0]).values()))
    name = {str(r[0]).strip(): str(r[1]).strip() for r in meta.iloc[1:, :2].values if str(r[1]) != "nan"}
    unit = {}
    for z in files(s.sid, "zip$"):
        for n, b in members(z, r"S1_spectrum_inventory\.csv$"):
            unit = {r.file: r for r in pd.read_csv(io.BytesIO(b)).itertuples()}
    for z in files(s.sid, "zip$"):
        for n, b in members(z, r"AVG\.0$"):
            f = n.split("/")[-1]
            m, u = re.search(r"_(S\d+)-?_?(.+?)-AVG", f), unit.get(f)
            if not m or u is None or str(u.stored_unit) not in ("AB", "KM"):
                continue
            x, y = opus(b, 4 if u.stored_unit == "AB" else 6)
            layer = {"ADHESIVE": "adhesive layer", "BACKING-OUT": "backing, outer side", "BACKING-IN": "backing, inner side"}[u.layer]
            product = name.get(m[1], "adhesive tape, product not stated")
            put(s, "pressure-sensitive adhesive" if u.layer == "ADHESIVE" else "tape", f"{product} ({layer})", "infrared", x, y,
                kind="absorbance" if u.stored_unit == "AB" else "kubelka_munk", instrument="Bruker Lumos, diamond ATR", sample=m[1], raw_file=f"{z.name}::{n}", form="tape",
                cond=dict(mode="ATR", layer=layer, scans=int(u.n_scans), resolution_cm1=float(u.resolution), session=u.session))


@adapter("adh_ep5089_dsc")
def _(s):
    f = files(s.sid)[0]
    for k, d in sheets(f).items():
        m = re.match(r"([\d.]+)K-?(\d+)?", k)
        if not m or d.shape[1] < 12:
            continue
        a = d.iloc[:, [9, 10, 11]].map(num).to_numpy(float)
        t, T, y = a[np.isfinite(a).all(1)].T
        put(s, "epoxy", "Henkel Teroson EP 5089, uncured", "dsc", T, y, kind="heat flow, unit as in file", instrument="not stated", sample=k, raw_file=f"{f.name}#{k}", phase="uncured",
            cond=dict(heating_rate_K_min=float(m[1]), exotherm_direction=cure(T, y), segment="heating", note="cure exotherm of a one-part structural epoxy"))


def cure(T, y):
    """Direction of a curing peak, which releases heat: the largest departure from the line between the ends."""
    T, y = np.asarray(T, float), np.asarray(y, float)
    w = T > T.min() + .1 * np.ptp(T)
    r = y[w] - np.interp(T[w], [T[w][0], T[w][-1]], [np.median(y[w][:20]), np.median(y[w][-20:])])
    return "up" if r.max() > -r.min() else "down"


@adapter("adh_paleo_tga")
def _(s):
    for f in files(s.sid, "csv$"):
        raw = re.search(r"TGA (.+)\.csv", f.name)[1]
        d = pd.read_csv(f).map(num)
        w = d["Unsubtracted Weight"].to_numpy(float)
        raw_name = {"resin": "resin (natural, pine)", "resin-beeswax": "resin (natural) with beeswax", "resin-ochre": "resin (natural) with ochre"}.get(raw, raw)
        mix = "filled_polymer" if "-" in raw else None
        put(s, "wax or natural resin", raw_name, "tga", d["Sample Temperature"], 100 * w / w[0], instrument="not stated", sample=raw, raw_file=f.name, mix=mix,
            comp={p: None for p in raw.split("-")} if mix else None, cond=dict(start_mass_mg=float(w[0])))


@adapter("adh_prisma")
def _(s):
    for f in files(s.sid, "zip$"):
        for n, b in members(f, r"csv$"):
            m = re.search(r"prov ?N? ?#?(\d+)", n, re.I)
            if m:
                put(s, "epoxy", f"adhesive of the glass sculpture Prisma, sample {m[1]}, epoxy", "infrared", *xy(dec(b)), instrument="PerkinElmer Spectrum One, Golden Gate diamond ATR",
                    sample=m[1], raw_file=f"{f.name}::{n}", form="fragment", basis="expert_assignment", cond=dict(mode="ATR", basis="the laboratory's report names a bisphenol A epoxy"))


@adapter("adh_cyanoacrylate")
def _(s):
    for f, n, b in books(s.sid, r"/XPS/[^/]+/[^/]+\.dat$"):
        p, name = n.split("/")[-2], n.split("/")[-1]
        x, y = xy(dec(b))
        if len(x) < 500 or num(p.split(" ")[0]) == 0:  # surveys only; 0 wt% is the bare substrate
            continue
        sub = "gold" if " on Au" in n else "silicon dioxide"
        if np.ptp(x) < 600:
            continue
        thin = num(p.split(" ")[0]) < 10  # below 10 wt% in the casting solution the substrate's lines are as strong as the film's
        put(s, None if thin else "cyanoacrylate", f"ethyl cyanoacrylate film on {sub}, {p}", "xps", x, y, family="adhesive or coating", mix="layered" if thin else None, comp={"ethyl cyanoacrylate": None, sub: None} if thin else None, instrument="XPS, TU Clausthal", sample=p + sub, raw_file=f"{f}::{n}", form="thin film",
            cond=dict(region="survey", substrate=sub, energy_scale="binding energy, as in file"))


@adapter("adh_dicy_epoxy")
def _(s):
    names = {"AddA1": "epoxy (Epikote 828) with dicyandiamide and additive A1", "AddA2": "epoxy (Epikote 828) with dicyandiamide and additive A2",
             "AddA3": "epoxy (Epikote 828) with dicyandiamide and additive A3", "EpoxyDicy": "epoxy (Epikote 828) with dicyandiamide"}
    for f in files(s.sid, r"^(DSC|TGA).*txt$"):
        t = dec(f.read_bytes())
        k = re.sub(r"[- ]|DSC|TGA|Rate.*|\.txt", "", f.name)
        a = np.array([v[:4] for v in ([num(q) for q in ln.split()] for ln in t.splitlines()) if len(v) >= 4 and all(q == q for q in v[:4])])
        if f.name.startswith("TGA"):
            put(s, "epoxy", names[k], "tga", a[:, 2], a[:, 3], instrument="Mettler Toledo TGA", sample=k, raw_file=f.name)
            continue
        cut = np.r_[0, np.flatnonzero(np.diff(a[:, 1]) < 0) + 1, len(a)]
        for j, (p, q) in enumerate(zip(cut, cut[1:])):
            v = a[p:q]
            if len(v) > 50:  # the file lists its ramps last one first: to 90 C and back, the cure up to 300 C, cooling, and a second heating to 200 C
                cured = v[:, 2].min() > 60
                rate = abs(np.polyfit(v[:, 1], v[:, 2], 1)[0]) * 60
                put(s, "epoxy", names[k] + (", cured" if cured else ", uncured"), "dsc", v[:, 2], v[:, 3], kind="heat flow, unit as in file", instrument="Mettler Toledo DSC", sample=k, raw_file=f"{f.name}#{j}",
                    phase=None if cured else "uncured", cond=dict(heating_rate_K_min=round(rate, 1), segment="heating" if v[-1, 2] > v[0, 2] else "cooling", exotherm_direction="up"))
    f = files(s.sid, "FTIR")[0]
    d = pd.read_csv(f, header=1, encoding="latin1")
    for j in range(0, d.shape[1], 2):
        raw = d.columns[j + 1].strip()
        x, y = d.iloc[:, [j, j + 1]].map(num).dropna().to_numpy(float).T
        k = raw.replace("-", "")
        cls = "epoxy" if k in names or "Epikote" in raw else None
        if cls or "nhydride" in raw:
            s.ir(names.get(k, "epoxy resin Epikote 828, uncured" if cls else "phthalic anhydride"), x, percent(100 * y), instrument="not stated", sample=raw, raw_file=f"{f.name}#{raw}",
                 family=None if cls else "organic compound", cond=dict(converted_from="transmittance"))


@adapter("tapes_xrd")
def _(s):
    d = next(iter(sheets(files(s.sid, "Overview")[0]).values()))
    for r in d.iloc[1:].values:
        f = files(s.sid, rf"ID_{int(r[0]):02d}\.txt$") if isinstance(r[0], (int, float)) and r[0] == r[0] else []
        if not f:
            continue
        x, y = body(dec(f[0].read_bytes()), 1000)
        put(s, "tape", f"{r[1]} {r[2]} (backing {r[5]}, adhesive {r[6]})", "xrd", x, y, unit="deg 2theta", instrument="Bruker D8 Discover, Bragg-Brentano, Cu Kalpha1", sample=f"ID{int(r[0])}",
            raw_file=f[0].name, form="tape", cond=dict(diffraction_type="powder", backing=str(r[5]), adhesive=str(r[6]), total_thickness=str(r[7])))


def body(text, least=50):
    """The longest run of lines holding two or more numbers, as its first two columns."""
    best, run = [], []
    for ln in text.splitlines() + [""]:
        v = [num(q) for q in re.split(r"[;,\t ]+", ln.strip()) if q]
        if len(v) >= 2 and v[0] == v[0] and v[1] == v[1]:
            run.append(v[:2])
        else:
            best, run = (run, []) if len(run) > len(best) else (best, [])
    if len(best) < least:
        raise ValueError("no table found")
    return np.array(best).T


@adapter("wood_nonwood_plasma")
def _(s):
    what = dict(bukev=("wood", "beech wood"), smreka=("wood", "spruce wood"), pmma=("PMMA", "PMMA"), ps=("PS", "PS"), pvc=("PVC", "PVC"))
    how = dict(nt="untreated", et="after plasma treatment et", pt="after plasma treatment pt")  # the source doesn't spell out et and pt
    for f in files(s.sid, "FTIR"):
        for n, b in members(f, r"Mavec-\w+-(nt|et|pt)(_\d)?\.csv$"):
            m = re.search(r"Mavec-(\w+)-(nt|et|pt)(_\d)?", n)
            if m[1] in what:
                cls, raw = what[m[1]]
                put(s, cls, f"{raw}, {how[m[2]]}", "infrared", *xy(dec(b)), instrument="PerkinElmer ATR", sample=f"{m[1]}-{m[2]}", raw_file=f"{f.name}::{n}", cond=dict(mode="ATR", treatment=how[m[2]]))


# ================================================================ coatings and paints
@adapter("paint_acrylic_bilbao1", "paint_acrylic_bilbao2")
def _(s):
    for f in files(s.sid):
        for k, d in sheets(f).items():
            head = {str(r[0]).strip().lower(): r for r in d.iloc[:8].values}
            first = next(i for i in range(8) if "avenumber" in str(d.iloc[i, 0])) + 1
            x = d.iloc[first:, 0].map(num).to_numpy(float)
            code, brand = d.iloc[first - 1], head["brand"]
            colour = head.get("pigment colour", head.get("pigment color"))
            hours = head.get("ageing time hour", head.get("aging time hours"))
            artist, year = head.get("artist"), head.get("year")
            for j in range(1, d.shape[1]):
                art = artist is not None and str(artist[j]) != "nan"
                raw = f"{brand[j]} acrylic paint, {str(colour[j]).lower()}" + (f", from an artwork of {num(year[j]):.0f}" if art and num(year[j]) == num(year[j]) else "")
                put(s, ACR, raw, "infrared", x, d.iloc[first:, j].map(num), instrument="ATR-FTIR, University of the Basque Country", sample=str(code[j]).strip(), raw_file=f"{f.name}#{k}#{j}", form="paint film",
                    cond=dict(mode="ATR", ageing_hours=num(hours[j]), brand=str(brand[j]), pigment=str(colour[j])))
    first = OUT / "paint_acrylic_bilbao1.parquet"
    if s.sid.endswith("2") and first.exists():  # both deposits hold the Liquitex Green series: keep one copy
        held = {r.split(":")[1] for r in pd.read_parquet(first, columns=["record_id"]).record_id}
        s.rows[:] = [r for r in s.rows if r["record_id"].split(":")[1] not in held]


NC_TEXT = {"C2": "aged", "CRef2": "unaged", "Zapon lacquer": "Zapon lacquer, reference"}


@adapter("lacquer_nitrocellulose")
def _(s):
    """Only the lacquer itself: cleaned coupons show what a solvent left behind, which may be nothing."""
    for f in files(s.sid, "zip$"):
        for n, b in members(f, r"csv$"):
            m = re.match(r"(?:(ATR|Refl)_)?(C2|CRef2|Zapon lacquer)(_\d+)?\.csv", n.split("/")[-1])
            if m:
                x, y = xy(dec(b))
                refl = m[1] == "Refl"
                put(s, "nitrocellulose", f"cellulose nitrate lacquer, {NC_TEXT[m[2]]}" + ("" if "Zapon" in n else ", on silver"), "infrared", x, percent(y), sample=m[2], raw_file=f"{f.name}::{n}",
                    kind="absorbance (external reflection)" if refl else "absorbance", form="film", instrument="PerkinElmer Spotlight 200 microscope" if refl else "PerkinElmer, Golden Gate diamond ATR",
                    cond=dict(mode="reflection" if refl else "ATR", converted_from="percent transmittance" if not refl else "percent reflectance"))


@adapter("paint_photocurable")
def _(s):
    f = files(s.sid)[0]
    names = {"E_5wt": "epoxidised acrylate resin E with 5 wt%", "E90/A10": "photocurable resin E90/A10"}
    d = sheets(f)
    ir = d["FTIR"]
    x = ir.iloc[7:, 3].map(num)
    for j in range(4, ir.shape[1]):
        code = str(ir.iloc[5, j]).strip()
        liquid = "resin" in code
        put(s, "photocured acrylate", f"photocurable paint {code}, " + ("uncured" if liquid else "cured"), "infrared", x, ir.iloc[7:, j].map(num).where(lambda v: v < 10), instrument="not stated", sample=code, raw_file=f"{f.name}#FTIR#{j}",
            phase="uncured" if liquid else None, cond=dict(code=code))
    t = next(v for k, v in d.items() if k.strip() == "TGA")
    for j in range(2, t.shape[1], 3):
        T, m = t.iloc[6:, j].map(num), t.iloc[6:, j + 2].map(num)
        code = str(t.iloc[4, j]).strip()
        put(s, "photocured acrylate", f"photocurable paint {code}, cured", "tga", T, m, instrument="not stated", sample=code, raw_file=f"{f.name}#TGA#{j}")
    q = d["XRD"]
    for j in range(2, q.shape[1], 2):
        code = str(q.iloc[3, j]).strip()
        put(s, "photocured acrylate", f"photocurable paint {code}, cured", "xrd", *pairs(q, 5, j), instrument="not stated", sample=code, raw_file=f"{f.name}#XRD#{j}", cond=dict(diffraction_type="powder"))


@adapter("paint_oil_cadmium")
def _(s):
    for f in files(s.sid, "zip$"):
        for n, b in members(f, r"dpt$"):
            c = n.split("/")[-1]
            h = re.search(r"_t([\d.]+)(ore)?(?=[_.]|dpt)", c.replace(".dpt", "."))
            x, y = xy(dec(b))
            put(s, "oil paint", "cadmium yellow (CdS) oil paint", "infrared", x, y, kind="absorbance (external reflection)", instrument="external reflection FTIR, CNR-SCITEC Perugia", sample=c.split("_meas")[0],
                raw_file=f"{f.name}::{n}", form="paint film", cond=dict(mode="external reflection", ageing_hours=float(h[1].strip(".")) if h else 0.0, pigment="CdS", grade_note="light ageing above 95 % humidity"))


@adapter("paint_oil_oslo")
def _(s):
    for f in files(s.sid, "zip$"):
        for n, b in members(f, r"\.sp$"):
            x, y, u = sp(b)
            pig = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", re.search(r"\d+_(\w+?)_?\.sp", n)[1])
            put(s, "oil paint", f"Old Holland oil paint, {pig.lower()}", "infrared", x, percent(y), instrument="PerkinElmer, ATR", sample=pig, raw_file=f"{f.name}::{n}", form="paint film",
                cond=dict(mode="ATR", pigment=pig.lower(), converted_from=f"percent, unit written as {u!r}"))


@adapter("lacquer_kuancai")
def _(s):
    f = files(s.sid, "zip$")[0]
    got = {n.split("/")[-1]: b for n, b in members(f, r"record_manifest\.csv$|survey_source_data\.csv$|xrd_source_data_cps\.csv$|DeltaE_time_series_long\.csv$|/exported_spectra/")}
    oil = {r.formulation: r.family for r in pd.read_csv(io.BytesIO(got["DeltaE_time_series_long.csv"])).itertuples()}
    man = pd.read_csv(io.BytesIO(got["record_manifest.csv"]), dtype={"record": str})
    for r in man.itertuples():
        b = got.get(f"{r.record}.dpt")
        if b:
            x, y = xy(dec(b))
            put(s, "oil paint", f"red ochre in {oil[r.formulation].lower()} paint", "infrared", x, percent(100 * y), instrument="ATR-FTIR, not stated", sample=r.record, raw_file=f"{f.name}::{r.record}.dpt", form="paint film",
                cond=dict(mode="ATR", formulation=r.formulation, binder=oil[r.formulation], uv_ageing_days=int(r.day), converted_from="baseline-corrected transmittance"))
    d = pd.read_csv(io.BytesIO(got["Fig8_XPS_survey_source_data.csv"]))
    for c in d.columns[1:]:
        k, state = c.split(" ")
        put(s, "oil paint", f"red ochre in {oil[k].lower()} paint", "xps", d.iloc[:, 0], d[c], instrument="not stated", sample=c, raw_file=f"{f.name}::Fig8_XPS_survey_source_data.csv#{c}", form="paint film",
            cond=dict(region="survey", formulation=k, state="unaged" if state == "Control" else "UV aged 35 days"))
    d = pd.read_csv(io.BytesIO(got["xrd_source_data_cps.csv"]))
    s.add("red ochre pigment", "xrd", d.iloc[:, 0], d.iloc[:, 1], unit="deg 2theta", kind="counts per second", family="pigment or paint", instrument="Rigaku SmartLab, Cu Ka", sample="DZ2301",
          raw_file=f"{f.name}::xrd_source_data_cps.csv", form="powder", cond=dict(diffraction_type="powder"))


@adapter("coating_wood_weathering")
def _(s):
    what = dict(PC=("alkyd coating", "penetrating alkyd wood coating"), SFC=(ACR, "waterborne acrylic coating for wood, semi-film-forming"))
    f = files(s.sid)[0]
    for n, b in members(f, r"01_data/\w+\.csv$"):
        k, watt = re.search(r"/(\w+)_(\d+)W\.csv", n).groups()
        d = pd.read_csv(io.BytesIO(b))
        x = np.array([float(c) for c in d.columns[2:]])
        for i, r in enumerate(d.itertuples(index=False)):
            put(s, what[k][0], what[k][1] + (f", weathered {r[1]} h" if r[1] else ", new"), "infrared", x, np.array(r[2:], float), kind="absorbance, normalised by the source", instrument="ATR-FTIR, Kyoto University",
                sample=f"{k}_{r[0]}", raw_file=f"{f.name}::{n}#{i}", form="film", cond=dict(mode="ATR", weathering_hours=int(r[1]), xenon_irradiance_W_m2=int(watt)))


@adapter("coating_radical_scavenger")
def _(s):
    for f in files(s.sid, "zip$"):
        for n, b in members(f, r"csv$"):
            folder, c = n.split("/")[-2:]
            if re.search(r"norm|base|_1\.csv$", c) or "peaks" in n.lower():  # _1 and _1_1 are the same scans after correction
                continue
            x, y = xy(dec(b))
            if len(x) < 1000:
                continue
            low = c.lower()
            wood = "spruce wood" if "spruce" in low else "beech wood" if "beech" in low else None
            k = dict(instrument="PerkinElmer ATR", sample=c[:-4], raw_file=f"{f.name}::{n}", cond=dict(mode="ATR", converted_from="percent transmittance", plasma="plasma" in low, uv_aged="aged" in low or "uv(" in low))
            y = percent(y)
            if folder.startswith("Wood without") and wood:
                put(s, "wood", wood + (", plasma treated" if "plasma" in low else "") + (", aged in UV" if "uv(" in low else ""), "infrared", x, y, **k)
            elif folder.startswith("Polystyrene") and "tin" not in low and "tiv" not in low:
                put(s, "PS", "PS" + (", plasma treated" if "plasma" in low else ""), "infrared", x, y, **k)
            elif folder.startswith("Beltop on wood") and wood:
                put(s, None, f"Beltop solvent-based wood coating on {wood}", "infrared", x, y, family="adhesive or coating", mix="layered", comp={"Beltop coating (binder not stated)": None, "wood": None}, **k)
            elif folder.startswith("Tinuvin on wood") and wood:
                put(s, None, f"{wood} with Tinuvin 292", "infrared", x, y, family="wood and bark", mix="layered", comp={"wood": None, "Tinuvin 292": None}, **k)


# ================================================================ rubbers and elastomers
@adapter("silicone_curing")
def _(s):
    f = files(s.sid, "DSC")[0]
    for (mat, n, rate), d in pd.read_csv(f).groupby(["Material", "Sample", "Heating_rate"]):
        d = d.sort_values("t_s")
        put(s, "silicone", f"NuSil {mat} silicone elastomer, uncured", "dsc", d.Ts, d.Norm_HF, instrument="Mettler Toledo DSC", sample=f"{mat}-{n}", raw_file=f"{f.name}#{mat}#{n}#{rate}", phase="uncured",
            cond=dict(heating_rate_K_min=float(rate), segment="heating", sample_mass_mg=float(d.m_mg.iloc[0]), exotherm_direction="up", note="curing run"))


@adapter("tyre_pyrolysis")
def _(s):
    f = files(s.sid, "TGA, DTA")[0]
    d = next(iter(sheets(f).values()))
    i = next(i for i in range(len(d)) if str(d.iloc[i, 0]).startswith("##"))
    head = [str(v) for v in d.iloc[i]]
    a = d.iloc[i + 1:].map(num).to_numpy(float)
    jm = next(j for j, h in enumerate(head) if "Mass" in h or "TG" in h)
    put(s, "tyre rubber", "waste tyre rubber", "tga", a[:, 0], a[:, jm], instrument="Netzsch STA 409 PC/PG", sample="waste tyre", raw_file=f.name, cond=dict(heating_rate_K_min=10.0, atmosphere="nitrogen", sample_mass_mg=23.236, column=head[jm]))


@adapter("tpae_pa1012")
def _(s):
    for f in files(s.sid, "zip$"):
        for n, b in members(f, r"FTIR/.+csv$"):
            t = b.decode("gb18030", "replace")
            x, y = xy(t)
            aged = "HCl" in n or "盐酸" in n
            put(s, "polyether block amide", "thermoplastic polyamide elastomer (TPAE) from PA1012" + (", aged in hydrochloric acid" if aged else ""), "infrared", x[y > 0], percent(y[y > 0]), instrument="PerkinElmer ATR",
                sample="aged" if aged else "new", raw_file=f"{f.name}::{n}", cond=dict(converted_from="percent transmittance", pellets="粒料" in n))


@adapter("myrcene_vitrimer")
def _(s):
    for f in files(s.sid, r"MyrAA_[pv]\.tab$"):
        x, y = xy(dec(f.read_bytes()))
        block, net = "PS-b" in f.name, f.name.endswith("v.tab")
        put(s, "other polymer", ("styrene block " if block else "styrene statistical ") + "copolymer with myrcene and acrylic acid" + (", crosslinked vitrimer" if net else ""), "infrared", x[y > 0], percent(y[y > 0]),
            instrument="not stated", sample=f.stem, raw_file=f.name, cond=dict(converted_from="percent transmittance"))


# ================================================================ fibre composites
@adapter("cf_lmpaek")
def _(s):
    """The heating runs after each crystallisation, every second repeat file kept; sheets hold T and Q column triples."""
    for f in files(s.sid, r"xlsx$"):
        iso = "non" not in f.name
        d = sheets(f)["heating_curves"]
        h = [str(v) for v in d.iloc[0]]
        for j, c in enumerate(h):
            m = re.match(r"T_(\d+)_(\d)$", c)
            if m and f"Q_{m[1]}_{m[2]}" in h:
                a = d.iloc[1:, [j, h.index(f"Q_{m[1]}_{m[2]}")]].map(num).to_numpy(float)
                T, y = a[np.isfinite(a).all(1)].T
                put(s, "carbon fibre composite", "carbon fibre reinforced LM-PAEK tape (Toray TC1225)", "dsc", T, y, instrument="TA Instruments DSC", sample=c, raw_file=f"{f.name}#heating_curves#{c}", form="tape",
                    cond=dict(segment="heating", exotherm_direction=exo(T, y, "heating", 250, 340), crystallised=f"at {m[1]} C" if iso else f"on cooling at {m[1]} K/min", matrix="LM-PAEK", fibre="carbon"))


@adapter("pla_hemp")
def _(s):
    f = files(s.sid)[0]
    d = next(iter(sheets(f).values()))
    for j in range(0, 8, 2):
        raw = str(d.iloc[0, j])
        T, y = pairs(d, 2, j)
        hemp = raw.startswith("Hemp")
        put(s, None if hemp else "PLA", f"PLA with 10 wt% hemp fibre, {raw.split(' - ')[1]}" if hemp else "PLA", "dsc", T, y, instrument="not stated", sample=raw, raw_file=f"{f.name}#{j}", mix="filled_polymer" if hemp else None,
            comp={"PLA": 90, "hemp fibre": 10} if hemp else None, cond=dict(segment="heating", exotherm_direction=exo(T, y, "heating", 150, 200)))


# ================================================================ wood, bamboo, lignin
@adapter("wood_pulp_tga")
def _(s):
    kind = {"HW": "eucalyptus", "SW": "pine"}

    def name(k):
        w = kind.get(k[:2], "")
        if re.search(r"xylan|_X\b|_X_", k, re.I):
            return "hemicellulose", f"xylan from {w} wood"
        if re.search(r"lignin|_L_|_L\b", k, re.I):
            return "lignin", f"lignin from {w} black liquor"
        if re.search(r"pulp", k, re.I):
            return "cellulose", f"cellulose pulp from {w}"
        if re.match(r"cotton", k, re.I):
            return "cellulose", "cotton wool"
        if re.match(r"MCC|Cellulose", k):
            return "cellulose", "cellulose, microcrystalline, from cotton wool"
        return ("wood", f"{w} wood") if w else (None, None)
    for f in files(s.sid, r"XRD\.ASC$"):
        cls, raw = name(f.name)
        put(s, cls, raw, "xrd", *body(dec(f.read_bytes())), instrument="not stated", sample=f.name[:-8], raw_file=f.name, cond=dict(diffraction_type="powder", wavelength_A=1.7890, wavelength_note="not stated; the main line of cellulose at 26.4 degrees fits Co Ka, not Cu Ka"))
    for f in files(s.sid, r"FTIR\.csv$"):
        cls, raw = name(f.name)
        x, y = body(dec(f.read_bytes()))
        if f.name.startswith("HW_Pulp"):  # noise only: no band of cellulose above it
            continue
        pct = np.nanmedian(y) > 5
        put(s, cls, raw, "infrared", x, percent(y) if pct else y, instrument="not stated", sample=f.name[:-9], raw_file=f.name, cond=dict(converted_from="percent transmittance" if pct else None))
    f = files(s.sid, r"Raw_TGA")[0]
    for k, d in pd.read_excel(f, sheet_name=None, engine="calamine").items():
        cls, raw = name(k)
        if not cls:  # the synthetic mixtures: their composition is in another table
            continue
        cols = [str(c) for c in d.columns]
        T = d.iloc[:, 1].map(num).to_numpy(float)
        w = d.iloc[:, 3 if cols[2].lower().startswith(("mass", "weight")) and "(mg)" not in cols[2] else 2].map(num).to_numpy(float)
        ok = np.isfinite(T) & np.isfinite(w)
        T, w = T[ok], w[ok]
        put(s, cls, raw, "tga", T, w if "(mg)" not in cols[2] else 100 * w / w[0], instrument="TA Instruments TGA 5500 or SDT Q600", sample=k, raw_file=f"{f.name}#{k}",
            cond=dict(heating_rate_K_min=float(re.search(r"(\d+) degC", k)[1]) if "degC" in k else None))


@adapter("wood_beech_oak")
def _(s):
    for f in files(s.sid, "zip$"):
        for n, b in members(f, r"-\d-KM\.txt$"):
            c = n.split("/")[-1][:-7]
            x, y = xy(dec(b))
            wood = "beech" if c.startswith("B") else "oak"
            put(s, "wood", f"{wood} wood", "infrared", x, y, kind="kubelka_munk", instrument="Jasco, diffuse reflectance", sample=c, raw_file=f"{f.name}::{n}",
                cond=dict(mode="diffuse reflectance", specimen=c, note="steamed and lengthwise compressed specimens and their controls; the code key is in the paper, not in the deposit"))


@adapter("wood_myrtle")
def _(s):
    what = dict(CD091=("wood", "myrtle wood"), CD079=("lignin", "myrtle cheese (lignomor, decayed wood)"), CD089=("lignin", "myrtle coal (cunnite, lignomor)"), CD103=("lignin", "myrtle coal (cunnite, lignomor)"),
                CD065=("lignin", "lignomor from myrtle"), CD064=("lignin", "lignomor from myrtle"))
    for f in files(s.sid, "txt$"):
        cls, raw = what[f.name[:5]]
        if cls == "wood":
            put(s, cls, raw, "infrared", *xy(dec(f.read_bytes())), instrument="not stated", sample=f.name[:5], raw_file=f.name)
        else:  # decayed wood is neither wood nor clean lignin
            s.ir(raw, *xy(dec(f.read_bytes())), family="wood and bark", instrument="not stated", sample=f.name[:5], raw_file=f.name)


@adapter("wood_amazon_nir")
def _(s):
    f = files(s.sid)[0]
    d = pd.read_excel(f, sheet_name=0, engine="calamine")
    cut = [i for i, c in enumerate(d.columns) if num(str(c)) > 1000]
    x = np.array([num(str(d.columns[i])) for i in cut])
    d["Species"] = d["Species"].astype(str).str.strip()
    d["Surface"] = d["Surface"].astype(str).str.strip()
    for (sp_, log, side), g in d.groupby(["Species", "Log", "Surface"]):  # 1,724 scans of 72 logs: one mean per log and side
        put(s, "wood", f"wood of {sp_}", "infrared_near", x, g.iloc[:, cut].to_numpy(float).mean(0), instrument="FT-NIR with integrating sphere", sample=f"{sp_}-{log}",
            raw_file=f"{f.name}#{sp_}#{log}#{side}", form="solid", cond=dict(mode="diffuse reflectance", surface=side.lower(), scans_averaged=len(g), species=sp_))


@adapter("wood_historical")
def _(s):
    f = files(s.sid)[0]
    d = sheets(f)["figure5"]
    for j, k in ((1, "DPW"), (3, "RSW")):
        put(s, "wood", f"historical wood {k}", "infrared", *pairs(d, 4, j), instrument="not stated", sample=k, raw_file=f"{f.name}#figure5#{k}", cond=dict(code=k))


@adapter("wood_coir_silk")
def _(s):
    def what(text):
        """Class, name and shares from the source's own sample codes."""
        t = text.upper().replace(" ", "")
        if t.startswith(("CDW", "AW")) and "CC" not in t and "RS" not in t:
            return "wood", "construction and demolition wood flour", None
        if t.startswith("CC") or "COCONUT" in t:
            return "wood", "coconut coir", None
        if t.startswith(("RS", "SK3", "SK4", "REGEN")):
            return "silk", "regenerated silk", None
        return None, None, None
    f = files(s.sid, "FTIR")[0]
    d = sheets(f)
    for k, a, b, first in ((list(d)[0], "construction and demolition wood", "coconut coir", 5), (list(d)[1], "regenerated silk", "coconut coir", 5)):
        v = d[k]
        jx = next(j for j in range(3) if "avenumber" in " ".join(str(q) for q in v.iloc[:5, j]))
        stop = next(j for j in range(jx + 2, v.shape[1]) if "ormalized" in " ".join(str(q) for q in v.iloc[:5, j]))
        for j in range(jx + 1, stop):
            code, text = next(str(q) for q in v.iloc[:first + 1, j] if re.match(r"(AW|CC|SK)", str(q))), " ".join(str(q) for q in v.iloc[:first + 1, j])
            m = re.search(r"(\d\d)/(?:CC)?(\d\d)", text)
            k2 = dict(instrument="not stated", sample=code, raw_file=f"{f.name}#{k}#{j}", form="hot-pressed")
            x, y = v.iloc[first + 1:, jx].map(num), v.iloc[first + 1:, j].map(num)
            if m:
                put(s, None, f"{a}/{b} {m[1]}/{m[2]}", "infrared", x, y, family="wood and bark", mix="filled_polymer", comp={a: int(m[1]), b: int(m[2])}, **k2)
            else:
                cls, raw, _c = what(code)
                put(s, cls if raw != "coconut coir" else "plant husk or coir", raw, "infrared", x, y, **k2)
    f = files(s.sid, "TGA")[0]
    for k, v in sheets(f).items():
        for j in range(v.shape[1] - 3):
            i = next((i for i in range(4, 8) if re.match(r"temp", str(v.iloc[i, j]), re.I)), None)
            if i is None:
                continue
            code = str(v.iloc[i - 1, j]).strip()
            use = " ".join(str(q) for q in v.iloc[1:i - 1, j])
            jw = next((q for q in range(j + 1, min(j + 5, v.shape[1])) if "eight loss" in str(v.iloc[i, q]) or "eight loss" in str(v.iloc[i + 1, q])), None)
            if "Not used" in use or jw is None:
                continue
            T, w = pairs(v.iloc[:, [j, jw]].copy(), i + 1)
            if len(w) < 50 or not (-.05 < w.min() and w.max() < 1.15 and T.min() > 0):  # one export holds jumps to -1,500 %
                continue
            m = re.search(r"\(?(\d\d)/?(\d\d)\)?", code)
            k2 = dict(instrument="simultaneous thermal analyser, not stated", sample=code, raw_file=f"{f.name}#{k}#{j}", cond=dict(scaled="fraction of the first point, in percent"))
            cls, raw, _c = what(code)
            if k in ("CDWCCs", "RSCCs", "CDWRSs") and m and not code.startswith("CC48"):
                a, b = dict(CDWCCs=("construction and demolition wood", "coconut coir"), RSCCs=("regenerated silk", "coconut coir"), CDWRSs=("construction and demolition wood", "regenerated silk"))[k]
                put(s, None, f"{a}/{b} {m[1]}/{m[2]}", "tga", T, 100 * w / w[0], family="wood and bark", mix="filled_polymer", comp={a: int(m[1]), b: int(m[2])}, **k2)
            elif cls:
                put(s, cls if raw != "coconut coir" else "plant husk or coir", raw, "tga", T, 100 * w / w[0], **k2)


@adapter("coffee_husk_lignin")
def _(s):
    for f, n, b in books(s.sid, r"xlsx$"):
        d = next(iter(sheets(io.BytesIO(b)).values()))
        lig = "lignin" in f
        x, y = pairs(d, 1)
        put(s, "lignin" if lig else "plant husk or coir", "lignin microparticles from coffee husk" if lig else "coffee husk", "infrared", x, percent(y), instrument="not stated", sample=f[:-4], raw_file=f"{f}::{n}",
            form="powder", cond=dict(converted_from="percent transmittance"))


# ================================================================ leather, collagen, keratin and fibres
@adapter("collagen_carp")
def _(s):
    f = files(s.sid)[0]
    d = next(iter(sheets(f).values()))
    i = next(i for i in range(len(d)) if str(d.iloc[i, 0]) == "XYDATA")
    x, y = pairs(d.iloc[i + 1:i + 1 + 1869], 0)
    put(s, "collagen or gelatin", "collagen from carp fish scale", "infrared", x, percent(y), instrument="Jasco FTIR", sample="carp", raw_file=f.name, cond=dict(converted_from="percent transmittance"))


@adapter("keratin_feathers")
def _(s):
    bird = dict(BK="broiler chicken", TK="turkey", CK="country chicken")
    for f in files(s.sid):
        k = re.search(r"\( ?([BTC]K) ?\)", f.name)[1]
        raw = f"keratin from {bird[k]} feather"
        if f.suffix.lower() == ".csv":
            x, y = xy(dec(f.read_bytes()))
            put(s, "keratin (wool, hair, feather)", raw, "infrared", x, percent(y), instrument="not stated", sample=k, raw_file=f.name, cond=dict(converted_from="percent transmittance"))
        else:
            d = max(sheets(f).values(), key=len)
            a = [[num(q) for q in str(v).split(",") if q.strip()] for v in d.iloc[1:, 0]]
            a = np.array([v[:2] for v in a if len(v) >= 2])
            put(s, "keratin (wool, hair, feather)", raw, "xrd", a[:, 0], a[:, 1], instrument="not stated", sample=k, raw_file=f.name, cond=dict(diffraction_type="powder", radiation="not stated, assumed Cu Ka"))


KCL = {"Wool": "keratin (wool, hair, feather)", "Alpaca": "keratin (wool, hair, feather)", "Silk": "silk", "PA 6": "PA6", "PA 6,6": "PA66", "PET": "PET", "PP": "PP", "PE": "PE (grade not stated)"}


@adapter("textile_fibres_kcl")
def _(s):
    f = files(s.sid, "raw_T")[0]
    meta = pd.read_csv(files(s.sid, "metadata")[0], encoding="latin1").set_index("Sample_ID")
    d = pd.read_csv(f, encoding="latin1")
    x = np.array([float(c) for c in d.columns[6:]])
    for r in d.itertuples(index=False):
        kind, sub = str(r[4]), str(r[5])
        cls = KCL.get(sub) or ("PA (type not stated)" if kind == "Polyamide" else "cellulose" if kind in ("Cellulose", "Regenerated cellulose") else "other polymer")
        m = meta.loc[r[1]] if r[1] in meta.index else {}
        put(s, cls, f"{sub} fibre" if kind in sub or kind in ("Cellulose", "Protein", "Polyester", "Polyamide", "Polyolefin", "Regenerated cellulose") else f"{kind} fibre, {sub}", "infrared", x, percent(np.array(r[6:], float)),
            instrument="PerkinElmer, ATR (King's College London)", sample=r[1], raw_file=f"{f.name}#{r[0]}", form="fibre",
            cond=dict(mode="ATR", origin=str(r[3]), type=kind, subtype=sub, trade_name=str(m.get("Trade_name")), manufacturer=str(m.get("Manufacturer")), dyed=str(m.get("Dyed")), converted_from="percent transmittance"))


@adapter("hemp_thailand")
def _(s):
    stage = dict(E="hemp stalk", C="hemp fibre before pounding", D="hemp fibre after pounding", A="hemp fibre before spinning", B="hemp yarn, initially spun")
    f = files(s.sid)[0]
    for n, b in members(f, r"ATR_FTIR/raw/\w\d\.sp$"):
        k = n.split("/")[-1][:-3]
        x, y, u = sp(b)
        if k == "C1":  # no fibre band above the baseline; the authors also report results without it
            continue
        put(s, "cellulose", stage[k[0]], "infrared", x, percent(y), instrument="PerkinElmer Spectrum Two, UATR diamond", sample=k, raw_file=f"{f.name}::{n}", form="fibre", cond=dict(mode="ATR", scans=4, resolution_cm1=2.0, converted_from="percent transmittance"))
    for n, b in members(f, r"XRD/processed/.*Tidy\.csv$"):
        d = pd.read_csv(io.BytesIO(b))
        for k, g in d.groupby(d.columns[0]):
            x, y = (g[next(c for c in d.columns if re.search(p, c, re.I))] for p in (r"theta", r"intens"))
            put(s, "cellulose", stage[str(k)[-1]], "xrd", x, y, instrument="Rigaku", sample=f"XRD {k}", raw_file=f"{f.name}::{n}#{k}", form="fibre", cond=dict(diffraction_type="powder", radiation="Cu"))


# ================================================================ second round: composites, wood, bamboo and lignin
def netzsch(b):
    """(header, column names, numbers) of a NETZSCH Proteus text export, whatever its separator."""
    t = next(x for x in (_try(b, c) for c in ("utf-8-sig", "latin1")) if x)
    head, names, rows = {}, [], []
    sep = ";" if "\n##" in t and ";" in t.split("\n##")[1].splitlines()[0] else "\t" if "\t" in t.split("\n##")[1].splitlines()[0] else ","
    for ln in t.splitlines():
        if ln.startswith("##"):
            names = [v.strip() for v in ln[2:].split(sep)]
        elif ln.startswith("#") and ":" in ln:
            k, v = ln[1:].split(":", 1)
            head[k.strip()] = v.strip(" ,;\t")
        elif names and ln.strip():
            rows.append([num(v) for v in ln.split(sep)][:len(names)] + [np.nan] * max(0, len(names) - len(ln.split(sep))))
    return head, names, np.array(rows, float)


def _try(b, enc):
    try:
        return b.decode(enc)
    except UnicodeDecodeError:
        return None


def proteus(s, cls, raw, b, *, sample, raw_file, cond=None, **k):
    """Store the weight curve and the heat-flow curve of one NETZSCH export."""
    h, names, a = netzsch(b)
    rate = re.search(r"/([\d.]+)\(K/min\)/", h.get("RANGE", ""))
    seg = re.search(r"(-?[\d.]+)\D+/.*/(-?[\d.]+)", h.get("RANGE", ""))
    c = dict(sample_mass_mg=num(h.get("SAMPLE MASS /mg", "")), segment="cooling" if seg and num(seg[1]) > num(seg[2]) else "heating", **(cond or {}))
    if rate:
        c[f"{c['segment']}_rate_K_min"] = float(rate[1])
    T = a[:, 0]
    held = np.flatnonzero(T >= np.nanmax(T) - 1) if c["segment"] == "heating" else []
    if len(held) and held[0] > 20:  # the end of the run, where the furnace only holds its temperature
        a, T = a[:held[0] + 1], T[:held[0] + 1]
    for j, name in enumerate(names):
        if name == "Mass loss/mg":
            a[:, j], name = 100 * (1 + a[:, j] / c["sample_mass_mg"]), "Mass/%"
        if name.startswith("Mass/%"):
            put(s, cls, raw, "tga", T, a[:, j], instrument=h.get("INSTRUMENT", "NETZSCH"), sample=sample, raw_file=raw_file, cond={x: v for x, v in c.items() if x != "segment"}, **k)
        elif name.startswith("DSC/(mW/mg)"):
            way = "down" if h.get("EXO", "").lstrip("+") == "-1" else "up" if h.get("EXO", "").lstrip("+") == "1" else exo(T, a[:, j], c["segment"])
            put(s, cls, raw, "dsc", T, a[:, j], instrument=h.get("INSTRUMENT", "NETZSCH"), sample=sample, raw_file=raw_file, cond={**c, "exotherm_direction": way}, **k)


GFRP = {"GFRPs_waste": "wind turbine blade waste, glass fibre composite", "GFRP": "wind turbine blade, glass fibre composite", "GFs_Cocoon": "glass fibres with organic matter (GFs Cocoon)",
        "GFs_General": "glass fibres with organic matter (GFs General)"}


@adapter("blade_gfrp_tga")
def _(s):
    for f, n, b in books(s.sid, r"ExpDat.*csv$"):
        code = n.removeprefix("ExpDat_").removesuffix(".csv")
        kind = next(v for k, v in GFRP.items() if code.startswith(k))
        gas = "air" if "air" in code else "nitrogen, then oxygen" if "N2O2" in code else "nitrogen" if "N2" in code else "not stated in the file name"
        loose = "composite" not in kind  # these fibres lose about a quarter of their mass, so they are not bare glass
        proteus(s, "glass fibre composite", kind, b, sample=code, raw_file=f"{f}::{n}", cond=dict(atmosphere=gas), **(dict(mix="filled_polymer", comp={"glass fibre": None, "organic matter": None}) if loose else {}))


@adapter("pla_jute")
def _(s):
    d = next(iter(sheets(files(s.sid)[0]).values()))
    for j, raw in ((1, "jute fibre grafted with octadecylamine"), (2, "jute fibre")):  # the third curve is the reagent
        a = d.iloc[4:, [0, j]].map(num).dropna().to_numpy(float)
        put(s, "cellulose", raw, "infrared", a[:, 0], percent(a[:, 1]), instrument="not stated", sample=str(d.iloc[3, j]), raw_file=files(s.sid)[0].name, form="fibre", cond=dict(converted_from="percent transmittance"))


FUNGUS = {"Cp": "Coniophora puteana", "Rp": "Rhodonia placenta"}


@adapter("wood_acetylated")
def _(s):
    for f in files(s.sid, "spectra"):
        d = pd.read_csv(f, sep=";", encoding="utf-8-sig", header=None)
        x, state = d.iloc[1:, 0].map(num).to_numpy(float), re.search(r"_(.+)\.csv", f.name)[1]
        for j in range(1, d.shape[1]):
            code = str(d.iloc[0, j])
            put(s, "wood", "Scots pine wood" + ("" if state == "reference" else f", acetylated to {state} weight gain") + ", decayed by brown rot", "infrared", x, d.iloc[1:, j].map(num), instrument="not stated",
                sample=code, raw_file=f"{f.name}#{j}", cond=dict(fungus=FUNGUS.get(code.split("-")[1], ""), position_in_stack=code.split("-")[-1], note="position 1 decays most; the mass data are in the deposit"))


@adapter("wood_rot_nir1", "wood_rot_nir2")
def _(s):
    f = files(s.sid, r"NIR spectra\.csv|unprocessed")[0]
    d = pd.read_csv(f, sep=";", encoding="utf-8-sig")
    kinds = {}
    if s.sid.endswith("2"):
        ids = pd.read_csv(files(s.sid, "Identifiers")[0], sep=";", encoding="utf-8-sig")
        kinds = dict(zip(ids["Image ID"], ids["Sample type"]))
    nm = d.iloc[:, 0].map(num).to_numpy(float)
    for c in d.columns[1:]:
        kind = kinds.get(c, c.split("-")[0])
        put(s, "wood", "Scots pine wood" + ("" if kind == "Ref" else f", heat treated at {kind.rstrip('C')} C") + ", brown rot test", "infrared_near", 1e7 / nm, d[c].map(num), instrument="near-infrared imaging", sample=c, raw_file=f.name,
            cond=dict(converted_from="wavelength in nm", mean_of="the pixels of one image"))


@adapter("wood_fire")
def _(s):
    for f, n, b in books(s.sid, r"Excell/.*csv$"):
        code = n.split("/")[-1][:-4]
        t = dec(b).splitlines()
        a = np.array([[num(v.replace(",", ".")) for v in ln.split(";")] for ln in t[2:] if ";" in ln], float)
        put(s, "wood", f"{'pine' if code[0] == 'P' else 'spruce'} wood" + (", burnt in a forest fire" if code[1] == "B" else ""), "infrared", a[:, 0], a[:, 1], instrument="PerkinElmer, diffuse reflectance", sample=code, raw_file=f"{f}::{n}",
            cond=dict(mode="diffuse reflectance", converted_from="reflectance, by the authors' software", part="heartwood" if re.search(r"\dH", code) else "sapwood" if re.search(r"\dS ", code) else "not separated"))


def averaged(s, cls, d, key, names, cols, x, mtype="infrared_near", conv=lambda y: y, **k):
    """One mean spectrum for each specimen, because repeat readings of one piece are not new samples."""
    for code, g in d.groupby(key, sort=False):
        y = conv(g[cols].map(num).to_numpy(float).mean(0))
        put(s, cls, names(g), mtype, x, y, sample=str(code if not isinstance(code, tuple) else "-".join(map(str, code))), **{**k, "cond": {**k.get("cond", {}), "mean_of_readings": len(g)}})


@adapter("wood_glulam_nir")
def _(s):
    f = files(s.sid, "raw")[0]
    d = pd.read_csv(f, sep="\t", encoding="latin1")
    cols = list(d.columns[7:])
    d["tree"] = d.iloc[:, 0].str.split().str[0].str.lower()
    averaged(s, "wood", d, ["code", "board", "surface"], lambda g: f"{g.tree.iloc[0]} wood, board for glued laminated timber", cols, 1e7 / np.array([num(c) for c in cols]), instrument="Viavi MicroNIR", raw_file=f.name, cond=dict(converted_from="wavelength in nm"))


@adapter("wood_waste_nir")
def _(s):
    for f in files(s.sid, r"Lab|Tot"):  # the third file repeats part of the second
        d = pd.read_csv(f, sep=";", encoding="utf-8-sig")
        cols = [c for c in d.columns if re.fullmatch(r"[\d.]+", c) and d[c].notna().any()]
        d["piece"] = d["Sample code"].astype(str).str.replace(r"-\d+\.sam$", "", regex=True)
        averaged(s, "wood", d[d[cols].notna().all(axis=1)], "piece", lambda g: "waste wood for particle board", cols, 1e7 / np.array([num(c) for c in cols]), instrument="Viavi MicroNIR OnSite",
                 raw_file=f.name, cond=dict(converted_from="wavelength in nm", measured="laboratory" if "Lab" in f.name else "on site"))


@adapter("wood_minicor")
def _(s):
    names = {"Beech": "beech wood", "Pine": "pine wood", "Poplar": "poplar wood", "Softwood": "softwood mix, wood"}
    for f, n, b in books(s.sid, r"TGA\.txt$"):
        k = n.split("-")[0]
        proteus(s, "wood" if k in names else "straw", names.get(k, "wheat straw, " + k.replace("WheatStraw", "")), b, sample=k, raw_file=f"{f}::{n}", cond=dict(heating_rate_K_min=10.0))


@adapter("wood_medieval")
def _(s):
    for f, n, b in books(s.sid, r"csv$"):
        code = n[:-4]
        if code.startswith("Acetone"):
            continue  # the solvent's own residue
        cls, raw = ("wax or natural resin", "wood tar, reference") if code.startswith("Tar") else ("wood", "medieval door, wood side") if code.endswith("wood") else (None, "medieval door, black painted side" if code.endswith("paint") else "medieval door, acetone extract")
        put(s, cls or "wood", raw, "infrared", *xy(dec(b)), instrument="PerkinElmer Spectrum One, Golden Gate diamond ATR", sample=code, raw_file=f"{f}::{n}", cond=dict(mode="ATR"),
            **(dict(mix="layered", comp={"wood": None, "coating, taken for tar": None}) if cls is None else {}))


MYCELIUM = {str(i): (("Ganoderma lingzhi", "Ganoderma sessile")[i > 4], (i - 1) % 4 > 1, i % 2 == 0) for i in range(1, 9)}


@adapter("wood_mycelium")
def _(s):
    def name(k):
        fungus, lignin, glycerol = MYCELIUM[k]
        return f"wood and {fungus} mycelium composite" + (" with 0.5 % lignin" if lignin else "") + (", glycerol treated" if glycerol else "")
    mix = dict(mix="filled_polymer", comp={"fungal mycelium": None, "wood": None}, family="wood and bark")
    for f, n, b in books(s.sid, r"FTIR/.*csv$|DSC_export|/TG\.xlsx$"):
        if n.endswith("csv"):
            t = dec(b).splitlines()
            a = np.array([[num(v.replace(",", ".")) for v in ln.split(";")] for ln in t[2:] if ";" in ln], float)
            put(s, "wood", name(n.split("/")[-1][0]), "infrared", a[:, 0], percent(a[:, 1]), instrument="PerkinElmer", sample=n.split("/")[-1][:-4], raw_file=f"{f}::{n}", cond=dict(converted_from="percent transmittance"), **mix)
            continue
        d = next(iter(sheets(io.BytesIO(b)).values()))
        head = {str(r[0]): r for r in d.iloc[:45].values}
        first = next(i for i in range(60) if num(d.iloc[i, 0]) == num(d.iloc[i, 0]))
        T = d.iloc[first:, 0].map(num).to_numpy(float)
        for j in range(1, d.shape[1]):
            code = str(head["#IDENTITY:"][j])
            if code[0] not in MYCELIUM:
                continue
            y = d.iloc[first:, j].map(num).to_numpy(float)
            tg = "/TG" in n
            ok = np.isfinite(y) & np.isfinite(T)
            put(s, "wood", name(code[0]), "tga" if tg else "dsc", T[ok], y[ok], instrument=str(head["#INSTRUMENT:"][j]), sample=code, raw_file=f"{f}::{n}#{j}",
                cond=dict(sample_mass_mg=num(head["#SAMPLE MASS /mg:"][j])) | ({} if tg else dict(segment="heating", exotherm_direction=exo(T[ok], y[ok]))), **mix)


def origin(b):
    """Data columns of an Origin project whose text header says CPYA: blocks of size, newline, bytes, newline."""
    i, out = b.index(b"\n") + 1, []

    def block():
        nonlocal i
        n = int.from_bytes(b[i:i + 4], "little")
        d = b[i + 5:i + 5 + n]
        i += 5 + n + (1 if n else 0)
        return d
    block(), block()
    while h := block():
        d, name = block(), re.search(rb"[\x20-\x7e]{3,}", h[0x58:])
        block()
        if h[0x3D] == 10:  # two bytes of type, then the number
            v = np.frombuffer(d[:len(d) // 10 * 10], np.dtype([("t", "<i2"), ("v", "<f8")]))["v"]
            out.append((name[0].decode() if name else "", np.where(v == v[-1], np.nan, v) if len(v) and abs(v[-1]) < 1e-299 else v))
    return out


@adapter("bamboo_naoh")
def _(s):
    for f in files(s.sid, "(FTIR|XRD)_analysis"):
        (_, x), *rest = [c for c in origin(f.read_bytes()) if c[0].startswith("Book1_")]
        for name, y in rest:
            n, kind = min(len(x), len(y)), "infrared" if "FTIR" in f.name else "xrd"
            put(s, "bamboo", "Moso bamboo, sodium hydroxide series", kind, x[:n], y[:n], instrument="not stated", sample=name, raw_file=f"{f.name}#{name}",
                cond=dict(note="0 to 20 % sodium hydroxide; the file does not say which curve is which") | (dict(diffraction_type="powder", radiation="not stated, assumed Cu Ka") if kind == "xrd" else dict(baseline="offset as in the file")))


@adapter("bamboo_zno")
def _(s):
    for f in files(s.sid, "zip$"):
        for n, b in members(f, r"\.(csv|txt|xls)$"):
            coated = "RGO" in n
            raw, k = "bamboo" + (" coated with zinc oxide and reduced graphene oxide" if coated else ""), dict(sample=n.split("/")[-1].split(".")[0], raw_file=f"{f.name}::{n}")
            if coated:
                k |= dict(mix="layered", comp={"bamboo": None, "ZnO": None, "reduced graphene oxide": None})
            if "FTIR" in n:
                x, y = xy(dec(b))
                put(s, "bamboo", raw, "infrared", x, percent(y), instrument="not stated", cond=dict(converted_from="percent transmittance"), **k)
            elif "XRD" in n:
                a = np.array([v[:2] for v in ([num(q) for q in ln.split(",")] for ln in dec(b).splitlines()) if len(v) > 1 and v[0] == v[0] and v[1] == v[1]])
                put(s, "bamboo", raw, "xrd", a[:, 0], a[:, 1], instrument="not stated", cond=dict(diffraction_type="powder", radiation="not stated, assumed Cu Ka"), **k)
            else:
                d = sheets(io.BytesIO(b))["Survey"].map(num)
                a = d.iloc[:, :3].dropna(axis=1, how="all").dropna().to_numpy(float)
                put(s, "bamboo", raw, "xps", a[:, 0], a[:, 1], instrument="not stated", cond=dict(scan="survey"), **k)


@adapter("lignin_organosolv")
def _(s):
    f = files(s.sid)[0]
    for k, d in sheets(f).items():
        put(s, "lignin", "organosolv lignin" + (", ball milled" if "BM" in k else ""), "infrared", *pairs(d, 3), instrument="not stated", sample=k, raw_file=f"{f.name}#{k}", form="powder")


@adapter("lignin_kraft_fractions")
def _(s):
    for f, n, b in books(s.sid, r"FTIR\.dpt$"):
        m = re.search(r"WA(\d\d)(\d\d)(I+)|WA(1000)(I)", n)
        put(s, "lignin", "spruce kraft lignin (Indulin AT), water and acetone fraction", "infrared", *xy(dec(b)), instrument="Bruker FTIR", sample=n.split("/")[-1].split("_")[0], raw_file=f"{f}::{n}", form="powder", cond=dict(fraction=m[0] if m else "unfractionated or not stated"))


@adapter("lignin_carbon_precursor")
def _(s):
    f = files(s.sid)[0]
    d = sheets(f)
    for j, raw in ((1, "organosolv lignin, hardwood"), (2, "modified kraft lignin, hardwood")):
        a = d["Sheet1"].iloc[2:, [0, j]].map(num).dropna().to_numpy(float)
        put(s, "lignin", raw, "dsc", a[:, 0], a[:, 1], unit="degC", kind="heat flow, unit as in file", instrument="not stated", sample=raw[:10], raw_file=f"{f.name}#DSC#{j}", cond=dict(segment="heating", exotherm_direction="not stated"))


@adapter("lignin_poznan")
def _(s):
    for f, n, b in books(s.sid, r"dpt$"):
        T = re.search(r"(\d+) st C", n)
        x, y = xy(dec(b))
        put(s, "lignin", "lignin" + (f" recovered from urea and lactic acid at {T[1]} C" if T else ", as bought"), "infrared", x, percent(100 * y), instrument="Bruker ATR", sample=n.split("/")[-1][:-6], raw_file=f"{f}::{n}", form="powder", cond=dict(mode="ATR", converted_from="transmittance"))


@adapter("pulp_kraft")
def _(s):
    f = files(s.sid)[0]
    d = sheets(f)["raw"]
    x = 1e7 / d.iloc[1, 1:].map(num).to_numpy(float)
    d = d.iloc[2:].copy()
    d["pulp"] = d.iloc[:, 0].astype(str).str.replace(r"\.\d+$", "", regex=True)
    averaged(s, "cellulose", d, "pulp", lambda g: ("birch" if re.match(r"\d+B|B", g.pulp.iloc[0]) else "conifer") + " pulp, bleached kraft", list(d.columns[1:-1]), x, instrument="not stated", raw_file=f.name, conv=percent,
             cond=dict(converted_from="percent reflectance, wavelength in nm"))


# ================================================================ second round: rubber, collagen, keratin, silk and wool from university archives
@adapter("rubber_carbon_fabric")
def _(s):
    for f, n, b in books(s.sid, r"TGA/Jute in"):
        a = next(iter(sheets(io.BytesIO(b)).values())).map(num).to_numpy(float)
        put(s, "cellulose", "jute fabric", "tga", a[:, 1], a[:, 3], instrument="not stated", sample=n.split("/")[-1][:-5], raw_file=f"{f}::{n}", form="fabric", cond=dict(atmosphere="air" if "Air" in n else "nitrogen", start_mass_mg=float(a[0, 2])))


@adapter("wood_nir_ningbo")
def _(s):
    f = files(s.sid)[0]
    d = next(iter(sheets(f).values()))
    x = d.iloc[0, 1:].map(num).to_numpy(float)
    for i in range(1, len(d)):
        put(s, "wood", "wood powder, species not named in the file", "infrared_near", x, d.iloc[i, 1:].map(num), instrument="Thermo Nicolet Nexus 670", sample=str(d.iloc[i, 0]), raw_file=f.name, form="powder",
            cond=dict(mode="diffuse reflectance", mean_of_readings=5, note="bark, heartwood and sapwood; the file gives codes only"))


HIDE = {"Pickled collagen": ("pickled hide", "hide collagen, pickled, before tanning"), "HAc-ZA-TL": ("leather", "leather tanned with zeolite"), "CSHAc-ZA-TL": ("leather", "leather tanned with zeolite and chitosan")}


@adapter("hide_tanning_scidb")
def _(s):
    for f, kind in ((files(s.sid, "ftir")[0], "infrared"), (files(s.sid, "XRD")[0], "xrd")):
        order = ["ZA", "HAc-ZA", "CS", "CSHAc-ZA", "Pickled collagen", "HAc-ZA-TL", "CSHAc-ZA-TL"] if kind == "infrared" else ["Pickled collagen", "HAc-ZA-TL", "CSHAc-ZA-TL", "ZA", "HAc-ZA", "CS", "CSHAc-ZA"]
        a = np.array([v[:8] for v in ([num(q) for q in ln.split("\t")] for ln in f.read_text("utf-8").splitlines()) if len(v) >= 8 and all(q == q for q in v[:8])])
        for j, code in enumerate(order, 1):
            if code not in HIDE:
                continue  # zeolite, chitosan and their mixtures belong elsewhere
            cls, raw = HIDE[code]
            put(s, cls, raw, kind, a[:, 0], percent(a[:, j]) if kind == "infrared" else a[:, j], instrument="PerkinElmer Spectrum 100" if kind == "infrared" else "Bruker D8", sample=code, raw_file=f"{f.name}#{j}",
                cond=dict(converted_from="percent transmittance") if kind == "infrared" else dict(diffraction_type="powder", radiation="Cu Ka", wavelength_A=1.5406))


@adapter("collagen_bovine_ftir", "collagen_fish_ftir")
def _(s):
    fish = "fish" in s.sid
    for f, n, b in books(s.sid, r"dpt$"):
        code = n.split("/")[-1].removesuffix(".dpt")
        if code.startswith("uniepalniacz"):
            continue  # "flame retardant": not one of the study's samples
        put(s, "collagen or gelatin", "collagen or gelatin, " + ("fish" if fish else "bovine or porcine"), "infrared", *xy(dec(b)), instrument="Bruker FTIR", sample=code, raw_file=f"{f}::{n}",
            cond=dict(note="Z: isolated in the study, K: bought collagen or gelatin, as far as the names tell; the deposit has no key"))


@adapter("collagen_bovine_thermal", "collagen_fish_thermal")
def _(s):
    raw = "collagen or gelatin, " + ("fish" if "fish" in s.sid else "bovine or porcine")
    inner = [(f, n, b) for f, n, b in books(s.sid, r"zip$|_TG\.txt$|DSC_.*ExpDat.*txt$")]
    for f, n, b in inner:
        for m, c in ([(n, b)] if n.endswith("txt") else members(io.BytesIO(b), r"_TG\.txt$|DSC_.*ExpDat.*txt$")):
            proteus(s, "collagen or gelatin", raw, c, sample=re.search(r"S[zZ]?M_(.+?)(-\d)?(_TG)?\.txt", m)[1], raw_file=f"{f}::{m}")


KI = {"P": "pepsin", "S": "subtilisin", "C": "chymotrypsin", "T": "trypsin"}


@adapter("keratin_gdansk")
def _(s):
    def name(c):
        return "chicken feather, cleaned" if "feather" in c.lower() else "keratin from chicken feather" + (f", cut with {KI[c[-1]]}" if "-" in c else "")
    for f, n, b in books(s.sid, r"(DSC|TGA)/.*txt$|xlsx$"):
        code = n.split("/")[-1].split(".")[0]
        if n.endswith("txt"):
            a = np.array([v for v in ([num(q.replace(",", ".")) for q in ln.split()] for ln in dec(b).splitlines()) if len(v) in (4, 5) and all(q == q for q in v)])
            if "TGA" in n:
                a = a[a[:, 3] < 895]  # the weight drops in one step at 900 C, where the gas seems to change
                put(s, "keratin (wool, hair, feather)", name(code), "tga", a[:, 3], 100 * a[:, 2] / a[0, 2], instrument="Mettler Toledo (format)", sample=code, raw_file=f"{f}::{n}", form="powder", cond=dict(start_mass_mg=float(a[0, 2]), heating_rate_K_min=10.0))
            else:
                for seg, i, rate in ramps(a[:, 3], a[:, 2], a[:, 1] / 60):
                    put(s, "keratin (wool, hair, feather)", name(code), "dsc", a[i, 3], a[i, 2], kind="heat flow mW", instrument="Mettler Toledo (format)", sample=code, raw_file=f"{f}::{n}", form="powder",
                        cond={"segment": seg, "exotherm_direction": "up", f"{seg}_rate_K_min": round(rate, 1), "note": "sample mass not in the file"})
            continue
        for k, d in sheets(io.BytesIO(b)).items():
            if "FT-IR" in n:
                for j in range(0, d.shape[1], 2):
                    c = str(d.iloc[0, j]).strip()
                    put(s, "keratin (wool, hair, feather)", name(c), "infrared", *pairs(d, 2, j), instrument="Bruker ATR", sample=c, raw_file=f"{f}::{n}#{j}", form="powder", cond=dict(mode="ATR"))
            else:
                t = [str(v).split(",") for v in d.iloc[:, 0]]
                a = np.array([[num(v[0]), num(v[1])] for v in t if len(v) >= 2 and num(v[0]) == num(v[0]) and num(v[1]) == num(v[1])]) if any(len(v) >= 2 and num(v[0]) == num(v[0]) for v in t) else d.iloc[:, :2].map(num).dropna().to_numpy(float)
                c = k.replace("XRD ", "").replace("feathers", "feather")
                put(s, "keratin (wool, hair, feather)", name(c), "xrd", a[:, 0], a[:, 1], instrument="PANalytical X'Pert Pro", sample=c, raw_file=f"{f}::{n}#{k}", form="powder", cond=dict(diffraction_type="powder", radiation="Cu Ka", wavelength_A=1.5406))


@adapter("hair_yarn_leeds")
def _(s):
    f = files(s.sid, "xlsx")[0]
    d = sheets(f)["Figure 8"]
    for j, raw in enumerate(("merino wool yarn", "merino wool yarn, treated with sodium bisulfite", "cashmere yarn", "cashmere yarn, treated with sodium bisulfite"), 1):
        a = d.iloc[1:, [0, j]].map(num).dropna().to_numpy(float)
        put(s, "keratin (wool, hair, feather)", raw, "infrared", a[:, 0], percent(a[:, 1]), instrument="not stated", sample=str(d.iloc[0, j]).strip(), raw_file=f"{f.name}#Figure 8#{j}", form="yarn", cond=dict(converted_from="percent transmittance"))


@adapter("hemp_wool_leeds")
def _(s):
    f = files(s.sid, "xlsx")[0]
    d = sheets(f)["Fig. 4"]
    for j in range(2, 9):
        a = d.iloc[4:, [1, j]].map(num).dropna().to_numpy(float)
        t = str(d.iloc[2, j]).strip()
        put(s, "cellulose", "hemp and wool blended yarn" + ("" if "Raw" in t else f", partly dissolved in an ionic liquid at {t}"), "xrd", a[:, 0], a[:, 1], instrument="not stated", sample=t, raw_file=f"{f.name}#Fig. 4#{j}", form="yarn", mix="textile_blend",
            comp={"hemp": None, "wool": None}, cond=dict(diffraction_type="powder", radiation="not stated, assumed Cu Ka"))


@adapter("silk_cellulose_leeds1", "silk_cellulose_leeds2")
def _(s):
    f = files(s.sid, "xlsx")[0]
    d = sheets(f)

    def add(silk, kind, x, y, where, cotton=None, **k):
        raw = "cotton fibre" if silk is None else "cellulose film" if silk == 0 else "silk fibroin film" if silk == 100 else f"silk fibroin and cellulose film, {silk:.3g} % silk"
        mixed = silk not in (None, 0, 100) or cotton
        put(s, "silk" if silk == 100 else "cellulose", raw + (f", with {cotton:.3g} % cotton fibre" if cotton else ""), kind, x, y, instrument="not stated", sample=where, raw_file=f"{f.name}#{where}", form="fibre" if silk is None else "film",
            **(dict(mix="polymer_blend", comp={"silk": round(silk, 2), "cellulose": round(100 - silk, 2)}) if mixed else {}), **k)
    rad = dict(diffraction_type="powder", radiation="not stated, assumed Cu Ka")
    if s.sid.endswith("1"):
        t, r = d["Figure 5a"], d["Figure S5a"]
        for j in range(1, 14, 2):
            a = t.iloc[4:, [j, j + 1]].map(num).dropna().to_numpy(float)
            add(num(t.iloc[0, j]), "tga", a[:, 0], a[:, 1] * (100 if a[:, 1].max() < 2 else 1), f"Figure 5a, {j}")
        for j in range(1, 11):
            a = r.iloc[4:, [0, j]].map(num).dropna().to_numpy(float)
            w = num(r.iloc[0, j])
            add(w if w == w else None, "xrd", a[:, 0], a[:, 1], f"Figure S5a, {j}", cond=rad)
    else:
        for k, silk in (("Figure 3a", None), ("Figure S5", None)):
            r = d[k]
            for j in range(1, r.shape[1]):
                w = re.match(r"\s*(\d+) wt", str(r.iloc[2 if k == "Figure 3a" else 2, j]))
                a = r.iloc[4:, [0, j]].map(num).dropna().to_numpy(float)
                if w and len(a) > 20:
                    add(10 if k == "Figure 3a" else 0, "xrd", a[:, 0], a[:, 1], f"{k}, {j}", cotton=num(w[1]) or None, cond=rad)


HEMP = {"raw": "hemp fibre", "raw hemp": "hemp fibre", "chopped": "hemp fibre, chopped", "raw (rinsed)": "hemp fibre, rinsed", "nanocellulose": "nanocellulose from hemp"}


@adapter("hemp_nanocellulose")
def _(s):
    def name(c):
        c = c.strip().lower()
        return HEMP.get(c, f"hemp fibre, {c.removesuffix(' (1)').removesuffix(' (2)')} treated")
    k = dict(instrument="not stated")
    f = files(s.sid, "TGA")[0]
    d = next(iter(sheets(f).values()))
    for j in range(1, d.shape[1], 4):
        put(s, "cellulose", name(str(d.iloc[0, j])), "tga", *pairs(d, 3, j - 1), sample=str(d.iloc[0, j]).strip(), raw_file=f"{f.name}#{j}", **k)
    f = files(s.sid, "FTIR")[0]
    d = pd.read_csv(f, header=None, low_memory=False)
    for j in range(2, 18, 3):
        put(s, "cellulose", name(str(d.iloc[2, j])), "infrared", *pairs(d, 3, j - 2), sample=str(d.iloc[2, j]).strip(), raw_file=f"{f.name}#{j}", **k)
    f = files(s.sid, "XRD")[0]
    d = next(iter(sheets(f).values()))
    for j in range(2, d.shape[1], 3):
        put(s, "cellulose", name(str(d.iloc[2, j])), "xrd", *pairs(d, 3, j - 2), sample=str(d.iloc[2, j]).strip(), raw_file=f"{f.name}#{j}", cond=dict(diffraction_type="powder", radiation="not stated, assumed Cu Ka", background="subtracted") | (dict(note="a strong line near 26 degrees, absent from every other hemp pattern, is not cellulose") if j == 2 else {}), **k)


@adapter("silk_weighted")
def _(s):
    for f, kind in ((files(s.sid, "FTIR")[0], "infrared"), (files(s.sid, "XRD")[0], "xrd")):
        d = pd.read_csv(f, encoding="latin1").map(num)
        for c in d.columns[1:]:
            passes = "" if c == "NW" else f", weighted with tin in {c[0]} passes"
            put(s, "silk", "silk fabric" + passes, kind, d.iloc[:, 0], d[c], instrument="not stated", sample=c, raw_file=f.name, form="fabric", cond=dict(diffraction_type="powder", radiation="not stated, assumed Cu Ka") if kind == "xrd" else {},
                **(dict(mix="filled_polymer", comp={"silk": None, "tin compounds": None}) if passes else {}))


@adapter("leather_vasa2")
def _(s):
    # the other spectra are of salts taken off the leather; the report lists these two as leather without salt
    for f, n, b in ((f.name, n, b) for f in files(s.sid, "FTIR") for n, b in members(f, r"/(66103|66104|66102_repeat leather01)\.sp$")):
        x, y, unit = sp(b)
        put(s, "leather", "leather from the ship Vasa, before 1628", "infrared", x, percent(y) if np.nanmax(y) > 5 else y, instrument="PerkinElmer Spotlight 200, diamond cell", sample=n.split("/")[-1][:-3], raw_file=f"{f}::{n}", form="fragment",
            basis="expert_assignment", cond=dict(mode="transmission", unit_in_file=unit))


FIBRE = {"Cotton": "cotton", "Polyester": "polyester", "Viscose": "viscose", "Lyocell": "lyocell", "Modacrylic": "modacrylic", "Polyacrylic": "polyacrylonitrile", "Polyamide": "polyamide", "Wool": "wool", "Carbon fibre": "carbon fibre", "Polyurethane": "polyurethane", "Elastane": "elastane"}


@adapter("textiles_workwear_nir")
def _(s):
    truth = pd.read_csv(files(s.sid, "ground")[0], sep=";").set_index("Label")
    f = files(s.sid, "swir_mean_spectra\\.csv")[0]
    d = pd.read_csv(f, sep=";").set_index("Label")
    x = 1e7 / np.array([num(c) for c in d.columns])
    for c, y in d.iterrows():
        t = truth.loc[c]
        if str(t.iloc[0]).startswith("unknown"):
            continue
        comp = {FIBRE[k.removesuffix(" [%]")]: float(v) for k, v in t.items() if k.endswith("[%]") and v == v}
        k = dict(mix="textile_blend", comp=comp) if len(comp) > 1 else {}
        main = max(comp, key=comp.get)
        put(s, {"cotton": "cellulose", "polyester": "PET"}.get(main, "other polymer"), "workwear textile, " + " / ".join(f"{v:g} % {n}" for n, v in comp.items()), "infrared_near", x, percent(100 * y.to_numpy(float)), instrument="SWIR hyperspectral camera",
            sample=c, raw_file=f.name, form="textile", family="polymer", cond=dict(converted_from="reflectance, wavelength in nm", mean_of="the pixels of one region", colour=str(t["Color"]), outlier_in_the_authors_own_test=str(t.iloc[0]) == "outlier"), **k)


@adapter("epoxy_pes_scidb")
def _(s):
    for f in files(s.sid, "zip$"):
        for n, b in members(f, r"Date[25]\.xlsx$"):
            d = next(iter(sheets(io.BytesIO(b)).values()))
            tg = n.endswith("5.xlsx")
            for j in range(0, d.shape[1], 3 if tg else 2):
                c = str(d.iloc[0, j])
                part = num(c.removesuffix("phr")) if c.endswith("phr") else None
                a = d.iloc[2 if tg else 1:, [j, j + (2 if tg else 1)]].map(num).dropna().to_numpy(float)
                if part is None and c != "PES-C" and c != "E51":
                    continue  # DETDA is the hardener, a small molecule
                raw = "polyethersulfone with cardo groups [PES-C]" if c == "PES-C" else "E51 epoxy resin, not cured" if c == "E51" else "epoxy E51 cured with DETDA" + (f", with {part:g} parts PES-C per 100 of resin" if part else "")
                k = dict(mix="polymer_blend", comp={"epoxy": None, "polyethersulfone": None}) if part else {}
                put(s, "other polymer" if c == "PES-C" else "epoxy", raw, "tga" if tg else "infrared", a[:, 0], a[:, 1] if tg else percent(100 * a[:, 1]), family="polymer", instrument="NETZSCH" if tg else "not stated", sample=c, raw_file=f"{f.name}::{n.split('/')[-1]}#{j}",
                    cond={} if tg else dict(converted_from="transmittance"), **k)


@adapter("wood_pine_raman")
def _(s):
    f = files(s.sid, "Native")[0]
    x = np.array([num(v) for v in files(s.sid, "wavenumbers")[0].read_text().splitlines() if v.strip() and v[0] != "#"])
    side, blocks = 175, f.read_text().split("# wavenumber")[1:]  # one picture of 175 x 175 counts for every wavenumber
    if len(blocks) != len(x):
        raise ValueError("pictures and wavenumbers do not match")
    cube = np.stack([np.fromstring(b.split("\n", 1)[1].replace("\n", ","), sep=",", dtype="f4")[:side * side].reshape(side, side) for b in blocks], axis=-1)
    for i in range(5):
        for j in range(5):
            put(s, "wood", "Scots pine wood, microtome section", "raman", x, cube[i * side // 5:(i + 1) * side // 5, j * side // 5:(j + 1) * side // 5].reshape(-1, len(x)).mean(0), instrument="Raman microscope (map)", sample=f"field {i}{j}", raw_file=f.name,
                cond=dict(mean_of=f"one 25th of a map of {side} x {side} points: cell wall and empty lumen together", note="all 25 come from one section"))


HF = {"HF": "hemp fibre", "HF-OH": "hemp fibre, alkali treated", "HF-CHO": "hemp fibre, oxidised with periodate", "HF-NH2": "hemp fibre, aminated", "HF-GTA": "hemp fibre, grafted with quaternary ammonium"}


@adapter("hemp_antibacterial")
def _(s):
    f = files(s.sid)[0]
    d = sheets(f)
    for k, kind, step, first in (("Fig.6", "infrared", 2, 3), ("Fig. 8", "xps", 2, 3), ("Fig. 9", "xrd", 2, 3), ("Fig.10", "tga", 4, 2)):
        t = d[k]
        for j in range(1, t.shape[1], step):
            c = str(t.iloc[0 if kind in ("xps", "tga") else 1, j])
            x, y = pairs(t, first, j)
            put(s, "cellulose", HF[c], kind, x, percent(y) if kind == "infrared" else y, instrument="not stated", sample=c, raw_file=f"{f.name[:40]}#{k}#{j}", form="fibre",
                cond=dict(infrared=dict(converted_from="percent transmittance"), xps=dict(scan="survey"), tga={}, xrd=dict(diffraction_type="powder", radiation="not stated, assumed Cu Ka"))[kind])


@adapter("jute_geotextile")
def _(s):
    for f in files(s.sid, "csv$"):
        x, y = xy(dec(f.read_bytes()))
        treated = "UN" not in f.name
        put(s, "natural fibre composite" if treated else "cellulose", "jute" + (" fabric composite, treated with unsaturated polyester resin" if treated else " geotextile fabric"), "infrared", x, percent(y), instrument="not stated", sample=f.stem, raw_file=f.name, form="fabric",
            cond=dict(converted_from="percent transmittance"))


@adapter("textiles_archaeological")
def _(s):
    for f, n, b in books(s.sid, r"Raw Spectra/.*txt$"):  # the corrected spectra are the same measurements
        c = n.split("/")[-1][:2]
        put(s, "cellulose", "archaeological textile, cellulose fibre, about 5,000 years old", "infrared", *xy(dec(b)), instrument="not stated", sample=c, raw_file=f"{f}::{n}", form="textile", basis="expert_assignment")


@adapter("plastics_tga_gdansk")
def _(s):
    # not a soft material: five common plastics, asked for by the plastics search and readable with the same Origin reader
    f = files(s.sid)[0]
    c = dict(origin(f.read_bytes()))
    for p in ("HDPE", "LDPE", "PET", "PP", "PS"):
        put(s, p, p, "tga", c[p + "_A"], c[p + "_C"], family="polymer", instrument="NETZSCH TG 209F3", sample=p, raw_file=f"{f.name}#{p}", cond=dict(atmosphere="argon", heating_rate_K_min=10.0))


@adapter("adh_morin_cave")
def _(s):
    names = {"beeswax": "beeswax", "birch tar": "birch tar", "pine tar": "pine tar", "pine resin": "pine resin", "pine resin + beeswax": "pine resin with beeswax", "pine resin + beeswax + hematite": "pine resin with beeswax and hematite"}
    for f in files(s.sid, "Raman"):  # only the recreated adhesives: what sticks to the cave finds is not stated
        for n, b in members(f, r"Control samples/.*txt$"):
            code = n.split("/")[-1][:-4]
            if code.startswith("sample"):
                continue  # no name given
            laser = 785 if "785" in n else 532
            raw = names[re.sub(r"_?([abc]_)?(532|785).*", "", code).replace("_", " ").replace("beswaax", "beeswax").replace(" +", "+").replace("+", " +").strip()]
            a = np.array([[num(v.replace(",", ".")) for v in ln.split(";")[3:8]] for ln in dec(b).splitlines() if re.match(r"\d+;", ln)], float)
            a = a[np.isfinite(a).all(1) & (a[:, 0] > 150)]
            if (a[:, 3] >= 65000).sum() > 5:
                s.dups.append(("detector saturated, rejected", raw, n))
                continue
            parts = [names.get(p, p) for p in raw.replace(" and ", " with ").split(" with ")]
            put(s, "wax or natural resin", raw, "raman", a[:, 0], a[:, 4], instrument=f"B&W Tek, {laser} nm", sample=code, raw_file=f"{f.name}::{n.split('/')[-1]}", cond=dict(laser_nm=laser, corrected="dark counts subtracted"),
                **(dict(mix="filled_polymer", comp={p: None for p in parts}) if len(parts) > 1 else {}))


@adapter("coating_latex_dsc")
def _(s):
    # the deposit says only "latex waterborne coating"; "acrylic-styrene" is from the title of the paper it names
    for f in files(s.sid, "DSC"):
        for n, b in members(f, r"txt$"):
            code, head, *steps = n.split("/")[-1][:-4], *re.split(r"\[step\]", dec(b), flags=re.I)
            mass = re.search(r"Sample Mass\s+([\d.,]+) mg", head)
            for k, step in enumerate(steps, 1):
                lines = step.strip().splitlines()
                m = re.match(r"Ramp ([\d.,]+) .*?/min to (-?[\d.,]+)", lines[0])
                if not m:
                    continue
                cols = lines[1].split("\t")
                j = cols.index("Heat Flow (Normalized)") if "Heat Flow (Normalized)" in cols else cols.index("Heat Flow")
                a = np.array([[num(v[cols.index("Temperature")]), num(v[j])] for v in (ln.replace(",", ".").split("\t") for ln in lines[3:]) if len(v) > j], float)
                y = a[:, 1] / 1000 if "Normalized" in cols[j] else a[:, 1] / 1000 / num(mass[1].replace(",", "."))
                seg = "cooling" if num(m[2].replace(",", ".")) < a[0, 0] else "heating"
                put(s, "acrylic coating", "acrylic-styrene latex coating, waterborne" if code.startswith("WB") else "acrylic-styrene coating, SB series", "dsc", a[:, 0], y, instrument="TA Instruments DSC250", sample=code, raw_file=f"{f.name}::{code}#{k}", form="film",
                    basis="expert_assignment", cond={"segment": seg, f"{seg}_rate_K_min": num(m[1].replace(",", ".")), "exotherm_direction": "up", "step": k, "basis": "polymer named in the title of the paper"})


# ================================================================ nitrile rubber, its gloves and O-rings, and what a hydrogenation makes of them
AMINE, POLYOL = "butadiene polyamine, made by hydrogenating nitrile groups", "butadiene polyol, made by hydrogenating nitrile groups"
# Table entries of the paper behind the deposit (chemrxiv 6943ba0b6e8e74030e29f00c). "partly": the paper gives less than full conversion.
NBR_TABLES = {"1-1": (AMINE, "partly"), "1-2": (AMINE, ""), "1-4": (AMINE, ""), "1-6": (AMINE, ""), "1-7": (AMINE, ""), "1-8": (AMINE, "partly"), "1-9": (AMINE, ""),
              "2-1": (POLYOL, "partly"), "2-2": (POLYOL, "partly"), "2-3": (POLYOL, ""), "3-1": (POLYOL, ""), "3-9": (POLYOL, ""),
              "4-1": (AMINE, "gray glove"), "4-2": (POLYOL, "gray glove"), "4-3": (POLYOL, "partly, gray glove"), "4-4": (AMINE, "O-ring"), "4-5": (POLYOL, "O-ring"), "4-6": (AMINE, "blue glove"), "4-7": (POLYOL, "blue glove")}


def nbr_name(stem):
    """(class, name, form, kind of mixture) of a file in the rubber deposit, from its file name."""
    low = stem.lower().replace("oring", "o ring")
    part = next((p for p in ("blue glove", "gray glove", "o ring") if p in low), None)
    filled = "filled_polymer" if part == "o ring" else None  # leaves 35 % at 600 C, the raw rubber 13 %
    if low.startswith("poly"):
        base = AMINE if low.startswith("polyamine") else POLYOL
        return None if filled else "other polymer", base + (", from a used " + part.replace("o ring", "O-ring") if part else ""), None, filled
    if low == "o ring":  # carbon lines at 44 and 119 ppm and none at 33, and 30 C more stable than every other piece: not what the devulcanized O-ring is
        return None, "O-ring, called nitrile rubber by the deposit but its NMR and weight loss look like a fluorinated rubber", "O-ring", filled
    if part:
        return None if filled else "NBR", "nitrile rubber " + part.replace("o ring", "O-ring") + (", devulcanized in nitrobenzene" if low.startswith("devulc") else ""), "glove" if "glove" in part else "O-ring", filled
    return "NBR", "nitrile rubber (NBR), commercial technical grade", None, None


@adapter("nbr_standrews")
def _(s):
    root = RAW / s.sid
    for f in sorted((root / "FT-IR").iterdir()):
        if f.stem == "Additive extracted":  # the deposit does not say what it is
            continue
        a = np.array([v[:2] for v in ([num(q) for q in re.split(r"[,\s]+", ln.strip())] for ln in dec(f.read_bytes()).splitlines()) if len(v) >= 2 and v[0] == v[0] and v[1] == v[1]])
        k = dict(instrument="JASCO, ATR" if f.suffix == ".csv" else "Shimadzu IRAffinity-1, ATR", sample=f.stem, raw_file=f"FT-IR/{f.name}")
        cond = dict(converted_from="transmittance in %")
        m = re.match(r"Table (\d)\s*-\s*Entry (\d+)", f.stem)
        if m:
            key = f"{m[1]}-{m[2]}"
            base, note = NBR_TABLES[key]
            ring = "O-ring" in note
            raw = base + (", partly converted" if "partly" in note else "") + (", from a used " + note.split(", ")[-1] if key[0] == "4" else "")
            cond |= dict(paper_table_entry=key, acid_catalyst_residue_possible=base == POLYOL)
            put(s, None if ring else "other polymer", raw, "infrared", a[:, 0], percent(a[:, 1]), family="polymer", mix="filled_polymer" if ring else None,
                basis="expert_assignment" if key in ("4-6", "4-7") else "known_material", cond=cond, **k)
        else:
            cls, raw, form, mix = nbr_name(f.stem)
            put(s, cls, raw, "infrared", a[:, 0], percent(a[:, 1]), family="polymer", form=form, mix=mix, cond=cond, **k)
    for f in sorted((root / "TGA").iterdir()):
        a = np.array([[num(v[1]), num(v[8])] for v in (ln.split("\t") for ln in dec(f.read_bytes()).splitlines()[2:]) if len(v) > 8])
        cls, raw, form, mix = nbr_name("NBR" if f.stem == "ASLP-NBR" else f.stem)
        put(s, cls, raw, "tga", a[:, 0], a[:, 1], family="polymer", form=form, mix=mix, instrument="Stanton Redcroft STA-780", sample=f.stem, raw_file=f"TGA/{f.name}", cond=dict(heating_rate_K_min=10, atmosphere="nitrogen"))
    # Only NBR1 can be named: its nitrogen (10.3 %) and glass step fit the raw rubber. The deposit has no key for codes NBR2 to NBR15.
    f = next((root / "DSC").glob("ExpDat_NBR1_*"))
    head, names, a = netzsch(f.read_bytes())
    for seg in (2, 3):
        b = a[a[:, -1] == seg]
        way = "cooling" if seg == 2 else "heating"
        put(s, "NBR", nbr_name("NBR")[1], "dsc", b[:, 0], b[:, 2], instrument=head["INSTRUMENT"], sample="NBR1", raw_file=f"DSC/{f.name}#{seg}", basis="expert_assignment",
            cond={"segment": way, f"{way}_rate_K_min": 10, "exotherm_direction": "up" if head["EXO"] == "1" else "down", "sample_mass_mg": num(head["SAMPLE MASS /mg"]), "basis": "code NBR1 matched to the raw rubber by its nitrogen content"})


def bruker(z, exp):
    """(ppm, intensity, acquisition and processing text) of a processed one-dimensional Bruker spectrum inside a zip."""
    q = dec(z.read(f"{exp}/pdata/1/procs")) + dec(z.read(f"{exp}/acqus"))
    g = lambda k: re.search(rf"##\${k}= *<?([^>\r\n]*)", q)[1].strip()
    y = np.frombuffer(z.read(f"{exp}/pdata/1/1r"), ">i4" if g("BYTORDP") == "1" else "<i4").astype(float) * 2.0 ** num(g("NC_proc"))
    return num(g("OFFSET")) - np.arange(len(y)) * num(g("SW_p")) / num(g("SF")) / len(y), y, g


def nbr_extras():
    """NMR spectra and elemental analysis of the rubber deposit: outside the corpus, in the format of techniques/nmr_plastics.parquet and chns.parquet."""
    root = RAW / "nbr_standrews"
    lab = dict(source_id="nbr_standrews", laboratory="University of St Andrews", licence_id="CC-BY-4.0", url=SOFT["nbr_standrews"]["url"], public_ok=True, measured=True)
    plan = [("Virgin NBR .zip", {"10": "NBR", "11": "NBR"}), ("CP-MAS/20251113-400 Sophia.zip", {"1": "BLUE GLOVES", "2": "GRAY GLOVES", "3": "ORING"}),
            ("Post-consumer waste/CP-MAS 1.zip", {"1": "Devulcanized O ring", "2": "Devulcanized gray glove"}), ("Post-consumer waste/Devulcanized Blue.zip", {"10": "Devulcanized blue glove", "11": "Devulcanized blue glove"}),
            ("Post-consumer waste/Devulcanized Gray.zip", {"10": "Devulcanized gray glove", "11": "Devulcanized gray glove"}), ("Post-consumer waste/Devulcanized O ring.zip", {"10": "Devulcanized O ring", "11": "Devulcanized O ring"})]
    out = []
    for name, which in plan:
        z = zipfile.ZipFile(root / "NMR" / name)
        for p in sorted(n[:-len("/pdata/1/1r")] for n in z.namelist() if n.endswith("/pdata/1/1r")):
            if p.split("/")[-1] not in which:
                continue
            x, y, g = bruker(z, p)
            cls, raw, form, mix = nbr_name(which[p.split("/")[-1]])
            solid = g("PULPROG") == "dc_cpdec"
            step = -(-len(x) // 32768)
            x, y = (v[:len(v) // step * step].reshape(-1, step).mean(1) for v in (x, y))
            out.append(lab | dict(record_id=f"nbr_standrews-nmr-{len(out):05d}", technique=f"NMR of a plastic, {g('NUC1')}", material=raw, material_label="mixture" if mix else cls, material_family="polymer", sample=f"{name}::{p}", specimen=form or "raw rubber",
                                  conditions="solid, cross polarization, magic-angle spinning at 12.5 kHz" if solid else f"solution in {'acetone-d6' if g('SOLVENT') == 'Acetone' else g('SOLVENT')}", instrument=f"Bruker, {num(g('BF1')):.1f} MHz for {g('NUC1')}",
                                  notes=f"{g('NS')} scans" + (f"; mean of every {step} points" if step > 1 else ""), x_unit="ppm", y_unit="counts", x=x, y=y))
    d = pd.read_excel(next((root / "EA").glob("ASLP_CHN*")), sheet_name="Results", header=2)
    r = d[d["Sample"].astype(str).str.startswith("NBR1_")]
    chns = lab | dict(record_id="chns-nbr_standrews-00000", technique="CHNS analysis", material=nbr_name("NBR")[1], material_label="NBR", sample="NBR1", method="Thermo Flash SMART 2000, mean of two", note="about 39 % acrylonitrile by weight, worked out from the nitrogen") | {e: float(r[f"% {e}"].map(num).mean()) for e in "CHNO"}
    return pd.DataFrame(out), pd.DataFrame([chns])


# ================================================================ dynamic mechanical analysis: outside the corpus, in the format of techniques/dma.parquet
def dma():
    out = []

    def one(sid, sample, x, y, y2, material, label, fam, lab, cond, x_unit="C", notes="", instrument=""):
        x, y, y2 = (np.asarray(v, float) for v in (x, y, y2))
        ok = np.isfinite(x) & np.isfinite(y) & np.isfinite(y2)
        x, y, y2 = x[ok], y[ok], y2[ok]
        if len(x) < 15:
            return
        k = -(-len(x) // 2000)
        s = SOFT[sid]
        out.append(dict(record_id=f"{sid}-{sum(r['source_id'] == sid for r in out):05d}", source_id=sid, technique="DMA", material=material, material_label=label, material_family=fam, formula="", composition="",
                        sample=sample, specimen=sample, laboratory=lab, conditions=cond, instrument=instrument, authors="see SOURCES.md", publication="", licence_id=s["licence_id"], url=s["url"], public_ok=s.get("public_ok", True),
                        measured=True, notes=notes, x_unit=x_unit, y_unit="MPa", x=x[::k], y=y[::k], y2=y2[::k]))

    for k, d in sheets(files("adh_blade_dma")[0]).items():
        for j in range(d.shape[1] - 3):
            if re.match(r"Temperature", str(d.iloc[1, j])):
                a = d.iloc[2:, [j, j + 1, j + 3]].map(num).to_numpy(float)
                one("adh_blade_dma", str(d.iloc[0, j]), *a.T, "structural epoxy adhesive for wind turbine blades (SPABOND 820HTA/840HTA)", "epoxy", "polymer", "wind blade adhesive study", f"specimen set {k}; the paper explains the codes")
    d = sheets(files("adh_epoxy_aging_dma")[0])
    s1, s2 = list(d.values())[:2]
    tan = {}
    # storage modulus and loss factor sit in separate sheets for different ageing series, so only the pairs with both are written
    mod = {str(s1.iloc[2, j]): s1.iloc[3:, [j, j + 1]].map(num).dropna().to_numpy(float) for j in range(0, s1.shape[1] - 1, 2)}
    for j in range(1, s2.shape[1], 2):
        tan[str(s2.iloc[2, j])] = s2.iloc[3:, [j - 1, j]].map(num).dropna().to_numpy(float)
    for c in sorted(set(mod) & set(tan)):
        m, t = mod[c], tan[c]
        if len(m) > 20 and len(t) > 20:
            o = np.argsort(t[:, 0])
            one("adh_epoxy_aging_dma", c, m[:, 0], m[:, 1], np.interp(m[:, 0], t[o, 0], t[o, 1], left=np.nan, right=np.nan), "epoxy adhesive", "epoxy", "polymer", "epoxy adhesive ageing study", "not aged" if c.startswith("J-0") else c,
                notes="storage modulus and loss factor joined from two sheets; column titles in the file are swapped")
    d = next(iter(sheets(files("adh_ep5089_dma")[0]).values()))
    a = d.iloc[1:, [0, 2, 3, 5]].map(num).to_numpy(float)
    w = np.unique(np.round(a[np.isfinite(a[:, 0]), 0], 4))
    f = w[np.argmin(abs(w - 6.2832))]  # 1 Hz
    b = a[np.isclose(a[:, 0], f, atol=1e-3)]
    one("adh_ep5089_dma", "EP 5089, cured", b[:, 1], b[:, 2], b[:, 3], "Henkel Teroson EP 5089 structural epoxy adhesive", "epoxy", "polymer", "Henkel EP 5089 study", f"{f:g} rad/s, steps of temperature", notes="cut through a temperature and frequency sweep; shear modulus")
    for z in files("sbr_membrane_dma", "zip$"):
        for n, t in members(z, r"TTS_sample\d_linear\.txt$"):
            a = np.array([v[:4] for v in ([num(q) for q in ln.split("\t")] for ln in dec(t).splitlines()) if len(v) >= 4 and all(q == q for q in v[:4])])
            one("sbr_membrane_dma", re.search(r"sample\d", n)[0], a[:, 0], a[:, 1], a[:, 3], "SBR membrane, about 1 mm", "SBR", "polymer", "SBR membrane, KFB Polska data set", "master curve at 20 C", x_unit="Hz", notes="frequency axis, made by time-temperature superposition")
    for f in files("myrcene_vitrimer", r"DMTA"):
        a = []
        for ln in dec(f.read_bytes()).splitlines():
            v = [num(q) for q in ln.split("\t")]
            if len(v) > 7 and v[1] == v[1] and v[3] == v[3] and v[4] == v[4]:
                a.append([v[3], v[4], v[6]])
        a = np.array(a)
        blk = "PS-b" in f.name
        one("myrcene_vitrimer", f.stem, a[:, 0], a[:, 1], a[:, 2], ("styrene block " if blk else "styrene statistical ") + "copolymer with myrcene and acrylic acid, crosslinked", "other polymer", "polymer", "McGill (Maric)", "1 Hz" + (", recycled four times" if "ecycled" in f.name else ""))
    for z in files("coating_latex_dsc", "Rheology"):
        for n, b in members(z, r"\.tts$"):
            t = dec(b)
            a = np.array([v[:3] for v in ([num(q) for q in ln.split()] for ln in t.splitlines()) if len(v) >= 3 and all(q == q for q in v[:3])])
            a = a[np.argsort(a[:, 0])]
            ref, code = re.search(r";T=([\d.]+)", t), n.split("/")[-1][:-4]
            one("coating_latex_dsc", code, a[:, 0] / 2 / np.pi, a[:, 1] / 1e6, a[:, 2] / a[:, 1], "acrylic-styrene " + ("latex coating, waterborne" if code.startswith("WB") else "coating, SB series"), "acrylic coating", "adhesive or coating", "TU Delft",
                "master curve at " + (f"{ref[1]} C" if ref else "a temperature not stated"), x_unit="Hz", notes="frequency axis, made by time-temperature superposition; shear modulus, taken to be in Pa in the file", instrument="rheometer")
    for z in files("epoxy_pes_scidb", "zip$"):
        for n, b in members(z, r"Date3\.xlsx$"):
            d = next(iter(sheets(io.BytesIO(b)).values()))
            for j in range(0, d.shape[1] - 6, 8):
                a = d.iloc[3:, [j + 2, j + 6, j + 5]].map(num).to_numpy(float)
                part = num(str(d.iloc[0, j]).removesuffix("phr"))
                one("epoxy_pes_scidb", str(d.iloc[0, j]), *a.T, "epoxy E51 cured with DETDA" + (f", with {part:g} parts polyethersulfone per 100 of resin" if part else ""), "mixture" if part else "epoxy", "polymer", "epoxy toughening study, China", "12.57 rad/s (2 Hz)")
    return pd.DataFrame(out)


# ================================================================ run
def main(what="build", *ids):
    from . import fetch, harvest
    for sid in ids or SOFT:
        try:
            if what == "fetch":
                print(sid, [fetch.fetch_file(sid, *f) for f in fetch.plan(sid, SOFT[sid])], flush=True)
            elif sid in harvest.ADAPTERS and (harvest.RAW / sid).exists():
                n, how, dups = harvest.build(sid, force=True)
                print(sid, n, how, "repeats or rejected:", len(dups), flush=True)
        except Exception as e:
            print("FAIL", sid, repr(e)[:300], flush=True)


if __name__ == "__main__":
    from agents.soft_materials import main as run  # so that the readers register once, under the package name
    run(*sys.argv[1:])
