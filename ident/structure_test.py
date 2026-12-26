"""Does the structure check catch wrong structures? Set up on validation papers, scored once on test papers.

python -m ident.structure_test setup      data/structure/judge.json: the fit score, the comparison of two structures, and the limits, from validation papers only
python -m ident.structure_test test       results/structure_test.json and results/structure_cases.parquet (not in git), on papers and molecules that neither the shift network nor the limits have seen
python -m ident.structure_test whole      results/structure_whole.json: the finished tool, asked about right and wrong structures
python -m ident.structure_test double     results/structure_double_bond.json: the E/Z rule
python -m ident.structure_test card       reports/structure_card.md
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


OTHER = ("a group missing", "a group too many")       # not isomers: the starting material, a lost protecting group, a second methylation


def changed(mol, rng, most=2):
    """Structures one step away in formula: a group replaced by hydrogen, or a hydrogen on O, N or an aromatic ring replaced by CH3, Br or an acetyl group."""
    from rdkit import Chem
    from .shifts import flat
    less, more, me = {}, {}, flat(mol)
    base = Chem.MolFromSmiles(me)

    def add(m, into):
        try:
            for a in m.GetAtoms():
                a.SetNoImplicit(False); a.SetNumExplicitHs(0)
            s = max(Chem.MolToSmiles(m).split("."), key=len)
            m = Chem.MolFromSmiles(s)
            if m is not None and m.GetNumHeavyAtoms() >= 3 and flat(m) != me:
                into[Chem.MolToSmiles(m)] = 1
        except Exception:
            pass
    for b in base.GetBonds():
        if not b.IsInRing() and b.GetBondType() == Chem.BondType.SINGLE and {b.GetBeginAtom().GetAtomicNum(), b.GetEndAtom().GetAtomicNum()} & {6}:
            m = Chem.RWMol(base)
            m.RemoveBond(b.GetBeginAtomIdx(), b.GetEndAtomIdx())
            lost = min(len(f) for f in Chem.GetMolFrags(m))
            if lost <= 8:
                add(m, less)
    for a in base.GetAtoms():
        if a.GetTotalNumHs() and not a.GetFormalCharge() and (a.GetAtomicNum() in (7, 8) or a.GetIsAromatic()):
            for new in (("C",) if a.GetAtomicNum() != 6 else ("C", "Br")) + (("C(C)=O",) if a.GetAtomicNum() != 6 else ()):
                g = Chem.MolFromSmiles(new)
                m = Chem.RWMol(Chem.CombineMols(base, g))
                m.AddBond(a.GetIdx(), base.GetNumAtoms(), Chem.BondType.SINGLE)
                add(m, more)
    return [(list(d)[i], k) for d, k in ((less, OTHER[0]), (more, OTHER[1])) for i in rng.permutation(len(d))[:most]]


def pick(d, part, n, seed, per_paper=3, skip=()):
    """Rows with both spectra, a few per paper, each molecule once."""
    i = np.flatnonzero((d.part == part).to_numpy() & (d.c13.str.len() > 2).to_numpy() & (d.h1.str.len() > 2).to_numpy() & ~d.key.isin(d.key.iloc[list(skip)]).to_numpy())
    i = np.random.default_rng(seed).permutation(i)
    i = i[~d.key.iloc[i].duplicated().to_numpy()]
    return i[d.iloc[i].groupby("group").cumcount().to_numpy() < per_paper][:n]


def fresh(d, n, seed):
    """Test molecules that no earlier scoring used. A first round (seeds 1 and 2) showed that a starting material could pass, because all its wrong structures were isomers."""
    return pick(d, "test", n, seed, skip=np.r_[pick(d, "test", 4000, 1), pick(d, "test", 2000, 2)])


def cases(part, n, seed=0):
    """(row, smiles, solvent, {nucleus: signals}, [(smiles, kind), ...]) for molecules with both spectra."""
    from rdkit import Chem, DataStructs, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    from .shifts import Data
    RDLogger.DisableLog("rdApp.*")
    D, rng = Data(), np.random.default_rng(seed)
    d = D.d
    pool, h = pool_of(D)
    i = fresh(d, n, seed) if part == "test" else pick(d, part, n, seed)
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
        wrong += changed(mol, rng)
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


def differences(t, key, every=False):
    """right against each wrong structure of the same case: what Checker.against() sees."""
    right = t[t.kind == "right"].set_index("case")
    w = t[t.kind != "right"]
    w = w if every else w[~w.kind.isin(OTHER)]
    r = right.loc[w.case]
    X = np.column_stack([v for k in key.split("+") for v in (w[f"{k} cost"].to_numpy() - r[f"{k} cost"].to_numpy(), r[f"{k} split"].to_numpy() - w[f"{k} split"].to_numpy())])
    return w, S.squash(X)


def trees():
    """Can only lose belief when the misfit grows: a worse fit never looks better."""
    import lightgbm as lgb
    return lambda parts: lgb.LGBMClassifier(n_estimators=200, learning_rate=.04, num_leaves=8, min_child_samples=50, verbose=-1, random_state=0, monotone_constraints=[-1, -1, -1, -1, -1, 0, 1, 0, -1] * parts)


def setup(n=5000):
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import GroupKFold
    t = run("validation", n)
    t.to_parquet(ROOT / "cache/structure_validation.parquet")
    judge = dict(features=S.FEATURES, rival={}, limits={})
    P = {}
    for key in KEYS:
        X, y = t[columns(key)].to_numpy(), (t.kind == "right").to_numpy()
        w = np.where(y, 1., 1 / t.groupby("case").kind.transform(lambda v: max((v != "right").sum(), 1)))
        real = t.kind.str.contains("real").to_numpy()
        w = np.where(real | t.kind.isin(OTHER).to_numpy(), w * 5, w)            # these are few among the made isomers
        new, p = trees(), np.zeros(len(t))
        for i, j in GroupKFold(5).split(X, y, t.case):          # limits come from structures the model has not seen
            p[j] = new(len(key.split("+"))).fit(X[i], y[i], sample_weight=w[i]).predict_proba(X[j])[:, 1]
        new(len(key.split("+"))).fit(X, y, sample_weight=w).booster_.save_model(S.judge_file(key))
        P[key] = p
        o, D = differences(t, key)
        q = 1 / o.groupby("case").kind.transform("size").to_numpy()
        z = LogisticRegression(fit_intercept=False, max_iter=2000).fit(np.r_[D, -D], np.r_[np.ones(len(D)), np.zeros(len(D))], sample_weight=np.r_[q, q])
        judge["rival"][key] = dict(w=z.coef_[0].tolist())
        a = S.sigmoid(D @ z.coef_[0])
        # limits: 3 % of right structures may be turned away; of structures that pass as a fit one in twenty may be wrong, if right ones and real isomers are asked about equally often; one right structure in fifty may be told that another fits better
        grid = np.sort(p[y])
        wrong = float(np.quantile(p[y], .03))
        good = [g for g in grid[::10] if (p[real] >= g).mean() <= .05 / .95 * (p[y] >= g).mean()]
        worst = pd.Series(a).groupby(o.case.to_numpy()).min()
        judge["limits"][key] = dict(wrong=wrong, fits=float(max(wrong, good[0] if good else grid[-1])), better=float(np.clip(1 - np.quantile(worst, .02), .95, .9999)))
    judge["limits"]["rival"] = .95
    (S.HERE / "judge.json").write_text(json.dumps(judge, indent=1))
    print(json.dumps(judge["limits"], indent=1))
    report(t, judge, "validation", P)


def report(t, judge, part, P):
    out = dict(part=part, cases=int((t.kind == "right").sum()), wrong_structures=int((t.kind != "right").sum()), by={})
    right, table = t.kind == "right", []
    for key in KEYS:
        lim, p = judge["limits"][key], P[key]
        o, D = differences(t, key, True)
        a = pd.Series(S.sigmoid(D @ np.array(judge["rival"][key]["w"])), o.index)
        made = ~o.kind.str.contains("real") & ~o.kind.isin(OTHER)
        g = a[made].groupby(o.case[made])
        low, first = g.min(), g.min() >= .5
        own = pd.Series(p[right], t.case[right])
        lo, hi = own < lim["wrong"], own >= lim["fits"]
        better = low.reindex(own.index).fillna(1) <= 1 - lim["better"]
        clear = low.reindex(own.index).fillna(1) >= judge["limits"]["rival"]
        r = dict(right=dict(doesnt_fit=float(lo.mean()), another_better=float((~lo & better).mean()), cant_tell=float((~lo & ~better & ~hi).mean()), not_settled=float((~lo & ~better & hi & ~clear).mean()), consistent=float((~lo & ~better & hi & clear).mean())),
                 right_ranked_first_among_made=float(first.mean()), made_isomers_per_case=float(g.size().mean()), wrong={})
        for kind, i in o.groupby("kind").groups.items():
            if len(i) < 40:
                continue
            q = pd.Series(p, t.index)[i]
            r["wrong"][kind] = dict(n=len(i), doesnt_fit=float((q < lim["wrong"]).mean()), passes_alone=float((q >= lim["fits"]).mean()), right_one_preferred=float((a[i] > .5).mean()), clearly=float((a[i] >= .95).mean()), clearly_wrong_way=float((a[i] <= .05).mean()))
        out["by"][key] = r
        table.append(pd.DataFrame({"case": t.case, "kind": t.kind, "nuclei": key, "chance": p.round(4), "right over it": a.reindex(t.index).round(4)}))
    for k, r in out["by"].items():
        print(part, k, "cases", out["cases"], {a: round(b, 3) for a, b in r["right"].items()}, "right first", round(r["right_ranked_first_among_made"], 3))
        for a, b in r["wrong"].items():
            print("    ", a, {i: round(j, 3) for i, j in b.items()})
    return out, pd.concat(table)


def natural(mols):
    """Natural-product likeness of Ertl et al. 2008, from RDKit's contributed files: above 1 is typical of natural products and rare among made molecules."""
    import os, sys as _sys
    from rdkit import RDConfig
    _sys.path.append(os.path.join(RDConfig.RDContribDir, "NP_Score"))
    import npscorer
    m = npscorer.readNPModel()
    return np.array([npscorer.scoreMol(v, m) for v in mols])


