"""Names for minerals from one infrared or Raman spectrum: the comparison behind the shortlist of ident/names.py.

Plastics and minerals ask for different things. A mineral has few and broad bands, many of them below 650 cm-1 (infrared) or 200 cm-1 (Raman), its strong bands change
height with the way the crystals lie, and Raman instruments differ by a few wavenumbers. So, for minerals only:
  the curve starts at 400 (infrared) or 100 cm-1 (Raman) where the instrument reached that far,
  the square root of the intensity is compared, which keeps one strong band from deciding alone,
  the mean of two likenesses counts, that of the curves and that of their first derivatives,
  a Raman curve may slide by up to 8 cm-1, at .01 per 4 cm-1.
In infrared the result is averaged with the comparison used for plastics; in Raman it replaces it.

All of this was chosen on half of the mineral names (chosen_on) and then scored on the other half: results/names_summary.csv has both.
"""
import hashlib

import numpy as np

from .preprocess import Spec, derivative, process

SPEC = {"infrared": Spec(400, 3700, 6., gaps=((1850, 2700),), lam=1e4), "raman": Spec(100, 1850, 4., lam=1e4, spikes=True)}
SLIDE = {"infrared": 0, "raman": 2}         # grid points
COST = .01                                  # per grid point of slide
WITH_OLD = {"infrared": .5, "raman": 0.}    # weight of the comparison used for plastics
OVERLAP = .5                                # share of the query's points a curve on file has to cover

# One substance under several names: a mineral, its pigment, its formula, its varieties. Written from their chemistry, not from any score.
ONE = {"barium sulphate": "barite", "Ba1 H2 O2": "barium hydroxide", "cerusite": "cerussite", "lead white": "hydrocerussite", "lapislazuli": "lazurite", "lapis lazuli": "lazurite", "ultramarine blue": "lazurite", "red lead": "minium", "zinc white": "zincite", "zinc oxide": "zincite",
       "TiO2 anatase": "anatase", "Mo1 S2": "molybdenite", "MoS2": "molybdenite", "saltpeter": "potassium nitrate", "nitratine": "sodium nitrate", "C1 Li2 O3": "lithium carbonate", "blue bice": "azurite", "malachite synthetic": "malachite", "calcite blue": "calcite", "calcite green": "calcite", "calcite cobaltocalcite": "calcite",
       "sodium sulphate": "thenardite", "barium carbonate": "witherite", "potassium sulphate": "arcanite", "lead sulphate": "anglesite", "topaze": "topaz", "giobertite": "magnesite", "francolite": "apatite", "psilomelane": "romanechite", "chromium oxide": "eskolaite", "chrome yellow": "crocoite", "Cu2 O1": "cuprite",
       "phlogopite black": "phlogopite", "phlogopite white": "phlogopite", "chalcedony": "quartz", "chalcedony milty": "quartz", "prochlorite": "chlorite", "clinochlore": "chlorite", "penina": "chlorite", "variscite utahite": "variscite", "jade nephrite": "actinolite", "pericline": "albite", "adularia": "orthoclase", "amazonite": "microcline",
       "lead tin yellow": "lead-tin yellow", "indigo synthetic": "indigo", "indigo, natural": "indigo", "indigotine blue": "indigo", "buckthorn berries": "buckthorn", "carmine red": "carmine", "pyroxène": "pyroxene", "hémimorphite": "hemimorphite", "hauÿne": "hauyne", "vsuvianite": "vesuvianite", "tetraedrite": "tetrahedrite", "titanite sphene": "titanite",
       "burnt umber sennelier": "burnt umber", "aerinita": "aerinite", "geyserite": "opal", "fuchsite": "muscovite", "hydroxyapatite / calcium phosphate": "apatite", "caput mortuum reddish": "hematite", "caput mortuum violet": "hematite", "english red": "hematite", "english red light": "hematite", "venetian red": "hematite", "indian red": "hematite", "pompei red": "hematite", "mars black": "magnetite"}
_ONE = {k.lower(): v for k, v in ONE.items()}


def one_name(name):
    """The name a material is listed under."""
    s = str(name).strip()
    if s.lower().startswith("azurite-"):
        return "azurite"
    if s.lower().startswith("calcium hydroxide recovered"):
        return "portlandite"
    return _ONE.get(s.lower(), s)


def chosen_on(name):
    """True for the half of the names the comparison was chosen on. The other half was only scored."""
    return int(hashlib.md5(one_name(name).lower().encode()).hexdigest(), 16) % 2 == 0


def curve(x, y, channel, kind=""):
    """(square root of the prepared curve, mask), or None when the spectrum covers too little."""
    try:
        v, m = process(x, y, channel, kind, SPEC[channel])
    except ValueError:
        return None
    return np.sqrt(v).astype("f4"), m


def curves(records, channel):
    """The same for many (x, y, kind), a curve that covers too little is all masked."""
    n = len(SPEC[channel].axis)
    c = [curve(x, y, channel, k) or (np.zeros(n, "f4"), np.zeros(n, bool)) for x, y, k in records]
    return np.stack([a for a, _ in c]), np.stack([b for _, b in c])


def _alike(F, E, G, H, centred):
    """Correlation over shared points of every row of F with every row of G; -1 where too few points are shared."""
    F, G, e, h = F.astype("f8"), G.astype("f8"), E.astype("f8"), H.astype("f8")
    n, fg, ff, gg = e @ h.T, F @ G.T, F ** 2 @ h.T, e @ (G ** 2).T
    with np.errstate(all="ignore"):
        if centred:
            a, b = F @ h.T, e @ G.T
            fg, ff, gg = fg - a * b / n, ff - a ** 2 / n, gg - b ** 2 / n
        c = fg / np.sqrt(ff * gg)
    return np.where(np.isfinite(c) & (n >= OVERLAP * np.maximum(e.sum(1)[:, None], 1)), c, -1)


def likeness(S, M, T, N, channel):
    """Every query (S, M) against every curve on file (T, N)."""
    total = 0
    for A, E, B, H, centred in ((*derivative(S, M), *derivative(T, N), False), (S, M, T, N, True)):
        total = total + np.max([_alike(A, E, np.roll(B, k, 1), np.roll(H, k, 1), centred) - COST * abs(k) for k in range(-SLIDE[channel], SLIDE[channel] + 1)], axis=0)
    return total / 2
