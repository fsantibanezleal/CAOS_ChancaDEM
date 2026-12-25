"""Replicates over seeds of an analysed wave of the history matching (requirements DM-060 and DM-061): the same parameter sets, the same
feed class and the same run settings, with the random draws of other seeds (every sphere fed, its fracture energy and the fragments of every break).

A wave runs each point once, with the seed of the product's runs (``points.SEED``). This command reads an analysed wave file, runs its
points again with the seeds asked for and writes ``replicates-<wave file name>`` beside it: the wave's own runs (origin ``wave``) and the new
ones, each with its status, its entry under the failed-run rule of the wave, and its ratios to the measurement. A run is stored under the
key of ``history_match.hm_run_key``, whose run settings hold the seed, so a run that exists is loaded and an interrupted command resumes.
Every job of the command shares one pool of processes, the longest first (by the wave's own wall time), so a slow run never holds the
others back. A contact overflow runs again once with ``max_contacts`` 64, as in a wave.

Nothing here reads a verdict: the wave files are only read, and the readings of the studies stay those of their own single seed.

``--confirm`` runs the last step of the rules (requirement DM-063): the points that meet the held-out condition on the mean of their runs
(``seed_readings``, reading B) were chosen by those runs, so they run again at both held-out feeds with the seeds of ``CONFIRM_SEEDS`` and
``confirmation-<wave file name>`` holds the new runs alone. The command takes the points from the readings and never from its caller.

``--calibration-check`` (requirement DM-071) runs the confirmed points at the calibration feed, where no wave had run them: the points of the
held-out feeds are not those of the calibration feed. ``calibration-check-wave-NN.json`` holds those runs, at the seeds of the readings.
It changes no outcome: it states what a confirmed point gives at the feed the study was calibrated on.

``--step-check`` (requirement DM-072) runs the confirmed points at both held-out feeds with the seeds of the readings at half the time step of
the case (``STEP_SHARE``), the services of the case keeping their interval of simulated time. ``step-check-wave-NN-<feed>.json`` holds those
runs. It changes no outcome: it states whether the throughput and the net power of a confirmed point move with the time step.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import dataclasses
import multiprocessing
import sys
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from . import history_match as hm
from . import points as P
from . import runs as R

SCHEMA = "chancadem.hm.replicates/v1"
CONFIRMATION_SCHEMA = "chancadem.hm.confirmation/v1"
CALIBRATION_CHECK_SCHEMA = "chancadem.hm.calibration-check/v1"
STEP_CHECK_SCHEMA = "chancadem.hm.step-check/v1"
STEP_SHARE = 0.5                   # the time step of a step-check run over the step the case takes [dimensionless]
READ_SEEDS = (1, 2, 3)             # the seeds the readings take, the wave's own run first [seed]
CONFIRM_SEEDS = (4, 5, 6)          # the seeds of the confirmation, none of them read before [seed]
WAVE_FIELDS = ("status", "error", "throughput_whole_run_kg_h", "net_power_whole_run_kw", "wall_s", "passed_share", "emulator_entry", "rerun")


@dataclasses.dataclass(frozen=True)
class Job:
    """One run asked for: the values of a point, its feed class and its seed; ``step_share`` is its time step over the case's."""

    values: Mapping[str, float]
    feed: str
    seed: int
    max_contacts: int | None = None
    step_share: float = 1.0


