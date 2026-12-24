"""The readings of the replicates over seeds (requirement DM-062): how much of the history matching's readings is chance.

They are read from the files of ``seed_replicates`` (nine points of wave 4 at the calibration feed and at the two held-out feeds, seed 1 the
wave's own run) and from the four calibration wave files, and were written before any replicate ran. No run is read twice and none is changed.

* Reading A, the spread. For each feed and each of throughput, net power and energy per kilogram, the pooled variance of the logarithm of
  the ratio within a point: s^2 = sum_i sum_k (z_ik - mean_i)^2 / sum_i (n_i - 1) over the points with at least two runs that entered as
  ``complete`` or ``drained``, with its degrees of freedom nu and the 95 percent interval [nu s^2 / q(0.975), nu s^2 / q(0.025)], q the
  quantiles of the chi-square distribution with nu degrees of freedom. A choked run's throughput is an upper bound, so it never enters.
  And the count of the held-out readings (point and feed) whose condition is met with one seed and not with another.
* Reading B, the held-out condition on the mean. A point meets it at a feed when at least two of its runs entered and the geometric means of
  their ratios meet the limits of ``hm_document`` (throughput at most 1.5, energy at least 0.5); with fewer than two it has no reading. The
  clause holds when one point meets it at both feeds.
* Reading C, the region. ``analyse`` on the four stored calibration waves with the spread of the calibration feed as the noise of the
  emulators and as a term of the implausibility, beside the region as the study read it.

``outcome``: ``pending`` until every file is there; ``spread_not_carrying`` when B does not hold; otherwise ``to_confirm`` with the points that
meet B. Those points were chosen by their result, so new seeds decide them, never these (requirement DM-063): with both files of
``seed_replicates.run_confirmation`` present the outcome is ``confirmed`` when one point meets reading B's condition at both feeds on the new
runs alone, else ``not_confirmed``. ``accepted`` is true only when it is confirmed and reading C's region holds a candidate in the acceptance box.

The points held out are not the points of the calibration feed, so a confirmed point had never run there. ``calibration_check`` reads the
file of ``seed_replicates.run_calibration_check`` when it is there: the geometric means of each confirmed point at the calibration feed and
whether they lie ``inside`` or ``outside`` the acceptance box (requirement DM-071). It enters neither the outcome nor ``accepted``.

``step_check`` reads the two files of ``seed_replicates.run_step_check`` when both are there: each confirmed point at each held-out feed with
the runs at half the time step of the case (requirement DM-072). The change of throughput and of net power is the mean of the logarithm of the
ratio over the runs at half the step minus that over the runs of the seeds of ``READ_SEEDS`` at the step of the case, with the standard error
of that difference; a quantity ``moves`` when the change is larger in absolute value than both ``MOVE_FLOOR`` and ``MOVE_STANDARD_ERRORS``
standard errors, ``holds`` otherwise, and has ``no_reading`` with fewer than two entered runs on either side. ``meets_on_mean`` is reading B's
condition at half the step. It enters neither the outcome nor ``accepted``.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from . import history_match as hm
from . import hm_document as hd
from . import seed_replicates as sr

QUANTITIES = ("throughput", "net_power", "energy")
LEAST_RUNS = 2                     # the entered runs a point needs for a mean, and for a variance [runs]
STEP_QUANTITIES = ("throughput", "net_power")
MOVE_FLOOR = 0.05                  # the smallest change of a logarithm that counts as a move with the time step [dimensionless]
MOVE_STANDARD_ERRORS = 2.0         # and the standard errors it must exceed [dimensionless]
WAVE = hd.HELD_OUT_WAVE


def _gamma_p(a: float, x: float) -> float:
    """The regularized lower incomplete gamma function P(a, x): its series below a + 1, the continued fraction of its complement above."""
    if x <= 0.0:
        return 0.0
    front = math.exp(a * math.log(x) - x - math.lgamma(a))
    if x < a + 1.0:
        term = total = 1.0 / a
        n = a
        for _ in range(10_000):
            if abs(term) <= abs(total) * 1e-16:
                break
            n += 1.0
            term *= x / n
            total += term
        return front * total
    tiny = 1e-300
    b = x + 1.0 - a
    c, d = 1.0 / tiny, 1.0 / b
    h = d
    for i in range(1, 10_000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = b + an / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        if abs(d * c - 1.0) < 1e-15:
            break
    return 1.0 - front * h


def chi_square_quantile(p: float, dof: int) -> float:
    """The quantile of the chi-square distribution with ``dof`` degrees of freedom, by bisection on its distribution function."""
    if not 0.0 < p < 1.0 or dof < 1:
        raise ValueError(f"a quantile needs a probability inside (0, 1) and at least one degree of freedom, not {p} and {dof}")
    lo, hi = 0.0, next(h for h in (dof * 2.0 ** k for k in range(1000)) if _gamma_p(dof / 2.0, h / 2.0) >= p)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if _gamma_p(dof / 2.0, mid / 2.0) < p else (lo, mid)
    return 0.5 * (lo + hi)


def _entered(doc: Mapping[str, Any]) -> dict[str, list[dict]]:
    """The runs of each point, in the file's order, that entered as complete or drained."""
    out: dict[str, list[dict]] = {}
    for r in doc["runs"]:
        out.setdefault(r["id"], [])
        if r["ratios"] is not None and r["emulator_entry"] in hd.MEETING_ENTRIES:
            out[r["id"]].append(r)
    return out


