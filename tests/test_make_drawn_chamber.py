"""The report's numbers on the chamber the paper draws (manuscripts/comminution-studio/figures/make_drawn_chamber.py): which runs count and by which reading, that a run made in two halves is one run, what
follows from the drawing for a sphere between the plates, and that the text cites no macro the generators do not write."""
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
gen = importlib.import_module("make_drawn_chamber")
SIEVES = ("4.75", "6.7", "9.5", "13.2")
MACRO = re.compile(r"\\((?:dc|ts|le|stm)[A-Z][A-Za-z]*)")


def _run(unit: str, feed: str, t: float, p: float, *, mu: float | None = 0.60, seed: int = 1, status: str = "complete", held: float = 0.0, waiting: float = 0.0, name: str = "drawn_chamber", throw: float = 0.010,
         passing: float = 80.0, energy: dict | None = None, wall_h: float = 5.0) -> dict:
    """One record of the runs, as wip/chancadem/unit-ge/collect.py writes them: a stopped run reads 0.7 of its figures over the whole run, because it waited."""
    whole = 1.0 if status == "complete" else 0.7
    chamber = "drawn_smooth" if name.endswith("smooth") else "drawn" if "drawn" in name else None
    return {"set": unit, "feed_class": feed, "seed": seed, "status": status, "strokes": 120, "held": 0 if status == "complete" else 3, "held_kg": held, "waiting_kg": waiting, "batch_kg": 6.0,
            "passed_kg": 6.0 - held - waiting, "breaks": 90, "refused": 10, "overlap_limit": 0.3, "wall_h": wall_h,
            "settings": {"name": name, "throw_m": throw, "friction_ore_steel": mu, "chamber": chamber, "breakage_law": "force_threshold_set" if "replacement" in name else "energy"},
            "reading": {"whole": {"T": t * whole, "P": p * whole}, "last_passage": {"T": t, "P": p}}, "product": {"P80_mm": 7.0, "passing": dict.fromkeys(SIEVES, passing)}, "energy_j_kg": energy}


def _account(net: float, breaks: float) -> dict:
    return {"net": net, "breaks": breaks, "rolling": 100.0, "sliding_plates": 40.0, "sliding_spheres": 20.0, "damping": 15.0, "returned": 40.0, "closure": 1e-9}


def _record() -> list[dict]:
    runs = [_run("published_model", f, t, 0.3, mu=None, name=name, throw=throw) for name, throw in (("published_replacement", 0.010), ("published_replacement_weak", 0.010), ("published_replacement", 0.0057),
                                                                                                     ("published_replacement_fig6a", 0.010)) for f, t in zip(gen.FEEDS, (2.0, 2.2, 1.8))]
    runs += [_run("paper_friction", f, 0.85, 1.36, mu=None, name=name) if f == "16/13.2" else _run("paper_friction", f, 0.0, 0.01, mu=None, name=name, status="stalled", held=1.2, waiting=4.8)
             for name in ("drawn_chamber", "drawn_chamber_smooth") for f in gen.FEEDS]
    runs += [_run("friction_from_middle_feed", "31.5/26.5", 0.9, 0.74, mu=0.30, name="published_replacement_drawn")]
    runs += [_run("friction_from_middle_feed", f, t, p, mu=0.32, seed=s) for f, t, p in (("31.5/26.5", 1.1, 1.2), ("16/13.2", 0.9, 1.5)) for s in (1, 2, 3)]
    runs += [_run("friction_from_middle_feed", "63/52", 0.2, 0.1, mu=0.32, seed=s, status="stalled", held=1.1, waiting=4.5) for s in (1, 2, 3)]
    runs += [_run("friction_from_coarse_feed", "63/52", 1.2, 0.6, seed=1), _run("friction_from_coarse_feed", "31.5/26.5", 1.0, 1.3, seed=1)]
    runs += [_run("corrected", f, t, p, seed=s, energy=_account(net, 550.0)) for f, t, p, net in (("63/52", 1.2, 0.6, 750.0), ("31.5/26.5", 1.0, 1.25, 800.0), ("16/13.2", 0.8, 1.4, 760.0)) for s in (1, 2, 3)]
    return runs


def _least() -> dict:
    laws = ("breakage forces of the paper", "impact tests of a gneiss")
    return {"least_energy": [{"law": law, "down_to_mm": x, "feed_class": f, "trees": 24, "j_kg": 400.0 + 10 * i, "se_j_kg": 5.0} for law in laws for x in (13.2, 7.5, 5.0) for i, f in enumerate(gen.FEEDS)],
            "median_fracture_energy": [{"law": law, "size_mm": x, "j_kg": 90.0} for law in laws for x in (57.5, 8.0)]}


@pytest.fixture
def made(tmp_path, monkeypatch):
    """Run the generator on a record in a temporary tree: the tables folder and the macros it wrote."""
    def _made(runs: list[dict]) -> tuple[Path, dict[str, str]]:
        tables, figures = tmp_path / "tables", tmp_path / "figures"
        figures.mkdir(exist_ok=True)
        (tmp_path / "runs.json").write_text(json.dumps(runs), encoding="utf-8")
        (tmp_path / "least.json").write_text(json.dumps(_least()), encoding="utf-8")
        monkeypatch.setattr(gen.mt, "OUT", tables)
        monkeypatch.setattr(gen, "HERE", figures)
        monkeypatch.setattr(gen, "RUNS", tmp_path / "runs.json")
        monkeypatch.setattr(gen, "LEAST", tmp_path / "least.json")
        gen.main()
        return tables, dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{(.*)\}", (tables / "numbers-drawn-chamber.tex").read_text(encoding="utf-8")))
    return _made


