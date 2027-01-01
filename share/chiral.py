"""Mirror-image forms for the page: python -m share.chiral FOLDER

Writes the published rotations and measured curves of data/chirality/ for share/web/chiral.js, an example, the scores of ident/chiral_test.py, and checks the page's reader against ident/chiral.py.
"""
import json, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path

import numpy as np

from agents.harvest import ROOT
from ident import chiral as C, chiral_test as T

GROUPS = [("Hazardous Substances", "National Library of Medicine", "Hazardous Substances Data Bank, through PubChem", "https://pubchem.ncbi.nlm.nih.gov/", "Published values, cited"),
          ("NCI", "National Cancer Institute", "NCI Investigational Drugs, through PubChem", "https://pubchem.ncbi.nlm.nih.gov/", "Published values, cited")]
CURVES = {"rsos.201963": "Circular dichroism of amino acids and L/D mixtures, read off the figures", "22236481": "Circular dichroism of benzoin, both forms", "7875469": "Vibrational circular dichroism of terpenes"}
JS = r"""
const fs=require('fs');require(process.argv[2]);const A=new Chiral(JSON.parse(fs.readFileSync(process.argv[3]))),r=[];
for(const q of JSON.parse(fs.readFileSync(process.argv[4]))){try{const v=q.k==='rotation'?A.rotation(q.m,q):q.k==='column'?A.column(q.peaks,q.standards):A.curve(q.k,q.x,q.y,q.m);r.push([v.answer,v.answer?v.form:null,v.answer&&v.share||null,v.answer&&v.span||null,!!v.racemate])}catch(e){r.push('error')}}
fs.writeFileSync(process.argv[5],JSON.stringify(r));
"""


