"""Third search for measured metal patterns, 30 December 2026: university archives (Cambridge, Sheffield, Karlsruhe) and what else is new on Zenodo and Figshare.

The labels below were written from the deposits' own words before the identifier saw a pattern. A structure is left blank where the source leaves room for doubt.
The tube isn't stated for: co_ta, co_csi, co_carbide, toughmet3, hea_alcu, ti_nb_au (two of six), tinbzr_omega, ti2448, ti_near_alpha, altinb_rcca, mg_y_zr, kit_mo_cr, fe_la_b (copper), alsi10mg_ecap, film304 (cobalt),
kit_noble, cr_nb_ti_zr_grad (molybdenum): read from the strongest lines.

    python -m agents.metals_third        # download into data/raw/metals_<name>/
"""
import io
import json
import re
import sys
import tarfile
import struct
import time
import urllib.parse
import urllib.request
import zipfile

import numpy as np
import pandas as pd

CAMBRIDGE = "https://api.repository.cam.ac.uk/server/api"
# name: (archive, record, what it is, files wanted). Cambridge records are named by their item number.
THIRD = {
    "tifemoal": ("cambridge", "9e6444b7-75db-4f9f-819f-ded31c76b9c1", "Ti-Fe-Mo-Al alloys with 70 at % titanium", r"diffraction - laboratory/(?!.*simfixed).*\.xy$"),
    "tinbzr_omega": ("cambridge", "", "Ti-24Nb with 0 to 8 % zirconium, quenched and aged", r"Fig 7.*\.xy$"),
    "co_ta": ("cambridge", "", "Cobalt superalloy Co-101a with 0 to 4 % tantalum", r"\.xy$"),
    "co_csi": ("cambridge", "", "Cobalt superalloy with 0.25 or 0.5 % carbon, 1 or 4 % silicon", r"\.xy$"),
    "co_carbide": ("cambridge", "", "Cobalt superalloy, oxidised surfaces", r"\.xy$"),
    "toughmet3": ("cambridge", "", "Commercial Cu-15Ni-8Sn, aged", r"XRD.*\.txt$"),
    "hea_alcu": ("cambridge", "", "High-entropy alloy Al0.5CrFeCoNiCu, homogenised and aged", r"XRD-.*\.csv$"),
    "hea_alcu_aged": ("cambridge", "", "High-entropy alloy Al0.5CrFeCoNiCu, aged", r"_exported\.xy$"),
    "ni_tcp": ("cambridge", "", "Close-packed phases extracted from a nickel superalloy", r"Lab XRD.*\.xy$"),
    "ni_alnb": ("cambridge", "", "Three nickel superalloys with different Al to Nb ratios", r"XRD.*\.txt$"),
    "cmsx4_couple": ("cambridge", "", "Joints of CMSX-4 and a Ni-Ta-Al compound", r"Fig 3.*\.xy$"),
    "in718_repair": ("cambridge", "", "Inconel 718 and a new alloy for repair", r"\.xy$"),
    "ti_co_beta": ("cambridge", "", "Lean alpha-beta titanium alloys with cobalt", r"\.xy$"),
    "ti_nb_au": ("cambridge", "", "Ti-Nb-Au alloys", r"\.xy$"),
    "ti_nb_sn": ("cambridge", "", "Ti-24Nb with 4 and 8 % tin", r"\.xy$"),
    "ti2448": ("cambridge", "", "Ti-24Nb-4Zr-8Sn", r"mm_XRD\.txt$"),
    "niti_nb": ("cambridge", "", "Nickel-titanium with niobium, heated and cooled in a synchrotron beam", r"SXRD/.*\.xy$"),
    "cu_ni_al": ("figshare", "12752705", "Cu-Ni-Al alloys, aged at 700 C", r"^Data/XRD/Alloy\w700.*\.xy$"),
    "niti_annealed": ("figshare", "32684646", "NiTi annealed at 500 to 700 C", r"annealed_specimens.*\.asc$"),
    "mg_y_zr": ("figshare", "33439234", "Mg-1.8Y-0.3Zr, extruded and cryogenically treated", r"03_XRD\.xlsx$"),
    "tinbtasn": ("zenodo", "14983825", "Ti-Nb-Ta-Sn: cast, printed, from powder", r"XRD/T.*\.xrdml$|XPS/.*\.vms$"),
    "mg_pd_pt": ("zenodo", "21702907", "Magnesium and Mg6(Pd,Pt)", r"Raw data/XRD/.*annealed.*\.raw$"),
    "alsi10mg_ecap": ("zenodo", "10802223", "Printed AlSi10Mg, heat treated and severely deformed", r"XRD/.*\.ASC$"),
    "film304": ("zenodo", "17577839", "304 stainless steel film on glass and on steel", r"data/ST.*\.xy$"),
    "cr_mo_si": ("zenodo", "22180067", "Cr-Mo-3Si with 0 to 60 % molybdenum", r"^FigS2_.*\.xy$"),
    "altinb_rcca": ("zenodo", "13834660", "AlTiNbMoV, AlTiNbTaZr and AlTiNbMoCr", r"_XRD_.*\.dat$"),
    "cr_nb_ti_zr_grad": ("zenodo", "17303597", "Graded Cr-Nb-Ti-Zr, printed and annealed", r"XRD_patterns\.csv$"),
    "ti_near_alpha": ("zenodo", "15295442", "Ti-6242S and Timetal 834 before oxidation", r"XRD/.*inital state\.txt$"),
    "fe_la_b": ("zenodo", "22119793", "Amorphous Fe-La-B-Si-Nb ribbons", r"(?i)\.xy$"),
    "kit_noble": ("karlsruhe", "FUDQNqUMDFCwcEYC", "Au-Cu-Ni-Pd-Pt alloys", r"/XRD/.*\.xy$"),
    "kit_mo_cr": ("karlsruhe", "chztmmk3ahbjr669", "Cr-Mo and Cr-Mo-Si, as cast, homogenised and oxidised", r"FigS[14].*\.dat$"),
    # downloaded by hand in a browser: Mendeley Data shows a human check
    "sn_ag_ht": ("mendeley", "c9p5wttk22.1", "Tin-silver solder, heated to 180 C and cooled", ""),
    "co_ept": ("mendeley", "9ydzkrht8v.1", "Cobalt alloy ISO 5832-7 before and after electropulsing", ""),
    "mg_1ca": ("mendeley", "ccrp8sc3sj.1", "Mg-1Ca, coarse, ultrafine and nanocrystalline", ""),
    "nab_coating": ("mendeley", "k3kxy2sh3y.2", "Nickel-aluminium bronze coating on Q235 steel", ""),
    "cu_al_be_gd": ("mendeley", "nn57h27km4.1", "Cu-Al-Be shape-memory alloy with 0 to 3 steps of gadolinium", ""),
    "fe_3si": ("mendeley", "d24fmr56db.1", "Cold-rolled Fe-3Si steel", ""),
    "ss316l_worked": ("mendeley", "trn635ktjv.2", "316L as received, shot-peened and cold-rolled", ""),
    "zr_gd": ("scidb", "sciencedb.07295", "Zirconium with 0 to 9 wt % gadolinium", ""),      # Science Data Bank, files placed by hand
}
ITEM = {"tinbzr_omega": "c079d3cf-d571-41e8-a453-7684433283e8", "co_ta": "c5509eb5-7fd4-4651-837e-b56fefd39d52", "co_csi": "56e3b49e-0f9d-41bb-858b-78f7d5de0dbf", "co_carbide": "66d6f8da-8c9a-410a-a5ce-2723a07f4cf2", "toughmet3": "2b52617b-bb16-443a-b8bd-0f93ddb7a39c",
        "hea_alcu": "eff03f74-a927-421f-aabc-66cc157c823e", "hea_alcu_aged": "a5235532-066a-4da5-b382-828fefc639c7", "ni_tcp": "28b5f41e-689a-44e0-ba4a-65ef47431322", "ni_alnb": "a7081daa-6169-4c44-ab89-be3686943b6c", "cmsx4_couple": "628745b9-30b4-4c49-8dd3-9ea97fbb0506",
        "ti2448": "6b10cf32-2616-4e65-aba3-a1750c20c020", "niti_nb": "09ad3a81-6ca3-4b74-8e25-1e1769dfa87b",
        "in718_repair": "0ef1e717-60b1-42a8-b711-7ddbe6c08835", "ti_co_beta": "c4dd3e17-e713-4a07-8f95-29c8babfa10b", "ti_nb_au": "cbdddfb4-5e1e-4c21-bdc0-bdeebc7dac2b", "ti_nb_sn": "97539883-20cc-4e4c-91ff-7a055fcbc536"}
