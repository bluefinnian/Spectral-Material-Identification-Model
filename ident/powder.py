"""Powder diffraction scored beside the other techniques: python -m ident.powder

Three questions, because no single one fits every solid:
1. minerals and compounds: the phase search over calculated patterns (ident/phase.py), on collections it had never seen; the elements are taken from the ideal formula;
2. metals: the main structure from a freely fitted cell (ident/alloy.py);
3. named classes with measured patterns from other laboratories (PLA, Al, Cu, titanium...): library search and trained model on the same held-out sources, as for infrared and Raman.

Every table is split by what the source says: "powder" (it names powder diffraction or the specimen was a powder), "grazing incidence" (scans of a surface) or "not stated" (data/diffraction_type.csv). No measured
single-crystal data are in the corpus, and nothing here reads them.
"""
import json, os, re, sys
from multiprocessing import Pool

import numpy as np, pandas as pd

from agents.harvest import OUT, ROOT

from . import alloy, phase

CU, GRID = 1.54184, np.arange(10, 80.01, .1)
CRYSTALS = ("mnhn", "nb_minerals", "feldspar_vtir", "seidb", "pmc_10345010", "pmc_10113222")       # not used while the search was written
STRUCTURE = {"Al (fcc)": "fcc", "Cu": "fcc", "austenite": "fcc", "Ni superalloy": "fcc", "ferrite": "bcc", "beta-Ti": "bcc", "martensite/bainite": "bcc", "alpha-Ti": "hcp"}
MIXED = {"other crystalline", "other polymer", "mixture"}
LIB = None


def records():
    kind = pd.read_csv(ROOT / "data/diffraction_type.csv"); part = pd.read_csv(ROOT / "splits/grouped_xrd.csv", low_memory=False)[["record_id", "part", "group"]]
    t = pd.concat([pd.read_parquet(f, filters=[("record_id", "in", set(k.record_id))]) for s, k in kind.groupby("source_id") if (f := OUT / f"{s}.parquet").exists()], ignore_index=True)
    t = t[~t.simulated_flag.astype(bool)].merge(kind[["record_id", "method", "specimen"]], on="record_id").merge(part, on="record_id", how="left")
    t["cond"] = [json.loads(c) if isinstance(c, str) else {} for c in t.conditions]
    t["lam"] = [float(c.get("wavelength_A") or CU) for c in t.cond]
    return t.reset_index(drop=True)


def to_copper(x, lam):
    s = np.sin(np.radians(np.asarray(x, float) / 2)) * CU / lam
    return 2 * np.degrees(np.arcsin(np.clip(s, 0, 1))), s < 1


# 1. minerals and compounds ------------------------------------------------------------------------------------------------------------------------------------------
def truth(r, names):
    """Library rows of the stated mineral or formula, or None. A solid solution counts under its mineral's name."""
    raw = re.sub(r",.*|\(.*", "", str(r.material_raw)).strip()
    k = names.get(raw.lower())
    if k:
        return k
    c = phase.composition(re.sub(r"^\d(?=Li)", "", raw))            # 6LiF and 7LiF are isotopes
    if not c or not re.fullmatch(r"([A-Z][a-z]?\d*)+", re.sub(r"^\d(?=Li)", "", raw)):
        return None
    return [j for j, q in enumerate(LIB.info) if .5 * sum(abs(q["comp"].get(e, 0) - c.get(e, 0)) for e in {*q["comp"], *c}) < .05] or None


def crystal(r):
    x, k = to_copper(r["axis"], r["lam"]); out = {}
    own = [LIB.info[j] for j in r["true"]]
    el = max(({*q["comp"]} for q in own), key=lambda s: sum(s == {*q["comp"]} for q in own))
    for name, e in (("lines", None), ("elements", sorted(el))):
        m = phase.identify(x[k], np.asarray(r["values"], float)[k], LIB, e)
        hit = [any(phase.same(dict(space_group=c["space_group"], comp=phase.composition(c["formula"])), q) for q in own) for c in m["candidates"]]
        out |= {f"{name}_rank": hit.index(True) + 1 if any(hit) else 0, f"{name}_answer": m["answer"], f"{name}_best": m["candidates"][0]["phase"] if hit else None}
    return out


# 2. metals ----------------------------------------------------------------------------------------------------------------------------------------------------------------
def metal(r):
    e = json.loads(r["cond"].get("composition") or "{}")
    a = alloy.identify(r["axis"], r["values"], r["lam"], probe=r["cond"].get("probe", "X-ray"))
    b = alloy.identify(r["axis"], r["values"], r["lam"], elements=sorted(e), probe=r["cond"].get("probe", "X-ray")) if e else {}
    return dict(answer=a["answer"], first=a["phases"][0]["structure"] if a["phases"] else "", answer_with_elements=b.get("answer", ""))


# 3. named classes ---------------------------------------------------------------------------------------------------------------------------------------------------------
def curves(t):
    """Square root of the counts above the background, 10 to 80 degrees for copper; points outside the measured range are masked."""
    from scipy.ndimage import gaussian_filter1d, minimum_filter1d
    X, M = np.zeros((len(t), len(GRID)), "f4"), np.zeros((len(t), len(GRID)), bool)
    for i, r in enumerate(t.itertuples()):
        x, k = to_copper(r.axis, r.lam); y = np.asarray(r.values, float)[k]; x = x[k]; o = np.argsort(x); x, y = x[o], y[o]
        k = np.isfinite(y); x, y = x[k], y[k]
        m = (GRID >= x[0]) & (GRID <= x[-1])
        if m.sum() < 100:
            continue
        v = gaussian_filter1d(np.interp(GRID[m], x, y), 1.5); v = v - gaussian_filter1d(minimum_filter1d(v, 81), 27)
        v = np.sqrt(np.clip(v, 0, None)); X[i, m], M[i, m] = v / max(v.max(), 1e-9), True
    return X, M


