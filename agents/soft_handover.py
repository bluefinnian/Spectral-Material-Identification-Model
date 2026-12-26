"""Write the soft-materials additions for the next corpus version into the shared project folder.

usage: python -m agents.soft_handover <v5 corpus folder> <target folder>
Writes corpus/<source>.parquet, dma.parquet, sources.json, SOURCES.md, census.csv, classes.csv, relabel_v5.csv, diffraction_type.csv, licence_records/, raw/, code/.
The spectra stay out of the public repository; only this code and the licence records are in it.
"""
import glob, json, re, shutil, sys
from pathlib import Path

import pandas as pd

from .harvest import OUT, RAW, ROOT
from .soft_materials import CLASSES, SOFT, dma

# Who measured, as the deposit states it. "?" marks what the deposit leaves open.
LAB = {
    "tapes_dubai": "United Arab Emirates University", "adh_ep5089_dsc": "Clemson University, automotive engineering", "adh_ep5089_dma": "Clemson University, automotive engineering",
    "adh_paleo_tga": "Kozowyk and Poulis, prehistoric adhesives (?)", "adh_prisma": "Swedish National Heritage Board", "adh_cyanoacrylate": "Clausthal University of Technology",
    "adh_dicy_epoxy": "Hesabi, Salimi, Beheshty, latent accelerator study (?)", "tapes_xrd": "University of Bayreuth", "wood_nonwood_plasma": "University of Ljubljana",
    "paint_acrylic_bilbao1": "University of the Basque Country", "paint_acrylic_bilbao2": "University of the Basque Country", "lacquer_nitrocellulose": "Swedish National Heritage Board",
    "paint_photocurable": "Riga Technical University", "paint_oil_cadmium": "CNR and University of Perugia", "paint_oil_oslo": "University of Oslo and Nasjonalmuseet", "lacquer_kuancai": "Liu, Kuancai lacquer study (?)",
    "coating_wood_weathering": "Kyoto University", "coating_radical_scavenger": "Masaryk University and Clausthal University of Technology", "tyre_pyrolysis": "Universidad del Bio Bio",
    "silicone_curing": "Jalkanen, silicone curing study (?)", "tpae_pa1012": "Zeng and Luo, polyamide elastomer study (?)", "myrcene_vitrimer": "McGill University", "cf_lmpaek": "Technische Universitat Braunschweig",
    "adh_blade_dma": "EPFL", "adh_epoxy_aging_dma": "Guangxi University", "sbr_membrane_dma": "KFB Polska", "pla_hemp": "Arnold and Smith, printed hemp composites (?)", "wood_beech_oak": "Bader, Nemeth, Sandak and Sandak (?)",
    "wood_pulp_tga": "University of Pretoria", "wood_myrtle": "University of Tasmania", "wood_amazon_nir": "Universidade Federal de Lavras and partners", "wood_historical": "Hui Zhang, historical wood study (?)",
    "wood_coir_silk": "Muroran Institute of Technology", "collagen_carp": "Yilmaz, carp scale study (?)", "keratin_feathers": "Annamalai University", "textile_fibres_kcl": "King's College London, forensic science",
    "hemp_thailand": "Rajamangala University of Technology Lanna", "coffee_husk_lignin": "Ho Chi Minh City University of Technology",
    "blade_gfrp_tga": "National Technical University of Athens, R-NanoLab (?)", "pla_jute": "Shaoxing University", "wood_acetylated": "Natural Resources Institute Finland", "wood_rot_nir1": "Natural Resources Institute Finland",
    "wood_rot_nir2": "Natural Resources Institute Finland", "wood_fire": "University of Ljubljana", "wood_glulam_nir": "InnoRenew CoE", "wood_waste_nir": "University of Copenhagen", "wood_pine_raman": "Aalto University",
    "wood_minicor": "Lund University", "wood_medieval": "Swedish National Heritage Board", "wood_mycelium": "Czech University of Life Sciences Prague", "bamboo_naoh": "Zhejiang Academy of Forestry", "bamboo_zno": "Zhejiang Academy of Forestry",
    "lignin_organosolv": "Aristotle University of Thessaloniki", "lignin_kraft_fractions": "TU Bergakademie Freiberg", "lignin_carbon_precursor": "University of Limerick", "lignin_poznan": "Poznan University of Technology", "pulp_kraft": "Abo Akademi University",
    "leather_vasa2": "Swedish National Heritage Board", "textiles_workwear_nir": "Sormunen and Mahlamaki, OpenTextile-NIR (?)", "silk_weighted": "University of Ljubljana", "hemp_nanocellulose": "Politecnico di Torino",
    "hemp_antibacterial": "Chinese Academy of Agricultural Sciences", "jute_geotextile": "Jawaharlal Nehru Government Engineering College", "textiles_archaeological": "CNRS IPANEMA",
    "hair_yarn_leeds": "University of Leeds", "hemp_wool_leeds": "University of Leeds", "silk_cellulose_leeds1": "University of Leeds", "silk_cellulose_leeds2": "University of Leeds",
    "collagen_bovine_ftir": "Gdansk University of Technology", "collagen_fish_ftir": "Gdansk University of Technology", "collagen_bovine_thermal": "Gdansk University of Technology", "collagen_fish_thermal": "Gdansk University of Technology",
    "keratin_gdansk": "Gdansk University of Technology", "plastics_tga_gdansk": "Gdansk University of Technology", "adh_morin_cave": "TU Delft and University of Cantabria", "coating_latex_dsc": "TU Delft", "nbr_standrews": "University of St Andrews", "rubber_carbon_fabric": "Raji S and others, jute carbon fabric study (?)", "wood_nir_ningbo": "Ningbo University", "hide_tanning_scidb": "Qiqihar University", "epoxy_pes_scidb": "Wu and Zhang, toughened epoxy study (?)",
}
# Keep each group on one side of a split.
SAME_LAB = [("paint_acrylic_bilbao1", "paint_acrylic_bilbao2"), ("adh_prisma", "lacquer_nitrocellulose", "wood_medieval", "leather_vasa2"), ("adh_ep5089_dsc", "adh_ep5089_dma"), ("adh_paleo_tga", "adh_morin_cave"), ("adh_cyanoacrylate", "coating_radical_scavenger", "wood_nonwood_plasma", "wood_fire", "silk_weighted"),
            ("wood_acetylated", "wood_rot_nir1", "wood_rot_nir2", "wood_pine_raman"), ("wood_beech_oak", "wood_glulam_nir"), ("bamboo_naoh", "bamboo_zno"), ("hair_yarn_leeds", "hemp_wool_leeds", "silk_cellulose_leeds1", "silk_cellulose_leeds2"),
            ("collagen_bovine_ftir", "collagen_fish_ftir", "collagen_bovine_thermal", "collagen_fish_thermal", "keratin_gdansk", "plastics_tga_gdansk")]