# Run: alloy, and the frames used: before heating, hottest, coldest, with the stage's temperature in C from the beamline's log.
# The deposit calls the names "Ni-Ti-Nb" but gives two numbers. We read them as titanium and niobium, since 44-9 is then the well-known Ni47Ti44Nb9; the other reading swaps two to four per cent of nickel and titanium.
NITI = {"132407": ("50-0", {0: 18.7, 246: 150, 782: -150}), "132408": ("44-9", {0: 17.1, 250: 150, 784: -150}), "132409": ("46-4", {0: 17.5, 251: 150, 829: -175}),
        "132410": ("46-6", {0: 16.4, 252: 150, 787: -150}), "132411": ("47-6", {0: 17.6, 263: 150, 799: -150}), "132412": ("45-6", {0: 12.8, 258: 150, 795: -149.9})}


def url(name):
    where, rec = THIRD[name][:2]
    return {"cambridge": "https://www.repository.cam.ac.uk/items/" + (rec or ITEM.get(name, "")), "zenodo": f"https://zenodo.org/records/{rec}", "figshare": f"https://doi.org/10.6084/m9.figshare.{rec}",
            "mendeley": f"https://doi.org/10.17632/{rec}", "scidb": f"https://doi.org/10.57760/{rec}", "karlsruhe": f"https://radar.kit.edu/radar/en/dataset/{rec}"}[where] if name != "cu_ni_al" else "https://doi.org/10.15131/shef.data.12752705"


