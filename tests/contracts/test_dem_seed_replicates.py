"""Contract dem-seed-replicates 1.0.0: the replicates over seeds of the history matching with every run their readings rest on
(data/derived/dem/seed-replicates.json, written by data-pipeline/pipeline/dem/seed_document.py; DM-064, DM-065).

Producer side: the document of the provider tree and the planted one validate against the schema and obey the rules the schema cannot state,
and the builder applied to the planted study gives the planted document. Consumer side: a reader that takes the verdict, the spread, the
points and their runs from a document. Adversarial: planted documents that break the schema or each cross-field rule are rejected.

The planted document (tests/fixtures/dem/seed-replicates-planted.json) is made by ``build_fixture`` below from the planted study of
tests/test_seed_readings.py (seven parameters, a confirmed point, one choked run and one run without a reading); the provider tree holds a
copy of it until a release bakes the real document, which then takes its place there. Rebuild it after a deliberate change with::

    REBUILD_SEED_FIXTURE=1 python -m pytest tests/contracts/test_dem_seed_replicates.py -k rebuilt
"""
from __future__ import annotations

import copy
import json
import math
import os
import re

import contract_schemas as cs
import pytest
import test_seed_readings as planted
from test_history_match import FEED, HELD_OUT, VERSION, _measured_for, _space, corpus, waves  # noqa: F401  (corpus and waves are fixtures)
from test_seed_readings import study  # noqa: F401  (a fixture)

from pipeline.dem import history_match as hm
from pipeline.dem import seed_document as sd
from pipeline.dem import seed_readings as rd
from pipeline.dem import seed_replicates as sr

PROVIDER = cs.FIXTURE_ROOT / "data" / "derived" / "dem" / "seed-replicates.json"      # the released document once a release bakes it
FIXTURE = cs.ROOT / "tests" / "fixtures" / "dem" / "seed-replicates-planted.json"      # the planted study; no bake writes it
PATH_LIKE = re.compile(r"[A-Za-z]:[\\/]|\\|^/|/Users/|/home/")
ENTERING = ("complete", "drained")
# p4 meets at both feeds with every seed read and is confirmed; the rest passes nine times the measured rate
TABLE = {(f, 4, s): (0.3, 1.0) for f in HELD_OUT for s in (2, 3, 4, 5, 6)}
TABLE |= {(FEED, 4, 1): (1.5, 0.9), (FEED, 4, 2): (1.4, 0.8), (FEED, 4, 3): (1.6, 0.9)}      # and it lies outside the box at the calibration feed
CHOKED = (HELD_OUT[0], 0, 2)            # (feed, point, seed): stalled with half of its batch passed
NO_READING = (HELD_OUT[1], 1, 3)        # a worker error: no ratios
# at half the step p4 passes far more at one held-out feed (it moves and no longer meets) and the same at the other (it holds)
HALF = {(HELD_OUT[0], 4, s): (12.0, 0.08) for s in (1, 2, 3)}


class _Rough(planted._Seeds):
    """The planted study's run function with one choked run and one run without a reading."""

    def run(self, jobs):
        out = super().run(jobs)
        for job, oc in zip(jobs, out):
            where = (job.feed, self.find(job)[0], job.seed)
            oc.update(mass_fed_kg=6.0, mass_passed_kg=6.0, pending_kg=0.0)
            if where == CHOKED:
                oc.update(status="stalled", mass_passed_kg=3.0)
            elif where == NO_READING:
                oc.update(status="worker_error", error="RuntimeError: stopped", throughput_whole_run_kg_h=None, net_power_whole_run_kw=None,
                          mass_fed_kg=None, mass_passed_kg=None, pending_kg=None)
        return out


def build_fixture(folder, monkeypatch) -> dict:
    """The fixture: the planted study in ``folder`` with its replicates and its confirmation, read by the real builder."""
    monkeypatch.setattr(planted, "_Seeds", _Rough)
    planted._study(folder, TABLE)
    for run in (sr.run_confirmation, sr.run_calibration_check):
        run(folder, _Rough(folder, TABLE), space=_space(), measured_for=_measured_for, log=lambda s: None)
    sr.run_step_check(folder, _Rough(folder, TABLE, half=HALF), space=_space(), measured_for=_measured_for, log=lambda s: None)
    return sd.build(folder, _space(), VERSION)


