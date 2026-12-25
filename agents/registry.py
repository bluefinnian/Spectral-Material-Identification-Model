"""Source registry. A source is downloaded only when status == 'cleared'.

The licence text shown in data/SOURCES.md is copied from the source's own page or API,
which `fetch.py` saves under data/licences/ before any data file is requested.
"""
import csv
from pathlib import Path

CCBY = "Creative Commons Attribution 4.0 International"
CCBYNC = "Creative Commons Attribution Non Commercial 4.0 International"
CC0 = "Creative Commons Zero v1.0 Universal"


def zen(rec, *patterns, lic="CC-BY-4.0", **kw):
    """Zenodo record; patterns are case-insensitive regexes on the file name (none = every file)."""
    return dict(kind="zenodo", rec=str(rec), patterns=list(patterns), licence_id=lic,
                url=f"https://zenodo.org/records/{rec}", status="cleared", **kw)


def dv(host, doi, *patterns, lic="CC-BY-4.0", **kw):
    return dict(kind="dataverse", host=host, doi=doi, patterns=list(patterns), licence_id=lic,
                url=f"https://{host}/dataset.xhtml?persistentId={doi}", status="cleared", **kw)


def fig(art, *patterns, lic="CC-BY-4.0", **kw):
    """Figshare article, including the supplementary files that ACS, PLOS and others deposit there."""
    return dict(kind="figshare", rec=str(art), patterns=list(patterns), licence_id=lic, url=f"https://figshare.com/articles/dataset/_/{art}", status="cleared", **kw)


# Crystal structures used for SIMULATED powder patterns. Entries from high-pressure work and alloys were passed over.
# Entries of the full COD snapshot taken by number although they contain C-H bonds (the snapshot is otherwise cut to inorganic structures).
XRD_PHASES = {
    "1552371": "isotactic polypropylene, alpha", "4114994": "cellulose I beta", "4114382": "cellulose II", "7111973": "ZIF-8", "4118891": "ZIF-8",
    "9005387": "zeolite NaX", "9000124": "faujasite-Na", "9011480": "ZSM-5 framework (MFI)", "4510745": "CsPbBr3",
}
COD_IDS = {
    "4113928": "ferrite", "4113931": "ferrite", "5000217": "ferrite", "9006587": "ferrite",
    "9008469": "austenite", "9012706": "austenite",
    "2300076": "cementite", "1008725": "cementite", "9016584": "cementite",
    "4004108": "Al (fcc)", "9008460": "Al (fcc)", "9012002": "Al (fcc)",
    "9012196": "Al2Cu", "1538127": "Mg2Si", "1537740": "Mg2Si", "9009039": "Mg2Si",
    "9008517": "alpha-Ti", "9016190": "alpha-Ti", "9017383": "alpha-Ti", "9012924": "beta-Ti", "9008554": "beta-Ti",
    "5000216": "Cu", "9008468": "Cu", "9012043": "Cu", "9008522": "Zn", "9012435": "Zn",
    "1547350": "calcite", "9015662": "TiO2 rutile", "9007531": "TiO2 rutile", "9004141": "TiO2 rutile",
    "9015929": "TiO2 anatase", "9008213": "TiO2 anatase", "7206075": "TiO2 anatase", "9008297": "talc", "9008040": "talc",
    "5000035": "quartz", "9005017": "quartz",
}

