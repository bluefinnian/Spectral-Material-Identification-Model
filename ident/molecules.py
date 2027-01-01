"""Mass spectra and NMR peak lists: which molecule is it? Search baseline, trained re-ranker, and when to say nothing.

python -m ident.molecules build         writes models/molecules.pkl from the runs below (it holds the spectra: never publish it)
python -m ident.molecules EI            one family: EI, MS/MS, 13C or 1H; add "nmrexp" to leave the nmrshiftdb2 rows out of an NMR family

A molecule is counted as right when the connectivity is right (first InChIKey block; mirror images look the same). The library is every training spectrum. The search
compares the query with each library spectrum and takes the best one. The model is a second look at the search's twenty best molecules: it learns, on spectra from
laboratories (mass spectra) or papers (NMR) left out in turn, which of them deserve belief. Both name a molecule only above a limit that keeps names 95 % right on
development groups, molecules missing from the library included. Test groups are used once, at the end.

MS/MS has a wider second look (weigh): each candidate's best score over all its spectra, the same scores without the precursor peak, how many laboratories measured the candidate, and how many known
molecules share its formula, because most confident mistakes were isomers. Salts and tautomers of one substance count as one there (ident.substances).
"""
import hashlib, inspect, json, os, pickle, re, sys
import numpy as np, pandas as pd
from numba import njit, prange

from agents.harvest import ROOT

DATA = ROOT / "corpus/molecules"        # built by agents.molecules; the spectra are not in git
FAMILIES = ("EI", "MS/MS", "13C", "1H")
TOP, TARGET = 20, .95
WIDE = 20000                    # development questions for the MS/MS re-ranker
LOW = r"QQ|QQQ|-IT$|QIT|[Ii]on [Tt]rap|EI-B|EI-Q$|EBEB"  # instruments that resolve about one mass unit
MS_FEATURES = ["cosine", "weighted cosine", "entropy similarity", "query explained", "library explained", "peaks matched", "precursor error"]
NMR_FEATURES = ["overlap", "matched close", "matched wide", "mean error", "shift offset", "peaks in library", "multiplicity agreement"]


@njit(cache=True)
def _h(a):
    return -a * np.log(a) if a > 0 else 0.


@njit(parallel=True, cache=True)
def ms_scores(qx, qy, qp, qlow, start, X, Y, P, low, cand, a, b):
    """Features of one query against candidate library spectra. Peak lists sorted by m/z, intensities summing to 1. A peak pairs with the nearest free one in reach."""
    out = np.zeros((len(cand), 7), np.float32)
    ent = 0.
    nq = np.zeros(3)
    for i in range(len(qx)):
        ent += _h(qy[i]); nq[0] += qy[i]; nq[1] += qx[i] ** (2 * a) * qy[i] ** (2 * b)
    for c in prange(len(cand)):
        k = cand[c]
        s, e = start[k], start[k + 1]
        rough = qlow or low[k]
        dot = wdot = en = mix = expl_q = expl_l = n = ln = 0.
        for j in range(s, e):
            en += _h(Y[j]); ln += X[j] ** (2 * a) * Y[j] ** (2 * b)
        i, j = 0, s
        both = 0.
        while i < len(qx) and j < e:
            tol = .4 if rough else max(.01, 2e-5 * qx[i])
            d = X[j] - qx[i]
            if d < -tol:
                j += 1
            elif d > tol:
                i += 1
            else:
                if j + 1 < e and abs(X[j + 1] - qx[i]) < abs(d):
                    j += 1
                    continue
                dot += np.sqrt(qy[i] * Y[j]); wdot += (qx[i] * X[j]) ** a * (qy[i] * Y[j]) ** b
                expl_q += qy[i]; expl_l += Y[j]; n += 1
                both += _h((qy[i] + Y[j]) / 2) - _h(qy[i] / 2) - _h(Y[j] / 2)
                i += 1; j += 1
        # entropy of the merged spectrum = halves of all peaks, corrected where two peaks merge
        mix = .5 * (ent + en) + np.log(2.) + both
        out[c, 0], out[c, 1] = dot, wdot / np.sqrt(nq[1] * ln)
        out[c, 2] = 1 - (2 * mix - ent - en) / np.log(4.)
        out[c, 3], out[c, 4], out[c, 5] = expl_q, expl_l, n
        out[c, 6] = abs(qp - P[k]) if qp > 0 and P[k] > 0 else np.nan
    return out


