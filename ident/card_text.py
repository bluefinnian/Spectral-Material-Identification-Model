"""The written part of the card, and the physical cause of each confusion. Tables are filled in by ident/card.py."""
import pandas as pd

NITRATE = "The 1646 cm-1 band of the cellulose nitrate membrane, read as amide I"
STYRENE = "ABS is about half styrene, so the ring lines are the same (Raman 1002, 1032, 1603; infrared 694, 1492, 1601 cm-1). The nitrile line at 2237 that separates them is read on its own, after this step (see \"The nitrile line\")"
COOL = "Cooling ramps. PE crystallises at 117 degC here and PP between 108 and 126, so the peaks overlap. On heating they melt 40 degC apart"
CAUSES = {
    ("infrared", "ABS", "PS"): STYRENE, ("raman", "ABS", "PS"): STYRENE, ("raman", "PS", "ABS"): STYRENE,
    ("raman", "PA", "PVC"): "Both are mostly CH2 lines near 1300 and 1440. What decides is a weak amide line near 1640 against the C-Cl lines at 636 and 695",
    ("raman", "cellulose", "PET"): "Two are cellulose, a weak scatterer. One is cellulose acetate, an ester with a C=O line near 1735, close to that of PET at 1725",
    ("raman", "cellulose", "PLA"): "Both are cellulose acetate, an ester with a C=O line near 1735, which PLA has at 1771. The corpus files it under cellulose",
    ("raman", "cellulose", "silicone"): "One cotton, one cellulose acetate, both weak scatterers. The broad skeletal group below 500 is close to the Si-O-Si line at 490",
    ("raman", "PP", "PC"): "No shared line explains it. The search names PP for one of the two, so I suspect the model",
    ("raman", "PE", "EVA"): "EVA is mostly ethylene, so the main Raman lines are those of PE",
    ("infrared", "PE", "PP"): "Shared C-H bands near 2850 to 2920 and 1460 cm-1; a weak methyl band at 1377 decides",
    ("dsc", "PE", "PP"): COOL, ("dsc", "PP", "PE"): COOL,
    ("dsc", "PET", "PA"): "Cooling ramps. PET crystallises near 200 degC, inside the range of the polyamides, and both melt near 250",
    ("dsc", "PLA", "epoxy"): "Cooling ramps with a weak crystallisation near 96 degC. PLA crystallises slowly, so the ramp is almost flat, like an epoxy that has only a glass transition",
    ("dsc", "PP", "PLA"): "Both melt between 160 and 180 degC",
    ("dsc", "PLA", "PP"): "Both melt between 160 and 180 degC",
    ("reflectance", "PE", "PVC"): "Shared C-H overtones near 1200, 1400 and 1730 nm. PVC differs by small shifts, and thick or coloured pieces flatten the bands",
    ("reflectance", "PET", "PVC"): "PET is marked by a narrow aromatic overtone near 1660 nm, which is lost first in dirty or thick pieces",
    ("reflectance", "PVC", "PE"): "Shared C-H overtones near 1200, 1400 and 1730 nm",
}


def cause(channel, true, called, sources, specimens=0):
    if channel == "infrared" and "ftir_filter" in sources:
        return NITRATE if called == "PA" else "The same membrane bands"
    if channel == "raman" and sources == "`raman_duv`":
        return DUV
    return CAUSES.get((channel, true, called), FEW if specimens < 10 else "Not looked into")


def real_cases(t):
    """Samples really measured by two or more methods."""
    from .card import md
    rows = []
    for (c, y), g in t.groupby(["channels", "y"]):
        a = g.status == "ANSWER"
        single = "; ".join(f"{k} {int((g[k] == y).sum())}" for k in c.split(" + "))
        rows.append((c, y, len(g), int((g.fused == y).sum()), single, int(a.sum()), int((a & (g.fused == y)).sum()), int((g.status == "CONFLICT").sum())))
    return md(rows, ["Channels", "Material", "Samples", "Fused best guess right", "Each channel alone right", "Answered", "Answered and right", "Conflict"])


DUV = "Excited at 248.6 nm. No training spectrum was, and the band heights change with the laser wavelength"
FEW = "Too few specimens to say"

