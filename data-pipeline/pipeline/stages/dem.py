"""The bake stage of the discrete element runs: ``run.py dem`` (catalog row dem-run, DM-001 to DM-010).

The nine runs through the published package ``crushdem`` (``pipeline.dem.runs``: the three named settings of the package, the product's
case ``single_particle_spring``, the second case ``open_side_from_product_spring`` and the third case ``fed_at_measured_rate_spring``, at three
operating points, each keeping the account of its energy (DM-077); raw records kept outside the repository so a later bake of the same inputs does not run the simulation again), the replay files of the product's case, the document
(``pipeline.dem.document``), the laboratory units gate (``core.unit_gate.enforce_lab``), then the files: ``<root>/dem/jaw-lab.json``
through ``write_json`` and one ``<root>/dem/jaw-lab-<point id>.frames.bin`` per replay. Nothing is written after a refusal. The
simulation never runs in CI or in the browser (ADR-0074, DM-018); a bake takes hours and is an explicit release operation.

``only`` names runs (``<package settings>/<point id>``): the stage then runs and stores those records and writes no document, so a long
bake can be run a few runs at a time under a core budget and the document built from the stored records afterwards.

The folder of the raw records is the option ``--runs``, or ``<CAOS_DATA_ROOT>/chancadem/dem-runs``; with neither, no record is kept.
"""
from __future__ import annotations

import dataclasses
import os
from collections.abc import Callable, Sequence
from pathlib import Path

from .. import __version__
from ..core import unit_gate
from ..dem import document, replay, runs
from ..dem.points import CASES, DEFAULT_SETTINGS, POINTS, PRODUCT_CASE, REPLAY_BUDGET_BYTES, RUN_IDS, SEED, RunSettings, run_id
from ..dem.runs import PackageMissing
from ..io.formats import write_json

DOCUMENT = "dem/jaw-lab.json"          # the document, relative to the derived root
DATA_ROOT_ENV = "CAOS_DATA_ROOT"       # the data root of the device (the raw records live under it)
RUNS_UNDER_DATA_ROOT = Path("chancadem") / "dem-runs"

__all__ = ["DOCUMENT", "PackageMissing", "RUN_IDS", "run", "runs_folder"]


def runs_folder(option: str | Path | None, environ: dict | None = None) -> Path | None:
    """The folder of the raw run records: the option, else ``<CAOS_DATA_ROOT>/chancadem/dem-runs``, else None (no record is kept)."""
    if option:
        return Path(option)
    root = (environ if environ is not None else os.environ).get(DATA_ROOT_ENV, "").strip()
    return Path(root) / RUNS_UNDER_DATA_ROOT if root else None


def run(paths, seed: int = SEED, runs_dir: str | Path | None = None, jobs: int = 3, settings: RunSettings | None = None,
        log: Callable[[str], None] = print, only: Sequence[str] | None = None, threads: int = 1) -> dict | None:
    """Run (or load) the nine runs, build and gate the document, and write it with its replay files under ``paths.root``; with ``only``,
    run and store the named runs and write nothing else (the return value is None)."""
    runs.require_package()
    settings = dataclasses.replace(settings or DEFAULT_SETTINGS, seed=seed)
    if only:
        for rid in only:
            runs.split_run_id(rid)                                                  # a name outside the nine is refused before any run
        outcome = runs.run_points(POINTS, settings, runs_dir, jobs, log, CASES, only=list(only), threads=threads)
        log(f"dem: stored the records of {', '.join(outcome.runs)}; no document written")
        return None
    outcome = runs.run_points(POINTS, settings, runs_dir, jobs, log, threads=threads)
    blocks: dict[str, dict] = {}
    files: dict[str, bytes] = {}
    for p in POINTS:
        frames = outcome.runs[run_id(PRODUCT_CASE, p)].frames                       # frames are recorded for the product's case only
        if frames is not None and len(frames["arrays"]["offsets"]) > 1:       # an attempt that recorded no frame gives replay: null
            data, block = replay.encode(frames, p, REPLAY_BUDGET_BYTES)
            blocks[p.id], files[block["file"]] = block, data
    doc = document.build(outcome.runs, __version__, blocks, settings)
    unit_gate.enforce_lab(doc)                                                  # CONTRACT 3: the laboratory units, before anything is written
    out = paths.root / "dem"
    out.mkdir(parents=True, exist_ok=True)
    for stale in out.glob("jaw-lab-*.frames.bin"):
        stale.unlink()
    write_json(paths.root / DOCUMENT, doc)
    for rel, data in files.items():
        (paths.root / rel).write_bytes(data)
    log(f"dem: {doc['state']} ({len(doc['incomplete'])} of {len(RUN_IDS)} runs incomplete: {', '.join(doc['incomplete']) or 'none'}) "
        f"-> {paths.root / DOCUMENT}; replay files {', '.join(Path(r).name for r in files) or 'none'}")
    return doc
