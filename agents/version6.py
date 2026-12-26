"""Sources collected for version 6. RepOD refuses scripts, so the project owner downloads these sets in a browser; DOI 10.18150/<name of the zip>.

Importing this module adds the sources to the registry and their readers to the harvester.
"""
import io, re, zipfile
import numpy as np

from .harvest import adapter, files, members
from .literature import sheets
from .registry import SOURCES
from .version4 import exo, pairs

SOURCES.update({
    "hdpe_tire_carbon": dict(kind="table", licence_id="CC-BY-4.0", url="https://doi.org/10.18150/V0RYZL", status="cleared", quote="Creative Commons Attribution (CC BY)", state=dict(form="moulded part")),
    "pp_ps_hpt": dict(kind="table", licence_id="CC-BY-4.0", url="https://doi.org/10.18150/PU2SMX", status="cleared", paper="10.1021/acsmacrolett.4c00601",
                      quote="no licence in the files; the project owner read the page and reports CC BY 4.0, or CC0 1.0 for some sets"),
})
CARBON = {"G": "graphite nanoplatelets", "EG": "expandable graphite", "SH": "shungite"}


def ta_q(b):
    """(header, one column per signal) of a TA Instruments Q-series file: UTF-16 text, then rows of 32-bit floats."""
    end = b.index("OrgMethod".encode("utf-16-le"))
    end = b.index("\r\n".encode("utf-16-le"), end) + 4
    head = b[:end].decode("utf-16")
    n = int(re.search(r"Nsig (\d+)", head)[1])
    size = float(re.search(r"Size\s+([\d.]+)\s*mg", head)[1])
    for k in range(0, 400):  # the rows start after a short binary mark
        a = np.frombuffer(b[end + k:len(b) - (len(b) - end - k) % (4 * n)], "<f4").reshape(-1, n)
        w = a[:50]
        if np.isfinite(w).all() and (abs(w[:, 0]) < 5).all() and (np.diff(w[:, 0]) >= 0).all() and ((w[:, 1] > 10) & (w[:, 1] < 60)).all() and (abs(w[:, 2] / size - 1) < .1).all():
            good = np.isfinite(a).all(1) & (a[:, 1] > 0) & (a[:, 1] < 1100) & (a[:, 2] > -1) & (a[:, 2] < 2 * size)
            return head, a[good]
    raise ValueError("no rows of numbers found")


def mix_of(name):
    """rHDPE with 10 % tyre rubber is the matrix; the carbon share is of the whole."""
    m = re.match(r"(\d+)_(E?G|Sh)$", name, re.I)
    c = float(m[1]) if m else 0
    comp = {"HDPE": 90 * (100 - c) / 100, "tyre rubber": 10 * (100 - c) / 100} | ({CARBON[m[2].upper()]: c} if m else {})
    return dict(raw="recycled HDPE with tyre rubber" + (f" and {c:g} % {CARBON[m[2].upper()]}" if m else ""), comp=comp, mix="filled_polymer" if m else "polymer_blend")


@adapter("hdpe_tire_carbon")
def _(s):
    f = files(s.sid, r"zip$")[0]
    outer = zipfile.ZipFile(f)
    for part in ("DSC.zip", "TGA.zip"):
        inner = zipfile.ZipFile(io.BytesIO(outer.read(part)))
        for n in inner.namelist():
            base = n.split("/")[-1].rsplit(".", 1)[0]
            if not base or n.endswith("/"):
                continue
            w = mix_of(base)
            raw, k = w.pop("raw"), dict(sample=base, raw_file=f"{f.name}::{part}::{n}")
            if part == "DSC.zip":
                for sh, d in sheets(io.BytesIO(inner.read(n))).items():
                    if "Ramp" not in sh:
                        continue
                    T, y = pairs(d, 3, 1)
                    seg = "heating" if T[-1] > T[0] else "cooling"
                    s.dsc(raw, T, y, instrument="TA Instruments Discovery DSC 25P (HDPE/tyre rubber study)", cond=dict(segment=seg, read_from_heat=2 if seg == "heating" else None, exotherm_direction=exo(T, y, seg, lo=60, hi=160),
                          atmosphere="nitrogen", **{f"{seg}_rate_K_min": 5.0}), **{**k, "raw_file": k["raw_file"] + "#" + sh}, **w)
            else:
                head, a = ta_q(inner.read(n))
                s.tga(raw, a[:, 1], a[:, 2] / a[:20, 2].mean() * 100, instrument="TA Instruments TGA Q500 (HDPE/tyre rubber study)",
                      cond=dict(heating_rate_K_min=10.0, atmosphere="nitrogen", sample_mass_mg=float(re.search(r"Size\s+([\d.]+)", head)[1])), **k, **w)


@adapter("pp_ps_hpt")
def _(s):
    """The files are numbered; which one is the blend before and which after high-pressure torsion is not written in them."""
    f = files(s.sid, r"zip$")[0]
    k = dict(comp={"PP": 50.0, "PS": 50.0}, mix="polymer_blend", prep="melt mixed; before or after high-pressure torsion, not said in the file")
    for n, b in members(f, r"(TGA_2|WAXS_\d)\.xlsx$"):  # TG_4 holds the numbers of TGA_2 moved by 5 degrees; TGA_1 and TGA_3 are derivatives
        x, y = pairs(next(iter(sheets(io.BytesIO(b)).values())), 1)
        k2 = dict(sample=n[:-5], raw_file=f"{f.name}::{n}", **k)
        if n.startswith("WAXS"):
            s.add("PP/PS 50/50", "xrd", x, y, unit="deg 2theta", kind="intensity", instrument="Malvern Panalytical Aeris (PP/PS solid state mixing study)", cond=dict(wavelength_assumed="Cu K-alpha"), **k2)
        else:
            s.tga("PP/PS 50/50", x, y, instrument="Rigaku Thermo plus TG 8120 (PP/PS solid state mixing study)", cond=dict(heating_rate_K_min=10.0, atmosphere="nitrogen"), **k2)