def deposit(sid):
    """Title, authors, link and the licence as the deposit's own record words it."""
    s, folder = SOFT[sid], ROOT / "data/licences"
    if s["kind"] == "zenodo":
        d = json.load(open(folder / f"zenodo_{s['rec']}.json"))
        m = d["metadata"]
        return m["title"], [c["name"] for c in m["creators"]], f"https://doi.org/{d['doi']}", 'Zenodo record: "license": ' + (json.dumps(m["license"]) if "license" in m else "none; the record states no licence")
    if s["kind"] == "figshare":
        d = json.load(open(folder / f"figshare_{s['rec']}.json"))
        lic = d["license"]
        quote = f'figshare record: "{lic["name"]}" ({lic["url"]})'
        if not lic["name"]:
            r = json.load(open(folder / f"{sid}_datacite.json"))["data"]["attributes"]["rightsList"][0]
            quote = f'figshare\'s own interface gives no licence; the DOI record it registered at DataCite says "{r["rights"]}" ({r["rightsUri"]})'
        return d["title"], [a["full_name"] for a in d["authors"]], f"https://doi.org/{d['doi']}", quote
    d = json.load(open(folder / f"{sid}.json"))
    if s["kind"] == "doi" and "license" in d:  # 4TU gives its own record, in figshare's form
        return d["title"], [a["full_name"] for a in d["authors"]], s["url"], f'4TU.ResearchData record: "{d["license"]["name"]}" ({d["license"]["url"]})'
    if s["kind"] == "doi":
        a = d["data"]["attributes"]
        x = (a["rightsList"] or [{}])[0]
        quote = f'the deposit\'s page: {d["page_quote"]}' if "page_quote" in d else f'DataCite record of the DOI: "{x["rights"]}" ({x["rightsUri"]})'
        return a["titles"][0]["title"], [c["name"] for c in a["creators"]], s["url"], quote
    if s["kind"] == "mendeley":
        lic, doi = d["data_licence"], d["doi"]
        return d["name"], [f"{c.get('first_name', '')} {c.get('last_name', '')}".strip() for c in d["contributors"]], f"https://doi.org/{doi['id'] if isinstance(doi, dict) else doi}", f'Mendeley Data: "{lic["full_name"]}": "{lic["description"]}" ({lic["url"]})'
    v = d["data"]["latestVersion"]
    f = {x["typeName"]: x["value"] for x in v["metadataBlocks"]["citation"]["fields"]}
    return f["title"], [a["authorName"]["value"] for a in f["author"]], "https://doi.org/" + s["doi"].removeprefix("doi:"), f'Dataverse record: "license": "{v["license"]["name"]}" ({v["license"]["uri"]})'


