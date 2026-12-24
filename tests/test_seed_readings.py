"""The readings of the replicates over seeds (requirement DM-062), on runs written by hand and on a planted study."""
from __future__ import annotations

import dataclasses
import json
import math

import numpy as np
import pytest
from test_history_match import FEED, HELD_OUT, _measured_for, _space, corpus, waves  # noqa: F401  (corpus and waves are fixtures)

from pipeline.dem import history_match as hm
from pipeline.dem import hm_document as hd
from pipeline.dem import seed_readings as rd
from pipeline.dem import seed_replicates as sr


def _run(pid, seed, t, e, entry="complete"):
    ratios = None if entry is None else {"throughput": t, "net_power": t * e, "energy": e}
    return {"id": f"w04-16-13.2-p{pid}", "seed": seed, "emulator_entry": entry, "ratios": ratios}


def test_the_chi_square_quantiles_are_the_tabulated_ones():
    """NIST/SEMATECH e-Handbook of Statistical Methods, table 1.3.6.7.4, to its three decimals."""
    for p, dof, value in ((0.975, 1, 5.024), (0.025, 1, 0.001), (0.975, 18, 31.526), (0.025, 18, 8.231), (0.975, 10, 20.483), (0.025, 10, 3.247),
                          (0.975, 100, 129.561), (0.025, 100, 74.222)):
        assert rd.chi_square_quantile(p, dof) == pytest.approx(value, abs=6e-4)
    with pytest.raises(ValueError):
        rd.chi_square_quantile(0.5, 0)


def test_adversarial_the_spread_is_the_variance_within_a_point_and_not_the_one_between_points():
    a, b = math.exp(0.1), math.exp(0.3)
    doc = {"runs": [_run(0, 1, 1.0, 1.0), _run(0, 2, a, 1.0), _run(1, 1, 5.0, 2.0), _run(1, 2, 5.0 * b, 2.0), _run(1, 3, 5.0 * b * b, 2.0)]}
    s = rd.spread(doc)
    # point 0: deviations -0.05 and 0.05; point 1: -0.3, 0 and 0.3; 1 + 2 degrees of freedom
    assert s["degrees_of_freedom"] == 3 and s["points"] == 2 and s["runs"] == 5
    assert s["throughput"]["variance"] == pytest.approx((0.005 + 0.18) / 3) and s["energy"]["variance"] == pytest.approx(0.0, abs=1e-30)
    assert s["throughput"]["variance_low"] == pytest.approx(0.185 / 9.348, rel=1e-3) and s["throughput"]["variance_high"] == pytest.approx(0.185 / 0.216, rel=2e-3)


def test_adversarial_a_choked_or_stopped_run_never_enters_the_spread_or_the_mean():
    doc = {"runs": [_run(0, 1, 1.0, 1.0), _run(0, 2, 0.1, 30.0, "choked"), _run(0, 3, 1.0, 1.0, None), _run(1, 1, 1.4, 0.6), _run(1, 2, 1.4, 0.6, "drained")]}
    s = rd.spread(doc)
    assert s["points"] == 1 and s["degrees_of_freedom"] == 1 and s["throughput"]["variance"] == pytest.approx(0.0, abs=1e-30)
    p0, p1 = rd.held_out(doc)
    assert p0["entered"] == 1 and p0["mean_ratios"] is None and p0["meets_on_mean"] is None          # one entered run is not a mean
    assert p0["meets_by_seed"] == {"1": True, "2": False, "3": None} and p0["seeds_disagree"]          # the choked run does not meet: a disagreement
    assert p1["meets_on_mean"] is True and not p1["seeds_disagree"]


