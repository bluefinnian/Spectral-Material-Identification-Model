"""Build the file the identify tool loads: python -m ident.build

The shipped models use every source, dev and test. Their limits (temperature, novelty, conformal threshold) come from the evaluation, where every
source was predicted without itself. The accuracy to quote is the one in reports/ident_card.md, measured before the test sources were added.
--without A,B leaves whole sources out and --out writes elsewhere. The demonstration cases use such a model, because their curves are in the corpus.
The bundle holds spectra under non-commercial licences, so models/ stays out of the repository.
"""
import argparse, json, pickle
from pathlib import Path

import numpy as np

from agents.harvest import ROOT

from . import advice, fusion, grades, mix_benchmark, names as untaught
from .channels import Calibration, Channel, Fitted, dev_predictions
from .evaluate import corpus_version
from .preprocess import SPECS, process


def references(ch, k=4, seed=0, without=()):
    """A few average spectra per class for unmixing, from all sources, each of which must cover the whole grid."""
    from sklearn.cluster import KMeans
    from .data import NAMED, UNSEEN
    ok = ch.M.mean(1) > .97
    R, own, names = [], [], []
    for c in sorted(set(ch.d.y) - UNSEEN - set(NAMED["infrared"]) - {"silk"}):     # the mixture limits were measured without these
        i = np.flatnonzero((ch.d.y == c).to_numpy() & ok & ~ch.d.source.isin(["ftir_filter", *without]).to_numpy())
        if len(i) < 3:
            continue
        i = i if len(i) < 1500 else np.random.default_rng(seed).choice(i, 1500, replace=False)
        r = KMeans(min(k, len(i)), n_init=2, random_state=seed).fit(ch.X[i]).cluster_centers_ if len(i) > k else ch.X[i]
        R.append(r / np.linalg.norm(r, axis=1, keepdims=True)); own += [len(names)] * len(r); names.append(c)
    return dict(names=names, refs=np.vstack(R).astype("f4"), owner=np.array(own))


def add_private(ch):
    """Records in corpus/private/ join the training of the delivered file only. No score in this repository uses them, and neither they nor the file are published."""
    import pandas as pd
    rows, X, M = [], [], []
    for f in sorted((ROOT / "corpus/private").glob("*.parquet")):
        for r in pd.read_parquet(f).itertuples():
            if r.measurement_type == ch.name:
                x, m = process(r.axis, r.values, ch.name, r.value_kind)
                X.append(x); M.append(m); rows.append(dict(record_id=r.record_id, y=r.material_label, material_label=r.material_label, source=r.source_id, source_id=r.source_id, specimen=r.sample_id, sample_id=r.sample_id, part="train", dev=True))
    if rows:
        ch.d = pd.concat([ch.d, pd.DataFrame(rows)], ignore_index=True)
        ch.X, ch.M, ch.pure = np.vstack([ch.X, X]).astype("f4"), np.vstack([ch.M, M]), np.r_[ch.pure, np.ones(len(rows), bool)]


def main(seed=0, without=(), path=ROOT / "models/identify.pkl"):
    out, fu = dict(corpus=corpus_version(), without=sorted(without), channels={}, names={}), json.loads((ROOT / f"results/fusion_seed{seed}.json").read_text())
    for name in fusion.FUSABLE:
        ch = Channel(name)
        o = dev_predictions(ch, seed)
        cal = Calibration.fit(o)
        if name in ("infrared", "raman"):
            out["names"][name] = untaught.of(name, ch, without)[0]
        if name == "infrared":
            add_private(ch)
        f = Fitted(ch, np.flatnonzero(ch.pure & ~ch.d.source.isin(without).to_numpy()), seed)
        out["channels"][name] = dict(fitted=f, cal=cal, conflict_q=fusion.conflict_q(o, cal, fusion.METHOD[name]))
        if name == "infrared":
            out["unmix"], out["grade"] = references(ch, without=without), dict(PE=grades.trained("PE", without))
        print(name, len(f.lib.y), "library records", list(f.classes), flush=True)
    out["fusion"] = {k: fu[k] for k in ("universe", "weight", "limit", "reliability")}
    # On the 24 samples really measured by both, DSC with TGA alone answered every time and was right 15 times. Without a limit the pair abstains.
    out["fusion"]["limit"] = {k: v for k, v in out["fusion"]["limit"].items() if k != "dsc+tga"}
    out["advice"] = advice.examples(seed)
    out["advice_numbers"] = advice.number_examples(out["fusion"]["universe"])
    out["interval"] = json.loads((ROOT / f"results/ir_interval_SYNTHETIC_seed{seed}.json").read_text())
    out["second_share_above"] = json.loads((ROOT / f"results/ir_mixture_gate_seed{seed}.json").read_text())["second_share_above"]
    Path(path).parent.mkdir(exist_ok=True)
    with open(path, "wb") as h:
        pickle.dump(out, h)


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--seed", type=int, default=0)
    a.add_argument("--without", default=""); a.add_argument("--out", default=ROOT / "models/identify.pkl")
    o = a.parse_args()
    main(o.seed, [s for s in o.without.split(",") if s], o.out)
