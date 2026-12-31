"""The materials the corpus holds spectra of and the identifier is not taught: minerals, pigments, rubbers, rarer plastics.

Two uses, both by plain comparison with every such spectrum:
  a shortlist of names (never a single answer), and
  a brake: when an untaught material's spectrum is closer to the sample than any taught material's, the taught name is not given (ident/agree.py measures what that costs).

python -m ident.names scores the shortlist between laboratories: a spectrum counts only spectra of other laboratories, and only names that another laboratory measured too can be found.
The brake compares the curves as for plastics, and nothing was tuned for it. In the shortlist, minerals are compared in a way of their own, ident/minerals.py; everything else as for plastics.
"""
import json, re, sys

import numpy as np, pandas as pd, pyarrow.parquet as pq

from agents.harvest import OUT, ROOT

from . import minerals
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


def together(lists, n=10):
    """One shortlist from the full shortlists of two techniques: the likenesses of a name are added, and a name that one technique does not have on file, or finds unlike the sample, gets nothing from it."""
    total, formula = {}, {}
    for technique, found in lists.items():
        for c in found:
            total.setdefault(c["name"], {})[technique] = c["likeness"]
            formula[c["name"]] = formula.get(c["name"]) or c["formula"]
    o = sorted(total, key=lambda k: -sum(total[k].values()))[:n]
    return [dict(name=k, formula=formula[k], likeness=round(sum(total[k].values()), 3), seen_by=sorted(total[k])) for k in o]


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
    def __init__(self, t, X, M, axis, channel=None, curves=None):
        """channel, curves: the same spectra as ident/minerals.py prepares them."""
        self.t, self.lib = t.reset_index(drop=True), Library(X, M, t.name.to_numpy(), axis, min_overlap=.5)
        self.t["listed"] = [minerals.one_name(n) if c else n for n, c in zip(self.t.name, self.t.crystal)]
        known = self.t[self.t.formula != ""].drop_duplicates("listed").set_index("listed").formula
        self.t["formula"] = self.t.formula.where(self.t.formula != "", self.t.listed.map(known)).fillna("")
        self.channel, self.curves = channel, curves

    def likeness(self, X, M):
        return self.lib.correlate(X, M)

    def shortlist(self, X, M, S=None, N=None):
        """Likeness for the shortlist: minerals by ident/minerals.py where the query (S, N) and the curve on file allow it, the rest as for plastics."""
        C = self.likeness(X, M)
        if S is None or self.curves is None:
            return C
        k = np.flatnonzero(self.t.crystal)
        new, w = minerals.likeness(S, N, self.curves[0][k], self.curves[1][k], self.channel), minerals.WITH_OLD[self.channel]
        old = C[:, k]
        C[:, k] = np.where(new > -.9, np.where(old > -.9, w * old + (1 - w) * new, new), old)
        return C

    def find(self, X, M, given=None, n=10, crystals=False, curve=None):
        """The n closest names. given: elements seen in the sample; names whose formula needs another one are dropped. curve: the sample as minerals.curve() prepares it."""
        t = self.t.assign(likeness=self.shortlist(X[None], M[None], *(a[None] for a in curve or ()))[0])
        t["name"] = t.listed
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
    t = t[ok]
    raw = {}
    for s, g in t.groupby("source"):
        q = pq.read_table(OUT / f"{s}.parquet", columns=["record_id", "axis", "values", "value_kind"]).to_pandas()
        raw |= {r.record_id: (np.asarray(r.axis, float), np.asarray(r.values, float), r.value_kind) for r in q[q.record_id.isin(set(g.record_id))].itertuples()}
    return Names(t, ch.X[i], ch.M[i], ch.axis, channel, minerals.curves([raw[r] for r in t.record_id], channel)), ch


def modes():
    """{record_id: how an infrared spectrum was measured}, see agents/ir_mode.py"""
    return pd.read_csv(ROOT / "data/infrared_mode.csv").set_index("record_id")["mode"]


def score(channel):
    """Every untaught spectrum whose name another laboratory measured too, against the spectra of the other laboratories.
    rank is the tool's shortlist, rank_plastics the same question with minerals compared as plastics are."""
    from .techniques import elements
    b, ch = of(channel)
    t = b.t
    i = pd.Series(np.arange(len(ch.d)), index=ch.d.record_id).reindex(t.record_id).astype(int).to_numpy()
    mode = t.record_id.map(modes()) if channel == "infrared" else pd.Series("", index=t.index)
    mirror = mode.eq("reflection").to_numpy()
    C = dict(rank=b.shortlist(ch.X[i], ch.M[i], *b.curves), rank_plastics=b.likeness(ch.X[i], ch.M[i]))
    formula, rows = t.drop_duplicates("listed").set_index("listed").formula, []
    for lab, g in t.groupby("laboratory"):
        o = t[t.laboratory != lab]
        for j, r in g.iterrows():
            k = o[o.crystal] if r.crystal else o
            mine = k.listed == r.listed
            if not mine.any():
                continue
            row = dict(channel=channel, record_id=r.record_id, laboratory=lab, name=r.listed, crystal=r.crystal, mode=mode[j], same_mode=bool((mine & (mirror[k.index] == mirror[j])).any()), compared=k.listed.nunique())
            for col, c in C.items():
                s = pd.Series(c[j][k.index], index=k.listed.to_numpy()).groupby(level=0).max().sort_values(ascending=False)
                row[col] = int((s >= s[r.listed]).sum())
                if col == "rank":
                    row |= dict(first=s.index[0], likeness=s.iloc[0])
                el = elements(r.formula) - {"C", "O"} if r.formula else set()
                if el:
                    u = s[[fits(formula[n], el) is not False for n in s.index]]
                    row[col + "_elements"] = int((u >= s[r.listed]).sum()) if r.listed in u.index else 999
            rows.append(row)
    return pd.DataFrame(rows)


