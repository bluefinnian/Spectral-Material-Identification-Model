"""An educated guess for a plastic or other organic material that the library does not hold. Scores: python -m ident.outside_test. Build: python -m ident.outside

Three steps. 1. CLUES: a small linear reader per technique says how likely each chemical group is (ester, amide, ring, nitrile ...), learned from every material whose chemistry is
known, so it also works for a material it never saw. 2. RESEMBLANCE: the materials whose spectra look most like the sample are probably its chemical relatives. 3. Every material of
data/plastics_chemistry.csv, with or without a spectrum on file, is ranked by how well its repeat unit agrees with both, with the elements found, and with the glass transition or
melting point. The result is a family, the clues and up to five candidates. It is a guess and always says so; it never replaces a name the library gives.

The test hides a material under all its names in every technique, and the laboratory that measured the test spectrum.
"""
import functools, re, sys

import numpy as np, pandas as pd

from agents.harvest import ROOT

TABLE = ROOT / "data/plastics_chemistry.csv"
GROUPS = {"benzene ring": "c1ccccc1", "C=O": "[#6]=O", "ester or carbonate": "C(=O)O[#6]", "amide or urethane": "[#7]C=O", "O-H": "[OX2H]", "ether C-O-C": "[#6;!$(C=O)][OX2][#6;!$(C=O)]",
          "nitrile": "C#N", "N-H": "[#7;!H0]", "C=C": "C=C", "CH2 chain": "[CH2][CH2][CH2]", "CH3": "[CH3]", "C-F": "CF", "C-Cl": "CCl", "S=O": "S=O", "Si-O": "[Si]O", "aliphatic C-H": "[CX4;!H0]"}
UNKNOWN = ("other polymer", "pigment or paint", "other crystalline")
VALUES = ROOT / "data/plastics_values.csv"       # made by ident/outside_values.py
SPREAD = {"Tg": 15., "Tm": 12.}       # how far one material's values lie apart between grades and laboratories, set by hand
PREDICTED = 35.         # spread of a glass transition predicted from the repeat unit: 33 K on polymers left out of the fit
FLAT = {"Tg": 1 / 350, "Tm": 1 / 300}       # the chance of such a value for a candidate whose own value isn't known
AMOUNT = {"C": 1.5, "H": .8, "N": .6, "S": .4, "O": 2., "F": 3., "Cl": 3., "Si": 2.}        # spread of an elemental analysis in weight per cent, set by hand from repeats in several laboratories
PER = 6             # spectra of one material from one source that count
STATE = .8          # a family is stated from this probability, set on development laboratories


@functools.lru_cache
def table():
    from rdkit import Chem
    t = pd.read_csv(TABLE)
    m = [Chem.MolFromSmiles(s) for s in t.smiles]
    t["elements"] = [frozenset(a.GetSymbol() for a in q.GetAtoms()) - {"C"} for q in m]
    return t, groups(m), _likeness(m)


def groups(mols):
    from rdkit import Chem
    q = [Chem.MolFromSmarts(s) for s in GROUPS.values()]
    return np.array([[m.HasSubstructMatch(p) for p in q] for m in mols], float)


