"""The history-matching document (catalog row ``dem-history-match``, DM-044 to DM-047 and DM-054): what the wave files of the study say, in
one file the product's views, notebooks and report read. There are two documents: the seven-parameter study's (``dem/history-match.json``,
decision 2) and the size-law study's (``dem/history-match-size-law.json``, decision 3, the eight parameters), each built from the wave
files of its own runs folder.

The document is a pure reading of the wave files of a runs folder (``history_match.py``): it runs no simulation, designs and writes no
wave, and writes nothing into the folder. It states the seven parameters, the measurement of each feed, every calibration wave (each
run, the region under each failed-run rule, the choke screen, the predicted ratio quantiles, the closest run) and every held-out wave
(each point with its ratios and whether it meets the held-out condition) and, apart, the verdict against the rules written before the
runs (the coordination plan of the study, decision 2).

THE RULES, FIXED BEFORE THE RUNS. Accept: the non-implausible region at the calibration feed reaches a throughput ratio of 0.8 to 1.25
and a power ratio of 0.7 to 1.3 (clause 1), and at both held-out feeds the throughput ratio is at most 1.5 and the energy ratio at
least 0.5 (clause 2). Kill, if any one holds: the region is empty after four waves; the held-out throughput ratio is above 2.0 at either
held-out feed for every point tested there; the region needs a parameter outside its physical range. The readings the rules leave open
are fixed here and stated in the document:

* Ratios. Throughput ratio T = whole-run throughput over the measured one at the feed, power ratio P likewise, energy ratio
  E = (P / T), that is ((power / throughput) over the measured ratio of the two). A calibration run's ratios are the exponentials of its
  outputs (the natural logarithms the emulators are fitted on); a held-out run carries its ratios.
* A held-out point MEETS the condition at a feed when its run has ratios, entered as ``complete`` or ``drained`` (a ``choked`` run's
  throughput is an upper bound, so it never meets), T <= 1.5 and E >= 0.5. It does not meet when it has ratios and fails any part; it is
  null when the run has no ratios (a failed run): counted in neither direction.
* Clause 2 is read per parameter set: it holds when at least one point meets the condition at every held-out feed (the same nine points
  are run at both feeds). A reading that lets different points pass at different feeds is not used.
* Clause 1: wave 4's region is rebuilt with ``analyse`` under the primary failed-run rule (fixed seeds: the same survivors as the wave
  file) and the survivors whose emulated mean ratios are inside the box, both limits included, are counted (``in_box``); the clause holds
  when at least one is.
* Kill 2 reads the nine points tested at a feed, not the continuous region: it fires at a feed when every run with ratios there has a
  throughput ratio above 2.0 and none of them choked (a choked run's throughput is an upper bound, so it never counts as above); it
  fires when it fires at either feed.
* Kill 3 reads the survivors' ranges of wave 4's region: it fires when a parameter's survivors leave the parameter's range. The space is
  the physical range, so a region that needed a value outside it could only show as survivors piled against an edge; the document gives
  each parameter's share of survivors at either edge as the evidence.

``result`` is ``killed`` when a kill fired, else ``accepted`` when both clauses hold, else ``neither``; ``pending`` (with the files that
are missing) when a wave from 1 to 4 or a held-out wave file is absent or not analysed, with the clauses that cannot be evaluated null.

THE SIZE-LAW STUDY (decision 3, CAOS_ChancaDEM#185, written 2026-12-13 before any run). Its rules, verbatim: "Protocol: decision 2's,
unchanged ... acceptance and kill thresholds as decision 2, clause 2 read per parameter set (a point meeting the held-out condition at
both feeds). Kill of the hypothesis, in addition to decision 2's: if no point of the region meets the held-out condition at both feeds, the
size law within its physical range does not carry the gap. If the only points meeting it lie within 0.05 of the upper edge (2.25 to 2.30),
the result is reported as at the edge of the physical range, not as an acceptance." The readings:

* Kill 4, ``size_law_not_carrying``: it fires exactly when clause 2 is evaluated and not met (no point meets the held-out condition at
  both feeds); it is null when clause 2 is not evaluated (``pending``). It states the points that meet at every feed.
* The edge reading, ``edge``: ``upper`` is the high end of ``size_exponent`` in the space (2.30), ``margin`` is 0.05 and ``threshold`` is
  their difference (2.25). ``points`` are the points meeting at every feed, in the order of clause 2's list, each with its
  ``size_exponent``; ``at_edge`` is true when that list is not empty and every point in it has ``size_exponent`` at or above the
  threshold (``>=``, no tolerance beyond the float value), false when one is below, and null when the list is empty or clause 2 is not
  evaluated.
* ``result`` of the size-law document: ``pending`` as above; else ``killed`` when any of the four kills fired; else ``at_edge`` when both
  clauses hold and ``edge.at_edge`` is true; else ``accepted`` when both clauses hold; else ``neither``. The seven-parameter document has
  neither ``size_law_not_carrying`` nor ``edge``, and its result is as it was.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from ..io.formats import write_json
from . import history_match as hm

SCHEMA = "chancadem.dem.history-match/v1"
DOCUMENT_REL = "dem/history-match.json"
DOCUMENT_REL_SIZE_LAW = "dem/history-match-size-law.json"
EDGE_PARAMETER = "size_exponent"
EDGE_MARGIN = 0.05                                 # decision 3: points within this of the upper end of the exponent's range are at the edge
CALIBRATION_WAVES = (1, 2, 3, 4)
HELD_OUT_WAVE = 4                                  # the held-out feeds are run at the points of wave 4's region
HELD_OUT_FEEDS = ("31.5/26.5", "16/13.2")
BOX_THROUGHPUT = (0.8, 1.25)                       # clause 1: the throughput ratio the region must reach [dimensionless]
BOX_POWER = (0.7, 1.3)                             # clause 1: the net power ratio the region must reach [dimensionless]
HELD_THROUGHPUT_MAX = 1.5                          # clause 2: the largest throughput ratio at a held-out feed [dimensionless]
HELD_ENERGY_MIN = 0.5                              # clause 2: the smallest energy ratio at a held-out feed [dimensionless]
KILL_THROUGHPUT = 2.0                              # kill 2: the throughput ratio above which a held-out run counts against the region
MEETING_ENTRIES = ("complete", "drained")          # an entry that may meet the held-out condition (never ``choked``)
RANGE_TOLERANCE = 1.0e-9                           # relative slack of the range test, as ``validate_wave`` takes it


class NoWaveFiles(RuntimeError):
    """The runs folder holds no wave file the document is made of: nothing is built or written."""


# --- the rules ----------------------------------------------------------------------------------------------------------------------

def thresholds() -> dict:
    """The rules' thresholds as the document states them."""
    return {"implausibility_cutoff": hm.THRESHOLD,
            "calibration_box": {"throughput": list(BOX_THROUGHPUT), "net_power": list(BOX_POWER)},
            "held_out": {"throughput_max": HELD_THROUGHPUT_MAX, "energy_min": HELD_ENERGY_MIN},
            "kill_throughput": KILL_THROUGHPUT}