SOURCES = {
    # --- infrared, polymers
    "ftir_plastics": zen(10736650),
    "ftir_filter": zen(16421747, r"\.csv$", r"ipynb$"),
    "ftir_platereader": zen(10126851, r"databasedata", r"\.R$", lic="CC-BY-NC-4.0", last=True),
    "ftir_tgtm": dict(kind="zenodo", rec="16024594", licence_id="UNRESOLVED", url="https://zenodo.org/records/16024594", status="held",
                      reason="Record says CC BY 4.0, but its spectrum ids are Wiley SpectraBase ids, so the depositor may not hold the right to relicense them. Downloaded before this was found; excluded from the corpus."),
    "ftir_agri": zen(21822279),
    "ftir_metalloid": zen(14772651, r"FTIR"),
    "ftir_rusanda": zen(13850936),
    "ftir_groups": zen(24440980, lic="CC-BY-NC-4.0", note="group annotations only, contains no spectra"),
    # --- raman
    "raman_raspi": dv("borealisdata.ca", "doi:10.5683/SP3/8UQQQN", r"readme", r"raspi"),
    "raman_agh": dv("agh.rodbuk.pl", "doi:10.58032/AGH/TMVFSS", lic="CC-BY-NC-4.0"),
    "raman_mpsl": zen(17710809, r"TXT"),
    "raman_selfbuilt": zen(21536105),
    "rod": dict(kind="rod", licence_id="CC0-1.0", url="https://solsa.crystallography.net/rod/", status="cleared"),
    # --- reflectance
    "refl_vnir_mp": zen(20180898, r"clean_reference_library", r"hdpe", r"PVC"),
    "refl_mixtures": zen(14233290, r"Reflectance\.csv", r"README"),
    "refl_soil_mp": zen(24198288),
    "usgs_splib07": dict(kind="sciencebase", item="586e8c88e4b0f5ce109fccae", patterns=[r"splib07a\.zip$"],
                         licence_id="CC0-1.0", url="https://doi.org/10.5066/F7RR1WDJ", status="cleared"),
    # --- diffraction
    "cod": dict(kind="cod", ids=list(COD_IDS), licence_id="CC0-1.0", url="https://www.crystallography.net/cod/", status="cleared"),
    "pe_cell": dict(kind="text", licence_id="CC-BY-4.0", url="https://pmc.ncbi.nlm.nih.gov/articles/PMC9863181/", status="cleared",
                    note="unit cell of orthorhombic polyethylene at 300 K from Tashiro et al., Polymers 2023, 15, 465, fig. 30; no file is downloaded"),
    "seidb": zen(10409160, lic="CC0-1.0"),
    # --- thermal analysis
    "dsc_al6xxx": zen(18936092, lic="GPL-3.0-or-later"),
    "dsc_pa6pa66": zen(15845146),
    "dsc_pcl": zen(17293641, r"txt$"),
    "dsc_pla_stereo": zen(17288962),
    "dsc_pdlla15k": zen(17294879),
    "dsc_p3ht": zen(17208100),
    "dsc_pepp_env": zen(13222145),
    "dsc_cups": zen(15149312),
    "dsc_pet_enz": zen(5657200, r"DSC", r"readme"),
    "dsc_sodis_pp": zen(5896846),
    "dsc_ftpo_rex": zen(11385884),
    "dsc_ftpo_kneader": zen(11386254),
    "dsc_plapha": zen(18940798),
    "dsc_plaphsq": zen(18939740),
    "dsc_pefpbf": zen(18923448),
    "dsc_rpp": zen(20036049, r"DSC", r"Raman"),
    "dsc_petpc": zen(19372767, r"dsc", r"\.txt$"),
    "dsc_epoxy_wind": zen(8113838),
    "dsc_trex": zen(17609369, r"DSC", r"FTIR_Ref", r"Glycolysis", r"RecyclingBatches"),
    "dsc_epoxy_film": zen(25507068),
    "dsc_epoxy_mnp": zen(14795179, r"txt$"),
    "dsc_ebeam": zen(4574259, lic="CC0-1.0"),
    "dsc_agriplast": zen(10995989),
    "dsc_plapbsu": zen(15863710),
    "dsc_papado1": zen(15968033),
    "dsc_papado2": zen(15968771),
    "dsc_papado3": zen(15969218),
    "dsc_blacktea": zen(18945942, r"DSC", r"FTIR_spectra", r"abbrev", r"txt$"),
    "dsc_biolldpe": zen(18946029, r"DSC", r"FTIR_spectra", r"txt$"),
    "dsc_pine": zen(18979413, r"DSC", r"abbrev"),
    "dsc_pllatap": zen(21283229),
    "ftir_pllatap": zen(21451752, r"FTIR", r"DSC"),
    "dsc_plaphbv": zen(21410689),
    "dsc_vitrimer": zen(8008831, r"zip$"),
    "dsc_pa6can": zen(21932539),
    "dsc_plamwcnt": zen(20061737),
    "dsc_ldpefill": zen(25221613),
    "dsc_perec": zen(21495454),
    "dsc_ppcf": zen(17533338),
    "dsc_pcl_np": zen(18880849, r"^DSC.*txt$"),
    "dsc_pha_unsat": zen(19202959),
    "dsc_microwpc": zen(14591484, r"^DSC.*xlsx$"),
    "dsc_mulch_uv": zen(13980629, r"DSC"),
    "dsc_steel_dta": zen(13736273),
    "dsc_ni_super": zen(5526715, r"experimental", r"reference"),
    # --- property tables
    "polyomics": dict(kind="hf", repo="yhayashi1986/PolyOmics", files=["all_data.parquet"], licence_id="CC-BY-4.0",
                      url="https://huggingface.co/datasets/yhayashi1986/PolyOmics", status="cleared",
                      note="property table: 1,148,290 computed values in corpus/tables/properties.parquet"),
    "openpoly": dict(kind="hf", repo="cooperzvegintzov/OpenPoly", files=["experiment_polymer_data.xlsx"],
                     licence_id="CC-BY-4.0", url="https://huggingface.co/datasets/cooperzvegintzov/OpenPoly", status="cleared",
                     note="property table: 14,904 measured and 6,498 computed values in corpus/tables/properties.parquet (a redistribution; the card states the original is CC BY 4.0)"),
    # --- data published with a paper. "state" holds what the source says about all its specimens; null fields mean it does not say.
    "tga_textiles": zen(18468840, r"txt$", state=dict(form="fibre")),
    "tga_plapbsu": zen(15863699, paper="10.1007/s10924-023-02981-0", state=dict(prep="rapid reactive processing of L-lactide with PBSu")),
    "tga_biochar": zen(15968233, paper="10.3390/polym17030263"),
    "tga_pla_stearate": zen(22895778),
    "tga_polyisoprene": zen(4991241, lic="CC0-1.0", state=dict(prep="anionic polymerisation under high vacuum")),
    "thermal_pha": zen(23220813, state=dict(prep="melt compounded")),
    "thermal_softrobotics": zen(14983287, r"^(Thermal|Glass|Melting)", paper="10.1002/aisy.202500699"),
    "thermal_plastarch": zen(6584923, r"^(DSC|tga|README)", lic="CC0-1.0", state=dict(prep="melt extruded and compression moulded")),
    "thermal_rcf_tape": zen(10148562, r"^(DSC|TGA)", state=dict(form="tape")),
    "nanocellulose": zen(17592531, paper="10.1016/j.susmat.2023.e00784", state=dict(form="film")),
    "dsc_pbt_sspc": zen(18609652, r"txt$", r"docx$"),
    "dsc_ptt_sspc": zen(18492718, r"PTT.*txt$"),
    "dsc_azo": zen(20702769, r"C-min"),
    "pet_powder": zen(24933767, state=dict(form="powder", phase="semicrystalline", phase_start="semicrystalline")),
    "pc_fibres": zen(23808798, r"^0[56]_", state=dict(form="electrospun fibre mat")),
    "piezo_pla": zen(7867096, r"DSC|FTIR non|WAXS"),
    "xrd_plapbsu": zen(15863685, paper="10.1007/s10924-023-02981-0"),
    "ftir_plapbsu": zen(15863712, paper="10.1007/s10924-023-02981-0"),
    "xrd_plalignin": zen(15863757, paper="10.3390/molecules27238143"),
    "ftir_plalignin": zen(15863755, paper="10.3390/molecules27238143"),
    "ftir_biochar": zen(15968181, paper="10.3390/polym17030263"),
    "pla_ldh": fig(24427819, r"^(dsc|ftir|xrd).*xlsx$", r"^tga.*Air\.txt$"),
    "tpu_lignin": zen(3631551),
    "pe_rotomould": zen(18945789, r"^(FTIR|OIT|TGA)\.zip", r"readme", paper="10.1016/j.susmat.2025.e01652"),
    "peo_pvdfhfp": zen(17235964, paper="10.1021/acsapm.5c02544", state=dict(solvent="none (solvent-free processing)")),
    "blop": fig(32085169, lic="CC-BY-NC-4.0", paper="10.1021/acs.est.5c18940"),
    "weddell": fig(17065306, lic="CC-BY-NC-4.0", paper="10.1021/acs.est.1c05207"),
    "ps_lids": fig(29953371, paper="10.1371/journal.pone.0330354", state=dict(form="disc punched from a coffee cup lid", prep="outdoor weathering")),
    "aged_env_ftir": zen(7920327, paper="10.1016/j.scitotenv.2023.164807"),
    "pet_interlab": zen(17791782, r" 0[12]_"),
    "phbv_rhodo": zen(17195859, paper="10.1186/s44314-025-00019-4"),
    "raman_aged": fig(32140794, lic="CC-BY-NC-4.0", paper="10.1021/acs.est.6c02536"),
    "raman_aspex": fig(7302128, lic="CC-BY-NC-4.0", paper="10.1021/acs.est.8b03438"),
    "raman_duv": zen(15545759, r"^(F2|F3|S1|S2|S3)"),
    "raman_peg": zen(18298725, state=dict(form="dried droplet on stainless steel", prep="drop dried")),
    "xrd_pvdf_nax": zen(24968362, r"^PVDF"),
    "xrd_epoxy_y2o3": zen(24968362, r"^DATA", state=dict(phase="cured network")),
    "waxs_plape": zen(20466241, r"^WAXS", state=dict(form="film")),
    # --- Lugh library: numeric copy of the Open Specy library, one source per original contributor. Each record carries its own
    # licence there. RRUFF is left out (no licence on RRUFF's own site), ROD is left out (taken from ROD itself), USDA soil spectra
    # are left out (4,304 records with the single label "soil").
    "lugh": zen(24925480, lic="CC-BY-NC-4.0", last=True, note="container; its records are listed under the os_ sources"),
    **{f"os_{k}": dict(kind="part", part_of="lugh", contributor=c, licence_id=l, licence_note=n, status="cleared", url="https://zenodo.org/records/24925480")
       for k, c, l, n in [
           ("cowger", "Cowger and Primpke", "CC-BY-NC-4.0", "CC BY-NC 4.0 (Open Specy)"),
           ("moore", "Moore Institute", "CC-BY-NC-4.0", "CC BY-NC 4.0"),
           ("adamopoulou", "Adamopoulou", "CC-BY-NC-4.0", "CC BY-NC 4.0"),
           ("kozloski", "Kozloski", "CC-BY-NC-4.0", "CC BY-NC 4.0"),
           ("davidson", "Davidson et al.", "CC0-1.0", "CC0 1.0 (Dryad)"),
           ("flopp", "FLOPP", "NC-authors-terms", "not for commercial purposes (authors' terms)"),
           ("slopp", "SLoPP", "NC-authors-terms", "not for commercial purposes (authors' terms)"),
           ("nist_textiles", "NIST", "US-public-domain", "US government work, public domain (assumed)"),
           ("chsos", "CHSOS pigments", "NC-authors-terms", "non-commercial (Pigments Checker terms)"),
           ("gorzsas", "András Gorzsás", "CC-BY-NC-4.0", "CC BY-NC 4.0 (measured by the depositor)")]},
    # --- EDS / XRF
    "eds_mea": zen(20069932, r"xlsx$"),
}
SOURCES["os_cowger"].update(status="held", reason="Same specimens as ftir_platereader (the depositors' own full-resolution file). Every one of the 4,606 "
                            "spectra has a near-identical partner there (median correlation 0.996 after smoothing), so counting both would double the record count.")


