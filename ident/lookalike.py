"""Lookalikes that spectra separate badly or not at all, told apart by shape in an electron micrograph (SEM; for carbon also TEM).

  clay   halloysite (rolled into tubes) or kaolinite (flat plates): the same formula and the same layers
  fibre  cotton (a twisted ribbon) or a bast fibre, which is flax, hemp or jute (straight, with nodes): all of them cellulose
  carbon nanotubes (tangled threads), graphite (flat flakes) or carbon black and soot (clusters of small balls): all of them carbon

The image never names a material. It is read only when another measurement has already narrowed the sample to one of these groups, it can answer "cannot say",
and its answer stands on its own line: it changes nothing in the ranking.
Features come from a network trained on everyday photographs (ConvNeXt-tiny, ImageNet, not trained further) and a small linear model per group is in lookalike.npz.
Pass mark, scores and limits: reports/lookalike.md. The network's weights (110 MB) are fetched on first use.

  python -m ident.identify --ir fibre.txt --natural-fibre --sem fibre.png
  python -m ident.identify --composition Al=21,Si=22,O=56 --sem clay.png
  python -m ident.identify --raman powder.txt --sem powder.png
"""
from functools import lru_cache
from pathlib import Path

import numpy as np

SURE = .70                                     # least probability for an answer, fixed before any image was scored
SMALLEST = 100                                 # pixels on the short side; the smallest trial image had 106
CLAYS = ("kaolinite", "halloysite", "dickite", "nacrite")
RATIO, OTHER = (.7, 1.3), .10                  # Al to Si by atoms (1 in both clays), and weight of all other elements against Al + Si. Our allowance, not a published limit
NAMES = dict(halloysite="halloysite", kaolinite="kaolinite", cotton="cotton", bast="a bast fibre (flax, hemp or jute)", cnt="carbon nanotubes", graphite="graphite", carbon_black="carbon black or soot")
PAIR = dict(clay="halloysite or kaolinite", fibre="cotton or a bast fibre (flax, hemp, jute)", carbon="nanotubes, graphite or carbon black")
TESTED = dict(clay="on 38 images from papers it was not taught with: 25 answered, 24 right", fibre="on 69 images from papers it was not taught with: 45 answered, 43 right",
              carbon="on 42 images from papers it was not taught with: 30 answered, 30 right; of 28 images of other carbons, 2 were called graphite")
NOTE = dict(clay="assumes that the sample is one of the two; metakaolin and mixtures were not tested",
            fibre="holds only for a natural plant fibre, as you said it is: 12 of 23 images of viscose, which is cellulose too, were wrongly given one of these names",
            carbon="assumes loose carbon. Carbon inside a plastic or rubber shows the same Raman bands, and so do activated carbon, biochar, carbon fibre and graphene oxide")


def clay_composition(composition):
    """True when aluminium and silicon come in about equal numbers and little else is there. Oxygen, hydrogen and carbon (coating, tape) are left out."""
    al, si = composition.get("Al", 0), composition.get("Si", 0)
    if not al or not si:
        return False
    rest = sum(v for k, v in composition.items() if k not in ("Al", "Si", "O", "H", "C"))
    return RATIO[0] <= (al / 26.98) / (si / 28.09) <= RATIO[1] and rest <= OTHER * (al + si)