def spread(doc: Mapping[str, Any]) -> dict:
    """Reading A for one feed: the pooled variance within a point of the logarithm of each ratio, its degrees of freedom and interval."""
    groups = [g for g in _entered(doc).values() if len(g) >= LEAST_RUNS]
    dof = sum(len(g) - 1 for g in groups)
    out: dict[str, Any] = {"points": len(groups), "runs": sum(len(g) for g in groups), "degrees_of_freedom": dof}
    for q in QUANTITIES:
        if not dof:
            out[q] = None
            continue
        ss = sum(float(((z := np.log([r["ratios"][q] for r in g])) - z.mean()) @ (z - z.mean())) for g in groups)
        out[q] = {"variance": ss / dof, "sd": math.sqrt(ss / dof), "variance_low": ss / chi_square_quantile(0.975, dof),
                  "variance_high": ss / chi_square_quantile(0.025, dof)}
    return out


def held_out(doc: Mapping[str, Any]) -> list[dict]:
    """For each point at a held-out feed: the condition at each seed, whether two seeds disagree, and reading B on the geometric means."""
    entered, rows = _entered(doc), []
    for pid in entered:
        runs = [r for r in doc["runs"] if r["id"] == pid]
        each = {str(r["seed"]): hd.meets(r["emulator_entry"], r["ratios"]) for r in runs}
        said = {v for v in each.values() if v is not None}
        g = entered[pid]
        means = None if len(g) < LEAST_RUNS else {q: float(np.exp(np.mean(np.log([r["ratios"][q] for r in g])))) for q in QUANTITIES}
        rows.append({"id": pid.rsplit("-", 1)[1], "meets_by_seed": each, "seeds_disagree": len(said) == 2, "entered": len(g), "mean_ratios": means,
                     "meets_on_mean": None if means is None else hd.meets("complete", means)})
    return rows


def calibration_check(doc: Mapping[str, Any]) -> list[dict]:
    """For each confirmed point at the calibration feed: the runs that entered, the geometric means of their ratios and where they lie."""
    rows = []
    for pid, g in _entered(doc).items():
        means = None if len(g) < LEAST_RUNS else {q: float(np.exp(np.mean(np.log([r["ratios"][q] for r in g])))) for q in QUANTITIES}
        where = "no_reading" if means is None else "inside" if bool(hd.in_box(means["throughput"], means["net_power"])) else "outside"
        rows.append({"id": pid.rsplit("-", 1)[1], "entered": len(g), "mean_ratios": means, "reading": where})
    return rows


