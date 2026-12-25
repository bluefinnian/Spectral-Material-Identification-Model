"""The application half: rules, report, labelling and blind test. None of these needs the trained models."""
import csv, json, re, shutil, subprocess, sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fa import blind, guard, labelling, report, rules
from fa.fracture import CLASSES, CT, decide

ROOT = Path(__file__).resolve().parents[1]
CASES = sorted((ROOT / "cases").glob("C*"))


def test_every_rule_has_a_source_and_known_words():
    t = rules.load(); assert len({r["id"] for r in t}) == len(t)
    for r in t:
        assert r["url"].startswith("https://") and len(r["quote"]) > 20 and r["source"] and r["mechanism"] and r["change"]
        assert set(r["mode"].split("|")) <= set(CLASSES) - {"cannot_tell"}
        for m in r["applies_to"].split("|"):
            assert m in rules.METALS | report.PLASTIC and all(rules.consistent(m, x) for x in r["mode"].split("|"))


def first(*a, **k):
    h, _ = rules.look_up(*a, **k); return h[0]["id"] if h else None


def test_the_three_examples_of_the_brief():
    assert first(["PC"], "polymer_brittle", ["solvent"]) == "R01"
    assert "Hydrogen embrittlement" in rules.look_up(["steel"], "intergranular", ["plating"])[0][0]["mechanism"]
    h = rules.look_up(["aluminium"], "fatigue")[0][0]; assert "initiation site" in h["change"]


def test_rules_read_the_mixture():
    assert first(["PP"], "polymer_brittle") is None
    assert first(["PP"], "polymer_brittle", residue=30) == "R11" and first(["PP"], "polymer_brittle", residue=5) is None
    assert first(["PE"], "polymer_brittle", components=["PE", "PP"]) == "R09"


def test_context_is_never_guessed():
    h, near = rules.look_up(["PC"], "polymer_brittle"); assert not h and any(r["id"] == "R01" for r in near)
    with pytest.raises(ValueError):
        rules.look_up(["PC"], "polymer_brittle", ["solvnt"])


def test_an_impossible_pair_gives_no_cause():
    idn = dict(status="ANSWER", answer="PP", per_channel={}); c = report.cause({}, idn, dict(answer="intergranular"))
    assert c["rule"] is None and "one of the two readings is wrong" in c["why_none"]


def test_abstaining_upstream_gives_no_cause():
    c = report.cause({}, dict(status="ABSTAIN", answer="ABSTAIN", per_channel={}), dict(answer="polymer_brittle")); assert c["rule"] is None
    assert report.confidence(dict(status="ABSTAIN"), dict(answer="polymer_brittle"), c)["level"] == "LOW"


def test_a_thermal_curve_cannot_overrule_a_strange_spectrum():
    r = lambda why, a="ABSTAIN": dict(status="ANSWER", answer="PP", ranked=[("PP", .52)], per_channel=dict(infrared=dict(answer=a, reason=why), tga=dict(answer="PP")))
    x = report.withhold(r("resembles nothing in the library closely enough")); assert x["status"] == "ABSTAIN" and "PP at 52 %" in x["withheld"] and x["ranked"]
    assert report.withhold(dict(status="ANSWER", answer="quartz", ranked=[], per_channel=dict(xrd=dict(answer="quartz"))))["status"] == "ANSWER"
    assert report.withhold(r("2 materials stay possible"))["status"] == "ANSWER" and report.withhold(r("", "PP"))["status"] == "ANSWER"


def test_decision_rule():
    p = np.full((3, 7), .02); p[0, 0] = .88; p[1, 0] = .5; p[2, 0] = .88
    assert list(decide(p, np.array([.1, .1, .9]), dict(p_min=.6, d_max=.5))) == [0, CT, CT]


def test_labels_and_splits():
    d = labelling.labels(); assert len(d) >= 300 and set(d.label_1) == set(CLASSES) and d.crop.is_unique
    assert all((labelling.D / "crops" / c).exists() for c in d.crop) and d.licence.str.startswith("CC BY ").all()
    f = ROOT / "results/fracture_predictions.csv"
    if f.exists():
        assert (pd.read_csv(f).groupby("group").fold.nunique() == 1).all()


def test_the_kit_hides_the_labels_and_the_rule_examples():
    c = labelling.chosen(); assert len(set(c)) == 50
    d = labelling.labels().set_index("crop").loc[c]; assert not set(d.sheet) & set(labelling.EXAMPLE.values()) and d.label_1.nunique() == 7
    page = (labelling.D / "second_labeller_kit.html").read_text(); assert "label_1" not in page and all(x in page for x in c)


def test_kappa():
    assert labelling.kappa_of(["a", "a", "b", "b"], ["a", "a", "b", "b"]) == 1
    assert abs(labelling.kappa_of(["a"] * 25 + ["b"] * 25, (["a"] * 20 + ["b"] * 5) + (["a"] * 10 + ["b"] * 15)) - .4) < 1e-9