def main(v5, target):
    t = Path(target)
    for sub in ("corpus", "licence_records", "raw", "code"):
        (t / sub).mkdir(parents=True, exist_ok=True)
    curves = dma()
    parts, info = [], {}
    for sid, s in SOFT.items():
        built = OUT / f"{sid}.parquet"
        n_dma = int((curves.source_id == sid).sum())
        if not (built.exists() or n_dma):
            continue
        title, authors, url, quote = deposit(sid)
        counts = {"DMA": n_dma} if n_dma else {}
        if built.exists():
            d = pd.read_parquet(built)
            shutil.copyfile(built, t / "corpus" / built.name)
            counts |= d.measurement_type.value_counts().to_dict()
            parts.append(d.drop(columns=["axis", "values"]).assign(laboratory=LAB[sid]))
        info[sid] = dict(title=title.strip(), authors=authors, url=url, laboratory=LAB[sid], licence_id=s["licence_id"], quote=quote, public_ok=s.get("public_ok", True), measured=True, counts=counts,
                         same_laboratory=[x for g in SAME_LAB if sid in g for x in g if x != sid])
        curves.loc[curves.source_id == sid, "authors"] = "; ".join(authors)
        curves.loc[curves.source_id == sid, "url"] = url
        curves.loc[curves.source_id == sid, "laboratory"] = LAB[sid]
        for f in glob.glob(str(ROOT / "data/licences" / (f"{s['kind']}_{s['rec']}.json" if s["kind"] in ("zenodo", "figshare") else f"{sid}*.json"))) + glob.glob(str(ROOT / f"data/licences/{sid}_datacite.json")):
            shutil.copyfile(f, t / "licence_records" / Path(f).name)
        for f in (RAW / sid).iterdir():
            (t / "raw" / sid).mkdir(exist_ok=True)
            if f.is_file() and not ((t / "raw" / sid / f.name).exists() and (t / "raw" / sid / f.name).stat().st_size == f.stat().st_size):
                shutil.copyfile(f, t / "raw" / sid / f.name)
    curves.to_parquet(t / "dma.parquet", index=False)
    a = pd.concat(parts, ignore_index=True)
    assert not a.simulated_flag.any() and a.record_id.is_unique
    json.dump(info, open(t / "sources.json", "w"), indent=1, ensure_ascii=False)
    with open(t / "SOURCES.md", "w") as f:
        f.write(f"# Sources of the soft-materials additions\n\n{len(info)} deposits, all measured, none simulated. The licence is quoted from the deposit's own record. "
                f"{sum(i['public_ok'] for i in info.values())} may go in a public repository with credit (the CC BY-NC ones for non-commercial use only); the others are marked. \"(?)\" after a laboratory: the deposit names people, not an institution.\n")
        for sid, i in info.items():
            f.write(f"\n## {sid}\n- {i['title']}\n- {i['url']}\n- Authors: {'; '.join(i['authors'])}\n- Laboratory: {i['laboratory']}" + (f" (same laboratory as {', '.join(i['same_laboratory'])}: keep together in a split)" if i["same_laboratory"] else "")
                    + f"\n- Licence: {i['licence_id']}. {i['quote']}\n- May go public: {'yes, with credit' if i['public_ok'] else 'NO, training only'}\n- Read: {', '.join(f'{n} {k}' for k, n in i['counts'].items())}\n")
    a = a.assign(technique=a.measurement_type)
    g = a.groupby(["material_family", "material_label", "technique"]).agg(records=("source_id", "size"), sources=("source_id", "nunique"), laboratories=("laboratory", lambda x: "; ".join(sorted(set(x))))).reset_index()
    g.to_csv(t / "census.csv", index=False)

    held = pd.concat([pd.read_parquet(p, columns=["record_id", "source_id", "material_raw", "material_label", "material_family", "measurement_type", "mixture_kind"]) for p in sorted(glob.glob(f"{v5}/*.parquet"))], ignore_index=True)
    pool = held[held.material_label.isin(["other polymer", "unmapped", "pigment or paint", "other crystalline"]) & ~(held.source_id.eq("rruff"))]
    rows, moves = [], []
    for order, (c, (fam, pat)) in enumerate(CLASSES.items(), 1):
        new = a[a.material_label == c]
        hit = pool[pool.material_raw.astype(str).str.contains(pat, case=False, regex=True)].assign(proposed_label=c, proposed_family=fam)
        moves.append(hit)
        rows.append(dict(proposed_class=c, order=order, family=fam, pattern=pat, new_records=len(new), new_sources=new.source_id.nunique(), new_laboratories=new.laboratory.nunique(), techniques="; ".join(sorted(new.technique.unique())),
                         v5_records=len(hit), v5_sources=hit.source_id.nunique(), v5_techniques="; ".join(sorted(hit.measurement_type.unique()))))
    pd.DataFrame(rows).to_csv(t / "classes.csv", index=False)
    pd.concat(moves).drop_duplicates("record_id").to_csv(t / "relabel_v5.csv", index=False)
    x = a[a.technique == "xrd"]
    c = x.conditions.map(json.loads)
    x.assign(method="powder", specimen=x.form.fillna("").map(lambda v: "powder" if v == "powder" else "not stated"), wavelength_A=c.map(lambda v: v.get("wavelength_A")), radiation=c.map(lambda v: v.get("radiation", "")),
             basis="a curve of intensity against angle from a powder diffractometer; not single crystal")[["record_id", "source_id", "method", "specimen", "wavelength_A", "radiation", "basis"]].to_csv(t / "diffraction_type.csv", index=False)
    for f in ("soft_materials.py", "soft_handover.py", "version4.py"):
        shutil.copyfile(ROOT / "agents" / f, t / "code" / f)
    print(len(a), "records", len(parts), "sources;", len(curves), "DMA curves;", len(info), "deposits;", len(pd.concat(moves).drop_duplicates('record_id')), "v5 records to relabel")


if __name__ == "__main__":
    main(*sys.argv[1:])
