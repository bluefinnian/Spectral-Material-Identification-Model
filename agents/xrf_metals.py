"""  python -m agents.xrf_metals     element amounts of four metal samples from their X-ray fluorescence spectra

The spectra come with the CoCrFeMnNi coatings (Jarząbek and Włoczewski, Mendeley rbmxf6dg2w, CC BY 4.0): a coating on copper, one on steel, the coated steel after 12 h at 1120 C, and the bare steel.
The deposit gives spectra and plots, no amounts. The amounts here are OUR ESTIMATE: K lines fitted by least squares, areas turned into atomic percent with tabulated cross sections and no standard sample,
as if the sample were thick and even all through. The bare steel is the only check, and its grade isn't given. Writes results/metals_xrf.csv; the spectra stay in corpus/ and data/raw/.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/metals_cocrfemnni_coating/xrf"
EL = ["Cr", "Mn", "Fe", "Co", "Ni", "Cu"]
FILES = {"Cu_FeCoCrFeMnNi": "CoCrFeMnNi coating on copper", "Fe_FeCoCrFeMnNi": "CoCrFeMnNi coating on steel",
         "Fe_FeCoCrFeMnNi_1120_oC_12h_a": "CoCrFeMnNi coating on steel, after 12 h at 1120 C", "Fe": "steel, grade not given"}
CM_AIR, BE_CM, SI_CM = 3., .0127, .05       # assumed path in air, tube window and detector thickness: the files don't give them


def read(path):
    """Header (dict) and counts per 100 s in each channel."""
    head, y = {}, []
    lines = Path(path).read_text("latin1").splitlines()
    for k, line in enumerate(lines):
        p = line.split("\t"); head[p[0]] = p[1] if len(p) > 1 else ""
        if p[0] == "Spectrum":
            break
    for line in lines[k + 1:]:
        p = re.split(r"[\s;]+", line.strip().replace(",", "."))
        if len(p) > 1:
            y.append((float(p[0]), float(p[1])))
    return head, *np.array(y).T


def lines(e):
    """K lines of an element: energy in keV and share of the whole K emission."""
    import xraydb
    q = [(l.energy / 1e3, l.intensity) for n, l in xraydb.xray_lines(e).items() if n[:2] in ("Ka", "Kb")]; s = sum(i for _, i in q)
    return [(E, i / s) for E, i in q]


def shapes(channel, gain, zero, noise, spread):
    """One column per element, K alpha and K beta together, then a sloping background."""
    E = zero + gain * channel; t = np.linspace(-1, 1, len(E))
    peak = lambda e: sum(i * np.exp(-.5 * (E - k) ** 2 / (noise ** 2 + spread ** 2 * k / 6)) for k, i in lines(e))
    return np.array([peak(e) for e in EL] + [1 + 0 * t, 1 - t, 1 + t]).T


def fit(channel, counts, window=(330, 620)):
    """Line areas (relative) of EL. The energy scale is fitted too, near 14.5 eV a channel."""
    from scipy.optimize import minimize, nnls
    m = (channel > window[0]) & (channel < window[1]); x, y = channel[m], counts[m]; w = 1 / np.sqrt(np.maximum(y, 3))
    solve = lambda p: nnls(shapes(x, *p) * w[:, None], y * w)
    miss = lambda p: solve(p)[1] if min(p[2:]) >= 0 else 1e9
    best = min((minimize(miss, [g, 5.41 - 370 * g, .1, .03], method="Nelder-Mead", options=dict(maxiter=400, xatol=1e-5, fatol=1e-2)) for g in (.0145, .0147)), key=lambda r: r.fun)
    return dict(zip(EL, solve(best.x)[0])), best.x[0], best.fun ** 2 / len(x)


def sensitivity(wt=None, kv=17.):
    """Line area per weight fraction. wt: composition of a thick sample, whose own absorption counts; None: a film too thin to absorb."""
    import xraydb
    E = np.linspace(5, kv - .01, 300); air = lambda k: np.exp(-xraydb.material_mu("air", k * 1e3) * CM_AIR)
    tube = (kv - E) / E * np.exp(-xraydb.mu_elam("Be", E * 1e3) * 1.85 * BE_CM) * air(E); out = {}
    for e in EL:
        edge = xraydb.xray_edge(e, "K"); k = np.array([lines(e)[0][0]])
        make = xraydb.mu_elam(e, E * 1e3, kind="photo") * (E * 1e3 > edge.energy) * (1 - 1 / edge.jump_ratio)
        lost = sum(v * (xraydb.mu_elam(q, E * 1e3) + xraydb.mu_elam(q, k * 1e3)) for q, v in wt.items()) if wt else 1.
        out[e] = float(np.trapezoid(tube * make / lost, E) * edge.fyield * (air(k) * (1 - np.exp(-xraydb.mu_elam("Si", k * 1e3) * 2.33 * SI_CM)))[0])
    return out


def amounts(area, thick=True):
    """Atomic percent from line areas. Extra fluorescence between the elements is left out, which reads chromium a little high in steel."""
    import xraydb
    w = dict.fromkeys(EL, 1 / len(EL))
    for _ in range(25 if thick else 1):
        s = sensitivity(w if thick else None); w = {e: area[e] / s[e] for e in EL}; t = sum(w.values()); w = {e: v / t for e, v in w.items()}
    n = {e: v / xraydb.atomic_mass(e) for e, v in w.items()}; t = sum(n.values())
    return {e: 100 * v / t for e, v in n.items()}


def main():
    out, spectra = [], []
    for stem, name in FILES.items():
        head, x, y = read(RAW / f"{stem}.spc"); area, gain, chi = fit(x, y); thick, thin = amounts(area), amounts(area, False)
        out.append({"file": stem + ".spc", "sample": name, **{f"{e}_at": round(thick[e], 1) for e in EL}, "largest_shift_if_thin": round(max(abs(thick[e] - thin[e]) for e in EL), 1), "misfit": round(chi, 2), "basis": "our estimate, no standards"})
        spectra.append(dict(source_id="metal_cocrfemnni_coating", record_id=f"metals-xrf-cocrfemnni_coating-{stem}", technique="XRF", sample=name, x=x * gain, y=y, x_unit="keV, our calibration", y_unit="counts per 100 s", tube_kV=float(head["XRay_kV"]),
                            measured=True, licence_id="CC-BY-4.0", url="https://doi.org/10.17632/rbmxf6dg2w.1", authors="Jarząbek; Włoczewski"))
    pd.DataFrame(out).to_csv(ROOT / "results/metals_xrf.csv", index=False); pd.DataFrame(spectra).to_parquet(ROOT / "corpus/metals/xrf.parquet")
    print(pd.DataFrame(out).to_string())


if __name__ == "__main__":
    sys.exit(main())