@njit(parallel=True, cache=True)
def nmr_scores(qx, qm, start, X, M, cand, width, selves):
    """Features of one shift list against candidates. overlap: Gaussian overlap of two stick spectra, as a cosine; the others come from pairing shifts in order."""
    out = np.zeros((len(cand), 7), np.float32)
    self_q = 0.
    for i in range(len(qx)):
        for j in range(len(qx)):
            self_q += np.exp(-.25 * ((qx[i] - qx[j]) / width) ** 2)
    for c in prange(len(cand)):
        s, e = start[cand[c]], start[cand[c] + 1]
        dot, self_l, first = 0., selves[cand[c]], s
        for i in range(len(qx)):
            while first < e and X[first] < qx[i] - 8 * width:
                first += 1
            for j in range(first, e):
                if X[j] > qx[i] + 8 * width:
                    break
                d = (qx[i] - X[j]) / width
                dot += np.exp(-.25 * d * d)
        i, j, close, wide, err, off, same = 0, s, 0., 0., 0., 0., 0.
        while i < len(qx) and j < e:
            d = X[j] - qx[i]
            if d < -6 * width:
                j += 1
            elif d > 6 * width:
                i += 1
            else:
                if j + 1 < e and abs(X[j + 1] - qx[i]) < abs(d):
                    j += 1
                    continue
                wide += 1; close += abs(d) < width; err += abs(d); off += d; same += qm[i] == M[j] and qm[i] > 0
                i += 1; j += 1
        n = max(len(qx), e - s)
        out[c, 0] = dot / np.sqrt(self_q * self_l)
        out[c, 1], out[c, 2] = close / n, wide / n
        out[c, 3], out[c, 4] = (err / wide / width, off / wide / width) if wide else (9., 0.)
        out[c, 5], out[c, 6] = e - s, same / wide if wide else 0.
    return out


def clean_ms(x, y, keep=100):
    """Sorted peaks, at most `keep`, above 0.2 % of the largest, intensities summing to 1."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y) & (x > 0) & (y > 0)
    x, y = x[ok], y[ok]
    if not len(x):
        return x, y
    ok = y >= .002 * y.max()
    if ok.sum() > keep:
        ok &= y >= np.sort(y)[-keep]
    x, y = x[ok], y[ok]
    o = np.argsort(x)
    return x[o], y[o] / y.sum()


@njit(parallel=True, cache=True)
def nmr_self(start, X, width):
    """Overlap of every library list with itself, the norm in nmr_scores."""
    out = np.zeros(len(start) - 1)
    for k in prange(len(out)):
        for i in range(start[k], start[k + 1]):
            for j in range(start[k], start[k + 1]):
                out[k] += np.exp(-.25 * ((X[i] - X[j]) / width) ** 2)
    return out


LETTER = {"s": 1, "d": 2, "t": 3, "q": 4, "m": 5}


def clean_nmr(x, mult=None):
    x = np.asarray(x, float)
    m = np.array([LETTER.get(str(v).strip().lower()[:1], 0) for v in mult], np.int8) if mult is not None and len(mult) == len(x) else np.zeros(len(x), np.int8)
    ok = np.isfinite(x)
    o = np.argsort(x[ok])
    return x[ok][o], m[ok][o]


MASS = dict(H=1.00783, D=2.0141, C=12., N=14.00307, O=15.99491, F=18.9984, Na=22.98977, Mg=23.98504, Al=26.98154, Si=27.97693, P=30.97376, S=31.97207, Cl=34.96885, K=38.96371, Ca=39.96259, Cr=51.94051, Mn=54.93804, Fe=55.93494,
            Co=58.93319, Ni=57.93534, Cu=62.9296, Zn=63.92914, Ga=68.92557, Ge=73.92118, As=74.92159, Se=79.91652, Br=78.91834, Sn=119.9022, I=126.90447, B=11.00931, Hg=201.97064, Pb=207.97665, Ti=47.94795, Zr=89.9047, Mo=97.90541, W=183.95093, Pt=194.96479)


def mass(formula):
    """Mass of the main isotopes, NaN if an element is not in the list."""
    return sum(MASS.get(e, np.nan) * int(n or 1) for e, n in re.findall(r"([A-Z][a-z]?)(\d*)", str(formula))) or np.nan


def too_heavy(d):
    """Electron-impact spectra with ions heavier than their molecule. Metabolites are often measured as trimethylsilyl derivatives and filed under the free molecule: the spectrum is
    then of another substance. 12 mass units of room for isotopes of chlorine and bromine; ions under 10 % of the largest do not count."""
    return np.array([bool(((np.asarray(x) > mass(f) + 12) & (np.asarray(y) >= .1 * np.max(y))).any()) for x, y, f in zip(d.mz, d.intensity, d.formula)])


class Spectra:
    """One family's spectra, flat arrays."""

    def __init__(self, family, d):
        self.family, self.nmr = family, family in ("13C", "1H")
        pairs = [clean_nmr(x, m) for x, m in zip(d.shift_ppm, d.multiplicity)] if self.nmr else [clean_ms(x, y) for x, y in zip(d.mz, d.intensity)]
        ok = np.array([len(p[0]) > 0 for p in pairs])
        self.d = d[ok].reset_index(drop=True)
        pairs = [p for p, k in zip(pairs, ok) if k]
        self.start = np.r_[0, np.cumsum([len(p[0]) for p in pairs])].astype(np.int64)
        self.X, self.Y = np.concatenate([p[0] for p in pairs]), np.concatenate([p[1] for p in pairs])
        self.key = self.d.inchikey14.to_numpy(object)
        self.code = pd.factorize(self.key)[0]
        self.width = 0. if not self.nmr else .4 if family == "13C" else .04
        if self.nmr:
            self.selves = nmr_self(self.start, self.X, self.width)
        else:
            self.P = self.d.precursor_mz.astype(float).fillna(-1).to_numpy() if family == "MS/MS" else np.full(len(self.d), -1.)
            self.low = self.d.instrument_type.fillna("").str.contains(LOW).to_numpy() | (family == "EI")
            self.mode = (self.d.ion_mode == "negative").to_numpy()
        self.who = self.key
        if family == "MS/MS":
            one = pd.read_csv(ROOT / "data/molecules/same_substance.csv").set_index("inchikey14").key
            self.who = self.d.inchikey14.map(one).fillna(self.d.inchikey14).to_numpy(object)
            self.who_code = pd.factorize(self.who)[0]
            self.lab = pd.factorize(self.d.group)[0]

    def bare(self):
        """The spectra without the precursor peak and anything above it, intensities summing to 1 again."""
        if "_bare" not in self.__dict__:
            owner = np.repeat(np.arange(len(self.d)), np.diff(self.start))
            keep = ~((self.P[owner] > 0) & (self.X > self.P[owner] - 1.5))
            o, y = owner[keep], self.Y[keep]
            left = np.bincount(o, y, minlength=len(self.d))
            self._bare = np.r_[0, np.cumsum(np.bincount(o, minlength=len(self.d)))].astype(np.int64), self.X[keep], y / np.maximum(left[o], 1e-12), left
        return self._bare

    def labs(self, lib):
        """How many laboratories in `lib` measured each substance."""
        kept = self.__dict__.setdefault("_labs", {})
        if id(lib) not in kept:
            u = np.unique(np.stack([self.who_code[lib], self.lab[lib]], 1), axis=0)
            kept[id(lib)] = lib, np.bincount(u[:, 0], minlength=self.who_code.max() + 1)     # lib is kept too, so its id stays its own
        return kept[id(lib)][1]

    def __getstate__(self):
        return {k: v for k, v in self.__dict__.items() if k not in ("_bare", "_labs")}

    def query(self, i):
        s, e = self.start[i], self.start[i + 1]
        return (self.X[s:e], self.Y[s:e]) + (() if self.nmr else (self.P[i], self.low[i], self.mode[i]))

    def candidates(self, q, lib):
        """MS/MS: same polarity and the same precursor mass, where both state one."""
        if self.family != "MS/MS":
            return lib
        _, _, p, low, mode = q
        c = lib[self.mode[lib] == mode]
        return c if p <= 0 else c[(self.P[c] <= 0) | (np.abs(self.P[c] - p) <= np.where(low | self.low[c], .5, max(.01, 1e-5 * p)))]

    def match(self, q, lib):
        c = self.candidates(q, lib)
        if self.nmr:
            return c, nmr_scores(q[0], q[1], self.start, self.X, self.Y, c, self.width, self.selves)
        return c, ms_scores(q[0], q[1], q[2], q[3], self.start, self.X, self.Y, self.P, self.low, c, *((1.3, .53) if self.family == "EI" else (.5, .5)))

    @property
    def names(self):
        return NMR_FEATURES if self.nmr else MS_FEATURES


