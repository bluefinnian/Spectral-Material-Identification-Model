"""The laboratories a corpus version added, looked at once with the tool as it was delivered on the version before:
python -m ident.version4 models/identify_v3.pkl 4  -> results/version4_look.csv
python -m ident.version4 models/identify_v4.pkl 5  -> results/version5_look.csv
python -m ident.version4 models/identify_v5.pkl 6  -> results/version6_look.csv  (every source data/version5_parts.csv does not know)
python -m ident.version4 models/identify_v6.pkl 7  -> results/version7_look.csv  (every source data/version6_parts.csv does not know)

Set before looking: only sources nobody had scored (new_by_laboratory.csv); the tool's own thresholds; PE grades, nylons and polystyrene with rubber count as one class each,
as the tool names them; blends are kept apart and only show what the tool does with them. A pair is an infrared spectrum and a DSC ramp of the same material and laboratory,
only where the source gives them the same sample name. Version 5: records whose label the corpus itself does not trust are skipped, and asr_ftir is shown apart, because its
spectra were kept for showing the plastic's own bands, which makes them easy.
"""
import json, sys

import numpy as np, pandas as pd

from agents.harvest import OUT, ROOT
from agents.splits import MERGE

from . import fusion
from .data import THIN, label
from .identify import Identifier

NEW = {4: ("fdm_space hdpe_waste hips_yogurt nrel_ftir nylon6_yarn p3hb_fibres pcl_polymer pbat_tdca pcl_peo_peg phbv_eva pla_annealed pla_dsc_rates pla_peg_smp pla_printed_waxs pom_aged "
       "pp_recycled_nzeh sequential_poly textile_ftir umn_hdpe_ipp umn_hdpe_ipp2 umn_ipp_ps").split(),
       5: ("asr_ftir baby_bottles hdpe_annealed hdpe_keto mp_sorption mulch_slovenia nanoplastics_raman pa6_tio2 pe_tire pe_weathered_film pet_mp_aged pet_textile_dsc petg_recycled "
           "pla_cu pla_pbs_nfc pla_peaz plastictrace_fraunhofer plastictrace_inrim plastictrace_parma plla_pcl_cha plla_peo pp_labware ps_electro treat_polymers").split()}


def new_sources(version):
    if version in NEW:
        return NEW[version]
    old = set(pd.read_csv(ROOT / f"data/version{version - 1}_parts.csv").source_id)
    t = pd.concat([pd.read_csv(ROOT / f"splits/grouped_{c}.csv", usecols=["source_id"]) for c in ("infrared", "raman", "reflectance", "dsc_tga_polymer")])
    return sorted(set(t.source_id) - old)


def records(version):
    for s in new_sources(version):
        t = pd.read_parquet(OUT / f"{s}.parquet")
        if version > 4:
            t = t[~t.label_basis.isin(["library_match", "doubtful"]) & (t.material_label != "unmapped")]
        yield from t[t.measurement_type.isin(["infrared", "raman", "dsc", "tga"])].itertuples()


def one(I, r):
    x, y, c = np.asarray(r.axis, float), np.asarray(r.values, float), json.loads(r.conditions) if isinstance(r.conditions, str) else {}
    if r.measurement_type == "dsc":
        import warnings
        from . import thermal
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            p = thermal.process_dsc(x, y, r.value_kind, c)
        X = thermal.blur(p["X"][None])
        a, e = I.channel("dsc", X[0], p["M"], thermal.model_inputs(X, pd.DataFrame([p["scalars"]])))
        a["read"] = {t.name: round(t.value, 1) for t in p["transitions"]}
        a["segment"], a["direction"] = p["segment"], p["notes"]["direction"]
        a["grade_hint"] = thermal.grade(p["transitions"])
        return "dsc", a, e
    if r.measurement_type == "tga":
        a, e = I.tga(x, y)
        return "tga", a, e
    if "raman" in r.measurement_type:
        a, e = I.spectrum("raman", x, y)
        return "raman", a, e
    a, e = I.infrared(x, y, "transmittance" if "transmittance" in str(r.value_kind) else "absorbance")
    return "infrared", a, e


