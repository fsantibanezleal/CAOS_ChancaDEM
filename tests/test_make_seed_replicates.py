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


@pytest.fixture
def run(tmp_path, monkeypatch):
    """Run the generator on a document in a temporary tree: the tables folder and the macros it wrote."""
    def _run(doc: dict | None) -> tuple[Path, dict[str, str]]:
        tables, figures = tmp_path / "tables", tmp_path / "figures"
        figures.mkdir(exist_ok=True)
        path = tmp_path / "seed-replicates.json"
        path.unlink(missing_ok=True)
        if doc is not None:
            path.write_text(json.dumps(doc), encoding="utf-8")
        monkeypatch.setattr(gen.mt, "OUT", tables)
        monkeypatch.setattr(gen, "HERE", figures)
        monkeypatch.setattr(gen, "DOC", path)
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
