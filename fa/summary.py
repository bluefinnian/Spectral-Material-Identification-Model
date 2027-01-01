"""The two-page summary: python -m fa.summary. Writes reports/summary.md and reports/summary.pdf from the result files, so no number is typed by hand."""
import csv, json, re

import pandas as pd

from . import ident_facts as ident
from .blind import status
from .fracture import CLASSES, NAMES, ROOT
from .new_labs_report import facts
from .report import pct
from .score import SHORT, authors

RES = ROOT / "results"
ORDER = ["PE", "PP", "PS", "PET", "PVC", "PA", "PLA", "PC", "PU"]
FILL = ["calcite", "talc", "quartz"]


def lod():
    d = {(r["major"], r["minor"]): r["limit_percent"] for r in csv.DictReader((ROOT / "blind/lod_matrix.csv").open())}
    f = lambda a, b: "" if (a, b) not in d else "> 50" if not d[a, b] else f"{float(d[a, b]):.0f}"
    return [[a] + [f(a, b) for b in ORDER + FILL] for a in ORDER]


def cases():
    out = []
    for p in sorted((ROOT / "cases").glob("C*")):
        J = lambda n: json.loads((p / f"analysis/{n}.json").read_text())
        c, i, f, z, k = json.loads((p / "case.json").read_text()), J("identification"), J("fracture"), J("cause"), J("confidence")
        mat = f"{c['material_stated']} (stated, not identified)" if z["material_basis"] == "stated by the submitter" else f"{i['answer']}, {pct(i['ranked'][0][1])}" if i["status"] == "ANSWER" else "cannot tell"
        mode = "cannot tell" if f["answer"] in ("cannot_tell", None) else f"{NAMES[f['answer']]}, {pct(f['probability'])}"
        out.append([f"{c['case_id']}: {c['title']}", mat, mode, z["rule"]["mechanism"].split(":")[0] if z["rule"] else "no cause given", k["level"]])
    return out


