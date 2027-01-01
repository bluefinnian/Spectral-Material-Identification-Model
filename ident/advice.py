"""What to measure next: python -m ident.advice  -> results/advice.csv, results/advice_summary.csv

For each spectrum or curve the case does not have yet, the chance that the right material would then come first. It is worked out from the current ranking and from what that
measurement said about each candidate in laboratories it had not seen (development sources, each left out in turn). Only the predicted probabilities of those records are kept, no spectra.
Then a few fixed rules for questions a ranking cannot show: the grade, EVA against PE, a blend, a sample unlike anything known.
"""
import json

import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import fusion, values
from .channels import Calibration, Channel, dev_predictions, softmax
from .together import NEEDS

PER_CLASS, LEAST = 60, .02      # examples kept for each material and channel; a gain under two points is not worth a measurement
NAMES = dict(infrared="infrared (ATR)", raman="Raman", reflectance="near-infrared reflectance", dsc="DSC, heating run", tga="TGA", CHNS="CHNS elemental analysis (--chns)", elements="the elements, by EDS or XRF (--elements)")
# Molecules: the partner that helps a list of peaks most, and the share of right first places with it against alone, on pairs of measured spectra (reports/ident_card.md). Mirror images are beyond all of these.
PARTNER = dict(gcms=("c13", "EI_13C", "EI"), msms=("c13", "MSMS_13C", "MS/MS"), h1=("c13", "13C_1H", "1H"), c13=("h1", "13C_1H", "13C"))
MOLECULE = dict(c13="13C NMR (--c13)", h1="1H NMR (--h1)")


def examples(seed=0, channels=fusion.FUSABLE):
    """{channel: dict(classes, by={material: probabilities of up to 60 records, sources drawn equally often})}"""
    rng, out = np.random.default_rng(seed), {}
    for k in channels:
        o = dev_predictions(Channel(k), seed)
        cal, m = Calibration.fit(o), fusion.METHOD[k]
        P, by = softmax(getattr(o, m), getattr(cal, "t_" + m)), {}
        P = np.where(cal.unknown(dict(top=o.top, **getattr(o, "more", {})))[:, None], 1 / len(o.classes), P)       # a sample the channel does not recognise gives no vote
        for y in np.unique(o.y):
            i = np.flatnonzero(o.y == y)
            n = pd.Series(o.group[i]).value_counts()
            w = 1 / n[o.group[i]].to_numpy()
            by[y] = P[rng.choice(i, PER_CLASS, p=w / w.sum())].round(4).astype("f4")
        out[k] = dict(classes=list(o.classes), by=by)
    return out


def chance(p, universe, ex, weight):
    """Chance that the right material comes first after one more measurement, for the current probabilities p. A material without examples keeps its place only if it leads now."""
    now, n, total = np.log(np.maximum(p, 1e-9)), len(universe), 0.
    where = [ex["classes"].index(c) if c in ex["classes"] else -1 for c in universe]
    for i in np.flatnonzero(p > .01):
        V = ex["by"].get(universe[i])
        if V is None:
            total += p[i] * (i == p.argmax())
            continue
        rest = np.maximum(1 - V.max(1, keepdims=True), 1e-3) / n
        Q = np.where(np.array(where) >= 0, V[:, where], rest)
        total += p[i] * ((now + weight * np.log(np.maximum(Q, 1e-6) * n)).argmax(1) == i).mean()
    return float(total)


def number_examples(universe, cases=None):
    """{"density" or "CHNS": {material: one row of chances under each class of `universe` per sample measured}}, each sample judged by the values of other laboratories."""
    out = {}
    for kind, c, lab, sample, mixed, f in cases or values.cases():
        if c in universe and not mixed:
            out.setdefault(kind, {}).setdefault(c, []).append(f(universe))
    return {k: {c: np.array(v, "f4") for c, v in d.items()} for k, d in out.items()}


NUMBERS = ("CHNS",)     # the numbers worth suggesting. A density was tried and left out: on held-out cases it often put a wrong plastic first, because most plastics have a value from only one or two laboratories


def chance_number(p, by):
    """chance() for a density or an elemental analysis, which re-weighs the list."""
    total = 0.
    for i in np.flatnonzero(p > .01):
        rows = by.get(i)
        total += p[i] * (float(i == p.argmax()) if rows is None else np.mean([values.weigh(p, L)[0].argmax() == i for L in rows]))
    return float(total)


def chance_elements(p, universe):
    """chance() for EDS or XRF. An element that a material must hold and that is not there rules the material out; anything else seen may be a filler and says nothing."""
    need = [set(NEEDS.get(c, ())) for c in universe]
    return float(sum(p[i] * (np.where([n <= need[i] for n in need], p, 0).argmax() == i) for i in np.flatnonzero(p > .01)))


