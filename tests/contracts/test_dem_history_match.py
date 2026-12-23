"""Contract dem-history-match 1.1.0: the history matching of the laboratory-jaw particle simulation read from its wave files
(data/derived/dem/history-match.json, and for the size-law study data/derived/dem/history-match-size-law.json, written by
data-pipeline/pipeline/dem/hm_document.py; DM-044 to DM-047, DM-054, DM-055).
Producer side: the committed document and the provider tree's two fixtures validate against the schema and obey the rules the schema
cannot state (a held-out run meets exactly when it has ratios, did not choke and keeps the throughput ratio at most 1.5 and the
energy ratio at least 0.5; the per-feed lists and their intersection are the runs' own; clause 1's counts agree; every kill and the
result follow the clauses as written before the runs; a size-law document states kill 4 and the edge reading, a seven-parameter document
neither; no local path). Consumer side: a reader that takes the verdict, the
per-clause evidence and the held-out points from the committed document. Adversarial: planted documents that break the schema or the
cross-field rules are rejected."""
from __future__ import annotations

import copy
import re

import contract_schemas as cs
import pytest
from pipeline.dem import hm_document

COMMITTED = cs.ROOT / "data" / "derived" / "dem" / "history-match.json"
FIXTURE = cs.FIXTURE_ROOT / "data" / "derived" / "dem" / "history-match.json"
FIXTURE_SIZE_LAW = cs.FIXTURE_ROOT / "data" / "derived" / "dem" / "history-match-size-law.json"      # the released document once a release bakes it
PLANTED_SIZE_LAW = cs.ROOT / "tests" / "fixtures" / "dem" / "history-match-size-law-planted.json"     # a planted study at the edge; no bake writes it
PATH_LIKE = re.compile(r"[A-Za-z]:[\\/]|\\|^/|/Users/|/home/")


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


def _meets(run: dict, limits: dict) -> bool | None:
    if run["ratios"] is None:
        return None
    return (run["entry"] in ("complete", "drained") and run["ratios"]["throughput"] <= limits["throughput_max"]
            and run["ratios"]["energy"] >= limits["energy_min"])


def cross_field_errors(doc: dict) -> list[str]:
    """The rules the schema cannot state (the schema description and the catalog row)."""
    found: list[str] = []
    th, v = doc["thresholds"], doc["verdict"]
    for s in _strings(doc):
        if PATH_LIKE.search(s) and not re.fullmatch(r"\d+(\.\d+)?/\d+(\.\d+)?", s):
            found.append(f"a local path in {s!r}")
    for w in doc["calibration_waves"]:
        for r in w["runs"]:
            if r["ratios"] is not None and abs(r["ratios"]["energy"] - r["ratios"]["net_power"] / r["ratios"]["throughput"]) > 1e-9:
                found.append(f"{r['id']}: energy is not the power ratio over the throughput ratio")
    meeting: dict[str, list[str]] = {}
    for w in doc["held_out_waves"]:
        ids = []
        for r in w["runs"]:
            want = _meets(r, th["held_out"])
            if r["meets"] != want:
                found.append(f"{w['feed_class']}/{r['id']}: meets is {r['meets']}, the rule gives {want}")
            if r["entry"] == "choked" and r["meets"]:
                found.append(f"{w['feed_class']}/{r['id']}: a choked run meets")
            if r["meets"]:
                ids.append(r["id"])
        meeting[w["feed_class"]] = ids
    c1, c2, k = v["clause_1"], v["clause_2"], v["kills"]
    if c1["in_box"] is not None and c1["survivors"] is not None:
        if c1["in_box"] > c1["survivors"]:
            found.append("clause_1: in_box is above survivors")
        if c1["survivors"] and abs(c1["in_box_share_of_region"] - c1["in_box"] / c1["survivors"]) > 1e-9:
            found.append("clause_1: the share is not in_box over survivors")
        if c1["met"] != (c1["in_box"] > 0):
            found.append("clause_1: met is not in_box above zero")
    if c1["survivors"] is not None and c1["candidates"] is not None and c1["survivors"] > c1["candidates"]:
        found.append("clause_1: survivors are above candidates")
    if c2["points_meeting"] is not None:
        if c2["points_meeting"] != meeting:
            found.append("clause_2: the per-feed lists are not the runs' meets")
        every = sorted(set.intersection(*(set(x) for x in meeting.values())))
        if c2["points_meeting_at_every_feed"] != every or c2["met"] != bool(every):
            found.append("clause_2: the intersection or met is not the lists'")
    for feed, ev in (k["held_out_throughput"]["feeds"] or {}).items():
        if ev["above_limit"] > ev["runs_with_ratios"]:
            found.append(f"kill 2 at {feed}: more runs above the limit than runs with ratios")
        if ev["fired"] != (ev["runs_with_ratios"] > 0 and ev["above_limit"] == ev["runs_with_ratios"]):
            found.append(f"kill 2 at {feed}: fired is not 'every run with ratios is above the limit'")
    fired = [k["region_empty"]["fired"], k["held_out_throughput"]["fired"], k["parameter_outside_range"]["fired"]]
    size_law = len(doc["parameters"]) == 8
    if ("size_law_not_carrying" in k) != size_law or ("edge" in v) != size_law:
        found.append("kill 4 and the edge reading are exactly those of a size-law (eight-parameter) document")
    if not size_law and any("size_exponent" in r["values"] for w in doc["calibration_waves"] for r in w["runs"]):
        found.append("a seven-parameter document names size_exponent")
    at_edge = None
    if size_law and "size_law_not_carrying" in k and "edge" in v:
        k4, e = k["size_law_not_carrying"], v["edge"]
        fired.append(k4["fired"])
        if k4["fired"] != (None if c2["met"] is None else not c2["met"]) or k4["points_meeting_at_every_feed"] != c2["points_meeting_at_every_feed"]:
            found.append("kill 4: fired is not 'clause 2 evaluated and not met' or its points are not clause 2's")
        by_id = {r["id"]: r["values"]["size_exponent"] for w in doc["held_out_waves"] for r in w["runs"]}
        every = c2["points_meeting_at_every_feed"]
        if e["points"] != (None if every is None else [{"id": i, "size_exponent": by_id[i]} for i in every]):
            found.append("edge: the points are not clause 2's, in its order, with their size_exponent")
        p8 = next(p for p in doc["parameters"] if p["name"] == "size_exponent")
        if e["upper"] != p8["high"] or abs(e["threshold"] - (e["upper"] - e["margin"])) > 1e-12:
            found.append("edge: upper is not the parameter's high end or threshold is not upper minus margin")
        want_edge = (all(p["size_exponent"] >= e["threshold"] for p in e["points"]) if e["points"] else None)
        if e["at_edge"] != want_edge:
            found.append(f"edge: at_edge is {e['at_edge']}, the points give {want_edge}")
        at_edge = e["at_edge"]
    want = hm_document.decide(c1["met"], c2["met"], fired, v["pending_reason"], edge=at_edge)
    if v["result"] != want:
        found.append(f"result is {v['result']}, the clauses give {want}")
    if (v["result"] == "pending") != (v["pending_reason"] is not None):
        found.append("pending_reason and result disagree")
    return found