def content():
    s, d = json.loads((RES / "fracture_summary.json").read_text()), pd.read_csv(RES / "fracture_predictions.csv")
    p = lambda v: f"{100 * v:.0f} %"
    m = pd.crosstab(d.label_1, d.answer).reindex(index=CLASSES, columns=CLASSES, fill_value=0)
    st = status(); k = json.loads((RES / "fracture_kappa.json").read_text())
    blind = ("**The blind test has not been run: no part has been collected or measured, so there is no accuracy on real parts to report.** The protocol, the metrics, the answer key form and the scoring script are fixed and in the repo. Until the 20 parts are scored, nothing below shows that the tool works on a real broken part."
             if st == "PENDING" else f"**Blind test: {st}.** Every miss is listed in blind/result.json.")
    kap = f"Label 1 was made by Claude, an AI model, and no second person has checked it, so there is no Cohen's kappa. {authors()['short']} ([details](author_check.md)). This is agreement with the authors' own words, not with a second labeller, and it is flattered because some captions had been read when labelling." if k["status"] == "PENDING" else f"Cohen's kappa with a second person on 50 crops is {k['kappa']:.2f} ({k['interval_95'][0]:.2f} to {k['interval_95'][1]:.2f}). Label 1 was made by Claude, an AI model."
    t = ident.tool(); f = facts(); n, bio = f["known"], f["by_set"]["zenodo 4004763", "infrared"]
    return dict(
        blind=blind, corpus=ident.corpus(),
        held=ident.held_out(), held_note="Accuracy if forced to answer, on laboratories the tool never saw, with 95 % intervals. For TGA each source was left out in turn. " + ident.tga_mix() + ident.compared() + f". The list the tool shows orders infrared and Raman by both together, and puts the right material first in {ident.listed()['infrared']} and {ident.listed()['raman']}. " + "For spectra the tool answers only where both agree and no material it wasn't taught lies closer: "
                  f"it then answers {t['Infrared'][0]} of held-out infrared and {t['Raman'][0]} of Raman cases, right on {t['Infrared'][1]} and {t['Raman'][1]} of those. That rule was set after a first look at these laboratories, and one odd laboratory can move the figure by ten points. Without a spectrum, DSC never names a material and TGA names only hydrated cement. "
                  f"Materials it was never taught are its weak spot: it stays silent on {t['Infrared'][2]} of them in infrared and {t['Raman'][2]} in Raman, and gives the rest another name, often a close relative's. "
                  f"**A one-time check of the version 3 identifier on {len({a for a, _ in f['by_set']})} new published sets** gave {n['spectra']} spectra of known plastics: it named {n['named_share']}, {n['right']} of {n['named']} right, but on shop products sold as bioplastics only {bio['named_share']}, {bio['right']} of {bio['named']} right ([details](new_labs.md)). Most of these sets have since joined the training data.",
        frac=f"{s['crops']} crops from {s['specimens']} specimens, papers or test series, five folds with none of them on both sides. Forced to choose, the classifier is right on {p(s['accuracy_forced'])} ({100 * s['accuracy_interval'][0]:.0f} to {100 * s['accuracy_interval'][1]:.0f} %). Allowed to abstain, it names a mode for {p(s['answered_when_mode_visible'])} of the crops that show one and is right {p(s['precision_answered'])} of the time when it does. "
             f"**On a laboratory it had never seen it did much worse:** on {s['new_lab']['crops']} nylon crops the earlier model was right on {p(s['new_lab']['forced'])} when forced, and on {s['new_lab']['named_right']} of the {s['new_lab']['named']} it named. Those crops are now in the training set. "
             f"Fine-tuning brought {'no gain' if s['probe_accuracy'] >= s['accuracy_forced'] else 'a gain'}: a simple classifier on the untouched network gets {p(s['probe_accuracy'])}. It stays silent on {p(s['offtopic_abstained'])} of {s['offtopic_images']:,} off-topic SEM images. {kap}",
        frac_note="Classes and sources overlap: most intergranular, fatigue and brittle-plastic crops come from papers, so part of the score may be the look of the source.",
        cal=f"The average gap is {100 * s['ece']:.0f} points.",
        matrix=[[f"{SHORT[c]} ({m.loc[c].sum()})", *map(str, m.loc[c]), p(s["recall_forced"][c])] for c in CLASSES],
        lod=lod(), lod_note="Smallest share of the column material found in the row material in 95 % of mixtures, in per cent of the infrared signal, one spectrum, components unknown. **All of it is SYNTHETIC**: mixed on a computer from pure spectra of corpus version 3, 1,500 mixtures for each share and pair on each instrument (500 for PC on one). The filler spectra were taken in reflection, so the last three columns say nothing about ATR. A single spectrum of a real blend will usually name only the main component.",
        cases=cases(), cases_note="Built from published data and marked as demonstrations. Their spectra are in the corpus, so C1 and C3 use an identifier built without those two studies, and the fracture model never saw the images. I picked the cases to show three different outcomes, so they say nothing about how often the tool is right. C3, a lignin-coated PET fabric, had exposed a fault: two weak hints added up to polypropylene. The identifier now answers only when at least one measurement names a material by itself.",
        people=["**The blind test**, whenever an instrument is available: collect 20 known plastic parts, fill in the answer key, freeze, and only then break and measure them. Two or three filled or blended parts test the matrix above."])


def bold(s):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)


HEAD = dict(held=["Measurement", "Library search", "Trained model", "Held-out records / specimens / sources"], matrix=["Label \\ answer"] + [SHORT[c] for c in CLASSES] + ["recall, forced"], lod=["main \\ second"] + ORDER + FILL, cases=["Case", "Material", "Failure mode", "Likely cause", "Confidence"])


def markdown(c):
    T = lambda n: "\n".join(["| " + " | ".join(HEAD[n]) + " |", "|" + "---|" * len(HEAD[n])] + ["| " + " | ".join(r) + " |" for r in c[n]])
    return f"""# Material and failure identification: summary

{c['blind']}

## Identification on instruments it has never seen

{T('held')}

{c['held_note']} {c['corpus']}

## Fracture mode

{c['frac']}

{T('matrix')}

{c['frac_note']} {c['cal'].replace('The average gap', 'The average gap between stated and true probability')} Details: [fracture_card.md](fracture_card.md).

## How much of a second material it can see

{T('lod')}

{c['lod_note']}

## Three worked cases

{T('cases')}

{c['cases_note']}

## What is still open

""" + "\n\n".join(c["people"]) + "\n"