def shortlist(S, q, lib, by):
    """The twenty best molecules by search score `by` (a feature), one row each: features of its best spectrum plus how it stands against the others."""
    c, f = S.match(q, lib)
    if not len(c):
        return None
    s = f[:, by]
    k = S.code[c]
    every = np.argsort(-s, kind="stable")
    o = every[:4000]
    _, first = np.unique(k[o], return_index=True)
    o = o[np.sort(first)][:TOP]
    t = pd.DataFrame(f[o], columns=S.names)
    t["molecule"], t["row"] = S.key[c[o]], c[o]
    t["spectra near the top"] = (k[every[:400]][:, None] == k[o]).sum(0).astype(float)
    v = t[S.names[by]].to_numpy()
    t["rank"], t["below the best"] = np.arange(len(t)), v[0] - v
    rest = np.array([np.delete(v, i).max() if len(v) > 1 else 0 for i in range(len(v))])
    t["lead"] = v - rest
    x = q[0]
    t["query peaks"], t["candidates"] = len(x), min(len(np.unique(k)), 5000)
    if not S.nmr:
        t["largest query peak"], t["precursor"] = q[1].max(), q[2]
    return t


EVIDENCE = {"best cosine": 0, "best entropy": 1, "best cosine bare": 2, "best entropy bare": 3, "best peaks bare": 4}