class SeedRunner:
    """The run function of the replicates: every job in one pool of at most ``jobs`` spawned processes, stored under its key; a run that
    exists is loaded."""

    def __init__(self, runs_dir: str | Path, jobs: int = hm.WAVE_SIZE, threads: int = 1, run_settings: P.RunSettings = hm.RUN_SETTINGS,
                 log: Callable[[str], None] = print):
        self.runs_dir, self.jobs, self.threads, self.settings, self.log = Path(runs_dir), jobs, threads, run_settings, log

    def _settings(self, job: Job) -> P.RunSettings:
        return dataclasses.replace(self.settings, seed=int(job.seed))

    def key(self, job: Job) -> str:
        key = hm.hm_run_key(hm.point_for(job.feed), self._settings(job), job.values, max_contacts=job.max_contacts)
        return key if job.step_share == 1.0 else hm.share_key(key, job.step_share)

    def run(self, jobs: Sequence[Job]) -> list[dict]:
        out: list[dict | None] = [None] * len(jobs)
        todo = []
        for i, job in enumerate(jobs):
            point = hm.point_for(job.feed)
            raw = R.load_raw(self.runs_dir, point, self.key(job), P.STUDIED_CASE)
            if raw is None:
                todo.append(i)
            else:
                out[i] = {**hm.outcome_of_record(raw.record, point, job.values["throw_m"]), "wall_s": raw.wall_s, "origin": "loaded"}
        if todo:
            with concurrent.futures.ProcessPoolExecutor(max_workers=max(1, min(self.jobs, len(todo))),
                                                        mp_context=multiprocessing.get_context("spawn")) as pool:
                futures = {pool.submit(hm._worker, dict(jobs[i].values), jobs[i].feed, str(self.runs_dir), self.threads,
                                       dataclasses.asdict(self._settings(jobs[i])), jobs[i].max_contacts, jobs[i].step_share): i
                           for i in todo}
                for fut in concurrent.futures.as_completed(futures):
                    i = futures[fut]
                    out[i] = fut.result()
                    self.log(f"seed-replicates: seed {jobs[i].seed} at {jobs[i].feed} ended with status {out[i]['status']}")
        return out  # type: ignore[return-value]


def replicates_path(runs_dir: str | Path, wave: int, feed: str) -> Path:
    """``replicates-wave-NN.json`` for the calibration feed, ``replicates-wave-NN-<feed>.json`` for a held-out one."""
    path = hm.wave_path(runs_dir, wave, feed)
    return path.with_name("replicates-" + path.name)


def confirmation_path(runs_dir: str | Path, wave: int, feed: str) -> Path:
    """``confirmation-wave-NN-<feed>.json`` for a held-out feed."""
    path = hm.wave_path(runs_dir, wave, feed)
    return path.with_name("confirmation-" + path.name)


def calibration_check_path(runs_dir: str | Path, wave: int) -> Path:
    """``calibration-check-wave-NN.json``."""
    path = hm.wave_path(runs_dir, wave, hm.CALIBRATION_FEED)
    return path.with_name("calibration-check-" + path.name)


def path_of_step_check(runs_dir: str | Path, wave: int, feed: str) -> Path:
    """``step-check-wave-NN-<feed>.json`` for a held-out feed."""
    path = hm.wave_path(runs_dir, wave, feed)
    return path.with_name("step-check-" + path.name)


def _ratios(q: float, p: float, measured: Mapping[str, Any]) -> dict[str, float]:
    t, w = q / measured["throughput_kg_h"], p / measured["net_power_kw"]
    return {"throughput": t, "net_power": w, "energy": w / t}


def _source(runs_dir: Path, wave: int, feed: str, space: hm.Space, measured) -> dict:
    """The analysed wave file the replicates repeat; ``ValueError`` when it is absent, not analysed, of another measurement or package."""
    path = hm.wave_path(runs_dir, wave, feed)
    doc = hm.read_wave(path)
    if doc is None:
        raise ValueError(f"there is no wave file {path.name} in the runs folder: a wave is run before its replicates")
    hm._check_space(doc, space, path)
    if doc.get("status") != "analysed":
        raise ValueError(f"{path.name} is {doc.get('status')}, not analysed: a wave is run before its replicates")
    if doc["crushdem"] != hm.installed_crushdem_version():
        raise ValueError(f"{path.name} was run on crushdem {doc['crushdem']}, and {hm.installed_crushdem_version()} is installed: a replicate "
                         "differs from its run by the seed only")
    if doc["measured"] != hm._measured_block(measured):
        raise ValueError(f"{path.name} states another measurement than the package's")
    return doc


