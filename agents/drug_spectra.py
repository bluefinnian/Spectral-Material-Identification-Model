"""Curves of common drugs that are not mass spectra or solution NMR, for version 8 of the corpus.

python -m agents.drug_spectra measured   drug_spectra.parquet: infrared, Raman, near-infrared, DSC, weight loss, powder diffraction and solid-state 13C NMR, all measured
python -m agents.drug_spectra antibiotics   antibiotics.parquet: Raman at four lasers and infrared of 14 essential antibiotics, same columns

One row per curve. role says what the row may teach: "drug", "medicine" (a commercial tablet, so drug plus unnamed fillers), "mixture", "seized sample",
"excipient", "solvent". components holds weight percent where the source states it. Raw files: data/raw/<source>, outputs: data/raw/v8drugs.
"""
import io, json, re, sys, zipfile

import numpy as np
import pandas as pd

from .drugs import DEST, common
from .harvest import OUT, RAW, ROOT
from .version4 import opus


def src(doi, title, authors, lab, licence="CC-BY-4.0", paper="", **k):
    return dict(url="https://doi.org/" + doi, title=title, authors=authors, laboratory=lab, licence_id=licence, paper=paper, **k)


SOURCES = {
    "ir_paraguay": src("10.5281/zenodo.20517832", "FTIR dataset of commercial pharmaceutical samples containing aspirin, ibuprofen and paracetamol in Paraguay", "Herrera; Mello Román", "Universidad Nacional de Asunción"),
    "raman_paraguay": src("10.5281/zenodo.11106420", "Raman responses for over-the-counter drugs in Paraguay", "Ruiz Rodas; Mello Román; Herrera", "Universidad Nacional de Asunción"),
    "raman_api": src("10.6084/m9.figshare.27931131", "Open-source Raman spectra of chemical compounds for active pharmaceutical ingredient development", "Flanagan; Glavin", "University of Galway", paper="10.1038/s41597-025-04848-6"),
    "raman_excipients": src("10.5281/zenodo.3614035", "Reference data to the low-wavenumber Raman spectral database of pharmaceutical excipients", "Bērziņš; Sales; Barnsley; Walker; Fraser-Miller; Gordon", "University of Otago", paper="10.1016/j.vibspec.2020.103021"),
    "ecstasy_atr": src("10.5281/zenodo.4120340", "Seized ecstasy pills: infrared spectra and image datasets", "Patiny; Zasso; Esseiva; Wist", "University of Lausanne and Zakodium"),
    "nir_illicit": src("10.21942/uva.21252300", "Near-infrared spectra of illicit drugs and casework samples by five portable spectrometers", "Kranenburg; Weesepoel; Alewijn; Sap; Arisz; van Esch; Keizers; van Asten", "Amsterdam Police Laboratory and University of Amsterdam", paper="10.1016/j.dib.2022.108660"),
    "indomethacin_asd": src("10.5281/zenodo.14846712", "Stability and recrystallization of amorphous solid dispersions prepared by hot-melt extrusion and spray drying", "Martynek; Šoóš; Ridvan; Sivén", "University of Chemistry and Technology, Prague", "CC-BY-NC-4.0", "10.1016/j.ijpharm.2025.125331"),
    "dexamethasone_sta": src("10.6084/m9.figshare.30281845", "Thermal stability of dexamethasone", "Svoboda", "University of Pardubice"),
    "who_antibiotics": src("10.17632/n5wc25bg4f.1", "Raman and infrared spectra of WHO essential antibiotics", "Mclean; Crouch; Giergiel; Gassner; Rossetti; Izgorodina; Kochan", "Monash University", paper="10.1016/j.saa.2026.128024"),
}


def names():
    """name or alias -> (key, smiles)"""
    c, o = common(), pd.read_csv(ROOT / "data/drugs/other_compounds.csv", dtype=str).fillna("")
    d = {n: (r.key, r.smiles) for r in o.itertuples() for n in [r.name]}
    for r in c.itertuples():
        for n in [r.name, *r.aliases.split("|")]:
            d[n.lower()] = (r.key, r.smiles)
    return d


