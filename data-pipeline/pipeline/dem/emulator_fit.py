"""The fit of an emulator that checks itself, and what a region owes to it (DM-074 and DM-075).

The studies of 2026 fitted their emulators from 8 starts of 300 steps (``history_match.fit_gp``). On the 24 runs of the size-law study that
climb stops below the maximum of the likelihood, and the count of candidates in the acceptance box follows the fit. Two things answer it,
for the next matching; the studies already made keep the fit they fixed before their runs.

``fit_checked`` climbs from ``LEAST_STARTS`` starts and then adds starts in batches until at least ``REACHED`` of them end within ``AGREE`` of
the best log marginal likelihood; it states how many did, and says so when ``MAX_STARTS`` starts were not enough. The agreement alone is no
check: of the first 8 climbs on the throughput of that study 5 agree at 3.268, and the best of 40 is 3.608. The least number
of starts answers that: a maximum that one start in ten climbs to is missed by 48 starts with probability 0.9^48 = 0.6 percent. Neither
is a proof that the best found is the maximum.

``region_range`` counts the region again with every pair of emulators, and every choke screen, whose likelihood the data do not tell apart
from the best: the losses of log likelihood of the emulators and the screen, added, at most ``DISTANCE``. The distance is half the 95 percent
quantile of chi-squared with one degree of freedom (3.841 / 2), the interval of one parameter read from its profile. With 24 runs and
ten hyperparameters that set is large. The counts over it are not a probability: they say which conclusions rest on the fit.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Sequence

import numpy as np

from . import history_match as hm
from . import hm_document as hd

AGREE = 0.01          # two climbs reached the same likelihood when their logarithms differ by at most this [dimensionless]
REACHED = 3           # the climbs that must reach the best likelihood [climbs]
LEAST_STARTS = 48     # the climbs made before any agreement counts [climbs]
BATCH = 8             # the climbs added at a time after them [climbs]
MAX_STARTS = 192      # the climbs after which the fit says that the best was not reached often enough [climbs]
ITERATIONS = 1200     # the length of a climb [Adam iterations]; of 40 climbs on the net power of the size-law study 10 arrive in 600, 15 in 1200, 16 in 2400
DISTANCE = 1.92       # the loss of log likelihood up to which a fit is not told apart from the best [dimensionless]


@dataclass(frozen=True)
class CheckedFit:
    """The best emulator found, the climbs made, how many reached it, and every end within ``DISTANCE`` of it, the best first."""

    fit: hm.GaussianProcess
    starts: int
    reached: int
    near: tuple[hm.GaussianProcess, ...]

    @property
    def found(self) -> bool:
        return self.reached >= REACHED

    def loss(self, other: hm.GaussianProcess) -> float:
        """How much log likelihood ``other`` loses against the best."""
        return self.fit.hyper["log_marginal_likelihood"] - other.hyper["log_marginal_likelihood"]


def fit_checked(x: np.ndarray, y: np.ndarray, *, noise_variance: float | None = None, seed: int = hm.GP_SEED, iterations: int = ITERATIONS,
                least: int = LEAST_STARTS, batch: int = BATCH, most: int = MAX_STARTS) -> CheckedFit:
    """Maximise the log marginal likelihood of ``history_match.fit_gp`` from at least ``least`` starts and until ``REACHED`` climbs agree on it, or
    ``most`` were made. ``noise_variance`` holds the noise at a measured value, as there."""
    if noise_variance is not None and not (math.isfinite(noise_variance) and noise_variance > 0.0):
        raise ValueError(f"a measured noise variance is positive and finite, not {noise_variance}")
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    sd = float(y.std()) if float(y.std()) > 1e-12 else 1.0
    ys, noise = (y - y.mean()) / sd, None if noise_variance is None else noise_variance / sd ** 2
    rng, ends = np.random.default_rng(seed), []
    for s in range(most):
        f, theta = hm._ascend(hm.start_point(s, x.shape[1], rng), x, ys, iterations, noise)
        if math.isfinite(f):
            ends.append((f, s, theta))
        if s + 1 >= least and (s + 1 - least) % batch == 0 and _reached(ends) >= REACHED:
            break
    if not ends:
        raise ValueError("no hyperparameters gave a positive definite kernel")
    best = max(ends)[0]
    near = sorted((e for e in ends if best - e[0] <= DISTANCE), key=lambda e: (-e[0], e[1]))
    fits = tuple(hm.GaussianProcess(x, y, theta, start) for _, start, theta in near)
    return CheckedFit(fits[0], s + 1, _reached(ends), fits)


def _reached(ends: Sequence[tuple]) -> int:
    top = max((e[0] for e in ends), default=0.0)
    return sum(top - e[0] <= AGREE for e in ends)


def analyse_checked(waves: Sequence[dict], space: hm.Space, wave: int, rule: str = hm.FAILED_RUN_RULE,
                    v_sim: Mapping[str, float] | None = None) -> tuple[hm.Region, dict | None]:
    """``history_match.analyse`` with emulators that check themselves, and what its counts owe to them: null when no emulator is fitted."""
    made: dict[int, CheckedFit] = {}

    def fit(x: np.ndarray, y: np.ndarray, *, noise_variance: float | None = None) -> hm.GaussianProcess:
        checked = fit_checked(x, y, noise_variance=noise_variance)
        made[id(checked.fit)] = checked
        return checked.fit

    region = hm.analyse(waves, space, wave, rule, v_sim, fit=fit)
    if region.emulators is None:
        return region, None
    fits = {j: made[id(e)] for j, e in region.emulators.items()}
    screen = None if region.screen is None else made[id(region.screen)]
    return region, {"fits": {name: {"starts": c.starts, "reached": c.reached, "found": c.found, "near": len(c.near)}
                             for name, c in (*fits.items(), *(() if screen is None else (("choke_screen", screen),)))},
                    "iterations": ITERATIONS, "agree": AGREE, "needed": REACHED, "least_starts": LEAST_STARTS, "distance": DISTANCE,
                    **region_range(region, fits, screen, hm.candidates(wave, space.dimension))}


def region_range(region: hm.Region, fits: Mapping[str, CheckedFit], screen: CheckedFit | None, u: np.ndarray) -> dict:
    """The candidates ``u`` the region holds and those of them in the acceptance box: with the best fits, and the least and the most over
    every combination of fits within ``DISTANCE``."""
    first, second = hm.OUTPUTS
    sides = {j: _sets(region, j, fits[j], u) for j in hm.OUTPUTS}
    kept = [(0.0, np.packbits(np.ones(len(u), dtype=bool)))] if screen is None else _distinct(
        (screen.loss(g), np.packbits(g.predict(u)[0] >= 0.0)) for g in screen.near)
    counts, combinations = [], 0
    for loss_1, keep_1, box_1 in sides[first]:
        for loss_2, keep_2, box_2 in sides[second]:
            for loss_3, passed in kept:
                if loss_1 + loss_2 + loss_3 <= DISTANCE:
                    combinations += 1
                    both = keep_1 & keep_2 & passed
                    counts.append((_count(both), _count(both & box_1 & box_2)))
    ranges = {}
    for i, name in enumerate(("region", "in_box")):
        values = [c[i] for c in counts]
        ranges[name] = {"best": values[0], "least": min(values), "most": max(values)}
    return {"combinations": combinations, **ranges}


def _sets(region: hm.Region, j: str, checked: CheckedFit, u: np.ndarray) -> list[tuple]:
    """Per emulator of the output ``j`` within the distance: its loss, the candidates it does not rule out and those it puts in the box."""
    low, high = hd.BOX_THROUGHPUT if j == "throughput" else hd.BOX_POWER

    def one(g: hm.GaussianProcess) -> tuple:
        mean, var = g.predict(u)
        keep = hm.implausibility(mean, var, region.v_obs[j], hm.V_DISC[j] + region.v_sim.get(j, 0.0)) <= hm.THRESHOLD
        ratio = np.exp(mean)
        return checked.loss(g), np.packbits(keep), np.packbits((ratio >= low) & (ratio <= high))

    return _distinct(one(g) for g in checked.near)


def _distinct(rows) -> list[tuple]:
    """The rows whose sets differ, each with the least loss that gives them (the rows come with the best first)."""
    seen: dict[tuple, tuple] = {}
    for row in rows:
        seen.setdefault(tuple(s.tobytes() for s in row[1:]), row)
    return list(seen.values())


def _count(packed: np.ndarray) -> int:
    return int(np.bitwise_count(packed).sum())