def _check_seeds(seeds: Sequence[int]) -> tuple[int, ...]:
    out = tuple(int(s) for s in seeds)
    if not out or len(set(out)) != len(out) or any(s < 1 for s in out) or P.SEED in out:
        raise ValueError(f"the seeds are different positive integers other than {P.SEED}, the seed of the wave's own runs; got {list(seeds)}")
    return out


def _row(point_id: str, values: Mapping[str, float], job: Job, key: str, oc: Mapping[str, Any], rerun: dict | None, measured, rule: str) -> dict:
    share = hm.passed_share(oc)
    entry = hm.emulator_entry(oc["status"], share, rule)
    q, p = oc.get("throughput_whole_run_kg_h"), oc.get("net_power_whole_run_kw")
    if entry is not None and hm.outputs_of(q, p, measured) is None:
        entry = None
    return {"id": point_id, "seed": job.seed, "values": dict(values), "key": key, "origin": oc.get("origin"), "status": oc["status"],
            "error": oc.get("error"), "throughput_whole_run_kg_h": q, "net_power_whole_run_kw": p, "wall_s": oc.get("wall_s"),
            "passed_share": share, "emulator_entry": entry, "rerun": rerun,
            "ratios": None if entry is None else _ratios(q, p, hm._measured_block(measured))}


def _execute(jobs: Sequence[Job], runner) -> tuple[list[dict], list[str], dict[int, dict]]:
    """The outcomes of the jobs in their order, their keys, and the run-again record of each job whose contact list overflowed."""
    keys = [runner.key(j) for j in jobs]
    outcomes = runner.run(jobs)
    reruns: dict[int, dict] = {}
    over = [i for i, oc in enumerate(outcomes) if hm._overflowed(oc)]
    if over:
        again = [dataclasses.replace(jobs[i], max_contacts=hm.RERUN_MAX_CONTACTS) for i in over]
        for i, job, oc in zip(over, again, runner.run(again)):
            reruns[i] = {"max_contacts": hm.RERUN_MAX_CONTACTS, "first_status": outcomes[i]["status"], "first_error": outcomes[i].get("error"),
                         "first_key": keys[i]}
            outcomes[i], keys[i] = oc, runner.key(job)
    return outcomes, keys, reruns


def run_replicates(runs_dir: str | Path, wave: int, feeds: Sequence[str], seeds: Sequence[int], runner, *, space: hm.Space,
                   measured_for: Callable[[str], Any] = hm.package_measured, log: Callable[[str], None] = print) -> list[dict]:
    """Run the points of the wave at each feed class of ``feeds`` with each seed of ``seeds`` through ``runner`` (``key(job)`` and
    ``run(jobs)``), and write one file per feed. Every source file is checked before anything runs. Returns the files' JSON forms."""
    runs_dir, seeds = Path(runs_dir), _check_seeds(seeds)
    if not feeds or len(set(feeds)) != len(feeds):
        raise ValueError("the feed classes are named once each, and there is at least one")
    measured = {f: measured_for(f) for f in feeds}
    sources = {f: _source(runs_dir, wave, f, space, measured[f]) for f in feeds}
    asked = [(f, r, Job(r["values"], f, s)) for f in feeds for s in seeds for r in sources[f]["runs"]]
    asked.sort(key=lambda a: -(a[1]["wall_s"] or 0.0))                   # the longest first; a stable sort, so the order is reproduced
    outcomes, keys, reruns = _execute([a[2] for a in asked], runner)
    docs = []
    for f in feeds:
        src, rows = sources[f], []
        for r in src["runs"]:
            ratios = None if r["emulator_entry"] is None else _ratios(r["throughput_whole_run_kg_h"], r["net_power_whole_run_kw"], src["measured"])
            rows.append({"id": r["id"], "seed": P.SEED, "values": r["values"], "key": r["key"], "origin": "wave",
                         **{k: r[k] for k in WAVE_FIELDS}, "ratios": ratios})
        for i, (feed, r, job) in enumerate(asked):
            if feed == f:
                rows.append(_row(r["id"], r["values"], job, keys[i], outcomes[i], reruns.get(i), measured[f], src["failed_run_rule"]))
        order = {r["id"]: n for n, r in enumerate(src["runs"])}
        rows.sort(key=lambda x: (order[x["id"]], x["seed"]))
        doc = {"schema": SCHEMA, "wave": wave, "feed_class": f, "source": hm.wave_path(runs_dir, wave, f).name, "crushdem": src["crushdem"],
               "parameters": src["parameters"], "measured": src["measured"], "failed_run_rule": src["failed_run_rule"],
               "seeds": sorted((P.SEED, *seeds)), "runs": rows}
        validate_replicates(doc, src)
        path = replicates_path(runs_dir, wave, f)
        docs.append(hm.write_wave(path, doc))
        log(f"seed-replicates: {sum(1 for x in rows if x['ratios'] is not None)} of {len(rows)} runs of wave {wave} at {f} have ratios -> {path}")
    return docs


