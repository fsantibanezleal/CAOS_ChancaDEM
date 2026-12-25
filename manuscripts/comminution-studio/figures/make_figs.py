#!/usr/bin/env python3
"""Regenerate every figure of the ChancaDEM technical report as vector PDF, from the COMMITTED artifacts and, where a
figure needs a curve no artifact stores, from the product's own engine code (named per figure below).

  fig-dataflow.pdf     the pipeline, the documents it writes and the lanes that read them (a diagram of the repository).
  fig-physics.pdf      (a) product size distributions of one gyratory, jaw, secondary, tertiary and short-head case;
                       (b) product P80 against throughput for the 17 circuit cases, by machine type.
                       Reads data/derived/<case>/trace.json and data/examples/params.csv.
  fig-chamber.pdf      (a) the classification function C(d) of case S01 at three settings; (b) the Austin appearance
                       function at three t10 values. Calls pipeline.model.crusher.classification and .breakage.
  fig-sweeps.pdf       (a) the capacity against eccentric speed of the secondary cases S01, S02 and S03 (the speed sweeps of
                       their traces); (b) P80 and throughput of S01 against the setting (its setting sweep).
  fig-surveys.pdf      the ten HP500 surveys: measured power and throughput against the setting, with the setting-only line
                       fitted on all ten. Reads data/examples/hp500-surveys.csv.
  fig-power-parity.pdf the in-sample power of the calibrated engine per survey (bare Bond draw, published form, refit form)
                       against the measured power. Reads data/derived/hp500/loo.json (power_parity).
  fig-loo.pdf          the ten surveys, measured against the strict leave-one-survey-out prediction of each method, with the
                       CrusherBayes 80 percent interval. Reads data/derived/hp500/loo.json and crusherbayes.json.
  fig-bands.pdf        the held-out residual of the calibrated backbone per survey against its nested 80 percent band.
                       Reads data/derived/hp500/loo.json (uq).
  fig-morrell.pdf      the per-fold fitted crushing work index and no-load power of the two Morrell variants.
                       Reads data/derived/hp500/loo.json (morrell_fit).
  fig-contraction.pdf  the posterior over prior standard deviation of every CrusherBayes parameter.
                       Reads data/derived/hp500/crusherbayes.json.
  fig-surrogate.pdf    the learned surrogate per output on the independent held-out draw (R2 and MAPE).
                       Reads data/derived/model-metrics.json.
  fig-drift.pdf        hours until the P80 of case S01 reaches a target, against the drift rate of the setting, for the
                       three targets of the shared reference table. Reads tests/fixtures/campaign-reference.json.
  fig-drift-response.pdf  (a) P80 of survey 1 (HP500-01) against the setting over the drawn range, the target of the App's
                       rule, the secant to its crossing, the local slope and the K1 class crossing; (b) the slope of P80 by
                       finite differences. Calls pipeline.model.crusher.evaluate, .campaign and .classification.
  fig-replacement.pdf  the particle-replacement walk on the chamber of case S01 against the Whiten product, by number of
                       parcels (five seeds each). Calls pipeline.model.crusher.whiten.replacement_walk and evaluate.
  fig-labjaw.pdf       (a) the capacity of the laboratory jaw of Barrios et al. against the stroke frequency for the three narrow
                       feeds, by the jaw capacity model of Sastri, with the critical speed and the operating speed marked;
                       (b) the classification curve of the first estimate at the closed side of 7.5 mm and the spread of the
                       curve over the eight corners of the published ranges. Calls pipeline.model.crusher.labjaw.
  fig-dem-points.pdf   the three operating points of the laboratory jaw on shared axes: throughput, net power and P80 of the measurement
                       (with its band), the particle simulation of the product's case and of the second case, a calibration of the
                       open side (each with its standard error; hollow for a run that did not complete) and the population balance
                       (with its spread).
  fig-dem-products.pdf the product size distribution of the measurement, the two cases and the population balance at each point.
  fig-dem-series.pdf   the per-stroke swing-plate power and cumulative mass passed of the six runs (two cases, three feeds), with
                       the steady window.
  fig-dem-frame.pdf    one frame of a replay, decoded from the frames file with the document's encoding, in the jaw's section.
                       These four read data/derived/dem/jaw-lab.json and its frames files.
  fig-dem-overlap.pdf  how far a sphere must be pressed to break, with each contact: the overlap at which the median sphere of a size
                       holds its fracture energy between two plates and between two equal spheres, and the overlaps the paper's
                       single-particle tests reached at their breakage force. Computed with the installed package crushdem (its case
                       module and digitised data); skipped when the package is not importable.
  fig-dem-confined.pdf a piece larger than the gap between two closing plates placed in two ways, with the Hertz energy each leaves
                       (a drawing with the numbers of its own geometry, not a run).
  fig-dem-study.pdf    the study of the package by feed class: mass passed per stroke up to the last discharge, net power and energy
                       per kilogram of every run against the measurement. Reads data/crushdem-jaw-study.json (a copy of the
                       package's record).
  fig-dem-feed-study.pdf  the study of the feed of crushdem 0.8.0, every run of its record by feed class: the throughput against the
                       measurement with its band and the energy per kilogram against the measured one; a run that did not complete
                       is hollow. Reads data/crushdem-jaw-study-feed.json (a copy of the package's record).
  fig-dem-held.pdf     where the last spheres of the runs that stalled stand: the section of the jaw and the plan of its hopper for
                       each measured run. Reads the held entries of data/crushdem-jaw-study.json.

Run:  python manuscripts/comminution-studio/figures/make_figs.py     (any working directory)
Deps: matplotlib, numpy (the notebook environment of the product carries both).
"""
from __future__ import annotations

import csv
import json
import sys
from itertools import product as itertools_product
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DER = ROOT / "data" / "derived"
HP = DER / "hp500"
sys.path.insert(0, str(ROOT / "data-pipeline"))

from pipeline.model.crusher import evaluate  # noqa: E402
from pipeline.model.crusher.breakage import appearance_cum, phi_from_t10  # noqa: E402
from pipeline.model.crusher.classification import classification_params, classify  # noqa: E402
from pipeline.model.crusher.engine import grid_f80  # noqa: E402
from pipeline.model.crusher.types import Operating  # noqa: E402
from pipeline.model.crusher import labjaw  # noqa: E402
from pipeline.model.crusher.whiten import assemble_chamber, replacement_walk  # noqa: E402

INK = "#1a1a2e"
GRID = "#d8d8e0"
BLUE, ORANGE, GREEN, PURPLE, RED, GREY = "#1b6ca8", "#e07a3f", "#3fa34d", "#7b4fa0", "#b23a48", "#8c8c9a"
MACH = {
    "gyratory": (BLUE, "gyratory", "o", "-"),
    "jaw": (ORANGE, "jaw", "s", "--"),
    "cone-sec": (GREEN, "cone (secondary)", "^", "-."),
    "cone-tert": (PURPLE, "cone (tertiary)", "D", ":"),
    "cone-short-head": (RED, "cone (short-head)", "v", (0, (5, 1, 1, 1))),
}
REPRESENTATIVE = {"G01": "gyratory", "J01": "jaw", "S01": "cone-sec", "T01": "cone-tert", "H01": "cone-short-head"}