def _same(a, b, at="$") -> None:
    """The same document; numbers to a relative 1e-6 (the emulators' fit)."""
    if isinstance(a, float) or isinstance(b, float):
        assert a == pytest.approx(b, rel=1e-6, abs=1e-12), at
    elif isinstance(a, dict):
        assert isinstance(b, dict) and a.keys() == b.keys(), at
        for k in a:
            _same(a[k], b[k], f"{at}.{k}")
    elif isinstance(a, list):
        assert isinstance(b, list) and len(a) == len(b), at
        for i, (x, y) in enumerate(zip(a, b)):
            _same(x, y, f"{at}[{i}]")
    else:
        assert a == b, at


def _strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from _strings(k)
            yield from _strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from _strings(v)


def _close(a: float, b: float) -> bool:
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-15)


def _entered(point: dict) -> list[dict]:
    return [r for r in point["runs"] if r["ratios"] is not None and r["emulator_entry"] in ENTERING]


def _meets(entry: str | None, ratios: dict | None, limits: dict) -> bool | None:
    if ratios is None:
        return None
    return entry in ENTERING and ratios["throughput"] <= limits["throughput_max"] and ratios["energy"] >= limits["energy_min"]


def _common(points: list[list[dict]]) -> list[str]:
    ids = [{p["id"] for p in feed if p["meets_on_mean"]} for feed in points]
    return sorted(set.intersection(*ids), key=lambda s: int(s[1:])) if ids else []


def _point_errors(where: str, point: dict, held: bool, seeds: list[int], thresholds: dict) -> list[str]:
    found = []
    if [r["seed"] for r in point["runs"]] != seeds:
        found.append(f"{where}: not every seed of {seeds} once, in order")
    for r in point["runs"]:
        if (r["ratios"] is None) != (r["emulator_entry"] is None):
            found.append(f"{where}: ratios without an entry, or an entry without ratios")
        if r["ratios"] is not None and not _close(r["ratios"]["energy"], r["ratios"]["net_power"] / r["ratios"]["throughput"]):
            found.append(f"{where}: energy is not the power ratio over the throughput ratio")
        if held and r["meets"] != _meets(r["emulator_entry"], r["ratios"], thresholds["held_out"]):
            found.append(f"{where}: meets at seed {r['seed']} does not follow the thresholds")
    if not held:
        return found
    found += _mean_errors(where, point, thresholds)
    mean = point["mean_ratios"]
    if point["meets_on_mean"] != (None if mean is None else _meets("complete", mean, thresholds["held_out"])):
        found.append(f"{where}: meets_on_mean does not follow the thresholds")
    if point["seeds_disagree"] != (len({r["meets"] for r in point["runs"] if r["meets"] is not None}) == 2):
        found.append(f"{where}: seeds_disagree does not follow the runs")
    return found


def _mean_errors(where: str, point: dict, thresholds: dict) -> list[str]:
    found = []
    g = _entered(point)
    if point["entered"] != len(g):
        found.append(f"{where}: entered is not the number of complete and drained runs")
    want = len(g) >= thresholds["least_runs"]
    if (point["mean_ratios"] is None) == want:
        found.append(f"{where}: a mean needs at least least_runs entered runs, and has one then")
    elif want:
        for q, v in point["mean_ratios"].items():
            if not _close(v, math.exp(sum(math.log(r["ratios"][q]) for r in g) / len(g))):
                found.append(f"{where}: the mean {q} is not the geometric mean of the entered runs")
    return found


def _spread_errors(feed: dict) -> list[str]:
    found, spread = [], feed["spread"]
    groups = [g for g in (_entered(p) for p in feed["points"]) if len(g) >= 2]
    dof = sum(len(g) - 1 for g in groups)
    if (spread["points"], spread["runs"], spread["degrees_of_freedom"]) != (len(groups), sum(map(len, groups)), dof):
        found.append(f"{feed['feed_class']}: the spread's counts are not the runs'")
    for q in ("throughput", "net_power", "energy"):
        s = spread[q]
        if (s is None) != (dof == 0):
            found.append(f"{feed['feed_class']}: {q} has a spread exactly when there are degrees of freedom")
        if s is None or not dof:
            continue
        if not s["variance_low"] <= s["variance"] <= s["variance_high"]:
            found.append(f"{feed['feed_class']}: {q} variance lies outside its interval")
        if not _close(s["sd"] ** 2, s["variance"]):
            found.append(f"{feed['feed_class']}: {q} sd squared is not the variance")
        ss = 0.0
        for g in groups:
            z = [math.log(r["ratios"][q]) for r in g]
            ss += sum((x - sum(z) / len(z)) ** 2 for x in z)
        want = (ss / dof, ss / rd.chi_square_quantile(0.975, dof), ss / rd.chi_square_quantile(0.025, dof))
        if not all(math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-12) for a, b in zip((s["variance"], s["variance_low"], s["variance_high"]), want)):
            found.append(f"{feed['feed_class']}: {q} variance or interval does not follow from the runs")
    return found


