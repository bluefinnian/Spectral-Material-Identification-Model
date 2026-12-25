"""Refractive index, electron energy loss (EELS), pyrolysis GC-MS averages and WAXS: how far each narrows a material, alone and as a second measurement.

A plain search of other laboratories' records. Nothing is trained and nothing here gives a name by itself. The likeness of two records is the corpus's own
(agents.technique_report), so its plain ranking and this one agree. python -m ident.techniques scores; python -m ident.techniques build writes the tool's library.
"""
import json, pickle, re, sys

import numpy as np, pandas as pd
from scipy.stats import t as student

from agents.harvest import ROOT
from agents.technique_report import key, on_grid, rank, sim_curve, sim_dma, sim_optical, sim_pyrolysis, sim_sims

from . import pyrolysis_runs, values

DATA = ROOT / "corpus/techniques"       # built by agents.techniques; the spectra are not in git
MODEL = ROOT / "models/techniques.pkl"  # holds spectra, one set of them without a stated licence: never share it
D_LINE = .5893                          # um, the sodium line that a refractometer reads at
GRID = {"EELS, core loss": np.arange(0, 3000, .5), "EELS, low loss": np.arange(3, 100, .2), "Evolved gas, infrared": np.arange(650, 3999, 2.), "DMA": np.arange(-150, 251, 1.)}
FLOOR = .01                             # least spread assumed for a plastic's index: grade, crystallinity, temperature. Set after a first run was too sure of silicone
UNSEEN = {"H", "He", "Li", "Be"}        # X-ray spectra (EDS, XRF) do not show these
PLASTIC = {"polydimethylsiloxane": "silicone"}      # names the corpus files under "other polymer" but the infrared classes know


def elements(formula):
    return frozenset(re.findall(r"[A-Z][a-z]?", re.sub(r"\)n$", ")", str(formula)))) - UNSEEN


def load(technique):
    f = "optical" if technique.startswith("Optical") else "eels" if technique.startswith("EELS") else "evolved_gas" if technique.startswith("Evolved") else "dma" if technique == "DMA" else "sims" if technique.startswith("ToF") else "pyrolysis"
    d = pd.read_parquet(DATA / f"{f}.parquet")
    d = d[(d.technique == technique) & d.measured].reset_index(drop=True)
    d = d.assign(laboratory=d.specimen) if technique.startswith("Evolved") else d       # one laboratory only: other samples stand in for others
    return d.assign(key=key(d))


def in_um(d):
    return d.assign(x=[np.asarray(x, float) / (1000 if u == "nm" else 1) for x, u in zip(d.x, d.x_unit)])


