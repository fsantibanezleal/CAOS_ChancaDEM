"""Contract hp500-subspace 2.0.0: the stiff-subspace engine, the multi-fidelity engine and the nested stack held out on the
ten HP500 surveys against the setting-only line (data/derived/hp500/subspace.json, written by
data-pipeline/pipeline/hp500/subspace.py from hp500-backbone, hp500-loo and, when present, hp500-crusherbayes).
Producer side: the committed document and the provider tree validate against the schema, equal what the producer builds
from their own inputs and obey the rules the schema cannot state (every list has n values, every error is the percentage
error of its prediction, every paired row is the comparison module's for the same errors, every check is the conjunction
of its conditions and every condition follows its numbers, every verdict follows the written rule). Consumer side: a reader
that takes the verdict, the paired difference and its interval from the committed document. Adversarial: planted documents
that break the schema or the cross-field rules are rejected; a missing CrusherBayes document and a missing survey table
leave the document honest or absent."""
from __future__ import annotations

import copy
import json
import shutil

import contract_schemas as cs
import numpy as np
import pytest
from pipeline import pipeline as pl
from pipeline.core import readiness
from pipeline.hp500 import comparison, subspace

VERSION = (cs.ROOT / "VERSION").read_text(encoding="utf-8").strip()
COMMITTED = cs.ROOT / "data" / "derived" / "hp500"
FIXTURE = cs.FIXTURE_ROOT / "data" / "derived" / "hp500"


def _inputs(folder):
    cb_path = folder / "crusherbayes.json"
    return (cs.load_json(folder / "backbone.json"), cs.load_json(folder / "loo.json"),
            cs.load_json(cb_path) if cb_path.is_file() else None)


def cross_field_errors(doc: dict) -> list[str]:
    """The rules the schema cannot state (the schema description and the catalog row)."""
    found: list[str] = []
    n = doc["n"]
    idx = np.random.default_rng(doc["bootstrap"]["seed"]).integers(0, n, size=(doc["bootstrap"]["resamples"], n))
    for t in subspace.TARGETS:
        if len(doc["measured"][t]) != n or len(doc["reference"]["targets"][t]["ape_pct"]) != n:
            found.append(f"{t}: the measured or reference list is not {n} values")
    for m in doc["methods"]:
        rule, mid = m["rule"], m["id"]
        exploratory = tuple(t for t in subspace.TARGETS if m["targets"][t]["check"]["exploratory"])
        for t in subspace.TARGETS:
            block = m["targets"][t]
            measured = np.array(doc["measured"][t], dtype=float)
            if not (len(block["pred"]) == len(block["ape_pct"]) == len(block["folds"]) == n):
                found.append(f"{mid}/{t}: pred, ape_pct and folds are not {n} values each")
                continue
            ape = 100.0 * np.abs(np.array(block["pred"]) - measured) / measured
            if not np.allclose(ape, block["ape_pct"], atol=1e-4):
                found.append(f"{mid}/{t}: ape_pct is not the percentage error of pred")
            if abs(float(np.mean(block["ape_pct"])) - block["mape_pct"]) > 1e-4:
                found.append(f"{mid}/{t}: mape_pct is not the mean of ape_pct")
            ref = np.array(doc["reference"]["targets"][t]["ape_pct"])
            want = comparison.paired(np.array(block["ape_pct"]), ref, idx)
            if block["paired"] != want:
                found.append(f"{mid}/{t}: the paired row is not the comparison module's for the same errors")
            check = block["check"]
            if check["passes"] != all(check["conditions"].values()):
                found.append(f"{mid}/{t}: passes is not the conjunction of the conditions")
            num, cond = check["numbers"], check["conditions"]
            if rule == "accept_vs_setting_line":
                if num["mean_diff_pts"] != block["paired"]["mean_diff_pts"] or num["ci_upper"] != block["paired"]["ci95"][1]:
                    found.append(f"{mid}/{t}: the check reads numbers other than the paired row's")
                other = m["targets"][[x for x in subspace.TARGETS if x != t][0]]["paired"]["mean_diff_pts"]
                if num["other_target_mean_diff_pts"] != other:
                    found.append(f"{mid}/{t}: the other target's difference is not the other target's paired row")
                if cond != subspace.accept_conditions(num["mean_diff_pts"], num["ci_upper"], num["other_target_mean_diff_pts"]):
                    found.append(f"{mid}/{t}: the conditions do not follow the numbers and the accept rule")
            else:
                if cond != subspace.stack_conditions(num["margin_pts"], num["max_l1_weight_distance"]):
                    found.append(f"{mid}/{t}: the conditions do not follow the numbers and the stack rule")
                s = m["stack"][t]
                if abs(s["margin_pts"] - (s["best_member_mape_pct"] - block["mape_pct"])) > 1e-4:
                    found.append(f"{mid}/{t}: the margin is not the best member's MAPE minus the stack's")
                if s["best_member_mape_pct"] != min(s["member_mape_pct"].values()):
                    found.append(f"{mid}/{t}: the best member does not have the lowest MAPE")
                for f in block["folds"]:
                    if abs(sum(f["weights"].values()) - 1.0) > 1e-5 or min(f["weights"].values()) < 0:
                        found.append(f"{mid}/{t}: a weight vector is not on the simplex")
                if abs(s["max_l1_weight_distance"] - subspace.max_l1_distance([f["weights"] for f in block["folds"]])) > 1e-6:
                    found.append(f"{mid}/{t}: the weight distance is not the folds' maximum L1 distance")
        if m["leakage_free"]:
            want_verdict = subspace.method_verdict(rule, {t: m["targets"][t] for t in subspace.TARGETS}, exploratory)["verdict"]
        else:
            want_verdict = "not_evaluated"
        if m["verdict"]["verdict"] != want_verdict:
            found.append(f"{mid}: the verdict is {m['verdict']['verdict']}, the rule gives {want_verdict}")
        if (rule == "kill_stack") != (m["stack"] is not None):
            found.append(f"{mid}: the stack block does not match the rule")
    ids = [m["id"] for m in doc["methods"]]
    if ids[:3] != ["stiff_subspace", "multifidelity_discrepancy", "nested_stack"]:
        found.append("methods: not the stiff subspace, the multi-fidelity engine and the stack in order")
    if doc["crusherbayes"]["included"] != ("nested_stack_crusherbayes" in ids):
        found.append("crusherbayes.included disagrees with the methods")
    if not doc["crusherbayes"]["included"] and doc["crusherbayes"]["note"] is None:
        found.append("crusherbayes: absent without a note that says so")
    return found