plt.rcParams.update({
    "font.family": "serif", "font.size": 9.0, "axes.edgecolor": INK, "axes.labelcolor": INK,
    "text.color": INK, "xtick.color": INK, "ytick.color": INK, "axes.linewidth": 0.8,
    "pdf.fonttype": 42, "figure.dpi": 200,
})


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _clean(ax) -> None:
    ax.grid(True, color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def _save(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(HERE / name, bbox_inches="tight")
    plt.close(fig)


def _surveys() -> list[dict]:
    with (ROOT / "data" / "examples" / "hp500-surveys.csv").open(encoding="utf-8") as fh:
        return [{k: float(v) for k, v in r.items()} for r in csv.DictReader(fh)]


# ------------------------------------------------------------------------------------------------------------------------
def fig_dataflow() -> None:
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 69)
    ax.axis("off")

    def box(x, y, w, h, text, fill="#ffffff", bold=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fill, ec=INK, lw=0.8))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=6.9,
                fontweight="bold" if bold else "normal", wrap=True)

    def arrow(x0, y0, x1, y1, style="-|>", ls="-"):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=style, mutation_scale=8, lw=0.8, color=INK,
                                     linestyle=ls))

    ax.text(1, 66.5, "Inputs", fontsize=7.6, fontweight="bold")
    ax.text(27, 66.5, "Offline pipeline (data-pipeline/run.py)", fontsize=7.6, fontweight="bold")
    ax.text(75, 66.5, "Readers", fontsize=7.6, fontweight="bold")
    n_schemas = len(list((ROOT / "docs" / "contracts" / "schemas").glob("*.schema.json")))
    n_cases = len((ROOT / "data" / "examples" / "params.csv").read_text(encoding="utf-8").strip().splitlines()) - 1
    n_tests = len((ROOT / "data" / "examples" / "jaw-tests.csv").read_text(encoding="utf-8").strip().splitlines()) - 1
    # one row per stage: its input, the stage, the documents it writes
    box(1, 56, 19, 7, f"params.csv\n(params-record,\n{n_cases} circuit cases)", "#eef3f8")
    box(1, 47, 19, 7, "hp500-surveys.csv\n(hp500-survey,\nten surveys)", "#eef3f8")
    box(1, 38, 19, 7, f"jaw-tests.csv ({n_tests} tests)\nand the predictions of\nthe tabular model", "#eef3f8")
    box(1, 29, 19, 7, "barrios2020 digitised\nfigures (package data\nof crushdem)", "#eef3f8")
    box(1, 15, 19, 9, f"docs/contracts/\ncatalog.md and\n{n_schemas} schema files", "#eef3f8")
    box(26, 56, 20, 7, "preprocess:\nvalidate the rows", "#f4f4f6")
    box(26, 47, 20, 7, "infer: the engine\n(Whiten, capacity,\npower, envelope)", "#f4f4f6", bold=True)
    box(26, 38, 20, 7, "hp500: backbone,\nleave-one-out,\nCrusherBayes, comparison", "#f4f4f6")
    box(26, 29, 20, 7, "jaw-tests: the methods\nheld out on the open\njaw tests", "#f4f4f6")
    box(26, 20, 20, 7, "dem: the particle runs\n(crushdem) and the\nlaboratory-jaw engine", "#f4f4f6")
    box(26, 8, 20, 7, "models (torch, local):\ntrain, export ONNX,\nevaluate held out", "#f4f4f6")
    box(51, 56, 19, 7, "export: trace.json\nand manifest per case,\nindex.json", "#fdf3ea")
    box(51, 47, 19, 7, "readiness.json\n(state per\ncontract)", "#fdf3ea")
    box(51, 38, 19, 7, "backbone, loo, subspace,\ncrusherbayes and\ncomparison (.json)", "#fdf3ea")
    box(51, 29, 19, 7, "jaw-tests/study.json\n(every prediction and\nthe outcome of the rule)", "#fdf3ea")
    box(51, 20, 19, 7, "dem/: jaw-lab.json, three\nreplay files and the\nhistory matches", "#fdf3ea")
    box(51, 8, 19, 7, "surrogate, psd-ae\n(.json + .onnx),\nmodel-metrics.json", "#fdf3ea")
    box(76, 47, 22, 13, "Web (static site):\nreplay of the documents,\nlive TypeScript engine,\nonnxruntime-web", "#eef6ee")
    box(76, 27, 22, 12, "Dormant API (app/):\nGET only, 503 with the\nstate when a document\nis absent", "#eef6ee")
    box(76, 7, 22, 12, "Notebooks, report\nfigures and tables\n(read the same\ndocuments)", "#eef6ee")
    arrow(20, 59.5, 26, 59.5)
    arrow(36, 56, 36, 54)
    arrow(20, 50.5, 26, 50.5)
    arrow(46, 50.5, 51, 59.5)
    arrow(36, 47, 36, 45)
    arrow(46, 41.5, 51, 41.5)
    arrow(20, 41.5, 26, 32.5)
    arrow(46, 32.5, 51, 32.5)
    arrow(20, 32.5, 26, 23.5)
    arrow(46, 23.5, 51, 23.5)
    arrow(46, 11.5, 51, 11.5)
    ax.plot([20.4, 23.0, 48.5], [19.5, 17.5, 17.5], color=INK, lw=0.8, ls="--")
    arrow(48.5, 17.5, 50.6, 47.0, ls="--")
    for y, ty in ((59.5, 55.5), (50.5, 53.5), (41.5, 34.5), (32.5, 33), (23.5, 31.5), (11.5, 13)):
        arrow(70, y, 76, ty)
    ax.text(48.5, 1.2, "dashed: the readiness document is computed from the catalog and the repository state",
            ha="center", fontsize=6.3, style="italic")
    _save(fig, "fig-dataflow.pdf")


def fig_physics() -> None:
    with (ROOT / "data" / "examples" / "params.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    machine = {r["case_id"]: r["machine"] for r in rows}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 3.0))
    for cid, m in REPRESENTATIVE.items():
        t = _json(DER / cid / "trace.json")
        col, lab, _mk, ls = MACH[m]
        a1.plot(t["sieve_mm"], [100 * v for v in t["product_passing"]], color=col, lw=1.5, ls=ls, label=f"{lab} ({cid})")
    a1.set_xscale("log")
    a1.set_xlabel("sieve size (mm)")
    a1.set_ylabel("cumulative % passing")
    a1.set_title("(a) product size distribution", fontsize=8.6)
    a1.legend(fontsize=6.8, frameon=True, facecolor="white", edgecolor=GRID, loc="upper left")
    _clean(a1)
    for cid, m in machine.items():
        if cid in CONTROLS:
            continue                        # the three controls are not machines of the circuit
        s = _json(DER / cid / "trace.json")["summary"]
        col, _lab, mk, _ls = MACH[m]
        a2.scatter(s["p80_mm"], s["throughput_tph"], s=30, color=col, marker=mk, edgecolor=INK, linewidth=0.4, zorder=3)
    for col, lab, mk, _ls in MACH.values():
        a2.scatter([], [], s=30, color=col, marker=mk, edgecolor=INK, label=lab)
    a2.set_xscale("log")
    a2.set_yscale("log")
    a2.set_xlabel("product $P_{80}$ (mm)")
    a2.set_ylabel("throughput (t/h)")
    a2.set_title("(b) throughput against product size", fontsize=8.6)
    a2.legend(fontsize=6.8, frameon=True, facecolor="white", edgecolor=GRID, loc="lower right")
    _clean(a2)
    _save(fig, "fig-physics.pdf")


def fig_chamber() -> None:
    op = Operating(**_json(DER / "manifests" / "S01.json")["params"])
    f80 = grid_f80(op)
    d = np.logspace(np.log10(5), np.log10(150), 400)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 2.9))
    for css, col, ls in ((24.0, BLUE, "--"), (32.0, GREEN, "-"), (40.0, ORANGE, ":")):
        p = classification_params(op.machine, css, f80_mm=f80, calibrated=False, throw_mm=op.throw_mm)
        a1.plot(d, [classify(x, p) for x in d], color=col, ls=ls, lw=1.5,
                label=f"CSS {css:.0f} mm ($K_1$ {p.k1:.1f}, $K_2$ {p.k2:.1f})")
    a1.set_xscale("log")
    a1.set_xlabel("particle size $d$ (mm)")
    a1.set_ylabel("classification $C(d)$")
    a1.set_title("(a) classification of case S01", fontsize=8.6)
    a1.legend(fontsize=6.5, frameon=True, facecolor="white", edgecolor=GRID, loc="upper left")
    _clean(a1)
    u = np.logspace(-3, 0, 400)
    for t10, col, ls in ((0.10, BLUE, "--"), (0.25, GREEN, "-"), (0.40, ORANGE, ":")):
        phi = phi_from_t10(t10)
        a2.plot(u, [appearance_cum(x, phi) for x in u], color=col, ls=ls, lw=1.5,
                label=f"$t_{{10}}$ = {t10:.2f} ($\\varphi$ = {phi:.3f})")
    a2.axvline(0.1, color=INK, lw=0.7, ls=":")
    a2.set_xscale("log")
    a2.set_xlabel("relative size $u = x/y$")
    a2.set_ylabel("cumulative appearance $B(u)$")
    a2.set_title("(b) Austin appearance function", fontsize=8.6)
    a2.legend(fontsize=6.5, frameon=True, facecolor="white", edgecolor=GRID, loc="upper left")
    _clean(a2)
    _save(fig, "fig-chamber.pdf")


def fig_sweeps() -> None:
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 2.9))
    for cid, col, ls, mk in (("S01", GREEN, "-", "o"), ("S02", BLUE, "--", "s"), ("S03", ORANGE, ":", "^")):
        t = _json(DER / cid / "trace.json")
        sw, op = t["speed_sweep"], _json(DER / "manifests" / f"{cid}.json")["params"]
        a1.plot(sw["speed_rpm"], sw["throughput_tph"], color=col, ls=ls, lw=1.4, label=f"{cid} ({op['speed_rpm']:.0f} rpm)")
        a1.scatter([op["speed_rpm"]], [t["summary"]["throughput_tph"]], color=col, marker=mk, edgecolor=INK, zorder=4, s=22)
    a1.axvline(360, color=INK, lw=0.7, ls=":")
    a1.set_xlabel("eccentric speed (rpm)")
    a1.set_ylabel("throughput (t/h)")
    a1.set_title("(a) capacity against speed", fontsize=8.6)
    a1.legend(fontsize=6.6, frameon=True, facecolor="white", edgecolor=GRID, loc="lower right")
    _clean(a1)
    t = _json(DER / "S01" / "trace.json")
    cs = t["css_sweep"]
    a2.plot(cs["css_mm"], cs["p80_mm"], color=GREEN, lw=1.5, label="$P_{80}$ (left)")
    a2.set_xlabel("closed-side setting (mm)")
    a2.set_ylabel("product $P_{80}$ (mm)")
    a2.set_title("(b) the setting trade-off of S01", fontsize=8.6)
    _clean(a2)
    a3 = a2.twinx()
    a3.plot(cs["css_mm"], cs["throughput_tph"], color=ORANGE, lw=1.5, ls="--", label="throughput (right)")
    a3.set_ylabel("throughput (t/h)")
    a3.spines["top"].set_visible(False)
    h1, l1 = a2.get_legend_handles_labels()
    h2, l2 = a3.get_legend_handles_labels()
    a2.legend(h1 + h2, l1 + l2, fontsize=6.6, frameon=True, facecolor="white", edgecolor=GRID, loc="upper left")
    _save(fig, "fig-sweeps.pdf")


