"""The bake stage of the discrete element runs (requirements DM-001 to DM-011, DM-018, DM-019): the points, the three named settings of the
package, the runs with their raw records, the replay encoding, the document builder, the units gate of the laboratory machine and the
command ``dem``.

The simulation is the published package ``crushdem`` (requirements-precompute.txt); the tests that need it skip with that reason, the
others (the replay encoding, the units gate, the sources, the web bundle) run without it. Every test that runs the simulation keeps
it short: a 1 kg batch, one stroke, one overlap limit (a stroke is about half a minute of a loaded workstation). Nine such runs
(three cases at three points) are the fixture ``short``; the environment variable ``CAOS_DEM_TEST_RAW``, read only by this module, names
a folder that keeps their raw records between sessions, so a session on a slow machine fills it a few runs at a time
(``run.py dem --only``) and the tests then load them (the key of a record covers the settings, so a stale record is never read).
"""
from __future__ import annotations

import ast
import concurrent.futures as concurrent_futures
import copy
import dataclasses
import hashlib
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from pipeline import pipeline
from pipeline.core import unit_gate
from pipeline.dem import document, points, replay, runs
from pipeline.stages import dem as stage

sys.path.insert(0, str(Path(__file__).resolve().parent / "contracts"))   # the schema access of the contract tests
from contract_schemas import ROOT, errors  # noqa: E402

HAS_PACKAGE = importlib.util.find_spec("crushdem") is not None
needs_package = pytest.mark.skipif(not HAS_PACKAGE, reason="crushdem is not installed: install requirements-precompute.txt")
SHORT = points.RunSettings(mass_kg=1.0, max_strokes=1, overlaps=(0.3,))   # a 1 kg batch, one stroke, one overlap limit
RAW_FOLDER = os.environ.get("CAOS_DEM_TEST_RAW", "").strip()               # a folder that keeps the short raw records between sessions (this module only)
PRODUCT, SECOND, THIRD = points.CASES
RUNS = [points.run_id(c, p) for c in points.CASES for p in points.POINTS]   # the nine runs, in the order the stage lists them
PIPELINE = ROOT / "data-pipeline" / "pipeline"
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()


# --- the sources: DM-002, DM-007, DM-018 -----------------------------------------------------------------------------------------

def _sources() -> dict[str, str]:
    files = [*sorted((PIPELINE / "dem").glob("*.py")), PIPELINE / "stages" / "dem.py"]
    return {f.relative_to(ROOT).as_posix(): f.read_text(encoding="utf-8") for f in files}


ENGINE_PIECE = re.compile(r"\bwhile\b|def\s+(contact|breakage|stroke|step|run_cycles|integrate|neighbour)\w*|hertz|restitution(?!_ore_)|"
                          r"from\s+crushdem\.breakage\.tavares|\btavares_\w+\(", re.I)
RUNS_SRC, DOCUMENT_SRC = "data-pipeline/pipeline/dem/runs.py", "data-pipeline/pipeline/dem/document.py"


def engine_findings(src: dict[str, str]) -> list[str]:
    """What a set of stage sources holds of a particle engine of its own, and what it fails to take from the package."""
    out = [f"{name} holds a piece of the particle engine" for name, text in src.items() if ENGINE_PIECE.search(text)]
    runs_src, document_src = src[RUNS_SRC], src[DOCUMENT_SRC]
    if "from crushdem.cases import barrios2020" not in runs_src or ".run_case(" not in runs_src:
        out.append(f"{RUNS_SRC} does not run the package's case")
    if "from crushdem" not in document_src or "compare_with_measurement" not in document_src or "window_statistics" not in document_src:
        out.append(f"{DOCUMENT_SRC} does not take the window statistics and the comparison from the package")
    return out


def test_the_stage_takes_the_simulation_from_the_package():
    """DM-002: the product holds no contact, breakage or stroke loop: its modules import the case from crushdem and call it."""
    src = _sources()
    assert len(src) >= 5
    assert engine_findings(src) == []
    assert "crushdem" in (ROOT / "requirements-precompute.txt").read_text(encoding="utf-8")


def test_adversarial_a_piece_of_a_particle_engine_in_the_stage_is_found():
    """DM-002: a time loop, a contact function, a Hertz term, the package's breakage model imported to be called here, a stage that
    no longer runs the package's case and a document builder with window statistics of its own are each reported, by file."""
    src = _sources()
    assert engine_findings(src) == []
    planted = {
        "a time loop": (RUNS_SRC, lambda s: s + "\n\ndef advance(t, t_end, dt):\n    while t < t_end:\n        t += dt\n    return t\n"),
        "a contact function": ("data-pipeline/pipeline/dem/replay.py", lambda s: s + "\n\ndef contact_force(a, b):\n    return 0.0\n"),
        "a Hertz term": (DOCUMENT_SRC, lambda s: s + "\n# stiffness of the Hertz contact\nK_HERTZ = 4.0 / 3.0\n"),
        "a restitution coefficient": ("data-pipeline/pipeline/dem/points.py", lambda s: s + "\nRESTITUTION = 0.5\n"),
        "the breakage model called here": ("data-pipeline/pipeline/stages/dem.py", lambda s: s + "\nfrom crushdem.breakage.tavares import TavaresModel\n"),
    }
    for what, (name, change) in planted.items():
        bad = {**src, name: change(src[name])}
        assert engine_findings(bad) == [f"{name} holds a piece of the particle engine"], what
    no_case = {**src, RUNS_SRC: src[RUNS_SRC].replace(".run_case(", ".own_case(")}
    assert engine_findings(no_case) == [f"{RUNS_SRC} does not run the package's case"]
    own_stats = {**src, DOCUMENT_SRC: src[DOCUMENT_SRC].replace("window_statistics", "own_statistics")}
    assert engine_findings(own_stats) == [f"{DOCUMENT_SRC} does not take the window statistics and the comparison from the package"]


MODEL_NAME = re.compile(r"stiff|modulus|e_star|youngs|failure_overlap|retained|throw|overlap_ladder|nip_angle", re.I)


def _is_number(node: ast.AST) -> bool:
    """A numeric literal, or a tuple, list, negation or arithmetic of numeric literals only."""
    if isinstance(node, ast.Constant):
        return isinstance(node.value, (int, float)) and not isinstance(node.value, bool)
    if isinstance(node, ast.UnaryOp):
        return _is_number(node.operand)
    if isinstance(node, ast.BinOp):
        return _is_number(node.left) and _is_number(node.right)
    if isinstance(node, (ast.Tuple, ast.List)):
        return bool(node.elts) and all(_is_number(e) for e in node.elts)
    return False


def _package_numbers() -> list[float]:
    """The values of the two cases' models that must never be written in the product: the failure overlap (value and per size class), the
    effective moduli of the contact and the second case's throw in both of its units."""
    from crushdem.cases import barrios2020 as case
    from crushdem.core.materials import effective_modulus

    out: list[float] = []
    for name in points.CASES:
        s = case.SETTINGS[name]
        fo = case.tests_failure_overlap(s.contact)
        ore = case.contact_table(s.contact).materials[0]
        out += [fo["value"], fo["pass_B"], effective_modulus(ore, case.STEEL_MATERIAL), effective_modulus(ore, ore)]
        out += [v[k] for v in fo["per_class"].values() for k in ("max", "median")]
    second = case.SETTINGS[SECOND]
    return out + [second.throw_m, 1e3 * second.throw_m]


def restated_findings(src: dict[str, str], numbers: list[float] | None = None) -> list[str]:
    """Where a source writes a value of a case's model instead of reading it from the package: a number given to a name that says
    stiffness, modulus, failure overlap, retained fraction, throw, overlap ladder or nip angle (an assignment, a keyword, a dictionary
    key), and any number equal to a value the package returns for the two cases."""
    numbers = _package_numbers() if numbers is None else numbers
    out: list[str] = []
    for name, text in src.items():
        for node in ast.walk(ast.parse(text)):
            pairs: list[tuple[str, ast.AST, int]] = []
            if isinstance(node, ast.Assign):
                pairs = [(t.id if isinstance(t, ast.Name) else t.attr, node.value, node.lineno) for t in node.targets if isinstance(t, (ast.Name, ast.Attribute))]
            elif isinstance(node, ast.AnnAssign) and node.value is not None and isinstance(node.target, ast.Name):
                pairs = [(node.target.id, node.value, node.lineno)]
            elif isinstance(node, ast.keyword) and node.arg:
                pairs = [(node.arg, node.value, node.value.lineno)]
            elif isinstance(node, ast.Dict):
                pairs = [(k.value, v, v.lineno) for k, v in zip(node.keys, node.values) if isinstance(k, ast.Constant) and isinstance(k.value, str)]
            for label, value, line in pairs:
                if MODEL_NAME.search(label) and _is_number(value):
                    out.append(f"{name}:{line} writes {label} as a number")
            if isinstance(node, ast.Constant) and isinstance(node.value, float) and any(math.isclose(node.value, v, rel_tol=1e-6) for v in numbers):
                out.append(f"{name}:{node.lineno} writes {node.value}, a value the package returns for a case")
    return out


@needs_package
def test_adversarial_no_model_setting_is_restated_in_the_product():
    """DM-002: no stiffness, modulus, failure overlap, retained fraction, throw or ladder of either case is written in the modules of the
    stage, and a source that writes one is found by name or by value."""
    src = _sources()
    assert restated_findings(src) == []
    assert "settings=" in src[RUNS_SRC] and "package_settings(" in src[RUNS_SRC]            # the cases are passed by their package settings
    planted = {
        "a throw": ("data-pipeline/pipeline/dem/points.py", "\nTHROW_MM = 10.0\n"),
        "a second throw": ("data-pipeline/pipeline/dem/points.py", "\nSECOND_THROW = (0.0132 - 0.0075)\n\nSECOND = 0.0057\n"),
        "a retained fraction": ("data-pipeline/pipeline/dem/runs.py", "\nRETAINED_LOAD_FRACTION = 1.0\n"),
        "a failure overlap by name": ("data-pipeline/pipeline/dem/document.py", "\nFAILURE_OVERLAP = 0.2\n"),
        "a failure overlap by value": ("data-pipeline/pipeline/dem/document.py", "\nx = 0.23836901342592323\n"),
        "a modulus as a dictionary key": ("data-pipeline/pipeline/dem/document.py", "\nM = {'e_star': 1.58e9}\n"),
        "a stiffness as a keyword": ("data-pipeline/pipeline/stages/dem.py", "\nrun(contact_stiffness=2.0e9)\n"),
        "a ladder": ("data-pipeline/pipeline/dem/points.py", "\nOVERLAP_LADDER = (0.3, 0.5)\n"),
        "a nip angle": ("data-pipeline/pipeline/dem/runs.py", "\nNIP_ANGLE_DEG = 20.0\n"),
    }
    for what, (name, text) in planted.items():
        bad = {**src, name: src[name] + text}
        found = restated_findings(bad)
        assert found and all(f.startswith(name) for f in found), (what, found)
    assert restated_findings({**src, "x.py": "ladder = OVERLAP_REFERENCE\nthrow = package.throw_m\n"}) == []         # a name given a value read elsewhere is fine


