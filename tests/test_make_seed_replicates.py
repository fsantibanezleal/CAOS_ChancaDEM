"""The report's numbers on the replicates over seeds (manuscripts/comminution-studio/figures/make_seed_replicates.py): every macro and cell is
the document's own, a run that chokes is never shown as a reading, and a document without a result writes nothing."""
from __future__ import annotations

import copy
import importlib
import json
import math
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "manuscripts" / "comminution-studio" / "figures"
PLANTED = ROOT / "tests" / "fixtures" / "dem" / "seed-replicates-planted.json"
COMMITTED = ROOT / "data" / "derived" / "dem" / "seed-replicates.json"
sys.path.insert(0, str(FIGURES))
gen = importlib.import_module("make_seed_replicates")
ROLLING = gen.ROLLING


@pytest.fixture
def run(tmp_path, monkeypatch):
    """Run the generator on a document in a temporary tree: the tables folder and the macros it wrote."""
    def _run(doc: dict | None, rolling: dict | None = None) -> tuple[Path, dict[str, str]]:
        tables, figures = tmp_path / "tables", tmp_path / "figures"
        figures.mkdir(exist_ok=True)
        path = tmp_path / "seed-replicates.json"
        path.unlink(missing_ok=True)
        if doc is not None:
            path.write_text(json.dumps(doc), encoding="utf-8")
        monkeypatch.setattr(gen.mt, "OUT", tables)
        monkeypatch.setattr(gen, "HERE", figures)
        monkeypatch.setattr(gen, "DOC", path)
        record = tmp_path / "crushdem-rolling-step.json"
        record.unlink(missing_ok=True)
        if rolling is not None:
            record.write_text(json.dumps(rolling), encoding="utf-8")
        monkeypatch.setattr(gen, "ROLLING", record)
        gen.main()
        f = tables / "numbers-seed-replicates.tex"
        return tables, dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{(.*)\}", f.read_text(encoding="utf-8"))) if f.exists() else {}
    return _run


@pytest.fixture
def doc() -> dict:
    """The planted document of the contract, said to repeat the study the report's section is about."""
    return {**json.loads(PLANTED.read_text(encoding="utf-8")), "study": gen.STUDY}


@pytest.fixture(params=[PLANTED, COMMITTED], ids=["planted", "committed"])
def either(request) -> dict:
    """The planted document and the one the report is written from."""
    return {**json.loads(request.param.read_text(encoding="utf-8")), "study": gen.STUDY}


def _rows(tables: Path, name: str) -> list[list[str]]:
    body = (tables / f"{name}.tex").read_text(encoding="utf-8").split(r"\midrule", 1)[1].split(r"\bottomrule")[0]
    return [[c.strip() for c in line.replace(r"\midrule", "").replace(r"\\", "").split("&")] for line in body.strip().split("\n")]


def test_every_macro_is_the_documents_number(run, doc):
    _, m = run(doc)
    v = doc["verdict"]
    assert (m["hmsReadings"], m["hmsDiffer"], m["hmsMeetBoth"], m["hmsResult"]) == \
        (str(v["readings"]), str(v["readings_that_differ"]), " and ".join(v["points_meeting_on_mean"]), v["result"])
    assert int(m["hmsNNew"]) + 27 == int(m["hmsNRuns"]) == sum(len(p["runs"]) for f in doc["feeds"] for p in f["points"])
    for f in doc["feeds"]:
        s = gen.FEED_STEM[f["feed_class"]]
        entries = [r["emulator_entry"] for p in f["points"] for r in p["runs"]]
        assert [int(m[f"hms{k}{s}"]) for k in ("Entered", "Choked", "NoEntry")] == \
            [sum(e in ("complete", "drained") for e in entries), entries.count("choked"), entries.count(None)]
        assert m[f"hmsFactorT{s}"] == f"{math.exp(f['spread']['throughput']['sd']):.2f}"
        assert float(m[f"hmsFactorT{s}Lo"]) <= float(m[f"hmsFactorT{s}"]) <= float(m[f"hmsFactorT{s}Hi"])
    assert m["hmsNConfirmMeet"] == str(len(doc["confirmation"]["points_meeting"]))


