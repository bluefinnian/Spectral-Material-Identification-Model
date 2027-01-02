"""Fourth search for measured metal patterns, 1 January 2027: phases the free-cell fit didn't know. Omega and orthorhombic martensite in titanium, sigma, Laves and ordered B2 compounds, delta and gamma double prime in nickel alloys.

The labels were written from the deposits' own words, and from their papers where a comment says so, before the identifier saw a pattern.
Of the long heating, cooling and loading series only a few frames are taken: hundreds of frames of one piece are one sample.

Some sets don't state the wavelength. For ti_nb_cool, ti24nb_cycle, ti24nb_quench (.dat), ti26nb_aged and ti18nb_omega one value per measuring session puts the first line of beta titanium
on the published cell of Ti-Nb, 3.285 A. For ni_co_al_ti_cr (neutrons) and ni_dual it puts the first line of nickel on 3.59 A; the paper of ni_dual states 79.98 keV (0.1550 A), which its angles don't fit.
So these patterns can test which phases are found, not how well a cell is measured.

The frames of ti18nb_omega sit in archives inside an archive, and the patterns of tife_mn in a .rar: those two were unpacked by hand (first and last frame of every test; the files named *_FP.dat).
Left out after a look: cobalt-iron films on silicon (Zenodo 11633733), where the silicon and nitride lines cover the metal.
Fetched and read in by agents/metals.py, like the sets of agents/metals_third.py.
"""
import io
import re

import pandas as pd