def write(out):
    M, Y = C.library(); own = sorted({f"{r['source']}|{r['reference']}|{r['url']}" for r in C.table()}); rows = []
    for r in C.table():
        rows.append(dict(name=r["name"], mirror=r["mirror_name"], key=r["inchikey"], mkey=r["mirror_inchikey"], v=r["rotation"], sol=r["solvent"], src=own.index(f"{r['source']}|{r['reference']}|{r['url']}")))
    curves = [dict(name=m["name"], mirror=m["mirror_name"], key=m["inchikey"], mkey=m["mirror_inchikey"], kind=m["kind"], authors=m["authors"], title=m["source"], url=m["url"], licence=m["licence"],
                   y=[None if not np.isfinite(v) else float(f"{v:.5g}") for v in y[:len(C.AXIS[m["kind"]])]]) for m, y in zip(M, Y)]
    d = dict(rotations=rows, cited=[dict(zip(("source", "reference", "url"), v.split("|"))) for v in own], curves=curves, codes=C.CODES, solvents=[n for n in dict.fromkeys([n for n, _ in C.SOLVENTS] + [r["solvent"] for r in C.table()]) if n != "not stated" and any(r["solvent"] == n for r in C.table())],
             axis={k: [float(v[0]), float(v[-1]), float(v[1] - v[0])] for k, v in C.AXIS.items()})
    (out / "chiral.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
    t = json.loads((C.DATA / "test_curves.json").read_text()); m = next(m for m in t["mixtures"] if m["molecule"] == "methionine" and m["L"] == 80)
    (out.parent / "examples/amino_acid_cd.csv").write_text("wavelength (nm),CD signal\n" + "\n".join(f"{x:g},{y:.5g}" for x, y in zip(T.GRID, m["y"]) if x >= 195) + "\n")
    print("rotations", len(rows), "curves", len(curves), (out / "chiral.json").stat().st_size, "example", m["molecule"], m["L"], "% L", m["mM"], "mM")


def scores():
    """From ident/chiral_test.py. `wrong` is the number that matters: a refusal costs a measurement, a wrong form costs more."""
    def n(rows, i):
        c = Counter(r[i] for r in rows); return dict(cases=len(rows), right=c["right"], wrong=c["wrong"])
    bad, tried = T.impostors()
    s = dict(rotation=n(T.rotations()[::2], 3), samples=n(T.samples(), 3), mixtures=n(T.mixtures(), 3), unnamed=n(T.unnamed(), 1), impostors=dict(cases=tried, wrong=bad), molecules=len({r["inchikey"] for r in C.table()}))
    (ROOT / "share/chiral_scores.json").write_text(json.dumps(s, indent=1)); print(s)


def check(out):
    Q, want, rng = [], [], np.random.default_rng(0); names = sorted({r["name"] for r in C.table()}); sol = sorted({r["solvent"] for r in C.table()} - {"not stated"})
    def ask(q, f):
        try:
            v = f(); a = v["answer"] != "ABSTAIN"; want.append([a and v["answer"], v["form"] if a else None, v.get("share") if a else None, v.get("share_range") if a else None, bool(v.get("racemate"))])
        except ValueError:
            want.append("error")
        Q.append(q)
    for r in C.table():
        for f in (1, -1, .6, -.3, .05, 1.5):
            v = round(r["rotation"] * f, 2); ask(dict(k="rotation", m=r["name"], value=v, solvent=r["solvent"]), lambda: C.rotation(r["name"], v, at=dict(solvent=r["solvent"])))
        ask(dict(k="rotation", m=r["inchikey"][:14], value=r["rotation"], solvent=r["solvent"]), lambda: C.rotation(r["inchikey"][:14], r["rotation"], at=dict(solvent=r["solvent"])))
    for _ in range(600):
        m, s, a, c = str(rng.choice(names)), str(rng.choice(sol)), round(float(rng.normal(0, 3)), 2), round(float(rng.uniform(.2, 10)), 2)
        ask(dict(k="rotation", m=m, angle=a, c=c, path=1, solvent=s), lambda: C.rotation(m, angle=a, at=dict(solvent=s, c=c, path=1.)))
        ask(dict(k="rotation", m="ibuprofen", value=10 * a, solvent=s, reference=54.5), lambda: C.rotation("ibuprofen", 10 * a, at=dict(solvent=s), reference=54.5, reference_form="the pure form"))
    M, Y = C.library()
    for m, y in zip(M, Y):
        g = C.AXIS[m["kind"]]; y = y[:len(g)]; ok = np.isfinite(y)
        for s in (1, -1, .5):
            z = s * y[ok] + (abs(s) < 1) * rng.normal(0, np.std(y[ok]) * .7, ok.sum())
            for who in (m["name"], None, M[int(rng.integers(len(M)))]["name"]):
                ask(dict(k=m["kind"], x=g[ok].tolist(), y=z.tolist(), m=who), lambda: C.curve(m["kind"], g[ok], z, who))
    for _ in range(300):
        a = rng.uniform(0, 100); t = rng.normal([10.2, 12.4], .2); p = f"{t[0]:.2f}={a:.1f},{t[1]:.2f}={100 - a:.1f}"; s = str(rng.choice(["L=10.2,D=12.5", "L=10.2", "R=10.1;S=12.4"]))
        ask(dict(k="column", peaks=p, standards=s), lambda: C.chiral_hplc(p, s))
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); (t / "run.js").write_text(JS); (t / "in.json").write_text(json.dumps(Q)); subprocess.run(["node", t / "run.js", ROOT / "share/web/chiral.js", out / "chiral.json", t / "in.json", t / "out.json"], check=True); got = json.loads((t / "out.json").read_text())
    def same(a, b):
        if "error" in (a, b): return a == b
        g = (a[0] or "").startswith("an amino acid in the")      # the page words this one shorter
        return (g and b[0] and a[1] == b[1]) or ((a[0] or None) == b[0] and a[1:2] == b[1:2] and a[3:] == b[3:] and abs((a[2] or 0) - (b[2] or 0)) < .11)
    bad = [(q if len(str(q)) < 300 else q["m"], a, b) for q, a, b in zip(Q, want, got) if not same(a, b)]
    print("the page's reader against the tool:", len(Q) - len(bad), "of", len(Q), "the same;", sum(a != "error" and bool(a[0]) for a in want), "with an answer"); [print("  ", *b) for b in bad[:12]]
    return bad


def sources():
    rows = []
    for (s, u), n in Counter((r["source"], r["url"]) for r in C.table()).items():
        g = next((g for g in GROUPS if s.startswith(g[0])), None)
        rows.append(dict(id=f"rotation|{s}", authors=g[1] if g else "European Union" if "231/2012" in s or s.startswith("EU") else "European Food Safety Authority" if "EFSA" in s else s.split(",")[0], title=(g[2] if g else s) + " (optical rotation)", url=g[3] if g else u, licence=g[4] if g else "Published values, cited", n=n, use="Model", why=""))
    for (a, s, u, l), n in Counter((m["authors"], m["source"], m["url"], m["licence"]) for m in C.library()[0]).items():
        rows.append(dict(id=f"curves|{u}", authors=a, title=next(v for q, v in CURVES.items() if q in u), url=u, licence=l.replace("CC BY ", "CC-BY-"), n=n, use="Model", why=""))
    return rows


if __name__ == "__main__":
    out = Path(sys.argv[1]); write(out); scores(); sys.exit(bool(check(out)))