def test_the_held_out_table_has_a_row_for_each_point_and_feed_with_its_own_mean(run, either):
    doc = either
    tables, _ = run(doc)
    rows = _rows(tables, "tab-hms-held")
    points = [(f["feed_class"], p) for f in doc["feeds"] if f["kind"] == "held_out" for p in f["points"]]
    assert [(r[0], r[1]) for r in rows] == [(feed, p["id"]) for feed, p in points]
    for r, (_, p) in zip(rows, points):
        if p["mean_ratios"] is None:
            assert r[5:8] == ["--", "--", "no reading"] and p["meets_on_mean"] is None
            continue
        shown, x = float(r[5].strip("$")), p["mean_ratios"]["throughput"]
        assert shown == pytest.approx(x, abs=0.0051) and (shown > 1.5) is (x > 1.5)          # never rounded onto the limit or across it
        assert r[7] == ("yes" if p["meets_on_mean"] else "no") and (r[8] == "yes") is p["seeds_disagree"]


@pytest.mark.parametrize("x, limit, shown", [(1.500339, 1.5, "1.5003"), (1.4996, 1.5, "1.4996"), (1.497, 1.5, "1.497"), (1.5, 1.5, "1.50"), (0.4999, 0.5, "0.4999"), (2.0374, 1.5, "2.04")])
def test_adversarial_a_ratio_is_never_rounded_onto_the_limit_it_is_read_against(x, limit, shown):
    assert gen.against(x, limit) == shown


def test_adversarial_a_mean_just_over_the_limit_does_not_read_as_the_limit(run, doc):
    feed = next(f for f in doc["feeds"] if f["kind"] == "held_out")
    point = next(p for p in feed["points"] if p["mean_ratios"] is not None)
    limit = doc["thresholds"]["held_out"]["throughput_max"]
    point["mean_ratios"]["throughput"], point["meets_on_mean"] = limit * 1.0002, False
    tables, m = run(doc)
    row = next(r for r in _rows(tables, "tab-hms-held") if r[:2] == [feed["feed_class"], point["id"]])
    name = f"hms{gen.FEED_STEM[feed['feed_class']]}P{gen.DIGIT[int(point['id'][1:])]}T"
    assert row[5] == "$1.5003$" and m[name] == "1.5003"


def test_the_mean_of_every_point_has_its_macro_and_a_confirmation_has_its_own(run, doc):
    _, m = run(doc)
    for lead, feeds in (("hms", [f for f in doc["feeds"] if f["kind"] == "held_out"]), ("hmsConfirm", doc["confirmation"]["feeds"])):
        for f in feeds:
            for p in f["points"]:
                names = [f"{lead}{gen.FEED_STEM[f['feed_class']]}P{gen.DIGIT[int(p['id'][1:])]}{s}" for s in "TPE"]
                if p["mean_ratios"] is None:
                    assert not set(names) & set(m)
                else:
                    assert [float(m[n]) for n in names] == pytest.approx([p["mean_ratios"][q] for q in ("throughput", "net_power", "energy")], abs=0.0051)


def test_adversarial_a_choked_run_and_a_failed_run_are_never_shown_as_readings(run, doc):
    held = [p for f in doc["feeds"] if f["kind"] == "held_out" for p in f["points"]]
    states = {r["emulator_entry"] for p in held for r in p["runs"]}
    assert {"choked", None} <= states                                  # the planted study holds one of each
    tables, _ = run(doc)
    for cells, p in zip(_rows(tables, "tab-hms-held"), held):
        for cell, r in zip(cells[2:5], sorted(p["runs"], key=lambda r: r["seed"])):
            assert cell == {"choked": "choked", None: "no entry"}.get(r["emulator_entry"], cell)
            assert (r["emulator_entry"] in gen.ENTERED) is cell.startswith("$")


def test_adversarial_a_point_without_a_mean_has_no_reading_and_no_number(run, doc):
    d = copy.deepcopy(doc)
    p = next(f for f in d["feeds"] if f["kind"] == "held_out")["points"][0]
    for r in p["runs"][1:]:
        r.update(emulator_entry="choked", status="max_strokes")
    p.update(entered=1, mean_ratios=None, meets_on_mean=None)
    tables, m = run(d)
    assert _rows(tables, "tab-hms-held")[0][5:8] == ["--", "--", "no reading"] and m["hmsNoReadingMid"] == p["id"]


