"""Many measurements of one sample: which of them back the answer and which do not. It reports, it never changes the answer.

Infrared, Raman, reflectance, DSC and TGA are combined in ident/fusion.py. Everything else (a density, a refractive index, an elemental analysis, elements from EDS or XRF, DMA, evolved gas,
ToF-SIMS, pyrolysis, EELS) has too few reference laboratories for a calibrated probability, so it is held against the answer here instead of being mixed into it."""
import re

import numpy as np

NEEDS = {"PVC": ("Cl",), "PTFE": ("F",), "PVDF": ("F",), "silicone": ("Si",), "quartz": ("Si",), "calcite": ("Ca",), "talc": ("Mg", "Si"), "iron oxide": ("Fe",)}
UNLIKELY = .05      # a number that is this much less likely for the answer than for the best plastic speaks against it
ALSO = {"PVOH": "PVA", "polydimethylsiloxane": "silicone", "HDPE": "PE", "LDPE": "PE", "LLDPE": "PE", "MDPE": "PE"}


def plain(name):
    """The class a reference material belongs to, or its own name."""
    s = str(name).strip()
    m = re.search(r"\(([A-Z]{2,5})\)$", s)
    s = m.group(1) if m else s
    s = ALSO.get(s, s)
    return "PA" if re.fullmatch(r"PA ?\d+", s) else s


def by_list(names, answer):
    """A shortlist, best first, held against the answer."""
    c = list(dict.fromkeys(plain(n) for n in names))
    if answer not in c:
        return "does not list it", c[0] if c else ""
    k = c.index(answer)
    return "supports" if k == 0 else f"has it in place {k + 1}", c[0]


def by_number(likelihood, classes, answer):
    """A number's chance under each class (NaN without a reference value)."""
    L = np.asarray(likelihood, float)
    if answer not in classes or not np.isfinite(L[classes.index(answer)]):
        return "has no reference value for it", ""
    return ("contradicts" if L[classes.index(answer)] < UNLIKELY * np.nanmax(L) else "fits"), str(classes[int(np.nanargmax(L))])


def by_elements(seen, answer, maybe=()):
    """An element the material must hold and that was not seen. Extra elements say nothing: fillers, pigments and flame retardants bring them.
    maybe: elements the measurement leaves open, such as fluorine in EDS; they neither back nor contradict."""
    miss = [e for e in NEEDS.get(answer, ()) if e not in seen and e not in maybe]
    return (f"contradicts: no {' or '.join(miss)} was seen", "") if miss else ("supports", answer) if answer in NEEDS and all(e in seen for e in NEEDS[answer]) else ("cannot tell", "")


def agreement(answer, spectra, lists=None, numbers=None, seen=None, maybe=()):
    """[dict(measurement, stance, points_to)]. answer: the material named, or the most likely one. spectra: fusion.stance(). lists: {name: ranked names}.
    numbers: {name: (likelihoods, classes)}. seen: elements found; maybe: those left open."""
    out = [dict(measurement=k, stance=v, points_to=t) for k, (v, t) in spectra.items()]
    out += [dict(zip(("measurement", "stance", "points_to"), (k, *by_list(v, answer)))) for k, v in (lists or {}).items() if v]
    out += [dict(zip(("measurement", "stance", "points_to"), (k, *by_number(*v, answer)))) for k, v in (numbers or {}).items()]
    if seen:
        out.append(dict(zip(("measurement", "stance", "points_to"), ("elements", *by_elements(seen, answer, maybe)))))
    return out


def show(rows, answer, named=True):
    back = [r["measurement"] for r in rows if r["stance"] in ("supports", "fits")]
    against = [r for r in rows if r["stance"].startswith("contradicts")]
    rest = [r for r in rows if r not in against and r["measurement"] not in back]
    L = [f"{len(back)} of {len(rows)} measurements " + (f"back {answer}" if named else f"point to {answer}, the most likely one") + (f" ({', '.join(back)})" if back else "")]
    L += [f"{r['measurement']} speaks against it" + (r["stance"][11:] if ":" in r["stance"] else f": it points to {r['points_to']}") for r in against]
    L += [f"{r['measurement']} {r['stance']}" + (f" and points to {r['points_to']}" if r["points_to"] and r["points_to"] != answer and not r["stance"].startswith("has no") else "") for r in rest]
    return L
