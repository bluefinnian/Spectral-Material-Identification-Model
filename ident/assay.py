"""Compositions from the result tables that instruments export, and how far to trust each kind of instrument.

  python -m ident.assay FILE [--instrument "handheld XRF"]      prints each sample's composition and the grades it fits

read(path): [dict(name, composition, measured, error, match)], in wt %. Repeat readings of one sample are averaged. It reads CSV, TSV, TXT and XLSX files with
  one row per reading and a column per element, with or without error columns ("Cr Err", "Cr +/-"): handheld XRF and LIBS (Niton and the like), PANalytical laboratory XRF;
  one row per element, with a weight column: EDS quantification tables;
  blocks of readings with a mean line (MW, Mean, Average): spark emission printouts.
It reads results, not raw spectra. Numbers with a decimal comma, ppm columns, and "< LOD" (measured and not found) are understood; an empty cell means not measured.

ERRORS: wt % error = relative x value, at most `cap`, plus floor. The first three were set on 9 to 11 commercial alloys by comparing with spark emission from independent laboratories
(Seidel et al. 2021, CC BY 4.0), wide enough to hold about nine readings in ten. Spark emission comes from how far those laboratories were apart. EDS and ICP are our assumptions.
"""
import csv, html, re, sys, zipfile
from collections import defaultdict
from pathlib import Path

SYMBOLS = set("H Li Be B C N O F Na Mg Al Si P S Cl K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Rb Sr Y Zr Nb Mo Ru Rh Pd Ag Cd In Sn Sb Te I Cs Ba La Ce Pr Nd Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Th U".split())
NAMES = dict(C="carbon", N="nitrogen", S="sulfur", P="phosphorus", Si="silicon", Mn="manganese", Cr="chromium", Ni="nickel", Mo="molybdenum", Cu="copper", Al="aluminium", Ti="titanium", V="vanadium", Mg="magnesium", Zn="zinc", Sn="tin", Pb="lead", Fe="iron", Co="cobalt", W="tungsten", Nb="niobium", B="boron", Be="beryllium", O="oxygen", Zr="zirconium", Bi="bismuth", H="hydrogen")
XRAY_BLIND = {"H", "Li", "Be", "B", "C", "N", "O", "F"}
LIGHT = {"Mg", "Al", "Si", "P", "S"}
# instrument: (relative, floor, cap, relative for Mg to S, floor for Mg to S), wt %
ERRORS = {"handheld XRF": (.15, .06, 1., .45, .25), "laboratory XRF": (.2, .05, 1., .2, .06), "LIBS": (.2, .07, 1., .15, .07), "spark emission": (.08, .01, .6, .08, .01), "ICP": (.08, .01, .6, .08, .01), "EDS": (.15, .5, 1.5, .25, .5), "unknown": (.08, .1, 9., .08, .1)}
BLIND = {"handheld XRF": XRAY_BLIND | {"Na"}, "laboratory XRF": XRAY_BLIND, "LIBS": {"H", "N", "O", "S", "P", "B"}, "spark emission": {"H", "O", "N"}, "ICP": {"H", "C", "N", "O"}, "EDS": XRAY_BLIND | {"P", "S"}, "unknown": {"P", "S", "N", "C", "B", "O", "H"}}


def tolerance(instrument, other=()):
    """The error of a value as a function of element and value. other: elements that came from a better test, such as carbon by spark emission typed beside a handheld XRF table."""
    r, f, cap, rl, fl = ERRORS[instrument]
    if other:
        own, fine = tolerance(instrument), tolerance("spark emission"); return lambda e, v: fine(e, v) if e in other else own(e, v)
    return lambda e, v: min(rl * v, max(cap, 2. if rl > .3 else cap)) + fl if e in LIGHT else min(r * v, cap) + f


def xlsx(path):
    """Rows of every sheet. A reader of our own, because instrument exports often break the styles that openpyxl insists on; it opens no macros, links or formulas, only stored values."""
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist()) > 300e6:
            raise ValueError("the unpacked workbook is over 300 MB")
        text = lambda s: html.unescape(re.sub("<[^>]+>", "", s)); names = z.namelist()
        shared = [text(x) for x in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode("utf8"), flags=re.S)] if "xl/sharedStrings.xml" in names else []
        for n in sorted((n for n in names if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n)), key=lambda n: int(re.search(r"\d+", n)[0])):
            rows = []
            for r in re.findall(r"<row [^>]*?(?<!/)>(.*?)</row>", z.read(n).decode("utf8"), flags=re.S):
                row = []
                for m in re.finditer(r'<c r="([A-Z]+)\d+"([^>]*?)(?:/>|>(.*?)</c>)', r, flags=re.S):
                    col = 0
                    for c in m[1]:
                        col = 26 * col + ord(c) - 64
                    row += [""] * (col - 1 - len(row)); v = re.search(r"<v>(.*?)</v>", m[3] or ""); kind = (re.search(r't="(\w+)"', m[2]) or [0, ""])[1]
                    row.append(shared[int(v[1])] if kind == "s" and v else text(m[3]) if kind == "inlineStr" else v[1] if v else "")
                rows.append(row)
            yield rows