def validate_replicates(doc: Mapping[str, Any], source: Mapping[str, Any]) -> None:
    """``ValueError`` unless the file holds every point of its wave once at every seed, with the wave's values, one key per run, no number
    that is not finite, ratios exactly for the runs that enter, and the wave's own runs as the wave file states them."""
    _validate_runs(doc, source, [r["id"] for r in source["runs"]], "replicates")


def validate_confirmation(doc: Mapping[str, Any], source: Mapping[str, Any]) -> None:
    """``ValueError`` unless the file holds the points it names once at every seed of ``CONFIRM_SEEDS`` and no other run, with the wave's
    values, one key per run, no number that is not finite and ratios exactly for the runs that enter."""
    if doc["seeds"] != list(CONFIRM_SEEDS):
        raise ValueError(f"the confirmation was run with the seeds {doc['seeds']}, not {list(CONFIRM_SEEDS)}")
    _validate_runs(doc, source, doc["points"], "confirmation")


def validate_calibration_check(doc: Mapping[str, Any], source: Mapping[str, Any]) -> None:
    """``ValueError`` unless the file is of the calibration feed and holds the points it names once at every seed of ``READ_SEEDS`` and no
    other run, with the values of the held-out wave they come from, one key per run and ratios exactly for the runs that enter."""
    if doc["feed_class"] != hm.CALIBRATION_FEED:
        raise ValueError(f"the calibration check was run at {doc['feed_class']}, not {hm.CALIBRATION_FEED}")
    if doc["seeds"] != list(READ_SEEDS):
        raise ValueError(f"the calibration check was run with the seeds {doc['seeds']}, not {list(READ_SEEDS)}")
    _validate_runs(doc, source, doc["points"], "calibration check", own_runs=False)


def validate_step_check(doc: Mapping[str, Any], source: Mapping[str, Any], case_runs: Mapping[str, Any], feed: str) -> None:
    """``ValueError`` unless the file is of ``feed`` at ``STEP_SHARE`` and holds the points it names once at every seed of ``READ_SEEDS`` and
    no other run, with the values of the wave ``source``, ratios exactly for the runs that enter and no key of a run of ``case_runs`` (the
    replicates of that feed, at the step of the case)."""
    if doc["feed_class"] != feed:
        raise ValueError(f"the step check of {feed} was run at {doc['feed_class']}")
    if doc["step_share"] != STEP_SHARE:
        raise ValueError(f"the step check was run at {doc['step_share']} of the step, not {STEP_SHARE}")
    if doc["seeds"] != list(READ_SEEDS):
        raise ValueError(f"the step check was run with the seeds {doc['seeds']}, not {list(READ_SEEDS)}")
    unknown = sorted(set(doc["points"]) - {r["id"] for r in source["runs"]})
    if unknown:
        raise ValueError(f"the wave holds no point {', '.join(unknown)} of the step check")
    _validate_runs(doc, source, doc["points"], "step check", own_runs=False)
    at_case_step = {(r["id"], r["seed"]): r["key"] for r in case_runs["runs"]}
    for r in doc["runs"]:
        if r["key"] == at_case_step.get((r["id"], r["seed"])):
            raise ValueError(f"{r['id']} at seed {r['seed']} has the key of the run at the step of the case")


