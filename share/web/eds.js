/** Elements from a raw EDS spectrum: a hand port of agents/eds.py (finder) and ident/eds_file.py (reader, and what is sure). share/eds.py writes the tables of line energies and checks this file against Python. */
(root => {
const EV = 10, LIGHT = ['H', 'Li', 'Be', 'B', 'C', 'N', 'O', 'F'], SURE = 5, NEAR = .07, PEAK = .005, RIVAL = 300, KV = 20, HIDDEN = .12, POP = { K: 2, L3: 4, L2: 2, L1: 2, M5: 6, M4: 4 };
const sum = a => { let t = 0; for (const v of a) t += v; return t; }, median = a => { const b = Float64Array.from(a).sort(), n = b.length; return n ? n % 2 ? b[(n - 1) / 2] : (b[n / 2 - 1] + b[n / 2]) / 2 : 0; };
const fwhm = e => Math.sqrt(130 ** 2 + 2422 * (e - 5.895));

/** Non-negative least squares from the products A'A and A'b (Bro and de Jong 1997). */
function nnls(G, b, n) {
  const x = new Float64Array(n), P = new Uint8Array(n), w = Float64Array.from(b), tol = 1e-11 * Math.max(...b.map(Math.abs), 1e-300);
  const solve = () => { const id = []; for (let i = 0; i < n; i++) if (P[i]) id.push(i); const m = id.length, M = id.map((i, r) => { const q = new Float64Array(m + 1); for (let c = 0; c < m; c++) q[c] = G[i * n + id[c]]; q[m] = b[i]; return q; }); for (let c = 0; c < m; c++) { let k = c; for (let r = c + 1; r < m; r++) if (Math.abs(M[r][c]) > Math.abs(M[k][c])) k = r; [M[c], M[k]] = [M[k], M[c]]; for (let r = c + 1; r < m; r++) { const f = M[r][c] / M[c][c]; if (f) for (let q = c; q <= m; q++) M[r][q] -= f * M[c][q]; } } const s = new Float64Array(n), v = new Float64Array(m); for (let r = m - 1; r >= 0; r--) { let t = M[r][m]; for (let c = r + 1; c < m; c++) t -= M[r][c] * v[c]; v[r] = t / M[r][r]; s[id[r]] = v[r]; } return s; };
  for (let guard = 0; guard < 6 * n; guard++) {
    let k = -1; for (let i = 0; i < n; i++) if (!P[i] && w[i] > tol && (k < 0 || w[i] > w[k])) k = i; if (k < 0) break; P[k] = 1; let s = solve();
    for (let inner = 0; inner < 3 * n; inner++) { let a = 1, bad = false; for (let i = 0; i < n; i++) if (P[i] && s[i] <= 0) { bad = true; a = Math.min(a, x[i] / (x[i] - s[i] || 1e-300)); } if (!bad) break; for (let i = 0; i < n; i++) if (P[i]) { x[i] += a * (s[i] - x[i]); if (x[i] <= 1e-14) { x[i] = 0; P[i] = 0; } } s = solve(); }
    x.set(s); for (let i = 0; i < n; i++) { let t = b[i]; for (let j = 0; j < n; j++) if (x[j]) t -= G[i * n + j] * x[j]; w[i] = t; }
  }
  return x;
}
/** The diagonal of the inverse. */
function diagonal(G, n) {
  const M = Array.from({ length: n }, (_, i) => { const r = new Float64Array(2 * n); for (let j = 0; j < n; j++) r[j] = G[i * n + j]; r[n + i] = 1; return r; });
  for (let c = 0; c < n; c++) { let k = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[k][c])) k = r; [M[c], M[k]] = [M[k], M[c]]; const p = M[c][c] || 1e-300; for (let q = 0; q < 2 * n; q++) M[c][q] /= p; for (let r = 0; r < n; r++) if (r !== c) { const f = M[r][c]; if (f) for (let q = 0; q < 2 * n; q++) M[r][q] -= f * M[c][q]; } }
  return M.map((r, i) => r[n + i]);
}
/** The simplex search of scipy, with its limit on the number of tries. */
function simplex(f, S, most) {
  let calls = 0; const F = x => { if (calls >= most) throw simplex; calls++; return f(x); }, N = S[0].length; S = S.map(x => ({ x, f: Infinity })); const sort = () => S.sort((a, b) => a.f - b.f);
  try {
    for (const s of S) s.f = F(s.x); sort();
    for (;;) {
      if (Math.max(...S.slice(1).flatMap(s => s.x.map((v, i) => Math.abs(v - S[0].x[i])))) <= 1e-4 && Math.max(...S.slice(1).map(s => Math.abs(s.f - S[0].f))) <= 1e-4) break;
      const mid = S[0].x.map((_, i) => sum(S.slice(0, N).map(s => s.x[i])) / N), last = S[N], at = t => mid.map((m, i) => (1 + t) * m - t * last.x[i]), xr = at(1), fr = F(xr); let shrink = false; const put = (x, f) => { S[N] = { x, f }; };
      if (fr < S[0].f) { const xe = at(2), fe = F(xe); fe < fr ? put(xe, fe) : put(xr, fr); } else if (fr < S[N - 1].f) put(xr, fr); else if (fr < last.f) { const xc = at(.5), fc = F(xc); fc <= fr ? put(xc, fc) : shrink = true; } else { const xc = at(-.5), fc = F(xc); fc < last.f ? put(xc, fc) : shrink = true; }
      if (shrink) for (let j = 1; j <= N; j++) { S[j].x = S[0].x.map((v, i) => v + .5 * (S[j].x[i] - v)); S[j].f = F(S[j].x); }
      sort();
    }
  } catch (e) { if (e !== simplex) throw e; }
  return sort()[0].x;
}

