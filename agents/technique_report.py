"""How far each added technique narrows a material down, which records can be tested, and the coverage report. Nothing is trained.

usage: python -m agents.technique_report

splits/techniques.csv            record_id, technique, group, testable, random_part
    group        the laboratory. Report results with a whole laboratory held out.
    testable     another laboratory measured the same material with the same technique
    random_part  records shuffled one by one: the leaked baseline
splits/techniques_baseline.csv   rank of the right material in a plain search of all other laboratories' records
reports/technique_census.md, data/techniques/SOURCES.md
"""
import numpy as np, pandas as pd

from .harvest import ROOT
from . import six_techniques as six, techniques, tables6, tables7, tables8
from .techniques import DEST

FILES, SOURCES, NOT_USED = (getattr(techniques, k) | getattr(six, k) | getattr(tables6, k, {}) | getattr(tables7, k, {}) | getattr(tables8, k, {}) for k in ("FILES", "SOURCES", "NOT_USED"))

ROLE = {  # technique: (role, why)
    "Py-GC-MS": ("names a plastic", "Each plastic breaks into its own small molecules; also works on black, filled or tiny samples. PE and PP need the chromatogram as well as the masses, because both give hydrocarbons."),
    "Pyrolysis-DART MS": ("names a plastic", "Same idea without the chromatograph. One laboratory so far, so it can't be tested yet."),
    "MALDI-TOF MS": ("supports", "Repeat-unit mass of polyesters and polyurethanes that dissolve. Two materials here."),
    "NMR of a plastic, 13C": ("names a plastic", "Carbon shifts give the repeat unit directly. Only ABS, PP and one polyurethane here."),
    "NMR of a plastic, 1H": ("supports", "Needs a dissolved sample; four curves from one laboratory, all of nitrile rubber."),
    "WAXS": ("names a crystalline material", "The same measurement as powder diffraction, so it can use the existing pattern library. Amorphous plastics give only a broad hump."),
    "SAXS": ("describes the sample", "Spacing of the crystal layers in a plastic. Tells how it was cooled or filled, not what it is."),
    "XPS": ("gives elements", "Elements and their bonding in the outermost few nanometres."),
    "NMR of a solid": ("names some materials", "The silicon and aluminium shifts tell clays, calcium silicate hydrate and cement clinker apart."),
    "EDS": ("gives elements", "One spectrum here; the others are in the main corpus."),
    "EELS": ("narrows", "Gives the elements and how they are bonded in a spot of a few nanometres. Strong for oxides and ceramics; plastics all show carbon, with small differences."),
    "X-ray absorption (EELS Data Base)": ("narrows", "Same edges as EELS."),
    "Atomic emission, LIBS": ("gives elements", "Good for minerals, metals and fillers. PE, PP and PS look alike; PVC shows weak chlorine."),
    "Atomic emission, glow discharge": ("gives elements", "Alloy family and, with calibration, the grade. The records have certified compositions."),
    "Optical constants (n, k)": ("narrows", "The refractive index rules most materials out, but several share any one value."),
    "UV-Vis transmittance": ("supports", "Clear plastics hardly absorb in the visible. Shows colourants, ageing and absorbing additives; the curve depends on thickness."),
    "UV-Vis": ("narrows", "The absorption edge gives the band gap of a semiconductor or oxide; film thickness and particle size shift the curve."),
    "UV-visible-near-infrared reflectance": ("supports", "Colour and pigment absorption of a paint film, with weak bands of the binder beyond 1100 nm. One laboratory so far, so it can't be tested yet."),
    "Near-infrared reflectance": ("narrows", "Fast and needs no contact, the method of recycling plants. Carbon black can hide the bands; the black pieces here were recognised about as often as the others, but one laboratory supplied most of them."),
    "Near-infrared, raw counts": ("training only", "Real recycling plant, but without a white reference, so it can't be compared with other instruments."),
    "Near-infrared, wet or in water": ("training only", "Water absorbs most of the light beyond 1400 nm, so the bands of the plastic fade with depth. Shows what a dry library can't recognise."),
    "ToF-SIMS": ("names a plastic", "The fragments of the outermost layers show the repeat unit. Sensitive to any film of dirt or additive; ion source and polarity change the pattern. Read off printed figures here."),
    "Infrared reflectance": ("names a plastic", "The same bands as infrared absorption, with distorted shapes. Joins the main corpus with version 4."),
    "Raman": ("names a plastic", "Joins the main corpus with version 4."),
    "DMA": ("narrows", "Shows the glass transition as a drop in stiffness and a peak in the loss factor, also where DSC hardly sees it. Fillers, blends and ageing shift it. PE and PP melt instead."),
    "Evolved gas, infrared": ("names some plastics", "Names the gas a plastic gives off, such as hydrogen chloride from PVC and acetic acid from EVA. PE and PP both give plain hydrocarbons."),
    "Evolved gas, weight curve": ("narrows", "An ordinary TGA curve, taken together with the gas."),
    "Density": ("narrows", "One number, so it rules materials out: PP floats, PET sinks, PTFE is far off. Fillers, foam and crystallinity move it."),
    "CHNS analysis": ("narrows", "Nitrogen and oxygen split nylons, polyesters and hydrocarbons. PE and PP have the same composition, and so do PA6 and PA66. Fillers lower every value."),
    "GPC": ("describes the sample", "Molar mass distribution. Tells grades or degradation apart, not materials."),
}


