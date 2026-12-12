"""Test sandbox (T8 of the 2026-10-04 base requirements).

Tests must never write the committed scientific artifacts. Until 2026-10-04 the template's own manifest test
called the pipeline without an output root and rewrote a committed manifest with its seed (7) and its metrics, so
the manifest recorded a test run rather than the release bake. Two defences:

1. every test runs with the pipeline's canonical roots (DERIVED, MANIFESTS, MODELS) pointed at a temporary
   directory, so a call that forgets ``output_root`` writes into the sandbox, never the repository;
2. the session fails if any file under data/ or models/ changed during the run. It snapshots filesystem metadata,
   then checks only files whose metadata or Git state changed against the starting bytes or index object. A test that
   rewrites an artifact byte-for-byte does not look like scientific data corruption.
"""
from __future__ import annotations

import hashlib
import pathlib
import json
import subprocess
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "data-pipeline"))

GUARDED = (ROOT / "data", ROOT / "models")


def _snapshot() -> tuple[
    dict[str, tuple[int, int, int]], dict[str, str], dict[str, str], set[str]
]:
    # Stat the trees rather than reading every multi-megabyte trace twice. For a real checkout,
    # Git supplies index object IDs for clean files and hashes for pre-existing dirty files.
    # The copied, non-git adversarial fixture is small, so hash it directly.
    stats: dict[str, tuple[int, int, int]] = {}
    for base in GUARDED:
        if not base.exists():
            continue
        for f in sorted(base.rglob("*")):
            if f.is_file():
                stat = f.stat()
                stats[f.relative_to(ROOT).as_posix()] = (stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
    status = subprocess.run(
        ["git", "status", "--porcelain=v1", "-z", "--untracked-files=all", "--", "data", "models"],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    dirty_bytes: dict[str, str] = {}
    dirty_paths: set[str] = set()
    index_oids: dict[str, str] = {}
    if status.returncode == 0:
        for entry in status.stdout.split(b"\0"):
            if len(entry) < 4:
                continue
            relative = entry[3:].decode("utf-8", errors="surrogateescape")
            dirty_paths.add(relative)
            path = ROOT / pathlib.PurePosixPath(relative)
            if path.is_file():
                dirty_bytes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
        indexed = subprocess.run(
            ["git", "ls-files", "--stage", "-z", "--", "data", "models"],
            cwd=ROOT,
            capture_output=True,
            check=False,
        )
        if indexed.returncode == 0:
            for entry in indexed.stdout.split(b"\0"):
                if b"\t" not in entry:
                    continue
                metadata, raw_path = entry.split(b"\t", 1)
                fields = metadata.split()
                if len(fields) == 3 and fields[2] == b"0":
                    index_oids[raw_path.decode("utf-8", errors="surrogateescape")] = fields[1].decode("ascii")
    else:
        dirty_bytes = {
            key: hashlib.sha256((ROOT / pathlib.PurePosixPath(key)).read_bytes()).hexdigest()
            for key in stats
        }
    return stats, dirty_bytes, index_oids, dirty_paths


def pytest_sessionstart(session: pytest.Session) -> None:
    session.config._caos_artifacts = _snapshot()  # type: ignore[attr-defined]


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    before = getattr(session.config, "_caos_artifacts", None)
    if before is None:
        return
    after = _snapshot()
    before_stats, before_bytes, index_oids, before_dirty = before
    after_stats, _, _, after_dirty = after
    candidates = {
        k for k in before_stats.keys() | after_stats.keys() | before_dirty | after_dirty
        if before_stats.get(k) != after_stats.get(k) or k in before_dirty or k in after_dirty
    }
    changed: list[str] = []
    for key in sorted(candidates):
        path = ROOT / pathlib.PurePosixPath(key)
        if key not in before_stats:
            if path.is_file():
                changed.append(key)
        elif not path.is_file():
            changed.append(key)
        elif key in before_bytes:
            if hashlib.sha256(path.read_bytes()).hexdigest() != before_bytes[key]:
                changed.append(key)
        elif key in index_oids:
            current = subprocess.run(
                ["git", "hash-object", "--no-filters", "--", key],
                cwd=ROOT,
                capture_output=True,
                check=False,
                text=True,
            )
            if current.returncode != 0 or current.stdout.strip() != index_oids[key]:
                changed.append(key)
        elif key in before_stats:
            # Non-Git fixtures hash all files at session start (stored in before_bytes).
            changed.append(key)
        else:
            changed.append(key)
    if changed:
        listing = "\n  ".join(changed[:20])
        print(f"\nERROR: the test run changed committed artifacts (tests write only to tmp_path):\n  {listing}")
        session.exitstatus = 1


def _committed_crusherbayes(backbone: dict, loo_doc: dict, version: str, **_: object) -> dict:
    """The bake's CrusherBayes step in a test: the committed document, re-stamped. The sampler runs only in the offline
    bake (ADR-0074: CI never trains); tests/test_crusher_bayes.py exercises it directly with a tiny chain."""
    doc = json.loads((ROOT / "data" / "derived" / "hp500" / "crusherbayes.json").read_text(encoding="utf-8"))
    doc["engine_version"] = version
    return doc


def _committed_subspace(backbone: dict, loo_doc: dict, cb: object, version: str) -> dict:
    """The bake's gap A step in a test (about 90 s of the engine's evaluations): the committed document, re-stamped. The
    producer is held by tests/test_hp500_gap_a_methods.py and tests/contracts/test_hp500_subspace.py, which call it directly."""
    doc = json.loads((ROOT / "data" / "derived" / "hp500" / "subspace.json").read_text(encoding="utf-8"))
    doc["engine_version"] = version
    return doc


@pytest.fixture(autouse=True, scope="session")
def _the_bake_never_samples() -> object:
    """Session scoped, so it holds for the module-scoped bakes too: a test bake copies the committed CrusherBayes and gap A documents. The
    guard tests run in CI with the standard library and pytest only (ADR-0074): there the pipeline cannot be imported, no test
    bakes, and nothing is patched."""
    try:
        from pipeline import pipeline
    except ModuleNotFoundError:
        yield
        return

    patch = pytest.MonkeyPatch()
    patch.setattr(pipeline, "crusherbayes_doc", types.SimpleNamespace(build=_committed_crusherbayes))
    patch.setattr(pipeline, "subspace_doc", types.SimpleNamespace(build=_committed_subspace))
    yield
    patch.undo()


@pytest.fixture(autouse=True)
def _sandboxed_pipeline(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> pathlib.Path:
    from pipeline import pipeline

    root = tmp_path / "sandbox-derived"
    monkeypatch.setattr(pipeline, "DERIVED", root)
    monkeypatch.setattr(pipeline, "MANIFESTS", root / "manifests")
    monkeypatch.setattr(pipeline, "MODELS", root / "models")   # graphs resolve against the models folder's parent
    return root