def test_adversarial_the_condition_is_read_on_the_geometric_mean_and_the_limits_are_the_studys():
    # 1.2 and 1.9: the arithmetic mean 1.55 fails, the geometric mean 1.51 fails too; 1.2 and 1.85 give 1.49 and meet, while 1.525 would not
    over = rd.held_out({"runs": [_run(0, 1, 1.2, 1.0), _run(0, 2, 1.9, 1.0)]})[0]
    under = rd.held_out({"runs": [_run(0, 1, 1.2, 1.0), _run(0, 2, 1.85, 1.0)]})[0]
    low = rd.held_out({"runs": [_run(0, 1, 1.0, 0.45), _run(0, 2, 1.0, 0.54)]})[0]
    assert over["meets_on_mean"] is False and under["meets_on_mean"] is True and low["meets_on_mean"] is False
    assert over["seeds_disagree"] and under["seeds_disagree"] and low["seeds_disagree"]
    assert under["mean_ratios"]["throughput"] == pytest.approx(math.sqrt(1.2 * 1.85))


def test_adversarial_a_measured_noise_is_held_and_widens_the_region_and_the_default_is_bit_for_bit_the_fitted_one():
    rng = np.random.default_rng(7)
    x = rng.random((14, 3))
    y = np.sin(3.0 * x[:, 0]) + 0.5 * x[:, 1]
    free, held = hm.fit_gp(x, y), hm.fit_gp(x, y, noise_variance=0.04)
    assert held.hyper["noise_variance"] == pytest.approx(0.04, rel=1e-9) and free.hyper["noise_variance"] < 0.01
    assert np.array_equal(free.theta, hm.fit_gp(x, y, noise_variance=None).theta)
    rough = rng.standard_normal(14)                                                # data that asks for more noise than the measured one
    assert hm.fit_gp(x, rough).hyper["noise_variance"] > 0.01
    assert hm.fit_gp(x, rough, noise_variance=1e-4).hyper["noise_variance"] == pytest.approx(1e-4, rel=1e-9)
    for bad in (0.0, -1.0, float("nan")):
        with pytest.raises(ValueError, match="positive and finite"):
            hm.fit_gp(x, y, noise_variance=bad)
    region = hm.Region(wave=1, waves=[1], training_ids=[], emulators={j: free for j in hm.OUTPUTS}, v_obs={j: 0.0 for j in hm.OUTPUTS})
    wide = dataclasses.replace(region, v_sim={j: 0.09 for j in hm.OUTPUTS})
    u = rng.random((50, 3))
    m, v = free.predict(u)
    assert np.allclose(region._one("throughput", u), np.abs(m) / np.sqrt(v + 0.01)) and np.allclose(wide._one("throughput", u), np.abs(m) / np.sqrt(v + 0.10))


# --- the whole reading, on the planted study of the history matching's own tests -----------------------------------------------------------

class _Seeds:
    """The run function of the replicates: the ratios a table states for (feed, point, seed), and the wave's own ones times a spread of the
    seed for the calibration feed. A held-out point at the calibration feed takes the table's ratios for (calibration feed, point, seed).
    A run at another share of the time step gives the same as at the case's step, unless ``half`` states its ratios."""

    def __init__(self, folder, table, half=None):
        self.table, self.own, self.half, self.asked = table, {}, half or {}, []
        for f in hm.FEEDS:
            for i, r in enumerate(hm.read_wave(hm.wave_path(folder, 4, f))["runs"]):
                self.own[(f, json.dumps(r["values"], sort_keys=True))] = (i, r)

    def key(self, job):
        share = "" if job.step_share == 1.0 else f"|{job.step_share}"
        return f"{job.feed}|{job.seed}|{json.dumps(job.values, sort_keys=True)}{share}"

    def find(self, job):
        """The index of the job's point in its wave, and that run; None for a held-out point at the calibration feed."""
        values = json.dumps(job.values, sort_keys=True)
        return self.own.get((job.feed, values)) or (self.own[(HELD_OUT[0], values)][0], None)

    def run(self, jobs):
        out = []
        self.asked += list(jobs)
        for j in jobs:
            i, r = self.find(j)
            if r is None:
                t, e = self.table.get((FEED, i, j.seed), (1.0, 1.0))
                m = _measured_for(FEED)
                out.append({"status": "complete", "error": None, "throughput_whole_run_kg_h": m.throughput_kg_h * t,
                            "net_power_whole_run_kw": m.net_power_kw * t * e, "wall_s": 1.0, "origin": "ran"})
                continue
            f = math.exp(0.08 * (j.seed - 2) + 0.01 * i)
            q, p = r["throughput_whole_run_kg_h"] * f, r["net_power_whole_run_kw"] / f
            if j.feed != FEED:
                t, e = self.table.get((j.feed, i, j.seed), (9.0, 1.0))
                q, p = 800.0 * t, 0.34 * t * e
            if j.step_share != 1.0 and (j.feed, i, j.seed) in self.half:
                t, e = self.half[(j.feed, i, j.seed)]
                q, p = 800.0 * t, 0.34 * t * e
            out.append({"status": "complete", "error": None, "throughput_whole_run_kg_h": q, "net_power_whole_run_kw": p, "wall_s": 1.0, "origin": "ran"})
        return out


