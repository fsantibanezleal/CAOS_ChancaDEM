"""The runs of the laboratory jaw in the chamber its paper draws (data-pipeline/pipeline/dem/drawn_chamber.py, DM-080 and DM-081): the compact record of a raw run, which runs count and by which
figures, the means and the result at a fitted friction, the drawn geometry, and the two commands. ``planted_runs`` and ``planted_least`` are also the record of the tests of the report's
generator and of the contract."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data-pipeline"))

from pipeline import __version__  # noqa: E402
from pipeline.core import readiness  # noqa: E402
from pipeline.dem import drawn_chamber as dc  # noqa: E402

needs_package = pytest.importorskip("crushdem.machines.jaw_drawn", reason="the drawn chamber is in crushdem 0.12.0 and later")


def planted_run(name: str, feed: str, t: float, p: float, *, mu: float | None = 0.60, seed: int = 1, status: str = "complete", held: float = 0.0, waiting: float = 0.0, case: str = "drawn_chamber",
                throw: float = 0.010, passing: float = 80.0, energy: dict | None = None, wall_h: float = 5.0) -> dict:
    """One record as ``compact`` writes it: a run that stopped has waited, and over its whole life reads 0.7 of what it gives to its last passage."""
    whole = 1.0 if status == "complete" else 0.7
    chamber = "drawn_smooth" if case.endswith("smooth") else "drawn" if "drawn" in case else None
    return {"set": name, "file": f"single_particle-{feed.replace('/', '-')}-{case}-{mu}-{seed}.json", "feed_class": feed, "seed": seed, "status": status, "strokes": 120, "held": 0 if status == "complete" else 3,
            "held_kg": held, "waiting_kg": waiting, "batch_kg": 6.0, "passed_kg": 6.0 - held - waiting, "breaks": 90, "refused": 10, "overlap_limit": 0.3, "wall_h": wall_h,
            "settings": {"name": case, "throw_m": throw, "friction_ore_steel": mu, "chamber": chamber, "breakage_law": "force_threshold_set" if "replacement" in case else "energy"},
            "reading": {"whole": {"stroke": 120, "T": t * whole, "P": p * whole}, "last_passage": {"stroke": 120 if status == "complete" else 84, "T": t, "P": p}},
            "product": {"P80_mm": 7.0, "passing": {f"{s:g}": passing for s in dc.SIEVES_MM}}, "energy_j_kg": energy}


def planted_account(net: float, breaks: float) -> dict:
    return {"net": net, "breaks": breaks, "rolling": 100.0, "sliding_plates": 40.0, "sliding_spheres": 20.0, "damping": 15.0, "returned": 40.0, "closure": 1e-9}


def planted_runs() -> list[dict]:
    """A study of every kind of run: the paper's model in the flat chamber, its friction in the drawn one, and the two fitted frictions, the last with three seeds of each feed and their accounts."""
    runs = [planted_run("published_model", f, t, 0.3, mu=None, case=case, throw=throw)
            for case, throw in (("published_replacement", 0.010), ("published_replacement_weak", 0.010), ("published_replacement", 0.0057), ("published_replacement_fig6a", 0.010))
            for f, t in zip(dc.FEEDS, (2.0, 2.2, 1.8))]
    runs += [planted_run("paper_friction", f, 0.85, 1.36, mu=None, case=case) if f == "16/13.2" else planted_run("paper_friction", f, 0.01, 0.01, mu=None, case=case, status="stalled", held=1.2, waiting=4.7)
             for case in ("drawn_chamber", "drawn_chamber_smooth") for f in dc.FEEDS]
    runs += [planted_run("friction_from_middle_feed", "31.5/26.5", 0.9, 0.74, mu=0.30, case="published_replacement_drawn")]
    runs += [planted_run("friction_from_middle_feed", f, t, p, mu=0.32, seed=s) for f, t, p in (("31.5/26.5", 1.1, 1.2), ("16/13.2", 0.9, 1.5)) for s in (1, 2, 3)]
    runs += [planted_run("friction_from_middle_feed", "63/52", 0.2, 0.1, mu=0.32, seed=s, status="stalled", held=1.1, waiting=4.5) for s in (1, 2, 3)]
    runs += [planted_run("friction_from_coarse_feed", "63/52", 1.2, 0.6, seed=1), planted_run("friction_from_coarse_feed", "31.5/26.5", 1.0, 1.3, seed=1)]
    runs += [planted_run("corrected", f, t, p, seed=s, energy=planted_account(net, 550.0))
             for f, t, p, net in (("63/52", 1.2, 0.6, 750.0), ("31.5/26.5", 1.0, 1.25, 800.0), ("16/13.2", 0.8, 1.4, 760.0)) for s in (1, 2, 3)]
    return runs