def xrdml(p):
    t = p.read_text(); a, z = (float(re.search(rf'axis="2Theta".*?<{k}Position>([\d.]+)', t, re.S)[1]) for k in ("start", "end"))
    y = np.array(re.search(r"<(?:counts|intensities)[^>]*>([^<]+)", t)[1].split(), float)
    return np.linspace(a, z, len(y)), y


def vamas(p):
    """Blocks of a VAMAS file of one-dimensional scans: (region, binding energy, counts)."""
    L = p.read_text(encoding="latin1").splitlines(); n = next(k for k in range(6, len(L)) if L[k].strip() == "REGULAR"); j = n + 2      # past the number of regions
    v = int(L[j]); j += 1 + 2 * v; j += 1 + abs(int(L[j])); j += 1 + int(L[j]); f1, f2 = int(L[j]), int(L[j + 1]); j += 2 + f1; blocks = int(L[j]); j += 1
    for _ in range(blocks):
        name = L[j].strip(); j += 9; j += 1 + int(L[j]); j += 1 + v; hv = float(L[j + 1])
        j += 19; kinetic = "kinetic" in L[j].lower()             # 16 lines on the source and the analyser, then species, transition and charge
        a, s, m = float(L[j + 2]), float(L[j + 3]), int(L[j + 4]); j += 5 + 2 * m + 7; j += 1 + 3 * int(L[j]); j += f2; N = int(L[j]); j += 1 + 2 * m
        y = np.array(L[j:j + N], float).reshape(-1, m)[:, 0]; j += N; x = a + s * np.arange(len(y)); yield name, hv - x if kinetic else x, y


def raw4_all(p, points=2937, stride=12483):
    """Every range of the solder's Bruker file: (temperature in C as stored, angle, counts). The temperature is a float32 in kelvin 687 bytes after the scan's name."""
    b = p.read_bytes(); o = [m.start() for m in re.finditer(b"Locked Coupled", b)]
    for i, q in enumerate(o):
        a, s, n = struct.unpack_from("<ddI", b, q + 40); end = len(b) - (len(o) - 1 - i) * stride; assert n == points
        yield struct.unpack_from("<f", b, q + 687)[0] - 273.15, a + s * np.arange(n), np.frombuffer(b[end - 4 * n:end], "<f4").astype(float)


def shimadzu(p):
    """Shimadzu XRD .RAW, version 4.5: start and end as integers in ten-thousandths of a degree, the counts as int32 at the end of the file."""
    b = p.read_bytes(); assert b[:12] == b"Shimadzu XRD"
    o = next(k for k in range(500, 900) if struct.unpack_from("<i", b, k)[0] == 100000 and 200000 < struct.unpack_from("<i", b, k + 4)[0] < 1700000)
    a, z = (v / 1e4 for v in struct.unpack_from("<ii", b, o)); n = (len(b) - 968) // 4
    return np.linspace(a, z, n), np.frombuffer(b, "<i4", n, 968).astype(float)


