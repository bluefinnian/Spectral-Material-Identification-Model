"""Mass spectra for the page: which molecule is it, from openly licensed spectra only.

python -m share.molecules fit             train the re-ranker on open spectra, find its limit, score it on the held-out laboratories -> share/molecules.json, share/held_out_msms_open.csv, share/held_out_ei_open.csv
python -m share.molecules export FOLDER   the library in files of neighbouring precursor masses, and the re-ranker

The search is ident/molecules.py with two changes: at most 50 peaks a spectrum, and every MS/MS spectrum needs a precursor mass, so a browser only loads the spectra that could match.
"""
import json, pickle, sys
from pathlib import Path

import numpy as np, pandas as pd

from agents.harvest import ROOT
from ident import molecules as M

from .licences import is_open

PEAKS = 50
CACHE = ROOT / "cache/share_molecules.pkl"


def opened(licence):
    return licence.str.replace(" ", "-").map(lambda v: v in ("CC-BY", "CC0") or is_open(v)).to_numpy(bool)


def common(d):
    """ident.molecules.common from open tables only."""
    ms = pd.read_parquet(M.DATA / "ms.parquet", columns=["record_id", "inchikey14", "formula", "licence_id"]).merge(pd.read_csv(ROOT / "splits/molecules_ms.csv", usecols=["record_id", "part"]), on="record_id")
    nmr = pd.read_parquet(M.DATA / "nmr.parquet"); nmr = nmr[opened(nmr.licence_id)]
    plants = pd.read_parquet(M.DATA / "natural_products.parquet", columns=["inchikey14", "formula"])
    t = pd.concat([v[["inchikey14", "formula"]] for v in (ms[(ms.part != "test") & opened(ms.licence_id)], nmr, plants) if "formula" in v]).dropna()
    clean = lambda v: v.astype(str).str.replace(r"[\[\]\d]*[+-]+$", "", regex=True)
    t = t.assign(formula=clean(t.formula))[lambda v: v.formula != ""].drop_duplicates("inchikey14")
    n = t.formula.value_counts()
    return d.assign(**{"isomers": clean(d.formula.fillna("")).map(n).fillna(1), "has NMR": d.inchikey14.isin(set(nmr.inchikey14)), "natural product": d.inchikey14.isin(set(plants.inchikey14))})


def load(family):
    d = pd.read_parquet(M.DATA / "ms.parquet").merge(pd.read_csv(ROOT / "splits/molecules_ms.csv"), on="record_id")
    d = d[~d.licence_id.str.contains(M.PRIVATE) & (d.family == family) & (d.inchikey14.fillna("") != "")]
    d = d[~M.too_heavy(d)] if family == "EI" else d[d.precursor_mz > 0]
    short, M.clean_ms = M.clean_ms, lambda x, y, keep=PEAKS: short(x, y, PEAKS)
    try:
        S = M.Spectra(family, common(d) if family == "MS/MS" else d)
    finally:
        M.clean_ms = short
    S.open = opened(S.d.licence_id)
    return S


def scored(S, t, score, train, asked):
    """One row per question. A question without any candidate is there too: the page has nothing to show for it."""
    b, have = M.top(t, score), set(S.who[train])
    b = pd.concat([b, pd.DataFrame(dict(query=np.setdiff1d(asked, b["query"]), score=0.))], ignore_index=True)
    o = t.assign(s=score); o["place"] = o.groupby("query").s.rank(ascending=False, method="first")
    place = o[o.right].groupby("query").place.min()
    d = S.d.iloc[b["query"]]
    return pd.DataFrame(dict(record_id=d.record_id.to_numpy(), laboratory=d.group.to_numpy(), molecule=S.who[b["query"]], known=[k in have for k in S.who[b["query"]]], place=b["query"].map(place).fillna(0).astype(int), score=b.score.round(4)))


def msms(seed=0):
    S = load("MS/MS")
    part, G = S.d.part.to_numpy(), S.d.group.to_numpy()
    train, dev = np.flatnonzero((part == "train") & S.open), np.flatnonzero((part != "test") & S.open)
    fold = M.folds(S, dev, seed)
    share = S.d.group.iloc[dev].value_counts(normalize=True)
    big = set(share.index[share > .5])
    q = M.sample(S, dev[~S.d.group.iloc[dev].isin(big).to_numpy()], M.WIDE, seed=seed)
    libs = {f: dev[fold[dev] != f] for f in np.unique(fold[q])}
    print(len(S.d), "spectra", S.open.sum(), "open;", len(q), "questions from", len(set(G[q])), "laboratories", flush=True)
    r = M.table(S, q, lambda i: libs[fold[i]], None); print("development questions done", flush=True)
    fq, p = fold[r["query"].to_numpy()], np.zeros(len(r))
    u = np.random.default_rng(seed).permutation(np.unique(fq))
    fq = pd.Series(fq).map(dict(zip(u, np.arange(len(u)) % 10))).to_numpy()
    for v in np.unique(fq):
        p[fq == v] = M.fit(r[fq != v], seed, G).predict_proba(M.features(r[fq == v]))[:, 1]
    b = M.top(r, p)
    lim = M.limit(b, G[b["query"]])
    print("limit", lim, "development, right when named", round(b.right[b.score >= lim].mean(), 3), "named", round((b.score >= lim).mean(), 3), flush=True)
    model = M.fit(r, seed, G)
    CACHE.write_bytes(pickle.dumps(dict(model=model, limit=lim, columns=list(M.features(r).columns))))
    held_out(S, seed)


