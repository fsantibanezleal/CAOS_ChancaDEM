"""Offline pipeline orchestrator and CLI.

The canonical bake is an explicit release operation. Tests and CI smoke runs must pass ``--output`` so they cannot mutate
committed scientific evidence.

    python data-pipeline/run.py                      # all: the 27 cases, the HP500 documents, the index, readiness
    python data-pipeline/run.py S01                  # one case
    python data-pipeline/run.py S01 --output build/smoke
    python data-pipeline/run.py readiness            # recompute data/derived/readiness.json from the catalog (no bake)
    python data-pipeline/run.py hp500                # the HP500 documents (backbone, CrusherCal LOO, CrusherBayes, the comparison, the three predictors)
    python data-pipeline/run.py comparison           # only the paired comparison, from the committed LOO and CrusherBayes documents
    python data-pipeline/run.py subspace             # only the three gap A predictors against B-lin, from the committed backbone, LOO and CrusherBayes documents (about two minutes)
    python data-pipeline/run.py jaw-tests            # only the study of the 23 open jaw tests, its index entry and readiness (about four minutes of one core)
    python data-pipeline/run.py models               # train then evaluate the two model slots (heavy lane, needs torch)
    python data-pipeline/run.py fixtures             # regenerate the provider tree docs/contracts/fixtures/data
    python data-pipeline/run.py dem --runs <folder>  # the particle simulation of the laboratory jaw (hours; needs crushdem): the dem-run document
    python data-pipeline/run.py dem --runs <folder> --only single_particle_spring/31.5-26.5  # run and store one run only, no document

``all`` never trains and never simulates: the models are read as they stand in ``<derived>/models`` and the particle-simulation
document as the ``dem`` command left it.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import __version__, registry
from .cases import Case, text
from .cases import hp500_cases
from .core import expect as expectations
from .core import readiness, unit_gate
from .core.manifest import build_index, flag_codes, index_entry
from .core.trace import metrics_of, r6
from .hp500 import backbone as backbone_doc
from .hp500 import comparison as comparison_doc
from .hp500 import crusherbayes as crusherbayes_doc
from .hp500 import loo as loo_doc
from .hp500 import subspace as subspace_doc
from .hp500 import surveys as survey_contract
from .io.contract import PARAMS_CSV
from .io.formats import read_csv_rows, write_json
from .jawtests import external as jaw_external_doc
from .jawtests import tests as jaw_table
from .model.bundles import released_slots
from .model.crusher import CrusherResult, Operating
from .stages import export, infer, preprocess

# data-pipeline/pipeline/pipeline.py -> parents[2] = repo root (works under `pip install -e .` too)
REPO_ROOT = Path(__file__).resolve().parents[2]
DERIVED = REPO_ROOT / "data" / "derived"
MANIFESTS = DERIVED / "manifests"
MODELS = DERIVED / "models"
RELEASED = REPO_ROOT / "data" / "derived"   # the committed bake: the source of the provider tree
FIXTURES = REPO_ROOT / "docs" / "contracts" / "fixtures" / "data"

REPO = REPO_ROOT  # the repository the readiness document describes (catalog, VERSION, the source tables)
SEED = 42
MODEL_FILES = ("models/surrogate.json", "models/surrogate.onnx", "models/surrogate.int8.onnx", "models/psd-ae.json",
               "models/psd-ae.onnx")
CRUSHERBAYES_FILE = "hp500/crusherbayes.json"
COMPARISON_FILE = "hp500/comparison.json"
SUBSPACE_FILE = "hp500/subspace.json"
HP500_FILES = ("hp500/backbone.json", "hp500/loo.json", CRUSHERBAYES_FILE, COMPARISON_FILE, SUBSPACE_FILE)
METRICS_FILE = "model-metrics.json"
JAW_FILE = "jaw-tests/study.json"   # the study of the open jaw tests (catalog row jaw-tests-study)
DEM_FILE = "dem/jaw-lab.json"   # the particle-simulation document (catalog row dem-run); its replay files sit beside it as *.frames.bin
HISTORY_MATCH_FILE = "dem/history-match.json"   # the history-matching document (catalog row dem-history-match; DM-049)
HISTORY_MATCH_SIZE_LAW_FILE = "dem/history-match-size-law.json"   # the size-law study's document of the same row (DM-056)
SEED_REPLICATES_FILE = "dem/seed-replicates.json"   # the replicates over seeds (catalog row dem-seed-replicates; DM-066)
DRAWN_CHAMBER_FILE = "dem/drawn-chamber.json"   # the jaw in the chamber its paper draws (catalog row dem-drawn-chamber; DM-081)
DEM_SEED = 1                    # the seed of every particle run (pipeline.dem.points.SEED): the dem command takes it unless --seed says otherwise


@dataclass(frozen=True)
class PipelinePaths:
    root: Path
    manifests: Path
    models: Path
    params_csv: Path
    surveys_csv: Path
    jaw_csv: Path = jaw_table.TESTS_CSV
    jaw_external: Path = jaw_external_doc.EXTERNAL_JSON

    @classmethod
    def from_output(cls, output: str | Path | None = None, *, params_csv: str | Path | None = None,
                    surveys_csv: str | Path | None = None) -> "PipelinePaths":
        params = Path(params_csv) if params_csv else PARAMS_CSV
        surveys = Path(surveys_csv) if surveys_csv else survey_contract.SURVEYS_CSV
        if output is None:
            return cls(root=DERIVED, manifests=MANIFESTS, models=MODELS, params_csv=params, surveys_csv=surveys)
        root = Path(output).resolve()
        return cls(root=root, manifests=root / "manifests", models=root / "models", params_csv=params, surveys_csv=surveys)


@dataclass
class Inputs:
    """What the two source tables give: the cases to bake and the accepted surveys."""

    cases: list[Case] = field(default_factory=list)
    surveys: list[survey_contract.Survey] = field(default_factory=list)


def load_inputs(paths: PipelinePaths) -> Inputs:
    """Apply the two ingestion contracts. A missing params table bakes the registry's circuit cases; a rejected params row
    drops its case; a missing survey table or no accepted survey bakes no real case."""
    out = Inputs()
    circuit = registry.circuit_cases()
    if paths.params_csv.is_file():
        accepted = {r.case_id: r for r in preprocess.run(paths.params_csv).accepted}
        for c in circuit:
            rec = accepted.get(c.id)
            if rec is None:
                continue
            out.cases.append(dataclasses.replace(c, op=rec.operating()))
    else:
        out.cases = circuit
    if paths.surveys_csv.is_file():
        out.surveys = survey_contract.read_surveys(paths.surveys_csv).accepted
    out.cases = out.cases + hp500_cases.build(out.surveys)
    return out


def _engine_ms(op: Operating, repeats: int = 5) -> float:
    """The cost the lane gate judges: one engine run, after a warm-up, as the median of several. Timing the whole case
    (validation, evaluation, the cold start of the first case in a bake) made the verdict depend on bake order: the
    first case baked was once labelled precompute while it runs in microseconds (found 2026-10-04)."""
    infer.run(op)
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        infer.run(op)
        times.append((time.perf_counter() - t0) * 1000.0)
    return sorted(times)[repeats // 2]


def _metrics(case: Case, result: CrusherResult) -> dict[str, float]:
    metrics = metrics_of(result)
    if case.measured is not None:
        m = case.measured
        metrics["throughput_err_pct"] = r6(100.0 * (result.throughput_tph - m["feed_tph"]) / m["feed_tph"])
        metrics["power_err_pct"] = r6(100.0 * (result.power_kw - m["power_kw"]) / m["power_kw"])
    return metrics


def _models(paths: PipelinePaths) -> dict[str, str]:
    """Per model slot: ``real`` when its released bundle is valid, ``baseline`` otherwise."""
    return {slot: "real" if ok else "baseline" for slot, ok in released_slots(paths.models).items()}


def _bake(case: Case, inputs: Inputs, paths: PipelinePaths, seed: int, models: dict[str, str]) -> dict:
    result = infer.run(case.op)
    metrics = _metrics(case, result)
    ranges = expectations.check(case.id, case.expect, metrics)   # a result outside its declared range fails the bake
    observed = [dataclasses.asdict(s) for s in inputs.surveys] if case.measured is not None else None
    unit_gate.enforce(case.id, {k: v for k, v in metrics.items() if k in unit_gate.PHYSICAL_DOMAIN},
                      unit_gate.ranges_for(case.op.machine, observed))   # CONTRACT 3: the units
    flags = flag_codes(result)   # the engine's own flags and envelope codes, as the web's live engine states them
    return export.run(case=case, result=result, seed=seed, run_ms=_engine_ms(case.op), flags=flags, metrics=metrics,
                      models=models, expect=ranges, derived_dir=str(paths.root), manifests_dir=str(paths.manifests))


def precompute(case_id: str, seed: int = SEED, *, output_root: str | Path | None = None,
               params_csv: str | Path | None = None, surveys_csv: str | Path | None = None) -> dict:
    """Bake one case and return its manifest."""
    paths = PipelinePaths.from_output(output_root, params_csv=params_csv, surveys_csv=surveys_csv)
    inputs = load_inputs(paths)
    case = next((c for c in inputs.cases if c.id == case_id), None)
    if case is None:
        raise KeyError(f"unknown case: {case_id!r}. baked from the source tables: {sorted(c.id for c in inputs.cases)}")
    return _bake(case, inputs, paths, seed, _models(paths))


def write_comparison(paths: PipelinePaths) -> str | None:
    """Write ``<root>/hp500/comparison.json`` from the LOO document and, when it is there, the CrusherBayes document under
    ``<root>``; None (nothing written, a stale comparison removed) when the LOO document is absent."""
    from .io.formats import read_json

    loo_path, cb_path = paths.root / "hp500" / "loo.json", paths.root / CRUSHERBAYES_FILE
    out = paths.root / COMPARISON_FILE
    if not loo_path.is_file():
        out.unlink(missing_ok=True)
        return None
    cb = read_json(cb_path) if cb_path.is_file() else None
    write_json(out, comparison_doc.build(read_json(loo_path), cb, __version__))
    return COMPARISON_FILE


def write_subspace(paths: PipelinePaths) -> str | None:
    """Write ``<root>/hp500/subspace.json`` (the stiff-subspace engine, the multi-fidelity engine and the nested stack against
    B-lin) from the backbone and LOO documents under ``<root>`` and, when it is there, the CrusherBayes document; None (nothing
    written, a stale document removed) when the backbone or the LOO document is absent."""
    from .io.formats import read_json

    bb_path, loo_path, cb_path = (paths.root / "hp500" / "backbone.json", paths.root / "hp500" / "loo.json",
                                  paths.root / CRUSHERBAYES_FILE)
    out = paths.root / SUBSPACE_FILE
    if not (bb_path.is_file() and loo_path.is_file()):
        out.unlink(missing_ok=True)
        return None
    cb = read_json(cb_path) if cb_path.is_file() else None
    write_json(out, subspace_doc.build(read_json(bb_path), read_json(loo_path), cb, __version__))
    return SUBSPACE_FILE


def bake_hp500(paths: PipelinePaths, surveys: list[survey_contract.Survey], seed: int = SEED, sample: bool = True) -> list[str]:
    """Write the HP500 documents under ``<root>/hp500`` from the accepted surveys (the backbone, CrusherCal, CrusherBayes,
    whose sampler is the slow step of the bake, the paired comparison of their held-out predictions and the three gap A
    predictors against B-lin); none when there is no survey. ``sample=False`` leaves CrusherBayes out (the provider tree copies the released document instead and writes
    the comparison again)."""
    if not surveys:
        return []
    bb = backbone_doc.build(surveys, __version__)
    loo = loo_doc.build(bb, __version__, seed=seed)
    write_json(paths.root / "hp500" / "backbone.json", bb)
    write_json(paths.root / "hp500" / "loo.json", loo)
    if not sample:
        (paths.root / CRUSHERBAYES_FILE).unlink(missing_ok=True)
        write_comparison(paths)
        write_subspace(paths)
        return [f for f in HP500_FILES if f != CRUSHERBAYES_FILE]
    write_json(paths.root / "hp500" / CRUSHERBAYES_FILE.split("/")[1], crusherbayes_doc.build(bb, loo, __version__, seed=seed))
    write_comparison(paths)
    write_subspace(paths)
    return list(HP500_FILES)


def write_jaw_tests(paths: PipelinePaths, *, search: bool = True) -> str | None:
    """Write ``<root>/jaw-tests/study.json`` (the hold-out study of the 23 open jaw tests); None (nothing written, a stale
    document removed) when the table is absent or does not hold the 23 published tests. Stored predictions that are absent
    or of other tests leave their method out, and the document says why. The searches of the fitted methods take minutes:
    with ``search`` false (the full bake) every fold is fitted with the choices the released document stores when they were
    made by this code on these tests, and searched again when they were not."""
    out = paths.root / JAW_FILE
    report = jaw_table.read_tests(paths.jaw_csv) if paths.jaw_csv.is_file() else None
    if report is None or not jaw_table.is_published(report):
        out.unlink(missing_ok=True)
        return None
    from .jawtests import study as jaw_study

    stored = jaw_external_doc.read_external(paths.jaw_external)
    released = RELEASED / JAW_FILE
    reuse = None if search or not released.is_file() else jaw_study.stored_choices(json.loads(released.read_text(encoding="utf-8")), report.accepted)
    write_json(out, jaw_study.build(report.accepted, stored.data, __version__, reuse=reuse, missing_reason=stored.reason,
                                    log=lambda line: None if reuse else print(f"  jaw tests: {line}", flush=True)))
    return JAW_FILE


def index_files(root: Path) -> list[str]:
    """The further files of ``root`` the index lists: the model contracts and graphs, the HP500 documents, the model metrics and the
    particle-simulation document with the replay files it names (``simulation.replay.file``, in the order of its points; never a glob of
    the folder, so a stale file is never shipped) and the history-matching documents (DM-049, DM-056: the seven-parameter study's, then the
    size-law study's), the replicates over seeds (DM-066) and the runs in the drawn chamber (DM-081), each when present."""
    files = [rel for rel in (*MODEL_FILES, *HP500_FILES, JAW_FILE, METRICS_FILE, DEM_FILE) if (root / rel).is_file()]
    if DEM_FILE in files:
        try:
            doc = json.loads((root / DEM_FILE).read_text(encoding="utf-8"))
            named = [(p.get("simulation") or {}).get("replay") for p in doc.get("points", [])]
        except (OSError, ValueError, AttributeError):
            named = []
        files += [r["file"] for r in named if isinstance(r, dict) and isinstance(r.get("file"), str) and (root / r["file"]).is_file()]
    files += [rel for rel in (HISTORY_MATCH_FILE, HISTORY_MATCH_SIZE_LAW_FILE, SEED_REPLICATES_FILE, DRAWN_CHAMBER_FILE) if (root / rel).is_file()]
    return files


def write_readiness(paths: PipelinePaths) -> dict:
    """Compute the readiness document for the repository and the outputs under ``paths``, and write it."""
    doc = readiness.compute(repo_root=REPO, derived_root=paths.root, models_dir=paths.models,
                            params_csv=paths.params_csv, surveys_csv=paths.surveys_csv,
                            jaw_csv=paths.jaw_csv, jaw_external=paths.jaw_external)
    readiness.write(paths.root, doc)
    return doc


def refresh_files(paths: PipelinePaths) -> None:
    """Rewrite the index's ``files`` after a command that added or changed one (hp500, models); no-op without an index."""
    index_path = paths.manifests / "index.json"
    if not index_path.is_file():
        return
    from .io.formats import read_json

    index = read_json(index_path)
    index["files"] = index_files(paths.root)
    write_json(index_path, index)


def run_all(seed: int = SEED, *, output_root: str | Path | None = None, params_csv: str | Path | None = None,
            surveys_csv: str | Path | None = None) -> list[dict]:
    """The release bake: every case of the source tables, the HP500 documents, the index and the readiness. Never trains."""
    paths = PipelinePaths.from_output(output_root, params_csv=params_csv, surveys_csv=surveys_csv)
    inputs = load_inputs(paths)
    models = _models(paths)
    entries = []
    for c in inputs.cases:
        _bake(c, inputs, paths, seed, models)
        entries.append(index_entry(c))
    bake_hp500(paths, inputs.surveys, seed)
    write_jaw_tests(paths, search=False)
    write_json(paths.manifests / "index.json", build_index(entries, registry.default_case(), index_files(paths.root)))
    write_readiness(paths)
    return entries


def train_models(paths: PipelinePaths) -> None:
    """The precompute lane: train both model slots on the canonical engine, evaluate them held-out, refresh the index and
    the readiness. Needs torch, onnx and onnxruntime (requirements-precompute.txt)."""
    from .stages import evaluate, train

    train.run(paths.models, version=__version__)
    evaluate.run(paths.models, paths.root / METRICS_FILE, version=__version__)
    refresh_files(paths)
    write_readiness(paths)


def write_fixtures(out: str | Path | None = None) -> Path:
    """Regenerate the provider tree (docs/contracts/fixtures/data) from this code: FX01 at the operating point of S01, FX02
    at HP500 survey 1, their manifests and traces, the index, the HP500 documents (CrusherBayes copied, not re-sampled), the released model contracts and
    graphs and the model metrics when present, and a readiness document that says ``provider`` for every row but the
    dormant API. The two source tables are two-row samples."""
    data = Path(out).resolve() if out else FIXTURES
    derived, examples = data / "derived", data / "examples"
    for sub in (derived / "manifests", derived / "hp500", derived / "jaw-tests", derived / "dem", derived / "FX01", derived / "FX02", examples):
        shutil.rmtree(sub, ignore_errors=True)
    for stale in (derived / "readiness.json", derived / METRICS_FILE):
        stale.unlink(missing_ok=True)
    for rel in (*MODEL_FILES, METRICS_FILE):
        src = RELEASED / rel
        if src.is_file():
            (derived / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, derived / rel)
    paths = PipelinePaths(root=derived, manifests=derived / "manifests", models=derived / "models",
                          params_csv=PARAMS_CSV, surveys_csv=survey_contract.SURVEYS_CSV)
    surveys = survey_contract.read_surveys(paths.surveys_csv).accepted if paths.surveys_csv.is_file() else []
    inputs = Inputs(surveys=surveys)
    s01 = registry.get_case(registry.default_case())
    fx01 = dataclasses.replace(
        s01, id="FX01",
        title=text("Fixture: secondary cone at the choke optimum", "Fixture: cono secundario en el óptimo de alimentación atorada"),
        context={"problem": text("The provider case of the walking skeleton, at the operating point of case S01. It is scaffolding, labelled as a provider on every surface.",
                                 "El caso proveedor del esqueleto, en el punto de operación del caso S01. Es andamiaje, rotulado como proveedor en cada superficie."),
                 "variables": s01.context["variables"],
                 "reading": text("The real case S01 replaces it when the pipeline bakes. Read it only to check that a view works.",
                                 "El caso real S01 lo reemplaza cuando el pipeline genera. Léalo solo para comprobar que una vista funciona.")})
    cases = [fx01]
    if surveys:
        first = hp500_cases.build(surveys)[0]
        cases.append(dataclasses.replace(
            first, id="FX02", title=text("Fixture: HP500 survey 1", "Fixture: muestreo HP500 1"),
            context={"problem": text("The provider real case of the walking skeleton, at HP500 survey 1. It is scaffolding, labelled as a provider on every surface.",
                                     "El caso real proveedor del esqueleto, en el muestreo HP500 1. Es andamiaje, rotulado como proveedor en cada superficie."),
                     "variables": first.context["variables"],
                     "reading": text("The real case HP500-01 replaces it when the pipeline bakes. Read it only to check that a view works.",
                                     "El caso real HP500-01 lo reemplaza cuando el pipeline genera. Léalo solo para comprobar que una vista funciona.")}))
    models = _models(paths)
    entries = []
    for c in cases:
        _bake(c, inputs, paths, SEED, models)
        entries.append(index_entry(c))
    bake_hp500(paths, surveys, sample=False)
    released_cb = RELEASED / CRUSHERBAYES_FILE
    if surveys and released_cb.is_file():       # the sampler is not re-run for the provider tree: it copies the released document
        shutil.copyfile(released_cb, derived / CRUSHERBAYES_FILE)
        write_comparison(paths)
        write_subspace(paths)
    if (RELEASED / DEM_FILE).is_file():         # the released particle-simulation document and its replay files are copied, never simulated
        shutil.copytree(RELEASED / "dem", derived / "dem")
    if (RELEASED / JAW_FILE).is_file():         # the released jaw study is copied, not searched again
        (derived / JAW_FILE).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(RELEASED / JAW_FILE, derived / JAW_FILE)
    write_json(paths.manifests / "index.json", build_index(entries, "FX01", index_files(derived)))
    write_json(derived / "readiness.json", readiness.provider_document(repo_root=REPO))
    examples.mkdir(parents=True, exist_ok=True)
    s01_row = ",".join(str(v) for v in ("FX01", "cone-sec", 32, 30, 360, 90, 1.2, 55, 14))
    j01_row = ",".join(str(v) for v in ("FX03", "jaw", 125, 40, 300, 400, 0.9, 42, 16))
    (examples / "params.csv").write_text("case_id,machine,css_mm,throw_mm,speed_rpm,feed_x63_mm,feed_m,ore_axb,ore_wi\n"
                                         f"{s01_row}\n{j01_row}\n", encoding="utf-8", newline="\n")
    if paths.jaw_csv.is_file():
        lines = paths.jaw_csv.read_text(encoding="utf-8").splitlines()[:3]
        (examples / "jaw-tests.csv").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    if paths.jaw_external.is_file():
        shutil.copyfile(paths.jaw_external, examples / "jaw-tests-tabpfn.json")
    rows = read_csv_rows(paths.surveys_csv)[:2] if paths.surveys_csv.is_file() else []
    (examples / "hp500-surveys.csv").write_text(
        "survey,f80_mm,css_mm,feed_tph,power_kw\n" + "".join(f"{r['survey']},{r['f80_mm']},{r['css_mm']},{r['feed_tph']},{r['power_kw']}\n"
                                                           for r in rows), encoding="utf-8", newline="\n")
    return data


def main() -> None:
    ap = argparse.ArgumentParser(prog="pipeline.pipeline")
    ap.add_argument("command", nargs="?", default="all",
                    help="a case id, or all, readiness, hp500, comparison, subspace, jaw-tests, models, dem, fixtures (default all)")
    ap.add_argument("--seed", type=int, default=None, help=f"the seed (default {SEED}; {DEM_SEED} for dem)")
    ap.add_argument("--runs", type=Path, help="dem: the folder of the raw particle-run records (default <CAOS_DATA_ROOT>/chancadem/dem-runs)")
    ap.add_argument("--jobs", type=int, default=3, help="dem: the runs that go in parallel, one process each (default 3)")
    ap.add_argument("--threads", type=int, default=1,
                    help="dem: the threads each run may use (default 1). Only the 16/13.2 mm runs, whose pool reaches the package's "
                         "threaded kernels, use more than one; the result does not depend on it, the cores taken (jobs times threads) do")
    ap.add_argument("--only", action="append", metavar="SETTINGS/POINT",
                    help="dem: run and store only this run, named <package settings>/<point id> (for example single_particle_spring/31.5-26.5); "
                         "repeatable; no document is written")
    ap.add_argument("--output", type=Path,
                    help="sandbox output root (for fixtures: the fixtures data folder); omit only for an intentional canonical run")
    ap.add_argument("--params", type=Path, help="the params table (default data/examples/params.csv)")
    ap.add_argument("--surveys", type=Path, help="the survey table (default data/examples/hp500-surveys.csv)")
    args = ap.parse_args()
    paths = PipelinePaths.from_output(args.output, params_csv=args.params, surveys_csv=args.surveys)
    if args.seed is None:
        args.seed = DEM_SEED if args.command == "dem" else SEED
    if args.command == "readiness":
        doc = write_readiness(paths)
        print(f"readiness -> {paths.root / 'readiness.json'} " + ", ".join(f"{e['id']}={e['state']}" for e in doc["contracts"]))
    elif args.command == "all":
        t0 = time.perf_counter()
        entries = run_all(args.seed, output_root=args.output, params_csv=args.params, surveys_csv=args.surveys)
        print(f"precomputed {len(entries)} cases in {time.perf_counter() - t0:.1f} s -> {paths.root}")
        for e in entries:
            print(f"  {e['case_id']:10s} [{e['category']['en']}]")
        print(f"index -> {paths.manifests / 'index.json'}")
    elif args.command == "hp500":
        surveys = survey_contract.read_surveys(paths.surveys_csv).accepted if paths.surveys_csv.is_file() else []
        written = bake_hp500(paths, surveys, args.seed)
        refresh_files(paths)
        write_readiness(paths)
        print(f"hp500: {', '.join(written) or 'no accepted survey, nothing written'} -> {paths.root}")
    elif args.command == "comparison":
        written = write_comparison(paths)
        refresh_files(paths)
        write_readiness(paths)
        print(f"comparison: {written or 'no hp500/loo.json, nothing written'} -> {paths.root}")
    elif args.command == "subspace":
        t0 = time.perf_counter()
        written = write_subspace(paths)
        refresh_files(paths)
        write_readiness(paths)
        print(f"subspace: {written or 'no hp500/backbone.json or hp500/loo.json, nothing written'} -> {paths.root} "
              f"in {time.perf_counter() - t0:.1f} s")
    elif args.command == "jaw-tests":
        t0 = time.perf_counter()
        written = write_jaw_tests(paths)
        refresh_files(paths)
        write_readiness(paths)
        print(f"jaw-tests: {written or 'no table with the 23 published tests, nothing written'} -> {paths.root} "
              f"in {time.perf_counter() - t0:.1f} s")
    elif args.command == "models":
        train_models(paths)
        print(f"models -> {paths.models}; metrics -> {paths.root / METRICS_FILE}")
    elif args.command == "dem":
        from .stages import dem as dem_stage

        try:
            doc = dem_stage.run(paths, seed=args.seed, runs_dir=dem_stage.runs_folder(args.runs), jobs=args.jobs, only=args.only,
                                threads=args.threads)
        except dem_stage.PackageMissing as exc:
            raise SystemExit(f"dem: {exc}") from exc
        except ValueError as exc:                                  # a run named outside the nine
            raise SystemExit(f"dem: {exc}") from exc
        if doc is not None:                                        # --only writes no document, so there is nothing to index
            refresh_files(paths)
            write_readiness(paths)
    elif args.command == "fixtures":
        print(f"fixtures -> {write_fixtures(args.output)}")
    else:
        m = precompute(args.command, args.seed, output_root=args.output, params_csv=args.params, surveys_csv=args.surveys)
        print(f"precomputed {args.command}: lane={m['lane']} bytes={m['artifact']['bytes']} metrics={m['metrics']} "
              f"-> {paths.root / m['artifact']['path']}")


if __name__ == "__main__":
    main()