@pytest.mark.parametrize("result", ["pending", "to_confirm", None])
def test_adversarial_a_document_without_a_result_writes_nothing(run, doc, result, capsys):
    if result:
        doc["verdict"].update(result=result, pending_reason=None)
    tables, m = run(doc if result else None)
    assert m == {} and not tables.exists() and "nothing written" in capsys.readouterr().out


def test_adversarial_a_document_of_the_other_study_writes_nothing(run, doc, capsys):
    tables, m = run({**doc, "study": "seven"})
    assert m == {} and not tables.exists() and "seven" in capsys.readouterr().out


def test_adversarial_no_confirmation_writes_no_confirmation_table_or_macro(run, doc):
    d = copy.deepcopy(doc)
    d["confirmation"] = None
    d["verdict"].update(result="spread_not_carrying", points_meeting_on_mean=[], accepted=False)
    tables, m = run(d)
    assert not (tables / "tab-hms-confirm.tex").exists() and "hmsConfirmMeet" not in m
    assert (m["hmsResult"], m["hmsMeetBoth"], m["hmsAccepted"]) == ("spread not carrying", "none", "not accepted")


def _checks(d: dict) -> tuple[list[dict], list[tuple[str, dict]]]:
    return d["calibration_check"]["points"], [(gen.FEED_STEM[f["feed_class"]], p) for f in d["step_check"]["feeds"] for p in f["points"]]


def test_the_two_checks_of_a_confirmed_point_have_the_documents_numbers(run, either):
    tables, m = run(either)
    calibration, steps = _checks(either)
    for p in calibration:
        stem = "hmsCheckP" + gen.DIGIT[int(p["id"][1:])]
        assert [float(m[stem + x]) for x in "TPE"] == pytest.approx([p["mean_ratios"][q] for q in ("throughput", "net_power", "energy")], abs=0.005)
        assert float(m[stem + "SetThrow"]) == pytest.approx(1000 * p["values"]["throw_m"], abs=0.05)
        assert (p["id"] in m["hmsCheckOutside"], p["id"] in m["hmsCheckInside"]) == (p["reading"] == "outside", p["reading"] == "inside")
    for feed, p in steps:
        stem = f"hmsStep{feed}P" + gen.DIGIT[int(p["id"][1:])]
        for q, x in (("throughput", "T"), ("net_power", "P")):
            assert float(m[f"{stem}Change{x}"]) == pytest.approx(p["change"][q], abs=0.0005) and m[f"{stem}Reads{x}"] == p["reading"][q]
            assert int(m[f"{stem}Pct{x}"]) == round(100 * (math.exp(p["change"][q]) - 1))
        assert (p["id"] in m[f"hmsStepMeet{feed}"]) is p["meets_on_mean"]
    assert int(m["hmsNStepMeetBoth"]) == len(either["step_check"]["points_meeting"])
    rows = _rows(tables, "tab-hms-checks")
    assert [r[2] for r in rows] == ["$1$"] * len(calibration) + ["$1$", "$0.5$"] * len(steps)
    assert [r[-1] for r in rows[len(calibration) + 1::2]] == ["meets" if p["meets_on_mean"] else "does not meet" for _, p in steps]


def test_the_row_at_the_step_of_the_case_is_the_mean_the_condition_was_read_on(run, either):
    tables, m = run(either)
    rows = _rows(tables, "tab-hms-checks")
    for k, (feed, p) in enumerate(_checks(either)[1]):
        row = rows[len(either["calibration_check"]["points"]) + 2 * k]
        stem = f"hms{feed}P" + gen.DIGIT[int(p["id"][1:])]
        assert [row[3], row[5]] == [f"${m[stem + 'T']}$", f"${m[stem + 'E']}$"]


