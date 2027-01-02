"""What kind of material a sample is, when it is none of the ones on file: ceramic, cement, mineral class, carbon, rubber, coating, composite, plant or animal material, or plastic. One reader each for infrared, Raman and TGA.

data/material_kinds.csv says which of 22 kinds every material on file belongs to. A reader learns the kinds, not the materials: half of it is a regression on the whole curve, half the likeness to the closest
curves of each kind. The answer is the kind and the most similar materials, as a guess and never a name. Which elements are present narrows it further.
python -m ident.kind dev | final scores it on materials and laboratories left out; python -m ident.kind build writes models/kinds.pkl, which holds training curves and stays out of the public repository.
"""
import pickle, re, sys

import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import outside

MODEL = ROOT / "models/kinds.pkl"
PER = 6                     # curves of one material from one source that count
SHARP, CLOSEST = 8., 3      # sharpness of the likeness, and how many curves of a kind it looks at
# A kind is stated from this probability. Set on materials left out of training; Raman alone and TGA alone state nothing: Raman was right too rarely on those, and TGA only half the time in the final test.
STATE = {"infrared": .7, "raman": 2., "tga": 2., "several": .9}
UNKNOWN = {"other polymer", "pigment or paint", "other crystalline", "mixture", "unmapped"}
ORGANIC = {"plastic", "rubber", "plant material or polysaccharide", "protein or animal material", "fat, oil, wax or resin", "nucleic acid", "bitumen", "paint, coating or adhesive"}
NEEDS = {"silicate": "Si O", "clay or fired clay": "Si Al O", "glass or glass-like silicate": "Si O", "cement, lime or geopolymer": "O", "carbonate": "C O", "sulfate": "S O", "oxide or hydroxide": "O", "bone, tooth or phosphate": "Ca P O", "nitrate, borate or other oxygen salt": "O",
         "phosphate, arsenate or vanadate": "O", "carbon": "C", "protein or animal material": "C N O", "plant material or polysaccharide": "C O", "fat, oil, wax or resin": "C", "plastic": "C", "rubber": "C", "bitumen": "C", "paint, coating or adhesive": "C", "fibre composite": "C", "nucleic acid": "C N O P"}
ONE_OF = {"sulfide or selenide": "S Se Te", "halide": "F Cl Br I", "carbide, nitride or boride": "C N B", "nitrate, borate or other oxygen salt": "N Cl B", "phosphate, arsenate or vanadate": "P As V"}
FILLER = {"Ca", "Si", "Al", "Mg", "Ti", "Na", "K", "Cl", "F", "S", "P", "Zn", "Ba"}      # also found in plastics, rubbers, paints and natural materials


def by_elements(kinds, seen, maybe=()):
    """Log likelihood of each kind. maybe: elements the method can't judge, which then count neither way."""
    E, M, out = set(seen), set(maybe), []
    for k in kinds:
        L = np.log(.03) * len(set(NEEDS.get(k, "").split()) - E - M)
        if k in ONE_OF and not set(ONE_OF[k].split()) & (E | M):
            L += np.log(.03)
        if k in ORGANIC:
            L += np.log(.3) * len((E & FILLER)) + np.log(.1) * len(E - FILLER - {"C", "H", "N", "O"})
        if k == "carbide, nitride or boride" and "O" in E:
            L += np.log(.2)
        if k == "oxide or hydroxide":
            L += np.log(.1) * len(E & {"Si", "S", "P", "C", "N"}) * .5
        out.append(L)
    return np.array(out)


def curves(channel):
    """Every curve of one technique whose kind is known: records with unit (the material under one name) and kind, and prepared curves, masked points at 0."""
    from . import data, names, thermal
    if channel == "tga":
        d, X, M, *_ = thermal.tga_table(); raw = d.material_raw.fillna("")
    else:
        d, X, M, *_ = data.load(channel); raw = d.record_id.map(names.raw(channel)).fillna("")
    t = pd.read_csv(ROOT / "data/material_kinds.csv", keep_default_na=False).set_index("material"); n = raw.map(names.clean)
    m = d.y.where(~d.y.isin(UNKNOWN), d.material_label.where(~d.material_label.isin(UNKNOWN), n)); d["unit"], d["kind"], d["shown"] = m.map(t.same_as), m.map(t.kind), raw
    if "group" not in d:
        d["group"] = d.source
    k = (d.kind.notna() & ~d.y.isin(["mixture", "unmapped"])).to_numpy() & (d.groupby(["unit", "source"]).cumcount() < PER).to_numpy()
    return d[k].reset_index(drop=True), (X * M)[k].astype(float)


