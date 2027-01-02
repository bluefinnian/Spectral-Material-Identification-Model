"""Train / validation / test index files.

usage: python -m agents.splits

grouped_<channel>.csv  the split to report. Whole groups move together. A group is every record connected through a shared source, a shared instrument
                       name, a shared paper or a shared specimen, so nothing measured on one instrument, and no source, is on both sides.
                       A source that an earlier version of the corpus already had keeps the part it had there (data/version7_parts.csv), so scores can be compared.
                       new_source marks the ones version 8 added.
random_<channel>.csv   records shuffled one by one. Leaks on purpose. Its score is kept as the "leaked baseline", never as a result.
balance.csv            records per class and part.
baseline_by_source.csv the grouped score, source by source.
baseline.csv           score of a plain nearest-neighbour lookup on both. Nothing is fitted: the most similar training record gives its label.
"""
import json, re, zlib
import numpy as np, pandas as pd, pyarrow.parquet as pq
from scipy.ndimage import gaussian_filter1d

from .common import corpus, with_channels
from .handover import INFO, SOURCES
from .harvest import OUT, ROOT

DIR = ROOT / "splits"
GRID = {"infrared": np.r_[np.arange(804, 1800, 6.), np.arange(2700, 3100, 6.)], "raman": np.arange(400, 1750, 5.),
        "reflectance": np.arange(1000, 2400, 10.), "DSC/TGA, polymer": np.arange(40, 280, 1.), "DSC/TGA, inorganic": np.arange(40, 280, 1.),
        "xrd": np.arange(0.6, 4.5, 0.01)}  # diffraction is compared as q in 1/angstrom, so patterns taken with different radiation line up
CU_KA = 1.5406
TGA_GRID = np.arange(100, 600, 2.)
TGA_GRID_INORGANIC = np.arange(100, 900, 2.)
DRAWS = 20000
# Sources that say only "PE" or "nylon" cannot be marked wrong for a call of LDPE or PA6, and spectra do not separate the grades anyway.
MERGE = {"HDPE": "PE", "LDPE": "PE", "PE (grade not stated)": "PE", "PA6": "PA", "PA66": "PA", "PA (type not stated)": "PA"}

# University of Cambridge, and one Sheffield deposit by the same people. ta_ti_v_w was training data already, so all of them are.
CAMBRIDGE = ("ta_ti_v_w", "cmsx4_couple", "co_carbide", "co_csi", "co_ta", "hea_alcu", "hea_alcu_aged", "in718_repair", "ni_alnb", "ni_tcp", "niti_nb", "ti2448", "ti_co_beta", "ti_nb_au", "ti_nb_sn", "tifemoal", "tinbzr_omega", "toughmet3", "cu_ni_al",
             "crmnfeconi_sigma", "ti_nb_cool", "ti24nb_cycle", "ti24nb_quench", "ti26nb_aged", "ti18nb_omega", "ti2448_quench", "ti2448_stress", "ti_fe_al_b2", "cr_ta_si_ge", "rsa_aged", "rsa_cast", "ti_ta_nb_zr", "ti_nb_zr",
             "ni_co_al_ti_cr", "ni_dual", "ni_delta", "ni_alnb_oxid", "ni_nbtati_oxid", "co101_cast", "rsa_heated", "ti_ta_v_w")