def key(d):
    """What counts as the same material: the plastic's class for pyrolysis, the formula for the others (the name where there is none)."""
    pyro = d.technique.str.startswith("Py") | d.technique.str.startswith("MALDI") | d.technique.str.startswith("GPC") | d.technique.str.contains("^NMR|^SAXS|^XPS") | d.technique.str.startswith("UV") | d.technique.str.contains("^Near-inf|^DMA|^Evolved|^ToF|^Infrared|^Raman") | d.technique.str.contains("LIBS")
    name = d.formula.where(d.formula != "", d.material.str.lower())
    pool = d.material_label.str.startswith("other") | (d.material_label == "pigment or paint") | (d.material_label == "")  # pooled classes are not a material
    label = d.material_label.replace({"HDPE": "PE", "LDPE": "PE", "PE (grade not stated)": "PE"})  # none of these techniques is asked for the grade
    return label.where(pyro & ~pool, name).where(~d.material.isin(["blank", "mixture", "rock or mineral powder", "unknown waste plastic", "soil", "litter, plastic not stated", "farm film, plastic not stated", "biodegradable film, plastic not stated", "black plastic, kind not stated", "alloy steel, grade not stated"]), "")


def rank(sim, keys, labs, i, wanted):
    """Rank of the right material among the materials of all other laboratories; ties count against it."""
    best = {}
    for j in np.flatnonzero((labs != labs[i]) & np.isfinite(sim)):
        if keys[j]:
            best[keys[j]] = max(best.get(keys[j], -np.inf), sim[j])
    if wanted not in best:
        return None
    return sum(v >= best[wanted] for v in best.values()), len(best)


def on_grid(d, grid, col="y"):
    """Curves on a common grid, NaN outside their range."""
    return np.array([np.interp(grid, x, y, left=np.nan, right=np.nan) if y is not None else np.full(len(grid), np.nan) for x, y in zip(d.x, d[col])])


def sim_pyrolysis(d):
    grid = np.arange(45, 241)  # the masses that every run recorded
    keep = ~np.isin(grid, [73, 147, 207, 221])  # siloxanes from the column
    X = np.zeros((len(d), len(grid)))
    for i, (x, y) in enumerate(zip(d.x, d.y)):
        m = np.rint(x).astype(int) - 45
        k = (m >= 0) & (m < len(grid))
        np.add.at(X[i], m[k], y[k])
    X = np.sqrt(X[:, keep])
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    return X @ X.T


