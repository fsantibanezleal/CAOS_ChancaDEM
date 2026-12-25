#!/usr/bin/env python3
"""The laboratory jaw in the chamber its paper draws, for the technical report (CAOS_ChancaDEM#197): the measures of the drawing, the sets of runs, their readings, where their energy goes and the least
energy the breakage law asks for, so that no number of those sections is typed.

Reads
  the installed package crushdem (0.12.0 or later)                       the drawn measures and the machine built from them; the measured feeds
  data/examples/drawn-chamber/runs.json                                  one compact record of every stored run: how it ended, its throughput and net power over the whole run and to its last passage, its
                                                                         product and, where it was kept, its energy account (run.py drawn-chamber --collect)
  data/examples/drawn-chamber/least-energy.json                          written by measure_least_energy.py, with --over for the harder blows

Which runs count, by which figures, their means and the geometry are those of pipeline/dem/drawn_chamber.py, from which the product's own document is built.

Writes
  tex/tables/numbers-drawn-chamber.tex     the macros \\dc<Quantity>, \\ts<Quantity> and \\le<Quantity> the text cites
  tex/tables/tab-drawn-chamber.tex         the drawn measures and what follows from them, with the flat chamber beside
  tex/tables/tab-drawn-sets.tex            the sets of runs: what they share and what they change
  tex/tables/tab-ts-runs.tex               the paper's replacement model in the chamber of two flat plates
  tex/tables/tab-drawn-levels.tex          every level of the friction, with how its run ended
  tex/tables/tab-drawn-means.tex           the feeds at each fitted friction: means over the seeds that count
  tex/tables/tab-drawn-energy.tex          where the energy of the corrected runs goes, per kilogram passed
  tex/tables/tab-least-energy.tex          the least energy of two breakage laws
  figures/fig-drawn-chamber.pdf            the two chambers, open and closed, with a sphere of each feed
  figures/fig-drawn-ratios.pdf             throughput and net power over the measured ones, run by run
  figures/fig-drawn-energy.pdf             the energy per kilogram of the three feeds: measured, simulated, spent on breaks, and the least of the law

Run:  python manuscripts/comminution-studio/figures/make_drawn_chamber.py     (any working directory; numpy and matplotlib)
"""
from __future__ import annotations

import json
import math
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

from pipeline.dem import drawn_chamber as dc  # noqa: E402
from pipeline.dem.drawn_chamber import FEEDS, FLAT_NIP_DEG, MIDDLE_MM, P_BOX, T_BOX, energies, ended, entry, friction, geometry, largest_gap, law, load, means, measured, plates, ratios  # noqa: E402

ME = "make_drawn_chamber.py"
RUNS, LEAST = dc.FOLDER / dc.RUNS_NAME, dc.FOLDER / dc.LEAST_NAME
STEM = {"63/52": "Coarse", "31.5/26.5": "Mid", "16/13.2": "Fine"}
#: the sets, in the order they were made: its name in the record, and the words of the table
SETS = (
    ("published_model", "The paper's replacement model", "flat", r"$0.20$", "constant torque", "by level", "before"),
    ("paper_friction", "The paper's friction", "drawn, grooved and smooth", r"$0.20$", "constant torque", "by level", "before"),
    ("friction_from_middle_feed", "Friction fitted on the middle feed", "drawn, grooved", r"$0.30$ to $0.60$", "spring", "by level", "before"),
    ("friction_from_coarse_feed", "Friction fitted on the coarse feed", "drawn, grooved", r"$0.35$ to $0.63$", "spring", "by place", "before"),
    ("corrected", "The same, corrected, with the account", "drawn, grooved", r"$0.60$ and $0.35$", "spring", "by place", "after"),
)
LAW_WORDS = {"energy": "energy", "force_threshold_set": "paper's set"}
INK, GRID = "#1a1a2e", "#d8d8e0"
BLUE, ORANGE, GREEN, GOLD, GREY = "#257de0", "#f47230", "#00b894", "#f2a600", "#8c8c9a"


