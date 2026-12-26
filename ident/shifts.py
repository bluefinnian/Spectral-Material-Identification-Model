"""Predicted 13C and 1H chemical shifts of a structure, with an error bar on each: what ident.structure compares a measured spectrum with.

python -m ident.shifts prepare        cache/shifts.npz + cache/shifts.parquet, from NMRexp and nmrshiftdb2 (python -m agents.fetch, agents.molecules)
python -m ident.shifts train          models/shifts.pt and results/shifts.json, about 1.5 hours on four cores

A small message-passing network reads the bond graph and gives each carbon a shift, each carbon or heteroatom that carries hydrogen a proton shift, and each value a scale. nmrshiftdb2 says
which atom a signal belongs to. NMRexp does not: there the predictions and the measured shifts of one molecule are both sorted and compared in order, which is the best pairing in one dimension.
A spectrum is used that way only when the number of signals fits the structure. The network sees no stereochemistry except E/Z, so it can't tell diastereomers apart.
Test papers, and every molecule in them, are kept out of training. The model file holds weights and no spectra.
"""
import ast, json, re, sys, zlib
import numpy as np, pandas as pd

from agents.harvest import RAW, ROOT

Z = {z: i + 1 for i, z in enumerate((1, 5, 6, 7, 8, 9, 14, 15, 16, 17, 34, 35, 50, 53))}      # everything else is 0
SOLVENT = {"CDCl3": 0, "DMSO-d6": 1, "CD3OD": 2}
MULT = ["s", "d", "t", "q", "dd", "m"]
SIZES, EDGES, MAX_ATOMS = (15, 7, 4, 5, 2, 6, 9), 24, 90       # element, neighbours, charge, hydrogens, aromatic, hybridisation, smallest ring


def graph(mol):
    """Atom codes, bonds both ways, bond codes, symmetry class of each atom."""
    from rdkit import Chem
    ri = mol.GetRingInfo()
    size = np.zeros(mol.GetNumAtoms(), int)
    for ring in sorted(ri.AtomRings(), key=len, reverse=True):
        size[list(ring)] = len(ring)
    A = np.array([(Z.get(a.GetAtomicNum(), 0), min(a.GetDegree(), 6), int(np.clip(a.GetFormalCharge(), -1, 2)) + 1, min(a.GetTotalNumHs(), 4), a.GetIsAromatic(),
                   {Chem.HybridizationType.SP: 1, Chem.HybridizationType.SP2: 2, Chem.HybridizationType.SP3: 3, Chem.HybridizationType.S: 4}.get(a.GetHybridization(), 5 if a.GetAtomicNum() > 1 else 0),
                   min(size[a.GetIdx()], 8)) for a in mol.GetAtoms()], np.uint8).reshape(-1, 7)
    e, c = [], []
    for b in mol.GetBonds():
        kind = {1.: 0, 2.: 1, 3.: 2, 1.5: 3}.get(b.GetBondTypeAsDouble(), 0)
        ez = {Chem.BondStereo.STEREOZ: 1, Chem.BondStereo.STEREOCIS: 1, Chem.BondStereo.STEREOE: 2, Chem.BondStereo.STEREOTRANS: 2}.get(b.GetStereo(), 0)
        i, j, k = b.GetBeginAtomIdx(), b.GetEndAtomIdx(), kind * 6 + b.IsInRing() * 3 + ez
        e += [(i, j), (j, i)]; c += [k, k]
    return A, np.array(e, np.int16).reshape(-1, 2), np.array(c, np.uint8), np.array(Chem.CanonicalRankAtoms(mol, breakTies=False, includeChirality=False), np.int16)


def flat(mol):
    from rdkit import Chem
    return Chem.MolToSmiles(mol, isomericSmiles=False)


def carbons(A, sym):
    """One atom per symmetry class of carbon."""
    c = np.flatnonzero(A[:, 0] == Z[6])
    return c[np.unique(sym[c], return_index=True)[1]]


