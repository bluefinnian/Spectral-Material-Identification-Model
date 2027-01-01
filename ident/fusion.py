"""Combine the calibrated answers of whatever channels a case has. Never an average of two answers that contradict each other.

Each channel contributes log p(class) - log(uniform), so a channel that says nothing changes nothing. A material a channel was never taught gets the
probability that channel leaves over. Weights and the answering limit come from cases built out of dev predictions.

Conflict: two channels each rule out every material the other still considers, at 95 % confidence, and neither calls the sample unfamiliar. With two
measurements, or when the others don't settle it, the answer is CONFLICT with the measurement to repeat: the one whose channel is less reliable on
instruments it has not seen, or whose own evidence is weaker. With three or more, one measurement that contradicts the rest is set aside and named.

Diffraction and morphology are refused. Diffraction has no calibrated probability, and an image does not carry chemical identity.
"""
import json
from dataclasses import dataclass, field
from itertools import combinations

import numpy as np, pandas as pd

from agents.harvest import ROOT

from .data import THIN
from .channels import thin, Calibration, Channel, Fitted, cluster_ci, dev_predictions, softmax, weighted_quantile, balanced_weights

FUSABLE = ("infrared", "raman", "reflectance", "dsc", "tga")
METHOD = {"infrared": "model", "raman": "model", "reflectance": "model", "dsc": "model", "tga": "model"}
ALPHA_CONFLICT = .05


@dataclass
class Evidence:
    channel: str
    classes: list
    p: np.ndarray
    kept: list            # materials still possible at 95 % confidence
    novel: bool
    alone: bool = True    # would this channel name one material by itself (90 % set of one, and the sample is familiar)?

    def __post_init__(self):
        if self.channel not in FUSABLE:
            raise ValueError(f"{self.channel} carries no calibrated material identity and is not fused")


def conflict_q(o, cal, method, alpha=ALPHA_CONFLICT):
    s = 1 - softmax(getattr(o, method), getattr(cal, "t_" + method))[np.arange(len(o.y)), np.searchsorted(o.classes, o.y)]
    return float(weighted_quantile(s, balanced_weights(o.group), min(1, (1 - alpha) * (1 + 1 / len(s)))))


def evidence(channel, classes, P, new, q, q_alone):
    return [Evidence(channel, list(classes), p, [c for c, v in zip(classes, p) if 1 - v <= q] or [classes[int(p.argmax())]], bool(n), bool((1 - p <= q_alone).sum() == 1 and not n and not thin(classes, int(p.argmax())))) for p, n in zip(P, new)]


def combine(ev, universe, weight=None):
    """Fused probabilities over universe, from a list of Evidence."""
    L, n = np.zeros(len(universe)), len(universe)
    for e in ev:
        if e.novel and len(ev) > 1:
            continue        # a channel that does not recognise the sample gives no vote on what it is
        d = dict(zip(e.classes, e.p))
        rest = max(1 - max(e.p), 1e-3) / n
        L += (weight or {}).get(e.channel, 1.) * np.log([max(d.get(c, rest), 1e-6) * n for c in universe])
    P = np.exp(L - L.max())
    return P / P.sum()


def find_conflict(ev, reliability):
    ev = [e for e in ev if not e.novel]
    for a, b in combinations(ev, 2):
        shared = set(a.classes) & set(b.classes)
        if a.kept[0] in shared and b.kept[0] in shared and not set(a.kept) & set(b.kept):
            weak = min((a, b), key=lambda e: reliability.get(e.channel, 0) * max(e.p))
            return dict(channels=[a.channel, b.channel], say={a.channel: a.kept, b.channel: b.kept}, repeat=weak.channel)
    return None


def top(e):
    return e.classes[int(np.argmax(e.p))]