def test_adversarial_a_check_without_a_reading_prints_no_number_and_no_verdict(run, doc):
    d = copy.deepcopy(doc)
    p = d["step_check"]["feeds"][0]["points"][0]
    p.update(mean_ratios=None, change=None, standard_error=None, reading=None, meets_on_mean=None)
    d["calibration_check"]["points"][0].update(mean_ratios=None, reading=None)
    tables, m = run(d)
    rows = _rows(tables, "tab-hms-checks")
    assert "hmsStepMidPFourT" not in m and "hmsStepMidPFourChangeT" not in m and "hmsCheckPFourT" not in m
    assert m["hmsStepMeetMid"] == "none" and m["hmsCheckOutside"] == m["hmsCheckInside"] == "none"
    assert rows[0][3:] == ["--"] * 5 + ["no reading"] and rows[2][3:] == ["--"] * 5 + ["no reading"]


def test_adversarial_no_checks_write_no_table_of_them_and_no_macro(run, doc):
    d = {**doc, "calibration_check": None, "step_check": None}
    tables, m = run(d)
    assert not (tables / "tab-hms-checks.tex").exists() and not [k for k in m if k.startswith(("hmsCheck", "hmsStep", "hmsNStep"))]


def test_adversarial_a_ratio_of_a_check_is_not_rounded_onto_the_box_or_the_limit(run, doc):
    d = copy.deepcopy(doc)
    d["calibration_check"]["points"][0]["mean_ratios"]["throughput"] = 1.2503
    d["step_check"]["feeds"][1]["points"][0]["mean_ratios"]["throughput"] = 1.5002
    _, m = run(d)
    assert m["hmsCheckPFourT"] == "1.2503" and m["hmsStepFinePFourT"] == "1.5002"


@pytest.fixture
def rolling() -> dict:
    """The record of the package beside the report."""
    return json.loads(ROLLING.read_text(encoding="utf-8"))


def _committed() -> dict:
    return json.loads(COMMITTED.read_text(encoding="utf-8"))


def test_the_calibration_runs_that_stay_in_the_box_with_every_seed_are_named(run, rolling):
    doc = _committed()
    box = doc["thresholds"]["calibration_box"]
    feed = next(f for f in doc["feeds"] if f["feed_class"] == "63/52")
    inside = {p["id"]: [r["ratios"] is not None and r["emulator_entry"] in gen.ENTERED and all(box[q][0] <= r["ratios"][q] <= box[q][1] for q in box) for r in p["runs"]]
              for p in feed["points"]}
    m = run(doc, rolling)[1]
    assert m["hmsCalBoxEvery"] == "w04-p0" and [k for k, v in inside.items() if any(v)] == ["p0"] and all(inside["p0"])
    assert (m["hmsCalBoxNSome"], m["hmsCalBoxNOthers"]) == ("0", "8")
    # planted: one seed of the point leaves the box, and nothing is left that every seed holds
    next(p for p in feed["points"] if p["id"] == "p0")["runs"][1]["ratios"]["throughput"] = box["throughput"][1] + 0.01
    m = run(doc, rolling)[1]
    assert (m["hmsCalBoxNEvery"], m["hmsCalBoxNSome"]) == ("0", "1") and "hmsCalBoxTLo" not in m


def test_a_change_that_rounds_to_zero_has_no_sign():
    assert [gen.signed(x) for x in (-0.0004, 0.0004, -0.0006, 0.191)] == ["0.000", "0.000", "-0.001", "+0.191"]


def test_the_rolling_table_and_macros_are_the_package_records(run, rolling):
    tables, m = run(_committed(), rolling)
    rows = [r for r in rolling["readings"] if r["point"] == "strong"]
    cells = _rows(tables, "tab-hms-rolling")
    assert len(cells) == len(rows)
    for c, r in zip(cells, rows):
        assert (c[0], c[2]) == (r["feed_class"], f"${r['step_share']:g}$") and c[3] == f"{r['completed']} of {r['seeds']}"
        stem = f"hmsRoll{gen.LAW[r['law']][0]}{gen.FEED_STEM[r['feed_class']]}{gen.SHARE[r['step_share']]}"
        for q, x in (("throughput", "T"), ("net_power", "P")):
            e = r[q]
            assert (stem + x in m) is (e["mean_ratio"] is not None) and (f"{stem}Reads{x}" in m) is (e["reading"] is not None)
            if e["reading"] is not None:
                assert m[f"{stem}Reads{x}"] == e["reading"] and float(m[f"{stem}Change{x}"]) == pytest.approx(e["change"], abs=0.0005)


