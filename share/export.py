"""Write the files the page loads: python -m share.export FOLDER

Everything here is made from records share/licences.py lets in. For infrared and Raman: the trained network as plain numbers, the library spectra it is compared with (8 bits a
point), the limits from the development laboratories, and who measured each spectrum. For powder diffraction: SIMULATED line lists of crystal structures.
Like ident.build, the shipped model learns from every open laboratory, the held-out ones too; the scores to quote come from share/score.py, which leaves them out.
"""
import html, hashlib, json, pickle, re, sys
from pathlib import Path

import numpy as np, pandas as pd

from agents.harvest import ROOT

from ident import bands, fusion, minerals, names as untaught, nitrile, phase
from ident.channels import MODEL, Calibration, Channel, Fitted, dev_predictions
from ident.data import THIN
from ident.preprocess import SPECS

from .licences import EXAMPLES, licences, restrict


class Pack:
    """Arrays laid end to end in one file, each on an 8-byte boundary, with their place noted."""
    def __init__(self):
        self.parts, self.at, self.n = [], {}, 0

    def add(self, name, a):
        a = np.ascontiguousarray(a)
        b = a.astype(a.dtype.newbyteorder("<")).tobytes()
        self.at[name] = dict(at=self.n, type=a.dtype.name, shape=list(a.shape))
        b += b"\0" * (-len(b) % 8)
        self.parts.append(b); self.n += len(b)

    def write(self, path):
        Path(path).write_bytes(b"".join(self.parts))
        return dict(file=Path(path).name, bytes=self.n, arrays=self.at)


def network(p, m):
    """The convolution blocks with their batch normalisation folded in, then the two dense layers."""
    import torch.nn as nn
    net, k = m.m, 0
    for block in net[:3]:
        c, b = block[0], block[1]
        g = (b.weight / (b.running_var + b.eps).sqrt()).detach().numpy()
        p.add(f"conv{k}.w", (c.weight.detach().numpy() * g[:, None, None]).astype("f4"))
        p.add(f"conv{k}.b", ((c.bias.detach().numpy() - b.running_mean.numpy()) * g + b.bias.detach().numpy()).astype("f4")); k += 1
    for k, l in enumerate(q for q in net[3:] if isinstance(q, nn.Linear)):
        p.add(f"dense{k}.w", l.weight.detach().numpy()); p.add(f"dense{k}.b", l.bias.detach().numpy())


def credits(ids):
    """Authors, title and address of each source: data/credits.json, then the list of hand-overs, then the table in data/SOURCES.md."""
    c, h = (json.loads((ROOT / "data" / f).read_text()) for f in ("credits.json", "handover_sources.json"))
    rows = [[v.strip() for v in l.strip().strip("|").split(" | ")] for l in (ROOT / "data/SOURCES.md").read_text().splitlines() if l.startswith("| ")]
    links = {r[0]: next((v for v in r if v.startswith("http")), "") for r in reversed(rows)}
    named = {r[0]: dict(authors=r[1], title=r[2]) for r in rows if len(r) == 5 and r[3].startswith("http")}
    out = {}
    for s in ids:
        a, b = c.get(s) or named.get(s, {}), h.get(s, {})
        q = a.get("authors") or b.get("authors") or []
        out[s] = dict(authors=q if isinstance(q, str) else "; ".join(q), title=a.get("title") or b.get("title") or s, url=f"https://doi.org/{a['doi']}" if a.get("doi") else b.get("url") or links.get(s, ""))
    out |= {s: dict(authors="contributors of the Raman Open Database", title="Raman Open Database (ROD)", url="https://solsa.crystallography.net/rod/") for s in ids if s == "rod"}
    return {s: {k: html.unescape(re.sub(r"\s+", " ", v)).strip() for k, v in d.items()} for s, d in out.items()}


def fitted(ch, idx, seed=0):
    """Fitted(), kept in cache/ under the exact records it saw."""
    tag = hashlib.sha256("|".join([ch.name, str(seed), str(MODEL[ch.name]), *ch.d.record_id.iloc[idx], *ch.d.y.iloc[idx]]).encode()).hexdigest()[:12]
    p = ROOT / f"cache/fit_{ch.name}_{tag}.pkl"
    if p.exists():
        return pickle.loads(p.read_bytes())
    f = Fitted(ch, idx, seed)
    p.write_bytes(pickle.dumps(f))
    return f


def axis(s):
    return dict(lo=s.lo, hi=s.hi, step=s.step, gaps=s.gaps, lam=s.lam, smooth=s.smooth, spikes=s.spikes)


