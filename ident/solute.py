"""How much of a second metal is dissolved, from the size of the cell: python -m ident.solute

estimate(a, structure, base, second, c=None): at % of `second` in `base`, with an honest range, or None when the two atoms are too alike for the cell to tell
or no alloy of the two is in the table. It needs the two metals to be known (from
EDS, XRF or emission), one phase, and no strain: a film on a substrate or a third element moves the cell too, and the answer is then wrong without a sign of it.
The cell of the mixture comes from measured cells in the Crystallography Open Database (data/metal_cells.csv): through the points of this pair where there are some, started from the volume each atom takes up in
other alloys. A rough figure: on the table's own alloys, each left out in turn, half are within 3 at % and one in ten is off by more than 11 (results/metals_solute.json).
"""
import json

import numpy as np

from agents.harvest import ROOT
from . import alloy
from .phase import composition

PER = {"fcc": 4, "bcc": 2, "hcp": 2}
CELL_SD = .0015                    # relative error of a cell volume: 0.05 % of a length, a laboratory pattern without an internal standard
LIMIT = .5                         # more than half of the second metal is no longer "dissolved in the base"


def volume(structure, a, c=None):
    return (np.sqrt(3) / 2 * a * a * (c or 1.6 * a) if structure == "hcp" else a ** 3) / PER[structure]


def curve(structure, base, second, leave=""):
    """(x, volume per atom at x, sd): x is the atomic fraction of the second metal."""
    t = alloy.cells(); t = t[t.structure == structure]; x, v = [], []
    for f, a, c in zip(t.formula, t.a, t.c):
        q = composition(f)
        if f != leave and set(q) <= {base, second}:
            s = sum(q.values()); x.append(q.get(second, 0) / s); v.append(volume(structure, a, c))
    x, v = np.array(x), np.array(v); pure = v[x == 0]
    if not len(pure):
        return None
    v0 = np.median(pure); at = alloy._volumes(leave)
    if second not in at:
        return None
    g = np.linspace(0, LIMIT, 251); slope = at[second] - v0                             # first guess: every atom keeps its size
    k = (x > 0) & (x <= .6); own = (v[k] - v0) / x[k]
    if k.sum():                                                                          # measured alloys of this pair correct the slope; the prior weighs like one of them at 10 %
        w = x[k] ** 2; m = np.median(own); ok = np.abs(own - m) * x[k] < .02 * v0; own, w = own[ok], w[ok]
        if len(own):
            slope = (slope * .01 + (own * w).sum()) / (.01 + w.sum())
    return g, v0 + slope * g, slope / v0, int(k.sum())


def estimate(a, structure, base, second, c=None, leave=""):
    r = curve(structure, base, second, leave)
    if r is None:
        return None
    g, v, s, n = r
    if not n or abs(s) < .06:            # no measured alloy of this pair to lean on, or 1 at % moves the cell length by less than 0.02 %
        return None
    x = (volume(structure, a, c) / v[0] - 1) / s; sd = float(np.sqrt((CELL_SD / s) ** 2 + (.4 * x) ** 2 + .015 ** 2))
    if x < -2 * sd or x > LIMIT:
        return None
    return dict(at_pct=round(float(100 * max(x, 0)), 1), low=round(float(100 * max(x - 1.6 * sd, 0)), 1), high=round(float(100 * (x + 1.6 * sd)), 1), second=second, base=base, measured_alloys=n)


def check():
    """Every measured two-metal solution in the table, estimated without its own entry."""
    t = alloy.cells(); out = []
    for s, f, a, c in zip(t.structure, t.formula, t.a, t.c):
        q = composition(f)
        if s not in PER or len(q) != 2:
            continue
        b, e = sorted(q, key=q.get, reverse=True); x = q[e] / sum(q.values())
        if x <= .3:
            r = estimate(a, s, b, e, c, leave=f); out.append((f, s, round(100 * x, 1), r))
    return out


if __name__ == "__main__":
    o = check(); k = [(f, s, x, r) for f, s, x, r in o if r]; d = np.array([r["at_pct"] - x for _, _, x, r in k]); inside = np.mean([r["low"] <= x <= r["high"] for _, _, x, r in k])
    res = dict(alloys=len(o), answered=len(k), median_error_at_pct=round(float(np.median(abs(d))), 1), nine_in_ten_within=round(float(np.quantile(abs(d), .9)), 1), inside_range=round(float(inside), 2))
    print(res); (ROOT / "results/metals_solute.json").write_text(json.dumps(res, indent=1))
    for q in k[:: max(len(k) // 40, 1)]:
        print(*q)
