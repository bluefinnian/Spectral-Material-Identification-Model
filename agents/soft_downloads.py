"""Four Mendeley sets Finn downloaded on 2026-12-30: acrylic paint, PVDF phases, PET/PP blends and sterilised printed plastics.

The paint curves exist only as vector figures in the deposit's document. They keep every plotted point, so they are read from the drawing
commands, not traced from a picture; heights are plot units and the curves were shifted apart by the authors.
usage: python -m agents.soft_downloads build | handover <target folder>
"""
import json, re, shutil, struct, sys, zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from .harvest import OUT, RAW, ROOT, adapter
from .literature import sheets
from .registry import SOURCES
from .soft_handover import deposit
from .soft_materials import SOFT, doi, put
from .soft_next import numbers

SETS = {
    "paint_acrylic_lagos": doi("10.17632/jp9mdbkmm2", paper="10.1016/j.vibspec.2022.103427"),
    "pvdf_phases_ftir": doi("10.17632/sfbpt6sjb3"),
    "petpp_aerogel_xrd": doi("10.17632/mjyr5yst78"),
    "plastics_sterilised": doi("10.17632/7gf58dhwyw", paper="10.1016/j.matdes.2022.111119"),
}
LAB = {"paint_acrylic_lagos": "University of Lagos; spectra measured at Virginia Tech", "pvdf_phases_ftir": "not stated in the record", "petpp_aerogel_xrd": "not stated in the record (Asenware AW-DX 300)",
       "plastics_sterilised": "University of Pecs"}
SOFT.update(SETS)
SOURCES.update(SETS)

# ---------------------------------------------------------------- acrylic paint: curves in enhanced metafiles
FRESH = {0xFF00FF: "pink", 0x800080: "lilac", 0xFF0000: "brilliant blue", 0x808080: "grey", 0x0: "off-white", 0x80FF: "cream"}
FRESH5 = {0x8000FF: "pink", 0xFF0080: "lilac", 0xFF0000: "brilliant blue", 0x808080: "grey", 0x0: "off-white", 0x80FF: "cream"}
SPOILT = {0xFF00FF: "ash", 0xFFFF00: "light brown", 0xFF0000: "dark brown", 0xFF00: "cream", 0x0: "green", 0xFF: "yellow"}
G1200 = "50x objective, 1200 lines/mm, 3 scans of 20 s"
# figure file: colours, state, (two long tick marks: drawing position, value), laser nm, settings
FIGURES = {
    5: (FRESH, "fresh", (1181, 100, 5683, 800), 785, G1200), 6: (FRESH, "fresh", (1681, 1000, 5683, 1800), 785, "10x objective, 300 lines/mm, 10 scans of 5 s"),
    7: ({0x0: "brilliant blue"}, "fresh", (1311, 0, 5226, 3000), 785, "settings not stated; phthalocyanine blue bands"), 8: (FRESH, "fresh", (1768, 1200, 4902, 2800), 633, "50x objective, 300 lines/mm, 3 scans of 20 s"),
    10: (SPOILT, "spoilt", (1181, 100, 5683, 800), 785, G1200), 11: (SPOILT, "spoilt", (1181, 900, 5153, 1500), 785, G1200),
    # image12, the spoilt paints at 633 nm, shows only fluorescence and is left out
}
# as above, then the drawing height of 100 % and of 0 %
REFLECTANCE = {4: (FRESH5, "fresh", (1542, 500, 5510, 2500), (568, 4086)), 9: (SPOILT, "spoilt", (1590, 500, 5683, 2500), (592, 4254))}
STATE = {"fresh": "cast on a microscope slide, dried at room conditions", "spoilt": "spoilt in storage by bacteria and fungi, then cast on a microscope slide and dried at room conditions"}


def metafile(b):
    """Curves (pen colour, points), tick marks and texts of an enhanced metafile."""
    pens, pen, pos, curves, ticks, texts, i = {}, None, None, [], [], [], 0
    while i + 8 <= len(b):
        t, n = struct.unpack_from("<II", b, i)
        if n < 8:
            break
        d, i = b[i + 8:i + n], i + n
        if t == 38:
            pens[struct.unpack_from("<I", d)[0]] = struct.unpack_from("<I", d, 16)[0]
        elif t == 95:
            pens[struct.unpack_from("<I", d)[0]] = struct.unpack_from("<I", d, 28)[0]
        elif t == 37:
            pen = pens.get(struct.unpack_from("<I", d)[0], pen)
        elif t == 27:
            pos = struct.unpack_from("<ii", d)
        elif t == 54:
            q = struct.unpack_from("<ii", d)
            ticks.append((*pos, *q))
            pos = q
        elif t == 87:
            p = [struct.unpack_from("<hh", d, 20 + 4 * k) for k in range(struct.unpack_from("<I", d, 16)[0])]
            if curves and curves[-1][0] == pen and p[0] == curves[-1][1][-1]:  # long curves are drawn in pieces
                curves[-1][1].extend(p[1:])
            else:
                curves.append((pen, p))
        elif t == 84:
            x, y, k, off = struct.unpack_from("<iiII", d, 28)
            texts.append((x, y, d[off - 8:off - 8 + 2 * k].decode("utf-16le", "replace")))
    return [(c, np.array(p, float)) for c, p in curves if len(p) > 100], ticks, texts


