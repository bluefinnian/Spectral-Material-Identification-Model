"""Our fracture labels against what the sources state: python -m fa.author_check. The rules are in reports/author_check_rules.md.

Reads data/fracture/labels.csv and author_statements.csv, writes results/author_check.json and .csv and reports/author_check.md. This is not Cohen's kappa."""
import json

import numpy as np
import pandas as pd

from .fracture import CLASSES, ROOT
from .score import SHORT, boot

D, MODES = ROOT / "data/fracture", CLASSES[:-1]
DEPOSIT, STATED = "zenodo_15510590", {"Ductile": "dimple", "Brittle": "cleavage"}


def table():
    """One row per crop whose source states one mode."""
    d = pd.read_csv(D / "labels.csv"); d = d[d.source.isin(["pmc_figures", DEPOSIT])]
    s = pd.read_csv(D / "author_statements.csv", keep_default_na=False)
    d = d.merge(s[["file", "panel", "author_class", "basis"]], on="file", how="left", validate="many_to_one")
    steel = d.source == DEPOSIT
    d.loc[steel, "author_class"] = d.depositor_label.map(STATED); d.loc[steel, "basis"] = "depositors' label: " + d.depositor_label.astype(str)
    return d[d.author_class.isin(MODES)].reset_index(drop=True)


def numbers(d):
    n = d[d.label_1 != "cannot_tell"]; same = lambda x: (x.label_1 == x.author_class).mean(); none = lambda x: (x.label_1 == "cannot_tell").mean()
    return dict(stated=len(d), groups=int(d.group.nunique()), named=len(n), same=int((n.label_1 == n.author_class).sum()), agreement=float(same(n)), interval_95=[float(v) for v in boot(n, same)],
                cannot_tell=int((d.label_1 == "cannot_tell").sum()), cannot_tell_share=float(none(d)), cannot_tell_interval_95=[float(v) for v in boot(d, none)])


def main():
    d = table(); parts = {"papers": d[d.source != DEPOSIT], "steel deposit": d[d.source == DEPOSIT]}
    o = {k: numbers(g) for k, g in parts.items()}; o["papers"]["plastics"] = numbers(parts["papers"][parts["papers"].author_class.str.startswith("polymer")]); o["papers"]["metals"] = numbers(parts["papers"][~parts["papers"].author_class.str.startswith("polymer")]); o["papers"]["by_class"] = {c: numbers(g) for c, g in parts["papers"].groupby("author_class")}
    d["same"] = np.where(d.label_1 == "cannot_tell", "", (d.label_1 == d.author_class).astype(str))
    d[["source", "group", "file", "subcrop", "panel", "author_class", "label_1", "same", "basis"]].to_csv(ROOT / "results/author_check.csv", index=False, lineterminator="\n")
    (ROOT / "results/author_check.json").write_text(json.dumps(o, indent=1) + "\n")
    pc = lambda x: f"{100 * x:.0f} %"; iv = lambda v: f"{100 * v[0]:.0f} to {100 * v[1]:.0f}"
    row = lambda h, x: f"| {h} | {x['stated']} | {x['groups']} | {x['same']} of {x['named']} | " + (f"{pc(x['agreement'])} ({iv(x['interval_95'])})" if x["named"] else "n/a") + f" | {x['cannot_tell']} ({pc(x['cannot_tell_share'])}) |"
    p, s = o["papers"], o["steel deposit"]; bad = d[d.same == "False"]
    m = pd.crosstab(parts["papers"].author_class, parts["papers"].label_1).reindex(index=MODES, columns=CLASSES, fill_value=0)
    md = f"""# Our fracture labels against what the sources state

**Where a paper states a fracture mode and our label names one, the two are the same for {p['same']} of {p['named']} crops ({pc(p['agreement'])}, {iv(p['interval_95'])} %). For {pc(p['cannot_tell_share'])} of the crops with a stated mode, our label says "cannot tell".** **The gap is in the plastics: {p['metals']['same']} of {p['metals']['named']} are the same for the four metal modes, but only {p['plastics']['same']} of {p['plastics']['named']} for brittle against ductile plastic.** In the steel deposit they are the same for {s['same']} of {s['named']}, and our label says "cannot tell" for {pc(s['cannot_tell_share'])}.

This is agreement with the authors' own words about their figures, by the [rules](author_check_rules.md) written before the comparison. **It is not a second labeller and not Cohen's kappa.** No second person has labelled the crops.

| Authors state | Crops | Papers or test series | Same, of those our label names | Agreement (95 % interval) | Our label: cannot tell |
|---|---|---|---|---|---|
{row('**Papers, all**', p)}
{chr(10).join(row(SHORT[c], p['by_class'][c]) for c in MODES if c in p['by_class'])}
{row('**Steel deposit** (ductile or brittle)', s)}

Splitting plastics from metals was decided after seeing the table. The metal modes include a few ceramics. Intervals are bootstrapped over papers or test series. An interval of 100 to 100 only says that no disagreement was seen.

## Papers: stated mode against our label

| Authors \\ our label | {' | '.join(SHORT[c] for c in CLASSES)} |
|{'---|' * (len(CLASSES) + 1)}
{chr(10).join('| ' + SHORT[c] + ' | ' + ' | '.join(str(v) for v in m.loc[c]) + ' |' for c in MODES)}

## Every disagreement

{('| Source | Image | Authors | Our label | What the statement rests on |' + chr(10) + '|---|---|---|---|---|' + chr(10) + chr(10).join(f"| {r.group} | {r.file} | {SHORT[r.author_class]} | {SHORT[r.label_1]} | {r.basis} |" for r in bad.itertuples())) if len(bad) else 'None.'}

No label was changed because of this comparison.

## What this can't show

- **The agreement on papers is flattered.** For some doubtful crops Claude had read the caption when it made the label, and which ones was not recorded. The steel deposit's own labels were in the same table as the crops, but were not used for labelling.
- **One reader on both sides.** Claude made the labels and also read the statements, with the labels hidden. Many statements are shortened in the file, not quoted word for word.
- **An author describes a figure or a specimen, and a label describes one crop.** A crop can miss the feature the authors mean.
- **Brittle against ductile plastic is the weakest pair of labels.** The authors' words are loose there too: crazing leaves drawn fibrils, and a rough surface is called ductile in some papers. Treat the classifier's answer on plastics with matching care.
- **Only {p['stated']} of {len(pd.read_csv(D / 'author_statements.csv'))} paper crops have a usable statement.** The others show panels the authors don't describe, name two modes, or only name the test.
- **The steel deposit says only ductile or brittle.** It can't check any finer distinction, and "brittle" was read as cleavage.
"""
    (ROOT / "reports/author_check.md").write_text(md); print(md)


if __name__ == "__main__":
    main()
