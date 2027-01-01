"""NMR shifts for the page: which molecule is it, from openly licensed spectra only.

python -m share.nmr fit             ident/molecules.py and ident/pairs.py run on the CC BY spectra alone (NMRexp), held-out papers as before -> cache/share_nmr/, share/nmr_scores.json
python -m share.nmr export FOLDER   the library, the re-rankers for 13C, 1H and both together
python -m share.nmr check FOLDER    the page's engine against the Python tool

nmrshiftdb2 (share-alike), NP-MRD and HMDB (non-commercial) stay out.
"""
import json, pickle, re, sys
from pathlib import Path

import numpy as np, pandas as pd

from agents.harvest import ROOT
from ident import molecules as M, pairs

OWN = ROOT / "cache/share_nmr"          # ident's two scripts write to ROOT/cache and ROOT/results; here they get a folder of their own
SHIFTS = ("13C", "1H")


def _aside():
    for k in ("cache", "results"):
        (OWN / k).mkdir(parents=True, exist_ok=True)
    for k in ("splits", "data", "corpus"):
        (OWN / k).is_symlink() or (OWN / k).symlink_to(ROOT / k)
    M.ROOT = pairs.ROOT = OWN
    full = M.load
    M.load = pairs.load = lambda f, *a, **k: full(f, True)


def fit():
    """One after the other: each uses every core."""
    _aside(); s = {f: M.main(f) for f in SHIFTS}; s["both"] = pairs.main("13C+1H")
    (OWN / "scores.json").write_text(json.dumps(s))
    full = {f: json.loads((ROOT / f"results/molecules_{f}_seed0.json").read_text())["model"] for f in SHIFTS}
    t = {}
    for f in SHIFTS:
        m = s[f]["model"]; t[f] = dict(records=m["records"], molecules=m["molecules"], papers=m["groups"], first=m["accuracy"], five=m["in_first_five"], named=m["answered"], right_when_named=m["right_when_answered"], average_paper=m["mean_over_groups"], unknown=m["not_in_library"], unknown_named=1 - m["abstained_on_them"],
                         first_full=full[f]["accuracy"], named_full=full[f]["answered"], records_full=full[f]["records"])
    b = s["both"]; m = b["scores"]["model"]
    t["both"] = dict(records=b["both_n"], molecules=b["both_molecules"], c13=b["scores"]["a"]["first"], h1=b["scores"]["b"]["first"], first=m["first"], five=m["five"], named=m["answered"], right_when_named=m["right_when_answered"], unknown=m["none_n"], unknown_named=1 - m["none_abstained"])
    (ROOT / "share/nmr_scores.json").write_text(json.dumps(t, indent=1)); print(json.dumps(t, indent=1))


PAPERS = 500                    # papers in one file of credits
SCALE = {"13C": (100, 150.), "1H": (1000, 30.)}     # steps per ppm, and what is added so that no shift is negative
OUT = "10.1002/anie.202111778"   # the page's worked example comes from this paper, so its spectra stay out of the library


SOURCES = [dict(id="nmrexp", authors="Wang; Zhu; and the authors of each paper, credited beside its spectrum", title="NMRexp, experimental NMR data read from supporting information, 2010 to 2024", url="https://zenodo.org/records/17296666", licence="CC-BY-4.0", use="Model", why=""),
           dict(id="nmrshiftdb2", authors="nmrshiftdb2 contributors", title="nmrshiftdb2", url="https://nmrshiftdb.nmr.uni-koeln.de", licence="nmrshiftdb2 Database License", use="Not used", why="what is made from it must carry the same licence"),
           dict(id="npmrd", authors="NP-MRD depositors and curators", title="NP-MRD, assignment tables of natural products", url="https://np-mrd.org/downloads", licence="CC-BY-NC-4.0", use="Not used", why="non-commercial use only"),
           dict(id="hmdb", authors="Human Metabolome Database", title="Human Metabolome Database", url="https://hmdb.ca", licence="HMDB terms, non-commercial", use="Not used", why="non-commercial use only")]


def sources():
    n = pd.read_parquet(M.DATA / "nmr.parquet", columns=["source_id"]).source_id.value_counts()
    return [dict(s, n=int(n[s["id"]])) for s in SOURCES]


def splits(model):
    """LightGBM's trees as flat lists: feature, threshold, two children, and where a missing value goes (0 left, 1 right). A child below 0 is leaf -1-child."""
    d = model.booster_.dump_model(); out = []
    for t in d["tree_info"]:
        split, leaf = [], []
        def walk(n):
            if "leaf_value" in n:
                leaf.append(n["leaf_value"]); return -len(leaf)
            assert n["decision_type"] == "<=" and n["missing_type"] in ("None", "NaN")
            k = len(split); split.append(None)
            left = n["default_left"] if n["missing_type"] == "NaN" else 0 <= n["threshold"]
            split[k] = [n["split_feature"], n["threshold"], walk(n["left_child"]), walk(n["right_child"]), int(not left)]
            return k
        walk(t["tree_structure"]); out.append(dict(s=split, v=leaf))
    return dict(columns=d["feature_names"], trees=out)


