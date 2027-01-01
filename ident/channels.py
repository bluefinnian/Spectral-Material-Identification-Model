"""One interface for every trained channel: data, folds, search baseline, trained model, calibration, and the abstain rule.

Protocol. The census splits put whole sources in the test part. Everything here is chosen on the other sources ("dev"):
  1. out_of_source(): each dev source is predicted by a library and a model that never saw it.
  2. Calibration.fit(): temperature, novelty limit and conformal threshold come from those predictions, every source counting equally.
  3. The final library and model use all dev sources, and the test part is scored once.
"""
from dataclasses import dataclass, field

import numpy as np, pandas as pd
from scipy.optimize import minimize_scalar

from . import thermal
from .data import CEMENT, THIN, UNSEEN, load
from .models import MODELS, THREADS, Boosting, weights
from .preprocess import SPECS
from .search import Library, Nearest

CHANNELS = ("infrared", "raman", "reflectance", "dsc", "tga")
# chosen on dev sources only, see reports/sweep.csv. min_overlap: without it one flat epoxy curve that ends at 21 degC was the best match for 41 of 97 test
# curves. Dev sources, each left out in turn: 21 % right without the limit, 41, 47, 50, 51 and 49 % with 0.3, 0.5, 0.7, 0.8 and 0.9.
MODEL = {"infrared": ("cnn", {}), "raman": ("cnn", {}), "reflectance": ("cnn", {}), "dsc": ("trees", dict(leaf=3, cols=.3)), "tga": ("trees", dict(leaf=2, cols=.5))}
SEARCH = {"infrared": {}, "raman": {}, "reflectance": {}, "dsc": dict(deriv=False, min_overlap=.8), "tga": "distance"}
ALPHA_SET, ALPHA_NOVEL = .10, .05   # fixed before the test part was scored
MIN_RECORDS = 3
# TGA. Chosen on half of the laboratories (each left out in turn) and checked once on the other half; python -m ident.evaluate repeats the scores. The records of untaught materials
# are trained as one class of their own, and only cement may be named: a few plastics from a few laboratories each were named wrongly 8 to 30 times, whatever the rule.
OTHER = "~other"
NAMES_ONLY = {"tga": (CEMENT,)}
LIME = 2.               # cement is named only with the calcium hydroxide step, twice the loss around it (thermal.lime_step)
LEAST_LOSS = .02        # below this loss at 540 degC a curve is flat: a ceramic, a glass, a metal or unhydrated cement look the same


class Trees:
    """Extra trees on scalars and curve, for the small thermal set."""
    def __init__(self, seed=0, trees=500, leaf=1, cols="sqrt"):
        self.p = dict(n_estimators=trees, min_samples_leaf=leaf, max_features=cols, random_state=seed, n_jobs=THREADS)

    def fit(self, X, y, w):
        from sklearn.ensemble import ExtraTreesClassifier
        self.m = ExtraTreesClassifier(**self.p).fit(np.nan_to_num(X, nan=-100), y, sample_weight=w)
        self.classes = self.m.classes_
        return self

    def logits(self, X):
        return np.log(np.clip(self.m.predict_proba(np.nan_to_num(X, nan=-100)), 1e-3, 1))


