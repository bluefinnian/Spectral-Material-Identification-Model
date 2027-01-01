import numpy as np

from agents.plastics_optir import OBJECTS, PER_RUN, chosen, name


def test_object_names():
    assert name("20260616-02 bouteille jus de pomme2 532 nm") == "bouteille jus de pomme"
    assert name("20260622-04 carte gam V 785 nm IR+RAMAN et IR") == "carte gam V"
    assert name("20260701-02 plaque 96 puits 532 nm IR+RAMAN") in OBJECTS


def test_points_are_spread_and_strays_counted():
    x = np.linspace(0, 6, 200)
    y = np.array([np.sin(x)] * 30 + [-np.sin(x)] * 2)
    keep, odd = chosen(y)
    assert len(keep) == PER_RUN and keep[0] == 0 and keep[-1] == 29 and odd == 2
