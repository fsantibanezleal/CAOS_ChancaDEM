#!/usr/bin/env python3
"""What the study of the open jaw tests could detect: the study's own methods on the real feeds, with products made from a
known operator, so that the truth is known. Eight sets: four that obey superposition (each feed class breaks alone) and four
in which the finest class and the coarse classes act on each other, each with its own draw of noise. One test is left out at
a time, as in the study.

The first two clauses of the study's rule are then read on each set, twice: for the operator, and for the known product
itself put in the operator's place, which is what a model with no error at all would give.

A made product is a level of the whole curve of the test (standard deviation 0.9 points at mid curve) and an error of each
sieve (0.35 points) added to the known product, then made physical by the step every prediction passes.

Reads data/examples/jaw-tests.csv (the feeds; the measured products are not used) and data-pipeline/pipeline/jawtests.
Writes tex/tables/tab-jaw-made.tex and tex/tables/numbers-jaw-made.tex.

Run:  python manuscripts/comminution-studio/figures/make_jaw_made_products.py     (any working directory; numpy; two to four minutes)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "data-pipeline")]

import make_tables as mt  # noqa: E402
from pipeline.jawtests import methods, study  # noqa: E402
from pipeline.jawtests.tests import LEFT_OUT, read_tests  # noqa: E402

KINDS = (("superposition", "Sup", "superposition"), ("interaction", "Int", "interaction"))
SEEDS = (100, 101, 102, 103)
LEVEL_SD, SIEVE_SD = 0.9, 0.35
SHOWN = (("feed_operator", "Operator"), ("feed_operator_superposition", "Superposition alone"), ("ridge", "Ridge"),
         ("two_term_regression", "Fines and coarse"), ("partial_least_squares", "Partial least squares"),
         ("gaussian_process", "Gaussian process"), ("mean", "Training mean"))
RIVALS = tuple(m for m, _ in SHOWN if m not in ("feed_operator", "feed_operator_superposition"))


def known(kind: str, W: np.ndarray) -> np.ndarray:
    """The product of the known operator: a Weibull curve per class whose size and slope are smooth in the size of the
    class; with ``interaction``, a bump about 1.5 mm that grows with the product of the finest and the coarse shares."""
    u = (methods.U - methods.U.mean()) / methods.U.std()
    size = np.exp(math.log(2.6) - 0.10 * u + 0.18 * u ** 2)
    slope = 0.62 + 0.05 * u
    P = W @ (100 * (1 - np.exp(-(methods.Y[None, :] / size[:, None]) ** slope[:, None])))
    if kind == "interaction":
        bump = 36 * np.exp(-0.5 * (methods.V - math.log(1.5)) ** 2)
        P = P + (4 * W[:, 0] * W[:, 5:].sum(axis=1) - 0.15)[:, None] * bump
    return P


def made(kind: str, W: np.ndarray, seed: int) -> np.ndarray:
    """One set of products as they would be measured."""
    rng = np.random.default_rng(seed)
    P = known(kind, W)
    level = rng.normal(size=(len(W), 1)) * LEVEL_SD * np.sin(np.pi * np.clip(P / 100, 0, 1))
    return methods.physical(P + level + rng.normal(size=P.shape) * SIEVE_SD)


def run(W: np.ndarray) -> list[dict]:
    """Per set, the mean error of each method against the made product and against the known one, and what the first two
    clauses of the rule read when the operator, or the known product itself, is set against the best alternative."""
    factory = {m.id: m.factory for m in study.ALL_METHODS}
    folds = [[i] for i in range(len(W))]
    rows = []
    for kind, _, _ in KINDS:
        truth = methods.physical(known(kind, W))
        for seed in SEEDS:
            P = made(kind, W, seed)
            Q = {m: study.run_folds(factory[m], W, P, folds)[0] for m, _ in SHOWN}
            errors = {m: np.abs(q - P).mean(axis=1) for m, q in Q.items()}
            rivals = {m: errors[m] for m in RIVALS}
            groups = [""] * len(W)
            rows.append({"kind": kind, "seed": seed, "noise": float(np.abs(P - truth).mean()),
                         "rule": study.compare(errors["feed_operator"], rivals, groups),
                         "rule_known": study.compare(np.abs(truth - P).mean(axis=1), rivals, groups),
                         "measured": {m: float(np.abs(q - P).mean()) for m, q in Q.items()},
                         "truth": {m: float(np.abs(q - truth).mean()) for m, q in Q.items()}})
    return rows


def table(rows: list[dict]) -> str:
    head = " & ".join(rf"\multicolumn{{1}}{{c}}{{\shortstack{{{name.replace(' ', chr(92) * 2, 1)}}}}}" for _, name in SHOWN)
    lines = [r"\begin{tabular}{@{}r" + "r" * len(SHOWN) + "@{}}", r"\toprule", rf"Noise & {head} \\"]
    for kind, _, label in KINDS:
        for against, text in (("truth", "the known product"), ("measured", "the noisy product")):
            lines += [r"\midrule", rf"\multicolumn{{{1 + len(SHOWN)}}}{{@{{}}l}}{{Known operator with {label}, error against {text}}} \\"]
            for r in (x for x in rows if x["kind"] == kind):
                best = min(r[against][m] for m in ("feed_operator", *RIVALS))
                cells = [(rf"\textbf{{{r[against][m]:.3f}}}" if r[against][m] == best else f"{r[against][m]:.3f}") for m, _ in SHOWN]
                lines.append(f"{r['noise']:.2f} & {' & '.join(cells)} \\\\")
    lines.append(r"\bottomrule")
    return "\n".join([*lines, r"\end{tabular}"])


def word(n: int) -> str:
    return "none" if n == 0 else mt._count_word(n)


def numbers(rows: list[dict]) -> str:
    out = [f"\\newcommand{{\\jtMadeSets}}{{{word(len(SEEDS))}}} % sets per known operator",
           f"\\newcommand{{\\jtMadeNoise}}{{{np.mean([r['noise'] for r in rows]):.2f}}} % mean absolute noise [points]"]
    for key, end, what in (("rule", "Op", "the operator"), ("rule_known", "Known", "the known product itself")):
        gain = [r[key]["relative"] <= -study.MIN_GAIN for r in rows]
        clear = [r[key]["interval"][1] < 0 for r in rows]
        out += [f"\\newcommand{{\\jtMade{end}Gain}}{{{word(sum(gain))}}} % sets in which {what} meets the first clause of the rule",
                f"\\newcommand{{\\jtMade{end}Clear}}{{{word(sum(clear))}}} % sets in which the interval of {what} lies below zero",
                f"\\newcommand{{\\jtMade{end}Both}}{{{word(sum(a and b for a, b in zip(gain, clear)))}}} % sets in which both hold"]
    out += [f"\\newcommand{{\\jtMadeAll}}{{{word(len(rows))}}} % sets in all",
            f"\\newcommand{{\\jtMadeMeanLo}}{{{min(r['measured']['mean'] for r in rows):.2f}}} % least error of the training mean against the noisy product",
            f"\\newcommand{{\\jtMadeMeanHi}}{{{max(r['measured']['mean'] for r in rows):.2f}}} % the largest"]
    for kind, stem, _ in KINDS:
        some = [r for r in rows if r["kind"] == kind]
        for against, end in (("truth", "Truth"), ("measured", "Noisy")):
            first = sum(r[against]["feed_operator"] < min(r[against][m] for m in RIVALS) for r in some)
            ridge = sum(r[against]["feed_operator"] < r[against]["ridge"] for r in some)
            errors = [r[against]["feed_operator"] for r in some]
            out += [f"\\newcommand{{\\jtMade{stem}{end}First}}{{{word(first)}}} % {kind}, against the {against}: sets where the operator has the least error",
                    f"\\newcommand{{\\jtMade{stem}{end}Ridge}}{{{word(ridge)}}} % the same, against ridge alone",
                    f"\\newcommand{{\\jtMade{stem}{end}Lo}}{{{min(errors):.2f}}} % least error of the operator",
                    f"\\newcommand{{\\jtMade{stem}{end}Hi}}{{{max(errors):.2f}}} % largest error of the operator"]
        gain = [r["truth"]["feed_operator_superposition"] - r["truth"]["feed_operator"] for r in some]
        out += [f"\\newcommand{{\\jtMade{stem}SquareLo}}{{{min(gain):+.3f}}} % {kind}: least gain of the square over superposition alone, against the truth",
                f"\\newcommand{{\\jtMade{stem}SquareHi}}{{{max(gain):+.3f}}} % the largest",
                f"\\newcommand{{\\jtMade{stem}AloneCloser}}{{{word(sum(g < 0 for g in gain))}}} % {kind}: sets where superposition alone is closer to the truth"]
    return "\n".join(out)


def main() -> None:
    tests = [t for t in read_tests().accepted if t.test != LEFT_OUT]
    rows = run(np.array([t.feed_fraction for t in tests]))
    mt.write("tab-jaw-made", table(rows), by=Path(__file__).name)
    mt.write("numbers-jaw-made", numbers(rows), by=Path(__file__).name)
    print("the made products: tab-jaw-made.tex and numbers-jaw-made.tex written to", mt.OUT)


if __name__ == "__main__":
    main()