def ratios_of_outputs(outputs: dict | None) -> dict | None:
    """The ratios of a calibration run to the measurement: the exponentials of its logarithmic outputs, None when it has none."""
    if outputs is None:
        return None
    t, p = math.exp(outputs["throughput"]), math.exp(outputs["net_power"])
    return {"throughput": t, "net_power": p, "energy": p / t}


def meets(entry: str | None, ratios: dict | None) -> bool | None:
    """Whether a held-out run meets the condition: None without ratios; False when it choked or any limit fails."""
    if ratios is None:
        return None
    return bool(entry in MEETING_ENTRIES and ratios["throughput"] <= HELD_THROUGHPUT_MAX and ratios["energy"] >= HELD_ENERGY_MIN)


def decide(clause_1: bool | None, clause_2: bool | None, fired: Sequence[bool | None], pending_reason: str | None, edge: bool | None = None) -> str:
    """The result of the verdict from its parts: ``pending`` when files are missing, else ``killed`` when a kill fired, else ``accepted``
    when both clauses hold, else ``neither``. ``edge`` (the size-law study's ``at_edge``; None for the seven-parameter study) turns an
    acceptance into ``at_edge`` when it is true."""
    if pending_reason is not None:
        return "pending"
    if any(f is True for f in fired):
        return "killed"
    if clause_1 is True and clause_2 is True:
        return "at_edge" if edge is True else "accepted"
    return "neither"


def in_box(throughput: np.ndarray, power: np.ndarray) -> np.ndarray:
    """The mask of the emulated ratios inside the box of clause 1, both limits included."""
    return ((throughput >= BOX_THROUGHPUT[0]) & (throughput <= BOX_THROUGHPUT[1]) & (power >= BOX_POWER[0]) & (power <= BOX_POWER[1]))


# --- reading the files --------------------------------------------------------------------------------------------------------------

