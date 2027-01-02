"""Identify a material from whatever measurements a case has.

  python -m ident.identify --ir sample_ftir.csv --raman sample_raman.txt --dsc run.csv --rate 10 --mass 5.2 --exo down
  python -m ident.identify --powder pattern.xy --json
  python -m ident.identify --powder steel.xy --tube Co --composition Fe=66,Cr=17,Ni=12,Mo=2.5
  python -m ident.identify --gcms product.txt --c13 "14.1 60.4 171.1" --solvent CDCl3

Files are two columns, axis then value, with any header, separator or decimal comma. Infrared and Raman in cm-1, reflectance in nm, DSC and TGA in degC, powder
diffraction in degrees 2theta for Cu K-alpha unless --tube or --wavelength says otherwise. Single-crystal diffraction is another technique and is not read. The answer is a ranked list with probabilities, proportions when an infrared spectrum reads as a mixture, ABSTAIN, or
CONFLICT with the measurement to repeat.
"""
import argparse, json, pickle, re, sys
from pathlib import Path

import numpy as np

from . import bands, biological, crystal, fusion, grades, minerals, mix, nitrile, phase, readout, thermal, xrd
from .advice import advise, molecule, pattern
from . import names as untaught
from .channels import LEAST_LOSS, LIME, NAMES_ONLY, softmax, sure, thin, together
from .data import UNSEEN
from .preprocess import absorption_index, process

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models/identify.pkl"
SECOND_OPINION = ("infrared", "raman", "reflectance")    # answered only when the library search names the same material, see ident/agree.py
MIN_SECOND = .10    # an infrared second component below this is not reported: under it the benchmark misses more than it finds


def read_file(path):
    """(axis, values) from a text file. Lines without two numbers are skipped."""
    text = Path(path).read_bytes()
    text = text.decode("utf-16") if text[:2] in (b"\xff\xfe", b"\xfe\xff") else text.decode("utf-8", "replace")
    comma = bool(re.search(r"\d,\d+\s*[;\t]", text))
    rows = []
    for line in text.splitlines():
        if comma:
            line = line.replace(",", ".")
        v = re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", line)
        if len(v) >= 2 and not re.search(r"[A-DF-Za-df-z]{2}", line):
            rows.append((float(v[0]), float(v[1])))
    if len(rows) < 25:
        raise ValueError(f"{path}: found {len(rows)} rows with two numbers, need at least 25")
    return np.array(rows).T


SINGLE_CRYSTAL = {".cif", ".hkl", ".fcf", ".ins", ".res", ".p4p", ".mtz"}


def read_powder(path):
    """A powder pattern. Structure and reflection files belong to single-crystal diffraction, a separate technique, and are refused instead of being read as a curve."""
    if Path(path).suffix.lower() in SINGLE_CRYSTAL:
        raise ValueError(f"{path}: this looks like single-crystal diffraction, which is a separate technique and is not read here. --powder takes intensity against 2theta")
    return read_file(path)


def infrared_kind(y, kind="auto"):
    """Per cent transmittance has a high floor near 100 with bands pointing down. Fractions of 1 are brought to per cent."""
    if kind == "auto":
        hi, mid, lo = np.percentile(y, [98, 50, 2])
        kind = "transmittance" if hi > 20 or (.3 < hi <= 1.2 and hi - mid < mid - lo and mid > .4) else "absorbance"
    if kind == "reflectance":       # already turned into an absorption index
        return y, "reflectance, converted"
    if kind == "transmittance":
        return (y if np.percentile(y, 98) > 3 else 100 * y), "transmittance %"
    return y, "absorbance"


