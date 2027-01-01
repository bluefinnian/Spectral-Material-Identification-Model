"""Score the alloy route on measured patterns. The settings of ident/alloy.py were chosen on DEV only; every other source was looked at once, afterwards.

usage: python -m ident.metal_report [source ...]      with sources named, only those are scored and the other rows stay as they are
writes results/metals_xrd.csv (one row per pattern, no spectra) and results/metals_summary.json
"""
import json, os, re, sys, time
os.environ.setdefault("OMP_NUM_THREADS", "1")
from multiprocessing import Pool

import numpy as np, pandas as pd

from agents.harvest import ROOT
from agents.metals import FIGSHARE, MORE
from agents.metals_third import THIRD

from . import alloy, phase

DEV = ["in718_powder", "ss316l_oxid", "ti64_cu", "al_cu_mn", "ta_ti_v_w", "m300_aged"]
LATER = ["aa2024_chips", "b319_ce", "alcocrfeni_mo", "niti_etched", "cofeni_coating", "cu_mg", "ag_ti", "pd_os", "cu_porous", "high_mn_steel", "niti_hvaf", "bainitic_steel", "cocrfemnni_coating"]      # came in after the card was written; scored once, with nothing changed
FOURTH_ = [k for k, v in THIRD.items() if v[0] == "mendeley"]      # downloaded by Finn on 30 December, treated the same way
FIFTH_ = ["zr_gd"]      # arrived for corpus version 8, treated the same way
THIRD_ = [k for k in THIRD if k not in FOURTH_ + FIFTH_]                   # the third search, 30 December: labels written first, scored once, with nothing changed
SECOND = list(MORE | FIGSHARE)           # the second search, scored once, with nothing changed
ELEMENTS = {"sn_ag_ht": "Sn Ag", "cu_al_be_gd": "Cu Al Be", "nab_coating": "Cu Al Ni Fe", "co_ta": "Co Cr W Ni Ta", "co_csi": "Co Cr W Ni Si", "co_carbide": "Co Cr W O", "ni_tcp": "Ni Cr Co Mo W", "ni_alnb": "Ni Cr Co Al Nb", "cmsx4_couple": "Ni Ta Al Co W Cr", "nickel superalloy for repair": "Ni Cr Fe Nb", "ti_co_beta": "Ti Co", "tinbtasn": "Ti Nb Ta Sn", "cr_nb_ti_zr_grad": "Cr Nb Ti Zr", "fe_la_b": "Fe La B Si Nb",
            "w_hea": "Al Fe Co Cr Ni W", "femnsicu": "Fe Mn Si Cu", "martensitic_powder": "Fe Cr", "al_mo_nb_ti_zr": "Al Mo Nb Ti Zr", "cr_nb_ti_zr": "Cr Nb Ti Zr", "cr_nb_ti_zr_2": "Cr Nb Ti Zr", "bainitic_steel": "Fe C", "CoCrFeMnNi coating on copper": "Co Cr Fe Mn Ni Cu", "CoCrFeMnNi coating on steel": "Co Cr Fe Mn Ni"}    # known, but not their amounts
