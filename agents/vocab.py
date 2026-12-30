"""Controlled vocabulary: about 20 polymer classes and about 20 crystalline phases / alloy families.

classify(raw) -> (material_label, material_family), or (None, None) when no rule fits. Unmatched labels are
never guessed: harvest.py stores them as "unmapped" and prints every one to reports/unmapped_labels.csv.
"""
import csv, re
from pathlib import Path

POLYMERS = ["HDPE", "LDPE", "PE (grade not stated)", "PP", "PS", "PET", "PVC", "PMMA", "PC", "ABS", "PA6", "PA66",
            "PA (type not stated)", "POM", "PTFE", "PU", "PLA", "epoxy", "silicone", "cellulose", "silk", "other polymer"]
PHASES = ["ferrite", "austenite", "cementite", "pearlite", "martensite/bainite", "spheroidite", "carbide network",
          "Al (fcc)", "Al2Cu", "Mg2Si", "alpha-Ti", "beta-Ti", "Cu", "Zn", "Al 6xxx alloy", "Ni superalloy", "low-alloy steel",
          "calcite", "talc", "TiO2 rutile", "TiO2 anatase", "quartz", "silicate glass", "iron oxide", "other crystalline", "pigment or paint"]  # the last two are pools, not materials

# Classes added in version 6: rubbers, coatings, wood, ceramics, cement, semiconductors, battery materials. {class: family}. The pattern column finds the
# soft materials among names that version 5 left in a pool; first match wins.
with open(Path(__file__).resolve().parent.parent / "data/classes.csv", newline="") as _f:
    _ROWS = list(csv.DictReader(_f))
MORE = {r["class"]: r["family"] for r in _ROWS}
_SOFT = [(re.compile(r["pattern"], re.I), r["class"]) for r in _ROWS if r["pattern"]]
POOLS = ["other polymer", "other crystalline", "pigment or paint", None]

# "PE (grade not stated)" and "PA (type not stated)" exist because many sources only say "PE" or "nylon";
# folding them into HDPE or PA6 would invent information.
INSEPARABLE = [
    ("HDPE", "LDPE", "infrared/Raman",
     "Same repeat unit, so the bands are the same. Only weak methyl/branching bands near 1377 cm-1 and crystallinity-dependent "
     "intensities differ, and these also move with ageing, additives and ATR contact. Treat a call between them as low confidence; "
     "melting point (DSC) separates them better."),
    ("PA6", "PA66", "infrared/Raman", "Same amide groups and CH2 chains, near-identical spectra. The melting point separates them (about 220 vs 260 C)."),
    ("PET", "other polyesters (PBT, PET-G, PES fibre)", "infrared/Raman", "Shared terephthalate ester bands."),
    ("cellulose", "cotton, viscose, paper, wood", "infrared/Raman", "Same polymer; origin is not a chemical identity."),
    ("ferrite", "low-carbon martensite", "powder diffraction", "Tetragonal splitting is not resolved at low carbon; both index as bcc."),
    ("Al (fcc)", "any dilute Al alloy", "powder diffraction", "The matrix pattern is the same within normal line shifts; the alloy series needs composition."),
]

