"""Does a proposed structure agree with the spectra that were measured? For a chemist who wants to check a product.

python -m ident.structure "COC(=O)c1ccccc1" --c13 "167.1, 132.9, 130.2, 129.6, 128.4, 52.1" --h1 "8.04 (d, 2H), 7.55 (t, 1H), 7.43 (t, 2H), 3.91 (s, 3H)" --mz 137.0597
    --instead SMILES     another structure it could be: a side product, the starting material, the other regioisomer (may be repeated)
    --solvent CDCl3 (default), DMSO-d6, CD3OD, other     --adduct [M+H]+ (default), [M+Na]+, [M-H]- ...     --msms peaks.txt     --ir peaks or a spectrum file

The compound need not be in any library: the measured shifts are compared with shifts predicted by ident.shifts, each with its own error bar. The tool also makes the close isomers of the
structure itself (a group moved to the next atom, an ester turned round, the other double-bond isomer) and says which of them the data don't rule out. That list is the main result: a good fit alone
does not single out one structure. It answers "consistent with", never "proven", and it can't see stereochemistry apart from E/Z.
"""
import argparse, json, re, sys
from pathlib import Path

import numpy as np
from numba import njit

from agents.harvest import ROOT

HERE = ROOT / "data/structure"          # shifts.npz (network weights), judge_*.txt (small tree models) and judge.json (limits); none holds a spectrum
GAP = {"13C": (4., 5.), "1H": (3., 4.)}         # cost of a predicted signal that was not measured, and of a measured one that was not predicted
UNIT = {"13C": 1., "1H": .05}
ELECTRON, PROTON = .000548580, 1.007276467
ADDUCTS = {"[M+H]+": (1, PROTON, 1), "[M+Na]+": (1, 22.98976928 - ELECTRON, 1), "[M+K]+": (1, 38.96370649 - ELECTRON, 1), "[M+NH4]+": (1, 18.0343741 - ELECTRON, 1), "[M]+": (1, -ELECTRON, 1), "[M-H]-": (1, -PROTON, -1),
           "[M+Cl]-": (1, 34.96885268 + ELECTRON, -1), "[M+HCOO]-": (1, 44.9976543 + ELECTRON, -1), "[M+2H]2+": (1, 2 * PROTON, 2), "[2M+H]+": (2, PROTON, 1), "[2M+Na]+": (2, 22.98976928 - ELECTRON, 1), "[M-H2O+H]+": (1, PROTON - 18.0105647, 1)}
# solvent and common impurity signals in CDCl3 and DMSO-d6, ppm, rounded from Fulmer et al., Organometallics 2010, 29, 2176 (10.1021/om100106e)
STRAY = {"CDCl3": {"1H": {"CHCl3": 7.26, "water": 1.56, "acetone": 2.17, "dichloromethane": 5.30, "ethyl acetate": (2.05, 4.12, 1.26), "diethyl ether": (3.48, 1.21), "grease or hexane": (.86, 1.26), "silicone grease": .07, "DMF": (8.02, 2.96, 2.88), "THF": (3.76, 1.85), "toluene": 2.36, "TMS": 0.},
                   "13C": {"CDCl3": 77.16, "acetone": (207.07, 30.92), "dichloromethane": 53.52, "ethyl acetate": (171.36, 60.49, 21.04, 14.19), "diethyl ether": (65.91, 15.20), "grease": 29.76, "silicone grease": 1.04, "DMF": (162.62, 36.50, 31.45), "THF": (67.97, 25.62), "TMS": 0.}},
         "DMSO-d6": {"1H": {"DMSO": 2.50, "water": 3.33, "acetone": 2.09, "dichloromethane": 5.76, "ethyl acetate": (1.99, 4.03, 1.17), "diethyl ether": (3.38, 1.09), "DMF": (7.95, 2.89, 2.73), "THF": (3.60, 1.76), "TMS": 0.},
                     "13C": {"DMSO": 39.52, "acetone": (206.31, 30.56), "dichloromethane": 54.84, "ethyl acetate": (170.31, 59.74, 20.68, 14.40), "DMF": (162.29, 35.73, 30.73), "THF": (67.03, 25.14), "TMS": 0.}},
         "CD3OD": {"1H": {"methanol": 3.31, "water": 4.87}, "13C": {"methanol": 49.00}}}


# ---- reading what the chemist types

def signals(text, nucleus):
    """[(shift, hydrogens or 0, multiplicity letter or ""), ...] from the way papers write a peak list, or from a file with one signal per line."""
    from .shifts import MULT, letter
    if len(text) < 250 and "\n" not in text and Path(text).is_file():
        text = Path(text).read_text(errors="replace")
    elif re.fullmatch(r"\s*[^\s,;()]*[A-Za-z]{2}[^\s,;()]*\.\w{2,4}\s*", text):
        raise ValueError(f"{text.strip()}: no such file")
    text = re.sub(r"[‐-―−]", "-", text)
    text = re.split(r"δ|\bppm\s*[:)]", text)[-1] if "δ" in text else re.sub(r"^.*?NMR\s*(\([^)]*\))?\s*:?", "", text, flags=re.S)
    if nucleus == "1H" and "(" not in text and re.search(r"\d\s*[,\t ]\s*\d+\s*H?\s*[,\t ]?\s*[a-z]*\s*$", text) and "\n" in text.strip():       # a table: shift, hydrogens, multiplicity
        out = []
        for line in text.strip().splitlines():
            m = re.match(r"\s*(-?\d+\.?\d*)[,\t ]+(\d+)\s*H?[,\t ]*([a-z]*)", line)
            if m:
                out.append((float(m[1]), int(m[2]), m[3]))
        return sorted(out)
    out = []
    for m in re.finditer(r"(?<![\w.])(-?\d+(?:\.\d+)?)(?:\s*-\s*(\d+(?:\.\d+)?))?\s*(\((?:[^()]|\([^()]*\))*\))?", text):
        inside = m[3] or ""
        n = re.search(r"(\d+)\s*H\b", inside)
        k = re.search(r"\(\s*(?:\d+\s*H\s*,\s*)?(?:br\.?\s*|app\.?\s*)?([a-z]{1,4})\b", inside)
        out.append(((float(m[1]) + float(m[2] or m[1])) / 2, int(n[1]) if n and nucleus == "1H" else 0, k[1] if k else ""))
    if not out:
        raise ValueError(f"no {nucleus} signals found in the text")
    return sorted(out)