def fig_surveys() -> None:
    s = _surveys()
    css = np.array([r["css_mm"] for r in s])
    f80 = np.array([r["f80_mm"] for r in s])
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.0), layout="constrained")
    for ax, key, lab, loc in ((axes[0], "power_kw", "measured power (kW)", "upper right"),
                              (axes[1], "feed_tph", "measured feed rate (t/h)", "lower right")):
        y = np.array([r[key] for r in s])
        sc = ax.scatter(css, y, c=f80, cmap="viridis", s=36, edgecolor=INK, linewidth=0.5, zorder=3)
        a, b = np.polyfit(css, y, 1)[::-1]
        xs = np.linspace(36, 57, 10)
        ax.plot(xs, a + b * xs, color=INK, lw=0.9, ls="--", label=f"line on all ten: {a:.0f} {b:+.2f} CSS")
        for r, x, yy in zip(s, css, y):
            ax.annotate(f"{int(r['survey'])}", (x, yy), xytext=(3, 3), textcoords="offset points", fontsize=6)
        ax.set_xlabel("closed-side setting (mm)")
        ax.set_ylabel(lab)
        ax.legend(fontsize=6.4, frameon=True, facecolor="white", edgecolor=GRID, loc=loc)
        _clean(ax)
    cb = fig.colorbar(sc, ax=axes, shrink=0.85, pad=0.02)
    cb.set_label("feed $f_{80}$ (mm)")
    axes[0].set_title("(a) power", fontsize=8.6)
    axes[1].set_title("(b) feed rate", fontsize=8.6)
    fig.savefig(HERE / "fig-surveys.pdf", bbox_inches="tight")
    plt.close(fig)


def fig_power_parity() -> None:
    ps = _json(HP / "loo.json")["power_parity"]["per_survey"]
    n = np.array([p["n"] for p in ps])
    fig, ax = plt.subplots(figsize=(6.6, 2.8))
    w = 0.2
    ax.bar(n - 1.5 * w, [p["measured"] for p in ps], w, color=INK, label="measured")
    ax.bar(n - 0.5 * w, [p["bare_bond"] for p in ps], w, color=GREY, hatch="//", edgecolor=INK, lw=0.3, label="bare Bond draw")
    ax.bar(n + 0.5 * w, [p["engine_pc"] for p in ps], w, color=ORANGE, hatch="..", edgecolor=INK, lw=0.3,
           label="published form $1.30 P_d + 110$")
    ax.bar(n + 1.5 * w, [p["refit_pc"] for p in ps], w, color=GREEN, hatch="xx", edgecolor=INK, lw=0.3,
           label="refit form $\\zeta P_d + P_n$")
    ax.set_xticks(n)
    ax.set_xticklabels([f"{int(k)}\n{p['css']:.0f} mm" for k, p in zip(n, ps)], fontsize=6.6)
    ax.set_xlabel("survey and its closed-side setting")
    ax.set_ylabel("power (kW)")
    # the legend above the axes, so it covers none of the bars
    ax.legend(fontsize=6.4, ncol=4, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    _clean(ax)
    _save(fig, "fig-power-parity.pdf")


def fig_loo() -> None:
    loo = _json(HP / "loo.json")["loo"]
    cb = _json(HP / "crusherbayes.json")["loo"]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.2))
    # keys of the held-out documents, in the order the legend shows them; the power panel adds the last one
    style = {"M0": (GREY, "o", "calibrated backbone"), "B_lin": (ORANGE, "s", "setting-only line"),
             "M2": (GREEN, "^", "free-form fit"), "Morrell_noload": (PURPLE, "v", "Morrell with no-load term")}
    spec = [("tph", "throughput (t/h)", False, "(a) throughput"), ("kW", "power (kW)", True, "(b) power")]
    for ax, (key, lab, with_noload, title) in zip(axes, spec):
        methods = [m for m in style if with_noload or m != "Morrell_noload"]
        meas = np.array(loo[key]["measured"])
        lo, hi = np.array(cb[key]["lo80"]), np.array(cb[key]["hi80"])
        mean = np.array(cb[key]["pred_mean"])
        ax.errorbar(meas, mean, yerr=[mean - lo, hi - mean], fmt="D", color=BLUE, ms=4.5, lw=0.9,
                    capsize=2, zorder=4, label="CrusherBayes (80% interval)")
        for m in methods:
            col, mk, name = style[m]
            ax.scatter(meas, loo[key]["strict"]["pred"][m], s=16, marker=mk, color=col, alpha=0.85, zorder=3, label=name)
        allp = np.concatenate([meas, lo, hi] + [np.array(loo[key]["strict"]["pred"][m]) for m in methods])
        lim = [allp.min() * 0.95, allp.max() * 1.03]
        ax.plot(lim, lim, color=INK, lw=0.8, ls=":")
        ax.set_xlim(lim)
        ax.set_ylim(lim)
        ax.set_xlabel(f"measured {lab}")
        ax.set_ylabel(f"held-out prediction, {lab}")
        ax.set_title(title, fontsize=8.6)
        _clean(ax)
    # one legend below both panels, so no marker or interval of a survey is hidden behind it
    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, fontsize=6.4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=5)
    _save(fig, "fig-loo.pdf")


def fig_bands() -> None:
    loo = _json(HP / "loo.json")["loo"]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.8))
    for ax, key, lab, title in ((axes[0], "tph", "t/h", "(a) throughput"), (axes[1], "kW", "kW", "(b) power")):
        meas = np.array(loo[key]["measured"])
        pred = np.array(loo[key]["strict"]["pred"]["M0"])
        uq = loo[key]["strict"]["uq"]
        half = 1.2816 * np.array(uq["nested_sigma"])
        n = np.arange(1, 11)
        ax.fill_between(n, -half, half, color=BLUE, alpha=0.18, step="mid", label="nested 80% band")
        cov = np.array(uq["nested_covered"])
        ax.scatter(n[cov], (meas - pred)[cov], color=INK, marker="o", s=22, zorder=3, label="inside")
        ax.scatter(n[~cov], (meas - pred)[~cov], color=RED, marker="x", s=30, zorder=3, label="outside")
        ax.axhline(0, color=INK, lw=0.6)
        ax.set_xticks(n)
        ax.set_xlabel("held-out survey")
        ax.set_ylabel(f"measured minus backbone ({lab})")
        ax.set_title(f"{title}: coverage {uq['nested_coverage']:.2f}", fontsize=8.6)
        ax.legend(fontsize=6.4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3)
        _clean(ax)
    _save(fig, "fig-bands.pdf")


def fig_morrell() -> None:
    mf = _json(HP / "loo.json")["loo"]["kW"]["strict"]["morrell_fit"]
    n = np.arange(1, 11)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 2.7))
    a1.plot(n, mf["m_ic_kwh_t"], "o-", color=GREEN, lw=1.2, ms=4, label="through the origin")
    a1.plot(n, mf["m_ic_noload_kwh_t"], "s--", color=PURPLE, lw=1.2, ms=4, label="with a no-load term")
    a1.axhline(0, color=INK, lw=0.6)
    a1.set_xticks(n)
    a1.set_xlabel("held-out survey of the fold")
    a1.set_ylabel("fitted $M_{ic}$ (kWh/t)")
    a1.set_title("(a) crushing work index per fold", fontsize=8.6)
    a1.legend(fontsize=6.6, frameon=True, facecolor="white", edgecolor=GRID, loc="center right")
    _clean(a1)
    meas_max = max(_json(HP / "loo.json")["loo"]["kW"]["measured"])
    a2.bar(n, mf["no_load_kw"], color=PURPLE, alpha=0.75, edgecolor=INK, lw=0.4, label="fitted no-load power")
    a2.axhline(meas_max, color=INK, lw=0.9, ls="--", label=f"largest measured power ({meas_max:.0f} kW)")
    a2.set_xticks(n)
    a2.set_xlabel("held-out survey of the fold")
    a2.set_ylabel("power (kW)")
    a2.set_title("(b) no-load term per fold", fontsize=8.6)
    a2.legend(fontsize=6.6, frameon=True, facecolor="white", edgecolor=GRID, loc="lower right")
    _clean(a2)
    _save(fig, "fig-morrell.pdf")


SYMBOL = {"q_ref_tph": "$Q_T$", "wi_kwh_t": "$W_i$", "zeta": r"$\zeta$", "pn_kw": "$P_n$", "k1_scale": "$s_1$ (on $K_1$)",
          "k2_scale": "$s_2$ (on $K_2$)", "k3": "$K_3$", "t10_shift_pct": r"$\Delta t_{10}$", "sigma_tph": r"$\sigma_Q$",
          "sigma_kW": r"$\sigma_P$", "discrepancy_tph_constant": "$d_{Q0}$", "discrepancy_tph_css": "$d_{Q1}$ (setting)",
          "discrepancy_tph_f80": "$d_{Q2}$ ($f_{80}$)", "discrepancy_kW_constant": "$d_{P0}$",
          "discrepancy_kW_css": "$d_{P1}$ (setting)", "discrepancy_kW_f80": "$d_{P2}$ ($f_{80}$)"}
OUTPUT_LABEL = {"p80_mm": "$P_{80}$", "p50_mm": "$P_{50}$", "p20_mm": "$P_{20}$", "pass_1": "passing 1 mm",
                "pass_4": "passing 4 mm", "pass_8": "passing 8 mm", "pass_16": "passing 16 mm", "pass_32": "passing 32 mm",
                "throughput_tph": "throughput $Q$", "power_kw": "power $P$"}