class Fitted:
    """A library and a trained model that saw the same records."""
    def __init__(self, ch, idx, seed=0, model=None, opts=None, search=None, model_only=False):
        d = ch.d.iloc[idx]
        n = d.y.value_counts()
        self.classes = np.array(sorted(c for c in n.index if n[c] >= MIN_RECORDS and c not in UNSEEN))
        k = idx[d.y.isin(self.classes).to_numpy()]
        d, y = ch.d.iloc[k], ch.d.y.to_numpy()[k]
        self.ch, self.axis = ch.name, ch.axis
        ids = d.record_id.to_numpy()
        self.lib = Nearest(ch.X[k], y, thermal.tga_shape, ids) if ch.name == "tga" else Library(ch.X[k], ch.M[k], y, ch.axis, ids=ids, **(SEARCH[ch.name] if search is None else search))
        kind, base = MODEL[ch.name]
        kind, opts = model or kind, {**(base if model in (None, kind) else {}), **(opts or {})}
        if ch.name in NAMES_ONLY:
            u = idx[ch.d.y.iloc[idx].isin(UNSEEN).to_numpy()]
            if len(u):
                self.untaught = Nearest(ch.X[u], ch.d.material_label.iloc[u].to_numpy(str), thermal.tga_shape, ch.d.record_id.iloc[u].to_numpy())
                k = np.r_[k, u]
                d, y = ch.d.iloc[k].assign(y=[*y, *[OTHER] * len(u)]), np.r_[y, [OTHER] * len(u)].astype(object)
        w = weights(d.reset_index(drop=True))
        self.kind = kind
        if ch.Z is not None:
            self.model = (Trees(seed, **opts) if kind == "trees" else _Flat(seed, **opts)).fit(ch.Z[k], y, w)
        else:
            self.model = MODELS[kind](seed=seed, **opts).fit(ch.X[k], ch.M[k], y, w, ch.axis)
        self.model_only = model_only  # the sweep skips the search, which its rows do not use
        assert [c for c in self.model.classes if c != OTHER] == list(self.classes) == list(self.lib.classes)

    def raw(self, X, M, Z=None):
        S, hit, top = self.lib.best(X, M, return_hit=True) if not self.model_only else (np.zeros((len(X), len(self.classes))), None, np.zeros(len(X)))
        L = self.model.logits(Z) if Z is not None else self.model.logits(X, M)
        r = dict(search=S, model=L, hit=hit, top=top)
        if self.ch in NAMES_ONLY:
            o = np.asarray(self.model.classes) == OTHER
            r |= dict(model=L[:, ~o], other=np.exp(L[:, o]).sum(1), loss=1 - thermal.mass_rate(X)[0][:, -1], lime=thermal.lime_step(X))
        return r


class _Flat(Boosting):
    """Gradient boosting on a plain table, missing values left as missing."""
    def __init__(self, seed=0, rounds=150, leaves=7, lr=.07, cols=.3, min_leaf=3):
        super().__init__(seed, rounds, leaves, lr, cols, min_leaf)

    def fit(self, Z, y, w):
        from lightgbm import LGBMClassifier
        self.m = LGBMClassifier(**self.p).fit(Z, y, sample_weight=w)
        self.classes = self.m.classes_
        return self

    def logits(self, Z):
        return np.log(np.clip(self.m.predict_proba(Z), 1e-6, 1))


class Channel:
    def __init__(self, name):
        self.name = name
        if name == "dsc":
            self.d, self.X, self.M, self.S, self.read = thermal.table(include_mixtures=True)
            self.Z = thermal.model_inputs(self.X, self.S)
            self.axis = thermal.AXIS
            self.pure = self.d.mixture_kind.isna().to_numpy()
        elif name == "tga":
            self.d, self.X, self.M, self.S, self.read = thermal.tga_table()
            self.Z, self.axis = thermal.tga_inputs(self.X, self.S), thermal.TG_AXIS
            self.pure = self.d.mixture_kind.isna().to_numpy()
        else:
            self.d, self.X, self.M = load(name)
            self.axis, self.Z = SPECS[name].axis, None
            self.pure = np.ones(len(self.d), bool)
        self.dev = np.flatnonzero(self.d.dev & self.pure)
        self.test = np.flatnonzero(~self.d.dev & self.pure)
        self.rng = np.random.default_rng(0)

    def z(self, i):
        return None if self.Z is None else self.Z[i]

    def folds(self):
        """Dev sources, one held out at a time; sources with few records are pooled. With a single dev source, folds are specimens of that source."""
        d = self.d.iloc[self.dev]
        known = d[~d.y.isin(UNSEEN)]
        if known.source.nunique() == 1:
            s = known.specimen.unique()
            g = dict(zip(self.rng.permutation(s), np.arange(len(s)) % 5))
            return "specimen", d.specimen.map(g).to_numpy()
        n = known.source.value_counts()
        lim = 25 if self.Z is None else 5 if self.name == "dsc" else 1
        return "source", d.source.where(d.source.map(n).fillna(0) >= lim, "pooled small sources").to_numpy()


