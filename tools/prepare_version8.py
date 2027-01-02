"""Bring the sets collected for version 8 into the layout agents/handover.py reads, and write one credit entry per source.

usage: python -I tools/prepare_version8.py ADDITIONS_FOLDER DATACITE.json

Copies to data/raw/handover/<set>/corpus/<source>.parquet and diffraction_type.csv, and extends data/handover_sources.json and data/metals_third.json.
No number and no label is changed here: that is agents/version8.py. ADDITIONS_FOLDER holds one folder per set; DATACITE.json holds {source: title, authors} of the deposits whose reader wrote no sources.json.
"""
import hashlib, json, re, shutil, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ADD, CITE = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
TO = ROOT / "data/raw/handover"
LAID_OUT = ["inorganics_6", "inorganics_7", "biology", "downloads_1230", "downloads_0101", "csiro_mir"]
MERGED = {"open_0101": "open_0101", "thermal_0101": "thermal_0101", "thermal_0101b": "thermal_0101b", "thermal_0102": "thermal", "second_sources_0102": "second_sources_0102", "second_sources_0102b": "second_sources_0102b"}
GD = "Gdansk University of Technology"
LAB = {  # laboratory of a source whose reader left it to the README; None: the deposit does not say
    "sediment_toffolo": "CENIEH, Burgos (Toffolo)", "bitumen_pmb_warsaw": "Warsaw University of Technology (Krol)", "bnt_bt_novisad": "University of Novi Sad", "serpentine_swir": "Institut de physique du globe de Paris",
    "serpentine_kii": "Geological Survey of Japan and Nagoya University", "carbon_activated_bam": "BAM Berlin (Dittmann)", "geo_reference_wu": None, "clay_activation_bath": "University of Bath (Marsh)", "plastics_raghav": None,
    "pu_pcm_gdansk": GD + " (polymer technology)", "pu_selfhealing_delft": "Delft University of Technology (Garcia)", "pu_electrospun_bologna": "University of Bologna", "pu_mdf_poznan": "Poznan University of Technology (Barczewski, Hejna)",
    "pu_hardsegment_model": None, "graphite_intercalated_liberec": "Technical University of Liberec", "biochar_hilber": "Ithaka Institute", "sioc_fibre_kansas": "Kansas State University (Singh)",
    "pur_pir_algae_gdansk": GD + " (polymer technology)", "pur_pir_biopolyol_gdansk": GD + " (polymer technology)", "pu_wood_gdansk": GD + " (polymer technology)",
    "pvc_cnt_deposita": "Santa Catarina State University (Pezzin)", "pdms_crosslinker_dtu": "Technical University of Denmark (Skov)", "pmma_cast_tubs": "TU Braunschweig (Zehfuss)", "pmma_black_tubs": "TU Braunschweig (Zehfuss)",
    "epoxy_rtm6_cf": "Fraunhofer IGCV, Augsburg", "epoxy_floor_wroclaw": "Wroclaw University of Science and Technology (Sadowski)", "pu_chain_ext_strathclyde": "University of Strathclyde (Liggat)", "pu_soy_ufabc": "Federal University of ABC (Bianchi)",
    "portland_hydration_yhwn": None, "brick_clay_dtu": "Technical University of Denmark (Ottosen)", "coesite_sudetes": "University of Wroclaw and Charles University", "fluorographite_olomouc": "Palacky University Olomouc",
    "cspbbr3_tum_raman": "Technical University of Munich (Egger)", "ws2_cvd_bath": "University of Bath (Bending)", "cspbbr3_cells_bath": "University of Bath (Cameron)", "lfp_naion_tuberlin": "Technische Universitaet Berlin (Praetz)",
    "minerals_reflect": "University of Sannio (Mercurio)"}
# the README names more people than the deposit's DataCite record
MORE_AUTHORS = {"carbon_activated_bam": ["Daniel Dittmann", "et al."], "pur_pir_algae_gdansk": ["Adrian Olejnik", "Paulina Kosmela", "Łukasz Piszczyk"], "pur_pir_biopolyol_gdansk": ["Adam Olszewski", "Paulina Kosmela", "Łukasz Piszczyk"],
                "pu_wood_gdansk": ["Adam Olszewski", "Paulina Kosmela", "Łukasz Piszczyk"], "epoxy_floor_wroclaw": ["Kamil Krzywiński", "Łukasz Sadowski", "Roman Fedoruk", "Sieradzki"]}
