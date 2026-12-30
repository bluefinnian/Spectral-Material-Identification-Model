"""Reads curves from TRIOS files (.tri, TA Instruments).

The format is not published. Worked out from the PVC runs of Zenodo 14587622, which come both as .tri and as a table: a list of names and values,
a picture, then per procedure step one block per signal: a 4-byte count followed by that many 4-byte floats. Time (s) and temperature (deg C) come first.
"""
import re
import struct
import numpy as np


def strings(b):
    """Names and values at the start of the file, each with its length in front."""
    end = b.find(b"\x89PNG")
    head = b[:end if end > 0 else 4000]
    keys = [b"instrumenttype", b"instrumentserialnumber", b"instrumentname", b"companyname", b"rundate", b"culture", b"operator", b"project", b"samplename", b"comments", b"instrumentmode", b"testtype", b"pantype",
            b"samplepannumber", b"procedurename", b"proceduresegments", b"proceduresignals", b"samplesize"]
    out = {}
    for k in keys:
        i = head.find(bytes([len(k)]) + k)
        if i < 0:
            continue
        i += 1 + len(k)
        n = shift = 0
        while True:  # length in groups of 7 bits
            c = head[i]
            i += 1
            n |= (c & 127) << shift
            shift += 7
            if c < 128:
                break
        out[k.decode()] = head[i:i + n].decode("utf-8", "replace")
    return out


def blocks(b, least=100):
    """(position, floats) of every signal block, in file order.

    A block is: 01 10 21 01, the size of a list of point marks (4 when there are none), the marks, 01 00 or 01 01, the count, the floats.
    """
    out = []
    for m in re.finditer(rb"\x01\x10\x21\x01", b):
        i = m.end()
        if i + 4 > len(b):
            continue
        skip = struct.unpack_from("<i", b, i)[0]
        i += 4 + skip
        if skip < 4 or i + 6 > len(b) or b[i] != 1:
            continue
        n = struct.unpack_from("<i", b, i + 2)[0]
        if least <= n and i + 6 + 4 * n <= len(b):
            out.append((i + 2, np.frombuffer(b, "<f4", n, i + 6)))
    return out


def steps(b):
    """The procedure's steps as measured, each {signal: values}. Reading stops where the program's own calculated copies begin."""
    names = [x.strip() for x in strings(b)["proceduresignals"].split(";")]
    bl = blocks(b)
    k, out, last, i = len(names), [], -1.0, 0
    while i + k <= len(bl):
        g = [a for _, a in bl[i:i + k]]
        t = g[0]
        if len({len(a) for a in g}) != 1 or (np.diff(t) < 0).any() or t[0] < last - 1 or t[-1] - t[0] < 1:
            i += 1  # not the start of a step: look on
            continue
        out.append(dict(zip(names, g)))
        last = float(t[-1])
        i += k
    return out