_P = [  # order matters: first match wins
    (r"\bsilk\b|\bseide\b", "silk"),
    (r"poly ?\(?but[a-z]*(adipate?|.?co.?)[ -]*tere|adipat.{0,3}terep|^pbat", "other polymer"),
    (r"polybut\w* ?-?tere|poly ?\(butylene.?tere|^pbt\b", "other polymer"),  # PBT is not PET
    (r"^hips\b|high.?impact.{0,3}(polystyrene|ps\b)", "PS"),  # polystyrene with rubber particles; the grade column says HIPS
    (r"cellulose.{0,3}(tri|di)?acet|cellulose.?(nitrate|propionate|butyrate|ester)|(ethyl|methyl) ?cellulose", "other polymer"),  # derivatives, not cellulose
    (r"^pe-co-pp|vinylene carbonate", "other polymer"),
    (r"polypropylene ?(glycol|oxide|carbonate)|propylene.?tereph", "other polymer"),
    (r"^e/?p$|ethylene.?propylene|^epdm|^epr$", "other polymer"),
    (r"polyethylene.*oxidized|oxidized pe|covalent adaptable", "other polymer"),
    (r"^aromatic polyamide|^aramid|^paa\b|^cmc\b|^pam\b|^pvp\b|^plga\b|^pctfe|^nafion|^pedot|^pani\b|^polyaniline|^ppy\b|^polypyrrole|^polydopamine|^phenol-?formaldehyde|^spandex", "other polymer"),
    (r"^chitosan|^chitin|^lignin|^starch|^gelatin|^wool|^sericin|^sa \(sodium alginate|^sodium alginate|^alginate", "other polymer"),  # natural polymers
    (r"^latex|thermoplastisches elast|polyethylene glycol|^peg\b|poly\(trimethylene|azobenzene poly|^polyhydroxy|cellulose ester|pla-co-pbsu|mater-bi|polyester coated", "other polymer"),
    (r"^medium.density|^mdpe", "PE (grade not stated)"),
    (r"polyethylene high density|hdpe|high.?density.?poly|polyethylene_high|poly.?ethylene, high|^pe[- ]?hd|^uhmw?pe|^uhpe|ultra.?high.*pe", "HDPE"),
    (r"lldpe|ldpe|low.?density|^pe[- ]?ld|polyethylene_low", "LDPE"),
    (r"^pet[- ]?g$|pet-?g\b|petg", "other polymer"),
    (r"^pete?\b|^pete?_|^rpet|terep[h]?t[h]?alat|_terephthalate|^polyethylenterep", "PET"),
    (r"^pbt|butylene.?tereph", "other polymer"),
    (r"^e?ps\b(?!u)|^e?ps_|^x?ps$|^eps$|^polystyrene|^polystyrol|^styrofoam", "PS"),
    (r"polymethyl ?methacryl|poly ?\(methyl methacryl|^pmma|^acrylic$|plexigl", "PMMA"),
    (r"^pa ?6[.,/ -]?6\b|^pa66|nylon ?6[,.]6|nylon ?66|polyamide ?6[.,/]?6|polyamide 6 p6|polymaide 66", "PA66"),
    (r"^polyma?ide 6.*stretched|^pa ?6\b|^pa6_|^nylon ?6$|polyamide ?6$|^polycaprolactam", "PA6"),
    (r"^nylon|^polyamide?|^pa$", "PA (type not stated)"),
    (r"^pa ?\d+", "other polymer"),
    (r"^pvc|polyvinyl ?chlorid|^poly ?\(?vinyl ?chlor", "PVC"),
    (r"^pc\b|^pc\d|^polycarbonat", "PC"),
    (r"^abs\b|^acryl(o)?nitrile?.?butadien.?.?st", "ABS"),
    (r"^pom\b|^polyoxymethylen|^polyacetal", "POM"),
    (r"^ptfe|teflon|polytetrafluor", "PTFE"),
    (r"^t?pu\b|^pur\b|polyurethan", "PU"),
    (r"^p[dl]*la\b|^pla_|^polylactic|^polyla?ctide?|^polyactide|^poly ?\(lactic", "PLA"),
    (r"epoxy|^ep\b|^ep-", "epoxy"),
    (r"silicon[e]|^pdms|^silikon", "silicone"),
    (r"^cellulose$|cotton|baumwoll|^viscose|^rayon|^flax|^linen|^jute|fibre jute|^hemp|^ramie|^mcc$|^cellulos|^cnf\b|^roasted flax|^kapok|^modal$", "cellulose"),
    (r"^pp\b|^pp_|^r?pp$|^polypropylen", "PP"),
    (r"^pe\b|^pe_|^polyethylene?$|^polyethylen$", "PE (grade not stated)"),
    (r"^(pbat|pbs|pbsu|peek|pei|pva|pvoh|pvdf|psu|ppsu|pes|pest|polyester|san|eva|enr|epnr|nitrile|nbr|l-?sbr|sbr|rubber|natural rubber|latex|"
     r"pbtpc|cr|ci|up|phb|phbv|pha|pcl|pan|pi|ca|spa|sodium polyacrylate|pef|pbf|p3ht|peo|asa|pps|ppe|ppo|elastane|elasthane|pf|vitrimer)\b", "other polymer"),
    (r"vinyl ?acetate|polycaprolacton|polyvinyl ?alcohol|polyisopren|polychloropren|polyacryl|polysulf|polyimid|polyether|natural ?rubber|neoprene|"
     r"polybut|ethylene.?acryl|cellulose acetate|styrene.?acrylonitrile|styrene.?buta|polyvinyl|polyphenyl|pbat|poly\(ethylene ?oxide|vinyl.?aceta?t|vin?yl.?actetate|vinyl.?alcohol|acryl.?nitril|^acrylic|butadien|isopren|isobutylen|kautschuk|rubber|tire\b|aramid|alkyd|phenoxy|polyhydroxy|epichlor|vinylidene|sulphone|\bstyrene?.?(allyl|isopren)|poly ?\(?.?(4|1) |poly ?\((2|butadiene|methacryl)|poly\(1|poly\(4|poly\(2|ethylen.?acrylat|methacrylic acid|peva|^sb[sc]\b|^seb|thermoplastic elastom|^acetate$|cigarette filter|^r \d+\. |^eaa|polyester|kunstharz|polyester", "other polymer"),
    (r"^(paek|pvac|cpvc|polyketone)\b", "other polymer"),
]
_C = [
    (r"^calcite|^chalk|^carbonate$|caco3|^calcium carbonate|^kreide", "calcite"), (r"^talc|^talkum", "talc"), (r"^rutile", "TiO2 rutile"), (r"^anatase", "TiO2 anatase"),
    (r"^quartz\b|^quartz|^silica$|^quarz", "quartz"), (r"fiberglass|^glass|silicate glass|^glas", "silicate glass"),
    (r"^hematite|^magnetite|^goethite|^lepidocrocite|^maghemite|^ferrihydrite|^akagan", "iron oxide"),
    (r"^ferrite", "ferrite"), (r"^austenite", "austenite"), (r"^cementite|^cohenite", "cementite"),
    (r"^spheroidite", "spheroidite"), (r"^pearlite", "pearlite"), (r"^martensite", "martensite/bainite"), (r"^network", "carbide network"),
    (r"^al 6\d{3}|^6\d{3}$", "Al 6xxx alloy"), (r"ni superalloy", "Ni superalloy"), (r"low-alloy steel", "low-alloy steel"),
]