class Identifier:
    full, biological = {}, False      # every taught material with its probability; the sample is known to be biological (ident/biological.py). case() sets both

    def __init__(self, path=MODEL):
        if not Path(path).exists():
            raise FileNotFoundError(f"{path} is missing. Build it with: python -m ident.build")
        with open(path, "rb") as h:         # written by ident.build on this machine; do not load one from a stranger
            self.b = pickle.load(h)
        self.listed = {}        # the full shortlists of untaught materials of the sample at hand

    def channel(self, name, X, M, Z=None, line=None, elements=None, curve=None):
        """predict(x) of one channel: ranked labels with calibrated probabilities, or ABSTAIN. line: strength of the nitrile line, see ident/nitrile.py. curve: the spectrum as ident/minerals.py prepares it, for the shortlist."""
        c = self.b["channels"][name]
        f, cal = c["fitted"], c["cal"]
        r = f.raw(X[None], M[None], Z)
        m = fusion.METHOD[name]
        _, _, _, _, new = cal.decide(r, m, classes=f.classes)
        P, S = nitrile.reweigh(cal.proba(r, m), f.classes, name, line), nitrile.reweigh(cal.proba(r, "search"), f.classes, name, line)[0]
        both = together(name, P[0], S)
        best, size = P.argmax(1), (1 - P <= cal.q[m]).sum(1)
        ans = sure(name, r, f.classes, P) if name in NAMES_ONLY else (size == 1) & ~new & ~thin(f.classes, best)
        if name in NAMES_ONLY:      # what is left for the taught materials
            both = both * (1 - float(r["other"][0]))
        o = np.argsort(-both)
        ev = fusion.evidence(name, f.classes, P, new, c["conflict_q"], cal.q[m])[0]
        second = str(f.classes[int(S.argmax())])
        differ = name in SECOND_OPINION and ans[0] and second != f.classes[best[0]]
        ans[0] &= not differ
        names = self.b.get("names", {}).get(name)
        nearer = str(names.closer(X[None], M[None], [str(f.classes[best[0]])], r["top"])[0]) if names and ans[0] else ""
        if names and ans[0] and self.biological and not nearer:      # collagen counts as a variety of keratin elsewhere; here the difference is the question
            nearer = biological.closer(names, X, M, str(f.classes[best[0]]), float(r["top"][0]))
        ans[0] &= not nearer
        ev.alone = bool(ans[0])     # what this channel would have said by itself, second opinion included
        why = "" if ans[0] else f"it looks most like {f.classes[best[0]]} among the taught materials, but {nearer}, which is on file and not taught, is closer still" if nearer else f"it looks most like {f.classes[best[0]]}, which the tool knows from too few laboratories to name" if thin(f.classes, best)[0] and size[0] == 1 and not new[0] else f"the model says {f.classes[best[0]]} and the library search says {second}" if differ else ("resembles nothing in the library closely enough" if new[0] else f"{size[0]} materials stay possible" if size[0] != 1 else "")
        more = {}
        self.full[name] = [(str(f.classes[i]), round(float(both[i]), 3)) for i in o]
        if name in NAMES_ONLY:
            far = f.untaught.correlate(X[None])[0] if hasattr(f, "untaught") else np.zeros(0)
            other, only = float(r["other"][0]), " or ".join(NAMES_ONLY[name])
            if not ans[0]:
                why = (f"the sample loses less than {100 * LEAST_LOSS:.0f} % of its mass below 540 degC: a ceramic, a glass, a metal, unhydrated cement or the like, which TGA can't tell apart" if r["loss"][0] <= LEAST_LOSS
                       else "it looks more like the materials on file that are not taught than like anything taught" if other > .5
                       else f"TGA alone names only {only}; the list shows what fits best" if f.classes[best[0]] not in NAMES_ONLY[name] else f"it looks most like {only}, but lacks the sharp loss of calcium hydroxide near 450 degC that would settle it; treated clays, activated carbon and biochar look the same otherwise" if r["lime"][0] <= LIME
                       else f"it looks most like {only}, and the evidence is not strong enough to name it")
                if r["loss"][0] > LEAST_LOSS:
                    near = {}
                    for i in np.argsort(-far):
                        near.setdefault(str(f.untaught.y[i]), round(float(-far[i]), 1))
                    more["on_file_by_mass"] = [dict(name=k, difference=v) for k, v in near.items() if k not in UNSEEN][:5]
            more |= dict(untaught_share=round(other, 2), flat=bool(r["loss"][0] <= LEAST_LOSS))
        if names and (elements or not ans[0] or self.biological):
            self.listed[name] = names.find(X, M, elements, None, bool(elements) and not self.biological, curve)
            more["on_file"] = self.listed[name][:10]
        return more | dict(answer=str(f.classes[best[0]]) if ans[0] else "ABSTAIN", reason=why, ranked=self.full[name][:5],
                    library_search=[(str(f.classes[i]), round(float(r["search"][0][i]) * (-1 if name in NAMES_ONLY else 1), 3)) for i in np.argsort(-S)[:3]], nearest_record=str(f.lib.ids[r["hit"][0]]),
                    **{"nearest_difference_percent" if name in NAMES_ONLY else "nearest_correlation": round(abs(float(r["top"][0])) if name in NAMES_ONLY else float(r["top"][0]), 3)}), ev

    def infrared(self, x, y, kind="auto", components=None, elements=None):
        if kind == "reflectance":
            y = absorption_index(np.asarray(x, float), np.asarray(y, float) / (100 if np.percentile(y, 98) > 2 else 1))
        y, k = infrared_kind(y, kind)
        X, M = process(x, y, "infrared", k)
        z = nitrile.strength(x, y, k) if kind != "reflectance" else None
        out, ev = self.channel("infrared", X, M, line=z, elements=elements, curve=minerals.curve(x, y, "infrared", k))
        self.styrene(out, "infrared", z)
        if out["ranked"][0][0] == "PE" and "grade" in self.b:
            p = float(self.b["grade"]["PE"].predict_proba(grades.features(X[None], M[None]))[0, 1])
            out["grade_lean"] = grades.lean(p, "PE") or "undecided"
        out["read_as"] = k
        out["bands"] = bands.read(X, "infrared")[:8]
        out["table_lookup"] = self.table(X, M, "infrared")
        out["mixture"] = self.unmix(X, M, components, sure=out["answer"] != "ABSTAIN")
        return out, ev

    def unmix(self, X, M, components=None, sure=False):
        """components: the materials known to be in the sample, if they are known. That narrows the intervals.
        Without them, "mixture" is only claimed when the second share is larger than pure samples give and no single material was named (ident/mix_gate.py)."""
        u, t = self.b["unmix"], self.b["interval"]["known" if components else "unknown"]
        use = np.ones(len(u["owner"]), bool)
        if components:
            bad = [c for c in components if c not in u["names"]]
            if bad:
                raise ValueError(f"no infrared reference for {', '.join(bad)}; there are references for {', '.join(u['names'])}")
            use = np.isin(u["owner"], [u["names"].index(c) for c in components])
        f, _, res = mix.cls(X, u["refs"][use], u["owner"][use], len(u["names"]), M)
        o = [i for i in np.argsort(-f) if f[i] >= (1e-9 if components else MIN_SECOND)]
        parts = []
        for i in o:
            lo, hi = mix.interval(f[i], t)
            parts.append(dict(component=u["names"][i], signal_share=round(float(f[i]), 2), interval_90=[round(float(lo), 2), round(float(hi), 2)]))
        second = float(np.sort(f)[-2])
        return dict(reads_as_mixture=bool(components) or (second > self.b["second_share_above"] and not sure), components=parts, unexplained=round(float(res), 2),
                    note="Shares of the signal, not weight per cent. The interval was set on SYNTHETIC mixtures. Mineral fillers have no reference here and show up only as unexplained signal.")

    def table(self, X, M, name):
        """What the published band positions say, without any example spectrum. A third opinion: it does not change the answer."""
        t = readout.band_table(name)
        a, best = readout.decide(readout.score_bands(X, M, name, t))
        return dict(answer=a, best=best, materials_in_table=sorted(t))

    @staticmethod
    def styrene(out, name, z):
        """Say what the nitrile line showed, when that matters."""
        if z is not None and nitrile.STYRENE & {c for c, p in out["ranked"][:2]}:
            seen = z > nitrile.RATE[name][0]
            out["nitrile_line"] = "seen near 2237 cm-1: ABS, ASA or SAN rather than PS" if seen else "not seen near 2237 cm-1: PS rather than ABS" + (", though about a quarter of ABS infrared spectra don't show it" if name == "infrared" else "")

    def spectrum(self, name, x, y, elements=None):
        X, M = process(x, y, name)
        z = nitrile.strength(x, y) if name == "raman" else None
        out, ev = self.channel(name, X, M, line=z, elements=elements, curve=minerals.curve(x, y, name) if name in minerals.SPEC else None)
        if name == "raman":
            self.styrene(out, name, z)
        if name in bands.TABLE:
            out["bands"] = bands.read(X, name)[:8]
            out["table_lookup"] = self.table(X, M, name)
        return out, ev

    def dsc(self, x, y, mass=None, rate=None, exo=None, segment=None, unit=None):
        segment = segment or ("cooling" if np.median(np.diff(x)) < 0 else "heating")
        cond = dict(sample_mass_mg=mass, exotherm_direction=exo, segment=segment, **{f"{segment}_rate_K_min": rate})
        r = thermal.process_dsc(x, y, unit or ("heat flow mW" if mass else ""), cond)
        import pandas as pd
        X = thermal.blur(r["X"][None])
        out, ev = self.channel("dsc", X[0], r["M"], thermal.model_inputs(X, pd.DataFrame([r["scalars"]])))
        out["read"] = [dict(name=t.name, value=round(t.value, 1), u=round(t.u, 1), unit=t.unit, convention=t.convention) for t in r["transitions"]]
        out["notes"] = r["notes"]
        best = out["ranked"][0][0]
        out["grade_by_melting"] = thermal.grade(r["transitions"])
        g = out["grade_by_melting"].get(best)
        if g:
            out["grade_hint"] = g
        h = next((t for t in r["transitions"] if t.name == "dHm"), None)
        ref = best if best in thermal.H100 else g if g in thermal.H100 else None
        if h and ref:
            v, u = thermal.crystallinity(h.value, h.u, ref)
            out["crystallinity_percent"] = dict(value=round(v), u=round(u), assumes=f"{ref}, {thermal.H100[ref]:g} J/g when fully crystalline")
        return out, ev

    def tga(self, x, y):
        import pandas as pd
        r = thermal.process_tga(x, y)
        out, ev = self.channel("tga", r["X"], r["M"], thermal.tga_inputs(r["X"][None], pd.DataFrame([r["scalars"]])))
        out["read"] = [dict(name=t.name, value=round(t.value, 1), u=t.u, unit=t.unit, convention=t.convention) for t in r["transitions"]]
        out["notes"] = "Thin method: see the record count in the card."
        return out, ev

    def diffraction(self, x, y, wavelength=None, elements=None, maybe=(), systems=None):
        """Phase from the search over simulated line lists, the full-pattern fit of prompt 1's small library beside it, and the crystal system from the peak positions alone."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        if wavelength:          # everything here works in degrees for Cu K-alpha
            q = np.sin(np.radians(x / 2)) * xrd.LAM / wavelength
            x, y = 2 * np.degrees(np.arcsin(q[(q > 0) & (q < 1)])), y[(q > 0) & (q < 1)]
        lib = phase.library()
        out = phase.identify(x, y, lib, elements, maybe, systems) if lib else dict(answer="ABSTAIN", reason="the library of SIMULATED patterns is not here: build the corpus", candidates=[], possible=[])
        c = crystal.from_pattern(x, y)
        b = c["candidates"][0] if c["candidates"] else {}
        out["crystal_system"] = dict(answer=c["answer"], reason=c["reason"], cell_angstrom=b.get("cell") if c["answer"] != "ABSTAIN" else None, centring=b.get("centring") if c["answer"] != "ABSTAIN" else None,
                                     lines_explained=f"{b.get('lines_explained', 0)} of {b.get('lines', len(c.get('peaks', [])))}")
        out["profile_fit"] = xrd.match(x, y)["candidates"][:3]
        return out

    @staticmethod
    def grade(name, res, density=None):
        """The second step, for a sample already named PE, PA or PET: a melting point first, then a density, then the infrared lean."""
        said = [("DSC melting point", res.get("dsc", {}).get("grade_by_melting", {}).get(name)), ("density", grades.by_density(density, name) if density else None),
                ("infrared", res.get("infrared", {}).get("grade_lean") if name == "PE" else None)]
        said = [(k, g) for k, g in said if g and "undecided" not in g]
        if not said:
            return None
        k, g = said[0]
        return dict(grade=g, read_from=k, others={a: b for a, b in said[1:]}, note="" if all(b == g for _, b in said[1:]) else "these do not agree; the first one counts most")

    def case(self, files, **o):
        """files: {channel: (axis, values)}. Returns the per-channel answers and the combined one."""
        res, ev, seen = {}, [], [*(o.get("xrd", {}).get("elements") or ()), *o.get("xrd", {}).get("maybe", ())] or None
        self.listed, self.full, self.biological = {}, {}, bool(o.get("biological"))
        for k, (x, y) in files.items():
            try:
                if k == "xrd":
                    res[k] = self.diffraction(x, y, **o.get("xrd", {})); continue
                a, e = self.infrared(x, y, o.get("ir_kind", "auto"), o.get("components"), seen) if k == "infrared" else self.dsc(x, y, **o.get("dsc", {})) if k == "dsc" else self.tga(x, y) if k == "tga" else self.spectrum(k, x, y, seen)
                res[k] = a; ev.append(e)
            except ValueError as err:
                res[k] = dict(answer="ABSTAIN", reason=f"could not be read: {err}")
        out = dict(per_channel=res, corpus=self.b["corpus"])
        if len(self.listed) > 1:
            out["on_file_together"] = untaught.together(self.listed)
        if len(ev) == 1:
            k = ev[0].channel
            out["answer"], out["ranked"], out["status"] = res[k]["answer"], res[k]["ranked"], "ABSTAIN" if res[k]["answer"] == "ABSTAIN" else "ANSWER"
        elif ev:
            fu = self.b["fusion"]
            u = fu["universe"]
            d = fusion.decide(ev, u, fu["limit"], fu["reliability"], fu["weight"])
            out["status"], out["answer"] = d["status"], d["answer"] or d["status"]
            self.full["together"] = [(u[i], round(float(d["p"][i]), 3)) for i in np.argsort(-d["p"])]
            out["ranked"] = self.full["together"][:5]
            if d["status"] == "ABSTAIN" and not any(e.alone for e in ev):
                out["reason"] = "no single measurement names a material, so the combination does not either"
            if d.get("set_aside"):
                out["set_aside"] = d["set_aside"]
            if d["conflict"]:
                out["conflict"] = d["conflict"]
                out["ranked"] = []      # no blended ranking when the measurements contradict each other
        else:
            out["status"] = out["answer"] = res["xrd"]["answer"] if "xrd" in res else "ABSTAIN"
            out["ranked"] = []
        if ev:
            best = out["answer"] if out["status"] == "ANSWER" else d["best"] if len(ev) > 1 else out["ranked"][0][0]
            out["leading"], out["stance"] = best, fusion.stance(ev, best)
        g = self.grade(out["answer"], res, o.get("density"))
        if g:
            out["grade"] = g
        if "xrd" in res and ev:
            out["diffraction"] = "Listed beside the answer, not combined with it: its references are simulated and it has no calibrated probability."
        m = res.get("infrared", {}).get("mixture")
        if m and m["reads_as_mixture"]:
            out["mixture"] = m
        if ev and "advice" in self.b:
            fu = self.b["fusion"]
            out["next"] = advise(out, fu["universe"], fusion.combine(ev, fu["universe"], fu["weight"]), self.b["advice"], fu["weight"], [e.channel for e in ev if e.novel], self.b.get("advice_numbers"), [k for k, v in dict(density=o.get("density"), CHNS=o.get("chns"), elements=seen).items() if v])
        if "xrd" in res:
            out["next"] = out.get("next", []) + pattern(res["xrd"], o.get("xrd", {}).get("elements"))
        return biological.narrow(out, self.full, self.listed, bool(self.b.get("biological", {}).get("names"))) if self.biological else out


MOLECULES = dict(gcms="EI", msms="MS/MS", c13="13C", h1="1H")      # option: family of spectra


def molecules(lists, precursor=None, negative=False, solvent=None):
    """Peak lists of mass spectra and NMR: a molecule each, listed beside the material answer and never combined with it."""
    from . import molecules as M
    find = M.Finder()
    peaks = {k: M.read_peaks(v) for k, v in lists.items()}
    out = {k: find(MOLECULES[k], *v, precursor=precursor, negative=negative, solvent=solvent) for k, v in peaks.items()}
    for a, b in find.pairs(peaks, MOLECULES):
        out[f"{a} + {b}"] = find.two(MOLECULES[a], peaks[a], MOLECULES[b], peaks[b], precursor=precursor, negative=negative, solvent=solvent)
    return out


def show_molecules(r):
    L = []
    for k, a in r.items():
        if len(r) > 1 and k in MOLECULES and any("+" in j and k in j.split(" + ") for j in r):
            L.append(f"{k} ({MOLECULES[k]}) alone: {a['answer']}; best matches: " + "; ".join(c["name"] for c in a["ranked"][:3]))
            continue
        L.append(f"{k}: {a['answer']}" + (f" ({a['reason']})" if a["reason"] else "") + (f"; the {min(len(a['ranked']), 10)} most likely:" if a["answer"] == "ABSTAIN" and a["ranked"] else ""))
        for c in a["ranked"][:10]:
            L.append(f"  {c['name']}" + (f" {c['formula']}" if c["formula"] else "") + (f"  similarity {c['similarity']}" if "fits" not in c else "  " + ", ".join(f"{f} {'not in its library' if v is None else v['similarity']}" for f, v in c["fits"].items())) + (f"  belongs to: {', '.join(c['evidence_for'][:4])}" if c["evidence_for"] else ""))
            for f, v in c.get("fits", {"": c}).items():
                if v:
                    who = str(v["authors"] or "").split("; ")
                    L.append(f"    {f + ': ' if f else ''}{who[0] or 'authors not given'}{' and others' if len(who) > 1 else ''}, {v['source']} ({v['licence']})" + (f"; {v['notes']}" if v["notes"] else ""))
        L.append("  " + a["note"])
    for q in molecule({k: v for k, v in r.items() if k in MOLECULES}):
        L.append(f"  measure next: {q['measure']}. {q['why'][0].upper()}{q['why'][1:]}.")
    return "\n".join(L)


NONMETALS = set("H He B C N O F Ne Si P S Cl Ar As Se Br Kr Te I Xe At Rn".split())
PARTNER = dict(C={"Fe"}, Si={"Fe", "Al", "Cu", "Ni"})      # with these metals they are alloying elements; TiC, SiC or Mg2Si are compounds


def is_metal(elements, composition=None):
    """True when the elements can only be a metal or an alloy. Nonmetals under 2 wt % don't count against it."""
    small = {e for e, v in (composition or {}).items() if v < 2}
    e = set(elements) - (small & NONMETALS); m = e - NONMETALS
    return bool(m) and all(m & PARTNER.get(q, set()) for q in e & NONMETALS)


