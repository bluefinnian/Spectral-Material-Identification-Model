"""How far does one spectrum narrow the answer, and do two settle it?

Molecules: pairs of spectra of one molecule from groups held out of the library. 13C with 1H comes from the same paper, so usually the same sample. The other
pairs join spectra of two different samples. A candidate gets the features of both techniques; a small re-ranker is trained on development pairs. The plain
baseline adds the two search scores. Both see the same candidates: the twenty best molecules of each technique.

Materials: the fusion of ident.fusion on held-out records, scored only on cases that have both measurements.

python -m ident.pairs "13C+1H"     one pair of techniques
python -m ident.pairs materials
"""
import json, os, pickle, sys
from itertools import combinations

import numpy as np, pandas as pd

from agents.harvest import ROOT

from .molecules import TARGET, TOP, features, interval, limit, load

PAIRS = ("13C+1H", "MS/MS+13C", "MS/MS+1H", "EI+13C", "EI+1H", "EI+MS/MS")
ENOUGH = 300                        # fewer development pairs with the molecule in both libraries, and the plain sum is used instead of a trained model
MISSING = (0., .25, .5, .75)        # what the plain sum assumes for a technique whose library lacks the molecule


def tag(pair):
    return pair.replace("/", "").replace("+", "_")


def describe(S, q, lib, by, also=()):
    """Best spectrum of the twenty best molecules and of the molecules in `also`, by molecule key, with every score and how it stands against the best."""
    c, f = S.match(q, lib)
    if not len(c):
        return pd.DataFrame(columns=S.names + ["below the best", "lead", "rank", "query peaks", "row"])
    s, k = f[:, by], S.key[c]
    o = np.argsort(-s, kind="stable")
    _, first = np.unique(S.code[c][o], return_index=True)
    first = np.sort(first)                  # position of each molecule's best spectrum, best molecule first
    o = o[first]
    r = np.arange(len(o))
    keep = (r < TOP) | np.isin(k[o], list(also))
    v = s[o]
    t = pd.DataFrame(f[o][keep], columns=S.names, index=k[o][keep])
    t["below the best"], t["rank"] = v[0] - v[keep], np.minimum(r[keep], 200)
    t["lead"] = v[keep] - np.where(r[keep] == 0, v[1] if len(v) > 1 else 0, v[0])
    t["query peaks"], t["row"] = len(q[0]), c[o][keep]
    return t


def candidates(A, qa, la, ba, B, qb, lb, bb):
    """One row per molecule on either shortlist, with both techniques' features. NaN where a technique's library or mass filter leaves the molecule out."""
    a, b = describe(A, qa, la, ba), describe(B, qb, lb, bb)
    more_a, more_b = [m for m in b.index if m not in a.index], [m for m in a.index if m not in b.index]
    a = describe(A, qa, la, ba, more_a) if more_a else a
    b = describe(B, qb, lb, bb, more_b) if more_b else b
    a.columns, b.columns = ["row a" if c == "row" else "a " + c for c in a.columns], ["row b" if c == "row" else "b " + c for c in b.columns]
    t = a.join(b, how="outer").astype(float)
    t.insert(0, "molecule", t.index)
    return t.reset_index(drop=True)


def draw(A, B, ia, ib, same_paper, n, seed, per=3):
    """Pairs of rows of one molecule, at most `per` a molecule."""
    cols = ["k", "p"] if same_paper else ["k"]
    f = lambda S, i: pd.DataFrame(dict(row=i, k=S.key[i], p=S.d.publication.fillna("").to_numpy()[i])).sample(frac=1, random_state=seed)
    a, b = f(A, ia), f(B, ib)
    if same_paper:
        a, b = a[a.p != ""], b[b.p != ""]
    a, b = a.groupby(cols).head(per), b.groupby(cols).head(per)
    if same_paper:
        a, b = a.groupby(cols).head(1), b.groupby(cols).head(1)
    else:       # the i-th spectrum of one technique with the i-th of the other
        a, b = a.assign(i=a.groupby("k").cumcount()), b.assign(i=b.groupby("k").cumcount())
        cols = ["k", "i"]
    m = a.merge(b, on=cols, suffixes=("_a", "_b"))
    m = m.groupby("k").head(per)
    return m.sample(min(n, len(m)), random_state=seed)[["k", "row_a", "row_b"]].reset_index(drop=True)


def scores(o, t, A, B):
    """Ranking score of candidate rows, and the lowest score that gives a name. o: what main() saved for the pair."""
    if o["model"] is not None:
        return o["model"].predict_proba(features(t))[:, 1], o["limits"]["model"]
    return (t["a " + A.names[o["by"][0]]].fillna(o["fill"]) + t["b " + B.names[o["by"][1]]].fillna(o["fill"])).to_numpy(), o["limits"]["search"]


def rows(A, B, m, la, lb, ba, bb):
    out = []
    for i, (k, x, y) in enumerate(m.itertuples(index=False)):
        t = candidates(A, A.query(x), la(x), ba, B, B.query(y), lb(y), bb)
        out.append(t.assign(query=i, right=t.molecule == k))
    return pd.concat(out, ignore_index=True)


