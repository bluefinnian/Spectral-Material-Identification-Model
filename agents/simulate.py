"""SIMULATED powder diffraction patterns: pymatgen XRDCalculator, Cu K-alpha, from COD crystal structures.

Every record carries simulated_flag=True and an instrument name that starts with "SIMULATED".
"""
import re
import warnings
from importlib.metadata import version

import numpy as np

from .harvest import adapter, files
from .registry import COD_IDS

GRID = np.arange(10, 90.001, 0.02)
INSTRUMENT = f"SIMULATED (pymatgen {version('pymatgen')} XRDCalculator)"


def profile(two_theta, intensity, fwhm=0.15):
    """Sum of pseudo-Voigt lines (half Gaussian, half Lorentzian) on GRID, scaled to 100."""
    d = (GRID[:, None] - np.asarray(two_theta)[None, :]) / (fwhm / 2)
    y = (0.5 * np.exp(-np.log(2) * d ** 2) + 0.5 / (1 + d ** 2)) @ np.asarray(intensity)
    return 100 * y / y.max()


def pattern(structure):
    from pymatgen.analysis.diffraction.xrd import XRDCalculator
    p = XRDCalculator(wavelength="CuKa").get_pattern(structure, two_theta_range=(8, 92))
    return p.x, p.y


def add_pattern(s, phase, structure, **k):
    x, i = pattern(structure)
    cond = dict(cell_angstrom=[round(v, 4) for v in structure.lattice.abc], line_shape="pseudo-Voigt, FWHM 0.15 deg",
                peaks_2theta=[round(float(v), 3) for v in x[np.argsort(-i)][:10]], **k.pop("cond"))
    s.add(phase, "xrd", GRID, profile(x, i), unit="deg 2theta (Cu K-alpha)", kind="simulated intensity, max 100", simulated=True,
          instrument=INSTRUMENT, basis="crystal_structure", cond=cond, **k)


@adapter("cod")
def _(s):
    from pymatgen.io.cif import CifParser
    for f in files(s.sid, r"cif$"):
        text = f.read_text(errors="replace")
        t = re.search(r"_(?:cell_measurement|diffrn_ambient)_temperature\s+([\d.]+)", text)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            st = CifParser.from_str(text, occupancy_tolerance=1.05).parse_structures(primitive=False)[0]
        add_pattern(s, COD_IDS[f.stem], st, sample=f"cod-{f.stem}", raw_file=f.name, cond=dict(cod_id=f.stem, temperature_K=float(t[1]) if t else None))


@adapter("pe_cell")
def _(s):
    """Polyethylene is not in COD. The cell and space group are published (300 K, deuterated HDPE); the two free carbon coordinates
    are not printed there, so they are built from chain geometry: planar zigzag, C-C 1.53 angstrom, setting angle 45 degrees. Peak
    positions follow from the published cell alone. The relative heights also depend on the assumed setting angle."""
    from pymatgen.core import Lattice, Structure
    a, b, c, bond, setting = 7.417, 4.945, 2.550, 1.53, np.radians(45)
    r = np.sqrt(bond ** 2 - (c / 2) ** 2) / 2  # distance of each carbon from the chain axis
    x, y = r * np.cos(setting) / a, r * np.sin(setting) / b
    carbons = [[x, y, .25], [-x, -y, .75], [.5 - x, .5 + y, .75], [.5 + x, .5 - y, .25]]
    add_pattern(s, "PE (grade not stated)", Structure(Lattice.orthorhombic(a, b, c), ["C"] * 4, carbons), sample="pe-tashiro-300K",
                raw_file="cell parameters typed from the paper", cond=dict(temperature_K=300, hydrogens="left out", setting_angle_deg=45))
