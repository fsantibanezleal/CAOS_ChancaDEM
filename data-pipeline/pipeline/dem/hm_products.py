"""The product size of the runs of a history matching beside the measured curve of their feed (#196).

The history matching reads two outputs of a run, the throughput and the net power, and its rules rest on them alone. The paper measured a
third quantity at each feed, the product size distribution (Barrios et al. 2020, Fig. 7a), and the package compares every run with it
(``verdict.product`` of the record). This module takes that comparison out of the stored runs of a study and writes it beside the wave
files as ``products.json``, so that what the rules do not read is stated and not left out. It runs nothing and decides nothing.

    python data-pipeline/run.py history-match --products --space <space> --runs <the folder of the raw records and the wave files>

One row per run of every wave file of the folder: its key and entry (the wave's own) and, at each sieve of the measured curve that the
simulation resolves, the percentage passing measured and simulated. A run without a product (it passed nothing, or its record is
incomplete) has ``passing: null`` and keeps its row. A sieve the record interpolates between two measured ones is not a measurement and is
left out. A run whose record is missing from the folder is refused: the file states every run of the study or it is not written."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from . import history_match as hm
from . import hm_document as hd
from . import points as P
from . import runs as R

SCHEMA = "chancadem.dem.history-match-products/v1"
NAME = "products.json"
ENTERED = ("complete", "drained")      # the runs whose product is that of a whole batch; a choked run passed a part of it


def passing_rows(record: Mapping[str, Any]) -> list[dict] | None:
    """The passing of a run at the measured sieves the simulation resolves, or ``None`` when the record compares no product."""
    attempts = record.get("attempts") or []
    if not attempts:
        return None
    product = ((attempts[record.get("final_attempt", 0)].get("verdict") or {}).get("product")) or {}
    rows = [{"size_mm": r["size_mm"], "measured_pct": r["paper_passing_pct"], "simulated_pct": r["simulated_passing_pct"]}
            for r in product.get("rows") or [] if r["simulated_passing_pct"] is not None and str(r["paper_value"]).startswith("digitised")]
    return rows or None


def worst_gap(rows: list[dict]) -> tuple[float, float]:
    """The largest distance between the simulated and the measured curve over the sieves [percentage points], and its sieve [mm]."""
    r = max(rows, key=lambda r: abs(r["simulated_pct"] - r["measured_pct"]))
    return abs(r["simulated_pct"] - r["measured_pct"]), r["size_mm"]


def build(runs_dir: str | Path, space: hm.Space) -> dict:
    """The product of every run of the analysed wave files of the folder. ``ValueError`` when a wave is not analysed, when the folder has no
    wave, or when a run's record is missing."""
    runs_dir = Path(runs_dir)
    waves = []
    asked = [(w, hm.CALIBRATION_FEED) for w in hd.CALIBRATION_WAVES] + [(hd.HELD_OUT_WAVE, f) for f in hd.HELD_OUT_FEEDS]
    for wave, feed in asked:
        path = hm.wave_path(runs_dir, wave, feed)
        doc = hm.read_wave(path)
        if doc is None:
            continue
        hm._check_space(doc, space, path)
        if doc.get("status") != "analysed":
            raise ValueError(f"{path.name} is {doc.get('status')}, not analysed: the products are read when the study has its runs")
        point, rows = hm.point_for(feed), []
        for r in doc["runs"]:
            raw = R.load_raw(runs_dir, point, r["key"], P.STUDIED_CASE)
            if raw is None:
                raise ValueError(f"{path.name}: the record of {r['id']} is not in the folder, so its product cannot be stated")
            rows.append({"id": r["id"], "key": r["key"], "emulator_entry": r["emulator_entry"], "passing": passing_rows(raw.record)})
        waves.append({"wave": wave, "feed_class": feed, "file": path.name, "crushdem": doc["crushdem"], "runs": rows})
    if not waves:
        raise ValueError("there is no wave file in the runs folder")
    return {"schema": SCHEMA, "source": "Barrios et al. 2020, Fig. 7a, p. 7: the measured product of each feed, digitised", "waves": waves}


def write(doc: dict, runs_dir: str | Path) -> Path:
    hd.check_no_local_path(doc)
    path = Path(runs_dir) / NAME
    path.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    return path


def command(runs_dir: str | Path, space: hm.Space) -> int:
    try:
        doc = build(runs_dir, space)
    except (ValueError, hm.SpaceMismatch) as exc:
        raise SystemExit(f"history-match: {exc}") from exc
    path = write(doc, runs_dir)
    n = [r for w in doc["waves"] for r in w["runs"]]
    print(f"history-match: the product of {sum(1 for r in n if r['passing'])} of {len(n)} runs in {len(doc['waves'])} waves -> {path}")
    return 0