def protons(A, exchangeable):
    """(atom, side) of every hydrogen. The two of a CH2 may differ, so they get side -1 and +1."""
    at = np.flatnonzero((A[:, 3] > 0) & ((A[:, 0] == Z[6]) | exchangeable))
    n = A[at, 3].astype(int)
    a = np.repeat(at, n)
    side = np.concatenate([[-1, 1] if k == 2 else [0] * k for k in n]) if len(n) else np.zeros(0)
    side[np.isin(a, np.flatnonzero(A[:, 0] != Z[6]))] = 0
    return a, side


def letter(m):
    m = re.sub(r"[^a-z]", "", str(m or "").lower().replace("br", ""))
    return MULT.index(m) if m in MULT else 5 if m else -1


def read_nmrexp(nucleus, text):
    """(shift, hydrogens, multiplicity) per signal, or None."""
    try:
        raw = ast.literal_eval(text)
        if nucleus == "1H":
            return [((a[3] + a[4]) / 2, int(re.match(r"\d+", a[2])[0]), letter(a[0])) for a in raw]
        return [(float(np.mean(a[0])), 1, -1) for a in raw]
    except (ValueError, SyntaxError, TypeError, IndexError):
        return None


def sample(job):
    """One molecule of one paper: graph and target slots. Slots are (kind 0 carbon / 1 hydrogen, atom, side, measured shift, multiplicity, 1 if the atom is known)."""
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    source, group, smiles, solvent, spectra, known = job
    mol = Chem.MolFromSmiles(smiles) if not known else Chem.MolFromMolBlock(smiles)
    if mol is None or not 3 <= mol.GetNumAtoms() <= MAX_ATOMS or (not known and "." in smiles):
        return None
    A, e, c, sym = graph(mol)
    slots, whole = [], {}
    for nuc, peaks in spectra.items():
        k = int(nuc == "1H")
        if not peaks:
            continue
        if known:
            for at, g in pd.DataFrame(peaks, columns=["x", "n", "m", "a"]).groupby("a"):
                if not 0 <= at < len(A) or (A[at, 0] != Z[6] if not k else A[at, 3] == 0):
                    continue
                x = np.sort(g.x.to_numpy())
                if k and A[at, 3] == 2 and A[at, 0] == Z[6]:
                    slots += [(k, at, -1, x[0], -1, 1), (k, at, 1, x[-1], -1, 1)]
                else:
                    slots.append((k, at, 0, x.mean(), -1, 1))
            continue
        p = np.array(peaks, float)
        whole[nuc] = p
        x = np.repeat(p[:, 0], p[:, 1].astype(int))
        if not k:
            at, side, m = carbons(A, sym), 0, np.full(len(x), -1)
            side = np.zeros(len(at))
        else:
            at, side = protons(A, False)
            if len(at) != len(x):
                at, side = protons(A, True)
            m = np.repeat(p[:, 2], p[:, 1].astype(int))
        if len(at) != len(x):
            continue
        o = np.argsort(x, kind="stable")
        slots += list(zip([k] * len(x), at, side, x[o], m[o], [0] * len(x)))
    if not slots and not whole:
        return None
    return source, group, Chem.MolToSmiles(mol), flat(mol), solvent, A, e, c, np.array(slots, np.float32).reshape(-1, 6), {n: v.tolist() for n, v in whole.items()}