class Table:
    def __init__(self):
        self.rows, self.names = [], names()

    def put(self, sid, technique, name, role, x, y, units, sample, raw_file, compound=None, **k):
        """name: what the source calls it; compound: the name of the one molecule that was measured (or the drug in a medicine), None when there is no single one."""
        key, smiles = self.names[compound.lower()] if compound else ("", "")
        x, y = np.asarray(x, float), np.asarray(y, float)
        w = np.isfinite(x) & np.isfinite(y)
        x, y = x[w], y[w]
        if technique not in ("DSC", "TGA"):
            i = np.argsort(x, kind="stable")
            x, y = x[i], y[i]
        assert len(x) >= 20 and np.ptp(y) > 0, (sid, raw_file)
        s = SOURCES[sid]
        c = k.pop("components", None)
        self.rows.append(dict(record_id=f"{sid}-{sum(r['source_id'] == sid for r in self.rows):04d}", source_id=sid, technique=technique, material=name, role=role, compound=compound or "", inchikey14=key, smiles=smiles,
                              components=json.dumps(c) if c else "", sample=f"{sid}/{sample}", **{q: k.pop(q, "") for q in ("form", "phase", "preparation", "instrument", "notes")}, conditions=json.dumps(k, ensure_ascii=False),
                              laboratory=s["laboratory"], authors=s["authors"], paper=s["paper"], licence_id=s["licence_id"], url=s["url"], simulated_flag=False, raw_file=raw_file, x_unit=units[0], y_unit=units[1], x=np.float32(x), y=np.float32(y)))


CM = "cm-1"
TABLET = "commercial tablet or capsule content bought in Paraguay; fillers not named"


def ir_paraguay(t):
    d = pd.read_csv(RAW / "ir_paraguay/analgesics.csv")
    n = {"aspirin": "aspirin", "ibuprofen": "ibuprofen", "acetaminophen": "paracetamol"}
    for j, c in enumerate(d.columns[1:], 1):
        a = c.split(".")[0].strip()
        t.put("ir_paraguay", "infrared", a, "medicine", d.iloc[:, 0], d.iloc[:, j], (CM, "absorbance"), f"{a} {j}", f"analgesics.csv#{j}", n[a.lower()], form="powder", preparation=TABLET, instrument="FTIR, model not stated")


def raman_paraguay(t):
    for f, n in (("Acetylsalicylic-acid", "aspirin"), ("Ibuprofen", "ibuprofen"), ("Paracetamol", "paracetamol")):
        d, b = pd.read_excel(RAW / f"raman_paraguay/{f}.xlsx"), pd.read_excel(RAW / f"raman_paraguay/{f}-trademark.xlsx", nrows=3)
        for j in range(1, d.shape[1]):
            x, y = d.iloc[:, 0].to_numpy(float), d.iloc[:, j].to_numpy(float)
            brand = b.columns[j].split(".")[0]
            full = y >= 65535
            t.put("raman_paraguay", "Raman", f, "medicine", x, np.where(full, np.nan, y), (CM, "counts"), f"{f} {j}", f"{f}.xlsx#{j}", n, form="powder", preparation=TABLET, instrument="BWTEK i-Raman 785S", laser_nm=785, brand=brand,
                  points_over_range=int(full.sum()), notes="background not removed")


