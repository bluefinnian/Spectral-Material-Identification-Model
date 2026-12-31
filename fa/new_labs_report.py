"""Tables of the one-time check on new laboratories, written from results/new_labs*.csv. No number is typed by hand."""
import numpy as np, pandas as pd

from .fracture import ROOT
from .new_labs import MAIN, READ, UNTAUGHT
from .report import pct

RES = ROOT / "results"
WHAT = {"zenodo 19407211": "treated and new LDPE, PET, PP pieces", "zenodo 4004763": "products sold as bioplastics", "mendeley tnzb85wcdh": "polypropylene grids, some filled", "mendeley gx9mbxvnf2": "PET filaments",
        "zenodo 18306167": "polystyrene", "mendeley kpygrf9fg6 sta": "standard plastics", "mendeley kpygrf9fg6 wea": "weathered debris", "mendeley s4g2y7c7c7": "shop floorings"}


def share(v):
    """A counted share, which can really be all or none, unlike a probability."""
    return f"{100 * v:.0f} %" if v in (0, 1) else pct(v)


def read(name="new_labs.csv"):
    d = pd.read_csv(RES / name, keep_default_na=False)
    d["named"], d["right"] = ~d.answer.isin(["ABSTAIN", "CONFLICT"]), d.answer == d.truth
    d["forced"], d["five"] = d["first"] == d.truth, [t in f.split("|") for t, f in zip(d.truth, d.first_five)]
    return d


def interval(d, num, den=None, n=4000):
    """95 % bootstrap over products or recipes."""
    g = d.groupby("group"); a = g[num].sum().to_numpy(); b = (g[den].sum() if den else g.size()).to_numpy(); i = np.random.default_rng(0).integers(0, len(a), (n, len(a)))
    s = b[i].sum(1); lo, hi = np.percentile(a[i].sum(1)[s > 0] / s[s > 0], [2.5, 97.5])
    return f"{100 * lo:.0f} to {100 * hi:.0f}"


def rates(d):
    k, nm = len(d), int(d.named.sum()); ri = int((d.named & d.right).sum())
    return dict(spectra=k, groups=d.group.nunique(), named=nm, right=ri, forced=int(d.forced.sum()), five=int(d.five.sum()), named_share=share(nm / k), right_share=share(ri / nm) if nm else "", forced_share=share(d.forced.mean()), five_share=share(d.five.mean()),
                named_ci=interval(d, "named"), right_ci=interval(d, "right", "named") if nm else "", forced_ci=interval(d, "forced"), five_ci=interval(d, "five"))


def facts():
    d = read(); s = d[d.channel != "dsc"]; t = s[s.truth != UNTAUGHT]; u = s[s.truth == UNTAUGHT]; tr = read("new_labs_trained.csv")
    return dict(known=rates(t[t.basis == MAIN]), floor=rates(t[t.source == "mendeley s4g2y7c7c7"]), debris=rates(t[t.source == "mendeley kpygrf9fg6 wea"]), silent=int((~u.named).sum()), untaught=len(u), trained={c: rates(x) for c, x in tr.groupby("channel")},
                by_set={k: rates(x) for k, x in t[t.basis == MAIN].groupby(["source", "channel"])}, plastics=sorted(t[t.basis == MAIN].truth.unique()))


