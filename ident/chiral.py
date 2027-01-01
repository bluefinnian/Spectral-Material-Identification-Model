"""Tell mirror-image forms of a molecule apart: L from D, R from S, (+) from (-).

    python -m ident.chiral --molecule alanine --rotation 13.9 --at "solvent=1 M HCl"
    python -m ident.chiral --molecule glucose --angle 2.11 --at "solvent=water,path=1,c=4"     # the angle the polarimeter shows: dm and g/100 mL
    python -m ident.chiral --molecule leucine --cd sample.csv                                   # circular dichroism: nm and signal
    python -m ident.chiral --molecule menthol --vcd sample.csv                                  # vibrational circular dichroism: cm-1 and signal
    python -m ident.chiral --molecule ibuprofen --roa sample.csv --chiral-reference pure_s.csv --reference-form S
    python -m ident.chiral --molecule alanine --chiral-hplc "10.2=95.1,12.4=4.9" --chiral-standards "L=10.2,D=12.5"

Ordinary infrared, Raman, NMR in an ordinary solvent, mass spectra and a melting point are the same for both forms. What is read here needs polarised light or a chiral column.
References: data/chirality/ (SOURCES.md). How far to trust it: reports/chiral_card.md.
"""
import argparse
import csv
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent.parent / "data" / "chirality"
NEEDS = ("Infrared, Raman, mass spectra and ordinary NMR are the same for two mirror-image forms, so they can't say which one this is. "
         "An optical rotation (--rotation), circular dichroism (--cd) or a chiral column (--chiral-hplc) can.")
SMALL = 5.0          # degrees: below this a reference rotation is too small to read a hand from
SPREAD = .20         # two published values of one pure form differ by up to about this share
DEGREES = 2.0        # and by this much on top
MATCH, GROUP = .80, .90     # cosine between two curves: for a named molecule, and without one
WINDOW = dict(cd=(195, 260), vcd=(1000, 1800))
SOLVENTS = [("DMSO", "dmso|dimethyl sulf"), ("DMF", "dmf|dimethyl ?formamide"), ("acetic acid", "acetic|acoh|hoac"), ("acid", r"(?<!c)h\s?cl|h2so4|hydrochloric|sulfuric|\bacid"), ("base", r"naoh|koh|hydroxide|\bbase|carbonate|ammonia"),
            ("chloroform", "chcl3|cdcl3|chloroform"), ("methanol", "methanol|meoh|ch3oh|cd3od"), ("ethanol", "ethanol|etoh|alcohol"), ("acetonitrile", "acetonitrile|mecn"), ("ethyl acetate", "ethyl acetate|etoac"),
            ("dioxane", "dioxane"), ("pyridine", "pyridine"), ("acetone", "acetone"), ("toluene", "toluene"), ("benzene", "benzene"), ("hexane", "hexane"), ("neat", "neat|pure liquid"), ("water", r"water|h2o|d2o|\baq")]
CODES = dict(ala="alanine", arg="arginine", asn="asparagine", asp="aspartic acid", cys="cysteine", gln="glutamine", glu="glutamic acid", his="histidine", ile="isoleucine", leu="leucine", lys="lysine", met="methionine",
             phe="phenylalanine", pro="proline", ser="serine", thr="threonine", trp="tryptophan", tyr="tyrosine", val="valine", glc="glucose", gal="galactose", man="mannose", fru="fructose", dextrose="glucose", aspartate="aspartic acid",
             glutamate="glutamic acid", levulose="fructose", **{"table sugar": "sucrose", "vitamin c": "ascorbic acid"})
SETTLING = {"WQZGKKKJIJFFOK", "BJHIKXHVCXFQLS", "SHZGCJCMOBCMKK", "PYMYPHUHKUWMLA", "GUBGYTABKSRVRQ"}       # sugars whose rotation drifts after dissolving