def read_composition(text):
    """Typed weight per cent, such as Fe=66,Cr=17 or "18Cr 8Ni" -> {symbol: value}, see assay.typed."""
    from .assay import typed
    return {e: x for e, x in typed(text).items() if x > 0}


def symbols(words):
    """Element symbols as typed, cu or CU for Cu. Raises on what is no element, so that a typing error does not pass for a measurement."""
    from .assay import symbols as read
    return read(words) or []


def metals(files, elements=None, composition=None, metal=False, wavelength=None, xps=None, xps_source=None, graphite_image=None, instrument="unknown", partial=False, guess=True):
    """Metals and alloys: structure and family from the diffraction pattern with a free cell (ident/alloy.py), grades from the composition (ident/grade.py), elements from an XPS survey, graphite shape of a cast iron from an image (ident/graphite.py).
    Takes the pattern out of `files` unless no simple metal structure explains it; then the search over fixed cells goes on with it."""
    out = {}; elements = elements or (sorted(composition) if composition else None)
    metal = metal or bool(elements) and is_metal(elements, composition)
    if metal and "xrd" in files:
        from . import alloy
        r = alloy.identify(*files["xrd"], wavelength or alloy.TUBES["Cu"], elements, composition=composition, library=phase.library() if elements else None)
        r["wavelength_A"] = wavelength or alloy.TUBES["Cu"]; r["wavelength_assumed"] = not wavelength
        if r["answer"] == "ABSTAIN" and ("no usable" in r["reason"] or "none of the simple" in r["reason"]):
            r["reason"] += "; see the search over known phases instead"
        else:
            files.pop("xrd")
        out["xrd"] = r
    if composition and metal:
        from . import grade
        out["grade"] = grade.verdict(composition)
        out["ranked"] = grade.rank(composition, instrument, set(composition) if partial else None) | dict(composition=composition)
        if out["ranked"]["answer"] != "fits" and guess and composition:
            from . import family
            out["guess"] = family.guess(composition, instrument, set(composition) if partial else None)
    if xps:
        from . import xps_elements
        out["xps"] = xps_elements.identify(*read_file(xps), xps_source) | dict(note="XPS sees the outer few nanometres and sometimes lists a small element that is not there. It supports the other measurements and never names a grade; its elements are not passed on to them.")
    if graphite_image:
        from . import graphite
        out["graphite"] = graphite.identify(graphite_image, composition)
        if "grade" in out:
            from . import grade
            out["grade"] = grade.with_graphite(out["grade"], out["graphite"]["answer"])
    return out


