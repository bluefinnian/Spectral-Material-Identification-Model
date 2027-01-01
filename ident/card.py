"""Write reports/ident_card.md from results/: python -m ident.card

Every number comes from a results file. The explanations are written by hand in ident/card_text.py and are checked against the results they speak of.
"""
import json

import numpy as np, pandas as pd, pyarrow.parquet as pq

from agents.harvest import ROOT

from . import bands, card_text as T
from .agree import RULES
from .figures import NAMES, ONE, SERIES, load, lod_ir

P = lambda v: "n/a" if v is None or v != v else "99 %" if .99 < v < 1 else f"{100 * v:.0f} %"  # never a false 100
CI = lambda c: "" if not c or c[0] is None or c[0] != c[0] else f" ({100 * c[0]:.0f} to {100 * c[1]:.0f})"

TOOL = RULES[-1]


def md(rows, head):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(str(v) for v in r) + " |" for r in rows)])


def scores(R):
    rows = []
    for c, r in R.items():
        for m, lab in (("search", "library search"), ("model", "trained model")):
            h = r["held_out"][m]
            within, leaked = (P(r[k][m]["accuracy"]) if k in r else "not possible" for k in ("within", "leaked"))
            rows.append((NAMES[c], lab, within, f"**{P(h['accuracy'])}**{CI(h['accuracy_ci'])}", leaked, P(h["class_recall"]), f"{h['records']:,} / {h['specimens']:,} / {h['sources']}"))
    return md(rows, ["Channel", "Method", "Within source", "Held-out sources (95 % interval)", "Leaked random split", "Held-out, mean over classes", "Held-out records / specimens / sources"])


def operating(R):
    rows = []
    for c, r in R.items():
        for m, lab in (("search", "library search"), ("model", "trained model")):
            h = r["held_out"][m]; a = h["abstain"]
            u = a.get("unseen", {})
            n = sum(v["records"] for v in u.values())
            rows.append((NAMES[c], lab, P(h["accuracy"]), P(a["right_when_answered"]) + CI(a["right_when_answered_ci"]), P(1 - a["answered"]), f"{h['ece']:.2f}",
                         f"{P(sum(v['abstained'] * v['records'] for v in u.values()) / n)} of {n:,}" if n else "none in the test", f"{h['records']:,}"))
    return md(rows, ["Channel", "Method", "Accuracy if forced to answer", "Right when it answers", "Abstains on known materials", "ECE", "Abstains on materials it was never taught", "Records"])


def per_source(r, least=1):
    s, m = r["held_out"]["search"]["by_source"], r["held_out"]["model"]["by_source"]
    return md([(f"`{k}`", n, P(s[k][0]), P(a)) for k, (a, n) in sorted(m.items(), key=lambda q: -q[1][1]) if n >= least], ["Held-out source", "Records", "Search", "Model"])


def confusions(c, r, n=5, without=None):
    p = pd.read_csv(ROOT / f"results/pred_{c}_seed0.csv")
    p = p[p.known & (p.model_label != p.y)]
    p = p[p.source != without]
    if not len(p):
        return "No confusions."
    g = p.groupby(["y", "model_label"]).agg(records=("y", "size"), specimens=("specimen", "nunique"), sources=("source", lambda v: ", ".join(f"`{s}`" for s in sorted(set(v))))).reset_index()
    g = g.sort_values(["records", "specimens"], ascending=False).head(n)
    return md([(a.y, a.model_label, a.records, a.specimens, a.sources, T.cause(c, a.y, a.model_label, a.sources, a.specimens)) for a in g.itertuples()], ["True", "Called", "Records", "Specimens", "Source", "Physical cause"])


def band_table(c):
    t = pd.DataFrame(bands.check(c))
    t.to_csv(ROOT / f"reports/bands_{c}.csv", index=False)
    return t


def lod_table(W):
    f = lambda v: "" if v == "" else "> 50" if v is None or v != v else f"{100 * v:g}"
    return md([(f"**{i}**", *(f(v) for v in W.loc[i])) for i in W.index], ["major \\ minor", *W.columns])


def methods_table(d):
    rows = []
    for (k, m), g in d.groupby(["kind", "method"], sort=False):
        rows.append((k, m, f"{(g.limit_of_detection.notna()).sum()} of {len(g)}", f"{100 * g.limit_of_detection.median():g} %" if g.limit_of_detection.notna().any() else "n/a",
                     *(f"{100 * g[f'rmse_at_{f}'].median():.0f}" for f in ("0.05", "0.2", "0.5"))))
    return md(rows, ["Mixture", "Method", "Pairs found at 50 % or below", "Median limit, where found", "Median rms error at 5 %", "at 20 %", "at 50 %"])


def real_table():
    s = pd.read_csv(ROOT / "results/real_mixtures_summary.csv")
    n = lambda v, k=1: "" if v != v else f"{k * v:.0f}" if k > 1 else f"{v:.2f}"
    return md([(a.set, a.channel, a.method, f"{a.spectra} / {a.specimens}", n(a.rank_correlation), n(a.mean_error, 100), n(a.rms_error, 100)) for a in s.itertuples()],
              ["Real mixture", "Channel", "Method", "Curves / specimens", "Rank correlation", "Mean error, points", "Rms error, points"])


def fusion_tables(f):
    a = md([(t["channels"], t["cases"], P(t["accuracy"]) + CI(t["accuracy_ci"]), P(t["right_when_answered"]), P(1 - t["answered"]), P(t["conflicts"])) for t in f["table"]],
           ["Channels", "Cases", "Accuracy if forced", "Right when it answers", "No answer", "of which CONFLICT"])
    g = md([(NAMES[t["channel"]], f"{100 * t['gain_over_the_others']:+.1f} ({100 * t['ci'][0]:+.1f} to {100 * t['ci'][1]:+.1f})", t["cases"]) for t in f["gains"]], ["Channel added last", "Gain, points (95 % interval)", "Cases that have it"])
    return a, g


def versions():
    t = pd.read_csv(ROOT / "results/versions.csv")
    lab = {"search": "Library search, right if forced", "model": "Trained model, right if forced", "list": "**The list the tool shows, right one first**", "answers": "Answers", "right when it answers": "Right when it answers", "wrong names": "Wrong names", "materials it may not name: names one anyway": "Materials it may not name: names one anyway"}
    f = lambda a, v: "n/a" if v != v else f"{int(v)}" if a.what == "wrong names" else P(v)
    return md([(NAMES[a.channel], lab[a.what], f"{a.records:,} / {a.sources}", f(a, a.old), f(a, a.new) + (f" ({100 * a.gain_lo:+.1f} to {100 * a.gain_hi:+.1f} points)" if a.gain_lo == a.gain_lo else "")) for a in t.itertuples()],
              ["Channel", "What", "Records / sources", "Version 6", "Version 7 (95 % interval of the change)"])


