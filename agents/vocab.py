"""Controlled vocabulary: about 20 polymer classes and about 20 crystalline phases / alloy families.

classify(raw) -> (material_label, material_family), or (None, None) when no rule fits. Unmatched labels are
never guessed: harvest.py stores them as "unmapped" and prints every one to reports/unmapped_labels.csv.
"""
import re

POLYMERS = ["HDPE", "LDPE", "PE (grade not stated)", "PP", "PS", "PET", "PVC", "PMMA", "PC", "ABS", "PA6", "PA66",
            "PA (type not stated)", "POM", "PTFE", "PU", "PLA", "epoxy", "silicone", "cellulose", "other polymer"]
PHASES = ["ferrite", "austenite", "cementite", "pearlite", "martensite/bainite", "spheroidite", "carbide network",
          "Al (fcc)", "Al2Cu", "Mg2Si", "alpha-Ti", "beta-Ti", "Cu", "Zn", "Al 6xxx alloy", "Ni superalloy", "low-alloy steel",
          "calcite", "talc", "TiO2 rutile", "TiO2 anatase", "quartz", "silicate glass", "iron oxide", "other crystalline", "pigment or paint"]  # the last two are pools, not materials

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
    (r"cellulose.{0,3}(tri|di)?acet|cellulose.?(nitrate|propionate|butyrate|ester)|(ethyl|methyl) ?cellulose", "other polymer"),  # derivatives, not cellulose
    (r"^pe-co-pp|vinylene carbonate", "other polymer"),
    (r"polypropylene ?(glycol|oxide|carbonate)|propylene.?tereph", "other polymer"),
    (r"^e/?p$|ethylene.?propylene|^epdm|^epr$", "other polymer"),
    (r"polyethylene.*oxidized|oxidized pe|covalent adaptable", "other polymer"),
    (r"^aromatic polyamide|^aramid|^paa\b|^cmc\b|^pam\b|^pvp\b|^plga\b|^pctfe|^nafion|^pedot|^pani\b|^polyaniline|^ppy\b|^polypyrrole|^polydopamine|^phenol-?formaldehyde|^spandex", "other polymer"),
    (r"^chitosan|^chitin|^lignin|^starch|^gelatin|^silk|^wool|^sericin|^sa \(sodium alginate|^sodium alginate|^alginate", "other polymer"),  # natural polymers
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


def classify(raw):
    s = re.sub(r"[\s_]+", " ", str(raw)).strip().lower()
    s = re.sub(r"^(umwelt/|fibre )", "", s)  # prefixes of the Primpke/Cowger library: environmental sample, fibre
    for names, fam in ((PHASES, "crystalline"), (POLYMERS, "polymer")):  # already one of our own labels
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