CONTROLS = ("CP1", "CI1", "CK1")


def fig_contraction() -> None:
    rows = _json(HP / "crusherbayes.json")["contraction"]
    names = [SYMBOL[r["name"]] for r in rows]
    vals = np.array([r["contraction"] for r in rows])
    order = np.argsort(vals)
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    y = np.arange(len(rows))
    cols = [BLUE if vals[i] < 0.5 else RED if vals[i] > 0.9 else ORANGE for i in order]
    hatches = ["" if vals[i] < 0.5 else "//" if vals[i] > 0.9 else ".." for i in order]
    bars = ax.barh(y, vals[order], color=cols, edgecolor=INK, linewidth=0.4, zorder=3)
    for b, h in zip(bars, hatches):
        b.set_hatch(h)
    ax.axvline(0.5, color=INK, lw=0.8, ls="--")
    ax.axvline(0.9, color=INK, lw=0.8, ls=":")   # the thresholds of the CrusherBayes manuscript: 0.5 and 0.9
    ax.set_yticks(y)
    ax.set_yticklabels([names[i] for i in order], fontsize=7.2)
    ax.set_xlabel("posterior standard deviation over prior standard deviation")
    ax.set_xlim(0, 1.1)
    _clean(ax)
    _save(fig, "fig-contraction.pdf")


def fig_surrogate() -> None:
    po = _json(DER / "model-metrics.json")["surrogate"]["per_output"]
    keys = list(po)
    r2 = [po[k]["r2"] for k in keys]
    mape = [po[k]["mape_pct"] for k in keys]
    x = np.arange(len(keys))
    fig, ax = plt.subplots(figsize=(6.6, 3.0))
    ax.bar(x, mape, color=BLUE, edgecolor=INK, linewidth=0.5, width=0.6, zorder=3)
    for xi, mp in zip(x, mape):
        ax.text(xi, mp + 0.15, f"{mp:.1f}", ha="center", va="bottom", fontsize=6.8, color=INK)
    ax.set_ylim(0, max(mape) * 1.25)
    ax.set_ylabel("MAPE against the engine (%, bars)")
    ax.set_xticks(x)
    ax.set_xticklabels([OUTPUT_LABEL[k] for k in keys], rotation=35, ha="right", fontsize=7.4)
    _clean(ax)
    ax2 = ax.twinx()
    ax2.plot(x, r2, "s", color=INK, ms=4.5, mfc="white", zorder=4)
    ax2.set_ylabel("$R^2$ against the engine (open squares)")
    ax2.set_ylim(0.97, 1.0)
    ax2.spines["top"].set_visible(False)
    _save(fig, "fig-surrogate.pdf")


def fig_drift() -> None:
    rows = {r["id"]: r for r in _json(ROOT / "tests" / "fixtures" / "campaign-reference.json")["rows"]}
    d = np.logspace(-2, 0, 200)
    fig, ax = plt.subplots(figsize=(5.4, 3.0))
    for rid, col, ls in (("S01-plus3", BLUE, "--"), ("S01-plus10", GREEN, "-"), ("S01-plus30", ORANGE, ":")):
        r = rows[rid]
        delta = r["css_target_mm"] - r["op"]["css_mm"]
        ax.plot(d, delta / d, color=col, ls=ls, lw=1.5,
                label=f"target $P_{{80}}$ {r['p80_target_mm']:.2f} mm (opening {delta:.2f} mm)")
    ax.axhline(45, color=INK, lw=0.9, ls="-.", label="45 h re-set interval of one plant")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("drift rate of the closed-side setting (mm/h)")
    ax.set_ylabel("operating hours to the target")
    ax.legend(fontsize=6.3, frameon=True, facecolor="white", edgecolor=GRID, loc="upper right")
    _clean(ax)
    _save(fig, "fig-drift.pdf")


def fig_drift_response() -> None:
    """(a) P80 of survey 1 (HP500-01, calibrated lane) against the setting over the drawn range, with the target by the App's
    rule (P80 plus 10 percent), the secant to its crossing, the tangent of the local slope at the current setting and the
    setting where K1 crosses the next class mid-size; (b) the slope of P80 in the setting by finite differences of 0.02 mm."""
    from pipeline.model.crusher.campaign import css_at_p80_target
    from pipeline.model.crusher.classification import hp500_params
    from pipeline.model.sweep import RANGES

    op = Operating(**_json(DER / "manifests" / "HP500-01.json")["params"])
    ceil = RANGES[op.machine]["css_mm"][1]

    def p80(css: float) -> float:
        return evaluate(Operating(**{**op.__dict__, "css_mm": css})).p80

    r0 = evaluate(op)
    s0, p0 = op.css_mm, r0.p80
    target = 1.1 * p0
    s_star = css_at_p80_target(op, target, ceil)
    secant = (p80(s_star) - p0) / (s_star - s0)
    h = max(0.25, 0.01 * s0)
    local = (p80(s0 + h) - p80(s0 - h)) / (2 * h)
    k0 = hp500_params(s0, r0.f80)
    m1 = min(m for m in r0.feed.mid_mm if m > k0.k1)
    s1 = (m1 - 0.3 * r0.f80) / 0.23
    css = np.linspace(s0, ceil, 361)
    p = np.array([p80(c) for c in css])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 2.9))
    a1.plot(css, p, color=BLUE, lw=1.5, label="engine $P_{80}$ (survey 1, calibrated)")
    a1.axhline(target, color=RED, lw=0.9, ls="--", label=f"target {target:.2f} mm ($P_{{80}}$ plus 10%)")
    a1.plot([s0, s_star], [p0, target], color=GREEN, lw=1.2, ls="-", marker="o", ms=3,
            label=f"secant to the crossing, {secant:.3f} mm/mm")
    tx = np.array([s0, s0 + 12.0])
    a1.plot(tx, p0 + local * (tx - s0), color=ORANGE, lw=1.2, ls=":", label=f"local slope at {s0:.0f} mm, {local:.3f} mm/mm")
    a1.axvline(s1, color=GREY, lw=0.8, ls="-.", label=f"$K_1$ reaches the {m1:.2f} mm class at {s1:.2f} mm")
    a1.set_xlabel("closed-side setting (mm)")
    a1.set_ylabel("product $P_{80}$ (mm)")
    a1.set_title("(a) the drawn range and its secant", fontsize=8.6)
    a1.legend(fontsize=5.9, frameon=True, facecolor="white", edgecolor=GRID, loc="upper left")
    _clean(a1)
    step = 0.02
    xs = np.arange(s0, ceil - step, step)
    slope = np.array([(p80(x + step) - p80(x)) / step for x in xs])
    a2.plot(xs + step / 2, slope, color=BLUE, lw=0.9, label="finite difference over 0.02 mm")
    a2.axhline(secant, color=GREEN, lw=1.0, ls="-", label="secant over the opening to the target")
    # the local slope at the current setting and the K1 crossing, so the short segment before the break (s0 to s1) reads
    a2.axhline(local, color=ORANGE, lw=1.0, ls=":", label=f"local slope at {s0:.0f} mm, {local:.3f} mm/mm")
    a2.plot([s0], [local], color=ORANGE, marker="o", ms=3.5, ls="none")
    a2.axvline(s1, color=GREY, lw=0.8, ls="-.", label=f"$K_1$ reaches the {m1:.2f} mm class at {s1:.2f} mm")
    a2.axvline(s_star, color=RED, lw=0.8, ls="--", label=f"target reached at {s_star:.2f} mm")
    a2.set_ylim(0.0, 1.55 * float(np.max(slope)))
    a2.set_xlabel("closed-side setting (mm)")
    a2.set_ylabel("slope of $P_{80}$ (mm per mm)")
    a2.set_title("(b) the slope is piecewise in the setting", fontsize=8.6)
    a2.legend(fontsize=5.6, frameon=True, facecolor="white", edgecolor=GRID, loc="upper right")
    _clean(a2)
    _save(fig, "fig-drift-response.pdf")
    print(f"drift response: P80 {p0:.3f} mm, target {target:.3f} mm at {s_star:.3f} mm, secant {secant:.4f}, local {local:.4f}, "
          f"K1 crossing {s1:.3f} mm")