# Minerals and simple inorganic solids that appear in the general libraries and are crystals outside the named phases.
_OTHER_CRYSTAL = re.compile(r"^(tourmaline|malachite|cacl|koh |spodumene|halite|kyanite|magnesite|chalcopyrite|gypsum|silicon \(|celestite|rhodonite|"
                            r"beryl|pyrite|graphite|staurolite|aragonite|chlorite|copper$|molybdenite|sphalerite|corundum|muscovite|dolomite|barite|"
                            r"pyrolusite|hornblende|augite|fluorite|apatite|epidote|chromite|chr?[iy]stobalite|almandine|albite|triphylite|microcline|"
                            r"cassiterite|biotite|phlogopite|trilithionite|paravauxite|gmelinite|churchite|lazurite|heulandite|chrysocolla)")


# Inorganic names and formulas of version 5's pool of "other crystalline", as the sources write them. Whole names only: a formula inside a longer one is another compound.
_MINERAL = [(re.compile(rf"(?:{names})(?: \[.*| powder| film|, .*| membrane.*|_[A-Za-z(].*| \(.*)?"), cls) for names, cls in [
    ("(?:Li-doped )?MoS2|Molybdenite", "MoS2"), ("MoSe2", "MoSe2"), ("WS2|Tungstenite", "WS2"), ("WSe2", "WSe2"), ("ReS2", "ReS2"), ("NbSe2", "niobium diselenide family"),
    ("TiO2", "TiO2 (phase not stated)"), ("Al2O3|Corundum|corundum", "alumina"), ("BaTiO3|Barium titanate", "barium titanate family"), ("SrTiO3|Tausonite", "strontium titanate"),
    ("LiPF6", "battery salt"), ("BiVO4", "bismuth vanadate"), ("BN|[Bb]oron nitride", "boron nitride"), ("CdO", "cadmium oxide"), ("CdS", "cadmium sulfide"), ("CeO2|Ceria|Cerianite", "ceria"),
    ("[Bb]entonite|Kaolinite|Montmorillonite", "clay mineral / raw clay"), ("CuO|Cu2O|Tenorite|Cuprite", "copper oxide"), ("Cordierite", "cordierite"), ("GaAs", "gallium arsenide"), ("[Gg]raphene oxide", "graphene oxide"),
    ("[Gg]raphite(?: Powder.*|[.]dat)?", "graphite"), ("[Dd]iamond", "diamond"), ("[Aa]patite|Hydroxylapatite|Hydroxyl-Apatite|Fluorapatite|Chlorapatite", "hydroxyapatite / calcium phosphate"),
    ("LiCoO2", "layered lithium oxide (LiCoO2, NMC, NCA)"), ("LiMn2O4", "Li-Mn spinel LiMn2O4"), ("MnO2|Pyrolusite", "manganese dioxide"), ("NiO|Bunsenite", "nickel oxide"),
    ("Si|[Ss]ilicon", "silicon"), ("Ge", "germanium"), ("SiC|Moissanite.*", "silicon carbide"), ("Si3N4", "silicon nitride"), ("SnSe|SnS", "tin sulfide / selenide"), ("SnO2|Cassiterite", "tin dioxide"),
    ("In2O3", "indium oxide"), ("WO3", "tungsten trioxide"), ("MoO3|Molybdite", "molybdenum trioxide"), ("V2O5", "vanadium pentoxide"), ("TiC", "titanium carbide"), ("TiB2|ZrB2|HfB2", "ultra-high-temperature boride ceramic"),
    ("ZnO|Zincite|Zinc_oxide", "zinc oxide"), ("ZnS|Sphalerite|Wurtzite", "zinc sulfide"), ("ZnFe2O4|ZnAl2O4|Franklinite|Gahnite", "spinel ZnFe2O4-ZnAl2O4"), ("ZrO2|Zirconia|Baddeleyite", "zirconia"), ("LiNbO3", "lithium niobate"), ("Mullite", "mullite"),
    ("Coesite", "coesite"), ("GaN", "gallium nitride"), ("MgO|Periclase", "magnesium oxide"), ("CaO|Lime", "calcium oxide"), ("Nb2O5", "niobium pentoxide")]]