def delimited(text):
    """Rows of a text table, by whichever of tab, semicolon, comma or spaces gives the widest regular table; then once more split at wide gaps only, for headings such as "Weight %"."""
    lines = text.replace("\0", "").splitlines(); best = []; size = lambda rows: (sum(len(r) > 2 for r in rows), sum(len(r) > 1 for r in rows))
    for d in "\t;,":
        rows = list(csv.reader(lines, delimiter=d))
        if not best or size(rows) > size(best):
            best = rows
    wide = [re.split(r"\s{1,}", l.strip()) for l in lines]
    return [wide if sum(bool(heads(r)) for r in wide) > sum(bool(heads(r)) for r in best) else best, [re.split(r"\s{2,}", l.strip()) for l in lines]]


def symbol(cell):
    """(element, unit, is this an error column) of a heading such as "Cr", "Cr %", "Cr (ppm)", "Cr Err", "Fe K"."""
    m = re.fullmatch(r"\s*([A-Z][a-z]?)(?:\s*(?:K|L|M)(?:[aα]1?)?)?\s*[\(\[]?\s*(wt\.?\s*%|%|ppm|mass\s*%)?\s*[\)\]]?\s*(err(?:or)?|\+/-|±|sd|std|[123]\s*(?:σ|sigma))?\s*\.?", str(cell), flags=re.I)
    if m and m[1] in SYMBOLS:
        return m[1], "ppm" if (m[2] or "").lower() == "ppm" else "%", bool(m[3])


def heads(row):
    h = {i: s for i, c in enumerate(row) if (s := symbol(c))}
    n = len({s[0] for s in h.values() if not s[2]})
    return h if n >= 3 or n == 2 and sum(bool(str(c).strip()) for c in row) - len(h) <= 1 else None          # two elements only if the row names little else


FULL = {n: (e, "%", False) for e, n in (NAMES | dict(Al="aluminum", S="sulphur")).items()} | {n: (e, "%", False) for e, n in NAMES.items()}


def number(c):
    """A cell as a number; 0 when the instrument looked and found nothing; None when it says nothing."""
    s = str(c).strip().replace(" ", "")
    if re.match(r"<|n\.?d\.?$|lod$|bdl$", s, flags=re.I):
        return 0.
    if re.fullmatch(r"[-+]?\d+,\d+(e[-+]?\d+)?(%|(±|\+/-).*)?", s, flags=re.I):
        s = s.replace(",", ".")
    s = re.sub(r"(?<=\d)(%|(±|\+/-).*)$", "", s)
    try:
        v = float(s); return v if v == v and abs(v) < 1e7 else None
    except ValueError:
        return None


MEAN = re.compile(r"(mw|mean|average|avg\.?|mittel(wert)?|x̄)$", re.I); SPREAD = re.compile(r"(sa|sd|rsd|std.*|sa\W.*|.*σ.*|.*confidence.*|min|max)%?$", re.I)