def _study(folder, table, first=(9.0, 1.0)):
    """The planted study with every held-out run of seed 1 at ``first`` and the replicates of ``table``; the rest passes nine times the measured rate."""
    for f in HELD_OUT:
        path = hm.wave_path(folder, 4, f)
        doc = json.loads(path.read_text(encoding="utf-8"))
        for r in doc["runs"]:
            r.update(throughput_whole_run_kg_h=800.0 * first[0], net_power_whole_run_kw=0.34 * first[0] * first[1])
            r["ratios"] = {"throughput": first[0], "net_power": first[0] * first[1], "energy": first[1]}
        path.write_text(json.dumps(doc), encoding="utf-8")
    sr.run_replicates(folder, 4, hm.FEEDS, (2, 3), _Seeds(folder, table), space=_space(), measured_for=_measured_for, log=lambda s: None)
    return rd.read(folder, _space())


@pytest.fixture
def study(waves, monkeypatch):  # noqa: F811
    monkeypatch.setattr(hm, "installed_crushdem_version", lambda: hm.read_wave(hm.wave_path(waves, 4, FEED))["crushdem"])
    return waves


def test_the_reading_is_pending_and_names_the_files_that_are_missing(study):
    out = rd.read(study, _space())
    assert out["outcome"] == "pending" and out["region"] is None and out["points_meeting_on_mean"] is None
    assert out["missing"] == ["replicates-wave-04.json", "replicates-wave-04-31.5-26.5.json", "replicates-wave-04-16-13.2.json"]


def test_adversarial_two_points_that_meet_at_one_feed_each_do_not_meet_the_clause(study):
    good = {(HELD_OUT[0], 3, s): (0.3, 1.0) for s in (2, 3)} | {(HELD_OUT[1], 5, s): (0.3, 1.0) for s in (2, 3)}
    out = _study(study, good)
    assert [r["id"] for r in out["held_out"][HELD_OUT[0]] if r["meets_on_mean"]] == ["p3"]
    assert [r["id"] for r in out["held_out"][HELD_OUT[1]] if r["meets_on_mean"]] == ["p5"]
    assert out["points_meeting_on_mean"] == [] and out["outcome"] == "spread_not_carrying" and out["readings_that_differ"] == 2


def test_adversarial_a_point_that_meets_on_the_mean_at_both_feeds_is_only_to_confirm_and_the_region_holds_the_spread(study):
    out = _study(study, {(f, 4, s): (0.3, 1.0) for f in HELD_OUT for s in (2, 3)})          # (9 x 0.3 x 0.3)^(1/3) = 0.93
    assert out["points_meeting_on_mean"] == ["p4"] and out["outcome"] == "to_confirm"
    row = next(r for r in out["held_out"][HELD_OUT[1]] if r["id"] == "p4")
    assert row["mean_ratios"]["throughput"] == pytest.approx(0.81 ** (1 / 3)) and row["meets_by_seed"] == {"1": False, "2": True, "3": True}
    cal, as_read, spread = out["spread"][FEED], out["region"]["as_read"], out["region"]["with_spread"]
    assert cal["degrees_of_freedom"] == 18
    for j in hm.OUTPUTS:
        assert spread["noise_variance"][j] == pytest.approx(cal[j]["variance"], rel=1e-9) and as_read["noise_variance"][j] != spread["noise_variance"][j]
    stored = hm.analyse([hm.read_wave(hm.wave_path(study, w, FEED)) for w in hd.CALIBRATION_WAVES], _space(), 4)
    assert as_read["non_implausible"] == stored.non_implausible