def figure(n, scale):
    f = RAW / "paint_acrylic_lagos/paint_dataset.docx"
    curves, ticks, texts = metafile(zipfile.ZipFile(f).read(f"word/media/image{n}.emf"))
    a, va, b, vb = scale
    assert {a, b} <= {t[0] for t in ticks if t[0] == t[2]}
    return [(c, va + (p[:, 0] - a) * (vb - va) / (b - a), p[:, 1]) for c, p in curves], ticks, texts


@adapter("paint_acrylic_lagos")
def _(s):
    for n, (names, state, scale, nm, how) in FIGURES.items():
        curves, _, _ = figure(n, scale)
        assert len(curves) == len(names)
        for c, x, y in curves:
            put(s, "acrylic coating", f"acrylic emulsion paint, {names[c]}, {state}", "raman", x, y.max() - y, instrument="WITec alpha500", sample=f"{state} {names[c]}", raw_file=f"paint_dataset.docx#image{n}#{names[c]}", form="film", prep=STATE[state],
                kind="intensity, plot units", cond=dict(laser_nm=nm, settings=how, points_from="vector figure in the deposit's document", note="titanium dioxide and pigment bands are stronger than the binder's"))


def reflectance():
    """Ultraviolet to near-infrared reflectance of the same twelve paints, in the layout of techniques/near_infrared.parquet."""
    title, who, url, _ = deposit("paint_acrylic_lagos")
    out = []
    for n, (names, state, scale, (full, zero)) in REFLECTANCE.items():
        curves, ticks, _ = figure(n, scale)
        assert {full, zero} <= {q[1] for q in ticks if q[1] == q[3]}
        for c, x, y in curves:
            i = np.argsort(x)
            out.append(dict(record_id=f"paint_acrylic_lagos-r{len(out):02d}", source_id="paint_acrylic_lagos", technique="UV-visible-near-infrared reflectance", material=f"acrylic emulsion paint, {names[c]}, {state}", material_label="acrylic coating",
                            material_family="adhesive or coating", sample=f"{state} {names[c]}", laboratory=LAB["paint_acrylic_lagos"], conditions=STATE[state], instrument="Agilent Cary 5000, integrating sphere", authors="; ".join(who),
                            publication=SETS["paint_acrylic_lagos"]["paper"], licence_id="CC-BY-4.0", url=url, public_ok=True, measured=True, notes="points from a vector figure; step near 800 nm is the detector change", x_unit="nm", y_unit="% reflectance",
                            x=x[i], y=(100 * (zero - y) / (zero - full))[i]))
    return pd.DataFrame(out)


# ---------------------------------------------------------------- plastics
@adapter("pvdf_phases_ftir")
def _(s):
    for f in sorted((RAW / s.sid).glob("*.xlsx")):
        phase = re.search(r"_(\w+)-PVDF", f.name)[1]
        put(s, "PVDF", "PVDF, " + ("amorphous (melt)" if phase == "amorphous" else f"{phase} phase"), "infrared", *numbers(next(iter(sheets(f).values())), 0, 1), instrument="FTIR, model not stated", sample=phase, raw_file=f.name, phase=phase,
            temp=160, form="film", cond=dict(normalised_to="1 micrometre", note="reference spectrum of one pure phase at 160 C; may have been worked out from partly crystalline films, the record does not say"))


BLEND = {"PT": (9, None), "PTA1": (18, 1), "PTA04": (27, 0.4), "PTA5": (36, 5)}


@adapter("petpp_aerogel_xrd")
def _(s):
    f = RAW / s.sid / "WAXS.xlsx"
    m = sheets(f)["Sheet1"]
    x = dict(diffraction_type="powder", radiation="Cu Ka", wavelength_A=1.5418)
    for code, (j, phr) in BLEND.items():
        put(s, None, "blend of 75 % PP and 25 % PET with 1 phr Irganox 1010" + (f" and {phr} phr hydrophilic silica aerogel" if phr else ""), "xrd", *numbers(m, j + 2, j + 3), instrument="Asenware AW-DX 300", sample=code, raw_file=f"{f.name}#{code}",
            comp={"PP": 75, "PET": 25}, mix="polymer_blend", cond=x | dict(silica_aerogel_phr=phr or 0))
    put(s, "silica aerogel", "silica aerogel, hydrophilic", "xrd", *numbers(m, 2, 3), instrument="Asenware AW-DX 300", sample="A", raw_file=f"{f.name}#A", form="powder", family="inorganic", cond=x)