def jobs(share):
    """Samples of both sources. Held-out papers come whole; of the rest a random `share` is taken."""
    import pyarrow.parquet as pq
    d = pq.read_table(next((RAW / "nmrexp").glob("*_1004.parquet")), columns=["Filename", "SMILES", "NMR_type", "NMR_solvent", "NMR_processed"]).to_pandas()
    d = d[d.NMR_type.isin(["1H NMR", "13C NMR"])]
    h = d.Filename.map({f: zlib.crc32(f.encode()) % 1000 / 1000 for f in d.Filename.unique()})
    d = d[h < .06 + share].drop_duplicates(["Filename", "SMILES", "NMR_type"])
    d["NMR_type"] = d.NMR_type.str[:-4]
    for (f, s), g in d.groupby(["Filename", "SMILES"], sort=False):
        yield "nmrexp", f, s, SOLVENT.get(g.NMR_solvent.iloc[0], 3), dict(zip(g.NMR_type, g.NMR_processed)), False
    ok = pd.read_parquet(ROOT / "corpus/molecules/nmr.parquet", columns=["accession", "source_id", "nucleus", "contributor", "solvent", "duplicate_of"])     # already without computed and SDBS spectra
    ok = ok[(ok.source_id == "nmrshiftdb2") & ok.nucleus.isin(["13C", "1H"])].set_index("accession")
    who, solv = ok.contributor.to_dict(), ok.solvent.fillna("").to_dict()
    with open(RAW / "nmrshiftdb2/nmrshiftdb2withsignals.sd", encoding="utf8", errors="replace") as fh:
        for block in fh.read().split("$$$$\n"):
            i = re.search(r"> <nmrshiftdb2 ID>\n(\d+)", block)
            if not i or "M  END" not in block:
                continue
            found = {}
            for nuc, j, v in re.findall(r"> <Spectrum (13C|1H) (\d+)>\n([^\n]*)", block):
                acc = f"nmrshiftdb2:{i[1]}:{nuc}:{j}"
                if acc in who and nuc not in found:
                    p = [q.split(";") for q in v.split("|") if q.strip()]
                    found[nuc] = [(float(q[0]), 1, -1, int(q[2])) for q in p if len(q) > 2 and q[2].isdigit()]
                    who_, s = who[acc], solv[acc]
            if found:
                s = 0 if "CDCl3" in s else 1 if "DMSO" in s or "imethyl" in s else 2 if "ethanol" in s else 3
                yield "nmrshiftdb2", who_, block[:block.index("M  END") + 7], s, found, True


def one(job):
    if job[0] == "nmrexp":
        job = job[:4] + ({n: read_nmrexp(n, t) for n, t in job[4].items()}, False)
    try:
        return sample(job)
    except Exception:       # a structure RDKit can't read
        return None


def prepare(share=.42):
    import multiprocessing as mp
    rows, parts = [], dict(A=[], e=[], c=[], s=[])
    with mp.Pool() as pool:
        for r in pool.imap(one, jobs(share), chunksize=500):
            if r is None:
                continue
            source, group, smiles, key, solvent, A, e, c, s, whole = r
            rows.append((source, group, smiles, key, solvent, len(A), len(e), len(s), json.dumps(whole.get("13C", [])), json.dumps(whole.get("1H", []))))
            for k, v in dict(A=A, e=e, c=c, s=s).items():
                parts[k].append(v)
            if len(rows) % 100000 == 0:
                print(len(rows), flush=True)
    d = pd.DataFrame(rows, columns=["source", "group", "smiles", "key", "solvent", "atoms", "bonds", "slots", "c13", "h1"])
    h = d.group.map({f: zlib.crc32(f.encode()) % 1000 / 1000 for f in d.group.unique()})
    d["part"] = np.where(d.source == "nmrshiftdb2", "train", np.where(h < .03, "test", np.where(h < .06, "validation", "train")))
    held = set(d.key[d.part != "train"])
    test = set(d.key[d.part == "test"])
    d.loc[(d.part == "train") & d.key.isin(held) | (d.part == "validation") & d.key.isin(test), "part"] = "left out"
    print(d.groupby(["source", "part"]).agg(samples=("key", "size"), molecules=("key", "nunique"), papers=("group", "nunique"), with_slots=("slots", lambda v: (v > 0).sum())))
    d.to_parquet(ROOT / "cache/shifts.parquet")
    np.savez(ROOT / "cache/shifts.npz", **{k: np.concatenate(v) for k, v in parts.items()})


# ---- network