CARD = """# Identification card

**Infrared and visible-laser Raman are usable on laboratories the tool has never seen, and combining them helps. The trained model does not clearly beat a plain library search in either. DSC now has a fair search baseline and the model still beats it, but neither is often sure enough to name a material. The tool answers only when model and search agree. On held-out infrared that is {{ag_ans}} of the records, and {{ag_right}} of those answers are right. One spectrum is best read as a shortlist: infrared and Raman of the same plastic together put the right one first in {{pair_irra}} of the held-out cases, and in {{pair_noeva}} without EVA, which Raman takes for PE. Retraining on corpus version 7 did not make the model better: on the same held-out spectra it went from {{ir_old_m}} to {{ir_new_m}} in infrared, from {{ra_old_m}} to {{ra_new_m}} in Raman and from {{ds_old_m}} to {{ds_new_m}} in DSC, all within what one laboratory can move. The tool now orders its list by model and search together, which puts the right one first in {{ir_list}} and {{ra_list}}. What version 7 adds is materials: acrylic coatings and silicon carbide can be named, bitumen and other new classes can be looked up, and the molecule library doubled. Powder diffraction is scored beside the other techniques now: on {{pw_min_lin_patterns}} patterns of minerals and compounds it had never seen, the pattern alone puts the right one in the first ten {{pw_min_lin_in_10}} of the time, and with the elements the tool named {{pw_min_ele_named}} and was right on {{pw_min_ele_named_right}}.**

Corpus: version 7 of 2026-12-30 ({{corpus}}). All tables below are written by `ident/card.py` from the files in `results/`. Most numbers are one run with seed 0 on one 4-core machine. The SYNTHETIC infrared limits (three seeds each), the five-seed table and the full sweep come from a computing cluster and used version 6. The SIMULATED alloy limits come from there too and used version 3.

## Old corpus against new

The identifier as delivered on version 6 against this one, on the same held-out records. An answer means that model and search agree. The rule about untaught materials (see "Calibration") is left out here, because both versions have it.

{{versions}}

**The infrared drop of version 7 is repaired in the list the tool shows.** The model alone goes from {{ir_old_m}} to {{ir_new_m}}, a change of {{ir_gain}}, and most of that is one laboratory, `ps_lids`, whose polystyrene is read as ABS. The search does not make that mistake, so the list is now ordered by the mean of the two probabilities. That puts the right material first in {{ir_list}} of these records, and {{ra_list}} in Raman. In the version 6 column the list is the model's own order, because that is what the tool showed then. The next section has the details.

**The rule for giving a name did not change**, so neither do its figures: wrong names went from {{ir_wr_old}} to {{ir_wr_new}} in infrared and from {{ra_wr_old}} to {{ra_wr_new}} in Raman. DSC gains {{ds_gain}}. **Materials the tool may not name get a name more often than before**, {{ir_un_new}} instead of {{ir_un_old}} in infrared and {{ra_un_new}} instead of {{ra_un_old}} in Raman, before the rule about untaught materials is applied. The random start alone moves the infrared and Raman models by about 2 points. Infrared with Raman puts the right one first in {{fu_new}} of the assembled cases of the {{fu_m}} materials both versions were tested on, {{fu_old}} on version 6. Iron oxide joined that test in version 7, and only {{fu_iron}} of its pairs put it first, so the average over all materials further down is lower. The cases are assembled again for each version, so part of that is chance. The scores further down hold more laboratories and materials than this table, so don't compare them with the version 6 card.

### The order of the list

{{ranking}}

The model and the search make different mistakes. Ordering by the mean of their probabilities was chosen on the development laboratories, with equal weights and nothing tuned. Three random starts averaged, and a training 2.4 times as long, were tried there as well. They added little or nothing on top, so the model was not retrained. The held-out rows were looked at once, after that choice. It was a further look at laboratories this card had already scored, so read them as a check and not as a fresh test. Reflectance keeps the model's order, because the mean was worse there. A fusion of several techniques still uses the model's probabilities.

The table leaves out the nitrile line, which the tool also reads. With it the right one comes first in {{rk_ir_line}} of the held-out infrared records and {{rk_ra_line}} of the Raman ones. For the polystyrene of `ps_lids` that is {{rk_lids}}, where the model alone had {{rk_lids_was}}.

### New laboratories, looked at once

This is the cleanest test in this card. Before any training on them, the version 6 tool was given every new source of version 7 with an infrared, Raman, DSC or TGA record, with its own thresholds. Nobody had scored these laboratories before, and the tool had never been changed because of them. The table shows the materials the tool had been taught:

{{look}}

- **Infrared named {{ir7_named}} of {{ir7_n}} spectra of materials it knows, and {{ir7_right}} were right**, from {{ir7_src}} laboratories. That is mostly one of them: `uftir_tamu` (microscope infrared of consumer plastics) has {{ta_n}} of the spectra on only {{ta_spec}} specimens, {{ta_named}} named and {{ta_right}} right. The other {{re_src}} laboratories have {{re_n}} spectra, {{re_named}} named and {{re_right}} right. The mistakes are two polycarbonates called epoxy, an ABS called PMMA and a cellulose called PA.
- **DSC names little and TGA next to nothing.** DSC named {{ds7_named}} of {{ds7_n}} curves, {{ds7_right}} right. Its first guess was right on {{ds7_m}}, and TGA's on {{tg7_m}} of {{tg7_n}}. Most of the DSC curves are repeats: `nrel_dsc` ran each of its specimens several times.
- **A material it does not know still gets a name too often.** It named {{un7_ir_named}} of {{un7_ir}} infrared spectra of such materials, against 930 of 2,258 one version earlier. {{un7_tape}} of those are electrical tapes called PVC, which is what most such tapes are made of, and {{un7_paint}} are pigments and paints that got the name of a filler, fibre or binder. In Raman it named {{un7_ra_named}} of {{un7_ra}}.
- **Raman named {{ra7_named}} of {{ra7_n}} spectra of materials it knows, and {{ra7_right}} were right.** The search did badly there (diamond films and quartz inside garnet), the model did not.
- The same look one version earlier: {{ir6_named}} names on {{ir6_n}} infrared and {{ra6_named}} on {{ra6_n}} Raman spectra, {{ir6_right}} and {{ra6_right}} of them right.

The laboratories have since been used as the corpus split says: some train the tool, the rest are held out in the tables below. For the held-out ones this was a first look, so the tables below are a second.

### What changed in the training

- **New materials had to earn their name.** Version 6 brought 121 new classes and version 7 another 27. A technique got a new class only if its development part has at least 5 records of it from at least 2 laboratories. Then each laboratory was left out in turn (`ident/teach.py`). The rule, set before looking on version 6 and kept: found in at least two unseen laboratories, at least half the time in the average one, and nine in ten of the spectra given that name really are it.

{{teach}}

- **Acrylic coatings are new in infrared and silicon carbide in Raman.** MoS2 and ceria passed on version 6 and fail now, so they are looked up by name again. Silicon carbide failed then. One or two spectra decide each of these three, so read them as borderline.
- **The materials that failed are not taught.** Teaching all the infrared candidates made the library search worse on the materials taught before ({{te_s_a}} to {{te_s_b}} in the average laboratory), because oil paint, biochar, zirconia and others took spectra away without being found themselves. They are looked up by name instead, and can hold a wrong name back.
- **Rubbers still can't be taught.** Natural rubber and tyre rubber were not recognised in any laboratory left out, and nitrile rubber comes from one laboratory. Infrared and Raman of SBR and EPDM have not been found openly.
- **Bitumen and most other new classes of version 7 rest on one or two sources.** About 50 classes in all have a single source. They are in the lookup list, and no score shows that they are recognised.
- **Repeats count once.** `nrel_dsc` has about 18 curves of each specimen and `uftir_tamu` about 12 spectra. At most 6 and 4 per specimen are kept, so that one laboratory doesn't outweigh the rest.
- Two infrared sources are left out: `bed_minerals` is thermal emission, which dips where absorption peaks, and `pmc_9824361` is external reflection, whose bands are shaped like a derivative. So is `wood_beech_oak`, which can be read only from 1,100 to 1,800 cm-1.
- **Labels.** {{doubts}} infrared labels were found wrong or doubtful on version 4: {{rl_new}} have a new label, {{rl_out}} are left out, and the source's label is kept in [label_proposals.csv](../data/label_proposals.csv) (`ident/label_check.py`, `ident/relabel.py`). The same check on version 7's new spectra found no further doubts.
- **Some plastics are listed and never named**: ASA, EVOH, PAN, PBAT, PBT, PEI, PHB, PVA, PVDF and SAN in infrared, silk beside them, PBT and PEG in Raman and PCL in DSC. On version 4 each was recognised in at most a tenth of the spectra from a laboratory left out. In the tables they count as materials it may not name.
- **EVA is taught in infrared and not in Raman**, see "Channel by channel".

### How the answering threshold is set

It is set so that 90 % of the material in unseen sources is covered, with every development source counting equally. There are few such sources, so the threshold hangs on the worst one: on version 3, one added source of 60 clean records made the model answer 86 % of the held-out infrared records and be right on 86 % of those, against 68 % and 99 % before. Since then the threshold must also hold with any one development source left out. I made that change after seeing the held-out result, so the answer columns below are a second look. The model alone now answers {{ir_ans}} and is right on {{ir_right}} of those. Of its {{ir_wrong}} wrong answers, {{ir_wrong_f}} come from one source, described below, and without it the figure is {{ir_right_rest}}. **Read "right when it answers" as a figure that one odd laboratory can move by ten points.**

## The score table

Three ways of scoring the same identifier. Quote the bold column.

- *Within source*: new specimens, but the instrument was seen in training.
- *Held-out sources*: every laboratory in the test is new. No model or threshold was tuned on it. Three rules were added after the first look, and each is marked where it appears.
- *Leaked random split*: scans of the same specimen sit on both sides. It is here to show how flattering it is.

{{scores}}

Powder diffraction can't be scored this way for most solids, because nearly every one comes from a single source. Its three tests are under "Powder diffraction".

Intervals are bootstrapped over specimens, because repeat scans of one piece are not independent. They do not cover the choice of laboratories, which is the larger unknown: {{few_src}} hold fewer than 25 records, and reflectance has 3 sources in all. TGA has {{n_tga}} pure curves in the scored set, so each source was left out in turn and neither of the other two scores exists.

**The infrared number is really two numbers.** One source, `ftir_filter`, makes up {{filter_n}} of the {{ir_n}} held-out records, on 13 materials, and it was recorded with a filter membrane in the beam. On it the search gets {{filter_s}} and the model {{filter_m}}. On the other {{rest_src}} sources together the search gets {{rest_s}} and the model {{rest_m}}. The headline keeps the bad source in, because it was in the test from the start.

Infrared, sources with 20 records or more:

{{src_infrared}}

**So is the Raman number.** `raman_duv` was excited at 248.6 nm, and every other source used visible or near-infrared light where it is stated. On its {{duv_n}} records the search gets {{duv_s}} and the model {{duv_m}}. On the other 11 sources they get {{vis_s}} and {{vis_m}}. **Don't use this tool on deep-ultraviolet Raman spectra.**

{{src_raman}}

## Calibration and the right to say nothing

The operating point is set on development sources only: a 90 % conformal set, answered only when one material is left in it, and 5 % of known material allowed to be rejected as unfamiliar. Its levels were fixed before the held-out sources were opened. The leave-one-source-out rule described above came after.

{{operating}}

![Reliability](figures/reliability.png)

![Trade-off](figures/abstain_tradeoff.png)

- The model's probabilities are well calibrated for infrared and Raman (ECE below 0.1).
- For reflectance, DSC and TGA the ECE rests on {{n_small}} records. Read those reliability plots as sketches.
- When the model does answer on a material it knows, it is right on {{ir_right}} of the infrared records and {{ra_right}} of the Raman ones. It answers on {{ir_ans}} of the infrared records and {{ra_ans}} of the Raman ones.

**Don't trust a name for a biological sample yet.** 614 spectra of biological materials, collected for version 8, were shown to this version 7 tool before any training on them. Infrared gave 54 of 282 a name and 17 were right. Raman gave 37 of 332 a name and none was right. Among the infrared errors, collagen was called keratin and pollen cellulose. The 99 % quoted for named spectra holds for the materials the tool was taught, not for these.

**Unfamiliar materials are not reliably rejected.** This is the weakest part of the infrared and Raman identifiers. When a class is removed from training and then shown to them, the trained model often names a relative with confidence: polystyrene becomes ABS, for example.

{{removed}}

So the tool uses a second-opinion rule: it answers only when the model is sure *and* the library search names the same material. I added this rule after seeing the failure above, so its held-out numbers are a second look at those sources. The dev rows are the cleaner check.

{{agree}}

(This was a separate training run, so the model rows differ from the operating-point table by a point or two.)

**The last row of each block is what the tool does.** The corpus holds spectra of many materials the identifier isn't taught: minerals, pigments, rubbers and rarer plastics. If one of those is closer to the sample than any taught material, the tool gives no name and says which one it is. Close varieties don't count, such as oxidized polyethylene against PE. The rule has no setting. It can only work for a material whose spectrum is on file, so it does little in the table of removed classes, where the removed plastic is on file nowhere.

Agreement helps in both ways and cures neither. **Many of the remaining names for unfamiliar materials are a close relative**, such as an unnamed polyester called PET or a propylene copolymer called PP. The last column doesn't count those as mistakes. The rest are wrong, mostly rubbers called PE and some minerals called a plastic. I tried a stricter limit on how closely the best library spectrum must match. On the development sources, before the rule about untaught materials, asking for 0.60 where the limit is now 0.51 raised the last column of the infrared by 3 points, and in an average laboratory the share of known plastics it names fell from 82 to 74 %. I left the limit where it was. On held-out infrared the tool now names nothing for more of the materials it wasn't taught than on version 5, where the last two columns stood at 74 and 85 %. Wood is taught now, and paints and minerals of version 6 are on file. The set of such materials has grown too, so part of the change is the set. In Raman the rule costs known plastics: paints on file look like the plastic that binds them. On the development sources the rule paid for itself, so it stays.

On held-out infrared the rule answers {{ag_ans}} of the records and is right on {{ag_right}} of those, and it is the answer the tool prints. It still gives seven in ten of the PP spectra the name of something else in infrared when it was never taught, about a third of the EVA, and it calls cellulose wood when it doesn't know cellulose. In Raman nothing here rejects polystyrene or PMMA once they are missing from training.

{{names}}

### Five random starts

The same training repeated with five seeds on the held-out sources, lowest to highest. This was run on corpus version 6, so compare it with itself and not with the tables above, which are version 7. The library search has no random part.

{{seed_table}}

- **The rule that both must agree is what holds.** Alone, the infrared model is right on 92 to 94 % of its answers. With the search as a second opinion it is right on 99 % with every random start, in Raman too.
- Differences of about 2 points between infrared or Raman models are the random start, not progress. DSC and TGA move by less than 1 point.

### Other laboratories held out

The scores in this card come from one fixed set of held-out laboratories. To see what that choice does, all laboratories were dealt into five parts at random, each part was held out once, and this was repeated four times, 20 runs in all (`results/laboratory_draws.csv`, corpus version 7). For infrared and Raman only the library search was run, because it needs no training. The trained models follow on the cluster with version 8.

{{draw_table}}

- **Which laboratories are held out matters far more than the random start.** One run can land anywhere in the range shown. A single large laboratory can decide it.
- **The DSC score further down is on the lucky side.** Averaged over all laboratories, the model is right about {{draw_dsc}} of the time, and not {{draw_dsc_fixed}} as on the fixed set. Infrared and Raman search come out close to their fixed set.
- These runs also hold out laboratories that the settings were chosen on, so they show the spread and are not a fresh test.

The full sweep, scored on development sources only:

{{sweep_table}}

The settings stay as they are. For infrared and Raman the best setting is 1 to 2 points above the one in use, which is what the random start alone moves them. For DSC, boosting looks 2 points better on the development sources. Averaged with the trees, it did not hold on the held-out ones, see the DSC section.

## Channel by channel

### Infrared

Classes ({{n_dev_infrared}} training records): {{classes_infrared}}.

Five most common confusions:

{{conf_infrared}}

Nearly all of these come from the one filter source. Those spectra are mostly the membrane under the particle: the bands at 1646, 1280 and 836 cm-1 are those of cellulose nitrate, and they are there whatever the particle is. The first of them sits on the amide I band (about 1640) that marks a polyamide. The corpus notes call the membrane "cellulose-type", and the nitrate is my reading of the bands. Subtracting a blank-filter spectrum, or lifting particles off the filter, would do more than any change to the model. Without that source, the most common confusions are these:

{{conf_infrared_rest}}

HDPE and LDPE are one class here, and so are PA6 and PA66; the next section tells them apart. The band table has {{n_bands_infrared}} bands with assignments and how often each is really seen: [bands_infrared.csv](bands_infrared.csv).

#### The second step: which grade?

Once a sample is named PE, nylon or PET, a second step looks for the grade. "Says" is how often it commits itself.

{{grades}}

- **The melting point is the way to do it.** Of {{gr_pe}} heating ramps of polyethylene, 148 came out right and none wrong. The other 7, all HDPE from one laboratory, melted between the two limits (126 and 129 degC), and the tool says it can't decide. 45 of 46 nylon ramps came out right. The lower limit for PA6 went from 212 to 192 degC in version 7, because films cast from solution melt that low by their source's own account, so the 20 ramps of that source are no test of it. Two of 69 polyester ramps got the wrong grade: a badly degraded PET melting at 223 degC reads as PBT, and one PBT reads as PET.
- **Infrared only leans.** Between HDPE and LDPE it is right about 5 times in 6 in a laboratory left out, and it fails on the filter source, where it called all 60 LDPE spectra HDPE. The tool prints it as a lean. Without the filter source it made no mistake on the held-out records it spoke on, but these are nearly all one LDPE study.
- **Raman does not separate HDPE from LDPE between laboratories,** and neither infrared nor Raman has enough laboratories for PA6 against PA66, so the tool says nothing there. The held-out nylon spectra that came out right are one yarn study and one polymer library.
- A density settles PE as well: from 0.941 g/cm3 it is HDPE, up to 0.925 LDPE or LLDPE. These are the usual classes for unfilled material, and this step was not tested.

#### The nitrile line

ABS, ASA and SAN hold acrylonitrile, polystyrene does not, and the rest of their spectra is nearly the same. The line near 2237 cm-1 sits in the region that preprocessing removes, so it is read separately, from the raw file, and only shifts the weight between PS, ABS, ASA and SAN.

{{nitrile}}

"Search and model agree" is counted before and after. A clear line rules polystyrene out. Its absence means little in infrared, where about a quarter of the development spectra of ABS and SAN do not show it, and much in Raman, where 4 % do not. The limits were set on development sources. **The development rows for infrared ABS flatter the line since version 5:** 257 of those spectra got the label ABS because they show it. The held-out rows are free of that. The line also appears in some PU and PVC infrared spectra, so it is not used outside these three. In Raman the check also has a cost: of the ABS spectra it now names more, but 52 of 247 wrongly instead of 28 of 166, nearly all from one laboratory whose nitrile line is weak or missing.

### Raman

Classes ({{n_dev_raman}} training records): {{classes_raman}}.

{{conf_raman}}

**EVA is looked up here and not taught.** It is mostly ethylene, so its Raman spectrum is nearly that of PE. When it was taught, from 15 spectra, the model called 74 held-out polyethylene spectra EVA. I decided on development sources: there the trained model knew 6 of 15 EVA spectra and called 8 of PE EVA. Its spectra are now among the untaught materials that can hold a name back (see "Calibration"), and there the plain comparison found 11 of the 15. The held-out rows below are a second look at those sources. That the laser wavelength causes the misread rows from `raman_duv` is my reading and was not tested. I did test the usual suspect, fluorescence: background height hardly separates the misread spectra from the others (AUC {{bg_auc}}, where 0.5 is chance; {{bg_n}}). So it is not the main cause in this set. Band table, {{n_bands_raman}} bands: [bands_raman.csv](bands_raman.csv). Without `raman_duv` the most common confusions are these:

{{conf_raman_rest}}

**One more test, taken once.** [Miller 2022](https://osf.io/7cqv4) (CC BY 4.0) is a Raman library of microplastics that nothing here was trained or tuned on. The corpus notes had checked each spectrum's bands against its label before this test:

{{miller}}

Where the spectrum shows the material it is labelled as, both methods named every one of the {{mi_n}} spectra correctly. That is a small set of clear spectra ({{mi_lo}} to 100 % at 95 % confidence for a set this size). Most of the other labels are not what the spectrum shows, so the lower score on them says as much about the labels as about the tool. This was measured with version 3. Miller 2022 is part of the training set now, so the test cannot be repeated. The weak point is the last row: {{mi_u}} of {{mi_un}} spectra of materials the tool was never taught still got a name.

### Reflectance ({{n_refl}} held-out records)

Classes: {{classes_reflectance}}. Nearly all its training data comes from one source.

{{conf_reflectance}}

### DSC ({{n_dsc}} held-out records)

Classes: {{classes_dsc}}.

{{conf_dsc}}

- **It narrows a family and does not name a grade.** Its 90 % set nearly always held more than one material, so it abstained {{dsc_abs}} of the time. Forced to guess, the model is right {{dsc_m}} of the time and the curve search {{dsc_s}}.
- **Run heating ramps.** {{dsc_ramps}}
- **Where it does reach a grade:** a melting point separates HDPE from LDPE (about 130 against 110 degC) and PA6 from PA66 (about 220 against 260 degC). The scores are in the section on grades above.
- Tg is always read as the midpoint at half step height (ISO 11357-2), and Tm and Tc as peak temperatures (ISO 11357-3). The code refuses to subtract two values read by different conventions. How few published values that leaves is said below.
- **PVC and polyurethane are its weak spot.** In the held-out set it puts PVC first on 6 of 13 curves, and polyurethane on none of 6, though both are in the first five on nearly all. Neither shows a clear melting peak, so all there is to read is a small glass-transition step. PVC has 25 development and test curves and polyurethane 12, each from two laboratories, so the tool learns from one and is tested on the other.
- **A better reading of that step did not help.** I added the temperatures and strengths of the steepest rises and falls, and averaged the trees with boosting. On the development laboratories the average laboratory went from 57 to 62 %. On the held-out records (one more look, three random starts) the overall score did not rise, 74 to 73 %, and PVC fell to none. So the tool keeps the old reading. On the new laboratories in the table under TGA it again missed both PVC curves and 15 of 16 of polyurethane. Most of those polyurethanes melt near 40 degC, which is their polyethylene glycol, and the tool takes them for polycaprolactone. What it needs is heating runs of PVC, polyurethane, ABS, PC, PMMA and silicone from more laboratories.
- Per cent crystallinity uses literature melting enthalpies: [TA Instruments TN048](https://www.tainstruments.com/pdf/literature/TN048.pdf), and 93 J/g for PLA (Fischer 1973). The 5 % standard uncertainty on them is my allowance for the spread in the literature.

**What this does that NETZSCH Identify does not, and what it does not.** The idea that Identify handles only single polymers is out of date, so please don't use it in the write-up. Its KIMW library covers [1,250 measurements on 174 polymer types](https://analyzing-testing.netzsch.com/en/products/software/identify) and [includes blends](https://analyzing-testing.netzsch.com/en/application-literature/polymer-identification-by-means-of-kimw-database-and-identify). NETZSCH has [quantified HDPE and PP in recyclate](https://analyzing-testing.netzsch.com/en/application-literature/netzsch-tools-to-identify-and-quantify-different-plastic-compositions-in-the-recycling-stream), and sells [Proteus Now Quantify](https://analyzing-testing.netzsch.com/en/application-literature/using-dsc-to-quantify-polymer-mixtures-possiblities-and-challenges) for mixtures, PA6 with PA66 included. Curve search is not new here either. What can be claimed: open data and code, spectra and thermal curves in one tool, accuracy on instruments never seen, published detection limits, and an answer that can be ABSTAIN or CONFLICT.

### TGA ({{n_tga}} records)

Classes: {{classes_tga}}.

{{conf_tga}}

Version 1 had three plastics and 20 curves, and both methods were right on 90 % or more. With {{tga_c}} classes and {{tga_src}} sources the score is {{tga_s}} for the search and {{tga_m}} for the model, but more than half of the curves are now hydrated cement, which is easy: every one was found in a laboratory left out. **On the other {{tga_p_n}} curves the search is right on {{tga_p_s}} and the model on {{tga_p_m}}. The list that the tool prints, the mean of the two, has the right plastic first on {{tga_l_1}} and in the first five on {{tga_l_5}}.**

**Cement is the only material TGA may name.** Until 2027-01-01 the tool also gave that name to ceramics, fibres and carbons, because anything that keeps most of its mass looked like cement to it. It now reads the whole mass curve and its rate of loss instead of four numbers, learns the materials it isn't taught as one class of their own, and compares curves by distance. It names cement only if that is more likely than not, the search agrees, the sample loses more than 2 % of its mass by 540 degC, and the curve shows the sharp loss of calcium hydroxide near 450 degC. A flatter curve is reported as a ceramic, a glass, a metal, unhydrated cement or the like.

{{tga_change}}

Every source was left out in turn. The features and the other conditions were chosen on half of the sources and checked on the other half.

**The calcium hydroxide step was added after a test on new laboratories.** 176 TGA and DSC curves that had just been collected for version 8 were shown to the tool before any training on them. Three TGA curves were too short to read. Of the 114 readable TGA curves of materials it isn't taught, the old tool called 61 cement, and the new one without the calcium hydroxide condition still called 46 cement: activated carbon, biochar, clays and clays cured with sodium hydroxide. With the condition it is none. The limit, twice the loss just before and after the step, was set with both sets in view, so that none is not a fresh test. In the sources left out in turn no other material named cement came above 1.0, and in the new ones none came above 1.9. The price is that pastes without the step, such as some with much fly ash, calcined clay or gypsum, are no longer named. They are listed first instead.

{{thermal_new}}

The curves are by Dittmann and others (Zenodo 3716316), Shuzhuang Wu (Zenodo 20739985), Alastair Marsh (University of Bath 00565, 00590, 00591), Raghav and others (figshare 34696410), Aleksandra Lawniczak (10.34808/xmfc-b438), Ritzen and others (10.4121/13603775), Gotti and others (10.6092/unibo/amsacta/6358), Hejna and others (Zenodo 18978654), Jiang and others (figshare 6797828), Divan Coetzee (Zenodo 20298865), the Ithaka Institute (Zenodo 12076799) and Ren and others (Zenodo 5012837).

Naming plastics from TGA alone was tried and gave 8 to 30 wrong names whatever the rule. What would help: curves to 800 degC or more, of plastics and of unhydrated clinker, from more laboratories.

Its other real use is the residue, which weighs a mineral or carbon filler directly: PP with 20 % carbon fibre leaves 17.5 to 18 %.

## Powder diffraction

A powder pattern is intensity against angle from many small crystals at once. It is its own technique here, apart from single-crystal diffraction (next section). The corpus has {{pw_n}} measured patterns: {{pw_powder}} are powder diffraction by the source's own words or because the specimen was a powder, {{pw_not}} come from sources that don't name the method, and {{pw_graz}} are grazing-incidence scans of a surface. Diffraction never enters the fusion, and its answer stands beside the others.

{{pw_all}}

- **Minerals and compounds: this is a clean test.** Most of the patterns are the mineral collection of the Paris natural history museum (MNHN), new in version 5, and the search was not changed for them. It compares with {{lib_n}} SIMULATED patterns, and any of them may win. The pattern alone gives a shortlist and never a name, because compounds of one structure type look alike. With the elements it names. Of its {{pw_min_ele_wrong}} other names, two are magnetite given a distorted form of the same Fe3O4, one is mimetite called clinomimetite, its close variant, and one is analcime called a chabazite.
- **The elements were taken from the ideal formula.** EDS or XRF will sometimes miss one or add one, so expect less. 60 patterns whose mineral or compound has no entry of that name in the library are not counted.
- **Metals: not an unseen test any more.** These are {{pw_met_lin_patterns}} patterns from {{pw_met_lin_sources}} sources that were not used for tuning, but most were scored once before. "Right" is the main structure (fcc, bcc or hcp), not the alloy. Six of the wrong names are one Cr-Nb-Ti-Zr alloy system from one laboratory.
- **Named classes: the measured patterns of other laboratories are not enough to learn from.** Library search and trained model were tried here exactly as for infrared, on 13 classes ({{pw_classes}}), and they are right {{pw_cls_sea_first}} and {{pw_cls_mod_first}} of the time. Even when both agree, {{pw_cls_sea_named_right}} of {{pw_cls_sea_named}} names are right. **So the tool doesn't use them.** Many of the mistakes are between metals that share a line: the second line of aluminium and the first of iron both lie near 44.7 degrees. The fitted cell answers a simpler question, which structure it is, and is right far more often.

By what the source says about the method and the specimen (in a solid piece or a film the grains can line up and change the peak heights):

{{pw_split}}

### How the search does it, and older tests

1. **Crystal system from the peak positions alone, with no library.** It looks for a unit cell that explains the lines, as instrument software does. It never answers for monoclinic or triclinic cells, and says nothing about most of them.
2. **Phase search against the SIMULATED patterns.** They are calculated from published crystal structures (Crystallography Open Database, measured cells) and from computed ones (JARVIS). The named phase must hold all the elements given with `--elements`.
3. **Full-pattern fit** with SIMULATED references, reported as R_wp and the Smith-Snyder figure F_N. It named {{fit_n}} of {{xrd_n}} patterns from papers. Some of those names are wrong, for silver, gold and similar metals taken for aluminium or austenite, because the right phase was not in its small library.

The first two were scored on [opXRD](https://zenodo.org/records/15298026)'s measured patterns, whose phases the depositors state:

{{phase}}

- "In the library" means a structure with the same composition, cell volume and crystal system is there. Rows made from opXRD's own cells were left out, because they are the answers. Some of the other rows may still come from the same published structure, so expect a bit less on a new sample.
- The limits were set on a fifth of the patterns, which are not in this table. The first limits, set by hand on 76 patterns from papers, had looked better than they were: on opXRD about 4 in 10 crystal systems named were wrong. With the new ones it is still {{xs_wrong}} of {{xs_ans}}, all of them on the CNRS compounds. **Treat a crystal system from lines alone as a hint, except for simple solids.**
- When the true phase is not in the library, the tool should name nothing. It named one for 50 of 700, and half of those were near relatives: the same structure with one metal partly replaced.
- The computed polymer cells are 10 to 17 % too dense, so they are left out of the search. Polyethylene is in, with its measured cell. **Plastics are better named by infrared.**

### Single-crystal X-ray diffraction

This is a separate technique: one crystal is turned in the beam, and the result is a list of reflections and a solved structure, not a curve. **The corpus holds no measured single-crystal data, so there is no score, and the tool doesn't read it.** `--powder` refuses the usual single-crystal files (.cif, .hkl and others). The published crystal structures behind the SIMULATED powder patterns were mostly solved from single crystals, but here they serve only to calculate powder patterns.

## Reading values and comparing them with a table

This route uses no example spectra. It reads values off the curve and compares them with published ones. For band positions the table now holds {{kv_ir}} infrared and {{kv_ra}} Raman values from papers, beside the short list used before. The search and the model are scored on the same held-out records.

{{readout}}

It abstained on {{readout_out_ir}} of the infrared records and {{readout_out_ra}} of the Raman records of materials it does not list. The larger table names more materials than the short list did and is a little less often right, mostly because papers also list weak bands. The tool prints this as a third opinion beside the answer.

**Tg and Tm: the table exists, but hardly any of it may be used.** Of {{kv_tm}} published melting points, {{kv_tm_ok}} say how they were read (peak or onset). Of {{kv_tg}} glass transitions, {{kv_tg_ok}} do. Values read in different ways are never compared here, so the rest are left out. What remains answers {{th_a}} of {{th_n}} held-out heating curves. That is too thin to use, and the tool does not show it.

## Elements from EDS

The element finder was first tried on simulated spectra only. It has now been scored on every EDS spectrum in the corpus with a stated composition: {{eds_n}} spectra from one laboratory, NIST ([dataset](https://data.nist.gov/od/id/mds2-3244)), on four detectors. Repeats of one material on one detector are averaged first.

{{eds}}

- **It finds nine elements in ten, and about one material in four gets a false element above 5 %.** Check a surprising element by eye before using it.
- **It cannot test alloy grades.** Nearly all spectra are at 5 keV, where the K lines of chromium, iron, nickel and copper are not excited. The ones at 10 to 20 keV are pure copper. Alloy matching has still seen simulated spectra only.
- EDS cannot separate one hydrocarbon plastic from another. Its best use here is to give the diffraction search its elements.

## Metals and alloys

An alloy keeps the simple structure of its main metal, while its cell stretches with the composition. The phase search above looks for fixed cells, so it is the wrong tool for alloys. When all `--elements` are metals, or with `--metal`, a pattern now goes to a route that fits the cell freely. Methods, sources and limits are in [metals_card.md](metals_card.md).

- **Structure.** On {{mt_patterns}} measured patterns from {{mt_sources}} sources not seen before it answered {{mt_named}}, and the main structure was right in {{mt_right_main}}. The phase search had named {{mt_old_route_named}} of them.
- **Alloy family.** With the elements known, the right family came first for {{mt_family_first}} of {{mt_family_asked}}. Without them several families stay open. Austenitic steel and nickel superalloy share the same cells.
- **Grade.** Diffraction cannot tell 304 from 316, the composition can (`--composition`). Of 37 compositions measured by another laboratory, the right grade was among those that fit in 29 and the only one in 14. This was not an unseen test. "Fits" means this grade or a near twin, so the tool prints all of them. 209 grades are in the table, and maraging steels are not.
- **XPS** (`--xps`) found the main metal in 13 of 14 surveys, but 6 of 14 also got an element that is not there. It supports the others, and its elements are not passed on.
- Give the X-ray tube (`--tube`). With the wrong one every cell is wrong. Compounds in small amounts are a hint only.
- If a pattern does not belong to a simple metal structure, the tool says so and uses the phase search.

## Molecules: mass spectra and NMR

These two measurements name a molecule, not a plastic: a monomer, a solvent, an additive, a breakdown product. A solid plastic must be dissolved, extracted or heated until it breaks before either works. So the answers are listed beside the material answer and never combined with it.

The library search compares the peak list with every library spectrum. The trained model takes the search's twenty best molecules and re-ranks them on how the peaks agree, how far ahead the best one is and how much there is to compare. It was trained on spectra from laboratories (mass spectra) or papers (NMR) left out in turn. The limit for answering was set there too, at 95 % right with molecules missing from the library counted as errors. The test below was used once per method, except for GC-MS type spectra, as noted below. MS/MS was run again after a speed fix, and once more after the changes described below. Right means the right connectivity: mirror images count as the same molecule.

{{molecules}}

- **The fragment-spectra (MS/MS) drop of version 7 is mostly repaired.** The library had grown from 7,230 to about 41,500 molecules, with many more look-alikes, and the tool named 14 % of the known molecules. It now names {{mo_ans_MSMS}}, and {{mo_right_MSMS}} of those names are right. The right molecule comes first in {{mo_first_MSMS}}. The table below has the same spectra in three versions.
- **What changed for MS/MS:** the model now looks at all of a candidate's spectra and not only the best one, and once more without the precursor peak. It also counts how many laboratories measured the candidate and how many known molecules share its formula, because about four in five confident mistakes were isomers. Salts and tautomers of one substance count as one, since their spectra are the same (680 entries). It was trained on 20,000 development questions, where 6,000 were used before. All of this was chosen on development laboratories. The test laboratories were then looked at once more, so read that as a check and not as a fresh test.
- **A name can still be an isomer.** Positional isomers such as 2,4- and 2,5-dichlorophenol give nearly the same fragments. A second technique, best NMR, settles that.
- **Left out:** 2.56 million more NMR spectra of 1.43 million other molecules, read by software from papers. They would make the NMR search about eleven times as large and mostly add molecules far from materials.
- **Library sizes:** GC-MS type {{mo_lib_EI}}, MS/MS {{mo_lib_MSMS}}, 13C {{mo_lib_13C}}, 1H {{mo_lib_1H}}.
- **Gain of the model over the search:** GC-MS type {{mo_gain_EI}}, MS/MS {{mo_gain_MSMS}}, 13C {{mo_gain_13C}}, 1H {{mo_gain_1H}}, with 95 % intervals over laboratories or papers.
- **GC-MS type spectra never get a name, only a ranked list.** Too few development spectra had their molecule in the library ({{mo_dev_EI}}) to set a limit that holds. Isomers and relatives also look alike: most phthalates share one main peak at m/z 149.
- **I set aside GC-MS spectra that belong to another substance.** Metabolites are often measured as trimethylsilyl derivatives and filed under the free molecule, so the spectrum has ions heavier than the molecule. The rule is physical and applied to every part, but I found it on development spectra after an earlier run had scored the test, so this row is a second look. The scores are therefore not comparable with the plain search in the corpus census.
- NMR input is a list of shifts. Raw NMR curves are not read, because the corpus has none to test on. About 1 in 50 of the spectra that software read out of papers sits on the wrong molecule, which caps the score.
- **Every match names its source, authors and licence**, as the spectrum's record gives them. {{mo_authors}}
- MS/MS needs the precursor mass (`--precursor`).

MS/MS, the {{ms_three_n}} test spectra that all three versions were scored on and whose molecule all three libraries hold:

{{ms_three}}

The combinations of MS/MS with NMR or GC-MS further down were not part of this change.

**From molecule back to plastic, tried on real heated samples.** The Py-GC-MS runs of two laboratories were looked up product by product, and each recognised product gave a point to the plastics it is known to come from:

{{pyrolysis}}

The first laboratory's products are recognised well: benzene, toluene, naphthalene, ethylbenzene, alpha-methylstyrene and bibenzyl all match at 0.9 or better. **Naming the plastic from them is not reliable yet.** Polystyrene and PVC both give benzene, toluene and naphthalene. The library has no GC-MS spectrum of styrene from any other source, and styrene is the product that would settle it. The second PVC specimen (code PVCj) also gives styrene as its largest peak, so it isn't clean PVC, and the mistakes on it say little about the method. **At the second laboratory no product that counts was recognised, for any of its eight plastics or its mixture.** Two causes are likely. The library has no spectrum of styrene, methyl methacrylate or lactide from another source, and it probably lacks the larger fragments in these runs too. The detector was also overloaded, so each product had to be read from the flank of its peak. I did not tune the rule on any of these runs. The local tool now knows styrene from the first laboratory's runs, named from its ions without a standard, so it cannot be scored on them. The tool prints which plastics a molecule belongs to and leaves the conclusion to you.

## One spectrum for a shortlist, two for a name

The idea to test: one spectrum narrows the sample to five or ten candidates and sometimes names it, and a second kind of spectrum settles it. **It mostly holds, best for infrared with Raman. A second spectrum always left some samples as a shortlist, and EVA stays a problem, because Raman can't tell it from PE.** It assumes the library contains the material and the two spectra are of different kinds. Every record below comes from a source, laboratory or paper that the identifier never saw.

**Plastics.** Only cases with both measurements are counted, so the numbers differ from the fusion table further down. The two records are from different specimens of the same material, because very few samples were measured both ways. There are at most 20 materials to choose from, so a place in the first five is easier here than for molecules.

{{pair_mat}}

**EVA.** It is no longer taught in Raman, so where it appears here Raman knows nothing of it. Without it the pair puts the right one first in {{pair_noeva}} of the cases, names {{pair_noeva_named}} and is right on {{pair_noeva_right}} of those.

Infrared's first-five figure is low because of one source of particles on a filter, where the filter is what the spectrum shows. A shortlist cannot repair that. Without it and the deep-ultraviolet Raman source:

{{pair_mat_clean}}

**Molecules.** The library holds thousands of them. Carbon and proton NMR were taken from the same paper, so usually the same sample. The other pairs join spectra of different samples. Only pairs whose molecule is in both libraries count, except in the last column.

{{pair_mol}}

- **Two techniques seem to help most when they see different things.** This is my reading, not a separate test. MS/MS gives the mass and pieces, and NMR gives the skeleton. Carbon and proton NMR of one sample overlap more, so the gain is smaller.
- **Pairs with a GC-MS type spectrum have about 50 test pairs each, too few to trust.** They have no trained model and never give a name. A first version did train one, on development pairs in which the GC-MS library mostly lacked the molecule. It fell from 80 to 57 % with 1H and rose from 81 to 90 % with 13C. I then applied the rule already used for GC-MS alone, that the laboratory holding most of the library asks no questions. It leaves about 25 usable development pairs, so the plain sum is used instead. That is a second look at these test pairs. The two pairs with 13C were also run again under that rule, because one contributor holds over half of the 13C library.
- The plastics numbers reuse held-out records that were already scored above, with nothing changed in the method.

## More techniques: refractive index, EELS, DMA, evolved gases, WAXS

These were added for a second measurement, not for a name. Each record is compared with the records of all other laboratories. Nothing is trained.

{{tech}}

- **The elements plus one refractive index value are a strong pair for inorganic solids.** The table's rows with elements count only materials that share their elements with another material on the list. Where no other material has the same elements, the elements have already settled it. The elements were taken from the formula, so this assumes that EDS or XRF found exactly the right ones, which it often doesn't (see the EDS section). A single value from a refractometer does as well here as the whole curve.
- **EELS alone gives a shortlist.** The records share few materials, so its rows are thin.
- **DMA and evolved gases are thin.** The DMA records that can be tested are nearly all PLA. The evolved gas spectra come from one laboratory, so other samples stand in for other laboratories and the row is optimistic.
- The pyrolysis row is the plain comparison of summed spectra. A better way is in the next section.

**Refractive index beside an infrared or Raman spectrum.** Four plastics have an index at 589 nm from two or more laboratories. The index of one laboratory is weighed against the others' values. The filter source is left out, because there the spectrum shows the filter.

{{tech_index}}

This says little yet. The spectra alone were already right on most of these. The library has no index at 589 nm for PE, PP, PA, ABS or PTFE, so for those an index changes nothing. PS and PC lie within 0.01 of each other, so it cannot separate them. The tool shows the re-weighed order beside the answer and never turns it into an answer. The least spread assumed for a plastic (0.01) was set after a first run was too sure of silicone.

**WAXS is powder diffraction and goes through that search.** On {{wx_all}} gypsum board patterns of one laboratory, with the elements given, the tool named {{wx_named}} and was right on {{wx_right}}. Without the elements it ranked the right phase first on {{wx_first}} and named {{wx_bare}}. The right phase here is gypsum or the hemihydrate, read from the pattern's own first line, because many of the deposit's names contradict the pattern. So this checks that the search agrees with that line. It covers one mineral system and is a demonstration.

Atomic emission (LIBS, glow discharge) gives elements, which go in with `--elements`. UV-Vis, MALDI-TOF and GPC describe a sample and have no route here. Auger, atomic absorption, small-angle scattering, neutron scattering, micro-CT and EBSD have no usable open data, or describe one specimen and not a material.

## A second number: density and CHNS

A density or an elemental analysis cannot name a plastic, but it can settle a shortlist. Here each held-out spectrum is joined with the number that yet another laboratory measured on the same plastic. Densities are compared with the values of the other laboratories, analyses with the composition calculated from the repeat unit. The rows average over plastics, so a plastic with many spectra doesn't dominate.

{{nu_table}}

- **A density helps Raman most.** With it, PET rises from {{nu_PET_a}} to {{nu_PET_b}} and PP from {{nu_PP_a}} to {{nu_PP_b}}. Infrared is already right on most of these plastics.
- **It can also mislead.** PVC falls from {{nu_PVC_a}} to {{nu_PVC_b}}, because its density depends on the recipe and only two laboratories gave one. Glass fibre, plasticiser and foam shift a density too, and those samples are left out of the table.
- **A plastic without a reference value keeps the chance it had.** PLA, PTFE and silicone have no usable density in the library. Until version 5 they got an average chance, which pushed them down when they were wrong and flattered these scores. Now a number says nothing about them.
- CHNS cannot separate PE from PP, nor PA6 from PA66, because they have the same composition.
- The least spread assumed for a density (0.02 g/cm3) was chosen before the first run and not changed after it.

**Whole pyrolysis runs.** Instead of naming each product, the tool can compare a run with whole runs of other laboratories:

{{py_runs}}

Matching the separate products beats matching the sum. With only 9 to 20 plastics to choose from, a place in the first ten says little. The last row shows what happens when nobody removes the peaks that also turn up in runs of other plastics. With a number from another laboratory:

{{py_second}}

A run with a density is the strongest new pair, but it rests on three laboratories and a few plastics, and the caution about reference values applies here as well.

## New laboratories, one look

The tool was run as built, with its own thresholds, on laboratories it had never seen. Nothing was changed afterwards.

**The same 23 plastic pieces with several techniques** (RAMSES, Helmholtz Institute Freiberg). Here two spectra really come from one piece. "Pieces" counts those whose plastic every measurement in the row was taught, and the two scores next to it use those. The named columns count all 23 pieces.

{{lab_table}}

- **No piece got a wrong name, in any row.** Raman alone nearly settles these clean pieces. Raman could not name two black ABS pieces, and no pair could either.
- **Infrared reflected off the surface is not the infrared the tool was taught.** Read as it is, it is weak. A Kramers-Kronig transform turns a mirror-like reflection into an absorption and helps (`--ir-kind reflectance`), but a normal ATR spectrum is far better. Both readings were fixed before looking.
- Near-infrared scores cover fewer pieces, because the tool was never taught near-infrared of PC, PMMA and PTFE.

**Near-infrared of plastics and litter, dry.**

{{nir_table}}

Of {{nir_n}} curves of plastics it knows, it named {{nir_named}} and was right on {{nir_right}}. Of {{nir_x}} curves of plastics it was never taught, it named {{nir_x_named}}, all of them PE. It took {{nir_abs}} pieces of ABS for PS, which ABS is partly made of. The first version of the tool, scored here before it had seen any of these laboratories, named fewer curves (126) and made no mistake on them. Version 6 brought no new reflectance spectra, so this is the same result as on version 5. Thin black film defeats it. MADLib is dominated by a few sample sets, and many curves are the same material aged in different ways.

**ToF-SIMS** (`--sims`) has two laboratories, read off printed figures, with five plastics in common. Of 11 spectra the right plastic comes first in 5 and in the first five in 8. PE fails in one direction. It gives a shortlist only.

### Ruled out

XRF (1,310 spectra) and XPS (406) are in the corpus now, but hardly any material in them comes from a second source, so an identifier could not be tested. X-ray absorption has 116 spectra. Near-infrared and metal DSC come from too few sources to test.

## Images, as a second opinion only

An image never names a material here. It settles a few pairs that spectra can't separate, once another measurement has narrowed the case down.

- An optical image of a polished, unetched section tells ductile from grey cast iron: 51 of 51 images right, from 22 papers and 18 laboratories, with limits set beforehand. The images were clean ones picked by hand, compacted iron can't be told from grey, and the check doesn't show that a sample is cast iron.
- An electron micrograph (`--sem`) told cotton from a bast fibre on the 27 of 42 new images it answered, all right, and halloysite from kaolinite on 24 of the 25 of 38 it answered. It called 6 of 13 viscose images cotton or bast, so it is no use on viscose. Details: [lookalike.md](lookalike.md).

## Mixtures

Percentages for spectra are shares of the *signal*, not weight. Turning one into the other needs the ratio of absorption strengths, which one weighed blend per pair would give.

### Limit of detection: two polymers by infrared, SYNTHETIC

Smallest share of the minor component found in 95 % of {{ir_series}} series (three seeds together), with 5 % false alarms, for the worse of two instruments. Mixtures bend: part of each sample is patchy, strong bands saturate, bands shift, baselines drift, and the unmixing references come from other laboratories.

One spectrum, components not known:

{{lod_pairs_one}}

A series of nine blends of the same two materials, both known:

{{lod_pairs_series}}

### Polymer with mineral filler by infrared, SYNTHETIC

Every calcite, talc and quartz spectrum in the corpus is a reflection spectrum from one source. These limits hold for reflection and say nothing about ATR.

One spectrum, components not known:

{{lod_fillers_one}}

A series, both known:

{{lod_fillers_series}}

### Two-phase alloys by diffraction, SIMULATED

Smallest weight per cent of the minor phase that is found in 95 % of the series. {{xrd_series}} series per pair, {{xrd_seeds}} seeds together. Where the seeds alone give different limits, their range is in brackets. No measured series with known weight fractions exists in the corpus. Al2Cu has one structure in the database, so there the fit had the exact answer available and its row is optimistic.

{{xrd}}

The limits can only fall on the tested steps (0.5, 1, 2, 5, 10, 20, 30, 40 and 50 %), so a one-step difference says little. The full-pattern fit has the lower limit in three pairs, MCR-ALS in three, and they are level in four. NMF is worse than both in five. Cementite in ferrite is the weak case: its lines crowd around the strongest ferrite line near 45 degrees, so the full-pattern fit needs 20 wt %, MCR-ALS needs 50 and NMF fails. An earlier run with 60 series gave the same picture.

### Which method wins

{{methods}}

- **Curve resolution (MCR-ALS) wins below about 20 %**, with matrix factorisation (NMF) close behind. Both need a series of blends and the names of the two materials.
- **Least squares with the pair known is better near 50:50**, where the other two let the components drift into each other. It is also the only one of the three that works on a single spectrum.
- **PE with PP is the pair to worry about.** On the worse of the two instruments no method finds one in the other reliably, even at 50 %. DSC separates them on melting point.

The tool runs least squares, and its intervals show the cost: half of them are wider than {{iv_unknown}} points when the components are unknown, and {{iv_known}} points when you name them with `--components`. Coverage on synthetic mixtures kept aside was {{iv_cov}} and {{iv_cov_known}} for a 90 % target. 

Without `--components`, the tool only says "mixture" when the second share is above {{gate_cut}} and no single material was named. Lower limits called too many pure samples mixtures.

{{gate}}

**So a single infrared spectrum usually misses a blend and names its main component.** If you suspect a blend, name the components, or run DSC on a heating ramp.

### Real mixtures

{{real}}

- PA6 with PA66 by DSC is the only sizeable real test. The ranking is right and the numbers are 7 to 20 points off.
- 1 to 10 % cellulose in LDPE is not seen by infrared at all, in line with synthetic limits of 10 % and up for every pair.
- The rubber blends have three spectra each. They show that the method runs and nothing more.
- Version 2 added about 200 more infrared curves of filled plastics and blends, mostly PLA with layered hydroxides or lignin and PE with fillers. They are not unmixed yet, because the corpus has no pure spectrum of most of those fillers.

### Blends worth your instrument time

Melt-mix them (or press pellets together twice) and measure three spots or pieces each. Weigh the pellets. Loose pellets in a cup don't count, because ATR sees only the top micrometre or two.

1. **HDPE with PP at 0, 5, 10, 20, 50 and 100 wt %, by infrared and DSC.** The commonest recycling blend, the hardest pair above, and a direct test of the claim that DSC rescues infrared.
2. **PP with calcium carbonate at 0, 5, 10, 20 and 40 wt %, by ATR infrared and TGA.** The corpus has no ATR filler data, and the TGA residue gives the true loading.
3. **PET with PP at 5, 10, 20 and 50 wt %, by infrared.** An easy pair. If this fails, the fault is in the method and not the pair.

Skip PA6 with PA66 unless you have the time: 45 real curves exist already.

## Fusion

Any subset of channels can be combined. Each contributes calibrated probabilities. If two channels each rule out what the other still allows, at 95 %, the answer is CONFLICT and the tool names the measurement to repeat. With three or more, one that contradicts the rest is set aside and named, see below. The answering limit is set per combination on dev cases. I changed it from one shared limit after the first run answered too readily from DSC with TGA. A combination also needs at least one measurement that names a material by itself. When I added that rule, on version 2's dev cases, combinations without one were right 80 % of the time when they answered, and the others 99 %. The rule was prompted by one wrong case from a held-out source, so the held-out numbers below are a second look.

These cases are **assembled**: one record per channel, same material, different physical samples, all from held-out sources.

{{fusion}}

### Several measurements, one of them odd

One measurement that contradicts the others used to turn the whole answer into CONFLICT, however many agreed. Now it is set aside when it is the only one that contradicts, at least two of the others put the same material first by themselves, and those others would give an answer without it. The tool then says which measurement it set aside and what that one points to. The test swaps one measurement for that of another material, as if a sample had been mixed up. **The swaps are SIMULATED, the spectra are measured.** The rule was chosen on the development sources, out of four versions of it.

{{odd}}

- **Two measurements can't settle a contradiction.** With one of two swapped, the tool often still gives a name, because a weak technique rarely contradicts openly. A third measurement is what makes a mix-up visible.
- **Two against two stays a CONFLICT.**
- The last column counts the swapped technique as named when the tool lists it as pointing elsewhere or against the answer.
- Everything that isn't combined is held against the answer instead (`ident/together.py`): density, refractive index, elemental analysis, elements from EDS or XRF, DMA, evolved gas, ToF-SIMS, pyrolysis and EELS. The tool prints how many measurements back the answer and which speak against it, for example PVC without chlorine. That list never changes the answer, and it was checked in unit tests only.

What each channel adds to the other three:

{{gains}}

**Infrared with Raman is the pair that pays. Reflectance and DSC add almost nothing, so leave them out of the fusion when you have both spectra.** They stay in the tool for cases with nothing else. {{fusion_wrong}} The nitrile check was not part of this table, and the ABS cases called PS are the ones it is meant for. Fusion was not tested on unfamiliar materials, so the warning above applies to it too.

Samples that really were measured by two or more methods, each predicted without its own source:

{{fusion_real}}

This is the harder test, because real channels share a sample and so share its problems. With a spectrum present, all 80 samples are right, but 65 of those are one polyethylene study. **DSC with TGA and no spectrum is still not safe to answer from**: its best guess was right on 20 of 24, with DSC alone right on 21 and TGA alone on 13. Before the change to TGA on 2027-01-01 those were 20, 21 and 16: the new model reads the whole mass curve, and the polyethylene with fillers in this set now often looks like PET to it. With a limit of its own the pair would answer five of the 24, all rightly. That is too few to trust, so the tool gives no name on that pair and prints both opinions. In version 1 it answered all 24 and was wrong on 9. No real sample triggered CONFLICT, so that path is tested on assembled cases and in the unit tests only.

## What to measure next

When the tool can't name a sample, it now says which measurement would help most. For each one not taken yet it works out how often the right material would then come first, from the current ranking and from what that technique said about each candidate in laboratories it had not seen. Tested on held-out cases that one measurement had left open, with at least two others to choose from:

{{advice}}

- **The advice is worth following after an infrared or a Raman spectrum.** After DSC or near-infrared any spectrum helps about as much, and the advice was no better than taking either.
- The tool's own estimate is cautious: the right material came first more often than it said, in every row.
- These cases are assembled from different specimens, like those under "Fusion", and there are only 6 to 8 materials in each row.
- **Spectra beat simple numbers.** A density and a CHNS analysis of the same plastic, measured in other laboratories, were tried as the next step as well, where the tool expected them to help:

{{advice_numbers}}

  A density after infrared or DSC made the list worse, because most plastics have a density from only one or two laboratories here. So the tool doesn't suggest one, except for the grade of PE. It suggests CHNS after the best spectrum, which helped in every row, on 2 or 3 materials each. This choice was made after seeing the table, so it needs a fresh test.
- **Elements** (EDS or XRF) are suggested when a candidate must hold one that the others don't need, such as chlorine in PVC. That part follows from the formulas and was not tested on spectra.
- **Powder patterns, molecules and metals get a suggestion as well.** A powder pattern that names nothing asks for the elements and says which ones split the first five candidates. A mass spectrum or a proton NMR asks for carbon NMR, and carbon NMR for proton NMR, with the scores of measured pairs from above. A metal pattern asks for the composition.
- A few fixed rules cover what a ranking can't show, and they were not tested: DSC for the grade of PE, nylon or PET, infrared when Raman says PE (EVA looks the same there), DSC when the infrared reads as a mixture, Raman to settle ABS against polystyrene, and pyrolysis GC-MS or EDS with diffraction for a sample unlike anything known.

## Using it

```
python -m ident.identify --ir film.csv --raman film.txt
python -m ident.identify --ir blend.csv --components PE,PP
python -m ident.identify --powder pattern.xy --elements Ti,O
python -m ident.identify --powder steel.xy --tube Co --composition Fe=66,Cr=17,Ni=12,Mo=2.5
python -m ident.identify --gcms product.txt
python -m ident.identify --index 2.61 --elements Ti,O
python -m ident.identify --raman film.txt --density 1.19 --index 1.49
python -m ident.identify --pygcms sum.txt --pyproducts peaks.txt --chns C=60,H=8.1,N=0
python -m ident.identify --msms scan.txt --precursor 279.159
python -m ident.identify --c13 "171.1 60.4 21.0 14.2" --solvent CDCl3
python -m ident.identify --dsc run.csv --mass 5.2 --rate 10 --exo down
```

An answer can carry a low probability, because the 90 % set can hold one material that is itself unlikely. The tool then prints "weak". With version 2's model, one polymer it was never taught (PEF, a relative of PET) came out this way, as PET at 30 %.

The shipped model is trained on every source, held-out ones included. The accuracy to quote is the one above, measured before that.

## Limits of this card

- The model in the tool is one random start (seed 0). "Five random starts" shows how far others differ.
- The mixture, older diffraction, EDS and pyrolysis sections were scored on version 3 and not repeated: versions 4 to 7 added little pure material to them, apart from powder diffraction, which has new tests.
- 80 held-out infrared records are labelled "PET or polyester" and count as an unfamiliar material. The tool calls most of them PET, so its rate of false names is overstated by about that much.
- The corpus labels cellulose acetate as cellulose, and one PS and PVC blend as PS. Both show up as "errors" in Raman.
- Search or model was chosen on dev sources, where the model looked slightly better. On the held-out sources the search leads in infrared, reflectance and TGA and the model in Raman and DSC. I have not switched, because choosing on the test set would spoil it.

Statistics and uncertainty handling followed Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026), *Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents*, [arXiv:2609.00065](https://doi.org/10.48550/arXiv.2609.00065).
"""
