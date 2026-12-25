"""The blind test: freeze, predict, score. Read blind/PROTOCOL.md first.

  python -m fa.blind freeze | predict | score

Only score() opens the answer key. freeze() takes its checksum without looking inside.
"""
import csv, hashlib, json, math, sys
from pathlib import Path

from .fracture import ROOT

BLIND = ROOT / "blind"
KEY, FROZEN, PRED, RESULT = "answers.csv", "frozen.json", "predictions.csv", "result.json"
WATCHED = ["models/identify.pkl", "models/fracture.pt", "fa/rules.csv", "fa/rules.py", "fa/report.py", "fa/fracture.py", "fa/blind.py", "ident/identify.py", "blind/PROTOCOL.md", "blind/lod_matrix.csv", "blind/" + KEY]
SAME = dict(HDPE="PE", LDPE="PE", LLDPE="PE", PE="PE", nylon="PA", NYLON="PA", PA6="PA", PA66="PA", PA12="PA", acrylic="PMMA")
FILLERS = {"calcite": "calcite", "CaCO3": "calcite", "talc": "talc", "quartz": "quartz", "glass": "glass"}
FIELDS = ["part_id", "status", "answer", "probability", "first_guess", "measured", "taught", "grade_hint", "mixture", "residue_percent", "mode", "mode_probability", "report_sha256"]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def same(m):
    return SAME.get(m, m)


def wilson(k, n, z=1.96):
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    c, h = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round((c - h) / d, 3), round((c + h) / d, 3)]


def freeze(root=ROOT):
    b = root / "blind"
    if (b / FROZEN).exists():
        raise SystemExit("already frozen")
    if any((b / "parts").glob("P*")):
        raise SystemExit("parts are already there; freeze before measuring")
    missing = [f for f in WATCHED if not (root / f).exists()]
    if missing:
        raise SystemExit(f"missing: {missing}")
    if sum(1 for line in (b / KEY).read_bytes().splitlines() if line.strip(b", \r")) < 2:
        raise SystemExit("the answer key is empty")
    (b / FROZEN).write_text(json.dumps({f: sha(root / f) for f in WATCHED}, indent=1))


def check(root=ROOT):
    f = root / "blind" / FROZEN
    if not f.exists():
        raise SystemExit("not frozen: run freeze before measuring")
    bad = [k for k, v in json.loads(f.read_text()).items() if sha(root / k) != v]
    if bad:
        raise SystemExit(f"changed since the freeze: {bad}")


def first_guess(idn):
    if idn["ranked"]:
        return idn["ranked"][0][0]
    r = [q["ranked"][0] for q in idn["per_channel"].values() if q.get("ranked")]
    return max(r, key=lambda x: x[1])[0] if r else ""


def predict(root=ROOT):
    check(root); b = root / "blind"
    if (b / PRED).exists():
        raise SystemExit("predictions exist; the protocol allows one run")
    from .report import analyse, build
    from ident.identify import Identifier
    chans = Identifier().b["channels"]
    rows = []
    for p in sorted((b / "parts").glob("P*")):
        analyse(p); pdf = build(p)
        i, f, c = (json.loads((p / f"analysis/{n}.json").read_text()) for n in ("identification", "fracture", "cause"))
        ch = [k for k in i["per_channel"] if k in chans]
        rows.append(dict(part_id=p.name, status=i["status"], answer=i["answer"] if i["status"] == "ANSWER" else "", probability=i["ranked"][0][1] if i["ranked"] else "", first_guess=first_guess(i), measured="+".join(i["per_channel"]),
                         taught="|".join(sorted({str(m) for k in ch for m in chans[k]["fitted"].classes})), grade_hint=i["per_channel"].get("dsc", {}).get("grade_hint", ""),
                         mixture="|".join(x["component"] for x in i.get("mixture", {}).get("components", [])), residue_percent=c["residue_percent"] if c.get("residue_percent") is not None else "", mode=f["answer"] or "", mode_probability=f.get("probability", ""), report_sha256=sha(pdf)))
    with (b / PRED).open("w", newline="") as h:
        w = csv.DictWriter(h, FIELDS); w.writeheader(); w.writerows(rows)


