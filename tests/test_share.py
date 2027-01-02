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
    out = subprocess.run(["node", "-e", f"require({json.dumps(str(WEB / 'engine.js'))}); const E = globalThis.Engine; const says = f => {{ try {{ f(); return ''; }} catch (e) {{ return e.message; }} }}; Promise.resolve((() => {{ {code} }})()).then(v => console.log(JSON.stringify(v)));"], capture_output=True, text=True)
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
    assert list(pages) == ["infrared", "raman", "xrd", "dsc", "tga", "mass", "nmr", "composition", "form"]
    for c in ("infrared", "raman", "dsc", "tga"):
        m = json.loads((WEB / f"data/{c}.json").read_text())
        assert {r["id"] for r in pages[c] if r["use"] == "Model"} == {s["id"] for s in m["sources"]} | set(m.get("untaught", {}).get("sources", []))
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


def test_the_page_ranks_alloy_grades_as_the_tool_does():
    import random
    from ident.assay import BLIND
    from ident.grade import rank, table
    T = table("public"); rng = random.Random(1); Q = []; kinds = ["handheld XRF", "spark emission", "unknown", "EDS"]
    for i, t in enumerate(list(T.values())[::4]):
        c = {e: round(rng.uniform(lo, hi), 3) for e, (lo, hi) in t["limits"].items()}
        c |= {t["balance"]: round(max(100 - sum(c.values()), 0), 3)} if t["balance"] else {}
        Q.append([{e: v for e, v in c.items() if kinds[i % 4] == "unknown" or e not in BLIND[kinds[i % 4]]}, kinds[i % 4], i % 3 > 0])
    J = _node(f"const A = new E.Alloys(require({json.dumps(str(WEB / 'data/alloys.json'))})); return {json.dumps(Q)}.map(q => {{ const v = A.rank(...q); return [v.answer, v.total, v.grades.slice(0, 1).map(g => g.name)]; }});")
    for (c, kind, whole), j in zip(Q, J):
        v = rank(c, kind, None if whole else set(c), more="public")
        assert j == [v["answer"], v["total"], [g["name"] for g in v["grades"][:1]]], (c, kind, whole)
    assert f"{len(T)} grades" in (WEB / "index.html").read_text()      # the number the page states


def test_carbon_typed_beside_an_xrf_table_counts_as_a_good_value():
    c = dict(Fe=97.4, Cr=1., Mn=.72, Mo=.2, Si=.25, C=.3)
    typed, own = _node(f"const A = new E.Alloys(require({json.dumps(str(WEB / 'data/alloys.json'))})), c = {json.dumps(c)}; return [['Fe', 'Cr', 'Mn', 'Mo', 'Si'], Object.keys(c)].map(l => {{ const v = A.rank(c, 'handheld XRF', false, l); return [v.grades.map(g => g.name), v.next && v.next.element]; }});")
    assert typed[0][0] == "4130" and "4150" not in typed[0] and typed[1] != "C" and len(typed[0]) < len(own[0])


def test_surface_dirt_in_an_eds_table_is_left_out():
    clean = dict(Fe=70.6, Cr=18.3, Ni=8.4, Mn=1.6, Si=.6); dirty = {e: v * .958 for e, v in clean.items()} | dict(C=3.1, O=1.1)
    a, b, c = _node(f"const A = new E.Alloys(require({json.dumps(str(WEB / 'data/alloys.json'))})); return {json.dumps([[dirty, list(dirty)], [clean, list(clean)], [clean | dict(C=.9), list(clean)]])}.map(([c, l]) => {{ const v = A.rank(c, 'EDS', false, l); return [v.grades.map(g => g.name), v.dirt]; }});")
    assert a[0] == b[0] and "304" in " ".join(a[0]) and a[1] == ["C", "O"] and c[1] == []          # carbon from another test stays


