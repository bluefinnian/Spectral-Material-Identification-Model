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
SPREAD = {"Tg": 15., "Tm": 12.}       # how far one material's values lie apart between grades and laboratories, set by hand
FLAT = {"Tg": 1 / 350, "Tm": 1 / 300}       # the chance of such a value for a candidate whose own value isn't known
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

    def fit(self, X, names, extra=None):
        """extra: (spectra, groups) of small molecules, which teach the groups and count as much as all plastics together."""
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
        return self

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


WAY = (.7, 12., 4.)     # weight of the groups, sharpness of the resemblance, its weight; set on development laboratories
OWN = .6                # a material whose own spectra on file are less like the sample than this loses by it


def evidence(p, rel, way=WAY):
    """Log likelihood of every row of the table."""
    _, G, K = table()
    q = np.clip(p, .03, .97)
    a = way[0] * (np.log(q) @ G.T + np.log(1 - q) @ (1 - G).T)
    r = np.where(np.isfinite(rel), rel, -np.inf)
    w = np.exp(way[1] * (r - r.max(1, keepdims=True))); w /= w.sum(1, keepdims=True)
    unlike = np.where(np.isfinite(rel), 10 * np.clip(rel - OWN, -.3, 0), 0)
    return a + way[2] * (w @ K) + unlike


def by_elements(seen, maybe=(), missed=.02, extra=.02):
    """Log likelihood of every row given the elements beside C and H. Hydrogen is never counted. An element that should be there and isn't, or the other way round, costs.
    maybe: elements the method can't judge, such as oxygen for EDS."""
    return np.array([np.log(missed) * len(e - set(seen) - set(maybe)) + np.log(extra) * len(set(seen) - {"C", "H"} - e) for e in table()[0].elements])


@functools.lru_cache
def reference():
    """{property: {material: value}} from published values: Tg and Tm in degC."""
    import pyarrow.parquet as pq
    from rdkit import Chem
    T = table()[0]
    p = pq.read_table(ROOT / "corpus/tables/properties.parquet", columns=["name", "smiles", "property", "value", "value_basis", "source_id"]).to_pandas()
    p = p[(p.source_id == "openpoly") & p.property.isin(["Tg_K", "Tm_K"]) & (p.value_basis == "measured")].copy()
    p["n"] = [chemical_name(n) for n in p.name.fillna("")]
    return {k: (p[(p.property == k + "_K") & p.n.notna()].groupby("n").value.median() - 273.15).to_dict() for k in ("Tg", "Tm")}


def by_value(prop, value, ref=None):
    ref = reference()[prop] if ref is None else ref
    sd, flat = SPREAD[prop], FLAT[prop]
    return np.array([np.log(.9 * np.exp(-.5 * ((value - ref[n]) / sd) ** 2) / (sd * 2.5066) + .1 * flat) if n in ref else np.log(flat) for n in table()[0].name])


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
        d, X = t.spectra(c); b[c] = Reader().fit(X, d.name.to_numpy(), t.molecules() if c == "infrared" else None)
        g = pd.read_csv(ROOT / "results/outside_groups_dev.csv"); g = g[g.channel == c].set_index("group")
        b[c].trust = trust(g)
    MODEL.parent.mkdir(exist_ok=True); MODEL.write_bytes(pickle.dumps(b))


def plastic(spectra, elements=None, maybe=(), Tg=None, Tm=None, model=None, top=5):
    """spectra: {"infrared": prepared curve, "raman": ...} as preprocess.process makes them, masked points at 0. elements: all elements found beside C and H, an empty list when none was; None when not measured."""
    import pickle
    b = model or pickle.loads(MODEL.read_bytes()); T = table()[0]
    L, clues = np.zeros(len(T)), []
    for c, x in spectra.items():
        r = b[c]; p = r.clues(x[None]); L = L + evidence(p, r.relatives(x[None]))[0]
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
    u, F = families(L[None]); o = np.argsort(-L)[:top]
    have = {n for c in spectra for n in T.name[np.unique(b[c].i)]}
    return dict(kind="plastic or organic material", used=used, family=str(u[F[0].argmax()]), stated=bool(F.max() >= STATE and used != ["raman"]), families={str(u[i]): round(float(F[0, i]), 2) for i in np.argsort(-F[0])[:3]}, clues=clues,
                candidates=[dict(name=T.name[i], family=T.family[i], on_file=T.name[i] in have, behind=round(float(L[o[0]] - L[i]), 1)) for i in o])


def from_case(files, r, elements=None, maybe=(), wavelength=None, ir_kind="auto"):
    """Guesses for a case that ident.identify could not name. files: {technique: (axis, values)}; r: its result."""
    from . import isotype, phase, powder
    from .identify import infrared_kind, is_metal
    from .preprocess import process
    out = []
    metallic = bool(elements) and any(e not in NOT_METAL for e in elements)
    spectra = {}
    for c in ("infrared", "raman"):
        if c in files and r["per_channel"].get(c, {}).get("ranked") and not metallic and MODEL.exists():
            x, y = files[c]
            y, kind = infrared_kind(np.asarray(y, float), ir_kind) if c == "infrared" else (y, "")
            v, m = process(x, y, c, kind)
            spectra[c] = v * m
    if spectra:
        read = {t["name"]: t["value"] for t in r["per_channel"].get("dsc", {}).get("read", []) if t["name"] in ("Tg", "Tm")}
        out.append(plastic(spectra, elements, maybe, **read))
    if "xrd" in files and elements and not is_metal(elements) and (lib := phase.library()):
        x, k = powder.to_copper(files["xrd"][0], wavelength or powder.CU)
        g = isotype.guess(x[k], np.asarray(files["xrd"][1], float)[k], elements, lib)
        if g and g[0]["log_odds"] > 0:
            for c in g:
                c.pop("_")
            out.append(dict(kind="crystal", stated=isotype.stated(g), candidates=g))
    return out


NOT_METAL = {"H", "C", "N", "O", "F", "Cl", "Br", "I", "S", "P", "Si", "B", "Se"}


def advice(used, kind):
    if kind == "crystal":
        return "a composition by weight (EDS or XRF), which tells apart structure types with other proportions"
    miss = [w for w, k in (("the elements (EDS or XRF)", "elements"), ("a Raman spectrum", "raman"), ("an infrared spectrum", "infrared"), ("the glass transition and melting point (DSC)", "Tg")) if k not in used]
    return miss[0] if miss else "a mass spectrum of the pyrolysis products"


def show(g):
    if not g:
        return ""
    L = ["EDUCATED GUESS, not an identification: nothing in the library could be named, so this is reasoned from the chemistry."]
    for q in g:
        if q["kind"] == "crystal":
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
