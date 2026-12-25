"""The product size of the runs of a history matching (pipeline/dem/hm_products.py, DM-069) and its reading in the technical report
(manuscripts/comminution-studio/figures/make_run_products.py). The runs folder is the committed waves of the seven-parameter study with a
planted record for each run."""
from __future__ import annotations

import importlib
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "data-pipeline"))
sys.path.insert(0, str(ROOT / "manuscripts" / "comminution-studio" / "figures"))

from pipeline.dem import history_match as hm  # noqa: E402
from pipeline.dem import hm_products as pr  # noqa: E402
from pipeline.dem import points as P  # noqa: E402
from pipeline.dem import runs as R  # noqa: E402

WAVES = ROOT / "data" / "examples" / "history-match"
SIEVES = {4.75: 50.0, 6.7: 75.0, 9.5: 94.0, 13.2: 100.0}
gen = importlib.import_module("make_run_products")


def _record(below: float) -> dict:
    """A record whose product passes ``below`` points less than the measured curve at every sieve, with the rows the package writes: an
    interpolated sieve and one the simulation does not resolve come with them."""
    rows = [{"size_mm": 3.4, "paper_passing_pct": 36.0, "simulated_passing_pct": None, "paper_value": "digitised, Fig. 7a p. 7"},
            {"size_mm": 4.0, "paper_passing_pct": 41.0, "simulated_passing_pct": 0.0, "paper_value": "interpolated between the 3.4 and 4.75 mm sieves"}]
    rows += [{"size_mm": s, "paper_passing_pct": y, "simulated_passing_pct": y - below, "paper_value": "digitised, Fig. 7a p. 7"} for s, y in SIEVES.items()]
    return {"attempts": [{"verdict": {"product": {"rows": [{**rows[2], "simulated_passing_pct": 99.0}]}}}, {"verdict": {"product": {"rows": rows}}}],
            "final_attempt": 1}


def _plant(folder: Path, records) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for f in WAVES.glob("wave-*.json"):
        shutil.copyfile(f, folder / f.name)
        doc = json.loads(f.read_text(encoding="utf-8"))
        point = hm.point_for(doc["feed_class"])
        for r in doc["runs"]:
            js = R._paths(folder, point, r["key"], P.STUDIED_CASE)[0]
            js.write_text(json.dumps({"key": r["key"], "case": P.STUDIED_CASE, "point": point.id, "record": records(doc, r), "frames_meta": None}),
                          encoding="utf-8")
    return folder


@pytest.fixture
def folder(tmp_path):
    return _plant(tmp_path / "runs", lambda doc, r: _record(30.0))


def test_the_command_states_every_run_of_the_study_at_the_resolved_measured_sieves(folder, capsys):
    assert hm.main(["--products", "--runs", str(folder)]) == 0
    doc = json.loads((folder / pr.NAME).read_text(encoding="utf-8"))
    assert [(w["wave"], w["feed_class"]) for w in doc["waves"]] == [(1, "63/52"), (2, "63/52"), (3, "63/52"), (4, "63/52"), (4, "31.5/26.5"), (4, "16/13.2")]
    for w in doc["waves"]:
        src = json.loads((folder / w["file"]).read_text(encoding="utf-8"))
        assert [(r["id"], r["key"], r["emulator_entry"]) for r in w["runs"]] == [(r["id"], r["key"], r["emulator_entry"]) for r in src["runs"]]
    rows = doc["waves"][0]["runs"][0]["passing"]                       # of the final attempt: no unresolved and no interpolated sieve
    assert [(r["size_mm"], r["measured_pct"], r["simulated_pct"]) for r in rows] == [(s, y, y - 30.0) for s, y in SIEVES.items()]
    assert pr.worst_gap(rows) == (30.0, 4.75) and "54 of 54 runs in 6 waves" in capsys.readouterr().out


def test_adversarial_a_run_that_passed_nothing_keeps_its_row_without_a_product(tmp_path):
    f = _plant(tmp_path / "runs", lambda doc, r: {"attempts": [{"verdict": {}}], "final_attempt": 0} if r["id"].endswith("p0") else _record(10.0))
    runs = [r for w in pr.build(f, hm.parameter_space())["waves"] for r in w["runs"]]
    assert len(runs) == 54 and [r["passing"] is None for r in runs] == [r["id"].endswith("p0") for r in runs]


def test_adversarial_a_missing_record_an_open_wave_and_an_empty_folder_are_refused_and_nothing_is_written(folder, tmp_path):
    space = hm.parameter_space()
    wave = json.loads((folder / "wave-02.json").read_text(encoding="utf-8"))
    record = R._paths(folder, hm.point_for("63/52"), wave["runs"][3]["key"], P.STUDIED_CASE)[0]
    kept = record.read_text(encoding="utf-8")
    record.unlink()
    with pytest.raises(ValueError, match="record of w02-p3 is not in the folder"):
        pr.build(folder, space)
    record.write_text(kept, encoding="utf-8")
    (folder / "wave-02.json").write_text(json.dumps({**wave, "status": "designed"}), encoding="utf-8")
    with pytest.raises(ValueError, match="not analysed"):
        pr.build(folder, space)
    with pytest.raises(ValueError, match="no wave file"):
        pr.build(tmp_path, space)
    with pytest.raises(SystemExit):
        hm.main(["--products", "--runs", str(folder)])
    assert not (folder / pr.NAME).exists()


