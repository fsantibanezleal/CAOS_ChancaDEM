"""The jaw tests with a varied feed: the methods, the two hold-out protocols and the written rule (requirements JT-002 to
JT-006 and JT-010 of docs/design/features/jaw-tests/). Contract side: tests/contracts/test_jaw_contracts.py."""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
import pytest
from pipeline.jawtests import external, methods, study, tests
from pipeline.model.crusher.breakage import breakage_matrix, phi_from_t10
from pipeline.model.crusher.classification import classify
from pipeline.model.crusher.types import Classification
from pipeline.model.crusher.whiten import whiten_solve
from pipeline.model.crusher.engine import grid_edges, grid_mid

VERSION = (tests.REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()
COMMITTED = tests.REPO_ROOT / "data" / "derived" / "jaw-tests" / "study.json"


@pytest.fixture(scope="module")
def table() -> list:
    report = tests.read_tests()
    assert report.rejected == []
    return report.accepted


@pytest.fixture(scope="module")
def data(table):
    folded = [t for t in table if t.test != tests.LEFT_OUT]
    W = np.array([t.feed_fraction for t in folded])
    P = np.array([t.passing for t in folded])
    return folded, W, P


def committed() -> dict:
    import json

    return json.loads(COMMITTED.read_text(encoding="utf-8"))


def test_adversarial_the_physical_step_is_the_closest_rising_sequence() -> None:
    falling = np.array([[5.0, 9.0, 7.0, 8.0, 120.0]])
    np.testing.assert_allclose(methods.physical(falling), [[5.0, 8.0, 8.0, 8.0, 100.0]])
    np.testing.assert_allclose(methods.physical(np.array([[-4.0, -2.0, 3.0]])), [[0.0, 0.0, 3.0]])
    rising = np.array([[1.0, 2.0, 50.0, 100.0]])
    np.testing.assert_allclose(methods.physical(rising), rising)
    # the closest rising sequence in the least-squares sense: no other rising sequence of a grid is closer
    v = np.array([3.0, 1.0, 2.0])
    best = methods.physical(v[None, :])[0]
    steps = np.linspace(0, 4, 17)
    other = min(((np.array(c) - v) ** 2).sum() for c in [(a, b, c) for a in steps for b in steps for c in steps if a <= b <= c])
    assert ((best - v) ** 2).sum() <= other + 1e-12


def _made(kind: str, W: np.ndarray, seed: int) -> np.ndarray:
    """A product for the real feeds from a known operator (superposition: each class breaks alone)."""
    rng = np.random.default_rng(seed)
    X = np.log(np.array(tests.FEED_SIZES_MM))
    u = (X - X.mean()) / X.std()
    k = np.exp(math.log(2.6) - 0.10 * u + 0.18 * u ** 2)
    g = 0.62 + 0.05 * u
    Y = np.array(tests.SIEVES_MM)
    B = 100 * (1 - np.exp(-(Y[None, :] / k[:, None]) ** g[:, None]))
    P = W @ B
    if kind == "interaction":
        shape = 9 * np.exp(-0.5 * ((np.log(Y) - math.log(1.5)) / 1.0) ** 2)
        P = P + (4 * W[:, 0] * W[:, 5:].sum(axis=1) - 0.15)[:, None] * shape * 4
    level = rng.normal(size=(len(W), 1)) * 0.9 * np.sin(np.pi * np.clip(P / 100, 0, 1))
    return methods.physical(P + level + rng.normal(size=P.shape) * 0.35)


def test_the_operator_without_the_square_is_linear_in_the_feed(data) -> None:
    _, W, _ = data
    P = _made("superposition", W, 100)
    fit = methods.Operator(second=False).fit(W, P)
    mix = 0.3 * W[0] + 0.7 * W[5]
    np.testing.assert_allclose(fit.predict(mix[None, :])[0], 0.3 * fit.predict(W[:1])[0] + 0.7 * fit.predict(W[5:6])[0], atol=1e-8)


def test_adversarial_the_operator_recovers_a_known_operator_better_than_the_mean(data) -> None:
    _, W, _ = data
    P = _made("superposition", W, 100)
    truth = _made("superposition", W, 0)          # the noise differs, the operator is the same
    train, held = np.arange(0, 16), np.arange(16, 22)
    op = methods.Operator().fit(W[train], P[train]).predict(W[held])
    mean = methods.Mean().fit(W[train], P[train]).predict(W[held])
    assert np.abs(methods.physical(op) - truth[held]).mean() < np.abs(mean - truth[held]).mean()


@pytest.mark.parametrize("method_id", [m.id for m in study.RUN_METHODS])
def test_adversarial_no_method_reads_the_held_out_product(data, method_id: str) -> None:
    folded, W, P = data
    factory = next(m.factory for m in study.RUN_METHODS if m.id == method_id)
    groups = [t.mixture for t in folded]
    mixture = [i for i, g in enumerate(groups) if g == "p2"]
    for held in ([0], mixture):
        base, _ = study.run_folds(factory, W, P, [held])
        mirrored = P.copy()
        mirrored[held] = 100.0 - P[held][:, ::-1]
        other, _ = study.run_folds(factory, W, mirrored, [held])
        assert np.array_equal(base[held], other[held]), method_id
        moved = P.copy()
        moved[[i for i in range(len(W)) if i not in held][0]] = 100.0 - P[1][::-1]
        changed, _ = study.run_folds(factory, W, moved, [held])
        assert not np.array_equal(base[held], changed[held]), method_id


def test_adversarial_the_test_the_authors_left_out_enters_no_fold_and_no_comparison(table) -> None:
    doc = committed()
    wild = [replace(t, product_g=tuple(reversed(t.product_g))) if t.test == tests.LEFT_OUT else t for t in table]
    stored = external.read_external().data
    rebuilt = study.build(wild, stored, VERSION, reuse=doc)
    assert [t["name"] for t in rebuilt["tests"]] == [t["name"] for t in doc["tests"]] and tests.LEFT_OUT not in [t["name"] for t in rebuilt["tests"]]
    for protocol in rebuilt["protocols"]:
        assert all(tests.LEFT_OUT not in fold for fold in protocol["folds"])
    assert rebuilt["comparison"] == study.build(table, stored, VERSION, reuse=doc)["comparison"]
    for a, b in zip(rebuilt["methods"], doc["methods"]):
        for p in ("one_out", "mixture_out"):
            assert np.allclose(a["protocols"][p]["predictions"], b["protocols"][p]["predictions"], atol=0.002)
        assert np.allclose(a["left_out"]["prediction"], b["left_out"]["prediction"], atol=0.002)
    assert rebuilt["methods"][0]["left_out"]["error"] != doc["methods"][0]["left_out"]["error"]


def test_the_search_of_the_operator_gives_the_stored_prediction(data) -> None:
    folded, W, P = data
    doc = committed()
    pred, _ = study.run_folds(methods.Operator, W, P, [[0]])
    stored = doc["methods"][0]["protocols"]["one_out"]["predictions"][0]
    assert np.abs(pred[0] - stored).max() <= 0.02


def _errors(a: float, b: float, n: int = 22) -> np.ndarray:
    return np.linspace(a, b, n)


def test_adversarial_each_clause_of_the_rule_fails_alone() -> None:
    groups = [f"p{1 + i % 6}" for i in range(22)]
    other = _errors(1.0, 2.0)
    good = other - 0.3
    mixture_good = other - 0.3

    def outcome(proposed, mixture):
        one = study.compare(proposed, {"a": other}, groups)
        two = study.compare(mixture, {"a": other}, groups)
        return study.reading(one, two)

    assert outcome(good, mixture_good) == ("accepted", [True, True, True])
    gain9 = other * 0.91                                   # 9 percent: the first clause alone
    assert outcome(gain9, mixture_good) == ("not_accepted", [False, True, True])
    wide = other - np.where(np.arange(22) % 2 == 0, 1.6, -1.2)   # a large mean gain whose interval reaches 0
    one = study.compare(wide, {"a": other}, groups)
    assert one["relative"] <= -0.10 and one["interval"][1] >= 0
    assert outcome(wide, mixture_good) == ("not_accepted", [True, False, True])
    assert outcome(good, other + 0.01) == ("not_accepted", [True, True, False])


def _engine_product(k1: float, k2: float, k3: float, t10: float, parent: int) -> np.ndarray:
    """The product of the engine's own classification, breakage and solve for one parent class."""
    edges, mid = grid_edges(), grid_mid()
    cls = Classification(k1=k1, k2=k2, k3=k3)
    c = [classify(d, cls) for d in mid]
    b = breakage_matrix(edges, mid, phi_from_t10(t10))
    feed = [0.0] * len(mid)
    feed[parent] = 1.0
    return np.array(whiten_solve(c, b, feed, len(mid)).product)


def test_adversarial_the_population_balance_is_the_engine_of_the_product() -> None:
    k1, k3, t10 = 3.0, 2.3, 0.25
    k2 = k1 * (1.05 + 2.0)
    g = 0.35                                              # the engine's fine slope
    h = [math.log(k1), math.log(2.0), math.log(k3), math.log((t10 - 0.02) / (0.6 - (t10 - 0.02))), math.log((g - 0.05) / (1.5 - (g - 0.05)))]
    model = methods.PopulationBalance()
    np.testing.assert_allclose(model.EDGES, grid_edges())
    np.testing.assert_allclose(model.MID, grid_mid())
    out = model.operator(h)
    for parent in (3, 8, 12, 18):
        np.testing.assert_allclose(out[:, parent], _engine_product(k1, k2, k3, t10, parent), atol=1e-9)
    changed = model.operator([h[0], h[1], math.log(3.0), h[3], h[4]])
    assert np.abs(changed[:, 8] - _engine_product(k1, k2, k3, t10, 8)).max() > 1e-3