def held_out(S, seed=0):
    c = pickle.loads(CACHE.read_bytes()); model, lim = c["model"], c["limit"]
    part = S.d.part.to_numpy(); train = np.flatnonzero((part == "train") & S.open)
    tq = M.sample(S, np.flatnonzero(part == "test"), 6000, seed=seed)
    w = M.table(S, tq, lambda i: train, None)
    o = scored(S, w, model.predict_proba(M.features(w))[:, 1], train, tq); o["named"] = o.score >= lim
    lost = len(tq) - w["query"].nunique()
    o.to_csv(ROOT / "share/held_out_msms_open.csv", index=False)
    k = o[o.known]
    print("held out:", dict(questions=len(tq), no_candidate=lost, known=len(k), molecules=k.molecule.nunique(), laboratories=k.laboratory.nunique(), first=round((k.place == 1).mean(), 3), five=round(k.place.between(1, 5).mean(), 3), named=round(k.named.mean(), 3),
                             right_when_named=round((k.place == 1)[k.named].mean(), 3), unknown=int((~o.known).sum()), unknown_named=round(o.named[~o.known].mean(), 3)))


def ei(seed=0):
    S = load("EI")
    part = S.d.part.to_numpy()
    train = np.flatnonzero((part == "train") & S.open)
    tq = M.sample(S, np.flatnonzero((part == "test") | ((part == "validation") & S.open)), 6000, seed=seed)
    for by in range(3):         # the page uses the weighted cosine, which the full library chose
        t = M.table(S, tq, lambda i: train, by)
        o = scored(S, t, t[S.names[by]].to_numpy(), train, tq); k = o[o.known]
        print("EI", S.names[by], len(tq), "questions; on file", len(k), k.molecule.nunique(), "molecules", k.laboratory.nunique(), "laboratories", round((k.place == 1).mean(), 3), round(k.place.between(1, 5).mean(), 3), flush=True)
        if by == 1:
            o.to_csv(ROOT / "share/held_out_ei_open.csv", index=False)


EXAMPLE = "AGILENT"                 # the page's worked example comes from this laboratory, so its spectra stay out of the library
SHARD = 160_000                 # peaks in one file of the library: about 0.8 MB


def trees(model):
    """LightGBM's trees as flat lists: for a split its feature, threshold and two children; for a leaf its value. A child below 0 is leaf -1-child."""
    d = model.booster_.dump_model(); out = []
    for t in d["tree_info"]:
        split, leaf = [], []
        def walk(n):
            if "leaf_value" in n:
                leaf.append(n["leaf_value"]); return -len(leaf)
            assert n["decision_type"] == "<="
            k = len(split); split.append(None)
            split[k] = [n["split_feature"], n["threshold"], walk(n["left_child"]), walk(n["right_child"])]
            return k
        walk(t["tree_structure"]); out.append(dict(s=split, v=leaf))
    return dict(columns=d["feature_names"], trees=out)


def credited(d):
    """One credit for each laboratory, licence and author list."""
    q = d[["group", "source_id", "licence_id", "authors"]].fillna("")
    k, u = pd.factorize(pd.MultiIndex.from_frame(q))
    return k, [dict(group=g, source=s, licence=l, authors=a) for g, s, l, a in u]


