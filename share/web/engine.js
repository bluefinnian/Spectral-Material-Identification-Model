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
/** A curve of very many points, as means of neighbours: 30,000 are more than any grid here needs. */
function thin(t, most = 30000) {
  const k = Math.ceil(t.x.length / most); if (k < 2) return t;
  const mean = a => Array.from({ length: Math.floor(a.length / k) }, (_, i) => { let s = 0; for (let j = 0; j < k; j++) s += a[i * k + j]; return s / k; }); return { ...t, x: mean(t.x), y: mean(t.y) };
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
  if (s.lo > 400 && x[x.length - 1] < 60) throw Error('The axis looks like wavelength in µm. Give wavenumbers in cm⁻¹: 10,000 divided by the wavelength.');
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
  const T = { float32: Float32Array, uint8: Uint8Array, uint16: Uint16Array, int16: Int16Array, int32: Int32Array }, out = {};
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
  /** o.elements: what known() made of the composition, or null. */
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
      onFile: argsort(nameS, true).filter(i => nameS[i] >= .3 && agrees(m.names[i].formula, el, 'CO')).map(i => ({ ...m.names[i], likeness: nameS[i], record: nameAt[i] })) };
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
  if (!(n >= 500)) throw Error(`The pattern covers under 10 degrees between 5 and 90° 2θ.${x[x.length - 1] < 13 ? ' If the axis is q, convert it to 2θ.' : ''}`);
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
  /** o.elements: what known() made of the composition, or null. A phase gets a name only when the list of elements is complete. */
  identify(q, o = {}) {
    const { elements: el } = o;
    if (!q.T.length) return { channel: 'xrd', answer: null, why: 'no usable peak was found', ranked: [], peaks: q };
    const keep = el ? k => [...el.need].every(e => this.el[k].includes(e)) && (!el.only || this.el[k].every(e => el.only.has(e))) : null, whole = el?.only; let tried = this.n; if (keep) { tried = 0; for (let k = 0; k < this.n; k++) tried += keep(k); }
    const r = this.shortlist(q, keep).map(k => this.score(q, k)).filter(Boolean).sort((a, b) => b.odds - a.odds), top = [];
    for (const c of r.slice(0, 200)) { if (!top.some(t => this.sg[t.k] === this.sg[c.k] && apart(this.composition(t.k), this.composition(c.k)) < .1)) top.push(c); if (top.length === 10) break; }
    const need = LN(1000) + LN(Math.max(tried, 1)), first = top[0], enough = first && first.odds >= need, clear = enough && first.odds - Math.max(top[1]?.odds || 0, 0) >= LN(20), absent = first && el ? [...el.need].filter(e => !(e in this.composition(first.k))) : [];
    const why = !enough ? 'too few lines agree with any structure' : !clear ? 'another phase fits almost as well' : !el ? 'the structure type fits, but compounds of one type look alike: add the elements, from EDS or XRF' : !whole ? 'other elements may be in the sample, and compounds of one type look alike' : absent.length ? `the best phase holds no ${absent.join(', ')}, so it is not the whole sample` : '';
    return { channel: 'xrd', answer: why ? null : this.phase[first.k] || this.formula[first.k], why, tried, need, peaks: q, ranked: top.map(c => ({ name: this.phase[c.k] || this.formula[c.k], formula: this.formula[c.k], space_group: this.sg[c.k], odds: c.odds, stretch: c.stretch, k: c.k, ref: this.ref[c.k], fits: c.odds >= need })) };
  }
  lines(k, e = 0) { const out = []; for (let j = this.start[k]; j < this.start[k + 1]; j++) out.push([2 * Math.asin(Math.min(1, Math.sin(this.t[j] * rad / 2) / (1 + e))) / rad, this.i[j]]); return out; }
}