def show_metals(r):
    L = []
    if "xrd" in r:
        a = r["xrd"]
        L.append("metal: " + (f"{a['answer']} structure" if a["answer"] != "ABSTAIN" else f"ABSTAIN ({a['reason']})"))
        for f in a["phases"] if a["answer"] != "ABSTAIN" else []:
            L.append(f"  {f['structure']}, a = {f['a']:.3f}" + (f", c = {f['c']:.3f}" if f["c"] else "") + f" angstrom, {f['lines']} lines, {f['share']:.0%} of the peak height (not weight)")
            L.append("    could be: " + ("; ".join(f["families"][:10]) or "no alloy family in the table has this cell"))
        L += [f"  {q['structure']}: {q['percent']} % by volume ({q['low']} to {q['high']})" for q in a.get("amounts") or []]
        L += [f"  the cell fits about {q['at_pct']:g} at % {q['second']} in {q['base']} ({q['low']:g} to {q['high']:g}), if nothing else is dissolved and the sample isn't strained" for q in a.get("dissolved") or []]
        if a.get("ebsd"):
            L.append(f"  EBSD {a['ebsd']}")
        if a.get("special"):        # martensite, omega or a compound, when the elements are given
            from . import special
            L += ["  " + special.text(q) for q in a["special"]]
        c = a.get("extras", {}).get("compounds", [])
        if c:
            L.append("  hint, small amounts of: " + ", ".join(f"{q['formula']} ({q['reference']})" for q in c))
        for form, reference in a.get("shape_memory") or []:
            L.append(f"  nickel-titanium shape-memory alloy, {form} ({reference}); this check has seen few measured patterns")
        if a["answer"] != "ABSTAIN" and "grade" not in r:
            L.append("  measure next: the composition, by XRF, spark emission or EDS (--composition). A pattern gives the structure and a family, the composition gives the grade.")
        if a["wavelength_assumed"]:
            L.append("  Cu radiation was assumed. With another X-ray tube this is wrong: give --tube.")
    if "grade" in r:
        from . import assay, grade
        g, k = r["grade"], r["ranked"]
        if "graphite" in r or k["answer"] == "none" or grade.IRON in g["note"]:        # the shape of the graphite decides between the irons, so no shares there
            L.append("grade: " + {"fits": "the composition fits ", "close to": "no grade fits; the nearest is ", "none": "no answer"}[g["answer"]] + ", ".join(q for q, _ in g["grades"]) + (f" ({g['note']})" if g["note"] else ""))
            if g["answer"] == "fits":
                L.append("  It is one of these or a near twin that is not in the table.")
        else:
            L.append("grade: " + assay.show(dict(name="composition", composition=k["composition"], readings=1), k))
    if "guess" in r:
        from . import family
        L.append(family.show(r["guess"]))
    if "xps" in r:
        x = r["xps"]
        L.append("xps, surface: " + (", ".join(e for e, *_ in x["elements"]) or "no element found") + (f"; doubtful: {', '.join(x['doubtful'])}" if x["doubtful"] else ""))
        L.append("  " + x["note"])
    if "graphite" in r:
        from . import graphite
        L.append(graphite.show(r["graphite"]))
    return "\n".join(L)