def couplings(text):
    """[(shift, [J in Hz, ...]), ...] of a written 1H list."""
    out = []
    for m in re.finditer(r"(-?\d+\.\d+)(?:\s*-\s*(\d+\.\d+))?\s*\(((?:[^()]|\([^()]*\))*)\)", re.sub(r"[‐-―−]", "-", text)):
        j = re.search(r"\bJ\b[^=]*=\s*([\d.,\s;andHz&]+)", re.sub(r"\d+\s*H\b", "", m[3]))
        out.append(((float(m[1]) + float(m[2] or m[1])) / 2, [float(v) for v in re.findall(r"\d+\.?\d*", j[1])] if j else []))
    return out


def double_bond(mol, J):
    """E or Z from the H-H coupling across a CH=CH outside a ring: about 16 Hz against 10 Hz. None where the structure has no single such bond or the list doesn't show it."""
    from rdkit import Chem
    b = [b for b in mol.GetBonds() if b.GetBondType() == Chem.BondType.DOUBLE and not b.IsInRing() and all(a.GetAtomicNum() == 6 and a.GetTotalNumHs() == 1 for a in (b.GetBeginAtom(), b.GetEndAtom()))]
    if len(b) != 1 or not J:
        return None
    near = [j for x, js in J if 4.8 <= x <= 8.6 for j in js]
    return "E" if any(14 <= j <= 18.5 for j in near) else "Z" if any(9.6 <= j <= 13 for j in near) else None


def coded(sig):
    """Signals as an array: shift, hydrogens, multiplicity number."""
    from .shifts import letter
    return np.array([(x, n, letter(m)) for x, n, m in sig], float).reshape(-1, 3)


# ---- prediction

class Predictor:
    def __init__(self, path=None):
        import torch
        from .shifts import network
        z = np.load(path or HERE / "shifts.npz")
        self.net = network()
        self.net.load_state_dict({k: torch.from_numpy(z[k].astype(np.float32)) for k in z.files})
        self.net.eval()

    def __call__(self, mols, solvent=0):
        """For each structure: dict(13C=signals, 1H=signals); one row per distinct carbon or per hydrogen: shift, scale, atom, weight, exchangeable, log chance of each multiplicity."""
        import torch
        from .shifts import carbons, graph, protons
        out = []
        for start in range(0, len(mols), 256):
            G = [graph(m) for m in mols[start:start + 256]]
            off = np.r_[0, np.cumsum([len(g[0]) for g in G])]
            t = lambda v: torch.from_numpy(np.concatenate(v).astype(np.int64))
            with torch.no_grad():
                o = self.net(t([g[0] for g in G]), t([g[1] + b for g, b in zip(G, off)]), t([g[2] for g in G]), t([np.full(len(g[0]), i) for i, g in enumerate(G)]), torch.full((len(G),), solvent))
            o = {k: v.numpy() for k, v in o.items()}
            lp = o["mult"] - np.log(np.exp(o["mult"]).sum(1, keepdims=True))
            for (A, _, _, sym), b in zip(G, off):
                c = carbons(A, sym)
                C = np.c_[o["c"][b + c], np.exp(o["cs"][b + c]), c, np.ones(len(c)), np.zeros(len(c)), np.zeros((len(c), 6))]
                a, side = protons(A, True)
                _, k, n = np.unique(sym[a], return_inverse=True, return_counts=True) if len(a) else (0, np.zeros(0, int), np.zeros(1))
                H = np.c_[o["h"][b + a] + side * o["gap"][b + a], np.exp(o["hs"][b + a]), a, 1 / n[k], A[a, 0] != 3, lp[b + a]]
                out.append({"13C": C[np.argsort(C[:, 0])], "1H": H[np.argsort(H[:, 0])]})
        return out


@njit(cache=True)
def pair(mu, s, w, free, x, v, gp, gx, unit):
    """Cheapest pairing in order of shift. w, v: weights of predicted and measured signals; free: predicted signals that may be absent. Returns the partner of each predicted signal, or -1."""
    n, m = len(mu), len(x)
    D, B = np.zeros((n + 1, m + 1)), np.zeros((n + 1, m + 1), np.int8)
    for i in range(1, n + 1):
        D[i, 0] = D[i - 1, 0] + (0. if free[i - 1] else gp * w[i - 1]); B[i, 0] = 1
    for j in range(1, m + 1):
        D[0, j] = D[0, j - 1] + gx * v[j - 1]; B[0, j] = 2
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            a = D[i - 1, j - 1] + (abs(mu[i - 1] - x[j - 1]) / s[i - 1] + np.log(s[i - 1] / unit)) * .5 * (w[i - 1] + v[j - 1])
            b = D[i - 1, j] + (0. if free[i - 1] else gp * w[i - 1])
            c = D[i, j - 1] + gx * v[j - 1]
            D[i, j], B[i, j] = (a, 0) if a <= b and a <= c else (b, 1) if b <= c else (c, 2)
    p, i, j = np.full(n, -1), n, m
    while i or j:
        k = B[i, j]
        if k == 0:
            i -= 1; j -= 1; p[i] = j
        elif k == 1:
            i -= 1
        else:
            j -= 1
    return p


