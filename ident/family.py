"""Metals and alloys that fit no grade on file: what sort of alloy the composition makes, and the grades it is closest to, with what differs.

guess(composition, instrument) -> dict(kind="alloy", sort, why, like). The sort follows the definitions that the trade uses: the base element, then the main additions. Stainless steels are told apart by their nickel
and chromium equivalents, titanium by its aluminium and molybdenum equivalents. Carbon steel against tool steel is settled by the closest grades, because that is a matter of use.
python -m ident.family [final] scores it on grades that are hidden together with their other names.
"""
import re, sys, zlib

import numpy as np, pandas as pd

from agents.harvest import ROOT

from . import assay, grade

REL, FLOOR, NEAR, FAR = .25, .3, 5, 12        # how wide a step away from a grade's limits counts as one, and how many grades vote; further away than FAR steps, or with another base, a grade isn't worth naming
NAME = {"Al": "aluminium alloy", "Cu": "copper alloy", "Ti": "titanium alloy", "Ni": "nickel alloy", "Co": "cobalt alloy", "Mg": "magnesium alloy", "Zn": "zinc alloy", "Zr": "zirconium alloy", "Sn": "tin alloy", "Pb": "lead alloy", "Ag": "silver alloy",
        "Au": "gold alloy", "Pt": "platinum alloy", "Pd": "palladium alloy", "W": "tungsten alloy", "Mo": "molybdenum alloy", "Ta": "tantalum alloy", "Nb": "niobium alloy", "V": "vanadium alloy", "Cr": "chromium alloy", "Mn": "manganese alloy", "Fe": "iron alloy"}