def techniques(a):
    """Refractive index, EELS and pyrolysis averages: a shortlist each, narrowed by the elements when they are given."""
    known, out = a.elements.split(",") if a.elements else None, {}
    if not (a.index or a.eels or a.eels_low or a.pygcms or a.pyproducts or a.dma or a.gas or a.sims or a.density or a.chns):
        return out
    from . import molecules as M, pyrolysis_runs as R, techniques as T
    find = T.Finder()
    if a.index:
        try:
            n, w = (a.index.split("@") + ["589.3"])[:2]
            out["index"] = find("Optical constants (n, k)", float(n), float(w), known) | dict(value=float(n))
        except ValueError:
            out["index"] = find("Optical constants (n, k)", *read_file(a.index), known)
    for k, t in (("eels", "EELS, core loss"), ("eels_low", "EELS, low loss"), ("dma", "DMA"), ("gas", "Evolved gas, infrared")):
        if getattr(a, k):
            out[k] = find(t, *read_file(getattr(a, k)), known if k.startswith("eels") else None)
    if a.sims:
        out["sims"] = find("ToF-SIMS, positive ions", *M.read_peaks(a.sims))
    if a.pygcms or a.pyproducts:
        lists = [M.read_peaks(v + "\n") for v in re.split(r"\n\s*\n", Path(a.pyproducts).read_text(errors="replace").strip())] if a.pyproducts else None
        out["pygcms"] = dict(answer="ABSTAIN", reason="a pyrolysis run narrows the list and does not name", ranked=R.find(find.b["runs"], M.read_peaks(a.pygcms) if a.pygcms else None, lists))
    n = numbers(a)
    if n:
        if out.get("pygcms"):
            out["pygcms"]["with_numbers"] = with_numbers([(c["name"], c["share"]) for c in out["pygcms"]["ranked"]], n)
        elif not (a.ir or a.raman or a.reflectance or a.dsc or a.tga) and set(n) - {"refractive index"}:
            every = sorted({*find.b["densities"].cls, *find.b["compositions"].cls})
            out["numbers"] = dict(answer="ABSTAIN", reason=" and ".join(n) + " cannot name a plastic; only plastics with a published value can be told apart", ranked=[dict(name=c, share=p) for c, p in with_numbers([(c, 1.) for c in every], n)[:10]])
    return out


def numbers(a):
    """The single values given: {name: value}."""
    out = {}
    try:
        out["refractive index"] = float((a.index or "").split("@")[0])
    except ValueError:
        pass
    if a.density:
        out["density"] = a.density
    if a.chns:
        v = {e: float(x) for e, x in re.findall(r"([CHNSO])\s*[=:]?\s*(\d+\.?\d*)", a.chns)}
        if not set(v) & set("CHN"):
            raise ValueError(f"{a.chns}: give at least one of C, H and N in weight per cent, for example C=85.6,H=14.4")
        out["CHNS"] = v
    return out


def likelihoods(n, names, b):
    """{number given: (its chance under each plastic, the plastics)}, NaN for a plastic without a reference value."""
    from . import techniques as T, values as V
    f = {"refractive index": lambda v: T.weigh(v, b["plastics"], names)[0], "density": lambda v: V.density_likelihood(v, b["densities"], names), "CHNS": lambda v: V.chns_likelihood(v, b["compositions"], b["chns_spread"], names)}
    return {k: (f[k](v), names) for k, v in n.items()}


def with_numbers(ranked, n):
    """Ranked plastics, weighed again by a refractive index, a density or an elemental analysis. Only the order changes: it does not make an answer."""
    from . import techniques as T, values as V
    names, p = [c for c, _ in ranked], np.array([v for _, v in ranked], float)
    for L, _ in likelihoods(n, names, T.Finder().b).values():
        p = V.weigh(p, L)[0]
    return [(names[i], round(float(p[i] / p.sum()), 3)) for i in np.argsort(-p)]