# name: (archive, record, what it is, files wanted)
PHASES = {
    "crmnfeconi_sigma": ("cambridge", "1fe90365-2a5d-4371-9778-bed1c159b22c", "High-entropy alloys CrMnFeCoNix with sigma phase", r"XRD/(Raw Data/.*\.xy|Fits/.*homogenised_fit\.txt)$"),
    "ti_nb_cool": ("cambridge", "10a44418-054b-4d8d-ad48-97308bfc14e4", "Ti-Nb alloys heated to 350 C and cooled to -196 C, synchrotron",
                   r"24Nb ST/.*_00(001|163|326|444)\.chi$|Ti24Nb CR/(4303|4454|4608|4714)\.chi$|Ti26Nb CR/(7496|7663|7814|7920)\.chi$|Ti28Nb CR/(10899|11051|11211|11314)\.chi$"),
    "ti24nb_cycle": ("cambridge", "2b5c9172-e749-4daa-b4fb-7bd42d848dac", "Ti-24Nb, rolled and solution treated, heated and cooled, synchrotron", r"_69685_FR_00(001|438)\.chi$|_69680_FR_00(001|456)\.chi$"),
    "ti24nb_quench": ("cambridge", "8f51202f-6bfa-4fef-98db-847124b29c96", "Ti-24Nb quenched at two rates", r"XRD/Ti24Nb.*\.txt$|497190-mythen_summed\.dat$|496954-mythen_summed\.dat$"),
    "ti26nb_aged": ("cambridge", "ed396497-43b8-4eb3-bdcd-543ffb869c76", "Ti-26Nb, rolled or solution treated, before and after ageing, synchrotron", r"^Ti26Nb(CR|SHT)_(Aged|Initial)\.xy$"),
    "ti18nb_omega": ("cambridge", "c9e058a2-56d7-45f0-81df-25bda87cd2f9", "Ti-18Nb with athermal omega, pulled, heated and cooled, synchrotron", r"^ti18nb_.*\.xy$"),
    "ti2448_quench": ("cambridge", "41f37d0c-93a8-42bb-93a1-0eeb727471bd", "Ti-24Nb-4Zr-8Sn cooled at three rates", r"^XRD_(FWQ|SWQ|AC)\.txt$"),
    "ti2448_stress": ("cambridge", "153ff06a-88f9-4199-ace4-584c46bdb121", "Ti-24Nb-4Zr-8Sn cooled at three rates, second study", r"^XRD_(FWQ|SWQ|AC)\.csv$"),
    "ti_fe_al_b2": ("cambridge", "c57d53b7-592d-492f-aa87-b31da18ab5cc", "Ti-Fe-Al alloy with ordered B2 precipitates", r"XRD\.xy$"),
    "cr_ta_si_ge": ("cambridge", "3d615afc-66d3-46ac-9a13-e8cee438b4ee", "Cr-Ta-Si alloys built on a Laves phase, without and with germanium", r"XRD/(Base|8Ge)_.*\.txt$"),
    "rsa_aged": ("cambridge", "5e06d0e0-368f-4b6a-9b27-9a25b1af2608", "Refractory superalloy AlMo0.5NbTa0.5TiZr, held hot", r"XRD.*\.(xy|txt)$"),
    "rsa_cast": ("cambridge", "6fa4062d-a897-4c01-a133-412eb0e01580", "Two refractory superalloys as received", r"_?XRD\.xy$"),
    "ti_ta_nb_zr": ("cambridge", "bafa08ed-692a-4b85-9520-678ea935dac2", "Ti-Ta-Nb-Zr alloys, niobium for tantalum, held hot", r"Fig(2|5andS4|S2|S3|S5)/\d+Nb\.xy$"),
    "ti_nb_zr": ("cambridge", "e71414d2-b323-422c-90a3-e94cb5d365f3", "Ti-Nb-Zr alloys, held hot", r"_exported\.xy$"),
    "ni_co_al_ti_cr": ("cambridge", "7925405b-6b80-4016-b2d2-ba54f0cf168b", "Nickel-cobalt alloys with aluminium, titanium and chromium, neutron diffraction", r"_NeutronData\.xy$"),
    "ni_dual": ("cambridge", "75887285-16d7-4312-b184-2a72fb3c8551", "Nickel superalloy with gamma prime and gamma double prime, synchrotron", r"Fig2/2_\d+C\.chi$"),
    "ni_delta": ("cambridge", "faf4f27b-b768-481b-a37a-7cf8cb2c0cfc", "New nickel superalloy, aged until delta phase forms, synchrotron", r"_sXRD\.xy$"),
    "ni_alnb_oxid": ("cambridge", "2ba27f6c-8c52-4b6a-b2fe-8131a806272a", "Four nickel superalloys with different Al to Nb ratios, oxidised", r"Oxidation_XRD\.txt$"),
    "ni_nbtati_oxid": ("cambridge", "54dabeea-836d-4752-be7f-1d68d43b8568", "Nickel superalloys with more niobium, tantalum or titanium, oxidised", r"XRD_Data/.*\.xy$"),
    "co101_cast": ("cambridge", "856a394e-58ae-43ed-bdd6-d403a0a91f62", "Cobalt superalloy Co-101, as cast", r"^F2.*\.xy$"),
    "ti_nb_o": ("zenodo", "19087995", "Ti-Nb-O alloys quenched to orthorhombic martensite", r"integrated_1D/.*\.csv$|samples\.csv$"),
    "rsa_heated": ("cambridge", "7f18abe4-1d42-4c0f-bd8a-144ff6157501", "Refractory superalloy AlMo0.5NbTa0.5TiZr, heated and cooled, synchrotron", r"^(?!__MACOSX).*SXRD/azint_DS_Oleg_0001_scan0(001|124|245)_pilatus\.xye$"),
    "ti_ta_v_w": ("zenodo", "15730663", "Ta-Ti-V-W alloys for fusion, homogenised or held hot, two tubes", r"^(?!.*[Bb]akelite).*_exported\.xy$"),
    "tife_mn": ("zenodo", "4299001", "Ti-Fe-Mn hydrogen storage alloys built on ordered TiFe", r"_FP\.dat$"),
    # downloaded by hand from Mendeley Data on 2 January 2027, for corpus version 9
    "erboco": ("mendeley", "8szt2kt6mb.1", "Ten cobalt-nickel superalloy matrix alloys, 1000 h at 800 C, with D019 chi or C14 Laves phase", ""),
    "crconi_wrought": ("mendeley", "kxzm28vmh2.1", "Wrought CrCoNi-based superalloy with sigma phase", ""),
    "ss316l_gradient": ("mendeley", "phhwn9x64k.1", "Printed 316L with a gradient structure", ""),
    "al_mn_cu": ("mendeley", "n9c26ctsmh.1", "Al-Mn-Cu alloy with quasicrystals, as cast and aged, synchrotron", ""),
    "cermet_tools": ("mendeley", "xg2rngb8xn.1", "Four titanium carbonitride cutting tools", ""),
    "zr_hana4": ("mendeley", "c3mhth8s78.1", "HANA-4 zirconium alloy with hydrogen", ""),
    "rsa_kit": ("mendeley", "d742ccty5f.3", "Refractory superalloy AlMo0.5NbTa0.5TiZr, as cast and annealed, Karlsruhe", ""),
}


