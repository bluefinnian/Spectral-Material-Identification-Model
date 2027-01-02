/** Metals from a powder pattern: a hand port of ident/alloy.py (simple structures with a free cell), ident/solute.py and the martensites and omega of ident/special.py. share/metals.py writes the tables and checks this file against Python. */
(root => {
const FLOOR = .02, FAINT = .002, SEEN = .85, OWN = .8, NEW = 4, TEXTURE = 1, MARGIN = 1.5, TIN = 3, GRID = .0008, rad = Math.PI / 180, { log, exp, sqrt, abs, min, max, floor } = Math;
const Z = [-1.2, -1, -.8, -.6, -.4, -.3, -.2, -.1, 0, .1, .2, .3, .4, .6, .8, 1, 1.2], TWO = new Set(['hcp', 'bct', 'orth', 'tetra']), NEED = { fcc: 2, bcc: 2, B2: 2, hcp: 5, bct: 5, orth: 6, tetra: 5 }, PER = { fcc: 4, bcc: 2, hcp: 2 }, kin = k => k === 'B2' ? 'bcc' : k;
const DOUBLET = [[1.5418, .00248], [1.7902, .00218], [.7107, .00606], [2.291, .00171], [1.9374, .00206], [.5609, .0079]], TUBE = lam => (DOUBLET.find(d => abs(d[0] / lam - 1) < .004) || [lam])[0];
const sum = a => { let t = 0; for (const v of a) t += v; return t; }, clip = (v, a, b) => min(max(v, a), b), median = a => { const b = Float64Array.from(a).sort(), n = b.length; return n ? n % 2 ? b[(n - 1) / 2] : (b[n / 2 - 1] + b[n / 2]) / 2 : 0; }, to = (v, n) => +v.toFixed(n), range = (a, b, s) => Array.from({ length: Math.ceil((b - a) / s) }, (_, i) => a + i * s);
const NONMETALS = new Set('H He B C N O F Ne Si P S Cl Ar As Se Br Kr Te I Xe At Rn'.split(' ')), PARTNER = { C: ['Fe'], Si: ['Fe', 'Al', 'Cu', 'Ni'] };
/** Can these elements only be a metal or an alloy? amounts: weight %, or null where unknown. Nonmetals under 2 % don't count against it. */
function isMetal(amounts) { const e = Object.keys(amounts).filter(q => amounts[q] !== 0 && !(NONMETALS.has(q) && amounts[q] !== null && amounts[q] < 2)), m = e.filter(q => !NONMETALS.has(q)); return m.length > 0 && e.every(q => !NONMETALS.has(q) || (PARTNER[q] || []).some(p => m.includes(p))); }

function smooth(y, s) { const r = Math.trunc(4 * s + .5), k = Array.from({ length: 2 * r + 1 }, (_, i) => exp(-.5 * ((i - r) / s) ** 2)), t = sum(k), n = y.length, out = new Float64Array(n); for (let i = 0; i < n; i++) { let v = 0; for (let j = -r; j <= r; j++) { let q = i + j; while (q < 0 || q >= n) q = q < 0 ? -q - 1 : 2 * n - 1 - q; v += y[q] * k[j + r]; } out[i] = v / t; } return out; }
function baseline(y, w) { let b = Float64Array.from(y, v => Math.log1p(sqrt(max(v, 0) + 1))); const n = b.length, K = [...new Set(Array.from({ length: 24 }, (_, i) => i === 23 ? 1 : Math.trunc(w ** (1 - i / 23) + 1e-12)))].sort((a, b) => b - a); for (const k of K) { const m = Float64Array.from(b); for (let i = k; i < n - k; i++) m[i] = min(b[i], (b[i - k] + b[i + k]) / 2); b = m; } return b.map(v => Math.expm1(v) ** 2 - 1); }
/** Peaks as [place, width at half prominence]. */
function find(y, height) {
  const n = y.length, out = [];
  for (let i = 1; i < n - 1; i++) if (y[i - 1] < y[i]) {
    let j = i + 1; while (j < n - 1 && y[j] === y[i]) j++; if (!(y[j] < y[i])) continue; const p = floor((i + j - 1) / 2), h = y[p]; i = j - 1; if (h < height) continue;
    let a = p, b = p, l = h, r = h, la = p, rb = p; while (a >= 0 && y[a] <= h) { if (y[a] < l) { l = y[a]; la = a; } a--; } while (b < n && y[b] <= h) { if (y[b] < r) { r = y[b]; rb = b; } b++; }
    const prom = h - max(l, r); if (prom < .8 * height) continue; const at = h - .5 * prom; let u = p, v = p; while (la < u && at < y[u]) u--; while (v < rb && at < y[v]) v++;
    out.push([p, (y[v] < at ? v - (at - y[v]) / (y[v - 1] - y[v]) : v) - (y[u] < at ? u + (at - y[u]) / (y[u + 1] - y[u]) : u)]);
  }
  return out;
}
function peaks(x0, y0, lam, least = FLOOR) {
  const o = [...x0.keys()].filter(i => isFinite(x0[i]) && isFinite(y0[i])).sort((a, b) => x0[a] - x0[b]), x = o.map(i => x0[i]); let y = o.map(i => y0[i]); const scale = lam / 1.5418, s1 = min(scale, 1), lo = max(x[0], 18 * s1), hi = x[x.length - 1];
  if (x.length < 25 || hi - lo < 5.5 * s1) throw Error(`A metal needs at least ${(5.5 * s1).toFixed(0)} degrees of the pattern above ${(18 * s1).toFixed(0)}° 2θ.`);
  const step = max(.02 * s1, median(x.slice(1).map((v, i) => v - x[i]))), g = range(lo, hi, step); { let j = 0; y = g.map(v => { while (j < x.length - 2 && x[j + 1] <= v) j++; return v <= x[0] ? y[0] : y[j] + (y[j + 1] - y[j]) / (x[j + 1] - x[j]) * (v - x[j]); }); }
  let m = 0; for (const v of y) m = min(m, v); y = y.map(v => v - m); let t = 1e-9; for (const v of y) t = max(t, v); y = y.map(v => v * (1e4 / t));
  const s = max(.05 * s1 / step, 1.2), f = smooth(y, s), b = baseline(f, Math.trunc(2.5 * s1 / step)), r = f.map((v, i) => v - b[i]), raw = max(1.4826 * median(y.slice(2).map((v, i) => abs(v - 2 * y[i + 1] + y[i]))) / sqrt(6), 1.4826 * median(y.map((v, i) => abs(v - f[i])))); let high = -Infinity; for (const v of r) high = max(high, v);
  const limit = max(5 * (raw / sqrt(2 * sqrt(Math.PI) * s) + 1e-9), least * high), P = find(r, limit); if (!P.length) return { T: [], h: [], w: [], lo, hi, floor: 1 };
  const T = P.map(p => g[p[0]]), h = P.map(p => r[p[0]]), w = P.map(p => clip(p[1] * step, .05 * s1, 4)), split = DOUBLET.find(d => abs(d[0] / lam - 1) < .004)?.[1];
  for (let j = 0; split && j < T.length - 1; j++) { const gap = 2 * split * Math.tan(T[j] / 2 * rad) / rad, q = h[j + 1] / h[j]; if (gap > .08 && abs(T[j + 1] - T[j] - gap) < .3 * gap + .03 && .25 < q && q < .85) { T[j] += gap / 3; w[j] = max(w[j], .1); for (const v of [T, h, w]) v.splice(j + 1, 1); } }
  const H = max(...h); return { T, h: h.map(v => v / H), w, lo, hi, floor: limit / H };
}
const angle = (d, lam, z = 0) => { const s = lam / (2 * d); if (!(s < 1)) return NaN; const t = Math.asin(s); return 2 * t / rad + z * Math.cos(t); };

class Metals {
  constructor(t) { this.t = t; this.names = Object.fromEntries(Object.entries(t.lines).map(([k, v]) => [k, v.hkl])); this.own = t.cells.map(c => new Set(Object.keys(c.of))); }
  spacing(kind, a, c) { return this.names[kind].map(([h, k, l]) => kind === 'hcp' ? 1 / sqrt(4 / 3 * (h * h + h * k + k * k) / (a * a) + (l / c) ** 2) : kind === 'orth' ? 1 / sqrt((h / a) ** 2 + (k / c) ** 2 + (l / (4.687 - .19 * (a - 2.964))) ** 2) : kind === 'bct' || kind === 'tetra' ? 1 / sqrt((h * h + k * k) / (a * a) + (l / c) ** 2) : a / sqrt(h * h + k * k + l * l)); }
  /** Every cell to try: [{ kind, a, c, prior }]. The prior is the share of known metals near that cell. */
  grid(el, extra) {
    const e = el && new Set([...el, 'C', 'N']), T = this.t.cells.filter((_, i) => !e || [...this.own[i]].every(q => e.has(q))), out = [];
    for (const kind of ['fcc', 'bcc', 'hcp', 'B2']) {
      let q = T.filter(r => r.s === kind), a, c, prior;
      if (kind === 'hcp') {
        q = q.filter(r => r.c / r.a >= 1.5 && r.c / r.a <= 1.95); const A = range(log(2.25), log(3.75), 2 * GRID).map(exp), R = [...range(1.56, 1.665, .004), ...range(1.8, 1.9, .008)], K = q.map(r => [log(r.a), r.c / r.a]); a = []; c = []; prior = [];
        const near = A.map(v => K.map(k => ((log(v) - k[0]) / .008) ** 2)), side = R.map(r => K.map(k => ((r - k[1]) / .012) ** 2));
        R.forEach((r, j) => A.forEach((v, i) => { let u = 0; for (let k = 0; k < K.length; k++) { const s = near[i][k] + side[j][k]; if (s < 80) u += exp(-.5 * s); } a.push(v); c.push(v * r); prior.push(log(u / max(q.length, 1) * 60 + .05)); }));
      } else { const [lo, hi] = { fcc: [3.4, 5.8], bcc: [2.78, 3.7], B2: [2.8, 3.5] }[kind], K = q.map(r => log(r.a)), L = range(log(lo), log(hi), GRID); a = L.map(exp); c = L.map(() => NaN); prior = L.map(v => log(sum(K.map(k => exp(-.5 * ((v - k) / .006) ** 2))) / max(q.length, 1) * 30 + .05) - (kind === 'B2' ? 1.5 : 0)); }
      out.push({ kind, a, c, prior });
    }
    const mesh = (kind, A, B, f, p) => { const g = { kind, a: [], c: [], prior: [] }; for (const b of B) for (const a of A) { g.a.push(a); g.c.push(f(a, b)); g.prior.push(p(b)); } out.push(g); };
    if (!el || el.has('Sn')) mesh('bct', range(5.8, 5.885, .008), range(3.165, 3.225, .005), (a, c) => c, () => -TIN);
    if (extra === 'orth') mesh('orth', range(2.95, 3.24, .0045), range(-.018, .0181, .003), (a, d) => (5.068 - 1.09 * (a - 2.964)) * (1 + d), d => -.5 * (d / .01) ** 2);
    if (extra === 'tetra') mesh('tetra', range(2.835, 2.875, .0025), range(1.012, 1.0821, .0025), (a, r) => a * r, () => 0);
    return out;
  }
  /** The best sets of up to three phases: [{ L, z, set }], best first, one for each set of structures. */
  solve(P, lam, el, extra = '') {
    const { T, h, w } = P, n = T.length, lo = P.lo + .3, hi = P.hi - .3; if (!n) return [];
    const tol = w.map(v => clip(.35 * v, .13, .6)), dens = clip(2 * sum(tol) / n * n / (hi - lo), .01, .6), HIT = log(SEEN / dens), MISS = log((1 - SEEN) / (1 - dens)), root = h.map(sqrt), own = log(OWN / .3), other = log((1 - OWN) / .7), done = new Map();
    const G = this.grid(el, extra).map(g => { const I = this.t.lines[g.kind].I, m = I.length, N = g.a.length, base = new Float64Array(N * m), cos = new Float64Array(N * m); for (let i = 0; i < N; i++) { const d = this.spacing(g.kind, g.a[i], g.c[i]); for (let j = 0; j < m; j++) { const s = lam / (2 * d[j]), t = s < 1 ? Math.asin(s) : NaN; base[i * m + j] = 2 * t / rad; cos[i * m + j] = Math.cos(t); } } return { ...g, I, R: I.map(sqrt), m, N, base, cos, at: new Int16Array(N * m), gain: new Float32Array(N * m), over: new Float32Array(N * m), loss: new Float64Array(N) }; });
    for (const z of Z) {
      const pz = Math.log1p((z / .15) ** 2) / 1.5;
      for (const g of G) {
        const { I, R, m, N, base, cos, at, gain, over, loss } = g, t = new Float64Array(m), H = new Float64Array(m), gap = new Float64Array(m);
        for (let i = 0; i < N; i++) {
          let strong = 0, best = 0, u = 0, v = 0; const o = i * m;
          for (let j = 0; j < m; j++) {
            const q = base[o + j] + z * cos[o + j], inside = q > lo && q < hi; t[j] = inside ? q : NaN; H[j] = 0; at[o + j] = -1; gain[o + j] = 0; over[o + j] = 0; if (!inside) continue;
            if (I[j] > best) { best = I[j]; strong = j; } let a = 0, b = n; while (a < b) { const c = (a + b) >> 1; T[c] < q ? a = c + 1 : b = c; } const r = clip(a, 1, max(n - 1, 1)), k2 = min(r, n - 1), left = abs(q - T[r - 1]), right = abs(q - T[k2]), k = left <= right ? r - 1 : k2; gap[j] = min(left, right);
            if (gap[j] < tol[k]) { at[o + j] = k; H[j] = h[k]; u += H[j] / max(I[j], .03) * R[j]; v += R[j]; }
          }
          let size = u / max(v, 1e-9); const sh = H[strong]; if (sh > 0) size = min(size, 3 * sh); let top = 0, miss = 0; for (let j = 0; j < m; j++) top = max(top, size * I[j]); top = max(top, 1e-9);
          for (let j = 0; j < m; j++) { if (t[j] !== t[j]) continue; const e = size * I[j], s = sqrt(clip(e / top, 0, 1)); if (at[o + j] >= 0) { gain[o + j] = s * (HIT * (1 - .5 * (gap[j] / tol[at[o + j]]) ** 2)); over[o + j] = H[j] / max(I[j], .03) * I[strong] / max(sh, P.floor); } else if (e > 2.5 * P.floor) miss += s * MISS; }
          loss[i] = miss;
        }
      }
      const extend = S => {
        const out = [], seen = new Int32Array(n).fill(-1); let id = 0;
        for (const g of G) {
          const { m, N, at, gain, over, loss, prior, a, c } = g, keep = S.set.length ? 4 : 6, top = [];
          for (let i = 0; i < N; i++) {
            let s = loss[i], high = 0, k = 0, fresh = 0; const o = i * m; id++;
            for (let j = 0; j < m; j++) { const q = at[o + j]; if (q < 0 || S.cov[q]) continue; s += gain[o + j]; if (h[q] > high) { high = h[q]; k = j; } if (seen[q] !== id) { seen[q] = id; fresh += root[q]; } }
            if (high) s -= TEXTURE * log(max(over[o + k] / 10, 1)); s += fresh * (own - other) + prior[i] - pz - (S.set.length ? NEW : 0);
            if (top.length < keep || s > top[top.length - 1][0]) { let p = top.length; while (p && top[p - 1][0] < s) p--; top.splice(p, 0, [s, i]); if (top.length > keep) top.pop(); }
          }
          for (const [s, i] of top) if (s > 0 || !S.set.length) { const cov = Uint8Array.from(S.cov); for (let j = 0; j < m; j++) if (at[i * m + j] >= 0) cov[at[i * m + j]] = 1; out.push({ L: S.L + s, set: [...S.set, [g.kind, a[i], c[i]]], cov }); }
        }
        return out;
      };
      let beam = [{ L: sum(root) * other, set: [], cov: new Uint8Array(n) }];
      for (let r = 0; r < 3 && beam.length; r++) {
        const next = beam.flatMap(extend).sort((a, b) => b.L - a.L), kinds = new Map(); for (const q of next) { const k = [...new Set(q.set.map(p => kin(p[0])))].sort().join('+'); kinds.has(k) ? kinds.get(k).push(q) : kinds.set(k, [q]); }
        const six = next.slice(0, 6); beam = [...six, ...[...kinds.values()].flatMap(v => v.slice(0, 2)).filter(q => !six.includes(q))].sort((a, b) => b.L - a.L);
        for (const q of beam) { const k = q.set.map(p => p[0]).sort().join('+'); if (!done.has(k) || q.L > done.get(k).L) done.set(k, { L: q.L, z, set: q.set }); }
      }
    }
    return [...done.values()].sort((a, b) => b.L - a.L);
  }
  /** Least squares on the matched peaks, with a soft loss: one shift and the cells. */
  refine(P, lam, z, phases) {
    const { T, h, w } = P, tol = w.map(v => clip(.35 * v, .13, .6)), match = (z, ph) => { const best = new Map(); ph.forEach(([k, a, c], i) => this.spacing(k, a, c).forEach((d, l) => { const v = angle(d, lam, z); if (!(v > P.lo && v < P.hi)) return; let j = 0; for (let q = 1; q < T.length; q++) if (abs(T[q] - v) < abs(T[j] - v)) j = q; const e = abs(T[j] - v); if (e < tol[j] && (!best.has(j) || e < best.get(j)[2])) best.set(j, [i, l, e]); })); return best; };
    for (let turn = 0; turn < 3; turn++) {
      const b = match(z, phases); if (!b.size) break; const old = phases, J = [...b.entries()], S = J.map(([j]) => .02 + .1 * w[j] / sqrt(clip(h[j], .05, 1))), n = 1 + sum(old.map(p => TWO.has(p[0]) ? 2 : 1)), lo = Array.from({ length: n }, (_, i) => i ? -.03 : -1.6), unpack = p => { let q = 1; return old.map(([k, a, c]) => TWO.has(k) ? [k, a * exp(p[q++]), c * exp(p[q++])] : [k, a * exp(p[q++]), c]); };
      const res = p => { const d = unpack(p).map(q => this.spacing(...q)); return [...J.map(([j, [i, l]], m) => (angle(d[i][l], lam, p[0]) - T[j]) / S[m]), p[0] / .4, ...p.slice(1).map(v => v / .02)]; }, cost = f => sum(f.map(v => { const q = sqrt(1 + v * v) - 1; return isFinite(q) ? q : 1e6; }));
      let p = [z, ...new Array(n - 1).fill(0)], f = res(p), C = cost(f), mu = 1e-3;
      for (let it = 0; it < 200; it++) {
        const D = p.map((v, i) => { const e = i ? 1e-7 : 1e-5, a = [...p], b = [...p]; a[i] += e; b[i] -= e; const x = res(a), y = res(b); return x.map((v, k) => (v - y[k]) / (2 * e)); }), W = f.map(v => 1 / sqrt(1 + v * v)), g = D.map(d => sum(d.map((v, k) => v * f[k] * W[k]))), free = p.map((v, i) => !((v <= lo[i] && g[i] > 0) || (v >= -lo[i] && g[i] < 0))); let moved = false, gain = 0;
        for (let t = 0; t < 12 && !moved; t++) {
          const M = D.map((d, i) => [...D.map((e, j) => free[i] && free[j] ? sum(d.map((v, k) => v * e[k] * W[k])) * (i === j ? 1 + mu : 1) : +(i === j)), free[i] ? -g[i] : 0]);
          for (let c = 0; c < n; c++) { let k = c; for (let r = c + 1; r < n; r++) if (abs(M[r][c]) > abs(M[k][c])) k = r; [M[c], M[k]] = [M[k], M[c]]; for (let r = 0; r < n; r++) if (r !== c) { const q = M[r][c] / (M[c][c] || 1e-300); for (let s = c; s <= n; s++) M[r][s] -= q * M[c][s]; } }
          const q = p.map((v, i) => clip(v + M[i][n] / (M[i][i] || 1e-300), lo[i], -lo[i])), F = res(q), K = cost(F); if (K < C) { gain = C - K; p = q; f = F; C = K; mu = max(mu / 5, 1e-9); moved = true; } else mu *= 6;
        }
        if (!moved || gain < 1e-12 * max(C, 1e-12)) break;
      }
      z = p[0]; phases = unpack(p);
    }
    const b = match(z, phases), all = sum(h); return { z, fit: phases.map(([k, a, c], i) => { const J = [...b].filter(([, v]) => v[0] === i).map(([j]) => j); return { structure: k, a: to(a, 4), c: TWO.has(k) ? to(c, 4) : null, lines: J.length, share: sum(J.map(j => h[j])) / all }; }) };
  }
  atomic(wt) { const n = Object.entries(wt).filter(([e, v]) => v > 0 && this.t.mass[e]).map(([e, v]) => [e, v / this.t.mass[e]]), s = sum(n.map(v => v[1])); return Object.fromEntries(n.map(([e, v]) => [e, v / s])); }
  families(p, wt, el) {
    const at = wt ? this.atomic(wt) : null, out = [], a = p.a, big = el ? [...el].filter(e => !['C', 'N', 'O', 'H', 'Si'].includes(e)).length : 0;
    for (const f of this.t.families) {
      if (kin(f.structure) !== kin(p.structure) || a < f.a[0] * .9975 || a > f.a[1] * 1.0025 || (f.ca && !(f.ca[0] - .005 <= p.c / a && p.c / a <= f.ca[1] + .005))) continue; const needs = f.needs.filter(n => !n.includes('+')), both = f.needs.filter(n => n.includes('+')).flatMap(n => n.split('+'));
      if (at) { const m = Object.entries(at).filter(([e]) => !['C', 'N', 'O', 'H'].includes(e)).sort((x, y) => y[1] - x[1]); if (!m.length) continue; const [top, most] = m[0], mixed = m.filter(v => v[1] > .1).length >= 4 && most < .5; if ((f.main.length && (!f.main.includes(top) || mixed)) || (!f.main.length && !mixed) || (needs.length && sum(needs.map(e => at[e] || 0)) < .02) || both.some(e => (at[e] || 0) < .3)) continue; }
      else if (el && ((f.main.length && !f.main.some(e => el.has(e))) || both.some(e => !el.has(e)) || (needs.length && !needs.some(e => el.has(e))) || (!f.main.length && big < 4))) continue;
      out.push([abs(a - (f.a[0] + f.a[1]) / 2) / (f.a[1] - f.a[0]) + .3 * !f.main.length, f.family]);
    }
    return [...new Set(out.sort((x, y) => x[0] - y[0] || (x[1] < y[1] ? -1 : 1)).map(v => v[1]))];
  }
  /** About how much of a second metal is dissolved, from the size of the cell (solute.py). */
  dissolved(p, base, second) {
    const s = p.structure; if (!PER[s]) return null; const volume = (a, c) => (s === 'hcp' ? sqrt(3) / 2 * a * a * (c || 1.6 * a) : a ** 3) / PER[s], x = [], v = [];
    for (const c of this.t.cells) if (c.s === s && Object.keys(c.of).every(e => e === base || e === second)) { x.push((c.of[second] || 0) / sum(Object.values(c.of))); v.push(volume(c.a, c.c)); }
    const pure = v.filter((_, i) => x[i] === 0), at = this.t.volumes[second]; if (!pure.length || at === undefined) return null; const v0 = median(pure), k = x.map((q, i) => i).filter(i => x[i] > 0 && x[i] <= .6); if (!k.length) return null;
    const own = k.map(i => (v[i] - v0) / x[i]), m = median(own); let u = (at - v0) * .01, d = .01, some = false; k.forEach((i, j) => { if (abs(own[j] - m) * x[i] < .02 * v0) { u += own[j] * x[i] ** 2; d += x[i] ** 2; some = true; } }); const slope = (some ? u / d : at - v0) / v0; if (abs(slope) < .06) return null;
    const q = (volume(p.a, p.c) / v0 - 1) / slope, sd = sqrt((.0015 / slope) ** 2 + (.4 * q) ** 2 + .015 ** 2); return q < -2 * sd || q > .5 ? null : { at: 100 * max(q, 0), low: 100 * max(q - 1.6 * sd, 0), high: 100 * (q + 1.6 * sd), second, base };
  }
  martensite(P, lam, el, best, whole) {
    const kind = el.has('Ti') ? 'orth' : el.has('Fe') ? 'tetra' : null; if (!kind || P.T.length < 4 || whole) return null;
    const s = this.solve(P, lam, el, kind).filter(r => r.set.some(p => p[0] === kind)); if (!s.length || s[0].L - best < 3) return null;
    const { fit } = this.refine(P, lam, s[0].z, s[0].set), f = fit.find(q => q.structure === kind); if (f.lines < NEED[kind] || sum(fit.map(q => q.share)) < .6) return null;
    const out = { kind: 'martensite', structure: kind, lines: f.lines, share: f.share, beside: fit.filter(q => q !== f && q.share > .05).map(q => q.structure), a: f.a }; return kind === 'orth' ? { ...out, b: f.c, c: to(4.687 - .19 * (f.a - 2.964), 3) } : { ...out, c: f.c, carbon: (f.c / f.a - 1) / .045 };
  }
  omega(P, a, others, lam, shift) {
    const scale = min(lam / 1.5418, 1); let { T, h } = P, tol = P.w.map(v => clip(.3 * v, .1 * scale, .3 * scale + .03)); const known = others.flatMap(f => this.spacing(f.structure, f.a, f.c).map(d => angle(d, lam, shift))).filter(isFinite), free = T.map((t, i) => i).filter(i => known.every(k => abs(T[i] - k) > 1.5 * tol[i])); T = free.map(i => T[i]); tol = free.map(i => tol[i]); if (!T.length) return null;
    const mean = sum(tol) / tol.length, p = min(2 * mean * T.length / (P.hi - P.lo), .6); let best = null;
    for (let n = 0; n < 7; n++) {
      const e = -.006 + .002 * n, t = this.t.omega.map(d => angle(d * a * (1 + e), lam, shift)).filter(v => v > P.lo + .3 * scale && v < P.hi - .3 * scale); if (t.length < 3) continue;
      let L = -.5 * (e / .003) ** 2; const at = new Set(); for (const v of t) { let j = 0; for (let q = 1; q < T.length; q++) if (abs(T[q] - v) < abs(T[j] - v)) j = q; if (abs(T[j] - v) < tol[j]) { L += log(.6 / p); at.add(T[j].toFixed(2)); } else L += log(.4 / (1 - p)); }
      if (!best || L > best.L) best = { L, at: [...at].map(Number).sort((x, y) => x - y) };
    }
    return !best || best.L < 4 || best.at.length < 3 ? null : { kind: 'omega', lines: best.at.length, at: best.at, a: a * sqrt(2), c: a * sqrt(.75) };
  }
  /** x in degrees 2θ as measured with wavelength lam. el: a Set of every element in the sample, or null. wt: { element: weight % }, or null. */
  identify(x, y, lam, el = null, wt = null) {
    lam = TUBE(lam); const P = peaks(x, y, lam), out = { answer: null, why: '', phases: [], special: [], dissolved: [], lam }, s = this.solve(P, lam, el); if (!s.length) return { ...out, why: 'no usable peak was found' };
    const L = s[0].L, { z, fit } = this.refine(P, lam, s[0].z, s[0].set); fit.sort((a, b) => b.share - a.share); for (const f of fit) f.families = this.families(f, wt, el);
    const sure = fit.filter((f, i) => !i || f.lines >= NEED[f.structure]), main = fit[0], explained = sum(fit.map(f => f.share)), rival = Math.max(-Infinity, ...s.filter(r => !r.set.some(p => kin(p[0]) === kin(main.structure))).map(r => r.L).slice(0, 1)); Object.assign(out, { phases: sure, shift: z, explained, odds: L, margin: L - rival });
    if (main.lines < NEED[main.structure]) out.why = 'too few lines of the main phase are in range to settle its structure'; else if (to(explained, 12) < .6 || main.share < .35) { out.why = 'most of the peaks belong to none of the simple metal structures'; out.strange = true; } else if (L - rival < MARGIN) out.why = 'another structure fits almost as well'; else out.answer = [...new Set(sure.map(f => f.structure))].join('+');
    if (out.answer && el?.size === 2 && sure.length === 1) { const two = [...el].sort((a, b) => (wt?.[b] || 0) - (wt?.[a] || 0)); out.dissolved = [this.dissolved(sure[0], two[0], two[1]), this.dissolved(sure[0], two[1], two[0])].filter(Boolean); }
    if (!el || (el.has('Ni') && el.has('Ti'))) return out;      // nickel-titanium has martensites of its own, which only the command line looks for
    const m = this.martensite(P, lam, el, L, sure.length === 1 && explained > .97), cubic = sure.find(f => kin(f.structure) === 'bcc' && f.lines > 1); if (m) { out.special.push(m); out.answer = null; out.why = ''; }
    if (!m && cubic && ['Ti', 'Zr', 'Hf'].some(e => el.has(e))) { const o = this.omega(peaks(x, y, lam, FAINT), cubic.a, sure, lam, z); if (o) out.special.push(o); }
    return out;
  }
  /** The lines of one phase for a copper tube: [[2θ, height]]. */
  sticks(f, lam, shift) { if (f.kind === 'omega') return this.t.omega.map(d => [angle(d * f.a / sqrt(2), 1.54184), .3]).filter(q => isFinite(q[0])); const I = this.t.lines[f.structure].I; return this.spacing(f.structure, f.a, f.structure === 'orth' ? f.b : f.c).map((d, i) => [angle(d, 1.54184, abs(lam - 1.5418) < .01 ? shift : 0), I[i]]).filter(q => isFinite(q[0])); }
  static isMetal(a) { return isMetal(a); }
}
root.Metals = Metals;
})(typeof globalThis !== 'undefined' ? globalThis : window);