def _mut(doc: dict, edit) -> dict:
    out = copy.deepcopy(doc)
    edit(out)
    return out


@pytest.mark.parametrize("path", [COMMITTED, FIXTURE, FIXTURE_SIZE_LAW, PLANTED_SIZE_LAW], ids=["committed", "fixture", "fixture-size-law", "planted-size-law"])
def test_dem_history_match_validates(path) -> None:
    doc = cs.load_json(path)
    assert cs.errors("dem-history-match", doc) == []
    assert cross_field_errors(doc) == []


def test_the_consumer_reads_the_committed_document() -> None:
    """What the view, the notebooks and the report read: the result, each clause's evidence, every held-out point."""
    doc = cs.load_json(COMMITTED)
    v = doc["verdict"]
    assert v["result"] in ("accepted", "killed", "neither", "pending")
    assert isinstance(v["clause_1"]["in_box"], int) and isinstance(v["clause_2"]["points_meeting"], dict)
    assert [w["feed_class"] for w in doc["held_out_waves"]] == ["31.5/26.5", "16/13.2"]
    assert [w["wave"] for w in doc["calibration_waves"]] == [1, 2, 3, 4]
    for w in doc["held_out_waves"]:
        assert all(isinstance(r["meets"], (bool, type(None))) for r in w["runs"])


def test_the_document_is_the_producer_applied_to_the_wave_files_it_names() -> None:
    """The committed document's counts agree with its own wave summaries (the files are not in the repository)."""
    doc = cs.load_json(COMMITTED)
    last = doc["calibration_waves"][-1]
    assert doc["verdict"]["clause_1"]["wave"] == last["wave"] == 4
    assert doc["verdict"]["clause_1"]["survivors"] == last["regions_by_rule"][doc["primary_rule"]]["non_implausible"]


