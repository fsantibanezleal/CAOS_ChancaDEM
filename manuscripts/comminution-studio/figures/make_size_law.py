#!/usr/bin/env python3
"""The numbers and the figure of the technical report on the size law of the fracture energy as the eighth parameter of the history
matching (the size-law study, CAOS_ChancaDEM#185), computed from the pinned package so that no number of that text is typed.

The package's ore of the laboratory jaw takes the median specific fracture energy of a particle of size d as
E50(d) = E_inf [1 + (d0/d)^phi] and fits E_inf and d0 through the two coarse single-particle classes of Barrios et al. (2020) at a fixed
phi (``crushdem.cases.barrios2020.fixed_phi_fit``, requirement CD-030): the coarse anchors are kept and only the size effect below 29 mm
moves with phi. The study searches phi over the range of ``pipeline.dem.history_match.SIZE_EXPONENT_RANGE``.

Reads (nothing else):
  crushdem.cases.barrios2020.paper_ore(phi=..., route=...)   the refit at each phi: d0, E_inf, the residual of each class in ln E50, the
                                                   measured E50 of the three classes, and the free fit of the three classes. The route is
                                                   the contact of the product's case (``case_contact``), the one the study's runs break
                                                   their ore with: the package's default route gives the same d0, residuals and ratios and
                                                   energies about 3.5 times larger
  pipeline.dem.history_match                       the range and the released value of size_exponent (the size-law space)

Writes:
  tex/tables/numbers-size-law.tex   the macros \\sl<Quantity> the text cites (letters only, as TeX requires)
  tex/tables/tab-size-law.tex       d0, E_inf and the residual of each class at the low end of the literature span, the range's two ends
                                    and the released value
  figures/fig-size-law.pdf          E50 against particle size at those exponents and the free three-class fit, with the three measured
                                    classes

Run:  python manuscripts/comminution-studio/figures/make_size_law.py     (any working directory; numpy, matplotlib and crushdem)
"""
from __future__ import annotations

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
from crushdem.cases import barrios2020 as b  # noqa: E402
from pipeline.dem import history_match as hm  # noqa: E402
from pipeline.dem.points import STUDIED_CASE  # noqa: E402

# the low end of the span of phi over the 24 materials of Tavares (2022), Table 1 (the study's range starts higher: see the text)
SPAN_LOW = 0.45
# the upper bound of the package's search for d0 in fixed_phi_fit [m] (crushdem 0.11.0, cases/barrios2020.py)
D0_BOUND_M = 0.2
# two settings of the scale and the exponent the discussion compares: the released scale at the low end of the exponent's range, and this
# scale at its high end (the pair lowers the middle class and raises the finest)
PAIR_SCALE = 0.7
INK, GRID = "#1a1a2e", "#d8d8e0"
BLUE, ORANGE, GREEN, RED, GREY = "#1b6ca8", "#e07a3f", "#3fa34d", "#b23a48", "#8c8c9a"
plt.rcParams.update({"font.family": "serif", "font.size": 9.0, "axes.edgecolor": INK, "axes.labelcolor": INK, "text.color": INK,
                     "xtick.color": INK, "ytick.color": INK, "axes.linewidth": 0.8, "pdf.fonttype": 42, "figure.dpi": 200})
STEM = {"span": "Span", "low": "Lo", "released": "Rel", "high": "Hi"}
CLASS_STEM = ("Coarse", "Mid", "Fine")       # the three single-particle classes, coarse to fine (the fit uses the first two)


def _mac(out: list[str], name: str, value: object) -> None:
    out.append(f"\\newcommand{{\\{name}}}{{{value}}}")


def _signed(r: float) -> str:
    """A residual with its sign, and a residual that rounds to zero as 0.00 (never -0.00)."""
    return "$0.00$" if abs(r) < 0.005 else f"${r:+.2f}$"


def exponents() -> dict[str, float]:
    """The exponents the text compares: the low end of the literature span, the study's range and its released value."""
    space = hm.parameter_space(kind="size-law")
    p = next(q for q in space.parameters if q.name == "size_exponent")
    return {"span": SPAN_LOW, "low": float(p.low), "released": float(p.released), "high": float(p.high)}


def case_contact() -> str:
    """The contact the study's runs map the breakage force to an energy with: the setting of the product's case."""
    return b.SETTINGS[STUDIED_CASE].contact


def refits(phis: dict[str, float]) -> dict[str, dict]:
    """The ore the study's runs break at each exponent: the refit's d0 and E_inf and the residual of each class in ln E50."""
    return {k: b.paper_ore(phi=phi, route=case_contact())[1] for k, phi in phis.items()}


def between_the_anchors(fits: dict[str, dict]) -> float:
    """The largest relative change of E50 between the two coarse classes from the low end of the exponent's range to the high end."""
    coarse, mid = list(b.SIZE_CLASS_MEAN_M.values())[:2]
    d = np.linspace(mid, coarse, 400)
    lo, hi = (fits[k]["e_inf_j_kg"] * (1.0 + (fits[k]["d0_m"] / d) ** phi) for k, phi in ((k, exponents()[k]) for k in ("low", "high")))
    return float(np.abs(hi / lo - 1.0).max())