def test(n=5000):
    from rdkit import Chem
    judge = json.loads((S.HERE / "judge.json").read_text())
    t = run("test", n, seed=3)
    t.to_parquet(ROOT / "cache/structure_test.parquet")
    C = S.Checker()
    P = {k: C.fit_chance(k, t[columns(k)].to_numpy()) for k in KEYS}
    out, table = report(t, judge, "test", P)
    # the same, for two kinds of molecule on their own
    right = t[t.kind == "right"].set_index("case")
    like = natural([Chem.MolFromSmiles(s) for s in right.smiles])
    size = np.array([Chem.MolFromSmiles(s).GetNumHeavyAtoms() for s in right.smiles])
    out["papers"] = int(pd.read_parquet(ROOT / "cache/shifts.parquet", columns=["group"]).group.iloc[right.index].nunique())
    out["subsets"] = {}
    for name, keep in (("looks like a natural product", like > 1), ("more than 35 heavy atoms", size > 35), ("up to 20 heavy atoms", size <= 20)):
        k = t.case.isin(right.index[keep]).to_numpy()
        o, _ = report(t[k], judge, "test", {a: b[k] for a, b in P.items()})
        out["subsets"][name] = o
    (ROOT / "results/structure_test.json").write_text(json.dumps(out, indent=1))
    table.to_parquet(ROOT / "results/structure_cases.parquet")


