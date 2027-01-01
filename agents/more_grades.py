"""Composition limits of many more alloy grades, read from three published tables.

  python -m agents.more_grades FOLDER        FOLDER holds lax.html, teal.pdf and cu.pdf (addresses in SOURCES)

Two files, because the sources differ in what they allow:
  data/alloys_steel.csv             Laxcon Steels' grade reference, CC BY 4.0: in the repo. Changes made: one row per element, families renamed, notes left out.
  data/raw/alloys_restricted.csv    the Aluminum Association's and the Copper Development Association's lists. Both are copyrighted and state no terms for reuse, so this file is
                                    git-ignored and stays out of the repo and off the website. ident/grade.py uses it when it is there.
"""
import html, re, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parents[1]
SOURCES = {"lax.html": "https://www.laxconsteels.com/grades/", "teal.pdf": "https://www.aluminum.org/sites/default/files/2021-11/TealSheet.pdf", "cu.pdf": "https://datasheets.copper.org/all-alloys.pdf"}
NUM = r"\d*\.?\d+"
ELEMENT = r"(?:[A-Z][a-z]?)"


def limits(s):
    """(min, max, basis) of a printed limit: "16.0-18.0", "≤0.03", "≥0.15" or a bare nominal figure, which is widened by a tenth of itself."""
    s = s.replace("–", "-").replace(" ", "")
    if m := re.fullmatch(f"({NUM})-({NUM})", s):
        return float(m[1]), float(m[2]), "published limit"
    if m := re.fullmatch(f"≤({NUM})", s):
        return 0., float(m[1]), "published limit"
    if m := re.fullmatch(f"≥({NUM})", s):
        return float(m[1]), None, "published limit"
    if m := re.fullmatch(NUM, s):
        v = float(s); return round(.9 * v, 4), round(1.1 * v, 4), "nominal figure, widened here"


def steels(path):
    """Laxcon's page: one table per family, a column per common element, the others in the last one."""
    t = Path(path).read_text(errors="ignore"); out = []; h = ""; strip = lambda s: html.unescape(re.sub("<[^>]+>", "", s)).strip()
    fam = {"Nickel Alloy": "nickel", "Tool Steel": "tool steel", "Carbon Steel": "steel", "Alloy Steel": "steel", "Spring Steel": "steel", "Titanium": "titanium"}
    for s in re.findall(r"<h[23][^>]*>.*?</h[23]>|<table.*?</table>", t, flags=re.S):
        if s.startswith("<h"):
            h = strip(s); continue
        heads = [strip(x) for x in re.findall(r'<th scope="col".*?</th>', s, flags=re.S)]
        for r in re.findall(r'<tr class="gc".*?</tr>', s, flags=re.S):
            name = strip(re.search("<th.*?</th>", r, flags=re.S)[0]); cells = dict(zip(heads[1:], [strip(x) for x in re.findall(r"<td.*?</td>", r, flags=re.S)]))
            rows = {}; other = cells.pop("Other", ""); same = cells.pop("Equivalents", "")
            pairs = [(k.replace(" %", ""), v) for k, v in cells.items() if v]
            pairs += [(m[1], m[2]) for p in other.split("·") if (m := re.match(rf"\s*((?:{ELEMENT}\+)*{ELEMENT})\s*([≤≥]?\s*{NUM}(?:\s*[-–]\s*{NUM})?)", p))]
            for e, v in pairs:
                e = e.replace("Cb", "Nb"); q = limits(v)
                if q is None:
                    print("unread", name, e, v); continue
                if "+" in e:                    # a limit on a sum: each one alone may reach the top, and no lower limit can be set for either, except that niobium stands for Nb+Ta
                    for x in e.split("+"):
                        if x not in rows and x != "N" and x != "C":
                            rows[x] = (q[0] if e == "Nb+Ta" and x == "Nb" else 0., q[1], q[2])
                else:
                    rows[e] = q
            family = fam.get(h, "stainless")
            base = {"nickel": "Ni", "titanium": "Ti"}.get(family, "Fe")
            if "Ni" in rows and family == "nickel":             # nickel has a figure of its own: what is left, if anything, is iron (Invar, Nichrome)
                base = "Fe" if "Fe" not in rows and sum((a + (b if b is not None else a)) / 2 for a, b, _ in rows.values() if a) < 90 else None
            out.append(dict(grade=name, family=family, same=same, rows=rows, balance=base, cite=SOURCES["lax.html"], licence="CC BY 4.0"))
    return out


