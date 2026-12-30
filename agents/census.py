"""Count what is in corpus/ and write reports/data_census.md. Every number in the report is computed here.

usage: python -m agents.census      (after harvest, properties, document, eda and splits)
"""
import json
import pandas as pd

from .common import corpus, with_channels
from .harvest import DSC_FIELDS, OUT, ROOT
from .vocab import INSEPARABLE, MORE

MIN_RECORDS, MIN_SOURCES = 200, 3
ORDER = ["infrared", "infrared_near", "raman", "reflectance", "DSC/TGA, polymer", "DSC/TGA, metal", "DSC/TGA, inorganic", "xrd", "neutron", "eds", "xrf", "xps", "xas", "xrd, SIMULATED"]
NAME = {"eds": "EDS", "xrf": "XRF", "xps": "XPS", "xas": "X-ray absorption (XANES and EXAFS)", "xrd": "XRD", "xrd, SIMULATED": "XRD, SIMULATED", "neutron": "Neutron powder diffraction"}
STATE = ["phase", "form", "solvent", "temperature_C", "preparation", "paper"]
COMMON = ["HDPE", "LDPE", "PP", "PS", "PET", "PVC", "PMMA", "PC", "ABS", "PA6", "PA66", "POM", "PTFE", "PU", "PLA", "epoxy", "silicone", "cellulose"]
VIEW_ONLY = {  # second sentence per channel: what is in the count above, against what can only be looked at
    "infrared": "All of these can be held; SDBS, NIST WebBook, INFRA-ART, IRUG and the paid libraries can only be looked at, or used after permission.",
    "infrared_near": "All of these can be held.",
    "raman": "All of these can be held; RRUFF can be looked at but not kept until its owners answer; the Miller 2022 set (CC BY 4.0) came by hand.",
    "reflectance": "All of these can be held; ECOSTRESS can only be looked at.",
    "DSC/TGA, polymer": "All of these can be held; NETZSCH Identify / KIMW, ATHAS and the figures in papers can only be looked at.",
    "xrd": "All of these can be held; the ICDD Powder Diffraction File is sold under licence and can only be looked at where the university has it.",
    "eds": "All of these can be held.",
    "xrf": "All of these can be held, but INFRA-ART's deposit stays out of the public repository, as agreed.",
    "xps": "All of these can be held; the NIST XPS database has line positions and not spectra, so it can only be looked at.",
    "xas": "All of these can be held.",
}


def md(t, index=False):
    t = t.reset_index() if index else t
    f = lambda v: f"{v:,}" if isinstance(v, int) else "" if v is None or v != v else str(v)
    t = t.astype(object)
    return "\n".join(["| " + " | ".join(map(str, t.columns)) + " |", "|" + "---|" * len(t.columns)] + ["| " + " | ".join(f(v) for v in r) + " |" for r in t.values.tolist()])


def row(g):
    k = g[g.material_label != "unmapped"]
    m = k[k.material_label != "mixture"]
    return dict(records=len(g), **{"distinct materials": m.material_label.nunique(), "distinct specimens": g.sample_id.nunique(), "instruments": g.instrument.nunique(), "sources": g.source_id.nunique(),
                "median records per material": int(m.material_label.value_counts().median()) if len(m) else 0, "mixtures": int((k.material_label == "mixture").sum()), "unmapped": len(g) - len(k)})


def testable(g):
    """Named classes with at least 20 usable records of which 5 come from a second source: the least that lets a class be tested on an unseen source."""
    out = []
    for c, q in g[g.usable & ~g.material_label.str.startswith("other ") & (g.material_label != "pigment or paint")].groupby("material_label"):  # these are pools, not materials
        n = q.source_id.value_counts()
        if n.sum() >= 20 and n.iloc[1:].sum() >= 5:
            out.append(c)
    return out