def odd_one(ev, universe, limits, reliability, weight=None):
    """(channel, its materials, decision of the others) when exactly one measurement contradicts the rest: without it no conflict is left, at least two familiar
    measurements each put the same material first by themselves, and together they pass the limit for an answer. None otherwise."""
    good = []
    for e in ev if len(ev) > 2 else []:
        rest = [x for x in ev if x is not e]
        if e.novel or find_conflict(rest, reliability):
            continue
        d = decide(rest, universe, limits, reliability, weight)
        if d["status"] == "ANSWER" and sum(top(x) == d["answer"] for x in rest if not x.novel) >= 2:
            good.append((e.channel, e.kept, d))
    return good[0] if len(good) == 1 else None


def stance(ev, answer):
    """{channel: (what it says about the answer, its own first choice)}. "contradicts": it rules the answer out at 95 % confidence."""
    out = {}
    for e in ev:
        t = top(e)
        out[e.channel] = ("does not recognise the sample" if e.novel else "supports" if t == answer else "was never taught it" if answer not in e.classes else "leans elsewhere" if answer in e.kept else "contradicts", t)
    return out


def decide(ev, universe, limits, reliability, weight=None):
    """dict(status, answer, probabilities, conflict). status is ANSWER, ABSTAIN or CONFLICT. limits: the answering limit of each set of channels, because
    the same fused probability means less from DSC and TGA than from infrared and Raman. A set without a limit abstains.
    Two or more channels that each abstain do not add up to an answer: on dev cases such answers were right 80 % of the time, against 99 % when at least one
    channel named a material by itself."""
    limit = limits.get("+".join(sorted(e.channel for e in ev)), 1.01)
    P = combine(ev, universe, weight)
    c = find_conflict(ev, reliability)
    best = universe[int(P.argmax())]
    if c:
        o = odd_one(ev, universe, limits, reliability, weight)
        if o:
            return o[2] | dict(set_aside=dict(channel=o[0], says=o[1]))
        return dict(status="CONFLICT", answer=None, p=P, conflict=c, best=best)
    ok = P.max() >= limit and best not in THIN and not all(e.novel for e in ev) and (len(ev) == 1 or any(e.alone for e in ev))
    return dict(status="ANSWER" if ok else "ABSTAIN", answer=best if ok else None, p=P, conflict=None, best=best)


# ---------------------------------------------------------------- experiment
def _pool(y, spec, ev, universe):
    return {c: {s: [ev[i] for i in np.flatnonzero((y == c) & (spec == s))] for s in np.unique(spec[y == c])} for c in universe if (y == c).any()}


def build_cases(pools, rng, per_class, boot=False):
    """One record per channel for each case, drawn from the channel's own specimens of that material. The records come from different physical specimens."""
    cl = sorted({c for p in pools.values() for c in p if sum(c in q for q in pools.values()) >= 2} - THIN)
    out = []
    for c in cl:
        have = {k: p[c] for k, p in pools.items() if c in p}
        keys = {k: list(v) for k, v in have.items()}
        if boot:
            keys = {k: [v[i] for i in rng.integers(len(v), size=len(v))] for k, v in keys.items()}
        for _ in range(per_class):
            case = {}
            for k, v in keys.items():
                r = have[k][v[rng.integers(len(v))]]
                case[k] = r[rng.integers(len(r))]
            out.append((c, case))
    return out


def run_cases(cases, use, universe, limits, rel, weight):
    rows = []
    for c, case in cases:
        ev = [case[k] for k in use if k in case]
        if not ev:
            rows.append((c, None, "NONE", False)); continue
        r = decide(ev, universe, limits, rel, weight)
        rows.append((c, r["best"], r["status"], r["best"] == c))
    return pd.DataFrame(rows, columns=["y", "best", "status", "hit"])


def fit_limit(cases, universe, rel, weight, target=.9):
    """Smallest fused probability at which dev cases are right at least target of the time."""
    p, h = [], []
    for c, case in cases:
        P = combine(list(case.values()), universe, weight)
        p.append(P.max()); h.append(universe[int(P.argmax())] == c)
    o = np.argsort(-np.array(p))
    acc = np.cumsum(np.array(h)[o]) / np.arange(1, len(o) + 1)
    k = np.flatnonzero(acc >= target)
    return float(np.array(p)[o][k[-1]]) if len(k) else 1.01


