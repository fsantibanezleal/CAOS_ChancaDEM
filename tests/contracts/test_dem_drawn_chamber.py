"""Contract dem-drawn-chamber 1.0.0: the runs of the laboratory jaw in the chamber its paper draws, which of them count and what they give at each fitted friction
(data/derived/dem/drawn-chamber.json, written by data-pipeline/pipeline/dem/drawn_chamber.py; DM-081).

Producer side: the document of the provider tree and the one built from a planted study validate against the schema and obey the rules the schema cannot state. Consumer side: a reader that takes
the sections, the runs, the fitted frictions and the energies from the document. Adversarial: documents that break the schema or a cross-field rule, one at a time, are rejected."""
from __future__ import annotations

import copy
import json
import math
import re

import contract_schemas as cs
import pytest

pytest.importorskip("crushdem.machines.jaw_drawn", reason="the drawn chamber is in crushdem 0.12.0 and later")

from test_drawn_chamber import planted_account, planted_folder, planted_run, planted_runs  # noqa: E402

from pipeline.dem import drawn_chamber as dc  # noqa: E402

PROVIDER = cs.FIXTURE_ROOT / "data" / "derived" / "dem" / "drawn-chamber.json"
FEEDS = ["63/52", "31.5/26.5", "16/13.2"]
PATH_LIKE = re.compile(r"[A-Za-z]:[\\/]|\\|^/|/Users/|/home/")
LOCKED_COUNTS = ("friction_from_coarse_feed", "corrected")
PARTS = ("net", "breaks", "rolling", "sliding", "damping", "returned")


@pytest.fixture(scope="module")
def planted(tmp_path_factory) -> dict:
    """A study with every kind of run: complete, drained, locked, choked, at the overlap limit, and with nothing passed."""
    runs = [r for r in planted_runs() if not (r["set"] == "corrected" and r["feed_class"] == "63/52" and r["seed"] > 1)]
    runs += [planted_run("corrected", "63/52", 1.1, 0.5, seed=2, status="stalled", held=0.12, energy=planted_account(700.0, 500.0)),
             planted_run("corrected", "63/52", 0.5, 0.2, seed=3, status="stalled", held=0.9, waiting=2.0, energy=planted_account(9000.0, 500.0)),
             planted_run("friction_from_coarse_feed", "63/52", 1.3, 0.7, mu=0.63, status="stalled", held=0.05), planted_run("friction_from_coarse_feed", "31.5/26.5", 1.0, 1.0, seed=2, status="overlap_error")]
    runs.append({**planted_run("published_model", "63/52", 0.0, 0.1, mu=None, case="published_replacement", throw=0.0057, status="stalled", held=1.0, waiting=5.0), "product": None})
    return json.loads(json.dumps(dc.build("0.0.0", planted_folder(tmp_path_factory.mktemp("drawn"), runs))))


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
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)


def _entry(r: dict, rules: dict) -> str | None:
    """Whether a run counts, read from its own row and the limits the document states: written apart from the module."""
    if r["status"] == "complete":
        return "complete"
    if r["status"] != "stalled":
        return None
    passed = r["batch_kg"] - r["held_kg"] - r["waiting_kg"]
    if passed >= rules["drained_share"] * r["batch_kg"] - 1e-9:
        return "drained"
    ok = r["held_kg"] <= rules["locked_share"] * r["batch_kg"] and r["waiting_kg"] <= rules["waiting_share"] * r["batch_kg"]
    return "locked" if ok and r["set"] in LOCKED_COUNTS else None


def _run_errors(i: int, r: dict, rules: dict) -> list[str]:
    where, found = f"run {i}", []
    if r["entry"] != _entry(r, rules):
        found.append(f"{where}: its entry does not follow from how it ended")
    if (r["entry"] is None) != (r["ratios"] is None):
        found.append(f"{where}: ratios without an entry, or an entry without ratios")
    if r["last_passage"] > r["strokes"]:
        found.append(f"{where}: the last passage is after the end of the run")
    if (r["p80_mm"] is None) != (r["passing"] is None):
        found.append(f"{where}: a size without a product, or the reverse")
    if r["passing"] is not None and (steps := [r["passing"][k] for k in ("4", "4.75", "6.7", "8", "9.5", "13.2")]) != sorted(steps):
        found.append(f"{where}: less passes a wider sieve")
    if (q := r["ratios"]) is not None:
        if not _close(q["energy"], q["net_power"] / q["throughput"]):
            found.append(f"{where}: energy is not the power ratio over the throughput ratio")
        whole = r["ratios_whole_run"]
        if r["entry"] == "complete" and not (_close(q["throughput"], whole["throughput"]) and _close(q["net_power"], whole["net_power"])):
            found.append(f"{where}: a complete run is read whole")
        if r["entry"] != "complete" and q["throughput"] < whole["throughput"] * 0.998:
            found.append(f"{where}: a run read to its last passage passes less than over its whole life")
    return found


