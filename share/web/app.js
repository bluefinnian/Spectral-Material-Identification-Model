{
const $ = id => document.getElementById(id), E = Engine;
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const LABEL = { infrared: 'Infrared', raman: 'Raman', xrd: 'Powder XRD' };
const FULL = { ABS: 'ABS', ASA: 'ASA', EVA: 'EVA (ethylene-vinyl acetate)', EVOH: 'EVOH', PA: 'Nylon (PA)', PAN: 'Polyacrylonitrile (PAN)', PBAT: 'PBAT', PBT: 'PBT', PC: 'Polycarbonate (PC)', PE: 'Polyethylene (PE)', PEG: 'PEG', PEI: 'PEI', PET: 'PET (polyester)', PHB: 'PHB', PLA: 'PLA', PMMA: 'PMMA (acrylic glass)', POM: 'POM (acetal)', PP: 'Polypropylene (PP)', PS: 'Polystyrene (PS)', PTFE: 'PTFE', PU: 'Polyurethane (PU)', PVA: 'PVA (polyvinyl alcohol)', PVC: 'PVC', PVDF: 'PVDF', SAN: 'SAN' };
const nice = n => FULL[n] || String(n)[0].toUpperCase() + String(n).slice(1);
const tokens = f => String(f).split(' ').sort().join(' ');
const pc = p => p > .99 ? 'over 99 %' : p < .01 ? 'under 1 %' : Math.round(100 * p) + ' %', whole = p => Math.round(100 * p) + ' %';
const EXAMPLES = [
  { say: 'White 3D-printed part', files: [['examples/printed_part_infrared.txt', 'infrared'], ['examples/printed_part_raman.txt', 'raman']], truth: 'The maker sold it as ABS. Both spectra are of one printed part.' },
  { say: 'White lithium salt', files: [['examples/lithium_salt_raman.txt', 'raman'], ['examples/lithium_salt_xrd.txt', 'xrd']], truth: 'The source says lithium carbonate, whose mineral is zabuyelite. Both measurements are of one sample.' },
  { say: 'Sulfate mineral', files: [['examples/sulfate_mineral_raman.txt', 'raman']], truth: 'The source says gypsum.' }];
let items = [], shown = null, picked = null, example = null, scores = null, elements = '', out = null;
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
    const m = await describe(k), b = await bytes(`data/${m.pack.file}`, m.pack.bytes, (p, n) => { const i = $('bar'); if (i) { i.firstChild.style.width = 100 * p + '%'; $('got').textContent = `${LABEL[k]} library: ${(n / 1e6).toFixed(1)} of ${(m.pack.bytes / 1e6).toFixed(1)} MB`; } });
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
async function take(files) {
  const was = { items, example, elements, shown }, bad = [];
  if (example !== null) { items = []; example = null; elements = ''; }
  for (const f of files) try {
    const b = new Uint8Array(await f.arrayBuffer()), le = b[0] === 255 && b[1] === 254, be = b[0] === 254 && b[1] === 255;
    add(new TextDecoder(le ? 'utf-16le' : be ? 'utf-16be' : 'utf-8').decode(b), f.name);
  } catch (e) { bad.push(`${f.name}: ${e.message}`); }
  if (files.length === bad.length) ({ items, example, elements, shown } = was); else await run();
  if (bad.length) fail(bad.join(' '));
}
async function show(i, n) {
  const e = EXAMPLES[i]; items = []; example = i; elements = '';
  for (const [f, k] of e.files.slice(0, n)) add(await fetch(f).then(r => r.text()), f.split('/').pop(), k);
  shown = items[0].k; await run();
}
function fail(m) { $('error').textContent = m; $('error').hidden = !m; }

// ------------------------------------------------ the answer
let turn = 0;
async function run() {
  const me = ++turn; fail(''); draw();
  $('answer').innerHTML = '<p id="got">Comparing…</p><div id="bar"><i></i></div>';
  const r = {}, el = new Set(elements.match(/[A-Z][a-z]?/g) || []), o = { elements: el.size ? el : null };
  for (const i of items) try {
    const L = await library(i.k); if (me !== turn) return;
    if (i.k === 'xrd') { i.q = E.observed(i.x, i.y, i.wave); r.xrd = L.identify(i.q, o); } else { i.q = L.prepare(i.x, i.y, i.kind); r[i.k] = L.identify(i.q, o); }
    i.lib = L; i.bad = null;
  } catch (e) { i.bad = e.message; i.q = null; fail(`${LABEL[i.k]}: ${e.message}`); }
  if (me !== turn) return;
  const a = r.infrared, b = r.raman; let f = null;
  if (a && b) { const t = await fused(), L = k => items.find(i => i.k === k).lib; if (me !== turn) return; f = E.together(a, b, L('infrared'), L('raman'), t); }
  out = decide(r, f); picked = out.rows[0] || null; draw(); panel();
}
function decide(r, f) {
  const s = [r.infrared, r.raman].filter(Boolean), one = f || s[0], x = r.xrd, d = { r, f, rows: [], lists: [] };
  const taught = one && { title: 'Materials it was taught', rows: one.ranked.slice(0, 5).map(c => ({ kind: 'taught', name: c.name, w: c.p, say: pc(c.p) })) };
  const sum = new Map(); for (const q of s) for (const c of q.onFile) { const v = sum.get(c.name) || { ...c, likeness: 0 }; v.likeness += c.likeness / s.length; sum.set(c.name, v); }
  const file = s.length && { title: 'Also on file, by likeness only', note: 'Looked up by comparing curves. 1.00 would be an identical curve. It never gives a name this way.', rows: [...sum.values()].sort((a, b) => b.likeness - a.likeness).slice(0, 5).map(c => ({ kind: 'file', name: c.name, formula: c.formula, w: c.likeness, say: c.likeness.toFixed(2) })) };
  const pattern = x && { title: 'Crystal structures that fit the pattern', note: x.ranked[0]?.fits ? 'Compared with simulated lines. Longer bars fit better.' : 'Compared with simulated lines. None fits well enough to rely on.', rows: x.ranked.slice(0, 5).map(c => ({ kind: 'xrd', name: c.name, formula: c.formula, k: c.k, stretch: c.stretch, w: Math.max(0, c.odds / Math.max(x.ranked[0].odds, x.need)), say: c.odds.toFixed(0) })) };
  if (!one && !x) return Object.assign(d, { head: 'That file could not be compared', text: 'See the message beside the plot.' });
  if (f?.conflict) Object.assign(d, { head: 'The measurements disagree', text: Object.entries(f.conflict.say).map(([k, v]) => `${LABEL[k]} says ${v.map(nice).join(' or ')}`).join('; ') + `. Check that both are the same sample, then repeat the ${LABEL[f.conflict.repeat]} measurement.`, lists: s.map(q => ({ title: `${LABEL[q.channel]} alone`, rows: q.ranked.slice(0, 3).map(c => ({ kind: 'taught', name: c.name, w: c.p, say: pc(c.p), only: q.channel })) })) });
  else if (one?.answer) {
    const why = f ? 'Infrared and Raman together leave one clear material.' : 'One material is left, both methods agree on it, and nothing else on file is closer.';
    Object.assign(d, { named: true, head: nice(one.answer), text: why, lists: [taught, pattern].filter(Boolean), next: x ? 'The pattern was not used here: its library holds almost no plastics.' : '' });
  } else if (one) {
    const unlike = s.every(q => q.nearer || q.novel), joint = x && E.withPattern(s.find(q => q.channel === 'raman') || s[0], items.find(i => i.k === 'xrd').q, items.find(i => i.k === 'xrd').lib);
    if (joint?.some(c => c.pattern)) {
      const j = { title: 'Spectrum and pattern together', note: 'Ordered by the sum of the two ranks. The first number is the place by spectrum, the second the place by pattern.', rows: joint.slice(0, 6).map(c => ({ kind: 'file', name: c.name, formula: c.formula, k: c.pattern?.k, stretch: c.pattern?.stretch, w: 2 / (c.spectrum + c.place), say: `${c.spectrum} / ${c.place}` })) }, t = joint[0], both = t.spectrum === 1 && t.place === 1;
      Object.assign(d, { head: both ? `Most likely ${t.name}` : 'A shortlist, no name', text: both ? 'It comes first by spectrum and first by pattern. That is strong support, but a lookup never counts as a name here.' : 'The spectrum and the pattern do not both put the same mineral first.', lists: [j, taught, pattern] });
    } else {
      const none = unlike && !file.rows.length;
      Object.assign(d, { head: none ? 'Nothing matches' : 'A shortlist, no name', text: none ? 'The sample resembles nothing in the library closely enough.' : unlike ? 'It is closer to something on file than to the materials the model was taught, so the model gives no name.' : f ? `${f.why[0].toUpperCase()}${f.why.slice(1)}.` : `${s[0].why[0].toUpperCase()}${s[0].why.slice(1)}.`, lists: (unlike ? [file, pattern, taught] : [taught, file, pattern]).filter(q => q && q.rows.length) });
    }
  } else Object.assign(d, { head: x.answer ? nice(x.answer) : x.ranked[0]?.fits ? 'A shortlist, no name' : 'No structure fits', text: x.answer ? 'The pattern and the elements you gave leave one clear phase.' : `${x.why[0].toUpperCase()}${x.why.slice(1)}.`, named: !!x.answer, lists: [pattern].filter(q => q.rows.length) });
  if (!d.next && scores && !d.named) {
    const S = scores, mineral = s.length && s.every(q => q.nearer || q.novel) && d.lists[0].rows[0]?.formula;
    d.next = !one ? 'Type the elements below if you know them, or add a Raman spectrum of the same sample.' : f?.conflict ? '' : f ? (x ? '' : 'If the sample is a mineral or a salt, add its powder pattern.')
      : mineral && !x ? `If it is a mineral or a salt, add its powder pattern. In tests on ${S[s[0].channel].minerals.pattern.minerals} minerals, that raised the right one coming first from ${whole(S[s[0].channel].minerals.pattern.first_alone)} to ${whole(S[s[0].channel].minerals.pattern.first)}.`
      : !x ? `Add ${s[0].channel === 'infrared' ? 'a Raman' : 'an infrared'} spectrum of the same sample. In tests on ${S.together.materials || 11} plastics, the right one came first in ${whole(S.together.together)} of cases with both, against ${whole(S.together[s[0].channel])} with ${LABEL[s[0].channel]} alone.` : '';
  }
  d.rows = d.lists.flatMap(l => l.rows); return d;
}
function panel() {
  const e = example !== null && EXAMPLES[example], more = e && items.length < e.files.length;
  let n = 0;
  $('answer').innerHTML = `<h2>${esc(out.head)}</h2><p>${esc(out.text)}</p>` + out.lists.map(l => `<h3>${esc(l.title)}</h3>${l.note ? `<small>${esc(l.note)}</small>` : ''}` + l.rows.map(r => `<button class="row" data-n="${n++}"><span>${esc(r.kind === 'taught' ? nice(r.name) : r.name)}${r.formula && tokens(r.formula) !== tokens(r.name) ? ` <small>${esc(r.formula)}</small>` : ''}</span><i style="--w:${Math.min(100, 100 * r.w)}%"></i><span>${esc(r.say)}</span></button>`).join('')).join('')
    + (out.next || more ? `<div class="next">${out.next ? `<p>${esc(out.next)}</p>` : ''}${more ? `<button id="more">Add its ${LABEL[e.files[items.length][1]]} ${e.files[items.length][1] === 'xrd' ? 'pattern' : 'spectrum'}</button>` : ''}</div>` : '')
    + (e ? `<p style="margin-top:16px"><small>Worked example. ${esc(e.truth)}</small></p>` : '')
    + `<label for="elements">Elements you know are in it, if any (narrows minerals and patterns)<input type="text" id="elements" placeholder="Fe, O, S" value="${esc(elements)}"></label>`;
  $('answer').querySelectorAll('.row').forEach(b => { b.onclick = () => { picked = out.rows[+b.dataset.n]; if (picked.only) shown = picked.only; else if (picked.kind === 'xrd') shown = 'xrd'; else if (shown === 'xrd' && picked.k === undefined) shown = items.find(i => i.k !== 'xrd').k; mark(); draw(); }; });
  if ($('more')) $('more').onclick = () => show(example, items.length + 1);
  $('elements').onchange = v => { elements = v.target.value; run(); };
  mark();
}
const mark = () => $('answer').querySelectorAll('.row').forEach(b => b.setAttribute('aria-pressed', out.rows[+b.dataset.n] === picked));

// ------------------------------------------------ the plot: the sample above, the reference mirrored below
function reference(i) {
  if (!picked || !out || !i.lib) return null;
  if (i.k === 'xrd') return picked.k === undefined ? null : { sticks: i.lib.lines(picked.k, picked.stretch || 0), who: `simulated lines of ${picked.name}` };
  const r = out.r[i.k]; if (!r) return null;
  const c = picked.kind === 'taught' ? r.ranked.find(q => q.name === picked.name) : r.onFile.find(q => q.name === picked.name);
  return c && c.record !== undefined ? { ...i.lib.curve(c.record), likeness: c.likeness, who: picked.kind === 'taught' ? nice(picked.name) : picked.name } : null;
}
function draw() {
  $('items').innerHTML = items.map((i, n) => `<div class="item"><b>${esc(i.name)}</b><select data-n="${n}" class="k" id="k${n}" aria-label="Technique">${Object.entries(LABEL).map(([k, l]) => `<option value="${k}"${k === i.k ? ' selected' : ''}>${l}</option>`).join('')}</select>`
    + (i.k === 'infrared' ? `<select data-n="${n}" class="kind" id="kind${n}" aria-label="Signal">${[['auto', 'Signal: detect'], ['absorbance', 'Absorbance'], ['transmittance', 'Transmittance']].map(([k, l]) => `<option value="${k}"${k === i.kind ? ' selected' : ''}>${l}</option>`).join('')}</select>` : '')
    + (i.k === 'xrd' ? `<select data-n="${n}" class="wave" id="wave${n}" aria-label="X-ray tube">${[[1.54184, 'Cu tube'], [1.79026, 'Co tube'], [.71073, 'Mo tube'], [2.29100, 'Cr tube'], [1.93735, 'Fe tube']].map(([k, l]) => `<option value="${k}"${k === i.wave ? ' selected' : ''}>${l}</option>`).join('')}</select>` : '')
    + (items.length > 1 ? `<button class="show" data-n="${n}" aria-pressed="${i.k === shown}">Plot</button>` : '') + `<button class="drop" data-n="${n}" aria-label="Remove ${esc(i.name)}">Remove</button></div>`).join('');
  const on = (c, f) => $('items').querySelectorAll('.' + c).forEach(e => { e[e.tagName === 'SELECT' ? 'onchange' : 'onclick'] = () => f(items[+e.dataset.n], e.value); });
  on('k', (i, v) => { items = items.filter(q => q === i || q.k !== v); i.k = v; i.q = i.lib = null; shown = v; run(); }); on('kind', (i, v) => { i.kind = v; run(); }); on('wave', (i, v) => { i.wave = +v; run(); });
  on('show', i => { shown = i.k; draw(); }); on('drop', i => { items = items.filter(q => q !== i); example = null; shown = items[0]?.k; if (items.length) run(); else { turn++; out = null; picked = null; fail(''); draw(); $('answer').innerHTML = '<h2>Drop in a file</h2><p>The most likely materials will be listed here.</p>'; } });
  const i = items.find(q => q.k === shown) || items[0], svg = $('plot'); $('bands').innerHTML = ''; $('caption').textContent = '';
  if (!i || !i.q) { svg.innerHTML = ''; return; }
  const W = svg.clientWidth, H = svg.clientHeight, mid = H / 2, h = mid - 26, ref = reference(i); let s = '', X, tick = [];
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
      for (const b of got) { const x = X(b.found); s = `<line class="band-line" x1="${x}" x2="${x}" y1="18" y2="${mid}"/>` + s; if (used.every(u => Math.abs(u - x) > 38)) { used.push(x); s += `<text x="${Math.min(W - 16, Math.max(16, x))}" y="13" text-anchor="middle">${Math.round(b.found)}</text>`; } }
      if (all.length) $('bands').innerHTML = `<h3>${got.length} of ${all.length} known bands of ${esc(nice(picked.name))} are there</h3><ul>${got.slice(0, 6).map(b => `<li><b>${Math.round(b.found)} cm⁻¹</b><span>${esc(b.what)}</span></li>`).join('')}</ul>`;
    }
  }
  s += `<line class="axis" x1="0" x2="${W}" y1="${mid}" y2="${mid}"/>` + tick.map(([x, v]) => `<text x="${Math.min(W - 16, Math.max(14, x))}" y="${H - 3}" text-anchor="middle">${v}</text>`).join('');
  s += `<text class="lab-you" x="4" y="32">Your sample</text>` + (ref ? `<text class="lab-ref" x="4" y="${H - 24}">${esc(ref.who)}</text>` : ''); svg.innerHTML = s;
  const unit = i.k === 'xrd' ? 'Degrees 2θ for a copper tube.' : 'Wavenumber in cm⁻¹, background taken off, the empty middle left out.';
  $('caption').innerHTML = esc(unit) + (ref?.source ? ` Below: the closest open spectrum of ${esc(ref.who)}, by ${credit(ref.source)}.` : ref ? ' Below: simulated lines, not a measurement.' : picked && i.k !== 'xrd' ? ` ${esc(nice(picked.name))} is not on file for ${LABEL[i.k]}.` : '');
}
const short = s => { const a = String(s.authors || '').split(';').map(v => v.trim()).filter(Boolean); return a.length > 2 ? `${a[0]} and others` : a.join(' and ') || s.title; };
const credit = s => `${/^https:\/\//.test(s.url) ? `<a href="${esc(s.url)}">${esc(short(s))}</a>` : esc(short(s))} (${esc(s.licence)})`;

