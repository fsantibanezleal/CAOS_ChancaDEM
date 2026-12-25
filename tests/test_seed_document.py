"""The document of the replicates over seeds (requirements DM-064 and DM-066), on the planted study of the readings' own tests."""
from __future__ import annotations

import json
import shutil

import pytest
from test_history_match import FEED, HELD_OUT, ROOT, VERSION, _measured_for, _space, corpus, waves  # noqa: F401  (corpus and waves are fixtures)
from test_seed_readings import _Seeds, _study, study  # noqa: F401  (study is a fixture)

from pipeline import pipeline
from pipeline.core import readiness
from pipeline.dem import history_match as hm
from pipeline.dem import seed_document as sd
from pipeline.dem import seed_readings as rd
from pipeline.dem import seed_replicates as sr

MEET = {(f, 4, s): (0.3, 1.0) for f in HELD_OUT for s in (2, 3)}                      # p4 meets on the mean at both feeds
CONFIRMED = MEET | {(f, 4, s): (0.3, 1.0) for f in HELD_OUT for s in (4, 5, 6)}


def _confirm(folder, table):
    sr.run_confirmation(folder, _Seeds(folder, table), space=_space(), measured_for=_measured_for, log=lambda s: None)


def _planted(folder, outcome: str):
    """The planted study taken to ``outcome``; ``pending`` runs no replicate but removes one of the three files."""
    table = {"spread_not_carrying": {}, "to_confirm": MEET, "confirmed": CONFIRMED, "not_confirmed": MEET, "pending": MEET}[outcome]
    _study(folder, table)
    if outcome in ("confirmed", "not_confirmed"):
        _confirm(folder, table)
    if outcome == "pending":
        sr.replicates_path(folder, 4, HELD_OUT[1]).unlink()


def _document(folder):
    return sd.build(folder, _space(), VERSION)


def _cli(folder, *extra):
    return sr.main(["--document", "--runs", str(folder), *extra], space=_space())


@pytest.mark.parametrize("outcome", ["spread_not_carrying", "to_confirm", "confirmed", "not_confirmed", "pending"])
def test_adversarial_every_outcome_of_the_readings_is_the_result_and_every_number_is_theirs(study, outcome):  # noqa: F811
    _planted(study, outcome)
    reading, doc = rd.read(study, _space()), _document(study)
    v = doc["verdict"]
    assert v["result"] == reading["outcome"] == outcome
    for key in ("readings_that_differ", "points_meeting_on_mean", "accepted"):
        assert v[key] == reading[key]
    assert doc["region"] == reading["region"]
    assert doc["files"]["missing"] == reading["missing"]
    for feed in doc["feeds"]:
        assert feed["spread"] == reading["spread"][feed["feed_class"]]
        if feed["kind"] == "held_out":
            rows = {r["id"]: r for r in reading["held_out"][feed["feed_class"]]}
            assert [p["id"] for p in feed["points"]] == sorted(rows, key=lambda s: int(s[1:]))
            for p in feed["points"]:
                r = rows[p["id"]]
                for key in ("entered", "mean_ratios", "meets_on_mean", "seeds_disagree"):
                    assert p[key] == r[key]
                assert {str(x["seed"]): x["meets"] for x in p["runs"]} == r["meets_by_seed"]
    if outcome in ("confirmed", "not_confirmed"):
        c, want = doc["confirmation"], reading["confirmation"]
        assert c["seeds"] == want["seeds"] and c["points_meeting"] == want["points_meeting"]
        for feed in c["feeds"]:
            for p, r in zip(feed["points"], want["held_out"][feed["feed_class"]], strict=True):
                assert (p["id"], p["entered"], p["mean_ratios"], p["meets_on_mean"], p["seeds_disagree"]) == \
                    (r["id"], r["entered"], r["mean_ratios"], r["meets_on_mean"], r["seeds_disagree"])
                assert {str(x["seed"]): x["meets"] for x in p["runs"]} == r["meets_by_seed"]
    else:
        assert doc["confirmation"] is None and doc["files"]["confirmation"] == []
    assert doc["calibration_check"] is None and doc["files"]["calibration_check"] == []
    assert doc["step_check"] is None and doc["files"]["step_check"] is None


