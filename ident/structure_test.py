"""Does the structure check catch wrong structures? Set up on validation papers, scored once on test papers.

python -m ident.structure_test setup      data/structure/judge.json: the fit score, the comparison of two structures, and the limits, from validation papers only
python -m ident.structure_test test       results/structure_test.json and results/structure_cases.csv, on papers and molecules that neither the shift network nor the limits have seen
python -m ident.structure_test msms       results/structure_msms.json: do pieces of the right structure explain an MS/MS spectrum better than pieces of an isomer?

Each published molecule is checked with its own spectra (the right structure) and then wrong structures are put forward for the same spectra: every close isomer the tool makes (a group on the next
ring position, an ester turned round), the most similar real molecule of the same formula among all in the table, and a random one of the same formula.
"""
import json, sys
import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import structure as S

KEYS = ("13C", "1H", "13C+1H")


def pool_of(D):
    """Molecules by formula, from the atom codes: {hash: [row, ...]}, and the hash of every row."""
    A, start = D.z["A"], D.at["A"]
    prime = np.random.default_rng(1).integers(1, 2 ** 62, 17, dtype=np.uint64)
    v = prime[A[:, 0]] + prime[16] * A[:, 3].astype(np.uint64)
    c = np.r_[np.uint64(0), np.cumsum(v, dtype=np.uint64)]
    h = c[start[1:]] - c[start[:-1]]
    odd = np.add.reduceat((A[:, 0] == 0).astype(int), start[:-1]) > 0       # an element the codes don't tell apart
    d = pd.DataFrame(dict(h=h, key=D.d.key.to_numpy(), row=np.arange(len(h))))[~odd].drop_duplicates("key")
    return d.groupby("h").row.apply(list).to_dict(), h


def cases(part, n, seed=0, per_paper=3):
    """(row, smiles, solvent, {nucleus: signals}, [(smiles, kind), ...]) for molecules with both spectra."""
    from rdkit import Chem, DataStructs, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    from .shifts import Data
    RDLogger.DisableLog("rdApp.*")
    D, rng = Data(), np.random.default_rng(seed)
    d = D.d
    pool, h = pool_of(D)
    i = np.flatnonzero((d.part == part).to_numpy() & (d.c13.str.len() > 2).to_numpy() & (d.h1.str.len() > 2).to_numpy())
    i = rng.permutation(i)
    i = i[~d.key.iloc[i].duplicated().to_numpy()]
    i = i[d.iloc[i].groupby("group").cumcount().to_numpy() < per_paper][:n]
    fp = rdFingerprintGenerator.GetMorganGenerator(2, fpSize=1024)
    keys, smiles = d.key.to_numpy(), d.smiles.to_numpy()
    for r in i:
        mol, wrong = Chem.MolFromSmiles(smiles[r]), []
        if mol is None:
            continue
        same = [q for q in pool.get(h[r], []) if keys[q] != keys[r]]
        same = [same[k] for k in rng.permutation(len(same))[:150]]
        if same:
            f = fp.GetFingerprint(mol)
            sim = [DataStructs.TanimotoSimilarity(f, fp.GetFingerprint(Chem.MolFromSmiles(smiles[q]))) for q in same]
            near = int(np.argmax(sim))
            wrong.append((smiles[same[near]], "most similar real isomer"))
            if len(same) > 1:
                wrong.append((smiles[same[0 if near else 1]], "random real isomer"))
        wrong += [(s, w.split(" ", 1)[1] if w.split(" ")[0][0] == "C" or " moved" in w else w) for s, w in S.alternatives(mol).items()]
        w = d.iloc[r]
        yield int(r), smiles[r], int(w.solvent), {n: np.array(json.loads(w[c]), float).reshape(-1, 3) for n, c in (("13C", "c13"), ("1H", "h1"))}, wrong


def run(part, n, seed=0):
    """One row per structure put forward: features and costs of both nuclei."""
    from rdkit import Chem
    predict, rows, name = S.Predictor(), [], {0: "CDCl3", 1: "DMSO-d6", 2: "CD3OD"}
    for r, smi, solvent, data, wrong in cases(part, n, seed):
        every = [(smi, "right")] + wrong
        try:
            mols = [Chem.MolFromSmiles(s) for s, _ in every]
            P = predict(mols, solvent)
            keep = {}
            for k, sig in data.items():
                x = S.Checker.stray(None, sig, S.fit(P[0][k], sig, k)["extra"], k, name.get(solvent))
                keep[k] = np.delete(sig, list(x), axis=0) if len(x) < len(sig) else sig
            for (s, kind), p in zip(every, P):
                f = {k: S.fit(p[k], v, k) for k, v in keep.items()}
                rows.append(dict(case=r, kind=kind, smiles=s, **{f"{k} {n}": v for k in f for n, v in zip(S.FEATURES, f[k]["features"])}, **{f"{k} cost": f[k]["cost"] for k in f}, **{f"{k} split": f[k]["split"] for k in f}))
        except Exception as e:
            print("skipped", smi, repr(e)[:80])
    return pd.DataFrame(rows)