def look(X):
    Z = X - X.mean(1, keepdims=True)
    return np.c_[Z / (np.linalg.norm(Z, axis=1, keepdims=True) + 1e-9), outside.Reader._shape(X)] / 2 ** .5


class Reader:
    def fit(self, X, kinds, units, all_kinds):
        from sklearn.decomposition import PCA
        from sklearn.linear_model import LogisticRegression
        self.kinds, self.k, self.u, self.V = list(all_kinds), np.asarray(kinds), np.asarray(units), look(X).astype("f4")
        n = pd.Series(self.u); w = 1 / n.map(n.value_counts()).to_numpy(float); many = pd.DataFrame(dict(k=self.k, u=self.u)).groupby("k").u.nunique(); w /= np.sqrt(pd.Series(self.k).map(many).to_numpy(float)); w /= w.mean()
        p = PCA(min(80, len(X) - 1), random_state=0).fit(self.V); A = p.transform(self.V); s = A.std()
        m = LogisticRegression(C=.1, max_iter=400).fit(A / s, self.k, sample_weight=w)
        self.W, self.b, self.at = (m.coef_ @ p.components_ / s).astype("f4"), m.intercept_ - m.coef_ @ p.components_ @ p.mean_ / s, [self.kinds.index(c) for c in m.classes_]
        return self

    def read(self, X):
        """(log probability of each kind, likeness to every curve on file)"""
        V = look(X); z = V @ self.W.T + self.b; z = np.exp(z - z.max(1, keepdims=True)); P = np.zeros((len(X), len(self.kinds))); P[:, self.at] = z / z.sum(1, keepdims=True)
        S = V @ self.V.T; N = np.full(P.shape, -1.)
        for j, k in enumerate(self.kinds):
            t = self.k == k
            if t.any():
                N[:, j] = np.sort(S[:, t], 1)[:, -CLOSEST:].mean(1)
        N = np.exp(SHARP * (N - N.max(1, keepdims=True))); N /= N.sum(1, keepdims=True)
        return .5 * np.log(P + 1e-3) + .5 * np.log(N + 1e-3), S

    def like(self, s, top=3):
        best = pd.Series(s, self.u).groupby(level=0).max().sort_values(ascending=False)
        return [(getattr(self, "shown", {}).get(n, n), round(float(v), 2)) for n, v in best.head(top).items()]


def chances(L):
    p = np.exp(L - L.max(-1, keepdims=True))
    return p / p.sum(-1, keepdims=True)


def final_materials():
    f = pd.read_csv(ROOT / "data/outside_final_kinds.csv", keep_default_na=False)
    return set(f[f.what == "material"].name)


def score(final=False):
    """Every material is hidden under all its names together with the laboratory. dev: materials that weren't set aside. final: those that were, by a reader that never saw any of them."""
    from joblib import Parallel, delayed
    aside, rows, got, per = final_materials(), [], {}, []
    for c in ("infrared", "raman", "tga"):
        d, X = curves(c); K = sorted(set(d.kind)); g, u = d.group.astype(str).to_numpy(), d.unit.to_numpy(); a = d.unit.isin(aside).to_numpy()
        fold = lambda v, n, seed: pd.Series(v).map({m: i % n for i, m in enumerate(np.random.default_rng(seed).permutation(sorted(set(v))))}).to_numpy()
        fm, fg = np.where(a, -1, fold(u, 8, 0)), fold(g, 4, 1); ask = a if final else ~a

        def one(m, b):
            q = np.flatnonzero(ask & (fm == m) & (fg == b)); t = np.flatnonzero(~a & (fm != m) & (fg != b))
            return q, Reader().fit(X[t], d.kind.to_numpy()[t], u[t], K).read(X[q])[0] if len(q) else None
        L = np.full((len(d), len(K)), np.nan)
        for q, l in Parallel(4)(delayed(one)(m, b) for m in ([-1] if final else range(8)) for b in range(4)):
            if l is not None:
                L[q] = l
        n = d[~a].groupby("kind").unit.nunique(); k = ask & d.kind.map(n).fillna(0).ge(1 if final else 2).to_numpy(); d, L = d[k].reset_index(drop=True), L[k]; got[c] = d, L, K
        r, t = line(c, d.kind, d.unit, L, K, STATE[c]); rows.append(r); per.append(t)
    every = sorted({k for *_, K in got.values() for k in K}); rng = np.random.default_rng(0)
    full = {c: (d, np.stack([L[:, K.index(k)] if k in K else np.full(len(L), np.log(1e-3)) for k in every], 1)) for c, (d, L, K) in got.items()}
    for cs in (("infrared", "raman"), ("infrared", "tga"), ("infrared", "raman", "tga")):
        both = sorted(set.intersection(*(set(full[c][0].unit) for c in cs)))
        if len(both) < 5:
            continue
        kind = full[cs[0]][0].drop_duplicates("unit").set_index("unit").kind; u = np.repeat(both, 20); A = {c: np.stack([full[c][1][rng.choice(np.flatnonzero(full[c][0].unit == m))] for m in u]) for c in cs}; k = kind[u].to_numpy()
        for c in cs:
            rows.append(line(f"same materials as {' + '.join(cs)}: {c}", k, u, A[c], every, STATE[c])[0])
        r, t = line(" + ".join(cs), k, u, sum(A.values()), every, STATE["several"]); rows.append(r); per.append(t)
    t, p = pd.DataFrame(rows), pd.concat(per); part = "final" if final else "dev"
    t.to_csv(ROOT / f"results/outside_kinds_{part}.csv", index=False); p.to_csv(ROOT / f"results/outside_kinds_each_{part}.csv", index=False)
    print(t.to_string()); print(p.to_string())
    return full, every


