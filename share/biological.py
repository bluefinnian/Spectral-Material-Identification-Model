"""The names of the shareable model that count as biological, for the page's "Biological material" choice: python -m share.biological FOLDER   (after share.export and share.thermal)

The list follows data/biological.csv. `names` says whether the model may name a biological material: not before it was trained and scored on them (ident/biological.py).
"""
import json, sys
from pathlib import Path

from ident.biological import kind


def build(folder):
    found = set()
    for k in ("infrared", "raman", "dsc", "tga"):
        m = json.loads((Path(folder) / f"{k}.json").read_text())
        found |= {n for n in [*m["classes"], *(q["name"] for q in m.get("names", []))] if kind(n)}
    return dict(names=False, biological=sorted(found))


if __name__ == "__main__":
    out = build(sys.argv[1])
    (Path(sys.argv[1]) / "biological.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(len(out["biological"]), "names")