def test_adversarial_held_out_feeds_run_at_different_points_are_refused(study):
    _study(study, {})
    for path in (hm.wave_path(study, 4, HELD_OUT[1]), sr.replicates_path(study, 4, HELD_OUT[1])):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for r in doc["runs"]:
            r["values"] = {k: v * 1.001 for k, v in r["values"].items()}
        path.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match="same points"):
        rd.read(study, _space())


def test_adversarial_new_seeds_alone_decide_the_points_the_readings_chose(study):
    """p4 and p6 meet on the mean of seeds 1 to 3; the confirmation runs those two, and p4 fails with the new seeds while p6 holds."""
    table = {(f, i, s): (0.3, 1.0) for f in HELD_OUT for i in (4, 6) for s in (2, 3)}
    table |= {(f, 4, s): (2.0, 1.0) for f in HELD_OUT for s in (4, 5, 6)} | {(f, 6, s): (1.2, 0.8) for f in HELD_OUT for s in (4, 5, 6)}
    assert _study(study, table)["accepted"] is None                                            # to confirm is neither accepted nor refused
    seeds = _Seeds(study, table)
    docs = sr.run_confirmation(study, seeds, space=_space(), measured_for=_measured_for, log=lambda s: None)
    assert [sorted({r["id"].rsplit("-", 1)[1] for r in d["runs"]}) for d in docs] == [["p4", "p6"]] * 2
    assert all({r["seed"] for r in d["runs"]} == {4, 5, 6} and len(d["runs"]) == 6 for d in docs)
    out = rd.read(study, _space())
    assert out["outcome"] == "confirmed" and out["confirmation"]["points_meeting"] == ["p6"]
    assert out["accepted"] is (out["region"]["with_spread"]["in_box"] > 0)
    for f in HELD_OUT:                                                                          # on the pooled six runs p4 would have passed: it is not read so
        assert next(r for r in out["confirmation"]["held_out"][f] if r["id"] == "p4")["meets_on_mean"] is False


def test_adversarial_a_point_that_fails_with_new_seeds_is_not_confirmed_and_nothing_is_accepted(study):
    table = {(f, 4, s): (0.3, 1.0) for f in HELD_OUT for s in (2, 3)} | {(HELD_OUT[0], 4, s): (0.3, 1.0) for s in (4, 5, 6)}
    _study(study, table)
    sr.run_confirmation(study, _Seeds(study, table), space=_space(), measured_for=_measured_for, log=lambda s: None)     # it meets at one feed only
    out = rd.read(study, _space())
    assert out["outcome"] == "not_confirmed" and out["accepted"] is False
    path = sr.confirmation_path(study, 4, HELD_OUT[1])
    good = path.read_text(encoding="utf-8")
    for plant, says in ((lambda d: d.update(points=["w04-16-13.2-p5"], runs=[{**r, "id": "w04-16-13.2-p5"} for r in d["runs"]]), "other values"),
                        (lambda d: d["runs"].pop(), "every point asked for"), (lambda d: d.update(seeds=[1, 2, 3]), "with the seeds"),
                        (lambda d: d.update(points=[], runs=[]), "the readings chose")):
        doc = json.loads(good)
        plant(doc)
        path.write_text(json.dumps(doc), encoding="utf-8")
        with pytest.raises(ValueError, match=says):
            rd.read(study, _space())


CHOSEN = {(f, i, s): (0.3, 1.0) for f in HELD_OUT for i in (4, 6) for s in (2, 3, 4, 5, 6)}      # p4 and p6 meet and are confirmed