def _whole(job):
    """Verdicts of the tool as the chemist runs it: the right structure and one wrong structure of each kind proposed, with the right one not mentioned."""
    from .shifts import flat
    from rdkit import Chem
    global _CHECK
    if "_CHECK" not in globals():
        import torch
        torch.set_num_threads(1)
        _CHECK = S.Checker()
    r, smi, solvent, data, wrong, seed = job
    rng, out, me = np.random.default_rng(seed + r), [], flat(Chem.MolFromSmiles(smi))
    kinds = {}
    for s, k in wrong:
        kinds.setdefault(k, []).append(s)
    for kind, group in [("right", [smi])] + list(kinds.items()):
        s = group[rng.integers(len(group))]
        try:
            a = _CHECK(s, data, {0: "CDCl3", 1: "DMSO-d6", 2: "CD3OD"}.get(solvent, "other"))
        except Exception as e:
            print("skipped", s, repr(e)[:80])
            continue
        same = lambda rows: any(flat(Chem.MolFromSmiles(v["structure"])) == me for v in rows)
        out.append(dict(case=r, kind=kind, verdict=a["verdict"], right_named_better=kind != "right" and same(a["fit_better"]), right_listed=kind != "right" and same(a["not_ruled_out"])))
    return out


def ask(todo):
    """How often each verdict was given, by kind of structure proposed."""
    import multiprocessing as mp
    with mp.get_context("spawn").Pool(4) as pool:
        t = pd.DataFrame([r for v in pool.imap_unordered(_whole, todo, chunksize=10) for r in v])
    out = {k: dict(n=len(g), **{v: float((g.verdict == v).mean()) for v in ("CONSISTENT", "CONSISTENT, NOT SETTLED", "CAN'T TELL", "ANOTHER FITS BETTER", "DOESN'T FIT")}, right_named_better=float(g.right_named_better.mean()),
                   right_listed=float(g.right_listed.mean())) for k, g in t.groupby("kind")}
    for k, v in out.items():
        print(k, {a: round(b, 3) for a, b in v.items()})
    return out


def whole(part="test", n=700):
    out = ask([c + (0,) for c in cases(part, n, seed=3)])
    if part == "test":
        (ROOT / "results/structure_whole.json").write_text(json.dumps(out, indent=1))