def fig_replacement() -> None:
    op = Operating(**_json(DER / "manifests" / "S01.json")["params"])
    c, b = assemble_chamber(op)
    r = evaluate(op)
    f = np.array(r.feed.mass)
    p = np.array(r.product.mass)
    x = np.linalg.solve(np.eye(c.size) - b * c[None, :], f)
    nips_expected = float(np.sum(c * x))
    counts = [100, 300, 1000, 3000, 10000, 30000, 100000]
    errs, nips = [], []
    for n in counts:
        e, k = [], []
        for seed in range(5):
            walk, nip = replacement_walk(c, b, f, n, seed)
            e.append(np.max(np.abs(walk - p)))
            k.append(nip)
        errs.append(e)
        nips.append(k)
    errs, nips = np.array(errs), np.array(nips)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 2.8))
    for j in range(5):
        a1.scatter(counts, errs[:, j], color=GREY, s=10, zorder=2)
    a1.plot(counts, errs.mean(axis=1), "o-", color=BLUE, lw=1.3, ms=4, zorder=3, label="mean over five seeds")
    ref = errs.mean(axis=1)[0] * np.sqrt(counts[0] / np.array(counts))
    a1.plot(counts, ref, color=INK, ls="--", lw=0.8, label="slope $-1/2$")
    a1.set_xscale("log")
    a1.set_yscale("log")
    a1.set_xlabel("parcels in the walk")
    a1.set_ylabel("max. class difference to Whiten")
    a1.set_title("(a) product mass per class", fontsize=8.6)
    a1.legend(fontsize=6.6, frameon=True, facecolor="white", edgecolor=GRID, loc="lower left")
    _clean(a1)
    a2.plot(counts, nips.mean(axis=1), "s-", color=GREEN, lw=1.3, ms=4, label="mean nips per parcel (walk)")
    a2.fill_between(counts, nips.min(axis=1), nips.max(axis=1), color=GREEN, alpha=0.2, label="range over seeds")
    a2.axhline(nips_expected, color=INK, ls="--", lw=0.9, label=f"$\\sum_i c_i x_i$ = {nips_expected:.4f}")
    a2.set_xscale("log")
    a2.set_xlabel("parcels in the walk")
    a2.set_ylabel("nips per parcel")
    a2.set_title("(b) breakage events per parcel", fontsize=8.6)
    a2.legend(fontsize=6.6, frameon=True, facecolor="white", edgecolor=GRID, loc="upper right")
    _clean(a2)
    _save(fig, "fig-replacement.pdf")
    print(f"replacement walk: expected nips {nips_expected:.6f}; mean max error at {counts[-1]} parcels "
          f"{errs.mean(axis=1)[-1]:.5f}")


def fig_labjaw() -> None:
    jaw, css, speed_op = labjaw.OTSUKA_BARRIOS_2020, 7.5, 360.0
    g, s_m, t_m = jaw.gape_mm / 1e3, css / 1e3, jaw.throw_mm / 1e3
    nc = labjaw.critical_speed_rpm(g, s_m, t_m, labjaw.depth_between_jaws_m(g))
    n = np.linspace(100.0, 700.0, 601)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 2.9))
    for (dmax, dmin), col, ls in (((63.0, 52.0), BLUE, "-"), ((31.5, 26.5), GREEN, "--"), ((16.0, 13.2), ORANGE, ":")):
        fav = labjaw.class_mean_mm(dmin, dmax) / 1e3
        q = [1e3 * labjaw.jaw_capacity_tph(float(x), jaw.width_mm / 1e3, s_m, t_m, g, fav, jaw.density_t_m3, jaw.material_k3).w_tph
             for x in n]
        a1.plot(n, q, color=col, ls=ls, lw=1.5, label=f"feed {dmax:g}/{dmin:g} mm")
    a1.axvline(nc, color=INK, lw=0.9, ls="-.")
    a1.annotate(f"$N_c$ = {nc:.0f}", (nc, a1.get_ylim()[1] * 0.97), xytext=(4, -2), textcoords="offset points", fontsize=7,
                va="top")
    a1.axvline(speed_op, color=GREY, lw=0.9, ls=":")
    a1.annotate("360 (6.0 Hz)", (speed_op, 0.04), xycoords=("data", "axes fraction"), xytext=(-4, 0),
                textcoords="offset points", fontsize=7, ha="right", va="bottom", rotation=90)
    a1.set_ylim(0.0, 1020.0)
    a1.set_xlabel("strokes per minute $N$")
    a1.set_ylabel("capacity (kg/h)")
    a1.set_title("(a) capacity model of Sastri", fontsize=8.6)
    a1.legend(fontsize=6.5, frameon=True, facecolor="white", edgecolor=GRID, loc="lower right")
    _clean(a1)
    d = np.linspace(0.0, 25.0, 501)
    first = labjaw.lab_classification(css, jaw.throw_mm)
    curves = []
    for a1c, a2c, kn in itertools_product(labjaw.KING_RANGES.alpha1, labjaw.KING_RANGES.alpha2, labjaw.KING_RANGES.n):
        c = labjaw.lab_classification(css, jaw.throw_mm, alpha1=a1c, alpha2=a2c, n=kn)
        curves.append([classify(float(x), c) for x in d])
    lo, hi = np.min(curves, axis=0), np.max(curves, axis=0)
    a2.fill_between(d, lo, hi, color=BLUE, alpha=0.18, lw=0, label="spread over the 8 corners of the ranges")
    a2.plot(d, [classify(float(x), first) for x in d], color=BLUE, lw=1.6,
            label=f"first estimate ($K_1$ {first.k1:.1f}, $K_2$ {first.k2:.1f} mm, $K_3$ {first.k3:g})")
    a2.axvline(css, color=INK, lw=0.7, ls=":")
    a2.set_xlabel("particle size $d$ (mm)")
    a2.set_ylabel("classification $C(d)$")
    a2.set_title("(b) classification at a 7.5 mm setting", fontsize=8.6)
    a2.legend(fontsize=6.3, frameon=True, facecolor="white", edgecolor=GRID, loc="upper center", bbox_to_anchor=(0.5, -0.3))
    _clean(a2)
    _save(fig, "fig-labjaw.pdf")



# ---------------------------------------------------------------------------------------------------------------------
# the laboratory jaw: figures read from the committed document of the contract dem-run (data/derived/dem/jaw-lab.json)
# ---------------------------------------------------------------------------------------------------------------------
DEM = DER / "dem"


def _dem() -> dict:
    """The committed document, each measured value that carries its source reduced to the value."""
    d = _json(DEM / "jaw-lab.json")
    for p in d["points"]:
        m = p["measured"]
        for k in list(m):
            if isinstance(m[k], dict) and "digitisation_noise" in m[k]:
                m[k] = m[k]["value"]
    return d


CAL_LABEL = "second case (calibration of the open side)"
FED_LABEL = "third case (calibration fed at the measured throughput)"


def fig_dem_points() -> None:
    d = _dem()
    pts = d["points"]
    x = np.arange(len(pts))
    labels = [p["id"].replace("-", "/") for p in pts]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.9))
    specs = (("throughput_kg_h", "throughput (kg/h)", "throughput_relative"), ("net_power_kw", "net power (kW)", "net_power_relative"),
             ("p80_mm", "product $P_{80}$ (mm)", "reduction_ratio_relative"))
    se_key = {"throughput_kg_h": "throughput_se_kg_h", "net_power_kw": "net_power_se_kw"}
    handles: dict[str, object] = {}

    def keep(label: str, artist) -> None:
        handles.setdefault(label, artist)

    for ax, (key, ylab, bkey) in zip(axes, specs):
        for i, p in enumerate(pts):
            m = p["measured"][key]
            b = d["bands"][bkey]
            # the band of the reduction ratio F80/P80, written on P80: P80 in [P80_m / (1 + b), P80_m / (1 - b)]
            lo, hi = (m / (1 + b), m / (1 - b)) if key == "p80_mm" else (m * (1 - b), m * (1 + b))
            keep("band around the measurement", ax.add_patch(plt.Rectangle((i - 0.36, lo), 0.72, hi - lo, color=GREY, alpha=0.25, lw=0)))
            keep("measured", ax.plot([i - 0.36, i + 0.36], [m, m], color=INK, lw=1.6)[0])
            for block, dx, col, mk, name in ((p["simulation"], -0.27, ORANGE, "o", "particle simulation"), (p["second_case"], -0.09, GREEN, "D", CAL_LABEL),
                                             (p["third_case"], 0.09, PURPLE, "s", FED_LABEL)):
                v = block.get(key)
                if v is None:
                    continue
                se = block.get(se_key.get(key, ""), 0.0) or 0.0
                stopped = block["status"] != "complete"
                art = ax.errorbar(i + dx, v, yerr=se, fmt=mk, color=col, mfc="white" if stopped else col, ms=4.2, capsize=2.5)
                keep(name + (", throughput imposed by its feed" if block is p["third_case"] and key == "throughput_kg_h" else "")
                     + (", stopped run (hollow)" if stopped else ""), art)
            pb = p["population_balance"]
            if key != "net_power_kw":
                pv = pb["throughput_kg_h"] if key == "throughput_kg_h" else pb["p80_mm"]
                if key == "p80_mm":
                    ax.vlines(i + 0.27, *pb["band"]["p80_mm"], color=BLUE, lw=1.2)
                keep("population balance", ax.plot([i + 0.27], [pv], "^", color=BLUE, ms=4.2)[0])
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=7)
        ax.set_xlabel("feed class (mm)", fontsize=7.5)
        ax.set_ylabel(ylab, fontsize=7.5)
        ax.set_xlim(-0.6, len(pts) - 0.4)
        ax.set_ylim(bottom=0.0)
        _clean(ax)
    fig.legend(list(handles.values()), list(handles.keys()), fontsize=6.5, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=2)
    _save(fig, "fig-dem-points.pdf")


