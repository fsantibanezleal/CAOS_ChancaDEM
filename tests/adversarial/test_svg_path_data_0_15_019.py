"""Template 0.15.019's figures.tsx draws its flow arrow with ``<path d="M2 8H29 M22 2L29 8L22 14"/>``: the path data begins
with the command ``M2``, which the internal-names guard read as the ladder id M2 of a product whose Method ladder has one
(CAOS_ChancaDEM#171, CAOS_PRODUCT_TEMPLATE#266). A string in the position of an SVG ``d`` attribute is geometry, never text
a reader sees; the same id anywhere a reader sees it still fails.

Product-agnostic: each test plants a throwaway tree with its own SDD ladder and runs the real guard."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from planting import guard, make_tree

NAMES_INPUTS = ("scripts/check_internal_names.py", "scripts/check_notebook_depth.py", "scripts/check_notebooks.py")
SDD = ("# SDD\n\n## Method ladder\n\n| id | tier | method | acceptance criterion | gate |\n|---|---|---|---|---|\n"
       "| M2 | classical | A method | It converges | `tests/test_a.py` |\n")
PAGE = "frontend/src/content/figures.tsx"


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
    '<svg viewBox="0 0 32 16"><path d="M2 8H29 M22 2L29 8L22 14" fill="none"/></svg>',
    "<path d={'M2 8H29'} />",
    "const arrow = <path d = \"M2 0L4 4\" />;",
])
def test_svg_path_data_that_starts_with_a_ladder_id_passes(tree, source):
    put(tree, PAGE, f"export const F = () => {source};\n")
    r = run(tree)
    assert r.returncode == 0, r.stdout


@pytest.mark.parametrize("source", [
    "<span>{'M2'}</span>",
    "const label = 'M2 against the survey';",
    "<path aria-label=\"M2 8H29\" d=\"M0 0\" />",
])
def test_adversarial_the_id_where_a_reader_sees_it_still_fails(tree, source):
    put(tree, PAGE, f"export const F = () => {source};\n")
    r = run(tree)
    assert r.returncode == 1 and "M2" in r.stdout, r.stdout