def network(width=160, layers=5):
    import torch
    from torch import nn

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.atom = nn.ModuleList(nn.Embedding(n, width) for n in SIZES)
            self.bond = nn.ModuleList(nn.Embedding(EDGES, width) for _ in range(layers))
            self.solvent = nn.Embedding(4, width)
            self.msg = nn.ModuleList(nn.Linear(2 * width, width) for _ in range(layers))
            self.upd = nn.ModuleList(nn.Sequential(nn.Linear(2 * width, 2 * width), nn.SiLU(), nn.Linear(2 * width, width)) for _ in range(layers))
            self.norm = nn.ModuleList(nn.LayerNorm(width) for _ in range(layers))
            self.out = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, 2 * width), nn.SiLU(), nn.Linear(2 * width, 5 + len(MULT)))

        def forward(self, A, e, c, mol, solvent):
            """Per atom: carbon shift, log scale, proton shift, half gap of a CH2, log scale, multiplicity scores. Shifts in ppm."""
            h = sum(m(A[:, i]) for i, m in enumerate(self.atom)) + self.solvent(solvent)[mol]
            for b, m, u, n in zip(self.bond, self.msg, self.upd, self.norm):
                x = n(h)
                got = torch.zeros_like(h).index_add_(0, e[:, 1], torch.nn.functional.silu(m(torch.cat([x[e[:, 0]], x[e[:, 1]]], 1)) + b(c)))
                h = h + u(torch.cat([x, got], 1))
            o = self.out(h)
            return dict(c=80 + 50 * o[:, 0], cs=o[:, 1].clamp(-3, 3), h=4 + 2.5 * o[:, 2], gap=.3 * torch.nn.functional.softplus(o[:, 3]), hs=o[:, 4].clamp(-3, 3) - 2.5, mult=o[:, 5:])
    return Net()


class Data:
    def __init__(self):
        self.d = pd.read_parquet(ROOT / "cache/shifts.parquet")
        z = np.load(ROOT / "cache/shifts.npz")
        self.z = {k: z[k] for k in z}
        self.at = {k: np.r_[0, self.d[c].to_numpy().cumsum()] for k, c in dict(A="atoms", e="bonds", c="bonds", s="slots").items()}
        self.solvent = self.d.solvent.to_numpy()

    def batch(self, idx):
        import torch
        get = lambda k: [self.z[k][self.at[k][i]:self.at[k][i + 1]] for i in idx]
        A, e, c, s = get("A"), get("e"), get("c"), get("s")
        n = np.array([len(a) for a in A])
        off = np.r_[0, n.cumsum()[:-1]]
        mol = np.repeat(np.arange(len(idx)), n)
        S = np.concatenate(s).astype(np.float64)
        ms = np.repeat(np.arange(len(idx)), [len(v) for v in s])
        S[:, 1] += off[ms]
        t = torch.from_numpy
        return (t(np.concatenate(A).astype(np.int64)), t((np.concatenate(e) + np.repeat(off, [len(v) for v in e])[:, None]).astype(np.int64)), t(np.concatenate(c).astype(np.int64)), t(mol), t(self.solvent[idx].astype(np.int64))), S, ms


def compare(o, S, ms, k):
    """Predictions and measurements of nucleus k paired: by atom where the atom is known, in order of shift within a molecule where not."""
    import torch
    q = S[:, 0] == k
    S, ms = S[q], ms[q]
    at = torch.from_numpy(S[:, 1].astype(np.int64))
    p = o["c"][at] if k == 0 else o["h"][at] + o["gap"][at] * torch.from_numpy(S[:, 2].astype(np.float32))
    s = (o["cs"] if k == 0 else o["hs"])[at]
    known = S[:, 5] > 0
    group = np.where(known, S[:, 1] + 1e7, ms)
    v = p.detach().numpy().astype(np.float64)
    a, b = np.lexsort((v, group)), np.lexsort((S[:, 3], group))
    return p[torch.from_numpy(a)], s[torch.from_numpy(a)], torch.from_numpy(S[b, 3].astype(np.float32)), at[torch.from_numpy(a)], S[b, 4].astype(np.int64), known[a], ms[a]


def loss(o, S, ms):
    import torch
    total = 0
    for k, scale in ((0, 1.), (1, .05)):
        p, s, y, at, m, _, _ = compare(o, S, ms, k)
        if len(y):
            r = (p - y).abs()
            r = torch.where(r < 12 * scale * torch.exp(s.detach().clamp(min=0)) + 8 * scale, r, .2 * r + .8 * r.detach())     # a wrong label pulls less
            total = total + (r / torch.exp(s) + s).mean() + (r / scale / 10).mean() * .3
            q = torch.from_numpy(np.flatnonzero(m >= 0))
            if k and len(q):
                total = total + .15 * torch.nn.functional.cross_entropy(o["mult"][at[q]], torch.from_numpy(m[q]))
    return total


