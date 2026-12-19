"""The internal-names guard read JSX text only between two tags, so a text segment that ended at an expression's ``{`` or began
after its ``}`` was never scanned: the Benchmark's held-out paragraph showed the Method ladder ids M1 and M2 and the guard passed
(CAOS_ChancaDEM#177). The guard now reads the text beside an expression too; an arrow, a comparison and the code inside the
expression stay code.

Product-agnostic: each test plants a throwaway tree with its own SDD ladder and runs the real guard."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from planting import guard, make_tree

NAMES_INPUTS = ("scripts/check_internal_names.py", "scripts/check_notebook_depth.py", "scripts/check_notebooks.py")
SDD = ("# SDD\n\n## Method ladder\n\n| id | tier | method | acceptance criterion | gate |\n|---|---|---|---|---|\n"
       "| M2 | classical | A method | It converges | `tests/test_a.py` |\n")
PAGE = "frontend/src/content/page.tsx"


def put(repo: Path, rel: str, text: str) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    repo = make_tree(tmp_path / "repo", *NAMES_INPUTS)
    put(repo, "docs/design/SDD.md", SDD)
    put(repo, "README.md", "# Product\n\nThe Morrell model.\n")
    return repo


def run(repo: Path) -> subprocess.CompletedProcess:
    return guard(repo, "check_internal_names.py")


@pytest.mark.parametrize("source", [
    # the defect as found: text after a tag that runs into an expression
    "<p>\n  <Cite id=\"x\" />. The tables put a free-form fit (M2) on the same folds.\n  {ok ? <b>yes</b> : null}\n</p>",
    # text that starts after an expression and runs into a tag
    "<p>{value} percent against M2 on throughput.</p>",
    # a tier name beside an expression
    "<p>The state of the art {cite}</p>",
])
def test_adversarial_text_beside_an_expression_fails(tree, source):
    put(tree, PAGE, f"export const F = ({{ ok, value, cite }}) => (\n  {source}\n);\n")
    r = run(tree)
    assert r.returncode == 1, r.stdout


@pytest.mark.parametrize("source", [
    # the id inside the expression is code: a key access on the data
    "<p>{f(pred.M2[i])} percent</p>",
    # an arrow function whose body is a block
    "const g = (x: number) => { return x; };",
    # a comparison inside an expression, beside a tag
    "<p>{n < 3 ? 'few' : 'many'} surveys</p>",
    # the text beside an expression names the method by its name
    "<p>The free-form fit misses {value} percent.</p>",
])
def test_code_and_named_text_beside_an_expression_pass(tree, source):
    put(tree, PAGE, f"export const F = ({{ value, pred, f, i, n }}) => (\n  <div>{source}</div>\n);\n")
    r = run(tree)
    assert r.returncode == 0, r.stdout