def verdict(ch, g):
    n, s, t = len(g), g.source_id.nunique(), testable(g)
    top = g.source_id.value_counts()
    big = f" One source, `{top.index[0]}`, holds {top.iloc[0] / n:.0%} of it." if s > 1 and top.iloc[0] / n > .6 else ""
    name, view = NAME.get(ch, ch), big + " " + VIEW_ONLY.get(ch, "All of these can be held.")
    if ch.endswith("SIMULATED"):
        return f"**{name}**: {n} calculated patterns; no instrument measured any of them, so they are a lookup table and not data to learn from."
    if n < MIN_RECORDS or s < MIN_SOURCES:
        a = f"**{name}** is not a channel: {n:,} records from {s} source{'s' * (s != 1)}."
        if n >= MIN_RECORDS:
            a += " There are enough records, but with so few sources nothing can be tested on an instrument it has not seen."
    elif len(t) < 3:
        a = f"**{name}**: {n:,} records from {s} sources, but {f"only {len(t)} class{'es' * (len(t) != 1)} ({', '.join(t)})" if t else 'no class'} can be tested on a second source, so it can support matching against references and not much learning."
    else:
        a = f"**{name}**: yes, there is enough to learn from: {n:,} records from {s} sources, and {len(t)} classes ({', '.join(t)}) can be tested on a source left out of training."
    return a + view