def test_adversarial_the_cores_of_a_bake_are_chosen_never_taken():
    """The pool of the finest point is at the size of the package's threaded kernels, which give the serial result bit for bit
    (the package's own tests/test_determinism.py), so the key of a raw record needs no thread count; but such a run takes every
    core unless it is bounded. The bake bounds each run to ``threads`` threads, one by default, in the process of the run."""
    import inspect

    pytest.importorskip("crushdem")
    from crushdem.backends.numba_cpu import PARALLEL_MIN_SPHERES

    assert [p.capacity >= PARALLEL_MIN_SPHERES for p in points.POINTS] == [False, False, True]
    assert inspect.signature(runs.run_points).parameters["threads"].default == 1
    assert inspect.signature(stage.run).parameters["threads"].default == 1
    assert "threads" not in dataclasses.asdict(points.DEFAULT_SETTINGS), "the thread count is no part of a record's key: the result does not depend on it"
    numba = pytest.importorskip("numba")
    before = numba.get_num_threads()
    try:
        assert runs.limit_threads(1) == 1 and numba.get_num_threads() == 1
        assert runs.limit_threads(0) == 1, "never fewer than one"
        asked = runs.limit_threads(10**6)
        assert asked == numba.config.NUMBA_NUM_THREADS == numba.get_num_threads(), "never more than the machine gives"
    finally:
        numba.set_num_threads(before)
    # a process that has not imported numba yet gets the bound through the variable numba reads when it is imported
    code = ("import os, sys; sys.path.insert(0, sys.argv[1]); from pipeline.dem import runs; assert 'numba' not in sys.modules; "
            "assert runs.limit_threads(3) == 3 and os.environ['NUMBA_NUM_THREADS'] == '3'")
    done = subprocess.run([sys.executable, "-c", code, str(ROOT / "data-pipeline")], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_the_points_and_settings_are_the_definitions_and_read_no_measurement():
    """DM-007: nothing in the points, the settings or the preset texts reads a measured throughput, power or product."""
    assert [(p.id, p.feed_class, p.capacity) for p in points.POINTS] == [("63-52", "63/52", 2000), ("31.5-26.5", "31.5/26.5", 2000),
                                                                           ("16-13.2", "16/13.2", 4000)]
    assert points.CASES == ("single_particle_spring", "open_side_from_product_spring", "fed_at_measured_rate_spring") and len(points.RUN_IDS) == 9
    assert points.RUN_IDS[0] == "single_particle_spring/63-52" and points.RUN_IDS[-1] == "fed_at_measured_rate_spring/16-13.2"
    assert points.STUDIED_CASE == "single_particle" and points.STUDIED_CASE not in points.CASES      # the stored studies ran another rolling law
    s = points.DEFAULT_SETTINGS
    assert (s.seed, s.ore, s.backend, s.mass_kg, s.frequency_hz, s.closed_side_setting_m) == (1, "paper", "numba", 6.0, 6.0, 0.0075)
    assert (s.overlaps, s.stall_strokes, s.max_strokes, s.frames) == (None, 40, 400, (1, 400, 12))   # no ladder of its own: the package's, per case
    assert points.SPEED_RPM == 360.0 and points.BANDS == {"throughput": 0.10, "net_power": 0.30, "reduction_ratio": 0.15}
    assert measured_numbers_in((PIPELINE / "dem" / "points.py").read_text(encoding="utf-8")) == []


MEASURED_NUMBERS = ("798", "937", "1220", "0.337", "0.166", "0.135", "0.34 ", "kg/h")   # the paper's throughputs and powers, and their unit


def measured_numbers_in(text: str) -> list[str]:
    """The measured throughputs and powers of the jaw that a source states outside its comments (a unit label in brackets is none)."""
    code = re.sub(r"#.*", "", text).replace("[kg/h]", "")
    return [m for m in MEASURED_NUMBERS if m in code]


def test_adversarial_a_measured_number_written_in_the_points_source_is_found():
    """DM-007: a measured throughput or power written into the definitions of the points (a constant, a default, a target to stop at)
    is reported; the same number in a comment is not a value the code can read."""
    text = (PIPELINE / "dem" / "points.py").read_text(encoding="utf-8")
    assert measured_numbers_in(text) == []
    assert measured_numbers_in(text + "\nTARGET_THROUGHPUT = 798.7\n") == ["798"]
    assert measured_numbers_in(text + "\nSTOP_AT = {'63-52': 937.2, '16-13.2': 1220.4}\n") == ["937", "1220"]
    assert measured_numbers_in(text + "\nNET_POWER_KW = (0.337, 0.166, 0.135)\n") == ["0.337", "0.166", "0.135"]
    assert measured_numbers_in(text + "\nUNIT = 'kg/h'\n") == ["kg/h"]
    assert measured_numbers_in(text + "\n# the paper measured 798.7 kg/h at this point\n") == []
    for name in ("runs.py", "document.py", "replay.py"):                 # the other modules of the stage state no measured number either
        assert [m for m in measured_numbers_in((PIPELINE / "dem" / name).read_text(encoding="utf-8")) if m != "kg/h"] == [], name


@needs_package
def test_the_points_are_the_packages_feed_classes():
    from crushdem.cases import barrios2020 as case
    from crushdem.machines import BARRIOS_FEED_CLASSES

    for p in points.POINTS:
        c = BARRIOS_FEED_CLASSES[p.feed_class]
        assert (round(c.d_min * 1000, 6), round(c.d_max * 1000, 6)) == (p.lower_mm, p.upper_mm)
    assert case.OVERLAP_REFERENCE == points.OVERLAP_REFERENCE
    assert case.BANDS["throughput_relative"] == points.BANDS["throughput"] and case.BANDS["net_power_relative"] == points.BANDS["net_power"]
    assert set(points.CASES) <= set(case.SETTINGS)                  # the three cases are named settings of the package
    assert case.SETTINGS[PRODUCT].describe()["open_side_mm"] == case.OPEN_SIDE_MM


def test_the_web_bundle_holds_no_simulation():
    """DM-018: no file under frontend/src imports or names a simulation step: the document is read, never computed. The
    documentation content (frontend/src/content) explains the method in words, so the names of its laws (Hertz, Verlet) are
    allowed there and only the identifiers of an implementation are refused; everywhere else the names are refused too."""
    assert web_simulation_files(ROOT) == []
    assert ci_simulation_files(ROOT) == []   # CI only validates the committed documents (ADR-0074)


SIMULATION_IDENTIFIERS = r"run_case|run_cycles|contactForce|integrateStep|simulationStep|stepSimulation"


def web_simulation_files(repo: Path) -> list[str]:
    """The files under ``frontend/src`` of a tree that name a simulation step (see the test above for the two rules)."""
    in_code = re.compile(SIMULATION_IDENTIFIERS + r"|verlet|hertz", re.I)
    in_content = re.compile(SIMULATION_IDENTIFIERS, re.I)
    content = repo / "frontend" / "src" / "content"
    found = []
    for f in sorted((repo / "frontend" / "src").rglob("*")):
        if f.suffix not in (".ts", ".tsx", ".js", ".jsx", ".mjs"):
            continue
        rule = in_content if content in f.parents else in_code
        if rule.search(f.read_text(encoding="utf-8")):
            found.append(f.relative_to(repo).as_posix())
    return found


def ci_simulation_files(repo: Path) -> list[str]:
    """The CI workflows of a tree that run the bake command of the particle simulation or name its package."""
    if not (repo / ".github").is_dir():
        return []
    return [f.relative_to(repo).as_posix() for f in sorted((repo / ".github").rglob("*.yml"))
            if re.search(r"run\.py dem|crushdem", f.read_text(encoding="utf-8"))]


def test_adversarial_a_simulation_step_in_the_web_sources_or_in_ci_is_found(tmp_path):
    """DM-018: in a planted tree, a view that integrates a step, a module that names a contact law in code, a documentation page that
    calls the package's case and a workflow that runs the bake or installs the package are each reported; a documentation page that
    explains the laws in words is not."""
    views, content, flows = tmp_path / "frontend/src/views", tmp_path / "frontend/src/content/methodology", tmp_path / ".github/workflows"
    for d in (views, content, flows):
        d.mkdir(parents=True)
    (views / "clean.tsx").write_text("export const replay = (frames: number[]) => frames.length;\n", encoding="utf-8")
    (content / "words.tsx").write_text("export const text = 'The contact follows Hertz and the integration is velocity Verlet.';\n", encoding="utf-8")
    (flows / "ci.yml").write_text("jobs:\n  test:\n    steps:\n      - run: python scripts/check_artifacts.py\n", encoding="utf-8")
    assert web_simulation_files(tmp_path) == [] and ci_simulation_files(tmp_path) == []
    (views / "stepper.ts").write_text("export function integrateStep(dt: number) { return dt; }\n", encoding="utf-8")
    (views / "contact.tsx").write_text("// Hertz normal force\nexport const k = 4 / 3;\n", encoding="utf-8")
    (content / "calls.tsx").write_text("export const run = () => run_case('63/52');\n", encoding="utf-8")
    (views / "notes.md").write_text("verlet\n", encoding="utf-8")            # not a source of the bundle
    assert web_simulation_files(tmp_path) == ["frontend/src/content/methodology/calls.tsx", "frontend/src/views/contact.tsx",
                                              "frontend/src/views/stepper.ts"]
    (flows / "bake.yml").write_text("jobs:\n  bake:\n    steps:\n      - run: python data-pipeline/run.py dem --jobs 3\n", encoding="utf-8")
    (flows / "deps.yml").write_text("jobs:\n  deps:\n    steps:\n      - run: uv pip install crushdem[jit]\n", encoding="utf-8")
    assert ci_simulation_files(tmp_path) == [".github/workflows/bake.yml", ".github/workflows/deps.yml"]


# --- the missing package -----------------------------------------------------------------------------------------------------

def test_without_the_package_the_command_stops_and_names_the_requirements(tmp_path):
    """Without crushdem the command exits non-zero with a message naming requirements-precompute.txt, never a silent skip."""
    code = ("import sys, runpy; sys.modules['crushdem'] = None; sys.argv = ['run.py', 'dem', '--output', sys.argv[1]]; "
            "runpy.run_path('data-pipeline/run.py', run_name='__main__')")
    p = subprocess.run([sys.executable, "-c", code, str(tmp_path / "out")], capture_output=True, text=True, cwd=ROOT,
                       env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "data-pipeline")})
    assert p.returncode != 0
    assert "requirements-precompute.txt" in p.stdout + p.stderr
    assert not (tmp_path / "out" / "dem").exists()


# --- the units gate: DM-009 ----------------------------------------------------------------------------------------------------

def _mini_doc() -> dict:
    sim = {"throughput_kg_h": 600.0, "throughput_whole_run_kg_h": 580.0, "net_power_kw": 0.3, "net_power_whole_run_kw": 0.28,
           "specific_energy_kwh_t": 0.5, "p80_mm": 6.0, "p50_mm": 3.0, "largest_product_mm": 20.0, "reduction_ratio": 10.0}
    pb = {"throughput_kg_h": 547.0, "p80_mm": 5.9, "p50_mm": 3.0, "f80_mm": 60.0, "reduction_ratio": 10.4, "specific_energy_kwh_t": 1.0,
          "band": {"p80_mm": [3.3, 8.9], "p50_mm": [1.0, 5.0], "reduction_ratio": [6.0, 18.0]}}
    third = dict(copy.deepcopy(sim), feed={"level_height_mm": 226.7, "rate_kg_h": 798.0})
    return {"points": [{"id": "63-52", "simulation": sim, "second_case": copy.deepcopy(sim), "third_case": third, "population_balance": pb}]}


def test_the_units_gate_refuses_a_value_outside_the_laboratory_domain():
    doc = _mini_doc()
    assert unit_gate.blocking(unit_gate.check_lab_units(doc)) == []
    for path, value, observable in ((("simulation", "net_power_kw"), 300.0, "net_power_kw"),             # watts written as kilowatts
                                    (("second_case", "net_power_kw"), 300.0, "second_case.net_power_kw"),    # the second case is held to the same domain
                                    (("second_case", "p80_mm"), 6000.0, "second_case.p80_mm"),
                                    (("third_case", "net_power_kw"), 300.0, "third_case.net_power_kw"),      # and the third case
                                    (("third_case", "feed"), {"level_height_mm": 226.7, "rate_kg_h": 798000.0}, "third_case.feed.rate_kg_h"),   # its rate in g/h
                                    (("simulation", "throughput_kg_h"), 0.6, None),                         # inside the domain: tonnes per hour is not caught here
                                    (("simulation", "throughput_kg_h"), 600000.0, "throughput_kg_h"),     # grams per hour
                                    (("simulation", "p80_mm"), 6000.0, "p80_mm"),                          # micrometres
                                    (("population_balance", "specific_energy_kwh_t"), 3600.0, "specific_energy_kwh_t"),
                                    (("simulation", "reduction_ratio"), 5000.0, "reduction_ratio"),
                                    (("population_balance", "throughput_kg_h"), float("nan"), "throughput_kg_h")):
        bad = copy.deepcopy(doc)
        bad["points"][0][path[0]][path[1]] = value
        problems = unit_gate.blocking(unit_gate.check_lab_units(bad))
        if observable is None:
            assert problems == []
        else:
            assert problems and observable in problems[0]["observable"], (path, value)
    with pytest.raises(unit_gate.UnitGateError):
        bad = copy.deepcopy(doc)
        bad["points"][0]["simulation"]["net_power_kw"] = 300.0
        unit_gate.enforce_lab(bad)
    absent = copy.deepcopy(doc)
    absent["points"][0]["simulation"]["throughput_kg_h"] = None      # a value that is absent is not a unit error
    assert unit_gate.blocking(unit_gate.check_lab_units(absent)) == []


