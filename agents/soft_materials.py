"""Rubbers, adhesives, coatings, fibre composites, wood, leather and natural fibres, collected for version 6.

Importing this module adds the sources to the registry and their readers to the harvester.
usage: python -m agents.soft_materials fetch | build
"""
import io, json, re, sys
import numpy as np
import pandas as pd

from .harvest import OUT, adapter, dec, files, members, num, xy
from .literature import sheets
from .registry import SOURCES, dv, fig, zen
from .version4 import NOT_STATED, books, exo, men, opus, pairs, segments, ta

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
    "wood_fire": zen(21368109), "wood_glulam_nir": zen(4736103), "wood_waste_nir": zen(4896522),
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