def _validate_runs(doc: Mapping[str, Any], source: Mapping[str, Any], points: Sequence[str], what: str, own_runs: bool = True) -> None:
    hm._finite(dict(doc), what)
    want = {(i, s) for i in points for s in doc["seeds"]}
    got = [(r["id"], r["seed"]) for r in doc["runs"]]
    if len(got) != len(set(got)) or set(got) != want:
        raise ValueError(f"the {what} file does not hold every point asked for once at every seed")
    if len({r["key"] for r in doc["runs"]}) != len(doc["runs"]):
        raise ValueError(f"two runs of the {what} file have one key")
    own = {r["id"]: r for r in source["runs"]}
    for r in doc["runs"]:
        if r["values"] != own[r["id"]]["values"]:
            raise ValueError(f"{r['id']} at seed {r['seed']} has other values than its wave")
        if (r["ratios"] is None) != (r["emulator_entry"] is None):
            raise ValueError(f"{r['id']} at seed {r['seed']} states ratios without an entry, or an entry without ratios")
        if own_runs and r["seed"] == P.SEED and any(r[k] != own[r["id"]][k] for k in ("key", *WAVE_FIELDS)):
            raise ValueError(f"{r['id']} at seed {P.SEED} is not the wave's own run")


def run_confirmation(runs_dir: str | Path, runner, *, space: hm.Space, measured_for: Callable[[str], Any] = hm.package_measured,
                     log: Callable[[str], None] = print) -> list[dict]:
    """Run the points that meet the held-out condition on the mean (``seed_readings.read``) again at both held-out feeds with
    ``CONFIRM_SEEDS`` and write one file per feed. ``ValueError`` when the readings are pending or no point meets."""
    from . import hm_document as hd
    from . import seed_readings

    runs_dir = Path(runs_dir)
    reading = seed_readings.read(runs_dir, space)
    if reading["outcome"] == "pending":
        raise ValueError("the readings are pending, there is nothing to confirm yet: missing " + ", ".join(reading["missing"]))
    chosen = reading["points_meeting_on_mean"]
    if not chosen:
        raise ValueError("no point meets the held-out condition on the mean at both feeds: there is nothing to confirm")
    feeds, wave = hd.HELD_OUT_FEEDS, hd.HELD_OUT_WAVE
    measured = {f: measured_for(f) for f in feeds}
    sources = {f: _source(runs_dir, wave, f, space, measured[f]) for f in feeds}
    asked = [(f, r, Job(r["values"], f, s)) for f in feeds for s in CONFIRM_SEEDS for r in sources[f]["runs"] if r["id"].rsplit("-", 1)[1] in chosen]
    asked.sort(key=lambda a: -(a[1]["wall_s"] or 0.0))
    outcomes, keys, reruns = _execute([a[2] for a in asked], runner)
    docs = []
    for f in feeds:
        src = sources[f]
        order = {r["id"]: n for n, r in enumerate(src["runs"])}
        rows = [_row(r["id"], r["values"], job, keys[i], outcomes[i], reruns.get(i), measured[f], src["failed_run_rule"])
                for i, (feed, r, job) in enumerate(asked) if feed == f]
        rows.sort(key=lambda x: (order[x["id"]], x["seed"]))
        doc = {"schema": CONFIRMATION_SCHEMA, "wave": wave, "feed_class": f, "source": hm.wave_path(runs_dir, wave, f).name, "crushdem": src["crushdem"],
               "parameters": src["parameters"], "measured": src["measured"], "failed_run_rule": src["failed_run_rule"], "seeds": list(CONFIRM_SEEDS),
               "points": [i for i in order if i.rsplit("-", 1)[1] in chosen], "runs": rows}
        validate_confirmation(doc, src)
        path = confirmation_path(runs_dir, wave, f)
        docs.append(hm.write_wave(path, doc))
        log(f"seed-replicates: {len(chosen)} points of wave {wave} at {f} ran again with seeds {', '.join(map(str, CONFIRM_SEEDS))} -> {path}")
    return docs