# Deposits of one laboratory whose instrument names differ or are not given.
SAME_LAB = [("umn_hdpe_ipp", "umn_hdpe_ipp2", "umn_ipp_ps"), ("p3hb_fibres", "pcl_polymer", "pet_pa6_fil"), ("phbv_eva", "phbv_eva_xrd"), ("ramses_vib", "nir_hsi_types"),
            ("metal_m300_aged", "metal_ti_hydrogen", "metal_ti_nitride"), ("metal_feconi_bsibe", "metal_hea_be"),
            ("metal_ti15mo", "metal_al_mo_nb_ti_zr", "metal_cr_nb_ti_zr", "metal_cr_nb_ti_zr_2"), ("dsc_cups", "dsc_pepp_env", "pe_weathered_film", "pe_tire"),
            ("dsc_plapbsu", "tga_plapbsu", "xrd_plapbsu", "ftir_plapbsu", "pla_pbs_nfc", "pla_peaz"), ("ftir_agri", "ftir_rusanda", "mp_sorption", "mulch_slovenia"),
            # version 6
            ("recycled_blends", "pp_ps_hpt", "pbat_lignin", "pla_biopa", "ldpe_modifiers"), ("ilmenite_raman", "silicate_grain_raman", "amphibole_raman"), ("rpp_compatibilised", "pp_recycled_nzeh"),
            ("adh_prisma", "lacquer_nitrocellulose"), ("adh_cyanoacrylate", "coating_radical_scavenger", "wood_nonwood_plasma"), ("cem_malaga_mo", "cem_malaga_nist_clinker", "cem_malaga_aby", "cem_malaga_bcsa", "cem_malaga_lc3"),
            ("cem_lc3_co2_csic", "cem_isotopic_csic", "cem_amines_csic", "cem_white_csic"),
            # version 7
            ("nrel_ftir", "nrel_dsc", "nrel_tga", "nrel_tga_air"), ("exeter_paek", "exeter_filaments"), ("pp_flax_basalt", "pp_basalt_silica"), ("pmma_ldpe_dsc", "polyolefin_bitumen_dsc"),
            ("mars_salts", "raman_minerals_mix"), ("adh_morin_cave", "adh_paleo_tga"),
            ("paint_boglosa", "paint_kiruna", "adh_prisma", "lacquer_nitrocellulose", "wood_medieval", "leather_vasa2"), ("rubber_ssbr_ldh", "wood_pulp_tga"),
            ("batt_v2o5_gd_ir", "batt_v2o5_gd_xrd", "batt_v2o5_gd_dsc_in", "batt_v2o5_gd_dsc_ox", "batt_v2o5_gd_tg_in"),
            ("batt_biochar_pap_ftir", "batt_biochar_pap_ftir3", "batt_biochar_pap_tga2", "batt_biochar_pap_xrd2", "ftir_biochar", "tga_biochar"), ("cem_afm_aft", "cem_byf_clinker", "cem_c3s_c3a"),
            ("semi_gcn_anneal", "semi_ltio2_gcn", "semi_tio2_gcn"), ("cer_corundum_quartz", "cer_quartz_cold"), ("cer_glassceramic_waste", "cer_bioglass_gd2"), ("batt_nbmow", "batt_naion_96"),
            ("semi_gan_nw_schottky", "semi_gan_nw_tio2"), ("metal_kit_noble", "metal_kit_mo_cr", "metal_cr_mo_si"), ("metal_cr_nb_ti_zr_grad", "metal_cr_nb_ti_zr", "metal_cr_nb_ti_zr_2"),
            # version 8
            ("batt_v2o5_gd_ir", "batt_v2o5_gd_xrd", "batt_v2o5_gd_dsc_in", "gd_vz96", "gd_f6en", "gd_yt18", "gd_7v8m", "gd_7eds", "gd_r08x", "gd_9rsj", "gd_hn25", "gd_1q3n", "gd_hm8e", "gd_80xx", "gd_pagp",
             "v2o5_film_ht_gdansk", "v2o5_thermal_gdansk", "he_orthoniobate_gdansk", "he_perovskite_gdansk", "lsfm_gdansk", "sfm_sta_gdansk"),
            ("mxene_zut_szczecin", "mose2_boron_zut", "mos2_boron_zut", "ws2_go_zut", "tio2_sio2_zut", "cement_bi2o3_zut", "cer_mxene_raman_gd", "gd_01ag", "gd_0vqh", "gd_j0fj", "gd_m5g5", "gd_cbc8", "gd_gwf7", "gd_yhec"),
            ("gd_68tt", "gd_811e", "gd_zqda"), ("pu_pcm_gdansk", "pur_pir_algae_gdansk", "pur_pir_biopolyol_gdansk", "pu_wood_gdansk"), ("mo2ga2c_gdansk", "v2ctx_ni_gdansk"), ("sns_c_xrd_gdansk", "semi_sns_c"),
            ("cement_seeding_malaga", "cem_malaga_mo", "cem_malaga_nist_clinker", "cem_malaga_aby", "cem_malaga_bcsa", "cem_malaga_lc3"), ("pla_joncryl_poznan", "dsc_plapha"), ("pmma_cast_tubs", "pmma_black_tubs"),
            ("bio_pollen_spores", "bio_pollen_multi"), ("ox_hfo2_passiv", "ox_hfo2_ald"), ("ox_nb2o5_moo2", "ox_mnruo2", "ox_natao3"), ("ox_bisbte", "ox_w_cd"), ("metal_ti_nb_o", "metal_ti15mo"),
            tuple("metal_" + k for k in CAMBRIDGE)]