// ---------------------------------------------------------------- DSC and TGA: thermal.py and share/thermal.py
const GRID = Array.from({ length: 361 }, (_, i) => i - 60), TG = Array.from({ length: 121 }, (_, i) => 60 + 4 * i), trapezoid = (y, x, a, b) => { let s = 0; for (let i = a; i < b; i++) s += (y[i] + y[i + 1]) / 2 * (x[i + 1] - x[i]); return s; };
/** scipy's find_peaks with prominences and widths at half prominence. */
function tops(y) {
  return findPeaks(y, { prominence: -Infinity }).map(k => {
    let a = y[k], b = y[k], l = k, r = k;
    for (let j = k; j >= 0 && y[j] <= y[k]; j--) if (y[j] < a) { a = y[j]; l = j; }
    for (let j = k; j < y.length && y[j] <= y[k]; j++) if (y[j] < b) { b = y[j]; r = j; }
    const p = y[k] - Math.max(a, b), h = y[k] - p / 2; let i = k, j = k;
    while (l < i && h < y[i]) i--; while (j < r && h < y[j]) j++;
    return { k, p, w: j - (y[j] < h ? (h - y[j]) / (y[j - 1] - y[j]) : 0) - i - (y[i] < h ? (h - y[i]) / (y[i + 1] - y[i]) : 0) };
  });
}
function rampBaseline(y) {
  const n = y.length; let w = new Float64Array(n).fill(1), z = y, lo = Infinity, hi = -Infinity; for (const v of y) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
  for (let it = 0; it < 30; it++) { z = penta(3e5, w, y.map((v, i) => v * w[i])); const r = y.map((v, i) => v - z[i]), s = Math.max(1.4826 * median(r.map(Math.abs)), 1e-4 * (hi - lo), 1e-12); w = r.map(v => 1 / (1 + (v / (2 * s)) ** 2) ** 2 + 1e-6); }
  return z;
}
function largest(s, floor) {
  const q = tops(s).filter(t => s[t.k] >= floor && t.p >= floor && t.w >= 1.5); if (!q.length) return null;
  const b = q.reduce((a, t) => t.p > a.p ? t : a), k = b.k, low = .02 * s[k]; let lo = k, hi = k;
  while (lo > 0 && s[lo] > low) lo--; while (hi < s.length - 1 && s[hi] > low) hi++;
  return { k, w: b.w, lo, hi, n: q.filter(t => t.p > .15 * b.p).length };
}
/** One ramp: the last heating of a heat, cool, heat file, or the whole of a file with a single ramp. */
function ramp(x, y) {
  const n = x.length, s = gaussian(x, Math.max(1, Math.min(20, n / 300))), part = []; let a = 0, up = 0;
  for (let i = 1; i < n; i++) { const d = s[i] - s[a]; if (!up && Math.abs(d) > 2) up = Math.sign(d); if (!up) continue; let far = part.far ?? a; if (up * (s[i] - s[far]) > 0) far = i; part.far = far; if (up * (s[far] - s[i]) > 5) { part.push([a, far, up]); a = far; up = -up; part.far = i; } }
  part.push([a, n - 1, up || 1]);
  const long = part.filter(([a, b]) => Math.abs(x[b] - x[a]) >= 60), hot = long.filter(p => p[2] > 0), one = part.length === 1 || !long.length ? null : hot[hot.length - 1] || long[long.length - 1];
  return one ? { x: x.slice(one[0], one[1] + 1), y: y.slice(one[0], one[1] + 1), parts: long.length } : { x, y, parts: 1 };
}
function processDSC(x, y, exo = 'auto') {
  const cooling = median(steps(x)) < 0, o = argsort(x).filter(i => isFinite(x[i]) && isFinite(y[i]));
  if (o.length < 30) throw Error('Fewer than 30 points.');
  x = Float64Array.from(o, i => x[i]); y = Float64Array.from(o, i => y[i]);
  const native = Math.max(median(steps(x)), 1e-3), all = interp(GRID, x, native < .7 ? gaussian(y, .5 / native) : y), a = x[0] + (cooling ? 0 : 4), b = x[x.length - 1] - (cooling ? 4 : 0), k = GRID.map((_, i) => i).filter(i => GRID[i] >= a && GRID[i] <= b);
  if (k.length < 25) throw Error('The curve covers under 25 degrees between −60 and 300 °C.');
  const t = k.map(i => GRID[i]), v = Float64Array.from(k, i => all[i]), z = rampBaseline(v); let r = v.map((q, i) => q - z[i]), sign;
  if (exo === 'up' || exo === 'down') sign = exo === 'up' ? -1 : 1;
  else {
    const g = gaussian(r, 1), m = g.map(Math.abs), top = Math.max(...m), at = m.indexOf(top);
    if (cooling) sign = g[at] > 0 ? -1 : 1; else { const p = tops(m).filter(q => q.p >= .35 * top && q.w >= 2); sign = g[p.length ? p[p.length - 1].k : at] > 0 ? 1 : -1; }
  }
  if (cooling) sign = -sign;
  r = r.map(q => q * sign);
  const s = gaussian(r, 1), high = Math.max(...s.map(Math.abs)), floor = Math.max(8 * (1.4826 * median(steps(r).map(Math.abs)) + 1e-12), .05 * high), up = largest(s, floor), q = [NaN, NaN, NaN, NaN, NaN, NaN, NaN, NaN], read = [];
  const area = (s, p) => trapezoid(s, t, p.lo, p.hi);
  if (up) { q[0] = t[up.k]; q[1] = up.w; q[7] = up.n; read.push({ name: cooling ? 'Crystallisation peak' : 'Melting peak', value: t[up.k], unit: '°C' }); }
  if (!cooling) { const neg = s.map(v => -v), dn = largest(neg, floor); if (dn && up && dn.k < up.k) { q[2] = t[dn.k]; q[3] = area(neg, dn) / Math.max(area(s, up), 1e-9); read.push({ name: 'Cold crystallisation', value: t[dn.k], unit: '°C' }); } }
  const full = new Float64Array(361), most = Math.max(...r.map(Math.abs), 1e-12), M = new Uint8Array(361); k.forEach((i, j) => { full[i] = s[j] / most; M[i] = 1; });
  const X = Float32Array.from(gaussian(full, 6)), z6 = Array.from({ length: 60 }, (_, i) => sum(X.subarray(6 * i, 6 * i + 6)) / 6), none = new Array(60).fill(0);
  return { X, M, cool: cooling, Z: [...q, +cooling, ...(cooling ? none : z6), ...(cooling ? z6 : none)], read, curve: full, melting: cooling || !up ? null : t[up.k] };
}
function processTGA(x, y) {
  let o = [...x.keys()].filter(i => isFinite(x[i]) && isFinite(y[i])); for (let j = 1; j < o.length; j++) if (x[o[j]] - x[o[j - 1]] < -50) { o = o.slice(0, j); break; }
  o.sort((i, j) => x[i] - x[j] || i - j); x = Float64Array.from(o, i => x[i]); y = Float64Array.from(o, i => y[i]); const n = x.length;
  if (n < 50 || x[0] > 100 || x[n - 1] < 500) throw Error('The curve has to run from below 100 to above 500 °C.');
  const native = Math.max(median(steps(x)), 1e-3); let w = interp(TG, x, native < 4 ? gaussian(y, 2 / native) : y); w = w.map(v => v / w[0]);
  const G = TG.length, rate = w.map((_, i) => Math.max(0, -(i === 0 ? w[1] - w[0] : i === G - 1 ? w[i] - w[i - 1] : (w[i + 1] - w[i - 1]) / 2) / 4)), low = w.slice(); for (let i = 1; i < G; i++) low[i] = Math.min(low[i], low[i - 1]);
  const at = q => Math.min(...w) < q ? interp([-q], low.map(v => -v), TG)[0] : NaN, last = Math.min(x[n - 1], 600), end = interp([last], x, y)[0] / interp([TG[0]], x, y)[0], fast = TG[rate.indexOf(Math.max(...rate))], t95 = at(.95), t50 = at(.5), r = gaussian(rate, 3), top = Math.max(...r), m = sum(w) / G;
  // thermal.py: tga_shape, tga_inputs and lime_step
  const f1 = gaussian(rate, 1), mean = a => a.reduce((s, v) => s + v, 0) / a.length, at2 = (lo, hi) => f1.filter((_, i) => TG[i] >= lo && TG[i] <= hi), step = a => Array.from({ length: Math.floor(G / 5) }, (_, i) => mean(a.slice(5 * i, 5 * i + 5)));
  return { X: Float32Array.from([...w.map(v => v - m), ...r.map(v => v / top)]), shape: Float32Array.from([...w, ...gaussian(rate, 2).map(v => 6 * Math.sqrt(v))]), loss: 1 - w[G - 1], lime: Math.max(...at2(390, 490)) / Math.max(mean(at2(330, 370)), mean(at2(505, 535)), 1e-8), Z: [t95, t50, fast, end, ...step(w), ...step(rate).map(v => 100 * v)], curve: w, rate: r.map(v => v / top),
    read: [['5 % lost', t95, '°C'], ['50 % lost', t50, '°C'], ['Fastest loss', fast, '°C'], [`Left at ${Math.round(last)} °C`, 100 * end, '%']].filter(v => isFinite(v[1])).map(([name, value, unit]) => ({ name, value, unit })) };
}
/** Which grade the melting peak is consistent with: thermal.grade. */
function gradeOf(name, tm) {
  if (tm === null || tm === undefined) return '';
  return name === 'PE' ? tm < 126 ? 'LDPE or LLDPE' : tm > 129 ? 'HDPE' : '' : name === 'PA' ? tm >= 192 && tm <= 230 ? 'nylon 6' : tm >= 248 && tm <= 270 ? 'nylon 66' : '' : name === 'PET' ? tm >= 218 && tm <= 230 ? 'PBT' : tm >= 238 && tm <= 262 ? 'PET' : '' : '';
}
class Thermal {
  constructor(meta, buffer) {
    this.m = meta; const p = this.p = unpack(meta, buffer), [n, L] = p.X.shape; this.n = n; this.L = L; this.cuts = meta.channel === 'dsc' ? [0, L] : [0, L / 2, L];
    const F = Float32Array.from(p.X.data, (v, i) => v * p.scale.data[i / L | 0]), E = new Uint8Array(n * L).fill(1);
    if (p.M) { const w = p.M.shape[1]; for (let r = 0; r < n; r++) for (let i = 0; i < L; i++) E[r * L + i] = p.M.data[r * w + (i >> 3)] >> (7 - (i & 7)) & 1; }
    this.lib = { F, E };
  }
  prepare(x, y, o = {}) { if (this.m.channel === 'tga') return processTGA(x, y); const r = ramp(x, y); return { ...processDSC(r.x, r.y, o.exo), parts: r.parts }; }
  model(Z) {
    const { feature, threshold, right, share, tree } = this.p, K = share.shape[1], out = new Float64Array(K), q = Float32Array.from(Z, v => isNaN(v) ? -100 : v), T = tree.data.length - 1;
    for (let t = 0; t < T; t++) { const a = tree.data[t]; let i = 0; while (feature.data[a + i] >= 0) i = q[feature.data[a + i]] <= threshold.data[a + i] ? i + 1 : right.data[a + i]; for (let c = 0; c < K; c++) out[c] += share.data[right.data[a + i] * K + c] / 65535; }
    return Array.from(out, v => LN(Math.min(1, Math.max(v / T, 1e-3))));
  }
  /** channels.py's rule for TGA: the library search is by distance, untaught materials are a class of their own, and only hydrated cement with its calcium hydroxide step is named. */
  mass(q) {
    const { m, p, L } = this, cl = m.classes, F = this.lib.F, S = new Array(cl.length).fill(-Infinity), at = new Array(cl.length);
    for (let r = 0; r < this.n; r++) { let d = 0; for (let i = 0; i < L; i++) d += Math.abs(q.shape[i] - F[r * L + i]); d *= -200 / L; const k = p.taught.data[r]; if (d > S[k]) { S[k] = d; at[k] = r; } }
    const all = this.model(q.Z), other = sum(all.filter((_, i) => !m.model_classes[i]).map(Math.exp)), Pm = softmax(all.filter((_, i) => m.model_classes[i]), m.t_model), Ps = softmax(S, m.t_search), both = Pm.map((v, i) => (v + Ps[i]) / 2);
    const best = Pm.indexOf(Math.max(...Pm)), top = Math.max(...S), flat = q.loss <= m.least_loss, unlike = flat || other > .5, cement = /cement/.test(cl[best]), ok = cement && Pm[best] * (1 - other) > .5 && S.indexOf(top) === best && q.lime > m.lime && !unlike;
    const why = ok ? '' : flat ? `under ${100 * m.least_loss} % of the mass is lost below 540 °C, as with a ceramic, a glass, a metal or unhydrated cement` : unlike ? 'closer to materials that were not taught than to the taught ones' : !cement ? 'TGA alone gives a shortlist only' : q.lime <= m.lime ? 'looks most like cement, but without the calcium hydroxide step near 450 °C that would settle it' : 'looks most like cement, but not clearly enough';
    return { channel: m.channel, answer: ok ? cl[best] : null, why, best: cl[best], novel: unlike || top < m.novel, flat, other, top, model: Pm, search: Ps, onFile: [], read: q.read, ranked: argsort(both, true).map(i => ({ name: cl[i], p: both[i] * (1 - other), likeness: S[i], record: at[i] })) };
  }
  identify(q) {
    if (this.m.channel === 'tga') return this.mass(q);
    const { m, p } = this, cl = m.classes, A = features(q.X, q.M, this.L, this.cuts, false), { C, O } = correlate(A.F, A.E, this.lib, this.L), S = new Array(cl.length).fill(-1), at = new Array(cl.length);
    for (let r = 0; r < this.n; r++) { const c = O[r] < m.overlap - 1e-6 ? -1 : p.cool && p.cool.data[r] !== +q.cool ? m.overlap ? -1 : 0 : C[r], k = p.taught.data[r]; if (c > S[k] || at[k] === undefined) { S[k] = c; at[k] = r; } }
    const Pm = softmax(this.model(q.Z), m.t_model), Ps = softmax(S, m.t_search), both = Pm.map((v, i) => (v + Ps[i]) / 2), best = Pm.indexOf(Math.max(...Pm)), second = Ps.indexOf(Math.max(...Ps)), left = Pm.filter(v => 1 - v <= m.q).length, top = Math.max(...S), novel = top < m.novel, thin = m.never_named.includes(cl[best]), ok = left === 1 && !novel && !thin && best === second;
    const why = ok ? '' : novel ? 'nothing in the library is close enough' : thin ? `it looks most like ${cl[best]}, which too few laboratories measured for it to be named` : left !== 1 ? `${left || 'several'} materials stay possible` : `the trained model says ${cl[best]} and the library search says ${cl[second]}`;
    return { channel: m.channel, answer: ok ? cl[best] : null, why, best: cl[best], novel, top, model: Pm, search: Ps, onFile: [], read: q.read, melting: q.melting, ranked: argsort(both, true).map(i => ({ name: cl[i], p: both[i], likeness: S[i], record: at[i] })) };
  }
  curve(r) {
    const X = this.lib.F.subarray(r * this.L, (r + 1) * this.L), source = this.m.sources[this.p.source.data[r]];
    if (this.m.channel === 'tga') return { curve: Array.from(X.subarray(0, this.L / 2)), source };
    return { curve: Array.from(X), M: this.lib.E.subarray(r * this.L, (r + 1) * this.L), source };
  }
}

