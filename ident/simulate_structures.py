"""Batch task: simulate the line list of every structure in data/raw/cod. The 37 structures in use take seconds; the job exists for a larger set."""
from . import xrd


def run(cfg, seed, out):
    xrd.LINES = out / cfg.get("file", "xrd_lines_SIMULATED.json")
    print(len(xrd.build_lines()), "structures simulated into", xrd.LINES)
