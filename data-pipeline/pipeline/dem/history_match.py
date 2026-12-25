"""History matching of the laboratory-jaw particle simulation against the measured throughput and net power (DM-035 to DM-043).

The particle simulation of the laboratory jaw of Barrios et al. 2020 (``crushdem``, the case ``single_particle``, the product's until 0.21.000) gives a
throughput of 2.2 to 2.9 times the measured one and, with the measured throughput imposed, 0.12 to 0.28 of the measured net power. The
published package 0.10.0 exposes the parameters that set the work per kilogram as optional fields of the case's ``Settings`` (CD-029).
History matching (Craig et al. 1997; Vernon, Goldstein and Bower 2010, https://doi.org/10.1214/10-BA524) asks which parts of the space
of those parameters the measurement does not rule out, wave by wave: a wave of runs is made, a Gaussian-process emulator of each output
is fitted to every completed run so far, and the next wave is drawn from the points whose emulated outputs are not implausible against
the measurement. This module is the tool; it runs no study by itself: the waves are run by whoever calls ``run_wave`` or the command
``python data-pipeline/run.py history-match`` (a wave of nine runs at the calibration feed is about an hour of wall time on nine cores).

The seven parameters (``parameter_space``, ranges fixed before any run): ``fracture_energy_scale`` 0.5 to 8 and ``damage_gamma`` 0.25 to 4
times the released value, both on a log scale; ``restitution_ore_ore`` and ``restitution_ore_steel`` 0.10 to 0.60;
``rolling_friction_scale`` 0 to 4; ``throw_m`` 0.006 to 0.012 [m]; ``nip_angle_deg`` 15 to 25 [degrees]. Every design is in the unit cube
(the log parameters on their logarithm) and mapped to the parameters' own values by ``Space``.

The outputs of a run are z1 = log(whole-run throughput / measured throughput) and z2 = log(whole-run net power / measured net power),
both read from the run's record through ``document._simulation_block``, the derivation of the product's own document, never recomputed
here. A run that does not complete is recorded with its status and never repaired (DM-003). Which runs an emulator sees is the failed-run
rule of the wave (``FAILED_RUN_RULES``, DM-042): under the rule of 2026-12-08 only a run that completed; under the rule of 2026-12-12 (the
primary one from wave 3) also a run that stalled or reached the stroke limit, with its whole-run figures: as ``drained`` when its batch
passed at least 99 percent of its mass, as ``choked`` (its throughput an upper bound, marked so) below that. A worker error never enters;
a ``ContactOverflowError`` is run again once with the package's ``max_contacts`` at 64. Under the rule ``2026-12-12-choke-screen`` (the
primary one from wave 4, DM-043) a choked run is no value of the emulators: they see the complete and drained runs, and a least-squares
Gaussian-process classifier (Rasmussen and Williams 2006, section 6.5) on labels +1 (complete or drained) and -1 (choked) rules out a
candidate whose predicted label is below 0. Every calibration wave states its region under the three rules.

The emulator (``GaussianProcess``) is numpy only (neither scipy nor scikit-learn is in the pipeline environment): a squared-exponential
kernel with one length scale per parameter, a constant mean (the generalised least squares estimate, with its uncertainty in the
predictive variance), a nugget, the hyperparameters by maximising the log marginal likelihood from a multistart of Adam on the analytic
gradient (a fixed seed; the best value seen is kept). The leave-one-out standardized errors use the closed form of the plug-in mean.

Implausibility: I_j(x) = |0 - mu_j(x)| / sqrt(s_j(x)^2 + v_obs_j + v_disc_j); v_obs is the digitisation noise of the measurement over the
measured value, squared (the difference of the two digitisation passes taken as one standard deviation; zero for a power the paper
states in its text, as the product's document does); v_disc is 0.10 squared for the throughput and 0.15 squared for the net power. A
point is not implausible when the largest I_j is at most 3.

The size-law space (``--space size-law``, DM-051 to DM-053) adds an eighth parameter, ``size_exponent``, the exponent phi of the median
fracture energy E50(d) = E_inf [1 + (d0/d)^phi] of the paper ore, linear over 1.30 to 2.30 with the released value 1.82 (the largest phi
of Tavares 2022 Table 1 is 2.30; below 1.30 the two coarse anchors of the ore are not fitted exactly, the amendment of 2026-12-13). The
package release 0.11.0 (CD-030) refits E_inf and d0 through the two coarse single-particle classes at each phi; the seven parameters keep
their ranges and scales. Its waves live in a runs folder of their own: a wave file of the other space in a folder is refused, in both
directions, before anything is designed, run or written. The document of each study (``--document``) is built from the wave files of its
own folder: ``dem/history-match.json`` for the seven parameters, ``dem/history-match-size-law.json`` with ``--space size-law`` (DM-054).

The design of a calibration wave after an empty region (DM-057, the amendment of 2026-12-22 of the methods plan, decision 3). The protocol
does not say how to design a wave after an empty region before wave 4; it is written here before any further run: "When the region of
the wave before it is empty under the primary rule, the nine points are drawn by the same maximin rule from the candidates that are not
implausible under the rule of 2026-12-12 and that the choke screen keeps. If that set is empty as well, the nine points come from the
1,000 candidates (1 percent) of least implausibility under the primary rule. [...] The wave file states the source: a ``design.method``
of its own, with the rule and the counts. Waves 1 to 4 then always run. Clause 1, kill 1 and kill 3 are read at wave 4 under the primary
rule, and the held-out waves are drawn from wave 4's region under that rule, as written. If wave 4's primary region is empty, kill 1 fires
as written." The method is ``empty_region_fallback`` (``fallback_pool``); it applies to waves 2 to 4 at the calibration feed only.

A wave file (``wave-NN.json`` in the runs folder; ``wave-NN-<feed>.json`` for a held-out feed) holds the design, every run, the failed
runs, the emulator and the region. Re-running a wave takes its design from its file and its runs from the store: nothing runs twice.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import contextlib
import dataclasses
import hashlib
import json
import math
import multiprocessing
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Mapping, Sequence

import numpy as np

from . import points as P
from . import runs as R

PIN = "0.11.0"                     # the pinned release (requirements-precompute.txt): it adds Settings.size_exponent (CD-030)
SEVEN_MIN = "0.10.0"               # the least release the seven-parameter space runs on (CD-029, DM-041)
SIZE_LAW_MIN = "0.11.0"            # the least release the size-law space runs on (CD-030, DM-053)
INSTALL_LINE = f'uv pip install --python .venv-pipeline/Scripts/python.exe "crushdem[jit]=={PIN}"'
SCHEMA = "chancadem.hm.wave/v1"
CALIBRATION_FEED = "63/52"
FEEDS = tuple(p.feed_class for p in P.POINTS)
OUTPUTS = ("throughput", "net_power")
STATUSES = ("complete", "stalled", "max_strokes", "max_wall_time", "overlap_error", "worker_error")
WAVE_STATUSES = ("designed", "analysed")
DESIGN_METHODS = ("maximin_latin_hypercube", "non_implausible_rejection", "empty_region_fallback")
FALLBACK_WAVES = (2, 3, 4)         # the calibration waves the fallback may design after an empty region (DM-057): never a held-out feed, never wave 5
FALLBACK_LEAST = 1000              # the candidates of least primary implausibility the last fallback pool holds [points] (1 percent of N_CANDIDATES)
FALLBACK_SOURCES = ("2026-12-12-screened", "least_implausibility")
WAVE_SIZE = 9                      # the runs of a wave [runs]
N_CANDIDATES = 100_000             # the uniform candidate set a later wave is drawn from [points]
THRESHOLD = 3.0                    # a point is not implausible when its largest implausibility is at most this [dimensionless]
V_DISC = {"throughput": 0.10 ** 2, "net_power": 0.15 ** 2}   # the model discrepancy variances in log terms [dimensionless]
MIN_COMPLETED = 3                  # the completed runs an emulator needs [runs]
LHS_TRIES = 2000                   # the random hypercubes the maximin one is chosen from [designs]
GP_STARTS = 8                      # the multistart of the hyperparameter search [starts]
GP_ITERATIONS = 300                # Adam steps of each start [steps]
JITTER = 1.0e-8                    # added to the diagonal of the standardized kernel [dimensionless]
DESIGN_SEED = 20261208             # the seeds are fixed so a design and a fit are reproduced
GP_SEED = 20261209
CANDIDATE_SEED = 20261210
RUN_SETTINGS = P.RunSettings(frames=None)    # the product's run settings, with no frames (a study run needs none)
FAILED_RUN_RULES = ("2026-12-08", "2026-12-12", "2026-12-12-choke-screen")   # the failed-run rules (DM-042, DM-043); the last is primary
SCREEN_RULE = "2026-12-12-choke-screen"
FAILED_RUN_RULE = FAILED_RUN_RULES[-1]
DRAINED_SHARE = 0.99               # a stopped run whose batch passed at least this share of its mass enters as drained [dimensionless]
PROGRESS_SHARE = 1e-3               # the share of the batch that counts as progress in the package's stall rule [dimensionless]
PARTIAL_STATUSES = ("stalled", "max_strokes")   # the stopped runs the rule of 2026-12-12 admits
ENTRIES = ("complete", "drained", "choked")
OVERFLOW_ERROR = "ContactOverflowError"
RERUN_MAX_CONTACTS = 64            # the package's max_contacts of the one run again after a contact overflow [contacts per sphere]


class PackageTooOld(RuntimeError):
    """crushdem is absent or below the release the space needs (the message carries the install line)."""


class SpaceMismatch(ValueError):
    """A wave file states other parameters than the space the command runs (the message names both lists)."""


class StepShareError(RuntimeError):
    """A run at another share of the case's time step did not go as asked (``_worker``): the case did not build its simulation through the
    wrapper, the step its record states is not the reduced one, or the service interval is not a whole number of steps. It is an error of
    the command, never a result of the run."""


class NoNextWave(RuntimeError):
    """The next wave cannot be designed: the non-implausible region is empty, or the wave before it has no analysed file."""


# --- the package ----------------------------------------------------------------------------------------------------------------------

def installed_crushdem_version() -> str | None:
    """The installed ``crushdem`` version, or None when it is not installed."""
    try:
        from importlib.metadata import PackageNotFoundError, version

        return version("crushdem")
    except PackageNotFoundError:
        return None


def _version_tuple(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


def require_crushdem(minimum: str = SEVEN_MIN) -> str:
    """The installed version when it is ``minimum`` or later; otherwise ``PackageTooOld`` naming the minimum and the install line of the
    pinned release (nothing runs or is written)."""
    v = installed_crushdem_version()
    if v is None or _version_tuple(v) < _version_tuple(minimum):
        raise PackageTooOld(f"history-match needs crushdem {minimum} or later, the release whose Settings carry the parameters of the space "
                            f"(installed: {v or 'none'}); install it with `{INSTALL_LINE}`")
    return v


def package_released(size_law: bool = False) -> dict[str, float]:
    """The seven parameters at the values the package's product case takes (``Settings.energy_parameters`` and the throw and nip angle);
    with ``size_law`` also ``size_exponent``, the phi of the package's jaw ore."""
    st = R.package_settings(P.STUDIED_CASE)
    ep = st.energy_parameters()
    out = {k: float(ep[k]) for k in PARAMETER_NAMES if k in ep}
    out.update(throw_m=float(st.throw_m), nip_angle_deg=float(st.nip_angle_deg))
    if size_law:
        from crushdem.machines.jaw import jaw_ore_barrios2020

        out["size_exponent"] = float(jaw_ore_barrios2020().phi)
    return out