def sort(c):
    """(family, sort, why) from the definitions. c: wt %."""
    g = lambda *es: sum(c.get(e) or 0. for e in es); total = sum(c.values()); base = max(c, key=c.get); v = c[base]; say = lambda e: f"{e} {g(e):.3g}"; main = [e for e in c if c[e] >= 5]
    if len(main) >= 4 and v < 50 and base not in ("Ni", "Fe", "Co") or len(main) >= 5 and v < 30:
        return "other", "alloy of several main elements (high-entropy type)", ", ".join(say(e) for e in sorted(main, key=c.get, reverse=True))
    if {"Ni", "Ti"} <= set(c) and g("Ni", "Ti") > 90 and 40 < g("Ni") < 62:
        return "other", "nickel-titanium (shape-memory or superelastic)", f"{say('Ni')}, {say('Ti')}"
    if base == "Al":
        k = max(("Cu", "Mn", "Si", "Mg", "Zn", "Li", "Fe", "Sn"), key=lambda e: g(e) * (1.6 if e in ("Cu", "Zn") else 1)); cast = g("Si") > 4 or g("Cu") > 7
        if 100 - v < 1.3 and max(g("Cu"), g("Mg"), g("Mn")) < .25 and g("Si", "Fe") < 1.1:
            return "Al", "nearly pure aluminium (1000 series type)", f"{100 - v:.2g} % of other elements"
        if g("Si") > .25 and g("Mg") > .3 and g("Mg") < 1.6 and g("Si") < 2 and g("Zn") < 1 and g("Cu") < 1.3:
            return "Al", "aluminium-magnesium-silicon (6000 series type)", f"{say('Mg')}, {say('Si')}"
        t = {"Cu": "aluminium-copper (2000 series type)", "Mn": "aluminium-manganese (3000 series type)", "Si": "aluminium-silicon (casting or 4000 series type)", "Mg": "aluminium-magnesium (5000 series type)", "Zn": "aluminium-zinc (7000 series type)", "Li": "aluminium-lithium (8000 series type)",
             "Fe": "aluminium-iron (8000 series type)", "Sn": "aluminium-tin (bearing type)"}[k]
        return "Al", t, say(k) + (", so more likely cast than wrought" if cast else "")
    if base == "Cu":
        if 100 - v < 2:
            return "copper", "nearly pure or lightly alloyed copper", f"{100 - v:.2g} % of other elements"
        if g("Ni") > 5 and g("Zn") > 10:
            return "copper", "nickel silver", f"{say('Ni')}, {say('Zn')}"
        k = max(("Zn", "Sn", "Al", "Ni", "Si", "Mn", "Be"), key=lambda e: g(e) * dict(Sn=1.5, Al=3., Si=3., Be=20., Ni=.9).get(e, 1))
        return "copper", dict(Zn="brass", Sn="bronze (tin bronze)", Al="aluminium bronze", Ni="cupronickel", Si="silicon bronze", Mn="manganese bronze", Be="beryllium copper")[k] + (", leaded" if g("Pb") > .5 else ""), say(k) + (f", {say('Pb')}" if g("Pb") > .5 else "")
    if base == "Ti":
        al, mo = g("Al") + g("Sn") / 3 + g("Zr") / 6 + 10 * g("O"), g("Mo") + g("V") / 1.5 + 1.6 * g("Cr") + 2.5 * g("Fe") + .28 * g("Nb") + .22 * g("Ta") + .44 * g("W"); w = f"aluminium equivalent {al:.1f}, molybdenum equivalent {mo:.1f}"
        return ("titanium", "nearly pure titanium (alpha)", f"{100 - v:.2g} % of other elements") if 100 - v < 1.5 else ("titanium", "alpha or near-alpha titanium" if mo < 2 else "alpha-beta titanium" if mo < 9 else "beta titanium", w)
    if base == "Ni" or base == "Fe" and g("Ni") > 30 and g("Cr", "Co", "Mo") > 10:
        if 100 - v < 1.5:
            return "nickel", "nearly pure nickel", f"{100 - v:.2g} % of other elements"
        if g("Cu") > 15:
            return "nickel", "nickel-copper (Monel type)", say("Cu")
        if g("Al", "Ti") > 2.2 and g("Cr") > 4:
            return "nickel", "nickel superalloy, age-hardened (Al and Ti)", f"{say('Al')}, {say('Ti')}"
        if g("Mo", "W") > 11:
            return "nickel", "nickel-molybdenum (Hastelloy type)", f"{say('Mo')}, {say('Cr')}"
        return "nickel", "nickel-chromium-iron (Inconel or Incoloy type)" if g("Cr") > 8 else "nickel alloy", ", ".join(say(e) for e in ("Cr", "Fe", "Mo", "Nb") if g(e) > 2)
    if base == "Fe":
        C, Cr, Ni = g("C"), g("Cr"), g("Ni"); given = c.get("C") is not None; heavy = g("W") + 2 * g("Mo"); blind = "" if given else "; carbon wasn't given, and it matters here"
        if 30 < Ni < 56 and Cr < 8 and C < 1:
            return "nickel", "iron-nickel, controlled expansion or soft magnetic (Invar type)", say("Ni")
        if not given and g("Si") > 1.7 and Cr < 6:
            return "iron", "cast iron" + (", austenitic (Ni-Resist type)" if Ni > 12 else " or silicon steel"), say("Si") + blind
        if C > 2.1 and Cr < 11 or g("Si") > 1.4 and C > 1.9 or Ni > 12 and C > 1.4 and Cr < 6:
            return "iron", "cast iron" + (", austenitic (Ni-Resist type)" if Ni > 12 else ", white or alloyed" if Cr > 3 else ""), f"{say('C')}, {say('Si')}"
        if Cr >= 10.3 and C <= 1.25 and not (g("Mo", "W", "V") > 4 and (C > .5 or not given and Ni < 2)) and not (Ni < 1 and g("V") > .6):
            cr, ni = Cr + g("Mo") + 1.5 * g("Si") + .5 * g("Nb") + (2 * g("Ti") if Ni < 2 else 0), Ni + 30 * (C if given else .05) + 20 * (g("N") if c.get("N") is not None else .05 if g("Mn") < 3 else .2) + .5 * g("Mn"); w = f"nickel equivalent {ni:.1f}, chromium equivalent {cr:.1f}"
            if 3 < Ni < 9.5 and Cr < 17.8 and (g("Cu") > 1.2 or g("Al") > .6 or g("Ti") > .7 and Ni > 6 and Cr < 13) or Ni > 20 and g("Ti") > 1.5:
                return "stainless", "precipitation-hardening stainless steel", ", ".join(say(e) for e in ("Cr", "Ni", "Cu", "Al", "Ti") if g(e) > .5)
            if Cr > 19.5 and g("Ni", "Mn") < 11.5 and ni > 2 and ni < cr * .55 and C < .1 and Ni > .9:
                return "stainless", "duplex stainless steel", w
            if Ni + g("Mn") > 6.5 and ni > 8:
                return "stainless", "austenitic stainless steel", w
            return "stainless", "martensitic stainless steel" if C > .13 or Ni > 1.1 and Cr < 18 else "martensitic or ferritic stainless steel" if not given or Cr < 14 and C > .07 else "ferritic stainless steel", say("Cr") + (f", {say('C')}" if given else blind)
        if g("Mn") > 10:
            return "steel", "high-manganese steel", say("Mn")
        if Ni > 15 and Cr < 6 and C < .1:
            return "tool steel", "maraging steel", f"{say('Ni')}, {say('Co')}"
        if heavy > 11 and g("V") > .7 and (C > .6 or not given):
            return "tool steel", "high-speed tool steel", ", ".join(say(e) for e in ("W", "Mo", "V", "Co") if g(e) > .5)
        if Cr > 10.3 or Cr > 4 and C > .8:
            return "tool steel", "cold-work tool steel", say("Cr") + (f", {say('C')}" if given else blind)
        if (Cr > 2.9 and g("Mo", "W", "V") > 1.3 or g("W") > 8 or g("Mo") > 4) and (C > .2 or not given):
            return "tool steel", "hot-work tool steel", ", ".join(say(e) for e in ("Cr", "Mo", "W", "V") if g(e) > .3) + blind
        added = g("Cr", "Ni", "Mo", "V", "W", "Co") + max(g("Mn") - 1.65, 0) + max(g("Si") - .6, 0); band = "low-carbon" if C < .25 else "medium-carbon" if C < .6 else "high-carbon"
        plain = Cr < .3 and Ni < .3 and g("Mo") < .08 and g("V") < .1 and g("W") < .3 and g("Mn") < 1.65 and g("Si") < .6
        return "steel", ("plain carbon steel" if plain else "low-alloy steel" if added < 5 else "alloy steel") + (f", {band}" if c.get("C") is not None else ""), ", ".join(say(e) for e in ("C", "Mn", "Cr", "Ni", "Mo", "Si", "V") if g(e) > (.05 if e in "CV" else .5))
    fam = dict(Co="cobalt", Mg="magnesium", Zn="zinc").get(base, "other")
    return fam, (f"{NAME[base]}" if base in NAME else f"alloy rich in {assay.NAMES.get(base, base)}") if 100 - v >= 1.5 else f"nearly pure {assay.NAMES.get(base, base)}", ", ".join(say(e) for e in sorted(c, key=c.get, reverse=True)[1:4])