def classes(t, seed=0):
    """Forced choice of search and model on test sources (trained on the others), for classes with a training source."""
    from sklearn.ensemble import ExtraTreesClassifier
    from .search import Library
    d = t[t.part.notna() & ~t.material_label.isin(MIXED)].reset_index(drop=True); X, M = curves(d)
    ok = M.any(1); d, X, M = d[ok].reset_index(drop=True), X[ok], M[ok]
    y, dev = d.material_label.to_numpy(), (d.part != "test").to_numpy()
    te = ~dev & np.isin(y, np.unique(y[dev]))
    lib = Library(X[dev], M[dev], y[dev], GRID, windows=False, min_overlap=.5)
    w = 1 / d[dev].groupby(["material_label", "group"]).record_id.transform("size").to_numpy()
    P = ExtraTreesClassifier(1000, class_weight="balanced", min_samples_leaf=1, random_state=seed, n_jobs=4).fit(X[dev], y[dev], sample_weight=w)
    out = d.loc[te, ["record_id", "source_id", "material_label", "method", "specimen"]].reset_index(drop=True)
    for name, S, c in (("search", lib.best(X[te], M[te]), lib.classes), ("model", P.predict_proba(X[te]), P.classes_)):
        o = np.argsort(-S, 1); out[name] = c[o[:, 0]]; out[name + "_rank"] = (c[o] == y[te][:, None]).argmax(1) + 1
    return out, dict(classes=sorted(np.unique(y[dev])), dev_records=int(dev.sum()), dev_sources=int(d.group[dev].nunique()))


def groups(d):
    """The whole table, then by method and by specimen."""
    yield "all", d
    for k in ("method", "specimen"):
        for v, g in d.groupby(k):
            yield f"{k}: {v}", g


def main():
    global LIB
    LIB = phase.Library(leave_out=("opxrd",)); t = records(); print(len(t), "measured patterns")
    names = {}
    for j, q in enumerate(LIB.info):
        names.setdefault(str(q["phase"]).lower(), []).append(j)
    c = t[t.source_id.isin(CRYSTALS)].copy(); c["true"] = [truth(r, names) for r in c.itertuples()]
    print("without a library structure:", c[c.true.isna()].groupby("source_id").size().to_dict()); c = c[c.true.notna()]
    m = t[(t.source_id.str.startswith("metal_") | t.material_label.isin(STRUCTURE))].copy()
    m["matrix"] = [r.cond.get("matrix") if "matrix" in r.cond else STRUCTURE.get(r.material_label, "") for r in m.itertuples()]
    m = m[~m.matrix.isin(["", "none"])]
    K, info = classes(t)
    with Pool(int(os.environ.get("WORKERS", 3))) as p:
        C = pd.concat([c[["record_id", "source_id", "material_raw", "method", "specimen"]].reset_index(drop=True), pd.DataFrame(p.map(crystal, c.to_dict("records"), chunksize=4))], axis=1)
        A = pd.concat([m[["record_id", "source_id", "material_label", "matrix", "method", "specimen"]].reset_index(drop=True), pd.DataFrame(p.map(metal, m.to_dict("records"), chunksize=4))], axis=1)
    from .metal_report import DEV
    A["tuning"] = [s.removeprefix("metal_") in DEV for s in A.source_id]
    A["right"] = [bool({x.replace("B2", "bcc") for x in a.split("+")[:1]} & {x.replace("B2", "bcc") for x in b.split("+")}) for a, b in zip(A.answer, A.matrix)]
    rows = []
    for g, d in groups(C):
        for given in ("lines", "elements"):
            k, r = d[given + "_answer"] != "ABSTAIN", d[given + "_rank"]
            rows.append(dict(question="mineral or compound", route=given, group=g, patterns=len(d), sources=d.source_id.nunique(), named=int(k.sum()), named_right=int((k & (r == 1)).sum()), first=int((r == 1).sum()), in_5=int(r.between(1, 5).sum()), in_10=int(r.between(1, 10).sum())))
    for g, d in groups(A[~A.tuning]):
        k = d.answer != "ABSTAIN"
        rows.append(dict(question="main structure of a metal", route="lines", group=g, patterns=len(d), sources=d.source_id.nunique(), named=int(k.sum()), named_right=int((k & d.right).sum())))
    for g, d in groups(K):
        for w in ("search", "model"):
            r = d[w + "_rank"]; k = d.search == d.model
            rows.append(dict(question="named class", route=w, group=g, patterns=len(d), sources=d.source_id.nunique(), named=int(k.sum()), named_right=int((k & (r == 1)).sum()), first=int((r == 1).sum()), in_5=int((r <= 5).sum()), in_10=int((r <= 10).sum())))
    s = pd.DataFrame(rows)
    for n, d in (("powder_crystals", C), ("powder_metals", A), ("powder_classes", K), ("powder_summary", s)):
        d.to_csv(ROOT / f"results/{n}.csv", index=False)
    (ROOT / "results/powder_info.json").write_text(json.dumps(info | dict(records=t.groupby(["method", "specimen"]).size().reset_index(name="n").to_dict("records"), single_crystal_records=0), indent=1))
    print(s.to_string()); print(info)


if __name__ == "__main__":
    main()
