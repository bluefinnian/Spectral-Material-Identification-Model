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


def test_the_page_carries_no_data():
    assert sorted(p.name for p in WEB.iterdir() if p.is_file()) == ["app.js", "engine.js", "index.html", "style.css"]
