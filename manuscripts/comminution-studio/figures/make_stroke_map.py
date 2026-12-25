#!/usr/bin/env python3
"""The map of one stroke against what it is held against, for the technical report (CAOS_ChancaDEM#197): the scores of the rule and the answer of the map to the closed-side setting, so that no number of that
section is typed.

Reads   manuscripts/comminution-studio/data/stroke-map.json     `decision`: the recorded runs used, the run asked for, and the errors of every method (the script of the rule writes it); `settings`: the map
                                                                asked for four closed-side settings from one recorded run
Writes  tex/tables/numbers-stroke-map.tex   the macros \\stm<Quantity>
        tex/tables/tab-stroke-map.tex       the mean absolute logarithm of each method, and its score
        figures/fig-stroke-map.pdf          the size of the product against the setting: the runs, the map, and a product in proportion to the gap

Run:  python manuscripts/comminution-studio/figures/make_stroke_map.py     (any working directory; numpy and matplotlib)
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
sys.path.insert(0, str(HERE))

import make_tables as mt  # noqa: E402

ME = "make_stroke_map.py"
DATA = HERE.parent / "data" / "stroke-map.json"
MAP, UNCHANGED = "stroke map, anchored", "nearest run unchanged"
WORDS = {                                                     # each method of the record in the words of the report: capacity, size of the product, energy
    MAP: "The map of one stroke, anchored",
    UNCHANGED: "The recorded run, unchanged",
    "laws, Bond": "Laws; size with the closed gap, energy of Bond",
    "laws, Kick": "Laws; size with the closed gap, energy of Kick",
    "laws, size with the open gap": "Laws; size with the open gap, energy of Bond",
    "laws, energy unchanged": "Laws; size with the closed gap, energy unchanged",
    "laws, energy with the product": "Laws; size with the closed gap, energy with the product alone",
    "laws, energy unchanged, size with the open gap": "Laws; size with the open gap, energy unchanged",
    "emulator on the mean": "Gaussian process on the mean",
    "emulator on the laws": "Gaussian process on the laws with Bond",
    "emulator on the laws, energy unchanged": "Gaussian process on the laws, energy unchanged",
    "population balance": "Population balance, both sizes with the closed gap",
    "population balance, K2 with the open gap": "Population balance, upper size with the open gap",
}
INK, GRID, BLUE, ORANGE, GREEN = "#1a1a2e", "#d8d8e0", "#257de0", "#f47230", "#00b894"


def scores(d: dict) -> dict[str, np.ndarray]:
    """Per method, the mean over the recorded runs of the absolute logarithm of throughput, energy and P80, then the mean of the three."""
    unknown = set(d["errors"]) - set(WORDS)
    assert not unknown, f"no words for {unknown}"
    out = {k: np.abs(np.array(v)).mean(0) for k, v in d["errors"].items()}
    return {k: np.append(v, v.mean()) for k, v in out.items()}


def table(s: dict[str, np.ndarray]) -> str:
    body = [[("\\textbf{" + WORDS[k] + "}" if k == MAP else WORDS[k]), *(f"${x:.3f}$" for x in v)] for k, v in sorted(s.items(), key=lambda kv: kv[1][3])]
    return mt.tabular("@{}l r r r r@{}", ["Method, from one recorded run", "Throughput", "Energy", r"$P_{80}$", "Score"], body)


def numbers(d: dict, s: dict[str, np.ndarray]) -> str:
    dec, sweep = d["decision"], d["settings"]["settings"]
    rivals = {k: v for k, v in s.items() if k != MAP}
    best = min(rivals, key=lambda k: rivals[k][3])
    lib, asked = dec["libraries"], dec["asked"][0]
    def gm(key):
        return math.exp(np.mean([math.log(r[key]) for r in lib]))
    same_feed = [r for r in lib if r["feed"] == asked["feed"]]
    out = [("Score", f"{s[MAP][3]:.3f}"), ("Unchanged", f"{s[UNCHANGED][3]:.3f}"), ("Best", f"{rivals[best][3]:.3f}"), ("BestT", f"{rivals[best][0]:.3f}"), ("BestE", f"{rivals[best][1]:.3f}"), ("BestP", f"{rivals[best][2]:.3f}"),
           ("BestWords", WORDS[best][0].lower() + WORDS[best][1:]), ("Verdict", "dropped" if s[MAP][3] >= rivals[best][3] else "kept"), ("Runs", mt._count_word(len(lib))), ("Rows", f"{min(r['rows'] for r in lib) // 1000}{{,}}000"),
           ("RowsMost", f"{max(r['rows'] for r in lib) // 1000}{{,}}000"), ("AskedP", f"{asked['P80']:.2f}"), ("AskedT", f"{asked['T']:.0f}"), ("AskedE", f"{asked['E']:.0f}"), ("Rank", mt._count_word(1 + sum(v[3] < s[MAP][3] for v in rivals.values()))),
           ("Methods", mt._count_word(len(s))), ("RecordP", f"{gm('P80'):.2f}"), ("RecordT", f"{gm('T'):.0f}"), ("RecordE", f"{gm('E'):.0f}")]
    if same_feed:                                              # what the change of setting does in the simulation, against the runs of the same feed
        def g(key):
            return asked[key] / math.exp(np.mean([math.log(r[key]) for r in same_feed]))
        out += [("ChangeT", f"{100 * (g('T') - 1):.0f}"), ("ChangeE", f"{100 * (1 - g('E')):.0f}"), ("ChangeP", f"{100 * (g('P80') - 1):.0f}")]
    p = [r["P80_spheres"] for r in sweep]
    out += [("SweepFrom", f"{sweep[0]['css_mm']:g}"), ("SweepTo", f"{sweep[-1]['css_mm']:g}"), ("SweepPLow", f"{min(p):.1f}"), ("SweepPHigh", f"{max(p):.1f}"),
            ("SweepT", f"{100 * (max(r['T'] for r in sweep) / min(r['T'] for r in sweep) - 1):.0f}"), ("SweepE", f"{100 * (max(r['E'] for r in sweep) / min(r['E'] for r in sweep) - 1):.0f}")]
    return "\n".join(f"\\newcommand{{\\stm{name}}}{{{value}}}" for name, value in out)


def figure(d: dict) -> None:
    dec, sweep = d["decision"], d["settings"]
    asked, lib = dec["asked"][0], [r for r in dec["libraries"] if r["feed"] == dec["asked"][0]["feed"]]
    def nominal(r):
        return min((7.5, 10.0), key=lambda c: abs(c - 3.5 - r["css_ridges_mm"]))          # the printed setting: the gap between the ridges is some 3.5 mm less
    fig, ax = plt.subplots(figsize=(5.2, 2.9))
    x = np.array([r["css_mm"] for r in sweep["settings"]])
    start = float(np.mean([r["P80"] for r in lib]))
    ax.plot(x, start * x / 7.5, color=GREEN, lw=1.6, ls=(0, (5, 2)), label="in proportion to the printed setting", zorder=2)
    ax.plot(x, [r["P80"] for r in sweep["settings"]], color=ORANGE, lw=2.0, marker="o", ms=5.5, mec="white", mew=0.8, label="the map, from one run at 7.5 mm", zorder=3)
    ax.scatter([nominal(r) for r in lib] + [nominal(asked)], [r["P80"] for r in lib] + [asked["P80"]], s=44, color=BLUE, edgecolor="white", linewidth=0.8, label="simulated runs", zorder=4)
    ax.set_xlabel("printed closed-side setting (mm)")
    ax.set_ylabel(r"$P_{80}$ of the product (mm)")
    ax.set_xticks(x)
    ax.set_ylim(0, None)
    ax.grid(True, axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(loc="lower right", frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(HERE / "fig-stroke-map.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    plt.close(fig)


def main() -> None:
    plt.rcParams.update({"font.family": "serif", "font.size": 9.0, "axes.edgecolor": INK, "axes.labelcolor": INK, "text.color": INK, "xtick.color": INK, "ytick.color": INK, "axes.linewidth": 0.8, "pdf.fonttype": 42})
    d = json.loads(DATA.read_text(encoding="utf-8"))
    s = scores(d["decision"])
    mt.write("numbers-stroke-map", numbers(d, s), ME)
    mt.write("tab-stroke-map", table(s), ME)
    figure(d)
    print(f"the map of one stroke: {len(d['decision']['libraries'])} recorded runs, {len(s)} methods")


if __name__ == "__main__":
    main()