CC0 = {"bnt_bt_novisad", "coesite_sudetes", "sioc_fibre_kansas"}


def turn(name):
    return " ".join(name.split(", ", 1)[::-1]).strip()


def second_sources(md):
    """{source: credit} out of '## source: counts' blocks with one line for each deposit."""
    out = {}
    for block in re.split(r"^## ", md, flags=re.M)[1:]:
        sid = block.split(":", 1)[0].strip()
        got = re.findall(r"^- (.+?)\. (\S.*?)\. (https?://\S+) \. (CC BY 4\.0|CC0 1\.0) \((.*)\)\.\s*$", block, re.M)
        assert got, block[:300]
        names = list(dict.fromkeys(turn(a) for g in got for a in g[0].split("; ")))
        out[sid] = dict(title=" / ".join(dict.fromkeys(g[1] for g in got)), authors=names, url=got[0][2], other_urls=[g[2] for g in got[1:]], licence_id={"CC BY 4.0": "CC-BY-4.0", "CC0 1.0": "CC0-1.0"}[got[0][3]], quote=f"{got[0][3]}: {got[0][4]}")
    return out


GROUP = {  # named so that one laboratory is one string
    **dict.fromkeys(["mxene_zut_szczecin", "mose2_boron_zut", "mos2_boron_zut", "ws2_go_zut", "tio2_sio2_zut", "cement_bi2o3_zut"], "West Pomeranian University of Technology, Szczecin (Mijowska)"),
    **dict.fromkeys(["he_orthoniobate_gdansk", "he_perovskite_gdansk", "lsfm_gdansk", "sfm_sta_gdansk", "v2o5_film_ht_gdansk", "v2o5_thermal_gdansk"], GD + " (solid state physics)"),
    **dict.fromkeys(["mo2ga2c_gdansk", "v2ctx_ni_gdansk"], GD + " (Wysocka)"), "pla_cb_gdansk": GD + " (polymer technology)"}


def main():
    info = json.loads((ROOT / "data/handover_sources.json").read_text())
    sets = [*LAID_OUT, *MERGED, "minerals_reflect_0102"]
    info = {k: v for k, v in info.items() if v["set"] not in sets}
    before = len(info)
    for s in sets:
        shutil.rmtree(TO / s, ignore_errors=True)
        (TO / s / "corpus").mkdir(parents=True)
    for s in LAID_OUT:
        for sid, v in json.loads((ADD / s / "sources.json").read_text()).items():
            f = ADD / s / "corpus" / f"{sid}.parquet"
            if not f.exists():  # its curves are in a side table only
                print("no corpus file", s, sid)
                continue
            if sid in ("bio_collagen_gdansk", "ox_nio_odh"):  # copies of sources of version 7, see agents/version8.py
                continue
            shutil.copyfile(f, TO / s / "corpus" / f.name)
            a = v.get("authors")
            lab = v.get("laboratory")
            info[sid] = dict(title=v.get("title"), authors=[turn(x) for x in (a if isinstance(a, list) else str(a).split("; "))], laboratory=None if "not stated" in str(lab) else lab, licence_id=v.get("licence_id") or v["licence"], url=v["url"], quote=v["quote"],
                             public_ok=bool(v["public_ok"]), same_laboratory=v.get("same_laboratory") or [], set=s)
        if (ADD / s / "diffraction_type.csv").exists():
            shutil.copyfile(ADD / s / "diffraction_type.csv", TO / s / "diffraction_type.csv")
    second = second_sources((ADD / "second_sources_0102/SOURCES.md").read_text())
    for s, name in MERGED.items():
        d = pd.read_parquet(ADD / s / f"{name}.parquet")
        for sid, g in d.groupby("source_id"):
            g.to_parquet(TO / s / "corpus" / f"{sid}.parquet", compression="zstd", index=False)
            lic = g.licence_id.iloc[0]
            if sid in second:
                v = second[sid]
                assert v["licence_id"] == lic, (sid, lic, v)
                v = v | dict(laboratory=GROUP.get(sid))
            else:
                v = credit(sid, lic)
            info[sid] = v | dict(public_ok=True, set=s)
        x = d[d.measurement_type.eq("xrd")]
        if len(x):
            kind = x.conditions.map(lambda c: json.loads(c).get("diffraction_type") or "powder")
            x.assign(method="powder", specimen=["powder" if k == "powder" else "solid" for k in kind], basis="read from the deposit: " + kind)[["record_id", "source_id", "method", "specimen", "basis"]].to_csv(TO / s / "diffraction_type.csv", index=False)
    minerals()
    info["minerals_reflect"] = credit("minerals_reflect", "CC-BY-4.0") | dict(public_ok=True, set="minerals_reflect_0102")
    (ROOT / "data/handover_sources.json").write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n")
    print(before, "sources before,", len(info), "now")
    metals()