TRUE_FAMILY = {  # what each alloy is, in the words of data/metal_families.csv
    "Zr": "zirconium or hafnium alloy", "Zr-Gd": "zirconium or hafnium alloy", "cobalt alloy ISO 5832-7": "cobalt alloy", "Mg-1Ca": "magnesium alloy", "nickel-aluminium bronze": "brass or bronze (alpha)", "Fe-3Si": "ferritic or martensitic steel",
    "Ti-Fe-Mo-Al": "titanium alloy (beta)", "Ti-24Nb": "titanium alloy (beta)", "Ti-24Nb-Zr": "titanium alloy (beta)", "Ti-Nb-Au": "titanium alloy (beta)", "Ti-24Nb-4Sn": "titanium alloy (beta)", "Ti-24Nb-8Sn": "titanium alloy (beta)", "Ti-24Nb-4Zr-8Sn": "titanium alloy (beta)", "Ti-Nb-Ta-Sn": "titanium alloy (beta)",
    "cobalt superalloy Co-101a": "cobalt alloy", "cobalt superalloy Co-101": "cobalt alloy", "Cu-15Ni-8Sn": "brass or bronze (alpha)", "Al0.5CoCrCuFeNi": "high-entropy or other mixed fcc alloy", "nickel superalloy, Al to Nb series": "nickel superalloy", "nickel superalloy for repair": "nickel superalloy",
    "NiTi-Nb": "nickel-titanium shape-memory alloy", "Cu-Ni-Al": "copper or lean copper alloy", "Mg-1.8Y-0.3Zr": "magnesium alloy", "Mg": "magnesium alloy", "304": "austenitic stainless or high-manganese steel", "Cr-3Si": "high-entropy or other mixed bcc alloy", "Cr-Mo-Si": "refractory metal or alloy", "Cr-Mo": "refractory metal or alloy",
    "AlTiNbMoV": "refractory metal or alloy", "AlTiNbTaZr": "refractory metal or alloy", "AlTiNbMoCr": "refractory metal or alloy", "Ti-6Al-2Sn-4Zr-2Mo": "titanium alloy (alpha)", "Au-Cu-Ni-Pd-Pt": "platinum-group alloy",
    "Inconel 718": "nickel superalloy", "316L": "austenitic stainless or high-manganese steel", "18Ni-300 maraging steel": "ferritic or martensitic steel", "maraging steel": "ferritic or martensitic steel",
    "low-carbon bainitic steel": "ferritic or martensitic steel", "CA-60 steel": "ferritic or martensitic steel", "FeCrAl with yttria": "ferritic or martensitic steel", "Ti grade 1": "titanium alloy (alpha)", "Ti grade 2": "titanium alloy (alpha)", "Ti-6Al-4V": "titanium alloy (alpha)",
    "Timetal 834": "titanium alloy (alpha)", "Ti-5553": "titanium alloy (beta)", "Al-5Cu-0.8Mn": "aluminium alloy", "AlSi10Mg": "aluminium alloy", "AA2024": "aluminium alloy", "Al-4.4Cu-1.6Li": "aluminium alloy", "Al-1Mg": "aluminium alloy", "304L": "austenitic stainless or high-manganese steel", "H13 tool steel": "ferritic or martensitic steel", "5140": "ferritic or martensitic steel", "TC6": "titanium alloy (alpha)", "Ti-15Mo": "titanium alloy (beta)", "zinc": "zinc alloy", "Zn-1Mg": "zinc alloy", "Zn-1Mg-1Si": "zinc alloy", "B319": "aluminium alloy", "copper powder": "copper or lean copper alloy", "Cu": "copper or lean copper alloy",
    "Ni": "nickel or nickel-copper", "Ag": "gold or silver alloy", "Au": "gold or silver alloy", "Pt": "platinum-group alloy", "Pd": "platinum-group alloy", "Rh": "platinum-group alloy", "Ru": "ruthenium or rhenium alloy", "Ti": "titanium alloy (alpha)",
    "super duplex stainless steel": "ferritic or martensitic steel", "NiTi": "nickel-titanium shape-memory alloy", "21Mn-1.5Si-4Al-Nb-Ti": "austenitic stainless or high-manganese steel", "23Mn-1.5Si-1Al-Nb-Ti": "austenitic stainless or high-manganese steel",
    "CoCrFeMnNi coating on copper": "high-entropy or other mixed fcc alloy", "CoCrFeMnNi coating on steel": "high-entropy or other mixed fcc alloy", "copper sheet": "copper or lean copper alloy", "nickel plating": "nickel or nickel-copper",
    "porous copper film": "copper or lean copper alloy"}
LIB = None


def one(q):
    r = alloy.identify(q["x"], q["y"], q["wavelength_A"], probe=q["probe"])
    comp = json.loads(q["composition"]); el = sorted(comp)
    if "Al3Zr" in q["other_phases"] and "ZrF4" in q["sample"]:
        el.append("Zr")                                            # added through the flux, says the deposit; EDS would show it
    if "nitr" in q["state"]:
        el.append("N")
    el = next((ELEMENTS[k].split() for k in (q["source_id"], q["alloy"]) if k in ELEMENTS), el)
    e = alloy.identify(q["x"], q["y"], q["wavelength_A"], elements=el, probe=q["probe"], library=LIB) if el else None
    m = r["phases"][0] if r["phases"] else {}; n = (e or {}).get("phases") or [{}]
    old = ""
    if q["probe"] == "X-ray" and LIB is not None and el and q["source_id"] != "noble_films":      # the route the tool had before: fixed library cells, copper wavelength
        t = np.radians(np.asarray(q["x"]) / 2); cu = 2 * np.degrees(np.arcsin(np.clip(np.sin(t) * 1.5418 / q["wavelength_A"], 0, 1)))
        o = phase.identify(cu, q["y"], LIB, el); old = o["answer"]
    return dict(answer=r["answer"], reason=r["reason"], structure=m.get("structure", ""), a=m.get("a"), c=m.get("c"), a_error=m.get("a_error"), shift=r.get("shift"), margin=r.get("margin"), explained=r.get("explained"), lines=m.get("lines"),
                families="; ".join(m.get("families", [])), answer_with_elements=(e or {}).get("answer", ""), families_with_elements="; ".join(n[0].get("families", [])), a_with_elements=n[0].get("a"),
                compounds="; ".join(c["formula"] for c in (e or {}).get("extras", {}).get("compounds", [])), shape_memory="; ".join(f for f, _ in (e or {}).get("shape_memory", [])), hints="; ".join(f"{h['structure']} {h['a']:.3f}" for h in r.get("hints", [])), old_route=old)


