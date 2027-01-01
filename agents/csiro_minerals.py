"""CSIRO's Mid Infrared Spectral Reference Library, 169 minerals by reflectance (10.25919/e11n-q040), for corpus version 8.

Finn downloaded the files by hand, because the site turns programs away. The spectra are the first layer of a TSG dataset: 169 rows of 3,835 four-byte
numbers, evenly spaced in nanometres between the two ends the .tsg file states. The second half of the file holds the program's own calculations.
Names come from the spectrum's title and the species column of Appendix A; its "Mineral" and "group" columns are one or two rows out of step from index 151 to 153.
Samples the appendix calls impure (less than 80 % by diffraction) keep their name in material_raw, but no class.
CC BY 4.0. Finn's decision of 2027-01-01: train on them with credit, and keep the spectra out of everything that is published.
usage: python -m agents.csiro_minerals <folder with MIR_SRL_1pt0_FTIRspectra.* and the two appendices> <target folder>
"""
import json, re, shutil, sys
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

from .harvest import OUT, RAW, ROOT, adapter, build
from .registry import SOURCES
from .soft_materials import SOFT, doi

SID, DATA, APPENDIX = "csiro_mir", "MIR_SRL_1pt0_FTIRspectra", "MIR_SRL_report_AppendixA.xlsx"
SETS = {SID: doi("10.25919/e11n-q040", public_ok=False)}
SOFT.update(SETS)
SOURCES.update(SETS)
# titles whose first word is not the mineral's name
NAMES = {"Apatite_mangamoan": "apatite", "Aragonite_calcite": "aragonite", "Barite_pyrolusite": "barite", "Beryl_aquamarine": "beryl", "Ferruginous_smectite": "ferruginous smectite", "Illite_Bentonite": "illite",
         "Lepidolite_muscovite_albite": "lepidolite", "Na_Montmorillonite": "montmorillonite", "Na-montmorillonite": "montmorillonite", "Olivine_forsterite": "forsterite", "Scapolite_M2100": "meionite",
         "Scapolite_MT8407": "meionite", "Scapolite_marialite": "marialite", "Stronntianite": "strontianite", "Tourmaline_dravite": "dravite", "Tourmaline_elbaite": "elbaite", "Tourmaline_schorl": "schorl"}
# samples whose title in the dataset and in the appendix differ
ROWS = {"Albite_46E0233_b": 76, "Andalusite-M2168_b": 166, "Enstatite_MES041_b": 18, "Halloysite_APIH13_a": 58, "Microcline_M1611_b": 130, "Muscovite_MT8387_b": 43, "Na-montmorillonite_MT8393_Swy-2_a": 160}
NOT_PURE = {"Staurolite_MES066_a": "staurolite with quartz"}  # by the species column


def key(title):
    return re.sub(r"[_\- ]", "", re.sub(r"(_[abr]_?)?(\.0|\.dpt)?$", "", str(title), flags=re.I)).lower()


def mineral(title):
    for start, name in NAMES.items():
        if title.startswith(start):
            return name
    return re.split(r"[_-]", title)[0].lower()


def dataset(folder):
    """Sample titles, wavenumbers and reflectance (0 to 1)."""
    head = (folder / f"{DATA}.tsg").read_text(encoding="latin1")
    section = lambda name: re.search(r"\[" + name + r"\]\n(.*?)\n\n", head, re.S)[1].split("\n")
    titles = [re.sub(r"\.0$", "", line.split(":", 1)[1]) for line in section("sample headers")]
    lo, hi, unit = section("wavelength specs")[0].split()
    bands = int(re.search(r"^bands = (\d+)", head, re.M)[1])
    assert unit == "nm" and len(titles) == int(re.search(r"^samples = (\d+)", head, re.M)[1])
    y = np.fromfile(folder / f"{DATA}.bip", "<f4", len(titles) * bands).reshape(len(titles), bands)
    assert 0 < y.min() and y.max() < 1
    return titles, 1e7 / np.linspace(float(lo), float(hi), bands), y


def appendix(folder):
    rows = list(openpyxl.load_workbook(folder / APPENDIX, data_only=True).worksheets[0].iter_rows(values_only=True))[1:]
    return {r[0]: r for r in rows if r[0]}, {key(r[2]): r for r in rows if r[2]}


@adapter(SID)
def _(s):
    titles, x, y = dataset(RAW / SID)
    by_index, by_title = appendix(RAW / SID)
    for title, v in zip(titles, y):
        r = by_index[ROWS[title]] if title in ROWS else by_title.get(key(title))
        name, grade = mineral(title), str(r[15]) if r else "not in the appendix"
        said = lambda k: None if r is None or r[k] in (None, "NULL") else str(r[k]).strip()
        pure = "impure" not in grade and title not in NOT_PURE
        purity = "not checked" if grade == "tbd" else {"80% pure": "80 to 90 % by diffraction", "pure": "over 90 % by diffraction", "impure": "under 80 % by diffraction"}.get(grade, "over 90 % by diffraction, yet its spectrum shows quartz" if "quartz" in grade else grade)
        how = dict(mode="reflection", geometry="integrating sphere, natural surface or loose powder", resolution_cm1=2, scans=256, purity=purity, sample_type=said(4), found=said(13) if r and r[0] not in (151, 152, 153) else None, origin=said(7))
        raw = name if pure else NOT_PURE.get(title, f"{name} with other minerals")
        if s.add(raw, "infrared", x, v, unit="cm-1", kind="reflectance, 0 to 1", instrument="Bruker Vertex 80v, integrating sphere A 562-G", sample=title, raw_file=f"{DATA}.bip::{title}", family="crystalline",
                 cond={k: w for k, w in how.items() if w is not None}, form={"pulp": "powder", "sand": "powder", "single crystal": "single crystal"}.get(said(4), "solid piece") if r else None) and not pure:
            s.rows[-1] |= dict(material_label="unmapped", material_family="unmapped")


def main(source, target):
    source, t = Path(source), Path(target)
    (RAW / SID).mkdir(parents=True, exist_ok=True)
    for f in (f"{DATA}.bip", f"{DATA}.tsg", APPENDIX):
        shutil.copyfile(source / f, RAW / SID / f)
    print(build(SID, force=True))
    for p in ("corpus", "licence_records", "code"):
        (t / p).mkdir(parents=True, exist_ok=True)
    d = pd.read_parquet(OUT / f"{SID}.parquet")
    a = json.load(open(ROOT / f"data/licences/{SID}.json"))["data"]["attributes"]
    info = dict(title=a["titles"][0]["title"], authors=[c["name"] for c in a["creators"]], url=SETS[SID]["url"], paper=None, laboratory="CSIRO Mineral Resources, Perth", licence_id="CC-BY-4.0",
                quote='the licence page in the download: "Creative Commons Attribution 4.0 International Licence"', public_ok=False, why_not_public="Finn, 2027-01-01: train with credit, keep the spectra out of what is published",
                measured=True, counts=d.measurement_type.value_counts().to_dict())
    json.dump({SID: info}, open(t / "sources.json", "w"), indent=1, ensure_ascii=False)
    shutil.copyfile(OUT / f"{SID}.parquet", t / "corpus" / f"{SID}.parquet")
    shutil.copyfile(ROOT / f"data/licences/{SID}.json", t / "licence_records" / f"{SID}.json")
    shutil.copyfile(__file__, t / "code/csiro_minerals.py")


if __name__ == "__main__":
    from agents.csiro_minerals import main as run
    run(*sys.argv[1:])