def spectra(name, out, seed=0):
    ch = restrict(Channel(name))
    o = dev_predictions(ch, seed)
    cal = Calibration.fit(o)
    own = ch.open & ~ch.d.source.isin(EXAMPLES).to_numpy()
    f = fitted(ch, np.flatnonzero(ch.pure & own), seed)
    far, _ = untaught.of(name, ch)
    far.t = far.t.assign(row=pd.Series(np.arange(len(ch.d)), index=ch.d.record_id).reindex(far.t.record_id).to_numpy())
    k = own[far.t.row]
    t = far.t[k].reset_index(drop=True)
    far = untaught.Names(t, ch.X[t.row], ch.M[t.row], ch.axis, name, tuple(a[k] for a in far.curves))
    row = pd.Series(np.arange(len(ch.d)), index=ch.d.record_id)[f.lib.ids].to_numpy()
    use = np.unique(np.r_[row, far.t.row])
    if not own[use].all():
        raise SystemExit("a record that may not be shared was about to be written")
    X, src = ch.X[use], ch.d.source.iloc[use].to_numpy()
    p = Pack()
    cut = np.r_[0, np.flatnonzero(np.diff(ch.axis) > 3 * SPECS[name].step) + 1, len(ch.axis)]       # each window has its own scale, because the search gives both windows equal weight
    top = np.stack([X[:, a:b].max(1) for a, b in zip(cut, cut[1:])], 1)
    p.add("X", np.hstack([np.round(255 * X[:, a:b] / np.maximum(top[:, [i]], 1e-12)) for i, (a, b) in enumerate(zip(cut, cut[1:]))]).astype("u1"))
    p.add("scale", (top / 255).astype("f4"))
    p.add("M", np.packbits(ch.M[use], axis=1))
    sources = sorted(set(src))
    p.add("source", np.array([sources.index(s) for s in src], "u2"))
    k = np.full(len(use), 255, "u1"); k[np.searchsorted(use, row)] = np.searchsorted(f.classes, f.lib.y)
    p.add("taught", k)
    # names go by the merged one of ident/minerals.py; the brake compares by it too, which changes nothing but the wording
    t = far.t.drop_duplicates("listed")
    nm = t.listed.tolist()
    at = np.searchsorted(use, far.t.row)
    n = np.full(len(use), 65535, "u2"); n[at] = [nm.index(v) for v in far.t.listed]
    p.add("name", n)
    v = np.zeros((len(use), len(f.classes)), "u1")      # is this untaught spectrum a variety of that class? Judged by its source's own name, before names are merged
    for j, c in enumerate(f.classes):
        v[at, j] = untaught.variety(far.t.name, c)
    p.add("variety", np.packbits(v, axis=1))
    k = np.flatnonzero(far.t.crystal)
    S, N = far.curves[0][k], far.curves[1][k]
    p.add("mineral_row", at[k].astype("u2"))
    p.add("S", np.round(255 * S / np.maximum(S.max(1, keepdims=True), 1e-12)).astype("u1"))
    p.add("N", np.packbits(N, axis=1))
    network(p, f.model)
    spec = SPECS[name]
    lic = licences(name)
    who = credits(sources)
    meta = dict(channel=name, axis=axis(spec), classes=f.classes.tolist(), never_named=sorted(THIN & set(f.classes)),
                t_search=cal.t_search, t_model=cal.t_model, novel=cal.novel, q=cal.q["model"], conflict_q=fusion.conflict_q(o, cal, "model"),
                names=[dict(name=r.listed, formula=r.formula, crystal=bool(r.crystal)) for r in t.itertuples()],
                minerals=axis(minerals.SPEC[name]) | dict(slide=minerals.SLIDE[name], cost=minerals.COST, with_old=minerals.WITH_OLD[name], overlap=minerals.OVERLAP),
                nitrile=dict(rate=nitrile.RATE[name], has=sorted(nitrile.HAS), styrene=sorted(nitrile.STYRENE)),
                bands=[dict(at=w, what=a, of=c) for w, a, c, _ in bands.TABLE[name]], tolerance=bands.TOL[name],
                sources=[dict(id=s, licence=str(lic[ch.d.record_id.iloc[use[src == s]]].iloc[0]), **{k: who[s].get(k) for k in ("authors", "title", "url")}) for s in sources],
                spectra=len(use), taught_spectra=len(row), untaught_spectra=len(far.t), pack=p.write(out / f"{name}.bin"))
    (out / f"{name}.json").write_text(json.dumps(meta, ensure_ascii=False))
    print(name, len(use), "spectra", len(sources), "sources", len(f.classes), "classes", len(nm), "names", p.n)
    (ROOT / f"cache/share_{name}.pkl").write_bytes(pickle.dumps(dict(f=f, cal=cal, far=far, use=use)))


def diffraction(out):
    """Every structure of the library as positions (degrees x 700) and heights (0 to 255) of the lines above 4 % of its strongest."""
    lib = phase.Library()
    p, n = Pack(), np.array([len(t) for t in lib.t])
    ok = n > 0
    k = np.flatnonzero(ok)
    p.add("count", n[k].astype("u2"))
    p.add("t", np.round(np.concatenate([lib.t[i] for i in k]) * 700).astype("u2"))
    p.add("i", np.clip(np.round(np.concatenate([lib.i[i] for i in k]) * 255), 1, 255).astype("u1"))
    sg = np.array([lib.info[i]["space_group"] for i in k], "u1"); p.add("space_group", sg)
    ref = [re.sub(r"^(cod|jarvis|opxrd)[^:]*:", lambda m: m[0][0], str(lib.info[i]["library_id"])) for i in k]
    info = dict(channel="xrd", simulated=True, structures=len(k), wavelength=1.54184, pack=None, formula="|".join(str(lib.info[i]["formula"]).replace("|", "") for i in k),
                phase="|".join("" if str(lib.info[i]["phase"]).replace(" ", "") == str(lib.info[i]["formula"]).replace(" ", "") else str(lib.info[i]["phase"]).replace("|", "") for i in k), ref="|".join(ref))
    info["pack"] = p.write(out / "xrd.bin")
    (out / "xrd.json").write_text(json.dumps(info, ensure_ascii=False))
    print("xrd", len(k), "structures", int(n.sum()), "lines", p.n, len(json.dumps(info)))


if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for c in sys.argv[2:] or ("infrared", "raman", "xrd"):
        diffraction(out) if c == "xrd" else spectra(c, out)
