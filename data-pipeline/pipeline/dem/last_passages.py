"""The stopped runs of a study over seeds, read to the last stroke that passed rock (CAOS_ChancaDEM#212, DM-079).

A run that locks its last rocks in the chamber waits 40 strokes before the package calls it stalled, and the throughput and the net power
of the whole run count those strokes. This module takes the figures up to the last passage out of the raw records, which stay in the data
root, and writes them beside the files of the study as ``last-passages.json``, so that the document of the replicates is built from the
committed files alone. It runs nothing and decides nothing.

    python data-pipeline/run.py seed-replicates --last-passages --runs <folder> [--records <folder> ...]

One row per run that entered as ``drained`` in a replicate, confirmation, calibration check or step check file of the folder. The wave's own
runs keep their records in the folder of their study: ``--records`` names it. A run whose record is in none of the folders is refused: the
file states every such run of the study or it is not written."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterator, Mapping, Sequence

from . import history_match as hm
from . import hm_document as hd
from . import points as P
from . import runs as R

SCHEMA = "chancadem.dem.last-passages/v1"
NAME = "last-passages.json"
PATTERNS = ("replicates-*.json", "confirmation-*.json", "calibration-check-*.json", "step-check-*.json")
FIGURES = ("stroke", "strokes", "held", "throughput_kgph", "net_power_kw")


def drained_runs(folder: Path) -> Iterator[tuple[str, Mapping[str, Any], Mapping[str, Any]]]:
    """Every run of the folder's files that entered as drained, once per key: the file's name, its document and the run."""
    seen: set[str] = set()
    for path in (p for pattern in PATTERNS for p in sorted(folder.glob(pattern))):
        doc = hm.read_wave(path)
        for r in doc["runs"]:
            if r["emulator_entry"] == "drained" and r["key"] not in seen:
                seen.add(r["key"])
                yield path.name, doc, r


def figures(record: Mapping[str, Any]) -> dict:
    """The figures of a run up to its last passage: that stroke, the strokes of the run, the spheres left in the chamber at its end, the mass
    passed over the time [kg/h] and the mean net power of the strokes [kW]."""
    series = record["attempts"][record["final_attempt"]]["series"]
    k = hm.last_passage(series, record["mass_requested_kg"])
    return {"stroke": k + 1, "strokes": len(series), "held": series[-1]["n_hold"], "throughput_kgph": 3600.0 * series[k]["passed_kg"] / series[k]["t_s"],
            "net_power_kw": sum(s["swing_plate_w"] for s in series[:k + 1]) / (k + 1) / 1e3}


def build(runs_dir: str | Path, records: Sequence[str | Path] = ()) -> dict:
    """The file of the folder. ``ValueError`` when the raw record of a run is in none of the folders."""
    folder, rows = Path(runs_dir), []
    for name, doc, r in drained_runs(folder):
        point = hm.point_for(doc["feed_class"])
        raw = next((x for f in (folder, *map(Path, records)) if (x := R.load_raw(f, point, r["key"], P.STUDIED_CASE)) is not None), None)
        if raw is None:
            raise ValueError(f"{name}: the record of {r['id']} with seed {r['seed']} is in none of the folders, so its last passage cannot be stated")
        rows.append({"id": r["id"], "seed": r["seed"], "feed_class": doc["feed_class"], "file": name, "key": r["key"], **figures(raw.record)})
    return {"schema": SCHEMA, "progress_share": hm.PROGRESS_SHARE, "runs": rows}


def write(doc: dict, runs_dir: str | Path) -> Path:
    hd.check_no_local_path(doc)
    path = Path(runs_dir) / NAME
    path.write_text(json.dumps(doc, indent=1, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    return path


def read(runs_dir: str | Path) -> dict[str, dict] | None:
    """The rows of the folder's file by run key; None when the folder has no such file. ``ValueError`` when the file is of another form or was
    read with another rule of what a passage is."""
    path = Path(runs_dir) / NAME
    if not path.is_file():
        return None
    doc = json.loads(path.read_text(encoding="utf-8"))
    if doc.get("schema") != SCHEMA or doc.get("progress_share") != hm.PROGRESS_SHARE:
        raise ValueError(f"{NAME} is not the file this version reads: write it again with --last-passages")
    return {r["key"]: {k: r[k] for k in FIGURES} for r in doc["runs"]}


def command(runs_dir: str | Path, records: Sequence[str | Path], space: hm.Space) -> int:
    try:
        hm.check_folder(Path(runs_dir), space)
        doc = build(runs_dir, records)
    except (ValueError, hm.SpaceMismatch) as exc:
        raise SystemExit(f"seed-replicates: {exc}") from exc
    path = write(doc, runs_dir)
    print(f"seed-replicates: {len(doc['runs'])} stopped runs read to their last passage -> {path}")
    return 0
