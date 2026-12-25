"""Is fluorescence why Raman spectra are misread? Compares background height with outcome on the largest held-out source: python -m ident.raman_background"""
import json

import numpy as np, pandas as pd
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from sklearn.metrics import roc_auc_score

from agents.harvest import OUT, ROOT


def height(y):
    """Median background over the strongest line above it. Not defined for a flat record."""
    y = np.asarray(y, float) - np.min(y)
    b = uniform_filter1d(minimum_filter1d(y, 25), 25)
    return np.median(b) / max((y - b).max(), 1e-9)


if __name__ == "__main__":
    p = pd.read_csv(ROOT / "results/pred_raman_seed0.csv")
    p = p[p.known & (p.source == "os_slopp")]
    v = pd.read_parquet(OUT / "os_slopp.parquet", columns=["record_id", "values"]).set_index("record_id")["values"]
    h, wrong = np.array([height(v[i]) for i in p.record_id]), (p.model_label != p.y).to_numpy()
    r = dict(source="os_slopp", records=len(p), misread=int(wrong.sum()), auc_background=round(float(roc_auc_score(wrong, h)), 2))
    (ROOT / "results/raman_background.json").write_text(json.dumps(r)); print(r)