def test_the_page_holds_only_grades_that_may_be_published():
    from ident.grade import table
    m = json.loads((WEB / "data/alloys.json").read_text())
    assert {g["name"] for g in m["grades"]} == set(table("public")) and all(g["cited"] for g in m["grades"])


def test_the_page_reads_instrument_tables_as_the_tool_does(tmp_path):
    from ident import assay
    (tmp_path / "a.csv").write_text("Sample;Cr (ppm);Ni %;Fe %;Mn %\nx;2500;1,5;97;0,7\n"); (tmp_path / "b.txt").write_text("Element\tAt%\tWt%\tWt% Error\nAl K\t97\t95.1\t.3\nMg K\t2\t2.1\t.1\nCu K\t1\t2.8\t.2\n")
    for f in [tmp_path / "a.csv", tmp_path / "b.txt", *(Path(__file__).parents[1] / "data/examples").glob("*.csv")]:
        out = subprocess.run(["node", "-e", f"require({json.dumps(str(WEB / 'engine.js'))}); Engine.readAssay({json.dumps(f.read_text())}).then(t => console.log(JSON.stringify(t.samples)))"], capture_output=True, text=True, check=True).stdout
        for a, b in zip(assay.read(f), json.loads(out), strict=True):
            assert a["name"] == b["name"] and a["composition"].keys() == b["composition"].keys() and all(abs(a["composition"][e] - v) < 1e-9 for e, v in b["composition"].items())


def test_typed_amounts_are_read_in_the_usual_notations_or_refused():
    read = {"Ti-6Al-4V": dict(Ti=90, Al=6, V=4), "18Cr 8Ni": dict(Cr=18, Ni=8), "70Fe-30Ni": dict(Fe=70, Ni=30), "Fe70Ni30": dict(Fe=70, Ni=30), "Cr 18, Ni 8, Fe bal": dict(Cr=18, Ni=8, Fe=74), "Fe .5": dict(Fe=.5),
            "Fe ~70, Cr 18±0.5": dict(Fe=70, Cr=18), "C 300 ppm, Fe 99": dict(C=.03, Fe=99), "18 % Cr": dict(Cr=18), "Al2O3, Fe": dict(Al=None, O=None, Fe=None)}
    wrong = ["Fe -5", "Fe 60-70", "Fe 70.5.2", "Fe 70 Fe 10", "Fe " + "9" * 400]
    a, b = _node(f"return [{json.dumps(list(read))}.map(t => {{ const c = E.readComposition(t); return [c.amounts, c.unknown.length + c.wrong.length]; }}), {json.dumps(wrong)}.map(t => E.readComposition(t).wrong.length)];")
    for (t, c), (got, bad) in zip(read.items(), a):
        assert got == pytest.approx(c) if None not in c.values() else got == c, t
        assert not bad, t
    assert b == [1] * len(wrong)


def test_odd_instrument_files_are_read_or_refused_with_a_reason():
    same = ["S,Fe,Cr,Ni\nx,71%,18.2%,8.3%\n", "S;Fe;Cr;Ni\nx;71,0±0,2;18,2±0,1;8,3\n", "Element  Weight %  Atomic %\nFe  71.0  70\nCr  18.2  19\nNi  8.3  8\nTotal  100  100\n", "Element,Wt%\niron,71\nchromium,18.2\nnickel,8.3\n"]
    bad = {"S,Fe,Cr,Ni\nx,<LOD,0,0\n": "No element", "S,Fe,Cr,Ni\nx,.71,.18,.11\n": "fractions", "S,SiO2,Al2O3,MgO\nx,50,20,10\n": "oxides", "": "No table", "S,Fe,Cr,Ni\n": "No table", "S,Fe,Cr,Ni\nx,700,180,80\n": "960 %"}
    a, b, c = _node(f"const r = t => E.readAssay(t).then(v => v.samples[0].composition, e => e.message); return Promise.all([{json.dumps(same)}, {json.dumps(list(bad))}, ['S,Fe,C\\nx,99.5,.4\\n']].map(l => Promise.all(l.map(r))));")
    assert a == [dict(Fe=71, Cr=18.2, Ni=8.3)] * 4 and c == [dict(Fe=99.5, C=.4)]
    for (t, why), got in zip(bad.items(), b):
        assert why in got, (t, got)