FEATURES = ["mean misfit", "largest misfit", "second misfit", "not measured", "not predicted", "expected scale", "multiplicity", "few signals", "hydrogens off"]


def fit(P, sig, nucleus):
    """Compare one predicted spectrum with measured signals (array: shift, hydrogens, multiplicity). Returns features, total cost and the pairing."""
    k, x = nucleus == "1H", sig[:, 0]
    if k:
        reps = np.maximum(sig[:, 1], 1).astype(int)
        own = np.repeat(np.arange(len(sig)), reps)
        x, v = x[own], 1 / reps[own]
    else:
        own, v = np.arange(len(sig)), np.ones(len(sig))
    o = np.argsort(x, kind="stable")        # papers list signals from high to low; the pairing needs them rising
    x, own, v = x[o], own[o], v[o]
    gp, gx = GAP[nucleus]
    p = pair(P[:, 0], P[:, 1], P[:, 3], P[:, 4] > 0, x, v, gp, gx, UNIT[nucleus])
    hit = p >= 0
    z = np.abs(P[hit, 0] - x[p[hit]]) / P[hit, 1]
    w = P[hit, 3]
    lost = float((P[~hit, 3] * (P[~hit, 4] == 0)).sum())
    extra = float(np.delete(v, p[hit]).sum())
    names = sig[own[p[hit]], 2].astype(int) if k else np.full(hit.sum(), -1)
    q = names >= 0
    lm = P[np.flatnonzero(hit)[q], 5 + names[q]] if q.any() else np.zeros(0)
    split = float((lm * w[q]).sum() / w[q].sum()) if q.any() else -1.
    total = max(P[P[:, 4] == 0, 3].sum(), 1.)
    scale = float((np.log(P[hit, 1] / UNIT[nucleus]) * w).sum() / max(w.sum(), 1e-9)) if hit.any() else 3.
    top = np.sort(z)[::-1] if not k else np.sort([z[P[hit, 2] == a].mean() for a in np.unique(P[hit, 2])])[::-1]
    top = np.r_[top, 0, 0]
    f = [float((z * w).sum() / max(w.sum(), 1e-9)), np.log1p(top[0]), np.log1p(top[1]), lost / total ** .5, extra / total ** .5, scale, split, 1 / total, 0.]
    if k:       # hydrogens measured beyond all the structure has, or short of those on carbon
        n, there = float(np.maximum(sig[:, 1], 1).sum()), P[:, 4] == 0
        f[-1] = max(n - len(P), there.sum() - n, 0.) / max(there.sum(), 1) ** .5
    cost = float((z * w).sum() + (np.log(P[hit, 1] / UNIT[nucleus]) * w).sum() + gp * lost + gx * extra)
    return dict(features=f, cost=cost, split=float((lm * w[q]).sum()) if q.any() else 0., pairs=[(int(i), int(own[p[i]])) if p[i] >= 0 else (int(i), -1) for i in range(len(P))], extra=sorted(set(own[np.setdiff1d(np.arange(len(x)), p[hit])].tolist())))


# ---- the isomers it could be instead

def alternatives(mol, limit=60):
    """Close isomers: one group moved to a neighbouring atom of the ring or chain, an ester or amide turned round, the other E/Z isomer. {SMILES: what was changed}"""
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    from .shifts import flat
    me, out = Chem.MolToSmiles(mol), {}
    base = Chem.MolFromSmiles(me)
    plain = flat(base)

    def add(m, why, stereo=False):
        try:
            if not stereo:      # sanitising would put the old isomer back
                Chem.SanitizeMol(m)
            s = Chem.MolToSmiles(m)
            m = Chem.MolFromSmiles(s)
            if m is not None and "." not in s and (s != me if stereo else flat(m) != plain):
                out.setdefault(s if stereo else Chem.MolToSmiles(m), why)
        except Exception:
            pass
    ring = base.GetRingInfo().AtomRings()
    for b in base.GetBonds():
        if b.IsInRing() or b.GetBondType() != Chem.BondType.SINGLE:
            continue
        for a, x in ((b.GetBeginAtom(), b.GetEndAtom()), (b.GetEndAtom(), b.GetBeginAtom())):
            if a.GetAtomicNum() != 6 or a.GetTotalNumHs() > 2:
                continue
            if a.GetIsAromatic():
                to, why = {j for r in ring if a.GetIdx() in r for j in r}, "moved on the ring"
            elif a.GetHybridization() == Chem.HybridizationType.SP3:
                to, why = {n.GetIdx() for n in a.GetNeighbors() if n.GetIdx() != x.GetIdx() and n.GetHybridization() == Chem.HybridizationType.SP3}, "moved to the next atom"
            else:
                continue
            for j in to - {a.GetIdx()}:
                t = base.GetAtomWithIdx(j)
                if t.GetTotalNumHs() < 1 or t.GetAtomicNum() != 6:
                    continue
                m = Chem.RWMol(base)
                m.RemoveBond(a.GetIdx(), x.GetIdx()); m.AddBond(j, x.GetIdx(), Chem.BondType.SINGLE)
                for i in (a.GetIdx(), j, x.GetIdx()):
                    q = m.GetAtomWithIdx(i); q.SetNoImplicit(False); q.SetNumExplicitHs(0); q.SetChiralTag(Chem.ChiralType.CHI_UNSPECIFIED)
                group = Chem.MolFromSmiles(me)
                add(m, f"{_group(group, a.GetIdx(), x.GetIdx())} {why}")
    for smarts, why in (("[#6:1][CX3:2](=[O:3])[O;H0;X2:4][#6:5]>>[#6:1][O:4][C:2](=[O:3])[#6:5]", "ester turned round"), ("[#6:1][CX3:2](=[O:3])[N;X3;H1:4][#6:5]>>[#6:1][N:4][C:2](=[O:3])[#6:5]", "amide turned round")):
        from rdkit.Chem import AllChem
        try:
            for r in AllChem.ReactionFromSmarts(smarts).RunReactants((base,)):
                add(r[0], why)
        except Exception:
            pass
    for b in base.GetBonds():
        if b.GetStereo() in (Chem.BondStereo.STEREOE, Chem.BondStereo.STEREOZ):
            m = Chem.RWMol(base)
            q = m.GetBondWithIdx(b.GetIdx())
            q.SetStereo(Chem.BondStereo.STEREOCIS if b.GetStereo() == Chem.BondStereo.STEREOE else Chem.BondStereo.STEREOTRANS)
            add(m, "the other double-bond isomer", stereo=True)
    return dict(list(out.items())[:limit])