def cross_field_errors(doc: dict) -> list[str]:
    """The rules the schema cannot state (the schema description and the catalog row)."""
    found: list[str] = []
    th, v, c = doc["thresholds"], doc["verdict"], doc["confirmation"]
    found += [f"a local path in {s!r}" for s in _strings(doc) if PATH_LIKE.search(s) and not re.fullmatch(r"\d+(\.\d+)?/\d+(\.\d+)?", s)]
    held = []
    for feed in doc["feeds"]:
        is_held = feed["kind"] == "held_out"
        if is_held:
            held.append(feed["points"])
        for p in feed["points"]:
            found += _point_errors(f"{feed['feed_class']}/{p['id']}", p, is_held, doc["seeds"]["read"], th)
            if ("size_exponent" in p["values"]) != (doc["study"] == "size-law"):
                found.append(f"{feed['feed_class']}/{p['id']}: the parameters are not those of the study")
        found += _spread_errors(feed)
    pending = v["result"] == "pending"
    if pending != bool(doc["files"]["missing"]) or pending != (v["pending_reason"] is not None):
        found.append("result, pending_reason and files.missing disagree")
    nulls = [v[k] for k in ("readings", "readings_that_differ", "points_meeting_on_mean", "accepted")]
    if pending:
        if (nulls != [None] * 4 or doc["region"] is not None or c is not None or doc["calibration_check"] is not None
                or doc["step_check"] is not None):
            found.append("a pending document states a reading")
        return found
    if v["readings"] != sum(len(points) for points in held) or v["readings_that_differ"] != sum(p["seeds_disagree"] for x in held for p in x):
        found.append("the count of readings or of those that differ is not the points'")
    meeting = _common(held)
    if v["points_meeting_on_mean"] != meeting:
        found.append("points_meeting_on_mean is not the intersection over the held-out feeds")
    if (v["result"] == "spread_not_carrying") != (not meeting):
        found.append("the result is spread_not_carrying exactly when no point meets at both feeds")
    if (c is None) != (v["result"] in ("spread_not_carrying", "to_confirm")):
        found.append("a confirmation is stated exactly when the result is confirmed or not_confirmed")
    if c is not None:
        for feed in c["feeds"]:
            if [p["id"] for p in feed["points"]] != meeting:
                found.append(f"confirmation at {feed['feed_class']}: the points are not those chosen")
            for p in feed["points"]:
                found += _point_errors(f"confirmation {feed['feed_class']}/{p['id']}", p, True, doc["seeds"]["confirm"], th)
        new = _common([f["points"] for f in c["feeds"]])
        if c["points_meeting"] != new or (v["result"] == "confirmed") != bool(new):
            found.append("the confirmation's intersection or result does not follow from its runs")
    check = doc["calibration_check"]
    if bool(doc["files"]["calibration_check"]) != (check is not None) or bool(doc["files"]["confirmation"]) != (c is not None):
        found.append("a file is named for a block that is not stated, or the reverse")
    if check is not None:
        if c is None or [p["id"] for p in check["points"]] != c["points_meeting"]:
            found.append("the calibration check: the points are not the confirmed ones")
        own = {p["id"]: p["values"] for p in held[0]}
        for p in check["points"]:
            where = f"calibration check/{p['id']}"
            found += _point_errors(where, p, False, doc["seeds"]["read"], th) + _mean_errors(where, p, th)
            if p["values"] != own[p["id"]]:
                found.append(f"{where}: the values are not those of the held-out point")
            box, m = th["calibration_box"], p["mean_ratios"]
            inside = m is not None and all(box[q][0] <= m[q] <= box[q][1] for q in ("throughput", "net_power"))
            if p["reading"] != ("no_reading" if m is None else "inside" if inside else "outside"):
                found.append(f"{where}: the reading does not follow the box")
    found += _step_errors(doc)
    with_spread = doc["region"]["with_spread"]
    for region in (doc["region"]["as_read"], with_spread):
        if region is not None and region["non_implausible"] is not None and region["in_box"] > region["non_implausible"]:
            found.append("region: in_box is above non_implausible")
    want = None if v["result"] == "to_confirm" else v["result"] == "confirmed" and with_spread is not None and with_spread["in_box"] > 0
    if v["accepted"] != want:
        found.append(f"accepted is {v['accepted']}, the confirmation and the region give {want}")
    return found