def raman_api(t, per=5):
    """Evenly spaced picks out of 100 to 145 repeats of one bottle: more would only repeat it."""
    z = zipfile.ZipFile(RAW / "raman_api/a.zip")
    d = pd.read_csv(io.BytesIO(z.read("data/raman_spectra_api_compounds.csv"))).drop_duplicates()
    x = d.columns[:-1].astype(float)
    k = x <= 3015           # the record warns of false negative values above this
    for lab, g in d.groupby("label"):
        n = re.sub(r"^(4-Methyl-2-pentanone|Methyl isobutyl ketone)$", "4-methyl-2-pentanone", str(lab).strip(), flags=re.I).lower()
        n = re.sub(r"\s*([-,])\s*", r"\1", n)
        n = {"2,2-dimethoxy propane": "2,2-dimethoxypropane", "n,n-dimethylformahide": "n,n-dimethylformamide"}.get(n, n)
        for i in np.linspace(0, len(g) - 1, per).astype(int):
            t.put("raman_api", "Raman", lab, "solvent", x[k], g.iloc[i, :-1].to_numpy(float)[k], (CM, "counts"), n, f"raman_spectra_api_compounds.csv#{g.index[i]}", n, form="liquid", instrument="Kaiser Raman Rxn2, Rxn-10 probe", laser_nm=785, repeat=int(i))


EXCIPIENT = {r"(L-|D-)?(tryptophan|cysteine|glutamic_acid|glutamine)": None, "glycine": "glycine", "sucrose": "sucrose", "lactose": "lactose", "glucose": "glucose", "trehalose": "trehalose", "propylene_glycol": "propylene glycol", "mannitol": "mannitol",
             "xylitol": "xylitol", "sorbitol": "sorbitol", "dibutyl_sebacate": "dibutyl sebacate", "triacetin": "triacetin", "sodium_dodecyl": "sodium dodecyl sulfate", "citric_acid": "citric acid", "sodium_benzoate": "benzoic acid",
             "magnesium_stearate": "stearic acid", "sodium_acetate": "acetic acid"}


def raman_excipients(t):
    z = zipfile.ZipFile(RAW / "excipients/ft.zip")
    for n in sorted(z.namelist()):
        if n.endswith("/") or not (m := re.match(r"(\d+)_(.+)_FT-Raman\.0$", n.split("/")[-1])):
            continue
        words = m[2].replace("celullose", "cellulose")
        name, maker = words.rsplit("_", 1)
        hit = next(((v, re.search(r, words)) for r, v in EXCIPIENT.items() if re.search(r, words)), (None, None))
        c = hit[0] or (hit[1][2].replace("_", " ") if hit[1] else None)
        x, y = opus(z.read(n), 10)
        k = (x >= 50) & (x <= 3600)
        t.put("raman_excipients", "Raman", name.replace("_", " "), "excipient", x[k], y[k], (CM, "counts"), m[1], n, c, form="liquid" if re.search("glycol_(PSM|Sch|400)|sebacate|triacetin", words) else "powder", instrument="Bruker MultiRAM FT-Raman (?)", laser_nm=1064,
              maker=maker, group=n.split("/")[1].split("_", 1)[1], **({"notes": "a salt: the molecule given is the free acid"} if re.search("sodium_(benz|acet)|magnesium_st", words) else {}))


def ecstasy_atr(t):
    d = pd.read_csv(RAW / "ecstasy/matrix.tsv", sep="\t", encoding="utf-8-sig", low_memory=False)
    x = d.columns[5:]
    for r in d.itertuples(index=False):
        t.put("ecstasy_atr", "infrared", "seized ecstasy pill", "seized sample", x.astype(float), pd.to_numeric(pd.Series(r[5:]), errors="coerce"), (CM, "absorbance"), str(r[0]).split("_")[0].strip(), f"matrix.tsv#{r[1]}", form="tablet, ground (?)", instrument="FTIR, ATR",
              seizure=str(r[4]), notes="mostly MDMA tablets, but the drug in each pill is not stated, so this row names none")


