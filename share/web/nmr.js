/** NMR shift lists: which molecule is it? A hand port of ident/molecules.py (nmr_scores, shortlist) and ident/pairs.py (describe, candidates). share/nmr.py builds the data and checks this file against Python. */
(root => {
const f32 = Math.fround, TOP = 20, LETTER = { s: 1, d: 2, t: 3, q: 4, m: 5 };
const walk = (model, v) => { let t = 0; for (const { s, v: leaf } of model.trees) { let i = s.length ? 0 : -1; while (i >= 0) { const q = s[i], x = v[q[0]]; i = Number.isNaN(x) ? q[2 + q[4]] : x <= q[1] ? q[2] : q[3]; } t += leaf[-1 - i]; } return 1 / (1 + Math.exp(-t)); };
/** Row numbers by score, best first; equal scores keep their order. */
const order = s => { const o = new Uint32Array(s.length); for (let i = 0; i < o.length; i++) o[i] = i; return o.sort((a, b) => s[b] - s[a] || a - b); };

class Nucleus {
  constructor(m, pack, key) {
    const T = { uint16: Uint16Array, uint8: Uint8Array }, a = k => { const q = m.pack.arrays[`${key}.${k}`]; return new T[q.type](pack, q.at, q.shape[0]); }, c = m.shifts[key];
    this.key = key; this.w = c.width; this.X = Float64Array.from(a('x'), v => (v - c.zero * c.step) / c.step); this.M = a('m'); this.molecule = a('molecule'); this.paper = a('paper'); const n = a('n');
    this.n = n.length; this.start = new Uint32Array(this.n + 1); for (let i = 0; i < this.n; i++) this.start[i + 1] = this.start[i] + n[i];
    this.self = new Float64Array(this.n); for (let i = 0; i < this.n; i++) this.self[i] = this.own(this.X.subarray(this.start[i], this.start[i + 1]));
  }
  /** Overlap of a sorted list with itself. */
  own(x) { let t = x.length; for (let i = 0; i < x.length; i++) for (let j = i + 1; j < x.length; j++) { const d = (x[j] - x[i]) / this.w; if (d > 14) break; t += 2 * Math.exp(-.25 * d * d); } return t; }
  /** overlap, matched close, matched wide, mean error, shift offset, peaks in library, multiplicity agreement: seven numbers for each spectrum on file */
  scores(x, m) {
    const { X, M, start, w } = this, N = x.length, own = this.own(x), F = new Float32Array(7 * this.n);
    for (let k = 0; k < this.n; k++) {
      const s = start[k], e = start[k + 1]; let dot = 0, first = s;
      for (let i = 0; i < N; i++) { while (first < e && X[first] < x[i] - 8 * w) first++; for (let j = first; j < e && X[j] <= x[i] + 8 * w; j++) { const d = (x[i] - X[j]) / w; dot += Math.exp(-.25 * d * d); } }
      let i = 0, j = s, close = 0, wide = 0, err = 0, off = 0, same = 0;
      while (i < N && j < e) {
        const d = X[j] - x[i];
        if (d < -6 * w) j++; else if (d > 6 * w) i++;
        else { if (j + 1 < e && Math.abs(X[j + 1] - x[i]) < Math.abs(d)) { j++; continue; } wide++; close += Math.abs(d) < w; err += Math.abs(d); off += d; same += m[i] === M[j] && m[i] > 0; i++; j++; }
      }
      const n = Math.max(N, e - s), o = 7 * k; F[o] = dot / Math.sqrt(own * this.self[k]); F[o + 1] = close / n; F[o + 2] = wide / n; F[o + 3] = wide ? err / wide / w : 9; F[o + 4] = wide ? off / wide / w : 0; F[o + 5] = e - s; F[o + 6] = wide ? same / wide : 0;
    }
    return F;
  }
  /** The best spectrum of every molecule, best molecule first. */
  best(q) {
    const F = this.scores(q.x, q.m), s = new Float32Array(this.n); for (let i = 0; i < this.n; i++) s[i] = F[7 * i]; const o = order(s), seen = new Set(), rows = []; for (const i of o) { const k = this.molecule[i]; if (!seen.has(k)) { seen.add(k); rows.push(i); } }
    return { F, s, o, rows, peaks: q.x.length };
  }
  list(i) { const a = this.start[i], b = this.start[i + 1]; return this.X.subarray(a, b); }
}

class Shifts {
  constructor(meta, names, pack) { this.m = meta; this.names = names; this.N = { c: new Nucleus(meta, pack, '13C'), h: new Nucleus(meta, pack, '1H') }; }
  /** Sorted shifts without the solvent's own line. */
  prepare(q, key, solvent) {
    const line = (this.m.solvents[solvent] || [])[key === 'h' ? 1 : 0], reach = key === 'h' ? .02 : .5, o = q.x.map((x, i) => [x, LETTER[String(q.m[i] || '').trim().toLowerCase()[0]] || 0]).filter(v => Number.isFinite(v[0]) && !(line && Math.abs(v[0] - line) <= reach)).sort((a, b) => a[0] - b[0]);
    return { x: o.map(v => v[0]), m: o.map(v => v[1]) };
  }
  /** One nucleus: the twenty closest molecules, weighed again by the trees. */
  single(key, q) {
    const L = this.N[key], b = L.best(q), top = b.rows.slice(0, TOP), v = top.map(i => b.s[i]), near = new Map(); for (const i of b.o.subarray(0, 400)) near.set(L.molecule[i], (near.get(L.molecule[i]) || 0) + 1);
    return top.map((i, j) => { const rest = Math.max(...v.filter((_, k) => k !== j)); return { at: L.molecule[i], [key]: i, overlap: v[j], score: walk(this.m.models[L.key], [...b.F.subarray(7 * i, 7 * i + 7), near.get(L.molecule[i]) || 0, j, f32(v[0] - v[j]), f32(v[j] - rest), b.peaks, Math.min(b.rows.length, 5000)]) }; });
  }
  /** Both nuclei of one sample: every molecule on either shortlist, with what each nucleus says of it. */
  pair(c, h) {
    const B = { c: this.N.c.best(c), h: this.N.h.best(h) }, place = {}, all = new Set(), part = {};
    for (const k of ['c', 'h']) { place[k] = new Map(B[k].rows.map((i, r) => [this.N[k].molecule[i], r])); for (const i of B[k].rows.slice(0, TOP)) all.add(this.N[k].molecule[i]); }
    const say = (k, mol) => { const r = place[k].get(mol), b = B[k]; if (r === undefined) return { v: new Array(11).fill(NaN) }; const i = b.rows[r], s = b.s[i], lead = b.s[b.rows[0]], next = b.rows.length > 1 ? b.s[b.rows[1]] : 0; return { i, s, v: [...b.F.subarray(7 * i, 7 * i + 7), f32(lead - s), Math.min(r, 200), f32(s - (r === 0 ? next : lead)), b.peaks] }; };
    return [...all].map(mol => { const a = say('c', mol), b = say('h', mol); return { at: mol, c: a.i, h: b.i, overlap: ((a.s || 0) + (b.s || 0)) / 2, score: walk(this.m.models.both, [...a.v, ...b.v]) }; });
  }
  /** c, h: {x: shifts, m: letters}. Either may be missing. */
  identify({ c, h, solvent }) {
    const q = { c: c?.x.length ? this.prepare(c, 'c', solvent) : null, h: h?.x.length ? this.prepare(h, 'h', solvent) : null }, has = ['c', 'h'].filter(k => q[k]), empty = has.filter(k => !q[k].x.length);
    if (!has.length || empty.length) return { q, answer: null, why: 'Only the solvent line is left', ranked: [] };
    const model = this.m.models[has.length > 1 ? 'both' : this.N[has[0]].key], r = (has.length > 1 ? this.pair(q.c, q.h) : this.single(has[0], q[has[0]])).sort((a, b) => b.score - a.score), ok = r[0].score >= model.limit;
    const ranked = r.map(v => { const [name, formula, block, smiles] = this.names[v.at]; return { ...v, name, formula, block, smiles }; });
    return { q, by: has, limit: model.limit, answer: ok ? ranked[0].name : null, why: ok ? '' : 'No molecule is certain enough to be named', ranked };
  }
  reference(key, row) { return { x: this.N[key].list(row), paper: this.N[key].paper[row] }; }

  /** Shifts from a typed list, a peak table or the line of a paper: "13C NMR (101 MHz, CDCl3) δ 171.1, 60.4, 14.1" or "δ 7.26 (d, J = 8.5 Hz, 2H), 1.30–1.25 (m, 3H)". A range counts as its middle, as on file. */
  static read(text) {
    let t = String(text).replace(/[−–—]/g, '-').replace(/\u00a0/g, ' '), solvent = (t.match(/CDCl3|DMSO|D2O|CD3OD|MeOD|acetone|CD3COCD3|C6D6/i) || [''])[0]; const x = [], m = [];
    solvent = { cdcl3: 'CDCl3', dmso: 'DMSO', d2o: 'D2O', cd3od: 'CD3OD', meod: 'CD3OD', acetone: 'acetone', cd3cocd3: 'acetone', c6d6: 'C6D6' }[solvent.toLowerCase()] || '';
    const head = t.match(/^[\s\S]*?(?:δ|\bdelta\b|\bNMR\b[^)\d]*\([^)]*\))\s*(?:\(?ppm\)?)?\s*[:=]?\s*/i), nucleus = (t.slice(0, 200).match(/\b(13C|1H)\b|¹³C|¹H/) || [''])[0].replace('¹³', '13').replace('¹', '1'); if (head) t = t.slice(head[0].length).replace(/^.*?δ\s*(?:\(?ppm\)?)?\s*[:=]?\s*/s, '');
    const table = t.split(/\r\n|\r|\n/).map(l => l.trim()).filter(Boolean), number = /^[-+]?(?:\d+(?:[.,]\d+)?|\.\d+)/;
    if (!head && !/\(/.test(t) && table.length > 2 && table.filter(l => number.test(l)).length > .6 * table.length) { for (const l of table) { const v = l.match(number); if (v && !/^\d+\s*[A-Za-z]/.test(l)) { x.push(+v[0].replace(',', '.')); m.push(''); } } return { x, m, solvent, nucleus }; }       // one peak a line, the shift first
    if (/\d,\d+\s*;/.test(t) && !/\d\.\d/.test(t)) t = t.replace(/(\d),(?=\d)/g, '$1.');
    for (const q of t.matchAll(/([-+]?\d+(?:\.\d+)?)(?:\s*-\s*(\d+(?:\.\d+)?))?\s*(?:ppm)?\s*(\(([^()]*(?:\([^()]*\)[^()]*)*)\))?/g)) { const before = t[q.index - 1]; if (before && /[A-Za-z\d.=]/.test(before)) continue; if (/^\s*(?:Hz|MHz|[A-Za-z]{2})/.test(t.slice(q.index + q[0].length)) && !q[3]) continue; x.push(q[2] ? (+q[1] + +q[2]) / 2 : +q[1]); m.push(((q[4] || '').match(/(?:^|,)\s*([sdtqm])[a-z]*\b(?!\s*=)/) || [])[1] || ''); }
    return { x, m, solvent, nucleus };
  }
  /** A text with the shifts of one or both nuclei: {c, h, solvent}, each as text. Without a label, carbon is the list that goes beyond 20 ppm. */
  static split(text) {
    const t = String(text).trim().replace(/¹³C/g, '13C').replace(/¹H/g, '1H'), at = [...t.matchAll(/(?:\{1H\}\s*)?\b(13C|1H)(?:\s*\{1H\})?\s*-?\s*NMR\b/gi)], out = { c: '', h: '', solvent: '' };
    const put = (k, v) => { const r = Shifts.read(v); if (!r.x.length) return; k ||= Math.max(...r.x) > 20 ? 'c' : 'h'; if (!out[k]) out[k] = v.trim().replace(/\s+/g, v.includes('(') || /,|;/.test(v) ? ' ' : '\n'); out.solvent ||= r.solvent; };
    if (at.length) at.forEach((m, i) => put(m[1].toUpperCase() === '1H' ? 'h' : 'c', t.slice(m.index, at[i + 1]?.index))); else put('', t);
    return out;
  }
}
root.Shifts = Shifts;
})(typeof globalThis !== 'undefined' ? globalThis : window);