def rows(name, d, F, r, H):
    """The rows of one source, in the form agents/metals.py uses. H is that module."""
    two, CU, CO, MO, parse = H.two, H.CU, H.CO, H.MO, H.parse
    at = dict(comp_unit="at %"); every = F; F = lambda rx: [p for p in every(rx) if p.name != "_record.json"]
    if name == "tifemoal":             # the names give the atomic per cent beside 70 % titanium
        for p in F(r"laboratory"):
            q = re.search(r"laboratory_(\d+)Mo(\d+)Fe(\d+)Al_(\d+)[Cc]", p.name); mo, fe, al, t = map(int, q.groups())
            yield r(*two(p), CU, f"{mo}Mo{fe}Fe{al}Al {t} C", "Ti-Fe-Mo-Al", dict(Ti=70, Mo=mo, Fe=fe, Al=al), "bcc" if t == 1000 else "", "source", state=f"held at {t} C", other_phases="TiFe (B2) or Ti2(Fe,Al,Mo) possible", **at)
    elif name == "sn_ag_ht":           # the amount of silver isn't given. Tin is body-centred tetragonal, which the route doesn't know, so no structure is entered
        for i, (t, x, y) in enumerate(raw4_all(F(r"raw$")[0])):
            yield r(x, y, CU, f"scan {i + 1}, {t:.0f} C", "Sn-Ag solder", {}, state=f"{'heating' if i < 5 else 'hottest' if i == 5 else 'cooling'}, {t:.0f} C",
                    other_phases="tin (tetragonal) and Ag3Sn, our reading" if i < 5 else "molten or nearly so, our reading" if i in (5, 6) else "Ag3Sn, with tin in coarse grains, our reading")
    elif name == "co_ept":             # composition: nominal of the standard's alloy, our entry
        q = pd.read_excel(F(r"XRD")[0], header=1).apply(pd.to_numeric, errors="coerce")
        for c, w in ((0, "before"), (3, "after")):
            yield r(*q.iloc[:, [c, c + 1]].dropna().to_numpy(float).T, CU, f"{w} electropulsing", "cobalt alloy ISO 5832-7", dict(Co=40, Cr=20, Fe=16, Ni=15, Mo=7, Mn=2), "fcc", state=f"{w} electropulsing")
    elif name == "mg_1ca":
        for p in F(r"raw$"):
            g = p.stem.split()[-1]; yield r(*H.rigaku(p), CU, g, "Mg-1Ca", dict(Mg=99, Ca=1), "hcp", state={"CG": "coarse-grained", "UFG": "ultrafine-grained", "NC": "nanocrystalline"}[g], other_phases="Mg2Ca possible")
    elif name == "nab_coating":        # every line sits 1.1 to 1.4 degrees too low
        yield r(*shimadzu(F(r"RAW$")[0]), CU, "coating", "nickel-aluminium bronze", {}, "fcc", "source", state="coating laid by laser and wire", other_phases="AlFe3 and AlNi (B2) by the source")
    elif name == "cu_al_be_gd":        # austenite or martensite at room temperature: the deposit doesn't say
        for p in F(r"csv$"):
            yield r(*two(p), CU, p.stem, "Cu-Al-Be" if p.stem == "G0" else "Cu-Al-Be-Gd", {}, state="gadolinium step " + p.stem[1])
    elif name == "zr_gd":              # solid pieces with the basal planes lined up: 002 is the highest line, not 101
        for p in F(r"xy$"):
            gd = 0 if p.stem == "Zr" else int(p.stem[0])
            yield r(*two(p), CU, f"Zr {gd} Gd", "Zr-Gd" if gd else "Zr", dict(Zr=100 - gd, Gd=gd) if gd else dict(Zr=100), "hcp", state="grains lined up, our reading", other_phases="gadolinium or its oxide possible" if gd else "")
    elif name == "fe_3si":             # the file's header names the two columns the wrong way round
        yield r(*two(F(r"txt$")[0]), CU, "cold-rolled", "Fe-3Si", dict(Fe=97, Si=3), "bcc", state="cold-rolled")
    elif name == "ss316l_worked":      # both phases are in the source's own fits
        for p in F(r"xy$"):
            k = p.stem[:-3]; yield r(*two(p), CU, k.upper(), "316L", dict(Fe=68, Cr=17, Ni=12, Mo=2.5), "fcc+bcc", "source", state={"r": "as received", "sp": "shot-peened"}.get(k, f"cold-rolled {k[2:]} %"))
    elif name == "tinbzr_omega":
        for p in F(r"Fig 7"):
            zr = 2 * (int(re.search(r"_(1[1-5])-", p.name)[1]) - 11); t = re.search(r"-(AQ|\d+h)_", p.name)[1]
            yield r(*two(p), CU, f"{zr}Zr {t}", "Ti-24Nb-Zr" if zr else "Ti-24Nb", {k: v for k, v in dict(Ti=76 - zr, Nb=24, Zr=zr).items() if v}, "bcc", "source", state="quenched" if t == "AQ" else f"aged {t}", other_phases="omega titanium", **at)
    elif name == "co_ta":
        for p in F(r"."):
            ta = re.search(r"Si1 ?(\d)Ta", p.name); ta = int(ta[1]) if ta else 0; ox = re.search(r"TGA (\d+)C (\d+)h", p.name); ht = "HT_" in p.name
            yield r(*two(p), CU, f"Co-101a + {ta} Ta, " + (f"{ox[1]} C {ox[2]} h in air" if ox else "1200 C 24 h" if ht else "as cast"), "cobalt superalloy Co-101a", {}, "" if ox else "fcc", "source", surface=bool(ox),
                    state=f"oxidised at {ox[1]} C" if ox else "heat treated" if ht else "as cast", other_phases="oxides" if ox else "carbides of chromium and tantalum")
    elif name == "co_csi":             # carbides pulled out of the alloy, and the filter they sit on, are left out
        for p in F(r"^(?!.*(precipitates|membrane)).*$"):
            q = re.search(r"_C(\d\d)Si(\d)(?: (\d+)C (\d+)h)?", p.name)
            yield r(*two(p), CU, f"0.{q[1]}C {q[2]}Si, " + (f"{q[3]} C {q[4]} h" if q[3] else "as cast"), "cobalt superalloy Co-101", {}, "fcc", "source", state=f"held at {q[3]} C" if q[3] else "as cast", other_phases="carbides")
    elif name == "co_carbide":         # the files are rich text around two columns
        for p in F(r"."):
            a = np.array([[float(v) for v in m] for m in re.findall(r"(?m)^\s*(?:\\\w+\s?)*\s*(\d+\.\d+)\s+(\d+\.?\d*)\\?$", p.read_text("latin1"))]).T
            t = re.search(r"(\d+)C", p.name)[1]; yield r(*a, CU, f"{t} C in air", "cobalt superalloy, high carbon", {}, state=f"oxidised at {t} C", surface=True, other_phases="oxides")
    elif name == "toughmet3":
        for p in F(r"."):
            q = re.search(r"_(\d+)C_(\d+)mins_XRD", p.name); yield r(*two(p), CU, f"{q[1]} C {q[2]} min" if q else "as received", "Cu-15Ni-8Sn", dict(Cu=77, Ni=15, Sn=8), "fcc", state=f"aged at {q[1]} C" if q else "as received", other_phases="Cu3Sn type compound possible")
    elif name == "hea_alcu":
        for p in F(r"\.csv$"):
            s = pd.read_csv(io.StringIO(p.read_text("latin1").replace("\r\n", "\n").replace("\r", "\n"))).apply(pd.to_numeric, errors="coerce")
            for c in s.columns[1:]:
                v = s[[s.columns[0], c]].dropna().to_numpy(float).T
                if v.shape[1] > 200:
                    yield r(*v, CU, f"{p.stem.split('-')[-1]} {c}", "Al0.5CoCrCuFeNi", parse("Al0.5CrFeCoNiCu"), "fcc", "source", comp_unit="at ratio", state="homogenised" if "Homog" in p.name else "aged", other_phases="a second fcc phase, B2 and sigma possible")
    elif name == "hea_alcu_aged":
        yield r(*two(F(r"\.xy$")[0]), CU, "aged", "Al0.5CoCrCuFeNi", parse("Al0.5CrFeCoNiCu"), "fcc", "source", comp_unit="at ratio", state="aged")
    elif name == "ni_tcp":
        for p in F(r"Lab XRD"):
            yield r(*two(p), CU, p.stem.split("_")[-2], "phases extracted from a nickel superalloy", {}, state="extracted powder", other_phases="topologically close-packed phases")
    elif name == "ni_alnb":
        for p in F(r"."):
            yield r(*two(p), CU, p.stem.replace("XRD_", "").replace("_XRD", ""), "nickel superalloy, Al to Nb series", {}, "fcc", state="900 C 100 h" if "900C" in p.name else "slow cooled" if "SC" in p.name else "", other_phases="ordered Ni3Al (same lattice)")
    elif name == "cmsx4_couple":
        for p in F(r"."):
            yield r(*two(p), CU, "as bonded" if "as_bonded" in p.name else "1100 C 100 h", "CMSX-4 joined to a Ni-Ta-Al compound", {}, state="diffusion couple")
    elif name == "in718_repair":
        for p in F(r"."):
            new = "Mk3" in p.name; yield r(*two(p), CU, "new alloy Mk3" if new else "IN718", "nickel superalloy for repair" if new else "Inconel 718", {} if new else H.IN718, "fcc", state="heat treated")
    elif name == "ti_co_beta":         # the file names give two unnamed additions and, last, the cobalt: no composition or main phase entered
        for p in F(r"."):
            yield r(*two(p), CU, (n := re.search(r"Ti\d+", p.name)[0]), "alpha-beta titanium alloy with cobalt", {}, state="solution heat treated", other_phases="alpha (hcp) and beta (bcc) titanium")
    elif name == "ti_nb_au":           # with 18 % niobium the source reports a martensite, so only the 24 % alloys get a structure
        for p in F(r"^(?!.*Ti24Nb_XRD).*$"):
            q = re.search(r"Nb(\d+)(?:Au(\d))?", p.name); nb, au = int(q[1]), int(q[2] or 0)
            yield r(*two(p), CU, q[0], "Ti-Nb-Au" if au else "Ti-18Nb", {k: v for k, v in dict(Ti=100 - nb - au, Nb=nb, Au=au).items() if v}, "bcc" if nb == 24 else "", state="solution heat treated", other_phases="" if nb == 24 else "orthorhombic martensite", **at)
    elif name == "ti_nb_sn":
        for p in F(r"\.xy$"):
            sn = int(re.search(r"(\d)Sn", p.name)[1]); cast = "As-Cast" in p.name
            yield r(*two(p), CU, f"Ti-24Nb-{sn}Sn" + (", as cast" if cast else ""), f"Ti-24Nb-{sn}Sn" if sn else "Ti-24Nb", {k: v for k, v in dict(Ti=76 - sn, Nb=24, Sn=sn).items() if v}, "bcc", state="as cast" if cast else "heat treated", **at)
    elif name == "ti2448":
        for p in F(r"mm_XRD"):
            yield r(*two(p), CU, p.name.split("_")[0], "Ti-24Nb-4Zr-8Sn", dict(Ti=64, Nb=24, Zr=4, Sn=8), "bcc", state="rolled, " + p.name.split("_")[0])
    elif name == "niti_nb":            # wavelength from the deposit's calibration file. Hot frames are austenite; cold ones should be the monoclinic martensite, which only the source's heat-flow curves back up
        for p in F(r"SXRD"):
            run, k = re.search(r"_(\d{6})_(\d+)\.xy$", p.name).groups(); a, T = NITI[run]
            if int(k) not in T:
                continue
            ti, nb = map(int, a.split("-")); ni = 100 - ti - nb; x, y = two(p); o = x > 1.5; t = T[int(k)]
            yield r(x[o], y[o], .155005, f"{a} at {t:.0f} C", "NiTi" if not nb else "NiTi-Nb", {q: v for q, v in dict(Ni=ni, Ti=ti, Nb=nb).items() if v}, "B2" if t == 150 else "", "source", probe="X-ray", state=f"at {t:.0f} C",
                    other_phases=("niobium-rich bcc" if nb else "") + ("; martensite (P21/m) expected" if t < -100 else "; martensite possible" if t < 100 else ""), **at)
    elif name == "cu_ni_al":           # the source's own measured amounts
        C = {"A": dict(Cu=90.3, Al=5.1, Ni=4.7), "B": dict(Cu=78.5, Al=5.9, Ni=15.6), "C": dict(Cu=67.8, Al=6.3, Ni=26)}
        for p in F(r"\.xy$"):
            k = p.name.split("Alloy")[1][0]; yield r(*two(p), CU, f"alloy {k}, 700 C {p.stem.split('_')[-1]}", "Cu-Ni-Al", C[k], "fcc", "source", state="aged at 700 C", other_phases="" if k == "A" else "ordered Ni3Al type (same lattice)", composition_basis="measured", **at)
    elif name == "niti_annealed":
        for p in F(r"\.asc$"):
            n = p.stem[-5:]; yield r(*H.rasc(p), CU, n, "NiTi", dict(Ni=50, Ti=50), "B2", state=f"annealed at {n[:2]}0 C for {int(n[2:])} min", other_phases="martensite and Ni4Ti3 possible", **at)
    elif name == "mg_y_zr":
        s = pd.read_excel(F(r"\.xlsx$")[0], header=None).iloc[3:].apply(pd.to_numeric, errors="coerce")
        for j, n in ((2, "as extruded"), (3, "-80 C"), (4, "liquid nitrogen")):
            yield r(*s[[1, j]].dropna().to_numpy(float).T, CU, n, "Mg-1.8Y-0.3Zr", dict(Mg=97.9, Y=1.8, Zr=.3), "hcp", state=n)
    elif name == "tinbtasn":           # amounts not given in the deposit
        for p in F(r"\.xrdml$"):
            yield r(*xrdml(p), CU, (n := p.stem.split()[-1]), "Ti-Nb-Ta-Sn", {}, "bcc", "source", state=dict(cast="cast", PM="from powder").get(n, "printed"))
    elif name == "mg_pd_pt":           # three of the files (Pt25, Pt50 and Pt75, annealed) are the same bytes, so none of the three is used
        for p in F(r"annealed"):
            n = re.search(r"Sample_(.*)_annealed", p.name)[1]
            if n in ("Pt25", "Pt50", "Pt75"):
                continue
            mg = n == "Mg_reference"; yield r(*H.rigaku(p), CO, n, "Mg" if mg else "Mg6Pd type compound", dict(Mg=100) if mg else {"Mg": 87.5 if n == "Mg7Pt" else 85.7, "Pd" if n == "Pt0" else "Pt": 12.5 if n == "Mg7Pt" else 14.3}, "hcp" if mg else "", state="milled and annealed", other_phases="" if mg else "cubic compound", **at)
    elif name == "alsi10mg_ecap":
        for p in F(r"."):
            yield r(*two(p), CO, "deformed" if "ECAP" in p.name else "heat treated", "AlSi10Mg", dict(Al=89.7, Si=10, Mg=.3), "fcc", state="320 C" + (", then equal-channel pressing" if "ECAP" in p.name else ""), other_phases="silicon")
    elif name == "film304":            # sputtered 304 can grow bcc: the film on glass gets no structure
        for p in F(r"."):
            g = "glass" in p.name; yield r(*two(p), CO, re.search(r"ST-(.*)_exp", p.name)[1], "304", dict(Fe=71, Cr=18.5, Ni=9, Mn=1.5), "" if g else "fcc", state="film on glass" if g else "steel", other_phases="ferrite possible")
    elif name == "cr_mo_si":
        for p in F(r"."):
            mo = int(re.search(r"_(\d+)Mo", p.name)[1]); yield r(*two(p), CU, f"Cr-{mo}Mo-3Si", "Cr-Mo-Si" if mo else "Cr-3Si", {k: v for k, v in dict(Cr=97 - mo, Mo=mo, Si=3).items() if v}, "bcc", "source", state="homogenised, powder", **at)
    elif name == "altinb_rcca":
        for p in F(r"."):
            a = p.stem.split("_")[-1].replace("NbZrTa", "NbTaZr"); yield r(*two(p), CU, a, a, {e: 20 for e in re.findall("[A-Z][a-z]?", a)}, "bcc", "source", state="sintered and homogenised", other_phases="Al3Zr5" if "Zr" in a else "alumina, Ti(C,N,O)" + (", Cr3Si type" if "Cr" in a else ""), **at)
    elif name == "cr_nb_ti_zr_grad":
        for n, (x, y) in zip([f"gradient {g}, {s}" for g in (2, 4) for s in ("single phase", "bottom", "middle", "top")], H.beside(pd.read_csv(F(r"\.csv$")[0], header=None, skiprows=3))):
            one = "single" in n; yield r(x, y, MO, n, "Cr-Nb-Ti-Zr", {}, "bcc" if one else "", "source", state="printed as a gradient, annealed", other_phases="" if one else "cubic Laves phase Cr2Zr")
    elif name == "ti_near_alpha":
        for p in F(r"."):
            b = "6242" in p.name; yield r(*two(p), CU, "Ti-6242S" if b else "Timetal 834", "Ti-6Al-2Sn-4Zr-2Mo" if b else "Timetal 834", dict(Ti=85.9, Al=6, Sn=2, Zr=4, Mo=2, Si=.1) if b else dict(Ti=85.8, Al=5.8, Sn=4, Zr=3.5, Nb=.7, Mo=.5, Si=.35), "hcp", state="before oxidation", other_phases="beta titanium (bcc)")
    elif name == "fe_la_b":            # the fourth file repeats the third. Which file has which amount of lanthanum isn't said
        for p in F(r"[123]\.(?i:xy)$"):
            yield r(*two(p), CU, p.stem, "Fe-La-B-Si-Nb metallic glass", {}, state="amorphous ribbon", other_phases="amorphous, says the source")
    elif name == "kit_noble":
        A = dict(zip(range(236, 244), (0, 2.5, 5, 15, 10, 7.5, 20, 25)))
        for p in F(r"\.xy$"):
            n = int(p.stem[-3:]); c = dict(Au=A[n], Ni=25 - A[n], Pt=25) if n < 244 else dict(Au=25, Ni=5 * (n - 248), Pt=25 - 5 * (n - 248)); c |= dict(Cu=25, Pd=25)
            yield r(*two(p), MO, str(n), "Au-Cu-Ni-Pd-Pt", {k: v for k, v in c.items() if v}, "fcc", "source", state="single phase", **at)
    elif name == "kit_mo_cr":
        for p in F(r"."):
            n = p.stem.split("_", 3)[-1] if "FigS" not in p.stem else p.stem.split("FigS")[1].split("_", 1)[1]; si = n.startswith("MSC"); ox = "100h" in n
            yield r(*two(p), CU, n, "Cr-Mo-Si" if si else "Cr-Mo", dict(Cr=60.9, Mo=36.1, Si=3) if si else dict(Cr=62.8, Mo=37.2), "" if ox else "bcc", state="oxidised" if ox else "homogenised" if n.startswith("MSC-H") else "as cast", surface=ox, other_phases="chromium oxide" if ox else "", **at)