def credit(sid, lic):
    c = CITE[sid]
    assert lic == ("CC0-1.0" if sid in CC0 else "PDDL-1.0" if sid == "carbon_activated_bam" else "CC-BY-4.0"), (sid, lic)
    said = [r for r in c["rights"] if r and "openAccess" not in r and "Open Access" not in r and "Copyright" not in r]
    return dict(title=c["title"], authors=MORE_AUTHORS.get(sid) or [turn(a) for a in c["authors"]], laboratory=LAB[sid], licence_id=lic, url="https://doi.org/" + c["doi"], quote="record of the deposit: " + (said[0] if said else "licence link creativecommons.org/licenses/by/4.0"))


def minerals():
    """One file per spectrum in the schema of the corpus; the name as the file gives it. Classes are in agents/version8.py."""
    d = pd.read_parquet(ADD / "minerals_reflect_0102/minerals.parquet")
    rows = []
    for r in d.itertuples():
        x, y = np.asarray(r.axis, "f4"), np.asarray(r.values, "f4")
        o = np.argsort(x, kind="stable")
        x, y = x[o], y[o]
        k = -(-len(x) // 8192)
        name = r.original_name or r.file
        h = hashlib.sha256(x.tobytes() + y.tobytes()).hexdigest()[:20]
        rows.append(dict(record_id=f"minerals_reflect:{h}", material_label="unmapped", material_family="unmapped", measurement_type="infrared", axis=x[::k], values=y[::k], instrument="infrared spectrometer, model not stated (Sannio)", sample_id=None,
                         source_id="minerals_reflect", licence_id="CC-BY-4.0", simulated_flag=False, retrieved_at="2027-01-02T00:00:00Z", material_raw=name, label_basis="known_material", components=None, mixture_kind=None, axis_unit="cm-1", value_kind=r.stored_as,
                         conditions=json.dumps({"file": name, "stored_as": r.stored_as}), raw_file=f"minerals_reflect/{r.file}", n_points_raw=len(x), phase=None, form=None, solvent=None, temperature_C=None, preparation=None, paper=None, grade=None))
    d = pd.DataFrame(rows)
    print("minerals:", len(d), "spectra,", int(d.record_id.duplicated().sum()), "exact copies dropped")
    d.drop_duplicates("record_id").to_parquet(TO / "minerals_reflect_0102/corpus/minerals_reflect.parquet", compression="zstd", index=False)


def metals():
    """The metals table as a whole replaces the one of version 7: its first rows are the same, which is checked."""
    old, new = (pd.read_parquet(p, columns=["record_id", "source_id", "alloy", "laboratory"]) for p in (ROOT / "data/raw/metals_xrd/xrd.parquet", ADD / "metals/xrd.parquet"))
    if len(old) < len(new):
        assert new.record_id[:len(old)].tolist() == old.record_id.tolist()
        shutil.copyfile(ADD / "metals/xrd.parquet", ROOT / "data/raw/metals_xrd/xrd.parquet")
    third = json.loads((ROOT / "data/metals_third.json").read_text())
    md = (ADD / "metals/SOURCES.md").read_text().split("## For version 8", 1)[1]
    md = re.split(r"^## ", md, flags=re.M)[0]
    for dep, text in re.findall(r"^- \*\*(\w+)\*\* \([^)]*\): (.*)$", md, re.M):
        url = re.search(r"https?://[^\s,]+", text)[0]
        names, title = re.match(r'(.+?),? ?(?:\d{4})?, "(.+)", ', text).groups()
        lab = new.laboratory[new.source_id.eq(dep)]
        assert len(lab) and "CC BY 4.0" in text, dep
        third[dep] = dict(url=url, licence_id="CC-BY-4.0", public_ok=True, quote="CC BY 4.0, as read from the deposit's record by the metals search", authors=names, title=title, laboratory=lab.iloc[0])
    (ROOT / "data/metals_third.json").write_text(json.dumps(third, ensure_ascii=False, indent=1) + "\n")
    print(len(third), "metal deposits with credits;", len(new), "patterns in the table")


main()
