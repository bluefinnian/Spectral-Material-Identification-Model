"""Elements from XPS surveys of metals. Composition and grade from emission spectra of certified alloys: glow discharge (BAM, 41 specimens) and laser sparks (Brno, 11 iron-cobalt samples on two instruments).

usage: python -m ident.metal_elements      writes results/metals_elements.json (no spectra)
XPS: the rules were set on xps_metals_he and xps_316l; xps_metals_o2, xps_agpd, xps_pdo and xps_in718 were looked at once. Emission: every specimen is predicted from the others of its group. One laboratory each, so this says how well a calibrated instrument does, not how a new one would.
"""
import json, re
import numpy as np, pandas as pd

from agents.harvest import RAW, ROOT

from . import grade, xps_elements

GD = ROOT / "corpus/techniques/atomic_emission.parquet"


def glow():
    g = pd.read_parquet(GD); g = g[g.source_id == "gdoes_alloys"].reset_index(drop=True)
    C = [{k.replace(" (calc.)", ""): v for k, v in json.loads(c).items() if v} for c in g.composition]
    el = ["Al", "Cu", "Zn", "Si", "Sn", "Pb", "Fe", "Mn", "Mg", "Ni", "Ti", "Cr", "P"]
    Y = np.array([[c.get(e, 0) for e in el] for c in C]); X = np.array([grade.spectrum(a, b) for a, b in zip(g.x, g.y)])
    main = np.where(Y[:, 0] > 50, "Al", "Cu"); P = grade.leave_one_out(X, Y); group = np.where(P[:, 0] > 50, "Al", "Cu")
    out = dict(specimens=len(g), base_metal_right=int((main == group).sum())); err = {}
    for b in ("Al", "Cu"):
        k = main == b; P[k] = grade.leave_one_out(X[k], Y[k])
        err[b] = {e: dict(range_wt=[round(float(Y[k, j].min()), 2), round(float(Y[k, j].max()), 2)], median_error=round(float(np.median(np.abs(P[k, j] - Y[k, j]))), 2), error_if_guessing_the_mean=round(float(np.median(np.abs(Y[k, j].mean() - Y[k, j]))), 2))
                  for j, e in enumerate(el) if Y[k, j].max() > .5 and e != b}
    rows = []
    for i in range(len(g)):
        t = [q for q, m in grade.grades({e: v for e, v in zip(el, Y[i])}, rel=0, floor=.05) if m <= 1]; p = grade.grades({e: float(v) for e, v in zip(el, P[i])})
        rows.append(dict(specimen=g.specimen[i], sold_as=g.material[i], grade_by_certificate=t, grade_by_spectrum=p[:4]))
    inside = [r for r in rows if r["grade_by_certificate"]]; outside = [r for r in rows if not r["grade_by_certificate"]]
    first = lambda r: r["grade_by_spectrum"][0] if r["grade_by_spectrum"] else (None, 9)
    out.update(errors=err, certificate_fits_a_grade_of_our_table=len(inside), of_those_right_grade_first=sum(first(r)[0] in r["grade_by_certificate"] for r in inside), certificate_fits_none=len(outside), of_those_given_a_grade_anyway=sum(first(r)[1] <= 1 for r in outside), rows=rows)
    return out


def iron_cobalt():
    import h5py
    d = RAW / "metals_libs_feco"; c = pd.read_excel(d / "sample_composition.xlsx", header=None).iloc[3:14, 1:4].apply(pd.to_numeric, errors="coerce").fillna(0).to_numpy(float); out = {}
    for f in sorted(d.glob("*.h5")):
        with h5py.File(f) as h:
            s = np.asarray(h["spectra"].attrs["samples"]).astype(int); w = h["wavelengths"][()] if "wavelengths" in h else h.attrs["wavelengths"]; Y = h["spectra"][()]
        o = np.argsort(w); X = np.array([grade.spectrum(w[o], np.clip(Y[s == n].mean(0)[o], 0, None)) for n in np.unique(s)])
        co = c[np.argsort(c[:, 0]), 2]; p = grade.leave_one_out(X, co[:, None], alphas=(1e-4, 1e-3, 1e-2))[:, 0]; inner = slice(1, -1)
        out[f.stem] = dict(samples=len(X), median_error_wt=round(float(np.median(np.abs(p - co))), 1), largest_error_between_the_ends=round(float(np.abs(p - co)[inner].max()), 1))
    return out


def xps():
    """Main metal found, other alloying metals found, and elements named that the sample shouldn't have (carbon, oxygen, nitrogen and implanted argon are normal on a surface)."""
    S = []
    for s in ("xps_metals_he", "xps_metals_o2", "xps_agpd", "xps_pdo"):
        for q in pd.read_parquet(ROOT / f"corpus/{s}.parquet").to_dict("records"):
            if json.loads(q["conditions"]).get("region") == "Survey":
                S.append((s, q["material_raw"], re.findall(r"[A-Z][a-z]?", q["material_raw"]), q["axis"], q["values"]))
    has = {"316L": ["Fe", "Cr", "Ni", "Mo", "Mn"], "Inconel 718": ["Ni", "Cr", "Fe", "Nb", "Mo"]}
    d = pd.read_parquet(ROOT / "corpus/metals/xps.parquet")
    S += [(q.source_id, f"{q.alloy}, {q.state}", has[q.alloy], q.x, q.y) for q in d[d.region == "Survey"].itertuples()]
    out = []
    for s, m, el, x, y in S:
        r = xps_elements.identify(np.asarray(x, float), np.asarray(y, float)); f = [e for e, *_ in r["elements"]]
        out.append(dict(part="tuning" if s in ("xps_metals_he", "xps_316l") else "held out", source=s, sample=m, main=el[0], main_found=el[0] in f, metals_found=[e for e in el if e in f], not_in_the_alloy=[e for e in f if e not in el + ["C", "O", "N", "Ar"]], source_eV=r["source"]))
    d = pd.DataFrame(out); return dict(summary={k: dict(surveys=len(g), sources=int(g.source.nunique()), main_metal_found=int(g.main_found.sum()), surveys_with_a_wrong_element=int((g.not_in_the_alloy.str.len() > 0).sum())) for k, g in d.groupby("part")}, rows=out)


if __name__ == "__main__":
    r = dict(xps=xps(), glow_discharge=glow(), libs_iron_cobalt=iron_cobalt()); (ROOT / "results/metals_elements.json").write_text(json.dumps(r, indent=1))
    print(json.dumps({k: {a: b for a, b in v.items() if a != "rows"} for k, v in r.items()}, indent=1))
    for q in r["glow_discharge"]["rows"]:
        if q["grade_by_certificate"] or q["grade_by_spectrum"]:
            print(q)
