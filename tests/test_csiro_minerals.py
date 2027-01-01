from agents.csiro_minerals import key, mineral


def test_names_from_titles():
    assert mineral("Kyanite-MT8362_a") == "kyanite"
    assert mineral("Scapolite_marialite-Scapolite67_a") == "marialite"
    assert mineral("Na-montmorillonite_MT8393_Swy-2_a") == "montmorillonite"
    assert mineral("Stronntianite_M0898_a") == "strontianite"


def test_titles_match_the_appendix():
    assert key("Hedenbergite_NR-139_b.0") == key("Hedenbergite_NR-139_b.dpt") == "hedenbergitenr139"
