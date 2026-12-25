"""Hyperparameter sweep on dev sources. Each config is one row: mean over sources of the accuracy on a source it did not see."""
import numpy as np, pandas as pd

from .channels import Channel, balanced_weights, cross


def run(cfg, seed, out):
    rows = []
    for c in cfg["channels"]:
        ch = Channel(c)
        _, g = ch.folds()
        for kind in ("cnn", "boosting", "trees"):
            if (kind == "trees") != (c == "dsc") and not (c == "dsc" and kind == "boosting"):
                continue
            for o in cfg.get(kind, []):
                r = cross(ch, ch.dev, g, seed=seed, model=kind, opts=o, model_only=True)
                hit = r.classes[np.nanargmax(r.model, 1)] == r.y
                rows.append(dict(channel=c, model=kind, options=str(o), seed=seed, source_mean_accuracy=round(float((hit * balanced_weights(r.group)).sum()), 4),
                                 mean_class_recall=round(float(pd.Series(hit).groupby(r.y).mean().mean()), 4), records=len(r.y)))
                print(rows[-1], flush=True)
                pd.DataFrame(rows).to_csv(out / f"sweep_seed{seed}.csv", index=False)