def fig_dem_products() -> None:
    d = _dem()
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.7), sharey=True)
    handles: dict[str, object] = {}
    for ax, p in zip(axes, d["points"]):
        m, b = p["measured"]["product"], p["population_balance"]
        pbs = b["product"]
        handles.setdefault("population balance, spread", ax.fill_between(pbs["sieves_mm"], b["band"]["passing_low_pct"], b["band"]["passing_high_pct"],
                                                                         color=BLUE, alpha=0.18, lw=0))
        handles.setdefault("population balance", ax.plot(pbs["sieves_mm"], pbs["passing_pct"], color=BLUE, lw=1.2)[0])
        handles.setdefault("measured", ax.plot(m["sieves_mm"], m["passing_pct"], "o-", color=INK, ms=3, lw=1.2)[0])
        for block, col, mk, ls, name in ((p["simulation"], ORANGE, "^", "-", "particle simulation"), (p["second_case"], GREEN, "D", "--", CAL_LABEL),
                                         (p["third_case"], PURPLE, "s", "-.", FED_LABEL)):
            prod = block["product"]
            if not prod:
                continue
            sv = [(u, c) for u, c in zip(prod["sieves_mm"], prod["passing_pct"]) if c is not None]
            art = ax.plot([u for u, _ in sv], [c for _, c in sv], mk + ls, color=col, ms=3.0, lw=1.2)[0]
            handles.setdefault(name + (" (stopped run)" if block["status"] != "complete" else ""), art)
        ax.set_xscale("log")
        ax.set_xlim(1, 70)
        ax.set_ylim(0, 102)
        ax.set_xlabel("size (mm)", fontsize=7.5)
        ax.set_title(f"({'abc'[d['points'].index(p)]}) feed {p['id'].replace('-', '/')} mm", fontsize=8)
        _clean(ax)
    axes[0].set_ylabel("cumulative passing (%)", fontsize=7.5)
    fig.legend(list(handles.values()), list(handles.keys()), fontsize=6.5, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=3)
    _save(fig, "fig-dem-products.pdf")


def fig_dem_series() -> None:
    d = _dem()
    pts = d["points"]
    fig, axes = plt.subplots(3, 3, figsize=(7.2, 7.0))
    batch = d["settings"]["batch_kg"]
    for row, (key, name) in enumerate((("simulation", "the product's case"), ("second_case", "the second case"), ("third_case", "the third case"))):
        for col, p in enumerate(pts):
            ax, s = axes[row][col], p[key]
            ser = s["series"]
            k = np.array(ser["stroke"])
            ax.plot(k, np.array(ser["plate_power_w"]), color=ORANGE, lw=1.0)
            if s["window"]:
                ax.axvspan(s["window"]["first_stroke"], s["window"]["last_stroke"], color=GREY, alpha=0.22, lw=0)
            ax.axhline(1e3 * p["measured"]["net_power_kw"], color=INK, lw=0.9, ls=":")
            if row == 2:
                ax.set_xlabel("stroke", fontsize=7.5)
            if col == 0:
                ax.set_ylabel(f"{name}\nswing-plate power (W)", fontsize=7.5, color=ORANGE)
            ax.set_title(f"({'abcdefghi'[3 * row + col]}) {p['id'].replace('-', '/')} mm: {s['status'].replace('_', ' ')}", fontsize=7.4)
            ax.set_ylim(bottom=0.0)
            _clean(ax)
            a2 = ax.twinx()
            a2.plot(k, np.array(ser["passed_kg"]), color=BLUE, lw=1.0)
            if col == len(pts) - 1:
                a2.set_ylabel("mass passed (kg)", fontsize=7.5, color=BLUE)
            a2.set_ylim(0, 1.08 * batch)
            a2.spines["top"].set_visible(False)
    fig.tight_layout()
    _save(fig, "fig-dem-series.pdf")


def fig_dem_frame() -> None:
    sys.path.insert(0, str(ROOT / "data-pipeline"))
    from pipeline.dem.replay import decode

    d = _dem()
    shown = [p for p in d["points"] if p["simulation"].get("replay") and p["simulation"]["window"]]
    if not shown:
        print("fig-dem-frame: no run of the product's case has a replay and a steady window; the figure is not written")
        return
    fig, axes = plt.subplots(1, len(shown), figsize=(2.5 * len(shown) + 0.6, 3.7), squeeze=False)
    for n, (ax, p) in enumerate(zip(axes[0], shown)):
        rp = p["simulation"]["replay"]
        data = decode((DER / rp["file"]).read_bytes(), rp)
        w = p["simulation"]["window"]
        mid = (w["first_stroke"] + w["last_stroke"]) // 2
        stroke = np.array(rp["stroke"])
        idx = [i for i in range(len(stroke)) if stroke[i] == mid] or [int(np.argmin(np.abs(stroke - mid)))]
        i = max(idx, key=lambda j: rp["plate_bottom_x_mm"][j])              # the frame of that stroke at which the swing plate is most open
        off = np.concatenate([[0], np.cumsum(rp["count"])])
        lo, hi = off[i], off[i + 1]
        x, z, r = data["x"][lo:hi], data["z"][lo:hi], data["radius"][lo:hi]
        g = rp["geometry"]
        for xs, zs, rs in zip(x, z, r):
            ax.add_patch(plt.Circle((xs, zs), rs, fc="#d9c7a8", ec="#7a6a50", lw=0.3))
        ax.plot([g["fixed_plate_x_mm"]] * 2, g["fixed_plate_z_mm"], color=INK, lw=2.0)
        ax.plot([g["swing_pivot_mm"][0], rp["plate_bottom_x_mm"][i]], [g["swing_pivot_mm"][1], rp["plate_bottom_z_mm"][i]], color=RED, lw=2.0)
        ax.axhline(g["discharge_z_mm"], color=GREY, lw=0.8, ls=":")
        ax.set_xlim(-20, 120)
        ax.set_ylim(-60, 340)
        ax.set_aspect("equal")
        ax.set_xlabel("x across the chamber (mm)", fontsize=7.5)
        if n == 0:
            ax.set_ylabel("z up (mm)", fontsize=7.5)
        ax.set_title(f"({'abc'[n]}) {p['id'].replace('-', '/')} mm, stroke {int(stroke[i])}, {len(x)} spheres", fontsize=7.4)
        _clean(ax)
    _save(fig, "fig-dem-frame.pdf")


def fig_dem_overlap() -> None:
    """How far a sphere must be pressed to break, with each contact: (a) the overlap over the radius at which the median sphere of a
    size holds its fracture energy between two plates and between two equal spheres; (b) the overlaps the paper's single-particle
    tests reached at their breakage force, per size class. From the installed package; skipped when it is not importable."""
    try:
        from crushdem.breakage import median_fracture_energy
        from crushdem.cases import barrios2020 as case
        from crushdem.core.materials import effective_modulus
    except ImportError as exc:
        print(f"crushdem is not importable ({exc}): fig-dem-overlap is not regenerated")
        return
    dig = case.load_digitised()
    first = case.SETTINGS["single_particle"]
    limit = first.overlap_ladder[0]
    sizes = np.geomspace(4.0, 63.0, 80)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.0))
    fail = {}
    for route, col, name in (("table3", GREY, "tabulated moduli (Table 3)"), ("fig6a", ORANGE, "single-particle curve (Fig. 6a)")):
        tab = case.contact_table(route, dig)
        ore_m, steel_m = tab.materials
        ore, _ = case.paper_ore("A", seed=1, route=route)
        rho = ore_m.density
        e50 = np.array([float(median_fracture_energy(dm / 1000.0, ore)) for dm in sizes])
        wall = (e50 * 5.0 * np.pi * rho / (4.0 * float(tab.energy_share[0][1]) * effective_modulus(ore_m, steel_m))) ** 0.4
        pair = (e50 * 5.0 * np.pi * rho * np.sqrt(2.0) / (4.0 * float(tab.energy_share[0][0]) * effective_modulus(ore_m, ore_m))) ** 0.4
        a1.plot(sizes, wall, color=col, lw=1.5, label=f"{name}, between two plates")
        a1.plot(sizes, pair, color=col, lw=1.2, ls="--", label=f"{name}, between two spheres")
        fo = case.tests_failure_overlap(route, dig)
        fail[route] = fo["value"]
        e_star = fo["e_star_pa"]
        for j, cls in enumerate(case.SIZE_CLASS_MEAN_M):
            r = 0.5 * case.SIZE_CLASS_MEAN_M[cls]
            f = np.sort(np.asarray(dig["_classes"]["A"][cls]["force_n"], dtype=float))
            ov = (3.0 * f / (4.0 * e_star * np.sqrt(r))) ** (2.0 / 3.0) / r
            a2.plot(ov, (np.arange(len(ov)) + 0.5) / len(ov), color=col, lw=1.2, ls=("-", "--", ":")[j],
                    label=f"{name.split(' (')[0]}: {cls} mm")
    from matplotlib.ticker import NullFormatter

    def plain_log(axis, ticks) -> None:
        """A logarithmic axis with a few ticks written as plain numbers (no powers of ten, no minor labels to collide)."""
        axis.set_ticks(ticks)
        axis.set_ticklabels([f"{t:g}" for t in ticks])
        axis.set_minor_formatter(NullFormatter())

    for ax in (a1, a2):
        _clean(ax)
    a1.axhline(limit, color=INK, lw=0.9, ls="-.")
    a1.annotate(f"overlap limit of a run, {limit:g}", (63.0, limit), xytext=(0, 3), textcoords="offset points", fontsize=6.6, ha="right")
    a1.axhline(fail["fig6a"], color=ORANGE, lw=0.8, ls=":")
    a1.annotate(f"failure overlap, {fail['fig6a']:.3f}", (63.0, fail["fig6a"]), xytext=(0, -9), textcoords="offset points", fontsize=6.6, ha="right", color=ORANGE)
    a1.set_xscale("log")
    a1.set_yscale("log")
    plain_log(a1.xaxis, [4, 6, 10, 20, 30, 60])
    plain_log(a1.yaxis, [0.02, 0.05, 0.1, 0.2, 0.3, 0.5])
    a1.set_xlabel("sphere diameter (mm)", fontsize=7.5)
    a1.set_ylabel("overlap over the radius\nat the median fracture energy", fontsize=7.2)
    a1.set_title("(a) overlap at which the median sphere breaks", fontsize=8.0)
    a1.legend(fontsize=6.0, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=1)
    a2.axvline(limit, color=INK, lw=0.9, ls="-.")
    a2.axvline(fail["fig6a"], color=ORANGE, lw=0.8, ls=":")
    a2.axvline(fail["table3"], color=GREY, lw=0.8, ls=":")
    a2.annotate(f"{fail['fig6a']:.3f}", (fail["fig6a"], 0.02), xytext=(-2, 0), textcoords="offset points", fontsize=6.4, ha="right", color=ORANGE)
    a2.annotate(f"limit {limit:g}", (limit, 0.10), xytext=(2, 0), textcoords="offset points", fontsize=6.4, ha="left")
    a2.annotate(f"{fail['table3']:.2f}", (fail["table3"], 0.02), xytext=(-2, 0), textcoords="offset points", fontsize=6.4, ha="right", color=GREY)
    a2.set_xscale("log")
    plain_log(a2.xaxis, [0.002, 0.01, 0.05, 0.2, 1])
    a2.set_xlabel("overlap over the radius at the measured breakage force", fontsize=7.2)
    a2.set_ylabel("fraction of the 30 tests of a class", fontsize=7.2)
    a2.set_title("(b) the 90 single-particle tests, with each contact", fontsize=8.0)
    a2.legend(fontsize=6.0, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=2)
    _save(fig, "fig-dem-overlap.pdf")
    print(f"dem overlap: failure overlap {fail['fig6a']:.4f} (Fig. 6a contact), {fail['table3']:.4f} (Table 3 contact)")