def isolated_cases(seed=0):
    """Natural products with assigned shifts from NP-MRD (CC BY-NC 4.0, data/raw/npmrd, not in the repository), none of them in the training or validation data. The wrong structures include real natural products of the same formula.

    Many of the tables are computed, though nothing in them says so: 131.13 ppm stands in the tables of 101 of 456 molecules, unrelated ones among them. A table is left out when more than one in ten of its carbon shifts recurs, to the second decimal, in ten or more molecules. The rule looks at the tables alone, not at what the tool makes of them."""
    import csv
    import gzip
    import re
    from collections import defaultdict
    from rdkit import Chem, DataStructs, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    from .shifts import MAX_ATOMS, flat
    RDLogger.DisableLog("rdApp.*")
    raw, rng = ROOT / "data/raw/npmrd", np.random.default_rng(seed)
    smiles = {r["NP_MRD_ID"]: r["SMILES"] for f in sorted(raw.glob("smiles*.gz")) for r in csv.DictReader(gzip.open(f, "rt", errors="replace"))}
    known = pd.read_parquet(ROOT / "cache/shifts.parquet", columns=["key", "part"])
    known = set(known.key[known.part.isin(["train", "validation"])])
    best, count = {}, defaultdict(set)
    tables, seen = {}, defaultdict(set)
    for f in sorted((raw / "x_assignment_tables").rglob("*.txt")):
        rows = [r for r in csv.reader(open(f, errors="replace")) if len(r) >= 4]
        tables[f] = {k: [(float(r[2]), r[3].strip()) for r in rows if r[0].strip() == k and re.fullmatch(r"\s*-?\d+(\.\d+)?\s*", r[2])] for k in "CH"}
        for x, _ in tables[f]["C"]:
            seen[round(x, 2)].add(re.search(r"NP\d{7}", f.name)[0])
    for f, val in tables.items():
        i = re.search(r"NP\d{7}", f.name)[0]
        mol = Chem.MolFromSmiles(smiles.get(i, ""))
        if not smiles.get(i) or mol is None or "." in smiles[i] or mol.GetNumAtoms() > MAX_ATOMS:
            continue
        count["with a structure"].add(i)
        me = flat(mol)
        if me in known:
            count["in the training or validation data"].add(i)
            continue
        if np.mean([len(seen[round(x, 2)]) >= 10 for x, _ in val["C"]] or [0]) > .1 or not val["C"] and "user" not in f.name:       # computed, or no carbon shifts to tell by. The depositors' own entries ("user") show no such repeats
            count["with a table left out as computed"].add(i)
            continue
        nc = sum(a.GetAtomicNum() == 6 for a in mol.GetAtoms())
        nh = sum(a.GetTotalNumHs() for a in mol.GetAtoms())
        ch = sum(a.GetTotalNumHs() for a in mol.GetAtoms() if a.GetAtomicNum() == 6)
        b = best.setdefault(me, dict(id=i, mol=mol))
        if len(val["C"]) == nc:         # complete lists only: every carbon, and at least nine in ten of the hydrogens on carbon
            b.setdefault("13C", S.coded([(x, 0, "") for x in sorted({round(x, 2) for x, _ in val["C"]})]))
        if .9 * ch <= len(val["H"]) <= nh:
            g = defaultdict(list)
            for x, m in val["H"]:
                g[round(x, 3)].append(m)
            b.setdefault("1H", S.coded([(x, len(m), m[0]) for x, m in sorted(g.items())]))
    best = {k: b for k, b in best.items() if "13C" in b and "1H" in b}
    want, pool = {CalcMolFormula(b["mol"]) for b in best.values()}, defaultdict(dict)
    for s in set(smiles.values()):
        m = Chem.MolFromSmiles(s)
        if m is not None and "." not in s and CalcMolFormula(m) in want:
            pool[CalcMolFormula(m)].setdefault(flat(m), s)
    fp = rdFingerprintGenerator.GetMorganGenerator(2, fpSize=1024)
    out = []
    for n, (me, b) in enumerate(sorted(best.items())):
        mol, wrong = b["mol"], []
        same = [s for k, s in sorted(pool[CalcMolFormula(mol)].items()) if k != me]
        if same:
            sim = DataStructs.BulkTanimotoSimilarity(fp.GetFingerprint(mol), [fp.GetFingerprint(Chem.MolFromSmiles(s)) for s in same])
            wrong.append((same[int(np.argmax(sim))], "most similar real isomer"))
        wrong += [(s, w.split(" ", 1)[1] if w.split(" ")[0][0] == "C" or " moved" in w else w) for s, w in S.alternatives(mol).items()] + changed(mol, rng)
        out.append((n, Chem.MolToSmiles(mol), 3, {k: b[k] for k in ("13C", "1H")}, wrong))
    return out, {k: len(v) for k, v in count.items()} | dict(tested=len(out), median_heavy_atoms=float(np.median([b["mol"].GetNumHeavyAtoms() for b in best.values()])) if best else 0)


