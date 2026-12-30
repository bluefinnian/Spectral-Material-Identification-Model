"""Tables and figures of the fracture classifier: python -m fa.score. Reads results/fracture_*.csv, writes reports/fracture_card.md and figures."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import ident_facts
from .fracture import CLASSES, NAMES, ROOT

R, FIG = ROOT / "results", ROOT / "reports/figures"
SHORT = dict(dimple="dimple", cleavage="cleavage", intergranular="intergranular", fatigue="fatigue", polymer_brittle="plastic, brittle", polymer_ductile="plastic, ductile", cannot_tell="cannot tell")
MODES = CLASSES[:-1]
SRC = dict(pmc_figures="figures from papers", zenodo_15510590="steel tests in hydrogen", zenodo_18666995="Ti-6Al-4V fatigue", zenodo_7039989="polyamide 12", mendeley_zbj6f2bwbm="nylon 12, irradiated")


def authors():
    """Agreement with what the sources state, from python -m fa.author_check. It is not a kappa."""
    a = json.loads((R / "author_check.json").read_text()); p, s = a["papers"], a["steel deposit"]
    return dict(p=p, s=s, short=f"Where a source paper states a mode and the label names one, they are the same for {p['same']} of {p['named']} crops: {p['metals']['same']} of {p['metals']['named']} for the metal modes, but only {p['plastics']['same']} of {p['plastics']['named']} for brittle against ductile plastic")


def boot(d, f, n=1000):
    """95 % interval over specimens, because crops of one specimen are not independent."""
    g = [x for _, x in d.groupby("group")]; r = np.random.default_rng(0)
    v = [f(pd.concat([g[i] for i in r.integers(0, len(g), len(g))])) for _ in range(n)]
    return np.nanpercentile(v, [2.5, 97.5])


def ece(p, ok, bins=10):
    b = np.minimum((p * bins).astype(int), bins - 1)
    return sum((b == k).mean() * abs(p[b == k].mean() - ok[b == k].mean()) for k in set(b))


def matrix(d, col):
    return pd.crosstab(d.label_1, d[col]).reindex(index=CLASSES, columns=CLASSES, fill_value=0)


def plots(d, m):
    plt.rcParams.update({"font.size": 8.5, "font.family": "DejaVu Sans"}); FIG.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(5.6, 4.3)); s = m.div(m.sum(1), axis=0).to_numpy()
    ax.imshow(s, cmap="Blues", vmin=0, vmax=1); ax.set_xticks(range(7), [SHORT[c] for c in CLASSES], rotation=35, ha="right"); ax.set_yticks(range(7), [f"{SHORT[c]} ({m.loc[c].sum()})" for c in CLASSES])
    for i in range(7):
        for j in range(7):
            if m.iat[i, j]:
                ax.text(j, i, m.iat[i, j], ha="center", va="center", color="white" if s[i, j] > .55 else "#1c2733")
    ax.set_xlabel("tool's answer, with the right to abstain"); ax.set_ylabel("label 1 (crops)"); fig.tight_layout(); fig.savefig(FIG / "fracture_confusion.png", dpi=200); plt.close(fig)
    fig, ax = plt.subplots(figsize=(3.9, 3.6)); ok = (d.forced == d.label_1).to_numpy(); q = np.quantile(d.p_max, np.linspace(0, 1, 9)); b = np.clip(np.searchsorted(q, d.p_max, "right") - 1, 0, 7)
    x = [d.p_max[b == k].mean() for k in range(8)]; y = [ok[b == k].mean() for k in range(8)]; e = [1.96 * np.sqrt(v * (1 - v) / (b == k).sum()) for k, v in enumerate(y)]
    ax.plot([0, 1], [0, 1], color="#9fb0c0", lw=1); ax.errorbar(x, y, e, marker="o", color="#1f4e79", lw=1.2, ms=4, capsize=2)
    ax.set(xlabel="stated probability", ylabel="share right", xlim=(.2, 1), ylim=(.2, 1.02)); [ax.spines[s].set_visible(False) for s in ("top", "right")]; fig.tight_layout(); fig.savefig(FIG / "fracture_calibration.png", dpi=200); plt.close(fig)


def main():
    d = pd.read_csv(R / "fracture_predictions.csv"); far = pd.read_csv(R / "fracture_offtopic.csv"); sc = json.loads((R / "fracture_scores.json").read_text()); kap = json.loads((R / "fracture_kappa.json").read_text())
    ok = d.forced == d.label_1; m = matrix(d, "answer"); plots(d, m)
    p = lambda v: "n/a" if v != v else f"{100 * v:.0f} %"
    known = d[d.label_1 != "cannot_tell"]; named = d[d.answer != "cannot_tell"]
    acc = lambda x: (x.forced == x.label_1).mean(); prec = lambda x: (x.answer == x.label_1)[x.answer != "cannot_tell"].mean()
    ans = lambda x: (x.answer != "cannot_tell")[x.label_1 != "cannot_tell"].mean(); keep = lambda x: (x.answer == "cannot_tell")[x.label_1 == "cannot_tell"].mean()
    o = dict(crops=len(d), specimens=int(d.group.nunique()), accuracy_forced=acc(d), accuracy_interval=list(boot(d, acc)), balanced_forced=float(np.mean([(g.forced == c).mean() for c, g in d.groupby("label_1")])),
             probe_accuracy=float((d.probe == d.label_1).mean()), largest_class=float(d.label_1.value_counts(normalize=True).iloc[0]), precision_answered=prec(d), precision_interval=list(boot(d, prec)),
             answered_when_mode_visible=ans(d), abstained_when_label_cannot_tell=keep(d), ece=float(ece(d.p_max.to_numpy(), ok.to_numpy())),
             offtopic_abstained=float((far.called == "cannot_tell").mean()), offtopic_images=int(far.groupby(["category", "image"]).ngroups), kappa=kap["status"])
    rec = []
    for c in CLASSES:
        g = d[d.label_1 == c]; f = lambda x: (x.forced == c).mean(); lo, hi = boot(g, f)
        rec.append([NAMES[c], len(g), g.group.nunique(), f"{p(f(g))} ({100 * lo:.0f} to {100 * hi:.0f})", p((g.answer == c).mean()), p((g.probe == c).mean()), p((d[d.answer == c].label_1 == c).mean())])
    o["recall_forced"] = {c: float((d[d.label_1 == c].forced == c).mean()) for c in CLASSES}; o["recall_answered"] = {c: float((d[d.label_1 == c].answer == c).mean()) for c in CLASSES}
    dep = d[d.depositor_label.notna()]
    T = lambda h, r: "\n".join(["| " + " | ".join(h) + " |", "|" + "---|" * len(h)] + ["| " + " | ".join(str(x) for x in q) + " |" for q in r])
    by = [[SRC[s], len(g), g.group.nunique(), p(acc(g)), p(prec(g)), p(ans(g))] for s, g in d.groupby("source")]
    ct = pd.crosstab(dep.label_1, dep.depositor_label); two = dep[dep.label_1.isin(["dimple", "cleavage"]) & dep.depositor_label.isin(["Ductile", "Brittle"])]
    agree = ((two.label_1 == "dimple") == (two.depositor_label == "Ductile")).mean(); o["depositor_agreement"] = float(agree); o["depositor_crops"] = len(two)
    nl = pd.read_csv(R / "fracture_new_laboratory.csv"); nm = nl[nl.answer != "cannot_tell"]
    o["new_lab"] = dict(crops=len(nl), specimens=int(nl.group.nunique()), forced=acc(nl), named=len(nm), named_right=int((nm.answer == nm.label_1).sum()), showing=int((nl.label_1 != "cannot_tell").sum()))
    papers = d[d.label_1.isin(["intergranular", "fatigue", "polymer_brittle"])]
    cat = far.assign(a=far.called == "cannot_tell").groupby("category").agg(images=("image", "nunique"), a=("a", "mean")).sort_values("a")
    worst = far[far.called != "cannot_tell"].called.value_counts(normalize=True)
    au = authors()
    md = f"""# Fracture classifier card