# The alloy route (ident/alloy.py) was tuned on the first six, so they are training data here too; ti_hydrogen and ti_nitride share m300_aged's laboratory, high_mn_steel shares ti64_cu's, film304 ss316l_oxid's.
# mg_pd_pt is from the laboratory of m300_aged.
METAL_TRAIN = {"metal_" + k for k in ("in718_powder", "ss316l_oxid", "ti64_cu", "al_cu_mn", "ta_ti_v_w", "m300_aged", "ti_hydrogen", "ti_nitride", "high_mn_steel", "film304", "mg_pd_pt", *CAMBRIDGE)}


# uftir_tamu is the only infrared source of several plastics (PPS, SAN, ASA, nylon 11, 12, 612) and would be a third of the validation part; mg_salts_ucsc is 83 spectra of two samples;
# collagen_des has few, uneven points that look read off a printed figure; nbr_standrews is the only nitrile rubber; bed_minerals is emission, unlike all other infrared;
# tartu_atr is traced from pictures and holds one spectrum each of many materials;
# bio_nairdb and bio_ramanbiolib are collections of many laboratories, csiro_mir is for training only, plastics_optir_dijon is photothermal, portland_hydration_yhwn was worked out from derivative curves.
NOT_A_TEST = ("uftir_tamu", "mg_salts_ucsc", "collagen_des", "nbr_standrews", "bed_minerals", "tartu_atr", "bio_nairdb", "bio_ramanbiolib", "csiro_mir", "plastics_optir_dijon", "portland_hydration_yhwn")


# Runs the diffractometer of a whole faculty: sources with this author were on different sides in version 7 already.
SHARED_AUTHOR = {"Maria Gazda"}


def groups(d):
    """Connected components over source, paper, instrument and specimen. Instruments the source does not name count as that source's own."""
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for s, i, m in sorted(set(zip(d.source_id, d.instrument, d.sample_id))):
        i = f"{s}:{i}" if "not stated" in str(i) or not i else i
        for k in ("i:" + str(i), "m:" + m):
            parent[find(k)] = find("s:" + s)
    for s, p in sorted(set(zip(d.source_id, d.paper.fillna("")))):
        if p:
            parent[find("p:" + p)] = find("s:" + s)
    here = set(d.source_id)
    for s in sorted(here & set(INFO)):  # deposits of version 6 that share an author or a named laboratory
        for a in {*SOURCES[s]["authors"], SOURCES[s]["laboratory"]} - {"", None} - SHARED_AUTHOR:
            parent[find("a:" + " ".join(sorted(re.findall(r"\w+", a.lower()))))] = find("s:" + s)
    for lab in SAME_LAB + [(s, *(INFO[s].get("same_laboratory") or ())) for s in INFO]:
        lab = [s for s in lab if s in here]
        for s in lab[1:]:
            parent[find("s:" + s)] = find("s:" + lab[0])
    return d.source_id.map(lambda s: find("s:" + s)).str[2:]


def file_name(ch):
    return ch.lower().replace(", ", "_").replace("/", "_")


