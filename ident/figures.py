"""Figures for the card, drawn from results/: python -m ident.figures. Every title says how many records it rests on, and SIMULATED or SYNTHETIC where that applies."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd
from matplotlib.colors import ListedColormap

from agents.harvest import ROOT

INK, SOFT, GRID, BLUE, ORANGE = "#191919", "#666666", "#e7e7e7", "#257de0", "#f47230"
RAMP = ["#dcebfd", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0f4a96", "#0e3d7e"]
NAMES = dict(infrared="Infrared", raman="Raman", reflectance="Reflectance", dsc="DSC", tga="TGA")
OUT = ROOT / "reports/figures"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#c2c2c2", "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
                     "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 10, "axes.titlelocation": "left", "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": .8, "axes.axisbelow": True, "figure.dpi": 150})


def load(seed=0):
    return {c: json.loads(p.read_text()) for c in NAMES if (p := ROOT / f"results/{c}_seed{seed}.json").exists()}


def _axes(n):
    f, a = plt.subplots(1, n, figsize=(2.55 * n, 3.1), sharey=True)
    return f, np.atleast_1d(a)


def reliability(R):
    f, A = _axes(len(R))
    for a, (c, r) in zip(A, R.items()):
        a.plot([0, 1], [0, 1], color="#c2c2c2", lw=1.2)
        q = r["held_out"]["model"]
        b = np.array([[*v] for v in q["reliability"]])
        solid = b[:, 2] >= 10
        a.plot(b[solid, 0], b[solid, 1], color=BLUE, lw=2)
        a.scatter(b[solid, 0], b[solid, 1], s=40, color=BLUE, zorder=3, edgecolor="white", linewidth=1.2)
        a.scatter(b[~solid, 0], b[~solid, 1], s=34, facecolor="white", edgecolor=BLUE, zorder=3)
        a.set(xlim=(0, 1.03), ylim=(0, 1.03), title=f"{NAMES[c]}\n{q['records']:,} records, {q['sources']} sources", xlabel="stated probability")
        a.text(.96, .04, f"ECE {q['ece']:.2f}", transform=a.transAxes, color=SOFT, ha="right")
    A[0].set_ylabel("share that was right")
    f.text(.01, .01, "Blue: trained model on sources it never saw. Open circles: bins with fewer than 10 records. Grey: perfect calibration. "
           "TGA: one source left out in turn.", color=SOFT, fontsize=7.5)
    f.tight_layout(rect=(0, .04, 1, 1)); f.savefig(OUT / "reliability.png"); plt.close(f)


def tradeoff(R):
    R = {c: r for c, r in R.items() if "curve" in r["held_out"]["model"]}
    f, A = _axes(len(R))
    for a, (c, r) in zip(A, R.items()):
        for m, col, lab in (("search", ORANGE, "library search"), ("model", BLUE, "trained model")):
            q = r["held_out"][m]
            t = pd.DataFrame(q["curve"]).dropna(subset=["right"]).sort_values("answered")
            a.plot(t.answered, t.right, color=col, lw=2, marker="o", markersize=4, label=lab)
            op = q["abstain"]
            a.scatter([op["answered"]], [op["right_when_answered"]], s=60, color=col, edgecolor="white", linewidth=1.5, zorder=4)
        q = r["held_out"]["model"]
        if not a.lines or all(v["answered"] == 0 for m in ("search", "model") for v in r["held_out"][m]["curve"]):
            a.text(.5, .5, "never answered\nat any level tried", transform=a.transAxes, ha="center", va="center", color=SOFT)
        a.set(xlim=(0, 1.03), ylim=(0, 1.03), title=f"{NAMES[c]}\n{q['records']:,} records, {q['sources']} sources", xlabel="share answered")
    A[0].set_ylabel("right when answered"); A[0].legend(frameon=False, loc="lower left", fontsize=8)
    f.text(.01, .01, "Large dot: the operating point, set on development sources only (rule tightened after a first look). Lines: other error levels, for information.", color=SOFT, fontsize=7.5)
    f.tight_layout(rect=(0, .04, 1, 1)); f.savefig(OUT / "abstain_tradeoff.png"); plt.close(f)


def matrix(ax, W, title, levels, xlabel, ylabel):
    """Cells hold the limit of detection in per cent; blank-grey: not found reliably at 50 %; no cell: not tested."""
    cmap = ListedColormap(RAMP[:len(levels)] + ["#efefef"])
    Z = np.full(W.shape, np.nan)
    for i in range(W.shape[0]):
        for j in range(W.shape[1]):
            v = W.iat[i, j]
            if v == "":
                continue
            Z[i, j] = len(levels) if v is None or v != v else levels.index(v)
            ax.text(j, i, "> 50" if Z[i, j] == len(levels) else f"{100 * v:g}", ha="center", va="center", fontsize=8.5, color=SOFT if Z[i, j] == len(levels) else "white" if Z[i, j] >= 4 else INK)
    ax.imshow(Z, cmap=cmap, vmin=-.5, vmax=len(levels) + .5, aspect="auto")
    ax.set_xticks(np.arange(W.shape[1]) - .5, minor=True); ax.set_yticks(np.arange(W.shape[0]) - .5, minor=True)
    ax.grid(False); ax.grid(which="minor", color="white", lw=2); ax.tick_params(which="both", length=0)
    ax.set_xticks(range(W.shape[1]), W.columns); ax.set_yticks(range(W.shape[0]), W.index)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set(title=title, xlabel=xlabel, ylabel=ylabel)


def lod_ir(d, methods):
    """Worse of the two sample sources, so that a pair does not look better than its harder instrument."""
    out = {}
    for m in methods:
        g = d[d.method == m]
        order = [p for p in ("PE", "PP", "PS", "PET", "PVC", "PA", "PLA", "PMMA", "PC", "PU", "calcite", "talc", "quartz") if p in set(g.major) | set(g.minor)]
        W = pd.DataFrame("", index=[p for p in order if p in set(g.major)], columns=[p for p in order if p in set(g.minor)], dtype=object)
        for (a, b), q in g.groupby(["major", "minor"]):
            W.at[a, b] = np.nan if q.limit_of_detection.isna().any() else q.limit_of_detection.max()
        out[m] = W
    return out


ONE, SERIES = "least squares, identity unknown", "curve resolution (MCR-ALS), pair known"


def lod(seed=0):
    d = pd.read_csv(ROOT / f"results/ir_lod_SYNTHETIC_seed{seed}.csv")
    lev = [.02, .05, .1, .15, .2, .3, .4, .5]
    for kind, name, size in (("polymer pair", "lod_polymer_pairs_SYNTHETIC", (11, 4.4)), ("mineral filler", "lod_fillers_SYNTHETIC", (8, 2.8))):
        g = d[d.kind == kind]
        L = lod_ir(g, (ONE, SERIES))
        f, A = plt.subplots(1, 2, figsize=size)
        for a, m, t in zip(A, (ONE, SERIES), ("One spectrum, components not known (least squares)", "A series of mixtures, both components known (MCR-ALS)")):
            matrix(a, L[m], t, lev, "minor component", "major component")
        f.suptitle(f"Smallest share found in 95 % of SYNTHETIC infrared mixtures, % of signal ({g.series.iloc[0]} series per cell and instrument)", x=.01, ha="left", fontsize=10.5)
        f.tight_layout(); f.savefig(OUT / f"{name}.png"); plt.close(f)
    x = pd.read_csv(ROOT / f"results/xrd_lod_SIMULATED_seed{seed}.csv")
    lev = [.005, .01, .02, .05, .1, .2, .3, .4, .5]
    x["pair"] = x.minor + " in " + x.major
    W = x.pivot(index="pair", columns="method", values="limit_of_detection").astype(object)
    W = W[["full-pattern least squares", "curve resolution (MCR-ALS)", "matrix factorisation (NMF)"]]
    W.columns = ["full pattern fit", "MCR-ALS", "NMF"]
    f, a = plt.subplots(figsize=(6.6, 4.2))
    matrix(a, W, f"Smallest weight % found in 95 % of SIMULATED alloy patterns\n({x.series.iloc[0]} series per cell, no measured alloy pattern exists)", lev, "", "")
    f.tight_layout(); f.savefig(OUT / "lod_alloys_SIMULATED.png"); plt.close(f)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    R = load()
    reliability(R); tradeoff(R); lod()