// ---------------------------------------------------------------- telling a file's technique, and the right columns of a DSC or TGA export
const TEMPERATURE = /temp|°\s*c|\bdeg|\bt[srp]?\b\s*[\/(\[]|\bt[srp]\b/i, SIGNAL = { dsc: /heat ?flow|\bdsc\b|m?w\s*[\/·]\s*m?g|\bm?w\b|µv|uv\/mg|\bhf\b/i, tga: /weight|\bmass\b|\btga?\b|\bwt\b/i };
/** Temperature and signal of a DSC or TGA export. Instruments write time, temperature and several signals: the header says which is which; without one the first two columns count. */
function readThermal(text, kind, name = '') {
  if (SINGLE.test(name) || /^PK\x03\x04|^%PDF|^\x89PNG|^\xd0\xcf/.test(text) || (text.slice(0, 4000).match(/[\x00-\x08\x0e-\x1f\ufffd]/g) || []).length > 20) throw Error('This is not a text file. Export the curve as .txt or .csv, with temperature and signal in columns.');
  const comma = /\d,\d+\s*[;\t]|^\s*[-+\d]\d*(,\d+)?[;\t ]\s*[-+]?\d+,\d+\s*$/m.test(text), lines = text.split(/\r\n|\r|\n/), rows = [], head = [];
  for (const l of lines) { const q = comma ? l.replace(/,/g, '.') : l, v = q.match(NUMBER); if (v && v.length >= 2 && !/[A-DF-Za-df-z°%]/.test(q)) rows.push(v.map(Number)); else if (!rows.length && l.trim()) head.push(l); }
  const wide = median(rows.slice(0, 200).map(r => r.length)); let a = 0, b = 1, kelvin = false;
  const cells = l => { const c = [/\t/, /;/, /,/, /\s{2,}/].map(d => l.trim().split(d).map(v => v.trim())).find(c => c.length === wide); return c || (l.trim().split(/\s+/).length === wide ? l.trim().split(/\s+/) : null); };
  const named = head.map(cells).filter(Boolean).slice(-3), c = Array.from({ length: wide }, (_, i) => named.map(v => v[i]).join(' ')), t = c.findIndex(v => TEMPERATURE.test(v) && !/time|flow|weight|mass/i.test(v));       // names and units can stand in two lines
  if (t >= 0) { const s = c.findIndex((v, i) => i !== t && SIGNAL[kind].test(v) && !/deriv|dtg|\/\s*(°c|min|k)\b|integr/i.test(v)); a = t; kelvin = /[\[(\/]\s*K\s*[\])]?\s*$|\sK$/.test(c[t]); b = s >= 0 ? s : t === 0 ? 1 : 0; }
  const x = [], y = []; for (const r of rows) if (r.length > Math.max(a, b)) { x.push(r[a] - (kelvin ? 273.15 : 0)); y.push(r[b]); }
  if (x.length < 30) throw Error(`Only ${x.length} rows with a temperature and a signal were found, and at least 30 are needed.`);
  return { x, y, header: head.join('\n') };
}
/** How much one step differs from the next: peaks stand at random places, an instrument's axis does not. */
const rough = d => { const g = d.filter(v => v > 0), r = []; for (let i = 1; i < g.length; i++) r.push(Math.abs(LN(g[i] / g[i - 1]))); return r.length ? median(r) : 0; };
/** The technique of a file that was dropped without saying: what the header and the name state, then the shape of the numbers. */
function sniff(text, name) {
  if (SINGLE.test(name) || /^\s*##TITLE=/i.test(text)) return null;
  if (/BEGIN IONS|^\s*num ?peaks\s*[:=]|^PK\$PEAK/im.test(text)) return 'mass';
  let t; try { t = readText(text, name); } catch (e) { try { if (/^[\s\d.,;eE+-]*$/.test(text.replace(/^.*[A-Za-z].*$/gm, '')) && readPeaks(text, name).x.length >= 3) return 'mass'; } catch { /* not a list of peaks either */ } return null; }
  const top = text.slice(0, 6000).split(/\r\n|\r|\n/).filter(l => /[A-Za-z]{2}|°/.test(l)).join(' '), s = ' ' + top + ' ' + name.replace(/[_.-]/g, ' ') + ' ', n = t.x.length;
  if (/\bm\/z\b|\bms ?ms\b|\bms2\b|mass spec/i.test(s)) return 'mass';
  if (/\braman\b|cm-1|cm\^-1|cm⁻¹|wavenumber|2 ?theta|2θ/i.test(s)) return null;
  const dsc = /heat ?flow|\bdsc\b|m?W\s*\/\s*m?g/i.test(s), tga = /\btga?\b|\bweight\b|\bmass\b.{0,12}%/i.test(s); if (dsc || tga) return dsc ? 'dsc' : 'tga';
  const g = steps(Float64Array.from(t.x)), lo = Math.min(...[t.x[0], t.x[n - 1]]), hi = Math.max(t.x[0], t.x[n - 1]), d = g.map(Math.abs);
  if (n < 2000 && g.every(v => v >= 0) && rough(d) > .35 && hi < 3000) return 'mass';
  const down = steps(Float64Array.from(t.y)), fall = down.filter(v => v <= 1e-3 * Math.abs(t.y[0])).length / down.length;
  if (lo < 110 && hi > 450 && hi < 1300 && g[0] > 0 && fall > .97 && t.y[n - 1] < .99 * t.y[0]) return 'tga';
  return (lo < -5 && hi < 500) || (lo < 80 && hi > 180 && hi <= 420) ? 'dsc' : null;
}

// ---------------------------------------------------------------- mass spectra: molecules.py
/** The peak list of a mass spectrum: two columns, or the first spectrum of an MGF, MSP or MassBank file, with the precursor and polarity the file states. */
function readPeaks(text, name = '') {
  if (/^PK\x03\x04|^%PDF|^\x89PNG|^\xd0\xcf/.test(text) || (text.slice(0, 4000).match(/[\x00-\x08\x0e-\x1f\ufffd]/g) || []).length > 20 || /<(mzML|mzXML|indexedmzML)/i.test(text.slice(0, 2000))) throw Error('Export the one spectrum as a list of m/z and intensity, or as MGF or MSP.');
  const mgf = /BEGIN IONS/i.test(text); let t = mgf ? text.split(/BEGIN IONS/i)[1].split(/END IONS/i)[0] : text;
  const msp = /^\s*num ?peaks\s*[:=]/im.test(t), bank = /^PK\$PEAK/m.test(t), many = mgf ? text.split(/BEGIN IONS/i).length - 1 : msp ? t.match(/^\s*num ?peaks\s*[:=]/gim).length : 1;
  const find = r => (t.match(r) || [])[1], head = msp && !mgf ? t.split(/^\s*num ?peaks\s*[:=].*$/im)[0] : t;
  const precursor = +(head.match(/^\s*(?:PEPMASS|PRECURSOR_?MZ|PRECURSORMZ|MS\$FOCUSED_ION:\s*PRECURSOR_M\/Z|PARENT_?MASS|PRECURSOR M\/Z)\s*[:=]?\s*([\d.]+)/im) || [])[1] || null;
  const mode = head.match(/^\s*(?:ION_?MODE|IONMODE|POLARITY|CHARGE|AC\$MASS_SPECTROMETRY:\s*ION_MODE)\s*[:=]?\s*(\S+)/im)?.[1] || '', negative = /^n|-$|^-/i.test(mode) ? true : /^p|\+|^\d/i.test(mode) ? false : null;
  if (bank) t = t.split(/^PK\$PEAK.*$/m)[1].split('//')[0]; else if (msp) { t = t.split(/^\s*num ?peaks\s*[:=].*$/im)[1]; t = t.split(/\n\s*\n/)[0]; }
  const comma = !msp && !mgf && !bank && /\d,\d+\s*[;\t]/.test(t), x = [], y = [];
  for (let l of t.split(/\r\n|\r|\n/)) { if (comma) l = l.replace(/,/g, '.'); for (const c of msp ? l.replace(/"[^"]*"/g, '').split(';') : [l]) { const v = c.match(NUMBER); if (!v || v.length < 2 || /[A-DF-Za-df-z]{2}|=/.test(c)) continue; if (+v[0] > 0 && +v[1] > 0) { x.push(+v[0]); y.push(+v[1]); } } }
  if (x.length < 2) throw Error('No peak list was found. The m/z goes in the first column and the intensity in the second.');
  if (x.length > 20000) throw Error('This looks like a profile spectrum. Export it as centroids: one m/z and one intensity per peak.');
  return { x, y, precursor, negative, many, rough: x.every(v => Math.abs(v * 10 - Math.round(v * 10)) < 1e-6), ei: /electron|^\s*(?:MS_LEVEL|IONIZATION).*\bEI\b|\bEI-|GC-MS/im.test(head + name) };
}
function cleanPeaks(x, y, keep) {
  let top = 0; for (const v of y) top = Math.max(top, v); let o = [...x.keys()].filter(i => y[i] >= .002 * top);
  if (o.length > keep) { const least = Float64Array.from(y).sort()[y.length - keep]; o = o.filter(i => y[i] >= least); }
  o.sort((a, b) => x[a] - x[b] || a - b); const t = sum(o.map(i => y[i])); return { x: Float64Array.from(o, i => x[i]), y: Float64Array.from(o, i => y[i] / t) };
}
const H = v => v > 0 ? -v * LN(v) : 0;
/** cosine, weighted cosine, entropy similarity, share of the sample explained, share of the reference explained, peaks matched */
function alike(qx, qy, X, Y, s, e, rough, a, b) {
  let ent = 0, wq = 0, wl = 0, en = 0, dot = 0, wd = 0, eq = 0, el = 0, n = 0, both = 0, i = 0, j = s; const N = qx.length;
  for (let k = 0; k < N; k++) { ent += H(qy[k]); wq += qx[k] ** (2 * a) * qy[k] ** (2 * b); } for (let k = s; k < e; k++) { en += H(Y[k]); wl += X[k] ** (2 * a) * Y[k] ** (2 * b); }
  while (i < N && j < e) {
    const tol = rough ? .4 : Math.max(.01, 2e-5 * qx[i]), d = X[j] - qx[i];
    if (d < -tol) j++; else if (d > tol) i++;
    else { if (j + 1 < e && Math.abs(X[j + 1] - qx[i]) < Math.abs(d)) { j++; continue; } dot += Math.sqrt(qy[i] * Y[j]); wd += (qx[i] * X[j]) ** a * (qy[i] * Y[j]) ** b; eq += qy[i]; el += Y[j]; n++; both += H((qy[i] + Y[j]) / 2) - H(qy[i] / 2) - H(Y[j] / 2); i++; j++; }
  }
  const mix = .5 * (ent + en) + LN(2) + both; return [dot, wd / Math.sqrt(wq * wl) || 0, 1 - (2 * mix - ent - en) / LN(4), eq, el, n];
}
class Shard {
  constructor(buffer, peaks = true) {
    const n = Number(new DataView(buffer).getBigUint64(0, true)), m = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 8, n))), T = { uint32: Uint32Array, float64: Float64Array, uint16: Uint16Array, uint8: Uint8Array }, p = {}; this.molecules = m.molecules;
    for (const [k, v] of Object.entries(m.arrays)) p[k] = new T[v.type](buffer, 8 + n + v.at, v.shape[0]);
    this.p = p; this.n = p.n.length; this.start = new Uint32Array(this.n + 1); for (let i = 0; i < this.n; i++) this.start[i + 1] = this.start[i] + p.n[i];
    this.X = Float64Array.from(p.peaks, v => (v >>> 10) / 1000); this.Y = Float64Array.from(p.peaks, v => ((v & 1023) / 1023) ** 2);
    for (let i = 0; i < this.n; i++) { let t = 0; for (let j = this.start[i]; j < this.start[i + 1]; j++) t += this.Y[j]; for (let j = this.start[i]; j < this.start[i + 1]; j++) this.Y[j] /= t; }
  }
  peaks(i) { return { x: this.X.subarray(this.start[i], this.start[i + 1]), y: this.Y.subarray(this.start[i], this.start[i + 1]) }; }
}
/** The library is in files of neighbouring precursor masses. load(name) brings one: only those that can match are asked for. */
class Mass {
  constructor(meta, load) { this.m = meta; this.load = load; this.kept = {}; }
  file(name) { return this.kept[name] ||= Promise.resolve(this.load(name)).then(b => new Shard(b)).catch(e => { delete this.kept[name]; throw e; }); }
  need(q) { return q.ei ? [this.m.ei] : this.m.files.filter(f => f.negative === !!q.negative && f.hi >= q.precursor - .5 && f.lo <= q.precursor + .5); }
  prepare(x, y) { return cleanPeaks(x, y, this.m.peaks); }
  async identify(p, q) {
    if (!q.ei && !(q.precursor > 0)) return { channel: 'mass', answer: null, why: 'enter the precursor m/z', ranked: [], missing: true };
    const S = await Promise.all(this.need(q).map(f => this.file(f.file)));
    return q.ei ? this.electron(p, S[0]) : this.tandem(p, q, S);
  }
  electron(p, S) {
    const best = new Map(); for (let i = 0; i < S.n; i++) { const s = alike(p.x, p.y, S.X, S.Y, S.start[i], S.start[i + 1], true, 1.3, .53)[1], k = S.p.molecule[i]; if (!best.has(k) || s > best.get(k).s) best.set(k, { s, i }); }
    return { channel: 'mass', ei: true, answer: null, why: 'GC-MS gives a shortlist only', ranked: [...best].sort((a, b) => b[1].s - a[1].s).slice(0, 20).map(([k, b]) => ({ name: S.molecules[k][0], formula: S.molecules[k][1], score: b.s, S, row: b.i, credit: this.m.ei.credits[S.p.credit[b.i]] })) };
  }
  tandem(p, q, S) {
    const P = q.precursor, by = new Map(), mine = [...p.x.keys()].filter(i => p.x[i] <= P - 1.5), share = sum(mine.map(i => p.y[i])), bx = mine.map(i => p.x[i]), yb = mine.map(i => p.y[i] / share), none = [0, 0, 0, 0, 0, 0];
    for (const s of S) for (let i = 0; i < s.n; i++) {
      const low = s.p.flag[i] & 1, off = Math.abs(s.p.precursor[i] - P); if (!(off <= (q.rough || low ? .5 : Math.max(.01, 1e-5 * P)))) continue;
      const a = s.start[i], e = s.start[i + 1], rough = !!(q.rough || low), f = alike(p.x, p.y, s.X, s.Y, a, e, rough, .5, .5); let end = a, t = 0; while (end < e && s.X[end] <= s.p.precursor[i] - 1.5) t += s.Y[end++];
      const g = bx.length && end > a ? alike(bx, yb, s.X.subarray(a, end), s.Y.subarray(a, end).map(v => v / t), 0, end - a, rough, .5, .5) : bx.length ? alike(bx, yb, s.X, s.Y, a, a, rough, .5, .5) : none, m = s.molecules[s.p.molecule[i]], r = { s, i, m, f, g, off, each: f[0] + f[2] + g[0] + g[2] };
      by.has(m[3]) ? by.get(m[3]).push(r) : by.set(m[3], [r]);
    }
    const all = [...by.keys()].sort().map(k => { const r = by.get(k), b = [r => r.f[0], r => r.f[2], r => r.g[0], r => r.g[2], r => r.g[5]].map(v => r.reduce((a, c) => Math.max(a, v(c)), -1)); return { r, b, total: b[0] + b[1] + b[2] + b[3] }; });
    if (!all.length) return { channel: 'mass', answer: null, why: 'no molecule on file has this precursor mass', ranked: [], none: true };
    const o = argsort(all.map(a => a.total), true).slice(0, 20).map(i => all[i]), most = Math.max(...all.map(a => a.total)), col = [0, 1, 2, 3, 4].map(h => all.map(a => a.b[h]).sort((a, b) => b - a)); o.forEach(c => { c.r.sort((a, b) => b.each - a.each); });
    const each = o.map(c => c.r[0].each), rank = argsort(each, true), labs = o.map(c => c.r[0].m[4]), first = rank[0], second = rank.length > 1 ? rank[1] : first, entropy = sum(p.y.map(H)), C = this.m.rerank.columns;
    const ranked = o.map((c, j) => {
      const { f, g, off, m, s, i } = c.r[0], three = c.r.slice(0, 3), rest = each.filter((_, k) => k !== j), v = [f[0], f[1], f[2], f[3], f[4], f[5], off, g[0], g[2], g[3], g[4], g[5]];
      c.b.forEach((b, h) => v.push(b, b >= col[h][0] ? b - (all.length > 1 ? col[h][1] : 0) : b - col[h][0]));
      v.push(sum(three.map(r => r.each)) / three.length, c.r.length, j, each[j], each[j] - (rest.length ? Math.max(...rest) : 0), all.length, all.filter(a => a.total > most - .3).length, p.x.length, bx.length, share, entropy, P, +!!q.rough, labs[j], j === first ? labs[second] : labs[first], m[5], m[6], m[7]);
      return { name: m[0], formula: m[1], score: this.belief(v), S: s, row: i, credit: this.m.credits[s.p.credit[i]], features: v };
    }).sort((a, b) => b.score - a.score);
    const ok = ranked[0].score >= this.m.limit; return { channel: 'mass', answer: ok ? ranked[0].name : null, why: ok ? '' : 'no molecule is certain enough to be named', ranked, compared: all.length, columns: C };
  }
  belief(v) { let t = 0; for (const { s, v: leaf } of this.m.rerank.trees) { let i = s.length ? 0 : -1; while (i >= 0) i = v[s[i][0]] <= s[i][1] ? s[i][2] : s[i][3]; t += leaf[-1 - i]; } return 1 / (1 + Math.exp(-t)); }
}

// ---------------------------------------------------------------- composition: ident/grade.py
const SYMBOLS = 'H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U D'.split(' ');
const WEIGHT = [1.008, 4.0026, 6.94, 9.0122, 10.81, 12.011, 14.007, 15.999, 18.998, 20.18, 22.99, 24.305, 26.982, 28.085, 30.974, 32.06, 35.45, 39.95, 39.098, 40.078, 44.956, 47.867, 50.942, 51.996, 54.938, 55.845, 58.933, 58.693, 63.546, 65.38, 69.723, 72.63, 74.922, 78.971, 79.904, 83.798, 85.468, 87.62, 88.906, 91.224, 92.906, 95.95, 98, 101.07, 102.91, 106.42, 107.87, 112.41, 114.82, 118.71, 121.76, 127.6, 126.9, 131.29, 132.91, 137.33, 138.91, 140.12, 140.91, 144.24, 145, 150.36, 151.96, 157.25, 158.93, 162.5, 164.93, 167.26, 168.93, 173.05, 174.97, 178.49, 180.95, 183.84, 186.21, 190.23, 192.22, 195.08, 196.97, 200.59, 204.38, 207.2, 208.98, 209, 210, 222, 223, 226, 227, 232.04, 231.04, 238.03, 2.014];
/** "Fe 70, Cr 18.5, Ni", "Fe2O3" or a pasted table of symbol and amount. {amounts: {Fe: 70, Ni: null}, unknown: ['Xx']}; null means present, amount not given; "<0.01" counts as 0. */
function readComposition(text) {
  const amounts = {}, unknown = [], wrong = [], put = (e, v, w) => { if (amounts[e] != null && v !== null) wrong.push(`${e} is given twice`); else if (v > 1e4) wrong.push(`${w.trim().slice(0, 20)} is not an amount`); else if (v !== null || !(e in amounts)) amounts[e] = v; };
  const symbol = w => { const e = w[0].toUpperCase() + w.slice(1).toLowerCase(); return SYMBOLS.includes(e) ? e : null; }, n = '(\\d+(?:\\.\\d+)?(?:e[-+]?\\d+)?)', unit = '(?:\\s*(?:wt|at|mass|weight|atomic)?\\.?\\s*%|\\s*ppm\\b)?';
  let t = String(text).replace(/[−–—]/g, '-').replace(/[~≈]/g, ' ').replace(/<\s*(?:LLD|LOD|LOQ)|\bn\.?d\.?(?![a-z])/gi, '<0').replace(/(\d),(?=\d)/g, '$1.').replace(/(^|[^\d.])\.(?=\d)/g, (_, c) => c + '0.').replace(/\s*(?:±|\+\/?-)\s*\d+(?:\.\d+)?/g, ''), rest = null;
  t = t.replace(/\b([a-z]{1,2})\s*[:=-]?\s*\(?(?:balance|bal|remainder|rest|rem)\b\.?\)?/gi, (m, w) => (rest = symbol(w)) ? ' ' : m).replace(/\b(?:balance|bal|remainder|rest|rem)\b\.?\s*[:=]?\s*([a-z]{1,2})\b/gi, (m, w) => (rest = symbol(w)) ? ' ' : m);
  // amounts in front: 18Cr-8Ni, 18 % Cr, Ti-6Al-4V (the first element is the rest)
  const lead = t.match(/^\s*([a-z]{1,2})[\s-]+(?=\d+(?:\.\d+)?[a-z])/i), body = (lead ? t.slice(lead[0].length) : t).trim(), one = `\\d+(?:\\.\\d+)?${unit}\\s*[a-z]{1,2}`;
  if (new RegExp(`^${one}(?:[\\s,;/+-]+${one})*[\\s,;.]*$`, 'i').test(body)) {
    const q = [...body.matchAll(new RegExp(`(\\d+(?:\\.\\d+)?)(${unit})\\s*([a-z]{1,2})`, 'gi'))].map(m => [symbol(m[3]), m[1] * (/ppm/i.test(m[2]) ? 1e-4 : 1), m[0]]);
    if (q.every(v => v[0]) && (!lead || symbol(lead[1]))) { q.forEach(v => put(...v)); if (lead) rest = symbol(lead[1]); t = ''; }
  }
  t = t.replace(new RegExp(`\\b([a-z]{1,2})\\s*[:=]?\\s*(?:-\\s*\\d[\\d.]*(?![\\d.]*[a-z])|\\d[\\d.]*\\s*(?:-|to)\\s*\\d[\\d.]*(?![\\d.]*[a-z])|\\d+\\.\\d+\\.[\\d.]*)`, 'gi'), (m, w) => { if (!symbol(w)) return m; wrong.push(`${m.trim()} is not one amount`); return ' '; });
  for (const [m, w, less, v, ppm] of t.matchAll(new RegExp(`([A-Za-z][A-Za-z\\d.()]*)(?:\\s*[:=]?\\s*(<?)\\s*${n}(\\s*ppm\\b)?)?`, 'g'))) {
    if (/^(wt|at|weight|atomic|mass|lld|ppm)\.?$/i.test(w)) continue;
    const one = symbol(w), many = /^(?:\(?[A-Z][a-z]?[\d.]*\)?[\d.]*)+$/.test(w) ? [...w.matchAll(/([A-Z][a-z]?)(\d+(?:\.\d+)?)?/g)] : [], stuck = w.match(/^([A-Za-z]{1,2})(\d+(?:\.\d+)?)(ppm)?$/), part = ppm => ppm ? 1e-4 : 1;
    if (one && !(w === 'CO' && v === undefined)) put(one, v === undefined ? null : less ? 0 : v * part(ppm), m);
    else if (stuck && symbol(stuck[1])) put(symbol(stuck[1]), stuck[2] * part(stuck[3]), m);
    else if (many.length && many.every(q => SYMBOLS.includes(q[1]))) { const total = sum(many.map(q => +q[2] || 0)), all = many.length > 1 && many.every(q => q[2]) && total >= 95 && total <= 105; many.forEach(q => put(q[1], all ? +q[2] : null, m)); }      // Fe70Ni30 is amounts, Fe2O3 is not
    else unknown.push(w);
  }
  if (rest) put(rest, +Math.max(100 - sum(Object.values(amounts).map(v => v || 0)), 0).toFixed(4), rest);
  return { amounts, unknown, wrong };
}
const BASE = new Set(['Fe', 'Al', 'Cu', 'Ni', 'Ti', 'Mg', 'Zn', 'Co', 'Sn', 'Pb', 'Zr']);
/** assay.py's fault(): why these numbers can't be a composition in weight %, or ''. */
function fault(c) {
  const v = Object.entries(c).filter(q => q[1] !== null), total = sum(v.map(q => q[1])), top = v.reduce((a, b) => b[1] > a[1] ? b : a, ['', 0]);
  return total > 105 ? `The amounts add up to ${total.toFixed(0)} %.` : total >= .95 && total <= 1.05 && top[1] > .5 && BASE.has(top[0]) ? 'The amounts add up to 1, so they are fractions. Multiply them by 100.' : '';
}
/** Atomic to weight %. The total stays what it was. */
function byWeight(a) {
  const k = Object.keys(a).filter(e => a[e] !== null), total = sum(k.map(e => a[e])), w = k.map(e => a[e] * WEIGHT[SYMBOLS.indexOf(e)]), n = sum(w), o = { ...a }; k.forEach((e, i) => { o[e] = n ? w[i] / n * total : 0; }); return o;
}
/** What the other techniques may use. need: surely there, so a phase or molecule must hold it (no amount given, or at least 5 %). only: everything there, when the list is complete; what the instrument can't see (unseen) stays possible. */
function known(amounts, complete, unseen = []) {
  const there = Object.keys(amounts).filter(e => amounts[e] !== 0 && e !== 'H' && e !== 'D'), need = new Set(there.filter(e => amounts[e] === null || amounts[e] >= 5));
  return there.length ? { need, only: complete ? new Set([...there, ...unseen]) : null } : null;
}
/** Can a substance of this formula be in the sample? Hydrogen is never asked for, and carbon and oxygen are never ruled out where `free` says so: many methods don't see them. */
function agrees(formula, c, free = '') { if (!c || !formula) return true; const f = elementsOf(formula); return [...c.need].every(e => f.has(e)) && (!c.only || [...f].every(e => e === 'H' || e === 'D' || free.includes(e) || c.only.has(e))); }
/** The normal distribution, from the erfc of Numerical Recipes: good to 1e-7. */
function phi(x) { const z = Math.abs(x) / Math.SQRT2, t = 1 / (1 + z / 2), e = t * Math.exp(-z * z - 1.26551223 + t * (1.00002368 + t * (.37409196 + t * (.09678418 + t * (-.18628806 + t * (.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-.82215223 + t * .17087277))))))))); return x >= 0 ? 1 - e / 2 : e / 2; }
const TESTS = { C: 'by spark emission or a combustion analyser', S: 'by spark emission or a combustion analyser', N: 'by inert gas fusion or spark emission', O: 'by inert gas fusion', H: 'by inert gas fusion' };
class Alloys {
  constructor(m) { this.m = m; this.minor = new Set(m.minor); this.every = new Set(m.grades.flatMap(g => Object.keys(g.limits))); this.light = new Set(m.light); m.grades.forEach(g => { g.ids = new Set(g.ids); }); }
  /** The limits of one grade for element e, with the allowance for what its sheet doesn't list. */
  limit(g, e) { return g.limits[e] || [0, this.m.residual[g.family]?.[e] ?? (this.minor.has(e) ? .05 : .15)]; }
  /** assay.py's tolerance(): wt % an instrument may be off at value v. A value for an element this instrument can't see, such as carbon typed beside an XRF table, came from a better method, unless the instrument's own file lists it. */
  tolerance(instrument, listed = []) { const [r, f, cap, rl, fl] = this.m.errors[instrument], blind = new Set(instrument === 'unknown' || instrument === 'spark emission' ? [] : this.m.blind[instrument].filter(e => !listed.includes(e))), other = blind.size ? this.tolerance('spark emission') : null; return (e, v) => blind.has(e) ? other(e, v) : this.light.has(e) ? Math.min(rl * v, rl > .3 ? Math.max(cap, 2) : cap) + fl : Math.min(r * v, cap) + f; }
  /** Every element that counts, with how far it lies outside the limits in units of the error. */
  *off(c, g, tol, hidden) {
    for (const e of new Set([...Object.keys(c), ...Object.keys(g.limits)])) {
      if (e === g.balance || (c[e] === undefined && hidden.has(e))) continue;
      const v = c[e] || 0, [lo, hi] = this.limit(g, e); yield [e, v, lo, hi, Math.max(lo - v, v - hi, 0) / tol(e, Math.max(v, lo))];
    }
  }
  misfit(c, g, tol, hidden) { let s = 0; for (const q of this.off(c, g, tol, hidden)) s += q[4] ** 2; return Math.sqrt(s); }
  /** grade.py's rank(). given: {Fe: 70, Ni: null}; null is there, amount unknown. complete: what isn't given is absent, unless the instrument can't see it; otherwise it is unknown. listed: the elements whose values the instrument's own file gave; null without a file. Carbon, oxygen and the like in an EDS table are mostly surface dirt: taken as not measured, and the rest scaled up. */
  rank(given, instrument = 'unknown', complete = true, listed = null) {
    const light = new Set(instrument === 'EDS' ? this.m.blind['laboratory XRF'].filter(e => e in given && (!listed || listed.includes(e))) : []), sure = Object.entries(given).filter(q => q[1] !== null), metal = sum(sure.filter(q => !light.has(q[0])).map(q => q[1])), dirt = metal > 0 ? [...light].sort() : [], up = dirt.length ? sum(sure.map(q => q[1])) / metal : 1;
    if (dirt.length) given = Object.fromEntries(Object.entries(given).filter(q => !light.has(q[0])).map(([e, v]) => [e, v === null ? null : v * up]));
    const c = Object.fromEntries(Object.entries(given).filter(([, v]) => v !== null)), left = 100 - sum(Object.values(c)), missing = left > 5 && Math.max(...Object.values(c)) > 50 ? left : 0, some = Object.keys(given).filter(e => given[e] === null && !this.minor.has(e)), blind = new Set(this.m.blind[instrument]);
    const tol = this.tolerance(instrument, listed || []), see = e => e in c || (complete && !blind.has(e) && given[e] !== null), hidden = new Set([...this.every].filter(e => !see(e)));
    const all = this.m.grades.filter(g => some.every(e => e === g.balance || this.limit(g, e)[1] > .15)).map(g => ({ g, m: this.misfit(c, g, tol, hidden) })), fit = all.filter(q => q.m <= 1).map(q => q.g);
    const meet = (a, b) => [...a].some(n => b.has(n));
    if (!fit.length) {
      const out = [];
      for (const { g } of all.filter(q => q.m < 3).sort((a, b) => a.m - b.m)) {
        const home = out.find(q => meet(q.ids, g.ids)); if (home) { home.also.push(g.name); continue; }
        out.push({ name: g.name, also: [], grade: g, ids: g.ids, off: [...this.off(c, g, tol, hidden)].filter(q => q[4] > .5).sort((a, b) => b[4] - a[4]).map(([e, v, lo, hi]) => ({ e, v, lo, hi, listed: e in g.limits })) });
      }
      return { answer: out.length ? 'close to' : 'none', grades: out.slice(0, 3), next: null, total: 0, missing, dirt, used: given };
    }
    const use = new Set([...Object.keys(c), ...fit.flatMap(g => Object.keys(g.limits))].filter(see));
    const L = fit.map(g => {
      let s = g.common ? LN(10) : g.inactive ? -LN(10) : 0;
      for (const e of use) if (e !== g.balance) { const v = c[e] || 0, [lo, hi] = this.limit(g, e), d = tol(e, v) / 2; s += LN(Math.max((phi((hi - v) / d) - phi((lo - v) / d)) / Math.max(hi - lo, .01), 1e-9)); }
      return s;
    }), most = Math.max(...L), w = L.map(s => Math.exp(s - most)), z = sum(w), groups = [];
    for (const i of argsort(w, true)) {
      const g = fit[i], home = groups.find(q => meet(q.ids, g.ids));
      if (home) { home.also.push(g.name); home.ids = new Set([...home.ids, ...g.ids]); home.share += w[i] / z; } else groups.push({ name: g.name, also: [], grade: g, share: w[i] / z, ids: g.ids });
    }
    groups.sort((a, b) => b.share - a.share);
    const iron = (c.Fe > 50 && c.C > 2.5 && (c.Cr || 0) < 10) || fit.some(g => g.family.endsWith(' iron'));
    return { answer: 'fits', grades: groups, next: this.next(groups, c, tol, see), total: groups.length, iron, missing, dirt, used: given };
  }
  /** The element whose better measurement would tell the listed grades apart most often. */
  next(groups, c, tol, see) {
    const q = groups.slice(0, 12), fine = this.tolerance('spark emission'); let best = null, gain = .1; if (q.length < 2) return null;
    for (const e of [...new Set(q.flatMap(a => Object.keys(a.grade.limits)))].sort()) {
      if (see(e) && tol(e, c[e] || 0) <= 1.5 * fine(e, c[e] || 0)) continue;
      let n = 0, total = 0;
      for (let i = 0; i < q.length; i++) for (let j = 0; j < i; j++) {
        const x = q[i].grade, y = q[j].grade, w = q[i].share * q[j].share; total += w; if (e === x.balance || e === y.balance || (!(e in x.limits) && !(e in y.limits))) continue;
        let [a, b] = this.limit(x, e), [r, s] = this.limit(y, e); const d = fine(e, Math.max(a, r));
        if (see(e)) { const v = c[e] || 0, k = tol(e, v); a = Math.max(a, v - k); r = Math.max(r, v - k); b = Math.max(Math.min(b, v + k), a); s = Math.max(Math.min(s, v + k), r); }
        n += w * Math.max(1 - Math.max(Math.min(b, s) - Math.max(a, r) + d, 0) / Math.max(b - a + d, s - r + d, 1e-6), 0);
      }
      n /= Math.max(total, 1e-12); if (n >= gain && (!best || n > gain)) { best = e; gain = n; }
    }
    return { element: best, how: best && (TESTS[best] || 'by spark emission or ICP'), two: best ? q.filter(a => best in a.grade.limits).slice(0, 3).map(a => ({ name: a.name, limits: this.limit(a.grade, best) })) : [] };
  }
}

