/* The identifier of ident/, rewritten to run in a browser. No server: a file never leaves the computer it is on.
   Every step has the name of the Python function it copies; share/check.py compares the two on real spectra. */
(function (root) {
'use strict';

// ---------------------------------------------------------------- small numerics, as numpy and scipy do them
const sum = a => { let s = 0; for (const v of a) s += v; return s; };
const sorted = a => Float64Array.from(a).sort();
function percentile(a, q) { const s = sorted(a), k = q / 100 * (s.length - 1), i = Math.floor(k); return i + 1 < s.length ? s[i] + (k - i) * (s[i + 1] - s[i]) : s[i]; }
const median = a => percentile(a, 50);
const argsort = (a, down) => Array.from(a.keys()).sort((i, j) => down ? a[j] - a[i] || i - j : a[i] - a[j] || i - j);
const reflect = (i, n) => { while (i < 0 || i >= n) i = i < 0 ? -1 - i : 2 * n - 1 - i; return i; };
function interp(g, x, y) {
  const out = new Float64Array(g.length), n = x.length; let j = 0;
  for (let i = 0; i < g.length; i++) {
    const v = g[i];
    if (v <= x[0]) { out[i] = y[0]; continue; }
    if (v >= x[n - 1]) { out[i] = y[n - 1]; continue; }
    while (x[j + 1] <= v) j++;
    out[i] = y[j] + (y[j + 1] - y[j]) * (v - x[j]) / (x[j + 1] - x[j]);
  }
  return out;
}
function gaussian(y, s) {
  const r = Math.floor(4 * s + .5), k = new Float64Array(2 * r + 1), n = y.length, out = new Float64Array(n);
  for (let i = -r; i <= r; i++) k[i + r] = Math.exp(-.5 * i * i / (s * s));
  const t = sum(k);
  for (let i = 0; i < n; i++) { let v = 0; for (let j = -r; j <= r; j++) v += k[j + r] * y[i + j >= 0 && i + j < n ? i + j : reflect(i + j, n)]; out[i] = v / t; }
  return out;
}
function medianFilter(y, k) {
  const h = k >> 1, n = y.length, out = new Float64Array(n), w = new Float64Array(k);
  for (let i = 0; i < n; i++) { for (let j = -h; j <= h; j++) w[j + h] = y[reflect(i + j, n)]; out[i] = Float64Array.from(w).sort()[h]; }
  return out;
}
function savgol5(y) {       // window 5, second order; the ends come from the parabola through the first and last five points
  const n = y.length, out = new Float64Array(n);
  for (let i = 2; i < n - 2; i++) out[i] = (-3 * y[i - 2] + 12 * y[i - 1] + 17 * y[i] + 12 * y[i + 1] - 3 * y[i + 2]) / 35;
  const end = [[31, 9, -3, -5, 3], [9, 13, 12, 6, -5]];
  for (let e = 0; e < 2; e++) { let a = 0, b = 0; for (let j = 0; j < 5; j++) { a += end[e][j] * y[j]; b += end[e][j] * y[n - 1 - j]; } out[e] = a / 35; out[n - 1 - e] = b / 35; }
  return out;
}
function penta(lam, w, b) { // (lam D'D + diag w) z = b, D the second difference
  const n = b.length, d = new Float64Array(n), e = new Float64Array(n), f = new Float64Array(n), z = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    const a0 = lam * (i === 0 || i === n - 1 ? 1 : i === 1 || i === n - 2 ? 5 : 6) + w[i], a1 = i ? lam * (i === 1 || i === n - 1 ? -2 : -4) : 0, a2 = i > 1 ? lam : 0;
    f[i] = i > 1 ? a2 / d[i - 2] : 0;
    e[i] = i ? (a1 - (i > 1 ? f[i] * d[i - 2] * e[i - 1] : 0)) / d[i - 1] : 0;
    d[i] = a0 - (i ? e[i] * e[i] * d[i - 1] : 0) - (i > 1 ? f[i] * f[i] * d[i - 2] : 0);
    z[i] = b[i] - (i ? e[i] * z[i - 1] : 0) - (i > 1 ? f[i] * z[i - 2] : 0);
  }
  for (let i = 0; i < n; i++) z[i] /= d[i];
  for (let i = n - 2; i >= 0; i--) z[i] -= e[i + 1] * z[i + 1] + (i + 2 < n ? f[i + 2] * z[i + 2] : 0);
  return z;
}
function findPeaks(y, { prominence, distance }) {
  let p = []; const n = y.length;
  for (let i = 1; i < n - 1;) {
    if (y[i - 1] < y[i]) { let j = i + 1; while (j < n - 1 && y[j] === y[i]) j++; if (y[j] < y[i]) { p.push((i + j - 1) >> 1); i = j; } else i = j; } else i++;
  }
  if (distance) {
    const keep = p.map(() => true), o = argsort(p.map(i => y[i]));
    for (let q = o.length - 1; q >= 0; q--) { const j = o[q]; if (!keep[j]) continue; for (let k = j - 1; k >= 0 && p[j] - p[k] < distance; k--) keep[k] = false; for (let k = j + 1; k < p.length && p[k] - p[j] < distance; k++) keep[k] = false; }
    p = p.filter((_, i) => keep[i]);
  }
  return p.filter(i => {
    let a = y[i], b = y[i];
    for (let j = i; j >= 0 && y[j] <= y[i]; j--) a = Math.min(a, y[j]);
    for (let j = i; j < n && y[j] <= y[i]; j++) b = Math.min(b, y[j]);
    return y[i] - Math.max(a, b) >= prominence;
  });
}

// ---------------------------------------------------------------- reading a file
const SINGLE = /\.(cif|hkl|fcf|ins|res|p4p|mtz)$/i;
const NUMBER = /[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?/g;
/** Text of a file to {x, y, header}: two columns, axis then signal, any separator, header or decimal comma; or a JCAMP-DX file. */
function readText(text, name = '') {
  if (SINGLE.test(name)) throw Error('This is a single-crystal file. Single-crystal diffraction is a separate technique, and this page reads powder patterns only.');
  if (/^\s*##TITLE=/i.test(text)) return jcamp(text);
  if (/^PK\x03\x04|^%PDF|^\x89PNG|^\xd0\xcf/.test(text) || (text.slice(0, 4000).match(/[\x00-\x08\x0e-\x1f\ufffd]/g) || []).length > 20) throw Error('This is not a text file. Save the measurement as .txt or .csv, with the axis in the first column and the signal in the second.');
  const comma = /\d,\d+\s*[;\t]|^\s*[-+\d]\d*(,\d+)?[;\t ]\s*[-+]?\d+,\d+\s*$/m.test(text), x = [], y = [], header = [];
  for (let line of text.split(/\r\n|\r|\n/)) {
    if (comma) line = line.replace(/,/g, '.');
    const v = line.match(NUMBER);
    if (v && v.length >= 2 && !/[A-DF-Za-df-z]{2}/.test(line)) { x.push(+v[0]); y.push(+v[1]); } else if (x.length < 5) header.push(line);
  }
  if (x.length < 25) throw Error(`Only ${x.length} rows with two numbers were found, and at least 25 are needed. The axis goes in the first column and the signal in the second.`);
  return { x, y, header: header.join('\n') };
}
function jcamp(text) {
  const get = k => (text.match(new RegExp('^##' + k + '=\\s*(.*)$', 'im')) || [])[1]?.trim() || '';
  if (/##NTUPLES=/i.test(text)) throw Error('This JCAMP-DX file holds several data sets. Export the one spectrum as two columns.');
  const xf = +get('XFACTOR') || 1, yf = +get('YFACTOR') || 1, x = [], y = [];
  const pairs = /##(XYPOINTS|PEAK TABLE|XYDATA)=\s*\(XY\.\.XY\)([\s\S]*?)(?=^##|$(?![\s\S]))/im.exec(text), rows = /##XYDATA=\s*\(X\+\+\(Y\.\.Y\)\)([\s\S]*?)(?=^##|$(?![\s\S]))/im.exec(text);
  if (pairs) { const v = (pairs[2].match(NUMBER) || []).map(Number); for (let i = 0; i + 1 < v.length; i += 2) { x.push(v[i] * xf); y.push(v[i + 1] * yf); } }
  else if (rows) {
    if (/[%@A-DF-Za-df-z]/.test(rows[1].replace(/\$\$.*$/gm, ''))) throw Error('This JCAMP-DX file is compressed. Export it as two columns, or as uncompressed JCAMP-DX.');
    const v = []; for (const l of rows[1].split(/\r\n|\r|\n/)) { const n = l.replace(/\$\$.*$/, '').match(NUMBER); if (n) v.push(...n.slice(1).map(Number)); }
    const a = +get('FIRSTX'), b = +get('LASTX');
    if (!isFinite(a) || !isFinite(b) || a === b) throw Error('This JCAMP-DX file does not say where its axis starts and ends.');
    v.forEach((q, i) => { x.push(a + (b - a) * i / (v.length - 1)); y.push(q * yf); });
  } else throw Error('No spectrum was found in this JCAMP-DX file.');
  if (x.length < 25) throw Error('This JCAMP-DX file holds fewer than 25 points.');
  if (/micro/i.test(get('XUNITS'))) for (let i = 0; i < x.length; i++) x[i] = 1e4 / x[i];
  return { x, y, header: ['TITLE', 'DATA TYPE', 'XUNITS', 'YUNITS'].map(k => get(k)).join('\n') };
}
/** A first guess at the technique; the page lets the person change it. */
function guess(x, header, name) {
  const s = (header + ' ' + name).toLowerCase(), lo = Math.min(...[x[0], x[x.length - 1]]), hi = Math.max(x[0], x[x.length - 1]);
  if (hi <= 180 && lo >= 0) return 'xrd';
  if (/raman/.test(s)) return 'raman';
  if (/ftir|ft-ir|infrared|transmitt|absorban|\batr\b|\bir\b/.test(s)) return 'infrared';
  return lo < 380 || hi < 2500 ? 'raman' : 'infrared';
}
function infraredKind(y, kind = 'auto') {
  if (kind === 'auto') {
    const [hi, mid, lo] = [98, 50, 2].map(q => percentile(y, q));
    kind = hi > 20 || (hi > .3 && hi <= 1.2 && hi - mid < mid - lo && mid > .4) ? 'transmittance' : 'absorbance';
  }
  if (kind !== 'transmittance') return { y: Float64Array.from(y), kind: 'absorbance' };
  const f = percentile(y, 98) > 3 ? 1 : 100;
  return { y: Float64Array.from(y, v => -Math.log10(Math.max(v * f, .1) / 100)), kind: 'transmittance' };
}

// ---------------------------------------------------------------- preprocess.py
function axisOf(s) { const g = []; for (let v = s.lo; v <= s.hi + 1e-6; v += s.step) g.push(v); return { grid: g, keep: g.map(v => !s.gaps.some(([a, b]) => v > a && v < b)) }; }
function clean(x, y) {
  const o = argsort(x).filter(i => isFinite(x[i]) && isFinite(y[i]));
  if (o.length < 10) throw Error('Fewer than 10 usable points.');
  return [Float64Array.from(o, i => x[i]), Float64Array.from(o, i => y[i])];
}
const steps = x => Float64Array.from({ length: x.length - 1 }, (_, i) => x[i + 1] - x[i]);
function arpls(y, lam) {
  const n = y.length; let w = new Float64Array(n).fill(1), z = y;
  for (let it = 0; it < 25; it++) {
    z = penta(lam, w, y.map((v, i) => v * w[i]));
    const r = y.map((v, i) => v - z[i]), neg = r.filter(v => v < 0);
    if (neg.length < 2) break;
    const m = sum(neg) / neg.length, s = Math.max(Math.sqrt(sum(neg.map(v => (v - m) ** 2)) / neg.length), 1e-12);
    const nw = r.map(v => 1 / (1 + Math.exp(Math.min(500, Math.max(-500, 2 * (v - (2 * s - m)) / s)))));
    let a = 0, b = 0; for (let i = 0; i < n; i++) { a += (w[i] - nw[i]) ** 2; b += w[i] ** 2; }
    if (Math.sqrt(a) / Math.sqrt(b) < 1e-3) break;
    w = nw;
  }
  return z;
}
/** One spectrum in, unit-length vector and mask on the channel's grid out. */
function process(x, y, s) {
  [x, y] = clean(x, y);
  const { grid, keep } = axisOf(s), d = median(steps(x));
  if (d === 0) throw Error('Most axis values repeat, so this looks like a map with several spectra in one list. Give one spectrum, or their average.');
  const native = Math.max(d, 1e-6);
  if (s.spikes && native < 4) {
    const m = medianFilter(y, 2 * Math.max(1, Math.round(6 / native)) + 1), r = y.map((v, i) => v - m[i]), c = median(r), t = 1.4826 * median(r.map(v => Math.abs(v - c))) || 1e-12;
    y = y.map((v, i) => r[i] > 12 * t ? m[i] : v);
  }
  if (s.step / native > 1.5) y = gaussian(y, .5 * s.step / native);
  const inside = grid.map(g => g >= x[0] - s.step / 2 && g <= x[x.length - 1] + s.step / 2), v = interp(grid, x, y);
  const k = [...grid.keys()].filter(i => inside[i]);
  if (k.length < .3 * grid.length) throw Error(`This spectrum covers under 30 % of ${s.lo} to ${s.hi} cm⁻¹, which is too little to compare.`);
  let u = Float64Array.from(k, i => v[i]); const lo = Math.min(...u);
  u = u.map(q => q - lo); const top = percentile(u, 99) || 1; u = u.map(q => q / top);
  const base = arpls(u, s.lam); u = u.map((q, i) => q - base[i]);
  if (s.smooth === 5 && u.length > 5) u = savgol5(u);
  const full = new Float64Array(grid.length); k.forEach((i, j) => { full[i] = Math.max(u[j], 0); });
  const X = Float32Array.from(full.filter((_, i) => keep[i])), M = Uint8Array.from(inside.filter((_, i) => keep[i]), Number), n = Math.sqrt(sum(X.map(q => q * q)));
  if (!(n > 0)) throw Error('No signal is left after the background is taken off.');
  return { X: X.map(q => q / n), M };
}

// ---------------------------------------------------------------- search.py
/** Matrix rows (n x L) prepared for comparison: the first derivative, or the curve itself, with each window scaled to unit length. */
function features(X, M, L, cuts, deriv) {
  const n = X.length / L, F = new Float32Array(X.length), E = new Uint8Array(X.length);
  for (let r = 0; r < n; r++) {
    const o = r * L;
    for (let i = 0; i < L; i++) {
      if (deriv) {
        E[o + i] = M[o + i] & M[o + (i + 1) % L] & M[o + (i + L - 1) % L];
        F[o + i] = E[o + i] ? (i === 0 ? X[o + 1] - X[o] : i === L - 1 ? X[o + i] - X[o + i - 1] : (X[o + i + 1] - X[o + i - 1]) / 2) : 0;
      } else { E[o + i] = M[o + i]; F[o + i] = X[o + i]; }
    }
    for (let w = 0; w + 1 < cuts.length; w++) {
      let s = 0; for (let i = cuts[w]; i < cuts[w + 1]; i++) s += F[o + i] ** 2;
      s = Math.sqrt(s); if (s > 1e-9) for (let i = cuts[w]; i < cuts[w + 1]; i++) F[o + i] /= s;
    }
  }
  return { F, E };
}
function derivative(X, M, L) {
  const D = new Float32Array(X.length), E = new Uint8Array(X.length);
  for (let o = 0; o < X.length; o += L) for (let i = 0; i < L; i++) if (M[o + i] & M[o + (i + 1) % L] & M[o + (i + L - 1) % L]) { E[o + i] = 1; D[o + i] = i === 0 ? X[o + 1] - X[o] : i === L - 1 ? X[o + i] - X[o + i - 1] : (X[o + i + 1] - X[o + i - 1]) / 2; }
  return { D, E };
}
function correlate(q, e, lib, L) {
  const n = lib.F.length / L, C = new Float32Array(n), O = new Float32Array(n), all = sum(e), q2 = q.map(v => v * v);
  for (let r = 0, o = 0; r < n; r++, o += L) {
    let a = 0, b = 0, c = 0, m = 0;
    for (let i = 0; i < L; i++) { const f = lib.F[o + i], g = lib.E[o + i]; a += q[i] * f; if (e[i]) { b += f * f; m += g; } if (g) c += q2[i]; }
    const d = Math.sqrt(b * c); C[r] = d > 1e-9 ? a / d : 0; O[r] = m / all;
  }
  return { C, O };
}

// ---------------------------------------------------------------- models.py, forward pass only
function network(A, B, P, L) {
  let h = [A, B].map(v => Float32Array.from(v)), n = L;
  for (let k = 0; k < 3; k++) {
    const w = P[`conv${k}.w`], b = P[`conv${k}.b`], [o, c, s] = w.shape, out = [], m = n >> 1;
    for (let j = 0; j < o; j++) {
      const t = new Float32Array(n).fill(b.data[j]);
      for (let i = 0; i < c; i++) for (let q = 0; q < s; q++) { const v = w.data[(j * c + i) * s + q], d = q - 3, x = h[i]; for (let p = Math.max(0, -d); p < Math.min(n, n - d); p++) t[p] += v * x[p + d]; }
      const r = new Float32Array(m); for (let p = 0; p < m; p++) r[p] = Math.max(t[2 * p], t[2 * p + 1], 0);
      out.push(r);
    }
    h = out; n = m;
  }
  let v = new Float32Array(h.length * n); h.forEach((r, i) => v.set(r, i * n));
  for (let k = 0; k < 2; k++) {
    const w = P[`dense${k}.w`], b = P[`dense${k}.b`], [o, c] = w.shape, r = new Float32Array(o);
    for (let j = 0; j < o; j++) { let s = b.data[j]; for (let i = 0; i < c; i++) s += w.data[j * c + i] * v[i]; r[j] = k ? s : Math.max(s, 0); }
    v = r;
  }
  return v;
}
function softmax(l, t) { const m = Math.max(...l), p = Array.from(l, v => Math.exp((v - m) * t)), s = sum(p); return p.map(v => v / s); }

// ---------------------------------------------------------------- nitrile.py
function nitrile(x, y) {
  [x, y] = clean(x, y);
  const k = [...x.keys()].filter(i => x[i] >= 2180 && x[i] <= 2290);
  if (k.length < 12 || x[k[0]] > 2190 || x[k[k.length - 1]] < 2280) return null;
  const g = []; for (let v = 2182; v < 2289; v += 2) g.push(v);
  const native = median(steps(Float64Array.from(k, i => x[i]))), v = interp(g, x, native < 8 ? gaussian(y, 4 / native) : y), line = g.map(q => q >= 2216 && q <= 2258);
  const A = [[0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]], t = g.map(q => (q - 2235) / 50);
  g.forEach((_, i) => { if (!line[i]) for (let a = 0; a < 3; a++) { for (let b = 0; b < 3; b++) A[a][b] += t[i] ** (a + b); A[a][3] += v[i] * t[i] ** a; } });
  for (let a = 0; a < 3; a++) for (let b = 0; b < 3; b++) if (b !== a) { const f = A[b][a] / A[a][a]; for (let c = a; c < 4; c++) A[b][c] -= f * A[a][c]; }
  const c = A.map((r, i) => r[3] / r[i]), r = v.map((q, i) => q - c[0] - c[1] * t[i] - c[2] * t[i] ** 2), off = Array.from(r).filter((_, i) => !line[i]), m = sum(off) / off.length;
  let lo = Infinity, hi = -Infinity; for (const q of y) { lo = Math.min(lo, q); hi = Math.max(hi, q); }
  const noise = Math.max(Math.sqrt(sum(off.map(q => (q - m) ** 2)) / (off.length - 3)), 1e-3 * (hi - lo), 1e-12);
  return Math.max(...Array.from(r).filter((_, i) => g[i] >= 2224 && g[i] <= 2250)) / noise;
}
function reweigh(P, classes, n, z) {
  const i = n.styrene.map(c => classes.indexOf(c)).filter(j => j >= 0);
  if (z === null || !isFinite(z) || i.length < 2) return P;
  const [limit, there, not] = n.rate, f = i.map(j => { const s = n.has.includes(classes[j]) ? there : not; return z > limit ? s : 1 - s; });
  const all = sum(i.map(j => P[j])), w = i.map((j, k) => P[j] * f[k]), t = Math.max(sum(w), 1e-300);
  P = P.slice(); i.forEach((j, k) => { P[j] = w[k] / t * all; });
  return P;
}

// ---------------------------------------------------------------- one spectral channel: channels.py, names.py and Identifier.channel
const elementsOf = f => new Set((String(f).match(/[A-Z][a-z]?/g) || []));
function unpack(meta, buffer) {
  const T = { float32: Float32Array, uint8: Uint8Array, uint16: Uint16Array }, out = {};
  for (const [k, v] of Object.entries(meta.pack.arrays)) out[k] = { shape: v.shape, data: new T[v.type](buffer, v.at, v.shape.reduce((a, b) => a * b, 1)) };
  return out;
}
class Channel {
  constructor(meta, buffer) {
    this.m = meta; const p = this.p = unpack(meta, buffer), [n, L] = p.X.shape; this.L = L; this.n = n;
    const a = axisOf(meta.axis); this.axis = a.grid.filter((_, i) => a.keep[i]);
    this.cuts = [0, ...this.axis.slice(1).map((v, i) => v - this.axis[i] > 3 * meta.axis.step ? i + 1 : 0).filter(Boolean), L];
    const X = this.X = new Float32Array(n * L); for (let r = 0; r < n; r++) for (let c = 0; c + 1 < this.cuts.length; c++) { const k = p.scale.data[r * (this.cuts.length - 1) + c]; for (let i = r * L + this.cuts[c]; i < r * L + this.cuts[c + 1]; i++) X[i] = p.X.data[i] * k; }
    const M = new Uint8Array(n * L), w = p.M.shape[1];
    for (let r = 0; r < n; r++) for (let i = 0; i < L; i++) M[r * L + i] = p.M.data[r * w + (i >> 3)] >> (7 - (i & 7)) & 1;
    this.lib = features(X, M, L, this.cuts, true);
    this.M = M;
    const [k, G] = p.S.shape, w2 = p.N.shape[1], T = Float32Array.from(p.S.data), N = new Uint8Array(k * G);
    for (let r = 0; r < k; r++) for (let i = 0; i < G; i++) N[r * G + i] = p.N.data[r * w2 + (i >> 3)] >> (7 - (i & 7)) & 1;
    this.min = { G, n: k, T, N, ...derivative(T, N, G) };
  }
  prepare(x, y, kind) {
    let read = null;
    if (this.m.channel === 'infrared') { const k = infraredKind(y, kind); y = k.y; read = k.kind; }
    let curve = null; try { const c = process(x, y, this.m.minerals); curve = { S: c.X.map(Math.sqrt), N: c.M }; } catch { /* too short for the mineral comparison: the other one is used */ }
    return { ...process(x, y, this.m.axis), z: nitrile(x, y), read, curve };
  }
  /** minerals.likeness of one curve with every mineral on file: the mean of two correlations, of the curves and of their first derivatives, each at its best slide */
  minerals({ S, N }) {
    const { G, n, T, N: H, D, E } = this.min, m = this.m.minerals, q = derivative(S, N, G), out = new Float32Array(n);
    const alike = (f, e, B, W, o, k, centred) => {
      let c = 0, fg = 0, ff = 0, gg = 0, a = 0, b = 0, all = 0;
      for (let i = 0; i < G; i++) { if (!e[i]) continue; all++; const j = o + (i - k + G) % G; if (!W[j]) continue; const u = f[i], v = B[j]; c++; fg += u * v; ff += u * u; gg += v * v; a += u; b += v; }
      if (centred) { fg -= a * b / c; ff -= a * a / c; gg -= b * b / c; }
      const r = fg / Math.sqrt(ff * gg); return isFinite(r) && c >= m.overlap * Math.max(all, 1) ? r : -1;
    };
    for (let r = 0; r < n; r++) {
      let a = -9, b = -9;
      for (let k = -m.slide; k <= m.slide; k++) { a = Math.max(a, alike(q.D, q.E, D, E, r * G, k, false) - m.cost * Math.abs(k)); b = Math.max(b, alike(S, N, T, H, r * G, k, true) - m.cost * Math.abs(k)); }
      out[r] = (a + b) / 2;
    }
    return out;
  }
  /** o.elements: a Set of symbols known to be in the sample, or null. */
  identify(q, o = {}) {
    const { m, p, L } = this, cl = m.classes, el = o.elements;
    const A = features(q.X, q.M, L, this.cuts, false), B = features(q.X, q.M, L, this.cuts, true), k = Math.sqrt(L) / 2;
    const { C, O } = correlate(B.F, B.E, this.lib, L), S = new Array(cl.length).fill(-Infinity), at = new Array(cl.length), T = p.taught.data, N = p.name.data;
    const nameS = new Array(m.names.length).fill(-Infinity), nameAt = new Array(m.names.length);
    const own = new Float32Array(this.n);        // likeness for the shortlist: minerals in their own way, the rest as plastics
    for (let r = 0; r < this.n; r++) { if (T[r] < 255 && C[r] > S[T[r]]) { S[T[r]] = C[r]; at[T[r]] = r; } own[r] = N[r] < 65535 && O[r] >= .5 ? C[r] : -1; }
    const C2 = own.slice();
    if (q.curve) this.minerals(q.curve).forEach((v, i) => { const r = p.mineral_row.data[i], u = own[r], w = m.minerals.with_old; own[r] = v > -.9 ? (u > -.9 ? w * u + (1 - w) * v : v) : u; });
    for (let r = 0; r < this.n; r++) if (N[r] < 65535 && own[r] > nameS[N[r]]) { nameS[N[r]] = own[r]; nameAt[N[r]] = r; }
    const top = Math.max(...S), Pm = reweigh(softmax(network(A.F.map(v => v * k), B.F.map(v => v * k), p, L), m.t_model), cl, m.nitrile, q.z), Ps = reweigh(softmax(S, m.t_search), cl, m.nitrile, q.z);
    const both = Pm.map((v, i) => (v + Ps[i]) / 2), best = Pm.indexOf(Math.max(...Pm)), second = Ps.indexOf(Math.max(...Ps)), left = Pm.filter(v => 1 - v <= m.q).length, novel = top < m.novel;
    const thin = m.never_named.includes(cl[best]), vw = p.variety.shape[1];
    let j = -1; for (let r = 0; r < this.n; r++) if (N[r] < 65535 && C2[r] > top && (j < 0 || C2[r] > C2[j]) && !(p.variety.data[r * vw + (best >> 3)] >> (7 - (best & 7)) & 1)) j = r;
    const ok = left === 1 && !novel && !thin && best === second, nearer = j >= 0 ? m.names[N[j]].name : '';
    const why = novel ? 'nothing in the library is close enough' : thin ? `it looks most like ${cl[best]}, which too few laboratories measured for it to be named` : left !== 1 ? `${left || 'several'} materials stay possible` : best !== second ? `the trained model says ${cl[best]} and the library search says ${cl[second]}` : nearer ? `${nearer}, which is on file but was not taught, is closer than any taught material` : '';
    const kept = cl.filter((_, i) => 1 - Pm[i] <= m.conflict_q);
    return { channel: m.channel, answer: ok && !nearer ? cl[best] : null, why, best: cl[best], second: cl[second], novel, top, nearer, model: Pm, search: Ps, kept: kept.length ? kept : [cl[best]], alone: ok && !nearer, z: q.z,
      ranked: argsort(both, true).map(i => ({ name: cl[i], p: both[i], likeness: S[i], record: at[i] })),
      onFile: argsort(nameS, true).filter(i => nameS[i] >= .3 && (!el || !m.names[i].formula || [...elementsOf(m.names[i].formula)].every(e => 'CO'.includes(e) || e === 'H' || e === 'D' || el.has(e)))).map(i => ({ ...m.names[i], likeness: nameS[i], record: nameAt[i] })) };
  }
  curve(r) { return { X: this.X.subarray(r * this.L, (r + 1) * this.L), M: this.M.subarray(r * this.L, (r + 1) * this.L), source: this.m.sources[this.p.source.data[r]] }; }
  /** bands.read: rows of the table this spectrum shows, strongest first */
  bands(X) {
    const h = Math.max(...X), pk = findPeaks(X, { prominence: .03 * h });
    return this.m.bands.map(b => { let j = -1; for (const i of pk) if (Math.abs(this.axis[i] - b.at) <= this.m.tolerance && (j < 0 || Math.abs(this.axis[i] - b.at) < Math.abs(this.axis[j] - b.at))) j = i; return j < 0 ? null : { ...b, found: this.axis[j], height: X[j] / h }; }).filter(Boolean).sort((a, b) => b.height - a.height);
  }
}

// ---------------------------------------------------------------- powder diffraction: phase.py, against SIMULATED lines
const rad = Math.PI / 180, TOL = .15, SEEN = .85, STRETCH = Array.from({ length: 21 }, (_, i) => -.01 + .001 * i), LN = Math.log;
function composition(f) {
  const read = s => { const o = {}; for (const m of s.matchAll(/\(([^()]*)\)([\d.]*)|([A-Z][a-z]?)([\d.]*)/g)) { if (m[3]) o[m[3]] = (o[m[3]] || 0) + (+m[4] || 1); else for (const [k, v] of Object.entries(read(m[1]))) o[k] = (o[k] || 0) + v * (+m[2] || 1); } return o; };
  const c = read(String(f)); delete c.H; delete c.D; const n = sum(Object.values(c)); for (const k in c) c[k] /= n; return c;
}
const apart = (a, b) => .5 * sum([...new Set([...Object.keys(a), ...Object.keys(b)])].map(k => Math.abs((a[k] || 0) - (b[k] || 0))));
function robustBaseline(y, lam) {
  const n = y.length; let w = new Float64Array(n).fill(1), z, lo = Infinity, hi = -Infinity; for (const v of y) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
  for (let k = 0; k < 30; k++) { z = penta(lam, w, y.map((v, i) => v * w[i])); const r = y.map((v, i) => v - z[i]), s = Math.max(1.4826 * median(r.map(Math.abs)), 1e-4 * (hi - lo), 1e-12); w = r.map(v => 1 / (1 + (v / (2 * s)) ** 2) ** 2 + 1e-6); }
  return z;
}
function observed(x, y, wavelength) {
  [x, y] = clean(x, y);
  if (wavelength) { const s = x.map(v => Math.sin(v * rad / 2) * 1.54184 / wavelength), k = [...x.keys()].filter(i => s[i] > 0 && s[i] < 1); y = Float64Array.from(k, i => y[i]); x = Float64Array.from(k, i => 2 * Math.asin(s[i]) / rad); }
  const a = Math.max(x[0], 5), b = Math.min(x[x.length - 1], 90), n = Math.ceil((b - a) / .02 - 1e-9);
  if (!(n >= 500)) throw Error('The pattern covers under 10 degrees between 5 and 90° 2θ.');
  const g = Float64Array.from({ length: n }, (_, i) => a + .02 * i); let v = interp(g, x, y), lo = 0; for (const q of v) lo = Math.min(lo, q); v = gaussian(v.map(q => q - lo), 3);
  const z = robustBaseline(v, 1e6), r = v.map((q, i) => q - z[i]), s = 1.4826 * median(steps(r).map(Math.abs)) + 1e-9; let top = 0; for (const q of r) top = Math.max(top, q);
  const T = [], h = [];
  for (const i of findPeaks(r, { prominence: Math.max(6 * s, .03 * top), distance: 5 })) {
    const e = T.length - 1;
    if (e >= 0 && g[i] - T[e] < .35) { T[e] = (T[e] * h[e] + g[i] * r[i]) / (h[e] + r[i]); h[e] = Math.max(h[e], r[i]); } else { T.push(g[i]); h.push(r[i]); }
  }
  return { T, h, lo: g[0], hi: g[n - 1], g, r };
}
class Diffraction {
  constructor(meta, buffer) {
    const p = unpack(meta, buffer), n = p.count.data.length; this.n = n; this.start = new Uint32Array(n + 1); for (let i = 0; i < n; i++) this.start[i + 1] = this.start[i] + p.count.data[i];
    this.t = Float64Array.from(p.t.data, v => v / 700); this.i = Float32Array.from(p.i.data, v => v / 255); this.S = this.t.map(v => LN(Math.sin(v * rad / 2)));
    this.sg = p.space_group.data; this.formula = meta.formula.split('|'); this.phase = meta.phase.split('|'); this.ref = meta.ref.split('|'); this.el = this.formula.map(f => [...elementsOf(f)].filter(e => e !== 'H' && e !== 'D')); this.comp = [];
  }
  composition(i) { return this.comp[i] ||= composition(this.formula[i]); }
  shortlist({ T, lo, hi }, keep, n = 400) {
    const st = 1e-4, s0 = LN(Math.sin(Math.max(lo, 1) * rad / 2)) - .02, len = Math.floor((LN(Math.sin(hi * rad / 2)) + .02 - s0) / st) + 1, near = new Uint8Array(len);
    for (let i = 0, j = 0; i < len; i++) { const g = 2 * Math.asin(Math.min(1, Math.exp(s0 + st * i))) / rad; while (j + 1 < T.length && Math.abs(T[j + 1] - g) <= Math.abs(T[j] - g)) j++; near[i] = Math.abs(T[j] - g) < TOL ? 1 : 0; }
    const f = Math.min(.9, Math.max(.01, 2 * TOL * T.length / (hi - lo))), hit = LN(SEEN / f), miss = LN((1 - SEEN) / (1 - f)), best = new Float64Array(this.n).fill(-Infinity), share = new Float64Array(this.n).fill(-Infinity), E = STRETCH.filter((_, i) => i % 2 === 0), up = E.map(e => Math.log1p(e) / st);
    for (let k = 0; k < this.n; k++) {
      if (keep && !keep(k)) continue;
      let top = 0; const a = this.start[k], b = this.start[k + 1]; for (let j = a; j < b; j++) if (this.t[j] > lo + .3 && this.t[j] < hi - .3 && this.i[j] > top) top = this.i[j];
      if (!top) continue;
      let full = 0; const got = new Float64Array(E.length);
      for (let j = a; j < b; j++) { const w = this.i[j] / top; if (this.t[j] > lo + .3 && this.t[j] < hi - .3 && w > .08) { const v = Math.sqrt(w), q = (this.S[j] - s0) / st; full += v; for (let e = 0; e < E.length; e++) if (near[Math.min(len - 1, Math.max(0, Math.trunc(q - up[e])))]) got[e] += v; } }
      for (let e = 0; e < E.length; e++) best[k] = Math.max(best[k], miss * full + (hit - miss) * got[e] - .5 * (E[e] / .003) ** 2);
      if (full > 1.5) share[k] = best[k] / full;
    }
    const pick = v => argsort(v, true).slice(0, n); return [...new Set([...pick(best), ...pick(share)])].filter(k => isFinite(best[k])).sort((a, b) => a - b);
  }
  score({ T, h, lo, hi }, k) {
    const top = Math.max(...h), u = h.map(v => Math.sqrt(Math.max(v, 0) / top)), span = hi - lo; let best = 0, at = 0, ok = false;
    for (const e of STRETCH) {
      const q = [], w = []; let m = 0;
      for (let j = this.start[k]; j < this.start[k + 1]; j++) { const p = 2 * Math.asin(Math.min(1, Math.sin(this.t[j] * rad / 2) / (1 + e))) / rad; if (p > lo + .2 && p < hi - .2) { q.push(p); w.push(this.i[j]); m = Math.max(m, this.i[j]); } }
      if (!q.length) continue;
      const Q = [], V = []; q.forEach((p, i) => { if (w[i] / m > .08) { Q.push(p); V.push(Math.sqrt(w[i] / m)); } });
      const c = v => Math.min(.9, Math.max(.01, v)), f = c(2 * TOL * T.length / span), g = c(2 * TOL * Q.length / span), a = new Uint8Array(Q.length), b = new Uint8Array(T.length);
      for (let i = 0; i < Q.length; i++) for (let j = 0; j < T.length; j++) if (Math.abs(Q[i] - T[j]) < TOL) a[i] = b[j] = 1;
      let L = -.5 * (e / .003) ** 2; V.forEach((v, i) => { L += v * (a[i] ? LN(SEEN / f) : LN((1 - SEEN) / (1 - f))); }); u.forEach((v, j) => { L += v * (b[j] ? LN(SEEN / g) : LN((1 - SEEN) / (1 - g))); });
      if (!ok || L > best) { best = L; at = e; ok = true; }
    }
    return ok ? { odds: best, k, stretch: at } : null;
  }
  /** o.elements: Set of symbols known to be in the sample, or null. */
  identify(q, o = {}) {
    const { elements: el } = o;
    if (!q.T.length) return { channel: 'xrd', answer: null, why: 'no usable peak was found', ranked: [], peaks: q };
    const keep = el ? k => this.el[k].every(e => el.has(e)) : null; let tried = this.n; if (keep) { tried = 0; for (let k = 0; k < this.n; k++) tried += keep(k); }
    const r = this.shortlist(q, keep).map(k => this.score(q, k)).filter(Boolean).sort((a, b) => b.odds - a.odds), top = [];
    for (const c of r.slice(0, 200)) { if (!top.some(t => this.sg[t.k] === this.sg[c.k] && apart(this.composition(t.k), this.composition(c.k)) < .1)) top.push(c); if (top.length === 10) break; }
    const need = LN(1000) + LN(Math.max(tried, 1)), first = top[0], enough = first && first.odds >= need, clear = enough && first.odds - Math.max(top[1]?.odds || 0, 0) >= LN(20), absent = first && el ? [...el].filter(e => e !== 'H' && e !== 'D' && !(e in this.composition(first.k))) : [];
    const why = !enough ? 'too few lines agree with any structure' : !clear ? 'another phase fits almost as well' : !el ? 'the structure type fits, but compounds of one type look alike: add the elements, from EDS or XRF' : absent.length ? `the best phase holds no ${absent.join(', ')}, so it is not the whole sample` : '';
    return { channel: 'xrd', answer: why ? null : this.phase[first.k] || this.formula[first.k], why, tried, need, peaks: q, ranked: top.map(c => ({ name: this.phase[c.k] || this.formula[c.k], formula: this.formula[c.k], space_group: this.sg[c.k], odds: c.odds, stretch: c.stretch, k: c.k, ref: this.ref[c.k], fits: c.odds >= need })) };
  }
  lines(k, e = 0) { const out = []; for (let j = this.start[k]; j < this.start[k + 1]; j++) out.push([2 * Math.asin(Math.min(1, Math.sin(this.t[j] * rad / 2) / (1 + e))) / rad, this.i[j]]); return out; }
}

// ---------------------------------------------------------------- two measurements of one sample
/** Infrared and Raman: fusion.py for two channels. A channel that does not recognise the sample has no vote; two that rule each other out are a conflict, never an average. */
function together(a, b, A, B, f) {
  const U = f.universe, n = U.length, E = [[a, A.m], [b, B.m]], L = new Array(n).fill(0);
  for (const [r, m] of E) { if (r.novel) continue; const rest = Math.max(1 - Math.max(...r.model), 1e-3) / n; U.forEach((c, i) => { const j = m.classes.indexOf(c); L[i] += f.weight[r.channel] * LN(Math.max(j < 0 ? rest : r.model[j], 1e-6) * n); }); }
  const p = softmax(L, 1), best = U[p.indexOf(Math.max(...p))], ranked = argsort(p, true).map(i => ({ name: U[i], p: p[i] }));
  if (!a.novel && !b.novel && !a.kept.some(c => b.kept.includes(c)) && B.m.classes.includes(a.best) && A.m.classes.includes(b.best)) {
    const w = f.reliability[a.channel] * Math.max(...a.model) <= f.reliability[b.channel] * Math.max(...b.model) ? a : b;
    return { answer: null, conflict: { say: { [a.channel]: a.kept, [b.channel]: b.kept }, repeat: w.channel }, ranked, why: 'the two measurements contradict each other' };
  }
  const thin = E.some(([, m]) => m.never_named.includes(best)), ok = Math.max(...p) >= f.limit && !thin && !(a.novel && b.novel) && (a.alone || b.alone);
  return { answer: ok ? best : null, ranked, why: ok ? '' : a.novel && b.novel ? 'neither spectrum resembles a taught material' : 'neither measurement is sure enough by itself' };
}
/** A spectrum and a powder pattern: the 30 closest crystalline names of the spectrum, each scored against the pattern, ordered by the sum of the two ranks (share/minerals.py). */
function withPattern(r, q, D) {
  const key = c => Object.keys(c).sort().join('-');
  if (!D.byElements) { D.byElements = new Map(); for (let k = 0; k < D.n; k++) { const s = key(D.composition(k)); D.byElements.has(s) ? D.byElements.get(s).push(k) : D.byElements.set(s, [k]); } }
  const L = r.onFile.filter(c => c.crystal).slice(0, 30).map((c, i) => {
    const f = c.formula ? composition(c.formula) : null; let best = null;
    if (f && q.T.length) for (const k of D.byElements.get(key(f)) || []) if (apart(f, D.composition(k)) < .1) { const s = D.score(q, k); if (s && (!best || s.odds > best.odds)) best = s; }
    return { ...c, spectrum: i + 1, pattern: best };
  });
  const o = L.map(c => c.pattern ? c.pattern.odds : -Infinity);
  L.forEach((c, i) => { c.place = 1 + o.filter(v => v > o[i]).length; });
  return L.sort((a, b) => a.spectrum + a.place - b.spectrum - b.place || a.spectrum - b.spectrum);
}

root.Engine = { together, withPattern,  readText, guess, infraredKind, process, features, Channel, Diffraction, observed, composition, apart, elementsOf, softmax, argsort, interp };
})(typeof globalThis !== 'undefined' ? globalThis : window);