def nearest(comp, unseen=grade.MINOR, leave_out=(), top=NEAR, more="public", rel=None, floor=None):
    """[(grade, distance)], closest first, one name per alloy. The distance is counted in steps of REL x value + FLOOR wt % outside the limits."""
    r, f = rel or REL, floor or FLOOR; T = grade.table(more); tol = lambda e, v: (r * v + (.05 if e in grade.MINOR else f)); d = sorted(((grade.misfit(comp, t, tol, unseen), not t["common"], g) for g, t in T.items() if g not in leave_out)); out, seen = [], set()
    for m, _, g in d:
        a = grade.aliases(g, more)
        if not a & seen:
            out.append((g, round(m, 2)))
        seen |= a
        if len(out) == top:
            break
    return out


def guess(comp, instrument="unknown", measured=None, leave_out=(), more="public"):
    blind = assay.BLIND[instrument]; unseen = {e for e in blind if e not in comp and e not in (measured or ())}; T = grade.table(more)
    near = nearest(comp, unseen | {e for e in grade.MINOR if e not in comp}, leave_out, more=more); fam, s, why = sort(comp)
    if fam in ("steel", "tool steel") and not s.startswith(("high-speed", "maraging", "hot-work", "cold-work", "high-manganese")):
        w = {}
        for g, d in near:
            w[T[g]["family"]] = w.get(T[g]["family"], 0) + 1 / (.3 + d)
        if w.get("tool steel", 0) > 1.5 * w.get("steel", 0):
            fam, s = "tool steel", f"tool steel, {s}"
    tol = assay.tolerance(instrument)
    base = max(comp, key=comp.get); near = [(g, d) for g, d in near if T[g]["balance"] == base and d < FAR]
    return dict(kind="alloy", family=fam, sort=s, why=why, like=[dict(name=g, steps=d, off=grade.outside(comp, T[g], tol, unseen)[:3]) for g, d in near[:3]])


def show(g):
    L = ["EDUCATED GUESS, not an identification: no grade on file fits this composition.", f"  sort of alloy: {g['sort']} ({g['why']})"]
    return "\n".join(L + ([] if g["like"] else ["    no grade on file comes near"]) + [f"    {'closest grade' if not i else 'then'}: {q['name']}" + (f"; differs in {'; '.join(q['off'])}" if q["off"] else "") for i, q in enumerate(g["like"])])


# What a grade's number says about its sort, without looking at the composition: the trade's own numbering.
AISI = {"austenitic": "201 202 204 301 302 303 304 305 308 309 310 314 316 317 321 347 348 384 385", "ferritic": "405 409 429 430 434 436 439 442 444 446", "martensitic": "403 410 414 416 420 422 431 440"}