def aluminium(path):
    """The Teal Sheets: pages with registered compositions, a fixed column per element."""
    import pdfplumber
    out = []
    with pdfplumber.open(path) as p:
        for pg in p.pages[8:25] + p.pages[34:37]:
            big = pg.filter(lambda o: o["object_type"] != "char" or o["size"] >= 5.5); w = big.extract_words(x_tolerance=1.5)
            top = next(x["top"] for x in w if x["text"] == "Si"); col = {x["text"]: (x["x0"] + x["x1"]) / 2 for x in w if abs(x["top"] - top) < 2 and re.fullmatch(ELEMENT, x["text"]) and 100 < x["x0"] < 690 and x["text"] != "By"}
            lo = (next(x for x in w if abs(x["top"] - top) < 2 and x["text"] == "Minimum")["x0"])
            rows = {}
            for x in w:
                if x["top"] > top + 4:
                    rows.setdefault(next((k for k in rows if abs(k - x["top"]) < 2.5), x["top"]), []).append(x)
            for _, r in sorted(rows.items()):
                r.sort(key=lambda x: x["x0"])
                if not re.fullmatch(r"\d{4}[A-Z]?", r[0]["text"]) or r[0]["x0"] > 32:
                    continue
                lim = {}; least = None
                for x in r[1:]:
                    c = (x["x0"] + x["x1"]) / 2; s = x["text"].replace("–", "-")
                    if not re.fullmatch(f"{NUM}(-{NUM})?", s) or c < 105:
                        continue
                    if c >= lo - 2:
                        least = float(s) if "-" not in s else None; continue
                    e, d = min(((k, abs(v - c)) for k, v in col.items()), key=lambda q: q[1])
                    if d < 14:
                        lim[e] = limits(s if "-" in s else "≤" + s)
                if m := re.search(rf"({NUM}) ?Si ?\+ ?Fe", " ".join(x["text"] for x in r)):        # one limit on the sum
                    lim["Si"] = lim["Fe"] = limits("≤" + m[1])
                if least:
                    lim["Al"] = (least, 100., "published limit")
                out.append(dict(grade=r[0]["text"], family="Al", same="", rows=lim, balance=None if least else "Al", cite=SOURCES["teal.pdf"], licence="copyright, no reuse terms found", text=" ".join(x["text"] for x in r)))
    return out


def copper(path):
    """The copper list: a ruled table per page with a pair of columns per element; "Rem" marks the balance."""
    import pdfplumber
    out = []
    def number(s):
        s = re.sub(r"\(\d+\)", " ", s or ""); s = re.sub(r"\bmin\b|\bmax\b", " ", s); return s.split()
    with pdfplumber.open(path) as p:
        for pg in p.pages:
            for t in pg.extract_tables():
                if not t or not (t[0][0] or "").startswith("UNS"):
                    continue
                head = []; last = None
                for c in t[0]:
                    last = re.sub(r"\s+", " ", c) if c else last; head.append(last)
                for r in t[1:]:
                    m = re.match(r"C\d{5}", (r[0] or "").strip())
                    if not m:
                        continue
                    lim = {}; balance = None
                    for i, (h, c) in enumerate(zip(head, r)):
                        if not c or h in ("UNS #", "Status"):
                            continue
                        top = (t[1][i] or "").startswith("Max"); q = number(c)
                        if h and h.startswith("Other"):
                            for v, e in re.findall(rf"({NUM})\s+({ELEMENT})\b", " ".join(q)):
                                a, b = lim.get(e, (0., None)); lim[e] = (a, float(v)) if top else (float(v), b)
                            continue
                        e = re.match(ELEMENT, h or "")
                        if not e or not q:
                            continue
                        e = e[0]
                        if q[0].startswith("Rem"):
                            balance = e; continue
                        if re.fullmatch(NUM, q[0]):
                            a, b = lim.get(e, (0., None)); lim[e] = (a, float(q[0])) if top else (float(q[0]), b)
                    lim = {e: (a, 100. if b is None and a > 30 else b, "published limit") for e, (a, b) in lim.items() if e != balance}
                    out.append(dict(grade=m[0], family="copper", same="inactive" if "inactive" in (r[-1] or "") else "", rows=lim, balance=balance, cite=SOURCES["cu.pdf"], licence="copyright, no reuse terms found"))
    return out


def frame(gs):
    rows = []
    for g in gs:
        for e, (a, b, basis) in g["rows"].items():
            if e != g["balance"]:
                rows.append((g["grade"], g["family"], e, a, b if b is not None else 100. if a >= 5 else round(3 * a, 3), basis if b is not None or a >= 5 else "published minimum, top set here", g["cite"], g["licence"], g["same"]))
        if g["balance"]:
            rows.append((g["grade"], g["family"], g["balance"], None, None, "balance", g["cite"], g["licence"], g["same"]))
    return pd.DataFrame(rows, columns="grade family element min_wt_pct max_wt_pct basis citation licence same_as".split())


if __name__ == "__main__":
    src = Path(sys.argv[1]); a = frame(steels(src / "lax.html")); a.to_csv(ROOT / "data/alloys_steel.csv", index=False)
    b = frame(aluminium(src / "teal.pdf") + copper(src / "cu.pdf")); (ROOT / "data/raw").mkdir(exist_ok=True, parents=True); b.to_csv(ROOT / "data/raw/alloys_restricted.csv", index=False)
    for d in (a, b):
        print(d.groupby("family").grade.nunique().to_dict(), len(d))