def tally(pred, key, lod):
    """The metrics of the protocol. pred, key: {part_id: row}. lod: {(major, minor): limit in per cent or None}."""
    single = {k: v for k, v in key.items() if v["set"] == "single" and v["material"]}
    no = [k for k in single if k not in pred or pred[k]["status"] == "NOT MEASURED"]
    seen = [k for k in single if k not in no]
    said = [k for k in seen if pred[k]["status"] == "ANSWER"]
    right = [k for k in said if same(pred[k]["answer"]) == same(single[k]["material"])]
    held = [k for k in seen if k not in said]
    just = [k for k in held if same(pred[k]["first_guess"]) != same(single[k]["material"]) or same(single[k]["material"]) not in {same(m) for m in pred[k]["taught"].split("|")}]
    miss = [dict(part=k, true=single[k]["material"], answer=pred[k]["answer"], probability=pred[k]["probability"], measured=pred[k]["measured"]) for k in said if k not in right]
    grades = [dict(part=k, true=single[k]["material"], hint=pred[k]["grade_hint"]) for k in seen if pred[k].get("grade_hint")]
    mix = []
    for k, a in key.items():
        if a["set"] != "mixture" or not a["material"]:
            continue
        major, minor, w = same(a["material"]), a["second_component"], float(a["second_weight_percent"])
        minor = FILLERS.get(minor, same(minor)); r = dict(part=k, major=major, minor=minor, weight_percent=w)
        if k not in pred or pred[k]["status"] == "NOT MEASURED":
            mix.append(dict(r, verdict="not measured")); continue
        ir = minor in {same(m) for m in pred[k]["mixture"].split("|")}
        res = pred[k]["residue_percent"]; tga = minor in FILLERS.values() and res not in ("", None) and abs(float(res) - w) <= 5
        r["reported_by"] = "infrared" if ir else "TGA" if tga else ""
        if (major, minor) not in lod:
            mix.append(dict(r, verdict="no limit in the table, not scored")); continue
        lim = lod[major, minor]; above = lim is not None and w >= lim; r["limit_percent"] = lim if lim is not None else "> 50"
        if "infrared" not in pred[k]["measured"].split("+"):
            mix.append(dict(r, verdict="infrared not measured, limit not tested")); continue
        mix.append(dict(r, verdict="limit supported" if above == ir else "limit too optimistic" if above else "limit too cautious, or a false alarm"))
    m = [k for k in key if key[k]["mode_seen"] and k in pred and pred[k]["mode"]]
    ms = [k for k in m if pred[k]["mode"] != "cannot_tell"]; mr = [k for k in ms if pred[k]["mode"] == key[k]["mode_seen"]]
    return dict(parts=len(single), not_measured=no, measured=len(seen), answered=len(said), right=len(right), accuracy_on_answered=len(right) / len(said) if said else None, accuracy_interval_95=wilson(len(right), len(said)),
                abstained=len(held), abstain_rate=len(held) / len(seen) if seen else None, justified=just, unjustified=[k for k in held if k not in just], justified_share=len(just) / len(held) if held else None, misses=miss, grade_hints=grades,
                mixtures=mix, fracture=dict(images=len(m), answered=len(ms), right=len(mr), misses=[dict(part=k, seen=key[k]["mode_seen"], answer=pred[k]["mode"]) for k in ms if k not in mr]))


def score(root=ROOT):
    check(root); b = root / "blind"
    if (b / RESULT).exists():
        raise SystemExit("already scored; the protocol allows one scoring")
    if not (b / PRED).exists():
        raise SystemExit("no predictions yet")
    read = lambda f: list(csv.DictReader((b / f).open()))
    key = {r["part_id"]: r for r in read(KEY)}
    lod = {(r["major"], r["minor"]): float(r["limit_percent"]) if r["limit_percent"] else None for r in read("lod_matrix.csv")}
    out = tally({r["part_id"]: r for r in read(PRED)}, key, lod)
    out["predictions_sha256"] = sha(b / PRED)
    (b / RESULT).write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


def status(root=ROOT):
    """The sentence the summary opens with."""
    f = root / "blind" / RESULT
    if not f.exists():
        return "PENDING"
    r = json.loads(f.read_text())
    return f"{r['right']} of {r['answered']} answers right; abstained on {r['abstained']} of {r['measured']} measured parts, {len(r['justified'])} of them justified; {len(r['misses'])} misses"


if __name__ == "__main__":
    a = sys.argv[1:]
    if a not in (["freeze"], ["predict"], ["score"]):
        raise SystemExit(__doc__)
    dict(freeze=freeze, predict=predict, score=score)[a[0]]()