# ------------------------------------------------------------------------------------------------------------------------
# the chamber
# ------------------------------------------------------------------------------------------------------------------------
def tab_chamber(g: dict) -> str:
    m = g["m"]
    rows = [
        ["Lean of the fixed plate", f"${m['fixed_lean_deg']:.1f}^{{\\circ}}$ under the chamber", "vertical", "Fig.~3"],
        ["Lean of the swing plate, open", f"${m['swing_lean_deg']:.1f}^{{\\circ}}$", f"${FLAT_NIP_DEG:.0f}^{{\\circ}}$ closed", "Fig.~3"],
        ["Its flat face, down to a knee", f"${1e3 * m['swing_face_m']:.0f}$ mm", "the whole plate", "Figs.~3 and 8b"],
        ["The arc below the knee", f"${1e3 * m['arc_radius_m']:.0f}$ mm radius over ${m['arc_span_deg']:.1f}^{{\\circ}}$", "none", "Fig.~8b"],
        ["Pivot, behind and above the knee, open", f"${1e3 * m['pivot_from_knee_m'][0]:.0f}$ and ${1e3 * m['pivot_from_knee_m'][1]:.0f}$ mm", "upper edge of the plate", "Fig.~3"],
        ["Grooves across the width", "six on each plate", "none", "Figs.~8b and 9"],
        ["Their depth at the top, and length", f"${1e3 * m['groove_depth_m']:.0f}$ and ${1e3 * m['groove_length_m']:.0f}$ mm", "none", "Figs.~3 and 8b"],
        [r"\midrule Angle between the plates, open and closed", f"${g['open_deg']:.1f}^{{\\circ}}$ and ${g['closed_deg']:.1f}^{{\\circ}}$", f"${FLAT_NIP_DEG:.0f}^{{\\circ}}$ closed", "derived"],
        ["Height of the plates", f"${g['height_mm']:.1f}$ mm", "$226.7$ mm", "derived"],
        ["Feed opening (the paper prints 90 mm)", f"${g['feed_mm']:.1f}$ mm", "$90$ mm", "derived"],
        ["Turn of the swing plate", f"${g['turn_deg']:.2f}^{{\\circ}}$", "$2.51^{\\circ}$", "derived"],
        ["Smallest horizontal opening, open and closed", f"${g['horizontal_open']:.1f}$ and ${g['horizontal_closed']:.1f}$ mm", "$17.5$ and $7.5$ mm", "derived"],
        ["Largest sphere that passes, open and closed", f"${g['gap_open']:.1f}$ and ${g['gap_closed']:.1f}$ mm", "$17.5$ and $7.5$ mm", "derived"],
    ]
    return mt.tabular("@{}l l l l@{}", ["Measure", "Drawn chamber", "Two flat plates", "Read on"], rows)


def resting_flat(opened: np.ndarray, d: float) -> tuple[float, float]:
    """The centre of a sphere of ``d`` that touches a vertical fixed plate at zero and the straight swing plate."""
    (x1, z1), (x0, z0) = opened
    lean = math.atan((x1 - x0) / (z1 - z0))
    return d / 2, z0 + (d / 2 * (1 + math.cos(lean)) - x0 * math.cos(lean)) / math.sin(lean)


