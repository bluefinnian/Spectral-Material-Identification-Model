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
const meta=JSON.parse(fs.readFileSync(`${dir}/${ch}.json`));
if(ch==='mass'){(async()=>{const M=new Engine.Mass(meta,f=>{const b=fs.readFileSync(`${dir}/mass/${f}`);return b.buffer.slice(b.byteOffset,b.byteOffset+b.length)}),r=[];let t=Date.now();
 for(const q of JSON.parse(fs.readFileSync(inn))){const a=await M.identify(M.prepare(q.x,q.y),q);r.push({answer:a.answer,ranked:a.ranked.map(c=>[c.S.molecules[c.S.p.molecule[c.row]][3],c.score,c.features])})}
 fs.writeFileSync(out,JSON.stringify(r));console.error((Date.now()-t)/r.length+' ms each')})();return}
if(ch==='alloys'){const A=new Engine.Alloys(meta);fs.writeFileSync(out,JSON.stringify(JSON.parse(fs.readFileSync(inn)).map(c=>{const v=A.rank(c.c,c.i,c.all,c.own);return [v.answer,v.total,v.next&&v.next.element,v.grades.slice(0,10).map(g=>[g.name,g.share??null,g.also])]})));return}
const b=fs.readFileSync(`${dir}/${ch}.bin`),buf=b.buffer.slice(b.byteOffset,b.byteOffset+b.length);
const E=ch==='xrd'?new Engine.Diffraction(meta,buf):ch==='dsc'||ch==='tga'?new Engine.Thermal(meta,buf):new Engine.Channel(meta,buf),r=[];let t=Date.now();
for(const q of JSON.parse(fs.readFileSync(inn))){try{
 if(ch==='xrd'){const o=Engine.observed(q.x,q.y,q.wavelength),a=E.identify(o,{elements:q.elements&&Engine.known(Object.fromEntries(q.elements.map(e=>[e,null])),true)});r.push({n:o.T.length,answer:a.answer,ranked:a.ranked.map(c=>[c.formula,c.odds])})}
 else if(ch==='dsc'||ch==='tga'){const p=E.prepare(q.x,q.y,q),a=E.identify(p);r.push({X:Array.from(p.X),Z:p.Z.map(v=>isNaN(v)?null:v),cool:!!p.cool,read:p.read,model:a.model,search:a.search,top:a.top,answer:a.answer})}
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


def heat(folder, name, n=150, seed=1):
    """DSC and TGA curves of the corpus, without what the page doesn't ask for (mass and rate) and with the exotherm direction where the source states it."""
    from ident import thermal
    from .thermal import BUNDLE, UNREAD, answers
    b = pickle.loads(BUNDLE.read_bytes())[name]; f, cal = b["f"], b["cal"]
    ids = b["source"].groupby(b["source"]).sample(3, replace=True, random_state=seed).index.unique()
    ids = pd.Series(ids).sample(min(n, len(ids)), random_state=seed)
    R = [pq.read_table(OUT / f"{i.split(':')[0]}.parquet", filters=[("record_id", "=", i)]).to_pylist()[0] for i in ids]
    R = [(np.asarray(r["axis"], float), np.asarray(r["values"], float), json.loads(r["conditions"] or "{}")) for r in R]
    want = lambda c: str(c.get("exotherm_direction") or "").lower() if str(c.get("exotherm_direction") or "").lower() in ("up", "down") else "auto"
    R = [(x[k], y[k], c) for x, y, c in R for k in [np.isfinite(x) & np.isfinite(y)]]
    J = node(folder, name, [dict(x=x.tolist(), y=y.tolist(), exo=want(c)) for x, y, c in R])
    worst, same, odd = dict(curve=0., numbers=0., model=0., search=0., top=0.), [], 0
    for (x, y, c), j in zip(R, J):
        way = "cooling" if np.median(np.diff(x)) < 0 else "heating"
        try:
            r = thermal.process_dsc(x, y, "", dict(exotherm_direction=want(c), segment=way)) if name == "dsc" else thermal.process_tga(x, y)
        except ValueError as e:
            assert "error" in j, (str(e), j); continue
        if "error" in j:
            odd += 1; print("page only:", j["error"]); continue
        S = pd.DataFrame([r["scalars"]])
        X = thermal.blur(r["X"][None]) if name == "dsc" else r["X"][None]
        Z = thermal.model_inputs(X, S) if name == "dsc" else thermal.tga_inputs(X, S)
        if name == "dsc":
            Z[:, UNREAD] = np.nan; h = X.shape[1] // 2; shown = X[0, h:] if j["cool"] else X[0, :h]
        else:
            shown = X[0]
        d = np.abs(shown - j["X"]).max()
        if d > .05:             # a file with several ramps: the page reads the last heating, the corpus had the curve as one
            odd += 1; continue
        q = f.raw(X, r["M"][None], Z)
        _, best, ok = answers(cal, q, f.classes)
        P, V = cal.proba(q, "model")[0], cal.proba(q, "search")[0]
        mine = np.array([np.nan if v is None else v for v in j["Z"]], float)
        assert (np.isnan(mine) == np.isnan(Z[0])).all(), (mine[:8], Z[0][:8])
        for k, v in dict(curve=d, numbers=np.nanmax(np.abs(mine - Z[0])), model=np.abs(P - j["model"]).max(), search=np.abs(V - j["search"]).max(), top=abs(q["top"][0] - j["top"])).items():
            worst[k] = max(worst[k], float(v))
        same.append((f.classes[best[0]] if ok[0] else None) == j["answer"])
    print(name, len(same), "curves;", sum(same), "same decision;", odd, "read as another ramp; largest differences", {k: round(v, 4) for k, v in worst.items()})
    return worst, same


def mass(folder, n=150, seed=1):
    """Mass spectra asked against the shipped library, the spectrum itself taking part on both sides."""
    from ident import molecules as M
    from .molecules import CACHE
    b, c = pickle.loads((ROOT / "cache/share_mass.pkl").read_bytes()), pickle.loads(CACHE.read_bytes())
    rng = np.random.default_rng(seed)
    S, use = b["S"], b["use"]
    test = np.flatnonzero((S.d.part == "test").to_numpy())
    Q = np.sort(rng.choice(test, n, replace=False))
    row = lambda S, i, **o: dict(x=S.query(i)[0].tolist(), y=S.query(i)[1].tolist(), **o)
    J = node(folder, "mass", [row(S, i, precursor=float(S.P[i]), negative=bool(S.mode[i]), rough=bool(S.low[i])) for i in Q] + [row(b["E"], i, ei=True) for i in b["ei"][::40]])
    first = same = count = 0; far, most = 0., {}
    for i, j in zip(Q, J):
        t = M.weigh(S, S.query(i), use)
        if t is None:
            assert not j["ranked"]; continue
        count += 1; p = c["model"].predict_proba(M.features(t))[:, 1]; k = int(p.argmax())
        mine = {m: (s, f) for m, s, f in j["ranked"]}
        first += j["ranked"][0][0] == t.molecule[k]; same += (p[k] >= c["limit"]) == (j["answer"] is not None)
        far = max(far, max(abs(s - mine[m][0]) for m, s in zip(t.molecule, p) if m in mine))
        F = M.features(t).to_numpy(float)
        if t.molecule[k] in mine:
            for a, u, v in zip(c["columns"], F[k], mine[t.molecule[k]][1]):
                most[a] = max(most.get(a, 0), abs(u - v))
    print("ms/ms", count, "spectra;", first, "same first molecule;", same, "same decision; largest difference in score", round(far, 3), {k: round(v, 3) for k, v in most.items() if v > .01})
    E, e = b["E"], b["ei"]; hit = 0
    for i, j in zip(e[::40], J[len(Q):]):
        hit += M.shortlist(E, E.query(i), e, 1).molecule[0] == j["ranked"][0][0]
    print("gc-ms", hit, "of", len(e[::40]), "same first molecule")
    return first, same, count


def alloys(folder, n=1, seed=2):
    """Compositions drawn around every grade's limits (SIMULATED), some with elements left out, on every kind of instrument."""
    from ident.assay import BLIND, ERRORS
    from ident.grade import rank, table
    rng = np.random.default_rng(seed); Q = []
    for t in table("public").values():
        for k in range(n):
            c = {e: max(rng.uniform(lo, hi) * (1 + .05 * rng.normal()), 0) for e, (lo, hi) in t["limits"].items() if rng.random() > .1}
            if t["balance"]:
                c[t["balance"]] = max(100 - sum(c.values()), 0)
            i = str(rng.choice(list(ERRORS))); whole = bool(rng.random() < .5); c = {e: round(float(v), 3) for e, v in c.items() if i == "unknown" or e not in BLIND[i] or rng.random() < .5}
            Q.append(dict(c=c, i=i, all=whole, own=None if whole else [e for e in c if e not in BLIND[i] or rng.random() < .5]))      # what it can't see is left out, typed, or in its own file
    J = node(folder, "alloys", Q); same = place = steps = 0; far = 0.
    for q, (answer, total, step, grades) in zip(Q, J):
        v = rank(q["c"], q["i"], None if q["all"] else set(q["own"]), more="public"); a = {g["name"]: g for g in v["grades"]}
        same += v["answer"] == answer and v["total"] == total
        place += [g[0] for g in grades][:1] == [g["name"] for g in v["grades"]][:1]; steps += (v["next"] or {}).get("element") == step
        far = max([far] + [abs(a[g]["share"] - s) for g, s, _ in grades if g in a and s is not None])
    print("alloys", len(Q), "compositions;", same, "same answer and count;", place, "same first grade;", steps, "same next test; largest difference in share", round(far, 4))
    return same, len(Q)


if __name__ == "__main__":
    for c in sys.argv[2:] or ("infrared", "raman", "xrd", "dsc", "tga", "mass", "alloys"):
        {"xrd": diffraction, "mass": mass, "alloys": alloys}.get(c, lambda f: heat(f, c) if c in ("dsc", "tga") else spectra(f, c))(sys.argv[1])