def grouped_split(d, rng, kept):
    """Pick the groups for test (then validation) that let the most classes be tested on an unseen group while still having training data.
    kept: {source: part} from version 7, and the metals. A group that holds one of those sources takes its part and is not drawn."""
    old = d.assign(p=d.source_id.map(kept)).dropna(subset="p").groupby("group").p.unique()
    clash = old[old.map(len) > 1]
    assert clash.empty, f"sources of version 7 on different sides are now connected: {clash}"
    part = d.group.map({g: p[0] for g, p in old.items()}).fillna("train")
    free = ~d.group.isin(old.index)
    for name, lo, hi in (("test", .10, .35), ("validation", .05, .25)):
        rest = d[(part == "train") & free]
        if not len(rest):
            continue
        t = rest.pivot_table(index="group", columns="material_label", values="record_id", aggfunc="count", fill_value=0)
        if len(t) < 3:
            continue
        T = t.to_numpy()
        there, train = (d[q].material_label.value_counts().reindex(t.columns, fill_value=0).to_numpy() for q in (part == name, (part == "train") & ~free))
        n = T.sum() + there.sum() + train.sum()
        best = (-1, None)
        for _ in range(DRAWS):
            m = rng.random(len(T)) < rng.uniform(.1, .6)
            inn, out = T[m].sum(0) + there, T[~m].sum(0) + train
            share = inn.sum() / n
            both = ((inn >= 5) & (out >= 20)).sum()
            score = both - 4 * max(0, lo - share, share - hi) * 10 - abs(share - .2)
            score += 4 * min(m.mean(), .5) if name == "test" else -4 * max(0, m.mean() - .3)  # many laboratories in test, enough of them left to train on
            if m.any() and not m.all() and score > best[0]:
                best = (score, m)
        if best[1] is not None:
            part[d.group.isin(t.index[best[1]]) & (part == "train")] = name
    # A new group made mostly of materials that training would never see goes to training, largest first: it could not be tested on them anyway.
    for g in d.group[free & (part != "train")].value_counts().index:
        here = d.group == g
        if (~d.material_label[here].isin(d.material_label[part == "train"])).mean() >= .5:
            part[here] = "train"
    return part


def matrix(ch, d):
    """Curves on one grid as unit vectors of their first derivative. TGA curves get a grid of their own, and a DSC curve has zeros there,
    so the similarity of a DSC to a TGA curve is always 0 and each is only looked up among its own kind."""
    out = {}
    tga = TGA_GRID_INORGANIC if ch.endswith("inorganic") else TGA_GRID
    for sid in d.source_id.unique():
        want = set(d.record_id[d.source_id == sid])
        t = pq.read_table(OUT / f"{sid}.parquet", columns=["record_id", "axis", "values", "value_kind", "conditions", "measurement_type"]).to_pandas()
        for r in t[t.record_id.isin(want)].itertuples():
            x, y = np.asarray(r.axis, float), np.asarray(r.values, float)
            if "transmittance %" in str(r.value_kind):
                y = -np.log10(np.clip(y, .1, None) / 100)
            if isinstance(r.conditions, str) and json.loads(r.conditions).get("exotherm_direction") == "down":
                y = -y
            if ch == "xrd":  # sources that do not state the radiation are taken as Cu K-alpha
                w = (json.loads(r.conditions).get("wavelength_A") if isinstance(r.conditions, str) else None) or CU_KA
                x = 4 * np.pi * np.sin(np.radians(x / 2)) / w
            g = tga if r.measurement_type == "tga" else GRID[ch]
            o = np.argsort(x, kind="stable")
            x, y = x[o], y[o]
            step = (g[1] - g[0]) / max(np.median(np.abs(np.diff(x))), 1e-6)
            v = np.interp(g, x, gaussian_filter1d(y, step) if step > .5 else y)
            v = np.diff(v)
            v[np.diff(g) > 50] = 0  # the jump between two windows
            v -= v.mean()
            v = (v / (np.linalg.norm(v) or 1)).astype("f4")
            if ch.startswith("DSC"):
                v = np.r_[v, np.zeros(len(tga) - 1, "f4")] if r.measurement_type != "tga" else np.r_[np.zeros(len(GRID[ch]) - 1, "f4"), v]
            out[r.record_id] = v
    return np.stack([out[i] for i in d.record_id])


