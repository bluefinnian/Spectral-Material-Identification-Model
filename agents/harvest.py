"""Harvester: one adapter per source, one schema for all of them.

usage: python -m agents.harvest [source_id ...]      (no ids = every cleared source)

Reads data/raw/<source_id>/ (written once by fetch.py, never modified) and writes corpus/<source_id>.parquet.
A source whose parquet already exists is skipped, so a rerun costs nothing; --force rebuilds a derived file.
Every record names the raw file it came from, whose URL, checksum and date are in data/manifest.jsonl and whose
licence is in data/SOURCES.md.
"""
import hashlib, io, json, re, subprocess, sys, zipfile
from pathlib import Path
import numpy as np, pandas as pd, pyarrow as pa, pyarrow.parquet as pq
from .registry import SOURCES
from .vocab import MORE, classify, grade, refine

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data/raw", ROOT / "corpus"
_fix = pd.read_csv(ROOT / "data/label_proposals.csv")  # {record: (new label or None, reason)}, worked out by ident/label_check.py
LABEL_FIXES = {r.record_id: (r.new_label if r.action == "relabel" else None, r.reason) for r in _fix.itertuples()}
MAX_POINTS = 8192  # longer curves are thinned by an integer stride; n_points_raw records the original length

F = pa.field
SCHEMA = pa.schema([
    F("record_id", pa.string()), F("material_label", pa.string()), F("material_family", pa.string()),
    F("measurement_type", pa.string()), F("axis", pa.list_(pa.float32())), F("values", pa.list_(pa.float32())),
    F("instrument", pa.string()), F("sample_id", pa.string()), F("source_id", pa.string()), F("licence_id", pa.string()),
    F("simulated_flag", pa.bool_()), F("retrieved_at", pa.string()),
    # beyond the requested columns: what is needed to read the numbers and to group splits honestly
    F("material_raw", pa.string()),       # label exactly as the source gives it
    F("label_basis", pa.string()),        # known_material | library_match | expert_assignment | relabelled | doubtful
    F("components", pa.string()),         # JSON {component: weight %} for real mixtures, else null
    F("mixture_kind", pa.string()),       # polymer_blend | filled_polymer | plastic_in_substrate | null
    F("axis_unit", pa.string()), F("value_kind", pa.string()),
    F("conditions", pa.string()),         # JSON, see schema/record.schema.json
    F("raw_file", pa.string()), F("n_points_raw", pa.int32()),
    # the state of the specimen when it was measured. Null means the source does not say, never "standard conditions".
    F("phase", pa.string()),              # semicrystalline, amorphous, melt, solution, crystal, cured network, ...
    F("form", pa.string()),               # film, fibre, powder, pellet, filament, moulded part, particle, ...
    F("solvent", pa.string()),            # solvent it was dissolved in, cast, spun or precipitated from; "none (...)" if the source says so
    F("temperature_C", pa.float32()),     # specimen temperature of a spectrum or pattern; for DSC and TGA temperature is the axis
    F("preparation", pa.string()),        # processing, thermal history, ageing
    F("paper", pa.string()),              # DOI of the paper the record belongs to
    F("grade", pa.string()),              # exact grade or polymer where the source states it (LLDPE, PA66, PBT, HIPS, ...); material_label keeps the class
])
DSC_FIELDS = ["heating_rate_K_min", "cooling_rate_K_min", "sample_mass_mg", "atmosphere", "gas_flow_ml_min", "pan_type",
              "segment", "read_from_heat", "tg_convention", "exotherm_direction"]
ADAPTERS = {}


def adapter(*ids):
    def deco(f):
        for i in ids:
            ADAPTERS[i] = f
        return f
    return deco


# ---------------------------------------------------------------- helpers
def dec(b):
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16", "replace")
    for e in ("utf-8-sig", "cp1250", "latin1"):
        try:
            return b.decode(e)
        except UnicodeDecodeError:
            pass


def num(v):
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().strip('"').replace("\xa0", "")
    if "," in s and "." not in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return np.nan


def files(sid, pat=""):
    return [p for p in sorted((RAW / sid).glob("*")) if re.search(pat, p.name, re.I)]


def members(path, pat=""):
    """(member name, bytes) for a zip, skipping macOS and editor litter."""
    z = zipfile.ZipFile(path)
    for i in z.infolist():
        if not i.is_dir() and not re.search(r"__MACOSX|\.DS_Store|checkpoint", i.filename) and re.search(pat, i.filename, re.I):
            try:
                yield i.filename, z.read(i)
            except NotImplementedError:  # Deflate64, which Python's zipfile cannot read
                yield i.filename, subprocess.run(["unzip", "-p", str(path), re.sub(r"([\[\]*?\\])", r"\\\1", i.filename)], capture_output=True, check=True).stdout


