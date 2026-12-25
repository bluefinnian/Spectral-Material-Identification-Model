"""Phase search and crystal system on opXRD's measured patterns: python -m ident.phase_measured

Truth comes from the depositors. Phase: formula, and the space group or the shape of the cell. Library rows made from opXRD's own cells are left out, since they are the
answers. Other rows can still come from the same published structure, sometimes refined on the very pattern tested, so agreement in cell size is better here than on a
new sample. A pattern whose phase the library lacks should end in ABSTAIN. Each pattern is tried without and with its elements given, as EDS or XRF would give them.
Every fifth pattern was used while the code was written ("tried" below); the scores are of the others.
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np, pandas as pd

from agents.harvest import OUT, ROOT

from . import crystal, phase

CU = 1.54184
LIB = None


def patterns():
    d = pd.read_parquet(OUT / "opxrd.parquet", columns=["record_id", "sample_id", "conditions", "axis", "values"])
    for n, r in enumerate(d.itertuples()):
        c = json.loads(r.conditions); p = c.get("phases") or []
        if len(p) != 1 or not c.get("wavelength_A"):
            continue
        s = np.sin(np.radians(np.asarray(r.axis, float) / 2)) * CU / c["wavelength_A"]
        k = (s > 0) & (s < 1)
        yield dict(record_id=r.record_id, group=r.sample_id.split("/")[1].split("-")[0], tried=n % 5 == 0, x=2 * np.degrees(np.arcsin(s[k])), y=np.asarray(r.values, float)[k], **{q: p[0].get(q) for q in ("formula", "space_group", "lattice", "crystal_system")})


def volume(lattice):
    a, b, c, al, be, ga = (float(v) for v in str(lattice).strip("()").split(","))
    u, v, w = np.cos(np.radians([al, be, ga]))
    return a * b * c * np.sqrt(max(1 - u * u - v * v - w * w + 2 * u * v * w, 0))


HEX = {"trigonal": "hexagonal or trigonal", "hexagonal": "hexagonal or trigonal", "rhombohedral": "hexagonal or trigonal"}


def right(info, comp, sg, vol, system):
    if .5 * sum(abs(info["comp"].get(k, 0) - comp.get(k, 0)) for k in {*info["comp"], *comp}) >= .05:
        return False
    if sg is not None:
        return int(info["space_group"]) == sg
    if HEX.get(info["crystal_system"], info["crystal_system"]) != system:
        return False
    r = info["volume"] / vol                       # without a space group the cell decides: same volume, or a simple multiple of it (centred and primitive cells)
    return min(abs(r * m - 1) for m in (.25, 1 / 3, .5, 1, 2, 3, 4)) < .03


def relative(c, comp, system):
    """The named phase is a near relative of the true one: at most a fifth of the atoms differ and the crystal system is the same."""
    b, s = phase.composition(c["formula"]), HEX.get(c["crystal_system"], c["crystal_system"])
    return bool(.5 * sum(abs(b.get(k, 0) - comp.get(k, 0)) for k in {*b, *comp}) < .2 and (system is None or s == system))


def one(r):
    out = {k: r[k] for k in ("record_id", "group", "tried", "formula", "crystal_system")}
    x = r["x"][(r["x"] > 5) & (r["x"] < 90)]
    if len(x) < 200 or x[-1] - x[0] < 15:
        return out | dict(error="under 15 degrees between 5 and 90 on the Cu scale")
    if r["crystal_system"]:
        a = crystal.from_pattern(r["x"], r["y"])
        out |= dict(system=a["answer"], system_best=a["candidates"][0]["system"] if a["candidates"] else None)
    if r["formula"] and (r["lattice"] or r["space_group"]):
        comp = phase.composition(r["formula"])
        sg, vol = int(r["space_group"]) if r["space_group"] else None, volume(r["lattice"]) if r["lattice"] else None
        ok = {q["library_id"] for q in LIB.info if right(q, comp, sg, vol, r["crystal_system"])}
        out |= dict(in_library=len(ok), truth_id=min(ok) if ok else "", elements=" ".join(comp))
        for name, el in (("", None), ("_elements", list(comp))):
            m = phase.identify(r["x"], r["y"], LIB, el)
            hit = [c["reference"].split(" ")[1] in ok for c in m["candidates"]]
            out |= {"answer" + name: m["answer"], "rank" + name: hit.index(True) + 1 if any(hit) else 0, "possible" + name: len(m["possible"]), "tried_structures" + name: m.get("structures_tried"),
                    "best" + name: m["candidates"][0]["formula"] if m["candidates"] else None, "reason" + name: m["reason"],
                    "relative" + name: relative(m["candidates"][0], comp, r["crystal_system"]) if m["candidates"] else None, "log_odds" + name: m["candidates"][0]["log_odds"] if m["candidates"] else None}
    return out


def main(part="scored", workers=2):
    global LIB
    LIB = phase.Library(leave_out=("opxrd",))
    R = [r for r in patterns() if (r["crystal_system"] or r["formula"]) and r["tried"] == (part == "tried")]
    with ProcessPoolExecutor(workers) as ex:       # forked, so the library is shared
        t = pd.DataFrame(ex.map(one, R, chunksize=4))
    if "error" in t:
        print(int(t.error.notna().sum()), "patterns too short to use")
        t = t[t.error.isna()].drop(columns="error").reset_index(drop=True)
    return t


def summary(t):
    rows, q = [], t[t.crystal_system.notna()]
    for g, d in [("all", q), *q.groupby("group")]:
        a = d.system != "ABSTAIN"
        rows.append(dict(test="crystal system", patterns_from=g, given="line positions", phase_in_library="", patterns=len(d), answered=int(a.sum()), right=int((a & (d.system == d.crystal_system)).sum()), best_guess_right=int((d.system_best == d.crystal_system).sum())))
    p = t[t.in_library.notna()]
    for s, given in (("", "lines only"), ("_elements", "lines and elements")):
        for inside in (True, False):
            d = p[(p.in_library > 0) == inside]; a = d["answer" + s] != "ABSTAIN"
            rows.append(dict(test="phase", patterns_from="all", given=given, phase_in_library="yes" if inside else "no", patterns=len(d), answered=int(a.sum()), right=int((a & (d["rank" + s] == 1)).sum()), near_relative=int((a & (d["rank" + s] != 1) & d["relative" + s].fillna(False).astype(bool)).sum()),
                             best_guess_right=int((d["rank" + s] == 1).sum()), in_first_five=int(d["rank" + s].between(1, 5).sum())))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    import multiprocessing as mp, sys
    mp.set_start_method("fork")
    part = sys.argv[1] if len(sys.argv) > 1 else "scored"
    t = main(part, workers=3)
    s = summary(t)
    if part == "scored":
        t.to_csv(ROOT / "results/phase_measured_vs_SIMULATED.csv", index=False); s.to_csv(ROOT / "results/phase_measured_summary.csv", index=False)
    print(s.to_string())