def fit_limits(cases, channels, universe, rel, weight):
    """One limit per set of channels, from the dev cases that have all of them."""
    out = {}
    for n in range(1, len(channels) + 1):
        for s in combinations(sorted(channels), n):
            c = [(y, {k: e[k] for k in s}) for y, e in cases if all(k in e for k in s)]
            if len(c) >= 100:
                out["+".join(s)] = fit_limit(c, universe, rel, weight)
    return out


def experiment(results, seed=0, channels=("infrared", "raman", "reflectance", "dsc"), out=ROOT / "results"):
    """results: {channel: (Channel, Fitted, Calibration, Out, prediction table)} as evaluate() leaves them."""
    rng = np.random.default_rng(seed)
    dev, test, rel = {}, {}, {}
    universe = sorted({c for k in channels for c in results[k][1].classes})
    for k in FUSABLE:
        if k not in results:
            continue
        ch, f, cal, o, pred = results[k]
        m = METHOD[k]
        q = conflict_q(o, cal, m)
        P = softmax(getattr(o, m), getattr(cal, "t_" + m))
        w = balanced_weights(o.group)
        rel[k] = float((w * (o.classes[P.argmax(1)] == o.y)).sum())
        spec = (ch.d.source + "|" + ch.d.specimen).to_numpy()
        dev[k] = _pool(o.y, spec[o.idx], evidence(k, o.classes, P, cal.unknown(dict(top=o.top, **getattr(o, "more", {}))), q, cal.q[m]), universe)
        if k not in channels:
            continue        # TGA has no source to set aside, so it helps to set limits and is not scored here
        t = pred[pred.known]
        Pt = t[["P:" + c for c in f.classes]].to_numpy()
        test[k] = _pool(t.y.to_numpy(), (t.source + "|" + t.specimen).to_numpy(), evidence(k, f.classes, Pt, t.novel.to_numpy(), q, cal.q[m]), universe)
    dc = build_cases({k: dev[k] for k in channels}, rng, 150)
    weight = {k: 1. for k in dev}
    grid = [.25, .5, 1.]        # a weight under 1 says: this channel is more sure of itself on new instruments than it should be
    loss = lambda w: -np.mean([np.log(max(combine(list(c.values()), universe, w)[universe.index(y)], 1e-9)) for y, c in dc[::3]])
    for k in channels:
        weight[k] = min(grid, key=lambda g: loss({**weight, k: g}))
    limits = fit_limits(build_cases(dev, np.random.default_rng(seed + 2), 150), list(dev), universe, rel, weight)
    single = max(channels, key=lambda k: run_cases([c for c in dc if k in c[1]], (k,), universe, limits, rel, weight).hit.mean())
    subsets = [(k,) for k in channels] + [s for n in range(2, len(channels) + 1) for s in combinations(channels, n)]
    base = build_cases(test, np.random.default_rng(seed + 1), 200)
    boots = [build_cases(test, np.random.default_rng(1000 + seed * 100 + b), 25, boot=True) for b in range(100)]
    R = {s: run_cases(base, s, universe, limits, rel, weight) for s in subsets}
    B = {s: [run_cases(b, s, universe, limits, rel, weight) for b in boots] for s in subsets}
    ci = lambda v: [float(x) for x in np.nanquantile(v, [.025, .975])]
    rows = []
    for s in subsets:
        r = R[s]; k = r.status != "NONE"; a = r.status == "ANSWER"
        rows.append(dict(channels=" + ".join(s), cases=int(k.sum()), accuracy=r.hit[k].mean(), accuracy_ci=ci([b.hit[b.status != "NONE"].mean() for b in B[s]]), answered=a[k].mean(),
                         right_when_answered=r.hit[a].mean(), conflicts=(r.status[k] == "CONFLICT").mean(), conflict_one_side_right=None,
                         by_material={y: dict(cases=len(g), accuracy=g.hit.mean(), answered=(g.status == "ANSWER").mean(), wrong_answers=int(((g.status == "ANSWER") & ~g.hit).sum()),
                                              said_wrongly=g[(g.status == "ANSWER") & ~g.hit].best.value_counts().to_dict()) for y, g in r[k].groupby("y")}))
    gains, full = [], tuple(channels)
    def paired(s, t):       # same cases, only those where both sets have at least one channel
        f = lambda x, y: (lambda k: (x.hit[k].astype(float) - y.hit[k]).mean())((x.status != "NONE") & (y.status != "NONE"))
        return f(R[s], R[t]), ci([f(x, y) for x, y in zip(B[s], B[t])])
    for k in channels:
        rest = tuple(c for c in channels if c != k)
        has = [i for i, (_, c) in enumerate(base) if k in c and len(c) > 1]
        g, c = paired(full, rest)
        on = lambda X, Y, C: np.mean([float(X.hit.iloc[i]) - float(Y.hit.iloc[i]) for i, (_, q) in enumerate(C) if k in q and len(q) > 1])
        gains.append(dict(channel=k, gain_over_the_others=on(R[full], R[rest], base), ci=ci([on(x, y, b) for x, y, b in zip(B[full], B[rest], boots)]), cases=len(has)))
    versus = {}
    for k in channels:      # only the cases that have this channel
        d = lambda X, Y: (lambda q: (X.hit[q].astype(float) - Y.hit[q]).mean())(Y.status != "NONE")
        versus[k] = dict(difference=d(R[full], R[(k,)]), ci=ci([d(x, y) for x, y in zip(B[full], B[(k,)])]))
    odd = pd.concat([odd_table(odd_cases(p, np.random.default_rng(seed + 3)), universe, limits, rel, weight, w) for w, p in (("development", dev), ("held out", test))])
    odd.round(4).to_csv(out / f"fusion_odd_seed{seed}.csv", index=False)
    return dict(universe=universe, weight=weight, limit=limits, reliability=rel, best_single_on_dev=single, fusion_minus_single=versus, table=rows, gains=gains,
                note="Cases are assembled from different specimens of the same material, one record per channel, all from held-out sources.")