def xps(raw):
    """X-ray photoelectron scans of Ti-Nb-Ta-Sn and of Zr-Gd, whose surfaces are oxides. Charge isn't corrected: carbon of Zr-Gd sits near 283 eV, about 1.5 to 2 eV low."""
    for p in sorted((raw / "metals_zr_gd").glob("*.vms")):
        gd = 0 if p.stem == "Zr" else int(p.stem[0])
        for n, x, y in vamas(p):
            yield "zr_gd", "Zr-Gd" if gd else "Zr", f"Zr {gd} Gd", "Survey" if n == "wide" else re.sub(r"\s+", " ", n), x, y, "as supplied"
    for p in sorted((raw / "metals_tinbtasn").rglob("*.vms")):
        for i, (n, x, y) in enumerate(vamas(p)):
            if len(y) > 20 and np.ptp(y) > 0:
                yield "tinbtasn", "Ti-Nb-Ta-Sn", p.stem.split("TiNbTaSn ")[-1], f"{'Survey' if np.ptp(x) > 300 else f'{x.min():.0f}-{x.max():.0f} eV'} {i + 1}", x, y, "after a salt solution with fluoride" if "PS" in p.name else "as made"


def get(u):
    for wait in (2, 6, 15, None):      # the Cambridge server drops connections at times
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "python"}), timeout=120)
        except OSError:
            if wait is None:
                raise
            time.sleep(wait)