def wide(rows):
    """One row per reading."""
    out = []; head = None; unit = {}; label = {}; title = ""
    for r in rows:
        if h := heads(r):
            if head and set(h) == set(head) and not any(str(c).strip() for c in r[:min(h)][:2]):           # the same columns named twice (PANalytical)
                continue
            head = h; unit = {}; low = [str(c).strip().lower() for c in r]; first = min(h)
            pick = lambda *ws: next((i for w in ws for i, c in enumerate(low) if i not in h and re.match(w, c)), None)
            label = dict(name=pick("field2", r"sample", r"probe", r"specimen", r"name", r"id$", r"reading", r"file"), match=pick(r"alloy ?1", r"grade ?1?$", r"alloy$", r"match ?1"), first=first); continue
        line = " ".join(map(str, r)).strip()
        if m := re.search(r"(?:probe|sample|specimen)(?: name| id)?\s*:\s*(.+?)(?:\s{2,}|\t|$)", line, flags=re.I):
            title = m[1].strip(); continue
        if not head:
            continue
        for i in head:
            if i < len(r) and re.fullmatch(r"\s*\(?\s*(wt\.?\s*%|%|ppm|kcps|cps|mass\s*%)\s*\)?\s*", str(r[i]), flags=re.I):
                unit[i] = str(r[i]).strip("() ").lower()
        v = {i: number(r[i]) for i in head if i < len(r) and str(r[i]).strip()}; v = {i: x for i, x in v.items() if x is not None}
        if len(v) < 2:
            continue
        cell = lambda k: str(r[label[k]]).strip() if label.get(k) is not None and label[k] < len(r) else ""
        tag = next((str(c).strip() for c in r[:label["first"]] if str(c).strip()), ""); f = lambda i: 1e-4 if unit.get(i, head[i][1]) == "ppm" else 1.
        if SPREAD.match(tag):
            continue
        ok = [i for i in v if "cps" not in unit.get(i, "")]
        out.append(dict(name=title or cell("name") or tag, mean=bool(MEAN.match(tag)), match=cell("match"), values={head[i][0]: v[i] * f(i) for i in ok if not head[i][2]}, error={head[i][0]: v[i] * f(i) for i in ok if head[i][2]}))
    groups = defaultdict(list)
    for q in out:
        if q["values"]:
            groups[q["name"]].append(q)
    res = []
    for n, qs in groups.items():
        val = defaultdict(list); err = defaultdict(list)
        means = {e for q in qs if q["mean"] for e in q["values"]}
        for q in qs:
            for e, v in q["values"].items():
                if q["mean"] or e not in means:
                    val[e].append(v)
            for e, v in q["error"].items():
                err[e].append(v)
        m = [q["match"] for q in qs if q["match"]]
        res.append(dict(name=n, composition={e: max(sum(v) / len(v), 0.) for e, v in val.items()}, measured=set(val), error={e: sum(v) / len(v) for e, v in err.items() if e in val}, match=max(set(m), key=m.count) if m else "", readings=len(qs)))
    return res


def tall(rows):
    """One row per element: an EDS quantification table. Weight per cent is taken, never atomic per cent."""
    for k, r in enumerate(rows):
        low = [str(c).strip().lower() for c in r]
        w = next((i for i, c in enumerate(low) if re.match(r"(wt|weight|mass|conc)", c) and not re.search(r"err|sigma|σ|±", c)), None)
        if w is None:
            continue
        comp = {}
        for q in rows[k + 1:]:
            s = next((symbol(c) or FULL.get(str(c).strip().lower()) for c in q[:w] if symbol(c) or str(c).strip().lower() in FULL), None); v = number(q[w]) if w < len(q) else None
            if s and v is not None:
                comp[s[0]] = comp.get(s[0], 0) + max(v, 0) * (1e-4 if "ppm" in low[w] else 1)
            elif comp:
                break
        if len(comp) >= 2:
            return [dict(name="", composition=comp, measured=set(comp), error={}, match="", readings=1)]
    return []


def plain(b):
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("cp1252", "replace")


def read(path):
    p = Path(path)
    if p.stat().st_size > 50e6:
        raise ValueError("the file is over 50 MB")
    if p.read_bytes()[:2] == b"PK":
        sheets = list(xlsx(p))
    else:
        b = p.read_bytes(); text = b.decode("utf16") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else plain(b); sheets = delimited(text)
    for rows in sheets:
        if out := wide(rows) or tall(rows):
            break
    else:
        if any(sum(bool(re.match(r"[A-Z][a-z]?\d?O\d?\b", str(c).strip())) for c in row) >= 2 for rows in sheets for row in rows):
            raise ValueError("this table lists oxides; metals need the elements themselves, in weight per cent")
        raise ValueError("no table of elements found: it needs a column per element, or a row per element with a weight column")
    why = [fault(q["composition"]) for q in out]
    if all(why):
        raise ValueError(why[0] if len(why) == 1 else "no sample can be used: " + "; ".join(dict.fromkeys(why)))
    for q, w in zip(out, why):
        if w:
            print(f"{q['name'] or 'a sample'} left out: {w}", file=sys.stderr)
    return [q for q, w in zip(out, why) if not w]


def fault(comp):
    """Why these numbers can't be a composition in weight per cent, or None."""
    total = sum(comp.values())
    if not total > 0:
        return "no element was found in it"
    if total > 105:
        return f"it adds up to {total:.0f} %, so it isn't weight per cent"
    if .95 <= total <= 1.05 and max(comp.values()) > .5 and max(comp, key=comp.get) in BASE:
        return "it adds up to 1, so these are fractions; give weight per cent"


BASE = {"Fe", "Al", "Cu", "Ni", "Ti", "Mg", "Zn", "Co", "Sn", "Pb", "Zr"}


