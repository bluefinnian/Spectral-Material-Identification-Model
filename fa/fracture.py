"""Fracture mode from one SEM or macro image: the network, the features and the decision rule.

  python -m fa.fracture image.png            # needs models/fracture.pt, built by: python -m fa.train --final

ConvNeXt-Tiny pretrained on ImageNet. Its first three stages stay as they were and the last one is trained on the labelled crops.
"""
import argparse, json, sys
from pathlib import Path

import cv2
import numpy as np
import torch
import torchvision
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models/fracture.pt"
CLASSES = ["dimple", "cleavage", "intergranular", "fatigue", "polymer_brittle", "polymer_ductile", "cannot_tell"]
NAMES = dict(dimple="ductile overload (dimples)", cleavage="cleavage", intergranular="intergranular fracture", fatigue="fatigue (striations or beach marks)",
             polymer_brittle="crazing-led brittle fracture of a plastic", polymer_ductile="ductile tearing of a plastic", cannot_tell="cannot tell")
CT = CLASSES.index("cannot_tell")
SIZE, NEIGHBOURS = 224, 5


def read(path):
    g = cv2.imread(str(path), 0)
    if g is None:
        raise ValueError(f"{path}: not an image")
    s = min(g.shape); y, x = (g.shape[0] - s) // 2, (g.shape[1] - s) // 2
    return cv2.resize(g[y:y + s, x:x + s], (384, 384), interpolation=cv2.INTER_AREA)


def tensor(g):
    """Every image gets the same mean and spread, because some deposits were contrast-stretched and contrast must not give the source away."""
    g = cv2.resize(g, (SIZE, SIZE), interpolation=cv2.INTER_AREA).astype(np.float32)
    g = np.clip((g - g.mean()) / (g.std() + 1e-3), -3, 3)
    return torch.from_numpy(g)[None].expand(3, -1, -1)


def backbone(pretrained=True):
    """(frozen stages, last stage)"""
    f = torchvision.models.convnext_tiny(weights="IMAGENET1K_V1" if pretrained else None).features
    return f[:6].eval(), f[6:]


class Head(nn.Module):
    def __init__(self, last):
        super().__init__()
        self.last, self.norm, self.drop, self.fc = last, nn.LayerNorm(768), nn.Dropout(.3), nn.Linear(768, len(CLASSES))

    def forward(self, z):
        f = self.norm(self.last(z).mean((2, 3)))
        return self.fc(self.drop(f)), f


def distance(f, bank):
    """Mean cosine distance to the nearest training crops. Large means: nothing like this was in the training set."""
    f, bank = f / np.linalg.norm(f, axis=1, keepdims=True), bank / np.linalg.norm(bank, axis=1, keepdims=True)
    return 1 - np.sort(f @ bank.T, axis=1)[:, -NEIGHBOURS:].mean(1)


def softmax(z, T=1.):
    z = z / T; z = z - z.max(1, keepdims=True); p = np.exp(z)
    return p / p.sum(1, keepdims=True)


def decide(p, dist, rule):
    """Index of the mode, or CT. rule: least probability and largest distance at which the tool still answers."""
    a = p.argmax(1)
    a[(p.max(1) < rule["p_min"]) | (dist > rule["d_max"])] = CT
    return a


class Fracture:
    def __init__(self, path=MODEL):
        if not Path(path).exists():
            raise FileNotFoundError(f"{path} is missing. Build it with: python -m fa.train --final")
        b = torch.load(path, map_location="cpu", weights_only=True)
        self.front, last = backbone()
        self.head = Head(last); self.head.load_state_dict({k: v.float() for k, v in b["head"].items()}); self.head.eval()
        self.bank, self.rule, self.info = b["bank"].numpy(), b["rule"], b["info"]

    @torch.no_grad()
    def predict(self, path):
        z, f = self.head(self.front(tensor(read(path))[None]))
        p = softmax(z.numpy(), self.rule["T"]); d = distance(f.numpy(), self.bank)
        a = CLASSES[decide(p, d, self.rule)[0]]
        top = CLASSES[p[0].argmax()]
        why = ""
        if a == "cannot_tell":
            why = ("the image is unlike every training crop" if d[0] > self.rule["d_max"] else "the features in the image do not settle it" if top == "cannot_tell"
                   else f"the best guess, {NAMES[top]}, has a probability of {p[0].max():.0%}, below the {self.rule['p_min']:.0%} the tool needs")
        return dict(answer=a, reason=why, ranked=[(CLASSES[i], round(float(p[0, i]), 3)) for i in np.argsort(-p[0])], distance=round(float(d[0]), 3),
                    distance_limit=round(self.rule["d_max"], 3), p_min=self.rule["p_min"], model=self.info)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("image")
    print(json.dumps(Fracture().predict(a.parse_args(argv).image), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