def _group(mol, a, x):
    """Formula of what hangs on atom x, seen from atom a."""
    from collections import Counter
    seen, todo = {a}, [x]
    while todo:
        i = todo.pop()
        if i in seen:
            continue
        seen.add(i)
        todo += [n.GetIdx() for n in mol.GetAtomWithIdx(i).GetNeighbors()]
    c = Counter()
    for i in seen - {a}:
        q = mol.GetAtomWithIdx(i)
        c[q.GetSymbol()] += 1; c["H"] += q.GetTotalNumHs()
    return "".join(e + (str(c[e]) if c[e] > 1 else "") for e in ["C", "H"] + sorted(set(c) - {"C", "H"}) if c[e])


# ---- mass and infrared

def adduct_mass(mol, adduct):
    from rdkit.Chem.Descriptors import ExactMolWt
    from rdkit import Chem
    charge = Chem.GetFormalCharge(mol)
    if charge:
        return ExactMolWt(mol) / abs(charge)      # an ion already; RDKit has taken its electrons into account
    n, d, z = ADDUCTS[adduct]
    return (n * ExactMolWt(mol) + d) / abs(z)


def fragments(mol, depth=2, most=4000):
    """{formula mass of a connected piece: bonds cut to get it}, up to `depth` cuts, where opening a ring counts as one cut of two bonds."""
    from rdkit.Chem import GetPeriodicTable
    T = GetPeriodicTable()
    n = mol.GetNumAtoms()
    m = [T.GetMostCommonIsotopeMass(a.GetAtomicNum()) + a.GetTotalNumHs() * 1.00782503 for a in mol.GetAtoms()]
    bonds = [(b.GetBeginAtomIdx(), b.GetEndAtomIdx(), b.GetBondTypeAsDouble(), b.IsInRing()) for b in mol.GetBonds()]
    adj = [[] for _ in range(n)]
    for k, (i, j, _, _) in enumerate(bonds):
        adj[i].append((j, k)); adj[j].append((i, k))
    ringsof = [set(r) for r in mol.GetRingInfo().BondRings()]

    def part(start, inside, cut):
        seen, todo = 1 << start, [start]
        while todo:
            for j, k in adj[todo.pop()]:
                if inside >> j & 1 and k not in cut and not seen >> j & 1:
                    seen |= 1 << j; todo.append(j)
        return seen
    best = {(1 << n) - 1: 0.}
    front = list(best)
    for _ in range(depth):
        new = {}
        for f in front:
            here = [k for k, (i, j, _, _) in enumerate(bonds) if f >> i & 1 and f >> j & 1]
            cuts = [(k,) for k in here if not bonds[k][3]] + [(a, b) for r in ringsof for a in r for b in r if a < b and a in here and b in here]
            for c in cuts:
                for end in bonds[c[0]][:2]:
                    p = part(end, f, c)
                    if p != f and p.bit_count() > 1:
                        cost = best[f] + sum(bonds[k][2] for k in c) * (.7 if len(c) > 1 else 1)
                        if cost < min(best.get(p, 99), new.get(p, 99)):
                            new[p] = cost
            if len(best) + len(new) > most:
                break
        best.update(new); front = list(new)
    out = {}
    for f, c in best.items():
        w = round(sum(m[i] for i in range(n) if f >> i & 1), 5)
        out[w] = min(c, out.get(w, 99))
    return out


def explain(mol, mz, y, positive=True, ppm=10., rough=False):
    """Share of the MS/MS signal that pieces of the structure explain, a piece counting less the more bonds it needs cut; and the unexplained strong peaks."""
    F = fragments(mol)
    w, c = np.array(list(F)), np.array(list(F.values()))
    sign = 1 if positive else -1
    ions = np.concatenate([w + h * 1.00782503 - sign * ELECTRON for h in range(-3, 3)])
    cost = np.concatenate([c + .4 * abs(h - sign) for h in range(-3, 3)])
    y = np.asarray(y, float) / np.sum(y)
    plain, weighted, left = 0., 0., []
    for a, b in zip(mz, y):
        near = cost[np.abs(ions - a) <= (.3 if rough else max(.003, a * ppm * 1e-6))]
        if len(near):
            plain += b; weighted += b * np.exp(-.25 * near.min())
        elif b >= .05:
            left.append(round(float(a), 4))
    return dict(explained=float(plain), score=float(weighted), left=left)


