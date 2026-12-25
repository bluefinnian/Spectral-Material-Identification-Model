"""Likely cause from material, fracture mode and context. The rules are rows of fa/rules.csv, one source each; this file only looks them up.

A row matches when every filled cell matches. Cells hold alternatives split by "|".
  mixture  "PE+PP": both were found, or the submitter says both are there. "filler>=20": the TGA residue is at least 20 per cent.
  context  words from the case file, for example "solvent" or "plating".
The match with the most filled cells comes first, because it uses the most of what is known.
"""
import csv, re
from pathlib import Path

TABLE = Path(__file__).with_name("rules.csv")
METAL_MODES = {"dimple", "cleavage", "intergranular"}
PLASTIC_MODES = {"polymer_brittle", "polymer_ductile"}
METALS = {"steel", "stainless steel", "aluminium", "titanium", "copper"}
CONTEXT = sorted({w for r in csv.DictReader(TABLE.open()) for w in r["context"].split("|") if w})


def load(path=TABLE):
    return list(csv.DictReader(Path(path).open()))


def _mixture(cell, components, residue):
    m = re.fullmatch(r"filler>=(\d+)", cell)
    if m:
        return residue is not None and residue >= float(m[1])
    return set(cell.split("+")) <= set(components)


def look_up(materials, mode, context=(), load_type=None, components=(), residue=None, table=None):
    """materials: the names the case may go by, for example ["stainless steel", "steel"].
    Returns (matches, best first; rows that lack only a context word nobody gave)."""
    hit, near = [], []
    context = set(context); unknown = context - set(CONTEXT)
    if unknown:
        raise ValueError(f"unknown context words {sorted(unknown)}; the table knows {CONTEXT}")
    for r in table or load():
        if mode not in r["mode"].split("|") or not set(materials) & set(r["applies_to"].split("|")):
            continue
        if r["mixture"] and not _mixture(r["mixture"], components, residue):
            continue
        if r["load"] and load_type not in r["load"].split("|"):
            continue
        if r["context"] and not context & set(r["context"].split("|")):
            near.append(r); continue
        hit.append(r)
    return sorted(hit, key=lambda r: -sum(bool(r[k]) for k in ("mixture", "load", "context"))), near


def consistent(material, mode):
    """A plastic does not break by dimples between inclusions, nor a metal by crazing. Fatigue occurs in both."""
    return not ((material in METALS and mode in PLASTIC_MODES) or (material not in METALS and mode in METAL_MODES))