def package_measured(feed: str):
    """The package's measurement of a feed class (throughput, net power, their digitisation noise and sources)."""
    from crushdem.cases import barrios2020 as case

    return case.measured(feed)


def point_for(feed: str) -> P.Point:
    """The product's operating point of a feed class; a class outside the paper's three is a ``ValueError`` that lists them."""
    for p in P.POINTS:
        if p.feed_class == feed:
            return p
    raise ValueError(f"unknown feed class {feed!r}: the feed classes are {', '.join(FEEDS)}")


# --- the space ------------------------------------------------------------------------------------------------------------------------

PARAMETER_NAMES = ("fracture_energy_scale", "damage_gamma", "restitution_ore_ore", "restitution_ore_steel", "rolling_friction_scale",
                   "throw_m", "nip_angle_deg")
SIZE_LAW_NAMES = PARAMETER_NAMES + ("size_exponent",)
SPACES = ("seven", "size-law")
# The exponent phi of E50(d) = E_inf [1 + (d0/d)^phi] (DM-051): the largest phi of Tavares 2022 Table 1 is 2.30; below 1.30 the two coarse
# anchors of the ore are not fitted exactly (the amendment of 2026-12-13).
SIZE_EXPONENT_RANGE = (1.30, 2.30)


@dataclass(frozen=True)
class Parameter:
    """One parameter: its range, whether the design is uniform on its logarithm, and its released value."""

    name: str
    low: float
    high: float
    log: bool
    released: float

    def to_value(self, u):
        if self.log:
            return np.exp(math.log(self.low) + np.asarray(u) * (math.log(self.high) - math.log(self.low)))
        return self.low + np.asarray(u) * (self.high - self.low)

    def to_unit(self, v):
        v = np.asarray(v, dtype=float)
        if self.log:
            return (np.log(v) - math.log(self.low)) / (math.log(self.high) - math.log(self.low))
        return (v - self.low) / (self.high - self.low)


@dataclass(frozen=True)
class Space:
    parameters: tuple[Parameter, ...]

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(p.name for p in self.parameters)

    @property
    def dimension(self) -> int:
        return len(self.parameters)

    def to_values(self, u: np.ndarray) -> list[dict[str, float]]:
        """The parameters' values of each row of a unit-cube design."""
        u = np.atleast_2d(u)
        cols = [p.to_value(u[:, i]) for i, p in enumerate(self.parameters)]
        return [{p.name: float(cols[i][r]) for i, p in enumerate(self.parameters)} for r in range(u.shape[0])]

    def to_unit(self, values: Mapping[str, float]) -> np.ndarray:
        return np.array([float(p.to_unit(values[p.name])) for p in self.parameters])

    def to_unit_many(self, values: Sequence[Mapping[str, float]]) -> np.ndarray:
        return np.array([self.to_unit(v) for v in values])

    def released_values(self) -> dict[str, float]:
        return {p.name: p.released for p in self.parameters}


def space_kind(space: Space) -> str:
    """``seven`` or ``size-law``, from the parameter names of the space (any other names are a ``ValueError``)."""
    if space.names == PARAMETER_NAMES:
        return "seven"
    if space.names == SIZE_LAW_NAMES:
        return "size-law"
    raise ValueError(f"the space has the parameters {', '.join(space.names)}, which are neither the seven nor the size-law eight")


def parameter_space(released: Mapping[str, float] | None = None, kind: str = "seven") -> Space:
    """The space of the seven parameters (``kind="seven"``) or of the eight of the size-law space (``kind="size-law"``, ``size_exponent``
    last). ``released`` (default: the package's product case) sets the released value of each, and the range of ``damage_gamma`` is 0.25 to
    4 times its released value."""
    if kind not in SPACES:
        raise ValueError(f"unknown space {kind!r}: the spaces are {', '.join(SPACES)}")
    names = SIZE_LAW_NAMES if kind == "size-law" else PARAMETER_NAMES
    rel = dict(package_released(size_law=kind == "size-law") if released is None else released)
    missing = [n for n in names if n not in rel]
    if missing:
        raise ValueError(f"the released values lack {', '.join(missing)}")
    g = float(rel["damage_gamma"])
    spec = {"fracture_energy_scale": (0.5, 8.0, True), "damage_gamma": (0.25 * g, 4.0 * g, True), "restitution_ore_ore": (0.10, 0.60, False),
            "restitution_ore_steel": (0.10, 0.60, False), "rolling_friction_scale": (0.0, 4.0, False), "throw_m": (0.006, 0.012, False),
            "nip_angle_deg": (15.0, 25.0, False),
            "size_exponent": (*SIZE_EXPONENT_RANGE, False)}
    return Space(tuple(Parameter(n, *spec[n], float(rel[n])) for n in names))


# --- the design -----------------------------------------------------------------------------------------------------------------------

def min_distance(u: np.ndarray) -> float:
    """The smallest distance between two rows (the maximin criterion)."""
    d = np.sqrt(((u[:, None, :] - u[None, :, :]) ** 2).sum(axis=2))
    return float(d[np.triu_indices(len(u), 1)].min())


def strata_counts(u: np.ndarray, n: int) -> np.ndarray:
    """For each column of a unit-cube design, the points in each of ``n`` equal strata (shape columns by strata)."""
    idx = np.minimum((np.asarray(u) * n).astype(int), n - 1)
    return np.array([np.bincount(idx[:, k], minlength=n) for k in range(idx.shape[1])])


def latin_hypercube(n: int, d: int, seed: int, tries: int = LHS_TRIES) -> np.ndarray:
    """The maximin Latin hypercube of ``n`` points in ``d`` dimensions: the best of ``tries`` random hypercubes (one point in each of ``n``
    strata of every column, at a random place inside it) by the smallest distance between two points. Fixed seed, same design."""
    rng = np.random.default_rng(seed)
    best, best_d = None, -1.0
    for _ in range(tries):
        u = (np.argsort(rng.random((n, d)), axis=0) + rng.random((n, d))) / n
        m = min_distance(u)
        if m > best_d:
            best, best_d = u, m
    return best


def maximin_subset(u: np.ndarray, k: int) -> np.ndarray:
    """``k`` rows of ``u`` chosen greedily to maximise the smallest distance between two of them, from its first row (``u`` comes from a
    seeded random draw, so the first row is a random survivor)."""
    k = min(k, len(u))
    chosen = [0]
    nearest = np.sqrt(((u - u[0]) ** 2).sum(axis=1))
    for _ in range(k - 1):
        nxt = int(np.argmax(nearest))
        chosen.append(nxt)
        nearest = np.minimum(nearest, np.sqrt(((u - u[nxt]) ** 2).sum(axis=1)))
    return u[chosen]


# --- the emulator -------------------------------------------------------------------------------------------------------------------