def odd_cases(pools, rng, per_class=60):
    """Cases with two or more channels as (material, channels, what was done, evidence, odd channel). For each clean case there is one in which one channel's
    record was swapped for that of another material: the SIMULATED mix-up of a sample, or a measurement that went wrong."""
    cl, out = sorted({c for p in pools.values() for c in p} - THIN), []
    for y, c in build_cases(pools, rng, per_class):
        for n in range(2, len(c) + 1):
            for s in combinations(c, n):
                clean = {k: c[k] for k in s}
                k = s[rng.integers(n)]
                other = [v for v in cl if v in pools[k] and v != y]
                w = pools[k][other[rng.integers(len(other))]]
                w = w[list(w)[rng.integers(len(w))]]
                out += [(y, n, "all of one material", clean, None), (y, n, "one swapped (SIMULATED)", {**clean, k: w[rng.integers(len(w))]}, k)]
    return out


def odd_table(cases, universe, limits, rel, weight, where):
    """With and without setting the odd one aside."""
    rows = []
    for y, n, kind, c, k in cases:
        ev = list(c.values())
        d = decide(ev, universe, limits, rel, weight)
        before = "CONFLICT" if find_conflict(ev, rel) else d["status"]
        said = [q for q, (v, t) in stance(ev, d["answer"]).items() if t != d["answer"] and v != "does not recognise the sample"] if d["answer"] else []
        rows.append(dict(sources=where, measurements=n, cases=kind, right=d["answer"] == y, wrong=d["answer"] not in (None, y), conflict=d["status"] == "CONFLICT", abstain=d["status"] == "ABSTAIN",
                         right_before=before == "ANSWER" and d["answer"] == y, wrong_before=before == "ANSWER" and d["answer"] != y, first=d["best"] == y, odd_named=(k in said) if k and d["answer"] == y else np.nan))
    t = pd.DataFrame(rows)
    return t.groupby(["sources", "cases", "measurements"]).agg(n=("right", "size"), **{c: (c, "mean") for c in ("right", "wrong", "conflict", "abstain", "right_before", "wrong_before", "first", "odd_named")}).reset_index()