def test_adversarial_the_calibration_check_is_stated_with_its_runs_and_changes_nothing_else(study):  # noqa: F811
    _planted(study, "confirmed")
    before = _document(study)
    sr.run_calibration_check(study, _Seeds(study, {**CONFIRMED, (FEED, 4, 2): (1.6, 1.0)}), space=_space(), measured_for=_measured_for,
                             log=lambda s: None)
    after, reading = _document(study), rd.read(study, _space())["calibration_check"]
    check, files = after.pop("calibration_check"), after["files"].pop("calibration_check")
    before.pop("calibration_check"), before["files"].pop("calibration_check")
    assert after == before and files == ["calibration-check-wave-04.json"]
    assert (check["feed_class"], check["seeds"]) == (FEED, [1, 2, 3]) and [p["id"] for p in check["points"]] == after["confirmation"]["points_meeting"]
    for p, r in zip(check["points"], reading["points"], strict=True):
        assert (p["entered"], p["mean_ratios"], p["reading"]) == (r["entered"], r["mean_ratios"], r["reading"])
        assert [x["seed"] for x in p["runs"]] == [1, 2, 3] and all("meets" not in x for x in p["runs"])
        assert p["values"] == next(q["values"] for q in after["feeds"][1]["points"] if q["id"] == p["id"]) != after["feeds"][0]["points"][4]["values"]


def test_adversarial_the_step_check_is_stated_with_its_runs_and_changes_nothing_else(study):  # noqa: F811
    _planted(study, "confirmed")
    before = _document(study)
    half = {(HELD_OUT[0], 4, s): (12.0, 0.08) for s in (1, 2, 3)}
    sr.run_step_check(study, _Seeds(study, CONFIRMED, half=half), space=_space(), measured_for=_measured_for, log=lambda s: None)
    after, reading = _document(study), rd.read(study, _space())["step_check"]
    check, files = after.pop("step_check"), after["files"].pop("step_check")
    before.pop("step_check"), before["files"].pop("step_check")
    assert after == before and files == ["step-check-wave-04-31.5-26.5.json", "step-check-wave-04-16-13.2.json"]
    assert (check["step_share"], check["seeds"], check["points_meeting"]) == (0.5, [1, 2, 3], reading["points_meeting"])
    assert [f["feed_class"] for f in check["feeds"]] == list(HELD_OUT)
    for feed in check["feeds"]:
        for p, r in zip(feed["points"], reading["feeds"][feed["feed_class"]], strict=True):
            assert {k: v for k, v in p.items() if k != "runs"} == r
            assert [x["seed"] for x in p["runs"]] == [1, 2, 3] and all("meets" not in x for x in p["runs"])
    sr.path_of_step_check(study, 4, HELD_OUT[1]).unlink()
    alone = _document(study)
    assert alone["step_check"] is None and alone["files"]["step_check"] is None


def test_the_document_states_the_study_the_seeds_the_files_and_lists_the_waves_own_run_first(study):  # noqa: F811
    _planted(study, "confirmed")
    doc = _document(study)
    assert doc["schema"] == sd.SCHEMA == "chancadem.dem.seed-replicates/v1" and doc["engine_version"] == VERSION
    assert (doc["study"], doc["wave"]) == ("seven", 4) and doc["seeds"] == {"read": [1, 2, 3], "confirm": [4, 5, 6]}
    assert doc["thresholds"]["least_runs"] == 2 and doc["thresholds"]["held_out"] == {"throughput_max": 1.5, "energy_min": 0.5}
    assert [f["feed_class"] for f in doc["feeds"]] == [FEED, *HELD_OUT] == [m["feed_class"] for m in doc["measured"]]
    assert doc["files"]["replicates"] == ["replicates-wave-04.json", "replicates-wave-04-31.5-26.5.json", "replicates-wave-04-16-13.2.json"]
    assert doc["files"]["confirmation"] == ["confirmation-wave-04-31.5-26.5.json", "confirmation-wave-04-16-13.2.json"]
    assert doc["files"]["waves"] == ["wave-01.json", "wave-02.json", "wave-03.json", "wave-04.json", "wave-04-31.5-26.5.json", "wave-04-16-13.2.json"]
    for feed in doc["feeds"]:
        assert [p["id"] for p in feed["points"]] == [f"p{i}" for i in range(9)]
        for p in feed["points"]:
            assert [r["seed"] for r in p["runs"]] == [1, 2, 3] and p["runs"][0]["origin"] == "wave"
            assert ("meets" in p["runs"][0]) == (feed["kind"] == "held_out")
    assert doc["verdict"]["readings"] == 18 and str(study) not in json.dumps(doc)