def weigh(S, q, lib):
    """MS/MS: the twenty best substances with all the evidence for each, one row each."""
    c = S.candidates(q, lib)
    if not len(c):
        return None
    f = ms_scores(*q[:4], S.start, S.X, S.Y, S.P, S.low, c, .5, .5)
    start, X, Y, left = S.bare()
    x, y = q[0], q[1]
    if q[2] > 0:
        x, y = x[x <= q[2] - 1.5], y[x <= q[2] - 1.5]
    share = y.sum()
    g = np.nan_to_num(ms_scores(x, y / share, q[2], q[3], start, X, Y, S.P, S.low, c, .5, .5)) if len(x) else np.zeros_like(f)
    u, inv = np.unique(S.who_code[c], return_inverse=True)
    best = np.full((len(u), 5), -1.)
    for h, v in enumerate((f[:, 0], f[:, 2], g[:, 0], g[:, 2], g[:, 5])):
        np.maximum.at(best[:, h], inv, v)
    o = np.argsort(-best[:, :4].sum(1), kind="stable")[:TOP]
    each = f[:, 0] + f[:, 2] + g[:, 0] + g[:, 2]
    row, three = [], []
    for j in o:
        r = np.flatnonzero(inv == j)
        r = r[np.argsort(-each[r], kind="stable")]
        row.append(r[0]); three.append(each[r[:3]].mean())
    row = np.array(row)
    t = pd.DataFrame(f[row], columns=MS_FEATURES)
    for k, h in (("cosine bare", 0), ("entropy similarity bare", 2), ("query explained bare", 3), ("library explained bare", 4), ("peaks matched bare", 5)):
        t[k] = g[row, h]
    for k, h in EVIDENCE.items():
        v, w = best[o, h], np.sort(best[:, h])[::-1]
        t[k], t[k + " lead"] = v, np.where(v >= w[0], v - (w[1] if len(w) > 1 else 0), v - w[0])
    s = each[row]
    t["three best spectra"], t["spectra"], t["rank"], t["sum"] = three, np.bincount(inv)[o], np.arange(len(o)), s
    t["sum lead"] = s - np.array([np.delete(s, a).max() if len(s) > 1 else 0 for a in range(len(s))])
    total = best[:, :4].sum(1)
    t["candidates"], t["near the best"] = len(u), (total > total.max() - .3).sum()
    t["query peaks"], t["query peaks bare"], t["query share bare"] = len(q[0]), len(x), share
    t["query entropy"], t["precursor"], t["unit resolution"] = -(q[1] * np.log(q[1])).sum(), q[2], float(q[3])
    labs = S.labs(lib)[S.who_code[c[row]]]
    first = int(np.argmax(s))
    second = int(np.argsort(-s, kind="stable")[1]) if len(s) > 1 else first
    t["laboratories"], t["laboratories of the rival"] = labs, np.where(np.arange(len(s)) == first, labs[second], labs[first])
    for k in ("isomers", "has NMR", "natural product"):
        t[k] = S.d[k].to_numpy(float)[c[row]]
    t["molecule"], t["row"] = S.who[c[row]], c[row]
    return t


def common(d):
    """What other tables say of each molecule: how many known molecules share its formula, whether it has an NMR spectrum, whether it is a natural product. Test spectra are not counted."""
    ms = pd.read_parquet(DATA / "ms.parquet", columns=["record_id", "inchikey14", "formula"]).merge(pd.read_csv(ROOT / "splits/molecules_ms.csv", usecols=["record_id", "part"]), on="record_id")
    nmr, plants, own = pd.read_parquet(DATA / "nmr.parquet"), pd.read_parquet(DATA / "natural_products.parquet", columns=["inchikey14", "formula"]), pd.read_parquet(DATA / "molecules.parquet", columns=["inchikey14", "formula"])
    t = pd.concat([v[["inchikey14", "formula"]] for v in (ms[ms.part != "test"], nmr, plants, own) if "formula" in v]).dropna()
    clean = lambda v: v.astype(str).str.replace(r"[\[\]\d]*[+-]+$", "", regex=True)
    t = t.assign(formula=clean(t.formula))[lambda v: v.formula != ""].drop_duplicates("inchikey14")
    n = t.formula.value_counts()
    return d.assign(**{"isomers": clean(d.formula.fillna("")).map(n).fillna(1), "has NMR": d.inchikey14.isin(set(nmr.inchikey14)), "natural product": d.inchikey14.isin(set(plants.inchikey14))})


PRIVATE = r"NC-ND|HMDB"       # licences that allow private use only: in the local tool, never in a published score or file


def load(family, nmrexp_only=False, shipped=False):
    """shipped: the library of the local tool, with the private rows and the pyrolysis products that were named from their ions without a standard."""
    kind = "nmr" if family in ("13C", "1H") else "ms"
    t = pd.read_parquet(DATA / f"{kind}.parquet")
    d = t.merge(pd.read_csv(ROOT / f"splits/molecules_{kind}.csv"), on="record_id")
    if not shipped:
        d = d[~d.licence_id.str.contains(PRIVATE)]
    elif family == "EI":
        d = pd.concat([d, t[t.technique.str.startswith("Py-GC-MS") & t.technique.str.contains("one pyrolysis")].assign(family="EI", group="pyrolysis")], ignore_index=True)
    d = d[(d.family == family) & (d.inchikey14.fillna("") != "")]
    if kind == "nmr":
        d = d[d.duplicate_of.fillna("") == ""]
        if nmrexp_only:
            d = d[d.source_id == "nmrexp"]
    if family == "EI":
        d = d[~too_heavy(d)]
    return Spectra(family, common(d) if family == "MS/MS" else d)