def _held(url, reason, licence="none found"):
    return dict(kind="held", licence_id=licence, url=url, status="held", reason=reason)


# Looked at and not used. Nothing from these is in the corpus.
SOURCES.update({
    "uhcs": _held("https://zenodo.org/records/23050464", "Steel micrographs. Micrographs are no longer a category of this corpus.", "CC-BY-3.0-US"),
    "sem_mina": _held("https://zenodo.org/records/24760961", "Electron micrographs of plastic particles. Micrographs are no longer a category of this corpus.", "CC-BY-4.0"),
    "flopp_original": _held("https://doi.org/10.1021/acs.analchem.1c02549", "The authors' own files (Figshare 17070059). Same spectra as os_flopp, so using both would double the count.", "CC-BY-NC-4.0"),
    "plasticulture": _held("https://zenodo.org/records/14417456", "FTIR of weathered farm films under codes (MS, ML, GL) that the deposit does not explain, so the polymer is unknown.", "CC-BY-4.0"),
    "ftpo_ftir": _held("https://zenodo.org/records/11393021", "FTIR and TGA of extruded samples known only by number (also 11386606 and 11386403).", "CC-BY-4.0"),
    "pla_filament_865": _held("https://stacks.curate.curtin.edu.au/datasets/RKZX-PK42/", "865 DSC curves of PLA filament. The files sit on a Curtin University host this machine may not reach.", "CC-BY-4.0"),
    "pet_microwave": _held("https://figshare.com/articles/dataset/_/28046291", "FTIR and DSC of microwave-made PET. The files sit on a DTU storage host this machine may not reach.", "CC-BY-4.0"),
    "tpu_selfheal": _held("https://figshare.com/articles/dataset/_/13603775", "Self-healing TPU. The files sit on a 4TU storage host this machine may not reach.", "CC-BY-4.0"),
    "figshare_no_licence": _held("https://figshare.com", "Articles 27060847, 26165311 and 11328530 (epoxies, DSC and TGA) carry no licence."),
    "rruff": _held("https://www.rruff.net", "No licence anywhere on the site, only a request to cite Lafuente et al. 2015. The Lugh/Open Specy copy (19,746 spectra) calls it "
                   "CC BY-NC, but that is Open Specy's reading, not RRUFF's own statement, so the copy was left out too. Permission request drafted."),
    "infra_art": _held("https://infraart.inoe.ro", "Data are CC BY-NC 4.0, but the access policy forbids redistribution without the coordinator's agreement and files come by request form only. Permission request drafted.", "CC-BY-NC-4.0 plus access policy"),
    "open_specy_osf": _held("https://osf.io/x7dpz", "The licence field says only \"Other\", and the library mixes in commercial collections. Used instead: the parts whose own licence is stated, through the Lugh library."),
    "ecostress": _held("https://speclib.jpl.nasa.gov", "Page footer reserves all rights to Caltech.", "all rights reserved"),
    "pppdb": _held("https://pppdb.uchicago.edu", "No licence on the site. It also holds interaction parameters, not spectra."),
    "irug": _held("https://www.irug.org", "Downloads need 10 accepted spectra of your own. The 2026 terms allow personal, non-commercial use and a single copy, and rule out use on any other website."),
    "sdbs": _held("https://sdbs.db.aist.go.jp", "Terms cap downloads per day and forbid bulk collection. View only.", "site terms"),
    "nist_webbook": _held("https://webbook.nist.gov", "Standard Reference Data, copyright claimed by the US Secretary of Commerce; not to be scraped. View only.", "NIST SRD terms"),
    "athas": _held("https://materialsdata.nist.gov", "No licence found for the ATHAS heat-capacity tables."),
    "polyid": _held("https://github.com/NREL/polyid", "The code is open, but the 1,791-polymer property table is in the paper's supporting information, which carries no reuse licence."),
    "kimw_identify": _held("https://analyzing-testing.netzsch.com/en/products/software/identify", "Commercial NETZSCH/KIMW library. Benchmark only, if the department has a licence.", "commercial"),
    "figshare_25661520": _held("https://doi.org/10.6084/m9.figshare.25661520", "The API returns no licence."),
    "figshare_29664659": _held("https://doi.org/10.6084/m9.figshare.29664659", "The API returns no licence."),
    "figshare_28816238": _held("https://doi.org/10.6084/m9.figshare.28816238", "The API returns no licence."),
    "mendeley_kpygrf9fg6": _held("https://data.mendeley.com/datasets/kpygrf9fg6", "Under embargo.", "embargoed"),
    "zenodo_13822606": _held("https://zenodo.org/records/13822606", "Restricted access (also 13822577).", "restricted"),
    "huan_2016": _held("https://doi.org/10.5061/dryad.5ht3n", "CC0. Holds crystal structures of PE, isotactic PP and PET. datadryad.org answers 403 to this machine, so it has to be downloaded by hand.", "CC0-1.0"),
})
del SOURCES["huan_2016"]  # Dryad refuses this machine, but the same deposit is on Zenodo
NISTQ = r"Data/works created by NIST employees that are not covered.*?within the United States\."
_ZF = "https://zenodo.org/api/records/{}/files/{}/content"
SOURCES.update({
    # --- crystal structures for the simulated diffraction library
    "cod_snapshot": dict(kind="hf", repo="LMucko/crystallography-open-database", ids=sorted(XRD_PHASES), licence_id="CC0-1.0", status="cleared",
                         url="https://huggingface.co/datasets/LMucko/crystallography-open-database",
                         note="crystal structures behind corpus/tables/xrd_library_SIMULATED.parquet; COD itself is CC0, and www.crystallography.net drops connections from this machine"),
    "jarvis": dict(kind="web", licence_id="CC-BY-4.0", url="https://doi.org/10.6084/m9.figshare.6815699.v11", licence_url="https://api.datacite.org/dois/10.6084/m9.figshare.6815699.v11",
                   quote_rx=r'"rightsList":\s*\[[^\]]*\]', licence_from="DataCite record of the DOI (the figshare API leaves it blank)",
                   files={"jdft_3d-9-24-2025.json.zip": "https://ndownloader.figshare.com/files/64391379"}, status="cleared",
                   note="computed crystal structures behind corpus/tables/xrd_library_SIMULATED.parquet"),
    "huan_2016": zen(5013550, lic="CC0-1.0", note="computed crystal structures of 34 common polymers behind corpus/tables/xrd_library_SIMULATED.parquet"),
    # --- thermal analysis
    "macfp_pmma": zen(8005836, state=dict(form="cast sheet, ground or cut", prep="cast black PMMA (ACRYLITE 9H01 GT)")),
    "tga_ldpe_pvoh": zen(25196937, r"csv$"),
    "tga_pu_lignin": zen(13992342, state=dict(form="foam")),
    "tga_pu_bio": zen(15847147, state=dict(form="foam")),
    "cellulose_ma": zen(15347991, r"^(DSC|TGA|FTIR)", state=dict(form="textile")),
    "pvc_waste": zen(21245297),
    # --- infrared, Raman and diffraction
    "microwpc_ftir": zen(14591484, r"^ATR"),
    "mnhn": dict(kind="web", licence_id="CC-BY-NC-SA-4.0", url="https://zenodo.org/records/10658337", licence_url="https://api.datacite.org/dois/10.5281/zenodo.10658337",
                 quote_rx=r'"rightsList":\s*\[[^\]]*\]', licence_from="DataCite record of the DOI", status="cleared",
                 files={k: _ZF.format(10658337, k.replace(" ", "%20")) for k in ("MNHN_FTIR-ATR-Spectra - Sample informations.xlsx", "MNHN_FTIR-ATR-Spectra dataset.zip")}),
    "feldspar_vtir": zen(15305345),
    "raman_minerals_mix": zen(10578499, r"^Raman"),
    "xrd_minerals3": zen(20032690),
    "ftir_prezero": zen(5607039),
    "tahoe_litter": zen(7869458, r"xlsx$", lic="CC0-1.0", state=dict(form="litter item", prep="weathered outdoors")),
    "pasuruan": zen(24407607, r"zip$", state=dict(form="beach litter particle", prep="weathered on a beach")),
    "nb_minerals": zen(7801896, r"(txt|csv)$"),
    "opxrd": zen(15298026, last=True),
    # --- energy-dispersive X-ray spectra, excited by electrons
    "eds_nist": dict(kind="web", licence_id="US-public-domain", url="https://data.nist.gov/od/id/mds2-3244", licence_url="https://www.nist.gov/open/license", licence_ext=".html", quote_rx=NISTQ,
                     licence_from="licence page named in the record", status="cleared",
                     files={k: "https://data.nist.gov/od/ds/mds2-3244/" + k.replace(" ", "%20") for k in ("Accuracy_5keV_Table-1.csv", "Low Beam Energy Analysis.zip")}),
    "eds_jewel": zen(24108296), "eds_mo": zen(20561390), "eds_bam_tio2": zen(4986420, r"msa$"),
    # --- X-ray fluorescence
    "xrf_infraart": zen(21995097, lic="CC-BY-NC-4.0", private=True),
    "xrf_accu": zen(7839842), "xrf_ink": zen(7839804),
    # --- X-ray photoelectron spectra
    "xps_polymers": zen(7074887), "xps_tio2": zen(20022469), "xps_agpd": zen(4482000), "xps_pdo": zen(4482140), "xps_pd_ox": zen(4482118),
    "xps_metals_o2": zen(4017452), "xps_metals_he": zen(4020613), "xps_uracil": zen(4954851), "xps_asolectin": zen(5112902),
    "xps_sns": zen(17791762), "xps_mos2_pld": zen(10389596, r"vms$"), "xps_mos2": zen(7709466, r"vms$"), "xps_bam_tio2": zen(4986068, r"vms$"),
    "xps_pda": zen(14671732, r"vms$"),
    # --- X-ray absorption
    "xas_lisa": zen(10778098, lic="GPL-3.0-or-later"), "xas_cd": zen(4643558, r"txt$"), "xas_as": zen(17432345), "xas_foils": zen(15127434),
    "xas_p": zen(7837362), "xas_cgxas": dict(zen(17356346), status="held", reason="Says CC BY 4.0, but the record describes its spectra as mainly collected from published datasets and articles, so the depositor may not hold the right to relicense them. Not used."), "xas_c1s": zen(14834149),
})
SOURCES["dsc_papado2"].update(status="held", reason="The deposit lists the file, but the download answers 404.")
SOURCES["dsc_perec"].update(note="raw curves only as Origin .opj projects, not read")
SOURCES["eds_mea"].update(note="composition tables, no spectra")
# Certificates read for data/srm_anchors.csv. Works of the US government.
SOURCES["nist_srm"] = dict(kind="held", licence_id="US-public-domain", url="https://tsapps.nist.gov/srmext/certificates/", status="anchors",
                           reason="Certificates read by hand into data/srm_anchors.csv. Reference values, not training data.")

