"""Sources collected for version 7.

pa6_pet_edmond: Edmond (Max Planck) refuses scripts, so the project owner downloaded it in a browser. S05_csv.zip is the deposit's S05 without its PDFs.
"""
import io
import pandas as pd

from .harvest import adapter, files, members
from .registry import SOURCES

SOURCES["pa6_pet_edmond"] = dict(kind="table", licence_id="CC-BY-4.0", url="https://doi.org/10.17617/3.MEFXPY", status="cleared", paper="10.1021/acs.iecr.5c04861", quote="Licenses/restrictions placed on the data: CC BY 4.0",
                                 authors=["Ruben Goldhahn", "Kai Sundmacher"], laboratory="Max Planck Institute for Dynamics of Complex Technical Systems, Magdeburg")


@adapter("pa6_pet_edmond")
def _(s):
    """Only the runs of polymer without solvent (first sheet of S03 and S04). A file holds the first cooling and the second heating, both at 10 K/min."""
    curves = {n.split("/")[-1][:-4]: b for f in files(s.sid, "S05_csv.zip$") for n, b in members(f, r"csv$")}
    for f, polymer in ((files(s.sid, "S03")[0], "PA6"), (files(s.sid, "S04")[0], "PET")):
        d = pd.read_excel(f, sheet_name=polymer, header=None, engine="calamine")
        head = list(d.iloc[2])
        note = head.index("Comment") if "Comment" in head else None
        for r in d.iloc[3:].itertuples(index=False):
            name, mass = r[0], r[1]
            if name not in curves or not mass:  # blank lines and the empty crucible
                continue
            comment = "" if note is None or r[note] != r[note] else str(r[note]).replace("\n", " ").strip()
            raw = f"{polymer} powder"
            if "Filament" in comment:
                raw = "PA6 filament (Spectrum Nylon Filament)"
            elif comment == "rPA6":
                raw = "PA6, recovered from solution (rPA6)"
            a = pd.read_csv(io.BytesIO(curves[name]), skiprows=2, header=None, names=["T", "heating", "cooling"], encoding="latin1").astype(float)
            for seg in ("heating", "cooling"):
                g = a.dropna(subset=seg)
                x, y = g["T"].to_numpy(), g[seg].to_numpy() / mass  # mW per mg is W/g
                keep = slice(None) if seg == "heating" else slice(None, None, -1)
                c = {"segment": seg, f"{seg}_rate_K_min": 10, "exotherm_direction": "up", "atmosphere": "nitrogen, 30 mL/min", "sample_mass_mg": float(mass), "crucible": "sealed high-pressure steel"}
                if seg == "heating":
                    c["read_from_heat"] = 2
                s.dsc(raw, x[keep], y[keep], label=polymer, family="polymer", instrument="Mettler Toledo DSC3+", sample=name, raw_file=f"S05_csv.zip/{name}.csv#{seg}", prep=comment or None, cond=c)
    d = pd.read_excel(files(s.sid, "S07")[0], header=None, engine="calamine")
    x = d.iloc[2:, 0].astype(float).to_numpy()
    for j in (1, 2, 3):
        n = d.iloc[0, j]
        polymer = "PET" if n == "PETp" else "PA6"
        s.add("PA6, recovered from solution (rPA6)" if n == "rPA6" else f"{polymer} powder", "xrd", x, d.iloc[2:, j].astype(float).to_numpy(), unit="deg 2theta", kind="counts", label=polymer, family="polymer",
              instrument="diffractometer, model not stated (Magdeburg)", sample=n, raw_file=f"S07_XRD.ods#{n}", cond=dict(wavelength_A=1.5406, scan="coupled 2theta/theta"))
