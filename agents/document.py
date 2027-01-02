"""Write data/SOURCES.md, schema/record.schema.json, reports/unmapped_labels.csv and reports/label_map.csv from what is on disk.

usage: python -m agents.document
"""
import datetime as dt, hashlib, json, re, sqlite3
import pandas as pd

from .harvest import OUT, RAW, ROOT, SCHEMA
from .registry import SOURCES
from .version4 import NOT_STATED  # also adds the sources of version 4
from . import gaps6, handover, version5, version6, version7, version8  # noqa: F401  adds the sources of versions 5 to 8

LIC = ROOT / "data/licences"
COD_QUOTE = "All data in the {} and the database itself are dedicated to the public domain and licensed under the CC0 License ."


def quote(sid, s):
    """(licence words exactly as the source gives them, where they were read)"""
    k = s["kind"]
    if s["licence_id"] == NOT_STATED:
        return "none found; used for training only, under the project owner's decision of 2026-12-25, and never shared", "record page"
    if k == "figshare" and (doi := LIC / f"figshare_{s['rec']}_datacite.json").exists():  # the figshare API gives no licence for these
        return '"rightsIdentifier": ' + json.dumps(json.loads(doi.read_text())["rightsList"][0]["rightsIdentifier"]), "DataCite record of the DOI"
    if k == "zenodo":
        m = json.loads((LIC / f"zenodo_{s['rec']}.json").read_text())["metadata"]
        q = '"license": ' + json.dumps(m["license"])
        if m["license"]["id"].startswith("other"):  # Zenodo's "other": the words are in the description
            t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>|&nbsp;", " ", m["description"]))
            q += " and " + re.search(r"All materials are licensed.*?(?:/ )", t)[0].strip()
        return q, "Zenodo record API"
    if k == "dataverse":
        t = json.dumps(json.loads((LIC / f"{sid}.json").read_text()))
        return re.search(r'"license": \{"name": "[^"]*", "uri": "[^"]*"', t)[0] + "}", "Dataverse API"
    if k == "mendeley":
        d = json.loads((LIC / f"{sid}.json").read_text())["data_licence"]
        return f"{d['short_name']}, {d['url']}", "Mendeley Data API"
    if k == "dspace":
        m = json.loads((LIC / f"{sid}.json").read_text())["metadata"]
        return "; ".join(f"{a}: {v[0]['value']}" for a, v in m.items() if "rights" in a), "repository record"
    if sid.startswith("metal_"):
        return "as copied into the metals table from the deposit's record", "agents/metals.py"
    if k in ("cod", "rod"):
        q = COD_QUOTE.format(k.upper())
        page = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", (LIC / f"{sid}.html").read_text()))
        assert q in page, sid
        return q, "site front page"
    if k == "sciencebase":
        t = json.dumps(json.loads((LIC / f"{sid}.json").read_text()))
        return re.search(r'"rightsIdentifier": "[^"]*"', t)[0], "DataCite record of the DOI"
    if k == "web":
        t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>|&nbsp;", " ", next(LIC.glob(f"{sid}_licence.*")).read_text()))
        return re.search(s["quote_rx"], t)[0], s["licence_from"]
    if k == "hf":
        return re.search(r"^license: .*$", (LIC / f"{sid}_README.md").read_text(), re.M)[0], "dataset card"
    if k == "pmc":
        d = json.loads((LIC / f"{sid}.json").read_text())
        return f"license_code: {d['license_code']}", "PubMed Central record of the article"
    if k == "part":
        db = sqlite3.connect(f"file:{next((RAW / 'lugh').glob('*.sqlite'))}?mode=ro", uri=True)
        r = db.execute("select distinct s.licence, d.value from spectra s left join details d on d.spectrum_id = s.id and d.key = 'original_licence' "
                       "where s.attribution = ?", (s["contributor"],)).fetchall()
        return "; ".join(f"licence: {a}" + (f", original_licence: {b}" if b else "") for a, b in r), "fields of each spectrum in the Lugh library"
    return s.get("quote", "see " + s["url"]), "publication"