class Eds {
  constructor(tables) { this.t = tables; this.all = Object.keys(tables.elements).filter(e => tables.elements[e].wanted); this.kept = {}; }
  /** Mass absorption coefficient, cm2/g. */
  mu(el, e) { const { E, mu } = this.t.elements[el]; let a = 0, b = E.length - 1; while (b - a > 1) { const m = (a + b) >> 1; E[m] <= e ? a = m : b = m; } return Math.exp(mu[a] + (mu[b] - mu[a]) * (Math.log(e) - Math.log(E[a])) / (Math.log(E[b]) - Math.log(E[a]))); }
  efficiency(e) { return Math.exp(-.35 * e ** -2.8) * (1 - Math.exp(-this.mu('Si', e) * 2.33 * .045)); }
  holes(t, name, e0) {
    const edge = t.edges[name], c = t.coster; let n = edge ? POP[name] * Math.max(e0 / edge - 1, 0) ** (name === 'K' ? 1.67 : 1.6) : 0;
    if (name === 'L2') n += c[0] * this.holes(t, 'L1', e0); else if (name === 'L3') n += c[1] * this.holes(t, 'L1', e0) + c[2] * this.holes(t, 'L2', e0); return n;
  }
  /** [energy in keV, intensity for each unit of weight, family] */
  lines(el, e0) {
    return this.kept[el + e0] ||= (() => { const t = this.t.elements[el], out = []; for (const name of ['K', 'L3', 'L2', 'L1', 'M5', 'M4']) { const edge = t.edges[name]; if (!edge || edge < .25 || e0 / edge < 1.15) continue; const g = this.holes(t, name, e0) * t.yields[name] / t.A; for (const [e, r] of t.lines[name]) if (r && e > .5) out.push([e, g * r, name[0]]); } return out; })();
  }
  /** Philibert's absorption factor for a matrix {element: weight fraction}. */
  absorber(comp, e0) {
    const els = Object.entries(comp); let z = 0, a = 0; for (const [el, w] of els) { z += w * this.t.elements[el].Z; a += w * this.t.elements[el].A; } const h = 1.2 * a / z ** 2;
    return e => { let mu = 0; for (const [el, w] of els) mu += w * this.mu(el, e); const chi = mu / Math.sin(40 * Math.PI / 180), ec = Math.min(e * 1.05, .97 * e0), s = 4.5e5 / (e0 ** 1.65 - ec ** 1.65); return 1 / ((1 + chi / s) * (1 + h / (1 + h) * chi / s)); };
  }
  /** Peaks by a zero-area top-hat filter: [energy in keV, significance] */
  peaks(y) {
    const out = []; for (const [lo, hi, mid] of [[50, 200, 1.2], [200, 500, 3.5], [500, y.length, 7.5]]) {
      const w = Math.max(Math.floor(fwhm(mid) / EV), 5) | 1, v = Math.max(Math.floor(w / 2), 2), k = [...new Array(v).fill(-1 / (2 * v)), ...new Array(w).fill(1 / w), ...new Array(v).fill(-1 / (2 * v))], half = (k.length - 1) / 2, n = y.length, z = new Float64Array(n);
      for (let i = 0; i < n; i++) { let a = 0, b = 0; for (let j = 0; j < k.length; j++) { const q = i + half - j; if (q >= 0 && q < n) { a += y[q] * k[j]; b += Math.max(y[q], 1) * k[j] ** 2; } } z[i] = a / Math.sqrt(b); }
      const top = []; for (let i = 1; i < n - 1; i++) if (z[i - 1] < z[i]) { let j = i + 1; while (j < n - 1 && z[j] === z[i]) j++; if (z[j] < z[i]) { const m = Math.floor((i + j - 1) / 2); if (z[m] >= 5) top.push(m); i = j - 1; } }
      const keep = new Set(top); for (const i of [...top].sort((a, b) => z[b] - z[a] || b - a)) if (keep.has(i)) for (const j of top) if (j !== i && Math.abs(j - i) < 4) keep.delete(j); for (const i of top) if (keep.has(i) && i >= lo && i < hi) out.push([i * EV / 1000, z[i]]);
    }
    return out.sort((a, b) => a[0] - b[0]);
  }
  /** The products of a fit: line shapes of each element's families and seven pieces of background, scaled to length 1. */
  system(els, comp, e0, X, W, yw, B, det, factor) {
    const [width, shift, gain] = det, fam = new Map(), M = X.length, x0 = X[0], step = EV / 1000;
    for (const el of els) this.lines(el, e0).forEach(([e, w, f], i) => { const k = el + ' ' + f; if (!fam.has(k)) fam.set(k, { el, f, v: new Float64Array(M) }); const v = fam.get(k).v, s = width * fwhm(e) / 2.3548 / 1000, mid = e * gain + shift, a = w * factor.get(el)[i] * EV / 1000 / (s * Math.sqrt(2 * Math.PI)), lo = Math.max(0, Math.floor((mid - 38 * s - x0) / step)), hi = Math.min(M - 1, Math.ceil((mid + 38 * s - x0) / step)); for (let j = lo; j <= hi; j++) v[j] += a * Math.exp(-.5 * ((X[j] - mid) / s) ** 2); });
    const names = [...fam.values()].filter(q => q.v.some(v => v > 0)), C = [...names.map(q => q.v.map((v, j) => v * W[j])), ...B], n = C.length, scale = C.map(c => { let t = 0; for (const v of c) t += v * v; return Math.sqrt(t) + 1e-300; });
    const span = C.map(c => { let a = 0, b = M; while (a < b && !c[a]) a++; while (b > a && !c[b - 1]) b--; return [a, b]; }), G = new Float64Array(n * n), b = new Float64Array(n);
    for (let i = 0; i < n; i++) { let t = 0; for (let k = span[i][0]; k < span[i][1]; k++) t += C[i][k] * yw[k]; b[i] = t / scale[i]; for (let j = 0; j <= i; j++) { let g = 0; const hi = Math.min(span[i][1], span[j][1]); for (let k = Math.max(span[i][0], span[j][0]); k < hi; k++) g += C[i][k] * C[j][k]; G[i * n + j] = G[j * n + i] = g / scale[i] / scale[j]; } }
    return { names, G, b, n, scale, c: nnls(G, b, n) };
  }
  background(comp, e0, X, W) { const f = this.absorber(comp, e0), M = X.length, part = []; for (let i = 0; i < M; i += 4) part.push(f(X[i])); const base = X.map((x, i) => (e0 - x) / x * part[i >> 2] * this.efficiency(x)), L = Math.log(X[M - 1] / X[0]); return Array.from({ length: 7 }, (_, k) => base.map((v, i) => v * Math.max(1 - Math.abs(Math.log(X[i] / X[0]) / L * 6 - k), 0) * W[i])); }
  factors(els, comp, e0) { const f = this.absorber(comp, e0); return new Map(els.map(el => [el, this.lines(el, e0).map(([e]) => f(e) * this.efficiency(e))])); }
  /** {found: {element: wt %}, doubtful: {element: height in % of the line that hides it}} */
  quantify(y, e0) {
    const X = [], Y = [], top = Math.min(e0 * .95, (y.length - 1) * EV / 1000); for (let i = 0; i < y.length; i++) { const x = i * EV / 1000; if (x > .9 && x < top) { X.push(x); Y.push(y[i]); } } const W = Y.map(v => 1 / Math.sqrt(Math.max(v, 1) + (.02 * v) ** 2)), yw = Y.map((v, i) => v * W[i]), yy = sum(yw.map(v => v * v)), pk = this.peaks(y).map(p => p[0]), els = [];
    for (const el of this.all) { const L = this.lines(el, e0).filter(q => q[0] > .95 && q[0] < e0 * .9); for (const f of new Set(L.map(q => q[2]))) { const e = L.filter(q => q[2] === f).reduce((a, b) => b[1] * this.efficiency(b[0]) > a[1] * this.efficiency(a[0]) ? b : a)[0]; if (pk.length && Math.min(...pk.map(p => Math.abs(p - e))) < Math.max(fwhm(e) / 2000, .035)) { els.push(el); break; } } }
    let comp = Object.fromEntries(els.map(e => [e, 1 / els.length])), det = [1, 0, 1]; const sig = {}, doubtful = {}; if (!els.length) return { found: {}, doubtful, peaks: pk };
    { const B = this.background(comp, e0, X, W), F = this.factors(els, comp, e0), over = (v, m) => Math.max(v - m, 0);
      const p = simplex(p => { const { G, b, c, n } = this.system(els, comp, e0, X, W, yw, B, [p[0], p[1] / 100, 1 + p[2] / 100], F); let r = yy; for (let i = 0; i < n; i++) if (c[i]) { let t = -2 * b[i]; for (let j = 0; j < n; j++) t += G[i * n + j] * c[j]; r += c[i] * t; } return Math.sqrt(Math.max(r, 0)) + 1e3 * (over(Math.abs(p[0] - 1.05), .4) + over(Math.abs(p[1]), 4) + over(Math.abs(p[2]), 2)); }, [[1, 0, 0], [1.12, 0, 0], [1, .8, 0], [1, 0, .4]], 90); det = [p[0], p[1] / 100, 1 + p[2] / 100]; }
    for (let turn = 0; turn < 6; turn++) {
      const now = Object.keys(comp); if (!now.length) break; const s = this.system(now, comp, e0, X, W, yw, this.background(comp, e0, X, W), det, this.factors(now, comp, e0)), cov = diagonal(s.G, s.n), fam = s.names.map((q, i) => ({ ...q, amp: s.c[i] / s.scale[i], z: s.c[i] / Math.sqrt(Math.max(cov[i], 1e-300)) })), keep = {};
      for (const el of now) {
        const best = ['K', 'L', 'M'].map(f => fam.find(q => q.el === el && q.f === f)).filter(Boolean); sig[el] = Math.max(0, ...best.map(q => q.z)); const a = best.find(q => q.z > Math.max(6, .15 * sig[el])); if (!a) continue;
        let i = 0; for (let j = 1; j < a.v.length; j++) if (a.v[j] > a.v[i]) i = j; const others = sum(fam.filter(q => q.el !== el).map(q => q.amp * q.v[i]));
        if (a.amp * a.v[i] < HIDDEN * others || (el === 'Na' && 'Zn' in comp)) { doubtful[el] = Math.round(100 * a.amp * a.v[i] / Math.max(others, 1e-9)); continue; } keep[el] = a.amp;
      }
      const t = sum(Object.values(keep)); comp = Object.fromEntries(Object.entries(keep).map(([e, v]) => [e, v / t]));
    }
    return { found: Object.fromEntries(Object.entries(comp).map(([e, v]) => [e, 100 * v]).sort((a, b) => b[1] - a[1])), doubtful, peaks: pk };
  }
  main(el, kv) { const q = this.lines(el, kv).filter(v => v[0] > .95 && v[0] < .9 * kv); return q.length ? q.reduce((a, b) => b[1] * this.efficiency(b[0]) > a[1] * this.efficiency(a[0]) ? b : a)[0] : null; }
  unseen(kv) { return this.all.filter(el => { const q = this.lines(el, kv).map(([e, s]) => [e, s * this.efficiency(e)]); return Math.max(0, ...q.filter(([e]) => e > .95 && e < .9 * kv).map(v => v[1])) <= .05 * Math.max(0, ...q.map(v => v[1])); }); }
  share(y, e) { const c = Math.round(e * 1000 / EV), w = Math.max(Math.floor(1.1 * fwhm(e) / EV), 4), p = y.slice(Math.max(c - w, 0), c + w + 1), beside = [...y.slice(Math.max(c - 3 * w, 0), Math.max(c - 2 * w + 1, 0)), ...y.slice(c + 2 * w, c + 3 * w + 1)]; return Math.max(sum(p) - median(beside) * p.length, 0) / Math.max(sum(y.slice(15)), 1); }
  /** y: counts in 10 eV channels from 0 keV */
  identify({ y, kv: said }, given) {
    const e0 = given || said || KV; if (sum(y) < 1000) throw Error(`Only ${Math.round(sum(y))} counts, too few to find elements in.`);
    const { found, doubtful, peaks } = this.quantify(y, e0), sure = [], maybe = [], at = e => this.main(e, e0);
    for (const [el, w] of Object.entries(found).sort((a, b) => b[1] - a[1])) { const e = at(el), near = e && (sure.some(s => Math.abs(at(s) - e) < NEAR) || Object.entries(doubtful).some(([d, v]) => v >= RIVAL && Math.abs((at(d) || 99) - e) < NEAR)); (w < SURE || near || !e || this.share(y, e) < PEAK ? maybe : sure).push(el); }
    for (const e of Object.keys(doubtful)) if (!maybe.includes(e) && !sure.includes(e)) maybe.push(e);
    return { sure, maybe, unseen: this.unseen(e0).filter(e => !(e in found) && !(e in doubtful)), light: LIGHT, found, kv: e0, assumed: !(given || said), peaks };
  }
  /** Is this text a raw EDS spectrum? An EMSA file says what it holds. */
  static is(text) { const h = text.slice(0, 6000); return /^#+\s*FORMAT\s*:\s*EMSA/im.test(h) && (/^#+\s*SIGNALTYPE\s*:\s*(?:EDS|EDX|XEDS)/im.test(h) || (!/^#+\s*SIGNALTYPE\s*:\s*\w/im.test(h) && /^#+\s*XUNITS\s*:\s*k?eV/im.test(h) && !/^#+\s*(?:COLLANGLE|ELSDET)/im.test(h))); }
  /** Two columns from about 0 to 4 keV or more, for a file without a header. */
  static looks(text) { if (/^#+\s*FORMAT\s*:\s*EMSA/im.test(text) && /^#+\s*SIGNALTYPE\s*:\s*(?!ED[SX]|XEDS)\w/im.test(text)) return false; const r = text.split(/\r\n|\r|\n/).map(l => l.trim()).filter(l => /^[-+.\d]/.test(l)).map(l => l.split(/[\s,;]+/).map(Number)).filter(v => v.length > 1 && v.every(Number.isFinite)); if (/^#+\s*FORMAT\s*:\s*EMSA/im.test(text)) return true; if (r.length < 200) return false; const k = r[r.length - 1][0] > 100 ? 1000 : 1; return r[0][0] / k < .2 && r[r.length - 1][0] / k >= 4; }
  static read(text) {
    const head = {}; for (const m of text.matchAll(/^#+([^:\n]+):(.*)$/gm)) head[m[1].trim().toUpperCase()] = m[2].trim(); const comma = /\d,\d+\s*[;\t]/.test(text), x = [], y = [], rows = []; for (let l of text.split(/\r\n|\r|\n/)) { l = l.trim(); if (!l || !'+-.0123456789'.includes(l[0])) continue; if (comma) l = l.replace(/,/g, '.'); const v = l.match(/[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?/g); if (v) rows.push(v.map(Number)); }
    if ((head.DATATYPE || '').toUpperCase().startsWith('Y')) { const all = rows.flat(), n = Math.min(Math.trunc(+head.NPOINTS || all.length), all.length), a = +head.OFFSET || 0, s = parseFloat(head.XPERCHAN); for (let i = 0; i < n; i++) { y.push(all[i]); x.push(a + s * i); } } else for (const r of rows) if (r.length > 1) { x.push(r[0]); y.push(r[1]); }
    const n = x.length; if (n < 200) throw Error(`Found ${n} channels. An EDS spectrum has at least 200.`); const u = (head.XUNITS || '').trim().toLowerCase(); if (u === 'ev' || (!u && x[n - 1] > 100)) for (let i = 0; i < n; i++) x[i] /= 1000; if (x.some((v, i) => i && !(v > x[i - 1]))) throw Error('The energy column does not rise.');
    const step = median(x.slice(1).map((v, i) => v - x[i])), E = [...x.map(v => v - step / 2), x[n - 1] + step / 2], T = [0]; for (const v of y) T.push(T[T.length - 1] + Math.max(v, 0)); const most = Math.trunc(Math.min(x[n - 1], 40) * 1000 / EV) + 1, out = []; let j = 0, was = null;
    for (let i = 0; i <= most; i++) { const e = i * EV / 1000 - EV / 2000; let t; if (e <= E[0]) t = 0; else if (e >= E[n]) t = T[n]; else { while (E[j + 1] < e) j++; t = T[j] + (T[j + 1] - T[j]) * (e - E[j]) / (E[j + 1] - E[j]); } if (was !== null) out.push(t - was); was = t; }
    const kv = /^[\d.]+$/.test(head.BEAMKV || '') && +head.BEAMKV > 0 ? +head.BEAMKV : null; return { y: out, kv };
  }
}
root.Eds = Eds;
})(typeof globalThis !== 'undefined' ? globalThis : window);