PIECES = ["[CH3]", "[CH2]", "[CH2][CH2][CH2][CH2]", "[CX4H1]", "[CX4H0]", "[CX4]([CH3])[CH3]", "[CX3]=[CX3]", "[CH2]=C", "c", "[cH]", "c1([!#1;!c])[cH][cH][cH][cH][cH]1", "c1([!#1;!c])[cH][cH]c([!#1;!c])[cH][cH]1", "n",
          "[CX3](=O)[OX2][#6]", "c[CX3](=O)[OX2][#6]", "[#6][CX3](=O)[OX2][CX4H]", "[CX3](=O)[OX2H]", "[#6][CX3](=O)[#6]", "c[CX3](=O)c", "[#6][CX3](=O)[NX3]", "[#6][CX3](=O)[NX3H]", "C(=O)[NH2]", "[OX2][CX3](=O)[NX3]", "[NX3][CX3](=O)[NX3]",
          "[OX2][CX3](=O)[OX2]", "[CX3](=O)[NX3][CX3](=O)", "[CX3](=O)[OX2][CX3](=O)", "[CX4][OX2H]", "c[OX2H]", "[CX4][OX2][CX4]", "c[OX2][CX4]", "c[OX2]c", "[OX2][CX4][OX2]", "C1OC1", "C#N", "[NX3;H1]", "[NX3;H2]", "[NX3;H0]([CX4])[CX4]",
          "[N+](=O)[O-]", "O[N+](=O)[O-]", "S(=O)(=O)", "S(=O)(=O)[O]", "[SX2]", "[Si][O]", "[Si][CH3]", "[Si]c", "[#6]F", "C(F)F", "C(F)(F)F", "[CX4]Cl", "C(Cl)Cl", "cCl", "[#6]Br", "P=O", "C1OCCCC1"]


@functools.lru_cache
def _queries():
    from rdkit import Chem
    return [Chem.MolFromSmarts(q) for q in PIECES]


def pieces(mols):
    """How much of each structural piece a repeat unit or molecule holds: what its spectrum is predicted from."""
    n = np.array([[len(m.GetSubstructMatches(q)) for q in _queries()] for m in mols], float)
    return np.c_[3 * n / np.array([m.GetNumHeavyAtoms() for m in mols])[:, None], .5 * (n > 0)]


@functools.lru_cache
def _table_pieces():
    from rdkit import Chem
    return pieces([Chem.MolFromSmiles(s) for s in table()[0].smiles])


def _near(a, b, width=.3):
    return np.exp(-width * np.clip((a ** 2).sum(1)[:, None] + (b ** 2).sum(1)[None] - 2 * a @ b.T, 0, None) / 2)


def _likeness(mols):
    from rdkit.Chem import rdFingerprintGenerator
    from rdkit import DataStructs
    g = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    f = [g.GetCountFingerprint(m) for m in mols]
    return np.array([DataStructs.BulkTanimotoSimilarity(a, f) for a in f])


def chemical_name(raw):
    """The row of the table a material belongs to, or None."""
    s = re.sub(r"^pksd \d+ ", "", str(raw).lower())
    return next((n for n, p in zip(table()[0].name, table()[0].pattern) if re.search(p, s)), None)


