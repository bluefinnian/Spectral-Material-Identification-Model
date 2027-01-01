"""The "biological material" option: the person says that the sample is a biological molecule or material (protein, sugar, wood, silk, bone ...).

data/biological.csv lists the classes that count, each with a pattern for the substances filed under their own names. The same list marks the biological records for training.
The option narrows lists; it never adds a name. A spectrum that reads as something else, such as PET, loses its name, and the answer says what it reads as.
It gives no names at all until a model is trained and scored on biological records: ident.build then stores b["biological"] = {"names": True}. Why: results/biological.csv,
where the version 7 model meets the spectra of agents/biology.py for the first time (python -m ident.biological, 614 spectra): it named 91 and 17 were right.
Diffraction, mass spectra and NMR are not narrowed: their lists hold crystal structures and single molecules, which the table does not describe.
"""
import csv, functools, re, sys

from agents.harvest import ROOT

NOT_NARROWED = ("xrd",)
LISTS_ONLY = "the model knows too few biological materials to name one, so it lists the closest"


@functools.lru_cache
def table():
    with open(ROOT / "data/biological.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    return {r["class"]: r["kind"] for r in rows}, [(re.compile(r["pattern"], re.I), r["kind"]) for r in rows if r["pattern"]]


@functools.lru_cache(maxsize=None)
def kind(name):
    """"biological molecule", "biological material" or None, for a class or a substance name."""
    classes, patterns = table()
    name = str(name)
    return classes.get(name) or next((k for p, k in patterns if p.search(name.replace("_", " "))), None)


def closer(names, X, M, answer, top):
    """The biological material on file that is not taught and lies closer than any taught one, or "". Unlike names.closer() it counts varieties of the answer too."""
    import numpy as np
    use = np.array([bool(kind(n)) and n != answer for n in names.t.name], bool)
    if not use.any():
        return ""
    c = np.where(use, names.likeness(X[None], M[None])[0], -1)
    return str(names.t.name.iloc[int(c.argmax())]) if c.max() > top else ""


def narrow(out, full, listed, may_name=False):
    """out: the result of Identifier.case(). full: {channel or "together": every (class, probability)}. listed: {channel: every untaught material on file that is at all alike}.
    may_name: the model was scored on biological records and may name them."""
    bio = lambda pairs, n: [q for q in pairs if kind(q[0]) and q[1] >= .01][:n]
    reads = []
    for k, a in out["per_channel"].items():
        if k in NOT_NARROWED or k not in full:
            continue
        if a["answer"] != "ABSTAIN" and not kind(a["answer"]):
            reads.append(a["answer"])
            a |= dict(reason=f"it reads as {a['answer']}, which is not a biological material", answer="ABSTAIN")
            for q in ("grade_lean", "grade_hint", "crystallinity_percent", "nitrile_line"):
                a.pop(q, None)
        elif a["answer"] != "ABSTAIN" and not may_name:
            a |= dict(reason=LISTS_ONLY, answer="ABSTAIN")
        a["ranked"], a["library_search"] = bio(full[k], 5), [q for q in a["library_search"] if kind(q[0])]
        if "on_file_by_mass" in a:
            a["on_file_by_mass"] = [c for c in a["on_file_by_mass"] if kind(c["name"])]
        a["on_file"] = [c for c in listed.get(k, []) if kind(c["name"])][:10]
    if "on_file_together" in out:
        from . import names
        out["on_file_together"] = names.together({k: [c for c in v if kind(c["name"])] for k, v in listed.items()})
    if not full:
        return out
    if out["status"] == "ANSWER" and not kind(out["answer"]):
        reads.insert(0, out["answer"])
        out["status"] = out["answer"] = "ABSTAIN"
        for q in ("grade", "set_aside"):
            out.pop(q, None)
    elif out["status"] == "ANSWER" and not may_name:
        out["status"] = out["answer"] = "ABSTAIN"
        out["reason"] = LISTS_ONLY
    if not kind(out.get("leading")):        # what the other techniques would be held against
        out.pop("leading", None); out.pop("stance", None)
    out.pop("mixture", None)        # its shares are of plastics
    out["ranked"] = bio(full.get("together") or next(iter(full.values())), 5) if out["status"] != "CONFLICT" else []
    out["biological"] = dict(given=True, reads_as=next(iter(dict.fromkeys(reads)), None))
    if reads and out["status"] == "ABSTAIN":
        out["reason"] = f"you said that the sample is biological, but it reads as {reads[0]}, which is not. Check the sample, or leave the option out"
    elif out["status"] == "ABSTAIN" and not out["ranked"] and not any(a.get("on_file") for a in out["per_channel"].values()):
        out["reason"] = "no biological material on file resembles it"
    return out


def look(part=0, parts=1):
    """Every infrared and Raman spectrum of agents/biology.py through the tool, with and without the option. At most 40 of a class from one source."""
    import numpy as np, pandas as pd, torch
    from agents.harvest import OUT
    from .identify import Identifier
    torch.set_num_threads(1)
    d = pd.concat([pd.read_parquet(f, columns=["record_id", "source_id", "material_raw", "material_label", "measurement_type", "axis", "values"]) for f in sorted(OUT.glob("bio_*.parquet"))])
    d = d[d.measurement_type.isin(["infrared", "raman"])].groupby(["source_id", "material_label", "measurement_type"]).head(40)
    tool, rows = Identifier(), []
    for r in d.iloc[part::parts].to_dict("records"):
        for option in (False, True):
            o = tool.case({r["measurement_type"]: (np.asarray(r["axis"], float), np.asarray(r["values"], float))}, biological=option, ir_kind="absorbance")
            rows.append(dict(record_id=r["record_id"], source=r["source_id"], substance=r["material_raw"], material=r["material_label"], channel=r["measurement_type"], option=option, answer=o["answer"], reason=o.get("reason") or o["per_channel"][r["measurement_type"]].get("reason", "")))
    return pd.DataFrame(rows)


def main():
    import pandas as pd
    from multiprocessing import get_context
    with get_context("spawn").Pool(4) as p:
        d = pd.concat(p.starmap(look, [(i, 4) for i in range(4)])).sort_values(["record_id", "option"])
    d["named"], d["right"] = d.answer != "ABSTAIN", d.answer == d.material
    s = d.groupby(["channel", "option", "material"]).agg(spectra=("named", "size"), named=("named", "sum"), right=("right", "sum"), names=("answer", lambda a: "; ".join(f"{k} {n}" for k, n in a[a != "ABSTAIN"].value_counts().items()))).reset_index()
    s.to_csv(ROOT / "results/biological.csv", index=False)
    print(s.to_string(), d.groupby(["channel", "option"])[["named", "right"]].sum(), sep="\n")


if __name__ == "__main__":
    sys.exit(main())