def pairs(most=60, seed=0):
    """Infrared and Raman of the same mineral from different spectra, put together here: they are not two measurements of one sample. Infrared measured in contact or transmission only.
    Every spectrum meets only curves of other laboratories."""
    from .techniques import elements
    side = {}
    for channel in ("infrared", "raman"):
        b, ch = of(channel)
        t, i = b.t, pd.Series(np.arange(len(ch.d)), index=ch.d.record_id).reindex(b.t.record_id).astype(int).to_numpy()
        use = t.crystal & (~t.record_id.map(modes()).eq("reflection") if channel == "infrared" else True)
        q = np.flatnonzero(use)
        best = {}
        for how, C in (("now", b.shortlist(ch.X[i][q], ch.M[i][q], b.curves[0][q], b.curves[1][q])), ("before", b.likeness(ch.X[i][q], ch.M[i][q]))):
            for a, j in enumerate(q):
                k = (t.crystal & (t.laboratory != t.laboratory[j]) & (C[a] >= LEAST)).to_numpy()
                best[how, j] = pd.Series(C[a][k], index=t.listed.to_numpy()[k]).groupby(level=0).max()
        have = t[t.crystal].groupby("listed").laboratory.nunique()
        side[channel] = t.loc[q][t.listed[q].isin(have[have > 1].index)], best, t.drop_duplicates("listed").set_index("listed").formula
    (a, A, fa), (r, R, fr) = side["infrared"], side["raman"]
    rng, rows, formula = np.random.default_rng(seed), [], fr.where(fr != "").combine_first(fa).fillna("")
    for name in sorted(set(a.listed) & set(r.listed)):
        p = [(i, j) for i in a.index[a.listed == name] for j in r.index[r.listed == name]]
        el = elements(formula[name]) - {"C", "O"} if formula[name] else set()
        for i, j in [p[k] for k in rng.permutation(len(p))[:most]]:
            row = dict(name=name, infrared_record=a.record_id[i], raman_record=r.record_id[j])
            for how in ("now", "before"):
                x, y = A[how, i], R[how, j]
                for col, s in (("infrared", x), ("raman", y), ("both", x.add(y, fill_value=0))):
                    row[f"{col}_{how}"] = int((s >= s[name]).sum()) if name in s.index else 999
                    if el:
                        u = s[[fits(formula[n], el) is not False for n in s.index]]
                        row[f"{col}_{how}_elements"] = int((u >= u[name]).sum()) if name in u.index else 999
            rows.append(row)
    return pd.DataFrame(rows)


def pair_summary(d):
    rows = []
    for k in ("infrared", "raman", "both"):
        for e, used in (("", "spectra alone"), ("_elements", "with its elements")):
            v = d[d[f"{k}_now{e}"].notna()]
            rows.append(dict(measured=k, used=used, pairs=len(v), names=v.name.nunique(), **rates(v, f"{k}_now{e}"), **{a + "_before": b for a, b in rates(v, f"{k}_before{e}").items()}))
    return pd.DataFrame(rows)


def rates(v, col):
    """Share with the right name first, in the first five and in the first ten. Each name counts once, however many spectra it has."""
    q = v.groupby("name")[col]
    return {w: q.agg(lambda r: (r <= n).mean()).mean() for w, n in (("first", 1), ("five", 5), ("ten", 10))}


def summary(t):
    rows = []

    def add(c, group, how, v, col):
        v = v[v[col].notna()]
        if len(v):
            before = rates(v, col.replace("rank", "rank_plastics"))
            rows.append(dict(channel=c, group=group, used=how, spectra=len(v), names=v.name.nunique(), laboratories=v.laboratory.nunique(), compared=int(v.compared.median()), **rates(v, col), **{k + "_before": x for k, x in before.items()}))

    for (c, k), g in t.groupby(["channel", "crystal"]):
        add(c, "minerals and compounds" if k else "rubbers and rarer plastics", "spectrum alone", g, "rank")
        if not k:
            continue
        add(c, "minerals and compounds", "with its elements", g, "rank_elements")
        half = g.name.map(minerals.chosen_on)
        add(c, "minerals: names the comparison was chosen on", "spectrum alone", g[half], "rank")
        add(c, "minerals: names only scored", "spectrum alone", g[~half], "rank")
        if c == "infrared":
            m = g["mode"].eq("reflection")
            add(c, "minerals: contact or transmission, the same on file", "spectrum alone", g[~m & g.same_mode], "rank")
            add(c, "minerals: contact or transmission, only reflection on file", "spectrum alone", g[~m & ~g.same_mode], "rank")
            add(c, "minerals: reflection from powder", "spectrum alone", g[m], "rank")
    return pd.DataFrame(rows)


def main():
    t = pd.concat([score(c) for c in ("infrared", "raman")])
    t.round(4).to_csv(ROOT / "results/names.csv", index=False)
    s = summary(t); s.round(4).to_csv(ROOT / "results/names_summary.csv", index=False)
    print(s.round(3).to_string())
    d = pairs(); d.to_csv(ROOT / "results/names_pairs.csv", index=False)
    s = pair_summary(d); s.round(4).to_csv(ROOT / "results/names_pairs_summary.csv", index=False)
    print(s.round(3).to_string())


if __name__ == "__main__":
    main()
