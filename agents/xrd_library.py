"""SIMULATED powder diffraction line lists for a large set of crystal structures.

usage: python -m agents.xrd_library

Writes corpus/tables/xrd_library_SIMULATED.parquet, one row per structure. No instrument measured any of these lines.
structure_basis says where the atoms come from:
  computed   relaxed with density functional theory (JARVIS-DFT). Its cells are typically about 1 % off the measured ones, so lines are shifted.
  measured   refined from a diffraction experiment (Crystallography Open Database, opXRD, and nylons 6, 66 and 610 from two papers).
intensity is |F|^2 summed over the equivalent reflections, times the Lorentz-polarisation factor, divided by the squared cell volume. It is not
scaled per pattern, so the lines of two phases can be compared for equal volumes of powder. Thermal motion and absorption are left out.
"""
import json, re, shutil, warnings
from concurrent.futures import ProcessPoolExecutor
from importlib.metadata import version
from itertools import batched

import numpy as np, pandas as pd, pyarrow as pa, pyarrow.compute, pyarrow.parquet as pq

from .harvest import OUT, RAW, files

RADIATION, WAVELENGTH = "Cu K-alpha", 1.54184
RANGE = (5, 90)
KEEP = 0.002      # lines weaker than this share of the strongest are left out
MAX_ATOMS = 80
MAX_CIF_ATOMS = 800
MAX_LISTED = 5000  # atoms in an opXRD cell; three giant frameworks go past it and need more memory than a laptop has
MAX_EHULL = 0.1   # eV/atom above the most stable mixture: further up a structure is unlikely to exist


CALCULATOR = f"SIMULATED (pymatgen {version('pymatgen')} XRDCalculator)"
CHUNK = 4000


def families(hkls):
    """What pymatgen's get_unique_families returns, without comparing every pair: planes are one family when their sorted absolute indices agree."""
    g = {}
    for h in hkls:
        g.setdefault(tuple(sorted(map(abs, h))), []).append(h)
    return {max(v): len(v) for v in g.values()}


def lines(job):
    """One library row from (metadata, lattice matrix, species, fractional coordinates)."""
    from pymatgen.analysis.diffraction import xrd
    from pymatgen.analysis.diffraction.xrd import XRDCalculator
    xrd.get_unique_families = families
    from pymatgen.core import Structure
    from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
    meta, cell, species, xyz = job
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            s = Structure(cell, species, xyz)
            sg = SpacegroupAnalyzer(s, symprec=0.05)
            s = sg.get_conventional_standard_structure()
            p = XRDCalculator(wavelength=WAVELENGTH).get_pattern(s, scaled=False, two_theta_range=RANGE)
            number, system = sg.get_space_group_number(), sg.get_crystal_system()
    except Exception as e:
        return dict(meta, error=f"{type(e).__name__}: {e}"[:120])
    y = np.asarray(p.y) / s.volume ** 2
    if not len(y) or not np.isfinite(y).all():
        return dict(meta, error="no lines in range")
    k = y >= KEEP * y.max()
    a, b, c, al, be, ga = s.lattice.parameters
    hkl = [h for h, q in zip(p.hkls, k) if q]
    return dict(meta, formula=s.composition.reduced_formula, elements=" ".join(sorted(e.symbol for e in s.composition.elements)), crystal_system=system, space_group=number,
                a=a, b=b, c=c, alpha=al, beta=be, gamma=ga, volume=s.volume, density=float(s.density), radiation=RADIATION, wavelength_A=WAVELENGTH,
                two_theta=np.float32(np.asarray(p.x)[k]), d=np.float32(np.asarray(p.d_hkls)[k]), intensity=np.float32(y[k]),
                hkl=[" + ".join("(" + " ".join(map(str, q["hkl"])) + ")" for q in h) for h in hkl], multiplicity=[int(sum(q["multiplicity"] for q in h)) for h in hkl],
                simulated=True, calculator=CALCULATOR, error=None)


def jarvis():
    """JARVIS-DFT structures that are near the stability limit or carry an ICSD number (made by someone)."""
    import zipfile
    z = zipfile.ZipFile(files("jarvis")[0])
    for r in json.loads(z.read(z.namelist()[0])):
        known = str(r.get("icsd") or "na") not in ("na", "", "[]")
        e = float(r["ehull"]) if r.get("ehull") not in (None, "na") else np.inf
        a = r["atoms"]
        if (known or e <= MAX_EHULL) and len(a["elements"]) <= MAX_ATOMS:
            xyz = np.asarray(a["coords"], float)
            if a["cartesian"]:
                xyz = xyz @ np.linalg.inv(np.asarray(a["lattice_mat"], float))
            yield (dict(id=r["jid"], source_id="jarvis", structure_basis="computed", phase=r["formula"], ehull_eV_atom=e if e < np.inf else None, has_icsd_number=known, space_group_given=int(r["spg_number"])),
                   a["lattice_mat"], [e.strip() for e in a["elements"]], xyz)