def test_adversarial_a_confirmed_point_is_read_at_the_calibration_feed_and_no_outcome_moves_with_it(study):
    """p4 lies in the box on its mean although one seed does not, p6 outside it; neither changes the result or the acceptance."""
    table = CHOSEN | {(FEED, 4, 1): (1.4, 1.0), (FEED, 4, 2): (1.0, 1.0), (FEED, 4, 3): (1.0, 1.0)} | {(FEED, 6, s): (1.6, 1.0) for s in (1, 2, 3)}
    _study(study, table)
    seeds = _Seeds(study, table)
    sr.run_confirmation(study, seeds, space=_space(), measured_for=_measured_for, log=lambda s: None)
    before = rd.read(study, _space())
    assert before["outcome"] == "confirmed" and before["calibration_check"] is None
    doc = sr.run_calibration_check(study, seeds, space=_space(), measured_for=_measured_for, log=lambda s: None)
    assert doc["feed_class"] == FEED and [(r["id"].rsplit("-", 1)[1], r["seed"]) for r in doc["runs"]] == [(p, s) for p in ("p4", "p6") for s in (1, 2, 3)]
    held = {r["id"]: r["values"] for r in hm.read_wave(hm.wave_path(study, 4, HELD_OUT[0]))["runs"]}
    assert all(r["values"] == held[r["id"]] for r in doc["runs"])                                # the held-out point's, never those of the feed's own p4
    after = rd.read(study, _space())
    check = after.pop("calibration_check")
    before.pop("calibration_check")
    assert after == before                                                                      # the outcome, the region and accepted stand
    rows = {r["id"]: r for r in check["points"]}
    assert rows["p4"]["reading"] == "inside" and rows["p4"]["mean_ratios"]["throughput"] == pytest.approx(1.4 ** (1 / 3))
    assert rows["p6"]["reading"] == "outside" and rows["p6"]["entered"] == 3


def test_adversarial_the_calibration_check_needs_a_confirmed_point_and_refuses_another_file(study, capsys):
    kw = {"space": _space(), "measured_for": _measured_for}
    table = CHOSEN | {(HELD_OUT[0], 6, s): (9.0, 1.0) for s in (4, 5, 6)}                         # p6 is chosen and fails with the new seeds
    _study(study, table)
    seeds = _Seeds(study, table)
    assert sr.main(["--calibration-check", "--runs", str(study)], runner=seeds, **kw) == 1 and "only a confirmed point" in capsys.readouterr().err
    sr.run_confirmation(study, seeds, log=lambda s: None, **kw)
    for extra in (["--seeds", "7"], ["--wave", "4"], ["--feed", FEED], ["--confirm"], ["--document"]):
        with pytest.raises(SystemExit):
            sr.main(["--calibration-check", "--runs", str(study), *extra], runner=seeds, **kw)
    assert sr.main(["--calibration-check", "--runs", str(study)], runner=seeds, **kw) == 0
    path = sr.calibration_check_path(study, 4)
    good = path.read_text(encoding="utf-8")
    assert json.loads(good)["points"] == ["w04-31.5-26.5-p4"]
    other = hm.read_wave(hm.wave_path(study, 4, FEED))["runs"][4]["values"]
    for plant, says in ((lambda d: [r.update(values=other) for r in d["runs"]], "other values"), (lambda d: d["runs"].pop(), "every point asked for"),
                        (lambda d: d.update(seeds=[4, 5, 6]), "with the seeds"), (lambda d: d.update(feed_class=HELD_OUT[0]), "was run at"),
                        (lambda d: d.update(points=[], runs=[]), "the confirmed ones are")):
        doc = json.loads(good)
        plant(doc)
        path.write_text(json.dumps(doc), encoding="utf-8")
        with pytest.raises(ValueError, match=says):
            rd.read(study, _space())
    doc = json.loads(good)
    for r in doc["runs"][1:]:
        r.update(emulator_entry="choked")
    path.write_text(json.dumps(doc), encoding="utf-8")
    row = rd.read(study, _space())["calibration_check"]["points"][0]
    assert row == {"id": "p4", "entered": 1, "mean_ratios": None, "reading": "no_reading"}