# What an infrared spectrum can settle, set on half the authors of an open collection (ident/structure_test.py infrared). Window in cm-1 and limits for a spectrum: the band's height over the edges of its window, as a share of
# the strongest band below 1850. Under "missing" the group is not seen; over "shown" it is there, also if the structure lacks it (None: other groups absorb there too). Then the window for a written band list, and
# what shows the group in one: any band, a strong one, or nothing.
BANDS = [("C=O", "[#6X3]=[OX1]", (1620, 1810), .35, .68, (1620, 1810), "strong"), ("C=O next to O (ester, acid, lactone, carbamate)", "[#6X3](=[OX1])[#8]", (1700, 1800), .075, .84, (1680, 1800), None),
         ("nitrile", "[CX2]#[NX1]", (2210, 2250), .021, .037, (2200, 2260), "any"), ("azide", "[NX2]=[N+]=[N-]", (2085, 2140), .03, .065, (2075, 2160), "any"), ("terminal alkyne C-H", "[CX2H1]#[CX2]", (3250, 3310), .02, .25, (3230, 3330), None),
         ("nitro", "[NX3+](=O)[O-]", (1500, 1540), .25, None, (1490, 1570), None), ("O-H or N-H", "[OX2,#7;!H0]", (3200, 3400), .01, .23, (3150, 3600), None)]


WEAK = {"nitrile": ("spectrum", "band list"), "O-H or N-H": ("band list",)}       # its absence says nothing: many nitriles hardly absorb, and chemists often leave the broad O-H or N-H band out of the list


def trace(x, y, transmittance=None):
    """A measured spectrum as absorbance on an even grid, baseline removed, the strongest band below 1850 cm-1 at 1. nan outside the measured range."""
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    x, y = np.asarray(x, float), np.asarray(y, float)
    o = np.argsort(x); x, y = x[o], y[o]
    if x[0] > 1000 or x[-1] < 1900:
        raise ValueError("the infrared spectrum has to cover at least 1000 to 1900 cm-1")
    if transmittance is None:
        transmittance = np.median(y) > (y.min() + y.max()) / 2        # bands point down
    if transmittance:
        y = -np.log10(np.clip(y / (100 if y.max() > 5 else 1), 1e-3, None))
    g = np.arange(max(600., 4 * np.ceil(x[0] / 4)), min(3800., x[-1]) + 1, 4.)
    y = np.interp(g, x, uniform_filter1d(y, 3))
    y = np.clip(y - uniform_filter1d(minimum_filter1d(y, 121), 121), 0, None)
    return g, y / max(np.percentile(y[g < 1850], 99.8), 1e-6)


def infrared(mol, ir):
    """Groups of the structure that the spectrum shows or lacks, and groups it shows that the structure doesn't have. ir: (grid, heights) from trace(), or a list of (position, strength letter or "")."""
    from rdkit import Chem
    rows, extra, curve = [], [], isinstance(ir, tuple)
    ir = ir if curve else [v if isinstance(v, tuple) else (v, "") for v in ir]
    for name, smarts, window, low, high, wide, sign in BANDS:
        has = mol.HasSubstructMatch(Chem.MolFromSmarts(smarts))
        if curve:
            g, y = ir
            k = (g >= window[0]) & (g <= window[1])
            if g[0] > window[0] or g[-1] < window[1]:
                continue
            h = y[k] - min(y[k][0], y[k][-1])
            at, seen, shown = float(g[k][h.argmax()]), h.max() >= low, high is not None and h.max() > high
            what = dict(at=at, height=round(float(h.max()), 3))
        else:
            hit = [(x, s) for x, s in ir if wide[0] <= x <= wide[1]]
            seen, shown = bool(hit), sign == "any" and bool(hit) or sign == "strong" and any(re.match("v?s", s) for _, s in hit)
            what = dict(at=[x for x, _ in hit])
        if has:
            rows.append(dict(group=name, range=list(window if curve else wide), seen=bool(seen), against=not seen and ("spectrum" if curve else "band list") not in WEAK.get(name, ()), **what))
        elif shown:
            extra.append(dict(group=name, range=list(window if curve else wide), **what))
    return dict(kind="spectrum" if curve else "band list", groups=rows, not_in_structure=extra)


def read_ir(text):
    """What infrared() takes, from a typed band list ("1709 (s), 2972 (w)"), a file of wavenumber and absorbance or transmittance, or a JCAMP-DX file in plain numbers."""
    if len(text) < 250 and "\n" not in text and Path(text).is_file():
        text = Path(text).read_text(errors="replace")
    elif re.fullmatch(r"\s*\S*[A-Za-z_/\\]\S*\.\w{2,4}\s*", text):
        raise ValueError(f"{text.strip()}: no such file")
    if "##XYDATA" in text:
        head = {k.strip(): v.strip() for k, v in re.findall(r"^##([^=\n]+)=(.*)$", text, re.M)}
        y = []
        for line in text.split("##XYDATA", 1)[1].split("\n")[1:]:
            if line.startswith(("##", "$$")):
                break
            if re.search("[A-Z%@]", line):
                raise ValueError("this JCAMP-DX file is compressed; export it as plain numbers or as a two-column text file")
            y += [float(v) for v in re.findall(r"[+-]?\d+\.?\d*", line)[1:]]
        if len(y) < 150:
            raise ValueError("no infrared spectrum found in the JCAMP-DX file")
        return trace(np.linspace(float(head["FIRSTX"]), float(head["LASTX"]), len(y)), np.array(y) * float(head.get("YFACTOR", 1)), True if "TRANS" in head.get("YUNITS", "").upper() else False if "ABS" in head.get("YUNITS", "").upper() else None)
    from .molecules import read_peaks
    if text.count("\n") >= 150:
        return trace(*read_peaks(text))
    out = [(float(a), b or "") for a, b in re.findall(r"(?<![\d.])(\d{3,4}(?:\.\d+)?)(?![\d.])(?:\s*\(((?:v?[wms]|br)[^)]*)\))?", text) if 380 <= float(a) <= 4000]
    if not out:
        raise ValueError("no infrared bands between 380 and 4000 cm-1 found in the text")
    return out