def show_techniques(r):
    L = []
    for k, a in r.items():
        L.append(f"{k}: no name ({a['reason']})" + (f"; the {len(a['ranked'])} closest:" if a["ranked"] else ""))
        for c in a["ranked"]:
            if "likeness" not in c:
                L.append(f"  {c['name']} {c['share']:.0%}")
                continue
            L.append(f"  {c['name']}" + (f" {c['formula']}" if c["formula"] and c["formula"] != c["name"] else "") + f"  likeness {c['likeness']}  [{str(c['publication'] or c['authors'])[:90]}, {c['source']} ({c['licence']})]")
        if "with_numbers" in a:
            L.append("  with the numbers given: " + ", ".join(f"{c} {p:.0%}" for c, p in a["with_numbers"][:5]) + " (order only)")
    return "\n".join(L)


def show(r):
    L = [f"{r['answer']}" + (f"  ({r['ranked'][0][1]:.0%}{', weak: below even odds' if r['ranked'][0][1] < .5 else ''})" if r["status"] == "ANSWER" and r["ranked"] else "")]
    if "grade" in r:
        g = r["grade"]
        L.append(f"  grade: {g['grade']}, from the {g['read_from']}" + ("" if g["read_from"] != "infrared" else " (a lean, right about 5 times in 6)") + (f"; {g['note']}: " + ", ".join(f"{k} says {v}" for k, v in g["others"].items()) if g["note"] else ""))
    if "reason" in r:
        L.append("  " + r["reason"])
    if "biological" in r and not r["biological"]["reads_as"]:
        L.append("  the lists hold only biological materials, as you asked")
    if "set_aside" in r:
        L.append(f"  set aside: the {r['set_aside']['channel']}, which says {' or '.join(r['set_aside']['says'])} while the others agree. Repeat it, or check that it was the same sample.")
    if len(r.get("agreement", [])) > 1 and r["status"] != "CONFLICT":
        from . import together
        L += ["  " + v for v in together.show(r["agreement"], r["leading"], r["status"] == "ANSWER")]
    if "conflict" in r:
        c = r["conflict"]
        L.append("  " + "; ".join(f"{k} says {' or '.join(v)}" for k, v in c["say"].items()) + f". Repeat the {c['repeat']} measurement.")
    flat = len(r["per_channel"]) == 1 and r["per_channel"].get("tga", {}).get("flat")
    if r["ranked"] and not flat:
        L.append(("  most likely: " if r["status"] == "ABSTAIN" else "  ranked: ") + ", ".join(f"{a} {p:.0%}" for a, p in r["ranked"]))
    if "with_numbers" in r:
        L.append("  with the " + " and ".join(r["numbers"]) + ": " + ", ".join(f"{a} {p:.0%}" for a, p in r["with_numbers"]) + " (order only, it does not make an answer)")
    if "mixture" in r:
        L.append("  mixture: " + ", ".join(f"{c['component']} {c['signal_share']:.0%} ({c['interval_90'][0]:.0%} to {c['interval_90'][1]:.0%})" for c in r["mixture"]["components"]) + " of the signal, not weight")
    if r.get("on_file_together"):
        L.append("  materials on file that are not taught, by infrared and Raman together (a shortlist, never a name; likenesses added, 2 at most): " + ", ".join(f"{c['name']} {c['likeness']:.2f}" + ("" if len(c["seen_by"]) > 1 else f" ({dict(raman='Raman').get(c['seen_by'][0], c['seen_by'][0])} only)") for c in r["on_file_together"]))
    for q in r.get("next", []):
        L.append(f"  measure next: {q['measure']}. {q['why'][0].upper()}{q['why'][1:]}.")
    for k, a in r["per_channel"].items():
        L.append(f"\n{dict(xrd='powder diffraction').get(k, k)}: {a['answer']}" + (f" ({a['reason']})" if a.get("reason") else ""))
        if a.get("ranked") and not a.get("flat"):
            L.append("  likely: " + ", ".join(f"{c} {p:.0%}" for c, p in a["ranked"][:3]))
            L.append("  search: " + ", ".join(f"{c} {p:.1f} % apart" if k == "tga" else f"{c} r={p}" for c, p in a["library_search"]))
        if a.get("on_file_by_mass"):
            L.append("  closest curves on file of materials that are not taught (a shortlist, never a name): " + ", ".join(f"{c['name']} {c['difference']} % apart" for c in a["on_file_by_mass"]))
        if a.get("on_file"):
            L.append("  closest spectra on file that are not taught (minerals, pigments, rubbers, rarer plastics; a shortlist, never a name): " + ", ".join(f"{c['name']} r={c['likeness']}" for c in a["on_file"]))
        for b in a.get("bands", [])[:5]:
            L.append(f"  {b['found_cm1']:.0f} cm-1  {b['assignment']}  [{', '.join(b['points_to'])}]")
        for t in a.get("read", []):
            L.append(f"  {t['name']} = {t['value']} +/- {t['u']} {t['unit']} (standard uncertainty; {t['convention']})")
        if "crystallinity_percent" in a:
            c = a["crystallinity_percent"]; L.append(f"  crystallinity {c['value']} +/- {c['u']} % (standard uncertainty), if it is {c['assumes']}")
        if "grade_hint" in a:
            L.append(f"  melting point fits: {a['grade_hint']}")
        if "grade_lean" in a:
            L.append(f"  grade: {'undecided between HDPE and LDPE' if a['grade_lean'] == 'undecided' else 'leans to ' + a['grade_lean']} (right about 5 times in 6 when it leans; a DSC melting point or a density settles it)")
        if "nitrile_line" in a:
            L.append(f"  nitrile line {a['nitrile_line']}")
        if a.get("table_lookup", {}).get("best"):
            q = a["table_lookup"]
            L.append(f"  published bands: {q['answer']}" + (f" (closest: {q['best']})" if q["answer"] == "ABSTAIN" else ""))
        for c in a.get("candidates", [])[:3]:
            L.append(f"  {c['phase']} ({c['formula']}, space group {c['space_group']}): log odds {c['log_odds']}, reference {c['reference']}")
        if a.get("ebsd"):
            L.append(f"  EBSD {a['ebsd']}")
        if len(a.get("possible", [])) > 1:
            L.append(f"  cannot tell apart from the line positions: {', '.join(a['possible'])}")
        if "crystal_system" in a:
            c = a["crystal_system"]
            L.append(f"  crystal system: {c['answer']}" + (f", cell {' x '.join(map(str, c['cell_angstrom']))} angstrom, {c['lines_explained']} lines explained" if c["cell_angstrom"] else f" ({c['reason']})"))
        for c in a.get("profile_fit", []):
            L.append(f"  profile fit {c['phase']}: Rwp {c['Rwp_percent']} % ({c['Rwp_background_removed']} % without background), {c['F_N']}")
        if k == "xrd":
            L.append("  " + a.get("note", ""))
    return "\n".join(L)


