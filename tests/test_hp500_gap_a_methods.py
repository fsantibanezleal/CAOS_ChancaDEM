"""The three held-out predictors of gap A (the stiff-subspace engine A5, the multi-fidelity engine A3, the nested stack A4):
what the pre-registered design depends on. No accuracy is asserted as a pass or a fail claim; the tests hold the STRUCTURE
that makes the verdict honest: the held-out survey's targets never reach a prediction or an inner choice (k, lambda,
weights), the verdict follows the written rule clause by clause, the paired interval is the product's bootstrap, the
choices are the documented ones. The documents are built in memory; nothing is written under data/."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from pipeline.hp500 import backbone, comparison, loo, subspace
from pipeline.hp500.surveys import SURVEYS_CSV, read_surveys

VERSION = (Path(__file__).resolve().parents[1] / "VERSION").read_text(encoding="utf-8").strip()


@pytest.fixture(scope="module")
def bb() -> dict:
    return backbone.build(read_surveys(SURVEYS_CSV).accepted, VERSION)


@pytest.fixture(scope="module")
def data(bb: dict) -> subspace.Data:
    return subspace.data_from_backbone(bb)


def _planted(data: subspace.Data, i: int) -> subspace.Data:
    """The same survey table with the held-out survey's measured throughput and power changed beyond recognition."""
    y = {t: v.copy() for t, v in data.y.items()}
    y["tph"][i] = y["tph"][i] * 3.7 + 11.0
    y["kW"][i] = y["kW"][i] * 0.31 + 5.0
    return replace(data, y=y)


def _same(a, b) -> bool:
    """Equality of nested records of floats, lists and dicts with NaN-safe exactness."""
    return a == b


# ---- no leakage: the held-out survey's targets never reach a prediction or an inner choice ----------------------------
@pytest.mark.parametrize("i", [0, 6])
def test_adversarial_the_stiff_subspace_prediction_ignores_the_held_out_targets(data: subspace.Data, i: int) -> None:
    base = subspace.subspace_fold(data, i)
    planted = subspace.subspace_fold(_planted(data, i), i)
    for t in subspace.TARGETS:
        assert planted[t]["pred"] == base[t]["pred"], t
        assert _same(planted[t]["record"], base[t]["record"]), t   # k, lambda, the singular values and z are the same too


@pytest.mark.parametrize("i", [0, 6])
def test_adversarial_the_multifidelity_prediction_ignores_the_held_out_targets(data: subspace.Data, i: int) -> None:
    base = subspace.multifidelity_fold(data, i)
    planted = subspace.multifidelity_fold(_planted(data, i), i)
    for t in subspace.TARGETS:
        assert planted[t]["pred"] == base[t]["pred"], t
        assert _same(planted[t]["record"], base[t]["record"]), t


@pytest.mark.parametrize("i", [0, 6])
def test_adversarial_the_stack_prediction_and_weights_ignore_the_held_out_targets(data: subspace.Data, i: int) -> None:
    base = subspace.stack_fold(data, i)
    planted = subspace.stack_fold(_planted(data, i), i)
    for t in subspace.TARGETS:
        assert planted[t]["pred"] == base[t]["pred"], t
        assert planted[t]["record"]["weights"] == base[t]["record"]["weights"], t
        assert planted[t]["record"]["member_pred"] == base[t]["record"]["member_pred"], t


def test_adversarial_a_training_survey_that_changes_does_move_the_choice(data: subspace.Data) -> None:
    """The control of the three tests above: the planted change of a TRAINING survey's targets does reach the prediction
    (otherwise the folds would be ignoring the targets altogether)."""
    y = {t: v.copy() for t, v in data.y.items()}
    y["kW"][2] = y["kW"][2] * 1.6
    moved = replace(data, y=y)
    for fold in (subspace.subspace_fold, subspace.multifidelity_fold, subspace.stack_fold):
        assert fold(moved, 6)["kW"]["pred"] != fold(data, 6)["kW"]["pred"], fold.__name__


def test_the_folds_are_deterministic(data: subspace.Data) -> None:
    assert subspace.subspace_fold(data, 3) == subspace.subspace_fold(data, 3)
    assert subspace.stack_fold(data, 3) == subspace.stack_fold(data, 3)


# ---- the choices are the documented ones -------------------------------------------------------------------------------
def test_the_subspace_uses_at_most_three_directions_and_a_grid_lambda(data: subspace.Data) -> None:
    for i in (1, 4):
        fold = subspace.subspace_fold(data, i)
        for t in subspace.TARGETS:
            rec = fold[t]["record"]
            assert rec["k"] in subspace.K_GRID and rec["k"] <= rec["rank"] <= len(subspace.SCALARS)
            assert rec["lambda"] in subspace.LAMBDA_GRID
            assert len(rec["z"]) == rec["k"]
            assert len(rec["singular_values"]) == len(subspace.SCALARS)
    # throughput depends on the capacity base alone: one stiff direction, whatever the data
    assert subspace.subspace_fold(data, 1)["tph"]["record"]["rank"] == 1


