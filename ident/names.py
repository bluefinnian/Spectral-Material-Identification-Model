"""The materials the corpus holds spectra of and the identifier is not taught: minerals, pigments, rubbers, rarer plastics.

Two uses, both by plain comparison with every such spectrum:
  a shortlist of names (never a single answer), and
  a brake: when an untaught material's spectrum is closer to the sample than any taught material's, the taught name is not given (ident/agree.py measures what that costs).

python -m ident.names scores the shortlist between laboratories: a spectrum counts only spectra of other laboratories, and only names that another laboratory measured too can be found.
Nothing was tuned for it: the curves are prepared and compared as for plastics.
"""
import json, re, sys

import numpy as np, pandas as pd, pyarrow.parquet as pq

from agents.harvest import OUT, ROOT

from .data import CEMENT, KERATIN, NAMED, NYLONS, SHORT, UNSEEN, label
from .search import Library

MINERALS = ("calcite", "quartz", "talc", "iron oxide")      # taught as classes, and listed here under their own names
SAME = {"aluminium oxide": "corundum", "Fe3 O4": "magnetite", "baryte": "barite", "chrystobalite": "cristobalite", "celestite": "celestine", "selenite": "gypsum", "zirconium oxide": "zirconia"}
# An untaught material that is chemically a variety of a taught one is no reason to hold that name back.
VARIETY = {"PET": r"polyester|\bpes\b|pest\b|petg|terephthal|pbt", "PE": r"polyethylene|ethylene[ /-](?!vinyl)|\be/p\b|epdm", "PP": r"propylene|\be/p\b|epdm|thermoplastic_elast", "PVC": r"vinyl ?chloride|pvc|vinylidene",
           "PS": r"styr|\bsan\b|\bsbr\b", "ABS": r"styr|\bsan\b|\basa\b|acrylnitril|\babs\b", "PA": r"\bpa ?\d|nylon|polyamid", "PU": r"urethan", "PEG": r"ethylene oxide|\bpeo\b|\bpeg", "cellulose": r"cellulos|cotton|viscose|rayon|linen|paper|wood",
           "PMMA": r"methacryl|acrylic", "silicone": r"silox|silicon[e ]", "PC": r"polycarb", "PLA": r"lactic|lactide|\bpla\b", "calcite": r"calcium carbonate|chalk|calcite|marble|limestone", "iron oxide": r"hematite|magnetite|iron.*oxide|ochre", "quartz": r"silica|quartz", "talc": r"talc",
           "wood": r"wood|bamboo|husk|coir|cellulos|cotton|paper|lignin", KERATIN: r"wool|hair|feather|keratin|leather|parchment|collagen", "collagen or gelatin": r"leather|parchment|collagen|gelatin|protein|keratin", "lignin": r"wood|lignin|bamboo|husk",
           "natural rubber or polyisoprene": r"rubber|isoprene|latex", "tyre rubber": r"rubber|\bsbr\b|isoprene|carbon black", "acrylic coating": r"acryl|coating|paint", "oil paint": r"\boil|alkyd|paint|coating|linseed",
           CEMENT: r"cement|geopolymer|clinker|portland|mortar|ettringite|concrete|calcium silicate|gypsum", "clay mineral / raw clay": r"clay|kaolin|illite|montmor|smectite|halloysite|dickite|nacrite|pottery", "hydroxyapatite / calcium phosphate": r"apatite|phosphate|bioactive glass",
           "silicate glass": r"glass|obsidian", "graphene oxide": r"graph|carbon", "hard carbon": r"graph|carbon|biochar", "silicon carbide": r"moissanite|carbide", "MXene": r"mxene|max phase|titanium carbide", "manganese dioxide": r"mangan|birnessite|cryptomelane|pyrolusite|ramsdellite"}
NOT_LISTED = {"tape"}      # a product made of other materials here, not a material
LEAST = .3      # a name less like the sample than this is not listed
BRAKE = .0      # an untaught spectrum has to be this much closer than the best taught one