@pytest.mark.parametrize("case", CASES, ids=lambda p: p.name)
def test_every_claim_traces_to_the_case_folder(case, tmp_path):
    f = tmp_path / case.name; shutil.copytree(case, f); report.build(f)
    t = list(csv.DictReader((f / "analysis/trace.csv").open())); assert len(t) > 15
    for r in t:
        assert (f / r["file"]).is_file() and blind.sha(f / r["file"]) == r["sha256"]
        if r["field"] and r["file"].endswith(".json"):
            v = json.loads((f / r["file"]).read_text())
            for k in r["field"].split("."):
                v = v[int(k)] if isinstance(v, list) else v[k]
            if re.fullmatch(r"\d+ %", r["claim"]):
                assert r["claim"] == report.pct(v[1])
    text = subprocess.run(["pdftotext", "-layout", str(f / "report.pdf"), "-"], capture_output=True, text=True).stdout
    for s in ("Summary", "What was not tested", "Not measured:", "Limitations", "Demonstration"):
        assert s in text
    said = json.loads((f / "case.json").read_text()).get("measurements", {})
    miss = text.split("Not measured:")[1].split("Nothing was filled in")[0]
    assert ("DSC curve" in miss) == ("dsc" not in said) and ("Raman spectrum" in miss) == ("raman" not in said)


def test_a_claim_without_a_file_fails(tmp_path):
    with pytest.raises(FileNotFoundError):
        report.Trace(tmp_path)("PC", "nothing.json")


def test_only_the_scorer_opens_the_answer_key():
    hits = [p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.suffix in (".py", ".sh", ".yaml") and "tests" not in p.parts and "answers.csv" in p.read_text()]
    assert hits == ["fa/blind.py"]
    s = (ROOT / "fa/blind.py").read_text(); body = {n: s.split(f"def {n}(")[1].split("\ndef ")[0] for n in ("freeze", "predict", "score", "check")}
    assert "read(KEY)" in body["score"] and "KEY" not in body["predict"] and "KEY" not in body["check"]


def row(status="ANSWER", answer="PE", first="PE", **k):
    return dict(dict(status=status, answer=answer if status == "ANSWER" else "", probability=.9, first_guess=first, measured="infrared", taught="PE|PP|PET", grade_hint="", mixture="", residue_percent="", mode=""), **k)


def test_blind_metrics():
    k = lambda m, **x: dict(dict(set="single", material=m, second_component="", second_weight_percent="", mode_seen=""), **x)
    key = dict(P01=k("HDPE"), P02=k("PP"), P03=k("PET"), P04=k("ABS"), P05=k("PP"), P06=k("PE"),
               P21=k("PP", set="mixture", second_component="PET", second_weight_percent="40"), P22=k("PP", set="mixture", second_component="PET", second_weight_percent="10"), P23=k("PP", set="mixture", second_component="CaCO3", second_weight_percent="30"))
    pred = dict(P01=row(), P02=row(answer="PE"), P03=row("ABSTAIN", first="PET"), P04=row("ABSTAIN", first="PS"), P05=row("CONFLICT", first="PE"), P06=row("NOT MEASURED"), P21=row(answer="PP"), P22=row(answer="PP"), P23=row(answer="PP", residue_percent="28"))
    r = blind.tally(pred, key, {("PP", "PET"): 30.})
    assert (r["measured"], r["answered"], r["right"], r["abstained"]) == (5, 2, 1, 3) and r["not_measured"] == ["P06"]
    assert r["accuracy_on_answered"] == .5 and r["abstain_rate"] == .6 and r["justified"] == ["P04", "P05"] and r["unjustified"] == ["P03"]
    assert [m["part"] for m in r["misses"]] == ["P02"]
    assert [m["verdict"] for m in r["mixtures"]] == ["limit too optimistic", "limit supported", "no limit in the table, not scored"] and r["mixtures"][2]["reported_by"] == "TGA"


def test_blind_order_is_enforced(tmp_path):
    for f in blind.WATCHED:
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True); (tmp_path / f).write_text("a,b\n1,2\n")
    with pytest.raises(SystemExit, match="not frozen"):
        blind.score(tmp_path)
    blind.freeze(tmp_path); blind.check(tmp_path)
    with pytest.raises(SystemExit, match="no predictions"):
        blind.score(tmp_path)
    (tmp_path / "fa/rules.csv").write_text("changed")
    with pytest.raises(SystemExit, match="changed since"):
        blind.predict(tmp_path)


def test_guard(tmp_path):
    with pytest.raises(SystemExit):
        guard.refuse_blind(ROOT / "blind/parts")
    for d in ("blind/parts/P01", "data/fracture/crops"):
        (tmp_path / d).mkdir(parents=True)
    (tmp_path / "blind/parts/P01/a.jpg").write_bytes(b"x"); assert guard.main(tmp_path) == 0
    (tmp_path / "data/fracture/crops/other.jpg").write_bytes(b"x"); assert guard.main(tmp_path) == 1


def test_the_summary_tells_the_truth_about_the_blind_test():
    s = (ROOT / "reports/summary.md").read_text(); first = s.split("\n\n")[1]
    assert "blind test" in first.lower() and (blind.status() != "PENDING" or "not been run" in first)


def test_the_limits_file_and_the_summary_come_from_the_identification_card():
    from fa import ident_facts
    card = {}
    for block in (ROOT / "reports/ident_card.md").read_text().split("One spectrum, components not known:")[1:3]:
        t = [[x.strip(" *") for x in l.strip().strip("|").split("|")] for l in block.strip().split("\n\n")[0].splitlines()]
        card |= {(r[0], c): r[i] for r in t[2:] for i, c in enumerate(t[0][1:], 1) if r[i]}
    f = {(r["major"], r["minor"]): "> 50" if not r["limit_percent"] else f"{float(r['limit_percent']):.0f}" for r in csv.DictReader((ROOT / "blind/lod_matrix.csv").open())}
    assert f == card
    s = (ROOT / "reports/summary.md").read_text()
    assert ident_facts.corpus() in s and all(v in s for r in ident_facts.held_out() for v in r)