def three_versions():
    """MS/MS: the test spectra that three versions of the tool were all scored on, with the molecule in all three libraries."""
    from .molecules import ROOT as R
    same = pd.read_csv(R / "data/molecules/same_substance.csv").set_index("inchikey14").key
    one = lambda v: v.map(same).fillna(v)
    T, L = {}, {}
    for n, p, j in (("Version 6", "version6/molecules_MSMS_pred.csv", "version6/molecules_MSMS_seed0.json"), ("Version 7 as first delivered", "version7/molecules_MSMS_pred.csv", "version7/molecules_MSMS_seed0.json"),
                    ("Version 7 now", "molecules_MSMS_pred_seed0.csv", "molecules_MSMS_seed0.json")):
        T[n] = pd.read_csv(ROOT / "results" / p).set_index("record_id")
        r = json.loads((ROOT / "results" / j).read_text()); L[n] = r["limits"]["model"], r["library_molecules"]
    ids = sorted(set.intersection(*(set(t.index[t.in_library]) for t in T.values())))
    rows = []
    for n, t in T.items():
        t = t.loc[ids]
        r, a = one(t.molecule_model) == one(t.true), t.score_model >= L[n][0]
        rows.append((n, f"{L[n][1]:,}", P(r.mean()), P(a.mean()), P(r[a].mean()), int((a & ~r).sum())))
    return dict(ms_three=md(rows, ["Tool", "Molecules in the library", "Right one first", "Names", "Right when it names", "Wrong names"]), ms_three_n=f"{len(ids):,}")


def ranking():
    t = pd.read_csv(ROOT / "results/ranking.csv")
    lab = {"search": "library search", "model": "trained model", "both": "**both together**"}
    out = dict(ranking=md([(NAMES[r.channel], "development, each left out in turn" if r.part.startswith("dev") else "held out", lab[r.ranked_by], f"{r.records:,} / {r.sources}", P(r["first"]), P(r.first_average_source), P(r.five)) for _, r in t[~t.ranked_by.str.endswith("line")].iterrows()],
                          ["Channel", "Laboratories", "Ranked by", "Records / sources", "Right one first", "average laboratory", "In the first five"]))
    h = t[t.part == "held out"].set_index(["channel", "ranked_by"])
    for a, c in (("ir", "infrared"), ("ra", "raman")):
        out |= {f"rk_{a}": P(h["first"][c, "both"]), f"rk_{a}_line": P(h["first"][c, "both line"]), f"rk_{a}_model": P(h["first"][c, "model"]), f"rk_{a}_five": P(h.five[c, "both"]), f"rk_{a}_ps": P(h.ps_first[c, "both line"])}
    r = pd.read_csv(ROOT / "results/ranking_infrared.csv")
    r = r[r.known & (r.source == "ps_lids")]
    return out | dict(rk_lids=P((r["both line"] == r.y).mean()), rk_lids_was=P((r.model == r.y).mean()))