def test_the_laboratory_domain_comes_from_the_nameplate_not_from_a_measurement():
    d = unit_gate.LAB_DOMAIN
    assert d["throughput_kg_h"][:2] == (0.0, 3000.0) and d["net_power_kw"][:2] == (0.0, 2.2)
    assert d["size_mm"][:2] == (0.0, 90.0) and d["specific_energy_kwh_t"][:2] == (0.0, 20.0) and d["reduction_ratio"][:2] == (1.0, 90.0)
    assert all(len(v) == 4 and v[2] and v[3] for v in d.values())      # every entry states its unit and why


# --- the replay encoding: DM-010 ------------------------------------------------------------------------------------------------

CHAMBER = {"units": "m", "width_m": 0.14, "top_gap_m": 0.09, "closed_side_setting_m": 0.0075, "plate_height_m": 0.22666688710500632,
           "plate_length_m": 0.24121386301345468, "pivot_m": [0.09, 0.0, 0.22666688710500632], "fixed_plate_x_m": 0.0,
           "fixed_plate_z_m": [0.0, 0.5266668871050063], "swing_plate_closed_bottom_edge_m": [0.0075, 0.0, 0.0],
           "discharge_z_m": -0.05, "hopper_height_m": 0.3}


def _rotated_edge(angle: float) -> tuple[float, float]:
    """The swing plate's bottom edge after a rotation by ``angle`` [rad] about the pivot: x and z [m] (the package's sign)."""
    px, _, pz = CHAMBER["pivot_m"]
    ex, _, ez = CHAMBER["swing_plate_closed_bottom_edge_m"]
    dx, dz = ex - px, ez - pz
    return px + math.cos(angle) * dx - math.sin(angle) * dz, pz + math.sin(angle) * dx + math.cos(angle) * dz


def _synthetic_frames(strokes: int, per_stroke: int, spheres: int = 40, seed: int = 3, partial_last: int | None = None) -> dict:
    rng = np.random.default_rng(seed)
    t, stroke, plate, counts = [], [], [], []
    for s in range(1, strokes + 1):
        n = per_stroke if (s < strokes or partial_last is None) else partial_last
        for j in range(1, n + 1):
            time = (s - 1 + j / per_stroke) / 6.0
            angle = 0.04 * math.sin(2 * math.pi * 6.0 * time) + 0.04
            t.append(time)
            stroke.append(s)
            plate.append((angle, _rotated_edge(angle)[0]))
            counts.append(int(spheres - j % 7))
    offsets = np.concatenate([[0], np.cumsum(counts)]).astype(np.int64)
    n_all = int(offsets[-1])
    arrays = {"x_m": rng.uniform(-0.05, 0.07, n_all).astype(np.float32), "y_m": rng.uniform(-0.068, 0.068, n_all).astype(np.float32),
              "z_m": rng.uniform(-0.05, 0.42, n_all).astype(np.float32), "radius_m": rng.uniform(0.002, 0.0314, n_all).astype(np.float32),
              "offsets": offsets, "t_s": np.array(t), "stroke": np.array(stroke, dtype=np.int64), "plate": np.array(plate)}
    return {"arrays": arrays, "chamber": CHAMBER, "spec": [1, 400, per_stroke], "reason": None}


def test_the_replay_round_trip_decodes_within_half_a_quantisation_step():
    frames = _synthetic_frames(strokes=4, per_stroke=12)
    data, block = replay.encode(frames, points.POINTS[0], 1_500_000)
    assert block["frames_per_stroke"] == 12 and block["frames"] == 48 and block["bytes"] == len(data) == 8 * block["spheres"]
    assert block["sha256"] == hashlib.sha256(data).hexdigest() and block["file"] == "dem/jaw-lab-63-52.frames.bin"
    assert sum(block["count"]) == block["spheres"] and len(block["count"]) == len(block["t_s"]) == len(block["stroke"]) == block["frames"]
    assert block["encoding"]["record"] == "uint16le x, uint16le y, uint16le z, uint16le radius"
    dec = replay.decode(data, block)
    a = frames["arrays"]
    for name, src, rng_key in (("x", "x_m", "x_range_mm"), ("y", "y_m", "y_range_mm"), ("z", "z_m", "z_range_mm")):
        lo, hi = block["encoding"][rng_key]
        step = (hi - lo) / 65535.0
        assert np.abs(dec[name] - a[src].astype(np.float64) * 1000.0).max() <= step / 2 + 1e-9
    assert np.abs(dec["radius"] - a["radius_m"].astype(np.float64) * 1000.0).max() <= block["encoding"]["radius_max_mm"] / 65535.0 / 2 + 1e-9


def test_the_ranges_come_from_the_geometry_and_the_feed_class_not_from_the_data():
    f1, f2 = _synthetic_frames(strokes=2, per_stroke=12, seed=1), _synthetic_frames(strokes=2, per_stroke=12, seed=9)
    b1, b2 = replay.encode(f1, points.POINTS[0], 10**7)[1], replay.encode(f2, points.POINTS[0], 10**7)[1]
    assert b1["encoding"] == b2["encoding"] and b1["geometry"] == b2["geometry"]       # the data's extremes changed, the ranges did not
    small = _synthetic_frames(1, 12)
    small["arrays"]["radius_m"][:] = 0.002
    radii = [replay.encode(small, p, 10**7)[1]["encoding"]["radius_max_mm"] for p in points.POINTS]
    assert radii[0] > radii[1] > radii[2]                                                # the feed class sets the radius range
    g = b1["geometry"]
    assert g["fixed_plate_x_mm"] == 0.0 and g["swing_pivot_mm"] == pytest.approx([90.0, 226.667], abs=1e-3)
    assert g["discharge_z_mm"] == -50.0 and g["hopper_height_mm"] == 300.0 and g["width_mm"] == 140.0


def test_a_fragment_thrown_below_the_plates_is_inside_the_range_up_to_three_gapes_from_the_opening_and_the_cheeks():
    # below the bottom edge of the plates nothing bounds x or y until the discharge level: a fragment that leaves the nip at a few
    # metres per second crosses more than a gape before it reaches that level (the coarse run of 0.16.000 held one at x -107.4 mm,
    # 17 mm beyond a range of one gape; the coarse run of 0.17.000, fed by level, holds one at x -172.4 and y -175.1 mm, 35 mm
    # beyond the y range of the cheeks' width, which stopped the stage). The ranges are three gapes beyond the opening in x and
    # beyond the cheeks in y, still fixed from the geometry; beyond them a sphere is an error as before
    frames = _synthetic_frames(strokes=1, per_stroke=12)
    a = frames["arrays"]
    a["x_m"][3], a["y_m"][3], a["z_m"][3] = -0.172424, -0.175146, -0.008
    a["x_m"][4], a["y_m"][4], a["z_m"][4] = 0.352, 0.330, -0.045
    data, block = replay.encode(frames, points.POINTS[0], 10**7)
    gape, half = 1000.0 * CHAMBER["top_gap_m"], 500.0 * CHAMBER["width_m"]
    assert block["encoding"]["x_range_mm"] == [-3.0 * gape, 4.0 * gape]
    assert block["encoding"]["y_range_mm"] == [-(half + 3.0 * gape), half + 3.0 * gape]
    dec = replay.decode(data, block)
    sx, sy = 7.0 * gape / 65535.0, 2.0 * (half + 3.0 * gape) / 65535.0
    assert dec["x"][3] == pytest.approx(-172.424, abs=sx / 2 + 1e-4) and dec["x"][4] == pytest.approx(352.0, abs=sx / 2 + 1e-4)
    assert dec["y"][3] == pytest.approx(-175.146, abs=sy / 2 + 1e-4) and dec["y"][4] == pytest.approx(330.0, abs=sy / 2 + 1e-4)
    for key, out in (("x_m", -0.271), ("x_m", 0.361), ("y_m", -0.341), ("y_m", 0.341)):
        frames = _synthetic_frames(strokes=1, per_stroke=12)
        frames["arrays"][key][3], frames["arrays"]["z_m"][3] = out, -0.030
        with pytest.raises(replay.RangeError, match="not clipped"):
            replay.encode(frames, points.POINTS[0], 10**7)


def test_a_sphere_outside_its_range_is_an_error_never_clipped():
    frames = _synthetic_frames(strokes=1, per_stroke=12)
    frames["arrays"]["x_m"][3] = 1.0                      # one metre: far outside the chamber
    with pytest.raises(replay.RangeError):
        replay.encode(frames, points.POINTS[0], 10**7)
    frames = _synthetic_frames(strokes=1, per_stroke=12)
    frames["arrays"]["radius_m"][0] = 0.2                 # a sphere larger than the feed class
    with pytest.raises(replay.RangeError):
        replay.encode(frames, points.POINTS[0], 10**7)


def test_the_thinning_keeps_the_largest_rate_that_fits_the_budget_and_the_end_of_every_stroke():
    frames = _synthetic_frames(strokes=6, per_stroke=12, spheres=100)
    full = replay.encode(frames, points.POINTS[0], 10**9)[1]
    assert full["frames_per_stroke"] == 12
    for k in (6, 4, 3, 2, 1):
        budget = int(full["bytes"] * k / 12) + 4800
        _, b = replay.encode(frames, points.POINTS[0], budget)
        assert b["frames_per_stroke"] >= k and b["bytes"] <= budget
        assert b["frames"] == 6 * b["frames_per_stroke"]
        ends = [t for t, s in zip(b["t_s"], b["stroke"])]
        for s in range(1, 7):
            last_t = [t for t, st in zip(ends, b["stroke"]) if st == s][-1]
            assert last_t == pytest.approx(s / 6.0, abs=1e-5)                    # the frame at the end of each stroke is kept
    with pytest.raises(replay.BudgetError):
        replay.encode(frames, points.POINTS[0], 8 * 100)                          # not even one frame per stroke fits


def test_a_run_stopped_in_a_stroke_is_replayed_up_to_its_stop():
    frames = _synthetic_frames(strokes=3, per_stroke=12, partial_last=5)
    _, b = replay.encode(frames, points.POINTS[0], 10**9)
    assert b["frames"] == 12 * 2 + 5 and b["last_stroke"] == 3 and b["first_stroke"] == 1


def test_the_plate_bottom_edge_is_the_rotation_of_the_closed_edge_by_the_recorded_angle():
    frames = _synthetic_frames(strokes=3, per_stroke=12)
    _, b = replay.encode(frames, points.POINTS[0], 10**9)
    for i, (angle, _) in enumerate(frames["arrays"]["plate"]):
        x, z = _rotated_edge(float(angle))
        assert b["plate_bottom_x_mm"][i] == pytest.approx(x * 1000.0, abs=1e-3)      # six significant digits
        assert b["plate_bottom_z_mm"][i] == pytest.approx(z * 1000.0, abs=2e-3)   # z from the pivot, the plate's length and x


# --- the runs of the package: DM-001, DM-008, DM-010 -----------------------------------------------------------------------------

@pytest.fixture(scope="module")
def short(tmp_path_factory):
    """The six short runs through the stage (one folder of raw records, one process at a time), a second run of the first point in another
    process, and a third without frames."""
    base = tmp_path_factory.mktemp("short")
    folder = Path(RAW_FOLDER) if RAW_FOLDER else base / "raw"
    first = runs.run_points(points.POINTS, SHORT, folder, jobs=1, log=lambda s: None)
    again = runs.run_points([points.POINTS[0]], SHORT, None, jobs=1, log=lambda s: None, cases=(PRODUCT,))
    bare = runs.run_points([points.POINTS[0]], dataclasses.replace(SHORT, frames=None), None, jobs=1, log=lambda s: None, cases=(PRODUCT,))
    return {"folder": folder, "first": first, "again": again.runs[RUNS[0]], "bare": bare.runs[RUNS[0]], "base": base}


@needs_package
def test_a_short_run_is_reproduced_bit_for_bit(short):
    a, b = short["first"].runs[RUNS[0]], short["again"]
    assert a.record == b.record
    assert a.frames["chamber"] == b.frames["chamber"] and a.frames["reason"] == b.frames["reason"]
    for name, arr in a.frames["arrays"].items():
        assert np.array_equal(arr, b.frames["arrays"][name]), name
    assert "wall_time_s" not in json.dumps(a.record) and "started_utc" not in json.dumps(a.record)      # no wall time, no date in a record


@needs_package
def test_adversarial_another_seed_gives_another_record_under_another_key(short):
    """DM-008: the equality of the two processes is not vacuous: the same point with another seed gives another record, another
    per-stroke series and other frames, under another key (so the raw records of one seed are never read for another). The
    document's side of the requirement (no wall time, no date) is planted in ``tests/contracts/test_dem_run.py``."""
    other = runs.run_points([points.POINTS[0]], dataclasses.replace(SHORT, seed=2), None, jobs=1, log=lambda s: None, cases=(PRODUCT,)).runs[RUNS[0]]
    same = short["again"]
    assert other.record != same.record and other.key != same.key
    assert other.record["attempts"][-1]["series"] != same.record["attempts"][-1]["series"]
    a, b = same.frames["arrays"], other.frames["arrays"]
    assert a["x_m"].shape != b["x_m"].shape or not np.array_equal(a["x_m"], b["x_m"])


