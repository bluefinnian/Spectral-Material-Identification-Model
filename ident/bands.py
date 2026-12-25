"""Diagnostic bands: about 30 per method, each with its assignment, so that a chemist can read an answer and not only accept one.

Infrared positions follow Jung et al. 2018, Mar. Pollut. Bull. 127, 704 (doi:10.1016/j.marpolbul.2017.12.061), fig. 1, where it lists the polymer. Raman
positions for PE, PP, PVC, PET, PC, PS, silicone, PLA and PMMA follow the list in PMC9637219. Rows marked "standard" are textbook group
frequencies that neither source lists. check() then measures every row against the corpus, so the table shows how often a band is really there.
"""
import numpy as np, pandas as pd

from .preprocess import SPECS

J, R, S = "Jung 2018", "PMC9637219", "standard"
IR = [  # (cm-1, assignment, classes that show it, source)
    (717, "CH2 rocking of long chains; split 717/730 when crystalline", ["PE"], J), (1462, "CH2 bending", ["PE"], J), (2845, "CH2 symmetric stretch", ["PE"], J), (2915, "CH2 asymmetric stretch", ["PE"], J),
    (840, "CH2 rocking and C-CH3 stretch of the isotactic helix", ["PP"], J), (972, "CH3 rocking and C-C stretch", ["PP"], J), (997, "CH3 rocking, isotactic helix", ["PP"], J), (1166, "CH bending and CH3 rocking", ["PP"], J),
    (1377, "CH3 symmetric bending", ["PP"], J), (2950, "CH3 asymmetric stretch", ["PP"], J),
    (694, "aromatic ring bending, one substituent", ["PS", "ABS"], J), (1492, "aromatic ring stretch", ["PS", "ABS"], J), (1601, "aromatic ring stretch", ["PS", "ABS"], J), (3024, "aromatic C-H stretch", ["PS"], J),
    (966, "trans C=C-H bending of butadiene", ["ABS"], J), 
    (720, "aromatic ring C-H bending with the ester", ["PET"], J), (1094, "C-O stretch", ["PET"], J), (1241, "aromatic ester C-O stretch", ["PET"], J), (1713, "conjugated ester C=O stretch", ["PET"], J),
    (1255, "CH bending next to chlorine", ["PVC"], J), (1427, "CH2 bending next to chlorine", ["PVC"], J), (690, "C-Cl stretch, a broad group from 600 to 700", ["PVC"], S),
    (1538, "amide II: N-H bending and C-N stretch", ["PA"], J), (1634, "amide I: C=O stretch", ["PA"], J), (3298, "N-H stretch", ["PA"], J),
    (1141, "ester C-O-C stretch", ["PMMA"], J), (1721, "ester C=O stretch", ["PMMA"], J), (1503, "aromatic ring stretch", ["PC"], J), (1768, "carbonate C=O stretch", ["PC"], J), (1186, "C-O stretch of the carbonate", ["PC"], J),
    (1750, "lactide ester C=O stretch", ["PLA"], S), (1083, "C-O-C stretch", ["PLA"], S), (1147, "CF2 symmetric stretch", ["PTFE"], J), (1201, "CF2 asymmetric stretch", ["PTFE"], J), (1731, "urethane and ester C=O stretch", ["PU"], J),
    (873, "carbonate out-of-plane bending", ["calcite"], S), (1010, "Si-O stretch of the talc sheet", ["talc"], S), (1030, "C-O stretch of the sugar ring", ["cellulose"], S)]