def version4():
    """The new laboratories, the labels corrected, the grade step and the nitrile line."""
    from .grades import table as grades
    from .nitrile import table as line
    from .version4 import table as look
    named, what = lambda v: ~v.answer.isin(["ABSTAIN", "CONFLICT"]), {"infrared": "Infrared", "raman": "Raman", "dsc": "DSC", "tga": "TGA", "infrared + dsc": "Infrared with DSC"}
    t = pd.read_csv(ROOT / "results/version7_look.csv")
    t = t[t.channel.notna()]
    q = look(t)
    q = q[(q.taught > 0) & ~q.channel.str.contains("+", regex=False)]
    out = dict(look=md([(what[r.channel], f"`{r.source}`", r.taught, P(r.search_first), P(r["first"]), P(r.five), r.named, r.right) for _, r in q.iterrows()],
                       ["Measurement", "New source", "Spectra", "Search, right one first", "Model, right one first", "In the first five", "Named", "Right when named"]))
    old = pd.read_csv(ROOT / "results/version6_look.csv")
    for v, k, f in ((7, t, t.taught == True), (6, old, old.taught == True)):
        for a, c in (("ir", "infrared"), ("ra", "raman"), ("ds", "dsc"), ("tg", "tga")):
            q = k[f & (k.channel == c)]
            out |= {f"{a}{v}_n": f"{len(q):,}", f"{a}{v}_src": q.source.nunique(), f"{a}{v}_named": int(named(q).sum()), f"{a}{v}_right": int((q.answer == q.y).sum()), f"{a}{v}_m": int((q["rank"] == 1).sum())}
    u = t[(t.taught == False) & ~t.mixed.astype(bool)]
    for a, c in (("ir", "infrared"), ("ra", "raman")):
        out |= {f"un7_{a}": f"{(u.channel == c).sum():,}", f"un7_{a}_named": int(named(u[u.channel == c]).sum())}
    ir = u[(u.channel == "infrared") & named(u)]
    out |= dict(un7_tape=int((ir.source == "tapes_electrical").sum()), un7_paint=int((ir.y == "pigment or paint").sum()))
    one = t[(t.taught == True) & (t.channel == "infrared") & (t.source == "uftir_tamu")]
    out |= dict(ta_n=f"{len(one):,}", ta_spec=one.specimen.nunique(), ta_named=int(named(one).sum()), ta_right=int((one.answer == one.y).sum()))
    rest = t[(t.taught == True) & (t.channel == "infrared") & (t.source != "uftir_tamu")]
    out |= dict(re_n=len(rest), re_src=rest.source.nunique(), re_named=int(named(rest).sum()), re_right=int((rest.answer == rest.y).sum()))
    h = pd.concat([pd.read_csv(ROOT / f"results/teach_{c}.csv") for c in ("infrared", "raman", "tga")])
    out["teach"] = md([(NAMES[r.channel], r.material, f"{r.records} / {r.laboratories}", P(r.found_average_laboratory), r.laboratories_found, "none got it" if r.really_it != r.really_it else P(r.really_it), "**taught**" if r.may_be_named else "looked up") for r in h.itertuples()],
                      ["Channel", "New material", "Records / laboratories", "Found, average unseen laboratory", "Laboratories where it is found", "Really it, when called so", "Decision"])
    out |= dict(te_s_a=P(h[h.channel == "infrared"].taught_before_search_without.iloc[0]), te_s_b=P(h[h.channel == "infrared"].taught_before_search_with.iloc[0]))
    w = pd.read_csv(ROOT / "results/versions.csv").set_index(["channel", "what"])
    gain = lambda c: f"{100 * (w.new[c, 'model'] - w.old[c, 'model']):.1f} points ({100 * w.gain_lo[c, 'model']:+.1f} to {100 * w.gain_hi[c, 'model']:+.1f})"
    untold = "materials it may not name: names one anyway"
    k = pd.read_csv(ROOT / "results/pred_tga_seed0.csv")
    k = k[k.known & ~k.y.str.contains("cement")]
    out |= dict(tga_p_n=len(k), tga_p_s=P((k.search_label == k.y).mean()), tga_p_m=P((k.model_label == k.y).mean()), tga_l_1=P((k.place == 1).mean()), tga_l_5=P((k.place <= 5).mean()))
    before = pd.read_csv(ROOT / "results/tga_before_after.csv")
    new = pd.read_csv(ROOT / "results/thermal_new_laboratories.csv").fillna("")
    whole = lambda v: "" if v == "" else int(v)
    out |= dict(tga_change=md([(r.what, r.records, r.before, r.after) for r in before.itertuples()], ["What", "Curves", "Before", "Now"]),
                thermal_new=md([(r.measurement, r.material, r.curves, r.sources, whole(r.first_before), whole(r.first_now), whole(r.five_now), r.named_before, r.named_now) for r in new.itertuples()],
                               ["Measurement", "Material", "Curves", "Sources", "First before", "First now", "In the first five now", "Named before", "Named now"]))
    out |= dict(ir_old_m=P(w.old["infrared", "model"]), ir_new_m=P(w.new["infrared", "model"]), ds_old_m=P(w.old["dsc", "model"]), ds_new_m=P(w.new["dsc", "model"]), ir_list=P(w.new["infrared", "list"]), ra_list=P(w.new["raman", "list"]), ir_gain=gain("infrared"), ds_gain=gain("dsc"), ra_old_m=P(w.old["raman", "model"]), ra_new_m=P(w.new["raman", "model"]), ir_wr_old=int(w.old["infrared", "wrong names"]), ir_wr_new=int(w.new["infrared", "wrong names"]), ir_un_old=P(w.old["infrared", untold]), ir_un_new=P(w.new["infrared", untold]), ra_wr_old=int(w.old["raman", "wrong names"]), ra_wr_new=int(w.new["raman", "wrong names"]), ra_un_old=P(w.old["raman", untold]), ra_un_new=P(w.new["raman", untold]))
    fu = lambda f: next(r["by_material"] for r in json.loads((ROOT / f).read_text())["table"] if r["channels"] == "infrared + raman")
    a, b = fu("results/version6/fusion_seed0.json"), fu("results/fusion_seed0.json")
    both = sorted(set(a) & set(b))      # the same materials in both, 200 cases each
    out |= dict(fu_new=P(np.mean([b[m]["accuracy"] for m in both])), fu_old=P(np.mean([a[m]["accuracy"] for m in both])), fu_m=len(both), fu_iron=P(b["iron oxide"]["accuracy"]))
    d = pd.read_csv(ROOT / "data/label_proposals.csv")
    ring, nit = d.reason.str.contains("ring"), d.reason.str.contains("nitrile")
    out |= dict(doubts=len(d), doubt_text=f"{int(ring.sum())} were labelled PS and lack the ring line of styrene at 698 cm-1. {int(nit.sum())} were labelled PS or PVC and show the nitrile line of ABS or SAN. "
                + f"{int((d.source == 'ftir_plastics').sum())} come from `ftir_plastics` and {int((d.source == 'ftir_platereader').sum())} from `ftir_platereader`.")
    g = grades(pd.read_csv(ROOT / "results/grades.csv"))
    out["grades"] = md([(r.read_from.replace("infrared", "Infrared").replace("raman", "Raman"), {"PE": "HDPE or LDPE/LLDPE", "PA": "PA6 or PA66", "PET": "PET or PBT"}[r.family], r.part, f"{r.records:,} / {r.laboratories}", P(r.right_if_forced), P(r.says), P(r.right_when_it_says)) for r in g.itertuples()],
                       ["Read from", "Question", "Tested on", "Records / laboratories", "Right if forced", "Says", "Right when it says"])
    out["gr_pe"] = int(g[(g.read_from == "DSC, heating") & (g.family == "PE")].records.iloc[0])
    n = line(pd.read_csv(ROOT / "results/nitrile.csv"))
    ps = n[(n.channel == "infrared") & (n.part == "held out") & (n.y == "PS")].iloc[0]
    out |= dict(ps_with=P(ps.model_with), ps_without=P(ps.model_without))
    out["nitrile"] = md([(NAMES[r.channel], r.part, r.y, f"{r.records:,} / {r.sources}", P(r.model_without), f"**{P(r.model_with)}**", f"{r.named_right_without} / {r.named_wrong_without}", f"**{r.named_right_with} / {r.named_wrong_with}**") for r in n.itertuples()],
                        ["Channel", "Sources", "Material", "Records / sources", "Model right, without the line", "with it", "Named right / wrong, without the line", "with it"])
    q = pd.read_csv(ROOT / "data/label_proposals.csv")
    new = q[q.action == "relabel"]
    ab = pd.read_csv(ROOT / "results/relabel_dev.csv").query("records_of == 'all'").set_index("doubted_spectra")
    one = lambda v: f"{100 * v:.1f} %"
    out |= dict(rl_new=len(new), rl_out=len(q) - len(new), rl_text=", ".join(f"{n} from {a} to {b}" for (a, b), n in new.groupby(["source_label", "new_label"]).size().sort_values(ascending=False).items()),
                rl_a=one(ab.model_right["left out"]), rl_b=one(ab.model_right["new labels"]), rl_an=one(ab.names["left out"]), rl_bn=one(ab.names["new labels"]))
    v = pd.read_csv(ROOT / "results/advice_numbers.csv")
    out["advice_numbers"] = md([(NAMES[r["first"]], r.number, f"{r.cases:,} / {r.materials}", P(r.right_now), f"**{P(r.right_after)}**") for _, r in v.iterrows()], ["Measured first", "Then", "Cases / materials", "Right one first now", "With the number"])
    v = pd.read_csv(ROOT / "results/advice_summary.csv")
    out["advice"] = md([(NAMES[a["first"]], f"{int(a.cases):,} / {int(a.materials)}", P(a.right_now), f"**{P(a.advised)}**", P(a.average), P(a.expected)) for _, a in v.sort_values("first").iterrows()],
                       ["Measured first", "Cases / materials", "Right one first now", "After the advised measurement", "After one picked at random", "The tool's own estimate"])
    from .channels import Channel
    p, ch = pd.read_csv(ROOT / "results/pred_dsc_seed0.csv"), Channel("dsc")
    seg = dict(zip(ch.d.record_id, (json.loads(c).get("segment") or "not stated" for c in ch.d.conditions)))
    p = p[p.known]
    r = (p.model_label == p.y).groupby(p.record_id.map(seg)).agg(["sum", "size"])
    out["dsc_abs"] = P(1 - p.model_answered.mean())
    out["dsc_ramps"] = "Forced to guess, the model is right on " + ", ".join(f"{int(a)} of {int(b)} {'ramps without a stated direction' if k == 'not stated' else k + ' ramps'}" for k, a, b in r.itertuples()) + "."
    return out