# What the older sources say about the state of all their specimens. "rules" set a field when a pattern fits the sample name.
for _sid, _paper, _state in [
    ("ftir_metalloid", "10.1016/j.envpol.2025.126364", {}),
    ("raman_raspi", "10.1038/s41597-026-07103-8", {}), ("raman_agh", "10.1016/j.saa.2025.126973", {}),
    ("raman_mpsl", None, dict(temp=20.0)),
    ("refl_soil_mp", "10.1109/IEEEDATA.2026.3752028", {}),
    ("dsc_pa6pa66", "10.3390/polym11010122", dict(prep="melt mixed")),
    ("dsc_p3ht", "10.1016/j.polymer.2025.129199", {}), ("dsc_pet_enz", "10.3390/polym13223885", {}),
    ("dsc_cups", None, dict(form="drinking cup")), ("dsc_sodis_pp", None, dict(form="water container")),
    ("dsc_ftpo_rex", None, dict(prep="reactive extrusion")), ("dsc_ftpo_kneader", None, dict(prep="melt kneaded")),
    ("dsc_plapha", "10.3390/polym17182454", dict(form="filament")), ("dsc_plaphsq", "10.1007/s10853-024-10328-w", {}),
    ("dsc_pefpbf", "10.3390/ma18174040", {}), ("dsc_petpc", "10.3390/polym18010054", {}),
    ("dsc_epoxy_wind", "10.1088/1757-899X/1293/1/012015", dict(phase_start="uncured resin mixture")),
    ("dsc_epoxy_film", None, dict(form="film", phase_start="B-stage (partly cured) network")),
    ("dsc_ebeam", None, dict(prep="electron beam irradiated, dose in the sample name")),
    ("dsc_agriplast", None, dict(form="film")), ("dsc_mulch_uv", None, dict(form="film", prep="weathered or buried in soil, see sample name")),
    ("dsc_plapbsu", "10.1007/s10924-023-02981-0", {}), ("dsc_papado1", "10.3390/polym17030263", {}), ("dsc_papado3", "10.3390/polym16213080", {}),
    ("dsc_blacktea", "10.1016/j.indcrop.2024.120181", {}), ("dsc_biolldpe", "10.1021/acsomega.5c00636", dict(prep="oven aged at the temperature and time in the sample name")),
    ("dsc_pine", "10.1007/s10570-025-06798-z", dict(form="injection-moulded part", rules=[(r"AM", "phase", "amorphous"), (r"CR", "phase", "semicrystalline"),
                                                    (r"AM", "prep", "injection moulded into a 50 C mould"), (r"CR", "prep", "annealed at 100 C for 3 h")])),
    ("dsc_pllatap", None, dict(prep="reactive melt processing; peroxide and coagent premixed in acetone")),
    ("ftir_pllatap", None, dict(prep="reactive melt processing; peroxide and coagent premixed in acetone")),
    ("dsc_plaphbv", None, dict(form="film")), ("dsc_vitrimer", "10.3389/frsfm.2023.1208777", {}),
    ("dsc_plamwcnt", "10.1038/s41598-024-58755-8", dict(prep="held in phosphate-buffered saline at 37 C for the time in the sample name")),
    ("dsc_ldpefill", None, dict(form="injection-moulded part", prep="twin-screw extruded, injection moulded")),
    ("dsc_ppcf", "10.3144/expresspolymlett.2026.35", {}), ("dsc_pcl_np", "10.1016/j.molliq.2025.128410", dict(form="nanoparticles")),
    ("dsc_microwpc", "10.1016/j.polymdegradstab.2024.110967", {}), ("dsc_ni_super", "10.3390/met11111707", {}),
    ("os_flopp", "10.1021/acs.analchem.1c02549", dict(form="particle"))]:
    SOURCES[_sid].update(state=_state, **({"paper": _paper} if _paper else {}))