// ---------------------------------------------------------------- result tables of instruments: ident/assay.py
const ELEMENT = /^\s*([A-Z][a-z]?)(?:\s*(?:K|L|M)(?:[aα]1?)?)?\s*[([]?\s*(wt\.?\s*%|%|ppm|mass\s*%)?\s*[)\]]?\s*(err(?:or)?|\+\/-|±|sd|std|[123]\s*(?:σ|sigma))?\s*\.?$/i;
function heading(cell) { const m = String(cell).match(ELEMENT); return m && ASSAYED.has(m[1]) ? { e: m[1], ppm: (m[2] || '').toLowerCase() === 'ppm', error: !!m[3] } : null; }
const ASSAYED = new Set(SYMBOLS.filter(e => !['He', 'Ne', 'Ar', 'Kr', 'Xe', 'Rn', 'Tc', 'Pm', 'Po', 'At', 'Fr', 'Ra', 'Ac', 'Pa', 'D', 'I', 'Eu', 'Tb', 'Dy', 'Ho', 'Er', 'Tm', 'Yb', 'Lu'].includes(e)));
function heads(row) { const h = new Map(); row.forEach((c, i) => { const q = heading(c); if (q) h.set(i, q); }); const n = new Set([...h.values()].filter(q => !q.error).map(q => q.e)).size; return n >= 3 || (n === 2 && row.filter(c => String(c).trim()).length - h.size <= 1) ? h : null; }
/** A cell as a number; 0 when the instrument looked and found nothing; null when it says nothing. */
function reading(c) {
  let s = String(c).replace(/ /g, '').trim(); if (/^(<|n\.?d\.?$|lod$|bdl$)/i.test(s)) return 0; if (/^[-+]?\d+,\d+(e[-+]?\d+)?(%|(±|\+\/-).*)?$/i.test(s)) s = s.replace(',', '.'); s = s.replace(/(\d)(%|(±|\+\/-).*)$/, '$1');
  return /^[-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?$/i.test(s) && Math.abs(+s) < 1e7 ? +s : null;
}
function cells(text, d) {
  const rows = [[]]; let c = '', quoted = false;
  for (let i = 0; i < text.length; i++) { const k = text[i]; if (quoted) { if (k !== '"') c += k; else if (text[i + 1] === '"') { c += k; i++; } else quoted = false; } else if (k === '"' && !c) quoted = true; else if (k === d) { rows[rows.length - 1].push(c); c = ''; } else if (k === '\n') { rows[rows.length - 1].push(c); c = ''; rows.push([]); } else c += k; }
  rows[rows.length - 1].push(c); return rows.map(r => r.length === 1 && !r[0] ? [] : r);
}
function delimited(text) {
  const t = text.replace(/\0/g, '').replace(/\r\n?/g, '\n'), size = r => [r.filter(q => q.length > 2).length, r.filter(q => q.length > 1).length], named = r => r.filter(heads).length, lines = t.split('\n').map(l => l.trim()); let best = null;
  for (const d of '\t;,') { const r = cells(t, d), [a, b] = size(r), [p, q] = best ? size(best) : [-1, 0]; if (a > p || (a === p && b > q)) best = r; }
  const loose = lines.map(l => l.split(/\s+/)); return [named(loose) > named(best) ? loose : best, lines.map(l => l.split(/\s{2,}/))];      // the second way keeps headings such as "Weight %" whole
}
/** The sheets of an .xlsx file, as rows of text. Only stored values are read: no formulas, links or macros. */
async function sheets(bytes) {
  const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength), files = new Map(); let at = bytes.length - 22, size = 0;
  while (at >= 0 && v.getUint32(at, true) !== 0x06054b50) at--; if (at < 0) throw Error('The workbook is damaged.');
  for (let n = v.getUint16(at + 10, true), p = v.getUint32(at + 16, true); n--;) {
    if (v.getUint32(p, true) !== 0x02014b50) throw Error('The workbook is damaged.');
    const l = v.getUint16(p + 28, true), q = { way: v.getUint16(p + 10, true), packed: v.getUint32(p + 20, true), at: v.getUint32(p + 42, true) }; size += v.getUint32(p + 24, true);
    files.set(new TextDecoder().decode(bytes.subarray(p + 46, p + 46 + l)), q); p += 46 + l + v.getUint16(p + 30, true) + v.getUint16(p + 32, true);
  }
  if (size > 1e8) throw Error('The workbook is too large.');
  const open = async name => {
    const q = files.get(name), from = q.at + 30 + v.getUint16(q.at + 26, true) + v.getUint16(q.at + 28, true), b = bytes.subarray(from, from + q.packed); if (!q.way) return new TextDecoder().decode(b); if (q.way !== 8) throw Error('The workbook is packed in an unknown way.');
    const r = new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader(), d = new TextDecoder(); let s = '', n = 0; for (;;) { const { done, value } = await r.read(); if (done) return s + d.decode(); n += value.length; if (n > 1e8) { r.cancel(); throw Error('The workbook is too large.'); } s += d.decode(value, { stream: true }); }
  };
  const plain = s => s.replace(/<[^>]+>/g, '').replace(/&(?:lt|gt|quot|apos|amp|#(\d+)|#x([\da-f]+));/gi, (m, a, b) => a ? String.fromCodePoint(+a) : b ? String.fromCodePoint(parseInt(b, 16)) : { '&lt;': '<', '&gt;': '>', '&quot;': '"', '&apos;': "'", '&amp;': '&' }[m.toLowerCase()]);
  const shared = files.has('xl/sharedStrings.xml') ? [...(await open('xl/sharedStrings.xml')).matchAll(/<si>(.*?)<\/si>/gs)].map(m => plain(m[1])) : [], out = [];
  for (const n of [...files.keys()].filter(n => /^xl\/worksheets\/sheet\d+\.xml$/.test(n)).sort((a, b) => a.match(/\d+/)[0] - b.match(/\d+/)[0]).slice(0, 20)) {
    out.push([...(await open(n)).matchAll(/<row (?:[^>]*[^>/])?>(.*?)<\/row>/gs)].map(r => {
      const row = []; for (const m of r[1].matchAll(/<c r="([A-Z]+)\d+"([^>]*?)(?:\/>|>(.*?)<\/c>)/gs)) {
        const col = [...m[1]].reduce((a, c) => 26 * a + c.charCodeAt(0) - 64, 0); if (col > 2000) continue; while (row.length < col - 1) row.push('');
        const x = (m[3] || '').match(/<v>(.*?)<\/v>/s), kind = (m[2].match(/t="(\w+)"/) || [])[1]; row.push(kind === 's' && x ? shared[+x[1]] ?? '' : kind === 'inlineStr' ? plain(m[3] || '') : x ? plain(x[1]) : '');
      } return row; }));
  }
  return out;
}
const MEAN = /^(mw|mean|average|avg\.?|mittel(wert)?|x̄)$/i, SPREAD = /^(sa|sd|rsd|std.*|sa[^\p{L}\p{N}_].*|.*σ.*|.*confidence.*|min|max)%?$/iu;
/** One row per reading. */
function wideTable(rows) {
  const out = [], is = (c, w) => w.test(c); let head = null, unit = new Map(), label = {}, title = '';
  for (const r of rows) {
    const h = heads(r);
    if (h) {
      const first = Math.min(...h.keys()); if (head && h.size === head.size && [...h].every(([i, q]) => { const p = head.get(i); return p && p.e === q.e && p.ppm === q.ppm && p.error === q.error; }) && !r.slice(0, first).slice(0, 2).some(c => String(c).trim())) continue;
      head = h; unit = new Map(); const low = r.map(c => String(c).trim().toLowerCase()), pick = (...ws) => { for (const w of ws) { const i = low.findIndex((c, j) => !h.has(j) && is(c, w)); if (i >= 0) return i; } return -1; };
      label = { name: pick(/^field2/, /^sample/, /^probe/, /^specimen/, /^name/, /^id$/, /^reading/, /^file/), match: pick(/^alloy ?1/, /^grade ?1?$/, /^alloy$/, /^match ?1/), first }; continue;
    }
    const m = r.join(' ').trim().match(/(?:probe|sample|specimen)(?: name| id)?\s*:\s*(.+?)(?:\s{2,}|\t|$)/i); if (m) { title = m[1].trim(); continue; }
    if (!head) continue;
    for (const i of head.keys()) if (i < r.length && /^\s*\(?\s*(wt\.?\s*%|%|ppm|kcps|cps|mass\s*%)\s*\)?\s*$/i.test(r[i])) unit.set(i, String(r[i]).replace(/^[()\s]+|[()\s]+$/g, '').toLowerCase());
    const v = new Map(); for (const i of head.keys()) if (i < r.length && String(r[i]).trim()) { const x = reading(r[i]); if (x !== null) v.set(i, x); } if (v.size < 2) continue;
    const cell = k => label[k] >= 0 && label[k] < r.length ? String(r[label[k]]).trim() : '', tag = (r.slice(0, label.first).find(c => String(c).trim()) || '').trim(), values = {}; if (SPREAD.test(tag)) continue;
    for (const [i, x] of v) { const q = head.get(i), u = unit.get(i) ?? (q.ppm ? 'ppm' : '%'); if (!u.includes('cps') && !q.error) values[q.e] = x * (u === 'ppm' ? 1e-4 : 1); }
    if (Object.keys(values).length) out.push({ name: title || cell('name') || tag, mean: MEAN.test(tag), match: cell('match'), values });
  }
  const groups = new Map(); for (const q of out) groups.has(q.name) ? groups.get(q.name).push(q) : groups.set(q.name, [q]);
  return [...groups].map(([name, qs]) => {
    const means = new Set(qs.filter(q => q.mean).flatMap(q => Object.keys(q.values))), val = {}; for (const q of qs) for (const [e, x] of Object.entries(q.values)) if (q.mean || !means.has(e)) (val[e] ||= []).push(x);
    return { name, composition: Object.fromEntries(Object.entries(val).map(([e, x]) => [e, Math.max(sum(x) / x.length, 0)])), readings: qs.length, match: qs.map(q => q.match).find(Boolean) || '' };
  });
}
const WORDS = Object.fromEntries(Object.entries({ C: 'carbon', N: 'nitrogen', S: 'sulfur', P: 'phosphorus', Si: 'silicon', Mn: 'manganese', Cr: 'chromium', Ni: 'nickel', Mo: 'molybdenum', Cu: 'copper', Al: 'aluminium', Ti: 'titanium', V: 'vanadium', Mg: 'magnesium', Zn: 'zinc', Sn: 'tin', Pb: 'lead', Fe: 'iron', Co: 'cobalt', W: 'tungsten', Nb: 'niobium', B: 'boron', Be: 'beryllium', O: 'oxygen', Zr: 'zirconium', Bi: 'bismuth', H: 'hydrogen' }).concat([['Al', 'aluminum'], ['S', 'sulphur']]).map(([e, n]) => [n, { e }]));
/** One row per element: an EDS quantification table. Weight per cent is taken, never atomic per cent. */
function tallTable(rows) {
  for (let k = 0; k < rows.length; k++) {
    const low = rows[k].map(c => String(c).trim().toLowerCase()), w = low.findIndex(c => /^(wt|weight|mass|conc)/.test(c) && !/err|sigma|σ|±/.test(c)); if (w < 0) continue;
    const c = {}; for (const q of rows.slice(k + 1)) { const s = q.slice(0, w).map(c => heading(c) || WORDS[String(c).trim().toLowerCase()]).find(Boolean), v = w < q.length ? reading(q[w]) : null; if (s && v !== null) c[s.e] = (c[s.e] || 0) + Math.max(v, 0) * (low[w].includes('ppm') ? 1e-4 : 1); else if (Object.keys(c).length) break; }
    if (Object.keys(c).length >= 2) return [{ name: '', composition: c, readings: 1, match: '', tall: true }];
  }
  return [];
}
const workbook = b => b[0] === 80 && b[1] === 75 && b[2] === 3 && b[3] === 4;
/** Is this text a table of elements? Three element names side by side, or one below the other beside a weight column. */
function assayed(text) { return delimited(text.slice(0, 2e5)).some(r => r.some(heads) || tallTable(r).length > 0); }
/** Every sample of a result table, in wt %. What the instrument looked for and did not find is 0; what it did not report is missing. */
async function readAssay(text, bytes) {
  const tables = bytes ? await sheets(bytes) : delimited(text);
  for (const rows of tables) {
    const wide = wideTable(rows), all = wide.length ? wide : tallTable(rows); if (!all.length) continue;
    const why = all.map(q => fault(q.composition) || (sum(Object.values(q.composition)) > 0 ? '' : 'No element was found in it.')), good = all.filter((_, i) => !why[i]); if (!good.length) throw Error(why[0]);
    const top = rows.slice(0, 12).flat().join(' '), instrument = all[0].tall ? 'EDS' : /panalytical/i.test(top) ? 'laboratory XRF' : /match qual/i.test(top) ? 'handheld XRF' : 'unknown';
    return { samples: good, left: all.length - good.length, instrument };
  }
  if (tables.some(rows => rows.some(r => r.filter(c => /^[A-Z][a-z]?\d?O\d?\b/.test(String(c).trim())).length >= 2))) throw Error('This table lists oxides. Metals need the elements themselves, in weight %.');
  throw Error('No table of elements found. It needs a column for each element, or a row for each element with a weight column.');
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
/** ident/advice.py's chance(): how often the right material would come first once the other spectrum is there too, from what that spectrum said of each candidate in laboratories it had not seen. */
class Advice {
  constructor(m, f) { this.m = m; this.f = f; this.kept = {}; }
  rows(k, c) { const t = this.m.channels[k].by[c]; return t === undefined ? null : this.kept[k + c] ||= Float64Array.from(atob(t), v => Math.exp(-v.charCodeAt(0) / this.m.step)); }
  /** The probabilities over every material of the two techniques, from one result. */
  spread(r, classes) { const U = this.f.universe, n = U.length, w = this.f.weight[r.channel], rest = Math.max(1 - Math.max(...r.model), 1e-3) / n; return softmax(U.map(c => { const j = classes.indexOf(c); return w * LN(Math.max(j < 0 ? rest : r.model[j], 1e-6) * n); }), 1); }
  chance(p, k) {
    const U = this.f.universe, n = U.length, cl = this.m.channels[k].classes, N = cl.length, at = U.map(c => cl.indexOf(c)), now = p.map(v => LN(Math.max(v, 1e-9))), best = p.indexOf(Math.max(...p)), w = this.f.weight[k]; let total = 0;
    for (let i = 0; i < n; i++) {
      if (!(p[i] > .01)) continue; const V = this.rows(k, U[i]); if (!V) { total += i === best ? p[i] : 0; continue; } const R = V.length / N; let hit = 0;
      for (let r = 0; r < R; r++) { let top = 0; for (let j = 0; j < N; j++) top = Math.max(top, V[r * N + j]); const rest = Math.max(1 - top, 1e-3) / n; let b = 0, most = -Infinity; for (let j = 0; j < n; j++) { const v = now[j] + w * LN(Math.max(at[j] < 0 ? rest : V[r * N + at[j]], 1e-6) * n); if (v > most) { most = v; b = j; } } hit += b === i; }
      total += p[i] * hit / R;
    }
    return total;
  }
}
/** Elements that some of the formulas hold and others do not, most telling first. No X-ray method sees hydrogen. */
function splitting(formulas) {
  const S = formulas.map(f => new Set([...elementsOf(f)].filter(e => e !== 'H' && e !== 'D'))), n = {}; for (const s of S) for (const e of s) n[e] = (n[e] || 0) + 1;
  return Object.keys(n).filter(e => n[e] < S.length).sort((a, b) => Math.abs(n[a] - S.length / 2) - Math.abs(n[b] - S.length / 2) || (a < b ? -1 : 1));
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

/** ident/biological.py's narrow(): the person says the sample is biological. r: {technique: result}, f: infrared and Raman together, table: {biological: [names], names: may one be named}. Lists are narrowed and no name is added. Returns what the sample reads as, if that is not biological; near: the closest material on file, if that is not. */
function biological(r, f, table) {
  const yes = new Set(table.biological), reads = [], first = [r.infrared, r.raman].filter(Boolean).flatMap(q => q.onFile || []).sort((a, b) => b.likeness - a.likeness)[0];
  for (const q of [f, r.infrared, r.raman, r.dsc, r.tga]) if (q) {
    const a = q.answer; if (a && !yes.has(a)) reads.push(a);
    if (a && !(yes.has(a) && table.names)) { q.answer = null; q.why = 'the model knows too few biological materials to name one'; }
    q.ranked = q.ranked.filter(c => yes.has(c.name) && c.p >= .01); if (q.onFile) q.onFile = q.onFile.filter(c => yes.has(c.name));
  }
  const out = [...new Set(reads)]; if (first && !yes.has(first.name)) out.near = first.name; return out;
}

root.Engine = { Advice, splitting, biological, Alloys, assayed, readAssay, workbook, readComposition, fault, thin, byWeight, known, agrees, together, withPattern, Thermal, Mass, readPeaks, readThermal, sniff, GRID, TG, ramp, gradeOf, readText, guess, infraredKind, process, features, Channel, Diffraction, observed, composition, apart, elementsOf, softmax, argsort, interp };
})(typeof globalThis !== 'undefined' ? globalThis : window);
