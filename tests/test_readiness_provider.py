"""The local workflow is configured for ChancaDEM and its readiness provider judges the product (unit B1, template 0.15.000).

`scripts/local/workflow.json` came from the template with the example's namespace, inputs and producer plan; these tests hold
it to the product's real bake (`data-pipeline/run.py all`), its released models as authored inputs of that bake, the catalog's
declared exceptions and the declared provider `scripts/local/readiness_provider.py`, which `scripts/check_readiness.py` calls.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "scripts/local/workflow.json"
PROVIDER = ROOT / "scripts/local/readiness_provider.py"
EXAMPLE = ("caos-product-" + "template", "template-" + "finalize", "template-" + "validate", "E" + "X0", "CTRL_" + "degenerate",
           "params-" + "record")  # spelled in pieces, so this file holds no example residue itself


def settings() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def provider():
    spec = importlib.util.spec_from_file_location("chancadem_readiness_provider", PROVIDER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def catalog_rows() -> dict[str, str]:
    """id -> documents column of the catalog's contract table."""
    rows, header = {}, None
    for line in (ROOT / "docs/contracts/catalog.md").read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[:2] == ["id", "version"] and "documents" in cells:
            header = cells
        elif header and len(cells) == len(header) and not set(cells[0]) <= {"-", ":"}:
            rows[cells[0]] = cells[header.index("documents")]
    return rows


def test_the_workflow_names_the_product_and_its_real_bake():
    config = settings()
    raw = CONFIG.read_text(encoding="utf-8")
    assert not [token for token in EXAMPLE if token in raw], "the template example's names remain in workflow.json"
    assert config["environment_namespace"] == "chancadem" and config["external_environments_required"] is True
    # the release generation trains the models first, so the bake records the trained slots and every stamped document of a
    # release carries its VERSION (0.13.000: carried metrics of the previous version were refused as mixed/stale)
    # the particle simulation is baked last: its stage refreshes the index and the readiness the first two wrote, and with the raw
    # run records of the data root it rebuilds its document without running the simulation again (0.15.000)
    assert config["generation"] == [{"script": "data-pipeline/run.py", "args": ["models", "--output", "{derived}"]},
                                    {"script": "data-pipeline/run.py", "args": ["all", "--output", "{derived}"]},
                                    {"script": "data-pipeline/run.py", "args": ["dem", "--output", "{derived}"]},
                                    # the history-matching document from the committed wave files, after the particle document
                                    # (DM-050, 0.19.000): it reads no simulation and refreshes the index and the readiness
                                    {"script": "data-pipeline/run.py", "args": ["history-match", "--document", "--runs",
                                                                                "data/examples/history-match", "--output", "{derived}"]},
                                    # the size-law document from its own committed wave files (0.20.000), after the seven-parameter one
                                    {"script": "data-pipeline/run.py", "args": ["history-match", "--document", "--space", "size-law",
                                                                                "--runs", "data/examples/history-match-size-law",
                                                                                "--output", "{derived}"]},
                                    # the replicates over seeds of its fourth wave, from the replicate files beside those wave files (0.21.000)
                                    {"script": "data-pipeline/run.py", "args": ["seed-replicates", "--document", "--space", "size-law",
                                                                                "--runs", "data/examples/history-match-size-law",
                                                                                "--output", "{derived}"]},
                                    # the laboratory jaw in the chamber its paper draws, from its committed record (0.22.000)
                                    {"script": "data-pipeline/run.py", "args": ["drawn-chamber", "--output", "{derived}"]}]
    assert {"crushdem", "numba"} <= set(config["generation_modules"])
    assert [row["script"] for row in config["validators"]] == ["scripts/check_artifacts.py", "scripts/check_documents.py"]
    assert config["promote"] == ["data/derived"], "the released models live in data/derived/models; models/ holds none"
    assert config["readiness_provider"] == "scripts/local/readiness_provider.py" and config["product_admission"] is True
    assert config["api"]["active"] is False