def clean(raw):
    """One name for the ways a material is written. A bare formula goes by its elements in a fixed order."""
    s = str(raw)
    for _ in range(3):      # brackets inside brackets
        s = re.sub(r"\([^()]*\)|\[[^\[\]]*\]", "", s)
    s = re.sub(r"^mineral - ", "", s.strip(), flags=re.I)
    s = re.sub(r"((paint|clearcoat|basecoat)[^,]*),.*$", r"\1", s)       # one name for a paint in all its colours
    if re.fullmatch(r"([A-Z][a-z]?\d*\.?\d*\s*)+", s) and not re.fullmatch(r"[A-Z][a-z]{2,}", s):
        try:
            return " ".join(f"{e}{v:g}" for e, v in sorted(_counts(s).items()))
        except ValueError:
            pass
    s = re.sub(r"\s*(garnet|#.*|- ?\d+|\d{3,}.*)$", "", s.lower()).strip()
    return SAME.get(s, s)


def raw(channel):
    """{record_id: the material as its source wrote it}"""
    ids = pd.read_csv(ROOT / f"splits/grouped_{channel}.csv").set_index("record_id")
    t = pd.concat([pq.read_table(OUT / f"{s}.parquet", columns=["record_id", "material_raw"]).to_pandas() for s in ids.source_id.unique()]).drop_duplicates("record_id").set_index("record_id").material_raw
    return t[t.index.isin(ids.index)]


def variety(names, answer):
    """Which of the names are chemically a variety of the answer."""
    r = re.compile(VARIETY.get(answer, r"[^\s\S]"), re.I)
    return np.array([bool(r.search(n)) for n in names], bool)


def _counts(s):
    n = {}
    for e, v in re.findall(r"([A-Z][a-z]?)(\d*\.?\d*)", s):
        n[e] = n.get(e, 0) + float(v or 1)
    return n


def table(channel):
    """record_id, name, formula, laboratory, mineral? of every record that is not taught under a class name, plus the taught minerals.
    A material that corpus version 6 brought goes by its class name, because its sources write sample codes; the older ones keep the mineral their source named."""
    before = set(pd.read_csv(ROOT / "data/version5_parts.csv").source_id)
    ids = pd.read_csv(ROOT / f"splits/grouped_{channel}.csv").set_index("record_id")
    rows = []
    for s in ids.source_id.unique():
        have = pq.read_schema(OUT / f"{s}.parquet").names
        t = pq.read_table(OUT / f"{s}.parquet", columns=[c for c in ("record_id", "material_label", "material_raw", "grade", "conditions", "instrument", "phase") if c in have]).to_pandas()
        t["y"] = label(channel, t.material_label, t.grade if "grade" in t else None)
        t = t[t.record_id.isin(ids.index) & (t.y.isin(UNSEEN) | t.material_label.isin(MINERALS)) & ~t.material_label.isin(NOT_LISTED)]
        for r in t.itertuples():
            c = getattr(r, "conditions", None)
            c = json.loads(c) if isinstance(c, str) else {}
            crystal = r.y != "other polymer"
            own = r.material_label not in UNSEEN and (s not in before or not crystal)
            grade = getattr(r, "grade", None)
            if not crystal and (SHORT.get(grade, grade) in NAMED.get(channel, ()) or grade in NYLONS):      # those have a class
                continue
            lab = r.instrument.split("@")[-1].strip().replace("Verono", "Verona") if s == "rod" else s
            rows.append(dict(record_id=r.record_id, name=r.material_label if own else clean(r.material_raw) if crystal else str(grade if isinstance(grade, str) else r.material_raw).strip(), formula=c.get("formula") or c.get("composition") or "", laboratory=lab, source=s, crystal=crystal))
    t = pd.DataFrame(rows).drop_duplicates("record_id")
    t["formula"] = t.formula.where(t.formula != "", t.name.map(t[t.formula != ""].drop_duplicates("name").set_index("name").formula)).fillna("")
    return t[t.name != ""].reset_index(drop=True)


def fits(formula, given):
    """Could a sample that shows these elements hold this formula? None when the formula is unknown. Hydrogen to oxygen are not counted: X-ray methods miss them."""
    from .techniques import elements
    f = elements(formula) - {"C", "O"} if formula else set()
    return None if not f else f <= set(given)