def parse_cif(text):
    from pymatgen.io.cif import CifParser
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        s = CifParser.from_str(text, occupancy_tolerance=1.05).parse_structures(primitive=False)[0]
    if len(s) > MAX_CIF_ATOMS:
        raise ValueError(f"{len(s)} atoms")
    return s.lattice.matrix, [x.species for x in s], s.frac_coords


def from_cif(job):
    meta, text = job
    try:
        return lines((meta, *parse_cif(text)))
    except Exception as e:
        return dict(meta, error=f"{type(e).__name__}: {e}"[:120])


def meta(i, sid, basis, phase):
    return dict(id=str(i), source_id=sid, structure_basis=basis, phase=phase, ehull_eV_atom=None, has_icsd_number=None, space_group_given=None)


def cod():
    """Measured structures: the ones fetched singly for version 1, then the inorganic part of the full snapshot."""
    from .registry import COD_IDS, XRD_PHASES
    for f in files("cod", r"cif$"):
        yield meta(f.stem, "cod", "measured", COD_IDS.get(f.stem)), f.read_text(errors="replace")
    t = pd.read_parquet(files("cod_snapshot", r"parquet$")[0])
    for r in t[~t.file.astype(str).isin(COD_IDS)].itertuples():
        name = XRD_PHASES.get(str(r.file)) or next((str(q).strip() for q in (r.mineral, r.commonname, r.chemname) if isinstance(q, str) and q.strip() and len(q) < 80), None)
        yield meta(r.file, "cod_snapshot", "measured", name), r.cif_text


def polymers():
    """Common polymer crystals of Huan et al. 2016, relaxed with density functional theory."""
    import tarfile
    for m in (t := tarfile.open(files("huan_2016", r"tgz$")[0])).getmembers():
        if m.name.endswith(".cif"):
            c = t.extractfile(m).read().decode(errors="replace")
            if re.search(r"Class:\s+common_polymer_crystal", c):
                n = re.search(r"Label:\s+(\S+)", c)[1]
                yield meta(m.name[-8:-4], "huan_2016", "computed", POLYMER_NAMES.get(n, n)), c


POLYMER_NAMES = {"p-ethylene": "PE", "isotactic_propylene": "isotactic PP", "syndiotactic-polypropylene": "syndiotactic PP", "polyethylene_terephthalate": "PET", "p-tetramethylene-terephthalate": "PBT",
                 "p-oxymethylene": "POM", "p-ethylene-oxide": "PEO", "p-caprolactone": "polycaprolactone", "p-vinylidene-fluoride_PVDF-beta": "PVDF beta", "p-vinylidene-fluoride_PVDF-delta": "PVDF delta",
                 "p-vinyl-fluoride": "poly(vinyl fluoride)", "p-phenylene-sulfide": "PPS", "p-phenylene-oxide": "poly(phenylene oxide)", "poly_acrylonitrile": "PAN", "clath-syndio-polystyrene": "syndiotactic PS (clathrate)",
                 "cellulose": "cellulose I beta", "p-tetrafluoroethylene-alt-ethylene": "ETFE", "p-p-xylylene": "poly(p-xylylene)", "p-ethylene-adipate": "poly(ethylene adipate)", "p-ethylene-suberate": "poly(ethylene suberate)"}


def opxrd():
    """Measured structures that belong to the measured CNRS patterns of opXRD: the answers to those patterns, so they carry the pattern's number."""
    import zipfile
    from pymatgen.core import Composition
    from .deposits import basis_formula
    z = zipfile.ZipFile(files("opxrd", r"zip$")[0])
    for n in sorted(z.namelist()):
        if not re.search(r"(CNRS|HKUST-A)/pattern_\d+\.json$", n):
            continue
        for k, p in enumerate(json.loads(json.loads(z.read(n))["label"])["phases"]):
            p = json.loads(p)
            if p["basis"] and p["lattice"]:
                at = [json.loads(a) for a in json.loads(p["basis"])]
                sp = [Composition({re.match(r"[A-Z][a-z]?", a["symbol"])[0]: a["occupancy"] or 1}) for a in at]
                xyz = [[a["x"], a["y"], a["z"]] for a in at]
                yield (meta(f"{n.split('/')[-2]}-{n.split('/')[-1][:-5]}" + (f"-{k}" if k else ""), "opxrd", "measured", basis_formula(p["basis"])), [float(v) for v in re.findall(r"[-\d.eE]+", p["lattice"])[:6]], sp, xyz)