def pdf(c, path):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, PageBreak
    ink, line, pale = colors.HexColor("#1c2733"), colors.HexColor("#9fb0c0"), colors.HexColor("#eef2f6")
    P = ParagraphStyle("p", fontName="Helvetica", fontSize=9.3, leading=12.4, textColor=ink, spaceAfter=5); S = ParagraphStyle("s", parent=P, fontSize=8, leading=9.8, spaceAfter=0)
    H = ParagraphStyle("h", parent=P, fontName="Helvetica-Bold", fontSize=11.5, leading=14, spaceBefore=8, spaceAfter=4, keepWithNext=1); W = 7.1 * inch
    par = lambda s, st=P: Paragraph(bold(s), st)

    def tab(n, w, shade=None):
        t = Table([[par(x, S) for x in r] for r in [["**" + h.replace("\\", "&#92;") + "**" if h else "" for h in HEAD[n]]] + c[n]], colWidths=[x * W for x in w])
        st = [("BACKGROUND", (0, 0), (-1, 0), pale), ("LINEBELOW", (0, 0), (-1, -1), .4, line), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 2)]
        t.setStyle(TableStyle(st + (shade or []))); return t
    diag = [("BACKGROUND", (i, i), (i, i), colors.HexColor("#d5e4f3")) for i in range(1, 8)]
    good = [("BACKGROUND", (j + 1, i + 1), (j + 1, i + 1), colors.HexColor("#d5e4f3")) for i, r in enumerate(c["lod"]) for j, v in enumerate(r[1:]) if v.isdigit() and int(v) <= 30]
    pic = Table([[Image(str(ROOT / "reports/figures/fracture_calibration.png"), 2.05 * inch, 1.89 * inch), par("**Calibration of the fracture classifier.** Each point is an eighth of the crops, with a 95 % interval. On the line, a stated 80 % means right 80 % of the time. " + c["cal"])]], colWidths=[2.3 * inch, W - 2.3 * inch])
    pic.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (0, 0), 0)]))
    box = Table([[par(c["blind"])]], colWidths=[W]); box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fff4d6")), ("BOX", (0, 0), (-1, -1), .6, colors.HexColor("#d9a400")), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    out = [Paragraph("Material and failure identification: summary", ParagraphStyle("t", parent=P, fontName="Helvetica-Bold", fontSize=16, leading=21)), box,
           par("Identification on instruments it has never seen", H), tab("held", [.16, .22, .22, .40]), Spacer(1, 4), par(re.sub(r"\[(.+?)\]\(.+?\)", "reports/new_labs.md", c["held_note"]) + " " + c["corpus"]),
           par("Fracture mode", H), par(re.sub(r"\[(.+?)\]\(.+?\)", "reports/author_check.md", c["frac"])), tab("matrix", [.18, .085, .095, .13, .085, .1, .1, .115, .11], diag), Spacer(1, 4), par("Rows are label 1, columns the tool's answer when it may abstain. " + c["frac_note"]), PageBreak(), pic,
           par("How much of a second material it can see", H), tab("lod", [.136] + [.072] * 12, good), Spacer(1, 4), par(c["lod_note"] + " Shaded: 30 % or less. Empty: not simulated."),
           par("Three worked cases", H), tab("cases", [.25, .18, .2, .24, .13]), Spacer(1, 4), par(c["cases_note"]), par("What is still open", H)] + [par(x) for x in c["people"]]

    def foot(cv, doc):
        cv.setFont("Helvetica", 7); cv.drawRightString(7.8 * inch, .4 * inch, f"Page {doc.page} of 2")
    SimpleDocTemplate(str(path), pagesize=letter, leftMargin=.7 * inch, rightMargin=.7 * inch, topMargin=.55 * inch, bottomMargin=.6 * inch, title="Material and failure identification: summary", invariant=1).build(out, onFirstPage=foot, onLaterPages=foot)


if __name__ == "__main__":
    c = content(); (ROOT / "reports/summary.md").write_text(markdown(c)); pdf(c, ROOT / "reports/summary.pdf")
