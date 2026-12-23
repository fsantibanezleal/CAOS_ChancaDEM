"""scripts/ci_local.py reads the branch conditions of ci.yml as CI does (#190): a step or a job that CI runs on one branch only is
skipped on any other, and a step's `$GITHUB_ENV` lines reach the steps after it."""
from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
from itertools import takewhile
from pathlib import Path
from types import SimpleNamespace

import pytest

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


def test_adversarial_a_failed_step_is_named_as_it_ends_not_only_in_the_summary(monkeypatch, capfd, tmp_path):
    """A run cut by a time limit has no summary: the failed step has to be on the log before the next one starts (#199)."""
    if ci_local.find_bash() is None:
        pytest.skip("no bash on this machine")
    workflow = {"jobs": {"checks": {"steps": [{"name": "good", "run": "echo a"}, {"name": "bad", "run": "exit 3"}, {"name": "after", "run": "echo b"}]}}}
    monkeypatch.setitem(sys.modules, "yaml", SimpleNamespace(safe_load=lambda text: workflow))
    monkeypatch.setattr(ci_local, "ensure_venv", lambda: None)
    monkeypatch.setattr(ci_local, "current_branch", lambda: "task/x")
    monkeypatch.setattr(sys, "argv", ["ci_local.py"])
    assert ci_local.main() == 1
    out = capfd.readouterr().out
    assert out.index("FAILED (exit 3)") < out.index("=== checks: after") < out.index("--- ci_local summary")


def test_no_step_of_the_workflow_cuts_the_history_of_a_clone_that_has_the_commit(tmp_path):
    """`git fetch --depth` turns a complete clone shallow, and ci_local runs the steps in the developer's own clone (#199)."""
    text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    step = next(part for part in text.split("- name: ") if part.startswith("Did this push change a guard"))
    command = "\n".join(line[10:] for line in takewhile(lambda line: line.startswith(" " * 10), step.split("run: |", 1)[1].splitlines()[1:]))
    bash = ci_local.find_bash()
    if bash is None:
        pytest.skip("no bash on this machine")

    def git(*args: str, cwd: Path) -> str:
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()

    origin, clone = tmp_path / "origin", tmp_path / "clone"
    origin.mkdir()
    git("init", "-q", "-b", "develop", cwd=origin)
    for n in range(3):
        git("commit", "-q", "--allow-empty", "-m", str(n), cwd=origin)
    git("clone", "-q", origin.as_uri(), str(clone), cwd=tmp_path)
    before = git("rev-parse", "HEAD~1", cwd=clone)
    output = tmp_path / "out"
    output.write_text("", encoding="utf-8")
    script = re.sub(r"\$\{\{ github\.event_name \}\}", "push", command)
    env = {**os.environ, "BEFORE": before, "GITHUB_OUTPUT": output.as_posix()}
    ran = subprocess.run([bash, "-eo", "pipefail", "-c", script], cwd=clone, env=env, capture_output=True, text=True)
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert output.read_text(encoding="utf-8").strip() == "guards=false"
    assert git("rev-parse", "--is-shallow-repository", cwd=clone) == "false"