def at_half_step(doc: Mapping[str, Any], case: Mapping[str, Any]) -> list[dict]:
    """For each point of ``doc``, the runs at half the time step, against ``case``, the runs at the step of the case: the runs that entered at
    half the step, the geometric means of their ratios, the change and standard error of each quantity, its reading and the held-out condition."""
    at_case_step, rows = _entered(case), []
    for pid, half in _entered(doc).items():
        base = at_case_step.get(pid, [])
        means = None if len(half) < LEAST_RUNS else {q: float(np.exp(np.mean(np.log([r["ratios"][q] for r in half])))) for q in QUANTITIES}
        read = means is not None and len(base) >= LEAST_RUNS
        change: dict[str, float | None] = {}
        error: dict[str, float | None] = {}
        reading: dict[str, str] = {}
        for q in STEP_QUANTITIES:
            if not read:
                change[q], error[q], reading[q] = None, None, "no_reading"
                continue
            z, z0 = (np.log([r["ratios"][q] for r in g]) for g in (half, base))
            change[q] = float(z.mean() - z0.mean())
            error[q] = math.sqrt(float(z.var(ddof=1)) / len(z) + float(z0.var(ddof=1)) / len(z0))
            reading[q] = "moves" if abs(change[q]) > MOVE_FLOOR and abs(change[q]) > MOVE_STANDARD_ERRORS * error[q] else "holds"
        rows.append({"id": pid.rsplit("-", 1)[1], "entered": len(half), "mean_ratios": means, "change": change, "standard_error": error,
                     "reading": reading, "meets_on_mean": hd.meets("complete", means) if read else None})
    return rows


def _region(waves: Sequence[dict], space: hm.Space, v_sim: Mapping[str, float] | None) -> dict:
    r = hm.analyse(waves, space, WAVE, v_sim=v_sim)
    box = 0
    if r.non_implausible:
        box = int(hd.in_box(*(np.exp(r.survivor_means[j]) for j in hm.OUTPUTS)).sum())
    return {"candidates": r.candidates, "non_implausible": r.non_implausible, "screened_out": r.screened_out, "in_box": box, "reason": r.reason,
            "noise_variance": None if r.emulators is None else {j: r.emulators[j].hyper["noise_variance"] for j in hm.OUTPUTS}}


def read(runs_dir: str | Path, space: hm.Space) -> dict:
    """The three readings and the outcome from the files of the folder; ``pending`` with the files that are missing."""
    folder = Path(runs_dir)
    reps = {f: hm.read_wave(sr.replicates_path(folder, WAVE, f)) for f in hm.FEEDS}
    waves = [hm.read_wave(hm.wave_path(folder, w, hm.CALIBRATION_FEED)) for w in hd.CALIBRATION_WAVES]
    missing = [sr.replicates_path(folder, WAVE, f).name for f, d in reps.items() if d is None]
    missing += [hm.wave_path(folder, w, hm.CALIBRATION_FEED).name for w, d in zip(hd.CALIBRATION_WAVES, waves) if d is None or d.get("status") != "analysed"]
    for f, d in reps.items():
        if d is not None:
            src = hm.read_wave(hm.wave_path(folder, WAVE, f))
            if src is None:
                missing.append(hm.wave_path(folder, WAVE, f).name)
            else:
                hm._check_space(d, space, sr.replicates_path(folder, WAVE, f))
                if d["seeds"] != list(sr.READ_SEEDS):
                    raise ValueError(f"the replicates at {f} hold the seeds {d['seeds']}, and the readings take {list(sr.READ_SEEDS)}")
                sr.validate_replicates(d, src)
    out: dict[str, Any] = {"wave": WAVE, "missing": missing, "spread": {f: None if d is None else spread(d) for f, d in reps.items()},
                           "held_out": {f: None if reps[f] is None else held_out(reps[f]) for f in hd.HELD_OUT_FEEDS},
                           "readings_that_differ": None, "points_meeting_on_mean": None, "region": None, "confirmation": None,
                           "calibration_check": None, "step_check": None, "accepted": None, "outcome": "pending"}
    if missing:
        return out
    values = [{r["id"].rsplit("-", 1)[1]: r["values"] for r in reps[f]["runs"]} for f in hd.HELD_OUT_FEEDS]
    if values[0] != values[1]:
        raise ValueError("the two held-out feeds were not run at the same points: no point can be read at both")
    out["readings_that_differ"] = sum(r["seeds_disagree"] for rows in out["held_out"].values() for r in rows)
    meeting = [{r["id"] for r in out["held_out"][f] if r["meets_on_mean"]} for f in hd.HELD_OUT_FEEDS]
    out["points_meeting_on_mean"] = sorted(set.intersection(*meeting), key=lambda s: int(s[1:]))
    cal = out["spread"][hm.CALIBRATION_FEED]
    v_sim = None if cal["throughput"] is None else {j: cal[j]["variance"] for j in hm.OUTPUTS}
    out["region"] = {"as_read": _region(waves, space, None), "with_spread": None if v_sim is None else _region(waves, space, v_sim)}
    if not out["points_meeting_on_mean"]:
        out.update(outcome="spread_not_carrying", accepted=False)
        return out
    out["confirmation"] = _confirmation(folder, space, out["points_meeting_on_mean"])
    if out["confirmation"] is None:
        out["outcome"] = "to_confirm"
        return out
    out["outcome"] = "confirmed" if out["confirmation"]["points_meeting"] else "not_confirmed"
    with_spread = out["region"]["with_spread"]
    out["accepted"] = out["outcome"] == "confirmed" and with_spread is not None and with_spread["in_box"] > 0
    if out["outcome"] == "confirmed":
        out["calibration_check"] = _calibration_check(folder, space, out["confirmation"]["points_meeting"])
        out["step_check"] = _step_check(folder, space, out["confirmation"]["points_meeting"], reps)
    return out