def fig_dem_confined() -> None:
    """A piece larger than the gap between two closing plates, placed in two ways (a drawing with the numbers of its own geometry,
    not a run): a sequential relaxation leaves it clear of one plate and overlapping the other by the whole excess; the balanced
    relaxation leaves half the excess on each plate, 2^(3/2) times less Hertz energy."""
    r_piece, gap = 9.0, 15.0                                               # mm: a piece of 18 mm in a gap of 15 mm
    excess = 2.0 * r_piece - gap
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.6), gridspec_kw={"width_ratios": [1.0, 1.0, 1.15]})
    for ax, (title, centre) in zip(axes[:2], (("(a) pushes applied one after another", r_piece), ("(b) pushes summed, half applied", 0.5 * gap))):
        ax.add_patch(plt.Rectangle((-3.0, -14.0), 3.0, 28.0, color=INK))
        ax.add_patch(plt.Rectangle((gap, -14.0), 3.0, 28.0, color=RED))
        ax.add_patch(plt.Circle((centre, 0.0), r_piece, fc="#d9c7a8", ec="#7a6a50", lw=0.8, alpha=0.9))
        left, right = max(0.0, r_piece - centre), max(0.0, centre + r_piece - gap)
        ax.annotate(f"overlap {left:.1f} mm", (0.0, -11.5), xytext=(0.6, -12.6), fontsize=6.4, ha="left")
        ax.annotate(f"overlap {right:.1f} mm", (gap, 11.5), xytext=(gap - 0.6, 11.6), fontsize=6.4, ha="right")
        ax.set_xlim(-4.0, gap + 4.0)
        ax.set_ylim(-14.5, 14.5)
        ax.set_aspect("equal")
        ax.set_xticks([0.0, gap])
        ax.set_xticklabels(["fixed plate", "swing plate"], fontsize=6.6)
        ax.set_yticks([])
        ax.set_title(title, fontsize=7.6)
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
    energy = lambda deltas: sum(dl ** 2.5 for dl in deltas)                # noqa: E731  Hertz: proportional to overlap^(5/2) per contact
    seq, bal = energy([excess]), energy([0.5 * excess, 0.5 * excess])
    ax = axes[2]
    ax.bar([0, 1], [seq / bal, 1.0], color=[GREY, ORANGE], width=0.55)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["one after\nanother", "summed,\nhalf applied"], fontsize=6.8)
    ax.set_ylabel("elastic energy held (balanced = 1)", fontsize=7.0)
    ax.annotate(f"$2^{{3/2}}$ = {seq / bal:.2f}", (0, seq / bal), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=7.0)
    ax.set_ylim(0.0, 1.18 * seq / bal)
    ax.set_title("(c) energy of the two placements", fontsize=7.6)
    _clean(ax)
    _save(fig, "fig-dem-confined.pdf")


STUDY_RECORD = HERE.parent / "data" / "crushdem-jaw-study.json"
STUDY_CASES = (("contact", "the contact alone", GREY, "v"), ("single_particle", "the product's case", ORANGE, "o"),
               ("open_side_from_product", "second case (calibration of the open side)", GREEN, "D"),
               ("nip_15", "nip angle 15 degrees", PURPLE, "<"), ("nip_25", "nip angle 25 degrees", PURPLE, ">"))


def fig_dem_study() -> None:
    """The study of the package, one factor at a time: (a) the mass discharged per stroke, (b) the net power and (c) the energy per
    kilogram of every run of the record, by feed class, against the measurement with its band. A run without a steady window has
    no mark in (b) and (c); the mass per stroke is the mass passed at the run's last discharge over the strokes up to it. Skipped
    when the copy of the record is absent."""
    if not STUDY_RECORD.is_file():
        print(f"{STUDY_RECORD.name} is not beside the report: fig-dem-study is not regenerated")
        return
    rec = _json(STUDY_RECORD)
    feeds = [f for f in ("63/52", "31.5/26.5", "16/13.2") if f in rec["measured"]]
    freq = 6.0
    bands = rec["bands"]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 3.0))
    handles: dict[str, object] = {}
    offsets = {c: (i - 2) * 0.15 for i, (c, *_rest) in enumerate(STUDY_CASES)}
    for i, f in enumerate(feeds):
        m = rec["measured"][f]
        q_m, p_m = m["throughput_kg_h"], 1e3 * m["net_power_kw"]
        for ax, val, band in ((axes[0], q_m / (3600.0 * freq), bands["throughput_relative"]), (axes[1], p_m, bands["net_power_relative"]),
                              (axes[2], 3600.0 * p_m / q_m, None)):
            if band is not None:
                handles.setdefault("band around the measurement", ax.add_patch(plt.Rectangle((i - 0.42, val * (1 - band)), 0.84, 2 * val * band, color=GREY, alpha=0.25, lw=0)))
            handles.setdefault("measured", ax.plot([i - 0.42, i + 0.42], [val, val], color=INK, lw=1.6)[0])
    for r in rec["runs"]:
        spec = next((c for c in STUDY_CASES if c[0] == r["case"]), None)
        if spec is None or r["feed_class"] not in feeds:
            continue
        _, name, col, mk = spec
        x = feeds.index(r["feed_class"]) + offsets[r["case"]] + 0.05 * (r["seed"] - 1)
        a = r["analysis"] or {}
        done = r["status"] == "complete"
        style = dict(color=col, mfc=col if done else "white", ms=4.2, ls="none")
        label = name + ("" if done else ", run that did not complete (hollow)")
        last = r["last_discharge_stroke"]  # a run that stalls strokes on with nothing passing: those strokes are not counted
        if last:
            handles.setdefault(label, axes[0].plot([x], [r["series"][last - 1]["passed_kg"] / last], mk, **style)[0])
        if a.get("mean_swing_plate_power_w") is not None:
            se = a.get("swing_plate_power_standard_error_w") or 0.0
            axes[1].errorbar([x], [a["mean_swing_plate_power_w"]], yerr=[se], fmt=mk, capsize=2.0, **style)
        if a.get("specific_energy_window_j_kg") is not None:
            axes[2].plot([x], [a["specific_energy_window_j_kg"]], mk, **style)
    for ax, ylab, title in ((axes[0], "mass discharged per stroke (kg)", "(a) discharge per stroke, to the last discharge"),
                            (axes[1], "net power in the window (W)", "(b) net power"), (axes[2], "energy per kilogram (J/kg)", "(c) specific energy")):
        ax.set_xticks(range(len(feeds)))
        ax.set_xticklabels(feeds, fontsize=7)
        ax.set_xlabel("feed class (mm)", fontsize=7.5)
        ax.set_ylabel(ylab, fontsize=7.3)
        ax.set_title(title, fontsize=7.8)
        ax.set_xlim(-0.6, len(feeds) - 0.4)
        ax.set_ylim(bottom=0.0)
        _clean(ax)
    fig.legend(list(handles.values()), list(handles.keys()), fontsize=6.3, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 0.03), ncol=3)
    fig.tight_layout()
    _save(fig, "fig-dem-study.pdf")


FEED_RECORD = HERE.parent / "data" / "crushdem-jaw-study-feed.json"
FEED_CASES = (("fed_at_once", "fed at once", RED, "s"), ("single_particle", "by level, top of the plates (the product's case)", ORANGE, "o"),
              ("two_thirds_full", "by level, two thirds of the height", BLUE, "^"), ("contact", "the contact alone", GREY, "v"),
              ("open_side_from_product", "second case (open side)", GREEN, "D"),
              ("fed_at_measured_rate", "third case (released at the measured throughput)", PURPLE, "P"),
              ("nip_15", "nip angle 15 degrees", "#8c564b", ">"), ("nip_25", "nip angle 25 degrees", "#2a9db0", "<"))