class Reader:
    """Group probabilities and resemblance from one kind of spectrum."""

    def fit(self, X, names, extra=None, sources=None, plain=.5):
        """extra: (spectra, groups, pieces) of small molecules, which teach the groups and count as much as all plastics together. plain: weight of the spectrum itself beside its slope where spectra are predicted."""
        from sklearn.decomposition import PCA
        from sklearn.linear_model import LogisticRegression
        T, G, _ = table()
        row = {n: i for i, n in enumerate(T.name)}
        self.i = np.array([row[n] for n in names])
        w = 1 / pd.Series(names).map(pd.Series(names).value_counts()).to_numpy(float); w /= w.sum()
        Y, Z = G[self.i], X
        if extra is not None:
            Z, Y, w = np.r_[X, extra[0]], np.r_[Y, extra[1]], np.r_[w, np.full(len(extra[0]), 1 / len(extra[0]))]
        w = w * len(w) / w.sum()
        self.mean, self.sd = Z.mean(0), Z.std(0) + 1e-9
        p = PCA(min(60, len(Z) // 3), random_state=0).fit((Z - self.mean) / self.sd)
        A = p.transform((Z - self.mean) / self.sd); s = A.std(0); A = A / s
        self.P, self.base = (p.components_ / s[:, None]).T, p.mean_
        self.W, self.b = np.zeros((A.shape[1], Y.shape[1])), np.zeros(Y.shape[1])
        for j in range(Y.shape[1]):
            if Y[:, j].min() == Y[:, j].max():
                self.b[j] = np.nan          # never seen with or never seen without: nothing can be said
                continue
            m = LogisticRegression(C=.1, class_weight="balanced", max_iter=300).fit(A, Y[:, j], sample_weight=w)
            self.W[:, j], self.b[j] = m.coef_[0], m.intercept_[0]
        self.L = self._shape(X)
        self._predict(X, np.asarray(names), extra, names if sources is None else np.asarray(sources), plain)
        return self

    def _look(self, X):
        Z = X - X.mean(1, keepdims=True)
        return np.c_[self.plain * Z / (np.linalg.norm(Z, axis=1, keepdims=True) + 1e-9), (1 - self.plain) * self._shape(X)]

    def _predict(self, X, names, extra, sources, plain, ridge=.3):
        """A spectrum for every plastic of the table, also for those without one on file: a kernel ridge regression from structural pieces to spectra."""
        self.plain = plain
        V, k = self._look(X), np.unique(self.i); F = _table_pieces(); A = F[k]
        Y = np.array([V[self.i == i].mean(0) for i in k]); self.mid = Y.mean(0); Y = Y - self.mid
        r = ridge / np.minimum([len(set(sources[self.i == i])) for i in k], 4)
        if extra is not None:
            M = self._look(extra[0]); A, Y, r = np.r_[A, extra[2]], np.r_[Y, M - M.mean(0)], np.r_[r, np.full(len(M), ridge)]
        H = _near(F, A) @ np.linalg.solve(_near(A, A) + np.diag(r), Y)
        self.H = (H / (np.linalg.norm(H, axis=1, keepdims=True) + .02)).astype("f4")

    def predicted(self, X):
        """Likeness of the sample to the spectrum predicted for each plastic."""
        S = self._look(X) - self.mid
        return S @ self.H.T / np.linalg.norm(S, axis=1, keepdims=True)

    @staticmethod
    def _shape(X):
        D = np.gradient(X, axis=1)
        return D / (np.linalg.norm(D, axis=1, keepdims=True) + 1e-9)

    def clues(self, X):
        z = ((X - self.mean) / self.sd - self.base) @ self.P @ self.W + self.b
        return np.where(np.isfinite(z), 1 / (1 + np.exp(-np.clip(z, -6, 6))), .5)

    def relatives(self, X):
        """Likeness of the sample to each material of the table that has a spectrum; nan for the others."""
        S = self._shape(X) @ self.L.T
        out = np.full((len(X), len(table()[0])), np.nan)
        for i in np.unique(self.i):
            out[:, i] = S[:, self.i == i].max(1)
        return out


# Weights of the clues, fitted on development laboratories (ident/outside_test.py weights): chemical groups, resemblance to plastics of like chemistry, likeness to the predicted spectrum,
# a plastic with spectra on file, and likeness to those spectra up to .3, .6, .8 and 1. Four in five of the fitted cases were hidden plastics, one in five was on file from another laboratory.
WAY = {"infrared": (.08, 5., 3.8, -1.3, -2.2, 1.8, -3.8, 5.9), "raman": (.1, 4., 6., -1.5, -.7, -2.3, 1.3, 1.9)}
KNOTS = (0, .3, .6, .8, 1.)


def features(p, rel, like):
    """(spectra, plastics, 8): what the ranking weighs."""
    _, G, K = table()
    q = np.clip(p, .03, .97)
    a = np.log(q) @ G.T + np.log(1 - q) @ (1 - G).T
    on = np.isfinite(rel); r = np.where(on, rel, -np.inf)
    w = np.exp(12 * (r - r.max(1, keepdims=True))); w /= w.sum(1, keepdims=True)
    r = np.where(on, rel, 0)
    return np.stack([a, w @ K, like, on * 1.] + [on * np.clip(r - lo, 0, hi - lo) for lo, hi in zip(KNOTS, KNOTS[1:])], -1)


def evidence(f, channel):
    """Log likelihood of every row of the table."""
    return f @ np.array(WAY[channel])


def by_elements(seen, maybe=(), missed=.02, extra=.02):
    """Log likelihood of every row given the elements beside C and H. Hydrogen is never counted. An element that should be there and isn't, or the other way round, costs.
    maybe: elements the method can't judge, such as oxygen for EDS."""
    return np.array([np.log(missed) * len(e - set(seen) - set(maybe)) + np.log(extra) * len(set(seen) - {"C", "H"} - e) for e in table()[0].elements])


@functools.lru_cache
def values():
    return pd.read_csv(VALUES)


def by_value(prop, value, sd=None):
    """Tg and Tm in degC. A glass transition that no one published is predicted from the repeat unit; the prediction also softens a published median, some of which are off."""
    v = values(); x = v[prop].to_numpy(float); sd, flat = sd or SPREAD[prop], FLAT[prop]
    g = lambda m, s: np.exp(-.5 * ((value - m) / s) ** 2) / (s * 2.5066)
    if prop == "Tm":
        return np.log(np.where(np.isfinite(x), .9 * g(np.nan_to_num(x), sd) + .1 * flat, flat))
    return np.log(np.where(v.Tg_basis == "measured", .7 * g(x, sd) + .2 * g(v.Tg_predicted, PREDICTED) + .1 * flat, .9 * g(v.Tg_predicted, PREDICTED) + .1 * flat))


def by_amounts(wt):
    """wt: {element: weight per cent} from an elemental analysis. Copolymers and modified celluloses vary in composition, so they get more room."""
    v, wide = values(), table()[0].varies.to_numpy() * np.array([4.])
    L = np.zeros(len(v))
    for e, x in wt.items():
        if e in AMOUNT and x is not None and np.isfinite(x):
            s = np.hypot(AMOUNT[e], wide * (1 if e in "CO" else .4)); L += np.log(.9 * np.exp(-.5 * ((x - v[e].to_numpy()) / s) ** 2) / (s * 2.5066) + .1 / 50)
    return L


def by_density(x):
    """Against a density calculated from the repeat unit (volume increments), good to about 6 per cent; crystallinity adds to that."""
    c = values().density_calculated.to_numpy(); s = .075 * c
    return np.log(.9 * np.exp(-.5 * ((x - c) / s) ** 2) / (s * 2.5066) + .1)


def families(L, heat=1.):
    """Probability of each family from the log likelihoods of the materials: a family counts by its best members, not by how many it has."""
    f = table()[0].family.to_numpy(); u = np.unique(f)
    E = np.exp(heat * (L - L.max(1, keepdims=True)))
    F = np.stack([E[:, f == a].max(1) for a in u], 1)
    return u, F / F.sum(1, keepdims=True)


# ---- what ident.identify calls
MODEL = ROOT / "models/outside.pkl"
# How often a clue was right for hidden materials in laboratories the reader had not seen (results/outside_groups_dev.csv). Only clues that were right at least 7 times in 10 are shown.
TRUST = .7


def trust(g):
    """{group: (right when said present, right when said absent)}. Absence of a rare group is nearly always right, so it only counts where the clue at least halves the error of always saying no, seen on 5 materials or more."""
    return {k: (float(r.right_when_present), float(r.right_when_absent) if r.have_it >= 5 and 1 - r.right_when_absent <= .5 * r.have_it / r.materials else 0.) for k, r in g.iterrows()}


def build():
    """Readers from every spectrum with known chemistry, for materials that really are outside the library. They hold training spectra, so the file stays out of the public repository."""
    import pickle
    from . import outside_test as t
    b = {}
    for c in ("infrared", "raman"):
        d, X = t.spectra(c); b[c] = Reader().fit(X, d.name.to_numpy(), t.molecules() if c == "infrared" else None, d.source.to_numpy(), t.PLAIN[c])
        g = pd.read_csv(ROOT / "results/outside_groups_dev.csv"); g = g[g.channel == c].set_index("group")
        b[c].trust = trust(g)
    MODEL.parent.mkdir(exist_ok=True); MODEL.write_bytes(pickle.dumps(b))


def plastic(spectra, elements=None, maybe=(), Tg=None, Tm=None, model=None, top=5, amounts=None, density=None):
    """spectra: {"infrared": prepared curve, "raman": ...} as preprocess.process makes them, masked points at 0. elements: all elements found beside C and H, an empty list when none was; None when not measured. amounts: {element: weight per cent} from an elemental analysis. density: g/cm3."""
    import pickle
    b = model or pickle.loads(MODEL.read_bytes()); T = table()[0]
    L, clues = np.zeros(len(T)), []
    for c, x in spectra.items():
        r = b[c]; p = r.clues(x[None]); L = L + evidence(features(p, r.relatives(x[None]), r.predicted(x[None])), c)[0]
        for g, v in zip(GROUPS, p[0]):
            yes, no = r.trust.get(g, (0, 0))
            if v > .8 and yes >= TRUST or v < .2 and no >= max(TRUST, .85):
                clues.append(dict(technique=c, group=g, present=bool(v > .8), right=round(yes if v > .8 else no, 2)))
    used = list(spectra)
    if elements is not None:
        L = L + by_elements({*elements}, maybe); used.append("elements")
    for k, v in (("Tg", Tg), ("Tm", Tm)):
        if v is not None:
            L = L + by_value(k, v); used.append(k)
    if amounts:
        L = L + by_amounts(amounts); used.append("elemental analysis")
    if density is not None:
        L = L + by_density(density); used.append("density")
    u, F = families(L[None]); o = np.argsort(-L)[:top]
    have = {n for c in spectra for n in T.name[np.unique(b[c].i)]}
    return dict(kind="plastic or organic material", used=used, family=str(u[F[0].argmax()]), stated=bool(F.max() >= STATE and {*used} & {"elements", "elemental analysis", "Tg", "Tm"}), families={str(u[i]): round(float(F[0, i]), 2) for i in np.argsort(-F[0])[:3]}, clues=clues,
                candidates=[dict(name=T.name[i], family=T.family[i], on_file=T.name[i] in have, behind=round(float(L[o[0]] - L[i]), 1)) for i in o])


def from_case(files, r, elements=None, maybe=(), wavelength=None, ir_kind="auto", amounts=None, density=None, weights=None):
    """Guesses for a case that ident.identify could not name. files: {technique: (axis, values)}; r: its result. amounts: CHNS analysis of a plastic in wt %; weights: wt % of all elements, for a crystal."""
    from . import isotype, kind, phase, powder, thermal
    from .identify import infrared_kind, is_metal
    from .preprocess import process
    out = []
    metallic = bool(elements) and any(e not in NOT_METAL for e in elements)
    spectra = {}
    for c in ("infrared", "raman"):
        if c in files and r["per_channel"].get(c, {}).get("ranked"):
            x, y = files[c]
            y, how = infrared_kind(np.asarray(y, float), ir_kind) if c == "infrared" else (y, "")
            v, m = process(x, y, c, how)
            spectra[c] = v * m
    curves = dict(spectra)
    if "tga" in files and r["per_channel"].get("tga", {}).get("ranked"):
        q = thermal.process_tga(*files["tga"]); curves["tga"] = q["X"] * q["M"]
    metal = bool(elements) and is_metal(elements)
    if curves and kind.MODEL.exists() and not metal:
        out.append(kind.guess(curves, elements or None, {*maybe, *({"H", "C", "N", "O"} - {*(elements or ())})}))       # a list of elements often leaves out the light ones, which EDS and XRF see badly or not at all
    organic = not out or any(k in kind.ORGANIC | {"fibre composite"} for k in out[0]["kinds"])
    if spectra and not metallic and organic and MODEL.exists():
        read = {t["name"]: t["value"] for t in r["per_channel"].get("dsc", {}).get("read", []) if t["name"] in ("Tg", "Tm")}
        out.append(plastic(spectra, elements, maybe, amounts=amounts, density=density, **read))
    if "xrd" in files and elements and not metal and (lib := phase.library()):
        x, k = powder.to_copper(files["xrd"][0], wavelength or powder.CU)
        g = isotype.guess(x[k], np.asarray(files["xrd"][1], float)[k], elements, lib, amounts=weights and isotype.atoms(weights))
        if g and g[0]["log_odds"] > 0:
            for c in g:
                c.pop("_")
            out.append(dict(kind="crystal", used=["powder diffraction", "elements", *(["their amounts"] if weights else [])], stated=isotype.stated(g), candidates=g))
    return out


NOT_METAL = {"H", "C", "N", "O", "F", "Cl", "Br", "I", "S", "P", "Si", "B", "Se"}


def advice(used, kind):
    if kind == "kind of material":
        miss = [w for w, k in (("an infrared spectrum", "infrared"), ("the elements (EDS or XRF)", "elements"), ("a TGA curve in air or nitrogen", "tga")) if k not in used]
        return miss[0] if miss else "a powder diffraction pattern"
    if kind == "crystal" and "their amounts" in used:
        return "a pattern to higher angles, or a Raman spectrum"
    if kind == "crystal":
        return "a composition by weight (EDS or XRF), which tells apart structure types with other proportions"
    miss = [w for w, k in (("the elements (EDS or XRF)", "elements"), ("a Raman spectrum", "raman"), ("an infrared spectrum", "infrared"), ("the glass transition and melting point (DSC)", "Tg")) if k not in used]
    return miss[0] if miss else "a mass spectrum of the pyrolysis products"


def show(g):
    if not g:
        return ""
    L = ["EDUCATED GUESS, not an identification: nothing in the library could be named, so this is reasoned from the chemistry."]
    for q in g:
        if q["kind"] == "kind of material":
            a = list(q["kinds"].items())
            L.append(f"  kind of material, from {', '.join(q['used'])}: " + (f"probably {a[0][0]}" if q["stated"] else "not clear; closest are " + ", ".join(f"{k} {v:.0%}" for k, v in a)))
            L += [f"    most similar on file in {c}: " + ", ".join(f"{n.replace('_', ' ')} ({v:.2f})" for n, v in s) for c, s in q["like"].items()]
        elif q["kind"] == "crystal":
            a = q["candidates"][0]
            L.append(f"  crystal: {'likely' if q['stated'] else 'possibly'} {a['formula']} with the structure of {a['like']} ({a['like_formula']}, space group {a['space_group']}, {a['crystal_system']}), its cell changed by {', '.join(f'{c:+g} %' for c in a['cell_change'])}")
            L += [f"    or {c['formula']} like {c['like_formula']} (space group {c['space_group']}), log odds {a['log_odds'] - c['log_odds']:.0f} behind" for c in q["candidates"][1:]]
        else:
            L.append(f"  from {', '.join(q['used'])}: " + (f"probably {q['family']}" if q["stated"] else "no family is clear; closest are " + ", ".join(f"{k} {v:.0%}" for k, v in q["families"].items())))
            for yes in (True, False):
                c = [f"{x['group']} ({x['technique']}, such a clue was right {x['right']:.0%} of the time)" for x in q["clues"] if x["present"] == yes]
                if c:
                    L.append(("    shows: " if yes else "    no sign of: ") + ", ".join(c))
            L.append("    candidates: " + ", ".join(c["name"] + ("" if c["on_file"] else " (no spectrum on file)") for c in q["candidates"]))
        L.append(f"    would help most: {advice(q.get('used', ()), q['kind'])}")
    return "\n".join(L)


if __name__ == "__main__":
    from ident import outside       # so that the saved readers belong to this module and not to the script
    outside.build()