def balanced_weights(group):
    n = pd.Series(group).value_counts()
    return pd.Series(group).map(1 / n).to_numpy() / len(n)


@dataclass
class Out:
    """Out-of-source predictions on one shared class order; NaN for a class the fold's training did not hold."""
    classes: np.ndarray
    y: np.ndarray
    group: np.ndarray
    search: np.ndarray
    model: np.ndarray
    top: np.ndarray
    idx: np.ndarray
    kind: str = "source"
    more: dict = field(default_factory=dict)     # TGA: how much each curve looks like the untaught records, its loss and its calcium hydroxide step


def cross(ch, idx, group, kind="source", seed=0, **kw):
    """Predict every group of idx with a library and model fitted on the other groups."""
    y = ch.d.y.to_numpy()[idx]
    classes = np.array(sorted(set(y) - UNSEEN))
    S, L, top, ok = np.full((len(idx), len(classes)), np.nan), np.full((len(idx), len(classes)), np.nan), np.full(len(idx), np.nan), np.zeros(len(idx), bool)
    more = {}
    for g in pd.unique(group):
        te = group == g
        f = Fitted(ch, idx[~te], seed=seed, **kw)
        q = np.flatnonzero(te & named(y, f.classes))
        if not len(q):
            continue
        r = f.raw(ch.X[idx[q]], ch.M[idx[q]], ch.z(idx[q]))
        c = np.searchsorted(classes, f.classes)
        S[np.ix_(q, c)], L[np.ix_(q, c)], top[q], ok[q] = r["search"], r["model"], r["top"], True
        for m in ("other", "loss", "lime"):
            if m in r:
                more.setdefault(m, np.full(len(idx), np.nan))[q] = r[m]
    return Out(classes, y[ok], np.asarray(group)[ok], S[ok], L[ok], top[ok], idx[ok], kind, {m: v[ok] for m, v in more.items()})


def dev_predictions(ch, seed=0):
    """cross() over the dev sources, kept in cache/ because infrared takes minutes. Tied to the exact records, so a new corpus version is computed afresh."""
    import hashlib, pickle

    from agents.harvest import ROOT
    kind, g = ch.folds()
    tag = hashlib.sha256("|".join([str(len(ch.d)), *ch.d.record_id.iloc[ch.dev], *ch.d.y.iloc[ch.dev], *sorted(THIN), *map(str, g), str(MODEL[ch.name]), str(SEARCH[ch.name]), *(["other, 20 degree means, lime"] if ch.name == "tga" else [])]).encode()).hexdigest()[:10]
    f = ROOT / f"cache/dev_{ch.name}_{seed}_{tag}.pkl"
    if f.exists():
        return pickle.loads(f.read_bytes())
    o = cross(ch, ch.dev, g, kind, seed)
    f.parent.mkdir(exist_ok=True)
    f.write_bytes(pickle.dumps(o))
    return o


def softmax(L, t):
    L = np.where(np.isnan(L), -np.inf, L) * t
    L = L - L.max(1, keepdims=True)
    P = np.exp(L)
    return P / P.sum(1, keepdims=True)


BOTH = ("infrared", "raman", "tga")       # chosen on development laboratories, see ident/ranking.py


def together(name, P, S):
    """The order in which materials are listed: the mean of the model's and the search's probabilities. Giving a name still needs the model to be sure and both to agree;
    when they agree the mean has the same material first."""
    return (P + S) / 2 if name in BOTH else P


def unlike(r):
    """TGA: a flat curve, or one that looks more like the untaught records than like anything taught."""
    return (r["loss"] <= LEAST_LOSS) | (r["other"] > .5)


def sure(channel, r, classes, P):
    """TGA's rule for giving a name: a material in NAMES_ONLY, more likely than not once the untaught class has taken its share, the search puts it first as well, and the
    curve shows the calcium hydroxide step of hydrated cement."""
    best = P.argmax(1)
    return np.isin(np.asarray(classes)[best], NAMES_ONLY[channel]) & (P.max(1) * (1 - r["other"]) > .5) & (np.nanargmax(r["search"], 1) == best) & (r["lime"] > LIME) & ~unlike(r)