NIR = {"cocaine": "cocaine", "cocaine hcl": "cocaine", "mdma": "mdma", "mdma (powder)": "mdma", "ketamine": "ketamine", "amphetamine": "amphetamine", "methamphetamine": "methamphetamine", "metamphetamine": "methamphetamine", "levamisol": "levamisole", "levamisole": "levamisole",
       "lidocaine": "lidocaine", "fenacetine": "phenacetin", "phenacetin": "phenacetin", "ghb (powder)": "ghb", "ghb (liquid)": "ghb", "caffeine": "caffeine", "mannitol": "mannitol", "heroin (brown)": "heroin", "heroin (white)": "heroin", "paracetamol": "paracetamol",
       "procaine": "procaine", "inositol": "inositol", "benzocaine": "benzocaine", "lactose": "lactose", "vitamin c": "ascorbic acid", "sugar (powdered)": "sucrose", "glucose": "glucose", "boric acid": "boric acid", "diltiazem": "diltiazem", "prometazine": "promethazine",
       "acetylsalicylic acid": "aspirin", "sildenafil citrate tablet, grinded": "sildenafil",
       "phenacetine": "phenacetin", "tetracaine": "tetracaine", "mitrazapine": "mirtazapine", "diazepam tablet 10 mg, grinded": "diazepam", "oxazepam tablet, grinded": "oxazepam", "flunitrazepam tablet, grinded": "flunitrazepam",
       "methylphenidate 10 mg tablet, grinded": "methylphenidate"}


def nir_illicit(t):
    z = zipfile.ZipFile(RAW / "nir_illicit/a.zip")
    m = pd.read_excel(io.BytesIO(z.read("metadata.xlsx"))).set_index("code")
    skipped = set()
    for n in sorted(q for q in z.namelist() if re.search(r"/\w+_Avg_\w+\.xlsx$", q)):
        d, tool = pd.read_excel(io.BytesIO(z.read(n))), re.search(r"Avg_(\w+)\.", n)[1]
        x = d.columns[1:].astype(float)
        codes = d.iloc[:, 0].astype(str).str.strip()
        plain = codes.str.replace(r"^PAM0+(?=[1-9])", "PAM", regex=True)      # two files write PAM001 for PAM1
        codes = plain.where(~plain.duplicated(keep=False), codes)
        for i, code in enumerate(codes):
            if code not in m.index:     # a white reference, two codes the table of samples does not list, and second copies
                continue
            r = m.loc[code]
            what = str(r.component).strip()
            c = NIR.get(what.lower())
            parts = re.fullmatch(r"([\w :]+?),? 1(:1)+", what)      # "levamisole:lidocaine, 1:1"
            if parts:
                parts = [q.strip().replace("caffein", "caffeine").replace("caffeinee", "caffeine") for q in parts[1].split(":")]
            if c is None and not parts:
                skipped.add(what)
                continue
            other = "" if pd.isna(r.other) else str(r.other).strip()
            salt = "" if pd.isna(r["salt form"]) else str(r["salt form"])
            mix = re.match(r"(?:\w+ )+?(\d+)\s*wt% in (.+)", other)
            tablet = "grinded" in what
            comp, role = None, "medicine" if tablet else "seized sample" if r.set in ("C", "N", "D", "P", "T", "PAM") else "drug"
            if mix:
                comp, role = {c: int(mix[1]), mix[2].strip(): 100 - int(mix[1])}, "mixture"
            elif other and "100wt%" not in other:
                role = "mixture"
            if parts:
                comp, role = {q: round(100 / len(parts), 1) for q in parts}, "mixture"
            y = d.iloc[i, 1:].to_numpy(float)
            t.put("nir_illicit", "near-infrared", " ".join(filter(None, [what, salt, f"({other})" if other else ""])), role, x, y, ("nm", "absorbance"), code, f"{n}#{code}", c, components=comp, form=str(r.matrix), instrument=tool, salt=salt, other_components=other, set=str(r.set))
    print("near-infrared, not taken (street drugs off the list, or no drug):", len(skipped), sorted(skipped)[:60])


STATE = {"SD": "spray-dried", "HME": "hot-melt extruded"}


