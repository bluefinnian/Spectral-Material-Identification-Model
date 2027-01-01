"""What the identification card says, read from its tables, so that no accuracy is typed into a report by hand.

  python -m fa.ident_facts      # rewrites blind/lod_matrix.csv from the mixture benchmark; after a freeze this file may not change
"""
import csv, json, re

import pandas as pd

from .fracture import ROOT

CHANNELS = ("Infrared", "Raman", "Reflectance", "DSC", "TGA")


def rows():
    for line in (ROOT / "reports/ident_card.md").read_text().splitlines():
        if line.startswith("|"):
            yield [x.strip().replace("**", "") for x in line.strip().strip("|").split("|")]


def held_out():
    """[channel, library search, trained model, records / specimens / sources] on held-out sources."""
    t = {}
    for c in rows():
        if len(c) == 7 and c[0] in CHANNELS and c[1] in ("library search", "trained model") and c[6].count("/") == 2:
            t.setdefault(c[0], {"n": c[6]})[c[1]] = c[3]
    if set(t) != set(CHANNELS):
        raise SystemExit(f"reports/ident_card.md: score table found for {sorted(t)} only")
    return [[k, v["library search"], v["trained model"], v["n"]] for k, v in t.items()]


def tool():
    """{channel: (answers known materials, right when it answers, silent on untaught ones)} for the rule the tool uses, on held-out sources."""
    t = {}
    for rule in ("both agree", "both agree, and nothing untaught is closer"):       # the second one is what the tool does, where a channel has it
        t.update({c[0]: (c[3], c[4], c[5].split(" of ")[0]) for c in rows() if len(c) == 7 and c[1:3] == ["held out", rule]})
    if not {"Infrared", "Raman"} <= set(t):
        raise SystemExit("reports/ident_card.md: no held-out rows for the second-opinion rule")
    return t


def compared():
    """Says in which channels the intervals of model and search overlap, from held_out()."""
    n = lambda s: [int(x) for x in re.search(r"\((\d+) to (\d+)\)", s).groups()]
    better = [k for k, a, b, _ in held_out() if n(b)[0] > n(a)[1]]; worse = [k for k, a, b, _ in held_out() if n(a)[0] > n(b)[1]]
    if not better + worse:
        return "The intervals of model and search overlap in every channel"
    return " and ".join([f"The model is clearly better than the search in {' and '.join(better)}"] * bool(better) + [f"{'the' if better else 'The'} search is clearly better in {' and '.join(worse)}"] * bool(worse)) + ". In the other channels their intervals overlap"


def listed():
    """{channel: share of held-out spectra whose right material comes first in the list the tool shows}, model and search together."""
    d = pd.read_csv(ROOT / "results/ranking.csv"); d = d[(d.part == "held out") & (d.ranked_by == "both")]
    return {r.channel: f"{100 * r['first']:.0f} %" for _, r in d.iterrows()}


def tga_mix():
    """The weight-loss score hangs on one easy class when that class is most of the curves: say so, with the score without it."""
    d = pd.read_csv(ROOT / "results/pred_tga_seed0.csv"); d = d[d.known]; top, n = d.y.value_counts().index[0], d.y.value_counts().iloc[0]
    if n <= len(d) / 2:
        return ""
    r = d[d.y != top]; right = lambda c: f"{100 * (r[c] == r.y).mean():.0f} %"
    return f"{n} of the {len(d)} TGA curves are {top.replace('hydrated cement paste, mortar or concrete', 'cement')}, which is easy to tell: without them the search is right on {right('search_label')} and the model on {right('model_label')}. "


def corpus():
    m = re.search(r"Corpus: version (\d+) of ([\d-]+) \((\d+) split records, (\w+)\)", (ROOT / "reports/ident_card.md").read_text())
    return f"Corpus version {m[1]} ({m[2]}, {int(m[3]):,} split records, {m[4]})."


def tga_classes():
    s = (ROOT / "reports/ident_card.md").read_text().split("### TGA")[1]
    return re.search(r"Classes: (.+?)\.", s)[1].split(", ")


def limits():
    """One spectrum, components unknown, SYNTHETIC: the worse of the instruments, None when not found at 50 per cent."""
    d = pd.read_csv(ROOT / "results/ir_lod_SYNTHETIC.csv")
    d = d[d.method == "least squares, identity unknown"]
    return [(k, a, b, None if g.limit_of_detection.isna().any() else round(100 * g.limit_of_detection.max(), 1)) for (k, a, b), g in d.groupby(["kind", "major", "minor"])]


def limits_from():
    """How the mixtures behind limits() were made: corpus version from the card, number of series from the table."""
    v = re.search(r"SYNTHETIC infrared limits[^.]*?used version (\d+)", (ROOT / "reports/ident_card.md").read_text())[1]
    n = sorted(set(pd.read_csv(ROOT / "results/ir_lod_SYNTHETIC.csv").series))
    return f"pure spectra of corpus version {v}, {' or '.join(f'{x:,}' for x in n)} mixtures for each share and pair on each instrument"


if __name__ == "__main__":
    if (ROOT / "blind/frozen.json").exists():
        raise SystemExit("the blind test is frozen")
    with (ROOT / "blind/lod_matrix.csv").open("w", newline="") as h:
        w = csv.writer(h, lineterminator="\n"); w.writerow(["kind", "major", "minor", "limit_percent"]); w.writerows([k, a, b, "" if v is None else v] for k, a, b, v in limits())
    print(json.dumps(dict(tool=tool(), corpus=corpus(), limits=len(limits()))))
