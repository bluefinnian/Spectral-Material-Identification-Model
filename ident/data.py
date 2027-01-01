"""Load one spectral channel with its census split. Every record is preprocessed by preprocess.process and by nothing else."""
import dataclasses, functools, hashlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np, pandas as pd, pyarrow.parquet as pq

from agents.harvest import OUT, ROOT
from agents.splits import MERGE

from .preprocess import SPECS, process

CACHE = ROOT / "cache"
CEMENT = "hydrated cement paste, mortar or concrete"
KERATIN = "keratin (wool, hair, feather)"
TOO_SHORT = {"infrared": ("wood_beech_oak",)}
# Measured another way: thermal emission dips where absorption peaks, and external reflection has bands shaped like a derivative. Neither can be compared with an absorption spectrum.
OTHER_WAY = {"infrared": ("bed_minerals", "pmc_9824361")}
# Sources that measured each specimen many times: this many curves of a specimen are kept, evenly spaced over the file, so that repeats do not pass for evidence.
REPEATS = {"nrel_dsc": 6, "uftir_tamu": 4, "coating_latex_dsc": 2}
# Grab-bags of many substances. They are never trained as a class: they serve as materials the identifier has not seen.
UNSEEN = {"other polymer", "other crystalline", "pigment or paint"}

# The materials of the first five corpus versions that are taught wherever a channel has records of them.
ALWAYS = {"ABS", "PA", "PC", "PE", "PET", "PLA", "PMMA", "POM", "PP", "PS", "PTFE", "PU", "PVC", "calcite", "cellulose", "epoxy", "iron oxide", "quartz", "silicone", "silk", "talc"}
# Corpus version 6 named 121 more classes and version 7 another 27. CANDIDATES are those a channel has at least 5 records of from at least 2 laboratories in its development part. ident/teach.py leaves each
# laboratory out in turn and says which are recognised in a laboratory the training had not seen: those are taught (TEACH). The others took spectra away from known materials
# without being found themselves, so they are looked up by name in ident/names.py and count as materials the identifier has not been taught.
CANDIDATES = {"infrared": ("wood", KERATIN, "natural rubber or polyisoprene", "tyre rubber", "oil paint", "acrylic coating", "lignin", "collagen or gelatin", "wax or natural resin",
                           "hydroxyapatite / calcium phosphate", CEMENT, "clay mineral / raw clay", "graphene oxide", "silicate glass", "manganese dioxide",
                           "alumina", "bioactive glass", "biochar", "bitumen", "nitrocellulose", "zirconia"),
              "raman": ("MoS2", "MXene", "SBR", "ceria", "diamond", "germanium", "graphene oxide", "hard carbon", "kesterite / chalcopyrite absorber", "silicate glass", "silicon carbide", "tungsten trioxide", "WSe2"),
              "dsc": ("collagen or gelatin",), "tga": ("wood", CEMENT, "collagen or gelatin", KERATIN, "lignin", "biochar")}
# Raman's MoS2 and ceria passed on version 6 and failed on version 7, silicon carbide the other way round. One or two spectra decide each of them, and the rule is applied as it was set.
# Reflectance keeps the glass class it had: no other new class has 5 development records from 2 laboratories there.
TEACH = {"infrared": ("wood", KERATIN, "lignin", "acrylic coating"), "raman": ("diamond", "hard carbon", "silicate glass", "silicon carbide"), "reflectance": ("silicate glass",), "tga": (CEMENT,)}