@pytest.fixture(scope="module")
def built() -> dict:
    return subspace.build(*_inputs(COMMITTED), VERSION)


@pytest.mark.parametrize("folder", [COMMITTED, FIXTURE], ids=["committed", "fixture"])
def test_subspace_validates(folder) -> None:
    doc = cs.load_json(folder / "subspace.json")
    assert cs.errors("hp500-subspace", doc) == []
    assert cross_field_errors(doc) == []


def test_the_document_is_the_producer_applied_to_its_inputs(built: dict) -> None:
    for folder in (COMMITTED, FIXTURE):
        assert built == cs.load_json(folder / "subspace.json"), folder
    assert cs.errors("hp500-subspace", built) == []


def test_the_bootstrap_is_the_comparisons(built: dict) -> None:
    assert built["bootstrap"]["resamples"] == comparison.BOOT_RESAMPLES == 20000
    assert built["bootstrap"]["seed"] == comparison.BOOT_SEED == 42
    assert built["bootstrap"]["quantiles"] == list(comparison.QUANTILES)
    # the B-lin of the reference is the one of the comparison document of the same inputs
    comp = cs.load_json(COMMITTED / "comparison.json")
    for t in subspace.TARGETS:
        blin = next(m for m in comp["targets"][t]["methods"] if m["id"] == "B_lin")
        assert built["reference"]["targets"][t]["mape_pct"] == blin["mape_pct"]


def test_the_consumer_reads_the_committed_document() -> None:
    """What the report, the notebooks and the posts read: per method and target the MAPE, the paired difference with its
    interval and the verdict; every one is present and typed."""
    doc = cs.load_json(COMMITTED / "subspace.json")
    assert {m["id"] for m in doc["methods"]} >= {"stiff_subspace", "multifidelity_discrepancy", "nested_stack"}
    for m in doc["methods"]:
        assert m["verdict"]["verdict"] in ("accepted", "killed", "retained", "not_evaluated")
        for t in subspace.TARGETS:
            block = m["targets"][t]
            lo, hi = block["paired"]["ci95"]
            assert isinstance(block["mape_pct"], float) and lo <= block["paired"]["mean_diff_pts"] <= hi
            assert isinstance(block["check"]["passes"], bool)