def run_calibration_check(runs_dir: str | Path, runner, *, space: hm.Space, measured_for: Callable[[str], Any] = hm.package_measured,
                          log: Callable[[str], None] = print) -> dict:
    """Run the confirmed points (``seed_readings.read``) at the calibration feed with ``READ_SEEDS`` and write their file. ``ValueError``
    when no point is confirmed."""
    from . import hm_document as hd
    from . import seed_readings

    runs_dir = Path(runs_dir)
    reading = seed_readings.read(runs_dir, space)
    if reading["outcome"] != "confirmed":
        raise ValueError(f"the readings are {reading['outcome']}: only a confirmed point is run at the calibration feed")
    chosen, wave, feed = reading["confirmation"]["points_meeting"], hd.HELD_OUT_WAVE, hm.CALIBRATION_FEED
    src = _source(runs_dir, wave, hd.HELD_OUT_FEEDS[0], space, measured_for(hd.HELD_OUT_FEEDS[0]))
    measured = measured_for(feed)
    asked = [(r, Job(r["values"], feed, s)) for r in src["runs"] if r["id"].rsplit("-", 1)[1] in chosen for s in READ_SEEDS]
    outcomes, keys, reruns = _execute([a[1] for a in asked], runner)
    rows = [_row(r["id"], r["values"], job, keys[i], outcomes[i], reruns.get(i), measured, src["failed_run_rule"])
            for i, (r, job) in enumerate(asked)]
    doc = {"schema": CALIBRATION_CHECK_SCHEMA, "wave": wave, "feed_class": feed, "source": hm.wave_path(runs_dir, wave, hd.HELD_OUT_FEEDS[0]).name,
           "crushdem": src["crushdem"], "parameters": src["parameters"], "measured": hm._measured_block(measured),
           "failed_run_rule": src["failed_run_rule"], "seeds": list(READ_SEEDS),
           "points": [r["id"] for r in src["runs"] if r["id"].rsplit("-", 1)[1] in chosen], "runs": rows}
    validate_calibration_check(doc, src)
    path = calibration_check_path(runs_dir, wave)
    log(f"seed-replicates: {len(chosen)} confirmed points ran at {feed} with seeds {', '.join(map(str, READ_SEEDS))} -> {path}")
    return hm.write_wave(path, doc)


