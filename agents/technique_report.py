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
from .techniques import DEST, FILES, NOT_USED, SOURCES

ROLE = {  # technique: (role, why)
    "Py-GC-MS": ("names a plastic", "Each plastic breaks into its own small molecules; also works on black, filled or tiny samples. PE and PP need the chromatogram as well as the masses, because both give hydrocarbons."),
    "Pyrolysis-DART MS": ("names a plastic", "Same idea without the chromatograph. One laboratory so far, so it can't be tested yet."),
    "MALDI-TOF MS": ("supports", "Repeat-unit mass of polyesters and polyurethanes that dissolve. Two materials here."),
    "NMR of a plastic, 13C": ("names a plastic", "Carbon shifts give the repeat unit directly. Only ABS, PP and one polyurethane here."),
    "WAXS": ("names a crystalline material", "The same measurement as powder diffraction, so it can use the existing pattern library. Amorphous plastics give only a broad hump."),
    "EELS": ("narrows", "Gives the elements and how they are bonded in a spot of a few nanometres. Strong for oxides and ceramics; plastics all show carbon, with small differences."),
    "X-ray absorption (EELS Data Base)": ("narrows", "Same edges as EELS."),
    "Atomic emission, LIBS": ("gives elements", "Good for minerals, metals and fillers. PE, PP and PS look alike; PVC shows weak chlorine."),
    "Atomic emission, glow discharge": ("gives elements", "Alloy family and, with calibration, the grade. The records have certified compositions."),
    "Optical constants (n, k)": ("narrows", "The refractive index rules most materials out, but several share any one value."),
    "UV-Vis transmittance": ("supports", "Clear plastics hardly absorb in the visible. Shows colourants, ageing and absorbing additives; the curve depends on thickness."),
    "GPC": ("describes the sample", "Molar mass distribution. Tells grades or degradation apart, not materials."),
}


def key(d):
    """What counts as the same material: the plastic's class for pyrolysis, the formula for the others (the name where there is none)."""
    pyro = d.technique.str.startswith("Py") | d.technique.str.startswith("MALDI") | d.technique.str.startswith("GPC") | d.technique.str.startswith("NMR") | d.technique.str.startswith("UV") | d.technique.str.contains("LIBS")
    name = d.formula.where(d.formula != "", d.material.str.lower())
    pool = d.material_label.str.startswith("other") | (d.material_label == "pigment or paint") | (d.material_label == "")  # pooled classes are not a material
    return d.material_label.where(pyro & ~pool, name).where(~d.material.isin(["blank", "mixture", "rock or mineral powder", "unknown waste plastic", "alloy steel, grade not stated"]), "")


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


def baselines(t):
    rows = []
    ev = {"EELS, core loss": np.arange(0, 3000, 0.5), "EELS, low loss": np.arange(3, 100, 0.2)}
    for name in ("Py-GC-MS, average of the run", "EELS, core loss", "EELS, low loss", "Optical constants (n, k)"):
        d = t[(t.technique == name) & t.measured].reset_index(drop=True)
        d["key"] = key(d)
        if name.startswith("Optical"):
            d = d[[x[0] <= 0.45 and x[-1] >= 0.75 and np.isfinite(np.interp([.45, .75], x, y)).all() for x, y in zip(d.x, d.y)]].reset_index(drop=True)
            S = sim_optical(d)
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
         "Nothing usable was found for Auger electron spectra. Atomic absorption, small-angle scattering, neutron scattering, micro-CT and EBSD have no table either; the reasons are in data/techniques/SOURCES.md.", "",
         "## Use of each technique", "", "`use` is our judgement from what the technique measures; the ranking test further down covers only four of them.", ""]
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
    L += ["", "Pyrolysis: polystyrene is the only plastic that two laboratories measured with full masses, so that line says little about other plastics. "
          "EELS: only records whose energy ranges overlap are compared, so the operator's choice of range already gives away part of the answer, and the number of materials compared is small.", "",
          "## Plastics", ""]
    p = t[t.material_family == "polymer"]
    L += table(p.pivot_table(index="material_label", columns="technique", values="record_id", aggfunc="size", fill_value=0))
    L += ["", "## Sources", ""] + table(t.groupby(["technique", "source_id", "licence_id"]).size().rename("records").reset_index())
    (ROOT / "reports/technique_census.md").write_text("\n".join(L) + "\n")
    (ROOT / "data/techniques").mkdir(exist_ok=True)
    (ROOT / "data/techniques/SOURCES.md").write_text("\n".join(sources()) + "\n")
    print("\n".join(L))
    print(b[b.technique.str.startswith("Py")].to_string())


if __name__ == "__main__":
    main()