REAL = ("dsc_biolldpe", "dsc_blacktea", "dsc_ldpefill", "dsc_ppcf", "dsc_rpp", "dsc_cups", "dsc_pepp_env", "dsc_plaphsq")


def real_cases(results, rel, weight, limits, universe, seed=0):
    """Specimens that were really measured by two or more methods. Every channel is refitted without the specimen's source. Includes filled samples, whose
    matrix polymer is the right answer."""
    ev = {}
    for k in ("infrared", "raman", "dsc", "tga"):
        ch, whole, cal, o, _ = results[k]
        q, m = conflict_q(o, cal, METHOD[k]), METHOD[k]
        y = matrix(ch.d)
        for s in REAL:
            i = np.flatnonzero((ch.d.source == s).to_numpy())
            if not len(i):
                continue
            seen = (ch.d.source.iloc[ch.dev] == s).to_numpy()
            f = Fitted(ch, ch.dev[~seen], seed) if seen.any() else whole
            r = f.raw(ch.X[i], ch.M[i], ch.z(i))
            P = cal.proba(r, m)
            for j, e in zip(i, evidence(k, f.classes, P, cal.unknown(r), q, cal.q[m])):
                ev.setdefault((s, ch.d.specimen.iloc[j], y[j]), {}).setdefault(k, []).append(e)
    rows = []
    for (s, spec, y), by in ev.items():
        if len(by) < 2 or y not in universe:
            continue
        # repeats of one channel on one specimen count as one measurement: their probabilities are averaged within the channel
        one = {}
        for k, v in by.items():
            v = [e for e in v if e.classes == v[0].classes]
            p = np.mean([e.p for e in v], 0)
            new = np.mean([e.novel for e in v]) > .5
            one[k] = Evidence(k, v[0].classes, p, sorted(set().union(*[e.kept for e in v]), key=lambda c: -p[v[0].classes.index(c)]), new, bool((1 - p <= results[k][2].q[METHOD[k]]).sum() == 1 and not new))
        r = decide(list(one.values()), universe, limits, rel, weight)
        rows.append(dict(source=s, specimen=spec, y=y, channels=" + ".join(one), fused=r["best"], status=r["status"], **{k: e.classes[int(e.p.argmax())] for k, e in one.items()}))
    return pd.DataFrame(rows)


def matrix(d):
    """The polymer that makes up most of a sample; mixtures without stated amounts give the first polymer named."""
    from agents.splits import MERGE
    out = []
    for y, c in zip(d.y, d.components if "components" in d else [None] * len(d)):
        if isinstance(c, str) and y == "mixture":
            c = json.loads(c)
            y = max(c, key=lambda k: c[k] or 0)
            y = MERGE.get(y, y)
        out.append(y)
    return np.array(out)


def main(seed=0):
    """Repeat the fusion part alone, on the saved held-out predictions of each channel."""
    from .evaluate import clean, corpus_version
    keep = {}
    for k in FUSABLE:
        ch = Channel(k)
        o = dev_predictions(ch, seed)
        keep[k] = ch, Fitted(ch, ch.dev, seed), Calibration.fit(o), o, pd.read_csv(ROOT / f"results/pred_{k}_seed{seed}.csv")
        print(k, flush=True)
    e = experiment(keep, seed) | dict(corpus=corpus_version())
    real_cases(keep, e["reliability"], e["weight"], e["limit"], e["universe"], seed).to_csv(ROOT / f"results/fusion_real_seed{seed}.csv", index=False)
    (ROOT / f"results/fusion_seed{seed}.json").write_text(json.dumps(clean(e), indent=1))


if __name__ == "__main__":
    main()