def run_step_check(runs_dir: str | Path, runner, *, space: hm.Space, measured_for: Callable[[str], Any] = hm.package_measured,
                   log: Callable[[str], None] = print) -> list[dict]:
    """Run the confirmed points (``seed_readings.read``) at both held-out feeds with ``READ_SEEDS`` at ``STEP_SHARE`` of the time step and
    write one file per feed. ``ValueError`` when no point is confirmed."""
    from . import hm_document as hd
    from . import seed_readings

    runs_dir = Path(runs_dir)
    reading = seed_readings.read(runs_dir, space)
    if reading["outcome"] != "confirmed":
        raise ValueError(f"the readings are {reading['outcome']}: only a confirmed point is run at another time step")
    chosen, feeds, wave = reading["confirmation"]["points_meeting"], hd.HELD_OUT_FEEDS, hd.HELD_OUT_WAVE
    measured = {f: measured_for(f) for f in feeds}
    sources = {f: _source(runs_dir, wave, f, space, measured[f]) for f in feeds}
    asked = [(f, r, Job(r["values"], f, s, step_share=STEP_SHARE)) for f in feeds for s in READ_SEEDS for r in sources[f]["runs"]
             if r["id"].rsplit("-", 1)[1] in chosen]
    asked.sort(key=lambda a: -(a[1]["wall_s"] or 0.0))
    outcomes, keys, reruns = _execute([a[2] for a in asked], runner)
    docs = []
    for f in feeds:
        src = sources[f]
        order = {r["id"]: n for n, r in enumerate(src["runs"])}
        rows = [_row(r["id"], r["values"], job, keys[i], outcomes[i], reruns.get(i), measured[f], src["failed_run_rule"])
                for i, (feed, r, job) in enumerate(asked) if feed == f]
        rows.sort(key=lambda x: (order[x["id"]], x["seed"]))
        doc = {"schema": STEP_CHECK_SCHEMA, "wave": wave, "feed_class": f, "source": hm.wave_path(runs_dir, wave, f).name, "crushdem": src["crushdem"],
               "parameters": src["parameters"], "measured": src["measured"], "failed_run_rule": src["failed_run_rule"], "step_share": STEP_SHARE,
               "seeds": list(READ_SEEDS), "points": [i for i in order if i.rsplit("-", 1)[1] in chosen], "runs": rows}
        validate_step_check(doc, src, hm.read_wave(replicates_path(runs_dir, wave, f)), f)
        path = path_of_step_check(runs_dir, wave, f)
        docs.append(hm.write_wave(path, doc))
        log(f"seed-replicates: {len(chosen)} confirmed points ran at {f} at {STEP_SHARE:g} of the time step with seeds "
            f"{', '.join(map(str, READ_SEEDS))} -> {path}")
    return docs


def _document_command(runs_dir: Path, output: Path | None, space: hm.Space) -> int:
    """Build and write ``dem/seed-replicates.json`` (DM-064) and list it in the index of the same root when one exists (DM-066): 3 and
    nothing written when the folder holds no replicate file or a file is invalid; the runs folder is only read. A folder of the other
    space is refused (``SpaceMismatch``) before anything is built or written."""
    from .. import __version__
    from . import seed_document

    root = output if output is not None else Path(__file__).resolve().parents[3] / "data" / "derived"
    try:
        hm.check_folder(runs_dir, space)
        doc = seed_document.build(runs_dir, space, __version__)
    except hm.SpaceMismatch as exc:
        raise SystemExit(f"seed-replicates: {exc}") from exc
    except (seed_document.NoReplicateFiles, ValueError) as exc:
        print(f"seed-replicates: {exc}", file=sys.stderr)
        return 3
    path = seed_document.write(doc, root)
    from ..pipeline import PipelinePaths, refresh_files, write_readiness

    paths = PipelinePaths.from_output(output)
    if (paths.manifests / "index.json").is_file():
        refresh_files(paths)
        write_readiness(paths)
    v = doc["verdict"]
    print(f"seed-replicates: document {v['result']}" + ("" if v["pending_reason"] is None else f" ({v['pending_reason']})") + f" -> {path}")
    return 0