def _read(runs_dir: Path, wave: int, feed: str, space: hm.Space) -> tuple[str, dict | None]:
    """The wave file's name and its validated content; None when it is absent, unreadable or not analysed."""
    path = hm.wave_path(runs_dir, wave, feed)
    doc = hm.read_wave(path)
    if doc is None or doc.get("status") != "analysed":
        return path.name, None
    hm.validate_wave(doc, space)
    return path.name, doc


def _values(space: hm.Space, values: dict) -> dict:
    return {n: float(values[n]) for n in space.names}


def _calibration_run(space: hm.Space, r: dict) -> dict:
    return {"id": r["id"], "values": _values(space, r["values"]), "status": r["status"], "entry": r.get("emulator_entry"),
            "passed_share": r.get("passed_share"), "ratios": ratios_of_outputs(r.get("outputs"))}


def _calibration_wave(space: hm.Space, name: str, doc: dict) -> dict:
    region = doc.get("region") or {}
    return {"wave": int(doc["wave"]), "file": name, "feed_class": doc["feed_class"], "failed_run_rule": doc.get("failed_run_rule"),
            "runs": [_calibration_run(space, r) for r in doc["runs"]],
            "regions_by_rule": doc.get("regions_by_rule"),
            "choke_screen": region.get("choke_screen"), "predicted_ratio": region.get("predicted_ratio"),
            "closest_run": region.get("closest_run")}


def _held_out_wave(space: hm.Space, name: str, doc: dict) -> dict:
    runs = []
    for r in doc["runs"]:
        ratios = r.get("ratios")
        runs.append({"id": "p" + r["id"].rsplit("-p", 1)[1], "values": _values(space, r["values"]), "status": r["status"],
                     "entry": r.get("emulator_entry"), "passed_share": r.get("passed_share"), "ratios": ratios,
                     "meets": meets(r.get("emulator_entry"), ratios)})
    return {"wave": int(doc["wave"]), "file": name, "feed_class": doc["feed_class"], "runs": runs}


def _measurement(doc: dict) -> dict:
    m = doc["measured"]
    return {k: m[k] for k in ("feed_class", "throughput_kg_h", "throughput_noise_kg_h", "net_power_kw", "net_power_noise_kw", "net_power_source")}


# --- the clauses --------------------------------------------------------------------------------------------------------------------

def _clause_1(waves: Sequence[dict], space: hm.Space, calibration: list[dict]) -> tuple[dict, dict, dict]:
    """Clause 1, kill 1 and kill 3 from wave 4's region rebuilt under the primary rule. ``waves`` are the four calibration wave files."""
    region = hm.analyse(list(waves), space, CALIBRATION_WAVES[-1])
    last = waves[-1]["region"]
    survivors = region.non_implausible
    box_n = 0
    if survivors:
        t, p = (np.exp(region.survivor_means[j]) for j in hm.OUTPUTS)
        box_n = int(in_box(t, p).sum())
    runs = [r for w in calibration for r in w["runs"] if r["ratios"] is not None and r["entry"] in MEETING_ENTRIES]
    runs_in_box = [r["id"] for r in runs if in_box(np.array([r["ratios"]["throughput"]]), np.array([r["ratios"]["net_power"]]))[0]]
    seen = [r for d in waves for r in d["runs"]
            if r.get("observed_implausibility") is not None and r.get("emulator_entry") in MEETING_ENTRIES]
    closest = min(seen, key=lambda r: r["observed_implausibility"]) if seen else None
    clause = {"met": box_n > 0, "wave": CALIBRATION_WAVES[-1], "candidates": region.candidates, "survivors": survivors, "in_box": box_n,
              "in_box_share_of_region": (box_n / survivors) if survivors else None,
              "agrees_with_wave_file": survivors == last.get("non_implausible"), "runs_in_box": runs_in_box,
              "closest_run": None if closest is None else {"id": closest["id"], "observed_implausibility": closest["observed_implausibility"]}}
    empty = {"fired": not survivors, "wave": CALIBRATION_WAVES[-1], "candidates": region.candidates, "survivors": survivors}
    if not survivors:
        return clause, empty, {"fired": None, "wave": CALIBRATION_WAVES[-1], "parameters": None}
    stated = last["parameters"]
    params = {}
    for p in space.parameters:
        lo, hi = stated[p.name]["min"], stated[p.name]["max"]
        outside = bool(lo < p.low * (1 - RANGE_TOLERANCE) - 1e-12 or hi > p.high * (1 + RANGE_TOLERANCE) + 1e-12)
        params[p.name] = {"low": p.low, "high": p.high, "min": lo, "max": hi, "outside": outside,
                          "share_at_lower_edge": stated[p.name]["share_at_lower_edge"], "share_at_upper_edge": stated[p.name]["share_at_upper_edge"]}
    return clause, empty, {"fired": any(v["outside"] for v in params.values()), "wave": CALIBRATION_WAVES[-1], "parameters": params}


