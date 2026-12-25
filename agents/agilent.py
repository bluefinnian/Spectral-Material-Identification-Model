"""Read Agilent MassHunter .D runs (GC/MS): MSScan.bin is the scan index, MSPeak.bin the centroided spectra.

The record layout is the one Agilent ships inside every run as MSScan.xsd.
"""
import numpy as np

SCAN = np.dtype([("scan_id", "<i4"), ("method_id", "<i4"), ("segment", "<i4"), ("time_min", "<f8"), ("ms_level", "<i4"), ("scan_type", "<i4"),
                 ("tic", "<f8"), ("base_mz", "<f8"), ("base_value", "<f8"), ("cycle", "<i4"), ("status", "<i4"), ("ion_mode", "<i4"), ("polarity", "<i4"),
                 ("fragmentor", "<f8"), ("collision_energy", "<f8"), ("mz_of_interest", "<f8"), ("sampling", "<f8"), ("mz_min", "<f8"), ("mz_max", "<f8"),
                 ("threshold", "<f8"), ("fragmentor_dynamic", "<i4"), ("ce_dynamic", "<i4"), ("format_id", "<i4"), ("offset", "<i8"), ("byte_count", "<i4"),
                 ("points", "<i4"), ("y_min", "<f8"), ("y_max", "<f8"), ("x_min", "<f8"), ("x_max", "<f8")])


def read_run(scan_file, peak_file):
    """(scan table, function that returns the (m/z, intensity) of one scan)"""
    b = open(scan_file, "rb").read()
    start = int(np.frombuffer(b, "<i4", 1, 88)[0])
    scans = np.frombuffer(b, SCAN, (len(b) - start) // SCAN.itemsize, start)
    data = open(peak_file, "rb").read()

    def spectrum(s):
        n = int(s["points"])
        if not n:
            return np.empty(0), np.empty(0)
        width = int(s["byte_count"]) // n  # x and y, both float32 or both float64, or float64 with float32
        x, y = {8: ("<f4", "<f4"), 12: ("<f8", "<f4"), 16: ("<f8", "<f8")}[width]
        o = int(s["offset"])
        return np.frombuffer(data, x, n, o).astype(float), np.frombuffer(data, y, n, o + n * int(x[2])).astype(float)
    return scans, spectrum
