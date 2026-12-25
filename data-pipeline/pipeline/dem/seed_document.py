"""The document of the replicates over seeds (catalog row ``dem-seed-replicates``, DM-064): every run the readings of DM-062 and DM-063
rest on, and those readings, in one file the product reads (``dem/seed-replicates.json``).

The document is a pure reading of a runs folder: it runs no simulation and writes nothing into the folder. It computes none of the
readings. Every number of ``verdict``, of each feed's ``spread`` and held-out points, of ``region`` and of ``confirmation`` is the value
``seed_readings.read`` returned; the runs beside them (status, entry, passed share, ratios) are the files' own.

The rules it states, which ``seed_readings`` applies:

* The spread of a feed is the pooled variance within a point of the logarithm of each ratio, over the runs that entered as ``complete``
  or ``drained``, at the points with at least ``least_runs`` of them. A choked run's throughput is an upper bound and never enters.
* A held-out point meets the condition on the mean when at least ``least_runs`` runs entered and the geometric means of their ratios keep
  the throughput ratio at most ``throughput_max`` and the energy ratio at least ``energy_min``. It counts when it meets at both held-out
  feeds.
* A run that entered as ``drained`` waited, with a rock or two locked in the chamber, before it was called stalled, and its whole-run
  throughput and net power count those strokes. ``last_passage`` states its ratios read to the last stroke that passed rock, from the
  folder's ``last-passages.json`` (``last_passages``), and ``spread_to_last_passage`` the spread of the feed with them
  (CAOS_ChancaDEM#212). They enter no rule: the readings and the verdict are of the whole-run figures, for which the rules were written.
* The region is the calibration region as the study read it and again with the variance between seeds of the calibration feed.
* The points that meet were chosen by their runs, so they are only to confirm; new seeds alone confirm or refuse them, and the setting
  is accepted only when it is confirmed and the region with the spread holds a candidate in the acceptance box.
* The held-out points are not those of the calibration feed. ``calibration_check`` states what each confirmed point gives there, and it
  changes neither the result nor the acceptance.
* ``step_check`` states each confirmed point at both held-out feeds with its runs at half the time step of the case, whether its throughput and
  net power move and whether it still meets the held-out condition there; it changes neither the result nor the acceptance.

A point id is ``p0`` to ``p8`` within its feed class: the points of the calibration feed are not those of the held-out feeds, which are
the same nine at both.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from ..io.formats import write_json
from . import history_match as hm
from . import hm_document as hd
from . import last_passages as lp
from . import seed_readings as rd
from . import seed_replicates as sr

SCHEMA = "chancadem.dem.seed-replicates/v1"
DOCUMENT_REL = "dem/seed-replicates.json"
RUN_FIELDS = ("seed", "origin", "status", "emulator_entry", "passed_share", "ratios")
MEAN_FIELDS = ("entered", "mean_ratios", "meets_on_mean", "seeds_disagree")
CHECK_FIELDS = ("entered", "mean_ratios", "reading")
STEP_FIELDS = ("entered", "mean_ratios", "change", "standard_error", "reading", "meets_on_mean")


class NoReplicateFiles(RuntimeError):
    """The runs folder holds no replicate file: nothing is built or written."""


def _number(point_id: str) -> int:
    return int(point_id[1:])


def _to_last_passage(run: Mapping[str, Any], doc: Mapping[str, Any], passages: Mapping[str, dict] | None) -> dict | None:
    """The ratios of a stopped run read to the last stroke that passed rock, from the folder's file of them; None when the folder has none.
    ``ValueError`` when the file is there and does not state the run."""
    if passages is None:
        return None
    if (x := passages.get(run["key"])) is None:
        raise ValueError(f"{lp.NAME} does not state {run['id']} with seed {run['seed']}, which entered as drained: write it again with --last-passages")
    return {**{k: x[k] for k in ("stroke", "strokes", "held")}, "ratios": sr._ratios(x["throughput_kgph"], x["net_power_kw"], doc["measured"])}


def _spread_to_last_passage(points: Sequence[Mapping[str, Any]]) -> dict | None:
    """The spread of a feed with each drained run at its figures to the last passage; None when those of one are missing."""
    runs = [{"id": p["id"], **r, "ratios": (r["last_passage"] or {}).get("ratios") if "last_passage" in r else r["ratios"]} for p in points for r in p["runs"]]
    return None if any("last_passage" in r and r["last_passage"] is None for r in runs) else rd.spread({"runs": runs})


def _points(space: hm.Space, doc: Mapping[str, Any], rows: Sequence[Mapping[str, Any]] | None,
            passages: Mapping[str, dict] | None) -> list[dict]:
    """The points of a file of runs, in point order and each point's runs in seed order; ``rows`` are the readings' rows of a held-out
    feed (None for a file of the calibration feed, which has no held-out condition)."""
    by: dict[str, list[dict]] = {}
    for r in doc["runs"]:
        by.setdefault(r["id"].rsplit("-", 1)[1], []).append(r)
    read = None if rows is None else {r["id"]: r for r in rows}
    out = []
    for pid in sorted(by, key=_number):
        runs = sorted(by[pid], key=lambda r: r["seed"])
        point = {"id": pid, "values": {n: float(runs[0]["values"][n]) for n in space.names},
                 "runs": [{k: r[k] for k in RUN_FIELDS} for r in runs]}
        for run, r in zip(point["runs"], runs):
            if r["emulator_entry"] == "drained":
                run["last_passage"] = _to_last_passage(r, doc, passages)
        if read is not None:
            for run in point["runs"]:
                run["meets"] = read[pid]["meets_by_seed"][str(run["seed"])]
            point.update({k: read[pid][k] for k in MEAN_FIELDS})
        out.append(point)
    return out


def build(runs_dir: str | Path, space: hm.Space, version: str) -> dict:
    """The document of the runs folder (read only) for the product ``version``. ``NoReplicateFiles`` when the folder holds no replicate
    file; a file that is present and invalid is a ``ValueError``."""
    folder = Path(runs_dir)
    reps = {f: hm.read_wave(sr.replicates_path(folder, rd.WAVE, f)) for f in hm.FEEDS}
    present = {f: d for f, d in reps.items() if d is not None}
    if not present:
        raise NoReplicateFiles(f"no replicate file in {folder.name!r}: nothing to build the document from")
    try:
        for f, d in present.items():     # the readings check a file only beside its wave file; the space is checked of every file
            hm._check_space(d, space, sr.replicates_path(folder, rd.WAVE, f))
        doc = _document(folder, space, version, present, rd.read(folder, space), lp.read(folder))
    except (KeyError, TypeError) as exc:
        raise ValueError(f"a file of the folder is not as the runs are written: {type(exc).__name__} {exc}") from exc
    hd.check_no_local_path(doc)
    return doc


def _document(folder: Path, space: hm.Space, version: str, present: Mapping[str, dict], reading: Mapping[str, Any],
              passages: Mapping[str, dict] | None) -> dict:
    pending = reading["outcome"] == "pending"
    feeds = []
    for f, d in present.items():
        held = f in hd.HELD_OUT_FEEDS
        points = _points(space, d, reading["held_out"][f] if held else None, passages)
        waited = any("last_passage" in r for p in points for r in p["runs"])
        feeds.append({"feed_class": f, "kind": hm.kind_of(f), "spread": reading["spread"][f],
                      **({"spread_to_last_passage": _spread_to_last_passage(points)} if waited else {}), "points": points})
    confirmation, confirmation_files = None, []
    if reading["confirmation"] is not None:
        read = reading["confirmation"]
        confirmation = {"seeds": read["seeds"], "feeds": [], "points_meeting": read["points_meeting"]}
        for f in hd.HELD_OUT_FEEDS:
            path = sr.confirmation_path(folder, rd.WAVE, f)
            confirmation_files.append(path.name)
            confirmation["feeds"].append({"feed_class": f, "points": _points(space, hm.read_wave(path), read["held_out"][f], passages)})
    check, check_files = None, []
    if reading["calibration_check"] is not None:
        read = reading["calibration_check"]
        path = sr.calibration_check_path(folder, rd.WAVE)
        rows = {r["id"]: r for r in read["points"]}
        check_files.append(path.name)
        check = {"feed_class": read["feed_class"], "seeds": read["seeds"],
                 "points": [{**p, **{k: rows[p["id"]][k] for k in CHECK_FIELDS}} for p in _points(space, hm.read_wave(path), None, passages)]}
    step, step_files = None, None
    if reading["step_check"] is not None:
        read = reading["step_check"]
        step = {"step_share": read["step_share"], "seeds": read["seeds"], "feeds": [], "points_meeting": read["points_meeting"]}
        step_files = []
        for f in hd.HELD_OUT_FEEDS:
            path = sr.path_of_step_check(folder, rd.WAVE, f)
            step_files.append(path.name)
            runs = {p["id"]: p["runs"] for p in _points(space, hm.read_wave(path), None, passages)}
            step["feeds"].append({"feed_class": f, "points": [{"id": r["id"], "runs": runs[r["id"]], **{k: r[k] for k in STEP_FIELDS}}
                                                              for r in read["feeds"][f]]})
    waves = [hm.wave_path(folder, w, hm.CALIBRATION_FEED) for w in hd.CALIBRATION_WAVES]
    waves = [p for p in waves if (hm.read_wave(p) or {}).get("status") == "analysed"]
    waves += [p for f in present if (p := hm.wave_path(folder, rd.WAVE, f)) not in waves and hm.read_wave(p) is not None]
    held_rows = None if pending else [r for rows in reading["held_out"].values() for r in rows]
    return {
        "schema": SCHEMA, "engine_version": version, "crushdem": ", ".join(sorted({d["crushdem"] for d in present.values()})),
        "study": hm.space_kind(space), "wave": rd.WAVE,
        "thresholds": {"held_out": hd.thresholds()["held_out"], "least_runs": rd.LEAST_RUNS,
                       "calibration_box": hd.thresholds()["calibration_box"]},
        "seeds": {"read": list(sr.READ_SEEDS), "confirm": list(sr.CONFIRM_SEEDS)},
        "files": {"replicates": [sr.replicates_path(folder, rd.WAVE, f).name for f in present], "confirmation": confirmation_files,
                  "calibration_check": check_files, "step_check": step_files, "waves": [p.name for p in waves], "missing": reading["missing"]},
        "measured": [hd._measurement(d) for d in present.values()],
        "feeds": feeds,
        "region": reading["region"],
        "confirmation": confirmation,
        "calibration_check": check,
        "step_check": step,
        "verdict": {"result": reading["outcome"],
                    "pending_reason": "files missing or not analysed: " + ", ".join(reading["missing"]) if pending else None,
                    "readings": None if held_rows is None else len(held_rows),
                    "readings_that_differ": reading["readings_that_differ"],
                    "points_meeting_on_mean": reading["points_meeting_on_mean"], "accepted": reading["accepted"]},
    }


def write(doc: dict, root: str | Path) -> Path:
    """Write the document to ``<root>/dem/seed-replicates.json`` (compact JSON; a number that is not finite is refused)."""
    json.dumps(doc, allow_nan=False)
    path = Path(root) / DOCUMENT_REL
    write_json(path, doc)
    return path