def shard(S, rows, credit, who, path):
    """One file: the length of its JSON, the JSON (molecules), then the arrays. A peak is 22 bits of m/z in thousandths and 10 bits of the root of its height."""
    from .export import Pack
    d = S.d.iloc[rows]
    key, u = pd.factorize(d.inchikey14)
    m = d.iloc[np.unique(key, return_index=True)[1]]
    extra = [[int(a), int(b), int(c)] for a, b, c in zip(*(m[k] for k in ("isomers", "has NMR", "natural product")))] if "isomers" in m else [[]] * len(m)
    w = S.who[m.index] if who is not None else m.inchikey14
    table = [[n, f, k, s, int(who[s]) if who is not None else 1, *e] for n, f, k, s, e in zip(m.name_, m.formula.fillna(""), m.inchikey14, w, extra)]
    at = [np.arange(S.start[i], S.start[i + 1]) for i in rows]
    at = [a[S.X[a] < 4194][:255] for a in at]       # 22 bits; one spectrum of the library has three peaks above that. Ties at the 50th peak can leave more than 50
    take, n = np.concatenate(at), np.array([len(a) for a in at])
    top = np.maximum.reduceat(S.Y[take], np.r_[0, np.cumsum(n)[:-1]])
    x, y = np.round(S.X[take] * 1000), np.maximum(np.round(1023 * np.sqrt(S.Y[take] / np.repeat(top, n))), 1)
    p = Pack()
    p.add("peaks", (x.astype("u4") << 10 | y.astype("u4")).astype("u4"))
    p.add("precursor", S.P[rows].astype("f8")); p.add("molecule", key.astype("u2")); p.add("credit", credit[rows].astype("u2"))
    p.add("n", n.astype("u1")); p.add("flag", (S.low[rows] + 2 * S.mode[rows]).astype("u1"))
    head = json.dumps(dict(molecules=table, arrays=p.at), ensure_ascii=False, separators=(",", ":")).encode()
    head += b" " * (-(len(head) + 8) % 8)
    body = len(head).to_bytes(8, "little") + head + b"".join(p.parts)
    path.write_bytes(body)
    return len(body)


def listed():
    """share/mass_sources.csv: every laboratory and licence of both kinds of spectra, in the library or not."""
    d = pd.read_parquet(M.DATA / "ms.parquet", columns=["record_id", "source_id", "licence_id", "authors", "precursor_mz"]).merge(pd.read_csv(ROOT / "splits/molecules_ms.csv", usecols=["record_id", "family", "group"]), on="record_id")
    d = d[d.family.isin(["EI", "MS/MS"]) & ~d.licence_id.str.contains("HMDB")].fillna({"authors": ""})
    d["shared"] = opened(d.licence_id)
    def who(v):
        u = [a for a in v.value_counts().index if a]
        return pd.Series(dict(records=len(v), authors="; ".join(u[:6]), more=max(len(u) - 6, 0)))
    t = d.groupby(["family", "source_id", "group", "licence_id", "shared"]).authors.apply(who).unstack().reset_index().rename(columns={"licence_id": "licence"})
    t.to_csv(ROOT / "share/mass_sources.csv", index=False)


def export(out):
    c = pickle.loads(CACHE.read_bytes())
    (out / "mass").mkdir(exist_ok=True)
    for f in (out / "mass").glob("*.bin"):
        f.unlink()
    S = load("MS/MS"); S.d["name_"] = S.d["name"].fillna("").astype(str)
    use = np.flatnonzero(S.open & (S.d.group != EXAMPLE).to_numpy())
    credit, people = credited(S.d)
    labs = pd.DataFrame(dict(w=S.who[use], g=S.d.group.to_numpy()[use])).groupby("w").g.nunique().to_dict()
    files = []
    for negative in (False, True):
        r = use[S.mode[use] == negative]; r = r[np.argsort(S.P[r], kind="stable")]
        cut = np.cumsum(np.diff(S.start)[r]) // SHARD
        for k in np.unique(cut):
            q = r[cut == k]; name = f"{'n' if negative else 'p'}{len(files):02d}.bin"
            files.append(dict(file=name, negative=negative, lo=float(S.P[q].min()), hi=float(S.P[q].max()), spectra=len(q), bytes=shard(S, q, credit, labs, out / "mass" / name)))
    seen = sorted(set(credit[use])); at = {k: i for i, k in enumerate(seen)}
    E = load("EI"); E.d["name_"] = E.d["name"].fillna("").astype(str)
    r = np.flatnonzero(E.open); ec, ep = credited(E.d)
    ei = dict(file="ei.bin", spectra=len(r), molecules=int(E.d.inchikey14.iloc[r].nunique()), credits=ep, bytes=shard(E, r, ec, None, out / "mass/ei.bin"))
    meta = dict(limit=c["limit"], peaks=PEAKS, spectra=len(use), molecules=int(S.d.inchikey14.iloc[use].nunique()), laboratories=int(S.d.group.iloc[use].nunique()), files=files, credits=people, collections=json.loads((ROOT / "share/mass_titles.json").read_text()), ei=ei, rerank=trees(c["model"]))
    (out / "mass.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")))
    listed()
    (ROOT / "cache/share_mass.pkl").write_bytes(pickle.dumps(dict(S=S, use=use, E=E, ei=r)))
    print(len(files), "files", sum(f["bytes"] for f in files) / 1e6, "MB;", meta["spectra"], meta["molecules"], meta["laboratories"], "EI", ei["spectra"], ei["molecules"], (out / "mass.json").stat().st_size)


if __name__ == "__main__":
    if sys.argv[1] == "fit":
        ei(); msms()
    elif sys.argv[1] == "score":
        ei(); held_out(load("MS/MS"))
    else:
        export(Path(sys.argv[2]))
