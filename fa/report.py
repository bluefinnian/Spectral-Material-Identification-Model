"""Write the failure report for one case folder.

  python -m fa.report cases/C1              # measure, look up the cause, write cases/C1/analysis/*.json and cases/C1/report.pdf
  python -m fa.report cases/C1 --reuse      # rebuild the PDF from the saved analysis, no models needed

case.json holds what the submitter says. Every other file it names lies in the folder. The PDF prints a number after each claim; the last page and
analysis/trace.csv say which file and field that number stands for. A measurement that isn't in the folder is reported as not measured.
"""
import argparse, csv, hashlib, json, sys
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np

from . import rules
from .fracture import CLASSES, NAMES, ROOT

CHANNELS = dict(infrared=("Infrared spectrum", "wavenumber, cm-1"), raman=("Raman spectrum", "Raman shift, cm-1"), reflectance=("Reflectance spectrum", "wavelength, nm"),
                dsc=("DSC curve", "temperature, degC"), tga=("TGA curve", "temperature, degC"), xrd=("Powder diffraction pattern", "2 theta, degrees"))
UNTOOLED = ("Elemental composition (EDS or XRF)", "Molecular weight", "Hardness or tensile test", "Stress on the part in service")
PLASTIC = {"PE", "PP", "PS", "ABS", "PC", "PA", "PMMA", "POM", "PET", "PLA", "PVC", "PU", "PTFE", "epoxy", "silicone"}
SAID = "stated by the submitter"


def pct(p):
    return "below 1 %" if p < .005 else "over 99 %" if p >= .995 else f"{100 * p:.0f} %"  # never a false 0 or 100


def withhold(r):
    """A thermal curve may not name the material while a spectrum resembles nothing in the library: the combined answer is then not accepted. Added after
    case C3, a coated PET fabric that the identifier of corpus version 1 called PP, before any blind-test part existed. The identifier itself now
    refuses an answer that no single measurement supports."""
    ch = {k: v for k, v in r["per_channel"].items() if k != "xrd"}; named = {k for k, v in ch.items() if v.get("answer") != "ABSTAIN"}
    spectra = [k for k in ("infrared", "raman", "reflectance") if k in ch]
    strange = [k for k in spectra if "resembles nothing" in ch[k].get("reason", "")]
    why = f"The {strange[0]} spectrum resembles nothing in the library" if strange and not named & set(spectra) else None
    if r["status"] == "ANSWER" and why:
        r["withheld"] = f"{why}, so the identifier's combined answer, {r['answer']} at {pct(r['ranked'][0][1])}, is not accepted"
        r["status"] = r["answer"] = "ABSTAIN"
    return r


# ---------- analysis: writes json files, no prose ----------

def identify(case, folder):
    m = case.get("measurements", {})
    if not m:
        return dict(status="NOT MEASURED", answer=None, ranked=[], per_channel={})
    from ident.identify import Identifier, read_file, read_powder
    o = dict(dsc=m.get("dsc", {}).get("conditions", {}), xrd=m.get("xrd", {}).get("conditions", {}), ir_kind=m.get("infrared", {}).get("kind", "auto"))
    if case.get("components"):
        o["components"] = case["components"]
    model = ROOT / case.get("identifier", "models/identify.pkl")
    return withhold(Identifier(model).case({k: (read_powder if k == "xrd" else read_file)(folder / v["file"]) for k, v in m.items()}, **o))


def look(case, folder):
    if not case.get("images"):
        return dict(answer=None, images=[], reason="no image of the fracture surface")
    from .fracture import Fracture
    f = Fracture()
    im = [dict(file=i["file"], **f.predict(folder / i["file"])) for i in case["images"]]
    named = {i["answer"] for i in im} - {"cannot_tell"}
    best = max((i for i in im if i["answer"] in named), key=lambda i: i["ranked"][0][1], default=None)
    if len(named) == 1:
        n = sum(i["answer"] in named for i in im)
        return dict(answer=best["answer"], probability=best["ranked"][0][1], best_image=best["file"], reason=f"{n} of {len(im)} images named it" if len(im) > 1 else "", images=im)
    return dict(answer="cannot_tell", reason="the images show different modes: " + ", ".join(NAMES[n] for n in sorted(named)) if named else im[0]["reason"], images=im)