# ---- the answer

def squash(v):
    """One wrong signal must not decide a comparison: differences beyond about ten units count less and less."""
    v = np.asarray(v, float)
    return np.sign(v) * 10 * np.log1p(np.abs(v) / 10)


def sigmoid(v):
    return 1 / (1 + np.exp(-np.clip(v, -30, 30)))


def judge_file(key):
    return HERE / f"judge_{key.replace('+', '_')}.txt"


class Checker:
    def __init__(self, weights=None, judge=None):
        self.predict = Predictor(weights)
        self.j = judge or json.loads((HERE / "judge.json").read_text())
        self.trees = {}

    def stray(self, sig, extra, nucleus, solvent):
        """Unpaired signals that sit where solvent or a common impurity does: {index: name}"""
        t, tol = STRAY.get(solvent, {}).get(nucleus, {}), .3 if nucleus == "13C" else .03
        return {i: n for i in extra for n, v in t.items() for u in np.atleast_1d(v) if abs(sig[i, 0] - u) <= (.12 if n == "water" else tol)}

    def compare(self, mols, data, solvent):
        """Fit of every structure to every nucleus given. The same solvent and impurity signals are set aside for all."""
        from .shifts import SOLVENT
        P = self.predict(mols, SOLVENT.get(solvent, 3))
        keep, named = {}, {}
        for n, sig in data.items():
            named[n] = self.stray(sig, fit(P[0][n], sig, n)["extra"], n, solvent) if len(P[0][n]) else {}
            keep[n] = np.delete(sig, list(named[n]), axis=0) if len(named[n]) < len(sig) else sig
        return P, keep, named, [{n: fit(p[n], s, n) if len(p[n]) else None for n, s in keep.items()} for p in P]

    def judge(self, fits):
        """Chance that a structure with this fit is right, on the test bench's one right to one wrong; None if there is nothing to go on."""
        key = "+".join(n for n in ("13C", "1H") if fits.get(n))
        if not key:
            return None, key
        f = np.concatenate([fits[n]["features"] for n in key.split("+")])
        return float(self.fit_chance(key, f[None])[0]), key

    def fit_chance(self, key, X):
        if key not in self.trees:
            import lightgbm as lgb
            self.trees[key] = lgb.Booster(model_file=str(judge_file(key)))
        return self.trees[key].predict(X)

    def against(self, a, b, key):
        """Chance that structure a and not b made the spectra, when it is one of the two."""
        m, v = self.j["rival"][key], []
        for n in key.split("+"):
            v += [b[n]["cost"] - a[n]["cost"], a[n]["split"] - b[n]["split"]]
        return float(sigmoid(squash(v) @ np.array(m["w"])))

    def __call__(self, smiles, data, solvent="CDCl3", instead=(), rivals=True, J=None):
        """data: {"13C": signals, "1H": signals} as arrays from coded(). J: couplings() of the 1H list."""
        from rdkit import Chem
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            raise ValueError(f"{smiles}: not a structure RDKit can read")
        from .shifts import MAX_ATOMS
        if mol.GetNumAtoms() > MAX_ATOMS or "." in smiles:
            raise ValueError(f"one molecule of at most {MAX_ATOMS} heavy atoms, please")
        why = {}
        for s in instead:
            m = Chem.MolFromSmiles(s)
            if m is None:
                raise ValueError(f"{s}: not a structure RDKit can read")
            why[Chem.MolToSmiles(m)] = "given by you"
        for s, w in (alternatives(mol) if rivals else {}).items():
            why.setdefault(s, w)
        why.pop(Chem.MolToSmiles(mol), None)
        other = list(why)
        P, keep, named, F = self.compare([mol] + [Chem.MolFromSmiles(s) for s in other], data, solvent)
        p, key = self.judge(F[0])
        out = dict(structure=Chem.MolToSmiles(mol), used=key.split("+") if key else [], chance=p, set_aside={n: {f"{data[n][i, 0]:.2f}": w for i, w in v.items()} for n, v in named.items() if v}, rivals_tried=len(other))
        out["signals"] = {n: self.table(mol, P[0][n], keep[n], f) for n, f in F[0].items() if f}
        riv = sorted((dict(structure=s, change=why[s], proposed_over_it=self.against(F[0], f, key)) for s, f in zip(other, F[1:]) if key and all(f.get(n) for n in key.split("+"))), key=lambda r: r["proposed_over_it"])
        seen, now = double_bond(mol, J), [str(b.GetStereo())[-1] for b in mol.GetBonds() if str(b.GetStereo()) in ("STEREOE", "STEREOZ")]
        if seen == "E" and len(now) == 1:       # a coupling near 16 Hz is an E double bond. One near 10 Hz has other causes too, so it is only mentioned
            for r in riv:
                if r["change"] == "the other double-bond isomer":
                    r["proposed_over_it"], r["change"] = (.99, r["change"]) if now[0] == "E" else (.01, "the other double-bond isomer; the coupling of 14 to 18 Hz says E")
        if seen and len(now) == 1:
            out["double_bond"] = dict(coupling_says=seen, proposed=now[0])
        riv.sort(key=lambda r: r["proposed_over_it"])
        lim = self.j["limits"]
        better = 1 - lim[key]["better"] if key else 0
        out["fit_better"] = [r for r in riv if r["proposed_over_it"] <= better]
        out["not_ruled_out"] = [r for r in riv if better < r["proposed_over_it"] < lim["rival"]]
        out["ruled_out"] = sum(r["proposed_over_it"] >= lim["rival"] for r in riv)
        if p is None:
            out["verdict"], out["reason"] = "CAN'T TELL", "no NMR signals to compare"
        elif p < lim[key]["wrong"]:
            out["verdict"], out["reason"] = "DOESN'T FIT", "the spectra differ from this structure more than those of nearly all right structures did"
        elif out["fit_better"]:
            out["verdict"], out["reason"] = "ANOTHER FITS BETTER", f"{out['fit_better'][0]['structure']} ({out['fit_better'][0]['change']}) agrees with the spectra clearly better"
        elif p < lim[key]["fits"]:
            out["verdict"], out["reason"] = "CAN'T TELL", "the fit is neither good nor bad enough"
        elif out["not_ruled_out"]:
            out["verdict"], out["reason"] = "CONSISTENT, NOT SETTLED", f"it fits, but so do {len(out['not_ruled_out'])} close isomers"
        else:
            out["verdict"], out["reason"] = "CONSISTENT", "it fits, and none of the isomers tried fits nearly as well" if other else "it fits; no isomers were tried"
        out["next"] = self.advise(mol, out, P[0], key)
        return out

    def table(self, mol, P, sig, f):
        """One row per measured signal: what the structure predicts for it; then what is predicted and missing."""
        rows, used = [], {}
        for i, j in f["pairs"]:
            used.setdefault(j, []).append(i)
        for j, (x, n, _) in enumerate(sig):
            i = used.get(j, [])
            if not i:
                rows.append(dict(measured=float(x), predicted=None, atoms=[], says="not explained by the structure"))
                continue
            mu, s = float(P[i, 0].mean()), float(P[i, 1].mean())
            z = abs(x - mu) / s
            rows.append(dict(measured=float(x), hydrogens=int(n), predicted=mu, error_bar=s * 2.3, atoms=sorted({int(P[k, 2]) for k in i}), says="fits" if z <= 2.3 else "loose" if z <= 4 else "far off"))      # 2.3 scales hold 90 % of a Laplace distribution
        for a in sorted({int(P[i, 2]) for i in used.get(-1, []) if not P[i, 4]}):
            i = [k for k in used[-1] if P[k, 2] == a]
            rows.append(dict(measured=None, predicted=float(P[i, 0].mean()), error_bar=float(P[i, 1].mean()) * 2.3, atoms=[a], says="expected and not measured"))
        return rows

    def advise(self, mol, r, P, key):
        have, out = set(r["used"]), []
        if "13C" not in have:
            out.append("13C NMR: alone it catches more wrong structures than 1H does")
        elif "1H" not in have:
            out.append("1H NMR with integration: together with 13C it rules out more isomers")
        kinds = " ".join(v["change"] for v in r["not_ruled_out"] + r["fit_better"])
        if "ring" in kinds:
            out.append("HMBC or NOESY: they show which ring position a group is on; the pattern of 1H couplings in the aromatic region helps too")
        if "next atom" in kinds or "turned round" in kinds:
            out.append("HMBC: it shows which carbon a group is bonded to")
        if "double-bond" in kinds:
            out.append("NOESY, or the H-H coupling across the double bond (about 16 Hz for E, 10 Hz for Z)")
        from rdkit import Chem
        if len(Chem.FindMolChiralCenters(mol, includeUnassigned=True, useLegacyImplementation=False)) > 1:
            out.append("this check can't tell diastereomers apart: use NOESY, coupling constants or a crystal structure")
        return out