def rank(p, universe, ex, weights, have=(), numbers=None, elements=False):
    """[(measurement, chance)] best first, for what is not measured yet. numbers: number_examples(); elements: also weigh up EDS or XRF."""
    p = np.asarray(p, float)
    r = [(k, chance(p, universe, e, weights.get(k, 1.))) for k, e in ex.items() if k not in have]
    r += [(k, chance_number(p, {universe.index(c): v for c, v in d.items()})) for k, d in (numbers or {}).items() if k not in have]
    r += [("elements", chance_elements(p, universe))] if elements and "elements" not in have else []
    return sorted(r, key=lambda v: -v[1])


def splitting(formulas):
    """Elements that some of the candidate formulas hold and others do not, most telling first. Hydrogen is left out: no X-ray method sees it."""
    import re
    sets = [set(re.findall(r"[A-Z][a-z]?", f)) - {"H", "D"} for f in formulas]
    n = {e: sum(e in s for s in sets) for e in set().union(*sets)}
    return sorted((e for e, k in n.items() if k < len(sets)), key=lambda e: (abs(n[e] - len(sets) / 2), e))


def pattern(x, elements=None):
    """What to measure after a powder pattern that named nothing. x: the answer of Identifier.diffraction()."""
    c = x.get("candidates") or []
    if x["answer"] != "ABSTAIN" or not c:
        return []
    if not elements:
        e = splitting([q["formula"] for q in c[:5]])
        return [dict(measure=NAMES["elements"], why="a pattern alone never names a compound; with the elements the right one came first for 138 of 201 measured patterns, without them for 105" + (f". Among the first five, look for {', '.join(e[:5])}" if e and "too few" not in x.get("reason", "") else ""))]
    near = [q for q in c if q["formula"] in x.get("possible", [])]
    if len({q["formula"] for q in near}) == 1 < len(near):
        return [dict(measure="Raman", why="the closest phases have one formula and differ only in structure, which elements can't tell")]
    return []


def molecule(answers):
    """What to measure after one list of peaks of a molecule that got no name. answers: {option: answer of molecules.Finder}."""
    if len(answers) != 1 or next(iter(answers.values()))["answer"] != "ABSTAIN":
        return []
    k = next(iter(answers)); to, a, b = PARTNER[k][0], *GAIN[k]
    return [dict(measure=MOLECULE[to], why=f"on measured pairs the right molecule came first {b:.0%} of the time with both, and {a:.0%} with this one alone")]


GAIN = dict(gcms=(.80, .88), msms=(.64, .92), h1=(.75, .91), c13=(.87, .91))     # checked against results/ by tests/test_version4.py


def advise(case, universe, p, ex, weights, unfamiliar=(), numbers=None, have=()):
    """Up to three suggestions, most useful first: [dict(measure, why)]. case is the output of Identifier.case() so far; p its fused probabilities or None;
    unfamiliar: the channels that do not recognise the sample; numbers: number_examples(); have: "density", "CHNS" or "elements" when they are given already."""
    per, out = case["per_channel"], []
    say = lambda what, why: out.append(dict(measure=what, why=why)) if what not in [o["measure"] for o in out] else None
    if case["status"] == "CONFLICT":
        say(f"repeat the {case['conflict']['repeat']} measurement, on the same spot or piece", "the measurements contradict each other")
        return out
    blend = "mixture" in case
    if blend and "dsc" not in per:
        say("DSC, heating run", "the infrared reads as a mixture, and two plastics that crystallise melt at two temperatures; if you know the two materials, give them with --components")
    if unfamiliar and len(unfamiliar) == len([k for k in per if k in ex]):
        say("pyrolysis GC-MS for a plastic, or EDS and diffraction for a mineral or pigment", "the sample is unlike everything the tool was taught, so another spectrum of the same kinds will not settle it")
        return out
    answer = case.get("answer")
    if answer == "ABSTAIN" and p is not None:
        now = float(np.max(p))
        lead = [c for c, _ in case.get("ranked", [])[:2]]
        numbers = {k: v for k, v in (numbers or {}).items() if k in NUMBERS}
        order = [q for q in rank(p, universe, ex, weights, {*per, *have}, numbers, True) if q[1] >= now + LEAST]
        spectra, simple = [q for q in order if q[0] in ex], [q for q in order if q[0] not in ex]
        for k, v in spectra[:1] + simple[:1] + spectra[1:2] * (not simple):       # a second spectrum beat a number on held-out cases, so spectra come first and a number is the cheap way
            say(NAMES[k], f"estimated chance that the right material then comes first: {v:.0%}" + (f". The two to tell apart first are {lead[0]} and {lead[1]}" if not out and len(lead) > 1 else "") + (". It only reorders the list and never gives a name" if k not in ex else ""))
    if answer == "PE" and "raman" in per and "infrared" not in per:
        say(NAMES["infrared"], "Raman takes EVA for PE; the infrared ester line near 1740 cm-1 tells them apart")
    if answer in ("PE", "PA", "PET") and case.get("grade", {}).get("read_from") not in ("DSC melting point", "density"):
        say("DSC, heating run", {"PE": "its melting point tells HDPE from LDPE; a density does too (--density)", "PA": "its melting point tells PA6 from PA66", "PET": "its melting point tells PET from PBT"}[answer])
    if len({c for c, v in case.get("ranked", []) if v >= .05} & {"ABS", "PS", "SAN"}) >= 2 and answer not in ("ABS", "PS") and "raman" not in per:
        say(NAMES["raman"], "the nitrile line near 2237 cm-1, which ABS has and polystyrene does not, shows more often in Raman than in infrared")
    return out[:3]


