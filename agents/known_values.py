"""Table of known values -> data/known_values.csv and corpus/tables/known_values.parquet: one row per value that a source prints.

usage: python -m agents.known_values

Nothing is averaged and nothing is filled in. Two papers that give two numbers give two rows. The sources are
  papers    tables and sentences of open-access papers (CC BY, CC BY-NC or CC0) in PubMed Central's open data bucket. The article files are
            in data/raw/pmc_text/; data/papers/known_values_papers.csv lists each with its licence and checksum
  COD       cells of measured crystal structures, and the line positions calculated from them (value_basis "computed")
  NIST      certified melting points and enthalpies (data/srm_anchors.csv)
Thermal values are read by rule: the row must name one unfilled polymer and nothing else, the column must be a transition temperature or a
melting enthalpy. A value outside the wide WINDOW of its polymer is taken as a misread cell or a different specimen and goes to
data/papers/known_values_left_out.csv with the reason. Band tables were matched by hand (BANDS).
"""
import hashlib, json, re
import numpy as np, pandas as pd
import lxml.etree as ET

from .fetch import fetch_file
from .harvest import OUT, ROOT, files
from .registry import COD_IDS, SOURCES, XRD_PHASES
from .vocab import classify

COLS = ["value_id", "material_label", "material", "material_raw", "phase_form", "property", "value", "value_low", "value_high", "uncertainty", "unit", "value_basis", "convention",
        "method", "heat_run", "rate_K_min", "strength", "rel_intensity", "hkl", "assignment", "source", "place_in_source", "licence_id", "note"]
NS = "not stated"

# ---------------------------------------------------------------- reading article files


def walk(e):
    if isinstance(e.tag, str) and e.tag != "tex-math":
        if e.tag == "break":
            yield " "
        if e.text:
            yield e.text
        for c in e:
            yield from walk(c)
            if c.tail:
                yield c.tail


def text(e):
    return "" if e is None else re.sub(r"\s+", " ", "".join(walk(e))).strip()


def grid(t):
    """Rows of a table with spanning cells repeated."""
    rows, carry = [], {}
    for r in t.iter("tr"):
        cells, row, i = [x for x in r if x.tag in ("td", "th")], [], len(rows)
        k = 0
        while k < len(cells) or (i, len(row)) in carry:
            if (i, len(row)) in carry:
                row.append(carry[i, len(row)])
                continue
            v = text(cells[k])
            cs, rs = [int(cells[k].get(a)) if (cells[k].get(a) or "").isdigit() else 1 for a in ("colspan", "rowspan")]
            k += 1
            for _ in range(cs):
                for q in range(1, rs):
                    carry[i + q, len(row)] = v
                row.append(v)
        rows.append(row)
    return [r for r in rows if r]


def article(p):
    d = ET.fromstring(p.read_bytes(), ET.XMLParser(resolve_entities=False, no_network=True, recover=True, huge_tree=True))
    lic = " ".join(text(x) + " " + " ".join(str(v) for a in x.iter() for v in a.attrib.values()) for x in d.iter("license"))
    m = re.search(r"creativecommons\.org/(?:licenses/([a-z-]+)/([\d.]+)|(publicdomain/zero))", lic)
    ident = {x.get("pub-id-type"): x.text for x in d.iter("article-id")}
    tables = []
    for w in d.iter("table-wrap"):
        head = dict(label=text(w.find("label")).rstrip("."), cap=text(w.find("caption")), foot=" ".join(text(x) for x in w.iter("table-wrap-foot")))
        tables += [dict(head, g=grid(t)) for t in w.iter("table")]
    body = d.find(".//body")
    return dict(id=p.stem, doi=ident.get("doi"), title=text(next(d.iter("article-title"), None)), journal=text(next(d.iter("journal-title"), None)), year=text(next(d.iter("year"), None)),
                lic=None if not m else "CC0-1.0" if m[3] else f"CC-{m[1].upper()}-{m[2]}", tables=tables, paras=[text(x) for x in body.iter("p")] if body is not None else [])


