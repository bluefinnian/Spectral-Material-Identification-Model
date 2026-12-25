"""The element finder of agents/eds.py on every EDS spectrum in the corpus with a stated composition: python -m ident.eds_corpus

The corpus holds one laboratory's spectra (NIST) from four detectors, nearly all at 5 keV; the few at 10 to 20 keV are pure copper. So this tests whether elements
are found, not whether an alloy grade is named: at 5 keV the K lines of Cr, Fe, Ni and Cu are not excited. Repeats of one material on one detector are averaged first,
because 145 of the spectra are copper. The settings are the second ones of agents/eds_measured.py, unchanged.
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np, pandas as pd

from agents.eds import EV, WIDER, identify_and_quantify, lines
from agents.harvest import OUT, ROOT


def one(a):
    x, y, kv, comp = a
    b = np.histogram(1000 * np.asarray(x, float), np.arange(0, 20480 + EV, EV) - EV / 2, weights=np.asarray(y, float))[0]
    try:
        got, _, _ = identify_and_quantify(b, e0=kv, fit_detector=True, elements=WIDER)
    except (ValueError, np.linalg.LinAlgError) as e:
        return dict(error=str(e))
    want = [e for e, w in comp.items() if w >= 1 and e in WIDER and any(.95 < q[0] < .9 * kv for q in lines(e, kv))]
    return dict(want=len(want), found=sum(e in got for e in want), missed=" ".join(e for e in want if e not in got), false_any=" ".join(e for e in got if e not in comp),
                false_5=" ".join(f"{e} {v:.0f}" for e, v in got.items() if v >= 5 and e not in comp))


def run():
    d = pd.read_parquet(OUT / "eds_nist.parquet", columns=["record_id", "material_raw", "conditions", "instrument", "axis", "values", "axis_unit"])
    assert set(d.axis_unit) == {"keV"}
    c = d.conditions.map(json.loads)
    d = d.assign(kv=c.map(lambda q: q["beam_kV"]), comp=c.map(lambda q: q["composition_wt_pct"]))
    d = d[d.comp.notna()].reset_index(drop=True)
    with ProcessPoolExecutor(2) as ex:
        r = list(ex.map(one, zip(d.axis, d["values"], d.kv, d.comp), chunksize=8))
    return pd.concat([d[["record_id", "material_raw", "instrument", "kv"]], pd.DataFrame(r)], axis=1)


def summary(d):
    d = d[d.want > 0] if "error" not in d else d[d.error.isna() & (d.want > 0)]
    g = d.assign(instrument=d.instrument.str.replace(" (NIST)", ""), share=d.found / d.want, f5=d.false_5.fillna("") != "", fa=d.false_any.fillna("") != "")
    m = g.groupby(["instrument", "kv", "material_raw"])[["share", "f5", "fa"]].mean()
    return m.groupby(["instrument", "kv"]).agg(materials=("share", "size"), elements_found=("share", "mean"), false_element=("fa", "mean"), false_element_above_5_percent=("f5", "mean")).assign(spectra=g.groupby(["instrument", "kv"]).size()).reset_index()


if __name__ == "__main__":
    t = run()
    t.to_csv(ROOT / "results/eds_corpus.csv", index=False)
    s = summary(t); s.round(3).to_csv(ROOT / "results/eds_corpus_summary.csv", index=False)
    print(s.round(3).to_string()); print(t.false_5.value_counts().head(12))