def refine(raw, label):
    """The version 6 class of a name that otherwise falls in a pool, or None. Mixtures are never passed here."""
    if label not in POOLS:
        return None
    s = str(raw).strip()
    if label == "other crystalline":
        return next((c for rx, c in _MINERAL if rx.fullmatch(s)), None)
    return next((c for rx, c in _SOFT if rx.search(s)), None)


def classify(raw):
    s = re.sub(r"[\s_]+", " ", str(raw)).strip().lower()
    s = re.sub(r"^(umwelt/|fibre )", "", s)  # prefixes of the Primpke/Cowger library: environmental sample, fibre
    for names, fam in ((PHASES, "crystalline"), (POLYMERS, "polymer"), *(((n,), f) for n, f in MORE.items())):  # already one of our own labels
        for n in names:
            if s == n.lower():
                return n, fam
    for pat, lab in _C:
        if re.search(pat, s):
            return lab, "crystalline"
    for pat, lab in _P:
        if re.search(pat, s):
            return lab, "polymer"
    if _OTHER_CRYSTAL.search(s):
        return "other crystalline", "crystalline"
    return None, None


# The exact grade or polymer, where the source writes it. material_label stays the class that is safe from one spectrum; this column keeps the finer name.
_G = [  # (pattern on the source's own label, grade, class)
    (r"\bhips\b|high.?impact.{0,3}(polystyrene|ps\b)", "HIPS", "PS"), (r"^x?eps\b|expanded polystyrene|\(eps\)", "EPS", "PS"),
    (r"lldpe|linear.?low.?density", "LLDPE", "LDPE"), (r"uldpe|vldpe|(ultra|very).?-?low.?density", "ULDPE", "LDPE"),
    (r"\bldpe|low.?density.?poly|polyethylene.?low.?density|polyethylene, low|\bpe-?ld\b", "LDPE", "LDPE"),
    (r"uhmw?-?pe|\(uhmw\)|ultra.?high.*(\bpe\b|polyethylene)", "UHMWPE", "HDPE"), (r"mdpe|medium.?density", "MDPE", "PE (grade not stated)"),
    (r"hdpe|high.?density.?poly|polyethylene.?high.?density|polyethylene, high|\bpe-?hd\b", "HDPE", "HDPE"), (r"\bpex\b|cross-?linked polyethylene", "PEX", "PE (grade not stated)"),
    (r"polybut\w*adipat|adipate.{0,3}tere|\bpbat\b", "PBAT", "other polymer"),
    (r"polybut\w* ?-?tere|poly ?\(butylene.?tere|\bpbt\b", "PBT", "other polymer"),
    (r"pet[- ]?g\b|glycol[ -]mod|terephtalat glycol", "PETG", "other polymer"),
    (r"^r?pete?\b|polyethylen\w* ?-?tere|poly ?\(ethylene.?tere|polytehylene|\(pete?\)", "PET", "PET"),
    (r"(nylon|polyamide?) 6 ?\(3\) ?-?t", "PA6-3-T", "other polymer"),
    (r"\b(nylon|polyma?ide?|pa) ?-?6[ .,/-]?6\b(?! ?\(pa6/)|p6\.6|polymaide 66", "PA66", "PA66"),
    (r"\b(nylon|polyamide?|pa) ?-?6[ .,/-]?9\b", "PA69", "other polymer"), (r"\b(nylon|polyamide?|pa) ?-?6[ .,/-]?10\b", "PA610", "other polymer"),
    (r"\b(nylon|polyamide?|pa) ?-?6[ .,/-]?12\b", "PA612", "other polymer"),
    (r"\b(nylon|polyamide?|pa) ?-?11\b", "PA11", "other polymer"), (r"\b(nylon|polyamide?|pa) ?-?12\b", "PA12", "other polymer"),
    (r"\b(nylon|polyamide?|pa) ?-?6\b|polycaprolactam", "PA6", "PA6"),
    (r"butadiene.{0,4}styrene acrylonitrile|^asa\b", "ASA", "other polymer"), (r"^san\b|styrene.?acrylonitrile", "SAN", "other polymer"),
    (r"^abs\b|acryl\w*.?butadien\w*.?styr|\(abs\)", "ABS", "ABS"),
    (r"^pvb\b|polyvinyl ?butyral", "PVB", "other polymer"), (r"^pvdf\b|polyvinylidene ?(di)?fluor", "PVDF", "other polymer"),
    (r"^eva\b|ethylene?.?/?vin\w*.?a[ck]?[ct]?et", "EVA", "other polymer"), (r"^evoh\b|ethylene.?vinyl.?alcohol", "EVOH", "other polymer"),
    (r"^(pbs|pbsu)\b|polybutylene.?succin", "PBS", "other polymer"), (r"^peek\b|\(peek\)|polyether ether ketone", "PEEK", "other polymer"),
    (r"^phbv\b", "PHBV", "other polymer"), (r"^p?3?hb\b|^phb\b|^p3hb\b|polyhydroxybutyrate$", "PHB", "other polymer"), (r"^pcl\b|polycaprolacton", "PCL", "other polymer"),
    (r"^pan\b|^polyacrylonitrile", "PAN", "other polymer"), (r"^pva\b|^pvoh\b|poly ?\(?vinyl.?alcohol", "PVA (polyvinyl alcohol)", "other polymer"),
    (r"^(tpu)\b", "TPU", "PU"), (r"^plla\b", "PLLA", "PLA"), (r"^e/?pdm\b", "EPDM", "other polymer"),
    (r"^pps\b", "PPS", "other polymer"), (r"^pei\b|polyetherimid", "PEI", "other polymer"), (r"^peo\b", "PEO", "other polymer"), (r"^peg\b|polyethylene glycol|poly\(ethylene glycol", "PEG", "other polymer"),
    (r"^wool\b|merino|cashmere", "wool", "other polymer"), (r"^pom copolymer", "POM copolymer", "POM"),
]


def grade(raw, label=None):
    """(grade, class) from the source's own words, or (None, label). Never set for mixtures or when a source names two grades at once."""
    s = re.sub(r"[\s_]+", " ", str(raw)).strip().lower()
    if label == "mixture" or re.search(r"(nylon|polyamide) (\(pa\), )?\d+\. |pa6/pa66|6 or 6|copoly(amid|ester)|covalent adaptable|polyethylen\w* polyamid|/pa\b|pe/pa|block ?copoly|-co-|oxidi[sz]ed|membrane|tpcldpe|sold as|or polyester|pest\b|thermally degraded|polyester.?epoxy", s):
        return None, label
    for pat, g, cls in _G:
        if re.search(pat, s):
            return g, cls
    return (label if label in ("HDPE", "LDPE", "PA6", "PA66", "ABS") else None), label
