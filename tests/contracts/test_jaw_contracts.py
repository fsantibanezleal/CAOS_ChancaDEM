"""Contracts jaw-test, jaw-tests-external and jaw-tests-study 1.0.0: the 23 published jaw tests
(data/examples/jaw-tests.csv), the stored predictions of the pretrained model and the study document
(data/derived/jaw-tests/study.json, written by data-pipeline/pipeline/jawtests/). Producer side: inputs and documents
validate, the document equals what the producer gives for its inputs and its stored choices, and its numbers follow from
each other. Consumer side: a reader that takes the outcome, the means and the comparison from the committed document.
Adversarial: rejected rows, absent inputs and planted documents."""
from __future__ import annotations

import copy
import shutil

import contract_schemas as cs
import numpy as np
import pytest
from pipeline import pipeline as pl
from pipeline.core import readiness
from pipeline.jawtests import check, external, study, tests

VERSION = (cs.ROOT / "VERSION").read_text(encoding="utf-8").strip()
COMMITTED = cs.ROOT / "data" / "derived" / "jaw-tests" / "study.json"
FIXTURE = cs.FIXTURE_ROOT / "data" / "derived" / "jaw-tests" / "study.json"
CSV = cs.ROOT / "data" / "examples" / "jaw-tests.csv"
STORED = cs.ROOT / "data" / "examples" / "jaw-tests-tabpfn.json"


def _doc() -> dict:
    return cs.load_json(COMMITTED)