def rows(name, d, F, r, H):
    two, CU, parse = H.two, H.CU, H.parse
    at = dict(comp_unit="at %"); every = F; F = lambda rx: [p for p in every(rx) if p.name != "_record.json"]
    if name == "crmnfeconi_sigma":     # the source's own fits name the phases: fcc and sigma, and M23C6 in the alloy with the most nickel
        for p in F(r"\.(xy|txt)$"):
            fit = p.suffix == ".txt"; ni = float((re.search(r"CoNi([\d.]+)_", p.name) or [0, 0])[1]); t = re.search(r"_(\d+)deg", p.name); x, y = two(p)
            have = open(p).readlines()[1] if fit else ""
            if fit:
                y = y ** 2             # the files hold the square root of the counts
            also = ("sigma" if "Sigma" in have else "") if fit else "sigma" if ni < 1.5 else "M23C6"
            yield r(x, y, CU, f"Ni{ni:g}, " + ("homogenised" if fit else f"{t[1]} C 1000 h"), f"CrMnFeCoNi{ni:g}" if ni else "CrMnFeCo", {k: v for k, v in dict(Cr=1, Mn=1, Fe=1, Co=1, Ni=ni).items() if v}, "fcc", "source", comp_unit="at ratio",
                    state="homogenised" if fit else f"held at {t[1]} C", other_phases=also)
    elif name in ("ti_nb_cool", "ti24nb_cycle"):
        # first frame, hottest, back at room temperature, coldest. The source reports orthorhombic martensite and omega on cooling, without saying in the deposit which frame holds which
        T = {"00001": "start, 30 C", "4303": "start, 30 C", "7496": "start, 30 C", "10899": "start, 30 C", "00163": "350 C", "4454": "350 C", "7663": "350 C", "11051": "350 C", "00326": "cooled to 25 C", "4608": "cooled to 25 C", "7814": "cooled to 25 C",
             "11211": "cooled to 25 C", "00444": "-196 C", "4714": "-196 C", "7920": "-196 C", "11314": "-196 C", "00438": "-196 C", "00456": "-196 C"}
        for p in F(r"\.chi$"):
            k = re.search(r"(\d+)\.chi$", p.name)[1]; t = T[k]; q = re.search(r"(\d\d)Nb (ST|CR)", p.name.replace("_", " "))
            nb, way = (int(q[1]), q[2]) if q else (24, "CR" if "69685" in p.name else "ST"); hot = t == "350 C"
            yield r(*two(p), .1578 if name == "ti_nb_cool" and way == "CR" else .1553, f"Ti-{nb}Nb {'cold-rolled' if way == 'CR' else 'solution treated'}, {t}", f"Ti-{nb}Nb", dict(Ti=100 - nb, Nb=nb), "bcc" if hot else "", "source", probe="X-ray", state=t,
                    other_phases="" if hot else "orthorhombic martensite and omega possible", **at)
    elif name == "ti24nb_quench":      # from the abstract: only the fast quench gives orthorhombic martensite, the slower one gives beta with omega
        for p in F(r"\.txt$"):
            fast = "FWQ" in p.name; yield r(*two(p), CU, p.stem.split("Ti24Nb")[-1], "Ti-24Nb", dict(Ti=76, Nb=24), "" if fast or "After" in p.name else "bcc", "source", state="quenched fast" if fast else "quenched slowly" + (", then pulled" if "After" in p.name else ""),
                                            other_phases="orthorhombic martensite" if fast else "orthorhombic martensite after loading" if "After" in p.name else "omega", **at)
        for p in F(r"\.dat$"):
            cold = "496954" in p.name
            yield r(*two(p), .8265, "powder line, " + ("105 K" if cold else "295 K"), "Ti-24Nb", dict(Ti=76, Nb=24), "", state="at 105 K" if cold else "at 295 K after heating to 401 K", other_phases="orthorhombic martensite and omega possible", **at)
    elif name == "ti26nb_aged":
        for p in F(r"\.xy$"):
            aged = "Aged" in p.name; way = "cold-rolled" if "CR" in p.name else "solution treated"
            yield r(*two(p), .1554 if "CR_Initial" in p.name else .1362 if "SHT_Aged" in p.name else .1537, f"{way}, {'aged' if aged else 'before ageing'}", "Ti-26Nb", dict(Ti=74, Nb=26), "bcc", "source", state=way + (", aged" if aged else ""), other_phases="alpha titanium or omega possible" if aged else "orthorhombic martensite possible", **at)
    elif name == "ti18nb_omega":
        for p in F(r"\.xy$"):
            yield r(*two(p), .1585 if "minus" in p.name else .1571, p.stem[7:].replace("_", " "), "Ti-18Nb", dict(Ti=82, Nb=18), "", state=p.stem[7:].replace("_", " "), other_phases="omega, orthorhombic martensite once loaded", **at)
    elif name in ("ti2448_quench", "ti2448_stress"):
        for p in F(r"^XRD_"):
            k = re.search(r"_(FWQ|SWQ|AC)", p.name)[1]; yield r(*two(p), CU, k, "Ti-24Nb-4Zr-8Sn", dict(Ti=64, Nb=24, Zr=4, Sn=8), "bcc", state=dict(FWQ="quenched fast", SWQ="quenched slowly", AC="cooled in air")[k], other_phases="orthorhombic martensite or omega possible")
    elif name == "ti_fe_al_b2":        # the file's header calls the alloy 20Fe; the aluminium isn't given in the deposit
        for p in F(r"\.xy$"):
            cast = "AsCast" in p.name; yield r(*two(p), CU, "as cast" if cast else "heat treated", "Ti-Fe-Al", {}, "bcc", "source", state="as cast" if cast else "heat treated", other_phases="ordered TiFe (B2)")
    elif name == "cr_ta_si_ge":
        for p in F(r"\.txt$"):
            g = "8Ge" in p.name; yield r(*two(p), CU, "8 % germanium" if g else "base alloy", "Cr-Ta-Si-Ge" if g else "Cr-Ta-Si", {}, "", state="1250 C 100 h", other_phases="Cr2Ta Laves phase")
    elif name == "rsa_aged":
        for p in F(r"XRD"):
            t = re.search(r"XRD_(\d+)C(?:_(\d+)h)?", p.name); yield r(*two(p), CU, f"{t[1]} C" + (f" {t[2]} h" if t[2] else "") if t else "solution treated", "AlMo0.5NbTa0.5TiZr", parse("AlMo0.5NbTa0.5TiZr"), "bcc", "source", comp_unit="at ratio",
                                                                 state=f"held at {t[1]} C" if t else "solution treated", other_phases="ordered B2; Al-Zr compound after holding" if t else "ordered B2")
    elif name == "rsa_cast":
        for p in F(r"XRD"):
            a = "AlMo0.5NbTa0.5TiZr" if "Mo0.5" in p.name else "AlNbTa0.5TiZr"; yield r(*two(p), CU, a, a, parse(a), "bcc", "source", comp_unit="at ratio", state="as received", other_phases="ordered B2, Al-Zr compound possible")
    elif name == "ti_ta_nb_zr":        # the files' own headers name alloy, temperature and hours. Ta, Nb and Zr: 0Nb is 35 Ta and 30 Zr, 35Nb has no Ta
        H_ = {"Fig2": "1200 C", "FigS2": "1000 C", "FigS3": "", "FigS5": "", "Fig5andS4": "700 C"}
        for p in F(r"\.xy$"):
            fig = re.search(r"Fig(?:2|5andS4|S2|S3|S5)(?=_)", p.name)[0]; nb = int(re.search(r"_(\d+)Nb", p.name)[1]); i = re.search(r'Id: "([^"]*)"', p.read_text("latin1")[:200]); tag = i[1] if i else ""
            yield r(*two(p), CU, f"{nb} Nb, {fig}, {tag}", "Ti-Ta-Nb-Zr" if 0 < nb < 35 else "Ti-Nb-Zr" if nb else "Ti-Ta-Zr", {k: v for k, v in dict(Ti=35, Ta=35 - nb, Nb=nb, Zr=30).items() if v}, "bcc", "source", state=("held at " + H_[fig]) if H_[fig] else "held hot", other_phases="a second bcc phase possible", **at)
    elif name == "ti_nb_zr":           # names: niobium to zirconium balance, then ST or temperature and hours. The deposit doesn't spell the code out, so no composition
        for p in F(r"\.xy$"):
            q = re.search(r"TNZ_(\d{4})_(ST|\d+)_", p.name); t = {"701000": "700 C 1000 h", "901000": "900 C 1000 h", "101000": "1000 C 1000 h", "ST": "solution treated"}.get(q[2], q[2])
            yield r(*two(p), CU, f"{q[1]}, {t}", "Ti-Nb-Zr", {}, "bcc", "source", state=t, other_phases="" if t == "solution treated" else "a second bcc phase possible")
    elif name == "ni_co_al_ti_cr":     # the alloys' amounts are only in the paper
        for p in F(r"\.xy$"):
            yield r(*two(p), 1.337, re.search(r"(\d{3}[abc])_Neutron", p.name)[1], "Ni-Co-Al-Ti-Cr", {}, "fcc", "source", probe="neutron", other_phases="ordered Ni3Al (same lattice)")
    elif name == "ni_dual":            # paper: measured Ni 75.16, Cr 14.62, Al 4.16, Nb 6.06 at %
        for p in F(r"\.chi$"):
            t = int(re.search(r"2_(\d+)C", p.name)[1]); yield r(*two(p), .1434, f"{t} C 1000 h", "nickel superalloy Ni-15Cr-4Al-6Nb", dict(Ni=75.2, Cr=14.6, Al=4.2, Nb=6.1), "fcc", "source", composition_basis="measured", state=f"held at {t} C",
                                                                other_phases={600: "ordered Ni3Al (same lattice)", 700: "ordered Ni3Al, Ni3Nb (tetragonal)", 800: "ordered Ni3Al, Ni3Nb (orthorhombic delta)"}[t], **at)
    elif name == "ni_delta":           # paper: 0.1557 and 0.1543 A for two runs, delta in every aged sample
        for p in F(r"_sXRD\.xy$"):
            q = re.search(r"(\d+)C_(\d+)hr", p.name); yield r(*two(p), .1543 if q else .1557, f"{q[1]} C {q[2]} h" if q else "as pressed", "new nickel superalloy, Al to Nb series", {}, "fcc", "source", state=f"held at {q[1]} C" if q else "hot pressed",
                                                         other_phases="ordered Ni3Al" + (", Ni3Nb (orthorhombic delta)" if q else ", carbides"))
    elif name == "ni_alnb_oxid":
        for p in F(r"\.txt$"):
            q = re.search(r"Alloy(\d)_(\d+)C", p.name); yield r(*two(p), CU, f"alloy {q[1]}, {q[2]} C 1000 h in air", "nickel superalloy, Al to Nb series", {}, "fcc", state=f"oxidised at {q[2]} C", surface=True, other_phases="oxides")
    elif name == "ni_nbtati_oxid":
        for p in F(r"\.xy$"):
            a = re.search(r"(Nb|Ta|Ti)\d", p.name)[0]; yield r(*two(p), CU, a, "nickel superalloy, Nb, Ta and Ti series", {}, "fcc", state="oxidised", surface=True, other_phases="oxides")
    elif name == "co101_cast":
        yield r(*two(F(r"\.xy$")[0]), CU, "as cast", "cobalt superalloy Co-101", {}, "fcc", "source", state="as cast", other_phases="carbides M7C3 and M23C6")
    elif name == "ti_nb_o":            # only six alloys are martensite without beta or omega (the deposit's README), the two with 24 and 28 % niobium are beta only. Measured oxygen
        s = pd.read_csv(io.StringIO(F(r"samples\.csv$")[0].read_text("utf-8-sig")), skiprows=1, usecols=range(13)).set_index("sample_id")
        for p in F(r"1D.*\.csv$"):
            k = re.search(r"Ti\d+Nb\dO", p.name)[0]; q = s.loc[k]; o = float(q.O_measured_at_pct); nb = int(q.Nb_at_pct); beta = nb >= 24
            yield r(*two(p), .7093, k, f"Ti-{nb}Nb" + (f"-{k[-2]}O" if k[-2] != "0" else ""), dict(Ti=round(100 - nb - o, 2), Nb=nb, O=o), "bcc" if beta else "", "source", composition_basis="measured", state="homogenised and quenched", other_phases="" if beta else "orthorhombic martensite" if k in ("Ti20Nb0O", "Ti12Nb0O", "Ti12Nb1O", "Ti12Nb2O", "Ti12Nb3O", "Ti16Nb1O") else "orthorhombic martensite, beta or omega", **at)
    elif name == "rsa_heated":         # no wavelength given: the first bcc line at room temperature is put on 3.27 A, the cell of this alloy in rsa_aged
        for p in F(r"\.xye$"):
            k = re.search(r"scan0(\d+)", p.name)[1]; t = {"001": "start, 20 C", "124": "hottest part of the run", "245": "cooled again"}[k]; x, y = two(p)
            yield r(x[x > 1], y[x > 1], .1096, t, "AlMo0.5NbTa0.5TiZr", parse("AlMo0.5NbTa0.5TiZr"), "bcc", "source", comp_unit="at ratio", state=t, other_phases="ordered B2; Al-Zr compound possible")
    elif name == "ti_ta_v_w":          # patterns that include the mounting resin are left out
        for p in F(r"\.xy$"):
            q = re.search(r"Ta25V25Ti(\d\d)W(\d\d)", p.name); t = re.search(r"(\d+)C_exported|1000h (\d+)C", p.name); t = (t[1] or t[2]) if t else None; t = "1100" if "1100h 1000C" in p.name else t       # one name swaps hours and degrees
            co = "CoKalpha" in p.name; n = "held at " + t + " C 1000 h" if t else "homogenised"
            yield r(*two(p), 1.7902 if co else CU, f"{q[0]}, {n}, {'Co' if co else 'Cu'} tube" + (", " + re.search(r"\d+-\d+ ", p.name)[0].strip() + " degrees" if not co else "") + (", repeat" if " 2_" in p.name else ""), q[0], dict(Ta=25, V=25, Ti=int(q[1]), W=int(q[2])), "bcc", state=n, other_phases="a second bcc phase possible" if t else "", **at)
    elif name == "tife_mn":            # the phases are those of the source's own fits
        also = {"02": "bcc titanium, Ti4Fe2O", "03": "TiFe2 Laves phase", "05": "bcc titanium, Ti4Fe2O", "06": "bcc titanium, Ti4Fe2O", "07": "bcc titanium, Ti4Fe2O", "09": "bcc titanium, Ti4Fe2O"}
        for p in F(r"_FP\.dat$"):
            n = re.search(r"s0(\d)", p.name)[1]; a = re.search(r"TiFe(\d*)(?:Mn(\d+))?_FP", p.name); fe, mn = float(a[1] or 100) / 100, float(a[2] or 0) / 100; y = [float(v) for v in p.read_text().split()[3:]]
            x = [20 + .02 * i for i in range(len(y))]; c = f"TiFe{fe:g}" + (f"Mn{mn:g}" if mn else ""); yield r(x, y, CU, c, c, {k: v for k, v in dict(Ti=1, Fe=fe, Mn=mn).items() if v}, "bcc", "source", comp_unit="at ratio", state="annealed powder", other_phases="; ".join(filter(None, ["ordered TiFe (B2), the matrix", also.get("0" + n, "")])))
    elif name == "erboco":             # graphite lines near 26.4, 54.5 and 77.5 degrees are the mount; sheet A carries another alloy's file name. The tube isn't stated, copper fits. The deposit doesn't say which alloy holds which phase
        for p in F(r"\.dat$"):
            k = p.stem.split("_", 2)[2].replace("star", "*"); yield r(*two(p), CU, f"gamma-({k})", "cobalt-nickel superalloy matrix", {}, "fcc", "source", state="1000 h at 800 C", other_phases="D019 chi (Co3W type) or C14 Laves phase; graphite of the mount" + ("; identity doubtful" if k == "Co" else ""))
    elif name == "crconi_wrought":
        yield r(*two(F(r"\.dat$")[0]), CU, "superalloy with sigma", "wrought CrCoNi-based superalloy", {}, "fcc", "source", other_phases="sigma, ordered Ni3Al (same lattice); graphite of the mount")
    elif name == "ss316l_gradient":    # the file's columns have no names
        for p in F(r"\.dat$"):
            one = "column 0" in p.name; yield r(*two(p), CU, "first pattern" if one else "second pattern", "316L", dict(Fe=67, Cr=17, Ni=12, Mo=2.5), "fcc", state="printed", other_phases="bcc martensite (read from the pattern)" if one else "")
    elif name == "al_mn_cu":           # the file writes the wavelength as nm
        for p in F(r"\.dat$"):
            hot = "400deg" in p.name; yield r(*two(p), .999996, "1 h at 400 C" if hot else "as cast", "Al-Mn-Cu-Be-Sc-Zr", dict(Al=93.1, Mn=3.17, Cu=3.08, Be=.35, Sc=.21, Zr=.14), "fcc", "source", composition_basis="measured", state="aged 1 h at 400 C" if hot else "as cast", other_phases="icosahedral quasicrystal; Al3(Sc,Zr)")
    elif name == "cermet_tools":       # not a metal: the carbonitride has the lines of fcc
        for p in F(r"\.dat$"):
            yield r(*two(p), 1.7902, p.name[:4], "Ti(C,N) cermet", {}, "", state="sintered tool", other_phases="titanium carbonitride, secondary carbides, metal binder")
    elif name == "zr_hana4":
        for p in F(r"\.dat$"):
            yield r(*two(p), CU, p.name.replace(".ras.dat", ""), "HANA-4", {}, "hcp", state="hydrogen added", other_phases="zirconium hydride")
    elif name == "rsa_kit":
        for p in F(r"\.dat$"):
            hot = "annealed" in p.name; yield r(*two(p), 1.7902, "annealed" if hot else "as cast", "AlMo0.5NbTa0.5TiZr", parse("AlMo0.5NbTa0.5TiZr"), "bcc", "source", comp_unit="at ratio", state="1400 C 24 h" if hot else "as cast", other_phases="ordered B2, Al-Zr compound possible")