def test_the_bake_inputs_are_the_source_tables_and_the_models_are_trained_in_the_stage():
    config = settings()
    inputs = config["stage_inputs"]
    waves = {f"data/examples/{study}/{name}.json" for study in ("history-match", "history-match-size-law") for name in
             ("wave-01", "wave-02", "wave-03", "wave-04", "wave-04-31.5-26.5", "wave-04-16-13.2")}   # DM-050; the size-law study 0.20.000
    replicates = {f"data/examples/history-match-size-law/{name}.json" for name in
                  ("replicates-wave-04", "replicates-wave-04-31.5-26.5", "replicates-wave-04-16-13.2",
                   "confirmation-wave-04-31.5-26.5", "confirmation-wave-04-16-13.2", "calibration-check-wave-04",
                   "step-check-wave-04-31.5-26.5", "step-check-wave-04-16-13.2", "last-passages")}   # DM-064, DM-071, DM-072, 0.21.000; DM-079, 0.22.000
    drawn = {"data/examples/drawn-chamber/runs.json", "data/examples/drawn-chamber/least-energy.json"}   # DM-080, 0.22.000
    jaw = {"data/examples/jaw-tests.csv", "data/examples/jaw-tests-tabpfn.json"}   # the open jaw tests and the stored predictions
    assert set(inputs) == {"data/examples/params.csv", "data/examples/hp500-surveys.csv"} | jaw | waves | replicates | drawn
    carried = [i for i in inputs if i.startswith("data/derived/models/") or i == "data/derived/model-metrics.json"]
    assert not carried, f"the release generation trains the models and writes their metrics; carrying {carried} mixes versions"
    assert [row["args"][0] for row in config["generation"]] == ["models", "all", "dem", "history-match", "history-match", "seed-replicates", "drawn-chamber"]
    assert all((ROOT / name).is_file() for name in inputs)


def test_the_readiness_exceptions_are_the_catalogs():
    config = settings()
    ready = json.loads((ROOT / "data/derived/readiness.json").read_text(encoding="utf-8"))
    not_available = {row["id"]: row["state"] for row in ready["contracts"] if row["state"] != "available"}
    # dem-run left the exceptions in 0.17.000: fed by level (crushdem 0.8.0) the nine particle runs complete; a bake that leaves a
    # run incomplete makes it partial again, and this test then fails until the exception is declared with its reason
    assert config["readiness_exceptions"] == not_available == {"api": "missing"}
    assert config["readiness_excludes"] == ["readiness"] and "readiness" in catalog_rows()


def test_every_shipped_document_of_the_catalog_is_required():
    required = set(settings()["required"])
    assert {"data/derived/manifests/index.json", "data/derived/readiness.json"} <= required
    assert all((ROOT / name).is_file() for name in required)


def test_check_readiness_runs_the_declared_provider_on_the_repository():
    done = subprocess.run([sys.executable, str(ROOT / "scripts/check_readiness.py")], capture_output=True, text=True,
                          cwd=ROOT, check=False)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "readiness: current (declared product provider)" in done.stdout


@pytest.fixture()
def tree(tmp_path: Path) -> Path:
    """A stage built as scripts/local/workflow.py generate() builds one (VERSION, the docs/contracts tree, the authored
    stage inputs, product.json and app/openapi.json when present), holding a copy of the committed bake in place of the
    generation's output, judged by the checkout's provider as a stage would be."""
    root = tmp_path / "stage"
    shutil.copytree(ROOT / "data/derived", root / "data/derived")
    shutil.copy2(ROOT / "VERSION", root / "VERSION")
    shutil.copytree(ROOT / "docs/contracts", root / "docs/contracts")
    for name in settings()["stage_inputs"]:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, root / name)
    for name in ("product.json", "app/openapi.json"):
        if (ROOT / name).is_file():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, root / name)
    return root


def test_adversarial_the_provider_judges_the_stage_own_version(tree):
    """The provider judges the stage's VERSION, not the checkout's: a stage stamped with another version is refused."""
    (tree / "VERSION").write_text("0.0.001\n", encoding="utf-8")
    with pytest.raises(ValueError, match="product_version"):
        provider().validate(tree)