# Plastics the corpus files under "other polymer" with their own name in the `grade` column. A channel teaches one as a class when its development part has at least 5 records of
# it from at least 2 laboratories; the held-out part was not looked at for this. `python -m ident.data` lists the counts.
# EVA is not taught in Raman: on the development sources the trained model knew 6 of 15 EVA spectra and called 8 of polyethylene EVA. ident/names.py keeps its spectra for the search.
NAMED = {"infrared": ("ASA", "EVA", "EVOH", "PAN", "PBAT", "PBT", "PEI", "PHB", "PVA", "PVDF", "SAN"), "raman": ("PBT", "PEG"), "dsc": ("PCL",)}
# DSC: version 7 brought second laboratories of EVA, PAN, PBT, PHB and PVA. Teaching them cost the model 1.7 points on the known plastics (development sources, average laboratory)
# and EVA was found 4 times in 10, so only PCL stays.
# Of these, only EVA was recognised in laboratories the training had not seen (development sources, each left out in turn; the others 0 to 10 % of the time or one spectrum).
# The rest are taught so that they show up in a shortlist and are not mistaken for a relative (PBAT was named PET before). They are never named, and set no limit.
THIN = {c for v in NAMED.values() for c in v} - {"EVA"} | {"silk"}
# Aliphatic nylons the corpus files under "other polymer" since only PA6 and PA66 have a class there. The identifier has one class for all nylons, so they belong to it.
NYLONS = {"PA11", "PA12", "PA69", "PA612"}
SHORT = {"PVA (polyvinyl alcohol)": "PVA"}


def label(channel, material, grade, teach=None):
    """Class names for one channel: PE grades are one class, nylons are one, and the plastics in NAMED go by their own name."""
    g = pd.Series(grade if grade is not None else [None] * len(material)).replace(SHORT).to_numpy()
    m = pd.Series(material).replace(MERGE).to_numpy()
    m = np.where((m == "other polymer") & np.isin(g.astype(str), list(NYLONS)), "PA", m)
    m = np.where((m == "other polymer") & (g.astype(str) == "wool"), KERATIN, m)
    m = np.where((m == "other polymer") & np.isin(g.astype(str), NAMED.get(channel, ())), g, m)
    keep = ALWAYS | UNSEEN | set(TEACH.get(channel, ()) if teach is None else teach) | set(NAMED.get(channel, ())) | {"unmapped", "mixture"}
    return np.array([v if v in keep or not isinstance(v, str) else pool(v) for v in m], object)


def pool(name):
    """The grab-bag a class that is not taught belongs to."""
    return "other polymer" if name in _soft() else "other crystalline"


@functools.lru_cache
def _soft():
    c = pd.read_csv(ROOT / "data/classes.csv")
    return set(c["class"][c.group.isin(["soft materials", "biology"])]) | {"SBR", "NBR", "EPDM"}


def grades():
    """{record_id: grade} over the whole corpus."""
    out = []
    for f in sorted(OUT.glob("*.parquet")):
        if "grade" in pq.read_schema(f).names:
            out.append(pq.read_table(f, columns=["record_id", "grade"]).to_pandas().dropna())
    return pd.concat(out).set_index("record_id").grade


def _one(a):
    try:
        return process(*a)
    except ValueError as e:
        return str(e)


DRAW = None     # None for the fixed split. A number holds out other laboratories instead, see split().