def mass_check(mol, mz, adduct, ppm=10.):
    want = adduct_mass(mol, adduct)
    err = (mz - want) / want * 1e6
    digits = len(str(mz).split(".")[-1]) if "." in str(mz) else 0
    ok = abs(err) <= ppm if digits >= 3 else abs(mz - want) <= .6
    other = [a for a in ADDUCTS if a != adduct and abs(mz - adduct_mass(mol, a)) / mz * 1e6 <= ppm] if not ok else []
    return dict(measured=mz, expected=round(want, 4), adduct=adduct, error_ppm=round(err, 1), ok=bool(ok), fits_as=other, exact=digits >= 3)


def check(smiles, c13=None, h1=None, mz=None, adduct="[M+H]+", msms=None, ir=None, solvent="CDCl3", instead=(), checker=None):
    """Everything given, checked against one structure."""
    from rdkit import Chem
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"{smiles}: not a structure RDKit can read")
    data = {n: coded(signals(t, n)) if isinstance(t, str) else t for n, t in (("13C", c13), ("1H", h1)) if t is not None}
    out = {}
    if "1H" in data and (data["1H"][:, 1] == 0).any():
        raise ValueError("every 1H signal needs its number of hydrogens, for example 3.91 (s, 3H)")
    if data:
        out = (checker or Checker())(smiles, data, solvent, instead, J=couplings(h1) if isinstance(h1, str) else None)
    if mz:
        out["mass"] = mass_check(mol, mz, adduct)
    if msms is not None:
        from .molecules import clean_ms, read_peaks
        x, y = clean_ms(*(read_peaks(msms) if isinstance(msms, str) else msms))
        rough = np.abs(x * 100 - np.round(x * 100)).max() < 1e-6
        want = adduct_mass(mol, adduct)
        k = x < want - 1.5          # the ion itself says nothing about the structure
        out["msms"] = explain(mol, x[k], y[k], ADDUCTS[adduct][2] > 0, rough=rough) if k.any() else dict(explained=None, score=None, left=[])
    if ir is not None:
        out["infrared"] = infrared(mol, read_ir(ir) if isinstance(ir, str) else ir)
    m = out.get("mass")
    if m and not m["ok"]:
        out["verdict"], out["reason"] = "DOESN'T FIT", f"the mass is off by {m['error_ppm']:.0f} ppm for {adduct}" + (f"; it would fit {', '.join(m['fits_as'])}" if m["fits_as"] else "")
    elif "verdict" not in out:
        out["verdict"], out["reason"], out["next"] = "CAN'T TELL", "a mass or infrared bands agree with many structures; the check needs NMR", ["13C and 1H NMR"]
    return out