def _step_errors(doc: dict) -> list[str]:
    """The step check: the confirmed points at both held-out feeds; the change is read against the point's own mean of the document."""
    check, c, th = doc["step_check"], doc["confirmation"], doc["thresholds"]
    if (check is None) != (doc["files"]["step_check"] is None):
        return ["a file is named for a step check that is not stated, or the reverse"]
    if check is None:
        return []
    found = []
    if c is None or doc["verdict"]["result"] != "confirmed":
        return ["a step check without a confirmed point"]
    held = {f["feed_class"]: {p["id"]: p for p in f["points"]} for f in doc["feeds"] if f["kind"] == "held_out"}
    if [f["feed_class"] for f in check["feeds"]] != list(held):
        return ["the step check is not at both held-out feeds"]
    for feed in check["feeds"]:
        if [p["id"] for p in feed["points"]] != c["points_meeting"]:
            found.append(f"step check at {feed['feed_class']}: the points are not the confirmed ones")
        for p in feed["points"]:
            where = f"step check {feed['feed_class']}/{p['id']}"
            found += _point_errors(where, p, False, check["seeds"], th) + _mean_errors(where, p, th)
            case = held[feed["feed_class"]][p["id"]]
            g, base = _entered(p), _entered(case)
            read = p["mean_ratios"] is not None and len(base) >= th["least_runs"]
            for q in ("throughput", "net_power"):
                change, error = p["change"][q], p["standard_error"][q]
                if not read:
                    if (change, error, p["reading"][q]) != (None, None, "no_reading"):
                        found.append(f"{where}: a reading without two entered runs on both sides")
                    continue
                logs = [[math.log(r["ratios"][q]) for r in side] for side in (g, base)]
                variances = [sum((x - sum(v) / len(v)) ** 2 for x in v) / (len(v) - 1) / len(v) for v in logs]
                if change is None or not math.isclose(change, math.log(p["mean_ratios"][q]) - math.log(case["mean_ratios"][q]), abs_tol=1e-9):
                    found.append(f"{where}: the change of {q} is not that of the two means")
                elif not math.isclose(error, math.sqrt(sum(variances)), abs_tol=1e-9):
                    found.append(f"{where}: the standard error of {q} does not follow from the runs")
                elif p["reading"][q] != ("moves" if abs(change) > 0.05 and abs(change) > 2 * error else "holds"):
                    found.append(f"{where}: the reading of {q} does not follow the change")
            if p["meets_on_mean"] != (_meets("complete", p["mean_ratios"], th["held_out"]) if read else None):
                found.append(f"{where}: meets_on_mean does not follow the thresholds")
    if check["points_meeting"] != _common([f["points"] for f in check["feeds"]]):
        found.append("the step check's points_meeting is not the intersection over the held-out feeds")
    return found


def _fixture() -> dict:
    return cs.load_json(FIXTURE)


def _mut(doc: dict, edit) -> dict:
    out = copy.deepcopy(doc)
    edit(out)
    return out


@pytest.mark.parametrize("path", [PROVIDER, FIXTURE], ids=["provider", "planted"])
def test_dem_seed_replicates_validates(path) -> None:
    doc = cs.load_json(path)
    assert cs.errors("dem-seed-replicates", doc) == []
    assert cross_field_errors(doc) == []


def test_the_fixture_holds_every_shape() -> None:
    doc = _fixture()
    runs = [r for f in doc["feeds"] for p in f["points"] for r in p["runs"]]
    assert doc["verdict"]["result"] == "confirmed" and doc["confirmation"]["points_meeting"]
    assert any(r["emulator_entry"] == "choked" for r in runs) and any(r["ratios"] is None for r in runs)
    assert [p["reading"] for p in doc["calibration_check"]["points"]] == ["outside"]
    assert [p["reading"]["throughput"] for f in doc["step_check"]["feeds"] for p in f["points"]] == ["moves", "holds"]
    assert doc["step_check"]["points_meeting"] == []