def readout_table(seed):
    rows, out = [], {}
    for c in ("infrared", "raman"):
        t = pd.read_csv(ROOT / f"results/readout_{c}.csv")
        q, u = t[t.in_table], t[~t.in_table]
        p = pd.read_csv(ROOT / f"results/pred_{c}_seed{seed}.csv").set_index("record_id").loc[q.record_id]
        a = q.answer != "ABSTAIN"
        rows.append((NAMES[c], q.y.nunique(), f"{len(q):,} / {q.source.nunique()}", P((q.best == q.y).mean()), P(a.mean()), P((q.answer == q.y)[a].mean()), P((p.search_label == p.y).mean()), P((p.model_label == p.y).mean())))
        out[c] = f"{P((u.answer == 'ABSTAIN').mean())} of {len(u):,}"
    return md(rows, ["Channel", "Materials in the table", "Records / sources", "Table lookup, forced", "Table lookup answers", "Right when it answers", "Library search", "Trained model"]), out


def new_routes():
    e, f = pd.read_csv(ROOT / "results/eds_corpus_summary.csv"), pd.read_csv(ROOT / "results/xrd_measured_vs_SIMULATED.csv")
    s = pd.read_csv(ROOT / "results/phase_measured_summary.csv")
    n = lambda v: "" if v != v else f"{int(v):,}"
    group = {"all": "all", "CNRS": "CNRS, compounds", "HKUST": "HKUST, simple solids", "USC": "USC, metal films"}
    rows = [("Crystal system" if q.test == "crystal system" else "Phase", group[q.patterns_from] if q.test == "crystal system" else f"{q.given}; phase {'in' if q.phase_in_library == 'yes' else 'NOT in'} the library", n(q.patterns), n(q.answered), n(q.right), n(q.near_relative), n(q.best_guess_right), n(q.in_first_five)) for q in s.itertuples()]
    p = pd.read_csv(ROOT / "results/crystal_system_measured.csv"); a = p.answer != "ABSTAIN"
    rows.insert(1, ("Crystal system", f"papers, {p.material.nunique()} simple solids", len(p), int(a.sum()), int((p.answer == p.true)[a].sum()), "", int((p.best_system == p.true).sum()), ""))
    k = pd.read_parquet(ROOT / "corpus/tables/known_values.parquet", columns=["property", "convention"])
    st = lambda p: (k.property == p) & ~k.convention.fillna("not stated").str.contains("not stated")
    th = pd.read_csv(ROOT / "results/readout_thermal.csv")
    x = s.iloc[0]
    return dict(xs_ans=int(x.answered), xs_wrong=int(x.answered - x.right), eds=md([(q.instrument, f"{q.kv:g}", q.spectra, q.materials, P(q.elements_found), P(q.false_element_above_5_percent)) for q in e[(e.kv == 5) | (e.spectra >= 13)].itertuples()],
                       ["Detector", "Beam, keV", "Spectra", "Materials", "Elements found", "Materials with a false element above 5 %"]),
                phase=md(rows, ["Question", "Patterns", "Number", "Answered", "Right", "Near relative", "Best guess right", "Right one in the first five"]), lib_n=f"{pq.read_metadata(ROOT / 'corpus/tables/xrd_library_SIMULATED.parquet').num_rows:,}",
                kv_ir=int((k.property == "band_infrared").sum()), kv_ra=int((k.property == "band_raman").sum()), kv_tm=int((k.property == "Tm").sum()), kv_tg=int((k.property == "Tg").sum()), kv_tm_ok=int(st("Tm").sum()), kv_tg_ok=int(st("Tg").sum()),
                th_n=len(th), th_a=int((th.answer != "ABSTAIN").sum()), eds_n=int(e.spectra.sum()), xrd_n=len(f), fit_n=int((f.answer != "ABSTAIN").sum()))


def untaught(seed=0):
    """The shortlist of untaught materials (ident/names.py) and the cases with one odd measurement (ident/fusion.py)."""
    n = pd.read_csv(ROOT / "results/names_summary.csv")
    ab = lambda r, k: f"{P(r[k + '_before'])} / **{P(r[k])}**"
    head3 = ["Right one first, before / now", "In the first five, before / now", "In the first ten, before / now"]
    main = n[~n.group.str.startswith("minerals:")]
    t = md([(NAMES[r.channel], r.group, r.used, f"{r.spectra} / {r.names} / {r.laboratories}", r.compared, *(ab(r, k) for k in ("first", "five", "ten"))) for _, r in main.iterrows()],
           ["Channel", "Untaught materials", "Used", "Spectra / names / laboratories", "Names to choose from", *head3])
    split = md([(NAMES[r.channel], r.group.split(": ")[1], f"{r.spectra} / {r.names} / {r.laboratories}", *(ab(r, k) for k in ("first", "five", "ten"))) for _, r in n[n.group.str.startswith("minerals:")].iterrows()],
               ["Channel", "Minerals, spectrum alone", "Spectra / names / laboratories", *head3])
    j = pd.read_csv(ROOT / "results/names_pairs_summary.csv")
    pair = md([(dict(raman="Raman", both="infrared and Raman").get(r.measured, r.measured), r.used, f"{r.pairs} / {r.names}", *(ab(r, k) for k in ("first", "five", "ten"))) for _, r in j.iterrows()], ["Measured", "Used", "Pairs / names", *head3])
    o = pd.read_csv(ROOT / f"results/fusion_odd_seed{seed}.csv")
    q = md([(r.sources, r.measurements, r.cases, f"{r.n:,}", f"{P(r.right_before)} / {P(r.wrong_before)}", f"**{P(r.right)}** / {P(r.wrong)}", P(r.conflict), P(r.abstain), "" if r.odd_named != r.odd_named else P(r.odd_named)) for _, r in o.iterrows()],
           ["Sources", "Measurements", "Cases", "Number", "Named right / wrong, before", "Named right / wrong, now", "CONFLICT", "No name", "Odd one named, when the answer is right"])
    w = {}
    for m in json.loads((ROOT / f"results/fusion_seed{seed}.json").read_text())["table"][-1]["by_material"].items():
        for k, v in m[1]["said_wrongly"].items():
            w[m[0], k] = w.get((m[0], k), 0) + v
    top = sorted(w.items(), key=lambda v: -v[1])[:2]
    wrong = f"Its most common wrong names, all four together: {' and '.join(f'{a} called {b} ({v} cases)' for (a, b), v in top)}."
    head = """**The untaught materials are also offered as a shortlist of names**, never as an answer. The test compares each spectrum with those of other laboratories only, and every name counts once. "With its elements" uses the elements of the ideal formula, so a real EDS or XRF result will do somewhat worse.

**Minerals are now compared in a way of their own** ([ident/minerals.py](../ident/minerals.py)). "Before" is the comparison made for plastics, asked the same questions. The new one starts at lower wavenumbers (400 cm-1 in infrared, 100 in Raman), compares the square root of the intensity so that one strong band cannot decide alone, and lets a Raman curve slide by up to 8 cm-1. Names for one substance, such as red lead and minium, now count as one; that alone moved infrared from 16 to 19 % right first, and hardly touched Raman. The rule that holds back a plastic's name was not touched.

"""
    mid = """

I chose the comparison on half of the mineral names and then scored the other half. The gain in Raman holds on names it was not chosen on. In infrared the gain there is too small to count. The infrared average of old and new comparison was settled after I had seen the second half once with the new comparison alone.

"""
    tail = """

- **What holds infrared back is how the spectrum was measured, not the comparison.** Two in three of the infrared test spectra are light reflected from powder, nearly all from one laboratory, and the same minerals are otherwise on file as ATR spectra from another. The two kinds look different for a mineral. Where another laboratory measured the mineral in contact or transmission too, infrared does far better. I also tried to compute the reflection of a powder from the ATR spectra (Kramers-Kronig, then Hapke's scattering), and it did not help.
- **More minerals with a second laboratory would help most.** Only names measured in two laboratories can be tested, and most minerals on file come from one.
- "Contact or transmission" means every spectrum not marked as reflection; many sources do not say how they measured.

**Infrared and Raman of one mineral go into one list.** The likenesses are added. These pairs are put together from different spectra of the same mineral, not measured on one sample, and spectra marked as reflection are left out of the infrared half. There are few minerals to test this on, so take the figures as a direction.

"""
    return dict(names=head + t + mid + split + tail + pair, odd=q, fusion_wrong=wrong)