def fig_dem_feed_study() -> None:
    """The study of the feed (crushdem 0.8.0), every run of its record by feed class: (a) the window throughput with the measured
    throughput and its band, (b) the energy per kilogram of the window with the measured one (the net power over the throughput
    of the measurement). A run that did not complete is hollow; the seeds of one case at one feed stand side by side. Skipped when
    the copy of the record is absent."""
    if not FEED_RECORD.is_file():
        print(f"{FEED_RECORD.name} is not beside the report: fig-dem-feed-study is not regenerated")
        return
    rec = _json(FEED_RECORD)
    feeds = [f for f in ("63/52", "31.5/26.5", "16/13.2") if f in rec["measured"]]
    band = rec["bands"]["throughput_relative"]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4))
    handles: dict[str, object] = {}
    for i, f in enumerate(feeds):
        m = rec["measured"][f]
        q_m = m["throughput_kg_h"]
        e_m = 3600.0 * 1e3 * m["net_power_kw"] / q_m
        handles.setdefault("band of the throughput around the measurement", axes[0].add_patch(
            plt.Rectangle((i - 0.42, q_m * (1 - band)), 0.84, 2 * q_m * band, color=GREY, alpha=0.25, lw=0)))
        handles.setdefault("measured", axes[0].plot([i - 0.42, i + 0.42], [q_m, q_m], color=INK, lw=1.6)[0])
        axes[1].plot([i - 0.42, i + 0.42], [e_m, e_m], color=INK, lw=1.6)
    width = 0.84 / len(FEED_CASES)
    for r in rec["runs"]:
        spec = next((c for c in FEED_CASES if c[0] == r["case"]), None)
        if spec is None or r["feed_class"] not in feeds:
            continue
        k = [c[0] for c in FEED_CASES].index(r["case"])
        _, name, col, mk = spec
        x = feeds.index(r["feed_class"]) - 0.42 + width * (k + 0.5) + 0.012 * (r["seed"] - 3)
        a = r["analysis"] or {}
        done = r["status"] == "complete"
        style = dict(color=col, mfc=col if done else "white", ms=5.2, mew=1.1, ls="none")
        if a.get("throughput_kg_h") is not None:
            handles.setdefault(name, axes[0].plot([x], [a["throughput_kg_h"]], mk, **style)[0])
        if a.get("specific_energy_window_j_kg") is not None:
            axes[1].plot([x], [a["specific_energy_window_j_kg"]], mk, **style)
    handles["a run that did not complete (hollow)"] = plt.Line2D([], [], marker="o", color=INK, mfc="white", mew=1.1, ls="none", ms=5.2)
    for ax, ylab, title in ((axes[0], "throughput of the window (kg/h)", "(a) throughput"), (axes[1], "energy per kilogram of the window (J/kg)", "(b) energy per kilogram")):
        ax.set_xticks(range(len(feeds)))
        ax.set_xticklabels(feeds, fontsize=7)
        ax.set_xlabel("feed class (mm)", fontsize=7.5)
        ax.set_ylabel(ylab, fontsize=7.5)
        ax.set_title(title, fontsize=8.0)
        ax.set_xlim(-0.6, len(feeds) - 0.4)
        ax.set_ylim(bottom=0.0)
        _clean(ax)
    fig.legend(list(handles.values()), list(handles.keys()), fontsize=6.3, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 0.03), ncol=3)
    fig.tight_layout()
    _save(fig, "fig-dem-feed-study.pdf")


HELD_FACE = {"hopper": "#d9c7a8", "throat": "#e39a6b", "chamber": "#8fb3d1"}   # where a held sphere stands against the pivot
HELD_WORD = {"hopper": "wholly above the pivot (hopper)", "throat": "across the pivot's height (throat)", "chamber": "wholly below the pivot (chamber)"}


def fig_dem_held() -> None:
    """Where the spheres of the runs that did not complete are, from the held entries of the study record: for each measured run
    the section of the jaw (x across the opening, z up) above the plan of its hopper (x across, y along the width), with every
    sphere held drawn at its diameter. The walls are those of the record: the fixed plate is x = 0 by the record's axes, the
    hopper's back wall and the cheeks stand where a sphere's position, radius and gap to them put them, the pivot of the swing
    plate is the entry's, and the closed swing plate runs from the closed side (the open side less the throw of the settings) to
    the pivot. Skipped when the copy of the record is absent or holds no such entry."""
    if not STUDY_RECORD.is_file():
        print(f"{STUDY_RECORD.name} is not beside the report: fig-dem-held is not regenerated")
        return
    rec = _json(STUDY_RECORD)
    held = [h for h in rec.get("held", []) if h["spheres"]][:3]
    if not held:
        print("fig-dem-held: the study record holds no measured sphere; the figure is not written")
        return

    def wall(h: dict, name: str, of) -> float | None:
        """Where the wall ``name`` stands, from the first sphere in front of it: ``of(sphere, gap)``."""
        return next((of(s, s["gaps_mm"][name]) for s in h["spheres"] if s["gaps_mm"].get(name) is not None), None)

    fig, axes = plt.subplots(2, len(held), figsize=(2.55 * len(held) + 0.5, 5.6), squeeze=False, gridspec_kw={"height_ratios": [2.4, 1.0]})
    for n, h in enumerate(held):
        st = rec["settings"][h["case"]]
        css = st["open_side_mm"] - 1e3 * st["throw_m"]
        pivot_z = h["pivot_z_mm"]
        pivot_x = css + pivot_z * float(np.tan(np.radians(st["nip_angle_deg"])))
        back = wall(h, "hopper_back", lambda s, g: s["x_mm"] + 0.5 * s["diameter_mm"] + g)
        left = wall(h, "cheek_left", lambda s, g: s["y_mm"] - 0.5 * s["diameter_mm"] - g)
        right = wall(h, "cheek_right", lambda s, g: s["y_mm"] + 0.5 * s["diameter_mm"] + g)
        top = max(s["z_mm"] + 0.5 * s["diameter_mm"] for e in held for s in e["spheres"]) + 40.0   # one height scale for every run
        sec, plan = axes[0][n], axes[1][n]
        sec.plot([0, 0], [0, top], color=INK, lw=2.0)
        sec.plot([css, pivot_x], [0, pivot_z], color=RED, lw=2.0)
        if back is not None:
            sec.plot([back, back], [pivot_z, top], color=INK, lw=2.0)
        sec.axhline(pivot_z, color=GREY, lw=0.8, ls=":")
        sec.text(pivot_x + 6, pivot_z - 14, "pivot", fontsize=6.3, color=GREY)
        for s in h["spheres"]:
            face = HELD_FACE[s["region"]]
            sec.add_patch(plt.Circle((s["x_mm"], s["z_mm"]), 0.5 * s["diameter_mm"], fc=face, ec="#7a6a50", lw=0.5, alpha=0.9))
            plan.add_patch(plt.Circle((s["x_mm"], s["y_mm"]), 0.5 * s["diameter_mm"], fc=face, ec="#7a6a50", lw=0.5, alpha=0.9))
            if len(h["spheres"]) <= 5:                                   # a plan of many spheres one over another carries no labels
                plan.text(s["x_mm"], s["y_mm"], f"{s['diameter_mm']:.0f}", fontsize=5.8, ha="center", va="center", color=INK)
        sec.set_xlim(-25, 150)
        sec.set_ylim(-20, top + 10)
        sec.set_aspect("equal")
        sec.set_xlabel("x across the opening (mm)", fontsize=7.2)
        sec.set_title(f"({'abc'[n]}) {h['case'].replace('_', ' ')}, {h['feed_class']} mm, seed {h['seed']}:\n{h['n_held']} spheres at stroke {h['stroke']}", fontsize=6.9)
        if back is not None and left is not None and right is not None:
            plan.add_patch(plt.Rectangle((0, left), back, right - left, fill=False, ec=INK, lw=1.6))
            plan.set_ylim(left - 12, right + 12)
        plan.set_xlim(-25, 150)
        plan.set_aspect("equal")
        plan.set_xlabel("x across the opening (mm)", fontsize=7.2)
        if n == 0:
            sec.set_ylabel("z up (mm)", fontsize=7.2)
            plan.set_ylabel("y along the width (mm)", fontsize=7.2)
        _clean(sec)
        _clean(plan)
    present = [k for k in HELD_FACE if any(s["region"] == k for h in held for s in h["spheres"])]
    fig.legend([plt.Circle((0, 0), 1, fc=HELD_FACE[k], ec="#7a6a50", lw=0.5) for k in present], [HELD_WORD[k] for k in present],
               fontsize=6.5, frameon=False, loc="upper center", ncol=len(present), bbox_to_anchor=(0.5, 0.0))   # under the panels
    _save(fig, "fig-dem-held.pdf")


if __name__ == "__main__":
    fig_dataflow()
    fig_physics()
    fig_chamber()
    fig_sweeps()
    fig_surveys()
    fig_power_parity()
    fig_loo()
    fig_bands()
    fig_morrell()
    fig_contraction()
    fig_surrogate()
    fig_drift()
    fig_drift_response()
    fig_replacement()
    fig_labjaw()
    fig_dem_points()
    fig_dem_products()
    fig_dem_series()
    fig_dem_frame()
    fig_dem_overlap()
    fig_dem_confined()
    fig_dem_study()
    fig_dem_feed_study()
    fig_dem_held()
    print("figures written to", HERE)