def test_a_missing_replicate_file_gives_pending_with_the_feeds_present_and_their_runs(study):  # noqa: F811
    _planted(study, "pending")
    doc = _document(study)
    v = doc["verdict"]
    assert v["result"] == "pending" and "replicates-wave-04-16-13.2.json" in v["pending_reason"]
    assert [f["feed_class"] for f in doc["feeds"]] == [FEED, HELD_OUT[0]] and all(f["spread"] and f["points"] for f in doc["feeds"])
    assert [v[k] for k in ("readings", "readings_that_differ", "points_meeting_on_mean", "accepted")] == [None] * 4
    assert doc["region"] is None and doc["confirmation"] is None


def test_a_missing_calibration_wave_gives_pending_and_names_it(study):  # noqa: F811
    _planted(study, "to_confirm")
    hm.wave_path(study, 2, FEED).unlink()
    doc = _document(study)
    assert doc["verdict"]["result"] == "pending" and "wave-02.json" in doc["verdict"]["pending_reason"] and doc["region"] is None


def test_adversarial_no_replicate_file_exits_3_and_writes_nothing(study, tmp_path, capsys):  # noqa: F811
    out = tmp_path / "out"
    with pytest.raises(sd.NoReplicateFiles):
        _document(study)
    assert _cli(study, "--output", str(out)) == 3 and not out.exists() and "no replicate file" in capsys.readouterr().err


def test_adversarial_an_invalid_replicate_file_exits_3_and_writes_nothing(study, tmp_path, capsys):  # noqa: F811
    _planted(study, "to_confirm")
    path = sr.replicates_path(study, 4, HELD_OUT[0])
    good = path.read_text(encoding="utf-8")
    for plant in (lambda d: d["runs"].pop(), lambda d: d.pop("runs")):
        doc = json.loads(good)
        plant(doc)
        path.write_text(json.dumps(doc), encoding="utf-8")
        assert _cli(study, "--output", str(tmp_path / "out")) == 3 and not (tmp_path / "out").exists()
        assert "seed-replicates:" in capsys.readouterr().err


def test_adversarial_a_folder_of_the_other_space_is_refused_before_anything_is_written(study, tmp_path):  # noqa: F811
    _planted(study, "to_confirm")
    with pytest.raises(SystemExit) as exc:
        sr.main(["--document", "--space", "size-law", "--runs", str(study), "--output", str(tmp_path / "out")])
    assert exc.value.code not in (0, 3) and "one space only" in str(exc.value.code) and not (tmp_path / "out").exists()


def test_adversarial_the_document_takes_no_wave_seed_feed_or_confirm_and_a_run_takes_no_output(study, tmp_path):  # noqa: F811
    for extra in (["--confirm"], ["--wave", "4"], ["--seeds", "2,3"], ["--feed", FEED]):
        with pytest.raises(SystemExit) as exc:
            _cli(study, "--output", str(tmp_path / "out"), *extra)
        assert exc.value.code == 2
    with pytest.raises(SystemExit):
        sr.main(["--wave", "4", "--seeds", "2", "--runs", str(study), "--output", str(tmp_path / "out")], space=_space())
    assert not (tmp_path / "out").exists()


def test_adversarial_the_command_reads_the_folder_only_and_two_builds_give_the_same_bytes(study, tmp_path):  # noqa: F811
    _planted(study, "confirmed")
    before = {p.name: p.read_bytes() for p in study.iterdir() if p.is_file()}
    for name in ("a", "b"):
        assert _cli(study, "--output", str(tmp_path / name)) == 0
    assert (tmp_path / "a" / sd.DOCUMENT_REL).read_bytes() == (tmp_path / "b" / sd.DOCUMENT_REL).read_bytes()
    assert {p.name: p.read_bytes() for p in study.iterdir() if p.is_file()} == before
    assert not (tmp_path / "a" / "readiness.json").exists() and not (tmp_path / "a" / "manifests").exists()      # a bare root gets the document only