def typed(text):
    """{element: wt %} from typed text: "Fe=97.4 Cr=1", "18Cr 8Ni", "Ti-6Al-4V", "Fe70Ni30" or "Cr 18, Fe bal"; decimal commas, any case, % and ppm. Says what is wrong instead of guessing."""
    def put(e, v, unit=""):
        e = e.capitalize()
        if e not in SYMBOLS:
            raise ValueError(f"{e!r} isn't an element this tool knows")
        if e in out:
            raise ValueError(f"{e} is given twice")
        out[e] = float(v) * (1e-4 if (unit or "").strip() == "ppm" else 1)
    t = " ".join([text] if isinstance(text, str) else text).strip(); t = re.sub(r"(?<=\d),(?=\d)", ".", re.sub("[−–—]", "-", t)); out = {}; rest = None; n = r"(\d+(?:\.\d*)?|\.\d+)"; unit = r"\s*(%|ppm)?"
    if m := re.search(r"\b([A-Za-z]{1,2})\s*[:=-]?\s*(?:balance|bal|remainder|rest|rem)\b\.?", t, flags=re.I):
        rest = m[1]; t = t[:m.start()] + " " + t[m.end():]
    lead = re.match(r"([A-Za-z]{1,2})[\s-]+(?=\d+(?:\.\d+)?[A-Za-z])", t); body = t[lead.end():] if lead else t; one = rf"{n}{unit}\s*([A-Za-z]{{1,2}})(?![A-Za-z])"
    if re.fullmatch(rf"{one}(?:[\s,;/+-]+{one})*[\s,;.]*", body):                     # amounts in front; an element before them is the rest
        for v, u, e in re.findall(one, body):
            put(e, v, u)
        rest = lead[1] if lead else rest
    elif re.fullmatch(r"(?:[A-Z][a-z]?\d+(?:\.\d+)?){2,}", t):
        for e, v in re.findall(r"([A-Z][a-z]?)(\d+(?:\.\d+)?)", t):
            put(e, v)
        if not 95 <= sum(out.values()) <= 105:
            raise ValueError(f"{t} reads as a formula, not as weight per cent")
    else:
        t = re.sub(r"\s*[=:]\s*", "=", t); t = re.sub(rf"(?<=[A-Za-z])\s+(?={n})", "=", t); t = re.sub(r"(?<=\d)\s+(?=(%|ppm))", "", t)
        for w in filter(None, re.split(r"[\s;,]+", t)):
            m = re.fullmatch(rf"([A-Za-z]{{1,2}})=?{n}(%|ppm)?", w)
            if not m:
                raise ValueError(f"can't read {w!r}; write weight per cent like Fe=97.4 Cr=1 Mo=0.2")
            put(*m.groups())
    if rest:
        put(rest, max(100 - sum(out.values()), 0))
    if w := fault(out):
        raise ValueError(w)
    return out


def symbols(words):
    """Element symbols from a list typed with spaces or commas, in any case."""
    out = [w.capitalize() for w in re.split(r"[\s,;]+", " ".join(words or [])) if w]
    if bad := [w for w in out if w not in SYMBOLS]:
        raise ValueError(f"{', '.join(bad)}: not an element this tool knows")
    return out or None


def show(q, r):
    c = sorted(q["composition"].items(), key=lambda x: -x[1]); L = [f"{q['name'] or 'sample'} ({q['readings']} reading{'s' * (q['readings'] > 1)}): " + ", ".join(f"{e} {v:.3g}" for e, v in c if v > .005)]
    if r["answer"] == "fits":
        L += [f"  {g['name']}{' (also ' + ', '.join(g['also'][:3]) + ')' if g['also'] else ''}  {g['share']:.0%}" for g in r["grades"][:5]] + ([f"  and {r['total'] - 5} more"] if r["total"] > 5 else [])
        L += ["  to narrow it down: " + r["next"]["text"]] if r["next"] else []; L.append("  It is one of these or a near twin that is not in the table.")
    else:
        L.append("  fits no grade in the table" + ("; the nearest:" if r["grades"] else "")); L += [f"  {g['name']}, but {'; '.join(g['off'])}" for g in r["grades"]]
    return "\n".join(L + (["  " + r["note"]] if r.get("note") else []))


if __name__ == "__main__":
    import argparse
    from . import grade
    a = argparse.ArgumentParser(); a.add_argument("file"); a.add_argument("--instrument", default="unknown", choices=list(ERRORS)); a = a.parse_args()
    try:
        found = read(a.file)
    except (ValueError, OSError, csv.Error, KeyError, zipfile.BadZipFile) as e:
        sys.exit(f"{a.file}: {e.strerror if isinstance(e, OSError) else e if isinstance(e, ValueError) else 'the file is damaged or is not a table'}")
    for q in found:
        print(show(q, grade.rank(q["composition"], a.instrument, q["measured"])))