def shape(image, result, composition, **known):
    """An electron micrograph as a tie-breaker between lookalikes (ident/lookalike.py), after everything else has answered."""
    if image:
        from . import lookalike
        return lookalike.identify(image, result, composition, **known)


def microscope(a, typed):
    """EDS and EBSD, read before the rest because they narrow it. Returns what they say and the elements a phase must and may hold. Elements the user typed win over EDS."""
    out, need, maybe = {}, typed, ()
    if a.eds:
        from . import eds_file
        e = out["eds"] = eds_file.identify(a.eds, a.eds_kv)
        if typed:
            e["ignored"] = "the elements you typed are used instead"
        elif e["sure"]:
            need, maybe = e["sure"], (*e["maybe"], *e["unseen"], *eds_file.LIGHT)
    if a.ebsd:
        from . import ebsd
        out["ebsd"] = ebsd.read(a.ebsd)
        if need and not a.xrd and (s := ebsd.shortlist(out["ebsd"], need, maybe)):
            out["ebsd"]["shortlist"] = s
    return out, need, maybe


def ebsd_systems(scope):
    return {p["system"] for p in scope.get("ebsd", {}).get("phases", [])}


def show_microscope(r):
    L = []
    if "eds" in r:
        from . import eds_file
        L.append(eds_file.show(r["eds"]))
    if "ebsd" in r:
        from . import ebsd
        L.append(ebsd.show(r["ebsd"]))
    return "\n".join(L)


def show_shape(r):
    if r:
        from . import lookalike
        return lookalike.show(r)


def main(argv=None):
    """The command line: what can't be read ends in one line that says why."""
    try:
        return run(argv)
    except (ValueError, OSError) as e:
        print("could not go on: " + (f"{e.filename}: {e.strerror}" if isinstance(e, OSError) and e.filename else str(e)), file=sys.stderr)
        return 2