def cross_field_errors(doc: dict) -> list[str]:
    """The rules the schema cannot state (the schema description and the catalog row)."""
    rules, box = doc["rules"], doc["rules"]["box"]
    found = [f"a local path in {s!r}" for s in _strings(doc) if PATH_LIKE.search(s)]
    for i, r in enumerate(doc["runs"]):
        found += _run_errors(i, r, rules)
    for block in ("measured",):
        if [m["feed_class"] for m in doc[block]] != FEEDS:
            found.append(f"{block}: not the three feeds once, from coarse to fine")
        for m in doc[block]:
            if not math.isclose(m["energy_j_kg"], 3.6e6 * m["net_power_kw"] / m["throughput_kg_h"], rel_tol=1e-9):
                found.append(f"measured {m['feed_class']}: the energy is not the net power over the throughput")
    c = doc["chamber"]
    if not math.isclose(c["closed_deg"], c["open_deg"] + c["turn_deg"], abs_tol=1e-9) or c["largest_sphere_open_mm"] <= c["largest_sphere_closed_mm"]:
        found.append("chamber: the closed chamber is not the open one turned")
    for x in c["resting"]:
        if not _close(x["holding_friction"], math.tan(math.radians(x["angle_deg"]) / 2)):
            found.append(f"chamber: the friction that holds a sphere at {x['feed_class']} is not that of its angle")
    for s in doc["fitted"]:
        found += _fitted_errors(doc, s, box)
    found += _account_errors(doc)
    return found


def _fitted_errors(doc: dict, s: dict, box: dict) -> list[str]:
    where, found, seeds = f"{s['set']} at {s['friction']:g}", [], doc["rules"]["seeds"]
    if [f["feed_class"] for f in s["feeds"]] != FEEDS:
        return [f"{where}: not the three feeds once, from coarse to fine"]
    failed = short = False
    for f in s["feeds"]:
        mine = [r for r in doc["runs"] if (r["set"], r["feed_class"], r["breakage"]) == (s["set"], f["feed_class"], "energy") and _close(r["friction"], s["friction"])]
        g = [r["ratios"] for r in mine if r["entry"] is not None]
        if (f["runs"], f["counted"]) != (len(mine), len(g)):
            found.append(f"{where}, {f['feed_class']}: the runs made and counted are not those of the document")
        if any((f[k] is None) == bool(g) for k in ("ratios", "p80_mm", "largest_gap_points", "inside")):
            found.append(f"{where}, {f['feed_class']}: a mean needs a run that counts, and has one then")
            continue
        if g:
            want = {q: math.exp(sum(math.log(x[q]) for x in g) / len(g)) for q in ("throughput", "net_power")}
            if not all(_close(f["ratios"][q], v) for q, v in want.items()) or not _close(f["ratios"]["energy"], want["net_power"] / want["throughput"]):
                found.append(f"{where}, {f['feed_class']}: the ratios are not the geometric means of the runs that count")
            inside = all(box[q][0] <= f["ratios"][q] <= box[q][1] for q in want)
            if f["inside"] != inside:
                found.append(f"{where}, {f['feed_class']}: inside does not follow from the box")
            failed |= not inside and (f["counted"] == seeds or f["runs"] >= seeds)
        failed |= not g and f["runs"] >= seeds
        short |= f["runs"] < seeds
    want = "outside" if failed else "pending" if short else "inside"
    if s["result"] != want:
        found.append(f"{where}: the result is {s['result']}, its feeds give {want}")
    return found


def _account_errors(doc: dict) -> list[str]:
    found, last = [], doc["fitted"][-1]
    for a in doc["account"]:
        g = [r["account_j_kg"] for r in doc["runs"] if r["set"] == "corrected" and r["feed_class"] == a["feed_class"] and r["entry"] and _close(r["friction"], last["friction"]) and r["account_j_kg"]]
        if a["runs"] != len(g) or not g or not all(_close(a[k], sum(x[k] for x in g) / len(g)) for k in PARTS) or a["closure"] != max(x["closure"] for x in g):
            found.append(f"account at {a['feed_class']}: not the mean over the runs that count")
    return found


def test_the_document_validates(planted) -> None:
    for doc in (cs.load_json(PROVIDER), planted):
        assert cs.errors("dem-drawn-chamber", doc) == []
        assert cross_field_errors(doc) == []


def test_the_planted_study_holds_every_kind_of_run(planted) -> None:
    assert {(r["status"], r["entry"]) for r in planted["runs"]} == {("complete", "complete"), ("stalled", "drained"), ("stalled", "locked"), ("stalled", None), ("overlap_error", None)}
    assert any(r["passing"] is None for r in planted["runs"]) and {s["result"] for s in planted["fitted"]} == {"outside", "pending"}
    assert next(a for a in planted["account"] if a["feed_class"] == "63/52")["runs"] == 2


def test_the_consumer_reads_the_committed_document() -> None:
    """What the page and the report take: the two sections, where a rock rests, each fitted friction with its feeds, and the energies beside the measured one."""
    doc = cs.load_json(PROVIDER)
    for name in ("flat", "drawn"):
        assert all(len(doc["chamber"]["outlines_mm"][name][k]) >= 2 for k in ("fixed", "swing_open", "swing_closed"))
    assert [x["feed_class"] for x in doc["chamber"]["resting"]] == FEEDS
    assert [s["friction"] for s in doc["fitted"]] == [0.32, 0.6, 0.6]
    least = {(r["law"], r["down_to_mm"], r["feed_class"]): r["j_kg"] for r in doc["least_energy"]["rows"]}
    assert all((law, 7.5, f) in least for law in ("breakage forces of the paper", "impact tests of a gneiss") for f in FEEDS)
    assert all(a["breaks"] < a["net"] for a in doc["account"])