def test_the_runs_of_the_document_and_of_the_package_record_agree(rolling):
    """The confirmed point with the law of the document's package: both files hold the same means, at the step of the case and at half of it."""
    doc = _committed()
    mean = {(r["feed_class"], r["step_share"]): [r[q]["mean_ratio"] for q in ("throughput", "net_power")]
            for r in rolling["readings"] if (r["point"], r["law"]) == ("strong", "directional")}
    pairs = [(f["feed_class"], 1.0, next(p for p in f["points"] if p["id"] == "p4")) for f in doc["feeds"] if f["kind"] == "held_out"]
    pairs += [(f["feed_class"], doc["step_check"]["step_share"], f["points"][0]) for f in doc["step_check"]["feeds"]]
    pairs += [(doc["calibration_check"]["feed_class"], 1.0, doc["calibration_check"]["points"][0])]
    assert len(pairs) == 5
    for feed, share, p in pairs:
        assert mean[feed, share] == pytest.approx([p["mean_ratios"][q] for q in ("throughput", "net_power")], rel=1e-9)


def test_the_record_beside_the_report_holds_every_run(rolling):
    assert rolling["complete"], rolling["missing"]


def test_adversarial_a_record_of_another_parameter_set_is_refused(run, rolling):
    rolling["points"]["strong"]["settings"]["throw_m"] = 0.010
    with pytest.raises(ValueError, match="another parameter set"):
        run(_committed(), rolling)


def test_adversarial_without_the_record_nothing_of_it_is_written(run):
    tables, m = run(_committed())
    assert not (tables / "tab-hms-rolling.tex").exists() and not [k for k in m if k.startswith("hmsRoll")]


def test_the_point_that_carries_most_of_the_spread_is_found_and_the_rest_pooled_without_it(run):
    feed = {"points": [{"id": "p1", "runs": [{"emulator_entry": "complete", "ratios": {"throughput": math.exp(v)}} for v in (0.0, 0.2)]},
                       {"id": "p2", "runs": [{"emulator_entry": "drained", "ratios": {"throughput": math.exp(v)}} for v in (0.0, 0.02, 0.04)]},
                       {"id": "p3", "runs": [{"emulator_entry": "choked", "ratios": {"throughput": 9.0}}, {"emulator_entry": "complete", "ratios": {"throughput": 1.0}}]}]}
    top, share, factor = gen.leading(feed, "throughput")                 # sums of squares 0.02 and 0.0008; p3 has one usable run
    assert (top, share) == ("p1", pytest.approx(0.02 / 0.0208)) and factor == pytest.approx(math.exp(math.sqrt(0.0008 / 2)))
    _, m = run(_committed())
    assert (m["hmsLeadPointTFine"], m["hmsLeadShareTFine"], m["hmsLeadFactorTFine"]) == ("p2", "83", "1.04")


def test_the_weak_set_and_the_wall_times_come_from_their_files(run, rolling):
    _, m = run(_committed(), rolling)
    weak = {r["step_share"]: r for r in rolling["readings"] if r["point"] == "weak"}
    assert m["hmsWeakRolling"] == f"{rolling['points']['weak']['settings']['rolling_friction_scale']:.2f}"
    assert float(m["hmsWeakHalfT"]) == pytest.approx(weak[0.5]["throughput"]["mean_ratio"], abs=0.005) and m["hmsWeakHalfReadsT"] == "holds" and m["hmsWeakHalfReadsP"] == "holds"
    waves = ROOT / "data" / "examples" / "history-match-size-law"
    wall = {n: sum(r["wall_s"] for r in json.loads((waves / n).read_text(encoding="utf-8"))["runs"]) for n in
            ("replicates-wave-04.json", "wave-04.json", "replicates-wave-04-31.5-26.5.json", "wave-04-31.5-26.5.json", "replicates-wave-04-16-13.2.json", "wave-04-16-13.2.json")}
    new = sum(v if n.startswith("replicates") else -v for n, v in wall.items())        # the runs of the wave are in the replicate files and are not new
    assert int(m["hmsWallReplicates"].replace("{,}", "")) == pytest.approx(new, abs=1.0)