def run(argv=None):
    from .assay import ERRORS
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("ir", "raman", "reflectance", "dsc", "tga"):
        p.add_argument("--" + f, metavar="FILE")
    p.add_argument("--powder", "--xrd", dest="xrd", metavar="FILE", help="powder diffraction pattern: degrees 2theta and counts. --xrd is the older name. Does not read single-crystal data")
    p.add_argument("--ir-kind", choices=("auto", "absorbance", "transmittance", "reflectance"), default="auto", help="reflectance: light mirrored off a surface; it is converted first (Kramers-Kronig)")
    p.add_argument("--components", help="materials known to be in the sample, for example PE,PP; the infrared shares are then fitted for these alone")
    p.add_argument("--elements", help="the main elements of the sample, for example Ti,O (from EDS or XRF); without them a diffraction pattern gives candidates and no name")
    p.add_argument("--wavelength", type=float, help="of the diffraction pattern in angstrom; Cu K-alpha if left out")
    p.add_argument("--mass", type=float, help="DSC sample mass, mg"); p.add_argument("--rate", type=float, help="DSC heating or cooling rate, K/min")
    p.add_argument("--exo", choices=("up", "down"), help="which way exotherms point in the DSC file"); p.add_argument("--segment", choices=("heating", "cooling"))
    p.add_argument("--dsc-unit", choices=("W/g", "mW"), help="unit of the DSC heat flow"); p.add_argument("--json", action="store_true"); p.add_argument("--model", default=MODEL)
    p.add_argument("--gcms", metavar="LIST", help="electron-impact mass spectrum (GC-MS): a file with m/z and height per line")
    p.add_argument("--msms", metavar="LIST", help="MS/MS spectrum, same format; give --precursor"); p.add_argument("--precursor", type=float, help="precursor m/z of the MS/MS spectrum"); p.add_argument("--negative", action="store_true", help="MS/MS in negative mode")
    p.add_argument("--c13", metavar="LIST", help="13C shifts in ppm: a file with one per line, or \"128.4 127.9 40.4\""); p.add_argument("--h1", metavar="LIST", help="1H shifts in ppm, one per multiplet")
    p.add_argument("--index", metavar="N", help="refractive index: one value such as 1.49 (at 589 nm, or give 1.49@633), or a file with wavelength and n"); p.add_argument("--eels", metavar="FILE", help="EELS core-loss spectrum: eV and counts")
    p.add_argument("--eels-low", metavar="FILE", help="EELS low-loss spectrum"); p.add_argument("--pygcms", metavar="LIST", help="mass spectrum summed over a whole pyrolysis GC-MS run")
    p.add_argument("--pyproducts", metavar="FILE", help="mass spectra of the single peaks of that run, best with --pygcms: one peak list after the other, a blank line between them")
    p.add_argument("--dma", metavar="FILE", help="DMA: temperature in C and storage modulus in MPa"); p.add_argument("--gas", metavar="FILE", help="infrared spectrum of the gas given off on heating: cm-1 and absorbance")
    p.add_argument("--sims", metavar="LIST", help="ToF-SIMS spectrum of positive ions: nominal mass and height")
    p.add_argument("--density", type=float, help="g/cm3; weighs the shortlist of a plastic again"); p.add_argument("--chns", metavar="LIST", help="elemental analysis in weight per cent, for example C=85.6,H=14.4,N=0; also weighs the shortlist again")
    p.add_argument("--solvent", help="NMR solvent whose own line is left out: CDCl3, DMSO, D2O, CD3OD, acetone or C6D6")
    p.add_argument("--proposed", metavar="SMILES", help="a structure to check against --c13, --h1 (with hydrogens, \"3.91 (s, 3H)\"), --msms with --precursor, and --ir; see ident/structure.py")
    p.add_argument("--biological", action="store_true", help="you know that the sample is a biological molecule or material (protein, sugar, fat, wood, silk, bone ...): the lists then hold only those, and a spectrum that reads as something else gets no name")
    p.add_argument("--metal", action="store_true", help="the sample is a metal or alloy: --powder then fits the cell freely. Assumed when all --elements are metals")
    p.add_argument("--composition", metavar="LIST", help="weight per cent, for example Fe=66,Cr=17,Ni=12 or \"18Cr 8Ni, Fe bal\"; gives the alloy grades it fits and the elements for --powder")
    p.add_argument("--instrument", default="unknown", choices=list(ERRORS), help="what measured the --composition; sets how far its numbers are trusted")
    p.add_argument("--partial", action="store_true", help="--composition lists only what you know; without this, an element you leave out counts as zero")
    p.add_argument("--tube", choices=("Cu", "Co", "Mo", "Cr", "Fe", "Ag"), help="X-ray tube of the diffraction pattern, instead of --wavelength")
    p.add_argument("--xps", metavar="FILE", help="XPS survey: binding energy in eV and counts"); p.add_argument("--xps-source", choices=("Al", "Mg"), help="its anode; both are tried if left out")
    p.add_argument("--graphite-image", metavar="IMAGE", help="cast iron only: optical micrograph, polished and not etched, without scale bar or labels; tells ductile iron from grey or compacted iron. Best with --composition, carbon included")
    p.add_argument("--sem", metavar="IMAGE", help="electron micrograph that shows the single particles or fibres; read only when the other measurements leave halloysite or kaolinite, cotton or flax, hemp, jute (with --natural-fibre), or nanotubes, graphite or carbon black. It never names a material by itself")
    p.add_argument("--natural-fibre", action="store_true", help="you know that the sample is a natural plant fibre and not viscose, which --sem cannot tell")
    p.add_argument("--eds", metavar="FILE", help="EDS spectrum, .msa or energy and counts; its elements go to --powder, --ebsd and --sem unless you give --elements"); p.add_argument("--eds-kv", type=float, help="beam voltage in kV, if the file doesn't say")
    p.add_argument("--ebsd", metavar="MAP", help="EBSD map (.ctf), or the crystal system or space group your EBSD software gives, such as cubic or 225; chooses between phases that fit --powder equally well, or lists phases with the right --elements")
    p.add_argument("--no-guess", action="store_true", help="leave out the educated guess that is added when nothing in the library can be named (ident/outside.py)")
    from . import chiral
    chiral.add_arguments(p)
    a = p.parse_args(argv)
    if a.proposed:
        from . import structure     # needs RDKit, which the rest of the tool does not
        return structure.main(structure.options(a))
    if a.tube and not a.wavelength:
        from .alloy import TUBES
        a.wavelength = TUBES[a.tube]
    composition = read_composition(a.composition) if a.composition else None
    a.elements = ",".join(symbols(a.elements.split(",")) if a.elements else sorted(composition or ())) or None
    scope, need, maybe = microscope(a, a.elements.split(",") if a.elements else None)
    a.elements = ",".join(need) if need else None
    lists = {k: getattr(a, k) for k in MOLECULES if getattr(a, k)}
    files = {k: read_file(v) for k, v in dict(infrared=a.ir, raman=a.raman, reflectance=a.reflectance, dsc=a.dsc, tga=a.tga).items() if v}
    if a.xrd:
        files["xrd"] = read_powder(a.xrd)
    mol = molecules(lists, a.precursor, a.negative, a.solvent) if lists else {}
    likely = chiral.from_spectra(mol)
    forms = chiral.read(a, likely[1] if likely and likely[2] else None)
    if likely and not forms:
        forms = dict(note=f"{likely[0]} has two mirror-image forms. {chiral.NEEDS}")
    more = techniques(a)
    # EDS does not judge oxygen, so iron alone may be rust: its elements do not make the sample a metal unless --metal says so
    met = metals(files, need if a.metal or not maybe else None, composition, a.metal, a.wavelength, a.xps, dict(Al=1486.6, Mg=1253.6).get(a.xps_source), a.graphite_image, a.instrument, a.partial, not a.no_guess)
    main = met.get("xrd", {}).get("phases") if met.get("xrd", {}).get("answer") != "ABSTAIN" else None
    if main and ebsd_systems(scope):
        s = dict(hcp="hexagonal", bct="tetragonal").get(main[0]["structure"], "cubic")
        met["xrd"]["ebsd"] = f"agrees: {s}" if s in ebsd_systems(scope) else f"disagrees: the pattern's main structure is {s}, the map says {' and '.join(sorted(ebsd_systems(scope)))}. Repeat one of them"
    known = dict(raman=files.get("raman"), natural=a.natural_fibre, elements=need); weights = composition or scope.get("eds", {}).get("weight_percent")
    if (mol or more or met or a.sem or scope or forms) and not files:
        sem = shape(a.sem, None, weights, **known)
        print(json.dumps(dict(metals=met, molecules=mol, techniques=more, **({"microscope": scope} if scope else {}), **({"lookalike": sem} if sem else {}), **({"mirror_forms": forms} if forms else {})), indent=1, default=str) if a.json else "\n\n".join(v for v in (show_microscope(scope), show_metals(met), show_techniques(more), show_molecules(mol), chiral.show(forms), show_shape(sem)) if v))
        return 0
    if not files:
        p.error("give at least one measurement")
    unit = {"W/g": "heat flow W/g", "mW": "heat flow mW", None: None}[a.dsc_unit]
    r = Identifier(a.model).case(files, ir_kind=a.ir_kind, components=a.components.split(",") if a.components else None, dsc=dict(mass=a.mass, rate=a.rate, exo=a.exo, segment=a.segment, unit=unit),
                                 xrd=dict(wavelength=a.wavelength, elements=need, maybe=maybe, systems=sorted(ebsd_systems(scope)) or None), density=a.density, chns=a.chns, biological=a.biological)
    if scope:
        r["microscope"] = scope
    if met:
        r["metals"] = met
    if mol:
        r["molecules"] = mol
    if forms:
        r["mirror_forms"] = forms
    if more:
        r["techniques"] = more
    n = numbers(a)
    if n and r["ranked"]:
        r["numbers"], r["with_numbers"] = n, with_numbers(r["ranked"], n)
    if "stance" in r:
        from . import together
        k = {}
        if n:
            from . import techniques as T
            b = T.Finder().b
            k = likelihoods(n, sorted({r["leading"], *b["densities"].cls, *b["compositions"].cls, *b["plastics"].cls}), b)
        r["agreement"] = together.agreement(r["leading"], r.pop("stance"), {q: [c["name"] for c in v["ranked"]] for q, v in more.items() if q not in ("index", "numbers")}, k, need, maybe)
    sem = shape(a.sem, r, weights, **known)
    if sem:
        r["lookalike"] = sem
    from . import outside
    if r["status"] == "ABSTAIN" and not a.no_guess and not a.biological and (found := outside.from_case(files, r, need, maybe, a.wavelength, a.ir_kind, amounts=n.get("CHNS"), density=a.density, weights=weights)):
        r["educated_guess"] = found
    print(json.dumps(r, indent=1, default=str) if a.json else "\n\n".join(v for v in (show_microscope(scope), show_metals(met), show(r), outside.show(r.get("educated_guess")), show_techniques(more), show_molecules(mol), chiral.show(forms), show_shape(sem)) if v))
    return 0


if __name__ == "__main__":
    sys.exit(main())