**Forced to choose, it is right on {p(o['accuracy_forced'])} of {len(d)} crops from specimens it has never seen ({100 * o['accuracy_interval'][0]:.0f} to {100 * o['accuracy_interval'][1]:.0f} %). When it names a mode it is right {p(o['precision_answered'])} of the time ({100 * o['precision_interval'][0]:.0f} to {100 * o['precision_interval'][1]:.0f} %). It names one for {p(o['answered_when_mode_visible'])} of the crops that show one. It stays silent on {p(o['offtopic_abstained'])} of {o['offtopic_images']:,} pictures that aren't fracture surfaces.**

Kappa with a second person: **{'none. No second person has labelled the crops, so every score here measures agreement with one labeller' if kap['status'] == 'PENDING' else f"{kap['kappa']:.2f} ({kap['interval_95'][0]:.2f} to {kap['interval_95'][1]:.2f}), raw agreement {p(kap['agreement'])}"}**. Label 1 was made by Claude, an AI model, by looking at the crops twice (the unclear nylon crops added later only once). For some doubtful crops from papers it also read the caption, so label 1 is not fully independent of the authors' own wording.

**Against the authors' own words:** {au['short']}. For {p(au['p']['cannot_tell_share'])} of the {au['p']['stated']} crops with a stated mode, the label says cannot tell. This is not a kappa: [author_check.md](author_check.md) has the rules, every disagreement and why the figure is flattered.

