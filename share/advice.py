"""What to measure next, on the page: python -m share.advice FOLDER   (after share.together)

ident/advice.py for the shareable model: the chance that the right material comes first once the other spectrum is there too, worked out from what that spectrum said of each candidate in
development laboratories, each left out in turn. Only rounded probabilities of those records are written, no spectra -> FOLDER/advice.json
Checked on the held-out laboratories -> share/advice_scores.json, and the page's reader against ident.advice.chance
"""
import base64, json, subprocess, sys, tempfile
from pathlib import Path

import numpy as np, pandas as pd

from agents.harvest import ROOT
from ident import advice, fusion
from ident.channels import softmax

from .together import PAIR, pools

STEP = 20       # a probability is kept as -20 ln p in one byte: to 2.5 %, down to 3 in a million


def examples(keep, seed=0):
    rng, out = np.random.default_rng(seed), {}
    for k, (ch, o, cal, f) in keep.items():
        P, by = cal.proba(dict(model=o.model)), {}
        P = np.where((o.top < cal.novel)[:, None], 1 / len(o.classes), P)         # a sample that is not recognised gives no vote
        for y in np.unique(o.y):
            i = np.flatnonzero(o.y == y); n = pd.Series(o.group[i]).value_counts(); w = 1 / n[o.group[i]].to_numpy()
            q = P[rng.choice(i, advice.PER_CLASS, p=w / w.sum())]
            by[str(y)] = np.minimum(np.round(-STEP * np.log(np.maximum(q, 1e-9))), 255).astype("u1")
        out[k] = dict(classes=[str(c) for c in o.classes], by=by)
    return out


def main(out, seed=0):
    out = Path(out); U, dev, test, rel, keep = pools(seed); T = json.loads((out / "together.json").read_text()); ex = examples(keep, seed)
    (out / "advice.json").write_text(json.dumps(dict(step=STEP, rows=advice.PER_CLASS, least=advice.LEAST, channels={k: dict(classes=e["classes"], by={y: base64.b64encode(v.tobytes()).decode() for y, v in e["by"].items()}) for k, e in ex.items()})))
    ex = {k: dict(classes=e["classes"], by={y: np.exp(-v.astype(float) / STEP) for y, v in e["by"].items()}) for k, e in ex.items()}
    rows, ask = [], []
    for y, c in fusion.build_cases(test, np.random.default_rng(seed + 5), 200):
        if len(c) < 2:
            continue
        for a, b in (PAIR, PAIR[::-1]):
            one = fusion.decide([c[a]], U, {a: T["limit"], **{k: T["limit"] for k in ("infrared+raman",)}}, rel, T["weight"]); p = fusion.combine([c[a]], U, T["weight"])
            if c[a].alone:
                continue
            e = advice.chance(p, U, ex[b], T["weight"][b]); ask.append([b, p.tolist(), e])
            rows.append(dict(first=a, y=y, now=U[int(p.argmax())] == y, said=p.max(), expected=e, then=U[int(fusion.combine([c[a], c[b]], U, T["weight"]).argmax())] == y))
    t = pd.DataFrame(rows); t["suggested"] = t.expected >= t.said + advice.LEAST
    s = {f"{k}{'' if w else ', not suggested'}": dict(cases=len(g), materials=int(g.y.nunique()), now=float(g.now.mean()), expected=float(g.expected.mean()), then=float(g["then"].mean())) for (k, w), g in t.groupby(["first", "suggested"])}
    (ROOT / "share/advice_scores.json").write_text(json.dumps(s, indent=1)); print(json.dumps(s, indent=1))
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "q.json").write_text(json.dumps(ask))
        js = "const fs=require('fs'),[,,w,o,q]=process.argv;require(w+'/engine.js');const J=f=>JSON.parse(fs.readFileSync(f)),A=new Engine.Advice(J(o+'/advice.json'),J(o+'/together.json'));console.log(JSON.stringify(J(q).map(([k,p])=>A.chance(p,k))))"
        (Path(d) / "r.js").write_text(js)
        got = json.loads(subprocess.run(["node", f"{d}/r.js", str((ROOT / "share/web").resolve()), str(out.resolve()), f"{d}/q.json"], capture_output=True, text=True, check=True).stdout)
    off = np.abs(np.array(got) - [q[2] for q in ask]); print("page against Python:", len(ask), "cases, largest difference", off.max()); assert off.max() < .02


if __name__ == "__main__":
    main(sys.argv[1])