def powder():
    """Powder diffraction beside the other techniques, from ident/powder.py."""
    s = pd.read_csv(ROOT / "results/powder_summary.csv"); i = json.loads((ROOT / "results/powder_info.json").read_text())
    c = lambda v, n: "" if v != v else f"{P(v / n)}"
    route = {("mineral or compound", "lines"): "phase search, pattern alone", ("mineral or compound", "elements"): "phase search, pattern and elements", ("main structure of a metal", "lines"): "free cell fit, pattern alone",
             ("named class", "search"): "library search", ("named class", "model"): "trained model"}
    row = lambda a: (f"{a.patterns} / {a.sources}", c(a["first"], a.patterns), c(a.in_5, a.patterns), c(a.in_10, a.patterns), a.named, a.named_right)
    q = s[s.group == "all"]; g = s[s.group != "all"]
    head = ["Patterns / sources", "Right one first", "In the first five", "In the first ten", "Named", "Right when named"]
    out = dict(pw_all=md([(a.question, route[a.question, a.route], *row(a)) for _, a in q.iterrows()], ["Question", "Read by", *head]),
               pw_split=md([(a.question, route[a.question, a.route], a.group, *row(a)) for _, a in g.iterrows()], ["Question", "Read by", "Group", *head]))
    n = pd.DataFrame(i["records"]).groupby("method").n.sum()
    for (k, r), t in q.set_index(["question", "route"]).iterrows():
        k = {"mineral or compound": "min", "main structure of a metal": "met", "named class": "cls"}[k] + "_" + r[:3]
        out |= {f"pw_{k}_{v}": int(t[v]) for v in ("patterns", "sources", "named", "named_right")} | {f"pw_{k}_{v}": c(t[v], t.patterns) for v in ("first", "in_5", "in_10")}
    return out | dict(pw_n=f"{int(n.sum()):,}", pw_powder=f"{int(n['powder']):,}", pw_not=int(n["not stated"]), pw_graz=int(n.get("grazing incidence", 0)), pw_classes=", ".join(i["classes"]), pw_min_ele_wrong=out["pw_min_ele_named"] - out["pw_min_ele_named_right"])


def miller():
    t = pd.read_csv(ROOT / "results/miller_2022_summary.csv")
    q = dict(zip(("shown", "claimed", "untaught"), t.itertuples()))
    rows = [("The spectrum shows the labelled material", q["shown"]), ("Every label the tool knows, right or not", q["claimed"])]
    rows = [(n, f"{a.spectra} / {a.specimens}", int(a.classes), P(a.search), P(a.model), int(a.answered), int(a.answered_right)) for n, a in rows]
    u = q["untaught"]
    table = md(rows + [("Materials never taught", f"{u.spectra} / {u.specimens}", "", "", "", int(u.answered), 0)],
               ["Miller 2022", "Spectra / specimens", "Materials", "Library search", "Trained model", "Both agree and answer", "Of those, right"])
    return dict(miller=table, mi_n=q["shown"].spectra, mi_lo=f"{100 * .025 ** (1 / q['shown'].specimens):.0f}", mi_u=int(u.answered), mi_un=u.spectra)


def pairs(seed):
    """One technique against two."""
    from .pairs import PAIRS, tag
    d = pd.read_csv(ROOT / f"results/pairs_materials_seed{seed}.csv")
    row = lambda a: (a.pair if a.used.count("+") == 0 and a.used == a.pair.split(" + ")[0] else "", a.used if "+" not in a.used else "**both**", int(a.materials), f"**{P(a['first'])}** ({P(a.first_lo)[:-2]} to {P(a.first_hi)})", P(a.three), P(a.five), P(a.answered), P(a.right_when_answered), P(a.conflicts))
    head = ["Pair", "Used", "Materials", "Right one first (95 % interval)", "In the first three", "In the first five", "Named", "Right when named", "Conflict"]
    out = {"pair_mat": md([row(a) for _, a in d[d.sources == "all"].iterrows()], head), "pair_mat_clean": md([row(a) for _, a in d[(d.sources == "without the two odd sources") & (d.pair == "infrared + raman")].iterrows()], head)}
    e = d[(d.sources == "without EVA") & (d.used == "infrared + raman")].iloc[0]
    out |= dict(pair_noeva=P(e["first"]), pair_noeva_named=P(e.answered), pair_noeva_right=P(e.right_when_answered))
    out["pair_irra"] = P(d[(d.sources == "all") & (d.used == "infrared + raman")]["first"].iloc[0])
    rows = []
    for p in PAIRS:
        r = json.loads((ROOT / f"results/pairs_{tag(p)}_seed{seed}.json").read_text())
        a, b = p.split("+")
        for i, (k, n) in enumerate((("a", a + " search"), ("b", b + " search"), ("search", "both, scores added"), ("model", "both, trained model"))):
            if k not in r["scores"]:
                continue
            s = r["scores"][k]
            rows.append((p.replace("+", " + ") if not i else "", n.replace("EI", "GC-MS type"), f"{r['both_n']:,} / {r['both_molecules']:,}" if not i else "", f"**{P(s['first'])}**{CI(s['first_ci'])}", P(s["five"]), P(s["ten"]), P(s["answered"]) if "answered" in s else "", ("n/a" if s["right_when_answered"] is None else P(s["right_when_answered"])) if "answered" in s else "", f"{P(s['none_abstained'])} of {s['none_n']}" if "answered" in s else ""))
    out["pair_mol"] = md(rows, ["Pair", "Used", "Pairs of spectra / molecules", "Right one first (95 % interval)", "In the first five", "In the first ten", "Named", "Right when named", "Abstains when neither library has it"])
    return out