class Names:
    def __init__(self, t, X, M, axis):
        self.t, self.lib = t.reset_index(drop=True), Library(X, M, t.name.to_numpy(), axis, min_overlap=.5)

    def likeness(self, X, M):
        return self.lib.correlate(X, M)

    def find(self, X, M, given=None, n=10, crystals=False):
        """The n closest names. given: elements seen in the sample; names whose formula needs another one are dropped."""
        t = self.t.assign(likeness=self.likeness(X[None], M[None])[0])
        t = t[(t.likeness >= LEAST) & (t.crystal | (not crystals))]
        t = t.sort_values("likeness", ascending=False).drop_duplicates("name")
        if given:
            t = t[[fits(f, given) is not False for f in t.formula]]
        return [dict(name=r.name_, formula=r.formula, likeness=round(float(r.likeness), 3), laboratory=r.laboratory) for r in t.rename(columns={"name": "name_"}).head(n).itertuples()]

    def closer(self, X, M, answers, top, use=None):
        """For each spectrum the untaught material that lies closer than top, the best correlation with any taught material, or "". Varieties of the answer do not count.
        use: which of the untaught spectra may be compared."""
        C = self.likeness(X, M)
        if use is not None:
            C[:, ~use] = -1
        for a in set(answers):
            C[np.ix_(np.asarray(answers) == a, variety(self.t.name, a))] = -1
        i = C.argmax(1)
        return np.where(C.max(1) > np.asarray(top) + BRAKE, self.t.name.to_numpy()[i].astype(object), "") if len(self.t) else np.full(len(X), "", object)


def of(channel, ch=None, without=()):
    """(Names, the channel) from the prepared curves of the corpus."""
    from .channels import Channel
    ch = ch or Channel(channel)
    t = table(channel)
    t = t[~t.source.isin(without)]
    i = pd.Series(np.arange(len(ch.d)), index=ch.d.record_id).reindex(t.record_id)
    ok = i.notna().to_numpy()
    i = i[ok].astype(int).to_numpy()
    return Names(t[ok], ch.X[i], ch.M[i], ch.axis), ch


def score(channel):
    """Every untaught spectrum whose name another laboratory measured too, against the spectra of the other laboratories."""
    b, ch = of(channel)
    t = b.t
    i = pd.Series(np.arange(len(ch.d)), index=ch.d.record_id).reindex(t.record_id).astype(int).to_numpy()
    C, rows = b.likeness(ch.X[i], ch.M[i]), []
    for lab, g in t.groupby("laboratory"):
        o = t[(t.laboratory != lab)]
        have = set(o.name)
        for j, r in g.iterrows():
            if r["name"] not in have:
                continue
            s = pd.Series(C[j][o.index], index=o["name"].to_numpy())
            s = s[o.crystal.to_numpy()] if r.crystal else s
            s = s.groupby(level=0).max().sort_values(ascending=False)
            if r["name"] not in s.index:
                continue
            row = dict(channel=channel, record_id=r.record_id, laboratory=lab, name=r["name"], crystal=r.crystal, compared=len(s), rank=int((s >= s[r["name"]]).sum()), first=s.index[0], likeness=s.iloc[0], rank_elements=np.nan)
            from .techniques import elements
            el = elements(r.formula) - {"C", "O"} if r.formula else set()
            if el:
                f = o.drop_duplicates("name").set_index("name").formula
                k = s[[fits(f[n], el) is not False for n in s.index]]
                row["rank_elements"] = int((k >= s[r["name"]]).sum()) if r["name"] in k.index else 999
            rows.append(row)
    return pd.DataFrame(rows)


def summary(t):
    """Each name counts once, however many spectra it has."""
    rows = []
    for (c, k), g in t.groupby(["channel", "crystal"]):
        for col, how in (("rank", "spectrum alone"), ("rank_elements", "with its elements")):
            v = g[g[col].notna()]
            if len(v) and (k or col == "rank"):
                q = v.groupby("name")[col]
                rows.append(dict(channel=c, group="minerals and compounds" if k else "rubbers and rarer plastics", used=how, spectra=len(v), names=v.name.nunique(), laboratories=v.laboratory.nunique(), compared=int(v.compared.median()),
                                 **{w: q.agg(lambda r: (r <= n).mean()).mean() for w, n in (("first", 1), ("five", 5), ("ten", 10))}))
    return pd.DataFrame(rows)


def main():
    t = pd.concat([score(c) for c in ("infrared", "raman")])
    t.round(4).to_csv(ROOT / "results/names.csv", index=False)
    s = summary(t); s.round(4).to_csv(ROOT / "results/names_summary.csv", index=False)
    print(s.round(3).to_string())


if __name__ == "__main__":
    main()
