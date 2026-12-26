"""Which grades and blends the corpus holds, by technique and laboratory, and where their melting peaks lie.

usage: python -m agents.lookalikes        writes reports/lookalikes_and_blends.md
"""
import json
import numpy as np, pandas as pd, pyarrow.parquet as pq

from .census import md
from .harvest import OUT, ROOT
from .splits import SAME_LAB

GRADES = ["HDPE", "LDPE", "LLDPE", "MDPE", "ULDPE", "UHMWPE", "PP", "PA6", "PA66", "PA11", "PA12", "PET", "PETG", "PBT", "PBAT", "PS", "HIPS", "ABS", "SAN", "PC", "EVA"]
KIND = {"infrared": "infrared", "raman": "Raman", "dsc": "DSC", "tga": "TGA", "xrd": "diffraction"}


def load():
    cols = ["record_id", "source_id", "measurement_type", "material_label", "grade", "material_raw", "components", "mixture_kind", "conditions", "simulated_flag", "label_basis", "sample_id"]
    d = pd.concat([pq.read_table(p, columns=cols).to_pandas() for p in sorted(OUT.glob("*.parquet"))], ignore_index=True)
    d = d[~d.simulated_flag.astype(bool) & ~d.label_basis.isin(["library_match", "doubtful"]) & d.measurement_type.isin(KIND)]
    lab = {s: g[0] for g in SAME_LAB for s in g}
    return d.assign(kind=d.measurement_type.map(KIND), lab=d.source_id.map(lambda s: lab.get(s, s)), name=d.grade.fillna(d.material_label))


def melting_peak(x, y, down):
    """Temperature of the largest endothermic peak above a straight baseline."""
    y = y if down else -y
    m = (x > 60) & (x < x.max() - 5)
    if m.sum() < 50:
        return np.nan
    z = y[m] - np.polyval(np.polyfit(x[m], y[m], 1), x[m])
    return x[m][z.argmax()] if z.max() > 4 * np.median(np.abs(z)) else np.nan


def peaks(d):
    rows = []
    q = d[(d.measurement_type == "dsc") & d.name.isin(GRADES)]
    for sid, g in q.groupby("source_id"):
        t = pq.read_table(OUT / f"{sid}.parquet", columns=["record_id", "axis", "values"]).to_pandas().set_index("record_id")
        for r in g.itertuples():
            c = json.loads(r.conditions)
            x, y = (np.asarray(v, float) for v in t.loc[r.record_id])
            if c.get("segment") == "cooling" or x[-1] < x[0]:
                continue
            way = c.get("exotherm_direction")
            z = y - np.polyval(np.polyfit(x, y, 1), x)
            rows.append((r.name, r.lab, melting_peak(x, y, way == "down" if way else z[x > 60].max(initial=0) > -z[x > 60].min(initial=0))))
    return pd.DataFrame(rows, columns=["grade", "lab", "peak"]).dropna()


def main():
    d = load()
    L = ["# Lookalikes and blends", "", "Written by `python -m agents.lookalikes`. Measured records only; spectra whose label comes from a library match are left out.", "",
         "## Grades: records (laboratories)", "", "A grade is counted only where the source names it. Sources stand for laboratories, except where several are known to share one.", ""]
    q = d[d.name.isin(GRADES)]
    t = q.groupby(["name", "kind"]).agg(n=("record_id", "size"), labs=("lab", "nunique"))
    t = t.apply(lambda r: f"{r.n:,} ({r.labs})", axis=1).unstack(fill_value="").reindex(GRADES)[[k for k in KIND.values()]]
    L += [md(t.reset_index(names="grade")), ""]
    p = peaks(d).groupby(["grade", "lab"]).peak.median().reset_index()
    g = p.groupby("grade").peak.agg(["size", "min", "median", "max"]).round(0).astype(int).reindex([x for x in GRADES if x in set(p.grade)])
    L += ["## Largest melting peak on heating, C", "", "One value per laboratory (the median of its runs), read by a program: largest endothermic peak above a straight line. Where the source does not say which way heat release points, the largest peak of either direction is taken. That can pick up cold crystallisation (PET near 129 C) or cooling, so read the median, not the ends. Amorphous plastics have none, so PS, ABS, PC, PETG are left out.", ""]
    keep = [x for x in g.index if x not in ("PS", "HIPS", "ABS", "SAN", "PC", "PETG", "EVA")]
    L += [md(g.loc[keep].rename(columns={"size": "laboratories", "min": "lowest", "max": "highest"}).reset_index()), ""]
    b = d[d.mixture_kind == "polymer_blend"].copy()
    b["parts"] = b.components.map(lambda c: json.loads(c) if isinstance(c, str) else {})
    b["stated"] = b.parts.map(lambda c: len(c) > 1 and all(v is not None for v in c.values()))
    b["blend"] = b.parts.map(lambda c: " + ".join(sorted(k for k in c if "copolymer" not in k)))
    b["share"] = b.parts.map(lambda c: "/".join(f"{c[k]:.0f}" for k in sorted(c) if "copolymer" not in k and c[k] is not None))
    s = b[b.stated & (b.blend != "")]
    r = [{"blend": n, "weight % tried": ", ".join(sorted(set(v.share))), **{k: int((v.kind == k).sum()) or "" for k in KIND.values()}, "laboratories": v.lab.nunique()} for n, v in s.groupby("blend")]
    L += ["## Polymer blends with stated weight fractions", "", md(pd.DataFrame(r).sort_values("blend")), "",
          f"{len(s):,} records. Another {int((~b.stated).sum()):,} records are blends whose fractions the source does not give."]
    (ROOT / "reports/lookalikes_and_blends.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