@lru_cache(1)
def table():
    """Published rotations of pure forms, one dict per value."""
    with open(DATA / "rotations.csv", newline="", encoding="utf-8") as f:
        return [dict(r, rotation=float(r["rotation"]), solvent_stated=r["solvent_stated"] == "True") for r in csv.DictReader(f)]


@lru_cache(1)
def library():
    """Measured curves, scaled to length 1."""
    z = np.load(DATA / "curves.npz")
    return json.loads(str(z["meta"])), z["y"].astype(float)


AXIS = dict(cd=np.arange(190, 401.), vcd=np.arange(1000, 1801, 2.))


def solvent(text):
    """Solvent class: the sign of a rotation can change between water and acid."""
    t = (text or "").strip().lower()
    return next((n for n, p in SOLVENTS if re.search(p, t)), t or None)


def bare(name):
    """'L-(+)-Alanine' -> 'alanine'."""
    t = name.strip().lower().replace("mirror image of ", ""); t = re.sub(r"[_\s]+", " ", t)
    while True:
        u = re.sub(r"^(?:(?:\(?[+\-±]\)?|\((?:\d*[rs],?)+\)|[dl]{1,2}|[rs]|\([dl]\)|\((?:[+-])\))-|(?:dl|[dl]) |\([+-]\) ?)", "", t)
        if u == t:
            return CODES.get(t, t)
        t = u


def resolve(molecule):
    """A name, InChIKey or SMILES -> dict(name, key14, key, chiral). key is the exact form, where a name or a full structure gives it up to its mirror image."""
    forms = [(r["name"], r["inchikey"]) for r in table()] + [(m["name"], m["inchikey"]) for m in library()[0]]
    if re.fullmatch(r"[A-Z]{14}(-[A-Z]{10}-[A-Z])?", molecule):
        return dict(name=next((bare(n) for n, k in forms if k[:14] == molecule[:14]), molecule), key14=molecule[:14], key=molecule if "-" in molecule else None, chiral=None)
    if bare(molecule) in ("glycine", "gly"):
        return dict(name="glycine", key14=None, key=None, chiral=False)
    n = bare(molecule); hit = next((k for name, k in forms if bare(name) == n), None)
    if hit:
        return dict(name=n, key14=hit[:14], key=hit, chiral=True)
    try:
        from rdkit import Chem, RDLogger
        RDLogger.DisableLog("rdApp.*"); m = Chem.MolFromSmiles(molecule)
        if m is not None:
            k = Chem.MolToInchiKey(m); exact = not any(c == "?" for _, c in Chem.FindMolChiralCenters(m, includeUnassigned=True, useLegacyImplementation=False))
            return dict(name=next((bare(n) for n, q in forms if q == k), next((bare(n) for n, q in forms if q[:14] == k[:14]), molecule)), key14=k[:14], key=k if exact else None, chiral=mirrored(m))
    except ImportError:
        pass
    return dict(name=n, key14=None, key=None, chiral=None)


def mirrored(mol):
    """Can this molecule have a mirror image that differs from it? Stereo centres only, not axes or helices."""
    import warnings
    from rdkit import Chem
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        from rdkit.Chem.EnumerateStereoisomers import EnumerateStereoisomers, StereoEnumerationOptions
    m = Chem.Mol(mol); Chem.RemoveStereochemistry(m)
    if not Chem.FindMolChiralCenters(m, includeUnassigned=True, useLegacyImplementation=False):
        return False
    for q in EnumerateStereoisomers(m, options=StereoEnumerationOptions(maxIsomers=32)):
        s = Chem.MolToSmiles(q)
        if s != Chem.CanonSmiles(re.sub("@+", lambda a: "@" if a[0] == "@@" else "@@", s)):
            return True
    return False


