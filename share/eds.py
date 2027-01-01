"""Elements from a raw EDS spectrum, for the page: python -m share.eds FOLDER

Line energies, yields and absorption from xraylib's published tables -> FOLDER/eds.json. Nothing is trained and no spectrum is stored.
Then the page's engine (share/web/eds.js) against agents/eds.py and ident/eds_file.py on measured spectra of NIST, one for each material, detector and voltage.
"""
import json, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np, pandas as pd, xraylib as xl

from agents import eds
from agents.harvest import OUT, ROOT
from ident import eds_file

LOW, HIGH = .2, 41.
SHELLS = dict(K=xl.K_SHELL, L1=xl.L1_SHELL, L2=xl.L2_SHELL, L3=xl.L3_SHELL, M1=xl.M1_SHELL, M2=xl.M2_SHELL, M3=xl.M3_SHELL, M4=xl.M4_SHELL, M5=xl.M5_SHELL)
LINES = dict(K=eds._K, **{n: l for n, _, l in eds._L + eds._M})


def element(el):
    z = xl.SymbolToAtomicNumber(el); g = lambda f, *a: eds._try(f, z, *a)
    edges = [e for e in (g(xl.EdgeEnergy, s) for s in range(0, 20)) if LOW < e < HIGH]
    E = np.unique(np.r_[np.geomspace(LOW, HIGH, 200), [e * (1 - 1e-6) for e in edges], [e * (1 + 1e-6) for e in edges]])
    return dict(Z=z, A=xl.AtomicWeight(z), wanted=int(el in eds.WIDER), edges={n: g(xl.EdgeEnergy, SHELLS[n]) for n in LINES}, yields={n: g(xl.FluorYield, SHELLS[n]) for n in LINES}, coster=[g(xl.CosKronTransProb, t) for t in (xl.FL12_TRANS, xl.FL13_TRANS, xl.FL23_TRANS)],
                lines={n: [[g(xl.LineEnergy, k), g(xl.RadRate, k)] for k in v] for n, v in LINES.items()}, E=[float(f"{v:.9g}") for v in E], mu=[round(float(np.log(xl.CS_Total(z, v))), 4) for v in E])


def one(a):
    y, kv = a
    found, doubtful, _ = eds.identify_and_quantify(y, e0=kv, fit_detector=True, elements=eds.WIDER)
    sure, maybe = eds_file.split(found, doubtful, kv, y)
    return dict(sure=sure, maybe=sorted(maybe), found=found)


def main(out, n=1000):
    out = Path(out)
    (out / "eds.json").write_text(json.dumps(dict(source="xraylib", elements={e: element(e) for e in dict.fromkeys([*eds.WIDER, "Si"])}), separators=(",", ":")))
    d = pd.read_parquet(OUT / "eds_nist.parquet", columns=["material_raw", "conditions", "instrument", "axis", "values"]); d["kv"] = d.conditions.map(lambda c: json.loads(c)["beam_kV"])
    d = d.drop_duplicates(["material_raw", "instrument", "kv"]); d = d.sample(min(n, len(d)), random_state=0)
    with tempfile.TemporaryDirectory() as t:
        ask = []
        for i, r in enumerate(d.itertuples()):
            f = Path(t) / f"{i}.msa"; f.write_text(f"#FORMAT : EMSA/MAS Spectral Data File\n#SIGNALTYPE : EDS\n#XUNITS : keV\n#DATATYPE : XY\n#BEAMKV : {r.kv}\n" + "".join(f"{x:.5f}, {y:.3f}\n" for x, y in zip(r.axis, getattr(r, "values"))))
            y, kv = eds_file.read(f); ask.append((y, kv or 20.))
        with ProcessPoolExecutor(4) as ex:
            want = list(ex.map(one, ask))
        js = "const fs=require('fs'),[,,w,o,t,n]=process.argv;require(w+'/eds.js');const A=new Eds(JSON.parse(fs.readFileSync(o+'/eds.json')));const t0=Date.now();const r=[];for(let i=0;i<+n;i++){const q=Eds.read(fs.readFileSync(t+'/'+i+'.msa','utf8'));let v;try{v=A.identify(q)}catch(e){v={error:e.message}}r.push(v)}console.log(JSON.stringify({r,ms:(Date.now()-t0)/n}))"
        (Path(t) / "r.js").write_text(js)
        got = json.loads(subprocess.run(["node", f"{t}/r.js", str((ROOT / "share/web").resolve()), str(out.resolve()), t, str(len(ask))], capture_output=True, text=True, check=True).stdout)
    same = 0; off = []
    for r, a, b in zip(d.itertuples(), want, got["r"]):
        ok = a["sure"] == b.get("sure") and a["maybe"] == sorted(b.get("maybe", [])); same += ok
        off += [abs(a["found"][e] - b["found"].get(e, 0)) for e in a["found"]] if "found" in b else [99]
        if not ok:
            print(r.material_raw, r.kv, a, {k: b.get(k) for k in ("sure", "maybe", "found", "error")})
    print(f"{same} of {len(ask)} spectra read alike; weight % apart: median {np.median(off):.3f}, largest {max(off):.2f}; {got['ms']:.0f} ms each")
    usable = lambda c, kv: [e for e, w in c.items() if w >= eds_file.SURE and e in eds.WIDER and eds_file.main_line(e, kv)]
    d["comp"] = d.conditions.map(lambda c: json.loads(c).get("composition_wt_pct")); rows = [(r.comp, r.kv, b) for r, b in zip(d.itertuples(), got["r"]) if isinstance(r.comp, dict)]
    hit = [(e in b.get("sure", []), e in b.get("sure", []) + b.get("maybe", [])) for c, kv, b in rows for e in usable(c, kv)]; wrong = [any(e not in c for e in b.get("sure", [])) for c, _, b in rows]
    s = dict(spectra=len(rows), materials=int(d.material_raw[d.comp.notna()].nunique()), elements=len(hit), sure=float(np.mean([h[0] for h in hit])), sure_or_maybe=float(np.mean([h[1] for h in hit])), false_sure=float(np.mean(wrong)), same=same, compared=len(ask))
    print(s); (ROOT / "share/eds_scores.json").write_text(json.dumps(s, indent=1))
    return len(ask) - same


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]) > 15)
