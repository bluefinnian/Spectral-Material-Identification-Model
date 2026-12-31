import numpy as np, pandas as pd

from ident import minerals
from ident.names import Names


def _raman(centres, heights, shift=0., noise=0.):
    x = np.arange(80, 1900, 1.)
    return x, sum(h * 100 * np.exp(-((x - c - shift) / 6) ** 2) for c, h in zip(centres, heights)) + 5 + noise * np.random.default_rng(0).normal(size=len(x))


def test_a_small_shift_and_other_band_heights_do_not_hide_a_mineral():
    S, M = minerals.curves([(*_raman((150, 465, 700), (1, 5, 1)), ""), (*_raman((180, 520, 1086), (1, 5, 1)), "")], "raman")
    q, m = minerals.curves([(*_raman((150, 465, 700), (3, 2, 1), shift=7, noise=.2), "")], "raman")
    c = minerals.likeness(q, m, S, M, "raman")[0]
    assert c[0] > .6 and c[0] > c[1] + .4


def test_a_spectrum_that_covers_too_little_is_left_to_the_other_comparison():
    x = np.arange(100, 300, 1.)
    assert minerals.curve(x, np.exp(-((x - 200) / 5) ** 2), "raman") is None
    S, M = minerals.curves([(x, np.exp(-((x - 200) / 5) ** 2), "")], "raman")
    assert not M.any() and minerals.likeness(*minerals.curves([(*_raman((465,), (1,)), "")], "raman"), S, M, "raman")[0, 0] < -.9


def test_one_substance_has_one_name_in_the_shortlist_and_keeps_its_own_for_the_brake():
    assert minerals.one_name("Lead white") == "hydrocerussite" and minerals.one_name("quartz") == "quartz"
    x, y = _raman((465,), (1,))
    X = np.stack([np.interp(np.linspace(200, 3100, 400), x, y, right=0)] * 2).astype("f4")
    t = pd.DataFrame(dict(name=["red lead", "minium"], formula=["", "Pb3 O4"], laboratory=["a", "b"], crystal=True))
    n = Names(t, X, np.ones(X.shape, bool), np.linspace(200, 3100, 400), "raman", minerals.curves([(x, y, "")] * 2, "raman"))
    found = n.find(X[0], np.ones(400, bool), curve=minerals.curve(x, y, "raman"))
    assert [f["name"] for f in found] == ["minium"] and found[0]["formula"] == "Pb3 O4" and n.t.name.tolist() == ["red lead", "minium"]
    assert n.find(X[0], np.ones(400, bool), given=["Cu"], curve=minerals.curve(x, y, "raman")) == []


def test_infrared_and_raman_make_one_list():
    from ident.names import together
    f = lambda *a: [dict(name=n, formula=q, likeness=v, laboratory="a") for n, q, v in a]
    t = together(dict(infrared=f(("calcite", "", .6), ("gypsum", "Ca S O4", .7)), raman=f(("calcite", "Ca C O3", .8), ("barite", "Ba S O4", .9))))
    assert [c["name"] for c in t] == ["calcite", "barite", "gypsum"] and t[0]["seen_by"] == ["infrared", "raman"] and t[0]["formula"] == "Ca C O3"