def isolated():
    """The finished tool on isolated natural products."""
    todo, count = isolated_cases()
    print(count)
    out = dict(cases=count, verdicts=ask([c + (0,) for c in todo]))
    (ROOT / "results/structure_natural.json").write_text(json.dumps(out, indent=1))


def infrared():
    """The infrared rules on measured spectra of organic compounds (Chemotion collection, 10.22000/OGoEQGlsZGElrgst, CC BY-SA 4.0; data/raw/chemotion_ir, not in the repository). Windows and limits were set on some
    of the authors ("dev"); the others are the test."""
    import zlib
    from rdkit import Chem, DataStructs, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    from .shifts import Data, flat
    RDLogger.DisableLog("rdApp.*")
    raw, rows = ROOT / "data/raw/chemotion_ir", []
    for m in json.loads(next(raw.rglob("meta_data.json")).read_text()):
        mol = Chem.MolFromSmiles(m["cano_smiles"] or "")
        if mol is None or "." in m["cano_smiles"] or mol.GetNumHeavyAtoms() < 4:
            continue
        try:
            text = "".join(o["insert"] for o in json.loads(m["content"])["ops"] if isinstance(o.get("insert"), str)).split("=", 1)[-1]
            bands = S.read_ir(text)
        except (ValueError, KeyError, TypeError):
            bands = []
        curve = None
        for a in (a for d in m["datasets"] for a in d["attacments"]):
            f = raw / "exp" / a["identifier"].split("/")[-1]
            if curve is None and f.is_file():
                try:
                    curve = S.read_ir(str(f))
                    curve = curve if isinstance(curve, tuple) and np.isfinite(curve[1]).all() else None
                except (ValueError, KeyError, IndexError):
                    pass
        author = m["authors"][0]["name"] if m["authors"] else "?"
        rows.append(dict(mol=mol, key=flat(mol), author=author, part="test" if zlib.crc32(author.encode()) % 100 < 45 else "dev", bands=bands if len(bands) >= 5 else None, spectrum=curve))
    d = pd.DataFrame(rows)
    d = d[(d.part == "dev") | ~d.key.isin(set(d.key[d.part == "dev"]))].drop_duplicates("key")
    D = Data()
    pool, h = pool_of(D)
    at = {k: i for i, k in enumerate(D.d.key)}
    fp = rdFingerprintGenerator.GetMorganGenerator(2, fpSize=1024)
    out = {}
    for part, e in d.groupby("part"):
        out[part] = dict(molecules=len(e), authors=int(e.author.nunique()))
        mols = list(e.mol)
        near = []
        for m, k in zip(e.mol, e.key):          # the most similar published isomer, for molecules that NMRexp or nmrshiftdb2 also hold
            same = [q for q in pool.get(h[at[k]], []) if D.d.key.iat[q] != k][:300] if k in at else []
            same = [Chem.MolFromSmiles(D.d.smiles.iat[q]) for q in same]
            near.append(same[int(np.argmax(DataStructs.BulkTanimotoSimilarity(fp.GetFingerprint(m), [fp.GetFingerprint(q) for q in same])))] if same else None)
        for what in ("spectrum", "bands"):
            use = [i for i, v in enumerate(e[what]) if v is not None]
            data = [e[what].iat[i] for i in use]
            R, r = dict(n=len(use), groups={}), [S.infrared(mols[i], v) for i, v in zip(use, data)]
            for name, smarts, *_ in S.BANDS:
                has = [mols[i].HasSubstructMatch(Chem.MolFromSmarts(smarts)) for i in use]
                seen = [next(g["seen"] for g in v["groups"] if g["group"] == name) for v, a in zip(r, has) if a and any(g["group"] == name for g in v["groups"])]
                bare, full = Chem.MolFromSmiles("C"), []
                for v, a in zip(data, has):         # the same rule asked of a structure without the group, whether or not the molecule has it
                    full.append((a, any(g["group"] == name for g in S.infrared(bare, v)["not_in_structure"])))
                R["groups"][name] = dict(have_it=int(sum(has)), seen=float(np.mean(seen)) if seen else None, shown_with=float(np.mean([s for a, s in full if a])) if any(has) else None, shown_without=float(np.mean([s for a, s in full if not a])))
            against = lambda v: any(g["against"] for g in v["groups"]) or bool(v["not_in_structure"])
            R["right_contradicted"] = float(np.mean([against(v) for v in r]))
            R["random_contradicted"] = float(np.mean([against(S.infrared(mols[(i + len(mols) // 2) % len(mols)], v)) for i, v in zip(use, data)]))
            iso = [against(S.infrared(near[i], v)) for i, v in zip(use, data) if near[i] is not None]
            R["isomers"], R["isomer_contradicted"] = len(iso), float(np.mean(iso)) if iso else None
            out[part][what] = R
    (ROOT / "results/structure_infrared.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def double():
    """The E/Z rule on test papers: published molecules with one CH=CH outside a ring. The rule was written from textbook couplings and not tuned."""
    import zlib
    from collections import Counter
    import pyarrow.parquet as pq
    from rdkit import Chem
    from agents.harvest import RAW
    d = pq.read_table(next((RAW / "nmrexp").glob("*_1004.parquet")), columns=["Filename", "SMILES", "NMR_type", "NMR_shift_text"], filters=[("NMR_type", "=", "1H NMR")]).to_pandas()
    d = d[d.Filename.map({f: zlib.crc32(f.encode()) % 1000 / 1000 < .03 for f in d.Filename.unique()}) & d.SMILES.str.contains("/", regex=False)]
    c = Counter()
    for s, t in zip(d.SMILES, d.NMR_shift_text):
        m = Chem.MolFromSmiles(s)
        kind = [str(b.GetStereo())[-1] for b in m.GetBonds() if str(b.GetStereo()) in ("STEREOE", "STEREOZ")] if m is not None else []
        ok = [b for b in m.GetBonds() if b.GetBondType() == Chem.BondType.DOUBLE and not b.IsInRing() and all(a.GetAtomicNum() == 6 and a.GetTotalNumHs() == 1 for a in (b.GetBeginAtom(), b.GetEndAtom()))] if m is not None else []
        if len(ok) == 1 and str(ok[0].GetStereo()) in ("STEREOE", "STEREOZ"):
            c[f"drawn {str(ok[0].GetStereo())[-1]}, coupling says {S.double_bond(m, S.couplings(t)) or 'nothing'}"] += 1
    (ROOT / "results/structure_double_bond.json").write_text(json.dumps(dict(sorted(c.items())), indent=1))
    print(json.dumps(dict(sorted(c.items())), indent=1))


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


def card():
    J = lambda n: json.loads((ROOT / f"results/{n}.json").read_text())
    r, shift, ms, ez, W = J("structure_test"), J("shifts"), J("structure_msms"), J("structure_double_bond"), J("structure_whole")
    I = J("structure_infrared")
    N1 = J("structure_natural")
    nc, nv = N1["cases"], N1["verdicts"]
    nr, ns = nv["right"], nv["most similar real isomer"]
    P = lambda v: f"{100 * v:.0f} %"
    N = {"13C": "13C", "1H": "1H", "13C+1H": "both"}
    names = ["random real isomer", "most similar real isomer", "ester turned round", "amide turned round", "moved to the next atom", "moved on the ring", "the other double-bond isomer", *OTHER]
    words = {"a group missing": "a group missing (another formula)", "a group too many": "a group too many (another formula)", "random real isomer": "a random real molecule of the same formula", "most similar real isomer": "the most similar real molecule of the same formula", "ester turned round": "ester turned round", "amide turned round": "amide turned round",
             "moved to the next atom": "a group moved to the next atom", "moved on the ring": "a group moved on an aromatic ring", "the other double-bond isomer": "the other E/Z isomer (shifts alone, without the coupling)"}
    B = r["by"]
    table = lambda head, rows: "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, v)) + " |" for v in rows])
    both = B["13C+1H"]
    right = table(["Answer for the right structure", *N.values()], [(w, *(P(B[k]["right"][a]) for k in N)) for a, w in (("consistent", "CONSISTENT"), ("not_settled", "CONSISTENT, NOT SETTLED"), ("cant_tell", "CAN'T TELL"), ("another_better", "ANOTHER FITS BETTER (wrong answer)"), ("doesnt_fit", "DOESN'T FIT (wrong answer)"))])
    wrong = table(["Wrong structure put forward", "Structures", "DOESN'T FIT, from 13C", "from 1H", "from both", "Right one fits better, both", "clearly (95 %), both", "wrong one clearly better, both"],
                  [(words[n], f"{both['wrong'][n]['n']:,}", *(P(B[k]["wrong"][n]["doesnt_fit"]) for k in N), *(P(both["wrong"][n][c]) for c in ("right_one_preferred", "clearly", "clearly_wrong_way"))) for n in names if n in both["wrong"]])
    tool = table(["Structure proposed", "Asked", "CONSISTENT", "NOT SETTLED", "CAN'T TELL", "ANOTHER FITS BETTER", "DOESN'T FIT", "Right one named as fitting better"],
                 [("**the right one**" if k == "right" else words[k].replace("(shifts alone, without the coupling)", "(without the coupling rule)"), f"{W[k]['n']:,}", *(f"{100 * W[k][v]:.1f} %" for v in ("CONSISTENT", "CONSISTENT, NOT SETTLED", "CAN'T TELL", "ANOTHER FITS BETTER", "DOESN'T FIT")), "" if k == "right" else P(W[k]["right_named_better"])) for k in ["right"] + names if k in W])
    sub = table(["Molecules", "Tested", "Right one kept (not called wrong)", "Similar real isomer called DOESN'T FIT", "Right one first among the isomers the tool makes"],
                [(n, f"{q['cases']:,}", P(1 - q["by"]["13C+1H"]["right"]["doesnt_fit"] - q["by"]["13C+1H"]["right"]["another_better"]), P(q["by"]["13C+1H"]["wrong"]["most similar real isomer"]["doesnt_fit"]) if "most similar real isomer" in q["by"]["13C+1H"]["wrong"] else "too few", P(q["by"]["13C+1H"]["right_ranked_first_among_made"])) for n, q in [("all", r)] + list(r["subsets"].items())])
    e = {k: ez.get(k, 0) for k in ez}
    ee, ze = e.get("drawn E, coupling says E", 0), e.get("drawn Z, coupling says E", 0)
    a, b = ms["most similar real isomer"], ms["random real isomer"]
    c, b1 = I["test"]["spectrum"], I["test"]["bands"]
    share = lambda v: "" if v is None else P(v)
    ir_table = table(["Group", "Molecules with it", "Seen when it is there, spectrum", "band list", "Claimed when it is not there, spectrum", "band list"],
                     [(g, v["have_it"], share(v["seen"]), share(b1["groups"][g]["seen"]), *("not claimed" if q["groups"][g]["shown_with"] == 0 == q["groups"][g]["shown_without"] else P(q["groups"][g]["shown_without"]) for q in (c, b1))) for g, v in c["groups"].items()])
    ir_text = f"""- **Infrared** is a clue and does not change the answer. It was tested on measured spectra of {I['test']['molecules']:,} compounds from {I['test']['authors']} chemists; the limits were set on {I['dev']['molecules']:,} other compounds from {I['dev']['authors']} other chemists. Most of both groups worked at one institute. A spectrum speaks against the right structure in {P(c['right_contradicted'])} of cases, against a random other molecule in {P(c['random_contradicted'])}, and against the most similar published isomer in only {P(c['isomer_contradicted'])} of {c['isomers']}. From a typed band list the figures are {P(b1['right_contradicted'])}, {P(b1['random_contradicted'])} and {P(b1['isomer_contradicted'])}. So it finds a missing or an unexpected group, and rarely tells isomers apart.

{ir_table}

The textbook ranges used before this test did badly: on the same spectra they spoke against 29 % of right structures, partly because they did not count a C=O inside an aromatic ring (coumarins, pyridones), and most asked only for any band at all in a wide range. The nitrile band was missed in more than half of the test compounds that have one, so its absence no longer counts against a structure. That was decided after seeing the test, and the three figures above were counted again with it; before it they were 17, 62 and 22 % for spectra. Groups with few compounds here (azide, alkyne, nitro) are uncertain."""
    text = f"""# Checking a proposed structure

For a chemist who made something and wants to know whether the spectra agree with the structure on paper. `python -m ident.structure SMILES --c13 ... --h1 ... --mz ...`, or `--proposed SMILES` in `ident.identify`. The compound does not have to be in any library.

**What it says.** CONSISTENT: it fits and none of the close isomers the tool makes fits nearly as well. CONSISTENT, NOT SETTLED: it fits, and here are the isomers that fit too. ANOTHER FITS BETTER. DOESN'T FIT. CAN'T TELL. Every measured signal is listed with the predicted one, and the answer ends with what to measure next. It never says "proven".

## Tested on papers it had not seen

{r['cases']:,} published molecules from {r['papers']:,} papers from 2010 to 2024, each with its 13C and 1H list as printed. None of these papers was used to teach or tune anything, and neither was any spectrum of these molecules from another source (compared without stereochemistry). Related compounds can still be in the training set.\n\nThis is the second round. The first, on 6,000 other molecules of the same papers, asked only about isomers. A check by hand then showed that it accepted benzoic acid for the spectra of its methyl ester, so structures with a group missing or too many were added, the limits were set again on the validation papers, and the numbers below come from molecules no earlier round had used. They were scored once.

**The finished tool, with both spectra.** It was asked about {W['right']['n']:,} of these molecules, first with the right structure and then with wrong ones, without being told the right one:

{tool}

Read the first row for false alarms and the others for misses. For the made isomers the test is easier than life in one way: the right structure is one step away from the wrong one, so it is among the isomers the tool tries. The rows of real isomers and of another formula don't have that help. An exact mass (`--mz`) settles another formula at once; it was left out here.

**What each spectrum adds**, for all {r['cases']:,} molecules:

{right}

{wrong}

"Right one fits better" compares the two directly, for the same spectra. A random pick would give 50 %. The tool makes {both['made_isomers_per_case']:.0f} isomers for an average molecule, and with both spectra the right structure comes first among all of them {P(both['right_ranked_first_among_made'])} of the time.

{sub}

"Looks like a natural product" is a likeness score above 1 (Ertl 2008), not a list of isolated compounds.

**Isolated natural products.** {nc['tested']} compounds from the Natural Products Magnetic Resonance Database (NP-MRD), none of them taught, solvent not given to the tool. The right structure was CONSISTENT for {P(nr['CONSISTENT'])}, NOT SETTLED for {P(nr['CONSISTENT, NOT SETTLED'])}, CAN'T TELL for {P(nr["CAN'T TELL"])} and never turned down. With so few compounds, the true rate of wrong refusals could still be about 4 %. The most similar real natural product of the same formula was called CONSISTENT in {round(ns['CONSISTENT'] * ns['n'])} of {ns['n']} cases, more often than among made compounds. In three of the five a methyl group sits on another nitrogen (relatives of theophylline), in one a double bond sits elsewhere in a long fatty chain. The tool does not make such isomers itself, so give them with `--instead`.

This is the second scoring of that set. In the first, on 171 compounds, 29 % of right structures were refused. The refused ones shared the same shifts across unrelated molecules: exactly 131.13 ppm stands in the tables of 101 of 456 compounds. We take those tables to be computed, though the download does not say so. Tables with many repeated values were then left out, by a rule that does not look at the tool's answers but was written after seeing them.

About 1 in 50 structures in the source is wrong, by its authors' own check, so some of the right structures called wrong may deserve it. The published structure is the authors' claim, not a certainty.

## Predicted shifts

A network of 1.1 million weights reads the bond graph. It learned from {shift['training_samples']:,} samples ({shift['training_molecules']:,} molecules). On {shift['test_molecules']:,} test molecules the typical (median) error is {shift['13C']['median_error']:.2f} ppm for 13C and {shift['1H']['median_error']:.3f} ppm for 1H, the mean error {shift['13C']['mean_error']:.2f} and {shift['1H']['mean_error']:.3f} ppm. NMRexp does not say which atom a signal belongs to, so signals were paired in order of shift. That makes these errors look somewhat smaller than an atom-by-atom comparison would.

## The other evidence

- **Mass.** An exact mass confirms the formula and nothing more: every isomer has the same one. A mass that is off overrules a good NMR fit.
- **E or Z.** The shifts alone often can't settle it. An H-H coupling of 14 to 18 Hz says E: of {ee + ze:,} test spectra with it, {ee:,} belong to molecules drawn as E. A coupling near 10 Hz is mentioned and not used. The rule was fixed before this count, the choice to use only its E half after it.
- **MS/MS** is a clue and does not change the answer. Pieces of the right structure explain more of the spectrum than pieces of the most similar isomer in {P(a['right_explains_more'])} of {a['n']} cases (equal in {P(a['equal'])}), and more than those of a random isomer in {P(b['right_explains_more'])}.
{ir_text}

## What it can't do

- Tell diastereomers or enantiomers apart. It reads no stereochemistry except E/Z.
- See a mixture. It names common solvents and impurities, and lists signals it can't explain.
- Judge structures with more than 90 heavy atoms, salts, or most metal complexes. Unusual ring systems and elements are predicted less well, and their error bars should be wider, but this was not tested on its own.
- Read raw spectra. It needs peak lists with the number of hydrogens for 1H.
- Rule out what nobody thought of. It compares with the isomers it makes and those given with `--instead`, not with every possible structure.

## Data and licences

NMRexp (Wang and Zhu, Zenodo 17296666, CC BY 4.0) and nmrshiftdb2 without its SDBS and computed spectra. Contains information from nmrshiftdb2 (www.nmrshiftdb.org), which is made available under the nmrshiftdb2 Database License; that licence asks that software relying on the data be open source, which this is. NP-MRD (np-mrd.org, CC BY-NC 4.0) was used only for the test of natural products, and the Chemotion infrared collection (Jung and others, 10.22000/OGoEQGlsZGElrgst, CC BY-SA 4.0) only to set and test the infrared limits; their data are not in the repository. The files in `data/structure/` are network weights, small tree models and limits. They hold no spectra, so this part of the tool works straight from the repository.
"""
    (ROOT / "reports/structure_card.md").write_text(text)


if __name__ == "__main__":
    if sys.argv[1] == "whole":
        whole(*sys.argv[2:3], *map(int, sys.argv[3:]))
    else:
        dict(setup=setup, test=test, msms=msms, double=double, isolated=isolated, infrared=infrared, card=card)[sys.argv[1]](*map(int, sys.argv[2:]))