@pytest.mark.parametrize("path", [PROVIDER, FIXTURE], ids=["provider", "planted"])
def test_the_consumer_reads_the_document(path) -> None:
    """What the view and the report will read: the result, each feed's spread, every point and run, the region and the confirmation."""
    doc = cs.load_json(path)
    v = doc["verdict"]
    assert v["result"] in ("pending", "spread_not_carrying", "to_confirm", "confirmed", "not_confirmed")
    assert [f["kind"] for f in doc["feeds"]] == ["calibration", "held_out", "held_out"]
    for f in doc["feeds"]:
        assert isinstance(f["spread"]["degrees_of_freedom"], int)
        assert all(isinstance(r["seed"], int) and r["status"] for p in f["points"] for r in p["runs"])
    assert isinstance(doc["region"]["with_spread"]["in_box"], int) and isinstance(v["accepted"], bool)


def test_the_fixture_is_the_builder_applied_to_the_planted_study_and_can_be_rebuilt(study, monkeypatch, tmp_path) -> None:  # noqa: F811
    doc = build_fixture(study, monkeypatch)
    if os.environ.get("REBUILD_SEED_FIXTURE"):
        FIXTURE.write_bytes(sd.write(doc, tmp_path).read_bytes())
    # the planted study is run on whatever package is installed, and says which: the fixture keeps the one of the day it was built
    _same(json.loads(json.dumps(doc)), {**_fixture(), "engine_version": VERSION, "crushdem": hm.installed_crushdem_version()})


def _first(doc: dict, feed: int = 1, point: int = 4) -> dict:
    return doc["feeds"][feed]["points"][point]


def test_adversarial_a_document_that_breaks_a_rule_the_schema_cannot_state_is_rejected() -> None:
    good = _fixture()

    def mean_of_one(d):
        p = _first(d)
        for r in p["runs"][1:]:
            r.update(ratios=None, emulator_entry=None, meets=None)
        p.update(entered=1)

    def choked_counted(d):
        p = _first(d, 1, 0)
        p["entered"] += 1

    def acceptance_without_a_box(d):
        d["region"]["with_spread"]["in_box"] = 0
        d["verdict"]["accepted"] = True

    def acceptance_without_a_confirmed_point(d):
        for f in d["confirmation"]["feeds"]:
            for p in f["points"]:
                p.update(meets_on_mean=False)
        d["confirmation"]["points_meeting"] = []
        d["verdict"].update(result="not_confirmed", accepted=True)

    breaks = {
        "a mean of one entered run": mean_of_one,
        "a mean that is not the runs'": lambda d: _first(d)["mean_ratios"].update(throughput=_first(d)["mean_ratios"]["throughput"] * 1.01),
        "a choked run that enters": choked_counted,
        "meets_on_mean against the thresholds": lambda d: _first(d).update(meets_on_mean=False),
        "meets of a run against the thresholds": lambda d: _first(d)["runs"][1].update(meets=False),
        "seeds_disagree against the runs": lambda d: _first(d).update(seeds_disagree=not _first(d)["seeds_disagree"]),
        "an intersection that is one feed's": lambda d: d["verdict"].update(points_meeting_on_mean=["p4", "p5"]),
        "a count of differing readings": lambda d: d["verdict"].update(readings_that_differ=d["verdict"]["readings_that_differ"] + 1),
        "acceptance with no candidate in the box": acceptance_without_a_box,
        "acceptance with no confirmed point": acceptance_without_a_confirmed_point,
        "a variance below its interval": lambda d: d["feeds"][0]["spread"]["throughput"].update(variance_low=1.0e3),
        "an interval that is not the runs'": lambda d: d["feeds"][0]["spread"]["energy"].update(
            variance_high=d["feeds"][0]["spread"]["energy"]["variance_high"] * 2.0),
        "an sd whose square is not the variance": lambda d: d["feeds"][0]["spread"]["throughput"].update(
            sd=d["feeds"][0]["spread"]["throughput"]["sd"] * 1.1),
        "a seed missing": lambda d: _first(d, 0)["runs"].pop(),
        "a seed twice": lambda d: _first(d, 0)["runs"][2].update(seed=2),
        "a confirmation seed missing": lambda d: d["confirmation"]["feeds"][0]["points"][0]["runs"].pop(),
        "a calibration check of another point": lambda d: d["calibration_check"]["points"][0].update(id="p5"),
        "a calibration check with the calibration feed's own point": lambda d: d["calibration_check"]["points"][0].update(values=_first(d, 0)["values"]),
        "a calibration check read inside the box": lambda d: d["calibration_check"]["points"][0].update(reading="inside"),
        "a calibration check with a mean that is not its runs'": lambda d: d["calibration_check"]["points"][0]["mean_ratios"].update(throughput=1.0),
        "a calibration check whose file is not named": lambda d: d["files"].update(calibration_check=[]),
        "a step check of another point": lambda d: d["step_check"]["feeds"][0]["points"][0].update(id="p5"),
        "a step check at one feed only": lambda d: d["step_check"]["feeds"].pop(),
        "a step check whose change is not the means'": lambda d: d["step_check"]["feeds"][0]["points"][0]["change"].update(throughput=0.0),
        "a step check with the sides swapped": lambda d: d["step_check"]["feeds"][0]["points"][0]["change"].update(
            throughput=-d["step_check"]["feeds"][0]["points"][0]["change"]["throughput"]),
        "a step check whose error is not the runs'": lambda d: d["step_check"]["feeds"][0]["points"][0]["standard_error"].update(throughput=0.0),
        "a step check read holds where it moves": lambda d: d["step_check"]["feeds"][0]["points"][0]["reading"].update(throughput="holds"),
        "a step check that meets against the thresholds": lambda d: d["step_check"]["feeds"][0]["points"][0].update(meets_on_mean=True),
        "a step check counting a point that meets at one feed": lambda d: d["step_check"].update(points_meeting=["p4"]),
        "a step check whose files are not named": lambda d: d["files"].update(step_check=None),
        "a result pending with no file missing": lambda d: d["verdict"].update(result="pending", pending_reason="x"),
        "a local path": lambda d: d["files"]["waves"].__setitem__(0, "D:/_Training/chancadem/wave-01.json"),
    }
    for name, edit in breaks.items():
        assert cross_field_errors(_mut(good, edit)), name