def sample(S, idx, n, per=3, seed=0):
    """At most `per` spectra of one molecule from one group, and at most n in all, so that no molecule or laboratory fills the test."""
    rng = np.random.default_rng(seed)
    idx = rng.permutation(idx)
    g = pd.DataFrame(dict(g=S.d.group.to_numpy()[idx], k=S.key[idx])).groupby(["g", "k"]).cumcount().to_numpy()
    return np.sort(idx[g < per][:n])


def table(S, queries, lib, by):
    """Shortlists of many queries. `lib(i)` gives the library rows that query i may see. by None: all the evidence (weigh)."""
    out = []
    for i in queries:
        t = weigh(S, S.query(i), lib(i)) if by is None else shortlist(S, S.query(i), lib(i), by)
        if t is not None:
            out.append(t.assign(query=i))
    t = pd.concat(out, ignore_index=True)
    t["right"] = substance(S, t.row) == S.who[t["query"].to_numpy()]
    return t


def substance(S, rows):
    return S.who[np.asarray(rows, int)]


def folds(S, dev, seed=0):
    """Fold number per development row: each laboratory on its own for mass spectra, five random fifths of the papers for NMR."""
    g = S.d.group.to_numpy()
    u = pd.unique(g[dev])
    f = np.arange(len(u)) if not S.nmr else np.random.default_rng(seed).permutation(len(u)) % 5
    return pd.Series(f, u).reindex(g).fillna(-1).to_numpy(int)


def features(t):
    return t.drop(columns=["molecule", "row", "query", "right", "score", "row a", "row b"], errors="ignore")


def fit(t, seed=0, group=None):
    """group: laboratory of every query. A laboratory's weight then grows with the root of its queries, so that the few that ask thousands do not decide alone."""
    import lightgbm as lgb
    w = 1 / t.groupby("query")["query"].transform("size")
    if group is not None:
        g = group[t["query"].to_numpy()]
        w = w / np.sqrt(np.maximum(pd.Series(g, t.index).map(t.groupby(g)["query"].nunique()), 30))
        w = w / w.mean()
    return lgb.LGBMClassifier(n_estimators=250, learning_rate=.04, num_leaves=15, min_child_samples=40, subsample=.8, subsample_freq=1, colsample_bytree=.8, reg_lambda=5, random_state=seed, n_jobs=int(os.environ.get("OMP_NUM_THREADS", 4)), verbose=-1).fit(features(t), t.right, sample_weight=w)


def top(t, score):
    """Best molecule per query by `score`."""
    t = t.assign(score=score)
    b = t.loc[t.groupby("query").score.idxmax()]
    return b[["query", "molecule", "score", "right", "row"]].reset_index(drop=True)


def limit(b, group, target=TARGET):
    """Lowest score at which names are right `target` of the time, groups weighted alike up to 30 queries, and still so with any one group left out."""
    def one(k):
        q = b[k].sort_values("score", ascending=False)
        n = q["query"].map(pd.Series(group[k], b["query"][k]).to_dict())
        w = 1 / np.maximum(n.map(n.value_counts()), 30).to_numpy(float)
        p = np.cumsum(w * q.right.to_numpy()) / np.cumsum(w)
        ok = np.flatnonzero((p >= target) & (np.arange(len(p)) >= 19))
        return q.score.to_numpy()[ok[-1]] if len(ok) else np.inf
    big = pd.Series(group).value_counts()
    big = big[big >= 30].index[:12]
    every = np.ones(len(b), bool)
    return float(max([one(every)] + ([one(group != g) for g in big] if len(big) > 2 else [])))


def interval(hit, cluster, seed=0, n=1000):
    codes, u = pd.factorize(cluster)
    s, c = np.bincount(codes, hit.astype(float)), np.bincount(codes)
    j = np.random.default_rng(seed).integers(0, len(u), (n, len(u)))
    return [float(v) for v in np.percentile(s[j].sum(1) / c[j].sum(1), [2.5, 97.5])]


def summary(S, b, known, lim, five=None):
    y, g = S.who[b["query"]], S.d.group.to_numpy()[b["query"]]
    k, a = known[b["query"]], b.score.to_numpy() >= lim
    f = S.d.formula.fillna("?").to_numpy() if "formula" in S.d else None
    out = dict(records=int(k.sum()), molecules=int(len(set(y[k]))), groups=int(len(set(g[k]))), accuracy=float(b.right[k].mean()), accuracy_ci=interval(b.right[k].to_numpy(), g[k] if len(set(g[k])) > 1 else y[k]),
               mean_over_groups=float(b.right[k].groupby(g[k]).mean().mean()), answered=float(a[k].mean()), right_when_answered=float(b.right[k & a].mean()) if (k & a).any() else None,
               not_in_library=int((~k).sum()), abstained_on_them=float((~a[~k]).mean()) if (~k).any() else None, all_answers=int(a.sum()), all_answers_right=float(b.right[a].mean()) if a.any() else None)
    if f is not None:
        out["same_formula"] = float((f[b.row.to_numpy()] == f[b["query"].to_numpy()])[k].mean())
    if five is not None:
        out["in_first_five"] = five
    return out