def main():
    f, d = facts(), read(); k = f["known"]; s = d[d.channel != "dsc"]
    wrong = s[s.named & ~s.right]; main_wrong = wrong[wrong.basis == MAIN]
    fl = s[s.source == "mendeley s4g2y7c7c7"].copy(); fl["side"] = fl["item"].str.rsplit("-", n=1).str[-1]; pu = fl[(fl.truth == "PVC") & (fl["first"] == "PU")]
    puw = fl[(fl.truth == "PVC") & (fl.answer == "PU")]; p = pd.read_csv(RES / "new_labs_pairs.csv"); dsc = d[d.channel == "dsc"]
    line = lambda n, r: f"| {n} | {r['spectra']} / {r['groups']} | {r['named']} ({r['named_share']}) | {r['right']} of {r['named']} ({r['right_share']}) | {r['forced_share']} | {r['five_share']} |"
    head = "| Set | Spectra / products | Names a material | Right when it names | First guess right | Right one in first five |\n|---|---|---|---|---|---|"
    out = f"""# A one-time check on laboratories the tool has never seen

**On {k['spectra']} infrared and Raman spectra of plastics whose identity was known, the tool named a material for {k['named_share']} and was right on {k['right']} of those {k['named']}. This is not the blind test, which has not been run.** The rules were [written first](new_labs_rules.md), the tool is the one built on corpus version 3, and each spectrum was given once. Five of the sets have joined the training data since (Mendeley tnzb85wcdh, gx9mbxvnf2, kpygrf9fg6 and s4g2y7c7c7 in corpus version 4, Zenodo 18306167 in version 5), so they can never count as unseen again.

## Known materials

{head}
""" + "\n".join(line(f"{WHAT[a]}, {c.replace('raman', 'Raman')} ({a})", r) for (a, c), r in f["by_set"].items()) + f"""
{line('**All**', k)}

95 % intervals over products: names {k['named_ci']} %, right when it names {k['right_ci']} %, first guess {k['forced_ci']} %, first five {k['five_ci']} %.

- **Half of these spectra come from one laboratory and three plastics.** The bioplastic products are the closest to a customer's part, and there the tool did clearly worse.
- Plastics covered: {', '.join(f['plastics'])}. Nothing here tests ABS, PMMA or POM.
- **Never taught:** it stayed silent on {f['silent']} of {f['untaught']} spectra of materials it was never taught.
- DSC alone named nothing for the {len(dsc)} PET filaments, as designed. Its first guess was right for {int((dsc['first'] == dsc.truth).sum())}.
- Two techniques together (infrared, Raman or DSC in pairs) named PET for {int((p.answer == p.truth).sum())} of {len(p)} pairs, but all from three filaments of one maker.

Every wrong name in this group:

| Set | Item | Is | Tool said | Stated probability |
|---|---|---|---|---|
""" + "\n".join(f"| {r.source} | {r.item} | {r.said} | {r.answer} | {pct(float(r.probability))} |" for r in main_wrong.itertuples()) + f"""

## Materials the authors read from a spectrum themselves

{head}
{line('shop floorings, infrared', f['floor'])}
{line('weathered debris, Raman', f['debris'])}

**Floorings are where it failed.** It took {len(pu)} PVC spectra for polyurethane at first guess, and named {len(puw)} of them so. {int((pu.side == 'top').sum())} of the {len(pu)} are of the top side, and so are {int((puw.side == 'top').sum())} of the {len(puw)}. A likely reason is that such floorings often carry a thin polyurethane coat, and this kind of infrared sees only the top few micrometres. I did not check that for these products, so they count as wrong. For a real part: measure a fresh cut, not the surface.

Wrong names: """ + "; ".join(f"{n} {a} called {b} ({'floorings' if 's4g2' in src else 'debris'})" for (src, a, b), n in wrong[wrong.basis == READ].groupby(["source", "said", "answer"]).size().items()) + f""". Each one is in `results/new_labs.csv`.

## The same tool on spectra it was trained on

| Technique | Spectra | Names a material | Right when it names | First guess right |
|---|---|---|---|---|
""" + "\n".join(f"| {c.capitalize()} | {r['spectra']} | {r['named_share']} | {r['right_share']} | {r['forced_share']} |" for c, r in f["trained"].items()) + """

Up to 20 random spectra for each class. The tool holds these very spectra, so this shows memory. It is not a score to quote.
"""
    (ROOT / "reports/new_labs.md").write_text(out)


if __name__ == "__main__":
    main()