# ---------------------------------------------------------------- thermal values
NAMES = ["HDPE", "LDPE", "LLDPE", "UHMWPE", "PE", "PP", "PS", "PET", "PETG", "PVC", "PMMA", "PC", "ABS", "PA6", "PA66", "PA12", "PA11", "PA1010", "POM", "PTFE", "PLA", "PLLA", "PCL", "PVDF", "PBT", "PEEK",
         "PPS", "PHB", "PHBV", "PBAT", "PBS", "EVA", "TPU", "PEI", "PSU", "PES", "PEO", "SAN", "PEF", "PVA", "PPO", "EVOH"]
ALIAS = {n.lower(): n for n in NAMES} | {"ipp": "PP", "pa 6": "PA6", "pa 66": "PA66", "pa6,6": "PA66", "pa6.6": "PA66", "pa 12": "PA12", "pa 11": "PA11", "nylon 6": "PA6", "nylon 66": "PA66", "nylon 6,6": "PA66",
                                         "polypropylene": "PP", "polystyrene": "PS", "polycarbonate": "PC", "polyamide 6": "PA6", "polyamide 66": "PA66", "polyethylene": "PE", "polycaprolactone": "PCL", "polylactic acid": "PLA"}
LABEL = {"PLLA": "PLA", "PE": "PE (grade not stated)", "LLDPE": "LDPE", "UHMWPE": "HDPE", "TPU": "PU"}
WINDOW = {
    "Tg": dict(ABS=(95, 120), EVA=(-40, -10), EVOH=(45, 70), HDPE=(-140, -90), LDPE=(-140, -90), LLDPE=(-140, -90), PE=(-140, -90), PA11=(35, 55), PA12=(25, 55), PA1010=(35, 60), PA6=(40, 70), PA66=(45, 80), PBAT=(-45, -15),
               PBS=(-45, -20), PBT=(40, 66), PC=(135, 160), PCL=(-72, -50), PEEK=(138, 160), PEF=(75, 95), PEI=(205, 225), PEO=(-70, -40), PES=(210, 235), PET=(65, 90), PETG=(70, 88), PHB=(-15, 15), PHBV=(-10, 22),
               PLA=(45, 75), PLLA=(50, 75), PMMA=(90, 130), PP=(-30, 10), PPO=(205, 220), PPS=(80, 100), PS=(85, 110), PSU=(180, 195), PVA=(40, 90), PVC=(60, 95), PVDF=(-50, -25), TPU=(-60, -20), SAN=(95, 115)),
    "Tm": dict(EVA=(45, 110), EVOH=(155, 195), HDPE=(120, 145), LDPE=(100, 120), LLDPE=(105, 130), UHMWPE=(125, 145), PE=(105, 140), PA1010=(185, 210), PA11=(180, 195), PA12=(165, 185), PA6=(205, 230), PA66=(250, 270),
               PBAT=(105, 135), PBS=(105, 120), PBT=(212, 232), PCL=(48, 70), PEEK=(320, 350), PEF=(200, 220), PEO=(55, 75), PET=(235, 265), PHB=(150, 185), PHBV=(130, 180), PLA=(140, 182), PLLA=(145, 185), POM=(155, 180),
               PP=(145, 172), PPS=(270, 295), PTFE=(320, 345), PVA=(210, 235), PVDF=(155, 180), TPU=(150, 220))}
