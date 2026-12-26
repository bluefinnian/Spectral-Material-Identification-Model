"""Two pairs that spectra separate badly or not at all, told apart by shape in a scanning electron micrograph (SEM).

  clay   halloysite (rolled into tubes) or kaolinite (flat plates): the same formula and the same layers
  fibre  cotton (a twisted ribbon) or a bast fibre, which is flax, hemp or jute (straight, with nodes): all of them cellulose

The image never names a material. It is read only when another measurement has already narrowed the sample to one of the two pairs, it can answer "cannot say",
and its answer stands on its own line: it changes nothing in the ranking.
Features come from a network trained on everyday photographs (ConvNeXt-tiny, ImageNet, not trained further) and a small linear model per pair is in lookalike.npz.
Pass mark, scores and limits: reports/lookalike.md. The network's weights (110 MB) are fetched on first use.

  python -m ident.identify --ir fibre.txt --sem fibre.png
  python -m ident.identify --composition Al=21,Si=22,O=56 --sem clay.png
"""
from functools import lru_cache
from pathlib import Path

import numpy as np

SURE = .70                                     # least probability for an answer, fixed before any image was scored
SMALLEST = 100                                 # pixels on the short side; the smallest trial image had 106
CLAYS = ("kaolinite", "halloysite", "dickite", "nacrite")
RATIO, OTHER = (.7, 1.3), .10                  # Al to Si by atoms (1 in both clays), and weight of all other elements against Al + Si. Our allowance, not a published limit
NAMES = dict(halloysite="halloysite", kaolinite="kaolinite", cotton="cotton", bast="a bast fibre (flax, hemp or jute)")
PAIR = dict(clay="halloysite or kaolinite", fibre="cotton or a bast fibre (flax, hemp, jute)")
TESTED = dict(clay="on 38 images from papers it was not taught with: 25 answered, 24 right", fibre="on 42 images from papers it was not taught with: 27 answered, 27 right")
NOTE = dict(clay="assumes that the sample is one of the two; metakaolin and mixtures were not tested",
            fibre="assumes a natural plant fibre: 6 of 13 images of viscose, which is cellulose too, were wrongly given one of these names")


def clay_composition(composition):
    """True when aluminium and silicon come in about equal numbers and little else is there. Oxygen, hydrogen and carbon (coating, tape) are left out."""
    al, si = composition.get("Al", 0), composition.get("Si", 0)
    if not al or not si:
        return False
    rest = sum(v for k, v in composition.items() if k not in ("Al", "Si", "O", "H", "C"))
    return RATIO[0] <= (al / 26.98) / (si / 28.09) <= RATIO[1] and rest <= OTHER * (al + si)


def question(result=None, composition=None):
    """(pair, what points to it), or (None, reason). `result` is what Identifier.case returns."""
    result = result or {}; found = {}
    if result.get("status") == "ANSWER" and result.get("answer") == "cellulose":
        found["fibre"] = "the spectra say cellulose"
    phase = str(result.get("per_channel", {}).get("xrd", {}).get("answer", "")).lower()
    if any(c in phase for c in CLAYS):
        found["clay"] = f"powder diffraction says {phase}"
    elif composition and clay_composition(composition):
        found["clay"] = "the composition is that of a kaolin clay"
    if len(found) == 1:
        return next(iter(found.items()))
    return None, "the other measurements point to both pairs" if found else ("no other measurement points to a pair this image can settle: it needs a spectrum that says cellulose, "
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
    w = weights(); s = w[pair + "_coef"] @ ((x - w["mean"]) / w["scale"]) + w[pair + "_intercept"]
    p = np.exp(s - s.max()); p /= p.sum(); i = int(p.argmax())
    return str(w[pair + "_classes"][i]), float(p[i])


def identify(image, result=None, composition=None):
    """dict(answer, pair, because, probability, reason, note, tested). `image` is a file or a grey array."""
    pair, why = question(result, composition)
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
        return out | dict(reason=f"the image looks like neither {PAIR[pair].replace(' or ', ' nor ', 1)}")
    if p < SURE:
        return out | dict(reason=f"it leans to {NAMES[a]}, but not clearly enough")
    return out | dict(answer=a)


def show(r):
    if r["pair"] is None:
        return f"electron micrograph: not used. {r['reason'][0].upper()}{r['reason'][1:]}."
    L = [f"electron micrograph, {PAIR[r['pair']]}: " + (NAMES.get(r["answer"], r["answer"])) + (f" ({r['reason']})" if r["reason"] else "")]
    return "\n".join(L + [f"  asked because {r['because']}; supports that answer and does not change it", "  " + r["note"], "  tested " + r["tested"] + ". Clear images picked by hand, so expect less from your own"])