def test_biological_names_are_current():
    from share.biological import build
    assert json.loads((WEB / "data/biological.json").read_text()) == build(WEB / "data")


def test_biological_choice_narrows_and_never_names():
    r = _node("""const a = (answer, ranked, onFile) => ({ answer, why: '', ranked: ranked.map(([name, p]) => ({ name, p })), onFile: onFile.map(name => ({ name })) }), t = { names: false, biological: ['silk', 'wood', 'chitin'] };
    const q = a('PET', [['PET', .9], ['silk', .08], ['wood', .001]], ['calcite', 'chitin']), one = E.biological({ infrared: q }, null, t), s = a('silk', [['silk', .99]], []), two = E.biological({ infrared: s }, null, t), u = a('silk', [['silk', .99]], []); E.biological({ infrared: u }, null, { ...t, names: true });
    return [one, q.answer, q.ranked.map(c => c.name), q.onFile.map(c => c.name), two, s.answer, u.answer, E.biological({}, null, t), E.biological({ raman: a(null, [], ['gypsum']) }, null, t).near];""")
    assert r == [["PET"], None, ["silk"], ["chitin"], [], None, "silk", [], "gypsum"]


def test_tga_names_cement_only_with_its_lime_step():
    r = _node("""const fs = require('fs'), D = '""" + str(WEB / "data") + """/', m = JSON.parse(fs.readFileSync(D + 'tga.json')), b = fs.readFileSync(D + 'tga.bin'), T = new E.Thermal(m, b.buffer.slice(b.byteOffset, b.byteOffset + b.length));
      const x = Array.from({ length: 771 }, (_, i) => 30 + i), ask = (...s) => { const a = T.identify(T.prepare(x, x.map(t => 100 * (1 - s.reduce((q, [d, c, w]) => q + d / (1 + Math.exp(-(t - c) / w)), 0))))); return [a.answer, a.flat, a.ranked[0].name]; };
      return [ask([.1, 100, 25], [.05, 250, 60], [.04, 445, 7], [.08, 690, 20]), ask([.1, 100, 25], [.09, 250, 60], [.08, 690, 20]), ask([.005, 120, 20]), ask([.98, 470, 8])];""")
    assert "cement" in r[0][0] and [q[0] for q in r[1:]] == [None] * 3 and [q[1] for q in r] == [False, False, True, False]


def test_scores_cover_every_laboratory():
    import pandas as pd
    s = json.loads((WEB.parent / "scores.json").read_text())
    for c in ("infrared", "raman", "dsc"):
        t, q = pd.read_csv(WEB.parent / f"all_laboratories_{c}.csv"), s[c]["everywhere"]
        assert q["laboratories"] == t.source.nunique() > s[c]["laboratories"] and abs(q["first"] - (t.place == 1).mean()) < 1e-3
        assert not set(t[t.part == "development"].source) & set(t[t.part == "held out"].source)


def test_mirror_image_forms_match_the_tool(tmp_path):
    from ident import chiral
    from share import chiral as page
    if not shutil.which("node"):
        pytest.skip("needs node")
    assert page.check(WEB / "data") == []
    d = json.loads((WEB / "data/chiral.json").read_text())
    assert len(d["rotations"]) == len(chiral.table()) and all(c["licence"] == "CC BY 4.0" and c["authors"] for c in d["curves"])