def credits():
    """Who made each set: the attribution that CC BY asks for."""
    more = json.loads((ROOT / "data/credits.json").read_text())
    L = ["", "## Credits", "", "Authors, title, address and licence of every set used. We changed all of them in the same way: read into one common format, long curves thinned, material labels added; no author has endorsed this work.", "",
         "| source_id | authors | title | link | licence |", "|" + "---|" * 5]
    clean = lambda t: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", str(t))).replace("|", "/").strip()  # noqa: E731
    for sid, s in SOURCES.items():
        if s["status"] != "cleared":
            continue
        a, t = s.get("authors") or more.get(sid, {}).get("authors"), s.get("title") or more.get(sid, {}).get("title")
        a = a.split("; ") if isinstance(a, str) else a or []
        a = [clean(" ".join(x.split(", ", 1)[::-1])) for x in a]
        L.append(f"| {sid} | {', '.join(a[:8]) + (' et al.' if len(a) > 8 else '') if a else 'see link'} | {clean(t or 'see link')} | {s['url']} | {s['licence_id']} |")
    return L


def sources_md(counts):
    man = pd.DataFrame(map(json.loads, (ROOT / "data/manifest.jsonl").read_text().splitlines()))
    L = ["# Sources", "", f"Generated {dt.date.today()} by `python -m agents.document`. Licence words are copied from the source's own record, saved under "
         "`data/licences/`. The set checksum is the SHA-256 of the sorted per-file SHA-256 values; every single file's URL, size and checksum is in "
         "`data/manifest.jsonl`.", "",
         "Records marked CC-BY-NC-4.0 or NC-authors-terms may be used for this non-commercial project but not in anything sold. "
         "`dsc_al6xxx` is under GPL-3.0-or-later, which is unusual for data: redistributing it means passing the same licence on.", "",
         "## Used", "", "| source_id | url | licence_id | licence, verbatim | read from | downloaded | files | bytes | records in corpus | set checksum (SHA-256) |", "|" + "---|" * 10]
    for sid, s in SOURCES.items():
        if s["status"] != "cleared":
            continue
        m = man[man.source_id == s.get("part_of", sid)]
        q, where = quote(sid, s)
        ck = hashlib.sha256("".join(sorted(m.sha256)).encode()).hexdigest() if len(m) else "-"
        n = counts.get(sid)
        L.append(f"| {sid} | {s['url']} | {s['licence_id']} | {q.replace('|', '/')} | {where} | {m.retrieved_at.min()[:10] if len(m) else '-'} | {len(m)} | {m.bytes.sum():,} | "
                 f"{n if n else '0, ' + s['note']} | `{ck}` |")
    L += credits()
    kv = pd.read_csv(ROOT / "data/papers/known_values_papers.csv")
    L += ["", "## Papers read for the table of known values", "", f"{len(kv)} open papers from PubMed Central gave the values read from papers. Only numbers were taken, no text or figures. Each paper's DOI, licence, URL, size and SHA-256 is in "
          "`data/papers/known_values_papers.csv`. By licence: " + ", ".join(f"{k} {v}" for k, v in kv.licence_id.value_counts().items()) + ".", "",
          "Papers with a no-derivatives licence or none stated were skipped."]
    L += ["", "## Anchors, not training data", "", "| source_id | url | licence_id | note | file checksums (SHA-256) |", "|---|---|---|---|---|"]
    s = SOURCES["nist_srm"]
    ck = "<br>".join(f"{p.name} `{hashlib.sha256(p.read_bytes()).hexdigest()}`" for p in sorted((RAW / "nist_srm").glob("*.pdf")))
    L.append(f"| nist_srm | {s['url']} | {s['licence_id']} | {s['reason']} | {ck} |")
    L += ["", "## Looked at and not used", "", "Nothing from these is in the corpus.", "", "| source_id | url | licence | why |", "|---|---|---|---|"]
    L += [f"| {k} | {s['url']} | {s['licence_id']} | {s['reason']} |" for k, s in SOURCES.items() if s["status"] == "held"]
    (ROOT / "data/SOURCES.md").write_text("\n".join(L) + "\n")


