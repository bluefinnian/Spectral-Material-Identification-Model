import struct

import numpy as np

from agents.soft_downloads import CYCLES, FIGURES, HOW, IS, LAB, SETS, metafile


def test_described():
    assert set(LAB) == set(SETS)
    assert set(CYCLES) == set(IS) and all(set(c) <= set(HOW) for c in CYCLES.values())
    assert all(state in ("fresh", "spoilt") for _, state, *_ in FIGURES.values())


def test_metafile_joins_a_curve_drawn_in_pieces():
    def rec(t, d):
        return struct.pack("<II", t, 8 + len(d)) + d

    def line(p):
        return rec(87, bytes(16) + struct.pack("<I", len(p)) + b"".join(struct.pack("<hh", *q) for q in p))
    pts = [(i, i * 2) for i in range(150)]
    b = rec(38, struct.pack("<IIiiI", 1, 0, 1, 0, 0xFF)) + rec(37, struct.pack("<I", 1)) + line(pts[:100]) + line(pts[99:])
    b += rec(27, struct.pack("<ii", 5, 5)) + rec(54, struct.pack("<ii", 5, 9))
    (c,), ticks, _ = metafile(b)
    assert c[0] == 0xFF and np.array_equal(c[1], pts) and ticks == [(5, 5, 5, 9)]