def _find(doc: dict, **want) -> dict:
    return next(r for r in doc["runs"] if all(r[k] == v for k, v in want.items()))


def _set(path: str, value):
    """An edit that puts ``value`` at a dotted path of the document."""
    def edit(doc):
        *head, last = path.split(".")
        for k in head:
            doc = doc[int(k) if k.lstrip("-").isdigit() else k]
        doc[int(last) if last.lstrip("-").isdigit() else last] = value
    return edit


BREAKS_A_RULE = {
    "a choked run that counts": lambda d: _find(d, set="corrected", entry=None).update(entry="locked", ratios={"throughput": 1.0, "net_power": 1.0, "energy": 1.0}),
    "a run at the overlap limit that counts": lambda d: _find(d, status="overlap_error").update(entry="drained", ratios={"throughput": 1.0, "net_power": 1.0, "energy": 1.0}),
    "a locked run of an early set": lambda d: _find(d, entry="locked").update(set="friction_from_middle_feed"),
    "a complete run read to its last passage": lambda d: _find(d, entry="complete")["ratios_whole_run"].update(throughput=0.1),
    "a stopped run read slower than whole": lambda d: _find(d, entry="drained")["ratios_whole_run"].update(throughput=99.0),
    "an energy that is not power over throughput": lambda d: _find(d, entry="complete")["ratios"].update(energy=9.0),
    "a last passage after the end": lambda d: _find(d, entry="locked").update(last_passage=999),
    "a sieve curve that falls": lambda d: _find(d, entry="complete")["passing"].update({"13.2": 1.0}),
    "a product without its size": lambda d: _find(d, entry="complete").update(p80_mm=None),
    "an arithmetic mean": lambda d: d["fitted"][2]["feeds"][0]["ratios"].update(throughput=(1.2 + 1.1) / 2),
    "a feed with a run left out": lambda d: d["fitted"][2]["feeds"][0].update(runs=2),
    "a mean of no run": lambda d: d["fitted"][0]["feeds"][0].update(ratios={"throughput": 1.0, "net_power": 1.0, "energy": 1.0}),
    "inside against the box": lambda d: d["fitted"][2]["feeds"][0].update(inside=True),
    "a result that forgets a feed that choked": _set("fitted.0.result", "inside"),
    "a pending set called outside": _set("fitted.1.result", "outside"),
    "a feed out of order": lambda d: d["fitted"][0]["feeds"].reverse(),
    "an account with the choked run in it": lambda d: d["account"][0].update(net=3000.0),
    "an account of other runs": lambda d: d["account"][0].update(runs=3),
    "a measured energy of another feed": lambda d: d["measured"][0].update(energy_j_kg=636.0),
    "a holding friction of another angle": lambda d: d["chamber"]["resting"][0].update(holding_friction=0.2),
    "a closed chamber wider than the open one": lambda d: d["chamber"].update(closed_deg=30.0),
    "a local path": _set("least_energy.package", "E:/_Training/x"),
}
BREAKS_THE_SCHEMA = {
    "another form": _set("schema", "chancadem.dem.drawn-chamber/v2"),
    "a field nobody declared": _set("runs.0.note", "x"),
    "a set nobody made": _set("runs.0.set", "unit_ge"),
    "a feed the paper did not test": _set("runs.0.feed_class", "8/6"),
    "a negative mass": _set("runs.0.held_kg", -1.0),
    "a result outside its three words": _set("fitted.0.result", "accepted"),
    "no rules": lambda d: d.pop("rules"),
    "no chamber": lambda d: d.pop("chamber"),
    "a law nobody named": _set("least_energy.rows.0.law", "Bond"),
    "a seed that is a word": _set("runs.0.seed", "one"),
}


@pytest.mark.parametrize("name", BREAKS_A_RULE)
def test_adversarial_a_document_that_breaks_a_rule_the_schema_cannot_state_is_rejected(planted, name) -> None:
    doc = copy.deepcopy(planted)
    BREAKS_A_RULE[name](doc)
    assert cross_field_errors(doc), name


@pytest.mark.parametrize("name", BREAKS_THE_SCHEMA)
def test_adversarial_a_document_that_breaks_the_schema_is_rejected(planted, name) -> None:
    doc = copy.deepcopy(planted)
    BREAKS_THE_SCHEMA[name](doc)
    assert cs.errors("dem-drawn-chamber", doc), name


def test_adversarial_a_number_that_is_not_finite_is_never_written(planted, tmp_path) -> None:
    doc = copy.deepcopy(planted)
    doc["account"][0]["net"] = math.inf
    with pytest.raises(ValueError):
        dc.write(doc, tmp_path)
    assert not (tmp_path / dc.DOCUMENT_REL).exists()