def indomethacin_asd(t):
    def read(f, skip):
        return pd.read_csv(f, sep=";", skiprows=skip, header=None, encoding="latin1", decimal=",", na_values=["--"]).apply(pd.to_numeric, errors="coerce")
    for f in sorted((RAW / "indomethacin").glob("*.csv")):
        tech, rest = f.stem.split("_", 1)
        m = re.match(r"Ind_(HPMC|PVP)_(SD|HME)(.*)", rest)
        if m:
            what = f"indomethacin dispersed in {m[1]}"
            k = dict(phase="amorphous dispersion", preparation=STATE[m[2]] + {"": "", "_stress": ", then stored hot and humid"}.get(m[3].lower(), ", then stored hot and humid and partly dissolved"), polymer=m[1], notes="share of drug is given in the paper, not in the files")
        else:
            form = "gamma" if re.search("gamma|γ", rest, re.I) else "alpha"
            what, k = f"indomethacin, {form} form", dict(phase=f"{form} crystal")
        a = ("indomethacin_asd",)
        b = dict(sample=rest.split("_stress")[0], raw_file=f.name, compound="indomethacin", form="powder", **k)
        role = "mixture" if m else "drug"
        if tech == "DSC":
            d = read(f, 2)
            q = np.isfinite(d[1]) & np.isfinite(d[4])
            t.put(*a, "DSC", what, role, d[1][q], d[4][q], ("degC", "W/g"), **b, instrument="TA Instruments, modulated DSC", exotherm_direction="up", signal="total heat flow")
        elif tech == "XRD":
            d = read(f, 2)
            t.put(*a, "powder XRD", what, role, d[0], d[1], ("degree 2theta", "counts"), **b, instrument="not stated in the files", radiation="Cu K-alpha (assumed)")
        else:
            d = pd.read_csv(f, sep="\t", header=None)
            t.put(*a, "NMR of a solid, 13C", what, role, d[0], d[1], ("ppm", "arbitrary"), **b, instrument="not stated in the files")


def dexamethasone_sta(t):
    z = zipfile.ZipFile(RAW / "dexa/a.zip")
    for n in sorted(z.namelist()):
        if not n.endswith(".txt"):
            continue
        text = z.read(n).decode("latin1")
        if "Raman" in n:
            d = pd.read_csv(io.StringIO(text), header=None)
            t.put("dexamethasone_sta", "Raman", "dexamethasone", "drug", d[0], d[1], (CM, "counts"), "as bought", n, "dexamethasone", form="powder", instrument="not stated in the file")
            continue
        comma = bool(re.search(r"#DECIMAL:\s*;?COMMA", text))
        field = lambda q: float(re.search(rf"#{q}:\s*;?([\d.,]+)", text)[1].replace(",", "."))
        named = float(re.search(r"dex x?([\d,]+)", n)[1].replace(",", "."))
        head = re.search(r"/([\d.,]+)\(K/min\)", text)
        rate = float(head[1].replace(",", ".")) if head else named
        d = pd.read_csv(io.StringIO("\n".join(q for q in text.splitlines() if q.strip() and not q.startswith("#"))), sep=";" if head else "\t", header=None, decimal="," if comma else ".", skipinitialspace=True).apply(pd.to_numeric, errors="coerce")
        if not head:            # the 10 K/min run in nitrogen was exported without its heading and without the time column
            d.insert(1, "time", np.nan)
            d.columns = range(d.shape[1])
        air = "O2" in n or "air" in n
        k = dict(form="powder", instrument="NETZSCH STA 449 F5", heating_rate_K_min=rate, sample_mass_mg=field("SAMPLE MASS /mg") if head else None, rate_in_file_name=named, atmosphere="oxygen-containing purge" if air else "nitrogen", pan_type="aluminium, open")
        t.put("dexamethasone_sta", "DSC", "dexamethasone", "drug", d[0], d[2], ("degC", "uV/mg"), "as bought", n, "dexamethasone", **k, exotherm_direction="NETZSCH file setting EXO -1")
        t.put("dexamethasone_sta", "TGA", "dexamethasone", "drug", d[0], d[3], ("degC", "mass %"), "as bought", n, "dexamethasone", **k)