def main(family, nmrexp_only=False, seed=0, n_dev=6000, n_test=6000, dev_only=False):
    """dev_only: stop before the test groups are looked at."""
    S = load(family, nmrexp_only)
    part, dev = S.d.part.to_numpy(), None
    train, val, test = (np.flatnonzero(part == p) for p in ("train", "validation", "test"))
    dev = np.r_[train, val]
    fold = folds(S, dev, seed)
    share = S.d.group.iloc[dev].value_counts(normalize=True)
    big = set(share.index[share > .5])      # a laboratory that holds most of the library cannot be left out of it, so it asks no questions
    q = sample(S, dev[~S.d.group.iloc[dev].isin(big).to_numpy()], n_dev, seed=seed)
    libs = {f: dev[(fold[dev] != f)] for f in np.unique(fold[q])}
    # 1. which plain score searches best, on development queries only
    tries = range(1) if S.nmr else range(3)
    dv = {j: table(S, q, lambda i: libs[fold[i]], j) for j in tries}
    inlib = {f: set(S.who[r]) for f, r in libs.items()}
    askable = {i for i in q if S.who[i] in inlib[fold[i]]}
    hit = {}
    for j, t in dv.items():
        b = top(t, t[S.names[j]])
        hit[S.names[j]] = float(b.right[b["query"].isin(askable)].mean())
    by = max(tries, key=lambda j: hit[S.names[j]])
    d = dv[by]
    # 2. the re-ranker, cross-fitted by group. MS/MS: all the evidence, more questions, and ten blocks of laboratories, because it has many
    G, wide = S.d.group.to_numpy(), family == "MS/MS"
    r = d
    if wide:
        qw = sample(S, dev[~S.d.group.iloc[dev].isin(big).to_numpy()], WIDE, seed=seed)
        libs |= {f: dev[fold[dev] != f] for f in np.unique(fold[qw]) if f not in libs}
        inlib |= {f: set(S.who[k]) for f, k in libs.items() if f not in inlib}
        kept = ROOT / "cache" / ("wide_" + hashlib.sha256("|".join([inspect.getsource(weigh), inspect.getsource(common), *S.d.record_id.iloc[dev], *S.who[dev], ">", *S.d.record_id.iloc[qw]]).encode()).hexdigest()[:12] + ".pkl")
        if not kept.exists():        # a quarter of an hour
            table(S, qw, lambda i: libs[fold[i]], None).to_pickle(kept)
        r = pd.read_pickle(kept)
    weight = G if wide else None
    fq, p = fold[r["query"].to_numpy()], np.zeros(len(r))
    if wide:
        u = np.random.default_rng(seed).permutation(np.unique(fq))
        fq = pd.Series(fq).map(dict(zip(u, np.arange(len(u)) % 10))).to_numpy()
    for v in np.unique(fq):
        p[fq == v] = fit(r[fq != v], seed, weight).predict_proba(features(r[fq == v]))[:, 1]
    B = dict(search=top(d, d[S.names[by]]), model=top(r, p))
    lim = {m: limit(b, G[b["query"]]) for m, b in B.items()}
    a = B["model"].assign(known=[S.who[i] in inlib[fold[i]] for i in B["model"]["query"]], named=B["model"].score >= lim["model"])
    print("development:", dict(limit=lim["model"], right_first=round(a.right[a.known].mean(), 3), named_of_known=round(a.named[a.known].mean(), 3), right_when_named=round(a.right[a.named].mean(), 3) if a.named.any() else None), flush=True)
    if dev_only:
        return a
    # 3. the test groups, once; the library is the training part only, as in the corpus's own baseline
    model, tq = fit(r, seed, weight), sample(S, test, n_test, seed=seed)
    t = table(S, tq, lambda i: train, by)
    w = table(S, tq, lambda i: train, None) if wide else t
    have = set(S.who[train])
    known = np.array([k in have for k in S.who])
    P = model.predict_proba(features(w))[:, 1]
    T = dict(search=top(t, t[S.names[by]]), model=top(w, P))
    out = dict(family=family, rows="nmrexp only" if nmrexp_only else "all", library_spectra=len(train), library_molecules=len(have), search_score=S.names[by], search_scores_on_dev=hit, dev_queries=len(q), dev_queries_in_library=len(askable), dev_queries_model=int(r["query"].nunique()), dev_groups=int(len(set(G[q]))), limits=lim)
    for m, tab, sc in (("search", t, t[S.names[by]].to_numpy()), ("model", w, P)):
        o = tab.assign(s=sc)
        five = o[o.groupby("query").s.rank(ascending=False, method="first") <= 5].groupby("query").right.any()
        out[m] = summary(S, T[m], known, lim[m], float(five[known[five.index]].mean()))
        out[m]["dev_accuracy"] = float((a.right[a.known] if m == "model" else B[m].right[B[m]["query"].isin(askable)]).mean())
        b = T[m]
        kk = known[b["query"]]
        out[m]["by_group"] = {g: [round(float(v.mean()), 3), int(len(v))] for g, v in b.right[kk].groupby(G[b["query"][kk]]) if len(v) >= (20 if not S.nmr else 60)}
    (ROOT / "cache").mkdir(exist_ok=True)
    tag = family.replace("/", "") + ("_nmrexp" if nmrexp_only else "")
    with open(ROOT / f"cache/molecules_{tag}.pkl", "wb") as h:
        pickle.dump(dict(model=model, limits=lim, by=by, wide=wide), h)
    out["no_candidate"] = int(len(tq) - t["query"].nunique())
    (ROOT / f"results/molecules_{tag}_seed{seed}.json").write_text(json.dumps(out, indent=1))
    rec = T["search"].merge(T["model"], on="query", suffixes=("_search", "_model"))
    rec.insert(0, "record_id", S.d.record_id.to_numpy()[rec["query"]])
    rec["true"], rec["in_library"], rec["group"] = S.who[rec["query"]], known[rec["query"]], G[rec["query"]]
    rec.drop(columns=["query", "row_search", "row_model"]).round(4).to_csv(ROOT / f"results/molecules_{tag}_pred_seed{seed}.csv", index=False)
    print(json.dumps({k: v for k, v in out.items()}, indent=1))
    return out