DESC = {
    "record_id": "source_id plus a hash of the numbers", "material_label": "class from agents/vocab.py, or 'mixture', or 'unmapped'",
    "material_family": "polymer, crystalline, soil or rock mixture, vegetation, liquid, unmapped",
    "measurement_type": "infrared, infrared_near, raman, reflectance, xrd, eds (electron-excited X-ray), xrf (X-ray fluorescence), xps (photoelectron), xas (X-ray absorption, XANES or EXAFS), dsc, dsc_isothermal, dsc_oxidation, tga",
    "axis": "wavenumber, wavelength, angle, energy, temperature or time", "values": "signal", "instrument": "as the source states it",
    "sample_id": "source_id/sample: repeats of one specimen share it", "source_id": "row in data/SOURCES.md", "licence_id": "licence of this record",
    "simulated_flag": "true when no instrument measured it", "retrieved_at": "UTC time of download", "material_raw": "label exactly as the source gives it",
    "label_basis": "known_material, library_match, expert_assignment, relabelled (the spectrum contradicts the source's name and a second reading agrees on another; the name of the source stays in material_raw) or doubtful (the spectrum contradicts the name and nothing better is known)", "components": "JSON {component: weight %}; % null when the source names the parts only",
    "mixture_kind": "polymer_blend, filled_polymer, plastic_in_substrate, textile_blend", "axis_unit": "cm-1, nm, deg 2theta, keV or eV, 1/angstrom, degC, min; the xps axis says whether it is binding or kinetic energy in conditions",
    "value_kind": "what the values are, e.g. absorbance, transmittance %, absolute reflectance, heat flow W/g",
    "conditions": "JSON. For DSC it always carries heating_rate_K_min, cooling_rate_K_min, sample_mass_mg, atmosphere, gas_flow_ml_min, pan_type, segment, "
                  "read_from_heat, tg_convention, exotherm_direction; null means the source does not say", "raw_file": "source_id/file::member",
    "n_points_raw": "points before thinning to at most 8192",
    "phase": "state of the specimen when measured (for DSC and TGA: before the run), as the source says it: semicrystalline, amorphous, crystal, cured network, ... null means not stated",
    "form": "film, fibre, powder, pellet, filament, part, particle, ... null means not stated",
    "solvent": "solvent it was cast, spun or dissolved in; null means not stated", "temperature_C": "specimen temperature of a spectrum or pattern; null means not stated, or that temperature is the axis",
    "preparation": "processing, thermal history, ageing; null means not stated", "paper": "DOI of the article the record belongs to",
    "grade": "exact grade or polymer where the source states it (LLDPE, PA66, PBT, HIPS, ...); material_label keeps the class; null means not stated, or a mixture"}


def schema_json():
    t = {"string": "string", "bool": "boolean", "int32": "integer", "float": "number", "list<element: float>": "array", "list<item: float>": "array"}
    req = ["record_id", "material_label", "material_family", "measurement_type", "instrument", "sample_id", "source_id", "licence_id", "simulated_flag", "retrieved_at", "raw_file"]
    props = {}
    for f in SCHEMA:
        ty = t[str(f.type)]
        props[f.name] = {"type": ty if f.name in req else [ty, "null"], "description": DESC[f.name], **({"items": {"type": "number"}} if ty == "array" else {})}
    out = {"$schema": "https://json-schema.org/draft/2020-12/schema", "title": "measurement record", "type": "object", "required": req, "properties": props, "additionalProperties": False}
    (ROOT / "schema").mkdir(exist_ok=True)
    (ROOT / "schema/record.schema.json").write_text(json.dumps(out, indent=1) + "\n")


def main():
    cols = ["material_raw", "material_label", "material_family", "measurement_type", "source_id"]
    d = pd.concat([pd.read_parquet(p, columns=cols) for p in sorted(OUT.glob("*.parquet"))])
    sources_md(d.source_id.value_counts().to_dict())
    schema_json()
    g = d.groupby(["source_id", "measurement_type", "material_raw", "material_label", "material_family"]).size().reset_index(name="records")
    g[g.source_id != "xrf_infraart"].to_csv(ROOT / "reports/label_map.csv", index=False)  # INFRA-ART's sample list stays out of the public repository
    u = g[g.material_label == "unmapped"].drop(columns=["material_label"]).sort_values(["records", "source_id"], ascending=False)
    u.to_csv(ROOT / "reports/unmapped_labels.csv", index=False)
    print(f"{len(u)} unmapped labels, {u.records.sum()} records")
    for r in u.itertuples():
        print(f"  {r.records:5d}  {r.source_id:18s} {r.material_raw}")


if __name__ == "__main__":
    main()