def test_adversarial_without_crusherbayes_the_stack_runs_without_that_member_and_says_so(built: dict) -> None:
    backbone, loo, _ = _inputs(COMMITTED)
    doc = subspace.build(backbone, loo, None, VERSION)
    assert cs.errors("hp500-subspace", doc) == []
    assert cross_field_errors(doc) == []
    assert doc["crusherbayes"]["included"] is False
    assert "CrusherBayes" in doc["crusherbayes"]["note"]["en"] and "CrusherBayes" in doc["crusherbayes"]["note"]["es"]
    assert doc["inputs"]["crusherbayes"] is None
    assert [m["id"] for m in doc["methods"]] == ["stiff_subspace", "multifidelity_discrepancy", "nested_stack"]
    # the stiff-subspace and multi-fidelity rows do not read CrusherBayes: the same with and without it
    assert doc["methods"][0] == built["methods"][0] and doc["methods"][1] == built["methods"][1]
    # the strict stack never reads CrusherBayes either
    assert doc["methods"][2] == built["methods"][2]


def test_the_stack_with_crusherbayes_is_labelled_exploratory_and_not_judged(built: dict) -> None:
    row = next(m for m in built["methods"] if m["id"] == "nested_stack_crusherbayes")
    assert row["leakage_free"] is False and row["verdict"]["verdict"] == "not_evaluated"
    assert "crusherbayes" in row["stack"]["tph"]["members"]


def test_adversarial_a_missing_survey_table_writes_nothing_and_readiness_says_missing(tmp_path) -> None:
    out = pl.PipelinePaths(root=tmp_path / "derived", manifests=tmp_path / "derived" / "manifests", models=tmp_path / "models",
                           params_csv=tmp_path / "none.csv", surveys_csv=tmp_path / "none.csv")
    assert pl.write_subspace(out) is None
    assert not (out.root / "hp500" / "subspace.json").exists()
    doc = readiness.compute(repo_root=cs.ROOT, derived_root=out.root, models_dir=out.models, surveys_csv=tmp_path / "none.csv")
    row = next(r for r in doc["contracts"] if r["id"] == "hp500-subspace")
    assert row["state"] == "missing"


def test_a_stale_subspace_document_is_stale_in_readiness(tmp_path) -> None:
    derived = tmp_path / "derived"
    (derived / "hp500").mkdir(parents=True)
    shutil.copyfile(COMMITTED / "subspace.json", derived / "hp500" / "subspace.json")
    doc = json.loads((derived / "hp500" / "subspace.json").read_text(encoding="utf-8"))
    doc["engine_version"] = VERSION.rsplit(".", 1)[0] + (".002" if VERSION.endswith(".001") else ".001")   # a version that is not VERSION
    (derived / "hp500" / "subspace.json").write_text(json.dumps(doc), encoding="utf-8")
    ready = readiness.compute(repo_root=cs.ROOT, derived_root=derived, models_dir=tmp_path / "models")
    assert next(r for r in ready["contracts"] if r["id"] == "hp500-subspace")["state"] == "stale"


# ---- adversarial: planted documents that break the contract are rejected ---------------------------------------------
def _mut(doc: dict, edit) -> dict:
    out = copy.deepcopy(doc)
    edit(out)
    return out


def test_adversarial_drifted_documents_are_rejected() -> None:
    good = cs.load_json(COMMITTED / "subspace.json")
    schema_breaks = {
        "a verdict outside the enum": _mut(good, lambda d: d["methods"][0]["verdict"].update(verdict="maybe")),
        "a method without its rule": _mut(good, lambda d: d["methods"][1].pop("rule")),
        "a p_better above 1": _mut(good, lambda d: d["methods"][0]["targets"]["kW"]["paired"].update(p_better=1.5)),
        "an unknown field": _mut(good, lambda d: d.update(extra=1)),
        "a method id not in the enum": _mut(good, lambda d: d["methods"][0].update(id="A9")),
    }
    for name, doc in schema_breaks.items():
        assert cs.errors("hp500-subspace", doc), name
    cross_breaks = {
        "an interval that is not the bootstrap's": _mut(good, lambda d: d["methods"][0]["targets"]["tph"]["paired"].update(ci95=[-50.0, -40.0, ][:2])),
        "a verdict the rule does not give": _mut(good, lambda d: d["methods"][0]["verdict"].update(
            verdict="accepted" if good["methods"][0]["verdict"]["verdict"] == "killed" else "killed")),
        "a pass that is not the conjunction": _mut(good, lambda d: d["methods"][0]["targets"]["tph"]["check"].update(
            passes=not good["methods"][0]["targets"]["tph"]["check"]["passes"])),
        "a prediction that is not its error": _mut(good, lambda d: d["methods"][1]["targets"]["kW"]["pred"].__setitem__(0, 1.0)),
        "a weight vector off the simplex": _mut(good, lambda d: d["methods"][2]["targets"]["tph"]["folds"][0]["weights"].update(
            {next(iter(good["methods"][2]["targets"]["tph"]["folds"][0]["weights"])): 7.0})),
    }
    for name, doc in cross_breaks.items():
        assert cross_field_errors(doc), name