def settings(text):
    """'solvent=1 M HCl,path=1,c=4,temperature=20' -> dict. Without '=' the whole text is the solvent."""
    if not text:
        return {}
    if "=" not in text:
        return dict(solvent=text)
    out = {}
    for part in text.split(","):
        k, _, v = part.partition("="); k = k.strip().lower()
        k = dict(l="path", dm="path", conc="c", concentration="c", t="temperature", wavelength="nm", error="error").get(k, k)
        if k not in ("solvent", "path", "c", "temperature", "nm", "error") or not v.strip():
            raise ValueError(f"{part.strip()}: give solvent=, c= (g/100 mL), path= (dm), temperature=, nm= or error= (degrees on the polarimeter)")
        out[k] = v.strip() if k == "solvent" else float(re.match(r"\s*([-\d.]+)", v)[1] if re.match(r"\s*[-\d.]+\s*\w*\s*$", v) else v)
    return out


def percent(x):
    """Share of the form named first, from an enantiomeric excess between -1 and 1."""
    return round(50 + 50 * float(np.clip(x, -1, 1)))


def rotation(molecule, value=None, angle=None, at="", reference=None, reference_form="the reference form"):
    """Which hand, from a specific rotation or from the angle read on the polarimeter."""
    o = settings(at) if isinstance(at, str) else dict(at); error = o.get("error", .01)
    if o.get("nm") and not 588 <= o["nm"] <= 590:
        return abstain("the published values are for the sodium line (589 nm), and a rotation changes strongly with wavelength")
    if angle is not None:
        if not o.get("c") or not o.get("path"):
            raise ValueError("--angle needs the concentration in g/100 mL and the path in dm: --at \"solvent=water,c=4,path=1\"")
        value, error = 100 * angle / (o["c"] * o["path"]), 100 * error / (o["c"] * o["path"])
    else:
        error = 0
    m = resolve(molecule); sol = solvent(o.get("solvent"))
    if m["chiral"] is False:
        return abstain(f"{m['name']} has no stereo centre, so it has no L and D form", value=value)
    if reference is not None:
        rows = [dict(name=reference_form, mirror_name=f"mirror image of {reference_form}", rotation=reference, solvent=sol, solvent_stated=True, source="your own reference", reference="", url="", note="", inchikey="", mirror_inchikey="")]
    else:
        rows = [r for r in table() if m["key14"] and r["inchikey"][:14] == m["key14"]]
    if not rows:
        return abstain(f"no published rotation of {m['name']} is held here. The sign alone doesn't give the form: (+) is L for alanine in water and D for glucose. Give the value of a pure form with --reference-rotation", value=value)
    if not sol and reference is None:
        return abstain("give the solvent: the sign of a rotation can change with it", value=value, solvents=sorted({r["solvent"] for r in rows}))
    named = [r for r in rows if m.get("key") and m["key"] in (r["inchikey"], r["mirror_inchikey"])]
    pairs = {frozenset((r["inchikey"], r["mirror_inchikey"])) for r in rows if r["solvent"] == sol}
    if reference is None and not named and len(pairs) > 1:      # glucose, galactose and mannose share their bonds
        fit = others(value, sol, rows)
        return abstain("several molecules have these bonds and differ in more than being mirror images (" + ", ".join(sorted({bare(r["name"]) for r in rows})) + "). Name one with --molecule"
                       + (f". Of the pure forms held here, {' and '.join(fit)} would give {value:+.1f} in {sol}" if fit else ""), value=value, solvent=sol)
    if reference is None and not named and len(pairs) == 1:
        named = [r for r in rows if frozenset((r["inchikey"], r["mirror_inchikey"])) in pairs]
    warn = [] if reference is not None or m.get("key") else [f"The structure you gave doesn't say how its stereo centres are arranged. It is read as {bare((named or rows)[0]['name'])}"]
    main = [r for r in named or rows if r["solvent"] == sol or reference is not None]
    if not main and sol and (main := [r for r in named or rows if r["solvent"] == "not stated"]):
        warn.append("The source of the published value doesn't state its solvent")
    usable = sorted({r["solvent"] for r in named or rows if abs(r["rotation"]) >= SMALL} - {"not stated"})
    if not main:
        return abstain(f"the published values of {m['name']} are for {' and '.join(sorted({r['solvent'] for r in named or rows}))}, not for {sol}. The sign can change with the solvent, so measure it there", value=value, solvents=usable)
    # mirror images can be in the table as entries of their own: turn every value to the first form
    first = main[0]; v0 = [r["rotation"] * (-1 if r["inchikey"] and r["inchikey"] == first["mirror_inchikey"] else 1) for r in main]
    ref = float(np.mean(v0)); base = dict(value=round(value, 2), solvent=sol, reference=round(ref, 2), reference_form=first["name"], published=len(v0), sources=cite(main), note=first["note"] if "source text" not in first["note"] and "ring forms" not in first["note"] else "")
    if abs(ref) < SMALL or min(v0) * max(v0) < 0:
        other = [s for s in usable if s != sol]
        return abstain(f"pure {first['name']} turns light by only {ref:+.1f} degrees in {sol}, too little to read a hand from" + (f". Measure it in {' or '.join(other)}" if other else ""), **base)
    slack = max(SPREAD * abs(ref), (max(v0) - min(v0)) / 2) + DEGREES + 2 * error
    ee, lo, hi = value / ref, (value - slack * np.sign(ref)) / ref, (value + slack * np.sign(ref)) / ref
    lo2, hi2 = abs(ee) / (1 + SPREAD) - (DEGREES + 2 * error) / abs(ref), abs(ee) / (1 - SPREAD) + (DEGREES + 2 * error) / abs(ref)
    base.update(excess=round(float(np.clip(ee, -1, 1)), 2), same_formula=others(value, sol, rows, first) if reference is None else [])
    warn += [f"Let the solution stand until the reading stops changing: a fresh solution of {m['name']} reads another value"] if m["key14"] in SETTLING else []
    if abs(ee) * abs(ref) > abs(ref) + slack:
        return dict(abstain(f"{value:+.1f} is more than pure {first['name']} ({ref:+.1f}) or its mirror image can give in {sol}. Another substance, another solvent or a wrong concentration", **base), warnings=warn)
    if abs(value) <= DEGREES + 2 * error + .1 * abs(ref):
        return dict(abstain(f"{value:+.1f} is close to zero, where pure {first['name']} gives {ref:+.1f}: a racemate (equal parts of both forms), or close to one", **base), warnings=warn, racemate=True)
    form, other = (first["name"], first["mirror_name"]) if ee > 0 else (first["mirror_name"], first["name"])
    span = [percent(max(lo2, 0)), percent(min(hi2, 1))]
    return dict(base, answer=form if span[1] == 100 else f"more {form} than {other}", form=form, mirror=other, share=percent(abs(ee)), share_range=span, warnings=warn,
                reason=f"{value:+.1f} in {sol}, where pure {first['name']} gives {ref:+.1f}" + (f" (mean of {len(v0)} published values)" if len(v0) > 1 else "") + (", so the sign is the opposite" if ee < 0 else ""))


