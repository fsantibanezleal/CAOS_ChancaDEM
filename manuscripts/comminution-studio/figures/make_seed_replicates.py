#!/usr/bin/env python3
"""The tables, the macros and the figure of the technical report on the replicates over seeds of the size-law study (CAOS_ChancaDEM#193),
from the committed document of the contract dem-seed-replicates, so that no number of that text is typed.

Reads (nothing else):
  data/derived/dem/seed-replicates.json   every run of the three feeds at the seeds of the study and of the replicates, the pooled variance
                                          of each feed, the condition of a held-out point on each run and on the geometric mean, the region
                                          under both readings, the confirmation when one was called for, and the outcome

Writes (nothing when the document is absent, pending or of another study: one line says why):
  tex/tables/numbers-seed-replicates.tex  the macros \\hms<Quantity> the text cites (letters only, as TeX requires)
  tex/tables/tab-hms-spread.tex           the pooled spread between seeds of each feed and quantity, as a factor, with its 95 percent interval
  tex/tables/tab-hms-held.tex             the nine points at the two held-out feeds: the ratio of every seed, the mean and the condition
  tex/tables/tab-hms-region.tex           the region of wave 4 as the study read it and with the measured spread
  tex/tables/tab-hms-confirm.tex          the confirmation runs, only when the document holds a confirmation
  figures/fig-seed-replicates.pdf         the two ratios of the condition at each held-out feed, one row per point, every seed and the mean

Run:  python manuscripts/comminution-studio/figures/make_seed_replicates.py     (any working directory; numpy and matplotlib)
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

import make_tables as mt  # noqa: E402

DOC = ROOT / "data" / "derived" / "dem" / "seed-replicates.json"
STUDY = "size-law"                       # the study whose wave 4 the report's section repeats
FEED_STEM = {"63/52": "Coarse", "31.5/26.5": "Mid", "16/13.2": "Fine"}
QUANTITY = {"throughput": ("T", "throughput"), "net_power": ("P", "net power"), "energy": ("E", "energy per kg")}
RESULT_WORDS = {"spread_not_carrying": "spread not carrying", "to_confirm": "to confirm", "confirmed": "confirmed",
                "not_confirmed": "not confirmed", "pending": "pending"}
INK, GRID = "#1a1a2e", "#d8d8e0"
GREEN, RED, GREY = "#3fa34d", "#b23a48", "#8c8c9a"
plt.rcParams.update({"font.family": "serif", "font.size": 9.0, "axes.edgecolor": INK, "axes.labelcolor": INK, "text.color": INK,
                     "xtick.color": INK, "ytick.color": INK, "axes.linewidth": 0.8, "pdf.fonttype": 42, "figure.dpi": 200})
DIGIT = ("Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight")
ENTERED = ("complete", "drained")       # the entries that enter a mean and a spread; a choked run's throughput is an upper bound


def usable() -> tuple[dict | None, str]:
    """The document when its result can be stated and it repeats the study of the text, or the reason why nothing is written."""
    path = DOC
    if not path.exists():
        return None, "no document"
    doc = json.loads(path.read_text(encoding="utf-8"))
    if doc["study"] != STUDY:
        return None, f"the document repeats the study {doc['study']}, and the text is about {STUDY}"
    if doc["verdict"]["result"] in ("pending", "to_confirm"):
        return None, f"the document is {doc['verdict']['result']}: {doc['verdict']['pending_reason'] or 'the confirmation runs are missing'}"
    return doc, ""


def _mac(out: list[str], name: str, value: object) -> None:
    assert name.isalpha(), name
    out.append(f"\\newcommand{{\\{name}}}{{{value}}}")


def _names(points: list[str]) -> str:
    """Point names as a list in words: none, p1, p1 and p2, p1, p2 and p3."""
    if not points:
        return "none"
    return points[0] if len(points) == 1 else ", ".join(points[:-1]) + " and " + points[-1]


def against(x: float, limit: float) -> str:
    """A ratio with the fewest decimals, two or more, at which it does not round onto the limit it is read against: 1.5003 beside 1.5."""
    for digits in range(2, 6):
        if float(f"{x:.{digits}f}") != limit:
            break
    return f"{x:.{digits}f}" if x != limit else f"{x:.2f}"


def held(doc: dict) -> list[dict]:
    return [f for f in doc["feeds"] if f["kind"] == "held_out"]


def entered(point: dict) -> list[dict]:
    return [r for r in point["runs"] if r["emulator_entry"] in ENTERED]


def factor(entry: dict) -> tuple[float, float, float]:
    """The typical factor between a run and the mean of its setting, e^s, and the ends of its 95 percent interval."""
    return tuple(math.exp(math.sqrt(entry[k])) for k in ("variance", "variance_low", "variance_high"))


def numbers(doc: dict) -> list[str]:
    m: list[str] = []
    th, v = doc["thresholds"], doc["verdict"]
    seeds = doc["seeds"]
    _mac(m, "hmsSeeds", _names([str(s) for s in seeds["read"]]))
    _mac(m, "hmsSeedsConfirm", _names([str(s) for s in seeds["confirm"]]))
    _mac(m, "hmsLeast", th["least_runs"])
    runs = [r for f in doc["feeds"] for p in f["points"] for r in p["runs"]]
    _mac(m, "hmsNRuns", len(runs))
    _mac(m, "hmsNNew", sum(1 for r in runs if r["origin"] != "wave"))
    _mac(m, "hmsNChoked", sum(1 for r in runs if r["emulator_entry"] == "choked"))
    _mac(m, "hmsNNoEntry", sum(1 for r in runs if r["emulator_entry"] is None))
    for f in doc["feeds"]:
        s = FEED_STEM[f["feed_class"]]
        sp = f["spread"]
        fr = [r for p in f["points"] for r in p["runs"]]
        _mac(m, f"hmsEntered{s}", sum(1 for r in fr if r["emulator_entry"] in ENTERED))
        _mac(m, f"hmsChoked{s}", sum(1 for r in fr if r["emulator_entry"] == "choked"))
        _mac(m, f"hmsNoEntry{s}", sum(1 for r in fr if r["emulator_entry"] is None))
        mixed = [p["id"] for p in f["points"] if 0 < len(entered(p)) < len(p["runs"])]
        _mac(m, f"hmsMixed{s}", _names(mixed))           # the points where the draws alone decide whether the run enters at all
        _mac(m, f"hmsNMixed{s}", len(mixed))
        if sp is None:
            continue
        _mac(m, f"hmsPoints{s}", sp["points"])
        _mac(m, f"hmsDof{s}", sp["degrees_of_freedom"])
        for q, (stem, _) in QUANTITY.items():
            if sp[q] is None:
                continue
            c, lo, hi = factor(sp[q])
            _mac(m, f"hmsSd{stem}{s}", f"{sp[q]['sd']:.3f}")
            _mac(m, f"hmsFactor{stem}{s}", f"{c:.2f}")
            _mac(m, f"hmsFactor{stem}{s}Lo", f"{lo:.2f}")
            _mac(m, f"hmsFactor{stem}{s}Hi", f"{hi:.2f}")
    for f in held(doc):
        s = FEED_STEM[f["feed_class"]]
        _mac(m, f"hmsMeetMean{s}", _names([p["id"] for p in f["points"] if p["meets_on_mean"]]))
        _mac(m, f"hmsNMeetMean{s}", sum(1 for p in f["points"] if p["meets_on_mean"]))
        _mac(m, f"hmsMeetStudy{s}", _names([p["id"] for p in f["points"] for r in p["runs"] if r["origin"] == "wave" and r["meets"]]))
        _mac(m, f"hmsNMeetStudy{s}", sum(1 for p in f["points"] for r in p["runs"] if r["origin"] == "wave" and r["meets"]))
        _mac(m, f"hmsDiffer{s}", _names([p["id"] for p in f["points"] if p["seeds_disagree"]]))
        _mac(m, f"hmsNDiffer{s}", sum(1 for p in f["points"] if p["seeds_disagree"]))
        _mac(m, f"hmsNoReading{s}", _names([p["id"] for p in f["points"] if p["meets_on_mean"] is None]))
    limits = {"throughput": th["held_out"]["throughput_max"], "energy": th["held_out"]["energy_min"], "net_power": math.nan}
    for lead, feeds in (("hms", held(doc)), ("hmsConfirm", doc["confirmation"]["feeds"] if doc["confirmation"] else [])):
        for f in feeds:                                      # the means of every point that has one: \\hmsMidPFourT, \\hmsConfirmFinePFourE
            for p in f["points"]:
                for q, (stem, _) in QUANTITY.items():
                    if p["mean_ratios"] is not None:
                        _mac(m, f"{lead}{FEED_STEM[f['feed_class']]}P{DIGIT[int(p['id'][1:])]}{stem}", against(p["mean_ratios"][q], limits[q]))
    _mac(m, "hmsReadings", v["readings"])
    _mac(m, "hmsDiffer", v["readings_that_differ"])
    _mac(m, "hmsMeetBoth", _names(v["points_meeting_on_mean"]))
    _mac(m, "hmsNMeetBoth", len(v["points_meeting_on_mean"]))
    _mac(m, "hmsResult", RESULT_WORDS[v["result"]])
    _mac(m, "hmsAccepted", "accepted" if v["accepted"] else "not accepted")
    for key, stem in (("as_read", "Read"), ("with_spread", "Spread")):
        r = (doc["region"] or {}).get(key)
        if not r or r["reason"]:
            continue
        _mac(m, f"hmsRegion{stem}", f"{r['non_implausible']:,}".replace(",", "{,}"))
        _mac(m, f"hmsRegion{stem}Pct", f"{100 * r['non_implausible'] / r['candidates']:.2f}")
        _mac(m, f"hmsBox{stem}", f"{r['in_box']:,}".replace(",", "{,}"))
        for q in ("throughput", "net_power"):
            _mac(m, f"hmsNoise{QUANTITY[q][0]}{stem}", _sci(r["noise_variance"][q]))
    c = doc["confirmation"]
    if c:
        _mac(m, "hmsConfirmMeet", _names(c["points_meeting"]))
        _mac(m, "hmsNConfirmMeet", len(c["points_meeting"]))
    return m


def _sci(x: float) -> str:
    """A variance in math mode: 0.0040, or 6.5 times a power of ten below a thousandth."""
    if x >= 1e-3:
        return f"\\ensuremath{{{x:.4f}}}"
    e = math.floor(math.log10(x))
    return f"\\ensuremath{{{x / 10 ** e:.1f}\\times10^{{{e}}}}}"


def tab_spread(doc: dict) -> None:
    rows = []
    for f in doc["feeds"]:
        sp = f["spread"]
        if sp is None:
            rows.append([f["feed_class"], "--", "--", "--", "--", "--"])
            continue
        cells = [f["feed_class"], str(sp["points"]), str(sp["degrees_of_freedom"])]
        for q in QUANTITY:
            cells.append("--" if sp[q] is None else "${:.2f}$ (${:.2f}$ to ${:.2f}$)".format(*factor(sp[q])))
        rows.append(cells)
    head = ["Feed (mm)", "Points", "$\\nu$", "throughput", "net power", "energy per kg"]
    mt.write("tab-hms-spread", mt.tabular("@{}l r r l l l@{}", head, rows,
                                          r" & & & \multicolumn{3}{c}{$e^{s_q}$ and its $95$ percent interval} \\ \cmidrule(l){4-6}"))


def _run_cell(r: dict | None, limits: dict) -> str:
    """One run of a point: its throughput and energy ratios, marked when the run enters no mean."""
    if r is None or r["ratios"] is None:
        return "no entry"
    pair = f"${against(r['ratios']['throughput'], limits['throughput_max'])}$, ${against(r['ratios']['energy'], limits['energy_min'])}$"
    return "choked" if r["emulator_entry"] == "choked" else pair


def _held_rows(points: list[dict], seeds: list[int], feed: str, limits: dict) -> list[list[str]]:
    rows = []
    for p in points:
        by = {r["seed"]: r for r in p["runs"]}
        mean = p["mean_ratios"]
        rows.append([feed, p["id"]] + [_run_cell(by.get(s), limits) for s in seeds]
                    + (["--", "--"] if mean is None else [f"${against(mean['throughput'], limits['throughput_max'])}$", f"${against(mean['energy'], limits['energy_min'])}$"])
                    + [{True: "yes", False: "no", None: "no reading"}[p["meets_on_mean"]], "yes" if p["seeds_disagree"] else "no"])
    return rows


def _held_table(name: str, feeds: list[dict], seeds: list[int], limits: dict) -> None:
    rows: list[list[str]] = []
    for k, f in enumerate(feeds):
        block = _held_rows(f["points"], seeds, f["feed_class"], limits)
        if k and block:
            block[0][0] = "\\midrule " + block[0][0]
        rows += block
    head = ["Feed", "Point"] + [f"seed {s}" for s in seeds] + ["$\\bar T$", "$\\bar E$", "Meets", "Seeds differ"]
    n = len(seeds)
    mt.write(name, mt.tabular("@{}l l " + "l " * n + "r r l l@{}", head, rows,
                              rf" & & \multicolumn{{{n}}}{{c}}{{$T$, $E$ of each run}} & \multicolumn{{4}}{{c}}{{on the mean}} \\"
                              rf" \cmidrule(lr){{3-{2 + n}}}\cmidrule(l){{{3 + n}-{6 + n}}}"))


def tab_region(doc: dict) -> None:
    rows = []
    for key, words in (("as_read", "as the study read it"), ("with_spread", "with the spread between seeds")):
        r = (doc["region"] or {}).get(key)
        if not r or r["reason"]:
            rows.append([words, "--", "--", "--", "--", "--"])
            continue
        out = "--" if r["screened_out"] is None else f"${r['screened_out']:,}$".replace(",", "{,}")
        rows.append([words, _sci(r["noise_variance"]["throughput"]), _sci(r["noise_variance"]["net_power"]), out,
                     f"${r['non_implausible']:,}$".replace(",", "{,}"), f"${r['in_box']:,}$".replace(",", "{,}")])
    head = ["Reading", "throughput", "net power", "screened out", "non-implausible", "in the box"]
    mt.write("tab-hms-region", mt.tabular("@{}l r r r r r@{}", head, rows,
                                          r" & \multicolumn{2}{c}{noise variance} & \multicolumn{3}{c}{candidates} \\"
                                          r" \cmidrule(lr){2-3}\cmidrule(l){4-6}"))


def figure(doc: dict) -> None:
    """The two ratios of the condition at each held-out feed, one row per point: every run, the mean, and the side of the limit that meets."""
    from matplotlib.lines import Line2D

    th = doc["thresholds"]["held_out"]
    feeds = held(doc)
    panels = [("throughput", "throughput over measured, $T$", th["throughput_max"], "below"),
              ("energy", "energy per kg over measured, $E$", th["energy_min"], "above")]
    fig, axes = plt.subplots(len(feeds), 2, figsize=(6.3, 4.9), sharey=True, sharex="col")
    for row, f in zip(np.atleast_2d(axes), feeds):
        n = len(f["points"])
        for ax, (q, label, limit, side) in zip(row, panels):
            values = [r["ratios"][q] for g in feeds for p in g["points"] for r in p["runs"]
                      if r["ratios"] and (q == "throughput" or r["emulator_entry"] in ENTERED)] + [limit]
            lo, hi = min(values) / 1.25, max(values) * 1.25
            ax.set_xscale("log")
            ax.set_xlim(lo, hi)
            ax.set_ylim(n - 0.4, -0.6)
            ax.axvspan(*((lo, limit) if side == "below" else (limit, hi)), color=GREEN, alpha=0.08, linewidth=0)
            ax.axvline(limit, color=GREEN, lw=1.2)
            for y, p in enumerate(f["points"]):
                mean = p["mean_ratios"]
                colour = GREY if mean is None else GREEN if p["meets_on_mean"] else RED
                runs = entered(p)
                if len(runs) > 1:
                    ax.plot([min(r["ratios"][q] for r in runs), max(r["ratios"][q] for r in runs)], [y, y], color=colour, lw=0.9, alpha=0.6, zorder=2)
                for r in runs:
                    ax.scatter([r["ratios"][q]], [y], s=16, facecolors=colour if r["origin"] == "wave" else "white", edgecolors=colour,
                               linewidths=0.9, zorder=3)
                if q == "throughput":        # the throughput of a choked run is an upper bound: it is drawn and enters no mean
                    bound = [r["ratios"][q] for r in p["runs"] if r["emulator_entry"] == "choked"]
                    ax.scatter(bound, [y] * len(bound), s=20, marker="<", color=GREY, linewidths=0, zorder=3)
                if mean is not None:
                    ax.plot([mean[q]] * 2, [y - 0.32, y + 0.32], color=colour, lw=1.8, zorder=4)
            ax.set_yticks(range(n), [p["id"] for p in f["points"]])
            ax.tick_params(axis="y", length=0)
            ax.grid(True, which="major", axis="x", color=GRID, linewidth=0.6)
            ax.set_axisbelow(True)
            ax.xaxis.set_major_locator(matplotlib.ticker.LogLocator(base=10, subs=(1.0, 2.0, 5.0)))
            ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
            ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
            if f is feeds[-1]:
                ax.set_xlabel(label)
        row[0].set_ylabel(f"point at {f['feed_class']} mm")
    dot = {"linestyle": "none", "markersize": 4.2}
    fig.legend(handles=[Line2D([], [], marker="o", color=INK, label="the study's seed", **dot),
                        Line2D([], [], marker="o", markerfacecolor="white", markeredgecolor=INK, label="other seeds", **dot),
                        Line2D([], [], marker="|", markersize=8, markeredgewidth=1.8, color=INK, linestyle="none", label="geometric mean"),
                        Line2D([], [], marker="<", color=GREY, label="choked run, upper bound", **dot),
                        Line2D([], [], marker="s", color=GREEN, label="meets on the mean", **dot),
                        Line2D([], [], marker="s", color=RED, label="does not", **dot),
                        Line2D([], [], marker="s", color=GREY, label="no mean", **dot)],
               loc="lower center", ncol=4, frameon=False, fontsize=7.5, columnspacing=1.4, handletextpad=0.3)
    fig.tight_layout(rect=(0, 0.085, 1, 1), h_pad=1.0)
    fig.savefig(HERE / "fig-seed-replicates.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    plt.close(fig)


def main() -> None:
    doc, why = usable()
    if doc is None:
        print("replicates over seeds: nothing written,", why)
        return
    mt.write("numbers-seed-replicates", "\n".join(numbers(doc)))
    tab_spread(doc)
    limits = doc["thresholds"]["held_out"]
    _held_table("tab-hms-held", held(doc), doc["seeds"]["read"], limits)
    tab_region(doc)
    if doc["confirmation"]:
        _held_table("tab-hms-confirm", doc["confirmation"]["feeds"], doc["seeds"]["confirm"], limits)
    figure(doc)
    print("replicates over seeds: numbers, tables and figure written to", mt.OUT, "and", HERE)


if __name__ == "__main__":
    main()