def look(path, version):
    I, rows, ev = Identifier(path), [], {}
    for r in records(version):
        y = MERGE.get(r.material_label, r.material_label)
        if version > 4:         # by then EVA and ten more plastics had their own names; those in data.THIN may be listed and never named, so they count as not taught
            y = str(label(r.measurement_type if r.measurement_type != "tga" else "dsc", [r.material_label], [r.grade])[0])
        mixed = isinstance(r.mixture_kind, str)
        info = dict(record_id=r.record_id, source=r.source_id, specimen=r.sample_id, measurement=r.measurement_type, material=r.material_label, grade=r.grade, mixed=mixed)
        try:
            k, a, e = one(I, r)
        except ValueError as err:
            rows.append(info | dict(note=str(err))); continue
        cl = [str(c) for c in e.classes]
        taught = not mixed and y in cl and y not in THIN
        o = [cl[i] for i in np.argsort(-e.p)]
        rows.append(info | dict(channel=k, y=y, taught=taught, answer=a["answer"], best=o[0], search=a["library_search"][0][0], rank=o.index(y) + 1 if taught else np.nan, top5=" ".join(o[:5]), nearest=a.get("nearest_correlation"),
                                **{q: a.get("read", {}).get(q) if k == "dsc" else None for q in ("Tm", "Tg", "Tc")}, nitrile=a.get("nitrile_line"), grade_hint=json.dumps(a.get("grade_hint") or a.get("grade_lean")), segment=a.get("segment"), direction=a.get("direction")))
        ev[r.record_id] = (k, e, y, taught, info)
    t = pd.DataFrame(rows)
    fu, two = I.b["fusion"], []
    for (s, m), g in t[t.channel.notna()].groupby(["source", "specimen"]):
        a, b = g[g.channel == "infrared"], g[(g.channel == "dsc") & (g.segment == "heating")]
        for i, j in zip(a.record_id, b.record_id):
            d = fusion.decide([ev[i][1], ev[j][1]], fu["universe"], fu["limit"], fu["reliability"], fu["weight"])
            y, taught = ev[i][2], ev[i][3] and ev[j][3]
            o = [fu["universe"][q] for q in np.argsort(-d["p"])]
            two.append(dict(ev[i][4], channel="infrared + dsc", y=y, taught=taught, answer=d["answer"] or d["status"], best=o[0], rank=o.index(y) + 1 if taught else np.nan, top5=" ".join(o[:5])))
    return pd.concat([t, pd.DataFrame(two)], ignore_index=True)


def table(t):
    out = []
    for (c, s), g in t[t.channel.notna()].groupby(["channel", "source"]):
        k = g[g.taught == True]; u = g[(g.taught == False) & ~g.mixed.astype(bool)]; m = g[g.mixed.astype(bool)]
        named = lambda q: ~q.answer.isin(["ABSTAIN", "CONFLICT"])
        out.append(dict(channel=c, source=s, taught=len(k), search_first=(k.search == k.y).mean(), first=(k["rank"] == 1).mean(), five=(k["rank"] <= 5).mean(), named=int(named(k).sum()), right=int((named(k) & (k.answer == k.y)).sum()),
                        untaught=len(u), untaught_named=int(named(u).sum()), blends=len(m), blends_named=int(named(m).sum())))
    return pd.DataFrame(out)


if __name__ == "__main__":
    v = int(sys.argv[2])
    t = look(sys.argv[1], v)
    t.to_csv(ROOT / f"results/version{v}_look.csv", index=False)
    pd.set_option("display.width", 220)
    if "note" in t:
        print(t[t.note.notna()].groupby(["source", "measurement", "note"]).size().to_string())
    print(table(t).round(2).to_string())