def split(channel):
    """The grouped split of a channel. With DRAW = 5 * repeat + fold, all laboratories are dealt into five parts at random and part `fold` is held out, so every laboratory is held out once per repeat.
    A laboratory is held out of every method together. For seeing how much a score depends on which laboratories it was measured on, never for choosing settings: the draws hold out laboratories that the settings were chosen on, and train on the ones the card is scored on."""
    g = pd.read_csv(ROOT / "splits" / f"grouped_{channel}.csv", low_memory=False)
    if DRAW is None:
        return g
    from agents.splits import NOT_A_TEST
    lab = laboratories()
    n = np.array(sorted(set(lab.values())))
    part = dict(zip(np.random.default_rng([77, DRAW // 5]).permutation(n), np.arange(len(n)) % 5))
    out = g.source_id.map(lab).map(part).eq(DRAW % 5) & ~g.source_id.isin(NOT_A_TEST)
    return g.assign(part=np.where(out, "test", "train"))


@functools.cache
def laboratories():
    """Source: name of its laboratory. Two sources are one laboratory when any of the splits puts them in one group."""
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            a = parent[a]
        return a
    for c in DRAWN:
        for s, g in pd.read_csv(ROOT / "splits" / f"grouped_{c}.csv", usecols=["source_id", "group"]).drop_duplicates().itertuples(index=False):
            a, b = sorted((find(s), find(g)))
            parent[b] = a
    return {s: find(s) for s in list(parent)}


DRAWN = ("infrared", "raman", "reflectance", "dsc_tga_polymer")


def cache_file(channel, spec=None, g=None):
    g = split(channel) if g is None else g
    ids = hashlib.md5("".join(g.record_id).encode()).hexdigest()  # record ids are digests of the curves, so a new corpus version gets a new cache file
    key = hashlib.md5(repr((channel, dataclasses.astuple(spec or SPECS[channel]), 3, ids)).encode()).hexdigest()[:10]
    return CACHE / f"{channel}_{key}.npz"


def load(channel, spec=None, doubts=True):
    """DataFrame (record_id, part, source, specimen, y, known) with arrays X, M. y uses the merged classes: PE grades are one class, nylons are one.
    doubts: leave out the training labels that the spectrum itself contradicts."""
    spec = spec or SPECS[channel]
    g = split(channel)
    f = cache_file(channel, spec, g)
    r = pd.read_csv(ROOT / "splits" / f"random_{channel}.csv").set_index("record_id").part
    g["random_part"] = g.record_id.map(r)
    if f.exists():
        z = np.load(f)
        X, M, ok = z["X"], z["M"], z["ok"]
    else:
        raw = {}
        for sid in g.source_id.unique():
            t = pq.read_table(OUT / f"{sid}.parquet", columns=["record_id", "axis", "values", "value_kind"]).to_pandas()
            raw |= {a.record_id: (np.asarray(a.axis), np.asarray(a.values), channel, a.value_kind, spec)
                    for a in t[t.record_id.isin(set(g.record_id))].itertuples()}
        with ProcessPoolExecutor() as ex:
            res = list(ex.map(_one, [raw[i] for i in g.record_id], chunksize=64))
        ok = np.array([not isinstance(v, str) for v in res])
        X, M = (np.stack([v[k] for v in res if not isinstance(v, str)]) for k in (0, 1))
        CACHE.mkdir(exist_ok=True)
        np.savez(f, X=X, M=M, ok=ok)
    d = g[ok].reset_index(drop=True)
    d["grade"] = d.record_id.map(grades())
    d["y"] = label(channel, d.material_label, d.grade)
    d["specimen"], d["source"] = d.sample_id, d.source_id
    d["dev"] = d.part != "test"
    # wood_beech_oak can only be read from 1100 to 1800 cm-1 (the corpus README says so). That is less of the range than preprocess.process asks of a spectrum, so it is left out like
    # the others that are too short. It was scored once with the unreadable part masked, before this line was added: reports/ident_card.md gives the number.
    k = ~d.source_id.isin(TOO_SHORT.get(channel, ()) + OTHER_WAY.get(channel, ())).to_numpy() & few(d)
    d, X, M = d[k].reset_index(drop=True), X[k], M[k]
    f = ROOT / "data/label_doubts.csv"
    if doubts and f.exists():       # see ident/label_check.py
        k = ~d.record_id.isin(pd.read_csv(f).record_id).to_numpy()
        d, X, M = d[k].reset_index(drop=True), X[k], M[k]
    return d, X, M


def few(d):
    """False for the repeats REPEATS leaves out."""
    k = np.ones(len(d), bool)
    s = d.source_id.to_numpy()
    for source, most in REPEATS.items():
        for i in d.reset_index(drop=True)[s == source].groupby("sample_id").indices.values():
            i = np.flatnonzero(s == source)[i]
            if len(i) > most:
                k[np.setdiff1d(i, i[np.linspace(0, len(i) - 1, most).round().astype(int)])] = False
    return k


def seen(d, train):
    """Classes that training holds, without the grab-bags."""
    return sorted(set(d.y[train]) - UNSEEN)


if __name__ == "__main__":
    G = grades().replace(SHORT)
    for c in ("infrared", "raman", "reflectance", "dsc_tga_polymer"):
        t = pd.read_csv(ROOT / f"splits/grouped_{c}.csv")
        t["grade"] = t.record_id.map(G)
        t = t[(t.material_label == "other polymer") & (t.part != "test")].groupby("grade").agg(records=("record_id", "size"), laboratories=("group", "nunique"))
        print(c, t[(t.records >= 5) & (t.laboratories >= 2)].to_string(), sep="\n")