# Open-access papers on PubMed Central with raw curves in their supplementary files; the tables are explained in papers.py.
PMC_LICENCE = {"CC BY": "CC-BY-4.0", "CC BY-NC": "CC-BY-NC-4.0", "CC0": "CC0-1.0"}
with open(Path(__file__).resolve().parents[1] / "data/papers/papers.csv") as _f:
    for _r in csv.DictReader(_f):
        SOURCES["pmc_" + _r["paper"][3:].split(".")[0]] = dict(
            kind="pmc", paper_id=_r["paper"], files=_r["files"].split("|"), licence_id=PMC_LICENCE[_r["licence"]], paper=_r["doi"],
            url=f"https://pmc.ncbi.nlm.nih.gov/articles/{_r['paper'].split('.')[0]}/", status="cleared", state={})
SOURCES["miller_2022"] = dict(
    kind="web", status="cleared", licence_id="CC-BY-4.0", url="https://osf.io/7cqv4", paper="10.1038/s41597-022-01883-5",
    files={n: "https://osf.io/7cqv4" for n in ("Data1_raw_csv.zip", "Data2_processed.csv")},  # OSF refuses scripts: download both in a browser into data/raw/miller_2022/
    licence_url="https://api.datacite.org/dois/10.17605/osf.io/7cqv4", quote_rx=r'"rights": ?"Creative Commons[^"]*"', licence_from="DataCite record of the DOI", state=dict(mineral=False))
