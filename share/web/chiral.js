/* Mirror-image forms of a molecule, L or D. A hand port of ident/chiral.py: the same table, limits and refusals. */
(function (root) {
'use strict';
const SMALL = 5, SPREAD = .2, DEGREES = 2, MATCH = .8, GROUP = .9, WINDOW = { cd: [195, 260], vcd: [1000, 1800] };
const SETTLING = new Set(['WQZGKKKJIJFFOK', 'BJHIKXHVCXFQLS', 'SHZGCJCMOBCMKK', 'PYMYPHUHKUWMLA', 'GUBGYTABKSRVRQ']);      // sugars whose rotation drifts after dissolving
const FIX = /^(?:(?:\(?[+\-±]\)?|\((?:\d*[rs],?)+\)|[dl]{1,2}|[rs]|\([dl]\)|\((?:[+-])\))-|(?:dl|[dl]) |\([+-]\) ?)/;
const clip = (v, a, b) => Math.min(b, Math.max(a, v)), mean = v => v.reduce((a, b) => a + b, 0) / v.length, uniq = v => [...new Set(v)];
const even = v => { const f = Math.floor(v), d = v - f; return d > .5 || (d === .5 && f % 2) ? f + 1 : f; };
const percent = x => even(50 + 50 * clip(x, -1, 1)), sg = v => (v < 0 ? '−' : '+') + Math.abs(v).toFixed(1), and = v => v.join(' and ');
const no = (reason, more) => ({ answer: null, reason, ...more });
const block = k => k.slice(0, 14);

/** Two columns, x and a signed signal, sorted, with repeated x averaged. */
function readCurve(text) {
  const X = [];
  for (const line of text.split(/\r\n|\r|\n/)) {
    const t = line.trim(), q = (/[;\t]/.test(t) || !t.includes(',') ? t.split(/[;\t]\s*|\s+/) : t.split(/\s*,\s*/)).slice(0, 2).map(v => v.trim() === '' ? NaN : Number(v.replace(',', '.')));
    if (q.length === 2 && q.every(Number.isFinite)) X.push(q);
  }
  if (X.length < 10) throw Error('Fewer than ten rows with two numbers were found.');
  const at = new Map(); for (const [x, y] of X) { const v = at.get(x) || [0, 0]; v[0] += y; v[1]++; at.set(x, v); }
  const s = [...at].sort((a, b) => a[0] - b[0]); return { x: s.map(v => v[0]), y: s.map(([, v]) => v[0] / v[1]) };
}
function interp(v, x, y) { if (v <= x[0]) return y[0]; const n = x.length - 1; if (v >= x[n]) return y[n]; let a = 0, b = n; while (b - a > 1) { const m = (a + b) >> 1; if (x[m] <= v) a = m; else b = m; } return y[a] + (y[b] - y[a]) * (v - x[a]) / (x[b] - x[a]); }
const hand = f => (/^\(?([LDRS]|[+-])\)?(?:-|$)/.exec(f || '') || [])[1] || null;

class Chiral {
  constructor(m) { this.m = m; this.table = m.rotations; this.curves = m.curves; this.forms = [...m.rotations, ...m.curves].map(r => [r.name, r.key]); this.names = uniq(this.forms.map(([n]) => this.bare(n))).sort(); this.blocks = new Set(this.forms.map(([, k]) => block(k))); }
  axis(kind) { const [lo, hi, d] = this.m.axis[kind]; return Array.from({ length: Math.round((hi - lo) / d) + 1 }, (_, i) => lo + i * d); }
  /** 'L-(+)-Alanine' -> 'alanine' */
  bare(name) { let t = String(name).trim().toLowerCase().replace(/−/g, '-').replace('mirror image of ', '').replace(/[_\s]+/g, ' '); for (;;) { const u = t.replace(FIX, ''); if (u === t) return this.m.codes[t] || t; t = u; } }
  resolve(text) {
    const t = text.trim();
    if (/^[A-Z]{14}(-[A-Z]{10}-[A-Z])?$/.test(t)) { const h = this.forms.find(([, k]) => block(k) === block(t)); return { name: h ? this.bare(h[0]) : t, key14: block(t), key: t.includes('-') ? t : null }; }
    const n = this.bare(t); if (n === 'glycine' || n === 'gly') return { name: 'glycine', flat: true };
    const h = this.forms.find(([q]) => this.bare(q) === n); return h ? { name: n, key14: block(h[1]), key: h[1] } : { name: n, key14: null, key: null };
  }
  /** q: value, or angle with c (g/100 mL) and path (dm); solvent; reference: rotation of a pure form of your own. */
  rotation(molecule, q) {
    let value = q.value, error = 0; const sol = q.solvent || null, m = this.resolve(molecule);
    if (q.angle != null) { if (!(q.c > 0) || !(q.path > 0)) throw Error('The angle needs the concentration and the path length.'); value = 100 * q.angle / (q.c * q.path); error = 1 / (q.c * q.path); }
    const more = { value };
    if (m.flat) return no(`${cap(m.name)} has no stereo centre, so it has no L and D form`, more);
    const own = q.reference != null, rows = own ? [{ name: 'the pure form', mirror: 'mirror image of the pure form', v: q.reference, sol, key: '', mkey: '', src: -1, note: '' }] : this.table.filter(r => m.key14 && block(r.key) === m.key14);
    if (!rows.length) return no(`No published rotation of ${m.name} is on file. Enter the rotation of a pure form to compare with`, { ...more, unknown: true });
    if (!sol && !own) return no('Choose the solvent. The sign of a rotation can change with it', { ...more, solvents: uniq(rows.map(r => r.sol)).sort() });
    let named = rows.filter(r => m.key && (m.key === r.key || m.key === r.mkey)); const pair = r => [r.key, r.mkey].sort().join(), pairs = uniq(rows.filter(r => r.sol === sol).map(pair));
    if (!own && !named.length && pairs.length > 1) { const fit = this.others(value, sol, rows); return no(`Several molecules have these bonds and are not mirror images: ${uniq(rows.map(r => this.bare(r.name))).sort().join(', ')}. Enter one by name${fit.length ? `. Of the pure forms on file, ${and(fit)} would give ${sg(value)}° in ${sol}` : ''}`, more); }
    if (!own && !named.length && pairs.length === 1) named = rows.filter(r => pair(r) === pairs[0]);
    const warn = !own && !m.key ? [`The key does not say how the stereo centres are arranged. It is read as ${this.bare((named[0] || rows[0]).name)}`] : [], pool = named.length ? named : rows;
    let main = pool.filter(r => r.sol === sol || own);
    if (!main.length && (main = pool.filter(r => r.sol === 'not stated')).length) warn.push('The source of the published value does not state its solvent');
    const usable = uniq(pool.filter(r => Math.abs(r.v) >= SMALL).map(r => r.sol)).filter(s => s !== 'not stated').sort();
    if (!main.length) return no(`The published values of ${m.name} are for ${and(uniq(pool.map(r => r.sol)).sort())}, not for ${sol}. The sign can change with the solvent, so measure it there`, { ...more, solvents: usable, published: pool });
    const first = main[0], v0 = main.map(r => r.v * (r.key && r.key === first.mkey ? -1 : 1)), ref = mean(v0), lo0 = Math.min(...v0), hi0 = Math.max(...v0);
    const base = { value, solvent: sol, reference: ref, published: main, warnings: warn, sources: uniq(main.map(r => r.src)).filter(s => s >= 0) };
    if (Math.abs(ref) < SMALL || lo0 * hi0 < 0) { const other = usable.filter(s => s !== sol); return no(`${own ? 'The pure form' : `Pure ${first.name}`} turns light by only ${sg(ref)}° in ${sol}, too little to read the form from${other.length ? `. Measure it in ${other.join(' or ')}` : ''}`, base); }
    const slack = Math.max(SPREAD * Math.abs(ref), (hi0 - lo0) / 2) + DEGREES + 2 * error, ee = value / ref, A = Math.abs(ee), R = Math.abs(ref);
    const lo = A / (1 + SPREAD) - (DEGREES + 2 * error) / R, hi = A / (1 - SPREAD) + (DEGREES + 2 * error) / R; if (!own) base.same = this.others(value, sol, rows, first);
    if (SETTLING.has(m.key14)) warn.push(`Let the solution stand until the reading stops changing. A fresh solution of ${m.name} reads another value`);
    const place = sol ? ` in ${sol}` : '';
    if (A * R > R + slack) return no(`${sg(value)}° is more than ${own ? '' : 'pure '}${first.name} (${sg(ref)}°) or its mirror image can give${place}. Another substance, another solvent or a wrong concentration`, base);
    if (Math.abs(value) <= DEGREES + 2 * error + .1 * R) return no(`${sg(value)}° is close to zero, where ${own ? '' : 'pure '}${first.name} gives ${sg(ref)}°. A racemate, equal parts of both forms, or close to one`, { ...base, racemate: true });
    const [form, mirror] = ee > 0 ? [first.name, first.mirror] : [first.mirror, first.name], span = [percent(Math.max(lo, 0)), percent(Math.min(hi, 1))];
    return { ...base, answer: span[1] === 100 ? form : `more ${form} than ${mirror}`, form, mirror, share: percent(A), span, reason: `${sg(value)}°${place}, where ${own ? '' : 'pure '}${first.name} gives ${sg(ref)}°${v0.length > 1 ? ` (mean of ${v0.length} published values)` : ''}${ee < 0 ? ', so the sign is the opposite' : ''}` };
  }
  others(value, sol, rows, first) {
    const out = []; for (const r of rows) { if (r.sol !== sol || (first && (r.key === first.key || r.key === first.mkey))) continue; for (const [n, v] of [[r.name, r.v], [r.mirror, -r.v]]) if (Math.abs(v - value) <= SPREAD * Math.abs(v) + DEGREES && !out.includes(n)) out.push(n); } return out;
  }
  /** Circular dichroism (cd) or vibrational circular dichroism (vcd) against the measured curves on file. */
  curve(kind, x, y, molecule) {
    const far = y.filter((_, i) => x[i] > 262); if (kind === 'cd' && far.length > 5 && x[x.length - 1] < 300) { const s = [...far].sort((a, b) => a - b), h = s.length >> 1, mid = s.length % 2 ? s[h] : (s[h - 1] + s[h]) / 2; y = y.map(v => v - mid); }
    if (!y.some(v => v)) return no('The curve is flat'); if (kind === 'vcd' && y.every(v => v >= 0)) return no('This curve has no negative part. It looks like an ordinary spectrum, not a difference between left and right polarised light');
    const axis = this.axis(kind), need = kind === 'cd' ? 25 : 300, hits = [], short = `The curve has to cover at least ${need} ${kind === 'cd' ? 'nm between 195 and 260 nm' : 'cm⁻¹ between 1000 and 1800 cm⁻¹'}`;
    this.curves.forEach((m, n) => {
      if (m.kind !== kind) return; const w = m.name.includes('benzoin') ? [201, 400] : WINDOW[kind], lo = Math.max(w[0], x[0]), hi = Math.min(w[1], x[x.length - 1]); let ab = 0, aa = 0, bb = 0, c = 0, from = 0, to = 0;
      axis.forEach((g, i) => { const b = m.y[i]; if (g < lo || g > hi || b === null) return; const a = interp(g, x, y); if (!c++) from = g; to = g; ab += a * b; aa += a * a; bb += b * b; });
      const cos = c >= 5 && aa && bb ? ab / Math.sqrt(aa * bb) : 0; if (c >= 5 && to - from >= need) hits.push({ n, sign: cos >= 0 ? 1 : -1, name: cos >= 0 ? m.name : m.mirror, mirror: cos >= 0 ? m.mirror : m.name, cosine: Math.round(1000 * Math.abs(cos)) / 1000, m });
    });
    hits.sort((a, b) => b.cosine - a.cosine); if (!hits.length) return no(short);
    const ranked = hits.slice(0, 5), all = this.curves.filter(q => q.kind === kind);
    if (molecule) {
      const m = this.resolve(molecule); if (m.flat) return no(`${cap(m.name)} has no stereo centre, so it has no L and D form`);
      const own = hits.filter(h => block(h.m.key) === m.key14 && (!m.key || [h.m.key, h.m.mkey].includes(m.key)));
      if (!own.length) return no(all.some(q => block(q.key) === m.key14) && !hits.some(h => block(h.m.key) === m.key14) ? short : `No measured curve of ${m.name} is on file, and curves of other molecules do not give its form`, { ranked });
      if (uniq(own.map(h => [h.m.key, h.m.mkey].sort().join())).length > 1) return no(`Several molecules have the bonds of ${m.name}: ${uniq(own.map(h => this.bare(h.name))).sort().join(', ')}. Enter one by name`, { ranked });
      const h = own[0], it = { ranked, match: h };
      if (h.cosine < MATCH) return no(`The curve does not have the shape of either form of ${m.name} (agreement ${h.cosine.toFixed(2)}, ${MATCH.toFixed(2)} needed). Too little signal, a near racemate, another substance or another solvent`, it);
      if (own.some(q => q.mirror === h.name && q.cosine >= MATCH)) return no(`The curves of ${m.name} on file disagree about this one`, it);
      return { ...it, answer: h.name, form: h.name, mirror: h.mirror, reason: `Agreement ${h.cosine.toFixed(2)} with ${h.name}${h.sign < 0 ? `, taken as the exact opposite of the measured ${h.mirror}` : ''}`, excess: true };
    }
    const near = hits.filter(h => h.cosine >= Math.max(GROUP, hits[0].cosine - .1)), amino = near.length > 1 && near.every(h => /^[LD]-/.test(h.name)), hands = uniq(near.map(h => h.name[0]));
    if (amino && hands.length === 1) return { ranked, match: near[0], answer: `${hands[0]} form, if it is an amino acid`, form: hands[0], reason: `${near.length} ${hands[0]} amino acids have this shape, so which one it is stays open. Enter the molecule for a firmer answer`, excess: true };
    return no(near.length ? 'Enter the molecule. A curve alone seldom says which molecule it is' : 'No curve on file has this shape', { ranked });
  }
  /** Peaks of a chiral column, "10.2=95.1, 12.4=4.9", and the times of pure standards, "L=10.2, D=12.5". */
  column(peaks, standards, molecule) {
    const pairs = t => t.split(/[,;]/).filter(q => q.trim()).map(q => { const [k, v] = q.split('=').map(s => (s || '').trim()); if (!k || !v || !Number.isFinite(+v)) throw Error(`${q.trim()}: write pairs such as 10.2=95.1, 12.4=4.9`); return [k, +v]; });
    const P = pairs(peaks).map(([t, a]) => { if (!Number.isFinite(+t)) throw Error(`${t}: write each peak as minutes=area`); return [+t, a]; }).sort((a, b) => a[0] - b[0] || a[1] - b[1]), total = P.reduce((s, p) => s + p[1], 0);
    if (!(total > 0) || P.some(p => p[1] < 0)) throw Error('The peak areas have to be positive.'); if (molecule && this.resolve(molecule).flat) return no('Glycine has no stereo centre, so it has no L and D form');
    const S = pairs(standards || ''), tenth = v => Math.round(10 * v) / 10;
    if (!S.length) return no('Enter the time of a pure standard on the same column and method. Which form comes out first differs between columns', { shares: P.map(([t, a]) => [`${t} min`, tenth(100 * a / total)]) });
    let gap = Infinity; S.forEach(([, a], i) => S.slice(0, i).forEach(([, b]) => { gap = Math.min(gap, Math.abs(a - b)); })); const got = new Map(), left = [];
    for (const [t, a] of P) { const [k, s] = S.reduce((u, v) => Math.abs(v[1] - t) < Math.abs(u[1] - t) ? v : u); if (Math.abs(s - t) <= Math.min(.03 * s, gap / 3) && !got.has(k)) got.set(k, a); else left.push(`${t} min`); }
    if (!got.size) return no('No peak lies at the time of a standard', { left });
    const n = [...got.values()].reduce((a, b) => a + b, 0), [k, a] = [...got].reduce((u, v) => v[1] > u[1] ? v : u), two = S.length > 1, it = { form: k, left, shares: [...got].map(([q, v]) => [q, tenth(100 * v / n)]) };
    if (two && a / n < .55) return no('Equal parts of both forms, or close to it', { left, shares: it.shares, racemate: true });
    return { ...it, answer: a / n >= .99 || !two ? k : `more ${k} than ${S.map(s => s[0]).filter(q => q !== k).join(' or ')}`, share: tenth(100 * a / n), reason: `${(100 * a / n).toFixed(1)} % of the area at the time of ${k}${two ? '' : '. Only one standard was given, so the other form was not looked for'}` };
  }
  /** Do several measurements say the same? L cannot be held against R, nor either against a sign. */
  agree(all) { const h = all.filter(v => v.answer).map(v => hand(v.form)).filter(Boolean), r = {}; for (const k of ['LD', 'RS', '+-']) { const s = h.filter(q => k.includes(q)), u = uniq(s).sort(); if (u.length > 1) r.conflict = u; else if (s.length > 1) r.agreement = s[0]; } return r; }
}
const cap = s => s[0].toUpperCase() + s.slice(1);
Chiral.readCurve = readCurve; root.Chiral = Chiral;
})(typeof globalThis !== 'undefined' ? globalThis : window);