**On a new laboratory it does much worse.** Before the irradiated nylon 12 set was added, the earlier model (621 crops) was tried on it: {len(nl)} crops, {o['new_lab']['specimens']} specimens, half of them fibre-filled, from a laboratory and a microscope it had never seen. Forced to choose, it was right on {p(acc(nl))}. It named a mode for {len(nm)} crops and was right on {o['new_lab']['named_right']}. The set is small and I chose its crops, but this is the better guess for a part from your bench. Those crops have since been added to the training set, so there is no untouched laboratory left until the blind test.

## Per-class recall

{T(['Class', 'Crops', 'Specimens or papers', 'Recall, forced (95 % interval)', 'Recall, may abstain', 'Recall, no fine-tuning', 'Right when named'], rec)}

Five folds, and no specimen, paper or test series is on both sides. "No fine-tuning" is a logistic regression on the frozen network. It reaches {p(o["probe_accuracy"])} overall against {p(o["accuracy_forced"])}, so **fine-tuning the last stage brought {"no gain" if o["probe_accuracy"] >= o["accuracy_forced"] else "a gain"} here**. The fine-tuned model stays the main one, because that was fixed before the first run. Always saying the largest class gives {p(o['largest_class'])}.

## Confusion matrix

![Confusion matrix](figures/fracture_confusion.png)

{T(['Label 1 \\ answer'] + [SHORT[c] for c in CLASSES], [[SHORT[c], *m.loc[c]] for c in CLASSES])}

## Calibration

![Calibration](figures/fracture_calibration.png)

Expected calibration error {o['ece']:.2f}. Eight equal groups of crops, bars are 95 % intervals. For each fold the temperature, the probability limit (between {min(r['p_min'] for r in sc['rules']):.2f} and {max(r['p_min'] for r in sc['rules']):.2f}) and the distance limit come from the other four folds. The models that made those four folds' predictions had seen this fold's crops, a small leak into three numbers.

## Pictures it must not answer

NFFA-EUROPE SEM set, {o['offtopic_images']:,} of about 22,000 images in 10 categories, never used in training or for a limit. Average over the five models.