// ------------------------------------------------ scores and sources
function card(S) {
  const bar = (l, v) => `<div class="bar${v < .6 ? ' weak' : ''}"><span>${esc(l)}</span><i style="--w:${100 * v}%"></i><b>${whole(v)}</b></div>`, I = S.infrared, R = S.raman, T = S.together, n = v => v.toLocaleString('en');
  const g = (h, p, b) => `<div class="group"><div><h3>${h}</h3><p>${p}</p></div><div>${b}</div></div>`;
  $('scores').innerHTML = g('Plastics and other taught materials: right one first', `${n(I.records)} infrared spectra from ${I.laboratories} data sets, ${n(R.records)} Raman spectra from ${R.laboratories}. The pairs were put together from different specimens of the same plastic, ${T.materials || 11} plastics in all.`, bar('Infrared alone', I.first) + bar('Raman alone', R.first) + bar('Infrared on the paired plastics', T.infrared) + bar('Raman on the paired plastics', T.raman) + bar('Both together', T.together))
    + g('When it gives a name', `It named ${whole(I.named)} of the infrared and ${whole(R.named)} of the Raman spectra. The last two bars are its mistakes with strangers: how often it named a material it had never been taught, sometimes as a close relative.`, bar('Infrared names that were right', I.right_when_named) + bar('Raman names that were right', R.right_when_named) + bar('Infrared, stranger given a name', I.unknown_named).replace(' weak', '') + bar('Raman, stranger given a name', R.unknown_named).replace(' weak', ''))
    + g('Minerals, by Raman lookup', `${R.minerals.minerals} minerals, looked up among about ${R.minerals.among}. Each spectrum meets only spectra of other laboratories.`, bar('Right one first', R.minerals.first) + bar('In the first five', R.minerals.five))
    + g('Minerals, by infrared lookup', `${I.minerals.minerals} minerals among about ${I.minerals.among}. This is the weakest part: open infrared spectra of minerals are scarce.`, bar('Right one first', I.minerals.first) + bar('In the first five', I.minerals.five))
    + g('Minerals, with a powder pattern', `The pattern alone: ${S.xrd.lines.patterns} measured patterns against 77,901 simulated structures. Raman with a pattern: ${R.minerals.pattern.cases} assembled cases of ${R.minerals.pattern.minerals} minerals.`, bar('Pattern alone, first', S.xrd.lines.first) + bar('Pattern with the elements, first', S.xrd.elements.first) + bar('Raman, same cases, first', R.minerals.pattern.first_alone) + bar('Raman with a pattern, first', R.minerals.pattern.first));
  $('materials').innerHTML = [['Infrared', I], ['Raman', R]].map(([h, q]) => `<div><h4>${h}</h4>${q.materials.map(m => `<div class="bar${m.first < .6 ? ' weak' : ''}"><span>${esc(nice(m.name))}<small>${n(m.records)} spectra, ${m.laboratories} ${m.laboratories === 1 ? 'data set' : 'data sets'}</small></span><i style="--w:${100 * m.first}%"></i><b>${whole(m.first)}</b></div>`).join('')}</div>`).join('');
}
async function data(S) {
  const [a, b] = await Promise.all([describe('infrared'), describe('raman')]), all = new Map([...a.sources, ...b.sources].map(s => [s.id, s])), n = v => v.toLocaleString('en');
  $('data').innerHTML = `<div class="facts"><div><b>${n(a.spectra)}</b>open infrared spectra</div><div><b>${n(b.spectra)}</b>open Raman spectra</div><div><b>${all.size}</b>published data sets</div></div><p>Only spectra whose licence lets anyone share them, with credit, are in this model. Finn's full model also learned from spectra that may be used but not passed on. On the same held-out spectra this one puts the right material first ${whole(S.infrared.first_same)} of the time in infrared, against ${whole(S.infrared.first_full)} for the full model, and ${whole(S.raman.first_same)} against ${whole(S.raman.first_full)} in Raman. The cost shows in Raman, where it names ${whole(S.raman.named_same)} of spectra instead of ${whole(S.raman.named_full)}.</p><p>The diffraction lines are <strong>simulated</strong> from crystal structures in the Crystallography Open Database (CC0), JARVIS-DFT by Kamal Choudhary (CC BY 4.0) and opXRD by Daniel Hollarek and Pascal Friederich (CC BY 4.0).</p>`;
  const list = [...all.values()].sort((x, y) => String(x.title).localeCompare(y.title)), put = q => { $('sources').innerHTML = list.filter(s => !q || `${s.authors} ${s.title} ${s.licence}`.toLowerCase().includes(q)).map(s => `<p>${esc(s.authors || 'Authors not given')}. ${/^https:\/\//.test(s.url) ? `<a href="${esc(s.url)}">${esc(s.title)}</a>` : esc(s.title)}. ${esc(s.licence)}</p>`).join('') || '<p>No source matches.</p>'; };
  put(''); $('find').oninput = e => put(e.target.value.trim().toLowerCase());
}