def test_adversarial_the_confirmation_command_takes_nothing_from_its_caller_and_runs_nothing_before_the_readings_choose(study, capsys):
    kw = {"space": _space(), "measured_for": _measured_for}

    class Never:
        def key(self, job):
            raise AssertionError("a run was asked for")
        run = key

    assert sr.main(["--confirm", "--runs", str(study)], runner=Never(), **kw) == 1 and "readings are pending" in capsys.readouterr().err
    assert _study(study, {})["accepted"] is False
    assert sr.main(["--confirm", "--runs", str(study)], runner=Never(), **kw) == 1 and "nothing to confirm" in capsys.readouterr().err
    for extra in (["--seeds", "7"], ["--wave", "4"], ["--feed", HELD_OUT[0]]):
        with pytest.raises(SystemExit):
            sr.main(["--confirm", "--runs", str(study), *extra], runner=Never(), **kw)


def test_adversarial_replicates_of_other_seeds_are_not_what_the_rules_read(study):
    sr.run_replicates(study, 4, hm.FEEDS, (2, 5), _Seeds(study, {}), space=_space(), measured_for=_measured_for, log=lambda s: None)
    with pytest.raises(ValueError, match="readings take"):
        rd.read(study, _space())


# --- the confirmed points at half the time step (DM-072) -------------------------------------------------------------------------------------

def _pair(base, half, quantity="throughput"):
    """A point's runs at the step of the case and at half of it, the ratios of ``quantity`` as given and every other ratio one."""
    def runs(values):
        rows = []
        for seed, v in enumerate(values, 1):
            ratios = None if v is None else {"throughput": 1.0, "net_power": 1.0, "energy": 1.0, quantity: v}
            rows.append({"id": "w04-16-13.2-p4", "seed": seed, "emulator_entry": None if v is None else "complete", "ratios": ratios})
        return {"runs": rows}

    return rd.at_half_step(runs(half), runs(base))[0]


@pytest.mark.parametrize("quantity", ["throughput", "net_power"])
def test_adversarial_a_quantity_moves_only_above_both_the_floor_and_two_standard_errors(quantity):
    other = "net_power" if quantity == "throughput" else "throughput"
    small = _pair([1.0, 1.001, 0.999], [1.03, 1.031, 1.029], quantity)           # about 0.03: far above two errors, under the floor
    assert small["change"][quantity] == pytest.approx(math.log(1.03), abs=2e-3) and small["change"][quantity] < 0.05
    assert small["change"][quantity] > 2 * small["standard_error"][quantity] and small["reading"][quantity] == "holds"
    noisy = _pair([1.0, 1.5, 1.2], [1.1, 1.65, 1.32], quantity)                  # about 0.095: above the floor, under two errors
    assert 0.05 < noisy["change"][quantity] < 2 * noisy["standard_error"][quantity] and noisy["reading"][quantity] == "holds"
    up, down = _pair([1.0, 1.001], [1.2, 1.201], quantity), _pair([1.2, 1.201], [1.0, 1.001], quantity)
    assert up["reading"][quantity] == down["reading"][quantity] == "moves" and up["reading"][other] == "holds"
    assert up["change"][quantity] == pytest.approx(math.log(1.2), abs=1e-3) == -down["change"][quantity]        # half minus the case's step


def test_the_standard_error_is_that_of_the_two_means_with_their_own_counts():
    got = _pair([1.0, math.exp(0.2), math.exp(0.4)], [math.exp(0.5), math.exp(0.9), None])
    # variances 0.04 over three runs and 0.08 over two
    assert got["standard_error"]["throughput"] == pytest.approx(math.sqrt(0.04 / 3 + 0.08 / 2))
    assert got["change"]["throughput"] == pytest.approx(0.7 - 0.2) and got["entered"] == 2
    assert got["mean_ratios"]["throughput"] == pytest.approx(math.exp(0.7))


