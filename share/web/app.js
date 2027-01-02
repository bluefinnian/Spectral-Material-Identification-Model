{
const $ = id => document.getElementById(id), E = Engine;
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const LABEL = { infrared: 'Infrared', raman: 'Raman', xrd: 'Powder XRD', dsc: 'DSC', tga: 'TGA', mass: 'Mass spectrum' }, KINDS = Object.keys(LABEL), LISTS = [...KINDS, 'nmr', 'composition', 'form'], SPECTRA = ['infrared', 'raman'], HEAT = ['dsc', 'tga'];
const FULL = { EVA: 'EVA (ethylene-vinyl acetate)', PA: 'Nylon (PA)', PAN: 'Polyacrylonitrile (PAN)', PC: 'Polycarbonate (PC)', PE: 'Polyethylene (PE)', PET: 'Polyester (PET)', PMMA: 'Acrylic (PMMA)', POM: 'Acetal (POM)', PP: 'Polypropylene (PP)', PS: 'Polystyrene (PS)', PU: 'Polyurethane (PU)', PVA: 'Polyvinyl alcohol (PVA)' };
const TITLE = { ...LABEL, nmr: 'NMR', composition: 'Composition', form: 'L or D' };
const nice = n => FULL[n] || String(n)[0].toUpperCase() + String(n).slice(1);
const tokens = f => String(f).split(' ').sort().join(' ');
const pc = p => p > .99 ? '>99 %' : p < .01 ? '<1 %' : Math.round(100 * p) + ' %', whole = p => Math.round(100 * p) + ' %', num = v => v.toLocaleString('en');
const EXAMPLES = [
  { say: 'Printed part', files: [['examples/printed_part_infrared.txt', 'infrared'], ['examples/printed_part_raman.txt', 'raman']] },
  { say: 'Lithium salt', files: [['examples/lithium_salt_raman.txt', 'raman'], ['examples/lithium_salt_xrd.txt', 'xrd']] },
  { say: 'Sulfate mineral', files: [['examples/sulfate_mineral_raman.txt', 'raman']] },
  { say: 'Polyester fabric', files: [['examples/polyester_fabric_dsc.txt', 'dsc']] },
  { say: 'PVC filament', files: [['examples/pvc_filament_tga.txt', 'tga']] },
  { say: 'Fungicide', files: [['examples/fungicide_msms.txt', 'mass']] },
  { say: 'Painkiller', files: [['examples/painkiller_nmr.txt', 'nmr']] },
  { say: 'Amino acid', files: [['examples/amino_acid_cd.csv', 'form']], molecule: 'methionine' },
  { say: 'Stainless steel', files: [['examples/stainless_steel_xrf.csv', 'composition']] }];
const INSTRUMENTS = [['unknown', 'Any instrument'], ['handheld XRF', 'Handheld XRF'], ['laboratory XRF', 'Laboratory XRF'], ['LIBS', 'LIBS'], ['spark emission', 'Spark emission'], ['ICP', 'ICP'], ['EDS', 'EDS']];
const FAMILY = { Al: 'aluminium', copper: 'copper alloy', steel: 'steel', nickel: 'nickel alloy', stainless: 'stainless steel', 'tool steel': 'tool steel', 'ductile iron': 'ductile iron', magnesium: 'magnesium', titanium: 'titanium', zinc: 'zinc alloy', cobalt: 'cobalt alloy', 'grey iron': 'grey iron' };
let form = null, nmr = null, items = [], shown = null, picked = null, example = null, made = null, out = null, want = null, living = false, metal = false;      // metal: the person says that the sample is a metal; living: the person says that the sample is biological
const loaded = {}, meta = {};

// ------------------------------------------------ data
async function bytes(url, total, tell) {
  const r = await fetch(url); if (!r.ok) throw Error(`The library file ${url} did not load.`);
  const parts = []; let n = 0; const q = r.body.getReader();
  for (;;) { const { done, value } = await q.read(); if (done) break; parts.push(value); n += value.length; tell(n / total, n); }
  const b = new Uint8Array(n); let at = 0; for (const p of parts) { b.set(p, at); at += p.length; } return b.buffer;
}
const describe = k => meta[k] ||= fetch(`data/${k}.json`).then(r => { if (!r.ok) throw Error(`The library file for ${LABEL[k] || 'alloy grades'} did not load.`); return r.json(); });
function library(k) {
  return loaded[k] ||= (async () => {
    const m = await describe(k); if (k === 'mass') { meta.mass_ready = m; meta.massMolecules = m.ei.molecules; } const tell = size => (p, n) => { const i = $('prog'); if (i) { i.style.setProperty('--w', 100 * p + '%'); $('got').textContent = `Loading ${LABEL[k]} library: ${(n / 1e6).toFixed(1)} of ${(size / 1e6).toFixed(1)} MB`; } };
    if (k === 'mass') { const size = Object.fromEntries([...m.files, m.ei].map(f => [f.file, f.bytes])); return new E.Mass(m, f => bytes(`data/mass/${f}`, size[f], tell(size[f]))); }
    const b = await bytes(`data/${m.pack.file}`, m.pack.bytes, tell(m.pack.bytes));
    await new Promise(r => setTimeout(r));
    return k === 'xrd' ? new E.Diffraction(m, b) : HEAT.includes(k) ? new E.Thermal(m, b) : new E.Channel(m, b);
  })().catch(e => { delete loaded[k]; delete meta[k]; throw e; });
}
const alloys = () => loaded.alloys ||= describe('alloys').then(m => { meta.grades = m.grades.length; return meta.alloyTable = new E.Alloys(m); }).catch(e => { delete loaded.alloys; delete meta.alloys; throw e; });
const mirror = () => loaded.form ||= fetch('data/chiral.json').then(r => { if (!r.ok) throw Error('The library file for mirror-image forms did not load.'); return r.json(); }).then(m => (meta.form = new Chiral(m))).catch(e => { delete loaded.form; throw e; });
/** The shift library: numbers, names, and later the papers of the spectra that are shown. */
const shifts = () => loaded.nmr ||= (async () => {
  const get = f => fetch(f).then(r => { if (!r.ok) throw Error('The library file for NMR did not load.'); return r.json(); }), [m, names] = await Promise.all([get('data/nmr.json'), get('data/nmr_names.json')]);
  const b = await bytes('data/nmr.bin', m.pack.bytes, (p, n) => { const i = $('prog'); if (i) { i.style.setProperty('--w', 100 * p + '%'); $('got').textContent = `Loading NMR library: ${(n / 1e6).toFixed(1)} of ${(m.pack.bytes / 1e6).toFixed(1)} MB`; } });
  await new Promise(r => setTimeout(r)); return meta.nmr = new Shifts(m, names, b);
})().catch(e => { delete loaded.nmr; throw e; });
const papers = {}, paper = async i => { const each = meta.nmr.m.each, k = Math.floor(i / each), t = await (papers[k] ||= fetch(`data/nmr/papers_${k}.json`).then(r => r.json()).catch(e => { delete papers[k]; throw e; })); const [id] = t[i % each], doi = id.startsWith('10.'); return { title: doi ? `doi.org/${id}` : `NMRexp, file ${id}`, url: doi ? `https://doi.org/${id}` : 'https://zenodo.org/records/17296666', authors: t[i % each][1], licence: meta.nmr.m.licence }; };
/** The elements of a raw EDS spectrum go into the box without amounts: the weights are estimates that were never tested on alloys. */
const finder = () => loaded.eds ||= fetch('data/eds.json').then(r => { if (!r.ok) throw Error('The table of X-ray lines did not load.'); return r.json(); }).then(t => new Eds(t)).catch(e => { delete loaded.eds; throw e; });
async function spectrum(text, name) { const q = Eds.read(text), A = await finder(); made = { ...blank(), file: name, instrument: 'EDS', raw: q }; beam(A, q.kv); shown = 'composition'; picked = null; }
function beam(A, kv) { const e = made.eds = A.identify(made.raw, kv); made.text = e.sure.join(', '); made.allowed = [...e.maybe, ...e.unseen, ...e.light]; made.whole = made.auto = false; e.marks = [...e.sure, ...e.maybe].map((el, i) => [el, A.main(el, e.kv), i < e.sure.length]).filter(v => v[1]); }
const smith = () => loaded.metals ||= fetch('data/metals.json').then(r => { if (!r.ok) throw Error('The table of metal cells did not load.'); return r.json(); }).then(t => (meta.metals = new Metals(t))).catch(e => { delete loaded.metals; throw e; });
const fused = () => loaded.together ||= fetch('data/together.json').then(r => r.json());
const adviser = () => loaded.advice ||= Promise.all([fetch('data/advice.json').then(r => r.json()), fused()]).then(([m, f]) => new E.Advice(m, f)).catch(e => { delete loaded.advice; throw e; });

// ------------------------------------------------ files in
function add(text, name, technique) {
  let k = technique || E.sniff(text, name);
  const t = k === 'mass' ? E.readPeaks(text, name) : E.thin(HEAT.includes(k) ? E.readThermal(text, k, name) : E.readText(text, name)); k ||= E.guess(t.x, t.header, name);
  items = items.filter(i => i.k !== k); items.push({ name, text, k, x: t.x, y: t.y, kind: 'auto', wave: 1.54184, exo: 'auto', ei: !!t.ei && !t.precursor, precursor: t.precursor || null, negative: !!t.negative, rough: !!t.rough, many: t.many || 1 }); shown = k; picked = null;
}
/** Counts what makes unfinished loading pointless: an example gives way to anything newer, dropped files only to an example or Clear all. */
let load = 0, reset = 0, loading = false;
const decode = b => { try { return new TextDecoder('utf-8', { fatal: true }).decode(b); } catch { const t = new TextDecoder().decode(b), w = new TextDecoder('windows-1252').decode(b); return /[\x00-\x08\x0e-\x1f]/.test(w.slice(0, 4000)) ? t : w; } };
async function take(files, k) {
  const was = { items, example, made, shown, form, nmr }, bad = [], half = loading, from = reset; load++; loading = false;
  if (example !== null) { items = []; example = null; made = blank(); form = bare(); nmr = clean(); }
  for (const f of files) try {
    const b = new Uint8Array(await f.arrayBuffer()), le = b[0] === 255 && b[1] === 254, be = b[0] === 254 && b[1] === 255;
    if (from !== reset) return;
    const book = E.workbook(b), t = book ? '' : le || be ? new TextDecoder(le ? 'utf-16le' : 'utf-16be').decode(b) : decode(b), to = files.length === 1 ? k : null;
    if ((book && to && to !== 'composition') || (b[0] === 208 && b[1] === 207)) throw Error(book ? 'Excel files are read only as compositions. Save the curve as CSV.' : 'This is an old Excel file. Save it as .xlsx or CSV.');
    if (to === 'form' || (!to && /\bmdeg\b|circular dichroism/i.test(t.slice(0, 4000)))) signal(t, f.name); else if (to === 'nmr' || (!to && /\b(?:13C|1H)(?:\s*\{1H\})?\s*-?\s*NMR\b|¹³C|¹H NMR/i.test(t.slice(0, 4000)))) resonances(t, f.name); else if (!book && (Eds.is(t) || (to === 'composition' && !E.assayed(t) && Eds.looks(t)))) await spectrum(t, f.name); else if (to === 'composition' || book || (!to && E.assayed(t))) await table(t, book ? b : null, f.name); else add(t, f.name, to);
  } catch (e) { bad.push(`${f.name}: ${e.message}`); }
  if (from !== reset) return;
  if (files.length === bad.length) { ({ items, example, made, shown, form, nmr } = was); if (half) await show(example); } else await run();
  if (bad.length) fail(bad.join(' '));
}
async function show(i) {
  const me = ++load; reset++; turn++; loading = true; items = []; example = i; made = blank(); form = { ...bare(), molecule: EXAMPLES[i].molecule || '' }; nmr = clean(); living = metal = false;
  const got = await Promise.all(EXAMPLES[i].files.map(([f]) => fetch(f).then(r => { if (!r.ok) throw Error('The example did not load.'); return r.text(); }))); if (me !== load) return; loading = false;
  for (const [n, [f, k]] of EXAMPLES[i].files.entries()) if (k === 'form') signal(got[n], f.split('/').pop()); else if (k === 'nmr') resonances(got[n], f.split('/').pop()); else if (k === 'composition') await table(got[n], null, f.split('/').pop()); else add(got[n], f.split('/').pop(), k);
  if (me !== load) return; shown = items[0]?.k || first(); await run();
}
const blank = () => ({ text: '', unit: 'wt', whole: false, auto: false, instrument: 'unknown', none: [], file: '', samples: null, pick: 0 });
/** The mirror-image box: the molecule, and what was measured with polarised light or on a chiral column. */
const bare = () => ({ molecule: '', by: 'rotation', value: '', angle: false, c: '', path: '1', solvent: '', reference: '', peaks: '', standards: '', cd: null, vcd: null });
const real = s => { const t = String(s).trim().replace(/−/g, '-').replace(',', '.'); return /^[-+]?(\d+\.?\d*|\.\d+)°?$/.test(t) ? parseFloat(t) : null; };
const clean = () => ({ c: '', h: '', solvent: '', view: 'c' }), listed = () => !!(nmr.c.trim() || nmr.h.trim()), first = () => listed() ? 'nmr' : made.text.trim() || made.eds ? 'composition' : 'form';
/** Shifts of one or both nuclei, from a file or a pasted line. */
function resonances(text, name) {
  if (/^PK\x03\x04|^%PDF|^\x89PNG/.test(text) || (text.slice(0, 4000).match(/[\x00-\x08\x0e-\x1f\ufffd]/g) || []).length > 20) throw Error('This is not a text file. Export the peak list as text or CSV.');
  const t = Shifts.split(text), n = k => t[k] ? Shifts.read(t[k]).x.length : 0; if (!t.c && !t.h) throw Error('No shifts were found. Use one shift per line, in ppm.');
  if (Math.max(n('c'), n('h')) > 200) throw Error('This looks like a whole spectrum. Export the list of peaks.');
  for (const k of ['c', 'h']) if (t[k]) { nmr[k] = t[k].replace(/\n/g, ', '); nmr.view = k; } if (t.solvent) nmr.solvent = t.solvent; if (t.c) nmr.view = 'c'; shown = 'nmr'; picked = null;
}
const handed = () => !!(form.value.trim() || form.cd || form.vcd || form.peaks.trim()), any = () => items.length || made.text.trim() || made.eds || handed() || listed();
function signal(text, name) {
  if (/^PK\x03\x04|^%PDF|^\x89PNG/.test(text) || (text.slice(0, 4000).match(/[\x00-\x08\x0e-\x1f\ufffd]/g) || []).length > 20) throw Error('This is not a text file. Save the curve as .txt or .csv.');
  const c = Chiral.readCurve(text), k = c.x[c.x.length - 1] > 900 ? 'vcd' : 'cd'; form[k] = { name, ...c }; form.by = k; shown = 'form'; picked = null;
}
/** Every mirror-image measurement that was filled in, read one by one. */
function forms(A) {
  const q = form, m = q.molecule.trim(), all = [], put = (k, title, f) => { let v; try { v = f(); } catch (e) { v = { answer: null, reason: e.message.replace(/\.$/, '') }; } all.push({ k, title, ...v }); };
  if (q.value.trim()) put('rotation', 'Optical rotation', () => { const n = real(q.value); if (n === null) throw Error('The rotation is not a number'); if (!m) throw Error('Enter the molecule. Many substances share one rotation'); return A.rotation(m, { [q.angle ? 'angle' : 'value']: n, c: real(q.c), path: real(q.path), solvent: q.solvent, reference: real(q.reference) }); });
  for (const [k, t] of [['cd', 'Circular dichroism'], ['vcd', 'Vibrational circular dichroism']]) if (q[k]) put(k, t, () => A.curve(k, q[k].x, q[k].y, m || null));
  if (q.peaks.trim()) put('column', 'Chiral column', () => A.column(q.peaks, q.standards, m || null));
  return { all, ...A.agree(all) };
}
/** A sample of a result table, put into the box. What the instrument looked for and did not find is kept beside it. */
function sample(n) { const q = made.samples[n], a = Object.entries(q.composition).sort((x, y) => y[1] - x[1]); Object.assign(made, { pick: n, unit: 'wt', whole: false, auto: false, text: a.filter(v => v[1] > 0).map(([e, v]) => `${e} ${+v.toPrecision(4)}`).join(', '), none: a.filter(v => !(v[1] > 0)).map(v => v[0]) }); }
async function table(text, book, name) { const t = await E.readAssay(text, book); made = { ...blank(), file: name, samples: t.samples, instrument: t.instrument }; sample(0); shown = 'composition'; picked = null; }
function fail(m) { $('error').textContent = m; $('error').hidden = !m; }
function empty() { turn++; load++; reset++; loading = false; out = picked = example = shown = null; items = []; made = blank(); form = bare(); nmr = clean(); fail(''); draw(); $('answer').innerHTML = '<p class="state">Ready</p><h2>Add a measurement</h2>'; }

// ------------------------------------------------ the answer
let turn = 0; made = blank(); form = bare(); nmr = clean();
async function run() {
  const mine = turn + 1;
  try { await work(); } catch (e) { console.warn(e); if (mine !== turn) return; out = picked = null; draw(); $('answer').innerHTML = '<p class="state">Not read</p><h2>No result</h2>'; fail('This could not be compared.'); }
}
async function work() {
  const me = ++turn; fail(''); draw();
  $('answer').innerHTML = '<p class="state" id="got">Comparing</p><i class="m" id="prog"></i>';
  if (made.text.trim()) try { await alloys(); if (me !== turn) return; } catch (e) { if (me !== turn) return; out = picked = null; draw(); $('answer').innerHTML = '<p class="state">Not read</p><h2>No result</h2>'; fail(e.message); return; }
  const r = {}, c = contents(), o = { elements: c.known };
  if (c.error) fail(c.error);
  for (const i of items) try {
    const L = await library(i.k); if (me !== turn) return;
    if (i.k === 'mass') { i.q = L.prepare(i.x, i.y); r.mass = await L.identify(i.q, i); if (me !== turn) return; } else if (HEAT.includes(i.k)) { i.q = L.prepare(i.x, i.y, i); r[i.k] = L.identify(i.q); } else if (i.k === 'xrd') {
      i.q = E.observed(i.x, i.y, i.wave); const given = Object.keys(c.amounts).filter(e => c.amounts[e] !== 0), alloyed = given.length && Metals.isMetal(c.amounts);
      if (metal || (alloyed && made.whole)) { const M = await smith(); if (me !== turn) return; try { r.metal = M.identify(i.x, i.y, i.wave, given.length ? new Set([...given, ...(made.eds ? made.eds.maybe : [])]) : null, c.numbers && !c.error ? c.amounts : null); } catch (e) { fail(`Powder XRD: ${e.message}`); } }
      if (!r.metal?.answer && !r.metal?.special.length) { r.xrd = L.identify(i.q, o); r.xrd.alloyed = alloyed && !r.metal; }
    } else { i.q = L.prepare(i.x, i.y, i.kind); r[i.k] = L.identify(i.q, o); }
    i.lib = L;
  } catch (e) { i.q = null; fail(`${LABEL[i.k]}: ${e.message}`); }
  if (me !== turn) return;
  if (c.numbers && !c.error) try { r.composition = (await alloys()).rank(c.amounts, made.instrument, made.whole, c.listed); if (me !== turn) return; } catch (e) { fail(e.message); }
  if (handed()) try { const A = await mirror(); if (me !== turn) return; r.form = forms(A); } catch (e) { if (me !== turn) return; fail(e.message); }
  if (listed()) try {
    const L = await shifts(); if (me !== turn) return; const c = Shifts.read(nmr.c), h = Shifts.read(nmr.h), far = [[nmr.c, c, 'carbon', -60, 400], [nmr.h, h, 'proton', -40, 40]];
    for (const [t, q, n, lo, hi] of far) if (t.trim()) { if (!q.x.length) throw Error(`No ${n} shifts were found`); const o = q.x.find(v => v < lo || v > hi); if (o !== undefined) throw Error(`${o} ppm is not a ${n} shift`); if (q.x.length > 200) throw Error(`More than 200 ${n} shifts`); }
    const v = L.identify({ c, h, solvent: nmr.solvent }); if (!v.by) throw Error(v.why); r.nmr = v;
  } catch (e) { if (me !== turn) return; fail(`NMR: ${e.message.replace(/\.$/, '')}.`); }
  if (!items.length && !r.composition && !r.nmr && r.form) { shown = 'form'; out = alone(r); picked = null; draw(); panel(); return; }
  if (!items.length && !r.composition && !r.nmr && made.eds) {
    const e = made.eds, given = Object.keys(c.amounts).filter(q => c.amounts[q] !== 0); shown = 'composition';
    out = { r, lists: [], rows: [], state: given.length ? 'Elements' : 'No element is sure', head: given.join(', ') || 'Nothing stands out', why: [e.maybe.length && `Perhaps ${e.maybe.join(', ')}.`, given.length && 'Check a surprising one by eye.', !given.length ? 'Check the beam voltage.' : e.unseen.length ? `${e.unseen.join(', ')} can't be judged at ${e.kv} kV. Measure at 15 to 20 kV to see them.` : 'Next: powder XRD on the same sample.'].filter(Boolean).join(' '), next: '' }; picked = null; draw(); panel(); return;
  }
  if (!items.length && !r.composition && !r.nmr) { out = picked = null; draw(); $('answer').innerHTML = '<p class="state">Ready</p><h2>Add a measurement or amounts</h2>'; return; }
  if (!items.some(i => i.k === shown) && !(shown === 'composition' && (r.composition || made.eds)) && !(shown === 'form' && r.form) && !(shown === 'nmr' && r.nmr)) shown = items[0]?.k || (r.nmr ? 'nmr' : 'composition');
  const a = r.infrared, b = r.raman; let f = null;
  if (a && b) { const t = await fused(), L = k => items.find(i => i.k === k).lib; if (me !== turn) return; f = E.together(a, b, L('infrared'), L('raman'), t); }
  const lone = a && b ? null : a || b;
  if (lone && !lone.answer && !lone.novel && !lone.nearer && !living) try {       // what the other spectrum is worth
    const A = await adviser(), p = A.spread(lone, items.find(i => i.k === lone.channel).lib.m.classes), to = lone === a ? 'raman' : 'infrared'; if (me !== turn) return; lone.advice = { now: Math.max(...p), then: A.chance(p, to), least: A.m.least };
  } catch { if (me !== turn) return; }
  let reads = null; if (living) { const t = await describe('biological'); if (me !== turn) return; reads = E.biological(r, f, t); }
  const sure = r.nmr?.answer ? r.nmr.ranked[0].block : r.mass?.answer ? blockOf(r.mass.ranked[0]) : ''; if (sure && !r.form) await mirror().catch(() => null); if (me !== turn) return;
  out = decide(r, f, c); if (sure && !r.form && out.state !== 'Conflict' && meta.form?.blocks.has(sure)) out.next = `${out.next ? out.next + ' ' : ''}Both mirror-image forms give this result. An optical rotation or a chiral column tells them apart.`; if (reads) natural(out, reads); picked = (shown === 'composition' && out.rows.find(q => q.kind === 'grade')) || (shown === 'nmr' && out.rows.find(q => q.kind === 'nmr')) || (shown === 'xrd' && r.metal && out.rows.find(q => q.kind === 'metal')) || out.rows[0] || null; draw(); panel();
}
/** The composition box, read: amounts in weight %, and what the other techniques may take from it. */
function contents() {
  const { amounts: a, unknown, wrong } = E.readComposition(made.text), A = meta.alloyTable?.m, none = made.text.trim() && !made.file && !Object.keys(a).length; for (const e of made.none) if (!(e in a)) a[e] = 0;
  const own = made.samples?.[made.pick].composition || {}, listed = made.samples && Object.keys(own).filter(e => +own[e].toPrecision(4) === a[e]);      // values still as the file gave them
  const v = Object.values(a).filter(q => q !== null), total = v.reduce((x, y) => x + y, 0);
  const error = unknown.length ? `Not an element: ${unknown.slice(0, 3).join(', ')}` : wrong.length ? wrong.slice(0, 3).join(', ') : none ? 'No element symbol was found' : E.fault(a), amounts = made.unit === 'at' ? E.byWeight(a) : a;
  return { amounts, listed, total, error, numbers: v.some(q => q > 0), known: E.known(amounts, made.whole, made.allowed || (made.instrument === 'unknown' ? [] : A?.blind[made.instrument])) };
}
const tidy = n => { const t = String(n).replace(/\s*\[IIN-based.*$/i, '').trim() || n; return /^[A-Z][A-Z -]{5,}$/.test(t) ? t[0] + t.slice(1).toLowerCase() : t; };
const cap = s => /^(?:[a-z]|tert|sec|cis|trans)-/.test(s) ? s : s[0].toUpperCase() + s.slice(1);
const blockOf = c => c ? c.S.molecules[c.S.p.molecule[c.row]][2] : '';
/** Mirror-image forms and nothing else. */
function alone(r) {
  const all = r.form.all, sure = all.filter(v => v.answer), one = sure[0] || all[0], d = { r, lists: [], rows: [], next: '' };
  if (r.form.conflict) return Object.assign(d, { state: 'Conflict', head: 'Measurements disagree', why: `One says ${r.form.conflict[0]}, another ${r.form.conflict[1]}.`, next: 'Repeat one of them before you trust either.' });
  const head = sure.length ? cap(one.answer) : one.racemate ? 'Racemate, or close to one' : 'The form stays open', why = all.length === 1 ? `${cap(one.reason)}.` : r.form.agreement ? 'The measurements agree.' : sure.length ? `By ${one.title.toLowerCase()}.` : '';
  return Object.assign(d, { state: sure.length ? 'Form read' : 'No form', head, why });
}
/** One block for each mirror-image measurement, below everything else. */
function shares(d) {
  const F = d.r.form; if (!F) return ''; const single = F.all.length === 1 && !d.rows.length && !F.conflict, say = t => `<p class="why">${esc(t)}</p>`, bar = (n, w, t) => `<div class="row"><span>${esc(cap(String(n)))}</span><i class="m" style="--w:${w}%"></i><span>${esc(t)}</span></div>`;
  return F.all.map(v => `<div class="cap"><h3>${v.title}</h3><span>${v.span || v.shares ? 'Share' : v.ranked ? 'Agreement' : ''}</span></div>` + (single ? '' : `<p><b>${esc(v.answer ? cap(v.answer) : 'No form')}</b></p>${say(cap(v.reason) + '.')}`)
    + (v.span ? bar(v.form, v.share, v.span[0] === v.span[1] ? `${v.share} %` : `${v.span[0]}–${v.span[1]} %`) : '') + (v.shares || []).map(([n, p]) => bar(n, p, `${p} %`)).join('') + (v.ranked || []).slice(0, 4).map(h => bar(h.name, 100 * h.cosine, h.cosine.toFixed(2))).join('')
    + [v.left?.length && `Not assigned: ${v.left.join(', ')}.`, v.same?.length && `Pure ${v.same.join(' or ')} would give this value too. Those are different molecules, not mirror images.`, v.excess && 'The curve gives the form in excess, not how much of it.', ...(v.warnings || []).map(w => w + '.')].filter(Boolean).map(say).join('')).join('');
}
/** The result of every measurement. Spectra and pattern decide as before; DSC, TGA and mass spectra are listed beside them and never averaged in. */
function decide(r, f, c) {
  const heat = HEAT.filter(k => r[k] && !r[k].flat).map(k => ({ title: `${LABEL[k]}, taught materials`, unit: 'Probability', rows: r[k].ranked.slice(0, 5).map(c => ({ kind: 'taught', name: c.name, w: c.p, say: pc(c.p), only: k })) }));
  const m = r.mass && { ...r.mass }, g0 = r.composition, grade = g0?.grades.length ? [{ title: g0.answer === 'fits' ? 'Alloy grades' : 'Nearest grades', unit: g0.answer === 'fits' ? 'Share' : 'Elements outside', rows: g0.grades.slice(0, 8).map(q => ({ kind: 'grade', name: q.name, formula: g0.answer === 'fits' ? [FAMILY[q.grade.family] || q.grade.family, ...q.also.slice(0, 2)].join(', ') : q.off.slice(0, 2).map(outside).join('; '), grade: q.grade, w: q.share || 0, say: q.share === undefined ? String(q.off.length) : pc(q.share), only: 'composition' })) }] : [];
  if (m && c.known) { const first = m.ranked[0]; m.ranked = m.ranked.map((q, j) => ({ ...q, j })).filter(q => E.agrees(q.formula, c.known, 'CO')); if (m.ranked[0]?.j !== 0 && first) { m.answer = null; m.barred = true; } }
  const N = r.nmr && { ...r.nmr }; if (N && c.known) { const was = N.ranked[0]; N.ranked = N.ranked.filter(q => E.agrees(q.formula, c.known, 'CO')); if (was && N.ranked[0] !== was) { N.answer = null; N.why = 'The closest molecule lacks one of the known elements'; } }
  const spins = N?.ranked.length ? [{ title: N.by.length > 1 ? 'Molecules by 13C and 1H' : `Molecules by ${N.by[0] === 'c' ? '13C' : '1H'} NMR`, unit: 'Score', rows: N.ranked.slice(0, 8).filter((q, j) => j < 3 || q.score >= .01).map(q => ({ kind: 'nmr', name: tidy(q.name), formula: q.formula, smiles: q.smiles, hit: q, w: q.score, say: q.score.toFixed(2), only: 'nmr' })) }] : [];
  const list = m?.ranked.length ? [{ title: N ? 'Molecules by mass' : 'Molecules', unit: m.ei ? 'Similarity' : 'Score', rows: m.ranked.slice(0, 8).filter((c, j) => j < 3 || c.score >= .01).map((c, j) => ({ kind: 'mass', name: tidy(c.name), formula: c.formula, j: c.j ?? j, w: c.score, say: c.score.toFixed(2), only: 'mass' })) }] : [];
  let d;
  if (r.metal && !r.xrd && !r.infrared && !r.raman) { d = lattice(r, c, g0, grade); d.lists.push(...heat, ...spins, ...list); }
  else if (r.infrared || r.raman || r.xrd) {
    d = spectra(r, f, c); if (r.metal?.answer || r.metal?.special.length) d.lists.push(...cellsOf(r.metal)); d.lists.push(...heat, ...spins, ...list, ...grade);
    const name = (f || r.infrared || r.raman)?.answer, g = name && E.gradeOf(name, r.dsc?.melting), other = HEAT.map(k => r[k]?.answer).find(a => a && name && a !== name);
    if (g) d.why += ` Melting at ${r.dsc.melting} °C: ${g}.`;
    if (m?.answer) d.why += ` Mass spectrum: ${tidy(m.answer)}.`;
    if (N?.answer) d.why += ` NMR: ${tidy(N.answer)}.`;
    if (other) d.why += ` Thermal analysis says ${nice(other)}.`;
  } else {
    d = { r, next: '' }; const h = HEAT.map(k => r[k]).filter(Boolean), sure = h.find(q => q.answer), say = (state, head, why) => Object.assign(d, { state, head, why });
    if (!m && !N && !h.length && g0) return alloy(d, g0, grade);
    if (N) {
      const both = N.by.length > 1, agree = m?.answer && N.answer && blockOf(m.ranked[0]) === N.ranked[0].block;
      if (m?.answer && N.answer && !agree) { say('Conflict', 'Measurements disagree', `NMR: ${tidy(N.answer)}. Mass spectrum: ${tidy(m.answer)}.`); d.next = 'Check that both are the same sample.'; }
      else if (N.answer) say('Identified', cap(tidy(N.answer)), agree ? 'NMR and mass spectrum agree.' : both ? 'Carbon and proton shifts together fit this molecule best.' : `Best of ${num(meta.nmr.m.shifts[N.by[0] === 'c' ? '13C' : '1H'].molecules)} molecules.`);
      else if (m?.answer) say('Identified', cap(tidy(m.answer)), 'By mass spectrum. The NMR shifts leave it open.');
      else if (sure) say('Identified', nice(sure.answer), 'By thermal analysis. The NMR shifts leave the molecule open.');
      else say(N.ranked.length ? 'Shortlist' : 'No match', N.ranked.length ? 'No single match' : 'No molecule fits', `${N.why || 'No molecule on file fits'}.`);
      if (!N.answer && !both && !d.next) { const q = meta.scores?.nmr; d.next = `Next: ${N.by[0] === 'c' ? '1H' : '13C'} shifts of the same sample.${q ? ` With both, the right molecule came first in ${whole(q.both.first)} of tests, against ${whole(N.by[0] === 'c' ? q.both.c13 : q.both.h1)} with this one.` : ''}`; }
    }
    else if (m?.missing) { say('Precursor needed', 'Enter the precursor m/z', ''); d.next = ''; }
    else if (m?.answer) say('Identified', cap(tidy(m.answer)), `Best of ${m.compared} ${m.compared === 1 ? 'molecule' : 'molecules'} with this precursor mass.`);
    else if (sure) say('Identified', nice(sure.answer), 'Trained model and library search agree.');
    else if (m?.barred && !m.ranked.length && !h.length) say('No match', 'No molecule fits', 'Every molecule with this precursor mass lacks one of the known elements.');
    else if (m?.none && !h.length) say('No match', 'No molecule on file', 'No molecule on file has this precursor mass.');
    else if (!m && h.length === 1 && h[0].flat) { say('No match', 'Hardly any mass is lost', cap(h[0].why) + '.'); d.next = 'Next: powder XRD or Raman on the same sample.'; }
    else if (m || h.length) say('Shortlist', 'No single match', m?.ranked.length ? (m.ei ? `GC-MS gives a shortlist only, from ${num(meta.massMolecules || 747)} molecules.` : 'No molecule is certain enough to be named.') : cap(h[0].why) + '.');
    else say('Not read', 'No result', '');
    if (!N && m?.ranked.length && !m.answer && !d.next && !h.length) d.next = 'Next: 13C NMR shifts of the same sample.';
    if (h.length && !sure && !N && !d.next) d.next = 'Next: infrared or Raman on the same sample.';
    d.lists = [...spins, ...list, ...heat, ...grade];
  }
  d.rows = d.lists.flatMap(l => l.rows); return d;
}
/** The answer's words when the sample is said to be biological. */
function natural(d, reads) {
  const { infrared, raman, dsc, tga } = d.r, any = infrared || raman || dsc || tga; if (!any) return;
  d.lists = d.lists.filter(l => l.rows.length); d.rows = d.lists.flatMap(l => l.rows);
  if (d.state === 'Conflict' || d.state === 'Identified') return;
  const none = d.head === 'Nothing on file is close' || (!d.rows.length && d.state !== 'No match');
  if (none) Object.assign(d, { state: 'No match', head: 'Nothing biological is close', why: '' });
  if (reads.length) d.why = `${d.rows.length ? d.why + ' ' : ''}Reads as ${reads.map(nice).join(' or ')}, which is not biological.`;
  else if (none && reads.near) d.why = `The closest on file is ${nice(reads.near)}, which is not biological.`;
  if (infrared && raman) d.next = '';
}
const LATTICE = { fcc: 'face-centred cubic', bcc: 'body-centred cubic', hcp: 'hexagonal close-packed', B2: 'ordered cubic, B2', bct: 'white tin' }, SPECIAL = { orth: 'Orthorhombic titanium martensite', tetra: 'Tetragonal martensite, carbon-rich iron' }, axes = f => ['a', 'b', 'c'].filter(k => f[k]).map(k => `${k} = ${f[k].toFixed(3)} Å`).join(', ');
const cellsOf = m => {
  const rows = m.special.some(q => q.kind === 'martensite') ? [] : m.phases.map(f => ({ kind: 'metal', name: cap(LATTICE[f.structure]), formula: axes(f), w: f.share, say: pc(f.share), cell: f, only: 'xrd' }));
  for (const q of m.special) rows.push({ kind: 'metal', name: q.kind === 'omega' ? 'Omega, a brittle phase inside the cubic metal' : SPECIAL[q.structure], formula: axes(q), w: q.share || 0, say: q.kind === 'omega' ? `${q.lines} lines` : pc(q.share), cell: q, only: 'xrd' });
  return [{ title: 'Metal phases', unit: 'Share of peak height', rows }];
};
/** A metal by its pattern: the structure and its cell. The families share cells, so none of them is a name. */
function lattice(r, c, g0, grade) {
  const m = r.metal, f = m.phases[0], q = m.special.find(v => v.kind === 'martensite'), o = m.special.find(v => v.kind === 'omega'), fam = q ? [] : f.families.slice(0, 5), d = { r, next: '' }, notes = [];
  if (q) notes.push(`${q.beside.length ? `Beside it: ${q.beside.map(s => LATTICE[s] || SPECIAL[s]).join(' and ')}. ` : ''}${q.carbon !== undefined ? `About ${q.carbon.toFixed(1)} % carbon by its shape. Tested on simulated patterns only.` : ''}`);
  if (o) notes.push('It also shows lines of omega, a brittle phase.'); else if (!q && f.structure === 'bcc' && ['Ti', 'Zr', 'Hf'].some(e => e in c.amounts)) notes.push('No omega was seen, which does not rule it out: it was found in 7 of 24 patterns that hold it.');
  for (const s of m.dissolved.slice(0, 1)) notes.push(`The cell fits about ${s.at.toFixed(0)} atomic % ${s.second} in ${s.base} (${s.low.toFixed(0)} to ${s.high.toFixed(0)}), if the sample is not strained.`);
  const lists = [...cellsOf(m), ...(fam.length ? [{ title: 'Alloy families with this cell', unit: 'Closest first', rows: fam.map((n, j) => ({ kind: 'metal', name: n, formula: '', w: 0, say: String(j + 1), cell: f, only: 'xrd' })) }] : [])], shape = q ? SPECIAL[q.structure] : [...new Set(m.phases.map(p => LATTICE[p.structure]))].join(' and ');
  if (g0) { alloy(d, g0, [...grade, ...lists]); d.why += ` Pattern: ${shape}${q ? '' : `, ${axes(f)}`}. ${notes.join(' ')}`; return d; }
  return Object.assign(d, { state: 'Metal structure', head: cap(shape), why: [q ? '' : fam.length ? 'Several alloys share a cell, so the pattern gives a family and not a grade.' : 'No alloy family on file has this cell.', ...notes].filter(Boolean).join(' '), lists, next: 'Next: the composition, by XRF, spark emission or EDS. It gives the grade.' });
}
const amount = v => String(+v.toPrecision(3)), outside = q => `${q.e} ${amount(q.v)}, ${!q.listed ? 'not in its sheet' : q.v < q.lo ? `at least ${q.lo}` : `limit ${q.hi}`}`;
/** Composition alone. A fit is never a confirmed name: near twins exist, and the table does not hold every grade. */
function alloy(d, v, lists) {
  const n = v.total, one = v.grades[0], say = (state, head, why) => Object.assign(d, { state, head, why, lists }), q = v.next, N = meta.alloyTable.m.names;
  if (v.answer === 'fits') say(n === 1 ? 'Fits one grade' : 'Shortlist', n === 1 ? one.name : `${n} grades fit`, n === 1 ? 'Or a near twin that is not in the table.' : 'Likeliest first. The sample may also be a near twin that is not in the table.');
  else if (v.answer === 'close to') say('No grade fits', `Closest: ${one.name}`, 'Outside the limits of every grade in the table.');
  else say('No match', 'No grade is near', `The table holds ${meta.grades} alloy grades. The sample may be another.`);
  if (v.dirt.length) d.why += ` Left out as surface dirt or oxide: ${v.dirt.map(e => N[e] || e).join(', ')}.`;
  if (v.missing) d.why += ` ${v.missing.toFixed(0)} % of the sample is not accounted for.`;
  if (v.iron) d.why += ' The shape of the graphite decides between grey, ductile and compacted iron.';
  if (q?.element) d.next = `Next: measure ${N[q.element] || q.element} ${q.how}. ${q.two.map(t => `${t.name}: ${t.limits[0] ? `${t.limits[0]} to` : 'up to'} ${t.limits[1]} %`).join('. ')}.`;
  else if (q) d.next = 'Next: the certificate or a hardness test. Composition cannot separate these grades.';
  else if (v.answer === 'none') d.next = 'Next: powder XRD on the same sample.';
  d.rows = lists.flatMap(l => l.rows); return d;
}
function spectra(r, f, c) {
  const s = [r.infrared, r.raman].filter(Boolean), one = f || s[0], x = r.xrd, d = { r, lists: [], rows: [], next: '' };
  const taught = one && { title: 'Taught materials', unit: 'Probability', rows: one.ranked.slice(0, 5).map(c => ({ kind: 'taught', name: c.name, w: c.p, say: pc(c.p) })) };
  const sum = new Map(); for (const q of s) for (const c of q.onFile) { const v = sum.get(c.name) || { ...c, likeness: 0 }; v.likeness += c.likeness / s.length; sum.set(c.name, v); }
  const file = s.length && { title: 'Other materials on file', unit: 'Likeness', rows: [...sum.values()].sort((a, b) => b.likeness - a.likeness).slice(0, 5).map(c => ({ kind: 'file', name: c.name, formula: c.formula, w: c.likeness, say: c.likeness.toFixed(2) })) };
  const pattern = x && { title: 'Crystal structures', unit: 'Fit, simulated lines', rows: x.ranked.slice(0, 5).map(c => ({ kind: 'xrd', name: c.name, formula: c.formula, k: c.k, stretch: c.stretch, w: Math.max(0, c.odds / Math.max(x.ranked[0].odds, x.need)), say: c.odds.toFixed(0) })) };
  const set = (state, head, why, ...lists) => Object.assign(d, { state, head, why, lists: lists.filter(l => l && l.rows.length) });
  if (!one && !x) return set('Not read', 'No result', '');
  if (f?.conflict) {
    set('Conflict', 'Measurements disagree', Object.entries(f.conflict.say).map(([k, v]) => `${LABEL[k]}: ${v.map(nice).join(' or ')}`).join('. ') + '.', ...s.map(q => ({ title: LABEL[q.channel], unit: 'Probability', rows: q.ranked.slice(0, 3).map(c => ({ kind: 'taught', name: c.name, w: c.p, say: pc(c.p), only: q.channel })) })));
    d.next = `Repeat the ${f.conflict.repeat === 'raman' ? 'Raman' : 'infrared'} measurement on the same sample.`;
  } else if (one?.answer) {
    set('Identified', nice(one.answer), f ? 'Infrared and Raman agree.' : 'Network and library search agree.', taught, pattern);
    const grade = { PE: 'HDPE from LDPE', PA: 'nylon 6 from nylon 66', PET: 'PET from PBT' }[one.answer];
    if (one.answer === 'PE' && !r.infrared) d.next = 'Next: infrared. Raman takes EVA for polyethylene, and the ester line near 1740 cm⁻¹ tells them apart.'; else if (grade && !r.dsc) d.next = `Next: a DSC heating run. The melting point tells ${grade}.`;
  }
  else if (one) {
    const unlike = s.every(q => q.nearer || q.novel), xi = items.find(i => i.k === 'xrd'), joint = x && E.withPattern(s.find(q => q.channel === 'raman') || s[0], xi.q, xi.lib);
    if (joint?.some(c => c.pattern)) {
      const t = joint[0], both = t.spectrum === 1 && t.place === 1;
      set('Shortlist', both ? cap(t.name) : 'No single match', both ? 'First by spectrum and first by pattern.' : 'Spectrum and pattern put different materials first.', { title: 'Spectrum and pattern', unit: 'Rank in each', rows: joint.slice(0, 6).map(c => ({ kind: 'file', name: c.name, formula: c.formula, k: c.pattern?.k, stretch: c.pattern?.stretch, w: 2 / (c.spectrum + c.place), say: `${c.spectrum} / ${c.place}` })) }, taught, pattern);
    } else if (unlike) set(file.rows.length ? 'Shortlist' : 'No match', file.rows.length ? 'No single match' : 'Nothing on file is close', file.rows.length ? 'Closer to other materials on file than to the taught ones.' : '', file, pattern, taught);
    else set('Shortlist', 'No single match', cap((f || s[0]).why) + '.', taught, file, pattern);
    const mineral = unlike && file.rows[0]?.formula;
    if (!x && (mineral || f)) d.next = 'Next: powder XRD, if this is a mineral or salt.';
    else if (!f && !x) {
      const v = s[0].advice, to = s[0].channel === 'infrared' ? 'Raman' : 'infrared', [p, q] = s[0].ranked.map(c => c.name), nitrile = to === 'Raman' && s[0].ranked.filter(c => c.p >= .05 && ['ABS', 'PS', 'SAN'].includes(c.name)).length > 1;
      d.next = !v ? `Next: ${to} on the same sample.` : v.then >= v.now + v.least ? `Next: ${to} on the same sample, to tell ${p} from ${q}. Estimated chance that the right material then comes first: ${whole(v.then)}, against ${whole(v.now)} now.` : `Next: ${to} on the same sample, to confirm ${p}. It would probably not change the order.`;
      if (nitrile) d.next += ' ABS shows its nitrile line near 2237 cm⁻¹ more often in Raman.';
    }
    else if (!c.known) d.next = 'Next: enter the known elements.';
  } else {
    set(x.answer ? 'Identified' : x.ranked[0]?.fits ? 'Shortlist' : 'No match', x.answer ? nice(x.answer) : x.ranked[0]?.fits ? 'No single match' : 'No structure fits', x.answer ? 'Pattern and elements leave one phase.' : cap(x.why) + '.', pattern);
    const split = E.splitting(x.ranked.slice(0, 5).map(q => q.formula)).slice(0, 5);
    if (r.metal) d.why += ` As a metal: ${r.metal.why}.`;
    if (!x.answer) d.next = x.alloyed ? 'Next: if the sample is a metal, choose Metal or alloy.' : !c.known ? `Next: enter the known elements${x.ranked[0]?.fits && split.length ? `. Among the first five, look for ${split.join(', ')}.` : '.'}${r.metal ? '' : ' If it is a metal, choose Metal or alloy.'}` : !made.whole && x.ranked[0]?.fits ? 'Next: if the list of elements is complete, choose Nothing else.' : 'Next: Raman on the same sample.';
  }
  d.rows = d.lists.flatMap(l => l.rows); return d;
}
function panel() {
  let n = 0;
  $('answer').innerHTML = `<p class="state">${esc(out.state)}</p><h2>${esc(out.head)}</h2><p class="why">${esc(out.why)}</p>` + out.lists.map(l => `<div class="cap"><h3>${esc(l.title)}</h3><span>${esc(l.unit)}</span></div>` + l.rows.map(r => `<button class="row" data-n="${n++}"><span>${esc(r.kind === 'taught' ? nice(r.name) : cap(r.name))}${r.formula && tokens(r.formula) !== tokens(r.name) ? ` <small>${esc(r.formula)}</small>` : ''}</span><i class="m" style="--w:${Math.min(100, 100 * r.w)}%"></i><span>${esc(r.say)}</span></button>`).join('')).join('') + shares(out)
    + (out.rows.length || out.r.form || out.r.xrd?.alloyed ? `<div class="next"><p>${esc(out.next)}</p><button id="save">Export CSV</button></div>` : '');
  $('answer').querySelectorAll('button.row').forEach(b => { b.onclick = () => { picked = out.rows[+b.dataset.n]; if (picked.only) shown = picked.only; else if (picked.kind === 'xrd') shown = 'xrd'; else if (!SPECTRA.includes(shown) && !(shown === 'xrd' && picked.k !== undefined)) shown = items.find(i => SPECTRA.includes(i.k)).k; mark(); draw(); }; });
  if ($('save')) $('save').onclick = () => {
    const q = v => `"${String(v ?? '').replace(/^(?=[=+@-])/, "'").replace(/"/g, '""')}"`, rows = [['Result', out.state, out.head], ['Files', ...items.map(i => `${LABEL[i.k]}: ${i.name}`)], ...(made.text.trim() ? [['Composition', made.text, made.unit === 'at' ? 'Atomic %' : 'Weight %', made.whole ? 'Nothing else' : 'Others possible']] : []), ...(nmr.c.trim() ? [['13C shifts', nmr.c, nmr.solvent]] : []), ...(nmr.h.trim() ? [['1H shifts', nmr.h, nmr.solvent]] : []), ...(living || metal ? [['Sample', metal ? 'Metal or alloy' : 'Biological material']] : []), ['List', 'Material', 'Formula', 'Measure', 'Value'], ...out.lists.flatMap(l => l.rows.map(r => [l.title, r.name, r.formula, l.unit, r.say])), ...(out.r.form?.all || []).map(v => [v.title, v.answer || 'No form', form.molecule, 'Share', v.span ? `${v.span[0]} to ${v.span[1]} %` : v.share ? `${v.share} %` : '', v.reason])];
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\ufeff' + rows.map(r => r.map(q).join(',')).join('\r\n')], { type: 'text/csv' })); a.download = 'material-identification.csv'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  mark();
}
const mark = () => $('answer').querySelectorAll('button.row').forEach(b => b.setAttribute('aria-pressed', out.rows[+b.dataset.n] === picked));

// ------------------------------------------------ slots
function slots() {
  const graded = out?.r.composition?.grades.length, more = items.length || graded || out?.r.form;
  const opt = (v, now) => v.map(([k, l]) => `<option value="${k}"${String(k) === String(now) ? ' selected' : ''}>${l}</option>`).join('');
  const box = k => {
    const i = items.find(q => q.k === k);
    if (!i) return `<div class="slot${k === 'mass' ? ' two' : ''} empty" data-k="${k}"><h3>${LABEL[k]}</h3><p>Drop a file here</p><div><button class="choose" id="choose-${k}">Choose file</button></div></div>`;
    const set = k === 'mass' ? `<select class="ei" id="ei" aria-label="Type">${opt([[false, 'MS/MS'], [true, 'GC-MS (EI)']], i.ei)}</select>${i.ei ? '' : `<input class="precursor" id="precursor" inputmode="decimal" placeholder="Precursor m/z" aria-label="Precursor m/z" value="${i.precursor ? +i.precursor.toFixed(4) : ''}"><select class="negative" id="negative" aria-label="Polarity">${opt([[false, 'Positive'], [true, 'Negative']], i.negative)}</select>`}` : k === 'dsc' ? `<select class="exo" id="exo" aria-label="Exotherm direction">${opt([['auto', 'Detect direction'], ['up', 'Exotherm up'], ['down', 'Exotherm down']], i.exo)}</select>` : k === 'infrared' ? `<select class="kind" id="kind" aria-label="Signal">${opt([['auto', 'Detect signal'], ['absorbance', 'Absorbance'], ['transmittance', 'Transmittance']], i.kind)}</select>` : k === 'xrd' ? `<select class="wave" id="wave" aria-label="X-ray tube">${opt([[1.54184, 'Cu tube'], [1.79026, 'Co tube'], [.71073, 'Mo tube'], [2.291, 'Cr tube'], [1.93735, 'Fe tube']], i.wave)}</select>` : '';
    return `<div class="slot${k === 'mass' ? ' two' : ''}${k === shown ? ' on' : ''}" data-k="${k}"><h3>${LABEL[k]}</h3><button class="drop" id="drop-${k}" aria-label="Remove ${LABEL[k]} file">×</button><p>${esc(i.name)}</p><div>${set}${items.length > 1 || graded || made.eds || out?.r.form || out?.r.nmr ? `<button class="view" id="view-${k}" aria-pressed="${k === shown}">View</button>` : ''}</div></div>`;
  };
  const c = contents(), given = Object.entries(c.amounts).filter(([, v]) => v !== 0);
  $('slots').innerHTML = KINDS.map(box).join('') + spins(opt, more) + `<div class="slot wide${shown === 'composition' && (graded || made.eds) ? ' on' : ''}" data-k="composition"><label for="elements">Composition</label><input id="elements" placeholder="Fe 70, Cr 18, Ni 8   or   Fe, O, S" autocomplete="off" spellcheck="false" value="${esc(made.text)}"><div><select id="living" aria-label="Kind of sample">${opt([[false, 'Any material'], ['metal', 'Metal or alloy'], [true, 'Biological material']], metal ? 'metal' : living)}</select>${made.samples?.length > 1 ? `<select id="sample" aria-label="Sample">${opt(made.samples.slice(0, 500).map((q, n) => [n, esc(q.name || `Sample ${n + 1}`)]), made.pick)}</select>` : ''}<select id="instrument" aria-label="Instrument">${opt(INSTRUMENTS, made.instrument)}</select><select id="unit" aria-label="Unit">${opt([['wt', 'Weight %'], ['at', 'Atomic %']], made.unit)}</select><select id="whole" aria-label="Other elements">${opt([[false, 'Others possible'], [true, 'Nothing else']], made.whole)}</select>${made.eds ? `<input id="beam" class="beam" inputmode="decimal" aria-label="Beam voltage in kV" value="${made.eds.kv}"><span class="unit">kV</span>` : ''}${made.file ? '<button class="off" id="drop-composition">Remove file</button>' : '<button class="choose" id="choose-composition">Choose file</button>'}${(graded || (made.eds && out)) && (items.length || out.r.nmr) ? `<button class="view" id="view-composition" aria-pressed="${shown === 'composition'}">View</button>` : ''}</div><p id="given">${esc(made.eds ? `${made.file}. ${made.eds.sure.length ? `Seen for sure: ${made.eds.sure.join(', ')}. ` : 'No element is sure. '}${made.eds.maybe.length ? `Perhaps: ${made.eds.maybe.join(', ')}. ` : ''}Carbon, nitrogen, oxygen and lighter ones are not judged.${made.eds.assumed ? ' The file gives no beam voltage, so 20 kV was assumed. Set the voltage that was used.' : ''}` : made.file ? `${made.file}${made.samples[made.pick].readings > 1 ? `, mean of ${made.samples[made.pick].readings} readings` : ''}. ${made.none.length ? `Not found: ${made.none.join(', ')}.` : ''}` : given.length ? given.map(([e, v]) => v === null ? e : `${e} ${v < .001 ? v.toPrecision(1) : +v.toFixed(3)} %`).join(', ') + (made.unit === 'at' && c.numbers ? ' by weight' : '') : 'Optional. Elements you are sure of, with amounts if known.')}</p></div>` + polar(opt);
  $('slots').querySelectorAll('.slot[data-k]').forEach(b => {
    const k = b.dataset.k, i = items.find(q => q.k === k), on = (c, e, f) => { const q = b.querySelector('.' + c); if (q) q[e] = f; };
    on('choose', 'onclick', () => { want = k; $('file').click(); }); on('kind', 'onchange', e => { i.kind = e.target.value; run(); }); on('wave', 'onchange', e => { i.wave = +e.target.value; run(); });
    on('exo', 'onchange', e => { i.exo = e.target.value; run(); }); on('ei', 'onchange', e => { i.ei = e.target.value === 'true'; run(); }); on('negative', 'onchange', e => { i.negative = e.target.value === 'true'; run(); }); on('precursor', 'onchange', e => { i.precursor = parseFloat(e.target.value.replace(',', '.')) || null; run(); });
    on('view', 'onclick', () => { shown = k; picked = out?.rows.find(r => r.only ? r.only === k : k === 'xrd' ? r.kind === 'xrd' || r.k !== undefined : SPECTRA.includes(k)) || picked; if (out) mark(); draw(); }); on('drop', 'onclick', () => { items = items.filter(q => q !== i); example = null; shown = items[0]?.k; any() ? run() : empty(); });
  });
  polarised(); spinning();
  $('living').onchange = e => { living = e.target.value === 'true'; metal = e.target.value === 'metal'; if (any()) run(); };
  if ($('beam')) $('beam').onchange = async e => { const v = real(e.target.value); try { if (!(v >= 2 && v <= 40)) throw Error('The beam voltage is between 2 and 40 kV.'); beam(await finder(), v); again(); } catch (q) { fail(q.message); } };
  if ($('sample')) $('sample').onchange = e => { sample(+e.target.value); again(); };
  $('instrument').onchange = e => { made.instrument = e.target.value; again(); }; if ($('drop-composition')) $('drop-composition').onclick = () => { made = blank(); again(); };
  const again = () => { example = null; if (any()) { if (!items.length) shown = made.text.trim() || made.eds ? 'composition' : first(); run(); } else empty(); };
  $('elements').onchange = e => { made.text = e.target.value; if (!made.text.trim()) made = blank(); const full = !made.file && contents().total >= 98; if (full && !made.whole) { made.whole = made.auto = true; } else if (!full && made.auto) { made.whole = made.auto = false; } again(); }; $('elements').onkeydown = e => { if (e.key === 'Enter') e.target.blur(); };
  $('unit').onchange = e => { made.unit = e.target.value; again(); }; $('whole').onchange = e => { made.whole = e.target.value === 'true'; made.auto = false; again(); };
  if ($('view-composition')) $('view-composition').onclick = () => { shown = 'composition'; picked = out.rows.find(q => q.kind === 'grade') || picked; mark(); draw(); };
  $('examples').querySelectorAll('button').forEach((b, i) => b.setAttribute('aria-pressed', i === example));
}

/** The mirror-image slot. Its fields follow from what was measured. */
function polar(opt) {
  const q = form, field = (id, hint, name, mode) => `<input id="form-${id}" ${mode || 'inputmode="text"'} placeholder="${hint}" aria-label="${name}" autocomplete="off" value="${esc(q[id])}">`, c = q[q.by], r = out?.r.form?.all.find(v => v.k === 'rotation'), num = 'inputmode="text"';
  const set = q.by === 'rotation' ? `<select id="form-angle" aria-label="Kind of reading">${opt([[false, 'Specific rotation'], [true, 'Angle read']], q.angle)}</select>${field('value', q.angle ? 'Angle, °' : 'For example +13.9', 'Rotation in degrees')}${q.angle ? field('c', 'g/100 mL', 'Concentration in g/100 mL', num) + field('path', 'Path, dm', 'Path length in dm', num) : ''}<select id="form-solvent" aria-label="Solvent">${opt([['', 'Solvent'], ...SOLVENTS.map(s => [s, cap(s)])], q.solvent)}</select>${r?.unknown || q.reference ? field('reference', 'Pure form, °', 'Rotation of the pure form in degrees') : ''}`
    : q.by === 'column' ? field('peaks', 'Peaks: 10.2=95.1, 12.4=4.9', 'Peaks as minutes=area') + field('standards', 'Standards: L=10.2, D=12.5', 'Times of pure standards') : c ? '<button class="off" id="drop-form">Remove file</button>' : '<button class="choose" id="choose-form">Choose file</button>';
  const hint = c ? c.name : handed() && !(q.by === 'cd' || q.by === 'vcd') ? '' : { rotation: 'Optional. L or D, from an optical rotation at 589 nm.', cd: 'Optional. L or D, from a curve in nm and signal with its sign.', vcd: 'Optional. L or D, from a curve in cm⁻¹ and signal with its sign.', column: 'Optional. L or D, from peak areas and the time of a pure standard.' }[q.by];
  return `<div class="slot wide polar${shown === 'form' && out?.r.form ? ' on' : ''}" data-k="form"><label for="form-molecule">Mirror-image form</label><input id="form-molecule" list="molecules" placeholder="Molecule, for example alanine" autocomplete="off" spellcheck="false" value="${esc(q.molecule)}"><datalist id="molecules">${(meta.form?.names || []).map(n => `<option value="${esc(n)}">`).join('')}</datalist><div><select id="form-by" aria-label="Measurement">${opt([['rotation', 'Optical rotation'], ['cd', 'CD curve'], ['vcd', 'VCD curve'], ['column', 'Chiral column']], q.by)}</select>${set}${out?.r.form && (items.length || out.r.composition || out.r.nmr) ? `<button class="view" id="view-form" aria-pressed="${shown === 'form'}">View</button>` : ''}</div>${hint ? `<p>${esc(hint)}</p>` : ''}</div>`;
}
function polarised() {
  const go = () => { example = null; if (handed()) { shown = 'form'; picked = null; run(); } else if (any()) run(); else if (out) empty(); else draw(); };
  $('form-molecule').onfocus = () => { mirror().then(A => { if (!$('molecules').children.length) $('molecules').innerHTML = A.names.map(n => `<option value="${esc(n)}">`).join(''); }).catch(() => {}); };
  for (const k of ['molecule', 'value', 'c', 'path', 'reference', 'peaks', 'standards', 'solvent']) { const e = $('form-' + k); if (!e) continue; e.onchange = () => { form[k] = e.value; handed() ? go() : k === 'molecule' || k === 'solvent' ? 0 : go(); }; if (e.tagName === 'INPUT') e.onkeydown = v => { if (v.key === 'Enter') e.blur(); }; }
  $('form-by').onchange = e => { form.by = e.target.value; draw(); $('form-by').focus(); }; if ($('form-angle')) $('form-angle').onchange = e => { form.angle = e.target.value === 'true'; handed() ? go() : draw(); };
  if ($('drop-form')) $('drop-form').onclick = () => { form[form.by] = null; go(); }; if ($('view-form')) $('view-form').onclick = () => { shown = 'form'; picked = null; mark(); draw(); };
}
/** The NMR slot: shifts typed, pasted from a paper, or from a peak list. */
function spins(opt, more) {
  const q = nmr, r = out?.r.nmr, count = ['c', 'h'].filter(k => r?.q[k]).map(k => `${r.q[k].x.length} ${k === 'c' ? 'carbon' : 'proton'} ${r.q[k].x.length === 1 ? 'shift' : 'shifts'}`).join(', '), two = r?.by?.length > 1;
  return `<div class="slot wide spins${shown === 'nmr' && r ? ' on' : ''}" data-k="nmr"><h3>NMR shifts</h3><div class="lists"><input id="nmr-c" aria-label="13C shifts in ppm" placeholder="13C   18.3, 22.5, 30.3" autocomplete="off" spellcheck="false" value="${esc(q.c)}"><input id="nmr-h" aria-label="1H shifts in ppm" placeholder="1H   0.89 (d), 1.48 (d), 1.84 (m)" autocomplete="off" spellcheck="false" value="${esc(q.h)}"></div><div><select id="nmr-solvent" aria-label="NMR solvent">${opt([['', 'Solvent'], ['CDCl3', 'CDCl₃'], ['DMSO', 'DMSO'], ['CD3OD', 'CD₃OD'], ['D2O', 'D₂O'], ['acetone', 'Acetone'], ['C6D6', 'C₆D₆']], q.solvent)}</select>${listed() ? '<button class="off" id="drop-nmr">Remove shifts</button>' : '<button class="choose" id="choose-nmr">Choose file</button>'}${r?.by && (two || more) ? r.by.map(k => `<button class="view" id="view-nmr-${k}" aria-pressed="${shown === 'nmr' && q.view === k}">View ${k === 'c' ? '13C' : '1H'}</button>`).join('') : ''}</div><p>${esc(count || 'Optional. Shifts in ppm, or the line from a paper. The solvent\u2019s own line is left out.')}</p></div>`;
}
function spinning() {
  const go = () => { example = null; if (any()) { if (listed()) { shown = 'nmr'; picked = null; } else if (shown === 'nmr') shown = items[0]?.k || first(); run(); } else if (out) empty(); else draw(); };
  for (const k of ['c', 'h']) { const e = $('nmr-' + k); e.onchange = () => { const t = Shifts.split(e.value), other = k === 'c' ? 'h' : 'c'; if (t.c && t.h) { nmr.c = t.c; nmr.h = t.h; } else if (t[other] && /NMR/i.test(e.value)) { nmr[other] = e.value; } else nmr[k] = e.value; if (t.solvent) nmr.solvent = t.solvent; nmr.view = nmr[k].trim() ? k : other; go(); }; e.onkeydown = v => { if (v.key === 'Enter') e.blur(); }; if (nmr[k].trim()) $('view-nmr-' + k)?.addEventListener('click', () => { shown = 'nmr'; nmr.view = k; if (picked?.kind !== 'nmr') picked = out.rows.find(q => q.kind === 'nmr') || null; mark(); draw(); }); }
  $('nmr-solvent').onchange = e => { nmr.solvent = e.target.value; if (listed()) go(); }; if ($('drop-nmr')) $('drop-nmr').onclick = () => { nmr = clean(); go(); };
}
/** Both lists as sticks: the sample above, the picked molecule below, high shifts on the left. */
function resonance(svg) {
  const r = out.r.nmr, k = r.q[nmr.view] ? nmr.view : r.by[0], x = r.q[k].x, row = picked?.kind === 'nmr' ? picked.hit[k] : undefined, ref = row === undefined ? null : meta.nmr.reference(k, row), name = k === 'c' ? '13C' : '1H'; $('plotname').textContent = `${name} NMR`; $('refname').textContent = ref ? cap(picked.name) : '';
  const W = svg.clientWidth, H = svg.clientHeight; if (!W) return; const all = [...x, ...(ref ? ref.x : [])], a = Math.min(...all, k === 'c' ? 10 : .5), b = Math.max(...all, k === 'c' ? 150 : 8), pad = (b - a) * .04, hi = b + pad, lo = a - pad, X = v => (hi - v) / (hi - lo) * W, mid = (H - 8) / 2, h = mid - 40, used = [], step = k === 'c' ? (W < 480 ? 50 : 20) : (b - a > 14 ? 2 : 1);
  const sticks = (v, sign) => Array.from(v, t => `M${X(t).toFixed(1)} ${mid}v${(-sign * h).toFixed(1)}`).join(''); let s = `<path class="you" d="${sticks(x, 1)}"/>` + (ref ? `<path class="ref" d="${sticks(ref.x, -1)}"/>` : '');
  for (const v of x) { const t = X(v); if (used.every(u => Math.abs(u - t) > 42)) { used.push(t); s += `<text x="${Math.min(W - 20, Math.max(20, t))}" y="${mid - h - 8}" text-anchor="middle">${v.toFixed(k === 'c' ? 1 : 2)}</text>`; } }
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) s += `<text x="${Math.min(W - 14, Math.max(12, X(v)))}" y="${H - 3}" text-anchor="middle">${v}</text>`;
  svg.innerHTML = s + `<line x1="0" x2="${W}" y1="${mid}" y2="${mid}"/>`; const say = t => { $('caption').innerHTML = `ppm, positions only${t}`; }; say(picked?.kind === 'nmr' && !ref ? `. No ${name} spectrum of ${esc(picked.name)} on file` : '');
  $('bands').innerHTML = picked?.smiles ? `<h3>Structure, SMILES</h3><p class="smiles">${esc(picked.smiles)}</p>` : '';
  if (ref) { const at = picked; paper(ref.paper).then(p => { if (picked === at && shown === 'nmr') say(`. Reference: ${credit(p)}`); }).catch(() => {}); }
}
const SOLVENTS = ['water', 'acid', 'base', 'chloroform', 'ethanol', 'methanol', 'acetic acid', 'acetone', 'acetonitrile', 'benzene', 'DMF', 'dioxane', 'ether', 'ethyl acetate', 'hexane', 'isooctane', 'neat', 'pyridine'];

// ------------------------------------------------ the plot: the sample above, the reference mirrored below
function reference(i) {
  if (!picked || !out || !i.lib) return null;
  if (i.k === 'xrd' && picked.cell) return { sticks: meta.metals.sticks(picked.cell, out.r.metal.lam, out.r.metal.shift), who: `${cap(picked.cell.kind === 'omega' ? 'omega' : LATTICE[picked.cell.structure] || SPECIAL[picked.cell.structure])}, calculated` };
  if (i.k === 'xrd') return picked.k === undefined ? null : { sticks: i.lib.lines(picked.k, picked.stretch || 0), who: `${cap(picked.name)}, simulated` };
  const r = out.r[i.k]; if (!r || (picked.only && picked.only !== i.k) || (!picked.only && !SPECTRA.includes(i.k))) return null;
  if (i.k === 'mass') { const c = r.ranked[picked.j], t = meta.mass_ready.collections[c.credit.source]; return { ...c.S.peaks(c.row), who: cap(tidy(c.name)), source: { authors: c.credit.authors || t.title, url: t.url, licence: c.credit.licence.replace('CC BY', 'CC-BY') } }; }
  const c = picked.kind === 'taught' ? r.ranked.find(q => q.name === picked.name) : r.onFile.find(q => q.name === picked.name);
  return c && c.record !== undefined ? { ...i.lib.curve(c.record), who: picked.kind === 'taught' ? nice(picked.name) : cap(picked.name) } : null;
}
function draw() { slots(); plot(); }
/** The raw EDS spectrum on a root scale, with the main line of each element. */
function emission(svg) {
  const e = made.eds, y = made.raw.y, W = svg.clientWidth, H = svg.clientHeight; $('plotname').textContent = 'EDS spectrum'; $('refname').textContent = $('bands').innerHTML = ''; $('caption').textContent = `keV, root of the counts, ${e.kv} kV${e.maybe.length ? '. Lighter labels: perhaps' : ''}`; if (!W) return;
  const all = [...e.marks], hi = Math.min(e.kv, (y.length - 1) / 100, Math.max(5, ...all.map(v => v[1] * 1.25))), n = Math.ceil(hi * 100), s = y.slice(0, n).map(v => Math.sqrt(Math.max(v, 0))), top = Math.max(...s.slice(15)) || 1, base = H - 24, X = v => v / hi * W, used = [];
  svg.innerHTML = all.sort((a, b) => b[2] - a[2]).map(([el, at, sure]) => { const x = X(at); let row = 0; while (used.some(([u, r]) => r === row && Math.abs(u - x) < 26)) row++; if (row > 2) return ''; used.push([x, row]); return `<line class="mark" x1="${x}" x2="${x}" y1="${20 + 16 * row}" y2="${base}"/><text${sure ? ' class="sure"' : ''} x="${x}" y="${14 + 16 * row}" text-anchor="middle">${el}</text>`; }).join('') + `<path class="you" d="${s.map((v, i) => `${i ? 'L' : 'M'}${X(i / 100).toFixed(1)} ${(base - Math.min(v / top, 1) * (base - 60)).toFixed(1)}`).join('')}"/><line x1="0" x2="${W}" y1="${base}" y2="${base}"/>` + Array.from({ length: Math.floor(hi / (hi > 12 ? 2 : 1)) + 1 }, (_, i) => i * (hi > 12 ? 2 : 1)).map(v => `<text x="${Math.min(W - 10, Math.max(8, X(v)))}" y="${H - 3}" text-anchor="middle">${v}</text>`).join('');
}
/** Each element of the sample against the limits of the picked grade. */
function limits() {
  const c = out.r.composition.used, g = picked?.kind === 'grade' ? picked.grade : null, A = meta.alloyTable; $('plotname').textContent = 'Composition'; $('refname').textContent = g ? `${g.name} limits` : ''; if (!g) { $('caption').textContent = ''; $('bands').innerHTML = ''; return; }
  const all = [...new Set([...Object.keys(c).filter(e => c[e] !== 0), ...Object.keys(g.limits), ...(g.balance ? [g.balance] : [])])].sort((a, b) => (c[b] ?? -1) - (c[a] ?? -1)), f = v => String(+v.toFixed(v < 1 ? 3 : 2));
  $('bands').innerHTML = `<table class="limits"><thead><tr><th>Element</th><th class="n">Sample</th><th></th><th class="n">Limits, %</th></tr></thead><tbody>${all.map(e => {
    const v = c[e], rest = e === g.balance, [lo, hi] = rest ? [0, 0] : A.limit(g, e), listed = g.limits[e], top = Math.max(hi, v || 0) * 1.25 || 1, out = !rest && v != null && (v < lo || v > hi), x = q => (100 * q / top).toFixed(1);
    return `<tr${out ? ' class="out"' : ''}><td>${e}</td><td class="n">${v == null ? (e in c ? 'Yes' : '–') : f(v)}</td><td>${rest ? '' : `<i class="range" style="--a:${x(lo)}%;--b:${x(hi - lo)}%">${v == null ? '' : `<b style="--x:${x(v)}%"></b>`}</i>`}</td><td class="n">${rest ? 'Balance' : listed ? (lo ? `${f(lo)} to ${f(hi)}` : `up to ${f(hi)}`) : 'Not listed'}</td></tr>`; }).join('')}</tbody></table>`;
  $('caption').innerHTML = `Weight %. Limits: ${g.cited.slice(0, 2).map(i => A.m.cited[i]).map(q => `<a href="${esc(q.url)}" target="_blank" rel="noopener">${esc(q.by)}</a>`).join(', ')}`;
}
/** The mirror-image measurement: a curve against the closest one on file, or the published rotations beside the sample. */
function turned(svg) {
  const all = out.r.form.all, v = all.find(q => q.k === form.by) || all[0], c = form[v.k]; $('plotname').textContent = v.title; $('refname').textContent = ''; $('caption').textContent = ''; $('bands').innerHTML = '';
  if (v.k === 'cd' || v.k === 'vcd') {
    const W = svg.clientWidth, H = svg.clientHeight; if (!W) return; const A = meta.form, h = v.match || v.ranked?.[0], ax = A.axis(v.k), [lo, hi] = v.k === 'cd' ? [190, 260] : [1000, 1800], X = t => (t - lo) / (hi - lo) * W, seen = [];
    const end = h?.m.name.includes('benzoin') ? 400 : hi, x = t => (v.k === 'vcd' ? hi - t : t - lo) / (end - lo) * W, add = (xs, ys, k) => { const p = xs.map((t, i) => [t, ys[i]]).filter(([t, y]) => t >= lo && t <= end && y !== null); if (p.length) seen.push([k, p, Math.max(...p.map(q => Math.abs(q[1]))) || 1]); };
    if (h) add(ax, h.m.y.map(y => y === null ? null : h.sign * y), 'ref'); add(c.x, c.y, 'you'); const Y = t => (H - 24) / 2 - t * ((H - 24) / 2 - 12);
    svg.innerHTML = `<line x1="0" x2="${W}" y1="${Y(0)}" y2="${Y(0)}"/>` + seen.map(([k, p, t]) => `<path class="${k}" d="${p.map(([a, b], i) => `${i ? 'L' : 'M'}${x(a).toFixed(1)} ${Y(b / t).toFixed(1)}`).join('')}"/>`).join('') + Array.from({ length: 9 }, (_, i) => lo + i * (v.k === 'vcd' ? 200 : end > 300 ? 50 : 20)).filter(t => t <= end).map(t => `<text x="${Math.min(W - 16, Math.max(14, x(t)))}" y="${H - 3}" text-anchor="middle">${t}</text>`).join('');
    if (h) { $('refname').textContent = h.sign > 0 ? h.m.name : `${h.name}, ${h.m.name} turned over`; } $('caption').innerHTML = `${v.k === 'cd' ? 'nm' : 'cm⁻¹'}, each curve scaled to its largest signal${h ? `. Reference: ${credit(h.m)}` : ''}`; return;
  }
  if (v.k === 'column') {
    const W = svg.clientWidth, H = svg.clientHeight, get = t => t.split(/[,;]/).map(q => q.split('=').map(s => s.trim())), P = get(form.peaks).map(q => q.map(Number)).filter(q => q.every(Number.isFinite) && q.length === 2), S = get(form.standards).map(([k, t]) => [k, +t]).filter(q => q[1] > 0); svg.innerHTML = ''; if (!W || !P.length) return;
    const ts = [...P.map(q => q[0]), ...S.map(q => q[1])], a = Math.min(...ts), b = Math.max(...ts), pad = (b - a) * .25 || 1, X = t => (t - a + pad) / (b - a + 2 * pad) * W, top = Math.max(...P.map(q => q[1])) || 1, base = H - 24;
    svg.innerHTML = S.map(([k, t]) => `<line class="mark" x1="${X(t)}" x2="${X(t)}" y1="22" y2="${base}"/><text x="${X(t)}" y="14" text-anchor="middle">${esc(k)}</text>`).join('') + `<path class="you" d="${P.map(([t, y]) => `M${X(t).toFixed(1)} ${base}v${(-y / top * (base - 40)).toFixed(1)}`).join('')}"/><line x1="0" x2="${W}" y1="${base}" y2="${base}"/>` + P.map(([t]) => `<text x="${X(t)}" y="${H - 6}" text-anchor="middle">${t}</text>`).join(''); $('caption').textContent = `Minutes, peak area${S.length ? '. Dotted: pure standards' : ''}`; return;
  }
  const row = (a, b, c, d, k) => `<tr${k ? ` class="${k}"` : ''}><td>${a}</td><td>${b}</td><td class="n">${c}</td><td>${d}</td></tr>`, deg = t => `${t < 0 ? '−' : '+'}${Math.abs(t).toFixed(1)}°`;
  if (v.k === 'rotation' && v.value !== undefined) { const p = (v.published || []).filter(r => r.src >= 0), C = meta.form.m.cited, by = q => { const t = (q.reference || q.source).replace(/\s+/g, ' '), s = t.length > 90 ? t.slice(0, 88) + '…' : t; return `<a href="${esc(q.url)}" target="_blank" rel="noopener">${esc(s)}</a>`; };
    $('bands').innerHTML = `<table class="turns"><thead><tr><th>Form</th><th>Solvent</th><th class="n">Rotation</th><th>Source</th></tr></thead><tbody>${row('Sample', esc(cap(form.solvent || '–')), deg(v.value), '', 'mine')}${p.slice(0, 12).map(r => row(esc(r.name), esc(cap(r.sol)), deg(r.v), by(C[r.src]))).join('')}</tbody></table>`; $('caption').textContent = p.length ? 'Published rotations of pure forms at 589 nm. The mirror image has the opposite sign.' : ''; }
}
function plot() {
  if (shown === 'nmr' && out?.r.nmr?.by) { $('plot').style.display = ''; return resonance($('plot')); }
  if (shown === 'composition' && made.eds && !out?.r.composition) { $('plot').style.display = ''; return emission($('plot')); }
  const own = shown === 'composition' && !!out?.r.composition, hand = shown === 'form' && !!out?.r.form, flat = hand && !['cd', 'vcd', 'column'].includes((out.r.form.all.find(q => q.k === form.by) || out.r.form.all[0]).k), svg = $('plot'); svg.style.display = own || flat ? 'none' : ''; if (own) return limits(); if (hand) return turned(svg);
  const i = items.find(q => q.k === shown) || items[0]; $('bands').innerHTML = ''; $('caption').textContent = ''; $('refname').textContent = ''; $('plotname').textContent = i ? LABEL[i.k] : 'Spectrum';
  if (!i || !i.q) { svg.innerHTML = ''; return; }
  const W = svg.clientWidth, H = svg.clientHeight; if (!W) return;
  const mid = (H - 8) / 2, h = mid - 26, ref = reference(i); let s = '', X, tick = [];
  const path = (xs, ys, sign, top) => { let p = '', pen = false; for (let j = 0; j < xs.length; j++) { if (ys[j] === null) { pen = false; continue; } p += (pen ? 'L' : 'M') + xs[j].toFixed(1) + ' ' + (mid - sign * ys[j] / top * h).toFixed(1); pen = true; } return p; };
  const reads = (title, v) => { $('bands').innerHTML = v.length ? `<h3>${title}</h3><ul>${v.map(([a, b]) => `<li><b>${a}</b><span>${esc(b)}</span></li>`).join('')}</ul>` : ''; };
  let base = mid;
  if (HEAT.includes(i.k)) {     // one zero line: a curve of this kind has peaks both ways, or runs from 100 % to nothing
    const tga = i.k === 'tga', ax = tga ? E.TG : E.GRID, c = [[ref, 'ref'], [{ curve: tga ? i.q.curve : Array.from(i.q.X), M: i.q.M }, 'you']].filter(v => v[0]), lo = ax[0], hi = ax[ax.length - 1], seen = c.map(([v]) => { const y = Array.from(v.curve, (q, j) => !tga && !v.M[j] ? null : q), t = tga ? 1 : Math.max(...y.map(q => Math.abs(q ?? 0)), 1e-9); return y.map(q => q === null ? null : q / t); });
    const top = Math.max(...seen.flat().map(v => v ?? 0), .2), low = Math.min(0, ...seen.flat().map(v => v ?? 0)), Y = v => 14 + (top - v) / (top - low) * (H - 46); X = v => (v - lo) / (hi - lo) * W; base = Y(0);
    for (const g of tga ? [1, .5] : []) s += `<line x1="0" x2="${W}" y1="${Y(g)}" y2="${Y(g)}"/><text x="2" y="${Y(g) + 14}">${100 * g} %</text>`;
    c.forEach(([, k], n) => { let p = '', pen = false; seen[n].forEach((v, j) => { if (v === null) { pen = false; return; } p += `${pen ? 'L' : 'M'}${X(ax[j]).toFixed(1)} ${Y(v).toFixed(1)}`; pen = true; }); s += `<path class="${k}" d="${p}"/>`; });
    for (let v = Math.ceil(lo / 100) * 100; v <= hi; v += W < 480 ? 100 : tga ? 100 : 50) tick.push([X(v), v]);
    reads('Read from the curve', i.q.read.map(t => [`${Math.round(t.value)} ${t.unit}`, t.name]));
  } else if (i.k === 'mass') {
    const q = i.q, hi = Math.max(q.x[q.x.length - 1], ref ? ref.x[ref.x.length - 1] : 0) * 1.03, lo = Math.min(q.x[0], ref ? ref.x[0] : 1e9) * .9; X = v => (v - lo) / (hi - lo) * W;
    const bars = (v, sign) => { const t = Math.max(...v.y); return Array.from(v.x, (m, j) => `M${X(m).toFixed(1)} ${mid}v${(-sign * v.y[j] / t * h).toFixed(1)}`).join(''); }, used = [];
    s += `<path class="you" d="${bars(q, 1)}"/>`; if (ref) s += `<path class="ref" d="${bars(ref, -1)}"/>`;
    const t = Math.max(...q.y); for (const j of E.argsort(Array.from(q.y), true).slice(0, 12)) { const x = X(q.x[j]); if (used.length < 6 && used.every(u => Math.abs(u - x) > 54)) { used.push(x); s += `<text x="${Math.min(W - 26, Math.max(26, x))}" y="${mid - q.y[j] / t * h - 6}" text-anchor="middle">${q.x[j].toFixed(i.rough ? 0 : 3)}</text>`; } }
    const step = [10, 20, 50, 100, 200, 500].find(v => (hi - lo) / v < (W < 480 ? 5 : 9)) || 1000; for (let v = Math.ceil(lo / step) * step; v < hi; v += step) tick.push([X(v), v]);
  } else if (i.k === 'xrd') {
    const { g, r, lo, hi } = i.q, n = Math.max(1, Math.floor(g.length / W)); X = v => (v - lo) / (hi - lo) * W; const xs = [], ys = []; let top = 0;
    for (let j = 0; j < g.length; j += n) { let m = 0; for (let q = j; q < Math.min(g.length, j + n); q++) m = Math.max(m, r[q]); xs.push(X(g[j])); ys.push(m); top = Math.max(top, m); }
    s += `<path class="you" d="${path(xs, ys, 1, top || 1)}"/>`; if (ref) { const l = ref.sticks.filter(q => q[0] > lo && q[0] < hi), t = Math.max(...l.map(q => q[1]), 1e-9); s += `<path class="ref" d="${l.map(q => `M${X(q[0]).toFixed(1)} ${mid}v${(q[1] / t * h).toFixed(1)}`).join('')}"/>`; }
    for (let v = Math.ceil(lo / 10) * 10; v < hi; v += W < 480 ? 20 : 10) tick.push([X(v), v]);
  } else {
    const ax = i.lib.axis, L = ax.length, flip = i.k === 'infrared', cut = i.lib.cuts[1], gap = 26, at = ax.map((_, j) => { const p = j / (L - 1) * (W - gap) + (j >= cut ? gap : 0); return flip ? W - p : p; }), hole = (c, M) => Array.from(c, (v, j) => M[j] ? v : null);
    const seg = (c, sign) => { const t = Math.max(...c.X), y = hole(c.X, c.M); return path(at.slice(0, cut), y.slice(0, cut), sign, t) + path(at.slice(cut), y.slice(cut), sign, t); };
    s += `<path class="you" d="${seg(i.q, 1)}"/>`; if (ref) s += `<path class="ref" d="${seg(ref, -1)}"/>`;
    X = v => { let b = 0; for (let j = 1; j < L; j++) if (Math.abs(ax[j] - v) < Math.abs(ax[b] - v)) b = j; return at[b]; };
    for (let v = 500; v < 3700; v += W < 480 ? 1000 : 500) if (Math.min(...ax.map(a => Math.abs(a - v))) < 6) tick.push([X(v), v]);
    if (picked?.kind === 'taught') {
      const all = i.lib.m.bands.filter(b => b.of.includes(picked.name)), got = i.lib.bands(i.q.X).filter(b => b.of.includes(picked.name)), used = [];
      for (const b of got) { const x = X(b.found); s = `<line class="mark" x1="${x}" x2="${x}" y1="18" y2="${mid}"/>` + s; if (used.every(u => Math.abs(u - x) > 38)) { used.push(x); s += `<text x="${Math.min(W - 16, Math.max(16, x))}" y="13" text-anchor="middle">${Math.round(b.found)}</text>`; } }
      if (all.length) $('bands').innerHTML = `<h3>${esc(nice(picked.name))} bands found: ${got.length} of ${all.length}</h3><ul>${got.slice(0, 6).map(b => `<li><b>${Math.round(b.found)} cm⁻¹</b><span>${esc(b.what)}</span></li>`).join('')}</ul>`;
    }
  }
  s += `<line x1="0" x2="${W}" y1="${base}" y2="${base}"/>` + tick.map(([x, v]) => `<text x="${Math.min(W - 16, Math.max(14, x))}" y="${H - 3}" text-anchor="middle">${v}</text>`).join('');
  svg.innerHTML = s; $('refname').textContent = ref ? ref.who : '';
  $('caption').innerHTML = ({ xrd: '°2θ, Cu Kα', dsc: `°C, ${i.q.cool ? 'crystallisation' : 'melting'} up, smoothed${i.q.parts > 1 ? ', last heating' : ''}`, tga: '°C, mass left', mass: `m/z${i.many > 1 ? `, first of ${num(i.many)} spectra in the file` : ''}` }[i.k] || 'cm⁻¹, background removed') + (ref?.source ? `. Reference: ${credit(ref.source)}` : picked && !ref ? `. No ${LABEL[i.k]} reference for ${esc(nice(picked.name))}` : '');
}
const short = s => { const a = String(s.authors || '').split(';').map(v => v.trim()).filter(Boolean); return a.length > 2 ? `${a[0]} and others` : a.join(' and ') || s.title; };
const link = (s, t) => /^https:\/\//.test(s.url) ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(t)}</a>` : esc(t), plain = l => String(l).replace(/^CC-BY/, 'CC BY').replace(/^(CC BY(?:-\w\w)*)-(\d)/, '$1 $2').replace('CC0-1.0', 'CC0 1.0').replace('NC-authors-terms', "Non-commercial, authors' terms").replace('OTHER-OPEN', 'Unclear');
const credit = s => `${link(s, short(s))}, ${esc(plain(s.licence))}`;

// ------------------------------------------------ performance
const label = t => { t.querySelectorAll('tbody tr').forEach(r => [...r.cells].forEach((c, i) => { c.dataset.l = t.rows[0].cells[i].textContent; })); };
function performance_(S) {
  meta.scores = S;
  const I = S.infrared, R = S.raman, T = S.together, X = S.xrd, D = S.dsc, G = S.tga, Q = S.msms, Z = S.ei, soft = p => v(p).replace(' low', ''), v = p => p === null ? '<span>None</span>' : `<span class="v"><b>${whole(p)}</b><i class="m${p < .6 ? ' low' : ''}" style="--w:${100 * p}%"></i></span>`;
  const table = (id, head, rows) => { $(id).innerHTML = `<thead><tr>${head.map(h => `<th>${h}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map((c, i) => `<td>${i ? (typeof c === 'number' || c === null ? v(c) : c) : `${c[0]}<small>${c[1]}</small>`}</td>`).join('')}</tr>`).join('')}</tbody>`; label($(id)); };
  $('figures').innerHTML = [[I.first, `Infrared alone, right one first. Average data set: ${whole(I.everywhere.average_laboratory)}`], [R.first, `Raman alone, right one first. Average data set: ${whole(R.everywhere.average_laboratory)}`], [T.together, `Infrared and Raman together, ${T.materials} plastics, right one first`], [T.right_when_named, 'Names that were right, infrared and Raman together']].map(([p, t]) => `<div><b>${whole(p)}</b><span>${t}</span></div>`).join('');
  const m = q => `${q.minerals.minerals} minerals, ${q.minerals.spectra} spectra, ${q.minerals.among} names on file`;
  table('one', ['Input', 'Right one first', 'In first five', 'Gives a name', 'Name is right'], [
    [['Infrared', `Taught materials, ${num(I.records)} spectra, ${I.laboratories} data sets`], I.first, I.five, soft(I.named), I.right_when_named],
    [['Raman', `Taught materials, ${num(R.records)} spectra, ${R.laboratories} data sets`], R.first, R.five, soft(R.named), R.right_when_named],
    [['Infrared, minerals', m(I)], I.minerals.first, I.minerals.five, null, '–'], [['Raman, minerals', m(R)], R.minerals.first, R.minerals.five, null, '–'],
    [['Powder XRD', `Minerals and compounds, ${X.lines.patterns} patterns`], X.lines.first, X.lines.five, null, '–'],
    [['Powder XRD and elements', `The same ${X.elements.patterns} patterns`], X.elements.first, X.elements.five, soft(X.elements.named / X.elements.patterns), X.elements.right / X.elements.named],
    [['DSC', `Taught plastics, ${num(D.everywhere.records)} curves, ${D.everywhere.laboratories} data sets, each left out in turn`], D.everywhere.first, D.everywhere.five, null, '–'],
    [['TGA, cement', `${G.cement.records} curves, ${G.cement.laboratories} data sets`], G.cement.first, G.cement.five, soft(G.cement.named), G.cement.right_when_named],
    [['TGA, plastics and cellulose', `${G.others.records} curves, ${G.others.laboratories} data sets`], G.others.first, G.others.five, soft(G.others.named), G.others.right_when_named],
    [['MS/MS', `Molecules on file, ${num(Q.records)} spectra, ${num(Q.molecules)} molecules, ${Q.laboratories} laboratories`], Q.first, Q.five, soft(Q.named), Q.right_when_named],
    ...[['13C NMR', S.nmr['13C']], ['1H NMR', S.nmr['1H']]].map(([n, q]) => [[n, `Molecules on file, ${num(q.records)} spectra, ${num(q.molecules)} molecules, ${num(q.papers)} papers`], q.first, q.five, soft(q.named), q.right_when_named]),
    [['GC-MS', `Molecules on file, ${Z.records} spectra, ${Z.molecules} molecules. ${num(Z.asked - Z.records)} of ${num(Z.asked)} spectra asked were not on file.`], Z.first, Z.five, null, '–']]);
  const spread = (n, q, u) => [[n, `${num(q.everywhere.records)} ${u}, ${q.everywhere.laboratories} data sets`], q.first, q.everywhere.first, q.everywhere.average_laboratory];
  table('spread', ['Input', 'Fixed test sets', 'All data sets', 'Average data set'], [spread('Infrared', I, 'spectra'), spread('Raman', R, 'spectra'), spread('DSC', D, 'curves'), [['MS/MS', `${num(Q.records)} spectra, ${Q.laboratories} laboratories`], Q.first, '–', Q.average_laboratory]]);
  const C = S.composition, grade = (n, t, q) => [[n, t], q.first, q.three, q.listed];
  table('grades', ['Input', 'Right grade first', 'In first three', 'Listed at all'], [grade('Commercial alloys', `${C.instruments.samples} measurements of ${C.instruments.alloys} alloys by XRF, LIBS and spark emission`, C.instruments), grade('Steels from published papers', `${C.papers.samples} measured compositions`, C.papers), grade('Simulated, laboratory XRF', `${num(C.xray.compositions)} compositions, no carbon`, C.xray), grade('Simulated, spark emission', `${num(C.spark.compositions)} compositions, with carbon`, C.spark)]);
  table('lattice', ['Input', 'Gives a structure', 'Structure is right'], [['Pattern alone', 'alone'], ['Pattern and elements', 'elements']].map(([n, k]) => [[n, `${S.metals[k].patterns} measured patterns from ${S.metals[k].deposits} data sets`], S.metals[k].named, S.metals[k].right_when_named]));
  table('elements-read', ['Input', 'Seen for sure', 'Sure or perhaps', 'Spectra with a wrong sure element'], [[['Raw EDS spectrum', `${S.eds.elements} elements in ${S.eds.spectra} measured spectra of ${S.eds.materials} materials`], S.eds.sure, S.eds.sure_or_maybe, `${whole(S.eds.false_sure)}`]]);
  const g = q => `${q.minerals.pattern.minerals} minerals, ${q.minerals.pattern.cases} cases`, two = (n, t, a, b, five, named, right) => [[n, t], a, b, five, named, right];
  table('two', ['Input', 'One alone, first', 'Both, first', 'Both, in first five', 'Gives a name', 'Name is right'], [
    two('Infrared, then Raman', `${T.materials} plastics, ${num(T.cases)} cases`, T.infrared, T.together, T.five, T.named, T.right_when_named), two('Raman, then infrared', 'The same cases', T.raman, T.together, T.five, T.named, T.right_when_named),
    two('Raman, then powder XRD', g(R), R.minerals.pattern.first_alone, R.minerals.pattern.first, R.minerals.pattern.five, null, '–'), two('Infrared, then powder XRD', g(I), I.minerals.pattern.first_alone, I.minerals.pattern.first, I.minerals.pattern.five, null, '–'),
    ...[['13C, then 1H NMR', 'c13'], ['1H, then 13C NMR', 'h1']].map(([n, k], i) => two(n, i ? 'The same samples' : `${num(S.nmr.both.molecules)} molecules, ${num(S.nmr.both.records)} samples, both spectra from one paper`, S.nmr.both[k], S.nmr.both.first, S.nmr.both.five, S.nmr.both.named, S.nmr.both.right_when_named))]);
  const V = S.advice, line = (n, q) => [[n, `${V[q].cases} cases, ${V[q].materials} materials`], V[q].now, V[q].expected, V[q].then];
  table('advice', ['Undecided after', 'First now', 'First with both, estimated', 'First with both, found'], [line('Infrared, Raman suggested', 'infrared'), line('Infrared, little gain expected', 'infrared, not suggested'), line('Raman, infrared suggested', 'raman'), line('Raman, little gain expected', 'raman, not suggested')]);
  const F = S.form, turn = (n, t, q) => [[n, t], `<b>${q.right}</b> of ${q.cases}`, String(q.cases - q.right - q.wrong), `<b>${q.wrong}</b>`];
  table('forms', ['Input', 'Right form', 'No answer', 'Wrong form'], [turn('Optical rotation', 'One published value read against the others of that molecule', F.rotation), turn('Optical rotation, other samples', 'Commercial products, and opposite forms with values of their own', F.samples), turn('Circular dichroism, mixtures', 'Methionine and proline, 20 to 80 % L', F.mixtures), turn('Circular dichroism, molecule not given', 'Amino acids with their own curve taken out. Half are measured curves turned over', F.unnamed)]);
  table('strange', ['Input', 'Wrongly given a name', 'Tested'], [[['Infrared', 'Should give a shortlist'], `<b>${whole(I.unknown_named)}</b>`, num(I.unknown)], [['Raman', 'Should give a shortlist'], `<b>${whole(R.unknown_named)}</b>`, num(R.unknown)], [['DSC', 'Never gives a name'], `<b>${whole(D.unknown_named)}</b>`, num(D.unknown)], [['TGA', 'Ceramics, clinker and carbons named cement. The rule was chosen on these curves'], `<b>${whole(G.unknown_named)}</b>`, num(G.unknown)], [['MS/MS', 'Molecule not on file'], `<b>${whole(Q.unknown_named)}</b>`, num(Q.unknown)], ...[['13C NMR', '13C'], ['1H NMR', '1H'], ['13C and 1H NMR', 'both']].map(([n, k]) => [[n, 'Molecule not on file'], `<b>${whole(S.nmr[k].unknown_named)}</b>`, num(S.nmr[k].unknown)]), ...[['laboratory XRF', C.xray], ['spark emission', C.spark]].map(([n, q]) => [[`Composition by ${n}, simulated`, 'Another grade in the table fits'], `<b>${whole(q.missing_fits)}</b>`, num(q.compositions)])]);
  table('full', ['Input', 'First, this model', 'First, full model', 'Named, this model', 'Named, full model'], [[['Infrared', `${num(I.same_records)} spectra`], I.first_same, I.first_full, soft(I.named_same), soft(I.named_full)], [['Raman', `${num(R.same_records)} spectra`], R.first_same, R.first_full, soft(R.named_same), soft(R.named_full)], ...[['DSC', D, 'curves'], ['TGA', G, 'curves'], ['MS/MS', Q, 'spectra']].map(([n, q, u]) => [[n, `${num(q.same_records)} ${u}`], q.first_same, q.first_full, q.named_full < .01 ? null : soft(q.named_same), q.named_full < .01 ? null : soft(q.named_full)])]);
  $('materials').innerHTML = [['Infrared', I], ['Raman', R], ['DSC', D], ['TGA', G]].map(([h, q]) => `<div><h4>${h}</h4>${q.materials.map(m => `<div class="line"><span>${esc(nice(m.name))}<small>${num(m.records)} ${m.records === 1 ? (q === D || q === G ? 'curve' : 'spectrum') : q === D || q === G ? 'curves' : 'spectra'}, ${m.laboratories} data ${m.laboratories === 1 ? 'set' : 'sets'}</small></span><i class="m${m.first < .6 ? ' low' : ''}" style="--w:${100 * m.first}%"></i><b>${whole(m.first)}</b></div>`).join('')}</div>`).join('');
}

// ------------------------------------------------ sources
function sources(D, count) {
  let k = 'infrared';
  const inModel = k => D[k].filter(s => s.use === 'Model'), all = new Set([...inModel('infrared'), ...inModel('raman')].map(s => s.id));
  $('model').innerHTML = [['Infrared', `${num(count.infrared)} spectra from ${inModel('infrared').length} data sets`], ['Raman', `${num(count.raman)} spectra from ${inModel('raman').length} data sets`], ['Powder XRD', `${num(count.xrd)} crystal structures. Their lines are simulated.`], ['DSC', `${num(count.dsc)} curves from ${inModel('dsc').length} data sets`], ['TGA', `${num(count.tga)} curves from ${inModel('tga').length} data sets`], ['MS/MS', `${num(count.msms.library)} spectra of ${num(count.msms.library_molecules)} molecules`], ['GC-MS', `${num(count.ei.library)} spectra of ${num(count.ei.library_molecules)} molecules`], ['NMR', `${num(count.nmr.c)} lists of 13C shifts and ${num(count.nmr.h)} of 1H shifts, ${num(count.nmr.molecules)} molecules, from ${num(count.nmr.papers)} papers`], ['Alloy grades', `${count.grades} grades, by their published composition limits`], ['Metal cells', 'Published cells of metals and alloys, and the lines they give. No pattern is stored.'], ['EDS lines', 'Published X-ray line energies, yields and absorption. No spectrum is stored.'], ['Mirror-image forms', `Published rotations of ${count.form.molecules} pure forms, and 48 measured curves`], ['Licences', 'Only data that anyone may share with credit: CC0, CC BY, ODC-By and Apache.'], ['Examples', 'The examples come from laboratories that are not in the model.']].map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join('');
  const ABOUT = { infrared: () => `${all.size} data sets in all supply infrared or Raman spectra to the model. Records are the spectra each source holds; the model may use fewer.`, raman: () => ABOUT.infrared(), xrd: () => 'The library holds lines simulated from the crystal structures in three databases and one published polyethylene cell. The measured patterns were used only to test it.', dsc: () => `${inModel('dsc').length} data sets supply heating and cooling curves to the model.`, tga: () => `${inModel('tga').length} data sets supply mass-loss curves to the model. Each was left out in turn to test it, because there are too few to set some aside.`, mass: () => 'One line for each laboratory or library of a collection. The authors of a single reference spectrum are shown beside it.', nmr: () => 'Shift lists that software read from the supporting information of papers. The paper and its authors are shown beside each reference spectrum.', form: () => 'Published rotations and measured curves of pure forms. Records are values or curves. The handbook behind each rotation is shown beside the result.', composition: () => 'Composition limits of each alloy grade, as their publishers state them. Records are grades. A grade may have more than one source.' };
  const put = () => {
    const q = $('find').value.trim().toLowerCase(), u = $('use').value, rows = D[k].filter(s => (!u || s.use === u) && (!q || `${s.authors} ${s.title} ${s.licence} ${plain(s.licence)}`.toLowerCase().includes(q)));
    $('tech').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === k)); $('about').textContent = ABOUT[k]();
    $('list').tBodies[0].innerHTML = rows.map(s => `<tr><td>${link(s, s.title)}</td><td>${esc(String(s.authors).split(';').map(a => a.trim()).join('; '))}</td><td>${esc(cap(plain(s.licence)))}</td><td class="n">${num(s.n)}</td><td>${esc(s.use)}${s.why ? `<small>${esc(cap(s.why))}</small>` : ''}</td></tr>`).join('') || '<tr><td colspan="5">No source matches</td></tr>'; label($('list'));
  };
  const uses = () => { $('use').innerHTML = '<option value="">All</option>' + [...new Set(D[k].map(s => s.use))].map(u => `<option>${esc(u)}</option>`).join(''); };
  $('tech').innerHTML = LISTS.map(t => `<button data-k="${t}" id="tech-${t}">${TITLE[t]} (${D[t].length})</button>`).join('');
  $('tech').querySelectorAll('button').forEach(b => { b.onclick = () => { k = b.dataset.k; uses(); put(); }; }); $('find').oninput = put; $('use').onchange = put; uses(); put();
}

