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
    for c in ("infrared", "raman", "dsc", "tga"):
        for s in json.loads((WEB / f"data/{c}.json").read_text())["sources"]:
            assert is_open(s["licence"]) and s["authors"] and s["title"] and s["url"].startswith("http"), s["id"]


def test_the_page_lists_what_the_model_holds_under_each_technique():
    pages = json.loads((WEB / "data/sources.json").read_text())
    assert list(pages) == ["infrared", "raman", "xrd", "dsc", "tga", "mass", "composition"]
    for c in ("infrared", "raman", "dsc", "tga"):
        assert {r["id"] for r in pages[c] if r["use"] == "Model"} == {s["id"] for s in json.loads((WEB / f"data/{c}.json").read_text())["sources"]}
    assert sum(r["n"] for r in pages["xrd"] if r["use"] == "Model") == json.loads((WEB / "data/xrd.json").read_text())["structures"]


def test_every_mass_spectrum_on_the_page_has_an_open_licence():
    m = json.loads((WEB / "data/mass.json").read_text())
    import struct
    opened = lambda l: l.replace(" ", "-") in ("CC-BY", "CC0") or is_open(l)
    for f in m["files"] + [m["ei"]]:
        b = (WEB / "data/mass" / f["file"]).read_bytes(); n = struct.unpack("<Q", b[:8])[0]; a = json.loads(b[8:8 + n])["arrays"]["credit"]
        used = set(struct.unpack(f"<{a['shape'][0]}H", b[8 + n + a["at"]:8 + n + a["at"] + 2 * a["shape"][0]]))
        people = m["ei"]["credits"] if f is m["ei"] else m["credits"]
        assert all(opened(people[k]["licence"]) and people[k]["source"] in m["collections"] for k in used), f["file"]
        assert not any(people[k]["group"] == "AGILENT" for k in used)     # the example's laboratory


def test_the_page_reads_mass_spectra_in_the_usual_formats():
    r = _node("""const pk = '50.1 10\\n77.04 100\\n105.03 40', f = t => { const p = E.readPeaks(t, 'a.txt'); return [p.x.length, p.precursor, p.negative, p.many, E.sniff(t, 'a.txt')]; };
      return { mgf: f('BEGIN IONS\\nPEPMASS=123.044 5000\\nCHARGE=1-\\n' + pk + '\\nEND IONS\\nBEGIN IONS\\nPEPMASS=9\\n1 1\\n2 2\\nEND IONS'), msp: f('Name: Benzoic acid\\nPrecursorMZ: 123.044\\nIon_mode: N\\nNum Peaks: 3\\n50.1 10; 77.04 100; 105.03 40;'),
        bank: f('ACCESSION: X\\nAC$MASS_SPECTROMETRY: ION_MODE NEGATIVE\\nMS$FOCUSED_ION: PRECURSOR_M/Z 123.044\\nPK$NUM_PEAK: 3\\nPK$PEAK: m/z int. rel.int.\\n  50.1 10 99\\n  77.04 100 999\\n  105.03 40 400\\n//'), plain: f(pk) };""")
    assert r["mgf"] == [3, 123.044, True, 2, "mass"] and r["msp"] == r["bank"] == [3, 123.044, True, 1, "mass"] and r["plain"] == [3, None, None, 1, "mass"]


def test_the_page_finds_the_columns_of_a_thermal_export():
    r = _node("""const n = [...Array(80).keys()], ta = 'Time\\tTemperature\\tHeat Flow\\tWeight\\nmin\\t°C\\tW/g\\t%\\n' + n.map(i => [i / 10, 30 + 8 * i, i / 100, 100 - i].join('\\t')).join('\\n'),
        ne = '#SAMPLE:;x\\n##Temp./°C;Time/min;DSC/(mW/mg);Mass/%\\n' + n.map(i => [30 + 8 * i, i / 10, i / 100, 100 - i].map(v => String(v).replace('.', ',')).join(';')).join('\\n'),
        kelvin = 'T (K),mass (%)\\n' + n.map(i => `${303.15 + 8 * i},${100 - i}`).join('\\n'), f = (t, k) => { const q = E.readThermal(t, k, 'a.txt'); return [q.x.length, +q.x[1].toFixed(3), q.y[3]]; };
      const up = n.map(i => 20 + 3 * i), x = [...up, ...up.slice().reverse(), ...up], q = E.ramp(x, x.map((_, i) => i));
      return [f(ta, 'dsc'), f(ta, 'tga'), f(ne, 'dsc'), f(ne, 'tga'), f(kelvin, 'tga'), [q.parts, q.y[0] >= 158, E.sniff(ta, 'a.txt'), E.sniff(kelvin, 'a.txt')], E.gradeOf('PE', 131), E.gradeOf('PA', 221)];""")
    assert r == [[80, 38, .03], [80, 38, 97], [80, 38, .03], [80, 38, 97], [80, 38, 97], [3, True, "dsc", "tga"], "HDPE", "nylon 6"]


def test_no_function_of_the_engine_replaces_another():
    import re
    names = re.findall(r"^(?:function|class) (\w+)", (WEB / "engine.js").read_text(), re.M)
    assert len(names) == len(set(names))


def test_the_page_reads_a_composition():
    r = _node("""const f = t => { const c = E.readComposition(t); return [c.amounts, c.unknown]; };
      return [f('Fe 70,5, cr 18.2; Mo <0.01'), f('Fe2O3'), f('CO'), f('CU 90, iron 2'), E.byWeight({ Al: 40, O: 60 }).Al,
        ['Fe2 O3', 'Si O2', 'Fe S2'].map(s => E.agrees(s, E.known({ Fe: null, Mn: 1 }, false))), E.agrees('Fe S2', E.known({ Fe: null }, true)), E.agrees('Fe S2', null)];""")
    assert r[0] == [dict(Fe=70.5, Cr=18.2, Mo=0), []] and r[1] == [dict(Fe=None, O=None), []] and r[2] == [dict(C=None, O=None), []] and r[3] == [dict(Cu=90), ["iron"]]
    assert abs(r[4] - 52.93) < .01 and r[5:] == [[True, False, True], False, True]


def test_the_page_finds_the_same_alloy_grades_as_the_tool():
    import random
    from ident.grade import table, verdict
    rng = random.Random(1); Q = []
    for t in table().values():
        c = {e: round(rng.uniform(lo, hi) * rng.uniform(.9, 1.1), 3) for e, (lo, hi) in t["limits"].items()}
        Q.append(c | {t["balance"]: round(max(100 - sum(c.values()), 0), 3)} if t["balance"] else c)
    J = _node(f"const A = new E.Alloys({(WEB / 'data/alloys.json').read_text()}); return {json.dumps(Q)}.map(c => {{ const v = A.verdict(c); return [v.answer, v.grades.map(g => [g.grade.name, g.misfit])]; }});")
    for c, (answer, grades) in zip(Q, J):
        v = verdict(c)
        assert answer == v["answer"] and {g for g, _ in grades} == {g for g, _ in v["grades"]}, c
    assert f"{len(table())} grades" in (WEB / "index.html").read_text()      # the number the page states