def test_the_page_reads_shifts_as_papers_print_them():
    js = "require('./share/web/nmr.js');const R=Shifts.read;console.log(JSON.stringify([R('13C NMR (101 MHz, CDCl3) δ 171.1, 60.4, 14.1 ppm'),R('1H NMR (400 MHz, DMSO-d6) δ 7.26 (d, J = 8.5 Hz, 2H), 1.30–1.25 (m, 3H), 9.98 (br s, 1H)'),R('7.26;1000\\n3.1;20\\n1.2;5'),R('7,26; 3,1; 1,2'),R('no numbers'),Shifts.split('1H NMR (CDCl3) δ 2.1 (s, 3H) 13C NMR (CDCl3) δ 170.2, 20.1')]))"
    a, b, c, d, e, f = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True, cwd=WEB.parents[1]).stdout)
    assert a["x"] == [171.1, 60.4, 14.1] and a["solvent"] == "CDCl3"
    assert [round(v, 3) for v in b["x"]] == [7.26, 1.275, 9.98] and b["m"] == ["d", "m", ""] and b["solvent"] == "DMSO"
    assert c["x"] == d["x"] == [7.26, 3.1, 1.2] and e["x"] == [] and "170.2" in f["c"] and "2.1" in f["h"] and "170" not in f["h"]