def numbers(phis: dict[str, float], fits: dict[str, dict]) -> list[str]:
    m: list[str] = []
    rel = fits["released"]
    classes = list(rel["e50_j_kg"])                                                   # the three classes, coarse to fine
    for stem, cls in zip(CLASS_STEM, classes):
        _mac(m, f"slEMeas{stem}", f"{rel['e50_j_kg'][cls]:.1f}")                      # e50_j_kg: the measured median [J/kg]
        _mac(m, f"slClass{stem}", cls.replace(".0/", "/"))                            # the class name, as the text writes it
    for key, phi in phis.items():
        s, f = STEM[key], fits[key]
        res = f["fit_residual_ln"]                                                    # fit_residual_ln: model minus measured, ln E50
        _mac(m, f"slPhi{s}", f"{phi:.2f}")
        _mac(m, f"slDzero{s}", f"{1000 * f['d0_m']:.1f}")                             # d0_m, in mm
        _mac(m, f"slEinf{s}", f"{f['e_inf_j_kg']:.2f}")                               # e_inf_j_kg
        _mac(m, f"slResFine{s}", f"{res[2]:.2f}")
        _mac(m, f"slRatioFine{s}", f"{math.exp(res[2]):.2f}")                         # the model's fine-class E50 over the measured
        _mac(m, f"slResCoarseMax{s}", f"{max(abs(res[0]), abs(res[1])):.2f}")         # the larger coarse residual (0 when anchored)
    free = rel["free_three_class_fit"]                                                # free_three_class_fit
    _mac(m, "slFreePhi", f"{free['phi']:.2f}")
    _mac(m, "slFreeDzero", f"{1000 * free['d0_m']:.1f}")
    _mac(m, "slDzeroBound", f"{1000 * D0_BOUND_M:.0f}")
    lo, hi = (fits[k]["fit_residual_ln"] for k in ("low", "high"))
    _mac(m, "slPairScale", f"{PAIR_SCALE:g}")
    _mac(m, "slPairMid", f"{PAIR_SCALE * math.exp(hi[1] - lo[1]):.2f}")               # E50 of the middle class, second pair over the first
    _mac(m, "slPairFine", f"{PAIR_SCALE * math.exp(hi[2] - lo[2]):.2f}")              # and of the finest class
    _mac(m, "slBetweenPct", f"{100 * between_the_anchors(fits):.0f}")                 # percent, between the two coarse classes
    return m


def table(phis: dict[str, float], fits: dict[str, dict]) -> None:
    head = ["$\\phi$", "where it comes from", "$d_0$ (mm)", "$E_\\infty$ (J/kg)"] + [f"residual {c}" for c in ("63/53", "31.5/26.5", "16/13.2")]
    where = {"span": "lowest of Tavares (2022), Table 1", "low": "low end of the searched range", "released": "the package's released value",
             "high": "high end of the searched range"}
    rows = []
    for key, phi in phis.items():
        f = fits[key]
        rows.append([f"${phi:.2f}$", where[key], f"${1000 * f['d0_m']:.1f}$", f"${f['e_inf_j_kg']:.2f}$"]
                    + [_signed(r) for r in f["fit_residual_ln"]])
    mt.write("tab-size-law", mt.tabular("@{}r l r r r r r@{}", head, rows))


def figure(phis: dict[str, float], fits: dict[str, dict]) -> None:
    rel = fits["released"]
    ds = np.array(list(b.SIZE_CLASS_MEAN_M.values()))
    ev = np.array(list(rel["e50_j_kg"].values()))
    d = np.logspace(math.log10(0.003), math.log10(0.1), 200)
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    colours = {"span": GREY, "low": BLUE, "released": INK, "high": ORANGE}
    for key, phi in phis.items():
        f = fits[key]
        style = "--" if key == "span" else "-"
        ax.plot(1000 * d, f["e_inf_j_kg"] * (1.0 + (f["d0_m"] / d) ** phi), style, color=colours[key], lw=1.3,
                label=f"$\\phi={phi:.2f}$" + (" (released)" if key == "released" else ""))
    free = rel["free_three_class_fit"]
    ax.plot(1000 * d, free["e_inf_j_kg"] * (1.0 + (free["d0_m"] / d) ** free["phi"]), ":", color=RED, lw=1.3,
            label=f"free fit of the three classes, $\\phi={free['phi']:.2f}$")
    ax.scatter(1000 * ds[:2], ev[:2], s=36, color=GREEN, zorder=5, label="measured, fitted classes")
    ax.scatter(1000 * ds[2:], ev[2:], s=36, facecolors="none", edgecolors=GREEN, linewidths=1.4, zorder=5,
               label="measured, held out of the fit")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_ylim(3.0, 6.0e3)                       # the free fit leaves the frame below about 5 mm; the measured classes stay central
    ax.set_xlabel("particle size $d$ (mm)")
    ax.set_ylabel("median specific fracture energy $E_{50}$ (J/kg)")
    ax.grid(True, which="both", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=7.5, loc="upper right")
    fig.tight_layout()
    fig.savefig(HERE / "fig-size-law.pdf", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    phis = exponents()
    fits = refits(phis)
    mt.write("numbers-size-law", "\n".join(numbers(phis, fits)))
    table(phis, fits)
    figure(phis, fits)
    print("size-law numbers, table and figure written to", mt.OUT, "and", HERE)


if __name__ == "__main__":
    main()