# melting enthalpy of a fully crystalline specimen, J/g: only sentences about these polymers are read
H100 = {"PLA": (75, 150), "PLLA": (75, 150), "PHB": (90, 160), "PHBV": (90, 160), "PVDF": (90, 120), "PET": (110, 145), "PBAT": (100, 130), "PBS": (100, 215), "PEO": (170, 225), "PEG": (170, 225), "PP": (130, 215), "iPP": (130, 215),
        "PA66": (180, 260), "PA 66": (180, 260), "PA6": (180, 245), "PA 6": (180, 245), "PA11": (180, 250), "PA 11": (180, 250), "PA12": (200, 250), "PEEK": (120, 135), "HDPE": (270, 300), "LDPE": (130, 300), "LLDPE": (270, 300),
        "UHMWPE": (270, 300), "PE": (270, 300), "polyethylene": (270, 300), "polypropylene": (130, 215), "PBT": (135, 150), "PCL": (130, 160), "PTFE": (60, 90), "POM": (180, 330), "PVA": (130, 175), "PPS": (75, 115)}
PROP = [("Tg", r"^\W*T\s*g(?![a-z])|glass transition"), ("Tm", r"^\W*T\s*,?\s*m(?![a-z])|melting (temp|point)"),
        ("dHm", r"^\W*[ΔΔ∆]\s*H\s*,?\s*(m|f|melt)(?![a-z0°])|melting enthalpy|enthalpy of (melting|fusion)|heat of fusion"),
        ("Td", r"^\W*T\s*,?\s*-?(d|max|onset|on|5 ?%|d ?5 ?%|peak|10 ?%|50 ?%|p|0\.05|0\.5)(?![a-z])|decomposition temp|degradation temp")]
TD = [(r"5 ?%|T\s*d?5\b|0\.05", "5 % mass loss"), (r"10 ?%|T\s*d?10\b", "10 % mass loss"), (r"50 ?%|T\s*d?50\b|0\.5\b", "50 % mass loss"), (r"onset|\bT ?on\b|initial", "onset"), (r"max|peak|DTG|\bT ?p\b", "peak of the mass loss rate")]


def polymer(s):
    s = re.sub(r"\[[\d, ]+\]|[*†‡]", "", s).strip().lower()
    s = re.sub(r"^(neat|pure|virgin|pristine|raw|unfilled|100 ?%?)\s*[- ]?", "", s)
    s = re.sub(r"\s*(\(?(100(/0(/0)?)?( ?%| ?wt\.?%?)?|neat|pure|virgin|pellets?|granules|matrix|resin)\)?)$", "", s).strip()
    m = re.fullmatch(r"poly[a-z() -]+\((\w+)\)", s)
    return ALIAS.get(m[1] if m else s)


def dsc_text(a, t):
    """(heating run, rate, Tg convention) when the article says it without ambiguity."""
    dsc = [p for p in a["paras"] if re.search(r"DSC|ifferential scanning", p) and re.search(r"(°C|K|℃) ?[/·⋅]? ?min", p)]
    r = {m[1] for p in dsc for m in re.finditer(r"(\d+(?:\.\d+)?) ?(?:°C|K|℃) ?[/·⋅]? ?min", p)}
    here = " ".join([t["cap"], t["foot"], *t["g"][0]])
    w = lambda s: {n for n, q in (("second heat", r"(second|2nd) (heating|run|scan|heat)"), ("first heat", r"(first|1st) (heating|run|scan|heat)")) if re.search(q, s, re.I)}
    h = w(here) or w(" ".join(dsc))
    c = {m[1].lower() for p in a["paras"] for s in re.split(r"(?<=[a-z)])\. ", p) if re.search(r"\bT ?g\b|glass transition", s) for m in re.finditer(r"\b(mid-?point|inflection|onset)\b", s, re.I)}
    c = {q.replace("-", "") for q in c}
    return h.pop() if len(h) == 1 else NS, float(r.pop()) if len(r) == 1 else np.nan, c.pop() if len(c) == 1 else NS


