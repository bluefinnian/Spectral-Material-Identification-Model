"""Test spectra simulated with DTSA-II (tools/DtsaSpectra.java), then the matcher scored on them -> reports/eds_test.md, data/eds_test_spectra.npz.

Needs java and the EPQ jar: python -m agents.eds_test "<classpath>". Without a classpath it scores the spectra already in data/.
"""
import json
import subprocess
import sys

import numpy as np

from .alloys import GRADES, ranges
from .eds import CANDIDATES, candidates, identify_and_quantify
from .harvest import ROOT

NPZ = ROOT / "data/eds_test_spectra.npz"
OVERLAPS = {  # wt fractions; what must be reported, what must not
    "MoS2 (S K / Mo L)": ({"Mo": .5994, "S": .4006}, {"Mo", "S"}, {"Pb"}),
    "Mo metal (S K / Mo L)": ({"Mo": 1.0}, {"Mo"}, {"S", "Pb"}),
    "FeS2 (S K / Mo L)": ({"Fe": .4655, "S": .5345}, {"Fe", "S"}, {"Mo", "Pb"}),
    "BaTiO3 (Ti K / Ba L)": ({"Ba": .589, "Ti": .2053, "O": .2057}, {"Ba", "Ti"}, {"V", "Cr"}),
    "TiO2 (Ti K / Ba L)": ({"Ti": .5995, "O": .4005}, {"Ti"}, {"Ba", "V"}),
    "BaSO4 (Ti K / Ba L)": ({"Ba": .5884, "S": .1374, "O": .2742}, {"Ba", "S"}, {"Ti", "Mo", "Pb"}),
    "PbS (Pb M / S K)": ({"Pb": .866, "S": .134}, {"Pb", "S"}, {"Mo"}),
    "Pb metal (Pb M / S K)": ({"Pb": 1.0}, {"Pb"}, {"S", "Mo"}),
    "PbMoO4 (Pb M / Mo L)": ({"Pb": .5643, "Mo": .2613, "O": .1744}, {"Pb", "Mo"}, {"S"}),
}


def draw(g, rng):
    """One composition inside the published range of grade g; the balance element takes the rest."""
    fam, bal, *_ = GRADES[g]
    r = ranges(g)
    c = {e: rng.uniform(lo, hi) / 100 for e, (lo, hi) in r.items()}
    if g == "1100":  # the sheet limits Si plus Fe together
        c["Si"], c["Fe"] = c["Si"] / 2, c["Fe"] / 2
    c[bal] = 1 - sum(c.values())
    return {e: round(max(v, 0), 6) for e, v in c.items() if v > 1e-5}


def simulate(classpath, per_grade=10, seed=1):
    rng = np.random.default_rng(seed)
    jobs = [(f"grade|{g}|{k}", draw(g, rng)) for g in GRADES for k in range(per_grade)]
    jobs += [(f"overlap|{n}|{k}", c) for n, (c, *_) in OVERLAPS.items() for k in range(per_grade)]
    # live charge 60 nA s: several million counts, a normal bulk acquisition
    text = "".join(f"{n}\t20\t60\t" + ",".join(f"{e}={w}" for e, w in c.items()) + "\n" for n, c in jobs)
    out = subprocess.run(["java", "-cp", classpath, "DtsaSpectra"], input=text, capture_output=True, text=True, check=True).stdout
    spec = {ln.split("\t")[0]: np.array(ln.split("\t")[1].split(","), float) for ln in out.splitlines()}
    np.savez_compressed(NPZ, names=[n for n, _ in jobs], compositions=[json.dumps(c) for _, c in jobs],
                        counts=np.array([spec[n] for n, _ in jobs], "u4"), note="SIMULATED with DTSA-II (NIST EPQ library), 20 keV, SDD 130 eV, 40 deg, 10 eV per channel")


def score():
    d = np.load(NPZ)
    rows, over, err = {}, {}, []
    for n, c, y in zip(d["names"], d["compositions"], d["counts"]):
        kind, name, _ = str(n).split("|")
        truth = json.loads(str(c))
        comp, _, _ = identify_and_quantify(y)
        if kind == "grade":
            cand = candidates(comp)
            rows.setdefault(name, []).append(cand)
            tot = sum(v for e, v in truth.items() if e in CANDIDATES)
            err += [(e, 100 * v / tot, comp.get(e, 0)) for e, v in truth.items() if e in CANDIDATES]
        else:
            _, must, no = OVERLAPS[name]
            over.setdefault(name, []).append((must <= set(comp), not (no & set(comp)), comp))
    return rows, over, err


def report():
    rows, over, err = score()
    n = sum(map(len, rows.values()))
    hit = sum(g in c for g, cs in rows.items() for c in cs)
    one = sum(c == [g] for g, cs in rows.items() for c in cs)
    L = ["# EDS matcher on SIMULATED spectra", "",
         f"All spectra here were simulated with DTSA-II (NIST's EPQ library), 20 keV, 130 eV SDD. No measured spectrum is in this test, so the numbers are an upper bound. "
         f"The {n} grade spectra use compositions drawn from the same published ranges the matcher knows, so this checks the physics and the peak separation, not whether real parts stay inside their ranges. The thresholds were set on a different random draw (seed 0) of the same grades and compounds.", "",
         f"- True grade among the grades returned: {hit} of {n}.", f"- True grade returned alone: {one} of {n}.", "",
         "## Overlapping lines", "", "| Test | Right elements found | No false element from the overlap | Typical estimate, wt % (oxygen not counted) |", "|---|---|---|---|"]
    for k, v in over.items():
        L.append(f"| {k} | {sum(a for a, _, _ in v)} of {len(v)} | {sum(b for _, b, _ in v)} of {len(v)} | " + ", ".join(f"{e} {w:.1f}" for e, w in v[0][2].items()) + " |")
    L += ["", "## Error of the standardless estimate", "", "| True amount, wt % | Elements | Median absolute error, wt % | Missed completely |", "|---|---|---|---|"]
    for lo, hi in [(0, .1), (.1, .5), (.5, 2), (2, 10), (10, 100)]:
        q = [(t, m) for _, t, m in err if lo <= t < hi]
        L.append(f"| {lo} to {hi} | {len(q)} | {np.median([abs(t - m) for t, m in q]):.2f} | {100 * np.mean([m == 0 for _, m in q]):.0f} % |")
    L += ["", "## Per grade", "", "| Grade | True grade returned | Usually returned together with |", "|---|---|---|"]
    for g, cs in rows.items():
        others = {}
        for c in cs:
            for o in c:
                others[o] = others.get(o, 0) + 1
        L.append(f"| {g} | {sum(g in c for c in cs)} of {len(cs)} | {', '.join(o for o, k in sorted(others.items(), key=lambda q: -q[1]) if o != g and k >= len(cs) / 2) or 'nothing'} |")
    L += ["", "Carbon is not measured, so plain carbon steels that differ only in carbon (1018 and 1045) cannot be separated by this method at all."]
    (ROOT / "reports/eds_test.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        simulate(sys.argv[1])
    report()