def others(value, sol, rows, first=None):
    """Other molecules with the same bonds (glucose, galactose, mannose) whose pure form would give this value too."""
    out = []
    for r in rows:
        if r["solvent"] != sol or first and r["inchikey"] in (first["inchikey"], first["mirror_inchikey"]):
            continue
        for name, v in ((r["name"], r["rotation"]), (r["mirror_name"], -r["rotation"])):
            if abs(v - value) <= SPREAD * abs(v) + DEGREES and name not in out:
                out.append(name)
    return out


def abstain(reason, **more):
    return dict(answer="ABSTAIN", reason=reason, **more)


def cite(rows):
    return list(dict.fromkeys(f"{r['source']}" + (f": {r['reference'][:110]}" if r["reference"] else "") + (f" ({r['url']})" if r["url"] else "") for r in rows))


def read_curve(path):
    """Two columns, x and a signed signal. Separators, headers and comment lines are skipped."""
    X = []
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        t = line.strip()
        q = re.split(r"[;\t]\s*|\s+", t) if re.search(r"[;\t]", t) or "," not in t else re.split(r"\s*,\s*", t)
        try:
            X.append([float(v.replace(",", ".")) for v in q[:2]])
        except ValueError:
            continue
    X = np.array([r for r in X if len(r) == 2 and np.isfinite(r).all()])
    if len(X) < 10:
        raise ValueError(f"{path}: fewer than ten lines with two numbers")
    X = X[np.argsort(X[:, 0])]; x, i = np.unique(X[:, 0], return_inverse=True)
    return x, np.bincount(i.ravel(), X[:, 1]) / np.bincount(i.ravel())


