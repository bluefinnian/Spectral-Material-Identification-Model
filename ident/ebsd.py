"""What an EBSD map adds: the crystal system of each phase. It narrows a list of phases that another measurement made, and never names one.

  python -m ident.identify --powder pattern.xy --elements Fe,O --ebsd map.ctf
  python -m ident.identify --eds spot.msa --ebsd cubic

The microscope's software compares its patterns with a few phases its operator picked beforehand. So the phase name in the file is the operator's guess and is shown as that; only the
crystal system is used. When nothing on the list has it, the list stays as it was and the disagreement is printed.
"""
import re
from collections import Counter
from pathlib import Path

SYSTEMS = ("triclinic", "monoclinic", "orthorhombic", "tetragonal", "trigonal", "hexagonal", "cubic")
LAUE = dict(zip(range(1, 12), ("triclinic", "monoclinic", "orthorhombic", "tetragonal", "tetragonal", "trigonal", "trigonal", "hexagonal", "hexagonal", "cubic", "cubic")))      # numbering of Channel text files
LAST = dict(zip((2, 15, 74, 142, 167, 194, 230), SYSTEMS))      # last space group of each system
ENOUGH = .05         # a phase with a smaller share of the indexed points is left out: stray points get phases that are not there


def system(group):
    if not 1 <= group <= 230:
        raise ValueError(f"{group} is not a space group number, which goes from 1 to 230")
    return next(s for last, s in LAST.items() if group <= last)


def read_ctf(path):
    """Phases of a Channel text file (.ctf) with their share of the indexed points."""
    with open(path, encoding="latin-1") as h:
        n, phases = None, []
        for line in h:
            c = line.rstrip("\r\n").split("\t")
            if c[0].strip().lower() == "phases":
                n = int(c[1])
            elif n is not None and len(phases) < n:
                cell = [float(v.replace(",", ".")) for v in re.split(r"[;\s]+", c[0].strip())]; group = int(c[4]) if len(c) > 4 and c[4].strip().isdigit() else 0
                phases.append(dict(name=c[2].strip(), system=system(group) if group else LAUE.get(int(c[3]), ""), cell=cell))
            elif n is not None and c[0].strip().lower() == "phase":
                break
        else:
            raise ValueError(f"{path}: no phase list, so this is not a Channel text file (.ctf). From other software, type the crystal system or the space group number instead")
        count = Counter(line.split("\t", 1)[0].strip() for line in h)
    hit = {i + 1: count.get(str(i + 1), 0) for i in range(n)}; total = sum(hit.values()); every = total + count.get("0", 0)
    if not total:
        raise ValueError(f"{path}: no point of the map was indexed")
    out = [p | dict(share=round(hit[i + 1] / total, 3)) for i, p in enumerate(phases)]
    return dict(phases=sorted((p for p in out if p["share"] >= ENOUGH), key=lambda p: -p["share"]), indexed=round(total / every, 3), source="map")


def read(value):
    """A .ctf map, a crystal system or a space group number (several with commas)."""
    if Path(value).suffix.lower() == ".ctf":
        return read_ctf(value)
    out = []
    for v in str(value).lower().replace(" ", "").split(","):
        s = system(int(v)) if v.isdigit() else v
        if s not in SYSTEMS:
            raise ValueError(f"--ebsd {value}: give a .ctf map, a crystal system ({', '.join(SYSTEMS)}) or a space group number")
        out.append(dict(name="", system=s, cell=None, share=None))
    return dict(phases=out, indexed=None, source="typed")


def shortlist(r, elements, maybe=(), library=None, limit=10):
    """Library phases with the right elements and the crystal system of the map's phases, when there is no diffraction pattern."""
    from . import phase
    library = library or phase.library()
    if library is None:
        return None
    need, may = set(elements) - {"H", "D"}, {*elements, *maybe, "H", "D"}
    fit = [q for q, e in zip(library.info, library.el) if need <= e <= may]
    out = dict(with_elements=len(names(fit)), phases=[])
    for p in r["phases"]:
        own = [q for q in fit if q["crystal_system"] == p["system"]]
        out["phases"].append(dict(system=p["system"], operator_name=p["name"], share=p["share"], fits=len(names(own)), names=names(own)[:limit]))
    return out


def names(rows):
    """Phase names, those with the most structures first."""
    return [f"{a} ({b})" if a != b else a for (a, b), _ in Counter((str(q["phase"]), str(q["formula"])) for q in rows).most_common()]


def show(r):
    L = ["ebsd: " + "; ".join(p["system"] + (f", {p['share']:.0%} of the indexed points" if p["share"] is not None else "") + (f", called {p['name']} by the operator's phase list" if p["name"] else "") for p in r["phases"])]
    if r["indexed"] is not None and r["indexed"] < .5:
        L.append(f"  Only {r['indexed']:.0%} of the points were indexed, so take this with care.")
    s = r.get("shortlist")
    for p in s["phases"] if s else []:
        L.append(f"  {p['system']}: {p['fits']} of the {s['with_elements']} phases in the library with these elements" + (": " + "; ".join(p["names"]) + (" and others" if p["fits"] > len(p["names"]) else "") if p["fits"] else ", so the map and the elements do not agree"))
    if s:
        L.append("  A shortlist, not a name: a powder pattern can choose between them.")
    return "\n".join(L)