def sim_curve(Y, least, slope=False):
    """Correlation over the range that two curves share, NaN where it is shorter than `least` grid points."""
    Y = np.gradient(Y, axis=1) if slope else Y
    S = np.full((len(Y), len(Y)), np.nan)
    ok = np.isfinite(Y)
    for i in range(len(Y)):
        for j in range(i):
            k = ok[i] & ok[j]
            if k.sum() >= least:
                a, b = Y[i, k] - Y[i, k].mean(), Y[j, k] - Y[j, k].mean()
                S[i, j] = S[j, i] = a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12)
    return S


def sim_optical(d):
    grid = np.linspace(0.45, 0.75, 31)
    N, K = on_grid(d, grid), on_grid(d, grid, "y2")
    S = np.full((len(d), len(d)), np.nan)
    K = np.where(np.isfinite(K), K, 0)  # no k given: transparent there
    for i in range(len(d)):
        S[i] = -np.sqrt(np.mean((N - N[i]) ** 2 + (K - K[i]) ** 2, axis=1))
    return S


def sim_near_infrared(d):
    """Likeness of the slopes of log(1/reflectance), outside the band where water in the air absorbs."""
    grid = np.arange(1000, 1700, 5.0)
    Y = np.gradient(-np.log10(np.clip(on_grid(d, grid), 1e-3, None)), axis=1)[:, (grid < 1340) | (grid > 1460)]
    Y -= Y.mean(1, keepdims=True)
    Y /= np.linalg.norm(Y, axis=1, keepdims=True) + 1e-12
    return Y @ Y.T


def sim_dma(d):
    """Likeness of the slopes of log(storage modulus) over the temperatures that two curves share, at least 40 degrees."""
    return sim_curve(np.log10(on_grid(d, np.arange(-150, 251, 1.0))), 40, slope=True)


def sim_sims(d):
    """Cosine of the square roots of the peak heights, masses 12 to 200 without sodium and potassium."""
    X = np.zeros((len(d), 201))
    for i, (x, y) in enumerate(zip(d.x, d.y)):
        k = (x >= 12) & (x <= 200) & ~np.isin(x, [23, 39])
        X[i, x[k].astype(int)] = np.sqrt(y[k])
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    return X @ X.T


def value_baselines():
    """Density: nearest value of another laboratory. CHNS: nearest calculated composition; where carbon alone was measured, carbon alone counts."""
    rows = []
    d = pd.read_parquet(DEST / "density.parquet")
    d = d[d.measured & (d.source_id != "glass_density") & (d.material != "polymer known by formula only")].reset_index(drop=True)
    v = d.density.fillna((d.low + d.high) / 2).to_numpy()
    names, labs = d.material.replace({"LLDPE": "LDPE", "ULDPE": "LDPE"}).to_numpy(), d.laboratory.to_numpy()
    for i in range(len(d)):
        r = rank(-abs(v - v[i]), names, labs, i, names[i])
        if r and np.isfinite(d.density[i]):  # float or sink ranges serve as reference only
            rows.append(("Density", d.record_id[i], names[i], *r))
    d = pd.read_parquet(DEST / "chns.parquet")
    ref, d = d[~d.measured], d[d.measured]
    names = ref.material.replace({"HDPE": "PE", "LDPE": "PE"}).to_numpy()
    for r in d.itertuples():
        m = {"HDPE": "PE", "LDPE": "PE"}.get(r.material, r.material)
        if m in names:
            use = [e for e in "CHN" if np.isfinite(getattr(r, e))]
            far = np.sqrt(((ref[use] - [getattr(r, e) for e in use]) ** 2).sum(axis=1)).to_numpy()
            best = pd.Series(far).groupby(names).min()
            rows.append(("CHNS analysis, against calculated compositions", r.record_id, m, int((best <= best[m] + 1e-9).sum()), len(best)))
    return rows


