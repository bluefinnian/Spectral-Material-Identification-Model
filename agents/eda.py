"""One line of numbers per record and per source, so odd axes, units, flat signals and repeats show before anything is counted.

usage: python -m agents.eda        -> reports/eda/<source_id>.csv (record features) and reports/eda_summary.csv
The .csv files are the input for the exploratory-data-analysis skill (missingness, leakage and distribution reports, reports/eda/*.json).
"""
import json
import numpy as np, pandas as pd

from .harvest import OUT, ROOT

THERMAL = ("dsc", "dsc_isothermal", "dsc_oxidation", "tga")


def features(d):
    r = pd.DataFrame({k: d[k] for k in ("record_id", "material_label", "measurement_type", "value_kind", "instrument", "sample_id", "label_basis")})
    if d["axis"].notna().all():
        ax, v = d["axis"], d["values"]
        r["points"] = ax.map(len)
        r["axis_first"], r["axis_last"] = ax.map(lambda a: a[0]), ax.map(lambda a: a[-1])
        r["axis_step_median"] = ax.map(lambda a: float(np.median(np.abs(np.diff(a)))))
        r["axis_monotonic"] = ax.map(lambda a: bool((np.diff(a) > 0).all() or (np.diff(a) < 0).all()))
        r["value_min"], r["value_max"] = v.map(np.min), v.map(np.max)
        r["value_std"] = v.map(np.std)
        r["at_max_share"] = v.map(lambda y: float(np.mean(y == y.max())))  # high = detector saturated or clipped
    c = d.conditions.map(lambda s: json.loads(s) if isinstance(s, str) else {})
    for k in ("heating_rate_K_min", "cooling_rate_K_min", "sample_mass_mg", "atmosphere", "pan_type", "axis_suspect"):
        if c.map(lambda x: k in x).any():
            r[k] = c.map(lambda x: x.get(k))
    return r


def main():
    (ROOT / "reports/eda").mkdir(parents=True, exist_ok=True)
    S = []
    for p in sorted(OUT.glob("*.parquet")):
        d = pd.read_parquet(p)
        r = features(d)
        r.to_csv(ROOT / f"reports/eda/{p.stem}.csv", index=False)
        for (t, k), g in r.groupby(["measurement_type", "value_kind"], dropna=False):
            s = dict(source_id=p.stem, measurement_type=t, value_kind=k, records=len(g), specimens=g.sample_id.nunique(), instruments=g.instrument.nunique(), classes=g.material_label.nunique(), unmapped=int((g.material_label == "unmapped").sum()))
            if "points" in g:
                s |= dict(points_min=g.points.min(), points_max=g.points.max(), axis_low=min(g.axis_first.min(), g.axis_last.min()), axis_high=max(g.axis_first.max(), g.axis_last.max()), value_low=g.value_min.min(),
                          value_high_median=g.value_max.median(), value_high=g.value_max.max(), clipped=int((g.at_max_share > 0.02).sum()),
                          non_monotonic_axis=int((~g.axis_monotonic).sum()) if t not in THERMAL else None)
            S.append(s)
    pd.DataFrame(S).to_csv(ROOT / "reports/eda_summary.csv", index=False, float_format="%.5g")


if __name__ == "__main__":
    main()