def line(what, kind, unit, L, K, state):
    """Every material counts once. Also by kind."""
    i = np.array([K.index(k) for k in kind]); P = chances(L); r = (P > P[np.arange(len(i)), i][:, None]).sum(1); s = P.max(1) >= state
    t = pd.DataFrame(dict(kind=np.asarray(kind), unit=np.asarray(unit), first=r < 1, in_3=r < 3, stated=s, right=s & (r < 1))).groupby(["kind", "unit"]).mean(); k = t.groupby("kind").mean()
    return (dict(technique=what, curves=len(i), materials=len(t), kinds=len(k), first=round(t["first"].mean(), 3), in_3=round(t.in_3.mean(), 3), first_each_kind_alike=round(k["first"].mean(), 3), in_3_each_kind_alike=round(k.in_3.mean(), 3), stated=round(t.stated.mean(), 3),
                 stated_right=round(t.right.sum() / t.stated.sum(), 3) if t.stated.sum() else np.nan), k[["first", "in_3"]].round(2).assign(technique=what, materials=t.groupby("kind").size()).reset_index())


def build():
    b = {}
    for c in ("infrared", "raman", "tga"):
        d, X = curves(c); b[c] = Reader().fit(X, d.kind.to_numpy(), d.unit.to_numpy(), sorted(set(d.kind)))
        b[c].shown = {u: min(n.value_counts().index[:3], key=len) if re.fullmatch(r"([A-Z][a-z]?\d+ ?)+", u) and n.iloc[0] else u for u, n in d.groupby("unit").shown}       # a formula in alphabetical order reads badly, and the letters of a code like PBS are not elements
    MODEL.parent.mkdir(exist_ok=True); MODEL.write_bytes(pickle.dumps(b))


def guess(curve, elements=None, maybe=(), model=None, top=3):
    """curve: {"infrared" | "raman" | "tga": prepared curve, masked points at 0}."""
    b = model or pickle.loads(MODEL.read_bytes()); every = sorted({k for r in b.values() for k in r.kinds}); L, like = np.zeros(len(every)), {}
    for c, x in curve.items():
        r = b[c]; l, S = r.read(np.asarray(x, float)[None]); L += [l[0][r.kinds.index(k)] if k in r.kinds else np.log(1e-3) for k in every]; like[c] = r.like(S[0])
    if elements is not None:
        L += by_elements(every, elements, maybe)
    p = chances(L); o = np.argsort(-p)[:top]; state = STATE["several"] if len(curve) + (elements is not None) > 1 else STATE[next(iter(curve))]
    return dict(kind="kind of material", used=[*curve, *(["elements"] if elements is not None else [])], stated=bool(p.max() >= state and bool({*curve} & {"infrared"} or len(curve) > 1)), kinds={every[i]: round(float(p[i]), 2) for i in o}, like=like)


if __name__ == "__main__":
    from ident import kind       # so that the saved readers belong to this module and not to the script
    kind.build() if "build" in sys.argv else kind.score("final" in sys.argv)
