"""Does the page give the same answer as the Python tool? python -m share.check FOLDER [infrared raman xrd]

Raw curves of the corpus go through both: ident/ with the shareable model, and share/web/engine.js under Node. Prints the largest differences.
"""
import json, pickle, subprocess, sys, tempfile
from pathlib import Path

import numpy as np, pandas as pd, pyarrow.parquet as pq

from agents.harvest import OUT, ROOT

from ident import minerals, nitrile, phase
from ident.preprocess import process

JS = r"""
const fs=require('fs');require(process.argv[2]);const [,,,dir,ch,inn,out]=process.argv;
const meta=JSON.parse(fs.readFileSync(`${dir}/${ch}.json`)),b=fs.readFileSync(`${dir}/${ch}.bin`),buf=b.buffer.slice(b.byteOffset,b.byteOffset+b.length);
const E=ch==='xrd'?new Engine.Diffraction(meta,buf):new Engine.Channel(meta,buf),r=[];let t=Date.now();
for(const q of JSON.parse(fs.readFileSync(inn))){try{
 if(ch==='xrd'){const o=Engine.observed(q.x,q.y,q.wavelength),a=E.identify(o,{elements:q.elements&&new Set(q.elements)});r.push({n:o.T.length,answer:a.answer,ranked:a.ranked.map(c=>[c.formula,c.odds])})}
 else{const p=E.prepare(q.x,q.y,q.kind),a=E.identify(p);r.push({X:Array.from(p.X),z:p.z,model:a.model,search:a.search,top:a.top,answer:a.answer,best:a.best,nearer:a.nearer,files:a.onFile.slice(0,5).map(c=>[c.name,c.likeness])})}
}catch(e){r.push({error:e.message})}}
fs.writeFileSync(out,JSON.stringify(r));console.error((Date.now()-t)/r.length+' ms each');
"""


def node(folder, channel, queries):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); (t / "run.js").write_text(JS); (t / "in.json").write_text(json.dumps(queries))
        subprocess.run(["node", t / "run.js", ROOT / "share/web/engine.js", folder, channel, t / "in.json", t / "out.json"], check=True)
        return json.loads((t / "out.json").read_text())


def raw(channel, n, seed=1):
    g = pd.read_csv(ROOT / f"splits/grouped_{channel}.csv", low_memory=False)
    g = g.groupby("source_id").sample(1, random_state=seed)
    g = g.sample(min(n, len(g)), random_state=seed)
    return [pq.read_table(OUT / f"{r.source_id}.parquet", filters=[("record_id", "=", r.record_id)]).to_pylist()[0] for r in g.itertuples()]


def spectra(folder, channel, n=80):
    b = pickle.loads((ROOT / f"cache/share_{channel}.pkl").read_bytes())
    f, cal, far = b["f"], b["cal"], b["far"]
    R = raw(channel, n)
    # the tool reads per cent or fraction by itself from a file; here the corpus says which it is, so that only the arithmetic is compared
    J = node(folder, channel, [dict(x=r["axis"], y=r["values"], kind="transmittance" if "transmittance %" in str(r["value_kind"]) else "absorbance") for r in R])
    worst, same = dict(curve=0., model=0., search=0., top=0., likeness=0.), []
    for r, j in zip(R, J):
        try:
            X, M = process(r["axis"], r["values"], channel, r["value_kind"])
        except ValueError as e:
            assert "error" in j, (r["record_id"], e, j); continue
        assert "error" not in j, (r["record_id"], j)
        q = f.raw(X[None], M[None]); z = nitrile.strength(r["axis"], r["values"], r["value_kind"])
        P, S = (nitrile.reweigh(cal.proba(q, m), f.classes, channel, z)[0] for m in ("model", "search"))
        _, _, _, _, new = cal.decide(q, "model", classes=f.classes)
        from ident.channels import thin
        k = P.argmax(); near = far.closer(X[None], M[None], [f.classes[k]], q["top"])[0]
        ok = (1 - P <= cal.q["model"]).sum() == 1 and not new[0] and not thin(f.classes, k) and S.argmax() == k and not near
        names = far.find(X, M, None, 5, False, minerals.curve(r["axis"], r["values"], channel, r["value_kind"]))
        for key, d in dict(curve=np.abs(X - j["X"]).max(), model=np.abs(P - j["model"]).max(), search=np.abs(S - j["search"]).max(), top=abs(q["top"][0] - j["top"]), likeness=max([abs(a["likeness"] - c[1]) for a, c in zip(names, j["files"])], default=0)).items():
            worst[key] = max(worst[key], float(d))
        same.append((f.classes[k] if ok else None) == j["answer"])
    print(channel, len(same), "spectra;", sum(same), "same decision; largest differences", {k: round(v, 4) for k, v in worst.items()})
    return worst, same


def diffraction(folder, n=24):
    R = raw("xrd", n); lib = phase.library(); same = first = near = 0; Q = []
    for r in R:
        lam = float(json.loads(r["conditions"] or "{}").get("wavelength_A") or 1.54184)
        x = np.asarray(r["axis"], float); q = np.sin(np.radians(x / 2)) * 1.54184 / lam; k = (q > 0) & (q < 1)
        Q.append((2 * np.degrees(np.arcsin(q[k])), np.asarray(r["values"], float)[k]))
    J, used = node(folder, "xrd", [dict(x=x.tolist(), y=y.tolist()) for x, y in Q]), 0
    for (x, y), j in zip(Q, J):
        a = phase.identify(x, y, lib)
        if "error" in j or not a["candidates"]:
            assert not a["candidates"], j; continue
        used += 1; first += a["candidates"][0]["formula"] == j["ranked"][0][0]; same += (a["answer"] == "ABSTAIN") == (j["answer"] is None); near = max(near, abs(a["candidates"][0]["log_odds"] - j["ranked"][0][1]))
    print("xrd", used, "patterns;", first, "same first phase;", same, "same decision; largest difference in log odds", round(near, 3))


if __name__ == "__main__":
    for c in sys.argv[2:] or ("infrared", "raman", "xrd"):
        diffraction(sys.argv[1]) if c == "xrd" else spectra(sys.argv[1], c)