def thermal(a):
    rows, out = [], []
    for ti, t in enumerate(a["tables"]):
        g = t["g"]
        nh = next((i for i, x in enumerate(g) if any(re.fullmatch(r"[-−–]?\d+(\.\d+)?( ?[±(].*)?", c.strip()) for c in x)), None)
        if not nh or nh > 3:
            continue
        head = [list(dict.fromkeys(g[i][j] for i in range(nh) if j < len(g[i]))) for j in range(max(map(len, g)))]
        for x in g[nh:]:
            p = polymer(x[0]) or (polymer(x[1]) if len(x) > 1 and re.fullmatch(r"\W*\d*\W*", x[0]) else None)
            for j in range(1, len(x)) if p else []:
                prop = next((n for h in head[j][::-1] for n, q in PROP if re.search(q, h.strip(), re.I if len(h) > 12 else 0)), None)
                m = re.fullmatch(r"\s*([-−–]?\d+(?:\.\d+)?)\s*(?:±\s*([\d.]+))?\s*(?:\[[\d, –-]+\])?\s*", x[j])
                if not prop or not m:
                    continue
                h = " | ".join(head[j])
                v = float(re.sub("[−–]", "-", m[1]))
                if re.search(r"\(K\)|\[K\]|/ ?K\b|, K\b", h) and prop != "dHm":
                    v = round(v - 273.15, 2)
                run, rate, conv = dsc_text(a, t)
                conv = conv if prop == "Tg" else next((n for q, n in TD if re.search(q, h, re.I)), NS) if prop == "Td" else "peak" if re.search("peak|T ?p", h) else NS
                r = dict(material_raw=x[0], polymer=p, property=prop, value=v, uncertainty=float(m[2]) if m[2] and m[2].count(".") < 2 else np.nan, unit="J/g" if prop == "dHm" else "degC", value_basis="measured", convention=conv,
                         method="TGA" if prop == "Td" else "DMA" if prop == "Tg" and re.search(r"DMA|tan ?δ|dynamic mechanical", h + t["cap"]) else "DSC" if re.search(r"DSC|calorim", t["cap"] + h + t["foot"]) else NS,
                         heat_run=NS if prop == "Td" else run, rate_K_min=np.nan if prop == "Td" else rate, place_in_source=f"{t['label'] or f'table {ti + 1}'}, column \"{h[:80]}\"")
                lo, hi = WINDOW.get(prop, {}).get(p, (None, None))
                top = max([H100[q][1] for q in H100 if q == p] or [0]) * .85
                why = (f"no window for {p}" if lo is None else None if lo <= v <= hi else f"outside {lo} to {hi}") if prop in WINDOW else (None if conv != NS and 200 <= v <= 620 else "point of the curve not stated" if conv == NS else "outside 200 to 620") \
                    if prop == "Td" else (None if 0 < v <= top else "negative or above 85 % of a perfect crystal")
                (out if why else rows).append(r | (dict(reason=why) if why else {}))
    return rows, out


def perfect(a):
    """Melting enthalpies of a fully crystalline polymer that the text gives with the words '100 % crystalline'."""
    rows, seen = [], set()
    names = "|".join(sorted(map(re.escape, H100), key=len, reverse=True))
    for i, p in enumerate(a["paras"]):
        for s in re.split(r"(?<=[a-z)\]])\. (?=[A-Z])", p):
            if not re.search(r"100 ?%", s) or not re.search("crystal", s) or re.search(r"respectively|blend of", s):
                continue
            v = [m for m in re.finditer(r"(\d+(?:\.\d+)?) ?J ?[/·⋅∙.]? ?g", s)]
            q = {m[1] for m in re.finditer(rf"(?<![\w-])({names})(?![\w-])", s)}
            if len(v) != 1 or len(q) != 1:
                continue
            n, x = q.pop(), float(v[0][1])
            c = re.search(r"\[\s*[\d,–\- ]+\]", s[v[0].end():v[0].end() + 25])
            if H100[n][0] <= x <= H100[n][1] and (n, x) not in seen:
                seen.add((n, x))
                rows.append(dict(material_raw=n, polymer=ALIAS.get(n.lower(), n), property="dHm100", value=x, unit="J/g", value_basis="measured", convention="extrapolated to 100 % crystalline", method="DSC", heat_run=NS,
                                 place_in_source=f"text, paragraph {i + 1}", note="quoted by this paper from earlier work" + (f", its reference {c[0]}" if c else "")))
    return rows


