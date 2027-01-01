"""How often ident/chiral.py is right: python -m ident.chiral_test. Every number in reports/chiral_card.md comes from here."""
import csv
import json
from collections import Counter
from pathlib import Path
from unittest import mock

import numpy as np

from . import chiral as C

GRID = np.arange(190, 261.)


def verdict(r, form):
    return "abstains" if r["answer"] == "ABSTAIN" else "right" if r["form"] == form else "wrong"


def rotations():
    """Each published value read with that value taken out of the table, where another one in the same solvent is left. As printed, and with the sign turned."""
    T = C.table(); out = []
    for i, r in enumerate(T):
        rest = T[:i] + T[i + 1:]
        if not any(q["inchikey"] == r["inchikey"] and q["solvent"] == r["solvent"] and q["source"] + q["reference"] + str(q["rotation"]) != r["source"] + r["reference"] + str(r["rotation"]) for q in rest):
            continue
        with mock.patch.object(C, "table", lambda rest=rest: rest):
            for sign, form in ((1, r["name"]), (-1, r["mirror_name"])):
                v = C.rotation(r["inchikey"], sign * r["rotation"], at=dict(solvent=r["solvent"])); out.append((r["name"], r["solvent"], sign * r["rotation"], verdict(v, form), v.get("share"), v["answer"]))
    return out


def samples():
    with open(C.DATA / "test_rotations.csv", newline="") as f:
        out = []
        for r in csv.DictReader(f):
            own = [q for q in C.table() if q["inchikey"] and q["rotation"] != float(r["rotation"])]
            with mock.patch.object(C, "table", lambda own=own: own):
                v = C.rotation(r["molecule"], float(r["rotation"]), at=dict(solvent=r["solvent"]))
            form = r["form"] if r["form"] != "Levopropoxyphene" else "mirror image of Propoxyphene"
            out.append((r["form"], r["solvent"], float(r["rotation"]), verdict(v, form), v.get("share"), v["answer"]))
    return out


def mixtures():
    """Curves of L and D mixed in known amounts: the form from the library, the amount from the pure D curve of the same concentration."""
    t = json.loads((C.DATA / "test_curves.json").read_text()); pure = {(m["molecule"], m["mM"]): np.array(m["y"]) for m in t["mixtures"] if m["L"] == 0}; out = []
    for m in t["mixtures"]:
        if m["L"]:
            k = m["molecule"]; form = ("L-" if m["L"] > 50 else "D-") + k; w = GRID >= 195
            a = C.curve("cd", GRID[w], m["y"][5:], k); b = C.curve("cd", GRID[w], m["y"][5:], k, (GRID[w], pure[k, m["mM"]][5:]), "D-" + k)
            out.append((k, m["mM"], m["L"], verdict(a, form), verdict(b, form if form[0] == "D" else "mirror image of D-" + k), round(50 - 50 * b.get("excess", 0)) if b["answer"] != "ABSTAIN" else None))
    return out


def unnamed():
    """The form of an amino acid the library has never seen: its own curves are taken out. As measured, and turned over."""
    M, Y = C.library(); out = []
    for i, m in enumerate(M):
        if m["kind"] != "cd" or "benzoin" in m["name"]:
            continue
        keep = [j for j, q in enumerate(M) if q["inchikey"][:14] != m["inchikey"][:14]]; ok = np.isfinite(Y[i])
        with mock.patch.object(C, "library", lambda keep=keep: ([M[j] for j in keep], Y[keep])):
            for s in (1, -1):
                form = m["name"] if s > 0 else m["mirror_name"]; out.append((form, verdict(C.curve("cd", C.AXIS["cd"][ok[:211]], s * Y[i][ok]), form[0])))
    return out


def opposites():
    """Curves of both forms, both measured: one in the library, the other asked."""
    M, Y = C.library(); out = []; t = json.loads((C.DATA / "test_curves.json").read_text())["benzoin_R"]
    out.append(("(R)-benzoin", verdict(C.curve("cd", t["x"], t["y"], "benzoin"), "(R)-benzoin")))
    own = [i for i, m in enumerate(M) if "tryptophan" in m["name"]]
    for i in own:
        keep = [j for j in range(len(M)) if j != i]; ok = np.isfinite(Y[i])
        with mock.patch.object(C, "library", lambda keep=keep: ([M[j] for j in keep], Y[keep])):
            out.append((M[i]["name"], verdict(C.curve("cd", C.AXIS["cd"][ok[:211]], Y[i][ok], "tryptophan"), M[i]["name"])))
    return out


def impostors():
    """Every vibrational curve asked as every other terpene: how many get a form they should not get."""
    M, Y = C.library(); own = [i for i, m in enumerate(M) if m["kind"] == "vcd"]; bad = n = 0
    for i in own:
        for j in own:
            if M[i]["inchikey"][:14] != M[j]["inchikey"][:14]:
                n += 1; bad += C.curve("vcd", C.AXIS["vcd"], np.nan_to_num(Y[i]), M[j]["inchikey"])["answer"] != "ABSTAIN"
    return bad, n


def solvents():
    """Molecules whose sign differs between two solvents."""
    by = {}
    for r in C.table():
        if abs(r["rotation"]) >= 1:
            by.setdefault(r["inchikey"], {}).setdefault(r["solvent"], []).append(r["rotation"])
    two = {k: v for k, v in by.items() if len(v) > 1}; flips = [k for k, v in two.items() if len({np.sign(x) for w in v.values() for x in w}) > 1]
    name = {r["inchikey"]: r["name"] for r in C.table()}
    return len(two), [name[k] for k in flips]


def main():
    R, S, X, U, O = rotations(), samples(), mixtures(), unnamed(), opposites(); two, flips = solvents()
    n = lambda q, i: dict(Counter(r[i] for r in q))
    print("published values, left out one at a time:", n(R[::2], 3), "| with the sign turned:", n(R[1::2], 3)); print("  not right:", [r for r in R[::2] if r[3] != "right"])
    low = [r[4] for r in R[::2] if r[4]]; print("  share read for these pure forms: median", np.median(low), "lowest", min(low), "| called more than, not pure:", sum("more " in r[5] for r in R[::2]))
    print("opposite forms and commercial samples:", n(S, 3)); [print("  ", *r) for r in S]
    print("CD mixtures, form from the library:", n(X, 3), "| with a pure reference:", n(X, 4), "| largest error of the L share:", max(abs(r[5] - r[2]) for r in X if r[5] is not None)); [print("  ", *r) for r in X]
    print("CD, amino acid not in the library and not named:", n(U, 1), [r for r in U if r[1] != "right"]); print("CD, opposite form measured:", O)
    print("VCD, curve of another terpene given a form: %d of %d" % impostors())
    print(f"sign differs between solvents: {len(flips)} of {two} molecules with more than one", flips)


if __name__ == "__main__":
    main()
