"""Contract dem-history-match 1.0.0: the history matching of the laboratory-jaw particle simulation read from its wave files
(data/derived/dem/history-match.json, written by data-pipeline/pipeline/dem/hm_document.py; DM-044 to DM-047).
Producer side: the committed document and the provider tree's fixture validate against the schema and obey the rules the schema
cannot state (a held-out run meets exactly when it has ratios, did not choke and keeps the throughput ratio at most 1.5 and the
energy ratio at least 0.5; the per-feed lists and their intersection are the runs' own; clause 1's counts agree; every kill and the
result follow the clauses as written before the runs; no local path). Consumer side: a reader that takes the verdict, the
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
    want = hm_document.decide(c1["met"], c2["met"], fired, v["pending_reason"])
    if v["result"] != want:
        found.append(f"result is {v['result']}, the clauses give {want}")
    if (v["result"] == "pending") != (v["pending_reason"] is not None):
        found.append("pending_reason and result disagree")
    return found


def _mut(doc: dict, edit) -> dict:
    out = copy.deepcopy(doc)
    edit(out)
    return out


@pytest.mark.parametrize("path", [COMMITTED, FIXTURE], ids=["committed", "fixture"])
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