def fetch(raw, only=()):
    """Only the diffraction files, also out of archives. Every folder gets a _record.json with title, licence and authors."""
    from agents.metals import Remote
    for name, (where, rec, _, want) in THIRD.items():
        d = raw / f"metals_{name}"; j = d / "_record.json"
        if (only and name not in only) or j.exists() or where in ("mendeley", "scidb"):
            continue
        put = lambda n, b: (d.mkdir(parents=True, exist_ok=True), (d / re.sub(r"[^\w.+,()\- ]", "_", n)[-180:]).write_bytes(b))      # folders become part of the file name, which the reader uses
        if where == "karlsruhe":
            q = get(f"https://radar.kit.edu/radar-backend/archives/{rec}/versions/1/content"); L = []; md = ""
            with tarfile.open(fileobj=q, mode="r|") as t:
                for m in t:
                    b = t.extractfile(m).read() if m.isfile() and m.size < 2e8 and (re.search(want + r"|\.zip$|desc_md", m.name)) else b""
                    if m.name.endswith(".zip"):
                        with zipfile.ZipFile(io.BytesIO(b)) as z:
                            [put(n, z.read(n)) for n in z.namelist() if re.search(want, n)]
                    elif "desc_md" in m.name:
                        md = b.decode()
                    elif b:
                        put(m.name.split("/")[-1], b)
            who = re.findall(r"creatorName>([^<]+)<", md); meta = dict(title=re.search(r"title>([^<]+)<", md)[1], license=dict(id="cc-by-sa-4.0"), creators=[dict(name=w, affiliation="Karlsruhe Institute of Technology") for w in who])
        else:
            if where == "cambridge":
                it = json.loads(get(f"{CAMBRIDGE}/core/items/{rec or ITEM[name]}").read()); g = lambda k: [v["value"] for v in it["metadata"].get(k, [])]; files = []
                for b in json.loads(get(it["_links"]["bundles"]["href"]).read())["_embedded"]["bundles"]:
                    if b["name"] == "ORIGINAL":
                        files = [(f["name"], f["sizeBytes"], f["_links"]["content"]["href"]) for f in json.loads(get(b["_links"]["bitstreams"]["href"] + "?size=100").read())["_embedded"]["bitstreams"]]
                meta = dict(title=g("dc.title")[0], license=dict(id=(g("dc.rights") or ["cc-by-4.0"])[0]), creators=[dict(name=a, affiliation="University of Cambridge") for a in g("dc.contributor.author")])
            elif where == "zenodo":
                q = json.loads(get(f"https://zenodo.org/api/records/{rec}").read()); meta = q["metadata"]; files = [(f["key"], f["size"], f["links"]["self"]) for f in q["files"]]
            else:
                q = json.loads(get(f"https://api.figshare.com/v2/articles/{rec}").read()); meta = dict(title=q["title"], license=dict(id=((q.get("license") or {}).get("name") or "cc-by-4.0").lower().replace(" ", "-")), creators=[dict(name=a["full_name"]) for a in q["authors"]])
                files = [(f["name"], f["size"], f["download_url"]) for f in q["files"]]
            for n, size, u in files:
                if n.lower().endswith(".zip"):
                    with zipfile.ZipFile(io.BufferedReader(Remote(u, size), 1 << 18)) as z:
                        for m in z.namelist():
                            if re.search(want, m) and "__MACOSX" not in m and (name != "niti_nb" or any(f"{run}_" in m and int(re.search(r"_(\d+)\.xy$", m)[1]) in T for run, (_, T) in NITI.items())):
                                put(m, z.read(m))
                elif re.search(want, n):
                    put(n, get(u).read())
        d.mkdir(parents=True, exist_ok=True); j.write_text(json.dumps(dict(metadata={k: meta[k] for k in ("title", "license", "creators")}))); print(name, flush=True)


if __name__ == "__main__":
    from agents.metals import RAW
    fetch(RAW, sys.argv[1:])