def test_a_tie_goes_to_the_smaller_k_and_the_larger_lambda() -> None:
    scores = {(1, 0.1): 5.0, (1, 1.0): 5.0, (2, 0.1): 5.0, (2, 1.0): 5.0, (3, 1.0): 6.0}
    choice = subspace.choose(scores)
    assert choice.key == (1, 1.0) and choice.tie is True
    assert subspace.choose({(1, 0.1): 4.0, (2, 1.0): 5.0}).tie is False
    # every candidate failed (an engine error is an infinite score): the fallback is the smaller k and the larger lambda
    failed = subspace.choose({(1, 0.1): float("inf"), (2, 1.0): float("inf")})
    assert failed.key == (1, 1.0) and failed.fallback is True


def test_the_multifidelity_penalty_pulls_toward_the_engine(data: subspace.Data) -> None:
    """With a huge penalty the fit is (rho, a, b) = (1, 0, 0): the engine at its shipped constants."""
    idx = np.array([k for k in range(10) if k != 3])
    rho, a, b = subspace.multifidelity_fit(data, "tph", idx, 1e9)
    assert rho == pytest.approx(1.0, abs=1e-6) and abs(a) < 1e-3 and abs(b) < 1e-3
    # with almost no penalty the fit moves off the engine and fits the nine training surveys at least as well as any
    # stronger penalty (the engine's capacity is a function of css alone, so (eta, 1, css) is nearly collinear and the
    # coefficients of the unpenalised fit are not comparable, its fit is)
    def sse(lam: float) -> float:
        rho, a, b = subspace.multifidelity_fit(data, "tph", idx, lam)
        return float(np.sum((data.y["tph"][idx] - (rho * data.eta["tph"][idx] + a + b * data.css[idx])) ** 2))

    assert abs(subspace.multifidelity_fit(data, "tph", idx, 1e-9)[0] - 1.0) > 1e-3
    assert sse(1e-9) <= sse(1e-2) <= sse(1.0) <= sse(1e9) + 1e-6


def test_the_stack_weights_are_on_the_simplex_and_favour_the_member_that_fits(data: subspace.Data) -> None:
    rng = np.random.default_rng(3)
    y = 100.0 + rng.normal(0, 5, 9)
    good = y + rng.normal(0, 0.5, 9)
    bad = y + rng.normal(0, 25.0, 9)
    w = subspace.stack_weights(y, np.array([good, bad]), np.array([0.5 ** 2, 25.0 ** 2]))
    assert w.sum() == pytest.approx(1.0, abs=1e-9) and (w >= 0).all()
    assert w[0] > 0.8
    # identical members split the weight however it falls: still on the simplex
    same = subspace.stack_weights(y, np.array([good, good]), np.array([1.0, 1.0]))
    assert same.sum() == pytest.approx(1.0, abs=1e-9)


def test_the_max_l1_distance_between_folds() -> None:
    w = [{"a": 1.0, "b": 0.0}, {"a": 0.25, "b": 0.75}, {"a": 0.5, "b": 0.5}]
    assert subspace.max_l1_distance(w) == pytest.approx(1.5)
    assert subspace.max_l1_distance(w[:1]) == 0.0


# ---- the verdict follows the written rule, clause by clause ------------------------------------------------------------
M = np.full(10, 100.0)


def _ape_series(ape: float) -> np.ndarray:
    return np.full(10, ape)


def _accept(diff_tph: float, diff_kw: float, spread: float = 0.0) -> dict:
    """The accept rule on synthetic predictions: B-lin errs by 20 percent everywhere, the method by 20 + diff, with an
    optional alternating spread that widens the bootstrap interval."""
    idx = np.random.default_rng(42).integers(0, 10, size=(subspace.BOOT_RESAMPLES, 10))
    sign = np.where(np.arange(10) % 2 == 0, 1.0, -1.0)
    preds = {"tph": M * (1 + (20 + diff_tph + spread * sign) / 100.0), "kW": M * (1 + (20 + diff_kw + spread * sign) / 100.0)}
    blin_ape = {t: _ape_series(20.0) for t in subspace.TARGETS}
    return subspace.accept_rule({t: M for t in subspace.TARGETS}, preds, blin_ape, idx)


def test_the_accept_rule_accepts_a_clear_win() -> None:
    out = _accept(-5.0, 0.5)
    assert out["tph"]["check"]["passes"] is True and out["kW"]["check"]["passes"] is False
    assert all(out["tph"]["check"]["conditions"].values())
    assert subspace.method_verdict("accept_vs_setting_line", out, exploratory=())["verdict"] == "accepted"


