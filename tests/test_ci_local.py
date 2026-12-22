"""scripts/ci_local.py reads the branch conditions of ci.yml as CI does (#190): a step or a job that CI runs on one branch only is
skipped on any other, and a step's `$GITHUB_ENV` lines reach the steps after it."""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("ci_local", ROOT / "scripts" / "ci_local.py")
ci_local = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ci_local)

MAIN_ONLY = "github.ref == 'refs/heads/main' && (github.repository != 'fsantibanezleal/CAOS_PRODUCT_TEMPLATE' || vars.X == 'true')"


def test_a_main_only_conjunction_is_skipped_off_main_and_kept_on_main():
    assert ci_local.ref_gate(MAIN_ONLY, "task/187-release-0-20-000") == "skipped (runs on main only)"
    assert ci_local.ref_gate(MAIN_ONLY, "develop") == "skipped (runs on main only)"
    assert ci_local.ref_gate(MAIN_ONLY, "main") is None
    assert ci_local.ref_gate("${{ github.ref == 'refs/heads/main' }}", "develop") == "skipped (runs on main only)"
    assert ci_local.ref_gate("github.ref == 'refs/heads/develop'", "develop") is None


def test_adversarial_a_disjunction_an_output_gate_and_no_condition_are_not_ref_gates():
    # product-plants runs on a manual run OR on develop: the local run (a manual run by default) keeps it
    assert ci_local.ref_gate("github.event_name == 'workflow_dispatch' || github.ref == 'refs/heads/develop'", "task/x") is None
    assert ci_local.ref_gate("github.ref == 'refs/heads/main' || github.event_name == 'workflow_dispatch'", "task/x") is None
    assert ci_local.ref_gate("steps.changed.outputs.guards == 'true'", "task/x") is None
    assert ci_local.ref_gate("", "task/x") is None


def test_the_steps_carry_their_job_condition():
    workflow = {"jobs": {
        "checks": {"steps": [{"uses": "actions/checkout@v4"}, {"name": "a", "run": "echo a"},
                             {"name": "pages", "if": MAIN_ONLY, "run": "echo VITE_BASE=/ >> \"$GITHUB_ENV\""}]},
        "deploy": {"if": MAIN_ONLY, "steps": [{"name": "d", "run": "echo d"}]},
    }}
    rows = ci_local.steps(workflow, [])
    assert [(r[0], r[1], r[5], r[6]) for r in rows] == [("checks", "a", "", ""), ("checks", "pages", MAIN_ONLY, ""),
                                                        ("deploy", "d", "", MAIN_ONLY)]


def test_the_lines_a_step_writes_to_github_env_are_read_as_variables(tmp_path):
    env_file = tmp_path / "env"
    env_file.write_text("VITE_BASE=/\nB=x=y\nnot a pair\n", encoding="utf-8")
    assert ci_local.read_outputs(env_file) == {"VITE_BASE": "/", "B": "x=y"}