RAMAN = [
    (1063, "C-C asymmetric stretch, all-trans chain", ["PE"], R), (1129, "C-C symmetric stretch, all-trans chain", ["PE"], R), (1295, "CH2 twisting", ["PE"], R), (1441, "CH2 bending", ["PE"], R),
    (399, "CH2 wagging and CH bending", ["PP"], R), (810, "CH2 rocking, crystalline helix", ["PP"], R), (841, "CH2 rocking, helix in the amorphous part", ["PP"], R), (974, "CH3 rocking", ["PP"], R), (1153, "C-C stretch", ["PP"], R), (1330, "CH2 twisting and CH bending", ["PP"], R),
    (621, "ring deformation", ["PS"], R), (1002, "aromatic ring breathing", ["PS", "ABS"], R), (1032, "ring C-H in-plane bending", ["PS", "ABS"], R), (1603, "aromatic ring stretch", ["PS", "ABS"], R),
    (1667, "C=C stretch of butadiene", ["ABS"], S),
    (858, "ring breathing with C-O", ["PET"], S), (1287, "ester C(O)-O stretch", ["PET"], R), (1614, "aromatic ring stretch", ["PET"], R), (1725, "ester C=O stretch", ["PET"], R),
    (636, "C-Cl stretch", ["PVC"], R), (695, "C-Cl stretch", ["PVC"], R),
    (889, "O-C(O)-O stretch", ["PC"], R), (1112, "C-O-C stretch", ["PC"], R), (1604, "aromatic ring stretch", ["PC"], R), (706, "ring C-H out-of-plane bending", ["PC"], R),
    (813, "C-O-C symmetric stretch", ["PMMA"], S), (1727, "ester C=O stretch", ["PMMA"], R), (874, "C-COO stretch", ["PLA"], R), (1771, "ester C=O stretch", ["PLA"], R),
    (733, "CF2 symmetric stretch", ["PTFE"], S), (1380, "CF2 asymmetric stretch", ["PTFE"], S), (1640, "amide I", ["PA"], S), (920, "C-O-C symmetric stretch", ["POM"], S), (490, "Si-O-Si symmetric stretch", ["silicone"], R),
    (1086, "carbonate symmetric stretch", ["calcite"], S)]
TABLE = {"infrared": IR, "raman": RAMAN}
TOL = {"infrared": 12., "raman": 10.}


def peak_heights(x, channel):
    """Local maxima of a processed spectrum that stand at least 3 % of the strongest band above their surroundings: (positions, heights 0 to 1)."""
    from scipy.signal import find_peaks
    ax = SPECS[channel].axis
    k, _ = find_peaks(x, prominence=.03 * x.max())
    return ax[k], x[k] / x.max()


def read(x, channel):
    """Rows of the table that this spectrum shows, strongest first."""
    p, h = peak_heights(x, channel)
    rows = []
    for w, what, cls, src in TABLE[channel]:
        d = np.abs(p - w)
        if len(d) and d.min() <= TOL[channel]:
            rows.append(dict(table_cm1=w, found_cm1=round(float(p[d.argmin()]), 0), relative_height=round(float(h[d.argmin()]), 2), assignment=what, points_to=cls))
    return sorted(rows, key=lambda r: -r["relative_height"])


def support(x, channel, label):
    """(bands of this class found, bands of this class inside the measured grid)"""
    p, _ = peak_heights(x, channel)
    ax = SPECS[channel].axis
    w = [r[0] for r in TABLE[channel] if label in r[2] and np.abs(ax - r[0]).min() <= 6]
    return sum(bool(len(p)) and np.abs(p - v).min() <= TOL[channel] for v in w), len(w)


def check(channel):
    """The table with its measured hit rate: share of specimens of the class that show the band, and of all other classes."""
    from .data import UNSEEN, load
    d, X, _ = load(channel)
    k = d.dev.to_numpy() & ~d.y.isin(UNSEEN).to_numpy()
    d, X = d[k].reset_index(drop=True), X[k]
    P = [peak_heights(x, channel)[0] for x in X]
    ax, rows = SPECS[channel].axis, []
    for w, what, cls, src in TABLE[channel]:
        if np.abs(ax - w).min() > 6:
            rows.append(dict(cm1=w, assignment=what, classes=", ".join(cls), position_from=src, note="outside the grid"))
            continue
        hit = np.array([len(p) > 0 and np.abs(p - w).min() <= TOL[channel] for p in P])
        t = pd.DataFrame(dict(hit=hit, y=d.y, s=d.source)).groupby(["y", "s"]).hit.mean().groupby("y").mean()  # every source counts equally
        inn, out = t[t.index.isin(cls)], t[~t.index.isin(cls)]
        rows.append(dict(cm1=w, assignment=what, classes=", ".join(cls), position_from=src, shown_by_class=round(inn.mean(), 2) if len(inn) else None, shown_by_others=round(out.mean(), 2),
                         also_in=", ".join(out[out > .5].index), records=int(d.y.isin(cls).sum())))
    return pd.DataFrame(rows)
