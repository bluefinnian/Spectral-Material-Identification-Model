{
const $ = id => document.getElementById(id), E = Engine;
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const LABEL = { infrared: 'Infrared', raman: 'Raman', xrd: 'Powder XRD' }, KINDS = Object.keys(LABEL);
const FULL = { EVA: 'EVA (ethylene-vinyl acetate)', PA: 'Nylon (PA)', PAN: 'Polyacrylonitrile (PAN)', PC: 'Polycarbonate (PC)', PE: 'Polyethylene (PE)', PET: 'Polyester (PET)', PMMA: 'Acrylic (PMMA)', POM: 'Acetal (POM)', PP: 'Polypropylene (PP)', PS: 'Polystyrene (PS)', PU: 'Polyurethane (PU)', PVA: 'Polyvinyl alcohol (PVA)' };
const nice = n => FULL[n] || String(n)[0].toUpperCase() + String(n).slice(1);
const tokens = f => String(f).split(' ').sort().join(' ');
const pc = p => p > .99 ? '>99 %' : p < .01 ? '<1 %' : Math.round(100 * p) + ' %', whole = p => Math.round(100 * p) + ' %', num = v => v.toLocaleString('en');
const EXAMPLES = [
  { say: 'Printed part', files: [['examples/printed_part_infrared.txt', 'infrared'], ['examples/printed_part_raman.txt', 'raman']] },
  { say: 'Lithium salt', files: [['examples/lithium_salt_raman.txt', 'raman'], ['examples/lithium_salt_xrd.txt', 'xrd']] },
  { say: 'Sulfate mineral', files: [['examples/sulfate_mineral_raman.txt', 'raman']] }];
let items = [], shown = null, picked = null, example = null, elements = '', out = null, want = null;
const loaded = {}, meta = {};

// ------------------------------------------------ data
async function bytes(url, total, tell) {
  const r = await fetch(url); if (!r.ok) throw Error(`The library file ${url} did not load.`);
  const parts = []; let n = 0; const q = r.body.getReader();
  for (;;) { const { done, value } = await q.read(); if (done) break; parts.push(value); n += value.length; tell(n / total, n); }
  const b = new Uint8Array(n); let at = 0; for (const p of parts) { b.set(p, at); at += p.length; } return b.buffer;
}
const describe = k => meta[k] ||= fetch(`data/${k}.json`).then(r => { if (!r.ok) throw Error(`The library file for ${LABEL[k]} did not load.`); return r.json(); });
function library(k) {
  return loaded[k] ||= (async () => {
    const m = await describe(k), b = await bytes(`data/${m.pack.file}`, m.pack.bytes, (p, n) => { const i = $('prog'); if (i) { i.style.setProperty('--w', 100 * p + '%'); $('got').textContent = `Loading ${LABEL[k]} library: ${(n / 1e6).toFixed(1)} of ${(m.pack.bytes / 1e6).toFixed(1)} MB`; } });
    await new Promise(r => setTimeout(r));
    return k === 'xrd' ? new E.Diffraction(m, b) : new E.Channel(m, b);
  })().catch(e => { delete loaded[k]; delete meta[k]; throw e; });
}
const fused = () => loaded.together ||= fetch('data/together.json').then(r => r.json());

// ------------------------------------------------ files in
function add(text, name, technique) {
  const t = E.readText(text, name), k = technique || E.guess(t.x, t.header, name);
  items = items.filter(i => i.k !== k); items.push({ name, text, k, x: t.x, y: t.y, kind: 'auto', wave: 1.54184 }); shown = k; picked = null;
}
async function take(files, k) {
  const was = { items, example, elements, shown }, bad = [];
  if (example !== null) { items = []; example = null; elements = ''; }
  for (const f of files) try {
    const b = new Uint8Array(await f.arrayBuffer()), le = b[0] === 255 && b[1] === 254, be = b[0] === 254 && b[1] === 255;
    add(new TextDecoder(le ? 'utf-16le' : be ? 'utf-16be' : 'utf-8').decode(b), f.name, files.length === 1 ? k : null);
  } catch (e) { bad.push(`${f.name}: ${e.message}`); }
  if (files.length === bad.length) ({ items, example, elements, shown } = was); else await run();
  if (bad.length) fail(bad.join(' '));
}
async function show(i) {
  items = []; example = i; elements = '';
  for (const [f, k] of EXAMPLES[i].files) add(await fetch(f).then(r => r.text()), f.split('/').pop(), k);
  shown = items[0].k; await run();
}
function fail(m) { $('error').textContent = m; $('error').hidden = !m; }
function empty() { turn++; out = picked = example = shown = null; items = []; elements = ''; fail(''); draw(); $('answer').innerHTML = '<p class="state">Ready</p><h2>Add a measurement</h2>'; }

// ------------------------------------------------ the answer
let turn = 0;
async function run() {
  const me = ++turn; fail(''); draw();
  $('answer').innerHTML = '<p class="state" id="got">Comparing</p><i class="m" id="prog"></i>';
  const r = {}, el = new Set(elements.match(/[A-Z][a-z]?/g) || []), o = { elements: el.size ? el : null };
  for (const i of items) try {
    const L = await library(i.k); if (me !== turn) return;
    if (i.k === 'xrd') { i.q = E.observed(i.x, i.y, i.wave); r.xrd = L.identify(i.q, o); } else { i.q = L.prepare(i.x, i.y, i.kind); r[i.k] = L.identify(i.q, o); }
    i.lib = L;
  } catch (e) { i.q = null; fail(`${LABEL[i.k]}: ${e.message}`); }
  if (me !== turn) return;
  const a = r.infrared, b = r.raman; let f = null;
  if (a && b) { const t = await fused(), L = k => items.find(i => i.k === k).lib; if (me !== turn) return; f = E.together(a, b, L('infrared'), L('raman'), t); }
  out = decide(r, f); picked = out.rows[0] || null; draw(); panel();
}
const cap = s => s[0].toUpperCase() + s.slice(1);
function decide(r, f) {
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
  } else if (one?.answer) set('Identified', nice(one.answer), f ? 'Infrared and Raman agree.' : 'Network and library search agree.', taught, pattern);
  else if (one) {
    const unlike = s.every(q => q.nearer || q.novel), xi = items.find(i => i.k === 'xrd'), joint = x && E.withPattern(s.find(q => q.channel === 'raman') || s[0], xi.q, xi.lib);
    if (joint?.some(c => c.pattern)) {
      const t = joint[0], both = t.spectrum === 1 && t.place === 1;
      set('Shortlist', both ? cap(t.name) : 'No single match', both ? 'First by spectrum and first by pattern.' : 'Spectrum and pattern put different materials first.', { title: 'Spectrum and pattern', unit: 'Rank in each', rows: joint.slice(0, 6).map(c => ({ kind: 'file', name: c.name, formula: c.formula, k: c.pattern?.k, stretch: c.pattern?.stretch, w: 2 / (c.spectrum + c.place), say: `${c.spectrum} / ${c.place}` })) }, taught, pattern);
    } else if (unlike) set(file.rows.length ? 'Shortlist' : 'No match', file.rows.length ? 'No single match' : 'Nothing on file is close', file.rows.length ? 'Closer to other materials on file than to the taught ones.' : '', file, pattern, taught);
    else set('Shortlist', 'No single match', cap((f || s[0]).why) + '.', taught, file, pattern);
    const mineral = unlike && file.rows[0]?.formula;
    if (!x && (mineral || f)) d.next = 'Next: powder XRD, if this is a mineral or salt.';
    else if (!f && !x) d.next = `Next: ${s[0].channel === 'infrared' ? 'Raman' : 'infrared'} on the same sample.`;
    else if (!elements) d.next = 'Next: enter the known elements.';
  } else {
    set(x.answer ? 'Identified' : x.ranked[0]?.fits ? 'Shortlist' : 'No match', x.answer ? nice(x.answer) : x.ranked[0]?.fits ? 'No single match' : 'No structure fits', x.answer ? 'Pattern and elements leave one phase.' : cap(x.why) + '.', pattern);
    if (!x.answer) d.next = elements ? 'Next: Raman on the same sample.' : 'Next: enter the known elements.';
  }
  d.rows = d.lists.flatMap(l => l.rows); return d;
}
function panel() {
  let n = 0;
  $('answer').innerHTML = `<p class="state">${esc(out.state)}</p><h2>${esc(out.head)}</h2><p class="why">${esc(out.why)}</p>` + out.lists.map(l => `<div class="cap"><h3>${esc(l.title)}</h3><span>${esc(l.unit)}</span></div>` + l.rows.map(r => `<button class="row" data-n="${n++}"><span>${esc(r.kind === 'taught' ? nice(r.name) : cap(r.name))}${r.formula && tokens(r.formula) !== tokens(r.name) ? ` <small>${esc(r.formula)}</small>` : ''}</span><i class="m" style="--w:${Math.min(100, 100 * r.w)}%"></i><span>${esc(r.say)}</span></button>`).join('')).join('')
    + (out.rows.length ? `<div class="next"><p>${esc(out.next)}</p><button id="save">Export CSV</button></div>` : '');
  $('answer').querySelectorAll('.row').forEach(b => { b.onclick = () => { picked = out.rows[+b.dataset.n]; if (picked.only) shown = picked.only; else if (picked.kind === 'xrd') shown = 'xrd'; else if (shown === 'xrd' && picked.k === undefined) shown = items.find(i => i.k !== 'xrd').k; mark(); draw(); }; });
  if ($('save')) $('save').onclick = () => {
    const q = v => `"${String(v ?? '').replace(/^(?=[=+@-])/, "'").replace(/"/g, '""')}"`, rows = [['Result', out.state, out.head], ['Files', ...items.map(i => `${LABEL[i.k]}: ${i.name}`)], ['List', 'Material', 'Formula', 'Measure', 'Value'], ...out.lists.flatMap(l => l.rows.map(r => [l.title, r.name, r.formula, l.unit, r.say]))];
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\ufeff' + rows.map(r => r.map(q).join(',')).join('\r\n')], { type: 'text/csv' })); a.download = 'material-identification.csv'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  mark();
}
const mark = () => $('answer').querySelectorAll('.row').forEach(b => b.setAttribute('aria-pressed', out.rows[+b.dataset.n] === picked));

// ------------------------------------------------ slots
function slots() {
  const opt = (v, now) => v.map(([k, l]) => `<option value="${k}"${String(k) === String(now) ? ' selected' : ''}>${l}</option>`).join('');
  $('slots').innerHTML = KINDS.map(k => {
    const i = items.find(q => q.k === k);
    if (!i) return `<div class="slot empty" data-k="${k}"><h3>${LABEL[k]}</h3><p>Drop a file here</p><div><button class="choose" id="choose-${k}">Choose file</button></div></div>`;
    const set = k === 'infrared' ? `<select class="kind" id="kind" aria-label="Signal">${opt([['auto', 'Detect signal'], ['absorbance', 'Absorbance'], ['transmittance', 'Transmittance']], i.kind)}</select>` : k === 'xrd' ? `<select class="wave" id="wave" aria-label="X-ray tube">${opt([[1.54184, 'Cu tube'], [1.79026, 'Co tube'], [.71073, 'Mo tube'], [2.291, 'Cr tube'], [1.93735, 'Fe tube']], i.wave)}</select>` : '';
    return `<div class="slot${k === shown ? ' on' : ''}" data-k="${k}"><h3>${LABEL[k]}</h3><button class="drop" id="drop-${k}" aria-label="Remove ${LABEL[k]} file">×</button><p>${esc(i.name)}</p><div>${set}${items.length > 1 ? `<button class="view" id="view-${k}" aria-pressed="${k === shown}">View</button>` : ''}</div></div>`;
  }).join('') + `<div class="slot"><label for="elements">Known elements</label><p>Optional</p><div><input id="elements" placeholder="Fe, O, S" autocomplete="off" value="${esc(elements)}"></div></div>`;
  $('slots').querySelectorAll('.slot[data-k]').forEach(b => {
    const k = b.dataset.k, i = items.find(q => q.k === k), on = (c, e, f) => { const q = b.querySelector('.' + c); if (q) q[e] = f; };
    on('choose', 'onclick', () => { want = k; $('file').click(); }); on('kind', 'onchange', e => { i.kind = e.target.value; run(); }); on('wave', 'onchange', e => { i.wave = +e.target.value; run(); });
    on('view', 'onclick', () => { shown = k; draw(); }); on('drop', 'onclick', () => { items = items.filter(q => q !== i); example = null; shown = items[0]?.k; items.length ? run() : empty(); });
  });
  $('elements').onchange = e => { elements = e.target.value; if (items.length) run(); };
  $('examples').querySelectorAll('button').forEach((b, i) => b.setAttribute('aria-pressed', i === example));
}

// ------------------------------------------------ the plot: the sample above, the reference mirrored below
function reference(i) {
  if (!picked || !out || !i.lib) return null;
  if (i.k === 'xrd') return picked.k === undefined ? null : { sticks: i.lib.lines(picked.k, picked.stretch || 0), who: `${cap(picked.name)}, simulated` };
  const r = out.r[i.k]; if (!r) return null;
  const c = picked.kind === 'taught' ? r.ranked.find(q => q.name === picked.name) : r.onFile.find(q => q.name === picked.name);
  return c && c.record !== undefined ? { ...i.lib.curve(c.record), who: picked.kind === 'taught' ? nice(picked.name) : cap(picked.name) } : null;
}
function draw() { slots(); plot(); }
function plot() {
  const i = items.find(q => q.k === shown) || items[0], svg = $('plot'); $('bands').innerHTML = ''; $('caption').textContent = ''; $('refname').textContent = ''; $('plotname').textContent = i ? LABEL[i.k] : 'Spectrum';
  if (!i || !i.q) { svg.innerHTML = ''; return; }
  const W = svg.clientWidth, H = svg.clientHeight; if (!W) return;
  const mid = (H - 8) / 2, h = mid - 26, ref = reference(i); let s = '', X, tick = [];
  const path = (xs, ys, sign, top) => { let p = '', pen = false; for (let j = 0; j < xs.length; j++) { if (ys[j] === null) { pen = false; continue; } p += (pen ? 'L' : 'M') + xs[j].toFixed(1) + ' ' + (mid - sign * ys[j] / top * h).toFixed(1); pen = true; } return p; };
  if (i.k === 'xrd') {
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
  s += `<line x1="0" x2="${W}" y1="${mid}" y2="${mid}"/>` + tick.map(([x, v]) => `<text x="${Math.min(W - 16, Math.max(14, x))}" y="${H - 3}" text-anchor="middle">${v}</text>`).join('');
  svg.innerHTML = s; $('refname').textContent = ref ? ref.who : '';
  $('caption').innerHTML = (i.k === 'xrd' ? '°2θ, Cu Kα' : 'cm⁻¹, background removed') + (ref?.source ? `. Reference: ${credit(ref.source)}` : picked && !ref ? `. No ${LABEL[i.k]} reference for ${esc(nice(picked.name))}` : '');
}
const short = s => { const a = String(s.authors || '').split(';').map(v => v.trim()).filter(Boolean); return a.length > 2 ? `${a[0]} and others` : a.join(' and ') || s.title; };
const link = (s, t) => /^https:\/\//.test(s.url) ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(t)}</a>` : esc(t), plain = l => String(l).replace(/^CC-BY/, 'CC BY').replace(/^(CC BY(?:-\w\w)*)-(\d)/, '$1 $2').replace('CC0-1.0', 'CC0 1.0').replace('NC-authors-terms', "Non-commercial, authors' terms").replace('OTHER-OPEN', 'Unclear');
const credit = s => `${link(s, short(s))}, ${esc(plain(s.licence))}`;

// ------------------------------------------------ performance
const label = t => { t.querySelectorAll('tbody tr').forEach(r => [...r.cells].forEach((c, i) => { c.dataset.l = t.rows[0].cells[i].textContent; })); };
function performance_(S) {
  const I = S.infrared, R = S.raman, T = S.together, X = S.xrd, soft = p => v(p).replace(' low', ''), v = p => p === null ? '<span>None</span>' : `<span class="v"><b>${whole(p)}</b><i class="m${p < .6 ? ' low' : ''}" style="--w:${100 * p}%"></i></span>`;
  const table = (id, head, rows) => { $(id).innerHTML = `<thead><tr>${head.map(h => `<th>${h}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map((c, i) => `<td>${i ? (typeof c === 'number' || c === null ? v(c) : c) : `${c[0]}<small>${c[1]}</small>`}</td>`).join('')}</tr>`).join('')}</tbody>`; label($(id)); };
  $('figures').innerHTML = [[I.first, 'Infrared alone, taught materials, right one first'], [R.first, 'Raman alone, taught materials, right one first'], [T.together, `Infrared and Raman together, ${T.materials} plastics, right one first`], [T.right_when_named, 'Names that were right, infrared and Raman together']].map(([p, t]) => `<div><b>${whole(p)}</b><span>${t}</span></div>`).join('');
  const m = q => `${q.minerals.minerals} minerals, ${q.minerals.spectra} spectra, ${q.minerals.among} names on file`;
  table('one', ['Input', 'Right one first', 'In first five', 'Gives a name', 'Name is right'], [
    [['Infrared', `Taught materials, ${num(I.records)} spectra, ${I.laboratories} data sets`], I.first, I.five, soft(I.named), I.right_when_named],
    [['Raman', `Taught materials, ${num(R.records)} spectra, ${R.laboratories} data sets`], R.first, R.five, soft(R.named), R.right_when_named],
    [['Infrared, minerals', m(I)], I.minerals.first, I.minerals.five, null, '–'], [['Raman, minerals', m(R)], R.minerals.first, R.minerals.five, null, '–'],
    [['Powder XRD', `Minerals and compounds, ${X.lines.patterns} patterns`], X.lines.first, X.lines.five, null, '–'],
    [['Powder XRD and elements', `The same ${X.elements.patterns} patterns`], X.elements.first, X.elements.five, soft(X.elements.named / X.elements.patterns), X.elements.right / X.elements.named]]);
  const g = q => `${q.minerals.pattern.minerals} minerals, ${q.minerals.pattern.cases} cases`, two = (n, t, a, b, five, named, right) => [[n, t], a, b, five, named, right];
  table('two', ['Input', 'One alone, first', 'Both, first', 'Both, in first five', 'Gives a name', 'Name is right'], [
    two('Infrared, then Raman', `${T.materials} plastics, ${num(T.cases)} cases`, T.infrared, T.together, T.five, T.named, T.right_when_named), two('Raman, then infrared', 'The same cases', T.raman, T.together, T.five, T.named, T.right_when_named),
    two('Raman, then powder XRD', g(R), R.minerals.pattern.first_alone, R.minerals.pattern.first, R.minerals.pattern.five, null, '–'), two('Infrared, then powder XRD', g(I), I.minerals.pattern.first_alone, I.minerals.pattern.first, I.minerals.pattern.five, null, '–')]);
  table('strange', ['Input', 'Wrongly given a name', 'Spectra'], [[['Infrared', 'Should give a shortlist'], `<b>${whole(I.unknown_named)}</b>`, num(I.unknown)], [['Raman', 'Should give a shortlist'], `<b>${whole(R.unknown_named)}</b>`, num(R.unknown)]]);
  table('full', ['Input', 'First, this model', 'First, full model', 'Named, this model', 'Named, full model'], [[['Infrared', `${num(I.same_records)} spectra`], I.first_same, I.first_full, soft(I.named_same), soft(I.named_full)], [['Raman', `${num(R.same_records)} spectra`], R.first_same, R.first_full, soft(R.named_same), soft(R.named_full)]]);
  $('materials').innerHTML = [['Infrared', I], ['Raman', R]].map(([h, q]) => `<div><h4>${h}</h4>${q.materials.map(m => `<div class="line"><span>${esc(nice(m.name))}<small>${num(m.records)} ${m.records === 1 ? 'spectrum' : 'spectra'}, ${m.laboratories} data ${m.laboratories === 1 ? 'set' : 'sets'}</small></span><i class="m${m.first < .6 ? ' low' : ''}" style="--w:${100 * m.first}%"></i><b>${whole(m.first)}</b></div>`).join('')}</div>`).join('');
}

// ------------------------------------------------ sources
function sources(D, count) {
  let k = 'infrared';
  const inModel = k => D[k].filter(s => s.use === 'Model'), all = new Set([...inModel('infrared'), ...inModel('raman')].map(s => s.id));
  $('model').innerHTML = [['Infrared', `${num(count.infrared)} spectra from ${inModel('infrared').length} data sets`], ['Raman', `${num(count.raman)} spectra from ${inModel('raman').length} data sets`], ['Powder XRD', `${num(count.xrd)} crystal structures. Their lines are simulated.`], ['Licences', 'Only data that anyone may share with credit: CC0, CC BY, ODC-By and Apache.'], ['Examples', 'The examples come from laboratories that are not in the model.']].map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join('');
  const ABOUT = { infrared: () => `${all.size} data sets in all supply infrared or Raman spectra to the model. Records are the spectra each source holds; the model may use fewer.`, raman: () => ABOUT.infrared(), xrd: () => 'The library holds lines simulated from the crystal structures in three databases and one published polyethylene cell. The measured patterns were used only to test it.' };
  const put = () => {
    const q = $('find').value.trim().toLowerCase(), u = $('use').value, rows = D[k].filter(s => (!u || s.use === u) && (!q || `${s.authors} ${s.title} ${s.licence} ${plain(s.licence)}`.toLowerCase().includes(q)));
    $('tech').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === k)); $('about').textContent = ABOUT[k]();
    $('list').tBodies[0].innerHTML = rows.map(s => `<tr><td>${link(s, s.title)}</td><td>${esc(String(s.authors).split(';').map(a => a.trim()).join('; '))}</td><td>${esc(cap(plain(s.licence)))}</td><td class="n">${num(s.n)}</td><td>${esc(s.use)}${s.why ? `<small>${esc(cap(s.why))}</small>` : ''}</td></tr>`).join('') || '<tr><td colspan="5">No source matches</td></tr>'; label($('list'));
  };
  const uses = () => { $('use').innerHTML = '<option value="">All</option>' + [...new Set(D[k].map(s => s.use))].map(u => `<option>${esc(u)}</option>`).join(''); };
  $('tech').innerHTML = KINDS.map(t => `<button data-k="${t}" id="tech-${t}">${LABEL[t]} (${D[t].length})</button>`).join('');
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
$('clear').onclick = empty;
const over = t => document.querySelectorAll('.slot').forEach(s => s.classList.toggle('over', !!t && s === t)), at = e => e.target.closest?.('.slot[data-k]');
addEventListener('dragover', e => { e.preventDefault(); over(at(e)); }); addEventListener('dragleave', e => { if (!e.relatedTarget) over(null); });
addEventListener('drop', e => { e.preventDefault(); const k = at(e)?.dataset.k; over(null); if (e.dataTransfer.files.length) { if ($('identify').hidden) { location.hash = '#identify'; } take([...e.dataTransfer.files], k); } });
$('examples').innerHTML = '<span>Examples</span>' + EXAMPLES.map((e, i) => `<button id="example-${i}">${esc(e.say)}</button>`).join(''); $('examples').querySelectorAll('button').forEach((b, i) => { b.onclick = () => show(i); });
let wide = 0; const resize = new ResizeObserver(() => { const w = $('plot').clientWidth; if (w && w !== wide) { wide = w; plot(); } }); resize.observe($('plot'));
const json = f => fetch(f).then(r => { if (!r.ok) throw Error(f); return r.json(); });
const hot = window.claude?.hot, start = async d => {
  page(); draw();
  const scores = json('data/scores.json').then(performance_).catch(() => { $('figures').textContent = 'The figures did not load. Reload the page.'; });
  const list = json('data/sources.json').then(async D => { const [a, b] = await Promise.all([describe('infrared'), describe('raman')]); sources(D, { infrared: a.spectra, raman: b.spectra, xrd: D.xrd.filter(s => s.use === 'Model').reduce((n, s) => n + s.n, 0) }); }).catch(() => { $('about').textContent = 'The list did not load. Reload the page.'; });
  try { if (d?.items?.length) { elements = d.elements || ''; example = d.example ?? null; for (const i of d.items) { add(i.text, i.name, i.k); Object.assign(items[items.length - 1], { kind: i.kind, wave: i.wave }); } await run(); } else await show(0); } catch (e) { $('answer').innerHTML = '<p class="state">Not loaded</p><h2>Reload the page</h2>'; fail(e.message); }
  await Promise.all([scores, list]);
};
hot?.snapshot?.(() => ({ items: items.map(({ name, text, k, kind, wave }) => ({ name, text, k, kind, wave })), elements, example }));
hot?.ready ? hot.ready(start) : start(hot?.data);
}