def columns(key):
    return [f"{k} {n}" for k in key.split("+") for n in S.FEATURES]


def differences(t, key):
    """right against each wrong structure of the same case: what Checker.against() sees."""
    right = t[t.kind == "right"].set_index("case")
    w = t[t.kind != "right"]
    r = right.loc[w.case]
    X = np.column_stack([v for k in key.split("+") for v in (w[f"{k} cost"].to_numpy() - r[f"{k} cost"].to_numpy(), r[f"{k} split"].to_numpy() - w[f"{k} split"].to_numpy())])
    return w, S.squash(X)


def setup(n=5000):
    from sklearn.linear_model import LogisticRegression
    t = run("validation", n)
    t.to_parquet(ROOT / "cache/structure_validation.parquet")
    judge = dict(features=S.FEATURES, fit={}, rival={}, limits={})
    for key in KEYS:
        X, y = t[columns(key)].to_numpy(), (t.kind == "right").to_numpy()
        w = np.where(y, 1., 1 / t.groupby("case").kind.transform(lambda v: max((v != "right").sum(), 1)))
        real = t.kind.str.contains("real").to_numpy()
        w = np.where(real, w * 5, w)            # real isomers are few among the made ones
        mean, sd = X.mean(0), X.std(0) + 1e-9
        m = LogisticRegression(max_iter=2000).fit((X - mean) / sd, y, sample_weight=w)
        judge["fit"][key] = dict(mean=mean.tolist(), sd=sd.tolist(), w=m.coef_[0].tolist(), b=float(m.intercept_[0]))
        p = m.predict_proba((X - mean) / sd)[:, 1]
        o, D = differences(t, key)
        q = 1 / o.groupby("case").kind.transform("size").to_numpy()
        z = LogisticRegression(fit_intercept=False, max_iter=2000).fit(np.r_[D, -D], np.r_[np.ones(len(D)), np.zeros(len(D))], sample_weight=np.r_[q, q])
        judge["rival"][key] = dict(w=z.coef_[0].tolist())
        a = S.sigmoid(D @ z.coef_[0])
        # limits: 3 % of right structures may be turned away; one wrong real isomer in twenty may pass as a fit; one right structure in fifty may be told that another fits better
        grid = np.sort(p[y])
        wrong = float(np.quantile(p[y], .03))
        good = [g for g in grid[::25] if (p[y] >= g).sum() * .05 >= .95 * (p[real] >= g).sum() * y.sum() / max(real.sum(), 1)]
        worst = pd.Series(a).groupby(o.case.to_numpy()).min()
        judge["limits"][key] = dict(wrong=wrong, fits=float(max(wrong, good[0] if good else grid[-1])), better=float(np.clip(1 - np.quantile(worst, .02), .95, .9999)))
    judge["limits"]["rival"] = .95
    (S.HERE / "judge.json").write_text(json.dumps(judge, indent=1))
    print(json.dumps(judge["limits"], indent=1))
    report(t, judge, "validation")


def report(t, judge, part):
    out = dict(part=part, cases=int((t.kind == "right").sum()), wrong_structures=int((t.kind != "right").sum()), by={})
    right, table = t.kind == "right", []
    for key in KEYS:
        m, lim = judge["fit"][key], judge["limits"][key]
        p = S.sigmoid((t[columns(key)].to_numpy() - m["mean"]) / m["sd"] @ np.array(m["w"]) + m["b"])
        o, D = differences(t, key)
        a = pd.Series(S.sigmoid(D @ np.array(judge["rival"][key]["w"])), o.index)
        made = ~o.kind.str.contains("real")
        g = a[made].groupby(o.case[made])
        low, first = g.min(), g.min() >= .5
        P = pd.Series(p[right], t.case[right])
        lo, hi = P < lim["wrong"], P >= lim["fits"]
        better = low.reindex(P.index).fillna(1) <= 1 - lim["better"]
        clear = low.reindex(P.index).fillna(1) >= judge["limits"]["rival"]
        r = dict(right=dict(doesnt_fit=float(lo.mean()), another_better=float((~lo & better).mean()), cant_tell=float((~lo & ~better & ~hi).mean()), not_settled=float((~lo & ~better & hi & ~clear).mean()), consistent=float((~lo & ~better & hi & clear).mean())),
                 right_ranked_first_among_made=float(first.mean()), made_isomers_per_case=float(g.size().mean()), wrong={})
        for kind, i in o.groupby("kind").groups.items():
            if len(i) < 40:
                continue
            q = pd.Series(p, t.index)[i]
            r["wrong"][kind] = dict(n=len(i), doesnt_fit=float((q < lim["wrong"]).mean()), passes_alone=float((q >= lim["fits"]).mean()), right_one_preferred=float((a[i] > .5).mean()), clearly=float((a[i] >= .95).mean()), clearly_wrong_way=float((a[i] <= .05).mean()))
        out["by"][key] = r
        table.append(pd.DataFrame({"case": t.case, "kind": t.kind, "nuclei": key, "chance": p.round(4), "right over it": a.reindex(t.index).round(4)}))
    print(json.dumps(out, indent=1))
    return out, pd.concat(table)