def by_number(g, family):
    n = g.split(" / ")[0]; m = re.search(r"\d+", n); d = m[0] if m else ""
    if family == "stainless":
        k = re.search(r"\b(\d{3})(?!\d)", n)
        if k and re.match(r"(AISI |SUS )?\d{3}", n):
            return next((s + " stainless" for s, q in AISI.items() if k[1] in q.split()), None)
        return "precipitation-hardening" if "PH" in n else "duplex" if n in ("2205", "2304", "2507", "DIN 1.4462", "DIN 1.4362", "AISI 329") else None
    if family == "Al" and re.fullmatch(r"\d{4}A?", n):
        return {"1": "nearly pure", "2": "2000", "3": "3000", "4": "4000", "5": "5000", "6": "6000", "7": "7000", "8": "8000"}[n[0]]
    if family == "copper" and n[0] == "C":
        k = int(d[:3])
        return "nearly pure" if k < 200 else "brass" if k < 500 or 833 <= k < 900 else "tin bronze" if k < 560 or 900 <= k < 950 else "aluminium bronze" if 606 <= k < 645 or 950 <= k < 960 else "silicon bronze" if 647 <= k < 662 else "cupronickel" if 700 <= k < 730 else "nickel silver" if 730 <= k < 800 else None
    if family == "tool steel":
        k = n.replace("AISI ", "").replace(" ", "").replace("-", "")
        return "high-speed" if re.match(r"[MT]\d+(?!\d*-)", k) and not k.startswith("T70") else "hot-work" if re.match(r"H\d", k) else "cold-work" if re.match(r"D\d", k) else "maraging" if "Maraging" in n else None
    return None


def draw(t, rng, instrument):
    """A sample of the grade: each element evenly within its limits, then read with the error of the instrument, which doesn't see some."""
    low = lambda e, lo, hi: max(lo, hi - .7) if e == "C" and t["family"].endswith(" iron") else lo        # the sheets of the cast irons only give the most carbon
    v = {e: rng.uniform(low(e, lo, hi), hi) for e, (lo, hi) in t["limits"].items() if e != t["balance"]}; s = sum(v.values()); v[t["balance"]] = max(100 - s, 1.); tol = assay.tolerance(instrument); z = sum(v.values()); v = {e: 100 * q / z for e, q in v.items()}
    return {e: max(q + rng.normal() * tol(e, q) / 2, 0.) for e, q in v.items() if e not in assay.BLIND[instrument] and q > 0}


def score(final=False, n=8):
    T = grade.table("public"); f = pd.read_csv(ROOT / "data/outside_final_kinds.csv", keep_default_na=False); aside = set(f[f.what == "alloy grade"].name); rows = []
    for g in (sorted(aside & set(T)) if final else [g for g in T if g not in aside]):
        t = T[g]; a = grade.aliases(g, "public"); hide = {q for q in T if grade.aliases(q, "public") & a} | {q for q in T if T[q]["family"] == t["family"] and T[q]["limits"] == t["limits"]}; hide |= set() if final else aside
        for ins in ("spark emission", "handheld XRF"):
            rng = np.random.default_rng(abs(hash_(g + ins)))
            for _ in range(n):
                q = guess(draw(t, rng, ins), ins, leave_out=hide); want = by_number(g, t["family"]); iron = lambda x: "iron" if x.endswith("iron") else x; near = T[q["like"][0]["name"]]["family"] if q["like"] else ""
                rows.append(dict(grade=g, family=t["family"], instrument=ins, family_right=iron(t["family"]) == iron(q["family"]), nearest_right=iron(near) == iron(t["family"]), number_says=want, sort_right=None if want is None else want.replace(" stainless", "").replace("tin bronze", "bronze (tin") in q["sort"], said=q["sort"]))
    d = pd.DataFrame(rows); part = "final" if final else "dev"; m = d.assign(sort_right=d.sort_right.astype(float)); out = []
    for ins, e in m.groupby("instrument"):
        for fam, h in [("all", e), *e.groupby("family")]:
            k = h.groupby("grade")[["family_right", "nearest_right", "sort_right"]].mean(); out.append(dict(instrument=ins, family=fam, grades=len(k), family_right=round(k.family_right.mean(), 3), nearest_grade_in_family=round(k.nearest_right.mean(), 3), with_a_telling_number=int(k.sort_right.notna().sum()), sort_right=round(k.sort_right.mean(), 3)))
    out = pd.DataFrame(out); out.to_csv(ROOT / f"results/outside_alloys_{part}.csv", index=False); print(out.to_string())
    return d


def hash_(s):
    return zlib.crc32(s.encode())


if __name__ == "__main__":
    d = score("final" in sys.argv)
    if "final" not in sys.argv:
        k = d[(d.sort_right == False) | ~d.family_right]; print(k.groupby(["instrument", "grade", "number_says", "said"], dropna=False).size().reset_index().to_string())