def learner(t, seed=0):
    import lightgbm as lgb
    w = 1 / t.groupby("query")["query"].transform("size")
    return lgb.LGBMClassifier(n_estimators=250, learning_rate=.04, num_leaves=15, min_child_samples=40, subsample=.8, subsample_freq=1, colsample_bytree=.8, reg_lambda=5, random_state=seed, n_jobs=int(os.environ.get("OMP_NUM_THREADS", 4)), verbose=-1).fit(features(t), t.right, sample_weight=w)


def place(t, score):
    """Place of the right molecule on each query's list (0 is first, 999 is absent), and the best score. A tie counts against the right one."""
    t = t.assign(s=np.nan_to_num(np.asarray(score, float), nan=-1.))
    q = t.groupby("query")
    right = t[t.right].set_index("query").s
    ahead = (t.s >= t["query"].map(right).fillna(np.inf)).groupby(t["query"]).sum() - 1
    r = ahead.where(ahead.index.isin(right.index) & (ahead.index.map(right).fillna(-1) >= 0), 999)
    return pd.DataFrame(dict(place=r, score=q.s.max()))


def main(pair, seed=0, n_dev=2500, n_test=2500):
    fa, fb = pair.split("+")
    A, B = load(fa), load(fb)
    same = pair == "13C+1H"
    with open(ROOT / f"cache/molecules_{fa.replace('/', '')}.pkl", "rb") as h: ma = pickle.load(h)
    with open(ROOT / f"cache/molecules_{fb.replace('/', '')}.pkl", "rb") as h: mb = pickle.load(h)
    ba, bb = ma["by"], mb["by"]             # the search score chosen for each technique alone, on development spectra
    part = lambda S, *p: np.flatnonzero(S.d.part.isin(p))
    ga, gb = A.d.group.to_numpy(), B.d.group.to_numpy()
    # development: the library is everything outside the test part, without the group that the query comes from
    da, db = part(A, "train", "validation"), part(B, "train", "validation")
    # a laboratory that holds most of the library cannot be left out of it, so it asks no questions (the rule of ident.molecules)
    ask = lambda i, g: i[~pd.Series(g[i]).map(pd.Series(g[i]).value_counts(normalize=True) > .5).to_numpy(bool)]
    m = draw(A, B, ask(da, ga), ask(db, gb), same, n_dev, seed)
    d = rows(A, B, m, lambda x: da[ga[da] != ga[x]], lambda y: db[gb[db] != gb[y]], ba, bb)
    na, nb = "a " + A.names[ba], "b " + B.names[bb]
    plain = lambda t, c: t[na].fillna(c) + t[nb].fillna(c)
    fill = max(MISSING, key=lambda c: (place(d, plain(d, c)).place == 0).mean())
    fold = (pd.factorize(m.k)[0] % 5)[d["query"]]
    p = np.zeros(len(d))
    for v in range(5):
        p[fold == v] = learner(d[fold != v], seed).predict_proba(features(d[fold == v]))[:, 1]
    lims = {}
    for name, s in (("search", plain(d, fill)), ("model", p)):
        z = place(d, s)
        lims[name] = limit(pd.DataFrame(dict(query=z.index, score=z.score, right=z.place == 0)).reset_index(drop=True), ga[m.row_a.to_numpy()][z.index])
    # pairs that can teach: the right molecule is a candidate in both techniques
    teach = int((d.right & d[na].notna() & d[nb].notna()).sum())
    model = learner(d, seed) if teach >= ENOUGH else None
    # test groups, once; the library is the training part, as for each technique alone
    ta, tb = part(A, "train"), part(B, "train")
    m = draw(A, B, part(A, "test"), part(B, "test"), same, n_test, seed)
    t = rows(A, B, m, lambda x: ta, lambda y: tb, ba, bb)
    ka, kb = set(A.key[ta]), set(B.key[tb])
    m["in_a"], m["in_b"] = m.k.isin(ka), m.k.isin(kb)
    alone = {}
    for side, S, mod, col in (("a", A, ma, na), ("b", B, mb, nb)):
        alone[side] = place(t, t[col])      # each technique alone, by plain search, on the same pairs
    P = dict(a=alone["a"], b=alone["b"], search=place(t, plain(t, fill)))
    if model is not None:
        P["model"] = place(t, model.predict_proba(features(t))[:, 1])
    out = dict(pair=pair, same_sample="same paper" if same else "different samples", dev_pairs=int(d["query"].nunique()), dev_pairs_in_both=teach, pairs=len(m), molecules=int(m.k.nunique()), fill=fill, limits=lims, scores={})
    both, none = (m.in_a & m.in_b).to_numpy(), (~m.in_a & ~m.in_b).to_numpy()
    for name, z in P.items():
        z = z.reindex(range(len(m)), fill_value=999)
        h = z.place.to_numpy()
        r = dict(first=float((h[both] == 0).mean()), first_ci=interval(h[both] == 0, m.k[both].to_numpy()), five=float((h[both] < 5).mean()), ten=float((h[both] < 10).mean()))
        if name in lims:
            a = z.score.to_numpy() >= lims[name]
            r |= dict(answered=float(a[both].mean()), right_when_answered=float((h[both & a] == 0).mean()) if (both & a).any() else None, none_n=int(none.sum()), none_abstained=float((~a[none]).mean()) if none.any() else None)
            m[name + "_score"] = z.score.to_numpy()
        m[name + "_place"] = h
        out["scores"][name] = r
    out["both_n"], out["both_molecules"] = int(both.sum()), int(m.k[both].nunique())
    best = max("ab", key=lambda s: out["scores"][s]["first"])
    out["gain_ci"] = interval((m[("model" if model is not None else "search") + "_place"][both] == 0).to_numpy(float) - (m[best + "_place"][both] == 0).to_numpy(float) , m.k[both].to_numpy())
    (ROOT / f"results/pairs_{tag(pair)}_seed{seed}.json").write_text(json.dumps(out, indent=1))
    m.drop(columns=["row_a", "row_b"]).assign(record_a=A.d.record_id.to_numpy()[m.row_a], record_b=B.d.record_id.to_numpy()[m.row_b]).rename(columns=dict(k="true")).round(4).to_csv(ROOT / f"results/pairs_{tag(pair)}_pred_seed{seed}.csv", index=False)
    with open(ROOT / f"cache/pairs_{tag(pair)}.pkl", "wb") as h:
        pickle.dump(dict(model=model, limits=lims, by=(ba, bb), fill=fill), h)
    print(json.dumps(out, indent=1))
    return out


