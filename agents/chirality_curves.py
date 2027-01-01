"""Reads the circular dichroism figures of Ding, Ying, Zhao 2021 (figshare 14123663, CC BY 4.0): curves.json and mixtures.json for agents/chirality.py.

    pdfimages -png rsos201963supp.pdf IMAGES/a
    python -I agents/chirality_curves.py IMAGES OUT

190 to 260 nm in steps of 1 nm, heights in pixels. The colours are concentrations (single amino acids) or L:D ratios (mixtures).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

GRID = np.arange(190, 261)
SINGLE = {f"{2 * i:03d}": n for i, n in enumerate("L-Ala L-Asp L-Ser L-Thr L-Cys L-Glu L-Ile L-Val L-His L-Lys L-Trp L-Asn L-Gln L-Arg L-Tyr L-Phe D-Leu D-Pro D-Met D-Trp".split())}
MIXED = {"044": ("Met", 4), "046": ("Met", 6), "048": ("Met", 7), "050": ("Pro", 25), "052": ("Pro", 32), "054": ("Pro", 40)}


def colours(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return dict(red=(r > 190) & (g < 130) & (b < 130), blue=(b > 180) & (r < 90) & (g < 160), green=(g > 140) & (r < 110) & (b < 160), purple=(b > 190) & (r > 150) & (g < 150), orange=(r > 190) & (g > 130) & (g < 200) & (b < 70))


def line(mask, x0, x1):
    """Mean height of the coloured pixels in every column: nm, pixels from the top."""
    xs = np.where(mask.any(0))[0]; yy = np.arange(mask.shape[0])
    return 190 + (xs - x0) * 70 / (x1 - x0), np.array([(mask[:, x] * yy).sum() / mask[:, x].sum() for x in xs])


def read(masks, full):
    """The curve that runs over the whole axis gives the wavelength scale and the zero line."""
    xs = np.where(masks[full].any(0))[0]; x0, x1 = xs.min(), xs.max(); X, Y = line(masks[full], x0, x1); zero = np.median(Y[X > 250])
    for n, m in masks.items():
        X, Y = line(m, x0, x1); y = np.interp(GRID, X, zero - Y, right=0.); y[GRID > X.max()] = 0
        yield n, X, [round(float(t), 1) for t in y]


def single(a):
    a = a[:int(a.shape[0] * (.56 if a.shape[0] > 1000 else .9))]; masks = {}
    for c, m in colours(a).items():
        lab, n = nd.label(nd.binary_dilation(m, np.ones((7, 9))))
        if c != "orange" and n:         # the longest connected piece is the curve, the rest is the legend
            obj = nd.find_objects(lab); masks[c] = m & (lab == 1 + max(range(n), key=lambda i: obj[i][1].stop - obj[i][1].start))
    return {c: y for c, X, y in read(masks, "purple") if X.min() <= 191.5 and X.max() >= 222}


def mixed(a):
    h, w = a.shape[:2]; ok = np.ones((h, w), bool); ok[:int(.42 * h), int(.55 * w):] = False; ok[int(.9 * h):] = False      # legend, axis
    ratio = dict(red="80:20", blue="60:40", green="55:45", purple="20:80", orange="0:100")
    return list(read({ratio[c]: nd.binary_opening(m & ok, np.ones((2, 2))) for c, m in colours(a).items()}, "0:100"))


def main(images, out):
    pic = lambda k: np.asarray(Image.open(images / f"a-{k}.png").convert("RGB")).astype(float)
    (out / "curves.json").write_text(json.dumps({n: single(pic(k)) for k, n in SINGLE.items()}))
    (out / "mixtures.json").write_text(json.dumps([dict(aa=aa, mM=c, L_D=n, y=y) for k, (aa, c) in MIXED.items() for n, _, y in mixed(pic(k))]))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:3]))