def baselines(t):
    rows = value_baselines()
    ev = {"EELS, core loss": np.arange(0, 3000, 0.5), "EELS, low loss": np.arange(3, 100, 0.2)}
    for name in ("Py-GC-MS, average of the run", "EELS, core loss", "EELS, low loss", "Optical constants (n, k)", "Near-infrared reflectance", "DMA", "Evolved gas, infrared", "ToF-SIMS, positive ions"):
        d = t[(t.technique == name) & t.measured].reset_index(drop=True)
        d["key"] = key(d)
        if name.startswith("Optical"):
            d = d[[x[0] <= 0.45 and x[-1] >= 0.75 and np.isfinite(np.interp([.45, .75], x, y)).all() for x, y in zip(d.x, d.y)]].reset_index(drop=True)
            S = sim_optical(d)
        elif name.startswith("Near"):
            d = d[[x[0] <= 1000 and x[-1] >= 1695 for x in d.x]].reset_index(drop=True)
            S = sim_near_infrared(d)
        elif name == "DMA":
            S = sim_dma(d)
        elif name.startswith("ToF"):
            S = sim_sims(d)
        elif name.startswith("Evolved"):  # one laboratory only: other samples stand in for other laboratories
            S = sim_curve(on_grid(d, np.arange(650, 3999, 2.0)), 40)
            d["laboratory"] = d.specimen
        else:
            S = sim_pyrolysis(d) if name.startswith("Py") else sim_curve(on_grid(d, ev[name]), 40, slope=name.endswith("core loss"))
        keys, labs = d.key.to_numpy(), d.laboratory.to_numpy()
        for i in range(len(d)):
            r = rank(S[i], keys, labs, i, keys[i]) if keys[i] else None
            if r:
                rows.append((name, d.record_id[i], keys[i], *r))
    return pd.DataFrame(rows, columns=["technique", "record_id", "material", "rank", "materials_compared"])


def table(d):
    d = d.reset_index() if d.index.name or isinstance(d.index, pd.MultiIndex) else d
    return ["| " + " | ".join(map(str, d.columns)) + " |", "|" + "---|" * d.shape[1]] + ["| " + " | ".join(str(v) for v in r) + " |" for r in d.itertuples(index=False)]


def sources():
    L = ["# Sources of the added techniques", "", "Written by `python -m agents.technique_report`. The spectra are not in the public repository.", "",
         "| source | what | by | licence | shared publicly allowed |", "|---|---|---|---|---|"]
    L += [f"| [{k}]({s['url']}) | {s['title']}. {s.get('note') or ''} | {s['by']} | {s['licence_id']} | {'yes' if s.get('public', True) else 'no'} |" for k, s in SOURCES.items()]
    return L + ["", "The pyrolysis runs of the two sources alm_pygcms and tattoo_pigment_ms are copied from the mass spectrum table; see data/molecules/SOURCES.md.", "", "## Looked at and not used", ""] + [f"- **{k}**: {v}" for k, v in NOT_USED.items()]


