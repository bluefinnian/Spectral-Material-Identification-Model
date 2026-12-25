"""The two trained models: a small 1D convolutional network and gradient boosting. Both read the output of preprocess.process.

Records are weighted so that one large source, or one specimen scanned sixty times, does not outvote the rest.
"""
import os

import numpy as np, pandas as pd

from .search import features


THREADS = int(os.environ.get("MMI_THREADS", os.cpu_count() or 1))  # set it to the cores a batch job was given


def weights(d):
    """1 / sqrt(records of that class in that source), and repeats of one specimen share the weight of about three records."""
    n = d.groupby(["source", "y"]).record_id.transform("size")
    k = d.groupby(["source", "specimen"]).record_id.transform("size")
    w = 1 / np.sqrt(n) * np.minimum(1, 3 / k) ** .5
    w = w / w.groupby(d.y).transform("sum") ** .5  # soften the class imbalance, do not remove it
    return (w / w.mean()).to_numpy("f4")


def inputs(X, M, axis):
    """Two views of each spectrum: the baseline-corrected one and its derivative, both with the windows scaled separately."""
    A, _ = features(X, M, axis, deriv=False)
    B, _ = features(X, M, axis, deriv=True)
    return np.stack([A, B], 1) * np.sqrt(len(axis)) / 2


class Boosting:
    def __init__(self, seed=0, rounds=120, leaves=15, lr=.1, cols=.2, min_leaf=10):
        self.p = dict(n_estimators=rounds, num_leaves=leaves, learning_rate=lr, colsample_bytree=cols, min_child_samples=min_leaf,
                      subsample=.7, subsample_freq=1, random_state=seed, verbose=-1, n_jobs=THREADS, reg_lambda=1.)

    def fit(self, X, M, y, w, axis):
        from lightgbm import LGBMClassifier
        self.axis = axis
        self.m = LGBMClassifier(**self.p).fit(inputs(X, M, axis).reshape(len(X), -1), y, sample_weight=w)
        self.classes = self.m.classes_
        return self

    def logits(self, X, M):
        P = self.m.predict_proba(inputs(X, M, self.axis).reshape(len(X), -1))
        return np.log(np.clip(P, 1e-6, 1))


class CNN:
    """Three convolution blocks and one hidden layer. Training spectra are altered the way instruments differ: axis shift, resolution, leftover baseline,
    noise, intensity slope, missing ends."""

    def __init__(self, seed=0, epochs=14, width=24, lr=2e-3, per_epoch=5000, dropout=.3, shift=1.0, blur=1.0, slope=.4, noise=.02, smoothing=.05):
        self.h = dict(epochs=epochs, width=width, lr=lr, per_epoch=per_epoch, dropout=dropout, shift=shift, blur=blur, slope=slope, noise=noise,
                      smoothing=smoothing)
        self.seed = seed

    def net(self, n, k):
        import torch.nn as nn
        w, p = self.h["width"], self.h["dropout"]
        b = lambda i, o: nn.Sequential(nn.Conv1d(i, o, 7, padding=3), nn.BatchNorm1d(o), nn.ReLU(), nn.MaxPool1d(2))
        return nn.Sequential(b(2, w), b(w, 2 * w), b(2 * w, 2 * w), nn.Flatten(), nn.Dropout(p), nn.Linear(2 * w * (n // 8), 96), nn.ReLU(),
                             nn.Dropout(p), nn.Linear(96, k))

    def alter(self, X, M, rng):
        from scipy.ndimage import gaussian_filter1d
        h, (n, L) = self.h, X.shape
        pos = np.arange(L)
        s = rng.normal(0, h["shift"], n)[:, None]
        q = np.clip(pos + s, 0, L - 1.001)
        i = q.astype(int)
        f = (q - i).astype("f4")
        r = np.arange(n)[:, None]
        Z = X[r, i] * (1 - f) + X[r, i + 1] * f
        part = np.array_split(rng.permutation(n), 4)  # four resolutions
        for k, g in enumerate(part[1:], 1):
            Z[g] = gaussian_filter1d(Z[g], h["blur"] * k / 2, axis=1)
        t = np.linspace(-1, 1, L)
        top = Z.max(1, keepdims=True)
        Z = Z * np.exp(rng.normal(0, h["slope"], n)[:, None] * t + rng.normal(0, h["slope"], n)[:, None] * (t ** 2 - .33))
        ph, fr = rng.uniform(0, 6.3, n)[:, None], rng.uniform(.5, 3, n)[:, None]
        Z = Z + top * np.abs(rng.normal(0, .05, n))[:, None] * (1 + np.sin(fr * 3 * t + ph)) + top * rng.normal(0, 1, Z.shape) * np.abs(rng.normal(0, h["noise"], n))[:, None]
        Mo = M.copy()
        for j in np.flatnonzero(rng.random(n) < .3):
            Mo[j, :rng.integers(1, L // 10)] = False
        return np.where(Mo, np.clip(Z, 0, None), 0).astype("f4"), Mo

    def fit(self, X, M, y, w, axis):
        import torch
        torch.manual_seed(self.seed)
        torch.set_num_threads(THREADS)
        rng, h = np.random.default_rng(self.seed), self.h
        self.axis = axis
        self.classes, t = np.unique(y, return_inverse=True)
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        self.m = self.net(X.shape[1], len(self.classes)).to(dev)
        steps = h["epochs"] * (h["per_epoch"] // 128)
        opt = torch.optim.AdamW(self.m.parameters(), lr=h["lr"], weight_decay=1e-2)
        sch = torch.optim.lr_scheduler.OneCycleLR(opt, h["lr"] * 2, total_steps=steps)
        loss = torch.nn.CrossEntropyLoss(label_smoothing=h["smoothing"])
        p = w / w.sum()
        self.m.train()
        for _ in range(h["epochs"]):
            i = rng.choice(len(X), h["per_epoch"], p=p)
            Z = torch.from_numpy(inputs(*self.alter(X[i], M[i], rng), axis).astype("f4")).to(dev)
            T = torch.from_numpy(t[i]).to(dev)
            for a in range(0, len(i) - 127, 128):
                opt.zero_grad()
                loss(self.m(Z[a:a + 128]), T[a:a + 128]).backward()
                opt.step(); sch.step()
        self.m = self.m.cpu().eval()   # a model trained on a graphics card is saved and used on any machine
        return self

    def logits(self, X, M):
        import torch
        Z = torch.from_numpy(inputs(X, M, self.axis).astype("f4"))
        with torch.no_grad():
            return torch.cat([torch.log_softmax(self.m(z), 1) for z in Z.split(2000)]).numpy()


MODELS = {"cnn": CNN, "boosting": Boosting}