def cosine(x, y, axis, ref, window):
    """Signed agreement (-1 to 1) of a curve with a reference where both exist, and the width of that overlap."""
    w = (axis >= max(window[0], x[0])) & (axis <= min(window[1], x[-1])) & np.isfinite(ref)
    if w.sum() < 5:
        return 0., 0.
    a, b = np.interp(axis[w], x, y), ref[w]; n = np.linalg.norm(a) * np.linalg.norm(b)
    return float(a @ b / n) if n else 0., float(axis[w][-1] - axis[w][0])


def level(kind, x, y):
    """Take off a constant offset, read where amino acids no longer absorb."""
    far = x > 262
    return y - np.median(y[far]) if kind == "cd" and far.sum() > 5 and x[far][-1] < 300 else y


def compare(kind, x, y, rx, ry, form):
    """Excess from a pure form measured the same way: same instrument, concentration and path."""
    g = np.linspace(max(x[0], rx[0]), min(x[-1], rx[-1]), 400)
    if g[-1] <= g[0]:
        raise ValueError("the curve and its reference don't overlap")
    a, b = np.interp(g, x, y), np.interp(g, rx, ry); c = float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) or 1)); ee = float(a @ b / (b @ b or 1)); other = f"mirror image of {form}"; rest = float(np.linalg.norm(a - ee * b) / (np.linalg.norm(b) or 1))
    base = dict(cosine=round(c, 2), excess=round(float(np.clip(ee, -1, 1)), 2), sources=["your own reference curve"])
    if abs(ee) < .05 and rest < .3:
        return abstain("hardly any signal against the reference: equal parts of both forms, or close to it", racemate=True, **base)
    if abs(c) < .6 or abs(ee) > 1.15:
        return abstain("the curve is not a scaled copy of the reference or of its mirror image" if abs(c) < .6 else "the signal is stronger than that of the pure reference: check concentration and path", **base)
    f, o = (form, other) if ee > 0 else (other, form); e = .10
    return dict(base, answer=f if abs(ee) > 1 - e else f"more {f} than {o}", form=f, mirror=o, share=percent(abs(ee)), share_range=[percent(abs(ee) - e), percent(abs(ee) + e)], reason="read against your reference; holds only if both were measured at the same total concentration and path")


