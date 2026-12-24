"""The fit of an emulator that checks itself and the range of a region over the fits the data do not tell apart (DM-074, DM-075)."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "data-pipeline"))

from pipeline.dem import emulator_fit as ef  # noqa: E402
from pipeline.dem import history_match as hm  # noqa: E402
from pipeline.dem import hm_document as hd  # noqa: E402

DERIVED = ROOT / "data" / "derived" / "dem"
SHORT = {"iterations": 200, "least": 8, "batch": 4, "most": 16}


def _study() -> tuple[list[dict], hm.Space]:
    """The calibration waves of the size-law study as the matching reads them, from its committed document."""
    doc = json.loads((DERIVED / "history-match-size-law.json").read_text(encoding="utf-8"))
    space = hm.Space(tuple(hm.Parameter(*(p[k] for k in ("name", "low", "high", "log", "released"))) for p in doc["parameters"]))
    return [{"wave": w["wave"], "measured": doc["measured"][0], "runs": [
        {"id": r["id"], "values": r["values"], "status": r["status"], "passed_share": r["passed_share"], "emulator_entry": r["entry"],
         "outputs": None if r["ratios"] is None else {j: math.log(r["ratios"][j]) for j in hm.OUTPUTS}} for r in w["runs"]]}
        for w in doc["calibration_waves"]], space


def _climbs(monkeypatch, values: list[float]) -> None:
    """Climbs that end at the given log likelihoods in turn, the last one from then on, each with hyperparameters of its own."""
    made = iter(values)
    last = values[-1]

    def ascend(theta0, x, y, iterations, noise=None):
        return next(made, last), np.asarray(theta0, dtype=float)

    monkeypatch.setattr(hm, "_ascend", ascend)


# --- the fit: DM-074 ------------------------------------------------------------------------------------------------------------------

def test_adversarial_an_agreement_below_the_best_does_not_end_the_search(monkeypatch):
    """Five of the first eight climbs agree on 1.0 and a later one finds 2.0: the agreement of the first ones may not be taken for the maximum."""
    x, y = hm.latin_hypercube(6, 2, 1), np.arange(6.0)
    _climbs(monkeypatch, [1.0] * 5 + [0.0] * 3 + [2.0] * 3 + [0.0])
    early = ef.fit_checked(x, y, least=8, batch=4, most=16)
    assert (early.starts, early.reached) == (8, 5)                                # what a rule without a least number of starts accepts
    _climbs(monkeypatch, [1.0] * 5 + [0.0] * 3 + [2.0] * 3 + [0.0])
    late = ef.fit_checked(x, y, least=12, batch=4, most=16)
    assert (late.starts, late.reached, late.found) == (12, 3, True) and late.fit.hyper["start"] == 8
    assert ef.LEAST_STARTS >= 40


def test_adversarial_a_best_that_is_not_reached_often_enough_is_said_and_not_accepted(monkeypatch):
    x, y = hm.latin_hypercube(6, 2, 1), np.arange(6.0)
    _climbs(monkeypatch, [3.0, 3.0 - 0.9 * ef.AGREE, 3.0 - 1.1 * ef.AGREE] + [0.0] * 20)
    fit = ef.fit_checked(x, y, least=8, batch=4, most=16)
    assert (fit.starts, fit.reached, fit.found) == (16, 2, False)                 # the third is outside the agreement
    _climbs(monkeypatch, [-math.inf] * 20)
    with pytest.raises(ValueError, match="positive definite"):
        ef.fit_checked(x, y, least=8, batch=4, most=16)


def test_adversarial_an_end_just_outside_the_distance_is_not_kept_and_the_best_is_first(monkeypatch):
    x, y = hm.latin_hypercube(6, 2, 1), np.arange(6.0)
    _climbs(monkeypatch, [4.0 - 1.01 * ef.DISTANCE, 4.0 - 0.99 * ef.DISTANCE, 4.0, 3.0] + [4.0] * 2 + [-9.0] * 2)
    fit = ef.fit_checked(x, y, least=8, batch=4, most=8)
    assert [g.hyper["start"] for g in fit.near] == [2, 4, 5, 3, 1] and fit.near[0] is fit.fit
    assert ef.DISTANCE == pytest.approx(3.841 / 2, abs=1e-3)


def test_the_checked_fit_is_at_least_as_good_as_the_fixed_climb_and_holds_a_measured_noise():
    x = hm.latin_hypercube(14, 3, 3)
    y = np.sin(3.0 * x[:, 0]) + x[:, 1] * x[:, 2]
    fixed = hm.fit_gp(x, y, starts=4, iterations=100)
    checked = ef.fit_checked(x, y, **SHORT)
    assert checked.fit.hyper["log_marginal_likelihood"] >= fixed.hyper["log_marginal_likelihood"] - 1e-9
    assert checked.loss(checked.fit) == 0.0 and all(0.0 <= checked.loss(g) <= ef.DISTANCE for g in checked.near)
    held = ef.fit_checked(x, y, noise_variance=0.02, **SHORT)
    assert held.fit.hyper["noise_variance"] == pytest.approx(0.02, rel=1e-9)
    for bad in (0.0, -1.0, math.nan, math.inf):
        with pytest.raises(ValueError, match="measured noise variance"):
            ef.fit_checked(x, y, noise_variance=bad)


def test_adversarial_the_studies_already_made_keep_the_fit_they_were_made_with():
    """The document of the size-law study is counted again with the default fit: its region does not move."""
    waves, space = _study()
    doc = json.loads((DERIVED / "history-match-size-law.json").read_text(encoding="utf-8"))
    assert (hm.GP_STARTS, hm.GP_ITERATIONS) == (8, 300)
    region = hm.analyse(waves, space, 4)
    box = int(hd.in_box(*(np.exp(region.survivor_means[j]) for j in hm.OUTPUTS)).sum())
    clause = doc["verdict"]["clause_1"]
    assert (region.non_implausible, box) == (clause["survivors"], clause["in_box"])


# --- the range: DM-075 ----------------------------------------------------------------------------------------------------------------

def test_adversarial_a_slow_count_over_the_same_fits_gives_the_same_range(monkeypatch):
    """On the study's runs with short climbs: the range holds the region's own counts, and a slow count over the same fits agrees with it."""
    waves, space = _study()
    monkeypatch.setattr(hm, "N_CANDIDATES", 3001)                                 # not a multiple of 8: the packed sets have padding
    real, made = ef.fit_checked, []

    def short(x, y, *, noise_variance=None):
        made.append(real(x, y, noise_variance=noise_variance, iterations=60, least=6, batch=2, most=6))
        return made[-1]

    monkeypatch.setattr(ef, "fit_checked", short)
    region, said = ef.analyse_checked(waves, space, 4)
    u = hm.candidates(4, space.dimension)
    screen, first, second = made
    slow = []
    for a in first.near:
        for b in second.near:
            for c in screen.near:
                if first.loss(a) + second.loss(b) + screen.loss(c) <= ef.DISTANCE:
                    pair = dict(zip(hm.OUTPUTS, (a, b)))
                    keep = c.predict(u)[0] >= 0.0
                    for j, g in pair.items():
                        keep = keep & (hm.implausibility(*g.predict(u), region.v_obs[j], hm.V_DISC[j]) <= hm.THRESHOLD)
                    slow.append((int(keep.sum()), int((keep & hd.in_box(*(np.exp(g.predict(u)[0]) for g in pair.values()))).sum())))
    assert len(slow) > 3
    for i, name in enumerate(("region", "in_box")):
        assert said[name] == {"best": slow[0][i], "least": min(v[i] for v in slow), "most": max(v[i] for v in slow)}
    assert said["region"]["best"] == region.non_implausible
    assert said["region"]["least"] < said["region"]["most"]                       # the fit alone moves the count
    assert set(said["fits"]) == {*hm.OUTPUTS, "choke_screen"} and said["fits"]["net_power"]["starts"] == 6


def test_adversarial_a_combination_beyond_the_distance_is_not_counted():
    """Two fits that lose 0.6 of the distance each are inside it alone and outside it together: the pair of both may not widen the range."""
    x = hm.latin_hypercube(10, 2, 1)
    y = 1.5 * np.sin(4.0 * x[:, 0]) + 0.5 * x[:, 1]                               # wide enough for the two fits to rule out other candidates
    best = ef.fit_checked(x, y, **SHORT).fit

    def shorter(shift: float) -> hm.GaussianProcess:
        return hm.GaussianProcess(x, y, best.theta - np.r_[shift, shift, 0.0, 0.0])

    low, high = 0.0, 5.0
    for _ in range(60):                                                           # the shift of the length scales that loses 0.6 of the distance
        mid = 0.5 * (low + high)
        lost = best.hyper["log_marginal_likelihood"] - shorter(mid).hyper["log_marginal_likelihood"]
        low, high = (mid, high) if lost < 0.6 * ef.DISTANCE else (low, mid)
    fit = ef.CheckedFit(best, 8, 3, (best, shorter(low)))
    assert fit.loss(fit.near[1]) == pytest.approx(0.6 * ef.DISTANCE, rel=1e-6)
    region = hm.Region(wave=1, waves=[1], training_ids=[], v_obs=dict.fromkeys(hm.OUTPUTS, 0.0))
    u = np.random.default_rng(0).random((20_000, 2))
    said = ef.region_range(region, dict.fromkeys(hm.OUTPUTS, fit), None, u)
    assert said["combinations"] == 3                                              # the best pair and one loss at a time, not the pair of both


def test_too_few_runs_give_no_region_and_no_range():
    waves, space = _study()
    region, said = ef.analyse_checked([{**waves[0], "runs": waves[0]["runs"][:1]}], space, 1)
    assert said is None and region.emulators is None and region.reason