def test_the_drawing_gives_the_measures_of_the_text_and_the_friction_that_holds_a_sphere() -> None:
    """The printed numbers fix the two openings, the leans add to the angle, and a sphere rests where the plates stand at the angle the text states."""
    g = gen.geometry()
    assert g["open_deg"] == pytest.approx(32.2, abs=0.05) and g["closed_deg"] == pytest.approx(g["open_deg"] + g["turn_deg"])
    assert g["hold_open"] == pytest.approx(math.tan(math.radians(g["open_deg"] / 2))) and g["groove_open"] < g["hold_open"] < g["hold_closed"]
    assert g["gap_open"] < g["horizontal_open"] < 17.5 and g["gap_closed"] < g["horizontal_closed"] < 7.5      # the narrowest place is not the dimensioned one
    rest = {f: gen.resting_angle(g, d) for f, d in gen.MID_MM.items()}
    assert rest["63/52"][0] == pytest.approx(g["open_deg"], abs=0.3)               # above the knee the two faces are flat
    heights = [rest[f][1] for f in gen.FEEDS]
    assert heights == sorted(heights, reverse=True) and rest["16/13.2"][0] < rest["31.5/26.5"][0] <= rest["63/52"][0] + 0.3
    assert math.tan(math.radians(rest["16/13.2"][0] / 2)) < 0.20 < math.tan(math.radians(rest["31.5/26.5"][0] / 2))      # why only the fine feed runs with the paper's friction


def test_a_mean_is_over_the_runs_that_count(made) -> None:
    tables, m = made(_record())
    assert (m["dcMidMidT"], m["dcMidMidP"], m["dcMidFineP"]) == ("1.10", "1.20", "1.50")
    assert m["dcMidCoarseCount"] == "0" and "dcMidCoarseT" not in m                # three choked runs give no mean
    assert (m["dcFixedCoarseT"], m["dcFixedCoarseE"], m["dcFixedFineP"]) == ("1.20", "0.50", "1.40")
    assert m["dcEnergyCoarseNet"] == "750" and m["dcEnergyFineSliding"] == "60" and m["dcEnergyBreaksRatio"] == "1.00"
    assert (m["tsTableCoarseT"], m["tsTableCoarseE"], m["tsTableCoarseRefused"]) == ("2.00", "0.15", "10")
    text = (tables / "tab-drawn-means.tex").read_text(encoding="utf-8")
    assert text.count("no mean") == 1 and text.count("inside") == 2 and text.count("outside") == 6


def test_adversarial_a_stopped_run_is_read_to_its_last_passage_and_only_when_it_counts(made) -> None:
    """A run that stops with two percent held counts from the third set on, by its last passage; the same run of an earlier set, with four percent held, or with rock outside does not."""
    ok = _run("corrected", "63/52", 1.2, 0.6, status="stalled", held=0.12)
    assert gen.entry(ok) == "locked" and gen.ratios(ok)["T"] == 1.2 and gen.entry(_run("corrected", "63/52", 1.2, 0.6, status="stalled", held=0.05)) == "drained"
    for wrong in ({**ok, "set": "friction_from_middle_feed"}, _run("corrected", "63/52", 1.2, 0.6, status="stalled", held=0.24), _run("corrected", "63/52", 1.2, 0.6, status="stalled", held=0.12, waiting=0.2),
                  _run("corrected", "63/52", 1.2, 0.6, status="overlap_error")):
        assert gen.entry(wrong) is None and gen.ratios(wrong) is None
    runs = [r for r in _record() if not (r["set"] == "corrected" and r["feed_class"] == "63/52" and r["seed"] == 3)]
    _, m = made([*runs, _run("corrected", "63/52", 9.0, 9.0, seed=3, status="stalled", held=0.9, waiting=2.0, energy=_account(99999.0, 1.0))])
    assert (m["dcFixedCoarseCount"], m["dcFixedCoarseT"], m["dcEnergyCoarseNet"]) == ("2", "1.20", "750")


def test_adversarial_a_run_made_in_both_halves_of_the_third_set_is_one_run(made) -> None:
    """The energy account was kept in a second half of the set. One of its runs repeats a run of the first; counting both would give its seed twice the weight."""
    runs = _record()
    twice, new = _run("account_before_correction", "63/52", 5.0, 5.0), _run("account_before_correction", "16/13.2", 0.7, 1.3, status="overlap_error")
    _, before = made(runs)
    _, m = made([*runs, twice, new])
    assert m["dcCoarseCoarseT"] == before["dcCoarseCoarseT"] == "1.20" and int(m["dcRuns"]) == int(before["dcRuns"]) + 1
    assert (before["dcStoppedByRim"], m["dcStoppedByRim"]) == ("No", "One")


def test_the_effect_of_the_correction_is_over_the_pairs_that_both_count(made) -> None:
    runs = _record()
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