MODEL = ROOT / "models/molecules.pkl"
NOTE = "Names a molecule. A monomer, additive or breakdown product is a clue to a plastic and not proof of one."
SOLVENTS = {"CDCl3": (77.16, 7.26), "DMSO": (39.52, 2.50), "D2O": (None, 4.79), "CD3OD": (49.00, 3.31), "acetone": (29.84, 2.05), "C6D6": (128.06, 7.16)}  # residual solvent line, 13C and 1H in ppm


def build():
    """Every spectrum of every source as the library, with the limits and re-rankers of the scored runs."""
    links = pd.read_parquet(DATA / "links.parquet")
    names = links.groupby("inchikey14").apply(lambda g: [f"{m.lstrip('^')} ({r})" for m, r in dict.fromkeys(zip(g.material[g.match_on == "class"], g.relation[g.match_on == "class"]))], include_groups=False)
    m = pd.read_parquet(DATA / "molecules.parquet").drop_duplicates("inchikey14").set_index("inchikey14")
    called = m.pubchem_name.fillna(m.molecule).replace("", None).fillna(m.smiles)       # PubChem's name, else the source's, else the structure as SMILES
    known = pd.concat([pd.read_parquet(DATA / f"{k}.parquet", columns=["inchikey14", "name"]) for k in ("ms", "nmr")])
    known = known[known.name.fillna("").str.strip() != ""].drop_duplicates("inchikey14").set_index("inchikey14").name       # most NMR rows carry a structure and no name
    if (DATA / "natural_products.parquet").exists():      # COCONUT and LOTUS name many of them
        more = pd.read_parquet(DATA / "natural_products.parquet", columns=["inchikey14", "name"]).dropna()
        known = pd.concat([known, more[~more.inchikey14.isin(known.index) & (more.name.str.strip() != "")].drop_duplicates("inchikey14").set_index("inchikey14").name])
    out = dict(families={}, links={k: v for k, v in names.items() if v})
    for f in FAMILIES:
        S = load(f, shipped=True)
        S.d["name"] = S.d.inchikey14.map(called).fillna(S.d.inchikey14.map(known)).fillna(S.d.smiles)
        S.d["formula"] = S.d.inchikey14.map(m.formula).fillna(S.d.formula if "formula" in S.d else "").fillna("")
        S.d = S.d[["record_id", "name", "formula", "inchikey14", "authors", "publication", "url", "licence_id", "notes"] + [c for c in ("isomers", "has NMR", "natural product") if c in S.d]]
        with open(ROOT / f"cache/molecules_{f.replace('/', '')}.pkl", "rb") as h:
            out["families"][f] = dict(spectra=S, **pickle.load(h))
        print(f, len(S.d), "spectra", len(set(S.key)), "molecules", out["families"][f]["limits"], flush=True)
    from .pairs import PAIRS, tag
    out["pairs"] = {}
    for pair in PAIRS:
        with open(ROOT / f"cache/pairs_{tag(pair)}.pkl", "rb") as h:
            out["pairs"][pair] = pickle.load(h)
    with open(MODEL, "wb") as h:
        pickle.dump(out, h)