@needs_package
def test_frames_do_not_change_the_run(short):
    with_frames, without = short["again"].record, short["bare"].record
    assert short["bare"].frames is None
    assert with_frames["attempts"][-1]["series"] == without["attempts"][-1]["series"]
    assert with_frames == without


@needs_package
def test_the_runs_record_the_settings_they_ran_and_only_the_product_case_records_frames(short):
    """DM-001: every record names the package's settings it ran, the bounds the engine held and the service interval; frames are the product's."""
    from crushdem.cases import barrios2020 as case

    for rid, raw in short["first"].runs.items():
        name = rid.split("/")[0]
        att = raw.record["attempts"][-1]
        assert raw.case == name and raw.record["settings"]["name"] == name and att["settings"] == case.SETTINGS[name].describe()
        assert att["bounds"]["failure_overlap"] == case.SETTINGS[name].failure_overlap_value() and att["feed_every"] >= 1
        assert (raw.frames is not None) == (name == PRODUCT), rid


@needs_package
def test_raw_records_are_reused_and_a_changed_setting_or_package_build_misses(short, monkeypatch):
    folder = short["folder"]
    second = runs.run_points(points.POINTS, SHORT, folder, jobs=1, log=lambda s: None)
    assert second.ran == [] and second.loaded == RUNS
    for rid, raw in second.runs.items():
        assert raw.record == short["first"].runs[rid].record
        if raw.frames is not None:
            assert all(np.array_equal(v, short["first"].runs[rid].frames["arrays"][k]) for k, v in raw.frames["arrays"].items())
    p = points.POINTS[0]
    key = runs.run_key(p, SHORT, PRODUCT)
    assert runs.run_key(p, dataclasses.replace(SHORT, max_strokes=4), PRODUCT) != key                    # a changed setting misses
    assert runs.run_key(points.POINTS[1], SHORT, PRODUCT) != key
    assert runs.run_key(p, SHORT, SECOND) != key                                                          # the settings' name is part of the key
    assert runs.load_raw(folder, p, runs.run_key(p, dataclasses.replace(SHORT, max_strokes=4), PRODUCT)) is None
    assert runs.load_raw(folder, p, key, SECOND) is None                                                    # a record of one case is never read as the other's
    monkeypatch.setattr(runs, "package_digest", lambda: "another build")                        # a different package build never matches
    assert runs.run_key(p, SHORT, PRODUCT) != key and runs.load_raw(folder, p, runs.run_key(p, SHORT, PRODUCT)) is None


@needs_package
def test_a_record_that_fails_to_load_is_run_again_and_replaced(tmp_path):
    p = points.POINTS[1]
    out = runs.run_points([p], SHORT, tmp_path, jobs=1, log=lambda s: None, cases=(PRODUCT,))
    js = next(tmp_path.glob("*.json"))
    npz = next(tmp_path.glob("*.npz"))
    js_text = js.read_text(encoding="utf-8")
    npz.write_bytes(b"not an npz")
    again = runs.run_points([p], SHORT, tmp_path, jobs=1, log=lambda s: None, cases=(PRODUCT,))
    rid = points.run_id(PRODUCT, p)
    assert again.ran == [rid] and again.loaded == []
    assert again.runs[rid].record == out.runs[rid].record and js.read_text(encoding="utf-8") == js_text
    assert runs.load_raw(tmp_path, p, runs.run_key(p, SHORT, PRODUCT)) is not None


@needs_package
def test_the_replay_of_a_real_run_decodes_to_the_recorded_positions_and_clips_nothing(short):
    raw = short["first"].runs[RUNS[0]]
    data, block = replay.encode(raw.frames, raw.point, points.REPLAY_BUDGET_BYTES)
    a = raw.frames["arrays"]
    assert block["spheres"] == len(a["x_m"]) and block["frames_per_stroke"] == 12 and block["last_stroke"] == 1
    dec = replay.decode(data, block)
    lo, hi = block["encoding"]["z_range_mm"]
    assert np.abs(dec["z"] - a["z_m"].astype(np.float64) * 1000.0).max() <= (hi - lo) / 65535.0 / 2 + 1e-9
    assert np.abs(dec["radius"] - a["radius_m"].astype(np.float64) * 1000.0).max() <= block["encoding"]["radius_max_mm"] / 65535 / 2 + 1e-9
    for i, (angle, x) in enumerate(a["plate"]):                      # the recorded angle and the closed edge give the recorded x
        assert block["plate_bottom_x_mm"][i] == pytest.approx(x * 1000.0, abs=1e-3)
        px, pz = block["geometry"]["swing_pivot_mm"]
        ex, ez = block["geometry"]["swing_closed_bottom_mm"]
        rx = px + math.cos(angle) * (ex - px) - math.sin(angle) * (ez - pz)
        rz = pz + math.sin(angle) * (ex - px) + math.cos(angle) * (ez - pz)
        assert block["plate_bottom_x_mm"][i] == pytest.approx(rx, abs=2e-3) and block["plate_bottom_z_mm"][i] == pytest.approx(rz, abs=2e-3)


# --- the document builder: DM-003, DM-005, DM-007, DM-019, DM-020 ----------------------------------------------------------------

_ORE: dict[str, dict] = {}
FAKE_CHAMBER_TOP_M = 0.2267        # a chamber height for the fake records' level [m]; the document reads the height from the record


def _fake_energy(given: float) -> dict:
    """An energy account as the package reports one, built so that it closes: ``given`` joules came from the plates."""
    share = {"breaks": 0.60, "slide_s": 0.05, "slide_w": 0.08, "damp_s": 0.04, "damp_w": 0.03, "roll_s": 0.07, "roll_w": 0.06}
    v = {k: x * given for k, x in share.items()}
    returned, gravity, feed, left_k, left_e, held_k, step = -0.02 * given, 0.004 * given, 1e-6 * given, 0.001 * given, 0.0005 * given, 0.002 * given, 1e-4 * given
    lost = 1e-4 * given                                                                              # the kinetic energy the breaks took
    held_e = given + returned + gravity + feed - sum(v.values()) - lost - left_k - left_e - held_k - step
    return {"enabled": True, "kinetic_start_j": 0.0, "walls_j": {"given": given, "returned": returned}, "gravity_j": gravity, "feed_j": {"kinetic": feed},
            "discharge_j": {"kinetic": left_k, "elastic": left_e}, "breakage_j": {"elastic": v["breaks"], "kinetic": lost, "n_events": 50},
            "breakage_by_size": [{"diameter_min_m": 0.004, "diameter_max_m": 0.0056569, "n_events": 46, "elastic_j": 0.25 * v["breaks"]},
                                 {"diameter_min_m": 0.0056569, "diameter_max_m": 0.008, "n_events": 0, "elastic_j": 0.0},
                                 {"diameter_min_m": 0.0452548, "diameter_max_m": 0.064, "n_events": 4, "elastic_j": 0.75 * v["breaks"]}],
            "elastic_work_j": {"spheres": 0.1 * given, "walls": v["breaks"] + left_e + held_e + step - 0.1 * given},
            "normal_damping_j": {"spheres": v["damp_s"], "walls": v["damp_w"]}, "tangential_j": {"spheres": v["slide_s"], "walls": v["slide_w"]},
            "rolling_j": {"spheres": v["roll_s"], "walls": v["roll_w"]}, "siblings_j": 0.0,
            "stored_j": {"kinetic": held_k, "elastic": held_e, "tangential": 0.0, "rolling": 0.0}, "exchanged_j": given - returned + gravity + feed,
            "residual_j": 0.0, "elastic_residual_j": 0.0}


def _fake_result(point: points.Point, case_name: str, status: str, strokes: int = 24, with_window: bool = True, base_w: float = 300.0) -> dict:
    """What the package's ``run_case`` returns for a run of the named settings, built here (no simulation): a series with a window of
    discharge, the record of the settings, the bounds and the service interval, and the counters of the two breakage rules."""
    from crushdem.cases import barrios2020 as case

    named = case.SETTINGS[case_name]
    if named.contact not in _ORE:
        _ORE[named.contact] = runs._jsonable(case.paper_ore("A", seed=1, route=named.contact)[0].describe())
    rows = []
    for k in range(1, strokes + 1):
        passed = 6.0 * min(1.0, k / (strokes - 2)) if with_window else 0.0
        rows.append({"stroke": k, "t_s": k / 6.0, "swing_plate_w": base_w + 20.0 * math.sin(k), "passed_kg": passed, "n_hold": 100,
                     "hold_up_kg": 6.0 - passed, "pending_kg": 0.0, "max_overlap": 0.1})
    sizes = [0.004 + 0.0005 * i for i in range(60)]
    prod_total = rows[-1]["passed_kg"]
    cum = [(i + 1) / len(sizes) for i in range(len(sizes))]
    describe = runs._jsonable(named.describe())
    rate = case.feed_rate_kg_s(named, point.feed_class)
    feed = {"batch_mass_kg": 6.0, "rate_kg_s": rate}
    if named.feed == "by_level":
        feed["level"] = {"height_m": named.feed_level * FAKE_CHAMBER_TOP_M, "axis": 2}
    att = {"status": status, "error": "the run is unstable or the time step too large" if status == "overlap_error" else None,
           "max_overlap_fraction": 0.3, "max_overlap_reached": 0.25, "stopped_during_stroke": strokes + 1 if status == "overlap_error" else None,
           "backend": "numba", "strokes": strokes, "steps": 1000 * strokes, "dt_s": 1e-6, "sim_time_s": strokes / 6.0, "capacity": point.capacity,
           "series": rows, "flow": {"mass_in_kg": 6.0, "mass_out_kg": prod_total * 0.9, "fines_kg": prod_total * 0.1, "hold_up_kg": 6.0 - prod_total,
                                    "balance_residual_kg": 0.0, "n_in": 100, "n_out": 80, "n_hold": 100, "pending_kg": 0.0,
                                    "mass_escaped_kg": 0.0, "n_escaped": 0,
                                    **({"n_level_waits": 11} if named.feed == "by_level" else {})},
           "product": {"total_kg": prod_total, "fines_kg": prod_total * 0.1, "sizes_m": sizes if prod_total else [],
                       "cum_mass_passing": cum if prod_total else []},
           "breakage": {"n_events": 50, "n_progeny": 400, "mass_broken_kg": 5.0, "fines_kg": 0.1, "n_deferred_cap": 0, "n_deferred_placement": 3,
                        "peak_particles": 300, "injected_energy_j": 1.0, "absorbed_energy_j": 40.0, "n_retained_load": 7, "retained_energy_j": 2.5,
                        "n_failure_breaks": 4, "n_failure_fines": 1, "n_failure_refused": 0, "mean_t10_percent": 20.0},
           "mass_balance_residual_kg": 0.0, "settings": describe, "bounds": {"retained_load_fraction": named.retained_load_fraction},
           "feed_every": 50, "feed": feed, "frames": None, "energy": _fake_energy(100.0 * strokes)}
    return {"name": f"{case_name}/{point.id}", "role": points.ROLE, "ore": _ORE[named.contact], "mass_requested_kg": 6.0, "frequency_hz": 6.0, "seed": 1,
            "attempts": [att], "final_attempt": 0, "settings": describe}


def _fake_record(point: points.Point, status: str, strokes: int = 24, with_window: bool = True, case_name: str = PRODUCT,
                 base_w: float = 300.0) -> runs.RawRun:
    record = runs._drop_wall(runs._jsonable(_fake_result(point, case_name, status, strokes, with_window, base_w)))
    for att in record["attempts"]:
        att.pop("frames")
    return runs.RawRun(point=point, case=case_name, record=record, frames=None, key="k" * 64)


def _fake_runs(statuses=("complete", "complete", "complete"), second=("complete", "complete", "complete"), second_w: float = 150.0,
               third=("complete", "complete", "complete"), third_w: float = 220.0) -> dict:
    """The nine raw runs by run id: the product's case with ``statuses``, the second case with ``second`` (a lower power by default) and
    the third case with ``third``."""
    out = {points.run_id(PRODUCT, p): _fake_record(p, s) for p, s in zip(points.POINTS, statuses)}
    out.update({points.run_id(SECOND, p): _fake_record(p, s, case_name=SECOND, base_w=second_w) for p, s in zip(points.POINTS, second)})
    out.update({points.run_id(THIRD, p): _fake_record(p, s, case_name=THIRD, base_w=third_w) for p, s in zip(points.POINTS, third)})
    return out