def main():
    t = pd.concat([pd.read_parquet(DEST / f"{f}.parquet") for f in FILES], ignore_index=True)
    t["measured"] = t.measured.astype(str).eq("True")
    b = baselines(t)
    t["key"] = key(t)
    n = t[t.key != ""].groupby(["technique", "key"]).laboratory.nunique()
    t["testable"] = [k != "" and n[(q, k)] > 1 for q, k in zip(t.technique, t.key)]
    r = np.random.default_rng(0).random(len(t))
    t["random_part"] = np.where(r < 0.15, "test", np.where(r < 0.25, "validation", "train"))
    t.rename(columns={"laboratory": "group"})[["record_id", "technique", "group", "testable", "random_part"]].to_csv(ROOT / "splits/techniques.csv", index=False)
    b.to_csv(ROOT / "splits/techniques_baseline.csv", index=False)

    L = ["# More techniques: what there is and what it can be used for", "", "Written by `python -m agents.technique_report`.", "",
         f"**{len(t):,} spectra and curves** from {t.source_id.nunique()} sources. {(~t.measured).sum()} optical curves are calculated or come from a model and are marked `measured = false`; everything else is measured.", "",
         "Nothing usable was found for Auger electron spectra. Atomic absorption, neutron scattering, micro-CT and EBSD have no table either; the reasons are in data/techniques/SOURCES.md.", "",
         "## Use of each technique", "", "`use` is our judgement from what the technique measures; the ranking test further down covers only some of them. Density and CHNS analysis give single values; they have their own table below.", ""]
    g = t.groupby("technique").agg(records=("record_id", "size"), materials=("key", lambda v: v[v != ""].nunique()), laboratories=("laboratory", "nunique"), testable=("testable", "sum")).reset_index()
    role = [next(v for k, v in ROLE.items() if q.startswith(k)) for q in g.technique]
    g["use"], g["why"] = [v[0] for v in role], [v[1] for v in role]
    g.loc[g.technique.str.contains("total ion"), "why"] = "The chromatogram alone, without masses."
    L += table(g)
    L += ["", "`testable` counts the records of materials that at least two laboratories measured. Without that, a test would only show that a laboratory can be recognised.", "",
          "## How far one spectrum narrows it down", "", "Each measured record was compared with all records of the other laboratories, and the materials were ranked by likeness. Only records whose material another laboratory has are counted. This is a plain comparison, not a trained model.", ""]
    s = b.groupby("technique").agg(records=("rank", "size"), materials_tested=("material", "nunique"), materials_compared=("materials_compared", "median"), first=("rank", lambda v: f"{100 * (v == 1).mean():.0f} %"),
                                   in_first_5=("rank", lambda v: f"{100 * (v <= 5).mean():.0f} %"), in_first_10=("rank", lambda v: f"{100 * (v <= 10).mean():.0f} %"))
    L += table(s)
    nir = b[b.technique.str.startswith("Near")].merge(t[["record_id", "laboratory", "conditions", "sample"]], on="record_id")
    nir["black"] = np.where((nir.conditions + nir["sample"]).str.contains("black|blk", case=False), "black", "other colours")
    L += ["", "Near-infrared by laboratory and colour:", ""] + table(nir.groupby(["laboratory", "black"])["rank"].agg(records="size", first=lambda v: f"{100 * (v == 1).mean():.0f} %", in_first_3=lambda v: f"{100 * (v <= 3).mean():.0f} %").reset_index())
    L += ["", "Read the first columns with the number of materials compared: among 10 materials, a place in the first 10 says nothing. PE of any grade counts as one material, except for density. "
          "Evolved gas comes from one laboratory only; there, other samples of the same plastic stand in for other laboratories, so that line is optimistic. CHNS analyses are compared with compositions calculated from the formula. "
          "EELS: only records whose energy ranges overlap are compared, so the operator's choice of range already gives away part of the answer, and the number of materials compared is small.", "",
          "## Plastics", ""]
    single = pd.concat([pd.read_parquet(DEST / f"{f}.parquet") for f in ("density", "chns")])
    single = table(single.groupby(["technique", "source_id", "measured"]).agg(values=("record_id", "size"), laboratories=("laboratory", "nunique")).reset_index())
    L[-2:] = ["## Single values", ""] + single + ["", "Calculated values are marked `measured = false`. Densities of 77,934 crystal structures, all calculated, are in the simulated diffraction library.", "", "## Plastics", ""]
    p = t[t.material_family == "polymer"]
    L += table(p.pivot_table(index="material_label", columns="technique", values="record_id", aggfunc="size", fill_value=0))
    L += ["", "## Sources", ""] + table(t.groupby(["technique", "source_id", "licence_id"]).size().rename("records").reset_index())
    (ROOT / "reports/technique_census.md").write_text("\n".join(L) + "\n")
    (ROOT / "data/techniques").mkdir(exist_ok=True)
    (ROOT / "data/techniques/SOURCES.md").write_text("\n".join(sources()) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