{T(['Category', 'Images', 'Abstains'], [[c.replace('_', ' '), int(r.images), p(r.a)] for c, r in cat.iterrows()])}

When it does answer, it most often says {' or '.join(f"{SHORT[c]} ({p(v)})" for c, v in worst.head(2).items())}.

## What to distrust

{T(['Source', 'Crops', 'Specimens or papers', 'Right if forced', 'Right when it names a mode', 'Names a visible mode'], by)}

- **Class and source go together.** {p((papers.source == 'pmc_figures').mean())} of the intergranular, fatigue and brittle-plastic crops come from papers, and most dimple and cleavage crops come from one steel deposit. Part of the score may be the look of a source. All crops are brought to the same brightness and contrast to weaken that.
- **"Specimen" is coarse.** For the steel it means one alloy in one gas, because the files don't name specimens. For figures it means one paper.
- **The steel deposit has labels of its own.** On the {len(two)} crops where I say dimple or cleavage and its authors say ductile or brittle, we agree on {p(agree)}. That is a check of my labels, not the second-person kappa.
- **Ti-6Al-4V fatigue is mostly unusable for this.** Striations are rarely visible at the resolution of those scans, so only 6 of its 47 crops are labelled fatigue, whatever the test was.
- **Paper figures show textbook examples.** A photo of a real broken part is harder.

Depositor labels against label 1 for the steel crops:

{T(['Label 1'] + list(ct.columns), [[SHORT[i], *r] for i, r in ct.iterrows()])}
"""
    (ROOT / "reports/fracture_card.md").write_text(md); (R / "fracture_summary.json").write_text(json.dumps(o, indent=1)); print(json.dumps(o, indent=1)); print(m.to_string())
    t = ident_facts.tool()
    st = dict(
        identify_unknown=f"The identifier sometimes gives a name to a material it was never taught: in the held-out test it stayed silent on {t['Infrared'][2]} of untaught infrared spectra and {t['Raman'][2]} of untaught Raman spectra.",
        identify_instrument=f"On instruments it had not seen, the trained model was not clearly better than a plain library search for spectra, so it answers only where both agree and no material it was not taught lies closer. It then answered {t['Infrared'][0]} of the infrared cases and {t['Raman'][0]} of the Raman cases, and {t['Infrared'][1]} and {t['Raman'][1]} of those answers were right. That rule was set after a first look at these instruments, and one odd laboratory can move the figure by ten points.",
        mixture=f"One infrared spectrum usually misses a blend and names its main component. For most pairs the second plastic must reach {min(v for k, _, _, v in ident_facts.limits() if v and k == 'polymer pair'):.0f} to 50 % or more to be found, and that limit comes from synthetic mixtures only.",
        fracture_score=f"The fracture classifier was right on {p(o['precision_answered'])} of the crops for which it named a mode, on specimens it had not seen, and it named a mode for {p(o['answered_when_mode_visible'])} of the crops that show one. On {len(nl)} crops from a laboratory that was in no training data, an earlier version was right on only {p(acc(nl))} when forced to choose.",
        fracture_labels="Its training labels were made by one labeller, an AI model. " + (f"No second person has checked them. {au['short']}." if kap["status"] == "PENDING" else f"Cohen's kappa with a second person is {kap['kappa']:.2f}."),
        rules="The cause is looked up in a table and is a likely mechanism, not a proof. It is only as good as the history the submitter gave.",
        blind="The blind test on parts of known material has not been scored yet, so the overall accuracy of this report on real parts is unknown.")
    from .blind import status
    if status() != "PENDING":
        st["blind"] = "Blind test on parts of known material: " + status() + "."
    (ROOT / "fa/method_facts.json").write_text(json.dumps(dict(statements=st, sources=dict(identify="reports/ident_card.md", fracture="reports/fracture_card.md", blind="blind/PROTOCOL.md")), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