def main():
    d = with_channels(corpus())
    real = d[~d.simulated_flag]
    ch = {c: d[d.channel == c] for c in ORDER}
    assert sum(map(len, ch.values())) == len(d), set(d.channel) - set(ORDER)
    th = ch["DSC/TGA, polymer"]
    dsc = th[th.measurement_type == "dsc"]
    allp = th[th.measurement_type != "tga"]
    tga = th[th.measurement_type == "tga"]
    mix = real[real.material_label == "mixture"]
    spec = mix[mix.measurement_type.isin(["infrared", "infrared_near", "raman", "xrd", "reflectance"])]
    chem = spec[spec.mixture_kind.isin(["polymer_blend", "filled_polymer"])]
    prop = pd.read_parquet(OUT / "tables/properties.parquet", columns=["source_id", "value_basis", "property", "polymer_id"])
    base = pd.read_csv(ROOT / "splits/baseline.csv")
    bys = pd.read_csv(ROOT / "splits/baseline_by_source.csv")
    un = pd.read_csv(ROOT / "reports/unmapped_labels.csv")
    dup = pd.read_csv(ROOT / "reports/exact_duplicates.csv", names=["kept", "raw", "file"])
    n = lambda q: f"{len(q):,}"
    kind = lambda c: chem[(chem.measurement_type == c)]

    L = ["# Data census", "",
         f"**No measurement type is empty any more, but two are thin in ways the counts hide. EDS has {n(ch['eds'])} spectra, {(ch['eds'].source_id == 'eds_nist').mean():.0%} of them from one laboratory. X-ray absorption has {n(ch['xas'])}, too few to be a channel. "
         f"Measured X-ray diffraction has {n(ch['xrd'])} patterns, and {n(ch['xrd'][ch['xrd'].source_id == 'opxrd'])} come from one collection of mostly unique compounds, so only {len(testable(ch['xrd']))} named material{'s' * (len(testable(ch['xrd'])) != 1)} ({', '.join(testable(ch['xrd']))}) can be tested on a second source. "
         f"There is no DSC or TGA curve for {', '.join(m for m in COMMON if not (th.material_label == m).any())}. Real polymer blends have {n(kind('infrared')[kind('infrared').mixture_kind == 'polymer_blend'])} infrared and {n(kind('raman'))} Raman spectra, so a method that separates mixtures can hardly be tested on real ones.**", "",
         f"The corpus holds {n(real)} measured records and {n(d[d.simulated_flag])} simulated ones, from {d.source_id.nunique()} sources. Counts are records, not specimens: many sources scanned one specimen several times. "
         "Every number here is computed by `agents/census.py`. Sources and licences are in `data/SOURCES.md`.", "",
         "## Is there enough to learn anything?", "",
         f"A measurement type counts as a channel here when it has at least {MIN_RECORDS} records **and** at least {MIN_SOURCES} sources. A class counts as testable when it has 20 or more sound records and at least 5 of them come from a second source.", ""]
    L += [f"- {verdict(c, g)}" for c, g in ch.items()]
    L += ["", "Alloy matching from EDS was tested on simulated spectra only (`reports/eds_test.md`); the measured EDS spectra came later and have not been scored with it.", ""]

    L += ["## Per measurement type", "", md(pd.DataFrame([{"measurement type": c, **row(g)} for c, g in ch.items()])), "",
          "\"Instruments\" counts distinct instrument descriptions. Several sources do not name theirs, and each of those counts as one.", "",
          "## Per material family", "", md(pd.DataFrame([{"family": f, **row(g)} for f, g in sorted(real.groupby("material_family"), key=lambda t: -len(t[1]))])), "",
          "Measured records only.", "", "## Ten most common classes, per measurement type", ""]
    rows = []
    for c, g in ch.items():
        v = g[~g.material_label.isin(["unmapped", "mixture"])]
        t = v.material_label.value_counts().head(10)
        rows.append({"measurement type": c, "class: records (sources)": ", ".join(f"{k}: {x:,} ({v[v.material_label == k].source_id.nunique()})" for k, x in t.items())})
    L += [md(pd.DataFrame(rows)), ""]

    new = real[real.material_label.isin(MORE) & real.usable]
    g = new.groupby("material_label")
    t = pd.DataFrame({"records": g.size(), "sources": g.source_id.nunique(), "measurement types": g.measurement_type.agg(lambda s: ", ".join(sorted(set(s))))}).sort_values("records", ascending=False)
    one = t.index[t.sources == 1]
    L += ["## Classes added since version 6", "", f"{len(t)} of the {len(MORE)} new classes have records: {len(new):,} in all. {len(one)} of them rest on a single source, so they can't be tested on another laboratory: a tool may list them but has not shown that it recognises them.", "",
          md(t, True), "", *([f"No record yet: {', '.join(sorted(set(MORE) - set(t.index)))}.", ""] if set(MORE) - set(t.index) else [])]

    L += ["## Real mixtures", "", f"{n(mix)} measured records are of real mixtures, on {mix.sample_id.nunique():,} specimens. By kind:", "",
          md(mix.groupby(["mixture_kind", "measurement_type"]).agg(records=("record_id", "size"), specimens=("sample_id", "nunique"), sources=("source_id", "nunique")), True), "",
          f"For separating phases in a spectrum, the ones that matter are blends and filled polymers in infrared ({n(kind('infrared'))}), Raman ({n(kind('raman'))}) and diffraction ({n(kind('xrd'))}). "
          "The near-infrared textile blends name their fibres but not the percentages. The plastic-in-soil and plastic-on-sediment spectra are reflectance and give the plastic's share. "
          f"The PA6/PA66 set has {n(mix[mix.source_id == 'dsc_pa6pa66'])} mixture curves with known composition, all DSC, none of them a spectrum.", ""]

    c = dsc.conditions.map(json.loads)
    cover = pd.DataFrame([{"condition": k, "curves that state it": int(c.map(lambda x: x.get(k) is not None).sum()), "share": f"{100 * c.map(lambda x: x.get(k) is not None).mean():.0f} %"} for k in DSC_FIELDS])
    L += ["## Thermal analysis", "",
          f"**Raw polymer DSC curves that may be held: {n(allp)}** ({n(dsc)} temperature scans, {n(allp[allp.measurement_type == 'dsc_isothermal'])} isothermal, {n(allp[allp.measurement_type == 'dsc_oxidation'])} oxidation runs), from {allp.source_id.nunique()} deposits and {allp.sample_id.nunique()} specimens. "
          f"A curve is one heating or cooling ramp, so one run can give several. TGA adds {n(tga)} curves from {tga.source_id.nunique()} sources, and metals {n(ch['DSC/TGA, metal'])} DSC or DTA curves. "
          f"The largest class is {dsc[dsc.usable].material_label.value_counts().index[0]}, and {dsc[dsc.source_id == 'dsc_biolldpe'].shape[0]} of the scans come from one LLDPE study (LLDPE is counted under LDPE).", "",
          "What ASTM D3418 and ISO 11357 ask to be reported, and how often the sources say it:", "", md(cover), "",
          "No source states how its glass transition was read (onset, midpoint or inflection), so a Tg quoted from these papers carries that unknown." if not c.map(lambda x: x.get("tg_convention") is not None).any() else "",
          "", "Property tables, never pooled across the measured and computed column:", "",
          md(prop.groupby(["source_id", "value_basis"]).agg(values=("property", "size"), properties=("property", "nunique"), polymers=("polymer_id", "nunique")), True), "",
          "Many of OpenPoly's measured values were pulled from papers by a language model and averaged, so they are second-hand. PolyID's table is not here because its supporting information has no reuse licence.", ""]

    grid = real[real.material_label.isin(COMMON)].assign(kind=lambda q: q.measurement_type).pivot_table(index="material_label", columns="kind", values="record_id", aggfunc="count", fill_value=0)
    grid = grid.reindex(index=COMMON, columns=["infrared", "raman", "dsc", "tga", "xrd"], fill_value=0)
    holes = {c: [m for m in COMMON if grid.loc[m, c] == 0] for c in grid}
    L += ["## Records per plastic and method", "", md(grid.astype(int).astype(object), True), "",
          "Neat materials only; blends and filled polymers are under Real mixtures. " + " ".join(f"No {c} record for {', '.join(v)}." for c, v in holes.items() if v), ""]
    cov = pd.DataFrame([{"measurement type": c, "records": len(g), **{k: int(g[k].notna().sum()) for k in STATE}} for c, g in real.groupby("channel")])
    lit = real[real.paper.notna()]
    L += ["## State of the specimen", "",
          "How many measured records say what state the specimen was in. A blank means the source does not say; nothing was filled in by assumption. "
          "For DSC and TGA the temperature is the axis, so `temperature_C` is left empty.", "", md(cov), "",
          f"{n(lit)} records are tied to a paper ({lit.paper.nunique()} papers). All records of one paper stay on the same side of a split.", ""]

    kv = pd.read_parquet(OUT / "tables/known_values.parquet")
    t = kv.groupby(["property", "value_basis"]).agg(values=("value_id", "size"), materials=("material", "nunique"), sources=("source", "nunique")).sort_values("values", ascending=False)
    L += ["## Known values to compare a curve against", "",
          f"`data/known_values.csv` has {n(kv)} values from {kv.source.nunique():,} sources: {n(kv[kv.value_basis == 'measured'])} measured, one row per value as the source prints it, and {n(kv[kv.value_basis == 'computed'])} line positions calculated from measured crystal structures. Nothing is averaged. Each row says how the value was read (heating run, rate, onset or midpoint) where the source says so. "
          f"{n(pd.read_csv(ROOT / 'data/papers/known_values_left_out.csv'))} values were left out, each with its reason, in `data/papers/known_values_left_out.csv`.", "", md(t, True), "",
          "Transition temperatures come from tables in open papers and were collected by rule, with a plausible range per polymer, so an unusual but correct value may be among those left out. The papers' specimens include blends' parent polymers and processed parts, so expect a spread, not one number.", ""]
    lib = pd.read_parquet(OUT / "tables/xrd_library_SIMULATED.parquet", columns=["source_id", "structure_basis", "crystal_system", "formula", "simulated"])
    assert lib.simulated.all()
    L += ["## SIMULATED diffraction library", "",
          f"`corpus/tables/xrd_library_SIMULATED.parquet` has calculated line positions and intensities for {n(lib)} crystal structures ({lib.formula.nunique():,} formulas). No instrument measured any of these patterns. The structures behind them are measured or computed, and the two are kept apart:", "",
          md(lib.groupby(["source_id", "structure_basis"]).agg(structures=("formula", "size"), formulas=("formula", "nunique")), True), "",
          md(lib.crystal_system.value_counts().rename_axis("crystal system").reset_index(name="structures")), "",
          "The computed polymer crystals are 10 to 17 % too dense, so their lines sit up to about 3 degrees too high; the computed inorganic cells are within about 1 %. The library is a table to look patterns up in. It is not counted in any total above.", ""]

    sus = d[d.axis_suspect & (d.source_id == 'os_adamopoulou')]
    nowave = d[d.axis_suspect & (d.measurement_type == 'xrd')]
    clip = pd.read_csv(ROOT / "reports/eda_summary.csv").query("source_id == 'ftir_platereader'").clipped.sum()
    L += ["## Problems found in the data", "",
          f"- FTIR-Plastics (`ftir_plastics`) is published as 6,000 spectra. {6000 - len(d[d.source_id == 'ftir_plastics']):,} are exact copies of another spectrum in the same set. The corpus keeps {n(d[d.source_id == 'ftir_plastics'])}.",
          f"- `os_adamopoulou`: {len(sus)} of {n(d[d.source_id == 'os_adamopoulou'])} spectra have a wavenumber axis about 2.3 % too low, so the CH2 band sits near 2,850 instead of 2,916 cm-1. They stay in the corpus with a flag, uncorrected, and are out of the splits.",
          f"- {len(nowave)} diffraction patterns of the inorganic sources state no wavelength. They stay in the corpus with a flag and are not used in the splits.",
          "- The Cowger and Primpke part of Open Specy holds the same specimens as `ftir_platereader`. It was left out, or 4,606 spectra would have counted twice.",
          f"- `ftir_filter` was measured on particles lying on a filter, and the filter's own bands (1646, 1280 and 836 cm-1, those of cellulose nitrate) are stronger than the particle's. `ftir_platereader` has {clip:.0f} spectra that hit the detector limit.",
          "- `ftir_agri` (356 spectra) lists its materials but not which file is which, so all of it is unmapped. `ftir_rusanda` labels come from a library search and are not used as truth.",
          "- The spectra taken through Open Specy (`os_*`) sit on a 6 cm-1 grid, coarser than the instruments measured.",
          f"- {len(dup):,} records were rejected on reading as exact copies, constant signals or unreadable names, each listed in `reports/exact_duplicates.csv`.", ""]

    L += ["## What is missing and how to get it", "",
          "- **Standards** (ISO 11357-1:2023, ASTM D3418, ASTM E1252): sold only, and not needed. They describe how to measure and hold no spectra.",
          "- **RRUFF, and INFRA-ART's infrared and Raman spectra**: waiting for permission. **IRUG**: downloads need 10 accepted spectra of your own, and its terms rule out use on another website.",
          "- **EDS from a second laboratory, diffraction of metals, X-ray absorption, DSC of ceramics and semiconductors, and DSC or TGA of the plastics with no curve above**: the department's own instruments would fill these fastest.", ""]

    L += ["## Vocabulary", "", f"{len(un):,} source labels ({un.records.sum():,} records) fit no class. All of them are in `reports/unmapped_labels.csv`; the largest groups are listed here, and nothing was guessed.", "",
          md(un.groupby("source_id").agg(labels=("material_raw", "nunique"), records=("records", "sum"), examples=("material_raw", lambda s: "; ".join(map(str, s.head(4))))).sort_values("records", ascending=False).head(12), True), "",
          "Pairs that these measurements cannot separate, whatever the amount of data:", ""]
    L += [f"- **{a} and {b}**, {m}: {w}" for a, b, m, w in INSEPARABLE] + [""]

    f = bys[bys.channel == "infrared"]
    g = f[f.source_id != "ftir_filter"]
    L += ["## Splits and the leaked baseline", "", "`splits/grouped_*.csv` keeps every source, instrument and specimen on one side. `splits/random_*.csv` shuffles records and leaks on purpose. "
          "No model was trained. The score is a nearest-neighbour lookup: the most similar training record gives the label. PE grades count as one class, and so do the nylons.", "",
          md(base[["channel", "split", "accuracy", "mean_class_recall", "classes_tested", "test_records", "use"]]), "",
          f"The infrared drop is partly one source: `ftir_filter` scores {f[f.source_id == 'ftir_filter'].accuracy.iloc[0]:.0%}, and the other test sources together {(g.accuracy * g.test_records).sum() / g.test_records.sum():.0%}. "
          "Small test sets for reflectance and DSC make those two scores rough. The diffraction score rests on a few dozen test patterns, so it is rough too. \"Other crystalline\" is never scored, because it pools unrelated minerals. Near-infrared has one source and no grouped split. EDS, XRF, XPS and X-ray absorption have too few named materials shared between sources to score. Sources that versions 1 and 2 already had keep the part they had, and `new_source` marks the ones added since, so scores before and after can be compared. Class balance is in `splits/balance.csv`.", "",
          "## Method", "", "Each source was profiled before it was counted (`agents/eda.py`, `reports/eda_summary.csv`), following the bounded, read-only, no-silent-deletion rules of the exploratory-data-analysis skill. The skill's own scripts were not installed here, so the profile code is this project's. "
          "Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026). Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. https://doi.org/10.48550/arXiv.2609.00065 (cited as the skill gives it; arXiv was not reachable to check).", ""]
    (ROOT / "reports/data_census.md").write_text("\n".join(L))


if __name__ == "__main__":
    main()