# ---------------------------------------------------------------- bands, matched by hand
# article: [(table number counted from 0, method, {value column: material or (material, phase)} or (value column, material column, {text in it: material}), assignment column, options)]
IR, RA = "infrared", "Raman"
PEN = {"PETE": "PET", "Polyethylene (PE)": "PE", "Polypropylene (PP)": "PP", "Polyethylene terephthalate (PET)": "PET", "Polyamide 6": "PA6", "Polystyrene": "PS", "Polyvinylchloride": "PVC"}
BANDS = {
    "PMC11360251.1": [(4, IR, "marks", 1, {})],
    "PMC11167249.1": [(0, "infrared ATR", (1, 0, {}), 3, {}), (0, "infrared ATR", (2, 0, {}), 4, {})],
    "PMC11336231.1": [(0, RA, (1, 0, PEN), 2, {}), (1, IR, (1, 0, PEN), 2, {})],
    "PMC13165335.1": [(0, RA, (1, 0, PEN), 2, {})],
    "PMC6515371.1": [(0, RA, (5, 0, {}), None, {})],
    "PMC13861945.1": [(1, RA, (0, 3, {}), 1, {})],
    "PMC11121657.1": [(0, RA, "assigned", None, {1: "LDPE", 2: "PS"})],
    "PMC8583857.1": [(0, RA, {0: ("PVDF", "pellet"), 1: ("PVDF", "fibre mat")}, 4, {})],
    "PMC7917685.1": [(0, RA, {0: "PVC"}, 1, {}), (1, IR, {0: "PVC"}, 1, {})],
    "PMC6835389.1": [(0, RA, {0: "PP"}, 1, {})], "PMC10952695.1": [(0, RA, {0: "PP"}, 1, {})],
    "PMC6523344.1": [(0, RA, {0: ("PMMA", "film")}, 1, dict(skip={"2046": "misprint, no CH2 stretch lies there"}))], "PMC10303496.1": [(0, RA, {0: "PMMA"}, 2, {})],
    "PMC9667786.1": [(1, RA, {0: "PET"}, 1, {})], "PMC7697692.1": [(0, RA, {0: "PET"}, 1, {})], "PMC13275631.1": [(0, RA, {0: ("PET", "recycled")}, 1, {})],
    "PMC6780323.1": [(0, RA, {0: "HDPE"}, 2, dict(phase=1))], "PMC7287870.1": [(0, RA, {0: ("PS", "spheres")}, 1, {})],
    "PMC6571659.1": [(2, IR, {0: "PEEK"}, 1, {})], "PMC8398551.1": [(1, IR, {0: "PA66"}, 1, {})], "PMC5521318.1": [(1, IR, {0: "PA66"}, 1, {})],
    "PMC13764969.1": [(2, IR, (1, 0, {"Untreated nylon 6": "PA6"}), 2, dict(only=True))],
    "PMC12096105.1": [(1, IR, (2, 1, {"PVC [13,43,44]": "PVC", "calcium carbonate [46,47]": "calcite"}), 3, dict(only=True))],
    "PMC10959632.1": [(0, RA, {0: "PETG"}, 1, {})], "PMC7077493.1": [(6, IR, {0: "silicone"}, 2, {})], "PMC9415366.1": [(4, IR, {0: "silicone"}, 1, {})],
    "PMC7830908.1": [(3, IR, {0: "EVA"}, 1, {})], "PMC8348057.1": [(2, IR, (0, 1, {"α-PVDF": ("PVDF", "alpha"), "β-PVDF": ("PVDF", "beta"), "γ-PVDF": ("PVDF", "gamma")}), 2, dict(only=True))],
    "PMC7040804.1": [(0, IR, (0, 1, {"CNC": "cellulose", "PVDF": "PVDF"}), 2, dict(only=True))],
    "PMC9071900.1": [(0, IR, {1: ("PVDF", "alpha"), 2: ("PVDF", "beta")}, None, {})],
    "PMC10058857.1": [(0, IR, {0: "ABS", 1: "PLA"}, 5, {}), (1, RA, {0: "ABS", 1: "PLA"}, 5, {})],
    "PMC12898643.1": [(1, IR, {0: "PLA"}, 12, {}), (1, RA, {1: "PLA"}, 12, {})], "PMC9460106.1": [(0, IR, {0: "PLA"}, 2, {})], "PMC5554040.1": [(0, IR, {1: "PLA"}, 0, {})],
    "PMC6680684.1": [(4, IR, {1: "PCL"}, 0, {})], "PMC12752849.1": [(2, RA, {0: "PCL"}, 2, {})], "PMC8124748.1": [(1, RA, {0: "ABS"}, 4, {})],
    "PMC3231429.1": [(0, RA, {0: ("cellulose", "crystalline"), 1: ("cellulose", "amorphous")}, 2, {})], "PMC9672360.1": [(0, IR, {1: "cellulose"}, 2, {})],
    "PMC11085461.1": [(1, IR, {1: "PE"}, 3, {})], "PMC10181370.1": [(1, IR, {1: "PHB"}, 0, {})], "PMC5453126.1": [(0, IR, (2, 0, {}), 3, {})], "PMC11051423.1": [(4, IR, {0: "ABS"}, 1, {})],
    "PMC9460384.1": [(0, RA, (1, 2, {"Anatase TiO2": "TiO2 anatase", "Rutile TiO2": "TiO2 rutile", "Polycarbonate": "PC", "Calcite (CaCO3)": "calcite"}), 3, dict(only=True, strength=0))],
    "PMC8066910.1": [(1, RA, {1: "TiO2 anatase"}, 0, {})], "PMC10415260.1": [(0, RA, {1: ("calcite", "chalk or limestone"), 2: ("calcite", "chalk or limestone"), 3: ("calcite", "chalk or limestone"), 4: ("calcite", "chalk or limestone")}, "head", dict(rows=("Chalk", "Limestone")))],
    "PMC9316221.1": [(0, IR, {1: "huntite", 2: "hydromagnesite", 3: "brucite"}, 0, {}), (0, RA, {4: "huntite", 5: "hydromagnesite", 6: "dolomite", 7: "calcite"}, 0, {})],
    "PMC8636646.1": [(3, IR, (1, 0, {"Quartz": "quartz", "Calcite": "calcite", "Kaolinite": "kaolinite"}), 2, dict(only=True))],
    "PMC10770408.1": [(9, IR, (1, 2, {"Quartz": "quartz", "Calcite": "calcite", "Kaolinite": "kaolinite"}), 0, dict(only=True))],
    "PMC7595145.1": [(2, RA, (3, 1, {k: k.lower() for k in ("Tremolite", "Malachite", "Tenorite", "Pyromorphite", "Azurite", "Arsenolite")}), None, dict(only=True))],
    "PMC8649817.1": [(1, RA, (c, 1, {"Pyrophyllite": "pyrophyllite", "Alunite": "alunite", "Natroalunite": "natroalunite", "Muscovite group": "muscovite"}), None, dict(only=True)) for c in range(2, 9)],
}
STRENGTH = {"vs": "very strong", "s": "strong", "m": "medium", "w": "weak", "vw": "very weak", "sh": "shoulder"}