def _sq_distance(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    d2 = (a ** 2).sum(1)[:, None] + (b ** 2).sum(1)[None, :] - 2.0 * a @ b.T
    return np.maximum(d2, 0.0)


def _lml(theta: np.ndarray, x: np.ndarray, y: np.ndarray) -> tuple[float, np.ndarray]:
    """The concentrated log marginal likelihood (constant mean at its generalised least squares value) and its gradient in the logarithms
    of the length scales, the signal variance and the noise variance."""
    n, d = x.shape
    ell, sf2, sn2 = np.exp(theta[:d]), math.exp(theta[d]), math.exp(theta[d + 1])
    sq = ((x[:, None, :] - x[None, :, :]) ** 2) / ell ** 2
    kf = np.exp(-0.5 * sq.sum(axis=2))
    k = sf2 * kf + (sn2 + JITTER) * np.eye(n)
    try:
        chol = np.linalg.cholesky(k)
    except np.linalg.LinAlgError:
        return -np.inf, np.zeros(d + 2)
    kinv = np.linalg.inv(k)
    one = np.ones(n)
    ki1 = kinv @ one
    mu = float(ki1 @ y) / float(ki1 @ one)
    r = y - mu
    alpha = kinv @ r
    lml = -0.5 * float(r @ alpha) - float(np.log(np.diag(chol)).sum()) - 0.5 * n * math.log(2.0 * math.pi)
    w = np.outer(alpha, alpha) - kinv
    skf = sf2 * kf
    g = np.empty(d + 2)
    g[:d] = 0.5 * np.einsum("ij,ijk->k", w * skf, sq)
    g[d] = 0.5 * float((w * skf).sum())
    g[d + 1] = 0.5 * float(np.trace(w)) * sn2
    return lml, g


def _bounds(d: int, noise: float | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Bounds of the logarithms of the hyperparameters on standardized outputs: length scales 0.05 to 50 on the unit cube, signal variance
    0.01 to 100, noise variance 1e-6 to 1, or the one value ``noise`` when it is measured and not fitted."""
    lo = np.r_[np.full(d, math.log(0.05)), math.log(1e-2), math.log(1e-6 if noise is None else noise)]
    hi = np.r_[np.full(d, math.log(50.0)), math.log(1e2), math.log(1.0 if noise is None else noise)]
    return lo, hi


def _ascend(theta0: np.ndarray, x: np.ndarray, y: np.ndarray, iterations: int, noise: float | None = None) -> tuple[float, np.ndarray]:
    """Adam on the log marginal likelihood from ``theta0`` inside the bounds; the best point seen."""
    lo, hi = _bounds(x.shape[1], noise)
    theta = np.clip(theta0, lo, hi)
    m, v = np.zeros_like(theta), np.zeros_like(theta)
    best, best_theta = -np.inf, theta.copy()
    for t in range(1, iterations + 1):
        f, g = _lml(theta, x, y)
        if f > best:
            best, best_theta = f, theta.copy()
        lr = 0.1 * 0.05 ** (t / iterations)
        m = 0.9 * m + 0.1 * g
        v = 0.999 * v + 0.001 * g * g
        theta = np.clip(theta + lr * (m / (1 - 0.9 ** t)) / (np.sqrt(v / (1 - 0.999 ** t)) + 1e-8), lo, hi)
    f, _ = _lml(theta, x, y)
    return (f, theta) if f > best else (best, best_theta)


class GaussianProcess:
    """A Gaussian process on ``x`` (rows in the unit cube) with a constant mean, a squared-exponential kernel with one length scale per
    column and a nugget; ``hyper`` states the fitted hyperparameters in the units of the output."""

    def __init__(self, x: np.ndarray, y: np.ndarray, theta: np.ndarray, start: int = 0):
        self.x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)
        self.n, self.d = self.x.shape
        self.y = y
        self._y0 = float(y.mean())
        self._sd = float(y.std()) if float(y.std()) > 1e-12 else 1.0
        ys = (y - self._y0) / self._sd
        self.theta = np.asarray(theta, dtype=float)
        self._ell = np.exp(self.theta[: self.d])
        self._sf2, self._sn2 = math.exp(self.theta[self.d]), math.exp(self.theta[self.d + 1])
        lml, _ = _lml(self.theta, self.x, ys)
        sq = _sq_distance(self.x / self._ell, self.x / self._ell)
        k = self._sf2 * np.exp(-0.5 * sq) + (self._sn2 + JITTER) * np.eye(self.n)
        self._kinv = np.linalg.inv(k)
        one = np.ones(self.n)
        self._ki1 = self._kinv @ one
        self._denom = float(self._ki1 @ one)
        self._mu = float(self._ki1 @ ys) / self._denom
        self._alpha = self._kinv @ (ys - self._mu)
        self.hyper = {"length_scale": [float(v) for v in self._ell], "signal_variance": self._sf2 * self._sd ** 2,
                      "noise_variance": self._sn2 * self._sd ** 2, "mean": self._y0 + self._mu * self._sd,
                      "log_marginal_likelihood": lml - self.n * math.log(self._sd), "output_scale": self._sd, "start": int(start)}

    def predict(self, xs: np.ndarray, chunk: int = 20000) -> tuple[np.ndarray, np.ndarray]:
        """The posterior mean and variance of the latent function (the nugget is not part of it) at the rows of ``xs``."""
        xs = np.atleast_2d(np.asarray(xs, dtype=float))
        means, variances = [], []
        a = self.x / self._ell
        for i in range(0, len(xs), chunk):
            ks = self._sf2 * np.exp(-0.5 * _sq_distance(xs[i:i + chunk] / self._ell, a))
            means.append(self._mu + ks @ self._alpha)
            kk = ks @ self._kinv
            var = self._sf2 - (kk * ks).sum(axis=1) + (1.0 - ks @ self._ki1) ** 2 / self._denom
            variances.append(np.maximum(var, 0.0))
        return self._y0 + self._sd * np.concatenate(means), self._sd ** 2 * np.concatenate(variances)

    def loo(self) -> dict:
        """Leave-one-out at the fitted hyperparameters (closed form, the constant mean held at its fitted value): the standardized errors
        (observed minus predicted over the predictive standard deviation of the observation), their mean square and the root mean square
        error in the units of the output."""
        diag = np.diag(self._kinv)
        e = self._alpha / np.sqrt(diag)
        err = self._alpha / diag * self._sd
        return {"n": int(self.n), "standardized_errors": [float(v) for v in e], "mean_square": float(np.mean(e ** 2)),
                "max_abs": float(np.abs(e).max()), "rmse": float(math.sqrt(float(np.mean(err ** 2))))}


def start_point(s: int, d: int, rng: np.random.Generator) -> np.ndarray:
    """The point the climb number ``s`` begins from, for ``d`` parameters: the first a fixed one, the rest drawn from ``rng`` in turn."""
    if s == 0:
        return np.r_[np.zeros(d), 0.0, math.log(1e-3)]
    return np.r_[rng.uniform(math.log(0.2), math.log(3.0), d), rng.uniform(math.log(0.3), math.log(3.0)), rng.uniform(math.log(1e-4), math.log(1e-1))]


def fit_gp(x: np.ndarray, y: np.ndarray, *, seed: int = GP_SEED, starts: int = GP_STARTS, iterations: int = GP_ITERATIONS,
           noise_variance: float | None = None) -> GaussianProcess:
    """Fit the emulator by maximising the log marginal likelihood from ``starts`` starts (the first a fixed one, the rest drawn from the
    seed), on the standardized output. ``noise_variance`` (in the units of the output, squared) holds the noise at a measured value; by
    default it is fitted."""
    if noise_variance is not None and not (math.isfinite(noise_variance) and noise_variance > 0.0):
        raise ValueError(f"a measured noise variance is positive and finite, not {noise_variance}")
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n, d = x.shape
    sd = float(y.std()) if float(y.std()) > 1e-12 else 1.0
    ys = (y - y.mean()) / sd
    rng = np.random.default_rng(seed)
    best, best_theta, best_start = -np.inf, None, 0
    for s in range(starts):
        f, theta = _ascend(start_point(s, d, rng), x, ys, iterations, None if noise_variance is None else noise_variance / sd ** 2)
        if f > best:
            best, best_theta, best_start = f, theta, s
    if best_theta is None:
        raise ValueError("no hyperparameters gave a positive definite kernel")
    return GaussianProcess(x, y, best_theta, best_start)


# --- the implausibility ---------------------------------------------------------------------------------------------------------------

def implausibility(mean, var, v_obs, v_disc):
    """I(x) = |0 - mu(x)| / sqrt(s(x)^2 + v_obs + v_disc): the distance of the emulated output from its target (zero, the measurement in
    log terms) in standard deviations of the emulator, the observation and the model discrepancy together."""
    return np.abs(np.asarray(mean, dtype=float)) / np.sqrt(np.asarray(var, dtype=float) + v_obs + v_disc)


def observation_variances(measured) -> dict[str, float]:
    """The variance of the measurement in log terms: the digitisation noise over the measured value, squared. A net power the paper states
    in its text carries no digitisation noise (as in the product's document)."""
    power_noise = 0.0 if str(measured.net_power_source).startswith("text") else measured.net_power_noise_kw
    return {"throughput": (measured.throughput_noise_kg_h / measured.throughput_kg_h) ** 2,
            "net_power": (power_noise / measured.net_power_kw) ** 2}


def outputs_of(throughput_kg_h, net_power_kw, measured) -> dict[str, float] | None:
    """z1 and z2 of a run, or None when either output is absent or not positive and finite (the logarithm does not exist)."""
    if throughput_kg_h is None or net_power_kw is None:
        return None
    if not (math.isfinite(throughput_kg_h) and math.isfinite(net_power_kw) and throughput_kg_h > 0.0 and net_power_kw > 0.0):
        return None
    return {"throughput": math.log(throughput_kg_h / measured.throughput_kg_h), "net_power": math.log(net_power_kw / measured.net_power_kw)}


# --- the run of a point ---------------------------------------------------------------------------------------------------------------

def settings_for(values: Mapping[str, float]):
    """The package's settings of the studied case with the seven parameters, or the eight of the size-law space (``size_exponent``
    included), replaced (``dataclasses.replace`` on its ``Settings``)."""
    names = _names_of(values, "the values")
    return dataclasses.replace(R.package_settings(P.STUDIED_CASE), **{n: float(values[n]) for n in names})


def _names_of(values: Mapping[str, float], what: str) -> tuple[str, ...]:
    """The eight names when ``size_exponent`` is among the values, else the seven; the values must hold exactly those (``ValueError``)."""
    names = SIZE_LAW_NAMES if "size_exponent" in values else PARAMETER_NAMES
    unknown = sorted(set(values) - set(names))
    missing = [n for n in names if n not in values]
    if missing or unknown:
        raise ValueError(f"{what} are the seven {', '.join(PARAMETER_NAMES)} or the eight of the size-law space (with size_exponent); "
                         f"missing: {', '.join(missing) or 'none'}; unknown: {', '.join(unknown) or 'none'}")
    return names


def hm_run_key(point: P.Point, settings: P.RunSettings, values: Mapping[str, float], package_id: tuple[str, str] | None = None,
               max_contacts: int | None = None) -> str:
    """The key of a stored run: the sha256 digest of the point, the run settings, the seven values (the eight when ``size_exponent`` is
    among them; a payload of seven is the one it always was), the package version and the bytes of the
    installed package (``package_id``, a version and a digest, defaults to the installed one), and the package's ``max_contacts`` when a
    run sets it (a run that does not keeps the key it had). Another value of any of the seven never gives the same key."""
    names = _names_of(values, "the key needs the values")
    version, digest = package_id if package_id is not None else (R.package_version(), R.package_digest())
    payload = {"case": P.STUDIED_CASE, "point": dataclasses.asdict(point), "settings": dataclasses.asdict(settings),
               "parameters": {n: float(values[n]) for n in sorted(names)}, "package": version, "files": digest}
    if max_contacts is not None:
        payload["max_contacts"] = int(max_contacts)
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def outcome_of_record(record: dict, point: P.Point, throw_m: float) -> dict:
    """The status, the whole-run throughput [kg/h] and net power [kW] and the masses of the batch [kg] (fed, passed, still to feed) of a
    run's record, through the product's document (``document._simulation_block``): never recomputed here."""
    from ..model.crusher import labjaw
    from . import document

    _, comparison = document._package()
    f80 = labjaw.class_f80_mm(point.lower_mm, point.upper_mm)
    sim, _ = document._simulation_block(comparison, point, record, f80, P.CSS_MM + 1e3 * throw_m, None, False, with_energy=False)
    return {"status": sim["status"], "error": sim["error"], "throughput_whole_run_kg_h": sim["throughput_whole_run_kg_h"],
            "net_power_whole_run_kw": sim["net_power_whole_run_kw"], "strokes": sim["strokes"], "mass_fed_kg": sim["mass_fed_kg"],
            "mass_passed_kg": sim["mass_passed_kg"], "pending_kg": sim["pending_kg"]}


def last_passage(series: Sequence[Mapping[str, Any]], batch_kg: float) -> int:
    """The index in ``series`` of the last stroke that passed more than ``PROGRESS_SHARE`` of the batch since the last stroke that did, which
    is what the package's stall rule counts as progress. The strokes after it only waited."""
    seen, k = 0.0, 0
    for i, s in enumerate(series):
        if s["passed_kg"] > seen + PROGRESS_SHARE * batch_kg:
            seen, k = s["passed_kg"], i
    return k


def passed_share(outcome: Mapping[str, Any]) -> float | None:
    """The share of its batch a run passed: the mass passed over the mass fed plus the mass still to feed; None when a mass is absent or
    the batch is empty."""
    fed, passed, pending = outcome.get("mass_fed_kg"), outcome.get("mass_passed_kg"), outcome.get("pending_kg")
    if fed is None or passed is None or pending is None or not (fed + pending > 0.0):
        return None
    return float(passed) / float(fed + pending)


def emulator_entry(status: str, share: float | None, rule: str = FAILED_RUN_RULE) -> str | None:
    """How a run enters the emulator under ``rule`` (DM-042): ``complete``, ``drained`` or ``choked``, or None when it stays out."""
    if rule not in FAILED_RUN_RULES:
        raise ValueError(f"the failed-run rule {rule!r} is outside {FAILED_RUN_RULES}")
    if status == "complete":
        return "complete"
    if rule == "2026-12-08" or status not in PARTIAL_STATUSES or share is None:     # the screen rule classifies runs as 2026-12-12 does
        return None
    return "drained" if share >= DRAINED_SHARE else "choked"


@contextlib.contextmanager
def _max_contacts(n: int | None):
    """Inside the block the package's case builds its simulation with ``max_contacts`` at ``n`` (nothing changes for None). The override
    lives in the process that opens the block (a spawned worker), and ends with it."""
    if n is None:
        yield
        return
    from crushdem.cases import barrios2020

    original = barrios2020.Simulation

    class _Simulation(original):  # type: ignore[misc, valid-type]
        def __init__(self, *args, **kwargs):
            kwargs.setdefault("max_contacts", int(n))
            super().__init__(*args, **kwargs)

    barrios2020.Simulation = _Simulation
    try:
        yield
    finally:
        barrios2020.Simulation = original


def share_key(base: str, share: float) -> str:
    """The key of a run at ``share`` times the case's time step, ``base`` the key of the same run at the case's step (which it keeps)."""
    return hashlib.sha256(json.dumps({"base": base, "step_share": share}, sort_keys=True).encode("utf-8")).hexdigest()


@contextlib.contextmanager
def _step_share(share: float):
    """Inside the block the package's case builds its simulation with ``share`` times its time step, and with ``feed_every`` divided by the
    share so that the services of the case (feed, breakage, discharge) keep their interval of simulated time (nothing changes for 1.0).
    Yields the steps of the simulations built. Like ``_max_contacts``, the override lives in the process that opens the block."""
    built: list[float] = []
    if share == 1.0:
        yield built
        return
    from crushdem.cases import barrios2020

    original = barrios2020.Simulation

    class _Simulation(original):  # type: ignore[misc, valid-type]
        def __init__(self, *args, dt, feed_every, **kwargs):
            every = feed_every / share
            if abs(every - round(every)) > 1e-9:
                raise StepShareError(f"a service interval of {feed_every} steps at {share:g} of the time step is {every:g} steps, not a "
                                     "whole number of steps")
            super().__init__(*args, dt=dt * share, feed_every=round(every), **kwargs)
            built.append(dt * share)

    barrios2020.Simulation = _Simulation
    try:
        yield built
    finally:
        barrios2020.Simulation = original


def _check_step(record: Mapping[str, Any], built: Sequence[float]) -> None:
    """``StepShareError`` unless the run built its simulation through the wrapper and its record states the step the wrapper asked for."""
    if not built:
        raise StepShareError("the case did not build its simulation through the wrapper that reduces the time step")
    stated = record["attempts"][record["final_attempt"]]["dt_s"]
    if not math.isclose(stated, built[-1], rel_tol=1e-9, abs_tol=0.0):
        raise StepShareError(f"the run records a time step of {stated:g} s, which is not the reduced one, {built[-1]:g} s")


@contextlib.contextmanager
def _case_settings(named):
    """Inside the block the product's run path (``runs.run_point``) reads ``named`` as the package's settings of the studied case. The
    override lives in the process that opens the block (a spawned worker), and ends with it."""
    original = R.package_settings
    R.package_settings = lambda name: named if name == P.STUDIED_CASE else original(name)
    try:
        yield
    finally:
        R.package_settings = original


def _worker(values: dict, feed: str, runs_dir: str, threads: int, settings: dict, max_contacts: int | None = None,
            step_share: float = 1.0) -> dict:
    """The process of one run: the product's run path with the seven values (and the package's ``max_contacts`` when given, at
    ``step_share`` times the case's time step), the record saved under their key, its outcome."""
    R.limit_threads(threads)
    st = P.RunSettings(**{**settings, "overlaps": None if settings["overlaps"] is None else tuple(settings["overlaps"]),
                          "frames": None if settings["frames"] is None else tuple(settings["frames"])})
    point = point_for(feed)
    try:
        with _case_settings(settings_for(values)), _max_contacts(max_contacts), _step_share(step_share) as built:
            raw = R.run_point(point, st, P.STUDIED_CASE)
        key = hm_run_key(point, st, values, max_contacts=max_contacts)
        if step_share != 1.0:
            _check_step(raw.record, built)
            key = share_key(key, step_share)
        raw = dataclasses.replace(raw, key=key)
        R.save_raw(Path(runs_dir), raw)
        return {**outcome_of_record(raw.record, point, values["throw_m"]), "wall_s": raw.wall_s, "origin": "ran"}
    except StepShareError:
        raise
    except Exception as exc:                               # a run that cannot finish is a result to record, never to repair
        return {"status": "worker_error", "error": f"{type(exc).__name__}: {exc}", "throughput_whole_run_kg_h": None,
                "net_power_whole_run_kw": None, "strokes": None, "mass_fed_kg": None, "mass_passed_kg": None, "pending_kg": None,
                "wall_s": None, "origin": "ran"}


class PackageRunner:
    """The run function of the study: each point is the studied case with the seven values, run through the product's run path in
    spawned processes (at most ``jobs``, each of at most ``threads`` threads) and stored under its key; a run that exists is loaded."""

    def __init__(self, runs_dir: str | Path, jobs: int = WAVE_SIZE, threads: int = 1, run_settings: P.RunSettings = RUN_SETTINGS,
                 log: Callable[[str], None] = print):
        self.runs_dir, self.jobs, self.threads, self.settings, self.log = Path(runs_dir), jobs, threads, run_settings, log

    def key(self, values: Mapping[str, float], feed: str, max_contacts: int | None = None) -> str:
        return hm_run_key(point_for(feed), self.settings, values, max_contacts=max_contacts)

    def run(self, values_list: list[dict], feed: str, max_contacts: int | None = None) -> list[dict]:
        point = point_for(feed)
        out: list[dict | None] = [None] * len(values_list)
        todo = []
        for i, v in enumerate(values_list):
            raw = R.load_raw(self.runs_dir, point, self.key(v, feed, max_contacts), P.STUDIED_CASE)
            if raw is None:
                todo.append(i)
            else:
                out[i] = {**outcome_of_record(raw.record, point, v["throw_m"]), "wall_s": raw.wall_s, "origin": "loaded"}
        if todo:
            sdict = dataclasses.asdict(self.settings)
            ctx = multiprocessing.get_context("spawn")
            with concurrent.futures.ProcessPoolExecutor(max_workers=max(1, min(self.jobs, len(todo))), mp_context=ctx) as pool:
                futures = {pool.submit(_worker, values_list[i], feed, str(self.runs_dir), self.threads, sdict, max_contacts): i for i in todo}
                for fut in concurrent.futures.as_completed(futures):
                    i = futures[fut]
                    out[i] = fut.result()
                    self.log(f"history-match: run {i} at {feed} ended with status {out[i]['status']}")
        return out  # type: ignore[return-value]


# --- the region of a wave ---------------------------------------------------------------------------------------------------------------

@dataclass
class Region:
    """What the emulators of the waves up to ``wave`` say about the whole space: the non-implausible points of a uniform candidate set."""

    wave: int
    waves: list[int]
    training_ids: list[str]
    reason: str | None = None
    emulators: dict[str, GaussianProcess] | None = None
    candidates: int | None = None
    survivors: np.ndarray = dataclasses.field(default_factory=lambda: np.zeros((0, 0)))
    survivor_means: dict[str, np.ndarray] = dataclasses.field(default_factory=dict)
    v_obs: dict[str, float] = dataclasses.field(default_factory=dict)
    v_sim: dict[str, float] = dataclasses.field(default_factory=dict)      # the spread between seeds, when it was measured (DM-062)
    screen: GaussianProcess | None = None
    screen_ids: list[str] = dataclasses.field(default_factory=list)
    screened_out: int | None = None

    def keeps(self, u: np.ndarray) -> np.ndarray:
        """Whether the rows of ``u`` are not implausible: an implausibility of at most the threshold and, when the choke screen applies,
        a predicted label of at least 0."""
        keep = self.implausibility(u) <= THRESHOLD
        if self.screen is not None:
            keep &= self.screen.predict(u)[0] >= 0.0
        return keep

    @property
    def non_implausible(self) -> int | None:
        return None if self.candidates is None else int(self.survivors.shape[0])

    @property
    def share(self) -> float | None:
        return None if self.candidates is None else self.survivors.shape[0] / self.candidates

    def implausibility(self, u: np.ndarray) -> np.ndarray:
        """The largest implausibility over the two outputs at the rows of ``u`` (unit cube)."""
        if self.emulators is None:
            raise ValueError(self.reason or "no emulator was fitted")
        return np.max([self._one(j, u) for j in OUTPUTS], axis=0)

    def _one(self, j: str, u: np.ndarray) -> np.ndarray:
        mean, var = self.emulators[j].predict(u)
        return implausibility(mean, var, self.v_obs[j], V_DISC[j] + self.v_sim.get(j, 0.0))


def enters(run: Mapping[str, Any], rule: str = FAILED_RUN_RULE) -> bool:
    """Whether a run of a wave file is a value of the emulators under ``rule``: it has both outputs and it completed or, under the rule of
    2026-12-12, it entered as drained or choked, or under the screen rule as drained (a file written before the rule of 2026-12-12 has no
    entry, and only its completed runs enter)."""
    if rule not in FAILED_RUN_RULES:
        raise ValueError(f"the failed-run rule {rule!r} is outside {FAILED_RUN_RULES}")
    if run.get("outputs") is None:
        return False
    if run["status"] == "complete":
        return True
    if rule == "2026-12-08":
        return False
    return run.get("emulator_entry") in (("drained",) if rule == SCREEN_RULE else ("drained", "choked"))


def screen_label(run: Mapping[str, Any]) -> int | None:
    """The label of a run for the choke screen (DM-043): +1 when it completed or drained, -1 when it choked (by its status and the share
    of its batch passed, as the rule of 2026-12-12 classifies it, whether or not its outputs have a logarithm), None otherwise."""
    entry = emulator_entry(run["status"], run.get("passed_share"), "2026-12-12")
    if entry is None:
        return None
    return -1 if entry == "choked" else 1


def screen_set(waves: Sequence[dict], space: Space) -> tuple[list[str], np.ndarray, np.ndarray]:
    """The runs of the calibration waves the choke screen sees, their unit coordinates and their labels."""
    ids, xs, ys = [], [], []
    for doc in waves:
        for r in doc["runs"]:
            label = screen_label(r)
            if label is not None:
                ids.append(r["id"])
                xs.append(space.to_unit(r["values"]))
                ys.append(float(label))
    return ids, (np.array(xs) if xs else np.zeros((0, space.dimension))), np.array(ys)


def training_set(waves: Sequence[dict], space: Space, rule: str = FAILED_RUN_RULE) -> tuple[list[str], np.ndarray, dict[str, np.ndarray]]:
    """The runs of the calibration waves an emulator may see under the failed-run ``rule`` (``enters``)."""
    ids, xs, zs = [], [], {j: [] for j in OUTPUTS}
    for doc in waves:
        for r in doc["runs"]:
            if enters(r, rule):
                ids.append(r["id"])
                xs.append(space.to_unit(r["values"]))
                for j in OUTPUTS:
                    zs[j].append(r["outputs"][j])
    return ids, (np.array(xs) if xs else np.zeros((0, space.dimension))), {j: np.array(v) for j, v in zs.items()}


def candidates(wave: int, dimension: int) -> np.ndarray:
    """The uniform candidates the region of ``wave`` is counted on (a seed fixed by the wave)."""
    return np.random.default_rng(CANDIDATE_SEED + wave).random((N_CANDIDATES, dimension))


def analyse(waves: Sequence[dict], space: Space, wave: int, rule: str = FAILED_RUN_RULE, v_sim: Mapping[str, float] | None = None,
            fit: Callable[..., GaussianProcess] = fit_gp) -> Region:
    """Fit an emulator per output to the runs of ``waves`` (calibration waves up to ``wave``, each with its ``runs``) that enter under the
    failed-run ``rule`` and find the non-implausible points of ``N_CANDIDATES`` uniform candidates (a seed fixed by the wave). The
    measurement is the one the waves' files state. ``v_sim`` is the variance between seeds of each output, in log terms: when it is given it
    is the noise of the emulators, held and not fitted, and a term of the implausibility (DM-062). ``fit`` makes an emulator from the
    coordinates and the outputs: the fixed climb every study so far was made with, or the one that checks itself (``emulator_fit``, DM-074)."""
    ids, x, z = training_set(waves, space, rule)
    region = Region(wave=wave, waves=[int(d["wave"]) for d in waves], training_ids=ids, v_sim=dict(v_sim or {}))
    if rule == SCREEN_RULE:
        s_ids, s_x, s_y = screen_set(waves, space)
        if len(s_ids) >= MIN_COMPLETED and (s_y > 0).any() and (s_y < 0).any():
            region.screen, region.screen_ids = fit(s_x, s_y), s_ids
    if len(ids) < MIN_COMPLETED:
        region.reason = f"fewer than {MIN_COMPLETED} completed or admitted runs ({len(ids)}): no emulator is fitted"
        return region
    meas = waves[0]["measured"]
    region.v_obs = observation_variances(SimpleNamespace(**meas))
    region.emulators = {j: fit(x, z[j], noise_variance=None if v_sim is None else v_sim[j]) for j in OUTPUTS}
    u = candidates(wave, space.dimension)
    imp = region.implausibility(u)
    keep = imp <= THRESHOLD
    if region.screen is not None:
        passed = region.screen.predict(u)[0] >= 0.0
        region.screened_out = int((keep & ~passed).sum())
        keep &= passed
    region.candidates = N_CANDIDATES
    region.survivors = u[keep]
    region.survivor_means = {j: region.emulators[j].predict(region.survivors)[0] for j in OUTPUTS} if keep.any() else {}
    return region


def _quantiles(v: np.ndarray) -> dict:
    return {"min": float(v.min()), "median": float(np.median(v)), "max": float(v.max())}


def region_block(region: Region, space: Space, runs: list[dict]) -> dict:
    """The region as the wave file states it: the counts, the predicted ratios to the measurement and the parameter ranges of the
    survivors, with the share of them at each edge of the range, and the closest observed run."""
    if region.reason is not None:
        return {"candidates": None, "non_implausible": None, "share": None, "reason": region.reason, "threshold": THRESHOLD}
    block: dict[str, Any] = {"candidates": region.candidates, "non_implausible": region.non_implausible, "share": region.share, "reason": None,
                             "threshold": THRESHOLD, "predicted_ratio": None, "parameters": None}
    if region.non_implausible:
        block["predicted_ratio"] = {j: _quantiles(np.exp(region.survivor_means[j])) for j in OUTPUTS}
        vals = {p.name: p.to_value(region.survivors[:, i]) for i, p in enumerate(space.parameters)}
        block["parameters"] = {p.name: {"min": float(vals[p.name].min()), "max": float(vals[p.name].max()),
                                         "share_at_lower_edge": float(np.mean(region.survivors[:, i] < 0.02)),
                                         "share_at_upper_edge": float(np.mean(region.survivors[:, i] > 0.98))}
                               for i, p in enumerate(space.parameters)}
    block["choke_screen"] = None if region.screen is None else {
        "n": len(region.screen_ids), "n_choked": int((region.screen.y < 0).sum()), "ruled_out": region.screened_out}
    seen = [r for r in runs if r.get("observed_implausibility") is not None]
    block["closest_run"] = None if not seen else min(({"id": r["id"], "observed_implausibility": r["observed_implausibility"]} for r in seen),
                                                       key=lambda r: r["observed_implausibility"])
    return block


def emulator_block(region: Region) -> dict | None:
    """The emulators as the wave file states them: the waves and runs they were fitted on, each output's hyperparameters, leave-one-out
    diagnostics and training outputs."""
    if region.emulators is None:
        return None
    return {"fitted_on_waves": region.waves, "n_train": len(region.training_ids), "training_runs": region.training_ids,
            "seed": GP_SEED, "starts": GP_STARTS, "iterations": GP_ITERATIONS,
            "outputs": {j: {"hyper": region.emulators[j].hyper, "leave_one_out": region.emulators[j].loo(),
                            "training_z": [float(v) for v in region.emulators[j].y]} for j in OUTPUTS},
            "choke_screen": None if region.screen is None else {
                "training_runs": region.screen_ids, "labels": [int(v) for v in region.screen.y], "hyper": region.screen.hyper,
                "leave_one_out": region.screen.loo()}}


# --- the wave files -------------------------------------------------------------------------------------------------------------------

def wave_path(runs_dir: str | Path, wave: int, feed: str) -> Path:
    """``wave-NN.json`` for the calibration feed, ``wave-NN-<feed>.json`` for a held-out one."""
    return Path(runs_dir) / (f"wave-{wave:02d}" + ("" if feed == CALIBRATION_FEED else "-" + feed.replace("/", "-")) + ".json")


def kind_of(feed: str) -> str:
    return "calibration" if feed == CALIBRATION_FEED else "held_out"


def read_wave(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_wave(path: Path, doc: dict) -> dict:
    """Write a wave file (a number that is not finite is refused) and return its JSON form."""
    text = json.dumps(doc, indent=1, allow_nan=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8")
    return json.loads(text)


def _finite(x: Any, where: str) -> None:
    if isinstance(x, bool):
        return
    if isinstance(x, float) and not math.isfinite(x):
        raise ValueError(f"the wave file holds a number that is not finite at {where}")
    if isinstance(x, dict):
        for k, v in x.items():
            _finite(v, f"{where}.{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            _finite(v, f"{where}[{i}]")


def _check_fallback(fb: Any) -> None:
    """The ``fallback`` block of an ``empty_region_fallback`` design (DM-057): a known source, a pool of at least one candidate, null or
    non-negative integer counts, and a finite ``pool_max_implausibility`` exactly for the source ``least_implausibility``."""
    def whole(v: Any) -> bool:
        return isinstance(v, int) and not isinstance(v, bool)

    if not isinstance(fb, dict) or fb.get("source") not in FALLBACK_SOURCES:
        raise ValueError(f"the empty_region_fallback design needs a fallback block with a source in {FALLBACK_SOURCES}")
    if not whole(fb.get("pool")) or fb["pool"] < 1:
        raise ValueError("the fallback pool is an integer of at least 1")
    for f in ("rule_2026_12_12_non_implausible", "screen_kept"):
        if f not in fb or (fb[f] is not None and (not whole(fb[f]) or fb[f] < 0)):
            raise ValueError(f"the fallback {f} is null or a non-negative integer")
    m = fb.get("pool_max_implausibility", "absent")
    if fb["source"] == "least_implausibility":
        if isinstance(m, bool) or not isinstance(m, (int, float)) or not math.isfinite(m):
            raise ValueError("the fallback of least_implausibility states a finite pool_max_implausibility")
    elif m is not None:
        raise ValueError("the fallback pool_max_implausibility is null unless the source is least_implausibility")


def validate_wave(doc: dict, space: Space) -> None:
    """Refuse a wave file that lacks a field, holds a number that is not finite or a status outside the closed set, or whose design leaves
    the parameters' ranges or (wave 1) puts two points in one stratum. The message names the field."""
    for f in ("schema", "wave", "feed_class", "kind", "status", "parameters", "measured", "design", "runs", "failed", "emulator", "region", "next_wave"):
        if f not in doc:
            raise ValueError(f"the wave file lacks the field {f!r}")
    if doc["schema"] != SCHEMA:
        raise ValueError(f"the wave file's schema is {doc['schema']!r}, not {SCHEMA!r}")
    if doc["feed_class"] not in FEEDS or doc["kind"] != kind_of(doc["feed_class"]):
        raise ValueError(f"feed_class {doc['feed_class']!r} and kind {doc['kind']!r} do not agree")
    if doc["status"] not in WAVE_STATUSES:
        raise ValueError(f"status {doc['status']!r} is outside {WAVE_STATUSES}")
    if [p["name"] for p in doc["parameters"]] != list(space.names):
        raise ValueError(f"the parameters of the file are not {', '.join(space.names)}")
    design = doc["design"]
    if design.get("method") not in DESIGN_METHODS or not design.get("points"):
        raise ValueError("the design has no method of the closed set or no points")
    for pt in design["points"]:
        for p in space.parameters:
            v = pt["values"].get(p.name)
            if v is None or not (p.low * (1 - 1e-9) - 1e-12 <= v <= p.high * (1 + 1e-9) + 1e-12):
                raise ValueError(f"the design point {pt.get('id')} has {p.name} = {v!r} outside {p.low:g} to {p.high:g}")
    fb = design.get("fallback")
    if design["method"] == "empty_region_fallback":
        _check_fallback(fb)
    elif "fallback" in design:
        raise ValueError(f"the design method {design['method']!r} carries a fallback block: only empty_region_fallback does")
    if design["method"] == "maximin_latin_hypercube":
        n = len(design["points"])
        counts = strata_counts(space.to_unit_many([pt["values"] for pt in design["points"]]), n)
        for i, p in enumerate(space.parameters):
            if not (counts[i] == 1).all():
                raise ValueError(f"the design has two points in one of the {n} strata of {p.name}")
    if doc["status"] == "designed":
        if doc["runs"] or doc["failed"] or doc["emulator"] is not None or doc["region"] is not None:
            raise ValueError("a designed wave has runs, failed runs, an emulator or a region")
        return
    if len(doc["runs"]) != len(design["points"]):
        raise ValueError("the wave has a run for each design point and no other")
    ids = set()
    for r in doc["runs"]:
        ids.add(r["id"])
        if r.get("status") not in STATUSES:
            raise ValueError(f"the run {r.get('id')} has the status {r.get('status')!r}, outside {STATUSES}")
        for f in ("throughput_whole_run_kg_h", "net_power_whole_run_kw"):
            v = r.get(f, "absent")
            if v == "absent":
                raise ValueError(f"the run {r['id']} lacks {f}")
            if v is not None and (not isinstance(v, (int, float)) or not math.isfinite(v)):
                raise ValueError(f"the run {r['id']} has {f} = {v!r}, which is not finite")
            if v is None and r["status"] == "complete":
                raise ValueError(f"the run {r['id']} completed and has no {f}")
        entry = r.get("emulator_entry")
        if entry is not None and entry not in ENTRIES:
            raise ValueError(f"the run {r['id']} has the emulator entry {entry!r}, outside {ENTRIES}")
        if (entry == "choked") != bool(r.get("throughput_upper_bound", False)):
            raise ValueError(f"the run {r['id']} is choked exactly when its throughput is marked an upper bound")
        share = r.get("passed_share")
        if share is not None and (not isinstance(share, (int, float)) or not 0.0 <= share <= 1.0 + 1e-9):
            raise ValueError(f"the run {r['id']} has passed_share = {share!r}, outside 0 to 1")
        _finite(r, f"run {r['id']}")
    if doc.get("failed_run_rule", FAILED_RUN_RULES[0]) not in FAILED_RUN_RULES:
        raise ValueError(f"failed_run_rule {doc.get('failed_run_rule')!r} is outside {FAILED_RUN_RULES}")
    for f in doc["failed"]:
        if f["id"] not in ids:
            raise ValueError(f"the failed run {f['id']} is not a run of the wave")
    em = doc["emulator"]
    if em is not None:
        if em["n_train"] != len(em["training_runs"]):
            raise ValueError(f"n_train {em['n_train']} is not the {len(em['training_runs'])} training runs")
        _finite(em, "emulator")
        for j in OUTPUTS:
            if em["outputs"][j]["leave_one_out"]["n"] != em["n_train"]:
                raise ValueError(f"the leave-one-out of {j} does not cover the {em['n_train']} training runs")
        cs = em.get("choke_screen")
        if cs is not None:
            if len(cs["labels"]) != len(cs["training_runs"]) or set(cs["labels"]) != {-1, 1}:
                raise ValueError("the choke screen has a label for each of its runs, and both labels")
    _finite(doc["region"], "region")
    _finite(doc["measured"], "measured")


# --- designing and running a wave ---------------------------------------------------------------------------------------------------------

def _measured_block(measured) -> dict:
    return {"feed_class": measured.feed_class, "throughput_kg_h": measured.throughput_kg_h, "throughput_noise_kg_h": measured.throughput_noise_kg_h,
            "net_power_kw": measured.net_power_kw, "net_power_noise_kw": measured.net_power_noise_kw,
            "net_power_source": measured.net_power_source, "v_obs": observation_variances(measured), "v_disc": dict(V_DISC)}


def _wave_id(wave: int, feed: str, i: int) -> str:
    return f"w{wave:02d}" + ("" if feed == CALIBRATION_FEED else "-" + feed.replace("/", "-")) + f"-p{i}"


def _check_space(doc: Mapping[str, Any], space: Space, path: Path) -> None:
    """``SpaceMismatch`` naming both lists when the wave file states other parameters than the space (a folder never mixes the spaces)."""
    names = [p.get("name") for p in doc.get("parameters", [])]
    if names != list(space.names):
        raise SpaceMismatch(f"the wave file {path.name} states the parameters {', '.join(map(str, names))}, but the command runs the space of "
                            f"{', '.join(space.names)}; a runs folder holds one space only: use a folder of its own")


def check_folder(runs_dir: str | Path, space: Space) -> None:
    """``SpaceMismatch`` when any wave file of the runs folder (calibration or held out, of any wave) states other parameters than the
    space (DM-053): the command reads the whole folder before it designs, runs or writes anything, so a folder never mixes the spaces even
    at a wave that reads no earlier file."""
    for path in sorted(Path(runs_dir).glob("wave-*.json")):
        doc = read_wave(path)
        if doc is not None:
            _check_space(doc, space, path)


def _calibration_history(runs_dir: Path, upto: int, space: Space) -> list[dict]:
    docs = []
    for k in range(1, upto + 1):
        path = wave_path(runs_dir, k, CALIBRATION_FEED)
        doc = read_wave(path)
        if doc is not None:
            _check_space(doc, space, path)
        if doc is None or doc.get("status") != "analysed":
            raise NoNextWave(f"wave {k} has no analysed wave file in {runs_dir}: run it before a wave that is drawn from it")
        docs.append(doc)
    return docs


def fallback_pool(waves: Sequence[dict], space: Space, source_wave: int, primary: Region,
                  rule_2026_12_12: Region | None = None) -> tuple[np.ndarray, dict]:
    """The candidates the next calibration wave is drawn from when the region of ``source_wave`` is empty under the primary rule
    (DM-057, ``primary`` its region, with emulators): those not implausible under the rule of 2026-12-12 that the choke screen of the
    primary region keeps (``"2026-12-12-screened"``, in candidate order; the 2026-12-12 survivors unscreened when the primary region has
    no screen) or, when there are none or that rule fits no emulator, the ``FALLBACK_LEAST`` candidates of least primary implausibility
    (``"least_implausibility"``, ties broken by the candidate index, in candidate order). Returns the pool (unit cube) and the
    ``fallback`` block of the design. ``rule_2026_12_12`` is the region of that rule when the caller has it already."""
    if primary.emulators is None or primary.non_implausible:
        raise ValueError("the fallback pool needs a source region with emulators and no non-implausible point")
    other = rule_2026_12_12 if rule_2026_12_12 is not None else analyse(waves, space, source_wave, rule="2026-12-12")
    count: int | None = None
    kept: int | None = None
    if other.emulators is not None:
        pool = other.survivors
        count = int(pool.shape[0])
        if primary.screen is not None and count:
            pool = pool[primary.screen.predict(pool)[0] >= 0.0]
            kept = int(pool.shape[0])
        if pool.shape[0]:
            return pool, {"source": FALLBACK_SOURCES[0], "pool": int(pool.shape[0]), "rule_2026_12_12_non_implausible": count,
                          "screen_kept": kept, "pool_max_implausibility": None}
        if primary.screen is not None:
            kept = 0
    u = np.random.default_rng(CANDIDATE_SEED + source_wave).random((N_CANDIDATES, space.dimension))
    imp = primary.implausibility(u)
    chosen = np.sort(np.argsort(imp, kind="stable")[:FALLBACK_LEAST])
    return u[chosen], {"source": FALLBACK_SOURCES[1], "pool": int(chosen.size), "rule_2026_12_12_non_implausible": count, "screen_kept": kept,
                       "pool_max_implausibility": float(imp[chosen].max())}


def design_wave(runs_dir: str | Path, wave: int, feed: str, space: Space, measured, log: Callable[[str], None] = print) -> dict:
    """The design of a wave, written as a ``designed`` wave file (a wave file that holds a design already keeps it). Wave 1 at the
    calibration feed is a maximin Latin hypercube; any later wave, and a wave at a held-out feed, is drawn from the non-implausible region
    of the emulator of the wave before it (of ``wave`` itself for a held-out feed): ``NoNextWave`` when that region is empty, or the wave
    before it has no analysed file, and then no file is written. When the primary region of the wave before a calibration wave 2 to 4 is
    empty and its emulators are fitted, the wave is drawn by the same maximin rule from ``fallback_pool`` and its design is
    ``empty_region_fallback`` (DM-057, the amendment of 2026-12-22 quoted in the module docstring); a held-out wave, a wave after wave 4
    and a source with no emulator still raise ``NoNextWave``."""
    runs_dir = Path(runs_dir)
    point_for(feed)
    path = wave_path(runs_dir, wave, feed)
    existing = read_wave(path)
    if existing is not None:
        _check_space(existing, space, path)
    if existing is not None and existing.get("design", {}).get("points"):
        return existing
    if feed == CALIBRATION_FEED and wave == 1:
        u = latin_hypercube(WAVE_SIZE, space.dimension, DESIGN_SEED)
        design: dict[str, Any] = {"method": "maximin_latin_hypercube", "seed": DESIGN_SEED, "tries": LHS_TRIES, "candidates": None,
                                  "non_implausible": None, "non_implausible_share": None, "source_wave": None}
    else:
        source = wave - 1 if feed == CALIBRATION_FEED else wave
        history = _calibration_history(runs_dir, source, space)
        region = analyse(history, space, source)
        if region.reason is not None:
            raise NoNextWave(f"wave {wave} is not designed: {region.reason}")
        if region.non_implausible:
            u = maximin_subset(region.survivors, WAVE_SIZE)
            design = {"method": "non_implausible_rejection", "seed": CANDIDATE_SEED + source, "tries": None, "candidates": region.candidates,
                      "non_implausible": region.non_implausible, "non_implausible_share": region.share, "source_wave": source}
        elif feed == CALIBRATION_FEED and wave in FALLBACK_WAVES:
            pool, fallback = fallback_pool(history, space, source, region)
            u = maximin_subset(pool, WAVE_SIZE)
            design = {"method": "empty_region_fallback", "seed": CANDIDATE_SEED + source, "tries": None, "candidates": region.candidates,
                      "non_implausible": 0, "non_implausible_share": 0.0, "source_wave": source, "fallback": fallback}
            log(f"history-match: the region of wave {source} is empty under the primary rule; wave {wave} is drawn from {fallback['source']} "
                f"({fallback['pool']} candidates)")
        else:
            raise NoNextWave(f"wave {wave} is not designed: the non-implausible region of wave {source} is empty "
                             f"(none of {region.candidates} candidates has an implausibility of at most {THRESHOLD:g})")
    values = space.to_values(u)
    design["points"] = [{"id": _wave_id(wave, feed, i), "values": v, "unit": [float(x) for x in u[i]]} for i, v in enumerate(values)]
    doc = {"schema": SCHEMA, "wave": wave, "feed_class": feed, "kind": kind_of(feed), "status": "designed", "crushdem": installed_crushdem_version(),
           "parameters": [{"name": p.name, "low": p.low, "high": p.high, "log": p.log, "released": p.released} for p in space.parameters],
           "measured": _measured_block(measured), "design": design, "runs": [], "failed": [], "emulator": None, "region": None, "next_wave": None}
    validate_wave(doc, space)
    out = write_wave(path, doc)
    log(f"history-match: wave {wave} at {feed} designed ({design['method']}) -> {path}")
    return out


def _overflowed(oc: Mapping[str, Any]) -> bool:
    return oc["status"] == "worker_error" and OVERFLOW_ERROR in (oc.get("error") or "")


def run_wave(runs_dir: str | Path, wave: int, feed: str, runner, *, space: Space, measured, log: Callable[[str], None] = print,
             rule: str = FAILED_RUN_RULE) -> dict:
    """Run a wave: its design (from its file, or designed now), its runs through ``runner`` (``key(values, feed)`` and
    ``run(values_list, feed)`` giving each run's status, whole-run throughput and net power and the masses of its batch), the outputs of
    each run that enters under the failed-run ``rule`` (DM-042; under the rule of 2026-12-12 a contact overflow is run again once through
    ``run(values_list, feed, max_contacts=64)``), and, at the calibration feed, the emulators of the waves so far and the region, with the
    region under each rule; at a held-out feed, each run's ratios to the measurement. The wave file is written and its JSON form returned."""
    if rule not in FAILED_RUN_RULES:
        raise ValueError(f"the failed-run rule {rule!r} is outside {FAILED_RUN_RULES}")
    runs_dir = Path(runs_dir)
    doc = design_wave(runs_dir, wave, feed, space, measured, log)
    points_ = doc["design"]["points"]
    meas = _measured_block(measured)
    keys = [runner.key(pt["values"], feed) for pt in points_]
    reruns: dict[int, dict] = {}
    known: dict[int, dict] = {}            # a point whose file already records its rerun goes straight to it (a worker error is not stored)
    if rule != "2026-12-08":
        prior = {r["id"]: r for r in (read_wave(wave_path(runs_dir, wave, feed)) or {}).get("runs", []) if r.get("rerun")}
        for i, pt in enumerate(points_):
            if pt["id"] in prior:
                known[i] = prior[pt["id"]]["rerun"]
    first = [i for i in range(len(points_)) if i not in known]
    outcomes: list[dict] = [None] * len(points_)  # type: ignore[list-item]
    for i, oc in zip(first, runner.run([points_[i]["values"] for i in first], feed) if first else []):
        outcomes[i] = oc
    for i, rr in known.items():
        outcomes[i] = runner.run([points_[i]["values"]], feed, max_contacts=rr["max_contacts"])[0]
        reruns[i] = rr
        keys[i] = runner.key(points_[i]["values"], feed, max_contacts=rr["max_contacts"])
    if rule != "2026-12-08":
        for i in first:
            oc = outcomes[i]
            if _overflowed(oc):
                again = runner.run([points_[i]["values"]], feed, max_contacts=RERUN_MAX_CONTACTS)[0]
                reruns[i] = {"max_contacts": RERUN_MAX_CONTACTS, "first_status": oc["status"], "first_error": oc.get("error"),
                             "first_key": keys[i]}
                outcomes[i] = again
                keys[i] = runner.key(points_[i]["values"], feed, max_contacts=RERUN_MAX_CONTACTS)
                log(f"history-match: {points_[i]['id']} overflowed its contacts and ran again with max_contacts {RERUN_MAX_CONTACTS}: "
                    f"{again['status']}")
    runs_out, failed = [], []
    v = meas["v_obs"]
    for i, (pt, oc) in enumerate(zip(points_, outcomes)):
        q, p = oc.get("throughput_whole_run_kg_h"), oc.get("net_power_whole_run_kw")
        share = passed_share(oc)
        entry = emulator_entry(oc["status"], share, rule)
        z = outputs_of(q, p, measured) if entry is not None else None
        entry = entry if z is not None else None
        rec = {"id": pt["id"], "values": pt["values"], "key": keys[i], "origin": oc.get("origin"), "status": oc["status"],
               "error": oc.get("error"), "throughput_whole_run_kg_h": q, "net_power_whole_run_kw": p, "wall_s": oc.get("wall_s"),
               "passed_share": share, "emulator_entry": entry, "throughput_upper_bound": entry == "choked", "rerun": reruns.get(i),
               "outputs": z, "used_by_emulator": z is not None and kind_of(feed) == "calibration",
               "observed_implausibility": None if z is None else max(abs(z[j]) / math.sqrt(v[j] + V_DISC[j]) for j in OUTPUTS)}
        if kind_of(feed) == "held_out":
            rec["ratios"] = None if z is None else {"throughput": q / measured.throughput_kg_h, "net_power": p / measured.net_power_kw,
                                                    "energy": (p / q) / (measured.net_power_kw / measured.throughput_kg_h)}
        if z is None:
            admitted = emulator_entry(oc["status"], share, rule) is not None
            failed.append({"id": pt["id"], "status": oc["status"], "error": oc.get("error"),
                           "reason": "an output is absent or not positive" if admitted else oc["status"]})
        runs_out.append(rec)
    doc = {**doc, "measured": meas, "status": "analysed", "runs": runs_out, "failed": failed, "crushdem": installed_crushdem_version(),
           "failed_run_rule": rule, "regions_by_rule": None}
    if kind_of(feed) == "calibration":
        waves = _calibration_history(runs_dir, wave - 1, space) if wave > 1 else []
        region = analyse([*waves, doc], space, wave, rule)
        doc["emulator"] = emulator_block(region)
        doc["region"] = region_block(region, space, runs_out)
        doc["regions_by_rule"] = {}
        analysed: dict[str, Region] = {}
        for other in FAILED_RUN_RULES:
            r_other = analysed[other] = region if other == rule else analyse([*waves, doc], space, wave, other)
            doc["regions_by_rule"][other] = {"n_train": len(r_other.training_ids), "training_runs": r_other.training_ids,
                                             "candidates": r_other.candidates, "non_implausible": r_other.non_implausible,
                                             "share": r_other.share, "reason": r_other.reason, "screened_out": r_other.screened_out}
        if region.reason is not None:
            doc["next_wave"] = {"possible": False, "reason": region.reason}
        elif not region.non_implausible:
            primary = analysed[FAILED_RUN_RULE]
            if wave + 1 in FALLBACK_WAVES and primary.emulators is not None and not primary.non_implausible:
                _, fb = fallback_pool([*waves, doc], space, wave, primary, analysed["2026-12-12"])
                doc["next_wave"] = {"possible": True, "reason": f"the region is empty under the primary rule; wave {wave + 1} is drawn from "
                                                                f"{fb['source']} ({fb['pool']} candidates)"}
            else:
                doc["next_wave"] = {"possible": False, "reason": f"the non-implausible region is empty: none of {region.candidates} candidates "
                                                                 f"has an implausibility of at most {THRESHOLD:g}; no wave {wave + 1} is designed"}
        else:
            doc["next_wave"] = {"possible": True, "reason": None}
    else:
        doc["emulator"], doc["region"], doc["next_wave"] = None, None, None
    validate_wave(doc, space)
    out = write_wave(wave_path(runs_dir, wave, feed), doc)
    log(f"history-match: wave {wave} at {feed}: {len(runs_out) - len(failed)} runs usable, {len(failed)} failed"
        + ("" if out["region"] is None or out["region"]["share"] is None else f"; {out['region']['non_implausible']} of {out['region']['candidates']} candidates not implausible"))
    return out


# --- the command ----------------------------------------------------------------------------------------------------------------------

def _document_command(runs_dir: Path, output: Path | None, space: Space) -> int:
    """Build and write the history-matching document of the space (DM-044 to DM-047, DM-054) and list it in the index of the same root
    when one exists (DM-049): 3 and nothing written when the folder holds no wave file or a file is invalid; the runs folder is only read.
    A folder of the other space is refused (``SpaceMismatch``) before anything is built or written."""
    from .. import __version__
    from . import hm_document

    root = output if output is not None else Path(__file__).resolve().parents[3] / "data" / "derived"
    try:
        check_folder(runs_dir, space)
        doc = hm_document.build(runs_dir, space, __version__)
    except SpaceMismatch as exc:
        raise SystemExit(f"history-match: {exc}") from exc
    except (hm_document.NoWaveFiles, ValueError) as exc:
        print(f"history-match: {exc}", file=sys.stderr)
        return 3
    path = hm_document.write(doc, root, hm_document.document_rel(space))
    from ..pipeline import PipelinePaths, refresh_files, write_readiness

    paths = PipelinePaths.from_output(output)
    if (paths.manifests / "index.json").is_file():      # DM-049: a derived tree (it has an index) lists the document and states it ready,
        refresh_files(paths)                            # as every other command of the bake does; a bare root gets neither file
        write_readiness(paths)
    v = doc["verdict"]
    print(f"history-match: document {v['result']}" + ("" if v["pending_reason"] is None else f" ({v['pending_reason']})") + f" -> {path}")
    return 0


def main(argv: Sequence[str] | None = None, *, space: Space | None = None, measured=None, runner=None) -> int:
    """``run.py history-match [--space seven|size-law] --wave N --runs <folder> [--feed 63/52] [--jobs 9] [--threads 1] [--design-only]``, or
    ``run.py history-match [--space size-law] --document --runs <folder> [--output <root>]`` (DM-044, DM-054: the document of the wave files,
    nothing run or written into the folder), or ``run.py history-match [--space size-law] --products --runs <folder>`` (DM-069: the product of
    the stored runs beside the measured curve, ``products.json``). Returns 0; 3 when the wave cannot be designed (an empty region, or no wave before it), or when the document has no
    wave file to be made of. ``space``, ``measured`` and ``runner`` replace the package's, for tests."""
    ap = argparse.ArgumentParser(prog="run.py history-match", description=__doc__.split("\n\n")[0])
    ap.add_argument("--space", choices=SPACES, default="seven", help="the parameter space: the seven of crushdem 0.10.0 (default), or the "
                    "size-law space, the seven and the exponent of the size law of the fracture energy (crushdem 0.11.0; a runs folder of its own)")
    ap.add_argument("--wave", type=int, help="the wave to design and run (1 is the Latin hypercube)")
    ap.add_argument("--runs", type=Path, required=True, help="the folder of the raw run records and the wave files")
    ap.add_argument("--feed", default=CALIBRATION_FEED, help=f"the feed class (default {CALIBRATION_FEED}, the calibration; the others are held out)")
    ap.add_argument("--jobs", type=int, default=WAVE_SIZE, help=f"the runs in parallel, one process each (default {WAVE_SIZE})")
    ap.add_argument("--threads", type=int, default=1, help="the threads each run may use (default 1; they change only the wall time, and more than one pays only on an otherwise idle machine: on a loaded one the threaded kernels stall, so run one process per run with 1 thread)")
    ap.add_argument("--design-only", action="store_true", help="write the design of the wave from the earlier wave files and run nothing")
    ap.add_argument("--document", action="store_true", help="build the history-matching document dem/history-match.json from the wave files "
                    "of the folder (reading them only: no run, no design, no wave written) instead of a wave")
    ap.add_argument("--products", action="store_true", help="write products.json in the folder: the product size of every stored run of the "
                    "study beside the measured curve of its feed (nothing is run and no rule reads it)")
    ap.add_argument("--output", type=Path, help="--document: the root the document is written under (default data/derived of the repository)")
    args = ap.parse_args(argv)
    if args.document and (args.wave is not None or args.design_only):
        ap.error("--document builds the document of the wave files; it takes neither --wave nor --design-only")
    if args.products and (args.document or args.wave is not None or args.design_only or args.output is not None):
        ap.error("--products reads the stored runs of the folder; it takes no other action and no --output")
    if not args.document and not args.products and (args.wave is None or args.output is not None):
        ap.error("a wave needs --wave N (and takes no --output); the document needs --document")
    try:
        require_crushdem(SIZE_LAW_MIN if args.space == "size-law" else SEVEN_MIN)
    except PackageTooOld as exc:
        raise SystemExit(f"history-match: {exc}") from exc
    if args.document:
        return _document_command(args.runs, args.output, space or parameter_space(kind=args.space))
    if args.products:
        from . import hm_products
        return hm_products.command(args.runs, space or parameter_space(kind=args.space))
    if args.wave < 1:
        raise SystemExit("history-match: the wave starts at 1")
    try:
        point_for(args.feed)
    except ValueError as exc:
        raise SystemExit(f"history-match: {exc}") from exc
    space = space or parameter_space(kind=args.space)
    measured = measured or package_measured(args.feed)
    try:
        check_folder(args.runs, space)
        if args.design_only:
            doc = design_wave(args.runs, args.wave, args.feed, space, measured)
        else:
            runner = runner or PackageRunner(args.runs, jobs=args.jobs, threads=args.threads)
            doc = run_wave(args.runs, args.wave, args.feed, runner, space=space, measured=measured)
    except SpaceMismatch as exc:
        raise SystemExit(f"history-match: {exc}") from exc
    except NoNextWave as exc:
        print(f"history-match: {exc}", file=sys.stderr)
        return 3
    print(f"history-match: wave {doc['wave']} at {doc['feed_class']} is {doc['status']} -> {wave_path(args.runs, doc['wave'], doc['feed_class'])}")
    if doc["next_wave"] is not None and not doc["next_wave"]["possible"]:
        print(f"history-match: {doc['next_wave']['reason']}")
    return 0