def cause(case, ident, frac):
    """Which rule applies. The material is the identified one; a metal can only be stated, because no channel here identifies alloys."""
    found = ident["answer"] if ident["status"] == "ANSWER" else None
    said = case.get("material_stated")
    metal = case.get("material_class") in rules.METALS
    mat = case["material_class"] if metal else found
    out = dict(material=mat, material_basis=SAID if metal else "identified" if found else None, rule=None, others=[], would_need=[])
    if found and said in PLASTIC and said != found:
        out["disagrees_with_submitter"] = f"identified as {found}, {SAID} as {said}"
    mix = [c["component"] for c in ident.get("mixture", {}).get("components", [])] + list(case.get("components", []))
    residue = next((t["value"] for t in ident["per_channel"].get("tga", {}).get("read", []) if t["name"] == "residue"), None)
    out["mixture"], out["residue_percent"] = sorted(set(mix)), residue
    mode = frac["answer"]
    if not mat or mode in (None, "cannot_tell"):
        out["why_none"] = " and ".join(w for w, bad in (("the material", not mat), ("the fracture mode", mode in (None, "cannot_tell"))) if bad) + " could not be settled"
        return out
    if not rules.consistent(mat, mode):
        out["why_none"] = f"{NAMES[mode]} does not occur in {mat}, so one of the two readings is wrong"
        return out
    c = case.get("context", {})
    hit, near = rules.look_up([mat] + (["steel"] if mat == "stainless steel" else []), mode, c.get("words", []), c.get("load"), mix, residue)
    if hit:
        out["rule"], out["others"] = hit[0], hit[1:]
    else:
        out["why_none"] = f"no rule covers {mat} with {NAMES[mode]} in this context"
    out["would_need"] = [dict(id=r["id"], word=r["context"]) for r in near]
    return out


def confidence(ident, frac, cz):
    """Three words, set by a fixed rule. HIGH is not available until the blind test has been scored."""
    low = []
    if ident["status"] != "ANSWER" and cz["material_basis"] != SAID:
        low.append("the material was not identified")
    if cz["material_basis"] == SAID:
        low.append("the material was not checked")
    if frac["answer"] in (None, "cannot_tell"):
        low.append("the fracture mode is open")
    if not cz["rule"]:
        low.append("no cause could be given")
    elif not (cz["rule"]["context"] or cz["rule"]["mixture"]):
        low.append("the cause rests on a general rule")
    if "disagrees_with_submitter" in cz:
        low.append("the finding contradicts the submitter")
    return dict(level="LOW" if low else "MODERATE", because=low or ["material, fracture mode and a specific rule agree"], ceiling="The scale stops at MODERATE until the blind test is scored.")


def analyse(folder):
    case = json.loads((folder / "case.json").read_text()); out = folder / "analysis"; out.mkdir(exist_ok=True)
    for f in [v["file"] for v in case.get("measurements", {}).values()] + [i["file"] for i in case.get("images", [])]:
        if not (folder / f).is_file() or folder.resolve() not in (folder / f).resolve().parents:
            raise SystemExit(f"{f} is not in the case folder")
    bad = set(case.get("measurements", {})) - set(CHANNELS)
    if bad:
        raise SystemExit(f"unknown measurements {sorted(bad)}; known are {sorted(CHANNELS)}")
    idn, fr = identify(case, folder), look(case, folder)
    cz = cause(case, idn, fr)
    facts = json.loads((ROOT / "fa/method_facts.json").read_text())
    for name, d in dict(identification=idn, fracture=fr, cause=cz, confidence=confidence(idn, fr, cz), method_facts=facts).items():
        (out / f"{name}.json").write_text(json.dumps(d, indent=1, default=str, ensure_ascii=False))


# ---------- the PDF: reads the folder and nothing else ----------

def shown_bands(res):
    """With an answer, the bands that point to it. Without one, the strongest, as possible readings."""
    b, a = res.get("bands", []), res.get("answer")
    return [x for x in b if a in x["points_to"]] if a not in (None, "ABSTAIN") else b[:5]