def xy(text, skip=0):
    """Two numeric columns from free text with any separator and either decimal mark."""
    rows = []
    for ln in text.splitlines()[skip:]:
        # a comma separates columns only when no tab or semicolon does; otherwise it is a decimal mark
        t = re.split(r"[;\t]" if re.search(r"[;\t]", ln.strip()) else r"(?<=\d),(?=[-+\d.eE]+$)|\s+", ln.strip())
        t = [num(x) for x in t if x.strip()]
        if len(t) >= 2 and t[0] == t[0] and t[1] == t[1]:
            rows.append(t[:2])
    a = np.array(rows, float).reshape(-1, 2)
    return a[:, 0], a[:, 1]


def table(text, sep=None):
    """Numeric rows of a delimited table; short rows are padded with NaN."""
    rows = []
    for ln in text.splitlines():
        ln = ln.strip("\r\n").strip('"')
        t = ln.split(sep) if sep else ln.split()
        v = [num(x) for x in t]
        if v and v[0] == v[0] and sum(x == x for x in v) >= 2:
            rows.append(v)
    w = max(map(len, rows), default=0)
    return np.array([r + [np.nan] * (w - len(r)) for r in rows], float).reshape(-1, w)


def netzsch(text):
    """(header dict, column names, array) of a NETZSCH Proteus text export."""
    meta, cols, sep, body = {}, [], None, []
    for ln in text.splitlines():
        if ln.startswith("##") or ln.startswith('"##'):
            ln = ln.strip('"').replace('"', "")
            sep = ";" if ";" in ln else "\t" if "\t" in ln else ","
            cols = [c.strip().lstrip("#") for c in ln.split(sep)]
        elif ln.startswith("#"):
            k, _, v = ln[1:].partition(":") if ":" in ln.split(";")[0] or ";" not in ln else ln[1:].partition(";")
            meta[k.strip().rstrip(":")] = v.strip().strip(";").strip()
        elif cols:
            body.append(ln)
    return meta, cols, table("\n".join(body), sep)


def dsc_cond(meta):
    """DSC conditions from a NETZSCH header."""
    g = next((v for k, v in meta.items() if re.match(r"PURGE 1|PURGE 2|GAS 1", k) and v), "")
    prog = meta.get("RANGE", "")
    m = re.search(r"(-?[\d.]+)\D*?/\s*(-?[\d.,]+)\s*\(?K/min\)?\s*/\s*(-?[\d.]+)", prog.replace("°C", ""))
    c = dict(sample_mass_mg=num(meta.get("SAMPLE MASS /mg", "nan")), pan_type=meta.get("TYPE OF CRUCIBLE") or None, program=prog or None,
             exotherm_direction={"-1": "down", "+1": "up", "1": "up"}.get(meta.get("EXO")))
    if m:
        a, r, b = float(m[1]), num(m[2]), float(m[3])
        c["heating_rate_K_min" if b > a else "cooling_rate_K_min"] = abs(r)
        c["segment"] = "heating" if b > a else "cooling"
    s = re.match(r"S(\d+)", meta.get("SEGMENT", ""))
    if s:
        c["program_segment"] = int(s[1])
    if g:
        c["atmosphere"] = re.split(r"[,:]", g)[0].strip().lower()
        f = re.search(r"([\d.]+)\s*ml/min", g)
        c["gas_flow_ml_min"] = float(f[1]) if f else None
    return c