def techniques():
    """The added techniques, alone and with a second measurement."""
    t = pd.read_csv(ROOT / "results/techniques_narrowing.csv")
    rows = [(a.technique.replace("Optical constants (n, k)", "Refractive index"), a.used, f"{a.records} / {a.materials}", int(a.compared), f"**{P(a['first'])}**" + (CI([a.first_lo, a.first_hi]) if a.materials > 1 else ""), P(a.five), P(a.ten), "" if a.elements_alone != a.elements_alone else P(a.elements_alone)) for _, a in t.iterrows()]
    out = dict(tech=md(rows, ["Technique", "Used", "Records / materials", "Materials to choose from", "Right one first (95 % interval)", "In the first five", "In the first ten", "By the elements alone"]))
    s = pd.read_csv(ROOT / "results/techniques_index_second.csv")
    s = s.groupby(["channel", "plastic"]).agg(labs=("laboratory", "size"), spectra=("spectra", "first"), alone=("alone_first", "mean"), both=("both_first", "mean"), three=("alone_three", "mean"), both3=("both_three", "mean")).reset_index()
    out["tech_index"] = md([(a.channel, a.plastic, a.spectra, a.labs, P(a.alone), P(a.both), P(a.three), P(a.both3)) for a in s.itertuples()], ["Spectrum", "Plastic", "Held-out spectra", "Laboratories for the index", "Spectrum alone, first", "With the index, first", "Spectrum alone, first three", "With the index, first three"])
    w = pd.read_csv(ROOT / "results/techniques_waxs.csv")
    n = w.answer_elements != "ABSTAIN"
    return out | dict(wx_all=len(w), wx_named=int(n.sum()), wx_right=int((n & (w.rank_elements == 1)).sum()), wx_first=int((w["rank"] == 1).sum()), wx_bare=int((w.answer != "ABSTAIN").sum()))


def seeds():
    """Five random starts of the training, and the full sweep on dev sources."""
    t = pd.read_csv(ROOT / "results/seeds.csv")
    r = lambda v: "n/a" if v.isna().all() else P(v.min()) if P(v.min()) == P(v.max()) else f"{P(v.min())} to {P(v.max())}"
    lab = {"model": "trained model alone", "both agree": "model and search agree", "fusion": "all four spectra together"}
    rows = [(NAMES.get(c, c), lab[m], r(g.accuracy), r(g.answered) if g.answered.any() else "never answers", r(g.right_when_answered)) for (c, m), g in t[t.method != "search"].groupby(["channel", "method"], sort=False) if m != "both agree" or g.answered.any()]
    w = pd.read_csv(ROOT / "results/sweep/sweep_full.csv")
    best = w.sort_values("source_mean_accuracy", ascending=False).groupby("channel").first()
    used = {"infrared": "cnn", "raman": "cnn", "dsc": "trees"}
    s = [(NAMES[c], int((w.channel == c).sum()), P(w[(w.channel == c) & (w.model == m)].source_mean_accuracy.iloc[-1 if c == "dsc" else 0]), P(best.source_mean_accuracy[c]), f"{best.model[c]} {best.options[c]}".replace("{}", "").strip()) for c, m in used.items()]
    return dict(seed_table=md(rows, ["Channel", "Answer from", "Right if forced", "Answers", "Right when it answers"]), sweep_table=md(s, ["Channel", "Settings tried", "Setting in use, dev sources", "Best setting, dev sources", "Best setting"]))