def _kill_held_out(held_out: dict[str, dict], complete: bool) -> dict:
    feeds = {}
    for feed in HELD_OUT_FEEDS:
        if feed not in held_out:
            continue
        with_ratios = [r for r in held_out[feed]["runs"] if r["ratios"] is not None]
        above = [r for r in with_ratios if r["entry"] != "choked" and r["ratios"]["throughput"] > KILL_THROUGHPUT]
        feeds[feed] = {"runs_with_ratios": len(with_ratios), "above_limit": len(above),
                       "min_throughput_ratio": min((r["ratios"]["throughput"] for r in with_ratios), default=None),
                       "fired": bool(with_ratios) and len(above) == len(with_ratios)}
    return {"fired": any(f["fired"] for f in feeds.values()) if complete else None, "limit": KILL_THROUGHPUT, "feeds": feeds}


def _clause_2(held_out: dict[str, dict], complete: bool) -> dict:
    out = {"met": None, "reading": "per_parameter_set", "feeds": list(HELD_OUT_FEEDS), "points_meeting": None, "points_meeting_at_every_feed": None}
    if not complete:
        return out
    meeting = {feed: [r["id"] for r in held_out[feed]["runs"] if r["meets"]] for feed in HELD_OUT_FEEDS}
    every = sorted(set.intersection(*(set(v) for v in meeting.values())), key=lambda s: int(s[1:]))
    return {**out, "met": bool(every), "points_meeting": meeting, "points_meeting_at_every_feed": every}


def _kill_size_law(clause_2: dict) -> dict:
    """Kill 4: fired exactly when clause 2 is evaluated and not met; null when it is not evaluated."""
    every = clause_2["points_meeting_at_every_feed"]
    return {"fired": None if clause_2["met"] is None else not clause_2["met"], "points_meeting_at_every_feed": every}


def _edge(space: hm.Space, clause_2: dict, held_out: dict[str, dict]) -> dict:
    """The edge reading of the size-law study from clause 2's points and their ``size_exponent``."""
    upper = next(p.high for p in space.parameters if p.name == EDGE_PARAMETER)
    threshold = upper - EDGE_MARGIN
    every = clause_2["points_meeting_at_every_feed"]
    out = {"parameter": EDGE_PARAMETER, "upper": upper, "margin": EDGE_MARGIN, "threshold": threshold, "points": None, "at_edge": None}
    if every is None:
        return out
    first = {r["id"]: r for r in held_out[HELD_OUT_FEEDS[0]]["runs"]}
    points = [{"id": i, "size_exponent": first[i]["values"][EDGE_PARAMETER]} for i in every]
    return {**out, "points": points, "at_edge": all(p["size_exponent"] >= threshold for p in points) if points else None}


# --- the document -------------------------------------------------------------------------------------------------------------------

