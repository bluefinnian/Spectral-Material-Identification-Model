"""The reader for TRIOS files, on a small file built here."""
import struct
import numpy as np

from agents.tri import steps


def text(name, value):
    return bytes([len(name)]) + name.encode() + bytes([len(value)]) + value.encode()


def block(v, marks=0):
    m = struct.pack("<i", marks) + b"\0" * (4 * marks)
    return b"\x01\x10\x21\x01" + struct.pack("<i", len(m)) + m + b"\x01\x00" + struct.pack("<i", len(v)) + np.asarray(v, "<f4").tobytes()


def test_each_step_gives_its_own_signals():
    t = np.arange(150.0)
    heat, cool = [t, 20 + t, 0 * t - 1], [200 + t, 170 - t, 0 * t + 1]
    b = text("samplename", "ABS") + text("proceduresignals", "Time;Temperature;Heat Flow") + b"\x89PNG" + b"".join(block(v) for v in heat) + b"xx" + b"".join(block(v, 2) for v in cool)
    a, c = steps(b)
    assert np.allclose(a["Temperature"], heat[1]) and np.allclose(c["Temperature"], cool[1])
    assert np.allclose(c["Heat Flow"], 1)