def numbers(c):
    """(value, low, high, uncertainty, strength) for every wavenumber in a cell."""
    c = re.sub(r"(?<=\d),(?=\d{3}\b)", "", c) if re.match(r"\d,\d{3}\b", c.strip()) else c
    c = re.sub(r"\[[\d, –]+\]|cm ?[−–-] ?1", "", c)
    for m in re.finditer(r"~?(\d{2,4}(?:\.\d+)?)(?:\s*[–−~-]\s*(\d{2,4}(?:\.\d+)?)|\s*±\s*([\d.]+))?\s*(?:\(?\b(vs|vw|sh|s|m|w)\b\.?\)?)?", c):
        a, b, u, s = m.groups()
        a = float(a)
        if b:
            b = float(b)
            yield np.nan, min(a, b), max(a, b), np.nan, STRENGTH.get(s, NS)
        else:
            yield a, np.nan, np.nan, float(u) if u else np.nan, STRENGTH.get(s, NS)


def bands(a):
    rows = []
    for ti, method, cols, asg, o in BANDS.get(a["id"], []):
        t = a["tables"][ti]
        g = t["g"]
        prop = "band_raman" if method == RA else "band_infrared"

        def put(cell, mat, x, assignment, strength=None):
            mat, form = mat if isinstance(mat, tuple) else (mat, None)
            for v, lo, hi, u, s in numbers(cell):
                if str(int(v)) in o.get("skip", {}) if v == v else False:
                    continue
                w = v if v == v else lo
                if 50 <= w <= 4000:
                    rows.append(dict(material_raw=mat, polymer=mat, phase_form=(x[o["phase"]] if "phase" in o else form), property=prop, value=v, value_low=lo, value_high=hi, uncertainty=u, unit="cm-1", value_basis="measured",
                                     convention="band position", method=method, strength=strength or s, assignment=(assignment or "")[:120], place_in_source=t["label"] or f"table {ti + 1}"))
        for x in g[1:]:
            x = x + [""] * 12
            if "rows" in o and x[0] not in o["rows"]:
                continue
            st = STRENGTH.get(re.split(r"\W", x[o["strength"]])[0]) if "strength" in o else None
            why = None if asg in (None, "head") else x[asg]
            if cols == "marks":
                for j in range(2, len(g[0])):
                    if x[j].strip():
                        put(x[0], g[0][j], x, why)
            elif cols == "assigned":
                for j, mat in o.items():
                    if x[j].strip():
                        put(x[0], mat, x, x[j])
            elif isinstance(cols, dict):
                for j, mat in cols.items():
                    put(x[j], mat, x, g[0][j] if asg == "head" else why, st)
            else:
                vc, mc, names = cols
                if x[mc] in names or not o.get("only"):
                    for one in ([x[mc]] if x[mc] in names else re.split(r",\s*", x[mc])):
                        one = names.get(one, one.replace("POM-H", "POM").replace("POM-C", "POM") if isinstance(one, str) else one)
                        put(x[vc], one, x, why, st)
    return rows