def main(seed=0):
    """Does the advice pick the better second measurement? Held-out cases as in ident.fusion: records of one material from different specimens."""
    f, ex, U = json.loads((ROOT / f"results/fusion_seed{seed}.json").read_text()), examples(seed), None
    U, pools = f["universe"], {}
    C = [c for c in values.cases() if not c[4] and c[1] in U]; labs = sorted({c[2] for c in C}); half = set(labs[::2])
    learn, test = number_examples(U, [c for c in C if c[2] in half]), number_examples(U, [c for c in C if c[2] not in half])     # the advice knows other laboratories' values than the ones it is tested on
    rng = np.random.default_rng(seed + 6)
    for k in ("infrared", "raman", "reflectance", "dsc"):
        o = dev_predictions(Channel(k), seed); cal = Calibration.fit(o)
        t = pd.read_csv(ROOT / f"results/pred_{k}_seed{seed}.csv"); t = t[t.known]
        cl = [c[2:] for c in t if c.startswith("P:") and t[c].notna().all()]
        ev = fusion.evidence(k, cl, t[["P:" + c for c in cl]].to_numpy(), t.novel.to_numpy(), fusion.conflict_q(o, cal, fusion.METHOD[k]), cal.q[fusion.METHOD[k]])
        pools[k] = fusion._pool(t.y.to_numpy(), (t.source + "|" + t.specimen).to_numpy(), ev, U)
    rows = []
    for y, c in fusion.build_cases(pools, np.random.default_rng(seed + 5), 200):
        for a in c:
            rest = [k for k in c if k != a]
            one = fusion.decide([c[a]], U, f["limit"], f["reliability"], f["weight"])
            if len(rest) < 2 or one["status"] == "ANSWER":
                continue
            order = rank(one["p"], U, {k: ex[k] for k in rest}, f["weight"])
            hit = {k: float(fusion.combine([c[a], c[k]], U, f["weight"]).argmax() == U.index(y)) for k in rest}
            more = {}
            for k, d in test.items():
                if y in d:
                    hit[k] = float(values.weigh(one["p"], d[y][rng.integers(len(d[y]))])[0].argmax() == U.index(y)); more[k] = learn.get(k, {})
            wide = rank(one["p"], U, {k: ex[k] for k in rest}, f["weight"], numbers=more)[0][0]
            now = one["p"].max(); gain = {k for k, v in rank(one["p"], U, {}, {}, numbers=more) if v >= now + LEAST}       # the numbers that look worth it to the tool
            rows.append(dict(y=y, density_looks_worth_it="density" in gain, chns_looks_worth_it="CHNS" in gain, with_numbers_advice=wide, with_numbers_advised=hit[wide], with_numbers_case=bool(more), first=a, now=one["best"] == y, said=one["p"].max(), advice=order[0][0], expected=order[0][1], advised=hit[order[0][0]], average=np.mean([hit[k] for k in rest]), best=max(hit[k] for k in rest), **{"with_" + k: v for k, v in hit.items()}))
    t = pd.DataFrame(rows)
    t.round(3).to_csv(ROOT / "results/advice.csv", index=False)
    s = t.groupby("first").agg(cases=("y", "size"), materials=("y", "nunique"), right_now=("now", "mean"), advised=("advised", "mean"), expected=("expected", "mean"), average=("average", "mean"), best=("best", "mean"), advice=("advice", lambda v: v.value_counts(normalize=True).round(2).to_dict()),
                              **{"with_" + k: ("with_" + k, "mean") for k in pools}).reset_index()
    s.round(3).to_csv(ROOT / "results/advice_summary.csv", index=False)
    print(s.round(3).to_string())
    w = t[t.with_numbers_case]
    r = [dict(first=f, number=k, cases=len(g), materials=g.y.nunique(), right_now=g.now.mean(), right_after=g["with_" + k].mean()) for k, c in (("density", "density_looks_worth_it"), ("CHNS", "chns_looks_worth_it")) for f, g in w[w[c]].groupby("first")]
    r = pd.DataFrame(r).round(3); r.to_csv(ROOT / "results/advice_numbers.csv", index=False); print(r.to_string())
    print(w.groupby("first").agg(cases=("y", "size"), spectra_only=("advised", "mean"), numbers_too=("with_numbers_advised", "mean"), density=("with_density", "mean"), chns=("with_CHNS", "mean"), advice=("with_numbers_advice", lambda v: v.value_counts(normalize=True).round(2).to_dict())).round(3).to_string())


if __name__ == "__main__":
    main()