def test_adversarial_drifted_documents_are_rejected() -> None:
    good = cs.load_json(COMMITTED)
    schema_breaks = {
        "a missing clause": _mut(good, lambda d: d["verdict"].pop("clause_2")),
        "a negative ratio": _mut(good, lambda d: d["held_out_waves"][0]["runs"][1]["ratios"].update(throughput=-0.5)),
        "a result outside the enum": _mut(good, lambda d: d["verdict"].update(result="maybe")),
        "an unknown field": _mut(good, lambda d: d.update(extra=1)),
        "a path in the file names": _mut(good, lambda d: d["files"]["calibration"].__setitem__(0, "D:/_Training/chancadem-hm/wave-01.json")),
        "a share above one": _mut(good, lambda d: d["calibration_waves"][0]["runs"][0].update(passed_share=1.5)),
    }
    for name, doc in schema_breaks.items():
        assert cs.errors("dem-history-match", doc), name

    def choke_and_meet(d):
        run = next(r for w in d["held_out_waves"] for r in w["runs"] if r["ratios"] is not None)
        run.update(entry="choked", meets=True)
        run["ratios"].update(throughput=1.0, energy=1.0)

    def clause_1_over(d):
        c = d["verdict"]["clause_1"]
        c["in_box"] = c["survivors"] + 1

    cross_breaks = {
        "meets true on a choked run": _mut(good, choke_and_meet),
        "a result inconsistent with the clauses": _mut(good, lambda d: d["verdict"].update(
            result="accepted" if good["verdict"]["result"] != "accepted" else "neither")),
        "in_box above survivors": _mut(good, clause_1_over),
        "a local path string": _mut(good, lambda d: d["calibration_waves"][0].update(file="C:\\Users\\someone\\wave-01.json")),
        "a per-feed list that is not the runs'": _mut(good, lambda d: d["verdict"]["clause_2"]["points_meeting"].update(
            {"16/13.2": [*good["verdict"]["clause_2"]["points_meeting"]["16/13.2"], "p4"]})),
        "pending without a reason": _mut(good, lambda d: d["verdict"].update(result="pending", pending_reason=None)),
    }
    for name, doc in cross_breaks.items():
        assert cross_field_errors(doc), name


def test_the_size_law_documents_state_the_eight_parameters_kill_4_and_the_edge_and_the_seven_parameter_documents_neither() -> None:
    """DM-054, DM-055: a size-law document has both new fields and eight parameters, whatever its result; the seven-parameter document and its
    fixture have neither. The planted study sits at the edge."""
    for path in (FIXTURE_SIZE_LAW, PLANTED_SIZE_LAW):
        doc = cs.load_json(path)
        v = doc["verdict"]
        assert [p["name"] for p in doc["parameters"]][-1] == "size_exponent" and len(doc["parameters"]) == 8, path.name
        assert "size_law_not_carrying" in v["kills"] and v["edge"]["threshold"] == 2.25 and v["edge"]["upper"] == 2.30, path.name
    v = cs.load_json(PLANTED_SIZE_LAW)["verdict"]
    assert v["result"] == "at_edge" and v["edge"]["at_edge"] is True and all(p["size_exponent"] >= 2.25 for p in v["edge"]["points"])
    for path in (COMMITTED, FIXTURE):
        seven = cs.load_json(path)
        assert len(seven["parameters"]) == 7 and "edge" not in seven["verdict"] and "size_law_not_carrying" not in seven["verdict"]["kills"]


def test_adversarial_drifted_size_law_documents_are_rejected() -> None:
    good = cs.load_json(PLANTED_SIZE_LAW)
    seven = cs.load_json(COMMITTED)

    def at_edge_with_a_point_at_2_20(d):
        d["verdict"]["edge"]["points"][0]["size_exponent"] = 2.20           # a meeting point below the threshold, at_edge left true
        for w in d["held_out_waves"]:
            next(r for r in w["runs"] if r["id"] == d["verdict"]["edge"]["points"][0]["id"])["values"]["size_exponent"] = 2.20

    def kill_4_not_fired_while_clause_2_fails(d):
        d["verdict"]["clause_2"].update(met=False, points_meeting_at_every_feed=[])
        d["verdict"]["kills"]["size_law_not_carrying"].update(fired=False, points_meeting_at_every_feed=[])
        d["verdict"]["edge"].update(points=[], at_edge=None)

    cross_breaks = {
        "at_edge true while a meeting point sits at 2.20": _mut(good, at_edge_with_a_point_at_2_20),
        "a result of accepted while every meeting point is at the edge": _mut(good, lambda d: d["verdict"].update(result="accepted")),
        "kill 4 not fired while clause 2 is not met": _mut(good, kill_4_not_fired_while_clause_2_fails),
        "an edge threshold that is not upper minus margin": _mut(good, lambda d: d["verdict"]["edge"].update(threshold=2.2)),
        "a seven-parameter document with an edge block": _mut(seven, lambda d: d["verdict"].update(edge=good["verdict"]["edge"])),
        "a seven-parameter document with kill 4": _mut(seven, lambda d: d["verdict"]["kills"].update(
            size_law_not_carrying={"fired": False, "points_meeting_at_every_feed": []})),
        "a size-law document without its edge": _mut(good, lambda d: d["verdict"].pop("edge")),
    }
    for name, doc in cross_breaks.items():
        assert cross_field_errors(doc), name
    schema_breaks = {
        "an edge with an unknown field": _mut(good, lambda d: d["verdict"]["edge"].update(extra=1)),
        "an edge point without its exponent": _mut(good, lambda d: d["verdict"]["edge"]["points"][0].pop("size_exponent")),
        "nine parameters": _mut(good, lambda d: d["parameters"].append(d["parameters"][0])),
        "a result outside the enum": _mut(good, lambda d: d["verdict"].update(result="at_the_edge")),
    }
    for name, doc in schema_breaks.items():
        assert cs.errors("dem-history-match", doc), name
