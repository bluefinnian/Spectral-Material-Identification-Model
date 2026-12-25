"""The labelling rule (one page), the kit for the second labeller, and the agreement between the two.

  python -m fa.labelling rule      # reports/labelling_rule.pdf
  python -m fa.labelling kit       # data/fracture/second_labeller_kit.html, 50 crops without any label
  python -m fa.labelling kappa     # needs data/fracture/second_labels.csv, which the kit exports
"""
import base64, io, json, sys

import cv2
import numpy as np
import pandas as pd

from .fracture import CLASSES, NAMES, ROOT

D = ROOT / "data/fracture"
SECOND = D / "second_labels.csv"
RULE = dict(
    dimple="Metal. Cup-shaped hollows over most of the crop, round or drawn out to one side, often with a particle at the bottom.",
    cleavage="Metal. Flat facets with river lines that fan out or join. Quasi-cleavage with tear ridges between small facets counts too. No cups.",
    intergranular="Metal or ceramic. Whole grains stand out like rock candy: smooth faces that meet at sharp edges and corners.",
    fatigue="Fine parallel lines at regular spacing (striations), or curved beach marks. You must see them in the crop. A fatigue test alone isn't enough.",
    polymer_brittle="Plastic. Glassy smooth areas, river lines or hackle, or crazes: thin cracks bridged by fibrils. Hardly any drawn material.",
    polymer_ductile="Plastic. Drawn fibrils, stretched sheets and torn edges, so the matrix clearly flowed before it parted.",
    cannot_tell="Two modes share the crop, nothing typical is visible, it is blurred, or the magnification is too low.")
EXAMPLE = dict(dimple="M168", cleavage="M86", intergranular="R220", fatigue="V79", polymer_brittle="R43", polymer_ductile="R442", cannot_tell="M336")


def labels():
    return pd.read_csv(D / "labels.csv", dtype=dict(subcrop=str))


def rule():
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    P = ParagraphStyle("p", fontName="Helvetica", fontSize=9, leading=11.6); S = ParagraphStyle("s", parent=P, fontSize=6.6, leading=8, textColor=colors.HexColor("#4a5866"))
    d = labels().set_index("sheet"); rows = []
    for c in CLASSES:
        r = d.loc[EXAMPLE[c]]; assert r.label_1 == c
        rows.append([Image(str(D / "crops" / r.crop), .98 * inch, .98 * inch), [Paragraph(f"<b>{NAMES[c][0].upper() + NAMES[c][1:]}</b> &nbsp;(<font name='Courier'>{c}</font>)", P), Spacer(1, 2), Paragraph(RULE[c], P), Spacer(1, 2),
                     Paragraph(f"Example: {r.crop}, {r.figure} of {r.url.replace('https://doi.org/', 'doi:')}, {r.licence}, cropped, converted to grey.", S)]])
    t = Table(rows, colWidths=[1.12 * inch, 6.1 * inch], rowHeights=1.05 * inch); t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, -2), .4, colors.HexColor("#9fb0c0")), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    out = [Paragraph("Labelling rule for fracture surfaces", ParagraphStyle("h", parent=P, fontName="Helvetica-Bold", fontSize=15, leading=19)),
           Paragraph("Label what the crop shows, not what the test or the caption says. Ask first: metal or plastic? Then pick the one class whose feature covers more than half of the crop. "
                     "If no feature does, or you hesitate for more than about 20 seconds, choose <i>cannot tell</i>. Ignore scale bars, arrows and letters.", P), Spacer(1, 5), t, Spacer(1, 5),
           Paragraph("<b>Close calls.</b> Tear ridges with a few cups between facets: cleavage. Cups with a few facets: dimple. Smooth plastic with some short drawn edges: brittle. Parallel river lines that join up: cleavage, because striations never merge. "
                     "Filler particles pulled out of a smooth matrix: brittle. Pulled out of a drawn matrix: ductile.", P)]
    p = ROOT / "reports/labelling_rule.pdf"
    SimpleDocTemplate(str(p), pagesize=letter, leftMargin=.62 * inch, rightMargin=.62 * inch, topMargin=.5 * inch, bottomMargin=.4 * inch, title="Labelling rule for fracture surfaces", invariant=1).build(out)
    return p


def chosen():
    """The 50 crops of the kit that was handed out: about seven of each class of label 1, 49 specimens, random order, no example of the rule among them.
    They are a fixed list, because crops added later must not change what the second person was asked to label."""
    return (D / "kit_crops.txt").read_text().split()


def kit():
    im = [dict(crop=c, src="data:image/jpeg;base64," + base64.b64encode((D / "crops" / c).read_bytes()).decode()) for c in chosen()]
    ex = labels().set_index("sheet")
    guide = [dict(id=c, name=NAMES[c], text=RULE[c], src="data:image/jpeg;base64," + base64.b64encode((D / "crops" / ex.loc[EXAMPLE[c]].crop).read_bytes()).decode()) for c in CLASSES]
    html = (ROOT / "fa/kit.html").read_text().replace("/*CROPS*/[]", json.dumps(im)).replace("/*GUIDE*/[]", json.dumps(guide))
    p = D / "second_labeller_kit.html"; p.write_text(html); return p


def kappa_of(a, b):
    a, b = np.asarray(a), np.asarray(b); o = (a == b).mean(); e = sum((a == c).mean() * (b == c).mean() for c in set(a) | set(b))
    return 1. if e == 1 else (o - e) / (1 - e)


def kappa():
    out = ROOT / "results/fracture_kappa.json"
    if not SECOND.exists():
        r = dict(status="PENDING", note="No second person has labelled the 50 crops yet, so there is no kappa.")
    else:
        s = pd.read_csv(SECOND)
        want = set(chosen())
        if set(s.crop) != want or s.crop.duplicated().any() or set(s.label_2) - set(CLASSES):
            raise SystemExit("second_labels.csv must hold each of the 50 kit crops once, with a class of the rule")
        m = s.merge(labels()[["crop", "label_1"]], on="crop"); a, b = m.label_1.to_numpy(), m.label_2.to_numpy()
        i = np.random.default_rng(0).integers(0, len(m), (2000, len(m))); k = [kappa_of(a[j], b[j]) for j in i]
        r = dict(status="DONE", crops=len(m), agreement=float((a == b).mean()), kappa=float(kappa_of(a, b)), interval_95=[float(x) for x in np.percentile(k, [2.5, 97.5])], disagreements=m[a != b].to_dict("records"))
    out.write_text(json.dumps(r, indent=1)); return json.dumps(r, indent=1)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a not in (["rule"], ["kit"], ["kappa"]):
        raise SystemExit(__doc__)
    print(dict(rule=rule, kit=kit, kappa=kappa)[a[0]]())