def planted_least() -> dict:
    laws = ("breakage forces of the paper", "impact tests of a gneiss")
    return {"package": "planted", "least_energy": [{"law": law, "down_to_mm": x, "feed_class": f, "trees": 24, "j_kg": 400.0 + 10 * i, "se_j_kg": 5.0} for law in laws for x in (13.2, 7.5, 5.0) for i, f in enumerate(dc.FEEDS)],
            "median_fracture_energy": [{"law": law, "size_mm": x, "j_kg": 90.0} for law in laws for x in (57.5, 8.0)],
            "with_harder_blows": [{"law": law, "down_to_mm": 7.5, "feed_class": f, "over_needed": over, "trees": 24, "j_kg": 400.0 * over ** 0.5, "se_j_kg": 5.0} for law in laws for f in dc.FEEDS for over in (1.0, 1.5, 3.0)]}


def planted_folder(folder: Path, runs: list[dict] | None = None) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / dc.RUNS_NAME).write_text(json.dumps(planted_runs() if runs is None else runs), encoding="utf-8")
    (folder / dc.LEAST_NAME).write_text(json.dumps(planted_least()), encoding="utf-8")
    return folder


class _Measured:
    throughput_kg_h, net_power_kw = 1000.0, 0.2


def _raw(folder: Path, name: str = "single_particle-63-52-abc", *, status: str = "stalled", strokes: int = 100, last: int = 60, energy: bool = True) -> Path:
    """A raw record as the package stores it: 0.0995 kg and 400 W in each stroke up to ``last``, then only waiting."""
    series = [{"t_s": (i + 1) / 6.0, "passed_kg": 0.0995 * min(i + 1, last), "swing_plate_w": 400.0 if i < last else 0.0, "n_hold": 2, "hold_up_kg": 0.03, "pending_kg": 0.0} for i in range(strokes)]
    both = {"spheres": 30.0, "walls": 10.0}
    account = {"walls_j": {"given": 5000.0, "returned": -200.0}, "breakage_j": {"elastic": 3000.0}, "rolling_j": both, "tangential_j": both, "normal_damping_j": both, "residual_j": 0.48}
    attempt = {"status": status, "feed_class": "63/52", "series": series, "strokes": strokes, "steps": 10, "max_overlap_reached": 0.2, "max_overlap_fraction": 0.3, "settings": {"name": "drawn_chamber", "other": 1},
               "breakage": {"n_events": 90, "n_deferred_placement": 7, "n_deferred_cap": 3}, "product": {"sizes_m": [0.004, 0.008, 0.016], "cum_mass_passing": [1.0, 3.0, 4.0]}}
    record = {"seed": 1, "mass_requested_kg": 6.0, "final_attempt": 0, "attempts": [{**attempt, "energy": account} if energy else attempt]}
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.json").write_text(json.dumps({"record": record}), encoding="utf-8")
    (folder / f"{name}.wall.json").write_text(json.dumps({"wall_s": 7200.0}), encoding="utf-8")
    return folder