# ---------------------------------------------------------------- crystals
CELLS = {**COD_IDS, **XRD_PHASES}


def crystals():
    """Cell constants and the 12 strongest lines of the named phases, from the simulated library's measured structures."""
    d = pd.read_parquet(OUT / "tables/xrd_library_SIMULATED.parquet")
    d = d[d.source_id.isin(["cod", "cod_snapshot"]) & d.id.isin(CELLS)]
    for r in d.to_dict("records"):
        name = CELLS[r["id"]]
        k = dict(material_raw=name, polymer=name, phase_form=f"{r['crystal_system']}, space group {r['space_group']}", source=f"Crystallography Open Database entry {r['id']}", licence_id="CC0-1.0", method="structure refinement")
        for q in ("a", "b", "c", "alpha", "beta", "gamma"):
            yield dict(k, property=f"lattice_{q}", value=round(r[q], 5), unit="angstrom" if len(q) == 1 else "deg", value_basis="measured", convention="conventional cell", place_in_source="cell of the entry, brought to the standard setting")
        y = np.asarray(r["intensity"]) / max(r["intensity"]) * 100
        for i in np.argsort(-y)[:12]:
            yield dict(k, property="d_spacing", value=round(float(r["d"][i]), 4), unit="angstrom", value_basis="computed", convention="line of the ideal powder pattern", rel_intensity=round(float(y[i]), 1), hkl=r["hkl"][i],
                       place_in_source="SIMULATED from the cell and atoms of the entry", note="line position calculated from a measured cell; intensity calculated without texture or thermal motion")