def _calibration_check(folder: Path, space: hm.Space, confirmed: Sequence[str]) -> dict | None:
    """The confirmed points at the calibration feed, ``None`` without their file."""
    path = sr.calibration_check_path(folder, WAVE)
    doc = hm.read_wave(path)
    if doc is None:
        return None
    hm._check_space(doc, space, path)
    sr.validate_calibration_check(doc, hm.read_wave(hm.wave_path(folder, WAVE, hd.HELD_OUT_FEEDS[0])))
    if [i.rsplit("-", 1)[1] for i in doc["points"]] != list(confirmed):
        raise ValueError(f"{path.name} holds the points {doc['points']}, and the confirmed ones are {list(confirmed)}")
    return {"feed_class": doc["feed_class"], "seeds": doc["seeds"], "points": calibration_check(doc)}


def _step_check(folder: Path, space: hm.Space, confirmed: Sequence[str], reps: Mapping[str, Any]) -> dict | None:
    """The confirmed points at half the time step, ``None`` until both held-out feeds have their file; a file that is there is validated."""
    docs = {}
    for f in hd.HELD_OUT_FEEDS:
        path = sr.path_of_step_check(folder, WAVE, f)
        doc = hm.read_wave(path)
        if doc is None:
            continue
        hm._check_space(doc, space, path)
        sr.validate_step_check(doc, hm.read_wave(hm.wave_path(folder, WAVE, f)), reps[f], f)
        if [i.rsplit("-", 1)[1] for i in doc["points"]] != list(confirmed):
            raise ValueError(f"{path.name} holds the points {doc['points']}, and the confirmed ones are {list(confirmed)}")
        docs[f] = doc
    if len(docs) < len(hd.HELD_OUT_FEEDS):
        return None
    rows = {f: at_half_step(docs[f], reps[f]) for f in hd.HELD_OUT_FEEDS}
    meeting = [{r["id"] for r in feed if r["meets_on_mean"]} for feed in rows.values()]
    return {"step_share": sr.STEP_SHARE, "seeds": list(sr.READ_SEEDS), "feeds": rows,
            "points_meeting": sorted(set.intersection(*meeting), key=lambda s: int(s[1:]))}


def _confirmation(folder: Path, space: hm.Space, chosen: Sequence[str]) -> dict | None:
    """The condition on the mean of the new runs alone for the points chosen, ``None`` until both feeds have their file."""
    docs = {}
    for f in hd.HELD_OUT_FEEDS:
        path = sr.confirmation_path(folder, WAVE, f)
        doc = hm.read_wave(path)
        if doc is None:
            return None
        hm._check_space(doc, space, path)
        sr.validate_confirmation(doc, hm.read_wave(hm.wave_path(folder, WAVE, f)))
        if [i.rsplit("-", 1)[1] for i in doc["points"]] != list(chosen):
            raise ValueError(f"{path.name} holds the points {doc['points']}, and the readings chose {list(chosen)}")
        docs[f] = held_out(doc)
    meeting = [{r["id"] for r in rows if r["meets_on_mean"]} for rows in docs.values()]
    return {"seeds": list(sr.CONFIRM_SEEDS), "held_out": docs, "points_meeting": sorted(set.intersection(*meeting), key=lambda s: int(s[1:]))}