// ------------------------------------------------ start
const PAGES = ['identify', 'method', 'sources', 'performance'];
function page() {
  const p = PAGES.includes(location.hash.slice(1)) ? location.hash.slice(1) : 'identify';
  PAGES.forEach(q => { $(q).hidden = q !== p; }); document.querySelectorAll('nav a').forEach(a => a.hash === '#' + p ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current')); scrollTo(0, 0); if (p === 'identify') plot();
}
document.querySelectorAll('nav a').forEach(a => { a.onclick = e => { e.preventDefault(); try { history.pushState(null, '', a.hash); } catch { location.hash = a.hash; } page(a.hash); }; });
addEventListener('hashchange', page); addEventListener('popstate', page);
$('file').onchange = e => { const f = [...e.target.files]; e.target.value = ''; if (f.length) take(f, want); };
$('clear').onclick = () => { living = metal = false; empty(); };
const over = t => document.querySelectorAll('.slot').forEach(s => s.classList.toggle('over', !!t && s === t)), at = e => e.target.closest?.('.slot[data-k]');
addEventListener('dragover', e => { e.preventDefault(); over(at(e)); }); addEventListener('dragleave', e => { if (!e.relatedTarget) over(null); });
addEventListener('drop', e => { e.preventDefault(); const k = at(e)?.dataset.k; over(null); if (e.dataTransfer.files.length) { if ($('identify').hidden) { location.hash = '#identify'; } take([...e.dataTransfer.files], k); } });
$('examples').innerHTML = '<span>Examples</span>' + EXAMPLES.map((e, i) => `<button id="example-${i}">${esc(e.say)}</button>`).join(''); $('examples').querySelectorAll('button').forEach((b, i) => { b.onclick = () => show(i); });
let wide = 0; const resize = new ResizeObserver(() => { const w = $('plot').clientWidth; if (w && w !== wide) { wide = w; plot(); } }); resize.observe($('plot'));
const json = f => fetch(f).then(r => { if (!r.ok) throw Error(f); return r.json(); });
const hot = window.claude?.hot, start = async d => {
  page(); draw();
  const S = json('data/scores.json'), scores = S.then(performance_).catch(() => { $('figures').textContent = 'The figures did not load. Reload the page.'; });
  const list = json('data/sources.json').then(async D => { const [a, b, c, e, s] = await Promise.all([...['infrared', 'raman', 'dsc', 'tga'].map(describe), S]); sources(D, { infrared: a.spectra, raman: b.spectra, dsc: c.spectra, tga: e.spectra + e.untaught.spectra, msms: s.msms, ei: s.ei, form: s.form, nmr: s.nmr.library, grades: s.composition.grades, xrd: D.xrd.filter(s => s.use === 'Model').reduce((n, s) => n + s.n, 0) }); }).catch(() => { $('about').textContent = 'The list did not load. Reload the page.'; });
  try { if (d?.items?.length || d?.made?.text) { made = { ...blank(), ...(d.made || { text: d.elements || '' }) }; example = d.example ?? null; living = !!d.living; metal = !!d.metal; for (const i of d.items) { add(i.text, i.name, i.k); for (const q of ['kind', 'wave', 'exo', 'ei', 'precursor', 'negative']) if (i[q] !== undefined) items[items.length - 1][q] = i[q]; } await run(); } else await show(0); } catch (e) { $('answer').innerHTML = '<p class="state">Not loaded</p><h2>Reload the page</h2>'; fail(e.message); }
  await Promise.all([scores, list]);
};
hot?.snapshot?.(() => ({ items: items.map(({ name, text, k, kind, wave, exo, ei, precursor, negative }) => ({ name, text, k, kind, wave, exo, ei, precursor, negative })), made, example, living, metal }));
hot?.ready ? hot.ready(start) : start(hot?.data);
}