def draws():
    """Scores with other laboratories held out: search for infrared and Raman, both for DSC."""
    d = pd.read_csv(ROOT / "results/laboratory_draws.csv"); rows, num = [], {}
    for c, m in (("infrared", "search"), ("raman", "search"), ("dsc", "search"), ("dsc", "model")):
        g = d[(d.channel == c) & (d.draw >= 0)]; fixed = d[(d.channel == c) & (d.draw < 0)][m].iloc[0]
        r = g.groupby(g.draw // 5).apply(lambda q: np.average(q[m], weights=q.held)); num[c, m] = r.mean(), fixed
        rows.append((NAMES.get(c, c), {"search": "library search", "model": "trained model"}[m], P(fixed), f"**{P(r.mean())}**", f"{P(r.min())} to {P(r.max())}", f"{P(g[m].min())} to {P(g[m].max())}"))
    return dict(draw_table=md(rows, ["Channel", "Method", "Fixed held-out set", "All laboratories, average of 4 rounds", "Lowest and highest round", "Lowest and highest single run"]), draw_dsc=P(num["dsc", "model"][0]), draw_dsc_fixed=P(num["dsc", "model"][1]))


def metals():
    """Counts of the free-cell route on alloys not seen before, from ident/metal_report.py."""
    m = json.loads((ROOT / "results/metals_summary.json").read_text())["held out, alloys and metals"]
    return {f"mt_{k}": m[k] for k in ("patterns", "sources", "named", "right_main", "family_asked", "family_first", "old_route_named")}


def more_numbers():
    """Density and CHNS as a second measurement, whole pyrolysis runs, and near-infrared from laboratories the tool had never seen."""
    v = pd.read_csv(ROOT / "results/values_second.csv")
    v = v[~v.mixed]
    g = v.groupby(["channel", "second", "plastic"]).agg(spectra=("spectra", "first"), a=("alone_first", "mean"), b=("both_first", "mean"), a3=("alone_three", "mean"), b3=("both_three", "mean")).reset_index()
    m = g.groupby(["channel", "second"]).agg(plastics=("plastic", lambda p: ", ".join(p)), spectra=("spectra", "sum"), a=("a", "mean"), b=("b", "mean"), a3=("a3", "mean"), b3=("b3", "mean")).reset_index()
    head = ["Right one first: alone", "with the number", "In the first three: alone", "with the number"]
    out = dict(nu_table=md([(r.channel, r.second, r.plastics, f"{r.spectra:,}", P(r.a), f"**{P(r.b)}**", P(r.a3), P(r.b3)) for r in m.itertuples()], ["Spectrum", "Number", "Plastics", "Held-out spectra"] + head))
    k = g[(g.channel == "raman") & (g.second == "density")].set_index("plastic")
    out |= {f"nu_{c}_{w}": P(k.loc[c, w]) for c in ("PET", "PP", "PVC") for w in "ab"}
    t, u = (pd.read_csv(ROOT / f"results/pyrolysis_runs{s}.csv") for s in ("", "_uncleaned"))
    row = lambda n, r: (n, len(r), int(r.compared.median()), f"**{P((r['rank'] == 1).mean())}**", P((r["rank"] <= 5).mean()), P((r["rank"] <= 10).mean()))
    out["py_runs"] = md([row(w, t[t.way == w]) for w in ("sum of the run", "separate products", "both")] + [row("both, impurities of the set-up left in", u[u.way == "both"])], ["What is compared", "Runs", "Plastics to choose from", "Right one first", "In the first five", "In the first ten"])
    s = pd.read_csv(ROOT / "results/pyrolysis_second.csv")
    s = s.assign(a=s.alone == 1, b=s.both == 1, a5=s.alone <= 5, b5=s.both <= 5).groupby(["second", "run"])[["a", "b", "a5", "b5"]].mean().reset_index().groupby("second")
    out["py_second"] = md([(k, len(r), P(r.a.mean()), f"**{P(r.b.mean())}**", P(r.a5.mean()), P(r.b5.mean())) for k, r in s], ["Number", "Runs", "Right one first: run alone", "with the number", "In the first five: run alone", "with the number"])
    n = pd.read_csv(ROOT / "results/near_infrared.csv")
    n["named"] = n.answer != "ABSTAIN"
    k, x = n[n.taught], n[~n.taught]
    names = {"nir_hsi_types": "sorting laboratory, pieces", "nir_farm_film": "farm film, thin and black"}
    out["nir_table"] = md([(names.get(s, s.replace("madlib, ", "MADLib, ")), len(g), P((g["rank"] == 1).mean()), P((g["rank"] <= 3).mean()), int(g.named.sum()), int((g.answer == g.plastic).sum())) for s, g in k.groupby("source")], ["Laboratory", "Curves", "Right one first", "In the first three", "Named", "Right when named"])
    from .new_laboratory import summary
    z = summary(pd.read_csv(ROOT / "results/new_laboratory.csv"))
    z = z[~z.used.str.contains("density")]
    out["lab_table"] = md([(r.used, r.taught, P(r["first"]), P(r.three), int(r.named), int(r.named_right), r.conflict) for _, r in z.iterrows()], ["Measurement", "Pieces", "Right one first", "In the first three", "Named", "Right when named", "Conflict reported"])
    return out | dict(nir_abs=int(((k.plastic == "ABS") & (k.answer == "PS")).sum()), nir_n=len(k), nir_named=int(k.named.sum()), nir_right=int((k.answer == k.plastic).sum()), nir_x=len(x), nir_x_named=int(x.named.sum()))


def molecules(seed):
    from .molecules import interval
    lab = {"EI": "Mass spectrum, GC-MS type (EI)", "MS/MS": "Mass spectrum, MS/MS", "13C": "13C NMR", "1H": "1H NMR"}
    rows, out, one = [], {}, lambda v: "n/a" if v is None else P(v)
    for f, n in lab.items():
        r = json.loads((ROOT / f"results/molecules_{f.replace('/', '')}_seed{seed}.json").read_text())
        q = pd.read_csv(ROOT / f"results/molecules_{f.replace('/', '')}_pred_seed{seed}.csv")
        q = q[q.in_library]
        d = q.right_model.astype(float) - q.right_search.astype(float)
        lo, hi = interval(d.to_numpy(), q.group.to_numpy())
        for m, a in (("library search", r["search"]), ("trained model", r["model"])):
            rows.append((n, m, f"{a['records']:,} / {a['molecules']:,} / {a['groups']:,}", f"**{P(a['accuracy'])}**{CI(a['accuracy_ci'])}", P(a["in_first_five"]), P(a["same_formula"]) if f in ("EI", "MS/MS") else "", P(a["answered"]), one(a["right_when_answered"]), P(a["abstained_on_them"]) + f" of {a['not_in_library']:,}", one(a["all_answers_right"])))
        k = f.replace("/", "")
        out |= {f"mo_first_{k}": P(r['model']['accuracy']), f"mo_ans_{k}": P(r["model"]["answered"]), f"mo_right_{k}": P(r["model"]["right_when_answered"]) if r["model"]["right_when_answered"] else "n/a", f"mo_dev_{k}": r["dev_queries_in_library"], f"mo_lib_{k}": f"{r['library_spectra']:,} spectra of {r['library_molecules']:,} molecules", f"mo_gain_{k}": f"{100 * d.mean():+.1f} points ({100 * lo:+.1f} to {100 * hi:+.1f})"}
    who = pd.read_parquet(ROOT / "corpus/molecules/nmr.parquet", columns=["authors"]).authors
    out["mo_authors"] = f"{int(who.str.startswith('authors of the paper').sum()):,} of the {len(who):,} NMR spectra name the paper by its DOI, because no author list was found for it."
    t = pd.read_csv(ROOT / "results/pyrolysis.csv")
    py = md([({"alm_pygcms": "first", "pe_soil_pygcms": "second"}[g.laboratory.iloc[0]], g.true.iloc[0], g.specimen.iloc[0], len(g), int((g["first"] == g.true).sum()), int((g["first"] == "tie").sum()), int((~g["first"].isin(["tie", "none"]) & (g["first"] != g.true)).sum()), int((g["first"] == "none").sum())) for _, g in t.groupby(["laboratory", "true", "specimen"])],
            ["Laboratory", "Plastic", "Specimen", "Runs", "Right one ranked first", "Tie", "Wrong one first", "Nothing recognised"])
    return out | dict(molecules=md(rows, ["Spectrum", "Method", "Spectra / molecules / laboratories or papers", "Right molecule (95 % interval)", "In the first five", "Right formula", "Answers", "Right when it answers", "Abstains when the molecule is not in the library", "Right, all answers"]), pyrolysis=py)


def answers(c, seed, without=None):
    p = pd.read_csv(ROOT / f"results/pred_{c}_seed{seed}.csv")
    p = p[p.known & (p.source != without)]
    a = p[p.model_answered]
    right = (a.model_label == a.y).mean()
    return P(len(a) / len(p)), "more than 99 %" if .995 <= right < 1 else P(right), int((a.model_label != a.y).sum())


def few(r):
    n = [v[1] for v in r["held_out"]["model"]["by_source"].values()]
    return f"{sum(k < 25 for k in n)} of the {len(n)}"


def split_source(c, source, seed):
    p = pd.read_csv(ROOT / f"results/pred_{c}_seed{seed}.csv")
    p = p[p.known]
    k = p.source == source
    return [P((q[f"{m}_label"] == q.y).mean()) for q in (p[k], p[~k]) for m in ("search", "model")] + [f"{int(k.sum()):,}", f"{len(p):,}"]


def main(seed=0):
    R, f = load(seed), json.loads((ROOT / f"results/fusion_seed{seed}.json").read_text())
    d = pd.read_csv(ROOT / "results/ir_lod_SYNTHETIC.csv")
    x = pd.read_csv(ROOT / "results/xrd_lod_SIMULATED.csv")
    iv = json.loads((ROOT / f"results/ir_interval_SYNTHETIC_seed{seed}.json").read_text())
    B = {c: band_table(c) for c in ("infrared", "raman")}
    fa, fg = fusion_tables(f)
    pct = lambda v: "> 50" if not v <= .5 else f"{100 * v:g}"
    x["cell"] = [pct(v) + ("" if a == b else f" ({pct(a)} to {pct(b)})") for v, a, b in zip(x.limit_of_detection, x.low, x.high)]
    xt = md([(a.major, a.minor, *a[3:]) for a in
             x.assign(k=x.method).pivot(index=["major", "minor"], columns="k", values="cell").reset_index()[["major", "minor", "full-pattern least squares", "curve resolution (MCR-ALS)", "matrix factorisation (NMF)"]].itertuples()],
            ["major", "minor", "full pattern fit", "MCR-ALS", "NMF"])
    blocks = dict(corpus=R["infrared"]["corpus"], scores=scores(R), operating=operating(R), fusion=fa, gains=fg, fusion_real=T.real_cases(pd.read_csv(ROOT / f"results/fusion_real_seed{seed}.csv")),
                  methods=methods_table(d), xrd=xt, real=real_table(), xrd_series=f"{x.series.iloc[0]:,}", xrd_seeds=int(x.seeds.iloc[0]), ir_series=int(d.series.iloc[0]),
                  iv_unknown=f"{100 * iv['unknown']['median_width_synthetic']:.0f}", iv_known=f"{100 * iv['known']['median_width_synthetic']:.0f}", iv_cov=P(iv["unknown"]["coverage_synthetic"]), iv_cov_known=P(iv["known"]["coverage_synthetic"]))
    for kind, tag in (("polymer pair", "pairs"), ("mineral filler", "fillers")):
        L = lod_ir(d[d.kind == kind], (ONE, SERIES))
        blocks |= {f"lod_{tag}_one": lod_table(L[ONE]), f"lod_{tag}_series": lod_table(L[SERIES])}
    for c, r in R.items():
        blocks |= {f"src_{c}": per_source(r), f"conf_{c}": confusions(c, r), f"classes_{c}": ", ".join(r["classes"]), f"n_dev_{c}": f"{r['dev_records']:,}"}
    for c, t in B.items():
        blocks[f"n_bands_{c}"] = len(t)
    A = {c: json.loads((ROOT / f"results/agree_{c}_seed{seed}.json").read_text()) for c in ("infrared", "raman", "reflectance")}
    lab = {"search": "search alone", "model": "model alone", "agree": "both agree", TOOL: "**both agree, and nothing untaught is closer**"}
    blocks["agree"] = md([(NAMES[c], q["sources"], lab[q["rule"]], P(q["answers_known"]), P(q["right_when_answered"]), P(q["abstains_unfamiliar"]) + f" of {q['unfamiliar_records']:,}" if q["unfamiliar_records"] else "none there", P(q.get("no_wrong_name_unfamiliar")))
                          for c in A for q in A[c]["rules"] if c != "reflectance" or q["rule"] != TOOL], ["Channel", "Sources", "Answers when", "Answers known materials", "Right when it answers", "Abstains on unfamiliar materials", "Abstains or names a close relative"])
    blocks["removed"] = md([(NAMES[c], q["removed"], f"{q['records']} / {q['specimens']}", P(q["search"]), P(q["model"]), P(q["agree"]), P(q[TOOL])) for c in ("infrared", "raman") for q in A[c]["removed_class_abstained"]],
                           ["Channel", "Class removed from training", "Records / specimens", "Search abstains", "Model abstains", "Both-agree rule abstains", "The tool abstains"])
    q = next(q for q in A["infrared"]["rules"] if q["rule"] == TOOL and q["sources"] == "held out")
    blocks |= dict(ag_ans=P(q["answers_known"]), ag_right=P(q["right_when_answered"]))
    bg = json.loads((ROOT / "results/raman_background.json").read_text())
    blocks |= dict(conf_infrared_rest=confusions("infrared", R["infrared"], without="ftir_filter"), conf_raman_rest=confusions("raman", R["raman"], without="raman_duv"), src_infrared=per_source(R["infrared"], 20), bg_auc=bg["auc_background"], bg_n=f"{bg['misread']} misread of {bg['records']}")
    g = json.loads((ROOT / f"results/ir_mixture_gate_seed{seed}.json").read_text())
    blocks |= dict(gate_cut=P(g["second_share_above"]), gate=md([("pure, as recorded" if r["kind"] != "SYNTHETIC" else "pure, through the SYNTHETIC distortions" if not r["fraction"] else f"SYNTHETIC blend, {100 * r['fraction']:.0f} % minor", r["spectra"], P(r["both"]), P(r["sure"])) for r in sorted(g["rates"], key=lambda r: (r["kind"] == "SYNTHETIC", r["fraction"]))],
                      ["Spectrum", "Spectra", "Tool says mixture", "Tool names one material"]))
    blocks["versions"] = versions()
    v = pd.read_csv(ROOT / "results/versions.csv")
    blocks["old_ir_wrong"] = int(v[(v.channel == "infrared") & (v.what == "wrong names")].old.iloc[0])
    blocks["new_ir_wrong"] = int(v[(v.channel == "infrared") & (v.what == "wrong names")].new.iloc[0])
    blocks |= version4() | ranking() | three_versions()
    blocks["readout"], u = readout_table(seed)
    H = {c: r["held_out"] for c, r in R.items()}
    fi, du = split_source("infrared", "ftir_filter", seed), split_source("raman", "raman_duv", seed)
    blocks |= new_routes() | dict(readout_out_ir=u["infrared"], readout_out_ra=u["raman"], filter_s=fi[0], filter_m=fi[1], rest_s=fi[2], rest_m=fi[3], filter_n=fi[4], ir_n=fi[5], duv_s=du[0], duv_m=du[1], vis_s=du[2], vis_m=du[3], duv_n=du[4],
                                  n_tga=H["tga"]["model"]["records"], n_dsc=H["dsc"]["model"]["records"], n_small=f"{H['reflectance']['model']['records']}, {H['dsc']['model']['records']} and {H['tga']['model']['records']}",
                                  dsc_s=P(H["dsc"]["search"]["accuracy"]), dsc_m=P(H["dsc"]["model"]["accuracy"]), tga_s=P(H["tga"]["search"]["accuracy"]), tga_m=P(H["tga"]["model"]["accuracy"]))
    ia, ir, iw = answers("infrared", seed)
    ra, rr, _ = answers("raman", seed)
    _, irr, iwr = answers("infrared", seed, "ftir_filter")
    n_src = len(H["infrared"]["model"]["by_source"])
    blocks |= untaught(seed) | powder() | techniques() | more_numbers() | metals() | seeds() | draws() | pairs(seed) | molecules(seed) | miller() | dict(ir_ans=ia, ir_right=ir, ir_wrong=iw, ir_wrong_f=iw - iwr, ir_right_rest=irr, ra_ans=ra, ra_right=rr, rest_src=n_src - 1, n_refl=H["reflectance"]["model"]["records"],
                              few_src=f"{few(R['raman'])} Raman and {few(R['infrared'])} infrared test sources", tga_c=len(R["tga"]["classes"]), tga_src=H["tga"]["model"]["sources"])
    text = T.CARD
    for k, v in blocks.items():
        text = text.replace("{{" + k + "}}", str(v))
    assert "{{" not in text, text[text.index("{{"):][:60]
    (ROOT / "reports/ident_card.md").write_text(text)
    print(len(text.split()), "words")


if __name__ == "__main__":
    main()