def build(runs_dir: str | Path, space: hm.Space, version: str) -> dict:
    """The document of the wave files in ``runs_dir`` (read only), for the product ``version``. ``NoWaveFiles`` when the folder holds none
    of the six files; a file that is present and invalid is a ``ValueError`` that names the field."""
    runs_dir = Path(runs_dir)
    cal_files = {k: _read(runs_dir, k, hm.CALIBRATION_FEED, space) for k in CALIBRATION_WAVES}
    held_files = {f: _read(runs_dir, HELD_OUT_WAVE, f, space) for f in HELD_OUT_FEEDS}
    present = [(n, d) for n, d in (*cal_files.values(), *held_files.values()) if d is not None]
    if not present:
        raise NoWaveFiles(f"no analysed wave file in {runs_dir.name!r}: nothing to build the document from")
    missing = [n for n, d in (*cal_files.values(), *held_files.values()) if d is None]
    cal_docs = [(n, d) for n, d in cal_files.values() if d is not None]
    held_docs = {f: (n, d) for f, (n, d) in held_files.items() if d is not None}
    calibration = [_calibration_wave(space, n, d) for n, d in cal_docs]
    held_out = {f: _held_out_wave(space, n, d) for f, (n, d) in held_docs.items()}
    held_list = [held_out[f] for f in HELD_OUT_FEEDS if f in held_out]
    if len(held_list) == 2:
        by_point = [{r["id"]: r["values"] for r in w["runs"]} for w in held_list]
        if by_point[0] != by_point[1]:
            raise ValueError("the two held-out waves do not run the same points: clause 2 is read per parameter set")
    all_cal = len(cal_docs) == len(CALIBRATION_WAVES)
    all_held = len(held_out) == len(HELD_OUT_FEEDS)
    pending = None if not missing else "wave files missing or not analysed: " + ", ".join(missing)
    if all_cal:
        c1, k1, k3 = _clause_1([d for _, d in cal_docs], space, calibration)
    else:
        c1 = {"met": None, "wave": CALIBRATION_WAVES[-1], "candidates": None, "survivors": None, "in_box": None, "in_box_share_of_region": None,
              "agrees_with_wave_file": None, "runs_in_box": None, "closest_run": None}
        k1 = {"fired": None, "wave": CALIBRATION_WAVES[-1], "candidates": None, "survivors": None}
        k3 = {"fired": None, "wave": CALIBRATION_WAVES[-1], "parameters": None}
    c2 = _clause_2(held_out, all_held)
    k2 = _kill_held_out(held_out, all_held)
    kills = {"region_empty": k1, "held_out_throughput": k2, "parameter_outside_range": k3}
    fired = [k1["fired"], k2["fired"], k3["fired"]]
    verdict_extra: dict = {}
    if hm.space_kind(space) == "size-law":          # decision 3: kill 4 and the edge reading, the result with its fifth value
        kills["size_law_not_carrying"] = _kill_size_law(c2)
        verdict_extra["edge"] = _edge(space, c2, held_out)
        result = decide(c1["met"], c2["met"], [*fired, kills["size_law_not_carrying"]["fired"]], pending, verdict_extra["edge"]["at_edge"])
    else:
        result = decide(c1["met"], c2["met"], fired, pending)
    versions = sorted({d["crushdem"] for _, d in present if d.get("crushdem")})
    measured = [_measurement(d) for _, d in present if d["feed_class"] == hm.CALIBRATION_FEED][:1] + [_measurement(held_docs[f][1]) for f in HELD_OUT_FEEDS if f in held_docs]
    doc = {"schema": SCHEMA, "engine_version": version, "crushdem": ", ".join(versions) if versions else None,
            "primary_rule": hm.FAILED_RUN_RULE, "failed_run_rules": list(hm.FAILED_RUN_RULES), "thresholds": thresholds(),
            "files": {"calibration": [n for n, _ in cal_docs], "held_out": [n for f in HELD_OUT_FEEDS if f in held_docs for n, _ in [held_docs[f]]],
                      "missing": missing},
            "parameters": [{"name": p.name, "low": p.low, "high": p.high, "log": p.log, "released": p.released} for p in space.parameters],
            "measured": measured, "calibration_waves": calibration, "held_out_waves": held_list,
            "verdict": {"result": result, "pending_reason": pending, "clause_1": c1, "clause_2": c2, "kills": kills, **verdict_extra}}
    check_no_local_path(doc)
    return doc


def document_rel(doc_or_space: dict | hm.Space) -> str:
    """The document's path under the root: the size-law study's when the document (or the space) has the eight parameters."""
    names = ([p["name"] for p in doc_or_space["parameters"]] if isinstance(doc_or_space, dict) else list(doc_or_space.names))
    return DOCUMENT_REL_SIZE_LAW if EDGE_PARAMETER in names else DOCUMENT_REL


def write(doc: dict, root: str | Path, rel: str | None = None) -> Path:
    """Write the document under ``root`` (compact JSON, as the product's documents are; a number that is not finite is refused) and return
    its path: ``rel`` when given, else ``dem/history-match.json`` for the seven parameters and ``dem/history-match-size-law.json`` for the
    eight, from the document's own parameters."""
    json.dumps(doc, allow_nan=False)
    path = Path(root) / (rel if rel is not None else document_rel(doc))
    write_json(path, doc)
    return path


_PATH_LIKE = re.compile(r"[A-Za-z]:[\\/]|\\")


def check_no_local_path(doc: Any) -> None:
    """Refuse a document that names a local path (the runs folder is never written into it; files are named by file name)."""
    def walk(node: Any) -> None:
        if isinstance(node, str) and _PATH_LIKE.search(node):
            raise ValueError(f"the document would name a local path: {node!r}")
        if isinstance(node, dict):
            for k, v in node.items():
                walk(k)
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(doc)