def ramps(T, y, t=None, min_span=30.0, min_pts=60):
    """Split a multi-segment run into heating and cooling ramps: (direction, index array, K/min or None)."""
    T = np.asarray(T, float)
    n = max(5, len(T) // 400)
    k = np.ones(n) / n
    s = np.convolve(np.pad(T, (n // 2, n - 1 - n // 2), "edge"), k, "valid")
    d = np.gradient(s)
    thr = 0.15 * np.percentile(np.abs(d), 90)
    st = np.where(d > thr, 1, np.where(d < -thr, -1, 0))
    cut = np.flatnonzero(np.diff(st)) + 1
    for a, b in zip(np.r_[0, cut], np.r_[cut, len(st)]):
        if st[a] and b - a >= min_pts and abs(T[b - 1] - T[a]) >= min_span:
            i = np.arange(a, b)
            r = abs(np.polyfit(t[i], T[i], 1)[0]) if t is not None else None
            yield ("heating" if st[a] > 0 else "cooling"), i, r


def state(sid, sample, mtype, family, cond, phase, form, solvent, temp, prep):
    """The state columns: what the adapter read from the file first, then what the source says about all its specimens."""
    c, d = cond or {}, dict(SOURCES[sid].get("state", {}))
    d |= {field: value for rx, field, value in d.get("rules", []) if re.search(rx, sample)}
    if phase is None and mtype in ("dsc", "tga", "dsc_isothermal", "dsc_oxidation"):
        phase = d.get("phase_start")
    out = dict(phase=phase or d.get("phase"), form=form or c.get("form") or d.get("form"), solvent=solvent or d.get("solvent"),
               temperature_C=temp if temp is not None else d.get("temp"), preparation=prep or d.get("prep"), paper=SOURCES[sid].get("paper"))
    if out["phase"] is None and family == "crystalline" and mtype in ("raman", "infrared", "xrd", "reflectance") and d.get("mineral", True):
        out["phase"] = "crystal"
    if mtype in ("dsc", "tga"):
        out["temperature_C"] = None
    return out


class Sink:
    def __init__(self, sid):
        self.sid, self.s, self.rows, self.seen, self.dups = sid, SOURCES[sid], [], {}, []
        self.dates = {}
        mf = ROOT / "data/manifest.jsonl"
        for ln in mf.read_text().splitlines() if mf.exists() else []:
            d = json.loads(ln)
            if d["source_id"] == self.s.get("part_of", sid):
                self.dates[d["file"]] = d["retrieved_at"]

    def add(self, raw, mtype, x, y, *, instrument, sample, raw_file, unit, kind, label=None, comp=None, mix=None,
            basis="known_material", cond=None, simulated=False, family=None,
            phase=None, form=None, solvent=None, temp=None, prep=None):
        """raw: label as the source writes it; label: text to classify when raw is only a code; comp: {name: wt %}."""
        fn = str(raw_file).split("::")[0]
        raw = "not stated" if str(raw) == "nan" else raw
        x, y = np.asarray(x, float).ravel(), np.asarray(y, float).ravel()
        ok = np.isfinite(x) & np.isfinite(y)
        x, y = x[ok], y[ok]
        if len(x) < 20:
            return False
        if x[0] > x[-1] and mtype not in ("dsc", "dsc_isothermal", "dsc_oxidation", "tga"):
            x, y = x[::-1], y[::-1]
        n = len(x)
        if np.ptp(y) == 0:  # a constant is an export error, not a measurement
            self.dups.append(("constant signal, rejected", str(raw), str(raw_file)))
            return False
        if mtype not in ("dsc", "dsc_isothermal", "dsc_oxidation", "tga") and (np.diff(x) <= 0).any():
            x, i = np.unique(x, return_inverse=True)  # repeated positions come from axes rounded on export
            y = np.bincount(i, y) / np.bincount(i)
            cond = {**(cond or {}), "repeated_axis_values_averaged": n - len(x)}
        if mtype == "tga" and len(x) - 1 - np.argmax(x) > 0 and np.argmax(x) >= 20:  # some exports go on through the cooling, which is not a degradation curve
            e = int(np.argmax(x)) + 1
            x, y, cond = x[:e], y[:e], {**(cond or {}), "points_after_maximum_temperature_dropped": n - e}
        if mtype in ("dsc", "tga"):  # sensor noise makes the recorded temperature step back now and then; keep the points that go forward
            up = x if x[-1] >= x[0] else -x
            fwd = np.r_[True, up[1:] > np.maximum.accumulate(up)[:-1]]
            if not fwd.all() and (np.maximum.accumulate(up) - up).max() < 5:
                x, y, cond = x[fwd], y[fwd], {**(cond or {}), "backward_temperature_points_dropped": int((~fwd).sum())}
        h = hashlib.sha256(x.astype("f4").tobytes() + y.astype("f4").tobytes()).hexdigest()[:20]
        if h in self.seen:  # the same numbers published twice are one measurement
            self.dups.append((self.seen[h], str(raw), str(raw_file)))
            return False
        k = -(-n // MAX_POINTS)
        x, y = x[::k], y[::k]
        if mix:
            lab, fam = "mixture", family or "polymer"
        else:
            lab, was = classify(label or raw)
            fam = family or was
            if family and was == "polymer" and family != "polymer":  # "Cr" is not chloroprene rubber when the source says it is a metal
                lab = None
            if family == "pigment or paint" and lab == "ferrite":
                lab = None
            if not lab and fam == "crystalline":  # a mineral the source names, outside the named phases
                lab = "other crystalline"
            elif not lab and fam == "pigment or paint":
                lab = "pigment or paint"
        g = None
        if fam in ("polymer", None) and basis != "library_match" and "not confirmed" not in str(label):
            g, better = grade(raw, lab)
            if g is None and label and label != raw:
                g, better = grade(label, lab)
            if g and lab != better:  # the source's own words are more exact than the class rules
                lab, fam = better, "polymer"
        rid = f"{self.sid}:{h}"
        self.seen[h] = rid
        if rid in LABEL_FIXES:  # the spectrum shows another plastic than the source's name; that name stays in material_raw
            new, reason = LABEL_FIXES[rid]
            if new:
                lab, basis, g = classify(new)[0], "relabelled", None
            else:
                basis = "doubtful"
            cond = {**(cond or {}), "label_of_source_contradicted": reason}
        if not mix and "not confirmed" not in str(label) and (new := refine(raw, lab)):
            lab = new
        fam = MORE.get(lab, fam)
        cond = {a: (None if isinstance(b, float) and b != b else b) for a, b in (cond or {}).items()}
        if mtype == "dsc":
            cond = {**dict.fromkeys(DSC_FIELDS), **cond}
        self.rows.append(dict(
            record_id=rid, material_label=lab or "unmapped", material_family=fam or "unmapped", measurement_type=mtype,
            axis=x.astype("f4"), values=y.astype("f4"), instrument=instrument,
            sample_id=f"{self.sid}/{sample}", source_id=self.sid, licence_id=self.s["licence_id"], simulated_flag=simulated,
            retrieved_at=self.dates.get(fn, next(iter(self.dates.values()), None)), material_raw=str(raw).strip(), label_basis=basis,
            components=json.dumps(comp) if comp else None, mixture_kind=mix, axis_unit=unit, value_kind=kind,
            conditions=json.dumps(cond, default=lambda o: o.item()) if cond else None, raw_file=f"{self.sid}/{raw_file}", n_points_raw=n,
            **state(self.sid, str(sample), mtype, fam, cond, phase, form, solvent, temp, prep), grade=g))
        return True

    # shorthands used by most adapters
    def ir(self, raw, x, y, kind="absorbance", **k):
        return self.add(raw, "infrared", x, y, unit="cm-1", kind=kind, **k)

    def raman(self, raw, x, y, **k):
        return self.add(raw, "raman", x, y, unit="cm-1", kind=k.pop("kind", "intensity"), **k)

    def dsc(self, raw, T, y, kind="heat flow W/g", mtype="dsc", **k):
        return self.add(raw, mtype, T, y, unit="degC", kind=kind, **k)

    def tga(self, raw, T, y, **k):
        return self.add(raw, "tga", T, y, unit="degC", kind="mass %", **k)


def build(sid, force=False):
    out = OUT / f"{sid}.parquet"
    if out.exists() and not force:
        return pq.read_metadata(out).num_rows, "cached", []
    from . import version8
    s = Sink(sid)
    ADAPTERS[sid](s)
    version8.relabel(s.rows)
    OUT.mkdir(exist_ok=True)
    tmp = out.with_suffix(".tmp")
    pq.write_table(pa.Table.from_pylist(s.rows, SCHEMA), tmp, compression="zstd")
    tmp.rename(out)
    return len(s.rows), "built", s.dups


def main(argv):
    from . import adapters, deposits, literature, papers, simulate, gaps6, handover, version4, version5, version6, version7, version8  # noqa: F401  registers every adapter
    if (ROOT / "agents/private.py").exists():  # sources that stay out of the public repo
        from . import private  # noqa: F401
    force, ids = "--force" in argv, [a for a in argv if not a.startswith("-")]
    dup_file = ROOT / "reports/exact_duplicates.csv"
    for sid in ids or [k for k, v in SOURCES.items() if v["status"] == "cleared"]:
        if sid not in ADAPTERS:
            print(f"{sid:18s} no adapter: {SOURCES[sid].get('note', 'not a spectrum/curve source')}")
            continue
        try:
            n, how, dups = build(sid, force)
        except Exception as e:
            print(f"{sid:18s} FAILED {type(e).__name__}: {e}")
            if "--raise" in argv:
                raise
            continue
        print(f"{sid:18s} {n:6d} {how}" + (f"  ({len(dups)} exact duplicates dropped)" if dups else ""), flush=True)
        if dups:
            with open(dup_file, "a") as f:
                f.writelines(",".join('"' + str(c).replace('"', "'") + '"' for c in d) + "\n" for d in dups)


if __name__ == "__main__":
    from agents.harvest import main as run  # one module object, so adapters register where main() looks
    run(sys.argv[1:])