def test_adversarial_a_raw_record_becomes_one_compact_row_over_the_whole_run_and_to_its_last_passage(tmp_path) -> None:
    row, = dc.collect([("corrected", _raw(tmp_path))], measured_for=lambda feed: _Measured())
    assert (row["set"], row["file"], row["status"], row["strokes"], row["held"], row["refused"], row["wall_h"]) == ("corrected", "single_particle-63-52-abc.json", "stalled", 100, 2, 10, 2.0)
    whole, last = row["reading"]["whole"], row["reading"]["last_passage"]
    assert last["stroke"] == 60 and last["throughput_kg_h"] == pytest.approx(3600 * 5.97 / 10.0) and last["net_power_kw"] == pytest.approx(0.4) and last["T"] == pytest.approx(2.1492) and last["P"] == pytest.approx(2.0)
    assert whole["T"] == pytest.approx(0.6 * last["T"]) and whole["P"] == pytest.approx(0.6 * last["P"])
    e = row["energy_j_kg"]                          # over the 5.97 kg that passed
    assert e["net"] == pytest.approx(4800 / 5.97) and e["returned"] == pytest.approx(200 / 5.97) and e["rolling"] == pytest.approx(40 / 5.97) and e["sliding_plates"] == pytest.approx(10 / 5.97)
    assert e["closure"] == pytest.approx(1e-4)
    assert row["product"]["passing"]["8"] == pytest.approx(75.0) and 8.0 < row["product"]["P80_mm"] < 16.0
    assert "other" not in row["settings"] and row["settings"]["chamber"] is None


def test_adversarial_collecting_refuses_a_set_it_does_not_know_and_an_empty_folder(tmp_path) -> None:
    with pytest.raises(ValueError, match="is not a set of the study"):
        dc.collect([("a_set", _raw(tmp_path / "a"))], measured_for=lambda feed: _Measured())
    (tmp_path / "empty").mkdir()
    with pytest.raises(ValueError, match="no stored run in the folder of corrected"):
        dc.collect([("corrected", tmp_path / "empty")], measured_for=lambda feed: _Measured())
    assert dc.collect([("corrected", _raw(tmp_path / "b", strokes=0, last=0))], measured_for=lambda feed: _Measured()) == []      # a run that made no stroke says nothing


def test_adversarial_a_stopped_run_counts_only_by_its_shares_and_only_from_the_third_set_on() -> None:
    def run(**kw):
        return planted_run("corrected", "63/52", 1.2, 0.6, **{"status": "stalled", **kw})
    ok = run(held=0.12)                             # two percent of the batch held, nothing outside
    assert dc.entry(ok) == "locked" and dc.ratios(ok)["T"] == 1.2 and dc.entry(run(held=0.05)) == "drained" and dc.ended(ok) == "locked"
    for wrong, words in (({**ok, "set": "friction_from_middle_feed"}, "choked"), (run(held=0.24), "choked"), (run(held=0.12, waiting=0.2), "choked"), (run(status="overlap_error"), "overlap limit")):
        assert dc.entry(wrong) is None and dc.ratios(wrong) is None and dc.ended(wrong) == words
    assert dc.ratios(run(status="complete"))["T"] == 1.2


def test_adversarial_the_second_half_of_the_third_set_joins_it_and_a_run_made_twice_is_one_run(tmp_path) -> None:
    runs = [*planted_runs(), planted_run("account_before_correction", "63/52", 5.0, 5.0), planted_run("account_before_correction", "16/13.2", 0.7, 1.3)]
    planted_folder(tmp_path, runs)
    third = [r for r in dc.load(tmp_path / dc.RUNS_NAME) if r["set"] == "friction_from_coarse_feed"]
    assert [(r["feed_class"], r["reading"]["whole"]["T"]) for r in third] == [("63/52", 1.2), ("31.5/26.5", 1.0), ("16/13.2", 0.7)]


def test_a_mean_is_geometric_over_the_runs_that_count_and_a_feed_of_choked_runs_has_none() -> None:
    of = dc.measured()
    runs = [r for r in planted_runs() if not (r["set"] == "corrected" and r["feed_class"] == "63/52")]
    runs += [planted_run("corrected", "63/52", 1.0, 0.9, seed=1), planted_run("corrected", "63/52", 1.44, 0.4, seed=2), planted_run("corrected", "63/52", 9.0, 9.0, seed=3, status="stalled", held=0.9, waiting=2.0)]
    at = {(r["set"], r["feed"]): r for r in dc.means(runs, of)}
    coarse = at["corrected", "63/52"]
    assert (coarse["runs"], coarse["counted"], coarse["T"], coarse["P"]) == (3, 2, pytest.approx(1.2), pytest.approx(0.6)) and coarse["inside"] is False      # by its power
    none = at["friction_from_middle_feed", "63/52"]
    assert (none["runs"], none["counted"]) == (3, 0) and "T" not in none and "inside" not in none
    assert at["friction_from_coarse_feed", "16/13.2"]["runs"] == 0