def test(n=5000):
    judge = json.loads((S.HERE / "judge.json").read_text())
    t = run("test", n, seed=1)
    t.to_parquet(ROOT / "cache/structure_test.parquet")
    out, table = report(t, judge, "test")
    (ROOT / "results/structure_test.json").write_text(json.dumps(out, indent=1))
    table.to_csv(ROOT / "results/structure_cases.csv", index=False)


def msms(n=1500, seed=0):
    from rdkit import Chem, DataStructs, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    from .molecules import LOW, PRIVATE, clean_ms
    RDLogger.DisableLog("rdApp.*")
    rng = np.random.default_rng(seed)
    t = pd.read_parquet(ROOT / "corpus/molecules/ms.parquet")
    t = t[(t.ms_level == "MS2") & t.adduct.isin(["[M+H]+", "[M-H]-"]) & ~t.licence_id.str.contains(PRIVATE) & t.precursor_mz.notna() & ~t.instrument_type.fillna("").str.contains(LOW)]
    d = pd.read_parquet(ROOT / "cache/shifts.parquet", columns=["key"]).key.drop_duplicates()
    known = t.drop_duplicates("inchikey14").set_index("inchikey14").smiles
    by = {}
    for s in list(known) + list(d.sample(150000, random_state=seed)):
        m = Chem.MolFromSmiles(s) if isinstance(s, str) else None
        if m is not None and m.GetNumAtoms() <= 45:
            by.setdefault(CalcMolFormula(m), {})[Chem.MolToSmiles(m, isomericSmiles=False)] = m
    fp, rows = rdFingerprintGenerator.GetMorganGenerator(2, fpSize=1024), []
    t = t.sample(frac=1, random_state=seed).drop_duplicates("inchikey14")
    for r in t.itertuples():
        m = Chem.MolFromSmiles(r.smiles) if isinstance(r.smiles, str) else None
        if m is None or m.GetNumAtoms() > 45 or Chem.GetFormalCharge(m):
            continue
        me = Chem.MolToSmiles(m, isomericSmiles=False)
        same = [k for k in by.get(CalcMolFormula(m), {}) if k != me]
        x, y = clean_ms(r.mz, r.intensity)
        k = x < r.precursor_mz - 1.5
        if not same or k.sum() < 3:
            continue
        same = [same[i] for i in rng.permutation(len(same))[:100]]
        sim = [DataStructs.TanimotoSimilarity(fp.GetFingerprint(m), fp.GetFingerprint(by[CalcMolFormula(m)][s])) for s in same]
        a = S.explain(m, x[k], y[k], r.ion_mode != "negative")
        for kind, s in (("most similar real isomer", same[int(np.argmax(sim))]), ("random real isomer", same[0])):
            b = S.explain(by[CalcMolFormula(m)][s], x[k], y[k], r.ion_mode != "negative")
            rows.append(dict(kind=kind, right=a["score"], wrong=b["score"], explained=a["explained"], explained_wrong=b["explained"]))
        if len(rows) >= 2 * n:
            break
    q = pd.DataFrame(rows)
    out = {k: dict(n=len(g), right_explains_more=float((g.right > g.wrong + 1e-9).mean()), equal=float((abs(g.right - g.wrong) <= 1e-9).mean()), median_explained_right=float(g.explained.median()), median_explained_wrong=float(g.explained_wrong.median())) for k, g in q.groupby("kind")}
    (ROOT / "results/structure_msms.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    dict(setup=setup, test=test, msms=msms)[sys.argv[1]](*map(int, sys.argv[2:]))