def nist():
    for r in pd.read_csv(ROOT / "data/srm_anchors.csv").itertuples():
        if r.unit not in ("degC", "J/g"):
            continue
        yield dict(material_raw=r.material, polymer=r.material, property={"melting temperature": "Tm", "enthalpy of fusion": "dHm"}.get(r.property, r.property), value=r.value, uncertainty=r.uncertainty, unit=r.unit, value_basis="measured",
                   convention=r.status, method="DSC reference material", source=f"NIST {r.srm} certificate", place_in_source=str(r.certificate_file).split("/")[-1], licence_id="NIST-PD", note=r.use)


def main():
    listed = ROOT / "data/papers/known_values_papers.csv"
    if not files("pmc_text", r"xml$") and listed.exists():  # a fresh copy of the repository: get the papers that gave values
        for r in pd.read_csv(listed).itertuples():
            fetch_file("pmc_text", f"{r.article}.xml", r.url, None)
    rows, left, papers = [], [], []
    for p in files("pmc_text", r"xml$"):
        a = article(p)
        if not a["lic"] or "ND" in a["lic"]:
            continue
        t, o = thermal(a)
        mine = t + perfect(a) + bands(a)
        k = dict(source=f"https://doi.org/{a['doi']}", licence_id=a["lic"])
        rows += [r | k for r in mine]
        left += [r | k for r in o]
        if mine:
            papers.append(dict(article=a["id"], doi=a["doi"], title=a["title"], journal=a["journal"], year=a["year"], licence_id=a["lic"], values=len(mine), url=f"https://pmc-oa-opendata.s3.amazonaws.com/{a['id']}/{a['id']}.xml",
                               sha256=hashlib.sha256(p.read_bytes()).hexdigest(), bytes=p.stat().st_size))
    rows += [*(crystals() if (OUT / "tables/xrd_library_SIMULATED.parquet").exists() else []), *nist()]
    d = pd.DataFrame(rows, columns=["polymer", *(c for c in COLS[1:] if c != "material")])
    d["material_label"] = [LABEL.get(p) or classify(p)[0] or p for p in d.polymer]
    d["material"] = d.polymer
    form = d.polymer.where(d.polymer.isin(["PLLA", "LLDPE", "UHMWPE"]))
    d["phase_form"] = d.phase_form.fillna(form)
    # the same number twice in one table (a table repeated in a caption, or two identical columns) is one value
    d = d.drop_duplicates(["material_label", "phase_form", "property", "value", "value_low", "value_high", "convention", "hkl", "source"]).reset_index(drop=True)
    d.insert(0, "value_id", [f"kv{i:05d}" for i in range(1, len(d) + 1)])
    for c in ("convention", "method", "heat_run", "strength"):
        d[c] = d[c].fillna(NS)
    d = d.reindex(columns=COLS)
    d.to_csv(ROOT / "data/known_values.csv", index=False)
    d.to_parquet(OUT / "tables/known_values.parquet", index=False)
    pd.DataFrame(left).drop(columns=["value_basis"]).to_csv(ROOT / "data/papers/known_values_left_out.csv", index=False)
    pd.DataFrame(papers).to_csv(ROOT / "data/papers/known_values_papers.csv", index=False)
    print(len(d), "values from", d.source.nunique(), "sources;", len(left), "left out")
    print(d.groupby("property").agg(values=("value_id", "size"), materials=("material_label", "nunique"), sources=("source", "nunique")).to_string())


if __name__ == "__main__":
    main()