def show(r):
    from rdkit import Chem
    L = [f"{r['verdict']}: {r['reason']}."]
    if r.get("mass"):
        m = r["mass"]
        L.append(f"Mass: {m['measured']} measured, {m['expected']} expected for {m['adduct']}, {m['error_ppm']:+.1f} ppm. " + (("Agrees with the formula, which every isomer shares." if m["exact"] else "Agrees to the nearest unit only.") if m["ok"] else "Does not agree."))
    mol = Chem.MolFromSmiles(r["structure"]) if "structure" in r else None
    for n, rows in r.get("signals", {}).items():
        L += ["", f"{n}: measured, predicted (90 % error bar), atoms of {r['structure']} counted from 0"]
        for q in sorted(rows, key=lambda q: -(q["measured"] if q["measured"] is not None else q["predicted"])):
            d = 1 if n == "13C" else 2
            at = " ".join(mol.GetAtomWithIdx(a).GetSymbol() + str(a) for a in q["atoms"])
            L.append(f"  {format(q['measured'], f'.{d}f') if q['measured'] is not None else '-':>7}  " + (f"{q['predicted']:7.{d}f} ± {q['error_bar']:.{d}f}" if q["predicted"] is not None else " " * 14) + f"  {at:<14} {q['says']}")
        for x, w in r["set_aside"].get(n, {}).items():
            L.append(f"  {x:>7}  set aside: {w}")
    if r.get("rivals_tried"):
        L += ["", f"Isomers tried: {r['rivals_tried']}. Ruled out: {r['ruled_out']}. Fit better: {len(r['fit_better'])}. Not ruled out: {len(r['not_ruled_out'])}."]
        L += [f"  {v['structure']}  ({v['change']}; chance of the proposed one over it {v['proposed_over_it']:.0%})" for v in (r["fit_better"] + r["not_ruled_out"])[:8]]
    if r.get("double_bond"):
        b = r["double_bond"]
        L += ["", f"Double bond: proposed {b['proposed']}, the H-H coupling " + ("of 14 to 18 Hz says E." if b["coupling_says"] == "E" else "of 10 to 13 Hz hints at Z, but other hydrogens couple like that too.")]
    if r.get("msms"):
        e = r["msms"]
        L += ["", "MS/MS: no fragments below the ion itself." if e["explained"] is None else f"MS/MS: pieces of the structure explain {e['explained']:.0%} of the fragment signal." + (f" Not explained: {', '.join(map(str, e['left'][:6]))}." if e["left"] else "") + " A clue only: isomers often explain as much."]
    if r.get("infrared"):
        i = r["infrared"]
        at = lambda g: ", ".join(f"{v:.0f}" for v in np.atleast_1d(g["at"]))
        L += ["", f"Infrared ({i['kind']}; a clue that does not change the answer):"] + [f"  {g['group']}: " + (f"seen at {at(g)}" if g["seen"] else f"{'NOT SEEN' if g['against'] else 'not seen'} at {g['range'][0]}-{g['range'][1]} cm-1, " + ("though the structure has it" if g["against"] else "which happens often and says little")) for g in i["groups"]]
        L += [f"  {g['group']}: a band at {at(g)}, but the structure has none" for g in i["not_in_structure"]]
        if not i["groups"] and not i["not_in_structure"]:
            L.append("  nothing in this structure that infrared could settle")
    if r.get("next"):
        L += ["", "Measure next:"] + ["  " + v for v in r["next"]]
    return "\n".join(L)


def options(a):
    """The command line of this file from that of ident.identify."""
    solvent = {"CDCl3": "CDCl3", "DMSO": "DMSO-d6", "DMSO-d6": "DMSO-d6", "CD3OD": "CD3OD", None: "CDCl3"}.get(a.solvent, "other")
    out = [a.proposed, "--solvent", solvent] + (["--adduct", "[M-H]-"] if a.negative else [])
    for k, v in (("--c13", a.c13), ("--h1", a.h1), ("--msms", a.msms), ("--ir", a.ir), ("--mz", a.precursor)):
        out += [f"{k}={v}"] if v else []
    return out + (["--json"] if a.json else [])


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("structure", help="SMILES")
    for k in ("--c13", "--h1", "--msms", "--ir"):
        a.add_argument(k)
    a.add_argument("--mz", type=float); a.add_argument("--adduct", default="[M+H]+", choices=list(ADDUCTS))
    a.add_argument("--solvent", default="CDCl3", choices=["CDCl3", "DMSO-d6", "CD3OD", "other"]); a.add_argument("--instead", action="append", default=[]); a.add_argument("--json", action="store_true")
    a = a.parse_args(argv)
    if not any((a.c13, a.h1, a.mz, a.msms, a.ir)):
        sys.exit("give at least one of --c13, --h1, --mz, --msms, --ir")
    try:
        r = check(a.structure, a.c13, a.h1, a.mz, a.adduct, a.msms, a.ir, a.solvent, a.instead)
    except ValueError as e:
        sys.exit(str(e))
    print(json.dumps(r, indent=1) if a.json else show(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