@pytest.mark.parametrize("rows, expected", [
    ([(3, 3, True)] * 3, "inside"), ([(3, 2, True)] * 3, "inside"), ([(3, 3, True), (3, 3, False), (3, 3, True)], "outside"), ([(3, 0, None), (3, 3, True), (3, 3, True)], "outside"),
    ([(2, 2, True), (3, 3, True), (3, 3, True)], "pending"), ([(1, 1, False), (3, 3, True), (3, 3, True)], "pending"), ([(1, 1, True), (3, 3, False), (3, 3, True)], "outside"), ([(3, 2, False), (3, 3, True), (3, 3, True)], "outside")])
def test_the_result_at_a_friction_is_inside_only_with_every_feed_made_and_inside(rows, expected) -> None:
    assert dc.result([{"runs": n, "counted": k, **({} if ok is None else {"T": 1.0, "inside": ok})} for n, k, ok in rows]) == expected


def test_adversarial_the_energy_is_the_mean_over_the_corrected_runs_that_count() -> None:
    runs = [*planted_runs(), planted_run("corrected", "63/52", 1.0, 1.0, seed=4, status="stalled", held=0.9, waiting=2.0, energy=planted_account(99999.0, 1.0)),
            planted_run("corrected", "31.5/26.5", 1.0, 1.0, mu=0.35, energy=planted_account(5000.0, 1.0))]                # a choked run and the control at another friction
    e = dc.energies(runs)
    assert (e["63/52"]["n"], e["63/52"]["net"], e["63/52"]["sliding"], e["31.5/26.5"]["net"]) == (3, pytest.approx(750.0), pytest.approx(60.0), pytest.approx(800.0))


def test_the_drawing_gives_the_measures_of_the_paper_and_the_friction_that_holds_a_sphere() -> None:
    """The printed numbers fix the two openings, the leans add to the angle, and a sphere rests where the plates stand at the angle the friction must hold."""
    g = dc.geometry()
    assert g["open_deg"] == pytest.approx(32.2, abs=0.05) and g["closed_deg"] == pytest.approx(g["open_deg"] + g["turn_deg"])
    assert g["hold_open"] == pytest.approx(math.tan(math.radians(g["open_deg"] / 2))) and g["groove_open"] < g["hold_open"] < g["hold_closed"]
    assert g["gap_open"] < g["horizontal_open"] < 17.5 and g["gap_closed"] < g["horizontal_closed"] < 7.5      # the narrowest place is not the dimensioned one
    rest = {f: dc.resting(g, d) for f, d in dc.MIDDLE_MM.items()}
    assert rest["63/52"]["angle_deg"] == pytest.approx(g["open_deg"], abs=0.3)               # above the knee the two faces are flat
    heights = [rest[f]["z_mm"] for f in dc.FEEDS]
    assert heights == sorted(heights, reverse=True) and rest["16/13.2"]["angle_deg"] < rest["31.5/26.5"]["angle_deg"] <= rest["63/52"]["angle_deg"] + 0.3
    assert rest["16/13.2"]["holding_friction"] < 0.20 < rest["31.5/26.5"]["holding_friction"]      # why only the fine feed runs with the friction of the paper


def test_the_outlines_are_the_two_chambers_on_one_scale() -> None:
    g = dc.geometry()
    lines = dc.outlines(g)
    flat, drawn = lines["flat"], lines["drawn"]
    assert flat["swing_open"][0] == flat["swing_closed"][0]                                    # the flat plate turns about its upper edge
    assert flat["swing_closed"][-1] == [7.5, 0.0] and flat["swing_open"][-1][0] == pytest.approx(17.5, abs=0.2)
    (x1, z1), (x0, z0) = flat["swing_closed"]
    assert math.degrees(math.atan((x1 - x0) / (z1 - z0))) == pytest.approx(20.0, abs=0.01)
    top, knee = drawn["swing_open"][0], drawn["swing_open"][1]
    assert math.dist(top, knee) == pytest.approx(135.0, abs=1.0) and len(drawn["swing_open"]) == len(drawn["swing_closed"]) == 15
    fixed_top, fixed_foot = drawn["fixed"]
    assert fixed_foot == [0.0, 0.0] and math.degrees(math.atan(-fixed_top[0] / fixed_top[1])) == pytest.approx(14.3, abs=0.05)