def fake_document(**kw) -> dict:
    """A document built from the fake runs: for the document-level tests of ``tests/contracts/test_dem_run.py``."""
    return document.build(_fake_runs(**kw), VERSION)


@needs_package
def test_a_run_that_does_not_complete_is_recorded_as_such():
    """DM-003: a record ending in overlap_error gives partial, no window statistic and not compared with the basis run_incomplete,
    even though the package would find a window in its series; the run is named by its case and its point, and the same holds for the
    second case."""
    from crushdem import comparison

    pid = "31.5-26.5"
    raws = _fake_runs(("complete", "overlap_error", "complete"), second=("complete", "complete", "stalled"))
    series = raws[f"{PRODUCT}/{pid}"].record["attempts"][0]["series"]
    assert comparison.window_statistics(series, 1.0 / 6.0)["window"] is not None          # the package computes a window for it
    doc = document.build(raws, VERSION)
    assert errors("dem-run", doc) == []
    assert doc["state"] == "partial" and doc["incomplete"] == sorted([f"{PRODUCT}/{pid}", f"{SECOND}/16-13.2"])
    p = next(p for p in doc["points"] if p["id"] == pid)
    sim = p["simulation"]
    assert sim["status"] == "overlap_error" and sim["error"] and sim["window"] is None and sim["strokes"] == 24
    for key in ("throughput_kg_h", "throughput_se_kg_h", "net_power_kw", "net_power_se_kw", "power_trend_stationary", "specific_energy_j_kg",
                "specific_energy_kwh_t", "window_strokes_above_overlap_reference"):
        assert sim[key] is None, key
    assert sim["attempts"][-1]["stopped_during_stroke"] == 25 and len(sim["series"]["stroke"]) == 24      # what was run is still recorded
    for pair in ("simulation_vs_measured", "population_balance_vs_simulation"):
        for q, v in p["verdicts"][pair].items():
            if pair == "population_balance_vs_simulation" and q == "net_power":
                assert v["basis"] == "no_work_index"
                continue
            assert (v["verdict"], v["basis"], v["resolved"], v["edge_distance_se"], v["relative_error"]) == ("not compared", "run_incomplete", None, None, None), (pair, q)
    ok = next(p for p in doc["points"] if p["id"] == "63-52")
    assert ok["verdicts"]["simulation_vs_measured"]["throughput"]["verdict"] in ("met", "not met")
    assert ok["verdicts"]["simulation_vs_measured"]["throughput"]["resolved"] in (True, False)
    stopped = next(p for p in doc["points"] if p["id"] == "16-13.2")                       # the second case stopped at this point, the first did not
    assert stopped["second_case"]["status"] == "stalled" and stopped["second_case"]["window"] is None and stopped["second_case"]["net_power_kw"] is None
    for q, v in stopped["verdicts"]["second_case_vs_measured"].items():
        assert (v["verdict"], v["basis"], v["relative_error"], v["resolved"], v["edge_distance_se"]) == ("not compared", "run_incomplete", None, None, None), q
    assert stopped["simulation"]["status"] == "complete" and stopped["verdicts"]["simulation_vs_measured"]["throughput"]["verdict"] != "not compared"


@needs_package
def test_a_complete_run_without_a_window_and_a_run_that_passed_nothing():
    rec = _fake_record(points.POINTS[0], "complete", strokes=4)               # fewer strokes than a window needs
    doc = document.build({**_fake_runs(), RUNS[0]: rec}, VERSION)
    v = doc["points"][0]["verdicts"]["simulation_vs_measured"]
    assert (v["throughput"]["basis"], v["net_power"]["basis"]) == ("no_window", "no_window")
    assert doc["points"][0]["simulation"]["window"] is None and doc["state"] == "available"
    nothing = _fake_record(points.POINTS[2], "stalled", strokes=45, with_window=False)
    doc = document.build({**_fake_runs(), RUNS[2]: nothing}, VERSION)
    s = doc["points"][2]["simulation"]
    assert s["product"] is None and s["p80_mm"] is None and s["reduction_ratio"] is None and s["largest_product_mm"] is None
    assert doc["points"][2]["verdicts"]["simulation_vs_measured"]["reduction_ratio"]["basis"] == "run_incomplete"
    assert errors("dem-run", doc) == []


@needs_package
def test_every_population_balance_power_verdict_is_not_compared_for_want_of_a_work_index():
    doc = document.build(_fake_runs(), VERSION)
    for p in doc["points"]:
        for pair in ("population_balance_vs_measured", "population_balance_vs_simulation"):
            v = p["verdicts"][pair]["net_power"]
            assert (v["verdict"], v["basis"], v["first"], v["relative_error"]) == ("not compared", "no_work_index", None, None)


@needs_package
def test_the_document_is_a_function_of_the_records():
    a = document.build(_fake_runs(), VERSION)
    b = document.build(copy.deepcopy(_fake_runs()), VERSION)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    text = json.dumps(a)
    assert not re.search(r"wall|20\d\d-\d\d-\d\d|[A-Z]:[\\/]|/home/", text.replace("2026-10-27", ""))        # no wall time, date, host or path


@needs_package
def test_no_input_reads_the_measured_outcome(monkeypatch):
    """DM-007: with the measured values replaced, only the measured block and the verdicts move, in both cases."""
    from crushdem.cases import barrios2020 as case

    raws = _fake_runs()
    base = document.build(raws, VERSION)
    real = case.measured

    def other(feed_class=case.DEFAULT_FEED_CLASS):
        m = real(feed_class)
        product = dict(m.product, passing_pct=[min(100.0, v * 0.9 + 3.0) for v in m.product["passing_pct"]])
        return dataclasses.replace(m, throughput_kg_h=m.throughput_kg_h * 1.7, net_power_kw=m.net_power_kw * 0.4, product=product)

    monkeypatch.setattr(case, "measured", other)
    moved = document.build(raws, VERSION)
    assert moved["points"][0]["measured"] != base["points"][0]["measured"] and moved["points"][0]["verdicts"] != base["points"][0]["verdicts"]
    assert moved["points"][0]["verdicts"]["second_case_vs_measured"] != base["points"][0]["verdicts"]["second_case_vs_measured"]
    assert moved["points"][0]["verdicts"]["third_case_vs_measured"] != base["points"][0]["verdicts"]["third_case_vs_measured"]
    for name in ("machine", "source", "package", "seed", "bands", "settings", "ore", "preset", "model", "second_case", "third_case", "limits",
                 "state", "incomplete"):
        assert moved[name] == base[name], name
    for a, b in zip(base["points"], moved["points"]):
        assert a["simulation"] == b["simulation"] and a["second_case"] == b["second_case"] and a["third_case"] == b["third_case"]
        pa, pb = dict(a["population_balance"]), dict(b["population_balance"])
        # the work index the measured energy implies is a reading of the measurement (the schema says so): it moves with it
        assert pa.pop("implied_work_index_kwh_t") != pb.pop("implied_work_index_kwh_t")
        assert pa == pb
        own = ("measured", "verdicts", "simulation", "second_case", "third_case", "population_balance")
        assert {k: v for k, v in a.items() if k not in own} == {k: v for k, v in b.items() if k not in own}


@needs_package
def test_adversarial_the_second_case_reads_one_observation_and_touches_nothing_of_the_first():
    """DM-007: the second case differs from the product's in its throw alone, which it reads from one observation it names with its
    source; with its runs replaced by others no block and no verdict of the product's case changes, byte for byte."""
    from crushdem.cases import barrios2020 as case

    a, b = case.SETTINGS[PRODUCT], case.SETTINGS[SECOND]
    changed = {f.name for f in dataclasses.fields(a) if getattr(a, f.name) != getattr(b, f.name)}
    assert changed == {"name", "role", "sources", "throw_m"}                                  # one setting differs
    assert dict(b.sources).keys() - dict(a.sources).keys() == {"throw_m"}                      # and its one source is named
    base = document.build(_fake_runs(), VERSION)
    sc = base["second_case"]
    assert sc["observation"]["source"] == dict(b.sources)["throw_m"] and sc["observation"]["quantity"] == "largest_sieve_with_product"
    assert sc["read"] == {"open_side_mm": sc["observation"]["sieve_mm"], "throw_mm": pytest.approx(1e3 * b.throw_m)}
    assert (sc["held_out"], sc["informed"]) == (["throughput", "net_power"], ["reduction_ratio"])
    replaced = document.build(_fake_runs(second=("overlap_error", "stalled", "complete"), second_w=90.0), VERSION)
    assert replaced["state"] == "partial" and replaced["second_case"] == base["second_case"]          # the second case's runs moved ...
    assert replaced["third_case"] == base["third_case"]
    assert [p["second_case"] for p in replaced["points"]] != [p["second_case"] for p in base["points"]]
    dump = lambda x: json.dumps(x, sort_keys=True)                                            # noqa: E731
    for name in ("machine", "source", "package", "seed", "bands", "settings", "ore", "preset", "model", "limits"):
        assert dump(replaced[name]) == dump(base[name]), name
    for x, y in zip(base["points"], replaced["points"]):
        for key in ("measured", "paper_simulation", "simulation", "third_case", "population_balance", "id", "feed_mm", "feed_f80_mm"):
            assert dump(x[key]) == dump(y[key]), (x["id"], key)                                    # ... and none of the other blocks did
        for group in ("simulation_vs_measured", "third_case_vs_measured", "population_balance_vs_measured", "population_balance_vs_simulation"):
            assert dump(x["verdicts"][group]) == dump(y["verdicts"][group]), (x["id"], group)
        assert dump(x["verdicts"]["second_case_vs_measured"]) != dump(y["verdicts"]["second_case_vs_measured"])


@needs_package
def test_the_window_and_the_resolved_rule_are_the_packages_on_the_recorded_series():
    from crushdem import comparison
    from crushdem.cases import barrios2020 as case

    raws = _fake_runs()
    doc = document.build(raws, VERSION)
    for p in doc["points"]:
        m = case.measured(p["feed_class"])
        for block, group, name in (("simulation", "simulation_vs_measured", PRODUCT), ("second_case", "second_case_vs_measured", SECOND),
                                   ("third_case", "third_case_vs_measured", THIRD)):
            series = raws[f"{name}/{p['id']}"].record["attempts"][0]["series"]
            ref = comparison.compare_with_measurement(series, 1.0 / 6.0, {"power": m.net_power_kw * 1e3, "throughput": m.throughput_kg_h},
                                                      {"power": points.BANDS["net_power"], "throughput": points.BANDS["throughput"]})
            stats = comparison.window_statistics(series, 1.0 / 6.0)
            s, v = p[block], p["verdicts"][group]
            assert s["window"] == {"first_stroke": ref["window"][0], "last_stroke": ref["window"][1], "strokes": stats["window"].n}
            assert s["throughput_kg_h"] == pytest.approx(ref["throughput"]["simulated"], rel=2e-5)
            assert s["throughput_se_kg_h"] == pytest.approx(ref["throughput"]["se"], rel=2e-5)
            assert s["net_power_kw"] == pytest.approx(ref["power"]["simulated"] / 1e3, rel=2e-5)
            assert s["net_power_se_kw"] == pytest.approx(ref["power"]["se"] / 1e3, rel=2e-5)
            for q, key in (("throughput", "throughput"), ("net_power", "power")):
                if block == "third_case" and q == "throughput":
                    assert (v[q]["verdict"], v[q]["resolved"], v[q]["edge_distance_se"], v[q]["basis"]) == ("imposed", None, None, "feed_rate_imposed")
                    assert v[q]["relative_error"] == pytest.approx(ref[key]["relative_error"], rel=2e-5)
                    continue
                assert v[q]["resolved"] is ref[key]["resolved"] and v[q]["verdict"] == ref[key]["verdict"]
                assert v[q]["edge_distance_se"] == pytest.approx(ref[key]["z_edge"], rel=2e-5)
                assert v[q]["relative_error"] == pytest.approx(ref[key]["relative_error"], rel=2e-5)


