"""The report's numbers on the chamber the paper draws (manuscripts/comminution-studio/figures/make_drawn_chamber.py): that its means, its account and its pairs are those of the runs that count, that a run made
in two halves is one run, and that the text cites no macro the generators do not write. Which runs count, and the geometry, are of the pipeline: tests/test_drawn_chamber.py."""
from __future__ import annotations

import importlib
import json
import math
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("matplotlib")
pytest.importorskip("crushdem.machines.jaw_drawn", reason="the drawn chamber is in crushdem 0.12.0 and later")

ROOT = Path(__file__).resolve().parents[1]
MANUSCRIPT = ROOT / "manuscripts" / "comminution-studio"
sys.path.insert(0, str(MANUSCRIPT / "figures"))
from test_drawn_chamber import planted_account, planted_least, planted_run, planted_runs  # noqa: E402

gen = importlib.import_module("make_drawn_chamber")
MACRO = re.compile(r"\\((?:dc|ts|le|stm)[A-Z][A-Za-z]*)")


@pytest.fixture
def made(tmp_path, monkeypatch):
    """Run the generator on a record in a temporary tree: the tables folder and the macros it wrote."""
    def _made(runs: list[dict]) -> tuple[Path, dict[str, str]]:
        tables, figures = tmp_path / "tables", tmp_path / "figures"
        figures.mkdir(exist_ok=True)
        (tmp_path / "runs.json").write_text(json.dumps(runs), encoding="utf-8")
        (tmp_path / "least.json").write_text(json.dumps(planted_least()), encoding="utf-8")
        monkeypatch.setattr(gen.mt, "OUT", tables)
        monkeypatch.setattr(gen, "HERE", figures)
        monkeypatch.setattr(gen, "RUNS", tmp_path / "runs.json")
        monkeypatch.setattr(gen, "LEAST", tmp_path / "least.json")
        gen.main()
        return tables, dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{(.*)\}", (tables / "numbers-drawn-chamber.tex").read_text(encoding="utf-8")))
    return _made


def test_a_mean_is_over_the_runs_that_count(made) -> None:
    tables, m = made(planted_runs())
    assert (m["dcMidMidT"], m["dcMidMidP"], m["dcMidFineP"]) == ("1.10", "1.20", "1.50")
    assert m["dcMidCoarseCount"] == "0" and "dcMidCoarseT" not in m                # three choked runs give no mean
    assert (m["dcFixedCoarseT"], m["dcFixedCoarseE"], m["dcFixedFineP"]) == ("1.20", "0.50", "1.40")
    assert m["dcEnergyCoarseNet"] == "750" and m["dcEnergyFineSliding"] == "60" and m["dcEnergyBreaksRatio"] == "1.00"
    assert (m["tsTableCoarseT"], m["tsTableCoarseE"], m["tsTableCoarseRefused"]) == ("2.00", "0.15", "10")
    text = (tables / "tab-drawn-means.tex").read_text(encoding="utf-8")
    assert text.count("no mean") == 2 and text.count("inside") == 3 and text.count("outside") == 4      # the choked feed and the one still to make have none


def test_adversarial_a_run_that_does_not_count_enters_no_mean_and_no_account(made) -> None:
    runs = [r for r in planted_runs() if not (r["set"] == "corrected" and r["feed_class"] == "63/52" and r["seed"] == 3)]
    _, m = made([*runs, planted_run("corrected", "63/52", 9.0, 9.0, seed=3, status="stalled", held=0.9, waiting=2.0, energy=planted_account(99999.0, 1.0))])
    assert (m["dcFixedCoarseCount"], m["dcFixedCoarseT"], m["dcEnergyCoarseNet"]) == ("2", "1.20", "750")


def test_adversarial_a_run_made_in_both_halves_of_the_third_set_is_one_run(made) -> None:
    """The energy account was kept in a second half of the set. One of its runs repeats a run of the first; counting both would give its seed twice the weight."""
    runs = planted_runs()
    twice, new = planted_run("account_before_correction", "63/52", 5.0, 5.0), planted_run("account_before_correction", "16/13.2", 0.7, 1.3, status="overlap_error")
    _, before = made(runs)
    _, m = made([*runs, twice, new])
    assert m["dcCoarseCoarseT"] == before["dcCoarseCoarseT"] == "1.20" and int(m["dcRuns"]) == int(before["dcRuns"]) + 1
    assert (before["dcStoppedByRim"], m["dcStoppedByRim"]) == ("No", "One")


def test_the_effect_of_the_correction_is_over_the_pairs_that_both_count(made) -> None:
    runs = planted_runs()
    _, m = made(runs)
    assert m["dcPairs"] == "two" and (m["dcPairT"], m["dcPairP"]) == ("1.00", f"{math.sqrt(1.25 / 1.3):.2f}")
    _, m = made([r if r["set"] != "friction_from_coarse_feed" else {**r, "status": "overlap_error"} for r in runs])
    assert m["dcPairs"] == "no" and "dcPairT" not in m


def test_adversarial_the_text_cites_no_macro_that_the_generators_do_not_write() -> None:
    """Of the committed text and tables: a feed whose runs stop counting loses its macros, and the text that cites them has to change with it."""
    tex = MANUSCRIPT / "tex"
    written = set()
    for name in ("numbers-drawn-chamber", "numbers-stroke-map"):
        written |= set(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}", (tex / "tables" / f"{name}.tex").read_text(encoding="utf-8")))
    cited = {m for p in tex.glob("s*.tex") for m in MACRO.findall(p.read_text(encoding="utf-8"))}
    ours = {m for m in cited if m.startswith(("dc", "ts", "stm")) or re.match(r"le(Ours|Gneiss|Median|Trees)", m)}
    assert ours and ours <= written, sorted(ours - written)
    assert not re.search(r"%% ?PENDING", "".join(p.read_text(encoding="utf-8") for p in tex.glob("s*.tex"))), "a paragraph is still owed"
