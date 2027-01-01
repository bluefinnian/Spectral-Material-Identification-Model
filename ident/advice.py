"""What to measure next: python -m ident.advice  -> results/advice.csv, results/advice_summary.csv

For each spectrum or curve the case does not have yet, the chance that the right material would then come first. It is worked out from the current ranking and from what that
measurement said about each candidate in laboratories it had not seen (development sources, each left out in turn). Only the predicted probabilities of those records are kept, no spectra.
Then a few fixed rules for questions a ranking cannot show: the grade, EVA against PE, a blend, a sample unlike anything known.
"""
import json

import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import fusion
from .channels import Calibration, Channel, dev_predictions, softmax

PER_CLASS, LEAST = 60, .02      # examples kept for each material and channel; a gain under two points is not worth a measurement
NAMES = dict(infrared="infrared (ATR)", raman="Raman", reflectance="near-infrared reflectance", dsc="DSC, heating run", tga="TGA")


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


def rank(p, universe, ex, weights, have=()):
    """[(channel, chance)] best first, for channels not measured yet."""
    return sorted(((k, chance(np.asarray(p), universe, e, weights.get(k, 1.))) for k, e in ex.items() if k not in have), key=lambda v: -v[1])


def advise(case, universe, p, ex, weights, unfamiliar=()):
    """Up to three suggestions, most useful first: [dict(measure, why)]. case is the output of Identifier.case() so far; p its fused probabilities or None;
    unfamiliar: the channels that do not recognise the sample."""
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
        for k, v in [q for q in rank(p, universe, ex, weights, per) if q[1] >= now + LEAST][:2]:
            say(NAMES[k], f"estimated chance that the right material then comes first: {v:.0%}")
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
            rows.append(dict(y=y, first=a, now=one["best"] == y, said=one["p"].max(), advice=order[0][0], expected=order[0][1], advised=hit[order[0][0]], average=np.mean(list(hit.values())), best=max(hit.values()), **{"with_" + k: v for k, v in hit.items()}))
    t = pd.DataFrame(rows)
    t.round(3).to_csv(ROOT / "results/advice.csv", index=False)
    s = t.groupby("first").agg(cases=("y", "size"), materials=("y", "nunique"), right_now=("now", "mean"), advised=("advised", "mean"), expected=("expected", "mean"), average=("average", "mean"), best=("best", "mean"), advice=("advice", lambda v: v.value_counts(normalize=True).round(2).to_dict()),
                              **{"with_" + k: ("with_" + k, "mean") for k in pools}).reset_index()
    s.round(3).to_csv(ROOT / "results/advice_summary.csv", index=False)
    print(s.round(3).to_string())


if __name__ == "__main__":
    main()