def score(net, D, idx):
    import torch
    out = []
    with torch.no_grad():
        for i in range(0, len(idx), 512):
            g, S, ms = D.batch(idx[i:i + 512])
            o = net(*g)
            for k in (0, 1):
                p, s, y, _, _, known, m = compare(o, S, ms, k)
                out.append(pd.DataFrame(dict(k=k, r=(p - y).abs().numpy(), s=np.exp(s.numpy()), known=known, mol=idx[i:i + 512][m])))
    return pd.concat(out)


def train(epochs=8, size=128, minutes=80, seed=0, resume=0):
    import time, torch
    torch.manual_seed(seed); torch.set_num_threads(4)
    D, rng = Data(), np.random.default_rng(seed)
    part, has = D.d.part.to_numpy(), D.d.slots.to_numpy() > 0
    tr, va, te = (np.flatnonzero((part == p) & has) for p in ("train", "validation", "test"))
    known = D.d.source.to_numpy()[tr] == "nmrshiftdb2"
    tr = np.r_[tr, tr[known], tr[known]]        # spectra with known atoms are few and worth more
    va = rng.permutation(va)[:4000]
    net = network()
    if resume:      # goes on from the weights a stopped run left, with a new schedule
        net.load_state_dict(torch.load(ROOT / "cache/shifts_last.pt", weights_only=True))
    steps, start = epochs * (len(tr) // size), time.time()
    opt = torch.optim.AdamW(net.parameters(), 1.5e-3, weight_decay=1e-4)
    print(len(tr), "samples a pass,", steps, "steps,", sum(p.numel() for p in net.parameters()), "weights", flush=True)
    step, order = 0, []
    while True:
        done = max(step / steps, (time.time() - start) / 60 / minutes)      # the step size falls to nothing at the step or time limit, whichever comes first
        if done >= 1:
            break
        for g in opt.param_groups:
            g["lr"] = 1.5e-3 * min(1, step / 500) * (.5 + .5 * np.cos(np.pi * done)) + 1e-6
        if len(order) < size:
            order = list(rng.permutation(tr))
        b, order = np.array(order[-size:]), order[:-size]
        x, S, ms = D.batch(b)
        l = loss(net(*x), S, ms)
        opt.zero_grad(); l.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(), 2.)
        opt.step()
        step += 1
        if step in (200, 1000) or step % 2500 == 0:
            q = score(net, D, va)
            print(step, f"{(time.time() - start) / 60:.1f} min", *(f"{n}: mean {q.r[q.k == k].mean():.3f} median {q.r[q.k == k].median():.3f}" for k, n in ((0, "13C"), (1, "1H"))), flush=True)
            torch.save(net.state_dict(), ROOT / "cache/shifts_last.pt")
    q, out = score(net, D, te), dict(steps=step, training_samples=int(len(np.unique(tr))), training_molecules=int(D.d.key[tr].nunique()), test_papers=int(D.d.group[te].nunique()), test_molecules=int(D.d.key[te].nunique()))
    for k, n in ((0, "13C"), (1, "1H")):
        r = q[q.k == k]
        out[n] = dict(signals=len(r), mean_error=float(r.r.mean()), median_error=float(r.r.median()), within_scale=float((r.r < r.s).mean()), p95=float(r.r.quantile(.95)))
    print(json.dumps(out, indent=1))
    (ROOT / "results/shifts.json").write_text(json.dumps(out, indent=1))
    torch.save(net.state_dict(), ROOT / "models/shifts.pt")


def export(path=None):
    """The weights as 16-bit numbers in data/structure/shifts.npz, small enough for the repository."""
    import torch
    w = torch.load(path or ROOT / "models/shifts.pt", weights_only=True)
    (ROOT / "data/structure").mkdir(exist_ok=True)
    np.savez_compressed(ROOT / "data/structure/shifts.npz", **{k: v.numpy().astype(np.float16) for k, v in w.items()})


if __name__ == "__main__":
    prepare() if sys.argv[1] == "prepare" else export(*sys.argv[2:]) if sys.argv[1] == "export" else train(**{k: int(v) for k, v in (a.split("=") for a in sys.argv[2:])})