def score(X, d, part):
    """Nearest neighbour lookup: (accuracy, mean recall over classes, classes, n), on test classes that exist in training.
    PE grades count as one class and so do the nylons. "other crystalline" is left out: it pools unrelated minerals, so no look-up can get it right."""
    y, tr = d.material_label.replace(MERGE).to_numpy(), (part == "train").to_numpy()
    te = (part == "test").to_numpy() & np.isin(y, np.setdiff1d(np.unique(y[tr]), ["other crystalline", "pigment or paint"]))
    if not te.any():
        return None
    hit = y[tr][(X[te] @ X[tr].T).argmax(1)] == y[te]
    rec = pd.Series(hit).groupby(y[te]).mean()
    by = pd.DataFrame(dict(source_id=d.source_id[te], hit=hit)).groupby("source_id").hit.agg(accuracy="mean", test_records="size")
    typ = pd.Series(hit).groupby(d.measurement_type[te].to_numpy()).agg(["mean", "size"])
    return hit.mean(), rec.mean(), len(rec), int(te.sum()), by, "; ".join(f"{k} {v['mean']:.2f} of {int(v['size'])}" for k, v in typ.iterrows())


def main():
    DIR.mkdir(exist_ok=True)
    full = with_channels(corpus())
    bal, base, src = [], [], []
    before = pd.read_csv(ROOT / "data/version7_parts.csv")  # one correction to it: ftir_biochar and tga_biochar are in training, because they come from the laboratory of lignin_organosolv
    for ch in GRID:
        d = full[(full.channel == ch) & full.usable].reset_index(drop=True)
        if ch.startswith("DSC"):  # isothermal and oxidation runs have time as their axis
            d = d[d.measurement_type.isin(["dsc", "tga"])].reset_index(drop=True)
        if ch == "reflectance":
            d = d[~d.source_id.isin(["seidb", "feldspar_vtir"])].reset_index(drop=True)
        d["group"] = groups(d)
        kept = before[before.channel == file_name(ch)].set_index("source_id").part.to_dict()
        d["new_source"] = ~d.source_id.isin(kept)
        parts_fixed = kept | {s: "train" if s in METAL_TRAIN else "test" for s in d.source_id.unique() if s.startswith("metal_")}
        parts_fixed |= {s: "train" for s in NOT_A_TEST if s in set(d.source_id)}
        rng, shuffle = (np.random.default_rng([zlib.crc32(ch.encode()), k]) for k in (0, 1))
        parts = {"grouped": grouped_split(d, rng, parts_fixed), "random": pd.Series(shuffle.choice(["train", "validation", "test"], len(d), p=[.7, .1, .2]), index=d.index)}
        X = matrix(ch, d)
        for kind, part in parts.items():
            f = file_name(ch)
            d.assign(part=part)[["record_id", "part", "group", "source_id", "instrument", "sample_id", "material_label", "new_source"]].to_csv(DIR / f"{kind}_{f}.csv", index=False)
            t = d.assign(part=part).groupby(["material_label", "part"]).size().unstack(fill_value=0).reindex(columns=["train", "validation", "test"], fill_value=0)
            bal.append(t.reset_index().assign(channel=ch, split=kind))
            s = score(X, d, part)
            base.append(dict(channel=ch, split=kind, method="nearest neighbour, cosine of first derivatives, nothing fitted", accuracy=round(s[0], 3), mean_class_recall=round(s[1], 3), classes_tested=s[2], test_records=s[3],
                             by_technique=s[5], test_groups=" ".join(sorted(d.group[part == "test"].unique())) if kind == "grouped" else "all mixed",
                             use="report" if kind == "grouped" else "LEAKED BASELINE, for comparison only"))
            if kind == "grouped":
                src.append(s[4].round(3).reset_index().assign(channel=ch, new_source=lambda q: ~q.source_id.isin(kept)))
            print(base[-1], flush=True)
    pd.concat(bal)[["channel", "split", "material_label", "train", "validation", "test"]].to_csv(DIR / "balance.csv", index=False)
    pd.concat(src)[["channel", "source_id", "accuracy", "test_records", "new_source"]].to_csv(DIR / "baseline_by_source.csv", index=False)
    pd.DataFrame(base).to_csv(DIR / "baseline.csv", index=False)


if __name__ == "__main__":
    main()
