"""Reader for Shimadzu LabSolutions IR files (.ispd).

An .ispd file is a Berkeley DB hash database. Entry "<n> 100008 " holds a data set as little-endian doubles, "<n> 100003 " its y unit, "<n> 100036 " its
first and last x. The spectrum is the data set whose unit is Abs or %T; the others are the interferograms of the sample and the background.
Worked out from five IRTracer-100 files; there, the spectrum agrees with one recalculated from the two interferograms.
Do not publish .ispd files: unused parts of their pages can hold sample names of earlier users of the instrument.
"""
import re, struct

import numpy as np


def entries(b):
    """{key: value} of the hash database."""
    if struct.unpack_from("<I", b, 12)[0] != 0x061561:
        raise ValueError("not a Berkeley DB hash file")
    size = struct.unpack_from("<I", b, 20)[0]

    def page(n):
        return struct.unpack_from("<IIIIIHHBB", b, n * size)

    def overflow(n):
        out = b""
        while n:
            h = page(n)
            out, n = out + b[n * size + 26:n * size + 26 + h[6]], h[4]
        return out

    out = []
    for n in range(1, len(b) // size):
        h = page(n)
        if h[8] not in (2, 13):  # hash pages, unsorted and sorted
            continue
        end = size
        for i in struct.unpack_from(f"<{h[5]}H", b, n * size + 26):
            d, end = b[n * size + i:n * size + end], i
            if d[0] == 3:  # kept on pages of its own
                first, length = struct.unpack_from("<II", d, 4)
                out.append(overflow(first)[:length])
            else:
                out.append(d[1:])
    return dict(zip(out[::2], out[1::2]))


def spectrum(b):
    """(wavenumber, values, unit) of the spectrum in the file."""
    d = entries(b)
    for k, v in d.items():
        m = re.fullmatch(rb"(\d+) 100003 \0", k)
        unit = v[12:].split(b"\0")[0].decode("latin1") if m else ""
        if unit in ("Abs", "%T"):
            y = np.frombuffer(d[m[1] + b" 100008 \0"], "<f8")
            first, _, _, last = struct.unpack_from("<4d", d[m[1] + b" 100036 \0"], 16)
            return np.linspace(first, last, len(y)), y, unit
    raise ValueError("no spectrum in the file")
