#!/usr/bin/env python3
"""The product size of the runs of the two history matchings beside the measured curves, for the technical report (CAOS_ChancaDEM#196), so
that no number of that text is typed.

Reads (nothing else), for the seven-parameter study in data/examples/history-match/ and the size-law study in
data/examples/history-match-size-law/:
  products.json                         the passing of every run at the measured sieves the simulation resolves, with the measured value
                                        (``run.py history-match --products``)
  wave-0N.json, wave-04-<feed>.json     the throughput, the net power and the entry of the same runs, and the measurement of each feed

and, from data/derived/dem/jaw-lab.json, the product of the case and of its second case, which differ by the throw alone.

A run counts when it completed or drained: a choked run passed a part of its batch and its product is that of the part.

Writes (nothing when a study has no products.json: one line says which):
  tex/tables/numbers-run-products.tex   the macros \\hmp<Quantity> the text cites (letters only, as TeX requires)
  tex/tables/tab-hm-product.tex         per feed and study: the largest gap of each run to the measured curve, and the passing at two sieves
  figures/fig-hm-product.pdf            the curves of every run and the measured one, per feed

Run:  python manuscripts/comminution-studio/figures/make_run_products.py     (any working directory; numpy and matplotlib)
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "data-pipeline"))

import make_tables as mt  # noqa: E402
from pipeline.dem import hm_document as hd  # noqa: E402
from pipeline.dem import hm_products as pr  # noqa: E402

STUDIES = {"seven-parameter": ROOT / "data" / "examples" / "history-match", "size-law": ROOT / "data" / "examples" / "history-match-size-law"}
DEM = ROOT / "data" / "derived" / "dem" / "jaw-lab.json"
FEED_STEM = {"63/52": "Coarse", "31.5/26.5": "Mid", "16/13.2": "Fine"}
SIEVES = {6.7: "Six", 13.2: "Top"}          # near the measured P80, and the sieve all of the measured product passes
INK, GRID, BLUE, GREY = "#1a1a2e", "#d8d8e0", "#1b6ca8", "#b4b4c0"
plt.rcParams.update({"font.family": "serif", "font.size": 9.0, "axes.edgecolor": INK, "axes.labelcolor": INK, "text.color": INK,
                     "xtick.color": INK, "ytick.color": INK, "axes.linewidth": 0.8, "pdf.fonttype": 42, "figure.dpi": 200})


def load() -> list[dict]:
    """Every run of both studies that completed or drained, with its curve, its largest gap and whether it satisfies what the rules ask:
    the box of the calibration feed, or the condition of a held-out feed, which bounds the throughput from above only and is no match. ``FileNotFoundError`` names a study without its products."""
    out = []
    for study, folder in STUDIES.items():
        doc = json.loads((folder / pr.NAME).read_text(encoding="utf-8"))
        for w in doc["waves"]:
            wave = json.loads((folder / w["file"]).read_text(encoding="utf-8"))
            by, m = {r["id"]: r for r in wave["runs"]}, wave["measured"]
            for r in w["runs"]:
                src = by[r["id"]]
                assert src["key"] == r["key"] and src["emulator_entry"] == r["emulator_entry"], r["id"]
                if r["passing"] is None or r["emulator_entry"] not in pr.ENTERED:
                    continue
                t, p = src["throughput_whole_run_kg_h"] / m["throughput_kg_h"], src["net_power_whole_run_kw"] / m["net_power_kw"]
                held = w["feed_class"] in hd.HELD_OUT_FEEDS
                ok = hd.meets(r["emulator_entry"], {"throughput": t, "net_power": p, "energy": p / t}) if held else \
                    hd.BOX_THROUGHPUT[0] <= t <= hd.BOX_THROUGHPUT[1] and hd.BOX_POWER[0] <= p <= hd.BOX_POWER[1]
                gap, at = pr.worst_gap(r["passing"])
                out.append({"study": study, "feed": w["feed_class"], "id": r["id"], "curve": r["passing"], "gap": gap, "at": at, "matches": bool(ok),
                            "energy": p / t, "values": src["values"]})
    return out


def _at(run: dict, size: float, key: str) -> float:
    return next(x[key] for x in run["curve"] if x["size_mm"] == size)


def rank_correlation(a: list[float], b: list[float]) -> float:
    """The correlation of the ranks of two samples without ties (the parameters and the outputs of the runs are continuous)."""
    r = [np.argsort(np.argsort(x)).astype(float) for x in (a, b)]
    return float(np.corrcoef(r[0], r[1])[0, 1])


def numbers(runs: list[dict]) -> list[str]:
    m: list[str] = []

    def mac(name: str, value: object) -> None:
        m.append(f"\\newcommand{{\\{name}}}{{{value}}}")

    least = min(runs, key=lambda r: r["gap"])
    every = sum(len(w["runs"]) for folder in STUDIES.values() for w in json.loads((folder / pr.NAME).read_text(encoding="utf-8"))["waves"])
    mac("hmpAll", every)
    mac("hmpUnread", every - len(runs))          # choked, or without an entry: a part of a batch, or nothing
    mac("hmpRuns", len(runs))
    mac("hmpGapMin", f"{least['gap']:.0f}")
    mac("hmpGapMax", f"{max(r['gap'] for r in runs):.0f}")
    mac("hmpFiner", sum(1 for r in runs if any(x["simulated_pct"] > x["measured_pct"] for x in r["curve"])) or "none")    # finer than measured at a sieve
    for feed, stem in FEED_STEM.items():
        at = [r for r in runs if r["feed"] == feed]
        good = [r for r in at if r["matches"]]
        mac(f"hmpRuns{stem}", len(at))
        mac(f"hmpGapMin{stem}", f"{min(r['gap'] for r in at):.0f}")
        mac(f"hmpGapMed{stem}", f"{statistics.median(r['gap'] for r in at):.0f}")
        mac(f"hmpMatch{stem}", len(good))
        for size, name in SIEVES.items():
            mac(f"hmpMeas{name}{stem}", f"{_at(at[0], size, 'measured_pct'):.0f}")
            mac(f"hmpSim{name}Max{stem}", f"{max(_at(r, size, 'simulated_pct') for r in at):.0f}")
        if good:
            mac(f"hmpMatchGapMin{stem}", f"{min(r['gap'] for r in good):.0f}")
            mac(f"hmpMatchGapMax{stem}", f"{max(r['gap'] for r in good):.0f}")
            mac(f"hmpMatchTopMin{stem}", f"{min(_at(r, 13.2, 'simulated_pct') for r in good):.0f}")
            mac(f"hmpMatchTopMax{stem}", f"{max(_at(r, 13.2, 'simulated_pct') for r in good):.0f}")
    at = [r for r in runs if r["feed"] == "63/52"]           # the calibration feed, where the runs are many enough to rank
    fine = [_at(r, 6.7, "simulated_pct") for r in at]
    for name, parameter in (("Scale", "fracture_energy_scale"), ("Throw", "throw_m"), ("Nip", "nip_angle_deg")):
        x = [r["values"][parameter] for r in at]
        mac(f"hmpRhoPass{name}", f"\\ensuremath{{{rank_correlation(x, fine):+.2f}}}")
        if box := [r["values"][parameter] for r in at if r["matches"]]:
            unit, digits = (1000.0, 1) if parameter == "throw_m" else (1.0, 1)          # the throw in millimetres
            mac(f"hmpMatch{name}Min", f"{unit * min(box):.{digits}f}")
            mac(f"hmpMatch{name}Max", f"{unit * max(box):.{digits}f}")
        mac(f"hmpRhoEnergy{name}", f"\\ensuremath{{{rank_correlation(x, [r['energy'] for r in at]):+.2f}}}")
    last = [r for r in runs if r["feed"] == "16/13.2"]        # the top size of the finest feed, whose lower sieve is 13.2 mm
    mac("hmpRhoTopThrowFine", f"\\ensuremath{{{rank_correlation([r['values']['throw_m'] for r in last], [_at(r, 13.2, 'simulated_pct') for r in last]):+.2f}}}")
    for point in json.loads(DEM.read_text(encoding="utf-8"))["points"]:          # what a smaller throw alone does: the case and its second case
        stem = FEED_STEM[point["feed_class"]]
        for size, name in SIEVES.items():
            for what, block in (("Case", "simulation"), ("Second", "second_case")):
                curve = point[block]["product"]
                mac(f"hmp{what}{name}{stem}", f"{curve['passing_pct'][curve['sieves_mm'].index(size)]:.0f}")
    return m


def table(runs: list[dict]) -> None:
    rows = []
    for feed in FEED_STEM:
        for study in STUDIES:
            at = [r for r in runs if r["feed"] == feed and r["study"] == study]
            if not at:
                continue
            gaps, cells = [r["gap"] for r in at], []
            for size in SIEVES:
                sim = [_at(r, size, "simulated_pct") for r in at]
                cells += [f"${_at(at[0], size, 'measured_pct'):.0f}$", f"${min(sim):.0f}$ to ${max(sim):.0f}$"]
            rows.append([feed, study, str(len(at)), f"${min(gaps):.0f}$", f"${statistics.median(gaps):.0f}$", f"${max(gaps):.0f}$", *cells])
    head = ["Feed (mm)", "Study", "Runs", "least", "median", "largest", "measured", "runs", "measured", "runs"]
    mt.write("tab-hm-product", mt.tabular("@{}l l r r r r r l r l@{}", head, rows,
                                          r" & & & \multicolumn{3}{c}{Largest gap (points)} & \multicolumn{2}{c}{Passing $6.7$~mm (\%)} & "
                                          r"\multicolumn{2}{c}{Passing $13.2$~mm (\%)} \\ \cmidrule(lr){4-6}\cmidrule(lr){7-8}\cmidrule(l){9-10}"))


def figure(runs: list[dict]) -> None:
    fig, axes = plt.subplots(1, len(FEED_STEM), figsize=(6.3, 2.9), sharey=True)
    for ax, feed in zip(axes, FEED_STEM):
        at = [r for r in runs if r["feed"] == feed]
        for r in sorted(at, key=lambda r: r["matches"]):
            ax.plot([x["size_mm"] for x in r["curve"]], [x["simulated_pct"] for x in r["curve"]], lw=1.3 if r["matches"] else 0.7,
                    color=BLUE if r["matches"] else GREY, zorder=3 if r["matches"] else 2)
        c = at[0]["curve"]
        ax.plot([x["size_mm"] for x in c], [x["measured_pct"] for x in c], "-o", color=INK, lw=1.6, ms=4, zorder=4)
        ax.set_xscale("log")
        ax.set_xticks([x["size_mm"] for x in c], [f"{x['size_mm']:g}" for x in c])
        ax.minorticks_off()
        ax.set_ylim(0, 104)
        ax.set_title(f"feed {feed} mm", fontsize=9)
        ax.set_xlabel("sieve (mm)")
        ax.grid(True, color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0].set_ylabel("product passing (%)")
    from matplotlib.lines import Line2D
    fig.legend(handles=[Line2D([], [], color=INK, marker="o", ms=4, lw=1.6, label="measured"),
                        Line2D([], [], color=BLUE, lw=1.3, label="runs in the box or meeting the held-out condition"),
                        Line2D([], [], color=GREY, lw=1.0, label="the other runs")], loc="lower center", ncol=3, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(HERE / "fig-hm-product.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    plt.close(fig)


def main() -> None:
    try:
        runs = load()
    except FileNotFoundError as exc:
        print("the products of the runs: nothing written, no", Path(exc.filename).relative_to(Path(exc.filename).parents[1]).as_posix())
        return
    mt.write("numbers-run-products", "\n".join(numbers(runs)))
    table(runs)
    figure(runs)
    print("the products of the runs: numbers, table and figure written to", mt.OUT, "and", HERE)


if __name__ == "__main__":
    main()
