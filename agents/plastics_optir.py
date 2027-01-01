"""Everyday plastics measured point by point with a photothermal infrared and Raman microscope (10.25666/n4d61940), for corpus version 8.

The deposit holds about 60 points for every object and laser. Points of one object are repeats, so this keeps PER_RUN of them for each run, spread evenly over it,
and leaves the rest in the supplied files. A point that does not look like its own run (correlation with the run's middle curve below 0.5) is passed over, counted in the conditions.
Infrared here is the heating of a spot by an infrared beam, read with a visible laser, from 925 cm-1: a way of measuring of its own, and no substitute for an ATR curve.
Non-commercial, share-alike licence: for training, not for the public repository or a shared model file.
usage: python -m agents.plastics_optir <folder with the two csv files> <target folder>
"""
import json, re, shutil, sys
from pathlib import Path

import numpy as np
import pandas as pd

from .harvest import OUT, RAW, ROOT, adapter, build
from .registry import SOURCES
from .soft_materials import SOFT, doi, put

SID, PER_RUN = "plastics_optir_dijon", 6
SETS = {SID: doi("10.25666/n4d61940", "CC-BY-NC-SA-3.0", public_ok=False)}
SOFT.update(SETS)
SOURCES.update(SETS)
FILES = {"infrared": "2026_DImaCell_OPTIR_6_environmental_plastics_NN.csv", "raman": "2026_DImaCell_RAMAN_6_environmental_plastics_NN.csv"}
# name in the File column: what it is, in English
# "ficelle" and "filet agricole orange" share points in the files, so they are one object
OBJECTS = {"PS": "PS, laboratory reference", "PP": "PP, laboratory reference", "PELD": "LDPE, laboratory reference", "PEHD": "HDPE, laboratory reference", "PA": "PA, laboratory reference",
           "bouteille eau minerale": "mineral water bottle", "bouteille jus de pomme": "apple juice bottle", "bouteille coca": "cola bottle", "bouteille jus d'orange": "orange juice bottle",
           "film plastique sur barquette": "film of a food tray", "barquette": "food tray", "Emballage plastique": "plastic packaging", "couvercle plastique transparent": "transparent lid",
           "couvercle": "transparent lid", "bouteille coca cherry": "cherry cola bottle", "barquette charcuterie": "cold meat tray", "barquette de moule": "mussel tray",
           "sac autoclave poubelle labo": "autoclave bag", "barquette endives": "endive tray", "barquette endive": "endive tray", "sachet plastique endives": "endive bag",
           "bache agricole noire": "black farm sheet", "bache agricole": "farm sheet", "capsule dispositif medical PP": "medical device cap", "filet agricole orange": "orange farm net",
           "ficelle agricole orange": "orange farm net", "carte gam V": "loyalty card", "filet agricole blanc": "white farm net", "cuve acrylique": "acrylic cuvette", "cuve PMMA": "PMMA cuvette",
           "cone pipette": "pipette tip", "cone": "pipette tip", "tube Falcon": "centrifuge tube", "textile": "textile", "carte bancaire": "bank card", "corde en fibre orange": "orange fibre rope",
           "plaque 96 puits": "96-well plate", "PS expanse": "expanded PS", "fil dentaire": "dental floss"}
CLASS = {"PE": "PE (grade not stated)", "PA": "PA (type not stated)"} | {k: k for k in ("PET", "PP", "PS", "PMMA", "PVC")}


def name(file):
    """'20260616-02 bouteille jus de pomme2 532 nm' -> 'bouteille jus de pomme'"""
    return re.sub(r"\d*$", "", re.sub(r"\s*\d{3}\s?nm.*$| IR\+RAMAN.*$", "", file.split(" ", 1)[1])).strip()


def table(channel):
    d = pd.read_csv(RAW / SID / FILES[channel], sep=";", dtype=str)
    axis = [c for c in d.columns if re.fullmatch(r"\d+(,\d+)?", c)]
    y = np.column_stack([d[c].str.replace(",", ".").to_numpy(float) for c in axis])
    return d.drop(columns=axis), np.array([float(c.replace(",", ".")) for c in axis]), y


def chosen(y):
    """Row numbers to keep of one run, and how many points were passed over."""
    z = y - y.mean(1, keepdims=True)
    z /= np.linalg.norm(z, axis=1, keepdims=True) + 1e-12
    like = np.flatnonzero(z @ (m := np.median(z, 0)) / np.linalg.norm(m) >= 0.5)
    return like[np.unique(np.linspace(0, len(like) - 1, min(PER_RUN, len(like))).round().astype(int))], len(y) - len(like)


@adapter(SID)
def _(s):
    for channel, f in FILES.items():
        d, x, y = table(channel)
        for (file, laser), i in d.groupby(["File", "ProbeLaser"], sort=False).indices.items():
            keep, odd = chosen(y[i])
            thing = OBJECTS[name(file)]
            plastic = d.Analyte[i[0]]
            assert d.Analyte[i].nunique() == 1
            cls = {"LDPE": "LDPE", "HDPE": "HDPE"}.get(thing.split(",")[0], CLASS[plastic])
            how = dict(laser_nm=int(laser[:3]), points_in_run=len(i), points_unlike_their_run=odd, support="calcium fluoride window", note="single points of one object; signal height already scaled in the file")
            how |= dict(mode="photothermal", geometry="optical photothermal infrared microscope, copropagating beams") if channel == "infrared" else {}
            for k in i[keep]:
                put(s, cls, f"{plastic}, {thing}" if not thing.startswith(cls[:2]) else thing, channel, x, y[k], instrument="mIRage LS (Photothermal Spectroscopy Corp.)", sample=thing, raw_file=f"{f}::{file}::{d.Measurement[k]}", cond=how,
                    kind="photothermal signal, scaled" if channel == "infrared" else "intensity, scaled")


def main(source, target):
    (RAW / SID).mkdir(parents=True, exist_ok=True)
    for f in FILES.values():
        shutil.copyfile(Path(source) / f, RAW / SID / f)
    print(build(SID, force=True))
    t = Path(target)
    for p in ("corpus", "licence_records", "code"):
        (t / p).mkdir(parents=True, exist_ok=True)
    d = pd.read_parquet(OUT / f"{SID}.parquet")
    a = json.load(open(ROOT / f"data/licences/{SID}.json"))["data"]["attributes"]
    x = next(r for r in a["rightsList"] if r.get("rightsIdentifier"))
    info = dict(title=a["titles"][0]["title"], authors=[c["name"] for c in a["creators"]], url=SETS[SID]["url"], paper=None, laboratory="DImaCell imaging platform, Dijon", licence_id=SETS[SID]["licence_id"],
                quote=f'DataCite record of the DOI: "{x["rights"]}" ({x["rightsUri"]})', public_ok=False, measured=True, counts=d.measurement_type.value_counts().to_dict())
    json.dump({SID: info}, open(t / "sources.json", "w"), indent=1, ensure_ascii=False)
    shutil.copyfile(OUT / f"{SID}.parquet", t / "corpus" / f"{SID}.parquet")
    shutil.copyfile(ROOT / f"data/licences/{SID}.json", t / "licence_records" / f"{SID}.json")
    shutil.copyfile(__file__, t / "code/plastics_optir.py")
    print(d.groupby(["measurement_type", "material_label"]).agg(n=("record_id", "size"), objects=("sample_id", "nunique")).to_string())
    print(d.material_raw.unique())


if __name__ == "__main__":
    from agents.plastics_optir import main as run
    run(*sys.argv[1:])