def main(argv: Sequence[str] | None = None, *, space: hm.Space | None = None, measured_for=hm.package_measured, runner=None) -> int:
    """``run.py seed-replicates [--space seven|size-law] --wave N --seeds 2,3 --runs <folder> [--feed F ...] [--jobs 9] [--threads 1]``,
    ``run.py seed-replicates [--space ...] --confirm --runs <folder> [--jobs 9] [--threads 1]``,
    ``run.py seed-replicates [--space ...] --calibration-check --runs <folder> [--jobs 9] [--threads 1]``,
    ``run.py seed-replicates [--space ...] --step-check --runs <folder> [--jobs 9] [--threads 1]``,
    ``run.py seed-replicates [--space ...] --last-passages --runs <folder> [--records <folder> ...]`` (DM-079: reads raw records, runs nothing), or
    ``run.py seed-replicates [--space ...] --document --runs <folder> [--output <root>]`` (DM-064: reads the folder, runs nothing)."""
    ap = argparse.ArgumentParser(prog="run.py seed-replicates", description=__doc__.split("\n\n")[0])
    ap.add_argument("--space", choices=hm.SPACES, default="seven", help="the parameter space of the runs folder")
    ap.add_argument("--confirm", action="store_true", help="run the points the readings chose again with seeds never read; takes no wave, seed or feed")
    ap.add_argument("--calibration-check", action="store_true", dest="check",
                    help="run the confirmed points at the calibration feed; takes no wave, seed or feed")
    ap.add_argument("--step-check", action="store_true", dest="step",
                    help="run the confirmed points at both held-out feeds at half the time step; takes no wave, seed or feed")
    ap.add_argument("--last-passages", action="store_true", dest="passages",
                    help="write last-passages.json in the folder: the stopped runs read to the last stroke that passed rock, from their raw records")
    ap.add_argument("--document", action="store_true",
                    help="build dem/seed-replicates.json from the folder; takes no wave, seed, feed or other command")
    ap.add_argument("--output", type=Path, help="--document: the root the document is written under (default data/derived of the repository)")
    ap.add_argument("--records", type=Path, action="append", default=[],
                    help="--last-passages: a further folder with raw records of the runs, where the wave's own are kept; repeat it for several")
    ap.add_argument("--wave", type=int, help="the analysed wave whose points run again")
    ap.add_argument("--seeds", help=f"the seeds, separated by commas (never {P.SEED}, the wave's own)")
    ap.add_argument("--runs", type=Path, required=True, help="the folder of the raw run records and the wave files")
    ap.add_argument("--feed", action="append", choices=hm.FEEDS, help="a feed class; repeat it for several (default: the three)")
    ap.add_argument("--jobs", type=int, default=hm.WAVE_SIZE, help=f"the runs in parallel, one process each (default {hm.WAVE_SIZE})")
    ap.add_argument("--threads", type=int, default=1, help="the threads each run may use (default 1)")
    args = ap.parse_args(argv)
    commands = [name for name, asked in (("--confirm", args.confirm), ("--calibration-check", args.check), ("--step-check", args.step),
                                    ("--last-passages", args.passages)) if asked]
    if len(commands) > 1:
        ap.error(f"{' and '.join(commands)} are different commands: give one of them")
    if commands and (args.wave is not None or args.seeds or args.feed):
        ap.error(f"{commands[0]} takes its wave, points, feeds and seeds from the rules: --wave, --seeds and --feed do not apply")
    if args.document and (commands or args.wave is not None or args.seeds is not None or args.feed):
        ap.error("--document reads the folder: --confirm, --calibration-check, --step-check, --last-passages, --wave, --seeds and --feed do not apply")
    if args.output is not None and not args.document:
        ap.error("--output goes with --document")
    if args.records and not args.passages:
        ap.error("--records goes with --last-passages")
    if not args.document and not commands and (args.wave is None or not args.seeds):
        ap.error("--wave and --seeds are required")
    try:
        seeds = [] if commands or args.document else [int(s) for s in args.seeds.split(",")]
    except ValueError:
        ap.error("--seeds takes integers separated by commas")
    try:
        hm.require_crushdem(hm.SIZE_LAW_MIN if args.space == "size-law" else hm.SEVEN_MIN)
        space = space or hm.parameter_space(kind=args.space)
        if args.document:
            return _document_command(args.runs, args.output, space)
        if args.passages:
            from . import last_passages
            return last_passages.command(args.runs, args.records, space)
        hm.check_folder(args.runs, space)
        runner = runner or SeedRunner(args.runs, args.jobs, args.threads)
        if args.confirm:
            run_confirmation(args.runs, runner, space=space, measured_for=measured_for)
        elif args.check:
            run_calibration_check(args.runs, runner, space=space, measured_for=measured_for)
        elif args.step:
            run_step_check(args.runs, runner, space=space, measured_for=measured_for)
        else:
            run_replicates(args.runs, args.wave, args.feed or list(hm.FEEDS), seeds, runner, space=space, measured_for=measured_for)
    except (hm.PackageTooOld, ValueError) as exc:
        print(f"seed-replicates: {exc}", file=sys.stderr)
        return 1
    return 0