def index_at(d, w=D_LINE):
    """n at one wavelength in um, NaN outside the measured range."""
    out = []
    for x, y in zip(d.x, d.y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        o = np.argsort(x)
        out.append(np.interp(w, x[o], y[o]) if len(x) and x[o][0] <= w <= x[o][-1] else np.nan)
    return np.array(out)


def optical():
    """Refractive index records. Transmittance curves of the same table are left out."""
    d = in_um(load("Optical constants (n, k)"))
    return d[d.y_unit.str.startswith("n")].reset_index(drop=True)


def likeness(technique, d):
    if technique.startswith("Optical"):
        ok = np.array([x[0] <= .45 and x[-1] >= .75 and np.isfinite(np.interp([.45, .75], x, y)).all() for x, y in zip(d.x, d.y)])
        d = d[ok].reset_index(drop=True)
        return d, sim_optical(d)
    if technique.startswith("Py"):
        return d, sim_pyrolysis(d)
    if technique == "DMA":
        return d, sim_dma(d)
    if technique.startswith("ToF"):
        return d, sim_sims(d)
    return d, sim_curve(on_grid(d, GRID[technique]), 40, slope=technique.endswith("core loss"))


def ranks(d, S, given=False):
    """Place of the right material among all materials of the other laboratories. given: only materials with exactly the same elements stay on the list."""
    k, lab, el, rows = d.key.to_numpy(), d.laboratory.to_numpy(), np.array([elements(f) for f in d.formula], object), []
    for i in np.flatnonzero(k != ""):
        s = np.where(el == el[i], S[i], np.nan) if given else S[i]
        r = rank(s, k, lab, i, k[i]) if not given or el[i] else None
        if r:
            rows.append((d.record_id[i], k[i], *r))
    return pd.DataFrame(rows, columns=["record_id", "material", "rank", "compared"])


def line(name, used, t):
    from .molecules import interval
    lo, hi = interval((t["rank"] == 1).to_numpy(float), t.material.to_numpy())
    return dict(technique=name, used=used, records=len(t), materials=t.material.nunique(), compared=int(t.compared.median()), first=(t["rank"] == 1).mean(), first_lo=lo, first_hi=hi, five=(t["rank"] <= 5).mean(), ten=(t["rank"] <= 10).mean())


def narrowing():
    out = []
    for name in ("Optical constants (n, k)", "EELS, core loss", "EELS, low loss", "Py-GC-MS, average of the run", "DMA", "Evolved gas, infrared", "ToF-SIMS, positive ions"):
        d, S = likeness(name, optical() if name.startswith("Optical") else load(name))
        sets = [("the curve", d, S)]
        if name.startswith("Optical"):
            n = index_at(d)
            sets.insert(0, ("one value, n at 589 nm", d, -np.abs(n[:, None] - n[None])))
        for used, e, s in sets:
            a = ranks(e, s)
            out.append(line(name, used, a))
            if name.startswith(("Optical", "EELS")):
                b = ranks(e, s, True)
                b = b[b.compared > 1]       # otherwise the elements alone have settled it
                if len(b):
                    out.append(line(name, used + " and the elements", b) | dict(elements_alone=(1 / b.compared).mean()))
    return pd.DataFrame(out)


def plastics_index():
    """n at 589 nm of the plastics the infrared and Raman identifiers know, one value a laboratory."""
    d = optical()
    d["n"] = index_at(d)
    d["cls"] = d.material.map(PLASTIC).fillna(d.material_label).str.replace(r"^PE \(.*", "PE", regex=True)
    known = {c[2:] for f in ("infrared", "raman") for c in pd.read_csv(ROOT / f"results/pred_{f}_seed0.csv", nrows=1) if c.startswith("P:")}
    d = d[d.n.notna() & d.cls.isin(known) & ~d.cls.isin(["calcite", "quartz", "iron oxide"])]        # minerals have two indices
    return d.groupby(["cls", "laboratory"]).n.mean().reset_index()


def weigh(n, table, classes, u=.002):
    """Likelihood of a measured index for each class. The spread is the spread between laboratories, pooled over plastics. A class with no index gets the average
    chance of any plastic, so an index can neither name nor rule out a plastic it has no value for."""
    g = table.groupby("cls").n
    m, dev = g.mean(), (table.n - g.transform("mean"))
    df = len(table) - len(m)
    sd = max(np.sqrt((dev ** 2).sum() / max(df, 1) * 1.5 + u ** 2), FLOOR)       # 1.5: the class mean itself rests on one or two laboratories
    f = {c: float(student.pdf((n - v) / sd, max(df, 1)) / sd) for c, v in m.items()}
    return np.array([f.get(c, 1 / .35) for c in classes]), float(sd)      # plastics lie between about 1.35 and 1.70


def second(seed=0):
    """Infrared or Raman of a held-out source, then the index of that plastic from one laboratory against the other laboratories' values."""
    t, rows = plastics_index(), []
    many = [c for c, k in t.cls.value_counts().items() if k > 1]
    for ch in ("infrared", "raman"):
        p = pd.read_csv(ROOT / f"results/pred_{ch}_seed{seed}.csv")
        cl = [c[2:] for c in p if c.startswith("P:")]
        for c in many:
            q = p[p.known & (p.y == c) & (p.source != "ftir_filter")]       # there the spectrum is of the filter, which no index can mend
            if not len(q) or c not in cl:
                continue
            P = q[["P:" + v for v in cl]].to_numpy()
            y = cl.index(c)
            place = lambda A: (A > A[:, [y]]).sum(1)
            for r in t[t.cls == c].itertuples():
                L, sd = weigh(r.n, t.drop(r.Index), cl)
                a, b, o = place(P), place(P * L), place(np.tile(L, (len(P), 1)))
                rows.append(dict(channel=ch, plastic=c, laboratory=r.laboratory, n=r.n, sd=sd, spectra=len(q), alone_first=(a == 0).mean(), index_place=int(o[0]) + 1, both_first=(b == 0).mean(), alone_three=(a < 3).mean(), both_three=(b < 3).mean()))
    return pd.DataFrame(rows)


def waxs(per=6, seed=0):
    """Gypsum board samples and PLA/PE blends through the diffraction search. One laboratory each: a demonstration."""
    import multiprocessing as mp
    d = pd.read_parquet(DATA / "waxs.parquet")
    g = d[(d.source_id == "waxs_gypsum") & (d.formula != "")]
    g = g.sample(frac=1, random_state=seed).groupby("material").head(per)
    with mp.get_context("fork").Pool(4) as pool:
        t = pd.DataFrame(pool.map(_waxs, g.to_dict("records")))
    return t


def _waxs(r):
    from . import phase
    lib, want = phase.library(), phase.composition(r["formula"].replace(".2H2O", "H4O2").replace(".0.5H2O", "HO0.5"))
    out = dict(record_id=r["record_id"], material=r["material"], formula=r["formula"])
    for name, el in (("", None), ("_elements", ["Ca", "S", "O", "H"])):
        m = phase.identify(np.asarray(r["x"], float), np.asarray(r["y"], float), lib, el)
        c = m["candidates"]
        hit = [.5 * sum(abs(phase.composition(v["formula"]).get(k, 0) - want.get(k, 0)) for k in {*want, *phase.composition(v["formula"])}) < .05 for v in c]
        out |= {"answer" + name: m["answer"], "best" + name: c[0]["formula"] if c else "", "rank" + name: hit.index(True) + 1 if any(hit) else 0}
    return out


class Finder:
    """Ranked lists for the tool. Never a name: the tests above show where one spectrum of these is not enough."""

    def __init__(self, path=MODEL):
        with open(path, "rb") as h:     # written by this file on this machine; do not load one from a stranger
            self.b = pickle.load(h)

    def __call__(self, technique, x, y=None, known=None):
        """x, y: the curve. For the refractive index x may be a single value of n, with y its wavelength in nm. known: elements from EDS or XRF."""
        d = self.b[technique]
        if technique.startswith("Optical") and np.ndim(x) == 0:
            s = -np.abs(index_at(d, (y or 589.3) / 1000) - x)
        else:
            q = pd.DataFrame([dict(x=np.asarray(x, float), y=np.asarray(y, float), y2=None)])
            if technique.startswith("Optical"):
                q.at[0, "x"] = q.x[0] / 1000 if np.median(q.x[0]) > 100 else q.x[0]
                grid = np.linspace(.45, .75, 31)
                N, n = on_grid(d, grid), on_grid(q, grid)[0]
                with np.errstate(all="ignore"):
                    s = -np.sqrt(np.mean((N - n)[:, np.isfinite(n)] ** 2, 1)) if np.isfinite(n).sum() > 3 else np.full(len(d), np.nan)
            else:
                e = pd.concat([q, d[["x", "y"]]], ignore_index=True)
                if technique.startswith("ToF"):
                    return self.ranked(d, sim_sims(e)[0, 1:])
                Y = on_grid(e, GRID[technique])
                with np.errstate(all="ignore"):
                    Y = np.log10(Y) if technique == "DMA" else Y
                Y = np.gradient(Y, axis=1) if technique.endswith("core loss") or technique == "DMA" else Y
                s = np.array([_corr(Y[0], v) for v in Y[1:]])
        if known:
            s = np.where([elements(f) == frozenset(known) - UNSEEN for f in d.formula], s, np.nan)
        return self.ranked(d, s)

    def ranked(self, d, s):
        o = [i for i in np.argsort(-np.nan_to_num(s, nan=-np.inf)) if np.isfinite(s[i]) and d.key[i]]
        seen, out = set(), []
        for i in o:
            if d.key[i] not in seen and len(out) < 10:
                seen.add(d.key[i])
                r = d.iloc[i]
                out.append(dict(name=r.material, formula=r.formula, likeness=round(float(s[i]), 4), source=r.url, authors=r.authors, publication=r.publication, licence=r.licence_id))
        return dict(answer="ABSTAIN", reason="this measurement alone narrows the list and does not name" if out else "nothing in the library to compare with", ranked=out)


def _corr(a, b, least=40):
    k = np.isfinite(a) & np.isfinite(b)
    return float(np.corrcoef(a[k], b[k])[0, 1]) if k.sum() >= least and a[k].std() > 0 and b[k].std() > 0 else np.nan


def build():
    out = {"Optical constants (n, k)": optical()} | {t: load(t) for t in ("EELS, core loss", "EELS, low loss", "DMA", "Evolved gas, infrared", "ToF-SIMS, positive ions")}
    out["plastics"] = plastics_index()
    out["runs"] = pyrolysis_runs.library()
    out["densities"], (ref, m) = values.densities(), values.compositions()
    out["compositions"], out["chns_spread"] = ref, values.chns_spread(ref, m)
    with open(MODEL, "wb") as h:
        pickle.dump(out, h)


def main():
    pd.set_option("display.width", 220)
    for name, f in (("narrowing", narrowing), ("index_second", second), ("waxs", waxs)):
        t = f()
        t.round(4).to_csv(ROOT / f"results/techniques_{name}.csv", index=False)
        print(t.round(3).to_string(), flush=True)


if __name__ == "__main__":
    from ident import techniques as T
    T.build() if sys.argv[1:] == ["build"] else T.main()
