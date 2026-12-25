#!/usr/bin/env python3
"""Where the energy of the laboratory jaw's runs goes, for the technical report (CAOS_ChancaDEM#211): the tables, the macros and the figure of the
energy account of every run of the three cases, and the readings of the study of the time step on the case with the rolling spring, so that no number
of that text is typed.

Reads
  data/derived/dem/jaw-lab.json                                  the account of each run (contract dem-run, from 5.0.0)
  manuscripts/comminution-studio/data/crushdem-rolling-step.json a copy of the record of the package crushdem (validation/results/rolling_step.json
                                                                 of 0.13.0): the parameter set `published` with the spring is the product's case

Writes (nothing when the document has no account: one line says why)
  tex/tables/numbers-dem-energy.tex    the macros \\dme<Quantity> the text cites
  tex/tables/tab-dem-energy.tex        the nine runs: what the plates gave per kilogram, the measured value and where it went, in shares
  tex/tables/tab-dem-energy-size.tex   the breaks of the product's case by the size of the rock that broke
  figures/fig-dem-energy.pdf           the same nine runs as bars beside the measured energy per kilogram

Run:  python manuscripts/comminution-studio/figures/make_dem_energy.py     (any working directory; numpy and matplotlib)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Mapping

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import make_tables as mt  # noqa: E402

DOC = ROOT / "data" / "derived" / "dem" / "jaw-lab.json"
STEP = HERE.parent / "data" / "crushdem-rolling-step.json"
ME = "make_dem_energy.py"
CASES = (("simulation", "Product", "the product's case"), ("second_case", "Open", "second case (open side)"), ("third_case", "Rate", "third case (feed rate)"))
FEED_STEM = {"63/52": "Coarse", "31.5/26.5": "Mid", "16/13.2": "Fine"}
PARTS = (("Breaks", "breaks", ("breaks_j",)), ("Friction", "friction", ("sliding_rock_j", "sliding_plates_j")),
         ("Damping", "damping", ("damping_rock_j", "damping_plates_j")), ("Rolling", "rolling", ("rolling_rock_j", "rolling_plates_j")),
         ("Rest", "left, held and step", ("discharge_j", "held_j", "time_step_j")))
CAME_IN = ("given_j", "returned_j", "gravity_j", "feed_j")
CLOSES = 1e-6                                  # the share of the energy exchanged within which the producer lets an account be open
COLOUR = {"Breaks": "#257de0", "Friction": "#f47230", "Damping": "#00b894", "Rolling": "#f2a600", "Rest": "#8c8c9a"}
INK, GRID = "#1a1a2e", "#d8d8e0"


def usable() -> tuple[dict | None, str]:
    """The document when every run of it carries an account, or the reason why nothing is written."""
    if not DOC.exists():
        return None, "no document"
    doc = json.loads(DOC.read_text(encoding="utf-8"))
    missing = [f"{key}/{p['id']}" for p in doc["points"] for key, _, _ in CASES if "energy" not in p[key]]
    return (None, f"the document {doc['schema']} has no energy account in {', '.join(missing)}") if missing else (doc, "")


def account(block: Mapping) -> dict:
    """One run in joules per kilogram passed: each part, what came in and what the plates gave less what they got back. An open account is refused."""
    e, kg = block["energy"], block["mass_passed_kg"]
    parts = {name: sum(e[k] for k in keys) for name, _, keys in PARTS}
    came, went = sum(e[k] for k in CAME_IN), sum(parts.values())
    if abs(came - went) > CLOSES * (e["given_j"] - e["returned_j"]):
        raise ValueError(f"the account is open: {came} J came in and {went} J went out")
    if not kg > 0:
        return {"parts": None, "shares": None, "plates": None, "came": came}
    return {"parts": {k: v / kg for k, v in parts.items()}, "shares": {k: v / went for k, v in parts.items()}, "plates": (e["given_j"] + e["returned_j"]) / kg, "came": came / kg}


def runs(doc: Mapping) -> list[dict]:
    return [{"feed": p["feed_class"], "stem": FEED_STEM[p["feed_class"]], "case": case, "words": words, "status": p[key]["status"],
             "measured": p["measured"]["specific_energy_j_kg"], "step": abs(p[key]["energy"]["time_step_j"]) / (p[key]["energy"]["given_j"] - p[key]["energy"]["returned_j"]),
             "sizes": p[key]["energy"]["breaks_by_size"], "kg": p[key]["mass_passed_kg"], **account(p[key])}
            for p in doc["points"] for key, case, words in CASES]


def step_study() -> list[dict]:
    rec = json.loads(STEP.read_text(encoding="utf-8"))
    return [r for r in rec["readings"] if r["point"] == "published" and r["law"] == "spring"]


def numbers(rows: list[dict]) -> str:
    out: list[tuple[str, object]] = []
    for r in rows:
        stem = r["case"] + r["stem"]
        out.append(("Measured" + r["stem"], f"{r['measured']:.0f}") if r["case"] == "Product" else (None, None))
        if r["parts"] is None:
            continue
        out += [(stem + "Plates", f"{r['plates']:.0f}"), (stem + "Ratio", f"{r['plates'] / r['measured']:.2f}")]
        out += [(f"{stem}{name}", f"{r['parts'][name]:.0f}") for name, _, _ in PARTS]
        out += [(f"{stem}{name}Share", f"{100 * r['shares'][name]:.0f}") for name, _, _ in PARTS]
    done = [r for r in rows if r["parts"] is not None]
    for name, _, _ in PARTS:
        shares = [100 * r["shares"][name] for r in done]
        out += [(f"{name}ShareLeast", f"{min(shares):.0f}"), (f"{name}ShareMost", f"{max(shares):.0f}")]
    out.append(("StepShareMost", f"{100 * max(r['step'] for r in rows):.2f}"))
    product = {r["stem"]: r for r in done if r["case"] == "Product"}
    if len(product) == 3:                      # how the energy per kilogram changes from the coarse feed to the fine one, measured and simulated
        out += [("FallMeasured", f"{product['Coarse']['measured'] / product['Fine']['measured']:.1f}"),
                ("FallProduct", f"{product['Coarse']['plates'] / product['Fine']['plates']:.2f}"),
                ("FallBreaks", f"{product['Coarse']['parts']['Breaks'] / product['Fine']['parts']['Breaks']:.2f}")]
    study = step_study()
    half = [r for r in study if r["step_share"] == 0.5]
    out += [("StepReadings", 2 * len(half)), ("StepMoves", sum(r[q]["reading"] == "moves" for r in half for q in ("throughput", "net_power"))),
            ("StepRuns", sum(r["seeds"] for r in study)), ("StepCompleted", sum(r["completed"] for r in study)),
            ("StepLargest", f"{max(abs(r[q]['change']) for r in half for q in ('throughput', 'net_power')):.3f}")]
    out += [(f"StepUnseen{FEED_STEM[r['feed_class']]}", f"{2 * r['net_power']['standard_error']:.2f}") for r in half]
    return "\n".join(f"\\newcommand{{\\dme{name}}}{{{value}}}" for name, value in out if name)


def tab_runs(rows: list[dict]) -> str:
    body, last = [], None
    for r in rows:
        first = r["feed"] != last
        cells = [mt.DASH] * (len(PARTS) + 1) if r["parts"] is None else [f"${r['plates']:.0f}$", *(f"${r['parts'][n]:.0f}$ (${100 * r['shares'][n]:.0f}$)" for n, _, _ in PARTS)]
        body.append([("\\midrule " if first and last else "") + (r["feed"] if first else ""), f"${r['measured']:.0f}$" if first else "",
                     r["words"] + ("" if r["status"] == "complete" else " (stopped)"), *cells])
        last = r["feed"]
    head = ["Feed (mm)", "Measured", "Case", "Plates", *(words for _, words, _ in PARTS)]
    return mt.tabular("@{}l r l r r r r r r@{}", head, body)


def tab_sizes(rows: list[dict]) -> str:
    product = [r for r in rows if r["case"] == "Product" and r["parts"] is not None]
    classes = sorted({(round(c["from_mm"], 3), round(c["to_mm"], 3)) for r in product for c in r["sizes"]}, reverse=True)
    body = []
    for lo, hi in classes:
        row = [f"{lo:.1f} to {hi:.1f}"]
        for r in product:
            c = next((c for c in r["sizes"] if round(c["from_mm"], 3) == lo), None)
            row += [mt.DASH, mt.DASH] if c is None else [f"${c['events']}$", f"${c['released_j'] / r['kg']:.1f}$"]
        body.append(row)
    groups = "".join(rf" & \multicolumn{{2}}{{c}}{{{r['feed']} mm}}" for r in product) + r" \\ " + "".join(rf"\cmidrule(lr){{{2 + 2 * i}-{3 + 2 * i}}}" for i in range(len(product)))
    return mt.tabular("@{}l " + "r r " * len(product) + "@{}", ["Size (mm)", *(["rocks", "J/kg"] * len(product))], body, groups)


def figure(rows: list[dict]) -> None:
    """Three panels, one per feed, on one scale: a bar per case divided into its parts, and the measured energy per kilogram as a dashed line."""
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    plt.rcParams.update({"font.family": "serif", "font.size": 9.0, "axes.edgecolor": INK, "axes.labelcolor": INK, "text.color": INK, "xtick.color": INK,
                         "ytick.color": INK, "axes.linewidth": 0.8, "pdf.fonttype": 42})
    feeds = list(dict.fromkeys(r["feed"] for r in rows))
    top = 1.12 * max([r["came"] for r in rows if r["parts"]] + [r["measured"] for r in rows])
    fig, axes = plt.subplots(len(feeds), 1, figsize=(6.3, 4.6), sharex=True)
    for ax, feed in zip(axes, feeds):
        mine = [r for r in rows if r["feed"] == feed]
        for y, r in enumerate(mine):
            if r["parts"] is None:
                ax.text(top * 0.01, y, "no rock passed", va="center", fontsize=8)
                continue
            left = 0.0
            for name, _, _ in PARTS:
                ax.barh(y, r["parts"][name], left=left, height=0.62, color=COLOUR[name], linewidth=0, zorder=2)
                left += r["parts"][name]
                ax.plot([left, left], [y - 0.32, y + 0.32], color="white", lw=1.1, solid_capstyle="butt", zorder=2.5)     # the gap between two parts
            ax.text(left + top * 0.008, y, f"{left:.0f}", va="center", fontsize=8, zorder=4, bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.8})
        ax.axvline(mine[0]["measured"], color="white", lw=2.6, zorder=3)          # a white bed, so the dashes are seen on a bar too
        ax.axvline(mine[0]["measured"], color=INK, lw=1.2, ls=(0, (4, 3)), zorder=3.1)
        ax.set_yticks(range(len(mine)), [r["words"] for r in mine])
        ax.set_ylim(len(mine) - 0.4, -0.6)
        ax.set_xlim(0, top)
        ax.set_title(f"{feed} mm, measured {mine[0]['measured']:.0f} J/kg", loc="left", fontsize=9)
        ax.tick_params(axis="y", length=0)
        ax.grid(True, axis="x", color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[-1].set_xlabel("energy per kilogram passed, over the whole run (J/kg)")
    fig.legend(handles=[*(Patch(facecolor=COLOUR[n], label=words) for n, words, _ in PARTS), Line2D([], [], color=INK, lw=1.2, ls=(0, (4, 3)), label="measured")],
               loc="lower center", ncol=6, frameon=False, fontsize=8, columnspacing=1.2, handlelength=1.4)
    fig.tight_layout(rect=(0, 0.06, 1, 1), h_pad=0.8)
    fig.savefig(HERE / "fig-dem-energy.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    plt.close(fig)


def main() -> None:
    doc, why = usable()
    if doc is None:
        print("energy of the laboratory jaw: nothing written,", why)
        return
    rows = runs(doc)
    mt.write("numbers-dem-energy", numbers(rows), ME)
    mt.write("tab-dem-energy", tab_runs(rows), ME)
    mt.write("tab-dem-energy-size", tab_sizes(rows), ME)
    figure(rows)
    print("energy of the laboratory jaw: numbers, tables and figure written to", mt.OUT, "and", HERE)


if __name__ == "__main__":
    main()
