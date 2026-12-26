"""Elements from a raw EDS spectrum, for the measurements that need them: powder diffraction, EBSD and the questions an image can settle.

  python -m ident.identify --powder pattern.xy --eds spot.msa

The finder is agents/eds.py. On our reference spectra it finds nine elements in ten and gives about one material in five a wrong one, so its result is passed on in two parts:
  sure    at least 5 % by weight, a peak that holds at least 0.5 % of all counts, and not hidden near a stronger element's line. A phase must contain all of these.
  maybe   everything weaker, and the light elements that EDS sees badly or not at all (H, Li, Be, B, C, N, O, F). A phase may contain these.
  unseen  metals whose usable lines need more voltage than the beam had: at 5 kV titanium to copper and barium. They are not judged, so a phase may contain these too.
The amounts are standardless estimates and are not used to name an alloy grade: no EDS spectrum of a known alloy at a useful voltage was there to test that.
Score: reports/microscope.md
"""
import re
from pathlib import Path

import numpy as np

LIGHT = ("H", "Li", "Be", "B", "C", "N", "O", "F")
SURE = 5.            # wt %. Under it, false elements are common
NEAR = .07           # keV: two lines closer than this are one peak to the detector (its width is 70 to 130 eV)
PEAK = .005          # share of all counts in the main peak, background taken off. Set on one laboratory instrument's spectra, tested on another's
RIVAL = 300          # an element that would fill the same peak three times over: the two can't be told apart, sodium and zinc below 10 kV above all
KV = 20.             # assumed when the file doesn't say


def read(path):
    """(counts in 10 eV channels from 0 keV, beam voltage in kV or None). EMSA/MSA files, or two columns with energy (keV or eV) and counts."""
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    head = {k.strip().upper(): v.strip() for k, v in re.findall(r"^#+([^:\n]+):(.*)$", text, re.M)}
    body = [[float(v) for v in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", line)] for line in text.splitlines() if line.strip() and line.strip()[0] in "+-.0123456789"]
    if head.get("DATATYPE", "").upper().startswith("Y"):         # counts only, any number per line
        y = np.array([v for row in body for v in row]); n = int(float(head.get("NPOINTS", len(y)))); y = y[:n]
        x = float(head.get("OFFSET") or 0) + float(head["XPERCHAN"]) * np.arange(len(y))
    else:
        rows = [r[:2] for r in body if len(r) >= 2]
        x, y = np.array(rows).T if rows else (np.zeros(0), np.zeros(0))
    if len(x) < 200:
        raise ValueError(f"{path}: found {len(x)} channels, an EDS spectrum has at least 200")
    if head.get("XUNITS", "").strip().lower() == "ev" or not head.get("XUNITS") and x[-1] > 100:
        x = x / 1000
    from agents.eds import EV
    step = float(np.median(np.diff(x))); total = np.r_[0, np.cumsum(np.clip(y, 0, None))]          # counts up to each channel's upper edge
    edges = np.arange(0, 40000 + EV, EV) / 1000 - EV / 2000
    b = np.diff(np.interp(edges, np.r_[x - step / 2, x[-1] + step / 2], total))
    kv = float(head["BEAMKV"]) if re.fullmatch(r"[\d.]+", head.get("BEAMKV", "")) and float(head["BEAMKV"]) > 0 else None
    return b[:int(min(x[-1], 40) * 1000 / EV) + 1], kv


def main_line(el, kv):
    from agents.eds import efficiency, lines
    q = [v for v in lines(el, kv) if .95 < v[0] < .9 * kv]
    return max(q, key=lambda v: v[1] * efficiency(v[0]))[0] if q else None


def unseen(kv):
    """Elements the finder looks for but can't find at this voltage: what it may use of them is under 5 % of their strongest line (which lies below 0.95 keV, where it doesn't look)."""
    from agents.eds import WIDER, efficiency, lines
    out = []
    for el in WIDER:
        q = [(e, s * efficiency(e)) for e, s, _ in lines(el, kv)]
        if max((s for e, s in q if .95 < e < .9 * kv), default=0) <= .05 * max((s for _, s in q), default=0):
            out.append(el)
    return out


def peak_share(y, e):
    """Counts in the peak at e keV above the background beside it, as a share of the whole spectrum above 0.15 keV. `y` has 10 eV channels."""
    from agents.eds import EV, fwhm
    c = int(round(e * 1000 / EV)); w = max(int(1.1 * fwhm(e) / EV), 4); peak = y[max(c - w, 0):c + w + 1]
    beside = np.r_[y[max(c - 3 * w, 0):max(c - 2 * w + 1, 0)], y[c + 2 * w:c + 3 * w + 1]]
    return max(peak.sum() - (np.median(beside) if len(beside) else 0) * len(peak), 0) / max(y[15:].sum(), 1)


def split(found, doubtful, kv, y):
    """(sure, maybe) from the weights and the hidden elements that agents.eds returns, and the spectrum they came from. A heavy weight on a tiny peak is how most false elements look."""
    sure, maybe = [], []
    for el, w in sorted(found.items(), key=lambda q: -q[1]):
        e = main_line(el, kv)
        near = [s for s in sure if e and abs(main_line(s, kv) - e) < NEAR] + [d for d, share in doubtful.items() if share >= RIVAL and e and abs((main_line(d, kv) or 99) - e) < NEAR]
        (maybe if w < SURE or near or not e or peak_share(y, e) < PEAK else sure).append(el)
    return sure, maybe + [e for e in doubtful if e not in maybe and e not in sure]


def identify(path, kv=None):
    """dict(sure, maybe, unseen, weight_percent, beam_kV, beam_assumed)."""
    from agents.eds import WIDER, identify_and_quantify
    y, said = read(path); e0 = kv or said or KV
    if y.sum() < 1000:
        raise ValueError(f"{path}: only {y.sum():.0f} counts, too few to find elements in")
    found, doubtful, _ = identify_and_quantify(y, e0=e0, fit_detector=True, elements=WIDER)
    sure, maybe = split(found, doubtful, e0, y)
    return dict(sure=sure, maybe=maybe, unseen=[e for e in unseen(e0) if e not in found and e not in doubtful], weight_percent={k: round(v, 1) for k, v in found.items()}, beam_kV=e0, beam_assumed=not (kv or said))


def show(r):
    L = ["eds: " + (", ".join(r["sure"]) or "no element is sure") + (f"; perhaps {', '.join(r['maybe'])}" if r["maybe"] else "") + (f"; not used: {r['ignored']}" if r.get("ignored") else "")]
    L.append("  Light elements such as C, N and O are not judged. A phase must hold the sure elements and may hold the others. Check a surprising one by eye.")
    if r["unseen"]:
        L.append(f"  Not judged at {r['beam_kV']:g} kV: {', '.join(r['unseen'])}. Measure at 15 to 20 kV to see them, or give --elements.")
    L.append("  Not looked for at any voltage: rare earths, Hf, Re, Ru, Ir, Rb, Cs, I, Tl, Th, U and other rare elements. If one may be there, give --elements.")
    if r["beam_assumed"]:
        L.append(f"  The file gives no beam voltage, so {KV:g} kV was assumed. Give --eds-kv.")
    return "\n".join(L)