def elemental_carbon(x, y):
    """True when a Raman spectrum (shift in cm-1, counts) shows the bands of elemental carbon and little else: a broad D band (1300 to 1370) beside a G band (1560 to 1615), or a sharp
    G band with its overtone near 2700. The limits were set by hand on part of the spectra and then checked on the rest, see reports/lookalike.md."""
    x, i = np.unique(np.asarray(x, float), return_inverse=True); y = np.bincount(i, np.asarray(y, float)) / np.bincount(i)
    if len(x) < 25 or x[0] > 1100 or x[-1] < 1750:
        return False
    g = np.arange(1000, 1801, 2.); n = max(int(round(12 / np.median(np.diff(x)))), 1)
    s = np.convolve(np.pad(y, n // 2, mode="edge"), np.ones(n) / n, "same")[n // 2:len(y) + n // 2]
    z = np.interp(g, x, s); a, b = np.median(z[g < 1130]), np.median(z[g > 1720])
    z = z - a - (b - a) * (g - 1065) / 695
    noise = np.median(np.abs(np.diff(np.interp(g, x, y))))
    D, G = (g >= 1300) & (g <= 1370), (g >= 1560) & (g <= 1615); d, h, top = z[D].max(), z[G].max(), z.max()
    if h <= 5 * noise / n ** .5 or top > 1.02 * max(d, h) or h < .3 * top or np.abs(z[(g < 1180) | (g > 1680)]).max() > .25 * top:
        return False

    def width(m, v):                          # at half height, around the highest point of the band
        l = r = np.flatnonzero(m)[z[m].argmax()]
        while l > 0 and z[l] > v / 2:
            l -= 1
        while r < len(z) - 1 and z[r] > v / 2:
            r += 1
        return g[r] - g[l]
    if d > .25 * h:
        return bool(width(D, d) >= 35 and z[(g > 1430) & (g < 1480)].max() < .8 * max(d, h) and width(G, h) >= 25)
    over, beside = (x > 2640) & (x < 2760), (x > 2450) & (x < 2600)
    return bool(over.any() and beside.any() and s[over].max() - np.median(s[beside]) > .15 * h and width(G, h) <= 50)


def question(result=None, composition=None, raman=None, natural=False, elements=None):
    """(group, what points to it), or (None, reason). `result` is what Identifier.case returns, raman the raw spectrum (shift, counts), elements those surely in the sample.
    natural: the user says that the sample is a natural fibre, which no spectrum of ours can confirm."""
    result = result or {}; found = {}; seen = set(composition or elements or ()) - {"C", "O", "N", "H"}
    if result.get("status") == "ANSWER" and result.get("answer") == "cellulose":
        if not natural:
            return None, ("the spectra say cellulose, which may also be viscose or paper, and the image misreads viscose half of the time. If you know that it is a natural plant fibre, add --natural-fibre")
        found["fibre"] = "the spectra say cellulose and you say that it is a natural fibre"
    if raman is not None and result.get("status") != "ANSWER" and elemental_carbon(*raman):
        main = [e for e in seen if (composition or {}).get(e, 100) >= 5]
        if main:
            return None, f"the Raman spectrum shows carbon, but the sample also holds {', '.join(sorted(main))}, so the shapes in the image need not be the carbon"
        found["carbon"] = "the Raman spectrum shows the bands of elemental carbon and nothing else"
    phase = str(result.get("per_channel", {}).get("xrd", {}).get("answer", "")).lower()
    if any(c in phase for c in CLAYS):
        found["clay"] = f"powder diffraction says {phase}"
    elif composition and clay_composition(composition):
        found["clay"] = "the composition is that of a kaolin clay"
    if len(found) == 1:
        return next(iter(found.items()))
    return None, "the other measurements point to more than one group" if found else ("no other measurement points to a group this image can settle: it needs a spectrum that says cellulose, a Raman spectrum of carbon, "
                                                                             "or a composition or powder pattern of a kaolin clay")


def tiles(g):
    """Five square tiles of a grey image, without its outer 4 % and its bottom 14 %, where the instrument writes its bar. Each gets the same mean and spread."""
    import cv2
    h, w = g.shape; g = g[int(.04 * h):int(.86 * h), int(.04 * w):int(.96 * w)]; h, w = g.shape; t = int(min(h, w) * .8); out = []
    for y, x in ((0, 0), (0, w - t), (h - t, 0), (h - t, w - t), ((h - t) // 2, (w - t) // 2)):
        z = cv2.resize(g[y:y + t, x:x + t], (224, 224), interpolation=cv2.INTER_AREA).astype("float32")
        out.append(np.clip((z - z.mean()) / (z.std() + 1e-3), -3, 3))
    return np.stack(out)


@lru_cache(1)
def network():
    import torch, torchvision
    net = torchvision.models.convnext_tiny(weights="IMAGENET1K_V1"); net.classifier = torch.nn.Identity()
    return net.eval()


def features(g):
    import torch
    with torch.no_grad():
        return network()(torch.from_numpy(tiles(g))[:, None].expand(-1, 3, -1, -1)).mean((0, 2, 3)).numpy()


@lru_cache(1)
def weights():
    with np.load(Path(__file__).with_suffix(".npz")) as z:
        return {k: z[k] for k in z.files}


def decide(pair, x):
    """(answer, its probability) for one row of features. "neither" is an answer of the model and comes back as such."""
    w = weights(); own = pair + "_" if pair + "_mean" in w else ""
    s = w[pair + "_coef"] @ ((x - w[own + "mean"]) / w[own + "scale"]) + w[pair + "_intercept"]
    p = np.exp(s - s.max()); p /= p.sum(); i = int(p.argmax())
    return str(w[pair + "_classes"][i]), float(p[i])


def identify(image, result=None, composition=None, **known):
    """dict(answer, pair, because, probability, reason, note, tested). `image` is a file or a grey array; known: what else question() takes."""
    pair, why = question(result, composition, **known)
    if pair is None:
        return dict(answer="cannot say", pair=None, reason=why)
    out = dict(answer="cannot say", pair=pair, because=why, probability=None, reason="", note=NOTE[pair], tested=TESTED[pair])
    if not isinstance(image, np.ndarray):
        import cv2
        path, image = image, cv2.imread(str(image), cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError(f"{path} is not an image that can be read")
    if min(image.shape) < SMALLEST:
        return out | dict(reason=f"the image is only {min(image.shape)} pixels on its short side, {SMALLEST} are needed")
    a, p = decide(pair, features(image)); out["probability"] = round(p, 3)
    if a == "neither":
        return out | dict(reason="the image looks like none of these")
    if p < SURE:
        return out | dict(reason=f"it leans to {NAMES[a]}, but not clearly enough")
    return out | dict(answer=a)


def show(r):
    if r["pair"] is None:
        return f"electron micrograph: not used. {r['reason'][0].upper()}{r['reason'][1:]}."
    L = [f"electron micrograph, {PAIR[r['pair']]}: " + (NAMES.get(r["answer"], r["answer"])) + (f" ({r['reason']})" if r["reason"] else "")]
    return "\n".join(L + [f"  asked because {r['because']}; supports that answer and does not change it", "  " + r["note"], "  tested " + r["tested"] + ". Clear images picked by hand, so expect less from your own"])