CODE = r"^(NSC|MLS|SMR|NCGC|CHEMBL|ZINC|AKOS|SCHEMBL|BRN|CCRIS|EINECS|STK|CNP)[\s-]?\d|^\d+-\d\d-\d$|^[A-Z]{1,6}[\s-]?\d{3,}|^\d+$"       # a catalogue number is no name


def plainest(v):
    """One name of many. NMR sees neither mirror images nor labels, so a name without them is better; then not all capitals, then short."""
    return min(sorted(set(v)), key=lambda n: (bool(re.search(r"\bd\d+\b|deuter|-d\d|13C|\b[Dd]L?-|\(?[+-]\)|\([RS\d,+-]+\)|hydrochloride", n)), n.upper() == n and len(n) > 5, len(n)))


def named(keys, smiles):
    """[name, formula, InChIKey block, SMILES] of every molecule. Names: PubChem, COCONUT and LOTUS (CC0), open mass spectra. Without one, the formula is the name."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    from .molecules import opened
    RDLogger.DisableLog("rdApp.*")
    a = pd.read_parquet(M.DATA / "molecules.parquet").rename(columns=dict(pubchem_name="name"))[["inchikey14", "name"]].dropna().drop_duplicates("inchikey14").set_index("inchikey14").name
    b = pd.read_parquet(M.DATA / "natural_products.parquet", columns=["inchikey14", "name"])
    c = pd.read_parquet(M.DATA / "ms.parquet", columns=["inchikey14", "name", "licence_id"]); c = c[opened(c.licence_id)][["inchikey14", "name"]]
    n = pd.concat([b, c]).dropna(); n = n[(n.name.str.strip() != "") & ~n.name.str.contains(CODE) & n.inchikey14.isin(set(keys))]; n = n.groupby("inchikey14").name.agg(plainest)
    out = []
    for k in keys:
        m = Chem.MolFromSmiles(smiles[k]); f = CalcMolFormula(m) if m else ""
        out.append([a.get(k) or n.get(k) or f or smiles[k], f, k, smiles[k]])
    return out


def library():
    """Every spectrum of NMRexp, without the paper of the example. The same rows for the page and for the check against Python."""
    S = {}
    for f in SHIFTS:
        s = M.load(f, True); S[f] = M.Spectra(f, s.d[s.d.publication != OUT].reset_index(drop=True))
    return S


def model(f):
    return pickle.loads((OWN / f"cache/{f}.pkl").read_bytes())


def export(out):
    from .export import Pack
    _aside(); S, p, meta = library(), Pack(), dict(shifts={}, models={})
    d = pd.concat([s.d for s in S.values()])
    keys, papers = pd.unique(d.inchikey14), d.drop_duplicates("publication")[["publication", "authors"]].fillna("").replace("authors of the paper named in publication", "")
    at, paper = {k: i for i, k in enumerate(keys)}, {k: i for i, k in enumerate(papers.publication)}
    smiles = d.drop_duplicates("inchikey14").set_index("inchikey14").smiles
    for f, s in S.items():
        step, zero = SCALE[f]; n = np.diff(s.start); x = np.round((s.X + zero) * step); assert n.max() < 256 and x.min() >= 0 and x.max() < 65536
        p.add(f + ".x", x.astype("u2")); p.add(f + ".m", s.Y.astype("u1")); p.add(f + ".n", n.astype("u1"))
        p.add(f + ".molecule", s.d.inchikey14.map(at).to_numpy("u2")); p.add(f + ".paper", s.d.publication.fillna("").map(paper).to_numpy("u2"))
        m = model(f"molecules_{f}"); assert m["by"] == 0
        meta["shifts"][f] = dict(step=step, zero=zero, width=s.width, spectra=len(s.d), molecules=int(s.d.inchikey14.nunique())); meta["models"][f] = dict(limit=m["limits"]["model"], **splits(m["model"]))
    m = model("pairs_13C_1H"); assert tuple(m["by"]) == (0, 0); meta["models"]["both"] = dict(limit=m["limits"]["model"], **splits(m["model"]))
    meta |= dict(solvents=M.SOLVENTS, pack=p.write(out / "nmr.bin"), molecules=len(keys), papers=len(papers), each=PAPERS, licence="CC-BY-4.0")
    (out / "nmr").mkdir(exist_ok=True)
    for f in (out / "nmr").glob("*.json"):
        f.unlink()
    write = lambda path, v: path.write_text(json.dumps(v, ensure_ascii=False, separators=(",", ":")))
    for i in range(0, len(papers), PAPERS):
        write(out / f"nmr/papers_{i // PAPERS}.json", papers.iloc[i:i + PAPERS].to_numpy().tolist())
    write(out / "nmr.json", meta); write(out / "nmr_names.json", named(keys, smiles))
    print({k: meta[k] for k in ("molecules", "papers", "shifts")}, {f.name: f.stat().st_size for f in out.glob("nmr*") if f.is_file()}, sum(f.stat().st_size for f in (out / "nmr").iterdir()))


def check(out, n=400):
    """The page's engine against ident.molecules.Finder on spectra of the test papers, alone and in pairs."""
    import subprocess, tempfile
    _aside(); S, rng = library(), np.random.default_rng(1)
    F = M.Finder.__new__(M.Finder)
    F.b = dict(families={f: dict(spectra=s, wide=False, **{k: v for k, v in model(f"molecules_{f}").items() if k != "wide"}) for f, s in S.items()}, links={}, pairs={"13C+1H": model("pairs_13C_1H")})
    F.rows = {f: np.arange(len(s.d)) for f, s in S.items()}
    for s in S.values():
        s.d["name"] = s.d.inchikey14; s.d["formula"] = ""
    ask, answer = [], []
    for f, s in S.items():
        for i in rng.choice(np.flatnonzero(s.d.part == "test"), n, replace=False):
            x = s.query(i)[0] + rng.normal(0, s.width / 8, len(s.query(i)[0])); solvent = str(rng.choice(["", *M.SOLVENTS]))
            ask.append({f: x.round(4).tolist(), "solvent": solvent}); answer.append(F(f, x.round(4), solvent=solvent))
    c, h = S["13C"].d, S["1H"].d
    both = c[c.part == "test"].reset_index().merge(h[h.part == "test"].reset_index(), on=["inchikey14", "publication"], suffixes=("", "_h")).sample(n, random_state=1)
    for i, j in zip(both["index"], both.index_h):
        a, b = ((v + rng.normal(0, s.width / 8, len(v))).round(4) for s, v in ((S["13C"], S["13C"].query(i)[0]), (S["1H"], S["1H"].query(j)[0])))      # not the very numbers on file: a browser keeps them to 0.01 ppm
        ask.append({"13C": a.tolist(), "1H": b.tolist(), "solvent": ""}); answer.append(F.two("13C", (a,), "1H", (b,)))
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "q.json").write_text(json.dumps(ask))
        js = """const fs=require('fs'),[,,web,data,q]=process.argv;require(web+'/engine.js');require(web+'/nmr.js');const J=f=>JSON.parse(fs.readFileSync(data+'/'+f));const b=fs.readFileSync(data+'/nmr.bin');
const L=new Shifts(J('nmr.json'),J('nmr_names.json'),b.buffer.slice(b.byteOffset,b.byteOffset+b.length));
console.log(JSON.stringify(JSON.parse(fs.readFileSync(q)).map(v=>{const r=L.identify({c:v['13C']&&{x:v['13C'],m:[]},h:v['1H']&&{x:v['1H'],m:[]},solvent:v.solvent});return{answer:r.answer&&r.ranked[0].block,ranked:r.ranked.slice(0,10).map(c=>[c.block,c.score])}})));"""
        (Path(t) / "r.js").write_text(js)
        got = json.loads(subprocess.run(["node", f"{t}/r.js", str((ROOT / "share/web").resolve()), str(Path(out).resolve()), f"{t}/q.json"], capture_output=True, text=True, check=True).stdout)
    bad = 0
    for q, a, g in zip(ask, answer, got):
        r = a["ranked"]; same = (a["answer"] if a["answer"] != "ABSTAIN" else None) == (g["answer"] or None) and len(r) == len(g["ranked"]) and all(abs(v["score"] - w[1]) < .0011 for v, w in zip(r, g["ranked"]))
        if not same:
            bad += 1
            if bad < 6:
                print(q["solvent"], [k for k in q], a["answer"], g["answer"], [(v["inchikey14"][:6], v["score"]) for v in r[:4]], [(k[:6], round(v, 4)) for k, v in g["ranked"][:4]])
    print(len(ask) - bad, "of", len(ask), "questions equal")
    return bad


if __name__ == "__main__":
    c = sys.argv[1]
    fit() if c == "fit" else export(Path(sys.argv[2])) if c == "export" else sys.exit(bool(check(Path(sys.argv[2])) > 12))