def thin(classes, best):
    """Is the best class one that may be on the shortlist and is never named (data.THIN)?"""
    return np.isin(np.asarray(classes)[best], list(THIN))


def named(y, classes):
    """Records of a material that is taught and may be named."""
    return np.isin(y, classes) & ~np.isin(y, list(THIN))


def weighted_quantile(v, w, q):
    o = np.argsort(v)
    c = np.cumsum(w[o]) / w.sum()
    return v[o][min(np.searchsorted(c, q), len(v) - 1)]


@dataclass
class Calibration:
    classes: np.ndarray
    t_search: float = 1.
    t_model: float = 1.
    novel: float = 0.          # lowest library correlation of a material that counts as known
    q: dict = field(default_factory=dict)       # conformal threshold on 1 - p(true), per method
    basis: str = "source"
    n: int = 0

    @classmethod
    def fit(cls, o, alpha_set=ALPHA_SET, alpha_novel=ALPHA_NOVEL):
        w, true = balanced_weights(o.group), np.searchsorted(o.classes, o.y)
        r = np.arange(len(o.y))
        c = cls(o.classes, basis=o.kind, n=len(o.y))
        for m, lo, hi in (("search", .05 if getattr(o, "more", None) else 1, 300), ("model", .02, 5)):     # a distance in per cent needs a smaller factor than a correlation
            nll = lambda lt: -(w * np.log(np.clip(softmax(getattr(o, m), np.exp(lt))[r, true], 1e-9, 1))).sum()
            t = float(np.exp(minimize_scalar(nll, bounds=(np.log(lo), np.log(hi)), method="bounded").x))
            setattr(c, "t_" + m, t)
            s = 1 - softmax(getattr(o, m), t)[r, true]
            level = min(1, (1 - alpha_set) * (1 + 1 / len(s)))
            c.q[m] = float(weighted_quantile(s, w, level))
            # With so few sources one more or one less moves this threshold a lot, so it must also hold with any one of them left out: the most cautious value counts.
            if o.kind == "source" and len(set(o.group)) > 2:
                c.q[m] = max(c.q[m], *(float(weighted_quantile(s[k], balanced_weights(o.group[k]), level)) for k in (o.group != g for g in np.unique(o.group))))
        c.novel = float(weighted_quantile(o.top, w, alpha_novel))
        return c

    def unknown(self, r, novel=None):
        """Is the sample too unlike everything taught to have a say?"""
        new = r["top"] < (self.novel if novel is None else novel)
        return new | unlike(r) if "other" in r else new

    def proba(self, r, method="model"):
        return softmax(r[method], getattr(self, "t_" + method))

    def decide(self, r, method="model", q=None, novel=None, classes=None):
        """(probabilities, best label index, answered?, set size, novel?). classes: the names of the columns, if they are not the calibration's own."""
        classes = self.classes if classes is None else classes
        P = self.proba(r, method)
        size = (1 - P <= (self.q[method] if q is None else q)).sum(1)
        new = self.unknown(r, novel)
        best = P.argmax(1)
        if "other" in r and method == "model":
            return P, best, sure("tga", r, classes, P), size, new
        return P, best, (size == 1) & ~new & ~thin(classes, best), size, new


def ece(p, hit, bins=10):
    """Expected calibration error with equal-count bins, and the bins themselves."""
    o = np.argsort(p)
    B = [(p[b].mean(), hit[b].mean(), len(b)) for b in np.array_split(o, min(bins, max(1, len(p) // 5))) if len(b)]
    return sum(n * abs(a - c) for a, c, n in B) / len(p), B


def cluster_ci(stat, clusters, n=1000, seed=0, level=.95):
    """Percentile interval of stat(row indices), resampling whole specimens, because repeat scans of one specimen are not independent."""
    rng = np.random.default_rng(seed)
    code, u = pd.factorize(pd.Series(clusters))
    rows = pd.Series(np.arange(len(code))).groupby(code).apply(np.array).tolist()
    v = [stat(np.concatenate([rows[k] for k in rng.integers(len(u), size=len(u))])) for _ in range(n)]
    return tuple(np.nanquantile(v, [(1 - level) / 2, (1 + level) / 2]))