def _close(a, b, tol: float, path: str = "$") -> None:
    if isinstance(a, dict):
        assert set(a) == set(b), path
        for k in a:
            _close(a[k], b[k], tol, f"{path}.{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), path
        for i, (x, y) in enumerate(zip(a, b)):
            _close(x, y, tol, f"{path}[{i}]")
    elif isinstance(a, float) or isinstance(b, float):
        assert abs(a - b) <= tol, f"{path}: {a} != {b}"
    else:
        assert a == b, path


def test_the_table_validates_and_is_the_published_one() -> None:
    report = tests.read_tests(CSV)
    assert report.rejected == [] and [t.test for t in report.accepted] == list(tests.PUBLISHED)
    assert tests.is_published(report) and len(report.accepted) == 23
    for t in report.accepted:
        assert cs.errors("jaw-test", t.record()) == []
    assert cs.errors("jaw-test", cs.load_json(cs.CONTRACTS / "examples" / "jaw-test.json")) == []
    assert cs.load_json(cs.CONTRACTS / "examples" / "jaw-test.json") == report.accepted[0].record()


def _rows() -> list[dict]:
    from pipeline.io.formats import read_csv_rows

    return read_csv_rows(CSV)


@pytest.mark.parametrize("name,change,reason", [
    ("a missing cell", {"feed_kg_to_16_mm": ""}, "missing or empty"),
    ("a negative mass", {"product_g_from_1_mm": "-3"}, "outside"),
    ("a feed of zero mass", {f"feed_kg_to_{s}_mm": "0" for s in ("12.4", "16", "22.4", "31.5", "45", "63", "128", "250")}, "feed has no mass"),
    ("a name used twice", {"test": "p1_1", "mixture": "p1"}, "duplicate"),
    ("an unknown mixture", {"mixture": "p9"}, "mixture"),
    ("text in a number", {"specific_energy_j_kg": "n/a"}, "not a number"),
    ("no energy outside the left-out test", {"specific_energy_j_kg": ""}, "specific_energy_j_kg"),
])
def test_adversarial_a_bad_row_is_rejected_with_its_reason(name, change, reason) -> None:
    rows = _rows()
    rows[4] = {**rows[4], **change}
    report = tests.validate_rows(rows)
    assert len(report.rejected) == 1 and reason in report.rejected[0][1], (name, report.rejected)
    assert len(report.accepted) == 22 and not tests.is_published(report)


def test_the_stored_predictions_validate_and_name_their_weights() -> None:
    stored = cs.load_json(STORED)
    assert cs.errors("jaw-tests-external", stored) == []
    assert cs.errors("jaw-tests-external", cs.load_json(cs.CONTRACTS / "examples" / "jaw-tests-external.json")) == []
    read = external.read_external(STORED)
    assert read.reason is None and read.data == stored
    w = stored["weights"]
    assert stored["name"] and len(w["sha256"]) == 64 and w["license"] and stored["protocol"]


def test_the_study_validates() -> None:
    for path in (COMMITTED, FIXTURE):
        doc = cs.load_json(path)
        assert cs.errors("jaw-tests-study", doc) == []
        assert check.errors(doc) == []


def test_the_document_reproduces_the_errors_the_authors_print() -> None:
    """Bortnowski et al. 2026, Table 1 (p.14): leave-one-out errors of their regressions: dust 0.789 and oversize 2.039
    points (the fraction over 4 mm), specific energy 122.60 J/kg."""
    methods = {m["id"]: m for m in _doc()["methods"]}
    two = methods["two_term_regression"]["protocols"]["one_out"]
    assert abs(two["mean_dust"] - 0.789) < 0.001 and abs(two["mean_over_4mm"] - 2.039) < 0.002
    assert abs(methods["d80_regression"]["energy"]["one_out"]["mean_error"] - 122.60) < 0.05


def test_the_study_is_the_producer_applied_to_its_inputs_and_choices() -> None:
    doc = _doc()
    table = tests.read_tests(CSV).accepted
    rebuilt = study.build(table, external.read_external(STORED).data, VERSION, reuse=doc)
    _close(rebuilt, doc, 0.002)
    assert check.errors(rebuilt) == []


def test_the_full_bake_takes_the_choices_of_the_released_study_and_gives_it_back(tmp_path, monkeypatch) -> None:
    """run.py all fits with the stored choices: no search runs, and the document is the released one."""
    monkeypatch.setattr(study.methods, "minimise", lambda *a, **k: pytest.fail("a search ran in the full bake"))
    paths = _paths(tmp_path)
    assert pl.write_jaw_tests(paths, search=False) == pl.JAW_FILE
    _close(cs.load_json(paths.root / pl.JAW_FILE), _doc(), 0.002)


def test_adversarial_choices_of_other_code_or_other_tests_are_not_taken() -> None:
    """When this fails on the committed document, its choices are of another version of the methods: run `run.py jaw-tests`."""
    doc, table = _doc(), tests.read_tests(CSV).accepted
    assert study.stored_choices(doc, table) is doc, "run `python data-pipeline/run.py jaw-tests`: the study's choices are of other code or other tests"
    assert study.stored_choices({**doc, "methods_sha256": "0" * 64}, table) is None
    moved = [table[1], table[0], *table[2:]]
    assert study.stored_choices(doc, moved) is None and study.stored_choices(None, table) is None


def test_the_consumer_reads_the_committed_document() -> None:
    doc = _doc()
    assert [m["id"] for m in doc["methods"]] == [m.id for m in study.ALL_METHODS]
    for quantity in ("product", "energy"):
        for protocol in ("one_out", "mixture_out"):
            row = doc["comparison"][quantity][protocol]
            lo, hi = row["interval"]
            assert isinstance(row["difference"], float) and lo <= row["difference"] <= hi
        assert doc["outcome"][quantity]["outcome"] in ("accepted", "not_accepted")
    assert doc["outcome"]["product"]["outcome"] == doc["outcome"]["energy"]["outcome"] == "not_accepted"


def test_adversarial_without_the_stored_predictions_the_study_says_so(tmp_path) -> None:
    table = tests.read_tests(CSV).accepted
    doc = _doc()
    absent = external.read_external(tmp_path / "none.json")
    assert absent.data is None and absent.reason["en"]
    short = copy.deepcopy(cs.load_json(STORED))
    short["tests"] = short["tests"][:-1]
    for key in ("one_out", "mixture_out", "energy_one_out", "energy_mixture_out"):
        short[key] = short[key][:-1]
    short_path = tmp_path / "short.json"
    import json

    short_path.write_text(json.dumps(short), encoding="utf-8")
    other = external.read_external(short_path)
    assert other.data is None and other.reason != absent.reason
    for read in (absent, other):
        built = study.build(table, read.data, VERSION, reuse=doc, missing_reason=read.reason)
        assert cs.errors("jaw-tests-study", built) == [] and check.errors(built) == []
        assert "tabpfn" not in [m["id"] for m in built["methods"]]
        assert built["stored_predictions"] == {"included": False, "reason": read.reason}


def _paths(tmp_path, **kw):
    out = tmp_path / "derived"
    return pl.PipelinePaths(root=out, manifests=out / "manifests", models=tmp_path / "models", params_csv=tmp_path / "none.csv",
                            surveys_csv=tmp_path / "none.csv", **kw)


def test_adversarial_a_missing_table_writes_nothing_and_readiness_says_missing(tmp_path) -> None:
    paths = _paths(tmp_path, jaw_csv=tmp_path / "none.csv")
    (paths.root / "jaw-tests").mkdir(parents=True)
    (paths.root / "jaw-tests" / "study.json").write_text("{}", encoding="utf-8")   # a stale document
    assert pl.write_jaw_tests(paths) is None
    assert not (paths.root / "jaw-tests" / "study.json").exists()
    doc = readiness.compute(repo_root=cs.ROOT, derived_root=paths.root, models_dir=paths.models, jaw_csv=tmp_path / "none.csv")
    rows = {r["id"]: r for r in doc["contracts"]}
    assert rows["jaw-test"]["state"] == "missing" and rows["jaw-tests-study"]["state"] == "missing"


def test_adversarial_a_table_with_a_rejected_row_writes_nothing_and_says_how_many(tmp_path) -> None:
    bad = tmp_path / "jaw.csv"
    text = CSV.read_text(encoding="utf-8").replace("p1_2,p1,2.57", "p1_2,p1,-2.57")
    bad.write_text(text, encoding="utf-8")
    paths = _paths(tmp_path, jaw_csv=bad)
    assert pl.write_jaw_tests(paths) is None
    doc = readiness.compute(repo_root=cs.ROOT, derived_root=paths.root, models_dir=paths.models, jaw_csv=bad)
    row = next(r for r in doc["contracts"] if r["id"] == "jaw-test")
    assert row["state"] == "partial" and row["missing"] == ["p1_2"] and row["reason"]["en"].startswith("1 of 23")


def test_a_study_without_the_stored_predictions_is_partial_in_readiness(tmp_path) -> None:
    derived = tmp_path / "derived"
    (derived / "jaw-tests").mkdir(parents=True)
    doc = study.build(tests.read_tests(CSV).accepted, None, VERSION, reuse=_doc(),
                      missing_reason=external.read_external(tmp_path / "none.json").reason)
    from pipeline.io.formats import write_json

    write_json(derived / "jaw-tests" / "study.json", doc)
    ready = readiness.compute(repo_root=cs.ROOT, derived_root=derived, models_dir=tmp_path / "models", jaw_external=tmp_path / "none.json")
    rows = {r["id"]: r for r in ready["contracts"]}
    assert rows["jaw-tests-study"]["state"] == "partial" and rows["jaw-tests-study"]["missing"] == ["tabpfn"]
    assert rows["jaw-tests-external"]["state"] == "missing"


def test_a_stale_study_is_stale_in_readiness(tmp_path) -> None:
    derived = tmp_path / "derived"
    (derived / "jaw-tests").mkdir(parents=True)
    shutil.copyfile(COMMITTED, derived / "jaw-tests" / "study.json")
    cs.edit(derived / "jaw-tests" / "study.json", lambda d: d.update(engine_version=d["engine_version"] + "-other"))
    ready = readiness.compute(repo_root=cs.ROOT, derived_root=derived, models_dir=tmp_path / "models")
    assert next(r for r in ready["contracts"] if r["id"] == "jaw-tests-study")["state"] == "stale"


def test_adversarial_drifted_documents_are_rejected() -> None:
    good = _doc()

    def planted(change):
        out = copy.deepcopy(good)
        change(out)
        return out

    def operator(d):
        return d["methods"][0]

    schema_breaks = {
        "a field outside the schema": planted(lambda d: d.update(extra=1)),
        "an unknown outcome word": planted(lambda d: d["outcome"]["product"].update(outcome="killed")),
        "a method id outside the enum": planted(lambda d: operator(d).update(id="magic")),
        "a method without its choices": planted(lambda d: operator(d)["protocols"]["one_out"].pop("choices")),
    }
    for name, doc in schema_breaks.items():
        assert cs.errors("jaw-tests-study", doc), name

    def other(d):
        return d["comparison"]["product"]["one_out"]

    cross_breaks = {
        "an outcome the rule does not give": planted(lambda d: d["outcome"]["product"].update(outcome="accepted")),
        "a clause that does not follow": planted(lambda d: d["outcome"]["energy"]["clauses"].update(interval_below_zero=True)),
        "an error that is not its prediction's": planted(lambda d: operator(d)["protocols"]["one_out"]["errors"].__setitem__(0, 0.001)),
        "a prediction altered": planted(lambda d: operator(d)["protocols"]["one_out"]["predictions"][0].__setitem__(9, 99.9)),
        "a prediction that falls with the sieve": planted(lambda d: operator(d)["protocols"]["mixture_out"]["predictions"][3].__setitem__(5, 0.0)),
        "a mean that is not the errors'": planted(lambda d: operator(d)["protocols"]["one_out"].update(mean_error=1.0)),
        "a best alternative that is not the best": planted(lambda d: other(d).update(best_alternative="mean")),
        "a difference that is not the errors'": planted(lambda d: other(d).update(difference=-1.0)),
        "an interval that is not the bootstrap's": planted(lambda d: other(d).update(interval=[-3.0, -2.0])),
        "a count of better tests": planted(lambda d: other(d).update(better_in=22)),
        "a left-out error": planted(lambda d: operator(d)["left_out"].update(error=0.0)),
        "an energy error": planted(lambda d: operator(d)["energy"]["mixture_out"]["errors"].__setitem__(2, 1.0)),
        "a fold that holds out its training test": planted(lambda d: d["protocols"][0]["folds"][0].append("p1_2")),
    }
    for name, doc in cross_breaks.items():
        assert cs.errors("jaw-tests-study", doc) == [], name
        assert check.errors(doc), name


def test_the_means_are_the_studies() -> None:
    """The mean errors of the port equal those of the study it ports, within 0.005 points (energy 0.005 J/kg)."""
    want = {  # one out, mixture out, dust, the fraction over 4 mm, energy one out, energy mixture out
        "feed_operator": (2.284, 2.425, 0.822, 2.211, 155.90, 162.99),
        "mean": (2.702, 2.848, 0.811, 2.772, 139.59, 135.91),
        "two_term_regression": (2.288, 2.284, 0.789, 2.038, 149.95, 148.87),
        "d80_regression": (2.721, 2.775, 0.789, 2.927, 122.57, 131.48),
        "ridge": (2.284, 2.665, 0.797, 2.167, 162.60, 194.25),
        "partial_least_squares": (2.421, 2.947, 0.788, 2.309, 190.41, 186.03),
        "gaussian_process": (2.385, 2.697, 0.829, 2.271, 163.12, 142.16),
        "population_balance": (2.867, 3.000, 1.079, None, None, None),  # with the engine's closing of the breakage columns; the study's first run let the mass under the grid leave (3.169, 3.270)
        "tabpfn": (2.501, 2.895, 0.836, 2.466, 143.37, 131.26),
        "feed_operator_superposition": (2.264, 2.461, 0.811, 2.095, None, None),
        "feed_operator_rough_feed": (2.300, 2.986, 0.820, 2.175, None, None),
        "feed_operator_rough_sieves": (2.286, 2.532, 0.850, 2.102, None, None),
    }
    doc = _doc()
    for m in doc["methods"]:
        one, mix, dust, over, e1, e2 = want[m["id"]]
        got = m["protocols"]
        assert np.allclose([got["one_out"]["mean_error"], got["mixture_out"]["mean_error"], got["one_out"]["mean_dust"]], [one, mix, dust], atol=0.005), m["id"]
        assert over is None or abs(got["one_out"]["mean_over_4mm"] - over) < 0.005, m["id"]
        if e1 is not None:
            assert np.allclose([m["energy"]["one_out"]["mean_error"], m["energy"]["mixture_out"]["mean_error"]], [e1, e2], atol=0.005 + 0.005), m["id"]
        else:
            assert m["energy"] is None
    rows = doc["comparison"]["product"]
    assert rows["one_out"]["best_alternative"] == "ridge" and rows["mixture_out"]["best_alternative"] == "two_term_regression"
    assert abs(rows["one_out"]["difference"]) < 0.005 and abs(rows["mixture_out"]["difference"] - 0.140) < 0.005
    assert np.allclose(rows["one_out"]["interval"], [-0.444, 0.369], atol=0.005)
    assert np.allclose(rows["mixture_out"]["interval"], [-0.314, 0.598], atol=0.005)