def curve(kind, x, y, molecule=None, reference=None, form=None):
    """Circular dichroism (kind cd), vibrational circular dichroism (vcd) or Raman optical activity (roa)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if reference is not None:
        return compare(kind, x, level(kind, x, y), reference[0], level(kind, *reference), form or "the reference form")
    if kind == "roa":
        return abstain("no open measured Raman optical activity of pure forms was found, so none is held. Give a pure form measured the same way: --chiral-reference FILE --reference-form L")
    y = level(kind, x, y)
    if not np.any(y):
        return abstain("the curve is flat")
    if (y >= 0).all() and kind == "vcd":
        return abstain("this curve has no negative part: it looks like an ordinary spectrum and not like a difference between left and right polarised light")
    M, Y = library(); axis = AXIS[kind]; need = 25 if kind == "cd" else 300; hits = []
    for m, r in zip(M, Y):
        if m["kind"] == kind:
            c, width = cosine(x, y, axis, r[:len(axis)], WINDOW[kind] if "benzoin" not in m["name"] else (201, 400))
            if width >= need:
                hits.append(dict(name=m["name"] if c >= 0 else m["mirror_name"], mirror=m["mirror_name"] if c >= 0 else m["name"], cosine=round(abs(c), 3), derived=c < 0, source=f"{m['authors']}, {m['source']} ({m['url']}, {m['licence']})", key14=m["inchikey"][:14], keys=(m["inchikey"], m["mirror_inchikey"])))
    hits.sort(key=lambda h: -h["cosine"]); ranked = [{k: v for k, v in h.items() if k not in ("key14", "keys")} for h in hits[:5]]
    short = f"the curve has to cover at least {need} {'nm between 195 and 260 nm' if kind == 'cd' else 'cm-1 between 1000 and 1800 cm-1'}"
    if not hits:
        return abstain(short, ranked=[])
    share = "The curve gives the form in excess and not how much of it; for that, measure a pure form the same way and give --chiral-reference"
    if molecule:
        m = resolve(molecule); own = [h for h in hits if h["key14"] == m["key14"] and (not m.get("key") or m["key"] in h["keys"])]
        if m["chiral"] is False:
            return abstain(f"{m['name']} has no stereo centre, so it has no L and D form")
        if not own and any(q["kind"] == kind and q["inchikey"][:14] == m["key14"] for q in M) and not any(h["key14"] == m["key14"] for h in hits):
            return abstain(short, ranked=ranked)
        if not own:
            return abstain(f"no measured curve of {m['name']} is held here. Curves of other molecules don't give its form: give a pure form with --chiral-reference", ranked=ranked)
        if len({frozenset(h["keys"]) for h in own}) > 1:
            return abstain(f"several molecules have the bonds of {m['name']} ({', '.join(sorted({bare(h['name']) for h in own}))}). Name one with --molecule", ranked=ranked)
        h = own[0]
        if h["cosine"] < MATCH:
            return abstain(f"the curve doesn't have the shape of either form of {m['name']} (agreement {h['cosine']:.2f}, {MATCH} needed): too little signal, a near racemate, another substance or another solvent", ranked=ranked)
        if any(q["mirror"] == h["name"] and q["cosine"] >= MATCH for q in own):
            return abstain(f"the library's own curves of {m['name']} disagree about this one", ranked=ranked)
        return dict(answer=h["name"], form=h["name"], mirror=h["mirror"], cosine=h["cosine"], reason=f"agreement {h['cosine']:.2f} with {h['name']}" + (", taken as the exact opposite of the measured " + h["mirror"] if h["derived"] else ""), note=share, sources=[h["source"]], ranked=ranked)
    near = [h for h in hits if h["cosine"] >= max(GROUP, hits[0]["cosine"] - .1)]
    hands = {h["name"][0] for h in near if re.match("[LD]-", h["name"])}
    if near and len(hands) == 1 and len(near) > 1 and all(re.match("[LD]-", h["name"]) for h in near):
        hand = hands.pop()
        return dict(answer=f"an amino acid in the {hand} form, if it is an amino acid", form=hand, reason=f"{len(near)} {hand} amino acids have this shape, so which one it is stays open. Name the molecule with --molecule for a firmer answer", note=share, sources=list(dict.fromkeys(h["source"] for h in near)), ranked=ranked)
    return abstain("name the molecule with --molecule: a curve alone seldom says which molecule it is" if near else "no curve in the library has this shape", ranked=ranked)


def chiral_hplc(peaks, standards=None, molecule=None):
    """Two peaks of a chiral column: time=area pairs, and the times of pure standards on the same column."""
    def pairs(t):
        out = [q.partition("=") for q in re.split("[,;]", t) if q.strip()]
        if not all(b and v.strip() for _, b, v in out):
            raise ValueError(f"{t}: give pairs such as 10.2=95.1,12.4=4.9")
        return [(k.strip(), v.strip()) for k, _, v in out]
    P = sorted((float(a), float(b)) for a, b in pairs(peaks)); total = sum(a for _, a in P)
    if total <= 0 or min(a for _, a in P) < 0:
        raise ValueError("the peak areas have to be positive")
    if m := molecule and resolve(molecule):
        if m["chiral"] is False:
            return abstain(f"{m['name']} has no stereo centre, so it has no L and D form")
    S = [(k, float(v)) for k, v in pairs(standards)] if standards else []
    if not S:
        big = max(P, key=lambda p: p[1])
        return abstain("which peak is which form needs a pure standard on the same column and method: which form comes out first differs between columns", shares={f"{t:g} min": round(100 * a / total, 1) for t, a in P},
                       **({"excess": round((2 * big[1] - total) / total, 3)} if len(P) == 2 else {}))
    gap = min([abs(a - b) for i, (_, a) in enumerate(S) for _, b in S[:i]] or [np.inf]); got, left = {}, []
    for t, a in P:
        k, s = min(S, key=lambda q: abs(q[1] - t))
        if abs(s - t) <= min(.03 * s, gap / 3) and k not in got:
            got[k] = a
        else:
            left.append(f"{t:g} min")
    if not got:
        return abstain("no peak lies at the time of a standard", unassigned=left)
    k = max(got, key=got.get); n = sum(got.values()); two = len(S) > 1
    out = dict(form=k, shares={q: round(100 * v / n, 1) for q, v in got.items()}, unassigned=left, reason=f"{100 * got[k] / n:.1f} % of the area at the time of {k}" + ("" if two else ". Only one standard was given, so the other form was not looked for"))
    if two and got[k] / n < .55:
        return dict(abstain("equal parts of both forms, or close to it", **{q: v for q, v in out.items() if q != "reason"}), racemate=True)
    return dict(out, answer=k if got[k] / n >= .99 or not two else f"more {k} than {' or '.join(q for q, _ in S if q != k)}", share=round(100 * got[k] / n, 1))


def add_arguments(p):
    g = p.add_argument_group("mirror-image forms (L or D)", "see ident/chiral.py")
    g.add_argument("--molecule", help="what the sample is, when you ask for its form: a name such as alanine, a SMILES or an InChIKey")
    g.add_argument("--rotation", type=float, help="specific rotation at the sodium line, with its sign; give --at"); g.add_argument("--angle", type=float, help="instead: the angle in degrees that the polarimeter shows; --at then needs c and path")
    g.add_argument("--at", default="", metavar="LIST", help="how the rotation was measured, for example \"solvent=water,c=4,path=1\": c in g/100 mL, path in dm")
    g.add_argument("--reference-rotation", type=float, help="rotation of a pure form in the same solvent, for a molecule that is not in the table"); g.add_argument("--reference-form", help="which form your reference is, for example L or S")
    g.add_argument("--cd", metavar="FILE", help="circular dichroism: nm and signal, with its sign"); g.add_argument("--vcd", metavar="FILE", help="vibrational circular dichroism: cm-1 and signal"); g.add_argument("--roa", metavar="FILE", help="Raman optical activity; needs --chiral-reference")
    g.add_argument("--chiral-reference", metavar="FILE", help="the curve of a pure form, measured at the same concentration and path; gives how much of each form there is")
    g.add_argument("--chiral-hplc", metavar="LIST", help="peaks of a chiral column as minutes=area, for example \"10.2=95.1,12.4=4.9\""); g.add_argument("--chiral-standards", metavar="LIST", help="times of pure forms on that column, for example \"L=10.2,D=12.5\"")


def read(a, guess=None):
    """All chiral measurements among the arguments. guess: the molecule the spectra named, used when --molecule is left out."""
    mol = a.molecule or guess; out = {}
    if a.at and a.rotation is None and a.angle is None or a.chiral_standards and not a.chiral_hplc or a.chiral_reference and not (a.cd or a.vcd or a.roa):
        raise ValueError("--at goes with --rotation or --angle, --chiral-standards with --chiral-hplc, and --chiral-reference with --cd, --vcd or --roa")
    if (a.rotation is not None or a.angle is not None) and not mol:
        raise ValueError("a rotation needs --molecule: many substances share one value")
    if a.rotation is not None or a.angle is not None:
        out["optical rotation"] = rotation(mol, a.rotation, a.angle, a.at, a.reference_rotation, a.reference_form or "the reference form")
    for k, n in (("cd", "circular dichroism"), ("vcd", "vibrational circular dichroism"), ("roa", "Raman optical activity")):
        if getattr(a, k):
            out[n] = curve(k, *read_curve(getattr(a, k)), mol, read_curve(a.chiral_reference) if a.chiral_reference else None, a.reference_form)
    if a.chiral_hplc:
        out["chiral column"] = chiral_hplc(a.chiral_hplc, a.chiral_standards, mol)
    if not out:
        return {}
    hands = [h for h in (hand(v["form"]) for v in out.values() if v.get("form") and v["answer"] != "ABSTAIN") if h]
    r = dict(molecule=mol, measurements=out)
    for kind in ("LD", "RS", "+-"):       # L can't be held against R, nor either against a sign
        seen = [h for h in hands if h in kind]
        if len(set(seen)) > 1:
            r["conflict"] = f"the measurements disagree ({' and '.join(sorted(set(seen)))}): repeat one of them before you trust either"
        elif len(seen) > 1:
            r["agreement"] = f"the measurements agree: {seen[0]}"
    return r


def hand(form):
    """The letter or sign in the name of a form, or None."""
    m = re.match(r"\(?([LDRS]|[+-])\)?(?:-|$)", form or "")
    return m[1] if m else None


def from_spectra(result):
    """What mass spectra and NMR put first, when it is a molecule known to have mirror-image forms: (name, InChIKey block, named or only listed)."""
    known = {r["inchikey"][:14] for r in table()} | {m["inchikey"][:14] for m in library()[0]}
    for k in sorted(result, key=lambda k: -k.count("+")):        # two techniques together before one
        v = result[k]; top = (v.get("ranked") or [{}])[0]
        if top.get("inchikey14") in known:
            return top["name"], top["inchikey14"], v["answer"] != "ABSTAIN"


def show(r):
    L = []
    if not r:
        return ""
    if "note" in r:
        return "mirror-image forms: " + r["note"]
    for k, v in r["measurements"].items():
        L.append(f"{k}: {v['answer']}" + (f" ({v['reason']})" if v.get("reason") else ""))
        if v.get("share_range"):
            a, b = v["share_range"]
            L.append(f"  {a if a == b else f'{a} to {b}'} % {v['form']}" + (f", best guess {v['share']} %" if a != b else ""))
        elif v.get("shares"):
            L.append("  " + ", ".join(f"{q}: {s} %" for q, s in v["shares"].items()))
        if v.get("unassigned"):
            L.append(f"  not assigned: {', '.join(v['unassigned'])}")
        if v.get("same_formula"):
            L.append(f"  pure {', '.join(v['same_formula'])} would give this value too. Those are different sugars, not mirror images: NMR, infrared or Raman tells them apart")
        if v["answer"] == "ABSTAIN" and v.get("ranked"):
            L.append("  closest curves: " + ", ".join(f"{h['name']} {h['cosine']:.2f}" for h in v["ranked"][:3]))
        L += [f"  {t}" for t in (v.get("warnings") or []) + [v.get("note")] if t]
        if v.get("sources"):
            L.append("  from " + "; ".join(v["sources"][:3]))
    L += [r[k] for k in ("agreement", "conflict") if k in r]
    return "\n".join(L)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add_arguments(p); p.add_argument("--json", action="store_true"); a = p.parse_args(argv)
    try:
        r = read(a)
    except (ValueError, OSError) as e:
        print(f"could not go on: {e}", file=sys.stderr); return 2
    if not r:
        p.error("give a rotation, a CD, VCD or ROA curve, or the peaks of a chiral column. " + NEEDS)
    print(json.dumps(r, indent=1, default=str) if a.json else show(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