def read_peaks(text):
    """Numbers from a peak list: one line per peak with position and height, or a bare list of shifts."""
    from pathlib import Path
    if len(text) < 250 and Path(text).exists():
        text = Path(text).read_text(errors="replace")
    elif "\n" not in text and re.search(r"[A-Za-z/\\]{3}", text):
        raise ValueError(f"{text}: no such file")
    rows = [[float(v) for v in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", line)] for line in text.splitlines() if not re.search(r"[A-DF-Za-df-z]{2}", line)]
    rows = [v for v in rows if v]
    if len(rows) == 1:
        rows = [[v] for v in rows[0]]
    if not rows:
        raise ValueError("no numbers found in the peak list")
    return np.array([v[0] for v in rows]), np.array([v[1] if len(v) > 1 else 1. for v in rows])


class Finder:
    """Names a molecule from a peak list. The answer is a molecule, never a plastic: links to materials are given as evidence."""

    def __init__(self, path=MODEL):
        with open(path, "rb") as h:     # written by this file on this machine; do not load one from a stranger
            self.b = pickle.load(h)
        self.rows = {f: np.arange(len(o["spectra"].d)) for f, o in self.b["families"].items()}

    def query(self, family, x, y=None, precursor=None, negative=False, solvent=None):
        """A peak list in the form the library search wants, and the search score of this technique."""
        S = self.b["families"][family]["spectra"]
        if S.nmr:
            line = SOLVENTS.get(solvent, (None, None))[family == "1H"]
            x = np.asarray(x, float)
            x = x[np.abs(x - line) > (.5 if family == "13C" else .02)] if line else x
            return clean_nmr(x)
        x, y = clean_ms(x, y)
        decimals = np.abs(x * 10 - np.round(x * 10)).max() > 1e-6 if len(x) else False     # unit-resolution lists carry at most one decimal
        return x, y, float(precursor or -1), family == "EI" or not decimals, negative

    def entry(self, S, row, score, similarity):
        a = S.d.iloc[int(row)]
        return dict(name=str(a["name"]), inchikey14=a.inchikey14, formula=a.formula, score=round(float(score), 3), similarity=round(float(similarity), 3), record=a.record_id, source=a.url, authors=a.authors,
                    licence=a.licence_id, notes=re.sub(r"\s+nan$", "", a.notes or ""), evidence_for=self.b["links"].get(a.inchikey14, []))

    def result(self, ranked, ok):
        return dict(answer=ranked[0]["name"] if ok else "ABSTAIN", reason="" if ok else "no molecule stands out enough to be named", ranked=ranked, note=NOTE)

    def __call__(self, family, x, y=None, precursor=None, negative=False, solvent=None):
        o = self.b["families"][family]
        S, q = o["spectra"], self.query(family, x, y, precursor, negative, solvent)
        if len(q[0]) < 1:
            return dict(answer="ABSTAIN", reason="no peaks left", ranked=[], note="")
        t = weigh(S, q, self.rows[family]) if o.get("wide") else shortlist(S, q, self.rows[family], o["by"])
        if t is None:
            return dict(answer="ABSTAIN", reason="no library spectrum has this precursor mass", ranked=[], note="")
        t["p"] = o["model"].predict_proba(features(t))[:, 1]
        t = t.sort_values("p", ascending=False).reset_index(drop=True)
        return self.result([self.entry(S, r, p, s) for r, p, s in zip(t.row[:10], t.p, t[S.names[o["by"]]])], t.p[0] >= o["limits"]["model"])

    def pairs(self, given, families):
        """The pairs of the given techniques that a combined model was trained for."""
        has = {families[k]: k for k in given}
        return [(has[a], has[b]) for a, b in (p.split("+") for p in self.b["pairs"]) if a in has and b in has]

    def two(self, fa, a, fb, b, **options):
        """Two techniques on one sample: one list, ranked by how well each molecule fits both."""
        from .pairs import candidates, scores
        o = self.b["pairs"][f"{fa}+{fb}"]
        A, B = (self.b["families"][f]["spectra"] for f in (fa, fb))
        qa, qb = self.query(fa, *a, **options), self.query(fb, *b, **options)
        if not len(qa[0]) or not len(qb[0]):
            return dict(answer="ABSTAIN", reason="no peaks left in one of the two", ranked=[], note="")
        t = candidates(A, qa, np.arange(len(A.d)), o["by"][0], B, qb, np.arange(len(B.d)), o["by"][1])
        if not len(t):
            return dict(answer="ABSTAIN", reason="no candidates", ranked=[], note="")
        p, lowest = scores(o, t, A, B)
        t["p"] = p
        t = t.sort_values("p", ascending=False).reset_index(drop=True)
        ranked = []
        for r in t[:10].itertuples(index=False):
            r = dict(zip(t.columns, r))
            both = {f: self.entry(S, r["row " + s], r["p"], r[f"{s} {S.names[by]}"]) if r["row " + s] == r["row " + s] else None for f, s, S, by in ((fa, "a", A, o["by"][0]), (fb, "b", B, o["by"][1]))}
            e = dict(next(v for v in both.values() if v))
            ranked.append(e | dict(formula=max((v["formula"] for v in both.values() if v), key=len), fits=both))      # each technique keeps its own spectrum, authors and licence
        return self.result(ranked, t.p[0] >= lowest)


if __name__ == "__main__":
    from ident import molecules as M      # saved objects must belong to ident.molecules, not to __main__, or the tool cannot open them
    M.build() if sys.argv[1] == "build" else M.main(sys.argv[1], "nmrexp" in sys.argv[2:], dev_only="dev" in sys.argv[2:])