def test_the_provider_accepts_an_exact_copy_of_the_bake(tree):
    provider().validate(tree)


def test_adversarial_the_provider_refuses_a_relabelled_state(tree):
    path = tree / "data/derived/readiness.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    next(row for row in doc["contracts"] if row["id"] == "trace")["state"] = "partial"
    path.write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError, match="contracts/trace"):
        provider().validate(tree)


def test_adversarial_the_provider_refuses_a_reserialised_document(tree):
    path = tree / "data/derived/readiness.json"
    path.write_text(json.dumps(json.loads(path.read_text(encoding="utf-8")), indent=2), encoding="utf-8")
    with pytest.raises(ValueError, match="serialisation"):
        provider().validate(tree)


def test_adversarial_the_provider_refuses_a_case_dropped_from_the_index(tree):
    """Fresh readiness cannot hide a missing case: the index is judged against the cases the source tables bake."""
    path = tree / "data/derived/manifests/index.json"
    index = json.loads(path.read_text(encoding="utf-8"))
    dropped = index["cases"].pop()["case_id"]
    path.write_text(json.dumps(index), encoding="utf-8")
    with pytest.raises(ValueError, match=f"case index: .*{dropped}"):
        provider().validate(tree)


def test_adversarial_the_provider_refuses_an_absent_readiness_document(tree):
    (tree / "data/derived/readiness.json").unlink()
    with pytest.raises(ValueError, match="readiness.json is absent"):
        provider().validate(tree)


def test_adversarial_the_provider_runs_without_numpy():
    """CI runs the readiness check without the pipeline's numerical dependencies."""
    code = ("import sys, runpy; sys.modules['numpy'] = None; sys.argv = [sys.argv[1]]; "
            "runpy.run_path(sys.argv[0], run_name='__main__')")
    done = subprocess.run([sys.executable, "-c", code, str(PROVIDER)], capture_output=True, text=True, cwd=ROOT, check=False)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "readiness: current" in done.stdout


# --- the readiness of the row dem-history-match with two documents (DM-056) ----------------------------------------------------------

def _history_match_state(tmp_path: Path, **docs) -> dict:
    """The readiness entry of the row for a derived root holding the named documents (file stem to its ``engine_version``)."""
    from pipeline.core import readiness

    derived = tmp_path / "derived"
    (derived / "dem").mkdir(parents=True, exist_ok=True)
    for name, version in docs.items():
        (derived / "dem" / (name.replace("_", "-") + ".json")).write_text(json.dumps({"engine_version": version}), encoding="utf-8")
    doc = readiness.compute(repo_root=ROOT, derived_root=derived, models_dir=derived / "models")
    return next(e for e in doc["contracts"] if e["id"] == "dem-history-match")


def test_adversarial_the_history_match_row_is_missing_without_the_seven_parameter_document_and_stale_when_either_was_baked_by_another_version(tmp_path):
    """DM-056: missing when the seven-parameter document is absent (the size-law document alone does not make it available), available
    when every present document is current, stale when any present one has another ``engine_version``."""
    current = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    # the version of an earlier release, read from VERSION so no version literal sits in code (check_version_coherence.py)
    major, minor, patch = (int(part) for part in current.split("."))
    older = f"{major}.{minor - 1:02d}.{patch:03d}" if minor else f"{major - 1}.99.{patch:03d}"
    assert _history_match_state(tmp_path / "a")["state"] == "missing"
    assert _history_match_state(tmp_path / "b", history_match_size_law=current)["state"] == "missing"
    assert _history_match_state(tmp_path / "c", history_match=current)["state"] == "available"
    assert _history_match_state(tmp_path / "d", history_match=current, history_match_size_law=current)["state"] == "available"
    old = _history_match_state(tmp_path / "e", history_match=current, history_match_size_law=older)
    assert old["state"] == "stale" and older in old["reason"]["en"]
    assert _history_match_state(tmp_path / "f", history_match=older, history_match_size_law=current)["state"] == "stale"
    assert _history_match_state(tmp_path / "g", history_match=older)["state"] == "stale"