def test_adversarial_the_index_lists_the_document_and_no_other_document_changes_by_a_byte(study, tmp_path):  # noqa: F811
    _planted(study, "to_confirm")
    root = tmp_path / "derived"
    shutil.copytree(ROOT / "data" / "derived", root)
    (root / sd.DOCUMENT_REL).unlink(missing_ok=True)         # a build that never had the document: the committed one is taken out of the copy
    index = json.loads((root / "manifests" / "index.json").read_text(encoding="utf-8"))
    index["files"] = [f for f in index["files"] if f != sd.DOCUMENT_REL]
    (root / "manifests" / "index.json").write_text(json.dumps(index), encoding="utf-8")

    def snapshot():
        return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}

    before = snapshot()
    listed = json.loads(before["manifests/index.json"])["files"]
    assert sd.DOCUMENT_REL not in pipeline.index_files(root) and pipeline.SEED_REPLICATES_FILE == sd.DOCUMENT_REL
    assert _cli(study, "--output", str(root)) == 0
    after = snapshot()
    assert set(after) - set(before) == {sd.DOCUMENT_REL}
    assert {k for k in before if before[k] != after[k]} <= {"manifests/index.json", "readiness.json"}
    assert json.loads(after["manifests/index.json"])["files"] == [*listed, sd.DOCUMENT_REL]
    row = next(e for e in json.loads(after["readiness.json"])["contracts"] if e["id"] == "dem-seed-replicates")
    assert (row["state"], row["provenance"]) == ("available", "real")


def test_adversarial_the_row_is_missing_without_the_document_and_stale_when_another_version_baked_it(tmp_path):
    def row(name, content=None):
        derived = tmp_path / name
        (derived / "dem").mkdir(parents=True)
        if content is not None:
            (derived / "dem" / "seed-replicates.json").write_text(content, encoding="utf-8")
        doc = readiness.compute(repo_root=ROOT, derived_root=derived, models_dir=derived / "models")
        return next(e for e in doc["contracts"] if e["id"] == "dem-seed-replicates")

    absent = {"en": "The replicates over seeds were not built in this build.",
              "es": "Las réplicas con distintas semillas no se generaron en esta versión."}
    for name, content in (("a", None), ("b", "not json")):
        got = row(name, content)
        assert (got["state"], got["provenance"], got["reason"]) == ("missing", None, absent)
    current = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    assert row("c", json.dumps({"engine_version": current}))["state"] == "available"
    old = row("d", json.dumps({"engine_version": "0.0.001"}))
    assert old["state"] == "stale" and "0.0.001" in old["reason"]["en"]


COMMITTED = ROOT / "data" / "examples" / "history-match-size-law"
COMMITTED_FILES = ("replicates-wave-04.json", "replicates-wave-04-31.5-26.5.json", "replicates-wave-04-16-13.2.json",
                   "confirmation-wave-04-31.5-26.5.json", "confirmation-wave-04-16-13.2.json", "calibration-check-wave-04.json",
                   "step-check-wave-04-31.5-26.5.json", "step-check-wave-04-16-13.2.json", "last-passages.json")


def test_the_release_generation_builds_the_replicates_document_from_its_committed_files():
    """The generation workflow builds the document from the committed files, after the size-law document whose wave they repeat (DM-070)."""
    config = json.loads((ROOT / "scripts" / "local" / "workflow.json").read_text(encoding="utf-8"))
    args = [s["args"] for s in config["generation"] if s["script"] == "data-pipeline/run.py"]
    step = ["seed-replicates", "--document", "--space", "size-law", "--runs", "data/examples/history-match-size-law", "--output", "{derived}"]
    size_law = ["history-match", "--document", *step[2:]]
    assert args.index(step) > args.index(size_law)
    found = [p.name for pattern in ("replicates-*.json", "confirmation-*.json", "calibration-check-*.json", "step-check-*.json", "last-passages*.json") for p in COMMITTED.glob(pattern)]
    assert sorted(found) == sorted(COMMITTED_FILES)
    assert {f"data/examples/history-match-size-law/{n}" for n in COMMITTED_FILES} <= set(config["stage_inputs"])


def test_adversarial_the_committed_replicate_files_rebuild_the_committed_document_and_a_missing_one_is_caught(tmp_path):
    """The committed files rebuild the committed document (all but its release stamp); without one of them the document is pending (DM-070)."""

    def built(folder, out):
        assert sr.main(["--document", "--space", "size-law", "--runs", str(folder), "--output", str(out)]) == 0
        doc = json.loads((out / "dem" / "seed-replicates.json").read_text(encoding="utf-8"))
        doc.pop("engine_version")
        return doc

    committed = json.loads((ROOT / "data" / "derived" / "dem" / "seed-replicates.json").read_text(encoding="utf-8"))
    committed.pop("engine_version")
    assert built(COMMITTED, tmp_path / "a") == committed
    planted = tmp_path / "planted"
    shutil.copytree(COMMITTED, planted)
    (planted / "replicates-wave-04-16-13.2.json").unlink()
    rebuilt = built(planted, tmp_path / "b")
    assert rebuilt != committed and rebuilt["verdict"]["result"] == "pending"