def main(only=()):
    global LIB
    d = pd.read_parquet(ROOT / "corpus/metals/xrd.parquet")
    d = d[(d.source_id != "noble_films") | (d.groupby("source_id").cumcount() % 10 == 0)]       # a tenth of the 1,026 film patterns: neighbours on one wafer are near copies
    d = d[d.source_id.isin(only)] if only else d
    LIB = phase.Library(); t = time.time()
    with Pool(os.cpu_count()) as p:
        r = p.map(one, d.to_dict("records"), chunksize=4)
    out = pd.concat([d[["source_id", "sample", "alloy", "base", "composition", "comp_unit", "matrix", "matrix_basis", "other_phases", "lattice_A", "state", "surface", "wavelength_A"]].reset_index(drop=True), pd.DataFrame(r)], axis=1)
    out.insert(0, "part", np.select([out.source_id.isin(DEV), out.source_id.isin(THIRD_), out.source_id.isin(FOURTH_), out.source_id.isin(FIFTH_), out.source_id.isin(LATER), out.source_id.isin(SECOND)], ["tuning", "held out, third search", "held out, downloads of 30 December", "held out, for version 8", "held out, later", "held out, second search"], "held out")); out["true_family"] = out.alloy.map(TRUE_FAMILY).fillna("")
    f = ROOT / "results/metals_xrd.csv"
    if only:
        old = pd.read_csv(f, keep_default_na=False); out = pd.concat([old[~old.source_id.isin(only)], out])
    out.to_csv(f, index=False); print(len(out), round(time.time() - t), "s")
    return out


def real(q):
    """The structures that are really there, as far as the source or the alloy's nature says: (must be the main one or among them, may also be there)."""
    must = set(q.matrix.split("+")) - {"", "none"}; o = q.other_phases
    may = {"fcc"} if re.search(r"Fe4N|\(fcc\)", o) else set()       # the iron atoms of Fe4N sit on an fcc lattice
    return must, may


def score(d):
    """Per source: patterns with a known structure, how many were named, how many of those have the right main structure and nothing listed that isn't known to be there."""
    d = d[(d.matrix != "") & (d.matrix != "none")]; out = []
    for (part, s), g in d.groupby(["part", "source_id"], sort=False):
        named = right = clean = fam = fam1 = nf = told = 0; size = []
        for q in g.itertuples():
            must, may = real(q); ok = must | may | ({"bcc"} if "B2" in must else set())
            if q.answer != "ABSTAIN":
                named += 1; got = q.answer.split("+"); right += got[0] in ok; clean += set(got) <= ok
            if q.true_family and q.answer_with_elements not in ("ABSTAIN", ""):
                f = q.families_with_elements.split("; ") if q.families_with_elements else []
                nf += 1; fam += q.true_family in f; fam1 += f[:1] == [q.true_family]; size.append(len(f))
        out.append(dict(part=part, source_id=s, patterns=len(g), named=named, right_main=right, nothing_wrong_listed=clean, family_asked=nf, family_first=fam1, family_in_list=fam, list_length=round(float(np.mean(size)), 1) if size else None,
                        old_route_named=int((~g.old_route.isin(["ABSTAIN", ""])).sum())))
    return pd.DataFrame(out)


def summary():
    d = pd.read_csv(ROOT / "results/metals_xrd.csv", keep_default_na=False); s = score(d); s.to_csv(ROOT / "results/metals_xrd_by_source.csv", index=False)
    n = ["patterns", "named", "right_main", "nothing_wrong_listed", "family_asked", "family_first", "family_in_list", "old_route_named"]
    h = s[s.part == "held out"]; al = h[h.source_id != "opxrd_usc"]; out = {k: q[n].sum().astype(int).to_dict() | dict(sources=len(q)) for k, q in (("tuning", s[s.part == "tuning"]), ("held out, alloys and metals", al), ("held out, opXRD metal films", h[h.source_id == "opxrd_usc"]), ("held out, later", s[s.part == "held out, later"]), ("held out, second search", s[s.part == "held out, second search"]), ("held out, third search", s[s.part == "held out, third search"]), ("held out, downloads of 30 December", s[s.part == "held out, downloads of 30 December"]), ("held out, for version 8", s[s.part == "held out, for version 8"]))}
    u = d[(d.source_id == "opxrd_usc") & (d.answer == "fcc")]; e = (u.a.astype(float) - u.lattice_A.astype(float)).abs()
    out["opXRD films: cell against the published one"] = dict(patterns=len(u), median_difference_A=round(float(e.median()), 4), within_0_01_A=int((e < .01).sum()))
    f = d[(d.source_id == "noble_films") & d.answer.str.startswith("fcc")]
    c = np.array([alloy.expected_cell({k: v / 100 for k, v in json.loads(q.composition).items()}, "fcc") for q in f.itertuples()]); e = 100 * np.abs(f.a.astype(float).to_numpy() / c - 1)
    out["noble-metal films: cell against the one expected from the measured composition"] = dict(films=int((d.source_id == "noble_films").sum()), named_fcc=len(f), median_difference_percent=round(float(np.median(e)), 2), within_1_percent=int((e < 1).sum()))
    (ROOT / "results/metals_summary.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1)); print(s.to_string())


if __name__ == "__main__":
    if sys.argv[1:] != ["summary"]:
        main(sys.argv[1:])
    summary()
