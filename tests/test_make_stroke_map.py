"""The report's numbers on the map of one stroke (manuscripts/comminution-studio/figures/make_stroke_map.py): the scores are the mean absolute logarithms of the record, the verdict is the rule's, and a method without
words stops the script."""
from __future__ import annotations

import importlib
import json
import math
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("matplotlib")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "manuscripts" / "comminution-studio" / "figures"))
gen = importlib.import_module("make_stroke_map")


def _record(of_the_map: float = 0.3) -> dict:
    run = {"feed": [31.5, 26.5], "css_ridges_mm": 4.0, "T": 1000.0, "E": 800.0, "P80": 7.0, "rows": 90000}
    return {"decision": {"libraries": [run, {**run, "T": 1000.0 * math.e ** 0.1}], "asked": [{"feed": [31.5, 26.5], "css_ridges_mm": 6.5, "T": 1200.0, "E": 600.0, "P80": 8.4}],
                         "errors": {gen.MAP: [[of_the_map, -of_the_map, 0.0], [-of_the_map, of_the_map, 0.0]], gen.UNCHANGED: [[0.3, 0.3, 0.3]] * 2, "laws, Kick": [[0.0, 0.03, 0.24], [0.02, 0.03, 0.18]]}},
            "settings": {"settings": [{"css_mm": x, "T": 900.0, "E": 700.0 + x, "P80": 8.0, "P80_spheres": 8.3 - 0.1 * i} for i, x in enumerate((7.5, 10.0, 12.5, 15.0))]}}


@pytest.fixture
def made(tmp_path, monkeypatch):
    def _made(doc: dict) -> tuple[str, dict[str, str]]:
        (tmp_path / "map.json").write_text(json.dumps(doc), encoding="utf-8")
        monkeypatch.setattr(gen.mt, "OUT", tmp_path / "tables")
        monkeypatch.setattr(gen, "HERE", tmp_path)
        monkeypatch.setattr(gen, "DATA", tmp_path / "map.json")
        gen.main()
        read = {n: (tmp_path / "tables" / f"{n}.tex").read_text(encoding="utf-8") for n in ("tab-stroke-map", "numbers-stroke-map")}
        return read["tab-stroke-map"], dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{(.*)\}", read["numbers-stroke-map"]))
    return _made


def test_the_scores_are_the_mean_absolute_logarithms_and_the_best_method_comes_first(made) -> None:
    table, m = made(_record())
    assert (m["stmScore"], m["stmUnchanged"], m["stmBest"]) == ("0.200", "0.300", f"{(0.01 + 0.03 + 0.21) / 3:.3f}")      # an error of one sign and one of the other do not cancel
    assert (m["stmBestT"], m["stmBestE"], m["stmBestP"]) == ("0.010", "0.030", "0.210") and m["stmRank"] == "two" and m["stmMethods"] == "three"
    order = [table.index(gen.WORDS[k]) for k in ("laws, Kick", gen.MAP, gen.UNCHANGED)]
    assert order == sorted(order)
    assert (m["stmChangeT"], m["stmChangeE"], m["stmChangeP"]) == (f"{100 * (1.2 / math.exp(0.05) - 1):.0f}", "25", "20") and (m["stmSweepPLow"], m["stmSweepPHigh"]) == ("8.0", "8.3")


def test_adversarial_the_verdict_is_the_rules_and_a_tie_is_no_win(made) -> None:
    assert made(_record())[1]["stmVerdict"] == "dropped"
    assert made(_record(0.05))[1]["stmVerdict"] == "kept"
    tie = _record()
    tie["decision"]["errors"] = {k: tie["decision"]["errors"][gen.MAP] for k in (gen.MAP, "laws, Kick")} | {gen.UNCHANGED: tie["decision"]["errors"][gen.UNCHANGED]}
    assert made(tie)[1]["stmVerdict"] == "dropped"


def test_adversarial_a_method_without_words_stops_the_script(made) -> None:
    doc = _record()
    doc["decision"]["errors"]["a law nobody named"] = [[0.0, 0.0, 0.0]] * 2
    with pytest.raises(AssertionError, match="a law nobody named"):
        made(doc)