def test_adversarial_a_document_that_breaks_the_schema_is_rejected() -> None:
    good = _fixture()
    breaks = {
        "a result outside the enum": lambda d: d["verdict"].update(result="accepted"),
        "an unknown field": lambda d: d.update(extra=1),
        "an unknown field in a run": lambda d: _first(d)["runs"][0].update(error="x"),
        "a missing region": lambda d: d.pop("region"),
        "a negative ratio": lambda d: _first(d)["runs"][0]["ratios"].update(throughput=-1.0),
        "meets at the calibration feed": lambda d: _first(d, 0)["runs"][0].update(meets=True),
        "a held-out point without its mean": lambda d: _first(d).pop("mean_ratios"),
        "a calibration check with a held-out condition": lambda d: d["calibration_check"]["points"][0].update(meets_on_mean=True),
        "a calibration check at another feed": lambda d: d["calibration_check"].update(feed_class="16/13.2"),
        "a step check of another share": lambda d: d["step_check"].update(step_share=0.25),
        "a step check at the calibration feed": lambda d: d["step_check"]["feeds"][0].update(feed_class="63/52"),
        "a step check reading outside the enum": lambda d: d["step_check"]["feeds"][0]["points"][0]["reading"].update(throughput="changes"),
        "a missing step check": lambda d: d.pop("step_check"),
        "a missing list of step check files": lambda d: d["files"].pop("step_check"),
        "one step check file": lambda d: d["files"].update(step_check=d["files"]["step_check"][:1]),
        "other seeds": lambda d: d["seeds"].update(read=[1, 2, 7]),
        "a choked entry outside the enum": lambda d: _first(d)["runs"][0].update(emulator_entry="stalled"),
        "an origin outside the enum": lambda d: _first(d)["runs"][0].update(origin="copied"),
    }
    for name, edit in breaks.items():
        assert cs.errors("dem-seed-replicates", _mut(good, edit)), name


def test_a_share_is_one_to_the_rounding_of_its_masses_and_never_more() -> None:
    """A batch that passed whole has a share of one to the last digits of two sums of masses, as in dem-history-match."""
    good = _fixture()
    for share, accepted in ((1.0, True), (1.0000000000000033, True), (1.0001, False), (-1e-6, False)):
        for feed in (0, 1):
            doc = _mut(good, lambda d, s=share, f=feed: _first(d, f)["runs"][0].update(passed_share=s))
            assert (cs.errors("dem-seed-replicates", doc) == []) is accepted, (share, feed)