class Trace:
    def __init__(self, folder):
        self.folder, self.files, self.rows = folder, [], []

    def __call__(self, text, file, field=""):
        """The claim, escaped, with the number of the file it comes from."""
        p = self.folder / file
        if not p.is_file():
            raise FileNotFoundError(f"claim without a file: {text!r} -> {file}")
        if field and p.suffix == ".json":
            v = json.loads(p.read_text())
            for k in field.split("."):
                v = v[int(k)] if isinstance(v, list) else v[k]      # raises if the field isn't there
        if file not in self.files:
            self.files.append(file)
        self.rows.append((text, file, field))
        return f"{escape(text)} <super size=6.5><font color='#5b6b7b'>[{self.files.index(file) + 1}]</font></super>"

    def save(self):
        with (self.folder / "analysis/trace.csv").open("w", newline="") as h:
            w = csv.writer(h); w.writerow(["claim", "file", "field", "sha256"])
            for t, f, k in self.rows:
                w.writerow([t, f, k, self.sha(f)])

    def sha(self, f):
        return hashlib.sha256((self.folder / f).read_bytes()).hexdigest()


def plot(folder, ch, meas, res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ident.identify import read_file
    x, y = read_file(folder / meas["file"])
    fig, ax = plt.subplots(figsize=(6.6, 2.1))
    ax.plot(x, y, color="#1f4e79", lw=.9); ax.set_xlabel(CHANNELS[ch][1], fontsize=8); ax.set_ylabel(meas.get("y_label", "signal"), fontsize=8); ax.tick_params(labelsize=7)
    if ch in ("infrared", "raman"):
        ax.invert_xaxis() if ch == "infrared" else None
        for b in shown_bands(res):
            ax.axvline(b["found_cm1"], color="#c0504d", lw=.6, ls=":")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    p = folder / f"analysis/{ch}.png"
    fig.tight_layout(pad=.4); fig.savefig(p, dpi=170); plt.close(fig)
    return p


def build(folder):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_RIGHT
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    import matplotlib
    d = Path(matplotlib.get_data_path()) / "fonts/ttf"
    for n, f in (("B", "DejaVuSans.ttf"), ("BB", "DejaVuSans-Bold.ttf"), ("BI", "DejaVuSans-Oblique.ttf")):
        pdfmetrics.registerFont(TTFont(n, str(d / f)))
    pdfmetrics.registerFontFamily("B", normal="B", bold="BB", italic="BI", boldItalic="BB")
    ink, rule_c, pale = colors.HexColor("#1c2733"), colors.HexColor("#9fb0c0"), colors.HexColor("#eef2f6")
    P = ParagraphStyle("p", fontName="B", fontSize=8.6, leading=12.2, textColor=ink, spaceAfter=4)
    S = ParagraphStyle("s", parent=P, fontSize=7.2, leading=9.6, textColor=colors.HexColor("#4a5866"))
    H = ParagraphStyle("h", parent=P, fontName="BB", fontSize=11, leading=14, spaceBefore=9, spaceAfter=4, keepWithNext=1)
    T1 = ParagraphStyle("t", parent=P, fontName="BB", fontSize=16, leading=20)
    para = lambda t, s=P: Paragraph(t, s)

    J = lambda n: json.loads((folder / f"analysis/{n}.json").read_text())
    case = json.loads((folder / "case.json").read_text()); idn, fr, cz, cf, mf = map(J, ("identification", "fracture", "cause", "confidence", "method_facts"))
    t = Trace(folder); A = lambda n: f"analysis/{n}.json"; C = "case.json"
    meas, W = case.get("measurements", {}), 7.0 * inch
    out = []

    def table(rows, widths, head=True, style=()):
        tb = Table([[c if not isinstance(c, str) else para(c, S if head else P) for c in r] for r in rows], colWidths=[w * W for w in widths], repeatRows=1 if head else 0)
        tb.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), .4, rule_c), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
                               + ([("BACKGROUND", (0, 0), (-1, 0), pale)] if head else []) + list(style)))
        return tb

    # header
    out += [para("Failure analysis report", T1), para(f"{escape(case['case_id'])}: {t(case['title'], C, 'title')}")]
    if case.get("demonstration"):
        out.append(table([[t(case["demonstration"], C, "demonstration")]], [1], head=False, style=[("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fff4d6")), ("BOX", (0, 0), (-1, -1), .6, colors.HexColor("#d9a400"))]))
        out.append(Spacer(1, 5))

    # summary
    metal = cz["material_basis"] == SAID
    if metal:
        mat = t(f"{case['material_stated']}, {SAID}. Not identified here, because the tool has no method for alloys.", C, "material_stated")
    elif idn["status"] == "ANSWER":
        mat = t(f"{idn['answer']}, probability {pct(idn['ranked'][0][1])}.", A("identification"), "answer")
        if "mixture" in idn:
            mat += " " + t("The infrared spectrum reads as a mixture of " + " and ".join(c["component"] for c in idn["mixture"]["components"]) + ".", A("identification"), "mixture")
        if "disagrees_with_submitter" in cz:
            mat += " <b>" + t(f"This contradicts the submitter: {cz['disagrees_with_submitter']}.", A("cause"), "disagrees_with_submitter") + "</b>"
    elif idn["status"] == "NOT MEASURED":
        mat = t("Not measured.", A("identification"), "status")
    else:
        key = "withheld" if "withheld" in idn else "reason" if "reason" in idn and "conflict" not in idn else "status"
        why = f"The measurements contradict each other; repeat the {idn['conflict']['repeat']} measurement." if "conflict" in idn else idn[key][0].upper() + idn[key][1:] + "." if key != "status" else "The measurements do not settle on one material."
        mat = "<b>Cannot tell.</b> " + t(why, A("identification"), key)
    mode = fr["answer"]
    if mode is None:
        mo = t("Not examined: " + fr["reason"] + ".", A("fracture"), "reason")
    elif mode == "cannot_tell":
        mo = "<b>Cannot tell.</b> " + t(fr["reason"][0].upper() + fr["reason"][1:] + ".", A("fracture"), "reason")
    else:
        mo = t(f"{NAMES[mode][0].upper() + NAMES[mode][1:]}, probability {pct(fr['probability'])}.", A("fracture"), "probability")
    r = cz["rule"]
    if r:
        ca, re_ = t(r["mechanism"] + ".", A("cause"), "rule.mechanism"), t(r["change"] + ".", A("cause"), "rule.change")
    else:
        ca = "<b>No cause given.</b> " + t(cz["why_none"][0].upper() + cz["why_none"][1:] + ".", A("cause"), "why_none")
        re_ = t(case["if_undecided"], C, "if_undecided") if case.get("if_undecided") else "Take the measurements listed under “What was not tested” before changing the part."
    co = "<b>" + t(cf["level"], A("confidence"), "level") + "</b>: " + escape("; ".join(cf["because"])) + ". " + escape(cf["ceiling"])
    out += [para("1. Summary", H), table([[f"<b>{a}</b>", b] for a, b in (("Material", mat), ("Failure mode", mo), ("Likely cause", ca), ("Recommendation", re_), ("Overall confidence", co))], [.2, .8], head=False,
                                         style=[("BACKGROUND", (0, 0), (0, -1), pale), ("BOX", (0, 0), (-1, -1), .6, rule_c)])]
    if case.get("known_outcome"):
        out += [Spacer(1, 5), para("<b>What the source found.</b> " + t(case["known_outcome"], C, "known_outcome"))]

    # background
    c = case.get("context", {})
    out += [para("2. The part and its history", H), para(t(case["part"], C, "part"))]
    if c.get("words") or c.get("load"):
        out.append(para(t(f"Context given to the rule table: load {c.get('load') or 'not stated'}; {', '.join(c.get('words', [])) or 'nothing else stated'}.", C, "context")))

    # measurements
    out.append(para("3. Measurements", H))
    if not meas:
        out.append(para(t("No spectrum or thermal curve was measured.", A("identification"), "status")))
    for ch, m in meas.items():
        res = idn["per_channel"].get(ch, {})
        b = [para(f"<b>{CHANNELS[ch][0]}.</b> " + t(m.get("note", "Measured."), C, f"measurements.{ch}"))]
        png = plot(folder, ch, m, res); iw, ih = ImageReader(str(png)).getSize()
        b += [Image(str(png), W * .92, W * .92 * ih / iw), para(t(f"Curve as recorded in {m['file']}.", m["file"]) + (" Dotted lines mark the bands listed below." if shown_bands(res) else ""), S)]
        ans = "names no material" + (f": {res['reason']}" if res.get("reason") else "") if res.get("answer") in ("ABSTAIN", None) else f"names {res['answer']}"
        b.append(para(t(f"On its own this measurement {ans}.", A("identification"), f"per_channel.{ch}.answer")))
        if shown_bands(res):
            b.append(para(t(("Bands that fit " + res["answer"] if res["answer"] != "ABSTAIN" else "Bands found, with one possible reading each") + ": " + "; ".join(f"{x['found_cm1']:.0f} cm-1, {x['assignment']}" for x in shown_bands(res)) + ".", A("identification"), f"per_channel.{ch}.bands")))
        look = res.get("table_lookup") or {}
        if look.get("best"):
            b.append(para(t(("Published band positions, compared without any library spectrum, point to " + look["answer"] if look["answer"] != "ABSTAIN" else "Published band positions, compared without any library spectrum, settle nothing") + f". That table covers {len(look['materials_in_table'])} materials and does not change the answer.", A("identification"), f"per_channel.{ch}.table_lookup")))
        cell = res.get("crystal_system") or {}
        if cell.get("answer") not in (None, "ABSTAIN"):
            b.append(para(t(f"Crystal system from the line positions alone: {cell['answer']}, {cell['lines_explained']} lines explained.", A("identification"), f"per_channel.{ch}.crystal_system")))
        if res.get("read"):
            b.append(para(t("Read from the curve: " + "; ".join(f"{x['name']} {x['value']} {x['unit']}" for x in res["read"]) + ".", A("identification"), f"per_channel.{ch}.read")))
        out.append(KeepTogether(b))

    # identification
    out.append(para("4. Identification and alternatives", H))
    if idn["ranked"]:
        out.append(table([["Material", "Probability, all measurements combined"]] + [[escape(a), t(pct(p), A("identification"), f"ranked.{i}")] for i, (a, p) in enumerate(idn["ranked"])], [.4, .6]))
        out.append(Spacer(1, 4))
        if idn["status"] == "ABSTAIN":
            k = "withheld" if "withheld" in idn else "status"
            out.insert(-2, para(t("This ranking is shown for completeness and was not accepted." + (" " + idn[k] + "." if k == "withheld" else ""), A("identification"), k)))
    elif "conflict" in idn:
        out.append(para(t("The measurements contradict each other, so no combined ranking is given: " + "; ".join(f"{k} allows {' or '.join(v)}" for k, v in idn["conflict"]["say"].items()) + ".", A("identification"), "conflict")))
    else:
        out.append(para("No infrared, Raman, reflectance, DSC or TGA curve was measured, so there is no ranking with probabilities." if not metal else "The material is the submitter's statement. Check it by chemical analysis."))
    rows = [["Measurement", "Most likely, best three", "Library search, best three (similarity, for TGA the distance; not probability)"]]
    for ch in meas:
        q = idn["per_channel"].get(ch, {})
        if q.get("ranked"):
            rows.append([CHANNELS[ch][0], t(", ".join(f"{a} {pct(p)}" for a, p in q["ranked"][:3]), A("identification"), f"per_channel.{ch}.ranked"),
                         t(", ".join(f"{a} {p:.1f} % apart" if ch == "tga" else f"{a} {p:.2f}" for a, p in q["library_search"]), A("identification"), f"per_channel.{ch}.library_search") if ch != "dsc" else "not shown for DSC, where the search is unreliable"])
    if len(rows) > 1:
        out.append(table(rows, [.2, .4, .4]))

    # fracture
    out.append(para("5. Fracture surface", H))
    if not fr["images"]:
        out.append(para(t("No image of the fracture surface was supplied.", A("fracture"), "reason")))
    for i, (im, x) in enumerate(zip(case.get("images", []), fr["images"])):
        iw, ih = ImageReader(str(folder / im["file"])).getSize(); w = min(2.7 * inch, 2.7 * inch * iw / ih)
        right = [para(t(im.get("note", "Image supplied."), im["file"])), para("<b>" + t(NAMES[x["answer"]][0].upper() + NAMES[x["answer"]][1:], A("fracture"), f"images.{i}.answer") + "</b>" + (f": {escape(x['reason'])}." if x["reason"] else "")),
                 table([["Mode", "Probability"]] + [[NAMES[a], t(pct(p), A("fracture"), f"images.{i}.ranked.{j}")] for j, (a, p) in enumerate(x["ranked"][:4])], [.38, .17])]
        tb = Table([[Image(str(folder / im["file"]), w, w * ih / iw), right]], colWidths=[2.85 * inch, W - 2.85 * inch]); tb.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (0, 0), 0)]))
        out += [KeepTogether([tb]), Spacer(1, 4)]

    # cause
    out.append(para("6. Cause", H))
    if r:
        got = "; ".join(f"{k}: {r[k]}" for k in ("applies_to", "mixture", "mode", "load", "context") if r[k]).replace("applies_to", "material").replace("|", " or ").replace("polymer_brittle", "crazing-led brittle fracture").replace("polymer_ductile", "ductile tearing")
        out.append(para(t(f"Rule {r['id']} applies. It asks for {got}.", A("cause"), "rule")))
        out.append(para(t(f"Source: {r['source']}: “{r['quote']}”", A("cause"), "rule.quote") + f" <link href='{escape(r['url'])}' color='#1f4e79'>{escape(r['url'])}</link>"))
        for i, o in enumerate(cz["others"]):
            out.append(para(t(f"Also possible (rule {o['id']}): {o['mechanism']}.", A("cause"), f"others.{i}")))
    else:
        out.append(para(t(f"No cause is given: {cz['why_none']}.", A("cause"), "why_none")))
    if cz["would_need"]:
        out.append(para(t("Other causes are possible if the part also met one of these, which the case file does not mention: " + "; ".join(f"{n['word'].replace('|', ' or ')} (rule {n['id']})" for n in cz["would_need"]) + ".", A("cause"), "would_need")))

    # not tested
    out.append(para("7. What was not tested", H))
    miss = [CHANNELS[k][0] for k in CHANNELS if k not in meas] + ([] if fr["images"] else ["Image of the fracture surface"]) + list(UNTOOLED)
    out.append(para(t("Not measured: " + "; ".join(x if x.isupper() or x[:3] in ("DSC", "TGA", "Ram") else x[0].lower() + x[1:] for x in miss) + ". Nothing was filled in from a library for these.", C)))

    # limitations
    out.append(para("8. Limitations", H))
    L = [(k, mf["statements"][k]) for k in (["identify_unknown", "identify_instrument", "mixture"] if meas else []) + (["fracture_score", "fracture_labels"] if fr["images"] else []) + ["rules", "blind"]]
    out.append(para(" ".join(t(v, A("method_facts"), f"statements.{k}") for k, v in L)))

    # trace
    out.append(para("9. Files behind this report", H))
    body = [["No.", "File in the case folder", "SHA-256, first 16 digits"]] + [[str(i + 1), escape(f), t.sha(f)[:16]] for i, f in enumerate(t.files)]
    out.append(table(body, [.08, .57, .35]))
    out.append(para("The number in brackets after a claim is the file it rests on. analysis/trace.csv lists every claim with its file, field and full checksum.", S))
    t.save()

    def foot(cv, doc):
        cv.saveState(); cv.setFont("B", 7); cv.setFillColor(colors.HexColor("#5b6b7b"))
        cv.drawString(.75 * inch, .45 * inch, f"{case['case_id']}   {'Demonstration, not a customer report' if case.get('demonstration') else ''}"); cv.drawRightString(7.75 * inch, .45 * inch, f"Page {doc.page}"); cv.restoreState()
    SimpleDocTemplate(str(folder / "report.pdf"), pagesize=letter, leftMargin=.75 * inch, rightMargin=.75 * inch, topMargin=.65 * inch, bottomMargin=.75 * inch, title=f"Failure analysis report {case['case_id']}", author="material-identification", invariant=1).build(out, onFirstPage=foot, onLaterPages=foot)
    return folder / "report.pdf"


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("case", type=Path); a.add_argument("--reuse", action="store_true"); a = a.parse_args(argv)
    if not a.reuse:
        analyse(a.case)
    print(build(a.case)); return 0


if __name__ == "__main__":
    sys.exit(main())