HOW = {"Original": "as printed", "H2O2": "hydrogen peroxide plasma, 50 C", "Ethanol": "70 % ethanol, room temperature", "EtOH": "70 % ethanol, room temperature", "Suma Tab D4": "Suma Tab D4 chlorine disinfectant, room temperature",
       "Autoclave": "autoclave, 121 C", "Dry heat": "dry heat, 180 C"}
IS = {"ABS": "ABS", "HIPS": "HIPS", "PETG": "PETG", "PLA": "PLA", "PA2200": "PA12 (PA2200)", "White resin": "photopolymer resin, white", "Dental": "photopolymer resin, dental"}
CYCLES = {"ABS": {"H2O2": 10}, "HIPS": {"H2O2": 10, "Ethanol": 20}, "PETG": {"H2O2": 10, "Ethanol": 20, "Suma Tab D4": 10}, "PLA": {"H2O2": 10, "Ethanol": 20, "Suma Tab D4": 10},
          "PA2200": dict.fromkeys(("H2O2", "Ethanol", "Autoclave", "Suma Tab D4", "Dry heat"), 10), "White resin": {"H2O2": 20, "Ethanol": 10, "Autoclave": 10, "Suma Tab D4": 20, "Dry heat": 10}, "Dental": {"H2O2": 10, "Ethanol": 10, "Autoclave": 20, "Dry heat": 10}}


def sterilised():
    """Transition temperatures of printed plastics before and after sterilisation, from the tables; the curves are pictures only."""
    f = next((RAW / "plastics_sterilised").glob("*.docx"))
    x = zipfile.ZipFile(f).read("word/document.xml").decode()
    t = [q for q in (re.sub(r"<[^>]+>", "", p).strip() for p in x.split("</w:p>")) if q]
    out = []
    for k in range(2, 21, 3):
        i = next(j for j, q in enumerate(t) if re.fullmatch(rf"ST\s*{k}", q))
        cols, i = [], i + 1
        while "(°C)" in t[i]:
            cols.append(re.sub(r"\s*\(°C\)", "", t[i]))
            i += 1
        name = next(q for q in t[i:i + 2] if q in IS)
        i += 2
        while t[i] in HOW:
            for c, v in zip(cols, t[i + 1:i + 1 + len(cols)]):
                if m := re.match(r"(-?[\d.]+)\s*±\s*([\d.]+)", v):
                    exo = c.startswith("Extra exoth")  # printed with a minus sign that marks an exotherm
                    out.append(dict(source_id="plastics_sterilised", material=IS[name], preparation=("3D-printed; " + HOW[t[i]] + (f", {CYCLES[name].get(t[i].replace('EtOH', 'Ethanol'))} cycles" if t[i] != "Original" else "")), property=c, temperature_C=abs(float(m[1])) if exo else float(m[1]),
                                    plus_minus_C=float(m[2]), basis="measured, DSC-TGA at 10 K/min, mean of three or more" + ("; named melting by the authors, more likely a decomposition step" if c == "Melting" and "resin" in IS[name] else ""), table=f"ST{k}"))
            i += 1 + len(cols)
    return pd.DataFrame(out)


def handover(target):
    t = Path(target)
    for d in ("corpus", "licence_records", "raw", "code"):
        (t / d).mkdir(parents=True, exist_ok=True)
    r, v, info = reflectance(), sterilised(), {}
    r.to_parquet(t / "paint_reflectance.parquet", index=False)
    v.to_csv(t / "sterilised_values.csv", index=False)
    for sid, s in SETS.items():
        title, authors, url, quote = deposit(sid)
        counts = {"paint_acrylic_lagos": {"reflectance": len(r)}, "plastics_sterilised": {"values": len(v)}}.get(sid, {})
        if (OUT / f"{sid}.parquet").exists():
            d = pd.read_parquet(OUT / f"{sid}.parquet")
            assert not d.simulated_flag.any()
            shutil.copyfile(OUT / f"{sid}.parquet", t / "corpus" / f"{sid}.parquet")
            counts = d.measurement_type.value_counts().to_dict() | counts
        info[sid] = dict(title=title.strip(), authors=authors, url=url, paper=s.get("paper"), laboratory=LAB[sid], licence_id=s["licence_id"], quote=quote, public_ok=True, measured=True, counts=counts)
        shutil.copyfile(ROOT / f"data/licences/{sid}.json", t / "licence_records" / f"{sid}.json")
        shutil.copytree(RAW / sid, t / "raw" / sid, dirs_exist_ok=True)
    json.dump(info, open(t / "sources.json", "w"), indent=1, ensure_ascii=False)
    for f in ("soft_downloads.py", "soft_next.py", "soft_materials.py", "soft_handover.py"):
        shutil.copyfile(ROOT / "agents" / f, t / "code" / f)
    print({k: i["counts"] for k, i in info.items()})


def main(what="build", *a):
    from . import harvest
    if what == "handover":
        return handover(*a)
    for sid in SETS:
        if sid in harvest.ADAPTERS:
            print(sid, *harvest.build(sid, force=True)[:2])


if __name__ == "__main__":
    from agents.soft_downloads import main as run
    run(*sys.argv[1:])