def test_adversarial_the_command_writes_the_document_from_the_committed_files_and_refuses_when_one_is_absent(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(dc, "FOLDER", planted_folder(tmp_path / "examples"))
    out = tmp_path / "out"
    assert dc.main(["--output", str(out)]) == 0
    doc = json.loads((out / dc.DOCUMENT_REL).read_text(encoding="utf-8"))
    assert doc["schema"] == dc.SCHEMA and doc["engine_version"] == __version__ and len(doc["runs"]) == len(planted_runs())
    assert [x["result"] for x in doc["fitted"]] == ["outside", "pending", "outside"] and "friction 0.32 outside" in capsys.readouterr().out
    (tmp_path / "examples" / dc.LEAST_NAME).unlink()
    assert dc.main(["--output", str(tmp_path / "second")]) == 3
    assert not (tmp_path / "second").exists() and "is absent: nothing written" in capsys.readouterr().err


def test_the_command_collects_the_sets_it_is_given(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(dc, "FOLDER", tmp_path / "examples")
    monkeypatch.setattr(dc.collect, "__defaults__", (lambda feed: _Measured(),))
    assert dc.main(["--collect", f"corrected={_raw(tmp_path / 'raw')}"]) == 0
    assert [r["set"] for r in json.loads((tmp_path / "examples" / dc.RUNS_NAME).read_text(encoding="utf-8"))] == ["corrected"] and "1 runs in 1 sets" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="is not a set of the study"):
        dc.main(["--collect", f"corected={tmp_path / 'raw'}"])
    with pytest.raises(SystemExit):
        dc.main(["--collect", f"corrected={tmp_path / 'raw'}", "--output", str(tmp_path)])


def test_adversarial_the_row_is_missing_without_the_document_and_stale_when_another_version_built_it(tmp_path) -> None:
    def row(name: str, content: str | None = None) -> dict:
        derived = tmp_path / name
        (derived / "dem").mkdir(parents=True)
        if content is not None:
            (derived / dc.DOCUMENT_REL).write_text(content, encoding="utf-8")
        doc = readiness.compute(repo_root=dc.REPO, derived_root=derived, models_dir=derived / "models")
        return next(e for e in doc["contracts"] if e["id"] == "dem-drawn-chamber")

    for name, content in (("absent", None), ("unreadable", "not json")):
        got = row(name, content)
        assert (got["state"], got["provenance"], got["reason"]) == ("missing", None, {"en": "The runs in the drawn chamber were not built in this build.", "es": "Las corridas en la cámara dibujada no se generaron en esta versión."})
    assert row("current", json.dumps({"engine_version": __version__}))["state"] == "available"
    old = row("old", json.dumps({"engine_version": "0.0.001"}))
    assert old["state"] == "stale" and "0.0.001" in old["reason"]["en"]


def test_the_release_generation_builds_the_document_last_from_committed_files() -> None:
    config = json.loads((dc.REPO / "scripts" / "local" / "workflow.json").read_text(encoding="utf-8"))
    assert config["generation"][-1] == {"script": "data-pipeline/run.py", "args": ["drawn-chamber", "--output", "{derived}"]}
    assert {f"data/examples/drawn-chamber/{n}" for n in (dc.RUNS_NAME, dc.LEAST_NAME)} <= set(config["stage_inputs"]) and all((dc.FOLDER / n).is_file() for n in (dc.RUNS_NAME, dc.LEAST_NAME))


def test_adversarial_the_committed_record_holds_every_set_and_builds_the_committed_document() -> None:
    """What a release does: from the repository alone, with no raw record at hand."""
    runs = dc.load()
    assert {r["set"] for r in runs} == set(dc.SETS)
    doc = dc.build(__version__)
    committed = Path(dc.REPO / "data" / "derived" / dc.DOCUMENT_REL)
    if committed.is_file():
        assert {**json.loads(committed.read_text(encoding="utf-8")), "engine_version": "", "crushdem": ""} == {**json.loads(json.dumps(doc)), "engine_version": "", "crushdem": ""}