@pytest.mark.parametrize("extra", [["--document"], ["--wave", "2"], ["--output", "x"], ["--design-only"]])
def test_adversarial_products_takes_no_other_action(folder, extra):
    with pytest.raises(SystemExit) as e:
        hm.main(["--products", "--runs", str(folder), *extra])
    assert e.value.code == 2 and not (folder / pr.NAME).exists()


@pytest.fixture
def report(tmp_path, monkeypatch):
    """The generator run on two planted studies: the first 30 points below the measured curve, the second 40, its first run 12."""
    a = _plant(tmp_path / "a", lambda doc, r: _record(30.0))
    b = _plant(tmp_path / "b", lambda doc, r: _record(12.0 if r["id"] == "w01-p0" else 40.0))
    for f in (a, b):
        hm.main(["--products", "--runs", str(f)])
    (tmp_path / "figures").mkdir()
    monkeypatch.setattr(gen, "STUDIES", dict(zip(gen.STUDIES, (a, b))))
    monkeypatch.setattr(gen, "HERE", tmp_path / "figures")
    monkeypatch.setattr(gen.mt, "OUT", tmp_path / "tables")

    def _run() -> dict[str, str]:
        gen.main()
        f = tmp_path / "tables" / "numbers-run-products.tex"
        return dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{(.*)\}", f.read_text(encoding="utf-8"))) if f.exists() else {}
    return _run, a, b, tmp_path


def test_the_report_counts_the_runs_that_completed_or_drained_and_states_their_gaps(report):
    run, a, _, tmp = report
    m = run()
    entries = [r["emulator_entry"] for f in WAVES.glob("wave-*.json") for r in json.loads(f.read_text(encoding="utf-8"))["runs"]]
    n = sum(e in ("complete", "drained") for e in entries)
    assert int(m["hmpRuns"]) == 2 * n < 2 * len(entries)                               # a choked run is not a product of the batch
    assert (int(m["hmpAll"]), int(m["hmpUnread"])) == (2 * len(entries), 2 * (len(entries) - n))     # and the text says how many were left out
    assert (m["hmpGapMin"], m["hmpGapMax"], m["hmpFiner"]) == ("12", "40", "none")
    assert (m["hmpMeasSixCoarse"], m["hmpSimSixMaxCoarse"], m["hmpGapMinMid"]) == ("75", "63", "30")
    # what the smaller throw alone does is read from the committed particle document, at the same two sieves
    points = {p["feed_class"]: p for p in json.loads((ROOT / "data/derived/dem/jaw-lab.json").read_text(encoding="utf-8"))["points"]}
    for feed, stem in (("63/52", "Coarse"), ("31.5/26.5", "Mid"), ("16/13.2", "Fine")):
        for what, block in (("Case", "simulation"), ("Second", "second_case")):
            curve = dict(zip(points[feed][block]["product"]["sieves_mm"], points[feed][block]["product"]["passing_pct"], strict=True))
            assert (m[f"hmp{what}Six{stem}"], m[f"hmp{what}Top{stem}"]) == (f"{curve[6.7]:.0f}", f"{curve[13.2]:.0f}")
    assert (tmp / "figures" / "fig-hm-product.pdf").stat().st_size > 5000 and (tmp / "tables" / "tab-hm-product.tex").read_text(encoding="utf-8").count("seven-parameter") == 3


def test_the_runs_said_to_match_are_the_ones_the_rules_accept(report):
    run, *_ = report
    m = run()
    doc = json.loads((ROOT / "data" / "derived" / "dem" / "history-match.json").read_text(encoding="utf-8"))
    for feed, stem in (("31.5/26.5", "Mid"), ("16/13.2", "Fine")):
        meeting = sum(1 for w in doc["held_out_waves"] if w["feed_class"] == feed for r in w["runs"] if r["meets"])
        assert int(m[f"hmpMatch{stem}"]) == 2 * meeting


def test_adversarial_a_product_file_of_other_runs_is_refused_and_a_study_without_one_writes_nothing(report, capsys):
    run, a, b, _ = report
    doc = json.loads((a / pr.NAME).read_text(encoding="utf-8"))
    doc["waves"][0]["runs"][0]["key"] = "0" * 64
    (a / pr.NAME).write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(AssertionError, match="w01-p0"):
        run()
    (a / pr.NAME).unlink()
    assert run() == {} and "nothing written, no a/products.json" in capsys.readouterr().out