def test_adversarial_fewer_than_two_entered_runs_on_either_side_is_no_reading():
    for base, half in (([1.0, 1.0, 1.0], [1.0, None, None]), ([1.0, None, None], [1.0, 1.0, 1.0])):
        got = _pair(base, half)
        assert got["reading"] == {"throughput": "no_reading", "net_power": "no_reading"} and got["meets_on_mean"] is None
        assert got["change"] == got["standard_error"] == {"throughput": None, "net_power": None}
    assert _pair([1.0, 1.0, 1.0], [1.0, None, None])["mean_ratios"] is None


def test_adversarial_a_choked_run_at_half_the_step_does_not_enter_and_the_condition_is_the_held_out_one():
    doc = {"runs": [_run(4, 1, 1.2, 1.0), _run(4, 2, 0.1, 30.0, "choked"), _run(4, 3, 1.85, 1.0)]}
    base = {"runs": [_run(4, s, 1.0, 1.0) for s in (1, 2, 3)]}
    row = rd.at_half_step(doc, base)[0]
    assert row["entered"] == 2 and row["meets_on_mean"] is True and row["mean_ratios"]["throughput"] == pytest.approx(math.sqrt(1.2 * 1.85))
    doc["runs"][2] = _run(4, 3, 1.9, 1.0)
    assert rd.at_half_step(doc, base)[0]["meets_on_mean"] is False


def _confirmed(study, table=CHOSEN):
    """The planted study with its chosen points confirmed."""
    _study(study, table)
    sr.run_confirmation(study, _Seeds(study, table), space=_space(), measured_for=_measured_for, log=lambda s: None)


class _Never:
    def key(self, job):
        raise AssertionError("a run was asked for")
    run = key


def test_adversarial_the_step_check_takes_nothing_from_its_caller_and_needs_a_confirmed_point(study, capsys):
    kw = {"space": _space(), "measured_for": _measured_for}
    _study(study, CHOSEN)
    assert sr.main(["--step-check", "--runs", str(study)], runner=_Never(), **kw) == 1 and "only a confirmed point" in capsys.readouterr().err
    for extra in (["--seeds", "7"], ["--wave", "4"], ["--feed", HELD_OUT[0]], ["--confirm"], ["--calibration-check"], ["--document"]):
        with pytest.raises(SystemExit) as exc:
            sr.main(["--step-check", "--runs", str(study), *extra], runner=_Never(), **kw)
        assert exc.value.code == 2, extra
    assert not any(sr.path_of_step_check(study, 4, f).exists() for f in HELD_OUT)


def test_adversarial_every_confirmed_point_runs_at_both_held_out_feeds_and_seeds_1_to_3_at_half_the_step(study):
    _confirmed(study)
    seeds = _Seeds(study, CHOSEN)
    assert sr.main(["--step-check", "--runs", str(study)], runner=seeds, space=_space(), measured_for=_measured_for) == 0
    assert {j.step_share for j in seeds.asked} == {0.5} and sr.STEP_SHARE == 0.5
    assert sorted((j.feed, j.seed) for j in seeds.asked) == sorted((f, s) for f in HELD_OUT for s in (1, 2, 3) for _ in ("p4", "p6"))
    for f in HELD_OUT:
        path = sr.path_of_step_check(study, 4, f)
        assert path.name == f"step-check-wave-04-{f.replace('/', '-')}.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        wave = {r["id"]: r for r in hm.read_wave(hm.wave_path(study, 4, f))["runs"]}
        assert doc["schema"] == sr.STEP_CHECK_SCHEMA == "chancadem.hm.step-check/v1" and (doc["feed_class"], doc["step_share"]) == (f, 0.5)
        assert [(r["id"].rsplit("-", 1)[1], r["seed"]) for r in doc["runs"]] == [(p, s) for p in ("p4", "p6") for s in (1, 2, 3)]
        assert all(r["values"] == wave[r["id"]]["values"] for r in doc["runs"])
        assert not {r["key"] for r in doc["runs"]} & {r["key"] for r in hm.read_wave(sr.replicates_path(study, 4, f))["runs"]}
    hm.check_folder(study, _space())