@needs_package
def test_the_breakage_counters_and_the_open_side_are_those_of_each_runs_own_settings():
    """DM-019: the five counters of the two rules are the run's record, and the spheres above the open side count against the open side of
    the case's own settings (17.5 mm against 13.2 mm)."""
    from crushdem.cases import barrios2020 as case

    doc = document.build(_fake_runs(), VERSION)
    for p in doc["points"]:
        for block in ("simulation", "second_case", "third_case"):
            b = p[block]["breakage"]
            assert (b["kept_load"], b["kept_load_energy_j"], b["forced_breaks"], b["forced_fines"], b["forced_refused"]) == (7, 2.5, 4, 1, 0)
    assert doc["model"]["open_side_mm"] == pytest.approx(case.SETTINGS[PRODUCT].describe()["open_side_mm"])
    assert doc["second_case"]["model"]["open_side_mm"] < doc["model"]["open_side_mm"] and doc["settings"]["oss_mm"] == doc["model"]["open_side_mm"]
    p = doc["points"][0]
    sizes = [0.004 + 0.0005 * i for i in range(60)]                                             # the fake product's spheres, largest 33.5 mm
    first = sum(s > doc["model"]["open_side_mm"] * 1e-3 for s in sizes)
    second = sum(s > doc["second_case"]["model"]["open_side_mm"] * 1e-3 for s in sizes)
    assert p["simulation"]["spheres_above_open_side"] == first and p["second_case"]["spheres_above_open_side"] == second and second > first > 0


# --- the stage: DM-001, DM-010, DM-011 --------------------------------------------------------------------------------------------

class _InlinePool:
    """A stand-in for the process pool that runs each submitted call in this process, so that a spy on the package's ``run_case`` sees it."""

    def __init__(self, *args, **kw):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def submit(self, fn, *args):
        future = concurrent_futures.Future()
        try:
            future.set_result(fn(*args))
        except BaseException as exc:                                                             # noqa: BLE001
            future.set_exception(exc)
        return future


@pytest.fixture
def spy(monkeypatch):
    """The package's ``run_case`` replaced by a recorder that answers with the shape of a real result, and the pool by an inline one."""
    from crushdem.cases import barrios2020 as case

    calls: list[dict] = []

    def run_case(name, spec, seed, backend, overlaps, capacity, max_strokes, max_wall_s, stall_strokes, dig, progress=True, **kw):
        point = next(p for p in points.POINTS if p.feed_class == kw["feed_class"])
        calls.append({"name": name, "overlaps": overlaps, "capacity": capacity, "point": point.id, "spec": spec, **kw})
        return _fake_result(point, kw["settings"].name, "complete")

    monkeypatch.setattr(case, "run_case", run_case)
    monkeypatch.setattr(runs.concurrent.futures, "ProcessPoolExecutor", _InlinePool)
    return calls


@needs_package
def test_adversarial_the_stage_runs_the_three_named_settings_of_the_package(spy, tmp_path):
    """DM-001, DM-002: the stage runs the product's case, the second case and the third case at the three points through the package's ``run_case`` with the
    package's own settings objects, each with its own ladder, slots and the frames of the product's case only, and writes the document."""
    from crushdem.cases import barrios2020 as case

    paths = pipeline.PipelinePaths.from_output(tmp_path / "out")
    doc = stage.run(paths, seed=points.SEED, runs_dir=tmp_path / "raw", jobs=1, log=lambda s: None)
    assert [(c["settings"].name, c["point"]) for c in spy] == [(r.split("/")[0], r.split("/")[1]) for r in RUNS]
    for c in spy:
        name = c["settings"].name
        assert c["settings"] is case.SETTINGS[name]                                           # the package's object, not a copy built here
        assert c["overlaps"] == list(case.SETTINGS[name].overlap_ladder)                       # the ladder is the settings'
        assert c["capacity"] == next(p.capacity for p in points.POINTS if p.id == c["point"])
        assert (c["frames"] is not None) == (name == PRODUCT)                                   # frames for the product's case only
        assert c["name"] == f"{name}/{c['point']}" and c["spec"]["ore"] == "paper"
    assert (doc["model"]["package_settings"], doc["second_case"]["model"]["package_settings"],
            doc["third_case"]["model"]["package_settings"]) == (PRODUCT, SECOND, THIRD)
    assert errors("dem-run", doc) == [] and doc["state"] == "available" and doc["incomplete"] == []
    assert json.loads((paths.root / "dem" / "jaw-lab.json").read_text(encoding="utf-8")) == doc
    assert all("replay" not in p["second_case"] and "replay" not in p["third_case"] for p in doc["points"])


@needs_package
def test_only_runs_and_stores_the_named_runs_and_writes_no_document(spy, tmp_path, monkeypatch):
    """The command option ``--only <package settings>/<point id>`` (repeatable) runs and stores those records and writes no document; a name
    outside the nine is refused, naming them; the next full command loads what was stored and runs the rest."""
    names = [f"{SECOND}/16-13.2", f"{PRODUCT}/31.5-26.5"]
    raw, out = tmp_path / "raw", tmp_path / "out"
    monkeypatch.setattr(sys, "argv", ["run.py", "dem", "--output", str(out), "--runs", str(raw), "--jobs", "1", "--only", names[0], "--only", names[1]])
    pipeline.main()
    assert sorted(f"{c['settings'].name}/{c['point']}" for c in spy) == sorted(names)
    assert not (out / "dem").exists() and not (out / "readiness.json").exists() and len(list(raw.glob("*.json"))) == 4     # 2 records, 2 wall sidecars
    spy.clear()
    paths = pipeline.PipelinePaths.from_output(out)
    log: list[str] = []
    stage.run(paths, seed=points.SEED, runs_dir=raw, jobs=1, log=log.append)
    assert sorted(f"{c['settings'].name}/{c['point']}" for c in spy) == sorted(set(RUNS) - set(names))
    assert any("loaded from the raw records" in line and all(n in line for n in names) for line in log)
    assert (out / "dem" / "jaw-lab.json").is_file()
    monkeypatch.setattr(sys, "argv", ["run.py", "dem", "--output", str(tmp_path / "o2"), "--runs", str(raw), "--only", "single_particle_spring/99-1"])
    with pytest.raises(SystemExit) as refused:
        pipeline.main()
    assert "unknown run" in str(refused.value) and all(r in str(refused.value) for r in RUNS)


@pytest.fixture(scope="module")
def baked(short, tmp_path_factory):
    out = tmp_path_factory.mktemp("sandbox")
    paths = pipeline.PipelinePaths.from_output(out)
    doc = stage.run(paths, seed=points.SEED, runs_dir=short["folder"], jobs=1, settings=SHORT)
    return {"doc": doc, "root": out, "paths": paths}


@needs_package
def test_the_stage_writes_the_document_and_one_replay_file_per_point(baked):
    root, doc = baked["root"], baked["doc"]
    written = json.loads((root / "dem" / "jaw-lab.json").read_text(encoding="utf-8"))
    assert written == doc and errors("dem-run", written) == []
    assert written["state"] == "partial" and written["incomplete"] == sorted(RUNS)    # one stroke is not a batch
    for p in written["points"]:
        r = p["simulation"]["replay"]
        data = (root / r["file"]).read_bytes()
        assert r["file"] == f"dem/jaw-lab-{p['id']}.frames.bin" and len(data) == r["bytes"] == 8 * r["spheres"]
        assert hashlib.sha256(data).hexdigest() == r["sha256"]
        assert "replay" not in p["second_case"] and "replay" not in p["third_case"]       # no replay file for the second or the third case
    assert sorted(f.name for f in (root / "dem").iterdir()) == ["jaw-lab-16-13.2.frames.bin", "jaw-lab-31.5-26.5.frames.bin",
                                                               "jaw-lab-63-52.frames.bin", "jaw-lab.json"]


@needs_package
def test_two_bakes_of_the_same_records_are_byte_identical_and_the_index_lists_the_replay_files(baked, short, tmp_path):
    second = pipeline.PipelinePaths.from_output(tmp_path / "again")
    stage.run(second, seed=points.SEED, runs_dir=short["folder"], jobs=1, settings=SHORT)
    for f in (baked["root"] / "dem").iterdir():
        assert f.read_bytes() == (tmp_path / "again" / "dem" / f.name).read_bytes(), f.name
    listed = pipeline.index_files(baked["root"])
    assert listed[listed.index("dem/jaw-lab.json"):] == ["dem/jaw-lab.json", "dem/jaw-lab-63-52.frames.bin", "dem/jaw-lab-31.5-26.5.frames.bin",
                                                         "dem/jaw-lab-16-13.2.frames.bin"]      # the document, then the files it names, in the order of its points


@needs_package
def test_the_stage_refuses_a_value_outside_the_laboratory_domain(short, tmp_path, monkeypatch):
    real = document.build

    def wrong_unit(raws, version, replays=None, settings=None):
        doc = real(raws, version, replays, settings)
        doc["points"][0]["population_balance"]["throughput_kg_h"] = 5.0e6      # grams per hour
        return doc

    monkeypatch.setattr(stage.document, "build", wrong_unit)
    with pytest.raises(unit_gate.UnitGateError):
        stage.run(pipeline.PipelinePaths.from_output(tmp_path / "bad"), seed=points.SEED, runs_dir=short["folder"], jobs=1, settings=SHORT)
    assert not (tmp_path / "bad" / "dem" / "jaw-lab.json").exists()           # nothing is written after a refusal


@needs_package
def test_the_command_refreshes_the_index_and_the_readiness(short, tmp_path):
    out = tmp_path / "out"
    shutil_copy = __import__("shutil").copytree
    shutil_copy(ROOT / "data" / "derived" / "models", out / "models")
    pipeline.run_all(seed=42, output_root=out)
    code = ("import sys, runpy; sys.argv = ['run.py', 'dem', '--output', sys.argv[1], '--runs', sys.argv[2], '--jobs', '1']; "
            "import pipeline.dem.points as P; P.DEFAULT_SETTINGS = P.RunSettings(mass_kg=1.0, max_strokes=1, overlaps=(0.3,)); "
            "import pipeline.stages.dem as D; D.DEFAULT_SETTINGS = P.DEFAULT_SETTINGS; "
            "runpy.run_path('data-pipeline/run.py', run_name='__main__')")
    p = subprocess.run([sys.executable, "-c", code, str(out), str(short["folder"])], capture_output=True, text=True, cwd=ROOT,
                       env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "data-pipeline")})
    assert p.returncode == 0, p.stdout + p.stderr
    assert f"loaded from the raw records {', '.join(RUNS)}" in p.stdout
    index = json.loads((out / "manifests" / "index.json").read_text(encoding="utf-8"))
    assert "dem/jaw-lab.json" in index["files"]
    ready = json.loads((out / "readiness.json").read_text(encoding="utf-8"))
    entry = next(e for e in ready["contracts"] if e["id"] == "dem-run")
    assert entry["state"] == "partial" and entry["missing"] == sorted(RUNS)
    assert entry["reason"]["en"].startswith("9 of 9 particle runs")                     # over the nine runs of the three cases


def test_the_index_lists_the_history_matching_document_when_it_is_present(tmp_path):
    """DM-049: the web finds the history-matching document through the index, so the index lists it when it exists and never when not."""
    assert "dem/history-match.json" not in pipeline.index_files(tmp_path)
    (tmp_path / "dem").mkdir()
    (tmp_path / "dem" / "history-match.json").write_text("{}", encoding="utf-8")
    assert pipeline.index_files(tmp_path) == ["dem/history-match.json"]


def test_adversarial_an_index_never_keeps_or_invents_a_history_matching_document(tmp_path):
    """DM-049: an index that still lists the document after it was removed loses it at the next refresh, and a file that only looks like
    it (a copy beside it, the same name elsewhere) is never listed."""
    paths = pipeline.PipelinePaths.from_output(tmp_path)
    paths.manifests.mkdir(parents=True)
    (paths.manifests / "index.json").write_text(json.dumps({"cases": [], "files": ["dem/history-match.json"]}), encoding="utf-8")
    (tmp_path / "dem").mkdir()
    (tmp_path / "dem" / "history-match.json.bak").write_text("{}", encoding="utf-8")
    (tmp_path / "history-match.json").write_text("{}", encoding="utf-8")
    pipeline.refresh_files(paths)
    assert json.loads((paths.manifests / "index.json").read_text(encoding="utf-8"))["files"] == []