@pytest.mark.parametrize("diff_tph, diff_kw, spread, clause", [
    (-2.9, 0.0, 0.0, "diff_at_most"),            # the gain is below 3 points
    (-5.0, 1.5, 0.0, "other_target_within"),      # the other target is worse than +1.0
    (-3.1, 0.0, 12.0, "upper_below_zero"),        # a gain of 3.1 whose interval reaches above 0
])
def test_adversarial_each_clause_of_the_accept_rule_kills_alone(diff_tph: float, diff_kw: float, spread: float, clause: str) -> None:
    out = _accept(diff_tph, diff_kw, spread)
    conditions = out["tph"]["check"]["conditions"]
    assert conditions[clause] is False
    assert [c for c, ok in conditions.items() if not ok] == [clause]
    assert out["tph"]["check"]["passes"] is False
    verdict = subspace.method_verdict("accept_vs_setting_line", out, exploratory=())
    assert verdict["verdict"] == "killed"


def test_the_accept_rule_boundaries_are_inclusive_where_the_rule_says_at_most() -> None:
    assert subspace.accept_conditions(-3.0, -0.001, 1.0) == {"diff_at_most": True, "upper_below_zero": True, "other_target_within": True}
    assert subspace.accept_conditions(-3.0, 0.0, 1.0)["upper_below_zero"] is False   # "below 0" is strict
    assert subspace.accept_conditions(-2.999, -1.0, 0.0)["diff_at_most"] is False
    assert subspace.accept_conditions(-4.0, -1.0, 1.001)["other_target_within"] is False


def test_an_exploratory_target_carries_no_part_of_the_verdict() -> None:
    """The multi-fidelity engine is tested on throughput only: a win on power is labelled exploratory and is not a verdict."""
    out = _accept(0.0, -6.0)
    assert out["kW"]["check"]["passes"] is True and out["tph"]["check"]["passes"] is False
    verdict = subspace.method_verdict("accept_vs_setting_line", out, exploratory=("kW",))
    assert verdict["verdict"] == "killed" and "throughput" in verdict["basis"]


def _stack_numbers(margin_pts: float, l1: float) -> dict:
    return subspace.stack_conditions(margin_pts, l1)


def test_the_stack_rule_clauses() -> None:
    assert _stack_numbers(1.5, 0.5) == {"margin_at_least": True, "weights_stable": True}
    assert _stack_numbers(1.49, 0.2)["margin_at_least"] is False
    assert _stack_numbers(3.0, 0.51)["weights_stable"] is False


def test_adversarial_each_clause_of_the_stack_rule_kills_alone() -> None:
    def per_target(margin: float, l1: float) -> dict:
        cond = subspace.stack_conditions(margin, l1)
        return {"check": {"passes": all(cond.values()), "exploratory": False, "conditions": cond, "numbers": {}}}

    survive = {"tph": per_target(2.0, 0.1), "kW": per_target(0.0, 0.1)}
    assert subspace.method_verdict("kill_stack", survive, exploratory=())["verdict"] == "retained"   # one target is enough
    unstable = {"tph": per_target(2.0, 0.9), "kW": per_target(2.0, 0.9)}
    assert subspace.method_verdict("kill_stack", unstable, exploratory=())["verdict"] == "killed"
    flat = {"tph": per_target(1.0, 0.1), "kW": per_target(1.4, 0.1)}
    assert subspace.method_verdict("kill_stack", flat, exploratory=())["verdict"] == "killed"


# ---- the paired interval is the product's bootstrap --------------------------------------------------------------------
def test_the_paired_interval_equals_the_comparison_modules_for_the_same_predictions(bb: dict) -> None:
    rng = np.random.default_rng(5)
    measured = np.array([s["measured"]["feed_tph"] for s in bb["surveys"]], float)
    pred = measured * (1 + rng.normal(0, 0.1, 10))
    blin = measured * (1 + rng.normal(0, 0.1, 10))
    idx = np.random.default_rng(42).integers(0, 10, size=(20000, 10))
    ours = subspace.paired_block(pred, blin, measured, idx)
    theirs = comparison.paired(100.0 * np.abs(pred - measured) / measured, 100.0 * np.abs(blin - measured) / measured, idx)
    assert ours == theirs
    assert (subspace.BOOT_RESAMPLES, subspace.BOOT_SEED, subspace.QUANTILES) == (20000, 42, (2.5, 97.5))
    assert (subspace.BOOT_RESAMPLES, subspace.BOOT_SEED) == (comparison.BOOT_RESAMPLES, comparison.BOOT_SEED)


# ---- the inputs of the baseline are the documents' ---------------------------------------------------------------------
def test_the_reference_is_the_loo_documents_line(bb: dict) -> None:
    doc = loo.build(bb, VERSION)
    assert subspace.reference_ape(doc, "kW")[0] == pytest.approx(
        100.0 * abs(doc["loo"]["kW"]["strict"]["pred"]["B_lin"][0] - doc["loo"]["kW"]["measured"][0]) / doc["loo"]["kW"]["measured"][0])