def test_adversarial_the_step_check_is_read_beside_the_outcome_and_never_moves_it(study):
    """At half the step p4 passes twelve times the measured rate at one feed: it would fail the condition if the check entered the outcome."""
    _confirmed(study)
    before = rd.read(study, _space())
    assert before["outcome"] == "confirmed" and before["step_check"] is None
    half = {(HELD_OUT[0], 4, s): (12.0, 0.08) for s in (1, 2, 3)}
    sr.run_step_check(study, _Seeds(study, CHOSEN, half=half), space=_space(), measured_for=_measured_for, log=lambda s: None)
    after = rd.read(study, _space())
    check = after.pop("step_check")
    before.pop("step_check")
    assert after == before and after["outcome"] == "confirmed" and after["confirmation"]["points_meeting"] == ["p4", "p6"]
    assert (check["step_share"], check["seeds"], list(check["feeds"])) == (0.5, [1, 2, 3], list(HELD_OUT))
    rows = {f: {r["id"]: r for r in check["feeds"][f]} for f in HELD_OUT}
    moved, held = rows[HELD_OUT[0]]["p4"], rows[HELD_OUT[1]]["p4"]
    assert moved["reading"] == {"throughput": "moves", "net_power": "holds"} and moved["meets_on_mean"] is False
    assert held["reading"] == {"throughput": "holds", "net_power": "holds"} and held["meets_on_mean"] is True and held["change"]["throughput"] == 0.0
    assert check["points_meeting"] == ["p6"]                                     # p4 no longer meets at both feeds at half the step


def test_adversarial_one_file_alone_is_no_reading_and_is_still_validated_and_other_files_are_refused(study):
    _confirmed(study)
    sr.run_step_check(study, _Seeds(study, CHOSEN), space=_space(), measured_for=_measured_for, log=lambda s: None)
    path, other = sr.path_of_step_check(study, 4, HELD_OUT[0]), sr.path_of_step_check(study, 4, HELD_OUT[1])
    good, both = path.read_text(encoding="utf-8"), other.read_text(encoding="utf-8")
    other.unlink()
    assert rd.read(study, _space())["step_check"] is None
    base = {(r["id"], r["seed"]): r["key"] for r in hm.read_wave(sr.replicates_path(study, 4, HELD_OUT[0]))["runs"]}
    renamed = {"w04-31.5-26.5-p4": "w04-31.5-26.5-p5"}
    for plant, says in (
            (lambda d: d.update(feed_class=HELD_OUT[1]), "was run at"),
            (lambda d: d.update(step_share=0.25), "of the step"),
            (lambda d: d.update(step_share=1.0), "of the step"),
            (lambda d: d.update(seeds=[4, 5, 6]), "with the seeds"),
            (lambda d: d.update(points=[renamed.get(i, i) for i in d["points"]], runs=[{**r, "id": renamed.get(r["id"], r["id"])} for r in d["runs"]]),
             "other values"),
            (lambda d: d.update(points=["w04-31.5-26.5-p12"], runs=[{**r, "id": "w04-31.5-26.5-p12"} for r in d["runs"][:3]]), "no point"),
            (lambda d: d.update(points=d["points"][:1], runs=d["runs"][:3]), "the confirmed ones are"),
            (lambda d: [r.update(values={**r["values"], "damage_gamma": 9.0}) for r in d["runs"]], "other values"),
            (lambda d: d["runs"].pop(), "every point asked for"),
            (lambda d: d["runs"].append(d["runs"][0]), "every point asked for"),
            (lambda d: d["runs"][1].update(key=base[(d["runs"][1]["id"], d["runs"][1]["seed"])]), "at the step of the case"),
            (lambda d: d["runs"][1].update(ratios=None), "without an entry|without ratios"),
    ):
        doc = json.loads(good)
        plant(doc)
        path.write_text(json.dumps(doc), encoding="utf-8")
        with pytest.raises(ValueError, match=says):
            rd.read(study, _space())
    path.write_text(good, encoding="utf-8")
    other.write_text(both, encoding="utf-8")
    assert rd.read(study, _space())["step_check"] is not None