def materials(seed=0):
    """Each measurement alone and in pairs on the held-out records, only on cases that have both. The two records come from different specimens."""
    from .fusion import FUSABLE, METHOD, _pool, build_cases, conflict_q, decide, evidence
    from .channels import Calibration, Channel, dev_predictions, softmax
    e = json.loads((ROOT / f"results/fusion_seed{seed}.json").read_text())
    U, use = e["universe"], ("infrared", "raman", "reflectance", "dsc")
    odd = {"": (), "without the two odd sources": ("ftir_filter", "raman_duv"), "without EVA": ()}
    pools, out = {}, []
    for k in use:
        o = dev_predictions(Channel(k), seed)
        cal = Calibration.fit(o)
        t = pd.read_csv(ROOT / f"results/pred_{k}_seed{seed}.csv")
        t = t[t.known]
        cl = [c[2:] for c in t if c.startswith("P:") and t[c].notna().all()]
        ev = evidence(k, cl, t[["P:" + c for c in cl]].to_numpy(), t.novel.to_numpy(), conflict_q(o, cal, METHOD[k]), cal.q[METHOD[k]])
        for name, drop in odd.items():
            s = (~t.source.isin(drop) & ~((t.y == "EVA") & (name == "without EVA"))).to_numpy()
            pools[name, k] = _pool(t.y.to_numpy()[s], (t.source + "|" + t.specimen).to_numpy()[s], [v for v, w in zip(ev, s) if w], U)
    def score(cases, ch):
        z = []
        for y, c in cases:
            r = decide([c[k] for k in ch], U, e["limit"], e["reliability"], e["weight"])
            z.append((int((r["p"] > r["p"][U.index(y)]).sum()), r["status"]))
        z = pd.DataFrame(z, columns=["place", "status"]); a = z.status == "ANSWER"
        return [float((z.place < n).mean()) for n in (1, 3, 5)] + [float(a.mean()), float((z.place[a] == 0).mean()) if a.any() else None, float((z.status == "CONFLICT").mean())]
    for name in odd:
        for x, y in combinations(use, 2):
            p = {k: pools[name, k] for k in (x, y)}
            both = set(p[x]) & set(p[y])
            if len(both) < 3:
                continue
            p = {k: {c: v for c, v in q.items() if c in both} for k, q in p.items()}
            cases = build_cases(p, np.random.default_rng(seed + 1), 100)
            boots = [build_cases(p, np.random.default_rng(1000 + b), 25, boot=True) for b in range(60)]
            for ch in ((x,), (y,), (x, y)):
                v = score(cases, ch)
                out.append(dict(sources=name or "all", pair=f"{x} + {y}", used=" + ".join(ch), materials=len(both), cases=len(cases), first=v[0], first_lo=np.quantile(q := [score(b, ch)[0] for b in boots], .025), first_hi=np.quantile(q, .975), three=v[1], five=v[2], answered=v[3], right_when_answered=v[4], conflicts=v[5]))
    pd.DataFrame(out).round(4).to_csv(ROOT / f"results/pairs_materials_seed{seed}.csv", index=False)
    print(pd.DataFrame(out).round(3).to_string())


if __name__ == "__main__":
    from ident import pairs as M
    M.materials() if sys.argv[1] == "materials" else M.main(sys.argv[1])