def test_adversarial_the_index_lists_the_size_law_document_exactly_when_it_exists(tmp_path):
    """DM-056: the size-law study's document is listed after the seven-parameter one, only when it exists under the same root; a copy
    beside it or the same name elsewhere is never listed."""
    (tmp_path / "dem").mkdir()
    (tmp_path / "dem" / "history-match-size-law.json.bak").write_text("{}", encoding="utf-8")
    (tmp_path / "history-match-size-law.json").write_text("{}", encoding="utf-8")
    assert pipeline.index_files(tmp_path) == []
    (tmp_path / "dem" / "history-match-size-law.json").write_text("{}", encoding="utf-8")
    assert pipeline.index_files(tmp_path) == ["dem/history-match-size-law.json"]      # alone: no seven-parameter document is invented
    (tmp_path / "dem" / "history-match.json").write_text("{}", encoding="utf-8")
    assert pipeline.index_files(tmp_path) == ["dem/history-match.json", "dem/history-match-size-law.json"]
    paths = pipeline.PipelinePaths.from_output(tmp_path)
    paths.manifests.mkdir(parents=True)
    (paths.manifests / "index.json").write_text(json.dumps({"cases": [], "files": []}), encoding="utf-8")
    (tmp_path / "dem" / "history-match-size-law.json").unlink()
    pipeline.refresh_files(paths)
    assert json.loads((paths.manifests / "index.json").read_text(encoding="utf-8"))["files"] == ["dem/history-match.json"]


def test_the_index_lists_a_replay_file_only_when_the_document_names_it_and_it_exists(tmp_path):
    """index_files reads the replay files from the document, never from a glob of the folder."""
    dem = tmp_path / "dem"
    dem.mkdir()
    doc = {"points": [{"simulation": {"replay": {"file": f"dem/jaw-lab-{i}.frames.bin"}}} for i in ("a", "b")] + [{"simulation": {"replay": None}}]}
    (dem / "jaw-lab.json").write_text(json.dumps(doc), encoding="utf-8")
    (dem / "jaw-lab-a.frames.bin").write_bytes(b"\x01")
    (dem / "jaw-lab-stale.frames.bin").write_bytes(b"\x02")          # in the folder, named by no point: never listed
    assert pipeline.index_files(tmp_path) == ["dem/jaw-lab.json", "dem/jaw-lab-a.frames.bin"]       # "b" is named but absent: not listed
    (dem / "jaw-lab.json").unlink()
    assert pipeline.index_files(tmp_path) == []                       # no document, no replay file


@pytest.mark.parametrize("path,ok", [("dem/jaw-lab-63-52.frames.bin", True), ("hp500/loo.json", True), ("/dem/x.bin", False),
                                     ("dem/../x.bin", False), ("dem\\x.bin", False), ("dem/x.exe", False), ("dem/x.binary", False)])
def test_the_case_index_pattern_admits_bin_and_still_refuses_the_rest(path, ok):
    idx = json.loads((ROOT / "docs" / "contracts" / "fixtures" / "data" / "derived" / "manifests" / "index.json").read_text(encoding="utf-8"))
    idx["files"] = [path]
    assert (errors("case-index", idx) == []) is ok, (path, errors("case-index", idx))


# --- the third case: the batch released at the measured throughput (D1, ChancaDEM #119) -------------------------------------------

@needs_package
def test_adversarial_the_third_case_is_the_product_case_fed_at_the_measured_rate_and_its_throughput_is_imposed():
    """D1-3, D1-3b, D1-4: the third case differs from the product's in its rate alone; the rate each run used is read from its record and
    is the package's measured throughput of the feed class; its throughput verdict is imposed whatever the band says, its net power and
    reduction ratio follow the band rule and are held out."""
    from crushdem.cases import barrios2020 as case

    a, c = case.SETTINGS[PRODUCT], case.SETTINGS[THIRD]
    changed = {f.name for f in dataclasses.fields(a) if getattr(a, f.name) != getattr(c, f.name)}
    assert changed == {"name", "role", "sources", "feed_rate"} and c.feed_rate == "measured"
    doc = document.build(_fake_runs(), VERSION)
    assert errors("dem-run", doc) == []
    tc = doc["third_case"]
    assert tc["model"]["package_settings"] == THIRD and tc["rate_source"] == dict(c.sources)["feed_rate"]
    assert (tc["imposed"], tc["held_out"]) == (["throughput"], ["net_power", "reduction_ratio"])
    for p in doc["points"]:
        rate = case.feed_rate_kg_s(c, p["feed_class"]) * 3600.0
        assert p["third_case"]["feed"]["rate_kg_h"] == pytest.approx(rate, rel=2e-5)
        assert p["third_case"]["feed"]["rate_kg_h"] == pytest.approx(p["measured"]["throughput_kg_h"]["value"], rel=2e-5)
        assert p["simulation"]["feed"]["rate_kg_h"] is None and p["second_case"]["feed"]["rate_kg_h"] is None
        v = p["verdicts"]["third_case_vs_measured"]
        assert (v["throughput"]["verdict"], v["throughput"]["basis"], v["throughput"]["held_out"]) == ("imposed", "feed_rate_imposed", False)
        assert v["throughput"]["band"] == points.BANDS["throughput"] and v["throughput"]["relative_error"] is not None
        for q in ("net_power", "reduction_ratio"):
            assert v[q]["verdict"] in ("met", "not met") and v[q]["held_out"] is True, q
    # the throughput is imposed whether the run lands inside or far outside the band
    far = document.build(_fake_runs(third_w=40.0), VERSION)
    assert {p["verdicts"]["third_case_vs_measured"]["throughput"]["verdict"] for p in far["points"]} == {"imposed"}


@needs_package
def test_adversarial_every_case_states_the_feed_its_runs_used():
    """D1-2, D1-3b: the model block of each case restates the package's feed settings with their sources, and each simulation block the
    level its run kept and the services that waited for it, read from the run's record."""
    from crushdem.cases import barrios2020 as case

    doc = document.build(_fake_runs(), VERSION)
    for model, name in ((doc["model"], PRODUCT), (doc["second_case"]["model"], SECOND), (doc["third_case"]["model"], THIRD)):
        s = case.SETTINGS[name]
        sources = dict(s.sources)
        assert (model["feed"], model["feed_level"], model["feed_rate"]) == (s.feed, s.feed_level, s.feed_rate), name
        assert model["feed_source"] == sources.get("feed") and model["feed_level_source"] == sources.get("feed_level"), name
        assert model["feed_rate_source"] == sources.get("feed_rate"), name
        assert model["feed"] == "by_level" and model["feed_source"], name               # the three cases are fed by level, each with its source
    for p in doc["points"]:
        for block, name in (("simulation", PRODUCT), ("second_case", SECOND), ("third_case", THIRD)):
            f = p[block]["feed"]
            assert f["level_height_mm"] == pytest.approx(case.SETTINGS[name].feed_level * FAKE_CHAMBER_TOP_M * 1e3, rel=2e-5), (p["id"], block)
            assert p[block]["level_waits"] == 11, (p["id"], block)
    planted = _fake_runs()                                                            # a record made before the feed was recorded
    for att in planted[points.run_id(THIRD, points.POINTS[1])].record["attempts"]:
        att.pop("feed")
    with pytest.raises(ValueError, match="states no feed"):
        document.build(planted, VERSION)


@needs_package
def test_adversarial_a_third_case_run_that_does_not_complete_compares_nothing():
    """D1-4: a run of the third case that stalls gives not compared with run_incomplete on its three verdicts, imposed included, and the
    document is partial naming it."""
    doc = document.build(_fake_runs(third=("complete", "stalled", "complete")), VERSION)
    assert errors("dem-run", doc) == []
    assert doc["state"] == "partial" and doc["incomplete"] == [f"{THIRD}/31.5-26.5"]
    v = doc["points"][1]["verdicts"]["third_case_vs_measured"]
    for q in ("throughput", "net_power", "reduction_ratio"):
        assert (v[q]["verdict"], v[q]["basis"], v[q]["relative_error"]) == ("not compared", "run_incomplete", None), q
    assert doc["points"][1]["third_case"]["feed"]["rate_kg_h"] is not None                    # the rate it was given is still stated


@needs_package
def test_adversarial_replacing_the_third_case_runs_touches_nothing_of_the_other_cases():
    base = document.build(_fake_runs(), VERSION)
    replaced = document.build(_fake_runs(third=("overlap_error", "complete", "stalled"), third_w=500.0), VERSION)
    dump = lambda x: json.dumps(x, sort_keys=True)                                            # noqa: E731
    for name in ("machine", "source", "package", "seed", "bands", "settings", "ore", "preset", "model", "second_case", "third_case", "limits"):
        assert dump(replaced[name]) == dump(base[name]), name
    for x, y in zip(base["points"], replaced["points"]):
        for key in ("measured", "simulation", "second_case", "population_balance"):
            assert dump(x[key]) == dump(y[key]), (x["id"], key)
        for group in ("simulation_vs_measured", "second_case_vs_measured", "population_balance_vs_measured", "population_balance_vs_simulation"):
            assert dump(x["verdicts"][group]) == dump(y["verdicts"][group]), (x["id"], group)
    assert [p["third_case"] for p in replaced["points"]] != [p["third_case"] for p in base["points"]]


# --- dem-run 4.0.0: the escape record of every run, the rate the chamber kept, held_back (DM-032, DM-033) ---------------------------

def _with_rate_ratio(raws: dict, index: int, ratio: float) -> dict:
    """The fake runs with the third case's run at point ``index`` released at the rate that makes its window throughput ``ratio`` of it."""
    throughput = document.build(raws, VERSION)["points"][index]["third_case"]["throughput_kg_h"]
    for att in raws[points.run_id(THIRD, points.POINTS[index])].record["attempts"]:
        att["feed"]["rate_kg_s"] = throughput / ratio / 3600.0
    return raws


@needs_package
def test_adversarial_every_run_and_attempt_records_what_left_over_the_walls_and_an_older_record_is_refused():
    """DM-032: the block and each attempt state the spheres and the mass the package removed for leaving outside the discharge opening
    (zero, never null, for a run with none); a record made before crushdem 0.9.0 has no such counts and is refused, never read as zero."""
    raws = _fake_runs()
    run_id = points.run_id(PRODUCT, points.POINTS[0])
    record = raws[run_id].record
    first = copy.deepcopy(record["attempts"][0])
    first.update(status="overlap_error", stopped_during_stroke=3, max_overlap_fraction=0.2)
    first["flow"].update(n_escaped=1, mass_escaped_kg=0.0001)
    record["attempts"][0]["flow"].update(n_escaped=2, mass_escaped_kg=0.0004)
    record["attempts"] = [first, record["attempts"][0]]
    record["final_attempt"] = 1
    doc = document.build(raws, VERSION)
    assert errors("dem-run", doc) == []
    sim = doc["points"][0]["simulation"]
    assert (sim["escaped_spheres"], sim["escaped_kg"]) == (2, 0.0004)
    assert [(a["escaped_spheres"], a["escaped_kg"]) for a in sim["attempts"]] == [(1, 0.0001), (2, 0.0004)]
    for p in doc["points"]:
        for block in ("simulation", "second_case", "third_case"):
            b = p[block]
            if (p["id"], block) == (doc["points"][0]["id"], "simulation"):
                continue
            assert (b["escaped_spheres"], b["escaped_kg"]) == (0, 0.0), (p["id"], block)
            assert isinstance(b["escaped_spheres"], int) and isinstance(b["escaped_kg"], float)
            assert all((a["escaped_spheres"], a["escaped_kg"]) == (0, 0.0) for a in b["attempts"])
    for key in ("mass_escaped_kg", "n_escaped"):                                 # a record of crushdem 0.8.0: no key, refused
        old = _fake_runs()
        for att in old[points.run_id(SECOND, points.POINTS[2])].record["attempts"]:
            att["flow"].pop(key)
        with pytest.raises(ValueError, match=r"crushdem 0\.9\.0"):
            document.build(old, VERSION)