def test_the_page_names_a_molecule_by_its_shifts_and_credits_only_open_papers():
    m, pages = json.loads((WEB / "data/nmr.json").read_text()), json.loads((WEB / "data/sources.json").read_text())["nmr"]
    assert m["licence"] == "CC-BY-4.0" and [p["id"] for p in pages if p["use"] == "Model"] == ["nmrexp"]
    papers = [p for i in range(-(-m["papers"] // m["each"])) for p in json.loads((WEB / f"data/nmr/papers_{i}.json").read_text())]
    assert len(papers) == m["papers"] and all(p[0] for p in papers) and sum(p[0].startswith("10.") for p in papers) > .99 * len(papers)
    js = """const fs=require('fs');require('./share/web/nmr.js');const J=f=>JSON.parse(fs.readFileSync('share/web/data/'+f)),b=fs.readFileSync('share/web/data/nmr.bin'),L=new Shifts(J('nmr.json'),J('nmr_names.json'),b.buffer.slice(b.byteOffset,b.byteOffset+b.length));
const s=Shifts.split(fs.readFileSync('share/web/examples/painkiller_nmr.txt','utf8')),c=Shifts.read(s.c),h=Shifts.read(s.h),go=q=>L.identify({...q,solvent:s.solvent}).answer;console.log(JSON.stringify([go({c,h}),go({c}),go({c:{x:[11.1,55.5,99.9],m:[]}})]))"""
    assert json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True, cwd=WEB.parents[1]).stdout) == ["Ibuprofen", "Ibuprofen", None]


def test_the_suggestion_helps_most_where_it_is_made():
    s = json.loads((WEB.parent / "advice_scores.json").read_text())
    for k in ("infrared", "raman"):
        made, not_made = s[k], s[k + ", not suggested"]
        assert made["then"] - made["now"] > .3 > not_made["then"] - not_made["now"] and made["expected"] < made["then"]


def test_the_page_reads_elements_from_a_raw_eds_spectrum(tmp_path):
    from agents import eds
    from ident import eds_file
    import numpy as np
    x = np.arange(2048) * .01; y = 400 * np.exp(-x / 4)
    for el, w in (("Fe", .5), ("S", .5)):
        for e, i, _ in eds.lines(el, 20.):
            s = eds.fwhm(e) / 2.3548 / 1000; y += 2e6 * w * i / sum(v[1] for v in eds.lines(el, 20.)) * np.exp(-.5 * ((x - e) / s) ** 2) * .01 / s
    f = tmp_path / "a.msa"; f.write_text("#FORMAT : EMSA/MAS Spectral Data File\n#SIGNALTYPE : EDS\n#XUNITS : keV\n#DATATYPE : XY\n#BEAMKV : 20\n" + "".join(f"{a:.3f}, {b:.2f}\n" for a, b in zip(x, y)))
    js = "const fs=require('fs'),[,,w,f]=process.argv;require(w+'/eds.js');const t=fs.readFileSync(f,'utf8'),A=new Eds(JSON.parse(fs.readFileSync(w+'/data/eds.json')));console.log(JSON.stringify([Eds.is(t),Eds.is(t.replace(': EDS',': ELS')),Eds.looks('400 1\\n'.repeat(300)),A.identify(Eds.read(t))]))"
    is_eds, loss, other, got = json.loads(subprocess.run(["node", "-e", js.replace("[,,w,f]", "[,w,f]"), str(WEB), str(f)], capture_output=True, text=True, check=True).stdout)
    want = eds_file.identify(f)
    assert is_eds and not loss and not other and got["kv"] == 20 and not got["assumed"]
    assert got["sure"] == want["sure"] and {"Fe", "S"} <= set(got["sure"]) and sorted(got["maybe"]) == sorted(want["maybe"])


def test_the_page_reads_metals_and_their_special_phases_as_the_tool_does(tmp_path):
    import numpy as np
    from ident import alloy, special
    def draw(lines):
        x = np.arange(20, 110, .02); y = np.full(len(x), 20.)
        for t, h in lines:
            y += 1000 * h * (.5 * np.exp(-np.log(2) * ((x - t) / .12) ** 2) + .5 / (1 + ((x - t) / .12) ** 2))
        return x.tolist(), y.tolist()
    def cell(kind, a, c=np.nan):
        t = alloy.angle(alloy.spacing(kind, a, c), 1.5418, 0.); return [(u, h) for u, h in zip(t, alloy.LINES[kind][1]) if np.isfinite(u)]
    beta = cell("bcc", 3.285)
    ask = [(cell("fcc", 3.6), None), (cell("fcc", 4.05) + cell("hcp", 2.95, 4.685), ["Al", "Ti"]), (cell("tetra", 2.862, 2.862 * 1.05), ["Fe", "C"]), (cell("orth", 3.10, 4.90), ["Ti", "Nb"]), (beta + [(t, .06 * h) for d, h in special.OMEGA if np.isfinite(t := alloy.angle(np.array([d * 3.285]), 1.5418, 0.)[0]) and t > 20], ["Ti", "Nb"]), (beta, ["Ti", "Nb"])]
    Q = [dict(zip("xy", draw(l)), el=el) for l, el in ask]; (tmp_path / "q.json").write_text(json.dumps(Q))
    js = "const fs=require('fs'),[,w,f]=process.argv;require(w+'/metals.js');const M=new Metals(JSON.parse(fs.readFileSync(w+'/data/metals.json')));console.log(JSON.stringify([JSON.parse(fs.readFileSync(f)).map(q=>M.identify(q.x,q.y,1.54184,q.el&&new Set(q.el))),Metals.isMetal({Fe:null,C:null}),Metals.isMetal({Mg:null,O:null}),Metals.isMetal({Ti:null,C:null})]))"
    got, steel, oxide, carbide = json.loads(subprocess.run(["node", "-e", js, str(WEB), str(tmp_path / "q.json")], capture_output=True, text=True, check=True).stdout)
    assert steel and not oxide and not carbide
    for q, v in zip(Q, got):
        want = alloy.identify(q["x"], q["y"], 1.5418, q["el"])
        assert (v["answer"] or "ABSTAIN") == want["answer"] and [s["kind"] for s in v["special"]] == [s["kind"] for s in want["special"]]
        assert [p["structure"] for p in v["phases"]] == [p["structure"] for p in want["phases"]] and np.allclose([p["a"] for p in v["phases"]], [p["a"] for p in want["phases"]], atol=3e-4)
    assert [[s["kind"] for s in v["special"]] for v in got[2:]] == [["martensite"], ["martensite"], ["omega"], []]
