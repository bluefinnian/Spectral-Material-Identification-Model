import json, shutil, subprocess
from pathlib import Path

import pytest

from share.licences import is_open, reason

WEB = Path(__file__).parents[1] / "share/web"


def test_only_licences_that_ask_for_credit_alone_are_open():
    assert all(map(is_open, ["CC0-1.0", "CC-BY-4.0", "cc-by-3.0", "ODC-By-1.0", "Apache-2.0"]))
    assert not any(map(is_open, ["CC-BY-NC-4.0", "CC-BY-SA-4.0", "CC-BY-ND-4.0", "CC-BY-NC-ND-4.0", "ODbL-1.0", "", None, float("nan"), "OTHER-OPEN"]))
    assert reason("CC-BY-NC-ND-4.0") == "non-commercial, no derivatives"


def test_every_source_marked_open_has_an_open_licence():
    import pandas as pd
    s = pd.read_csv(WEB.parent / "sources.csv")
    column = next(c for c in s.columns if "licence" in c)
    kept = s[s.reason == "open"]
    assert len(kept) > 500 and kept[column].map(lambda v: all(map(is_open, str(v).split("; ")))).all()


def _node(code):
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    out = subprocess.run(["node", "-e", f"require({json.dumps(str(WEB / 'engine.js'))}); const E = globalThis.Engine; const says = f => {{ try {{ f(); return ''; }} catch (e) {{ return e.message; }} }}; console.log(JSON.stringify((() => {{ {code} }})()));"], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_the_page_reads_text_and_decimal_commas_and_refuses_the_rest():
    r = _node("""const rows = f => Array.from({ length: 40 }, (_, i) => f(400 + i * 10, i / 100)).join('\\n');
      const a = E.readText('cm-1,A\\n' + rows((x, y) => `${x},${y}`), 'a.csv'), b = E.readText(rows((x, y) => `${x};${String(y).replace('.', ',')}`), 'b.csv');
      return { a: [a.x.length, a.x[1], a.y[3]], b: [b.x.length, b.x[1], b.y[3]], cif: says(() => E.readText('data_x', 'a.cif')), words: says(() => E.readText('hello', 'a.txt')) };""")
    assert r["a"] == r["b"] == [40, 410, .03]
    assert "single-crystal" in r["cif"] and "at least 25" in r["words"]


def test_the_page_tells_the_techniques_apart():
    r = _node("""const g = (lo, hi, name) => { const x = Array.from({ length: 200 }, (_, i) => lo + (hi - lo) * i / 199); return E.guess(x, '', name); };
      return [g(5, 90, 'a.xy'), g(400, 4000, 'film.csv'), g(100, 1800, 'b_raman.txt')];""")
    assert r == ["xrd", "infrared", "raman"]


def test_every_spectrum_on_the_page_comes_from_an_open_credited_source():
    for c in ("infrared", "raman"):
        for s in json.loads((WEB / f"data/{c}.json").read_text())["sources"]:
            assert is_open(s["licence"]) and s["authors"] and s["title"] and s["url"].startswith("http"), s["id"]


def test_the_page_lists_what_the_model_holds_under_each_technique():
    pages = json.loads((WEB / "data/sources.json").read_text())
    assert list(pages) == ["infrared", "raman", "xrd"]
    for c in ("infrared", "raman"):
        assert {r["id"] for r in pages[c] if r["use"] == "Model"} == {s["id"] for s in json.loads((WEB / f"data/{c}.json").read_text())["sources"]}
    assert sum(r["n"] for r in pages["xrd"] if r["use"] == "Model") == json.loads((WEB / "data/xrd.json").read_text())["structures"]