def draw_chambers(g: dict) -> None:
    """The section of both chambers on one scale. A sphere of the middle size of each feed is drawn where it touches the two open plates."""
    plt.rcParams.update({"font.family": "serif", "font.size": 9.0, "axes.edgecolor": INK, "axes.labelcolor": INK, "text.color": INK, "xtick.color": INK, "ytick.color": INK, "axes.linewidth": 0.8, "pdf.fonttype": 42})
    fig, axes = plt.subplots(1, 2, figsize=(5.6, 4.3), sharey=True, gridspec_kw={"wspace": 0.12})
    lines = dc.outlines(g)
    for ax, title, which in ((axes[0], "two flat plates (assumed)", "flat"), (axes[1], "the chamber the paper draws", "drawn")):
        fixed, opened, closed = (np.array(lines[which][k]) for k in ("fixed", "swing_open", "swing_closed"))
        ax.plot(*fixed.T, color=INK, lw=2.0, solid_capstyle="butt")
        ax.plot(*opened.T, color=BLUE, lw=2.0, label="swing plate, open")
        ax.plot(*closed.T, color=ORANGE, lw=1.4, ls=(0, (5, 2)), label="swing plate, closed")
        for d in MIDDLE_MM.values():
            centre = resting_flat(opened, d) if which == "flat" else (lambda q: (q["x_mm"], q["z_mm"]))(dc.resting(g, d))
            if centre[1] < 0:                                          # smaller than the open side: it falls through
                continue
            ax.add_patch(plt.Circle(centre, d / 2, facecolor="#eceff4", edgecolor=GREY, lw=0.9))
            ax.text(*centre, f"{d:g}" if d > 20 else "", ha="center", va="center", fontsize=7.5)
        ax.set_title(title, fontsize=9, loc="left")
        ax.set_aspect("equal")
        ax.set_xlabel("across the chamber (mm)")
        ax.set_xlim(-75, 125)
        ax.grid(True, color=GRID, linewidth=0.5)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].set_ylabel("height above the lower edge (mm)")
    axes[1].legend(loc="upper center", bbox_to_anchor=(-0.05, -0.17), ncol=2, frameon=False, fontsize=8)
    fig.savefig(HERE / "fig-drawn-chamber.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    plt.close(fig)


# ------------------------------------------------------------------------------------------------------------------------
# the runs
# ------------------------------------------------------------------------------------------------------------------------
def tab_sets(runs: list[dict]) -> str:
    rows = []
    for unit, words, chamber, mu, rolling, feed, package in SETS:
        mine = [r for r in runs if r["set"] == unit]
        rows.append([words, chamber, mu, rolling, feed, package, f"${len(mine)}$", f"${sum(entry(r) is not None for r in mine)}$"])
    return mt.tabular(r"@{}L{0.24\textwidth} L{0.12\textwidth} l l l l r r@{}", ["Set", "Chamber", "Friction", "Rolling law", "Feed kept", "Correction", "Runs", "Count"], rows)


THRESHOLD = (("Table", r"Table~3, throw $10$ mm", "published_replacement", 0.010), ("Weak", "the same, fragments weakened", "published_replacement_weak", 0.010),
             ("Short", r"Table~3, throw $5.7$ mm", "published_replacement", 0.0057), ("Stiff", r"Fig.~6a, throw $10$ mm", "published_replacement_fig6a", 0.010))


def threshold_runs(runs: list[dict]) -> dict[tuple[str, str], dict]:
    """Per kind and feed of the paper's replacement model in the flat chamber, the run that completed, or the one with the largest overlap limit."""
    out = {}
    for stem, _, name, throw in THRESHOLD:
        for f in FEEDS:
            mine = [r for r in runs if r["set"] == "published_model" and r["feed_class"] == f and r["settings"]["name"] == name and abs(r["settings"]["throw_m"] - throw) < 1e-6]
            out[stem, f] = max(mine, key=lambda x: (x["status"] == "complete", x["overlap_limit"]))
    return out


def refused(r: dict) -> float:
    """The share of the breaks that were refused, their fragments finding no place, and tried again [percent]."""
    return 100 * r["refused"] / max(r["refused"] + r["breaks"], 1)


def tab_threshold(runs: list[dict]) -> str:
    """The runs of the paper's replacement model in the flat chamber that ended: one row per contact, throw and contact between fragments."""
    at = threshold_runs(runs)
    rows = []
    for stem, words, *_ in THRESHOLD:
        row = [words]
        for f in FEEDS:
            r = at[stem, f]
            q = ratios(r)
            row += [mt.DASH, mt.DASH, mt.DASH] if q is None else [f"${q['T']:.2f}$", f"${q['P']:.2f}$", f"${refused(r):.0f}$"]
        rows.append(row)
    groups = "".join(rf" & \multicolumn{{3}}{{c}}{{{f} mm}}" for f in FEEDS) + r" \\ " + "".join(rf"\cmidrule(lr){{{2 + 3 * i}-{4 + 3 * i}}}" for i in range(3))
    return mt.tabular("@{}l " + "r r r " * 3 + "@{}", ["Contact and throw", *([r"$T$", r"$P$", r"ref."] * 3)], rows, groups)


def tab_levels(runs: list[dict]) -> str:
    rows, last = [], None
    order = {u: i for i, (u, *_) in enumerate(SETS)}
    mine = [r for r in runs if r["set"] in ("paper_friction", "friction_from_middle_feed", "friction_from_coarse_feed") and r["seed"] == 1]
    for r in sorted(mine, key=lambda x: (order[x["set"]], law(x), FEEDS.index(x["feed_class"]), plates(x) == "smooth", friction(x))):
        q = ratios(r)
        first = r["set"] != last
        words = next(w for u, w, *_ in SETS if u == r["set"])
        rows.append([(r"\midrule " if first and last else "") + (words if first else ""), r["feed_class"], LAW_WORDS[law(r)] + (", smooth" if plates(r) == "smooth" else ""), f"${friction(r):.2f}$", ended(r), f"${r['strokes']}$", f"${r['held']}$",
                     f"${r['waiting_kg']:.1f}$", mt.DASH if q is None else f"${q['T']:.2f}$", mt.DASH if q is None else f"${q['P']:.2f}$"])
        last = r["set"]
    return mt.tabular(r"@{}L{0.2\textwidth} l l r l r r r r r@{}", ["Set", "Feed (mm)", "Law, plates", "Friction", "Ended", "Strokes", "Held", "Waiting (kg)", "$T$", "$P$"], rows)


FITTED_WORDS = {"friction_from_middle_feed": "fitted on the middle feed", "friction_from_coarse_feed": "fitted on the coarse feed", "corrected": "the same, corrected"}


def tab_means(rows: list[dict]) -> str:
    body, last = [], None
    for r in rows:
        first = r["set"] != last
        cells = [mt.DASH] * 5 + ["no mean"] if "T" not in r else [f"${r['T']:.2f}$", f"${r['P']:.2f}$", f"${r['P'] / r['T']:.2f}$", f"${r['P80']:.2f}$", f"${r['gap']:+.1f}$", "inside" if r["inside"] else "outside"]
        body.append([(r"\midrule " if first and last else "") + (f"${r['mu']:.2f}$, {FITTED_WORDS[r['set']]}" if first else ""), r["feed"], f"${r['counted']}$ of ${r['runs']}$", *cells])
        last = r["set"]
    return mt.tabular("@{}l l r r r r r r l@{}", ["Friction of the plates", "Feed (mm)", "Count", "$T$", "$P$", "$E$", r"$P_{80}$ (mm)", "Gap (points)", "Box"], body)


def draw_ratios(runs: list[dict]) -> None:
    """Two panels, throughput and net power over the measured ones on a logarithmic scale; every run that counts is a mark, by feed and set."""
    kinds = (("published_model", None, "paper's model, flat plates", GREY, "s"), ("paper_friction", None, "drawn, friction 0.20", GOLD, "^"), ("friction_from_middle_feed", 0.32, "drawn, 0.32", BLUE, "o"), ("corrected", 0.60, "drawn, 0.60, corrected", ORANGE, "D"))
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 3.0), sharex=True)
    for ax, key, box, name in ((axes[0], "T", T_BOX, "throughput"), (axes[1], "P", P_BOX, "net power")):
        ax.axhspan(*box, color="#e9f1fb", zorder=0)
        ax.axhline(1.0, color=INK, lw=0.9, zorder=1)
        for k, (unit, mu, words, colour, mark) in enumerate(kinds):
            for i, f in enumerate(FEEDS):
                mine = [r for r in runs if r["set"] == unit and r["feed_class"] == f and entry(r) and (mu is None or (abs(friction(r) - mu) < 1e-9 and law(r) == "energy")) and plates(r) != "smooth"]
                if unit == "published_model":
                    mine = [r for r in mine if r["settings"]["name"] == "published_replacement_weak"]
                x = i + 0.19 * (k - 1.5) + 0.035 * (np.arange(len(mine)) - (len(mine) - 1) / 2)
                ax.scatter(x, [ratios(r)[key] for r in mine], s=26, marker=mark, color=colour, edgecolor="white", linewidth=0.7, zorder=3, label=words if i == 2 else None)
        ax.set_yscale("log")
        ax.set_yticks([0.25, 0.5, 1, 2], ["0.25", "0.5", "1", "2"])
        ax.set_yticks([], minor=True)
        ax.set_ylim(0.22, 3.0)
        ax.set_xticks(range(3), FEEDS)
        ax.set_xlabel("feed (mm)")
        ax.set_title(f"{name}, simulated over measured", fontsize=9, loc="left")
        ax.grid(True, axis="y", color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=4, frameon=False, fontsize=8, handletextpad=0.3, columnspacing=1.2)
    fig.tight_layout(rect=(0, 0.08, 1, 1), w_pad=1.4)
    fig.savefig(HERE / "fig-drawn-ratios.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    plt.close(fig)


# ------------------------------------------------------------------------------------------------------------------------
# the energy
# ------------------------------------------------------------------------------------------------------------------------
PARTS = (("net", "Plates, net"), ("breaks", "Breaks"), ("rolling", "Rolling"), ("sliding", "Sliding"), ("damping", "Damping"), ("returned", "Returned"))


def tab_energy(e: dict, m: dict) -> str:
    body = [[f, f"${m[f]['E']:.0f}$", *([mt.DASH] * (len(PARTS) + 1) if f not in e else [f"${e[f]['n']}$", *(f"${e[f][k]:.0f}$" for k, _ in PARTS)])] for f in FEEDS]
    return mt.tabular("@{}l r r " + "r " * len(PARTS) + "@{}", ["Feed (mm)", "Measured", "Runs", *(w for _, w in PARTS)], body)


def tab_least(least: dict, m: dict) -> str:
    at = {(r["law"], round(r["down_to_mm"], 1), r["feed_class"]): r for r in least["least_energy"]}
    laws = list(dict.fromkeys(r["law"] for r in least["least_energy"]))
    floors = sorted({round(r["down_to_mm"], 1) for r in least["least_energy"]}, reverse=True)
    body = []
    for name in laws:
        for i, x in enumerate(floors):
            q = [at[name, x, f] for f in FEEDS]
            body.append([name if i == 0 else "", f"${x:g}$", *(f"${r['j_kg']:.0f}\\pm{max(r['se_j_kg'], 0.5):.0f}$" for r in q), f"${q[0]['j_kg'] / q[2]['j_kg']:.2f}$"])
    e = [m[f]["E"] for f in FEEDS]
    body.append([r"\midrule Measured, net", "", *(f"${v:.0f}$" for v in e), f"${e[0] / e[2]:.2f}$"])
    return mt.tabular("@{}l r r r r r@{}", ["Fracture energies from", "Down to (mm)", *(f"{f} mm" for f in FEEDS), "Coarse over fine"], body)


def draw_energy(e: dict, least: dict, m: dict) -> None:
    fig, ax = plt.subplots(figsize=(6.3, 2.9))
    law0 = least["least_energy"][0]["law"]
    floor = {r["feed_class"]: r["j_kg"] for r in least["least_energy"] if r["law"] == law0 and abs(r["down_to_mm"] - 7.5) < 1e-6}
    series = [("measured, net", INK, {f: m[f]["E"] for f in FEEDS}), ("simulated, net", BLUE, {f: v["net"] for f, v in e.items()}), ("simulated, spent on breaks", ORANGE, {f: v["breaks"] for f, v in e.items()}),
              ("least energy of the law, down to 7.5 mm", GREEN, floor)]
    for k, (words, colour, v) in enumerate(series):
        x = [i + 0.2 * (k - 1.5) for i, f in enumerate(FEEDS) if f in v]
        y = [v[f] for f in FEEDS if f in v]
        ax.bar(x, y, width=0.18, color=colour, linewidth=0, label=words, zorder=2)
        for a, b in zip(x, y):
            ax.text(a, b + 18, f"{b:.0f}", ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(range(3), [f"{f} mm" for f in FEEDS])
    ax.set_ylabel("energy per kilogram (J/kg)")
    ax.set_ylim(0, 1750)
    ax.grid(True, axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(loc="upper right", framealpha=1.0, edgecolor="white", fontsize=8)
    fig.tight_layout()
    fig.savefig(HERE / "fig-drawn-energy.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    plt.close(fig)


# ------------------------------------------------------------------------------------------------------------------------
def numbers(g: dict, runs: list[dict], rows: list[dict], e: dict, least: dict, m: dict) -> str:
    out: list[tuple[str, object]] = [
        ("dcAngleOpen", f"{g['open_deg']:.1f}"), ("dcAngleClosed", f"{g['closed_deg']:.1f}"), ("dcTurn", f"{g['turn_deg']:.2f}"), ("dcGapOpen", f"{g['gap_open']:.1f}"), ("dcGapClosed", f"{g['gap_closed']:.1f}"),
        ("dcLiftKnee", f"{g['lift_knee']:.0f}"), ("dcAcrossKnee", f"{g['across_knee']:.0f}"), ("dcHoldOpen", f"{g['hold_open']:.3f}"), ("dcHoldClosed", f"{g['hold_closed']:.3f}"), ("dcHoldFlat", f"{g['hold_flat']:.3f}"),
        ("dcGrooveOpen", f"{g['groove_open']:.3f}"), ("dcGrooveClosed", f"{g['groove_closed']:.3f}"), ("dcFaces", g["faces"])]
    drawn = [r for r in runs if r["set"] not in ("published_model",)]
    hours = [r["wall_h"] for r in drawn if entry(r) and law(r) == "energy" and r["wall_h"]]
    out += [("dcWallLow", f"{min(hours):.1f}"), ("dcWallHigh", f"{max(hours):.1f}"), ("dcRuns", len(drawn)), ("dcStoppedByRim", (mt._count_word(rim) if (rim := sum(r["status"] == "overlap_error" for r in drawn if r["set"] != "corrected")) else "no").capitalize())]
    ts = [r["wall_h"] for r in runs if r["set"] == "published_model" and entry(r)]
    out += [("tsWallLow", f"{min(ts):.1f}"), ("tsWallHigh", f"{max(ts):.1f}"), ("tsRuns", sum(r["set"] == "published_model" for r in runs)), ("tsCounted", len(ts)),
            ("tsInside", sum(T_BOX[0] <= ratios(r)["T"] <= T_BOX[1] and P_BOX[0] <= ratios(r)["P"] <= P_BOX[1] for r in runs if r["set"] == "published_model" and entry(r)))]
    for r in rows:
        stem = {"friction_from_middle_feed": "dcMid", "friction_from_coarse_feed": "dcCoarse", "corrected": "dcFixed"}[r["set"]] + STEM[r["feed"]]
        out.append((stem + "Count", r["counted"]))
        if "T" in r:
            out += [(stem + "T", f"{r['T']:.2f}"), (stem + "P", f"{r['P']:.2f}"), (stem + "E", f"{r['P'] / r['T']:.2f}"), (stem + "TWhole", f"{r['T_whole']:.2f}"), (stem + "PWhole", f"{r['P_whole']:.2f}"), (stem + "Gap", f"{r['gap']:.1f}"),
                    (stem + "Size", f"{r['P80']:.2f}"), (stem + "Top", f"{r['passing']['13.2']:.1f}"), (stem + "Six", f"{r['passing']['6.7']:.1f}")]
    for unit, stem in (("friction_from_middle_feed", "dcMid"), ("corrected", "dcFixed")):
        full = [r for r in rows if r["set"] == unit and "T" in r]
        if len(full) == 3:
            out += [(stem + "LogT", f"{np.mean([abs(math.log(r['T'])) for r in full]):.3f}"), (stem + "LogP", f"{np.mean([abs(math.log(r['P'])) for r in full]):.3f}")]
    pairs = []
    for new in (r for r in runs if r["set"] == "corrected" and entry(r)):
        old = next((r for r in runs if r["set"] == "friction_from_coarse_feed" and (r["feed_class"], r["seed"], friction(r)) == (new["feed_class"], new["seed"], friction(new)) and entry(r)), None)
        if old:
            pairs.append((math.log(ratios(new)["T"] / ratios(old)["T"]), math.log(ratios(new)["P"] / ratios(old)["P"])))
    out.append(("dcPairs", mt._count_word(len(pairs)) if pairs else "no"))
    if pairs:
        out += [("dcPairT", f"{math.exp(np.mean([p[0] for p in pairs])):.2f}"), ("dcPairP", f"{math.exp(np.mean([p[1] for p in pairs])):.2f}")]
    for f, v in e.items():
        out += [("dcEnergy" + STEM[f] + k.capitalize(), f"{v[k]:.0f}") for k, _ in PARTS]
    if len(e) == 3:
        b = [v["breaks"] for v in e.values()]
        out += [("dcEnergyBreaksRatio", f"{max(b) / min(b):.2f}"), ("dcEnergyClosure", f"{100 * max(v['closure'] for v in e.values()):.4f}")]
    out += [(f"dcMeasured{STEM[f]}{word}", form(v)) for f in FEEDS for word, form, v in (("", "{:.0f}".format, m[f]["E"]), ("Size", "{:.2f}".format, m[f]["P80"]), ("Six", "{:.1f}".format, m[f]["passing"][6.7]))]
    for f in FEEDS:
        rest = dc.resting(g, MIDDLE_MM[f])
        out += [("dcRest" + STEM[f], f"{rest['angle_deg']:.1f}"), ("dcRestHeight" + STEM[f], f"{rest['z_mm']:.0f}"), ("dcRestHold" + STEM[f], f"{rest['holding_friction']:.2f}")]
    at = threshold_runs(runs)
    for (kind, f), r in at.items():
        if (q := ratios(r)) is not None:
            out += [(f"ts{kind}{STEM[f]}{word}", v) for word, v in (("T", f"{q['T']:.2f}"), ("P", f"{q['P']:.2f}"), ("E", f"{q['P'] / q['T']:.2f}"), ("Size", f"{r['product']['P80_mm']:.1f}"), ("Refused", f"{refused(r):.0f}"))]
    out.append(("tsTableCoarseKw", f"{ratios(at['Table', '63/52'])['P'] * m['63/52']['P']:.2f}"))
    weak = [abs(math.log(ratios(at["Weak", f])[k] / ratios(at["Table", f])[k])) for f in FEEDS for k in "TP"]
    out.append(("tsWeakMost", f"{100 * (math.exp(max(weak)) - 1):.0f}"))
    drawn_set = {(friction(r), plates(r) == "smooth"): r for r in runs if r["set"] == "friction_from_middle_feed" and law(r) != "energy"}
    out += [("tsDrawnT", f"{ratios(drawn_set[0.30, False])['T']:.2f}"), ("tsDrawnP", f"{ratios(drawn_set[0.30, False])['P']:.2f}"), ("tsDrawnSize", f"{drawn_set[0.30, False]['product']['P80_mm']:.1f}"),
            ("tsDrawnGap", f"{largest_gap(drawn_set[0.30, False], m):.0f}")]
    paper = {(r["feed_class"], plates(r) == "smooth"): r for r in runs if r["set"] == "paper_friction"}
    out += [(f"dcPaper{word}{k}", f"{ratios(paper['16/13.2', flat])[k]:.2f}") for word, flat in (("Grooved", False), ("Smooth", True)) for k in "TP"]
    out += [("dcPaperHeld" + STEM[f], mt._count_word(paper[f, False]["held"])) for f in FEEDS[:2]]
    out += [("dcCoarseTLow", f"{min(x):.2f}"), ("dcCoarseTHigh", f"{max(x):.2f}")] if (x := [ratios(r)["T"] for r in runs if r["set"] == "friction_from_coarse_feed" and r["feed_class"] == "63/52" and entry(r)]) else []
    out.append(("dcMeasuredRatio", f"{m['63/52']['E'] / m['16/13.2']['E']:.1f}"))
    gneiss = {r["feed_class"]: r["j_kg"] for r in least["least_energy"] if r["law"] == "impact tests of a gneiss" and abs(r["down_to_mm"] - 7.5) < 1e-6}
    out.append(("leGneissRatio", f"{gneiss['63/52'] / gneiss['16/13.2']:.1f}"))
    trees = {r["feed_class"]: r["trees"] for r in least["least_energy"]}
    out += [(f"leTrees{STEM[f]}", trees[f]) for f in FEEDS]
    harder = {(r["law"], r["feed_class"], r["over_needed"]): r["j_kg"] for r in least["with_harder_blows"]}
    more = [100 * (v / harder[name, f, 1.0] - 1) for (name, f, over), v in harder.items() if over > 1]
    out += [("leHarderLow", f"{min(more):.0f}"), ("leHarderHigh", f"{max(more):.0f}")]
    names = {"breakage forces of the paper": "Ours", "impact tests of a gneiss": "Gneiss"}
    out += [(f"le{names[r['law']]}{STEM[r['feed_class']]}", f"{r['j_kg']:.0f}") for r in least["least_energy"] if abs(r["down_to_mm"] - 7.5) < 1e-6]
    out += [(f"le{names[r['law']]}{STEM[r['feed_class']]}Wide", f"{r['j_kg']:.0f}") for r in least["least_energy"] if abs(r["down_to_mm"] - 13.2) < 1e-6]
    out += [(f"leMedian{names[r['law']]}{word}", f"{r['j_kg']:.0f}" if r["j_kg"] >= 20 else f"{r['j_kg']:.1f}") for r in least["median_fracture_energy"] for size, word in ((57.5, "Top"), (8.0, "Low")) if abs(r["size_mm"] - size) < 1e-6]
    medians = [r["j_kg"] for r in least["median_fracture_energy"] if r["law"] == "impact tests of a gneiss"]
    out += [("leMedianGneissLowest", f"{min(medians):.0f}"), ("leMedianGneissHighest", f"{max(medians):.0f}")]
    return "\n".join(f"\\newcommand{{\\{name}}}{{{value}}}" for name, value in out)


def main() -> None:
    runs, least = load(RUNS), json.loads(LEAST.read_text(encoding="utf-8"))
    g, m = geometry(), measured()
    rows, e = means(runs, m), energies(runs)
    mt.write("numbers-drawn-chamber", numbers(g, runs, rows, e, least, m), ME)
    for name, body in (("tab-drawn-chamber", tab_chamber(g)), ("tab-drawn-sets", tab_sets(runs)), ("tab-ts-runs", tab_threshold(runs)), ("tab-drawn-levels", tab_levels(runs)), ("tab-drawn-means", tab_means(rows)),
                       ("tab-drawn-energy", tab_energy(e, m)), ("tab-least-energy", tab_least(least, m))):
        mt.write(name, body, ME)
    draw_chambers(g)
    draw_ratios(runs)
    draw_energy(e, least, m)
    owed = [f"{FITTED_WORDS[r['set']]} {r['feed']}: {r['runs']} of {dc.SEEDS} runs" for r in rows if r["runs"] < dc.SEEDS]
    print(f"the drawn chamber: {len(runs)} runs read;", "still to come: " + "; ".join(owed) if owed else "every fitted friction has its three seeds")


if __name__ == "__main__":
    main()