// ------------------------------------------------ start
$('file').onchange = e => { take([...e.target.files]); e.target.value = ''; };
let over = 0;
addEventListener('dragenter', e => { e.preventDefault(); over++; $('drop').classList.add('over'); }); addEventListener('dragleave', () => { if (--over <= 0) { over = 0; $('drop').classList.remove('over'); } });
addEventListener('dragover', e => e.preventDefault()); addEventListener('drop', e => { e.preventDefault(); over = 0; $('drop').classList.remove('over'); if (e.dataTransfer.files.length) take([...e.dataTransfer.files]); });
$('examples').innerHTML = EXAMPLES.map((e, i) => `<button data-i="${i}">${esc(e.say)}</button>`).join(''); $('examples').querySelectorAll('button').forEach(b => { b.onclick = () => show(+b.dataset.i, 1).then(() => $('drop').scrollIntoView({ block: 'nearest' })); });
const resize = new ResizeObserver(() => draw()); resize.observe($('plot'));
const hot = window.claude?.hot, start = async d => {
  try { scores = await fetch('data/scores.json').then(r => r.json()); card(scores); data(scores).catch(() => { $('data').textContent = 'The list of sources did not load.'; }); } catch { $('scores').textContent = 'The scores did not load.'; }
  try { if (d?.items?.length) { elements = d.elements || ''; example = d.example ?? null; for (const i of d.items) { add(i.text, i.name, i.k); Object.assign(items[items.length - 1], { kind: i.kind, wave: i.wave }); } await run(); } else await show(0, 1); } catch (e) { $('answer').innerHTML = '<h2>The library did not load</h2><p>Reload the page to try again.</p>'; fail(e.message); }
};
hot?.snapshot?.(() => ({ items: items.map(({ name, text, k, kind, wave }) => ({ name, text, k, kind, wave })), elements, example }));
hot?.ready ? hot.ready(start) : start(hot?.data);
}
