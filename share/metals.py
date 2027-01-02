"""Metals from a powder pattern, for the page: python -m share.metals FOLDER

Tables of ident/alloy.py -> FOLDER/metals.json: cells measured and published in the Crystallography Open Database (CC0), cell ranges of alloy families, the lines of each simple structure. No pattern is stored.
Then the page's engine (share/web/metals.js) against ident/alloy.py on measured patterns, without and with the elements, and its own scores -> share/metals_scores.json. The patterns are those of
reports/metals_card.md, so they are no unseen test.
"""
import json, multiprocessing, os, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np, pandas as pd, xraydb

from agents.harvest import OUT, ROOT
from ident import alloy, special
from ident.phase import composition

TUBES = np.array(list(alloy.TUBES.values()))


def tables():
    V = alloy._volumes(); t = alloy.cells(); mass = {}
    for z in range(1, 96):
        mass[xraydb.atomic_symbol(z)] = round(float(xraydb.atomic_mass(z)), 4)
    fam = [dict(family=f["family"], structure=f["structure"], a=[float(f["a_min"]), float(f["a_max"])], ca=[float(f["ca_min"]), float(f["ca_max"])] if f["ca_min"] else None, main=f["main"].split(), needs=f["needs"].split()) for f in alloy._families()]
    return dict(cells=[dict(s=s, a=a, c=None if s in ("fcc", "bcc", "B2") else c, of={e: round(float(v), 5) for e, v in composition(f).items()}) for s, f, a, c in zip(t.structure, t.formula, t.a, t.c)], families=fam,
                lines={k: dict(hkl=h.astype(int).tolist(), I=[float(f"{v:.7g}") for v in i]) for k, (h, i) in alloy.LINES.items()}, omega=[float(f"{d:.9g}") for d, _ in special.OMEGA], volumes={e: round(float(v), 5) for e, v in V.items()}, mass=mass)


def patterns():
    out = []
    for f in sorted(OUT.glob("metal_*.parquet")):
        d = pd.read_parquet(f); d = d[(d.measurement_type == "xrd") & ~d.simulated_flag]
        for r in d.iloc[np.unique(np.linspace(0, len(d) - 1, min(len(d), 4)).astype(int))].itertuples():      # at most four of one deposit: many are near copies
            c = json.loads(r.conditions); lam = c.get("wavelength_A")
            if c.get("probe") != "X-ray" or not lam or np.abs(TUBES / lam - 1).min() > .004:
                continue
            comp = c.get("composition"); comp = json.loads(comp) if isinstance(comp, str) and comp.startswith("{") else comp or {}
            out.append(dict(id=r.record_id, source=r.source_id, x=[float(v) for v in r.axis], y=[float(v) for v in getattr(r, "values")], lam=float(TUBES[np.abs(TUBES / lam - 1).argmin()]), el=sorted(e for e, v in comp.items() if v), matrix=c.get("matrix") or "", layer=bool(c.get("surface_layer"))))
    return out


def one(q):
    out = []
    for el in (None, q["el"] or None):
        try:
            r = alloy.identify(q["x"], q["y"], q["lam"], el); s = [k for k in r["special"]]
            out.append(dict(answer=None if r["answer"] == "ABSTAIN" else r["answer"], special=[k["kind"] for k in s], phases=[[f["structure"], f["a"]] for f in r["phases"]], families=r["phases"][0]["families"] if r["phases"] else [], dissolved=[k["at_pct"] for k in r.get("dissolved", [])]))
        except ValueError as e:
            out.append(dict(error=str(e)))
    return out


def main(out):
    out = Path(out); (out / "metals.json").write_text(json.dumps(tables(), separators=(",", ":")))
    Q = patterns(); print(len(Q), "patterns of", len({q["source"] for q in Q}), "deposits")
    keep = ROOT / "cache/share_metals.json"; key = [q["id"] for q in Q]
    if keep.exists() and (k := json.loads(keep.read_text()))["key"] == key:
        want = k["want"]
    else:
      with ProcessPoolExecutor(4, multiprocessing.get_context("spawn")) as ex:
        want = list(ex.map(one, Q, chunksize=4))
      keep.parent.mkdir(exist_ok=True); keep.write_text(json.dumps(dict(key=key, want=want)))
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "q.json").write_text(json.dumps(Q))
        js = "const fs=require('fs'),[,w,o,t]=process.argv;require(w+'/metals.js');const M=new Metals(JSON.parse(fs.readFileSync(o+'/metals.json'))),Q=JSON.parse(fs.readFileSync(t+'/q.json')),s=Date.now();const r=Q.map(q=>[null,q.el.length?new Set(q.el):null].map(el=>{try{const v=M.identify(q.x,q.y,q.lam,el);return{answer:v.answer,special:v.special.map(k=>k.kind),phases:v.phases.map(f=>[f.structure,f.a]),families:v.phases[0]?.families||[],dissolved:v.dissolved.map(k=>k.at)}}catch(e){return{error:e.message}}}));console.log(JSON.stringify({r,ms:(Date.now()-s)/Q.length/2}))"
        run = subprocess.run(["node", "-e", js, str((ROOT / "share/web").resolve()), str(out.resolve()), t], capture_output=True, text=True)
        if run.returncode:
            sys.exit(run.stderr[-2000:])
        got = json.loads(run.stdout)
    same = n = cells = 0; gap = []
    for q, a, b in zip(Q, want, got["r"]):
        for k, (u, v) in enumerate(zip(a, b)):
            n += 1; ok = ("error" in u) == ("error" in v) and all(u.get(f) == v.get(f) for f in ("answer", "special", "families")); same += ok
            if "phases" in u and "phases" in v and [p[0] for p in u["phases"]] == [p[0] for p in v["phases"]]:
                gap += [abs(p[1] - r[1]) for p, r in zip(u["phases"], v["phases"])]
            if not ok:
                print(q["id"], ["alone", "elements"][k], {f: (u.get(f), v.get(f)) for f in ("answer", "special", "families", "phases", "error") if u.get(f) != v.get(f)})
    kin = lambda s: "bcc" if s == "B2" else s
    s = dict(patterns=len(Q), deposits=len({q["source"] for q in Q}), same=same, compared=n)
    for k, name in enumerate(("alone", "elements")):
        rows = [(q, b[k]) for q, b in zip(Q, got["r"]) if q["matrix"] in ("fcc", "bcc", "hcp", "B2", "bct") and not q["layer"] and (k == 0 or q["el"])]; named = [(q, b) for q, b in rows if b.get("answer")]
        s[name] = dict(patterns=len(rows), deposits=len({q["source"] for q, _ in rows}), named=len(named) / len(rows), right_when_named=float(np.mean([kin(b["phases"][0][0]) == kin(q["matrix"]) for q, b in named])))
    print(f"{same} of {n} answers alike; cells apart: median {np.median(gap):.5f}, largest {max(gap):.4f} A; {got['ms']:.0f} ms each"); print(s)
    (ROOT / "share/metals_scores.json").write_text(json.dumps(s, indent=1))
    return n - same


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]) > 30)