@needs_package
def test_adversarial_the_rate_the_chamber_kept_decides_imposed_or_held_back_and_the_boundary_is_kept_up():
    """DM-033: for the third case the document states the ratio of the throughput to the set rate and whether the chamber kept up
    (at least 1 minus the band, the boundary included); the throughput verdict is imposed when it did and held_back when it did not,
    with its own basis, the relative error stated and no band deciding; held_back is never met, not met or imposed."""
    band = points.BANDS["throughput"]
    assert document._rate_ratio(90.0, 100.0) == 0.9 and document._rate_ratio(1.0, None) is None and document._rate_ratio(None, 5.0) is None
    assert document._kept_up(1.0 - band) is True and document._kept_up(math.nextafter(1.0 - band, 0.0)) is False
    assert document._kept_up(1.027) is True and document._kept_up(None) is None
    for ratio, held in ((0.947, False), (1.027, False), (0.85, True)):
        raws = _with_rate_ratio(_fake_runs(), 1, ratio)
        doc = document.build(raws, VERSION)
        assert errors("dem-run", doc) == []
        p = doc["points"][1]
        t = p["verdicts"]["third_case_vs_measured"]["throughput"]
        assert p["third_case"]["rate_ratio"] == pytest.approx(ratio, rel=1e-9) and p["third_case"]["kept_up"] is (not held)
        assert (t["verdict"], t["basis"]) == (("held_back", "feed_rate_held_back") if held else ("imposed", "feed_rate_imposed")), ratio
        assert (t["resolved"], t["edge_distance_se"], t["held_out"]) == (None, None, False)
        assert t["relative_error"] is not None and t["band"] == band
        assert all(v["verdict"] in ("met", "not met") for q, v in p["verdicts"]["third_case_vs_measured"].items() if q != "throughput")
    # the boundary itself: the largest rate whose ratio is still at least 1 minus the band is imposed, the next one up is held back
    from crushdem import comparison

    series = _fake_runs()[points.run_id(THIRD, points.POINTS[0])].record["attempts"][0]["series"]
    throughput = comparison.window_statistics(series, 1.0 / 6.0)["throughput"]["mean"]       # the unrounded value the document's ratio is made of
    rate_s, grid = throughput / (1.0 - band) / 3600.0, []
    for _ in range(40):
        rate_s = math.nextafter(rate_s, 0.0)
    for _ in range(80):
        grid.append((rate_s, throughput / (rate_s * 3600.0)))
        rate_s = math.nextafter(rate_s, math.inf)
    kept = [r for r, q in grid if q >= 1.0 - band]
    assert kept and len(kept) < len(grid), "the grid does not straddle the boundary"
    for rate_s, expected in ((max(kept), "imposed"), (min(r for r, q in grid if q < 1.0 - band), "held_back")):
        raws = _fake_runs()
        for att in raws[points.run_id(THIRD, points.POINTS[0])].record["attempts"]:
            att["feed"]["rate_kg_s"] = rate_s
        doc = document.build(raws, VERSION)
        assert doc["points"][0]["verdicts"]["third_case_vs_measured"]["throughput"]["verdict"] == expected


@needs_package
def test_adversarial_a_run_without_a_window_or_a_rate_states_no_rate_ratio_and_compares_nothing():
    """DM-033: a third-case run without a window gives no ratio and not compared; the product's case and the second case are fed without
    a rate and give no ratio and no kept-up flag; a third-case run that stalls states neither."""
    doc = document.build({**_fake_runs(), RUNS[6]: _fake_record(points.POINTS[0], "complete", strokes=4, case_name=THIRD)}, VERSION)
    p = doc["points"][0]
    assert p["third_case"]["window"] is None and (p["third_case"]["rate_ratio"], p["third_case"]["kept_up"]) == (None, None)
    t = p["verdicts"]["third_case_vs_measured"]["throughput"]
    assert (t["verdict"], t["basis"], t["relative_error"]) == ("not compared", "no_window", None)
    stalled = document.build(_fake_runs(third=("complete", "stalled", "complete")), VERSION)["points"][1]
    assert (stalled["third_case"]["rate_ratio"], stalled["third_case"]["kept_up"]) == (None, None)
    assert stalled["verdicts"]["third_case_vs_measured"]["throughput"]["verdict"] == "not compared"
    whole = document.build(_fake_runs(), VERSION)
    for q in whole["points"]:
        for block in ("simulation", "second_case"):
            assert (q[block]["rate_ratio"], q[block]["kept_up"]) == (None, None), (q["id"], block)
        assert q["third_case"]["rate_ratio"] is not None and isinstance(q["third_case"]["kept_up"], bool)
        assert all(v["verdict"] != "held_back" for g in ("simulation_vs_measured", "second_case_vs_measured") for v in q["verdicts"][g].values())


@needs_package
def test_adversarial_the_feed_limit_says_what_the_package_does_and_names_no_code():
    """D1-7: the limit of the feed says the package keeps the chamber full to its opening one layer at a time and the third case releases
    the batch at the measured throughput; no code identifier is quoted."""
    doc = document.build(_fake_runs(), VERSION)
    limit = next(x["source"] for x in doc["limits"] if x["code"] == "feed_protocol_not_stated")
    assert "offers the whole batch at the inlet" not in limit
    assert "one layer" in limit and "measured throughput" in limit
    assert not re.search(r"\b[a-z]+_[a-z0-9_]+\b|\(\)|\.py\b", limit), limit


def _package_code_names() -> set[str]:
    """Every name with an underscore that a module of the package defines, and its module paths: what a reader cannot look up."""
    import importlib
    import pkgutil

    import crushdem

    names: set[str] = set()
    for m in pkgutil.walk_packages(crushdem.__path__, "crushdem."):
        names.add(m.name)
        try:
            mod = importlib.import_module(m.name)
        except ImportError:                       # an optional extra (the GPU backend) that is not installed here
            continue
        names |= {n for n in vars(mod) if "_" in n.strip("_") and not n.startswith("__") and len(n) > 4}
    return names


def code_names_in(text: str, names: set[str]) -> list[str]:
    words = sorted({w for w in re.findall(r"[A-Za-z_][A-Za-z0-9_.]*[A-Za-z0-9_]", text) if w in names})
    return words + re.findall(r"\.py\b|\bCD-\d{3}\b", text)


@needs_package
def test_adversarial_no_text_the_document_writes_for_a_reader_names_code():
    """BL-043: the limits, the ore's derivation, the roles and the sources of the three cases' models name no function, constant, module or
    file of the package and no requirement code (the view quotes them); a planted one is found, and an ore quantity without a reader's
    name is refused."""
    doc = document.build(_fake_runs(), VERSION)
    names = _package_code_names()
    texts = [(x["code"], x["source"]) for x in doc["limits"]] + [("ore.derivation", doc["ore"]["derivation"])]
    for where, model in (("model", doc["model"]), ("second_case.model", doc["second_case"]["model"]), ("third_case.model", doc["third_case"]["model"])):
        texts += [(f"{where}.{k}", v) for k, v in model.items() if isinstance(v, str) and (k.endswith("source") or k == "role")]
        texts += [(f"{where}.contact.source", model["contact"]["source"]), (f"{where}.failure_overlap.source", model["failure_overlap"]["source"]),
                  (f"{where}.failure_overlap.assumption", model["failure_overlap"]["assumption"])]
    assert [(w, code_names_in(t, names)) for w, t in texts if code_names_in(t, names)] == []
    assert code_names_in("the package models both plates as flat planes (crushdem.machines.jaw)", names) == ["crushdem.machines.jaw"]
    assert code_names_in("e_inf_j_kg: a fit", names) == [] or "e_inf_j_kg" in names
    with pytest.raises(ValueError, match="no reader's name"):
        document._derivation([{"name": "a_new_quantity", "source": "a source"}])


# --- where the energy of a run went: DM-076, DM-077 -----------------------------------------------------------------------------------

@needs_package
def test_the_energy_of_every_run_is_stated_and_its_balance_closes():
    """DM-077: every block of every point states what came in and where it went, in joules; the two sides are equal but for what the time
    step leaves, and the breaks by size add up to the elastic energy the breaks released, the classes without a break left out."""
    doc = document.build(_fake_runs(), VERSION)
    for p in doc["points"]:
        for block in ("simulation", "second_case", "third_case"):
            e = p[block]["energy"]
            came, went = sum(e[k] for k in document.ENERGY_IN), sum(e[k] for k in document.ENERGY_OUT)
            assert came == pytest.approx(went + e["time_step_j"], rel=2e-5) and came > 0.0, (p["id"], block)
            assert set(e) == {*document.ENERGY_IN, *document.ENERGY_OUT, "time_step_j", "balance_residual_j", "breaks_by_size"}
            assert [c["events"] for c in e["breaks_by_size"]] == [46, 4] and e["breaks_by_size"][-1]["to_mm"] == pytest.approx(64.0)
            assert sum(c["released_j"] for c in e["breaks_by_size"]) == pytest.approx(0.60 * 2400.0, rel=1e-5)
            assert e["breaks_j"] == pytest.approx(0.6001 * 2400.0, rel=1e-5)                      # with the kinetic energy they lost


@needs_package
def test_adversarial_an_energy_account_that_is_absent_open_or_of_another_model_is_refused():
    """DM-077: one term changed on either side opens the balance; an account that closes only because the time step left more than half a
    percent, breaks by size that are not the breaks, energy in weakened contacts and a record without an account are refused too."""
    def account(change):
        att = _fake_record(points.POINTS[0], "complete").record["attempts"][0]
        change(att)
        return document._energy_of(att)

    assert account(lambda a: None)["given_j"] == 2400.0
    for key, part in (("walls_j", "given"), ("walls_j", "returned"), ("normal_damping_j", "walls"), ("tangential_j", "spheres"), ("rolling_j", "walls"),
                      ("discharge_j", "kinetic"), ("stored_j", "kinetic"), ("feed_j", "kinetic"), ("breakage_j", "kinetic"), ("elastic_work_j", "walls")):
        with pytest.raises(ValueError, match="does not close"):
            account(lambda a, key=key, part=part: a["energy"][key].update({part: a["energy"][key][part] + 1.0}))
    with pytest.raises(ValueError, match="does not close"):
        account(lambda a: a["energy"].update(gravity_j=a["energy"]["gravity_j"] - 1.0))

    def drift(a):                                                       # 20 J out of the damping and into the contacts: the sum still closes
        a["energy"]["normal_damping_j"]["walls"] -= 20.0
        a["energy"]["elastic_work_j"]["walls"] += 20.0
    with pytest.raises(ValueError, match="the time step leaves"):
        account(drift)
    with pytest.raises(ValueError, match="by size"):
        account(lambda a: a["energy"]["breakage_by_size"][0].update(elastic_j=0.0))
    with pytest.raises(ValueError, match="by size"):
        account(lambda a: a["energy"]["breakage_by_size"][0].update(n_events=45))
    with pytest.raises(ValueError, match="weakened contacts"):
        account(lambda a: a["energy"].update(siblings_j=0.5))
    for gone in (lambda a: a.pop("energy"), lambda a: a.update(energy={"enabled": False, "note": "none"})):
        with pytest.raises(ValueError, match="no energy account"):
            account(gone)


@needs_package
def test_adversarial_the_nine_runs_keep_the_account_and_the_stored_studies_keep_their_runs(monkeypatch):
    """DM-077: the package is asked for the account in the three cases and not in the case the stored studies ran, whose keys do not move; the
    key of a run that keeps it is not the key it had without it."""
    from crushdem.cases import barrios2020 as case

    asked = []

    def run_case(name, spec, seed, *a, **kw):
        asked.append((name.split("/")[0], kw.get("energy_account", False)))
        return {"attempts": [{"frames": None}], "final_attempt": 0}

    monkeypatch.setattr(case, "run_case", run_case)
    st = dataclasses.replace(points.DEFAULT_SETTINGS, frames=None)
    for name in (*points.CASES, points.STUDIED_CASE):
        runs.run_point(points.POINTS[0], st, name)
    assert asked == [(name, name != points.STUDIED_CASE) for name in (*points.CASES, points.STUDIED_CASE)]
    keys = {}
    for keeps in (True, False):
        with monkeypatch.context() as m:
            m.setattr(runs, "keeps_energy", lambda c, keeps=keeps: keeps)
            keys[keeps] = runs.run_key(points.POINTS[0], st, PRODUCT)
    assert keys[True] != keys[False] and runs.run_key(points.POINTS[0], st, PRODUCT) == keys[True]
    payload = {"case": points.STUDIED_CASE, "point": dataclasses.asdict(points.POINTS[0]), "settings": dataclasses.asdict(st),
               "package": runs.package_version(), "files": runs.package_digest()}                    # the key a studied case always had
    assert runs.run_key(points.POINTS[0], st, points.STUDIED_CASE) == hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@needs_package
def test_adversarial_the_cases_take_the_rolling_law_that_holds_and_the_document_says_which():
    """DM-076: the three cases are the package's settings with the rolling spring, each equal to the case of 0.21.000 in everything else, and
    the document states the law with the package's source; settings that state no law are said to use the constant torque."""
    from crushdem.cases import barrios2020 as case

    for name in points.CASES:
        new, old = case.SETTINGS[name], case.SETTINGS[name.removesuffix("_spring")]
        assert (new.rolling_law, old.rolling_law) == ("spring", None)
        apart = {f.name for f in dataclasses.fields(new) if getattr(new, f.name) != getattr(old, f.name)}
        assert apart == {"name", "role", "sources", "rolling_law"}, name
        assert document._rolling_model(old, old.describe()) == {"rolling_law": "directional", "rolling_law_source": None}
    doc = document.build(_fake_runs(), VERSION)
    for model in (doc["model"], doc["second_case"]["model"], doc["third_case"]["model"]):
        assert model["rolling_law"] == "spring" and "rolling" in model["rolling_law_source"]