def who_antibiotics(t):
    """Averages of repeats on one powder per drug. The deposit's computed spectra (two files named Theoretical and the 4-molecule one) are not read."""
    fix = {"Ampicilin": "ampicillin", "Ciplroflaxacin": "ciprofloxacin", "Piperacilin": "piperacillin", "Streptocmycin": "streptomycin", "Clavulanate": "clavulanic acid", "Potassium clavulanate": "clavulanic acid"}
    for f in ("Average experimental IR", "488 nm Raman", "532 nm Raman", "633 nm Raman", "1064 nm FT-Raman"):
        p = next((RAW / "antibiotics_0102").glob(f + "*.xlsx"))
        d, laser = pd.read_excel(p, header=None), re.match(r"(\d+) nm", f)
        num = lambda j, a: pd.to_numeric(d.iloc[a:, j], errors="coerce").to_numpy(float)
        if laser and laser[1] in ("488", "633"):  # no shift column: start and step stand in the second row
            curves = []
            for j in range(d.shape[1]):
                x0, dx = map(float, re.search(r"x0 = ([\d.]+)\s+dx = (-[\d.]+)", d.iloc[1, j]).groups())
                curves.append((d.iloc[0, j], x0 + dx * np.arange(len(d) - 2), num(j, 2)))
        elif laser and laser[1] == "532":  # a shift column before every drug, names in the third row
            curves = [(d.iloc[2, j], num(j - 1, 3), num(j, 3)) for j in range(1, d.shape[1], 2)]
        else:
            a = 1 if laser else 2
            curves = [(d.iloc[0, j], num(0, a), num(j, a)) for j in range(1, d.shape[1])]
        for j, (n, x, y) in enumerate(curves):
            n = n.strip()
            w = x >= 50  # the 532 nm axis runs through the laser line
            k = dict(laser_nm=int(laser[1]), notes="background not removed") if laser else {}
            c = fix.get(n, n).lower()
            t.put("who_antibiotics", "Raman" if laser else "infrared", n, "drug", x[w], y[w], (CM, "counts" if laser else "absorbance"), c, f"{p.name}#{j}", c, form="powder", preparation="powder; average of repeats", **k)


def antibiotics():
    t = Table()
    who_antibiotics(t)
    d = pd.DataFrame(t.rows)
    d["common_drug"] = d.inchikey14.isin(set(common().key))
    d.to_parquet(DEST / "antibiotics.parquet", compression="zstd", index=False)
    print(d.groupby(["technique", "conditions"]).agg(n=("x", "size"), drugs=("compound", "nunique")).to_string())


def measured():
    t = Table()
    for f in (ir_paraguay, raman_paraguay, raman_api, raman_excipients, ecstasy_atr, nir_illicit, indomethacin_asd, dexamethasone_sta):
        n = len(t.rows)
        f(t)
        print(f.__name__, len(t.rows) - n, flush=True)
    d = pd.DataFrame(t.rows)
    same = d.y.map(lambda y: y.tobytes()).duplicated()
    print("exact repeats dropped:", d[same].source_id.value_counts().to_dict())
    d = d[~same]
    d["common_drug"] = d.inchikey14.isin(set(common().key))
    d.to_parquet(DEST / "drug_spectra.parquet", compression="zstd", index=False)
    print(d.groupby(["source_id", "technique", "role"]).agg(n=("x", "size"), samples=("sample", "nunique"), compounds=("compound", "nunique")).to_string())


if __name__ == "__main__":
    DEST.mkdir(parents=True, exist_ok=True)
    globals()[sys.argv[1]]()