def papers():
    """Measured polymer crystals whose atom positions were copied from tables in papers into data/polymer_structures.csv. Those papers list no hydrogens:
    they are added at their usual distances (C-H 1.09, N-H 1.01 angstrom) and tetrahedral angle."""
    from pymatgen.core import Lattice, Structure
    from .harvest import ROOT
    for name, g in pd.read_csv(ROOT / "data/polymer_structures.csv").groupby("structure", sort=False):
        r = g.iloc[0]
        cell = Lattice.from_parameters(r.a, r.b, r.c, r.alpha, r.beta, r.gamma)
        image = {"P-1": lambda q: -q, "P2_1": lambda q: q * [-1, 1, -1] + [0, 0.5, 0]}[r.space_group]
        xyz, el, nh = [], [], []
        for q in g.itertuples():
            a = q.atoms.split()
            for v in (np.array([q.x, q.y, q.z]), image(np.array([q.x, q.y, q.z]))):
                xyz.append(v), el.append(a[0]), nh.append(len(a) - 1)
        s, h = Structure(cell, el, xyz), []
        for i, k in enumerate(nh):
            if k:
                u = [n.coords - s[i].coords for n in sorted(s.get_neighbors(s[i], 2.0), key=lambda n: n.nn_distance) if n.specie.symbol != "O"][:2]
                u = [w / np.linalg.norm(w) for w in u]
                out, side = -(u[0] + u[1]), np.cross(*u)
                out, side = out / np.linalg.norm(out), side / np.linalg.norm(side)
                h += [s[i].coords + 1.01 * out] if k == 1 else [s[i].coords + 1.09 * (0.578 * out + e * 0.816 * side) for e in (1, -1)]
        yield (meta(name, "paper_structures", "measured", f"{r.phase} {r.polymorph}"), cell.matrix, el + ["H"] * len(h), np.vstack([xyz, cell.get_fractional_coords(h)]))


def run(job):
    """Any job kind to a row."""
    if len(job) == 2:
        return from_cif(job)
    m, cell, sp, xyz = job
    if len(sp) > MAX_LISTED:
        return dict(m, error="more atoms than MAX_LISTED")
    if len(cell) == 6:
        from pymatgen.core import Lattice, Structure
        s = Structure(Lattice.from_parameters(*cell), sp, xyz)
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                s.merge_sites(0.01, mode="sum")  # atoms that share a site are listed one by one
        except Exception as e:
            return dict(m, error=f"{type(e).__name__}: {e}"[:120])
        cell, sp, xyz = s.lattice.matrix, [x.species for x in s], s.frac_coords
    return lines((m, cell, sp, xyz))


def main():
    jobs = [*jarvis(), *cod(), *polymers(), *papers(), *opxrd()]
    print(len(jobs), "structures", flush=True)
    # Finished chunks are kept on disk, so a run that is stopped goes on where it was. A new set of workers per chunk keeps memory flat.
    parts = OUT / "tables/xrd_library_parts"
    parts.mkdir(parents=True, exist_ok=True)
    out, bad = [], []
    for i, chunk in enumerate(batched(jobs, CHUNK)):
        f = parts / f"{i:03d}.parquet"
        if not f.exists():
            with ProcessPoolExecutor() as ex:
                pd.DataFrame(ex.map(run, chunk, chunksize=20)).to_parquet(f.with_suffix(".tmp"), compression="zstd", index=False)
            f.with_suffix(".tmp").rename(f)
        t = pq.read_table(f)
        bad += [e for e in t["error"].to_pylist() if e]
        out.append(t.filter(pa.compute.is_null(t["error"])).drop_columns("error"))
        print(min((i + 1) * CHUNK, len(jobs)), flush=True)
    print(len(bad), "left out:", pd.Series(bad, dtype=str).str.slice(0, 60).value_counts().head(8).to_dict())
    t = pa.concat_tables(out, promote_options="permissive").replace_schema_metadata(None)
    t = t.set_column(t.column_names.index("phase"), "phase", pa.compute.coalesce(t["phase"].cast(pa.string()), t["formula"].cast(pa.string())))
    t = t.add_column(0, "library_id", pa.compute.binary_join_element_wise(t["source_id"].cast(pa.string()), t["id"].cast(pa.string()), ":"))
    for c in ("space_group", "space_group_given"):  # empty in the rows that failed, which made them floats
        t = t.set_column(t.column_names.index(c), c, t[c].cast(pa.int16()))
    pq.write_table(t, OUT / "tables/xrd_library_SIMULATED.parquet", compression="zstd")
    shutil.rmtree(parts)
    d = t.select(["source_id", "structure_basis", "crystal_system"]).to_pandas()
    print(len(d), d.groupby(["source_id", "structure_basis"]).size().to_dict(), d.crystal_system.value_counts().to_dict())


if __name__ == "__main__":
    main()
