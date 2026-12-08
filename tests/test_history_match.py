"""History matching of the laboratory-jaw particle simulation (requirements DM-035 to DM-041): the design of the waves over the seven
parameters of crushdem 0.10.0, the run of a point as the product's case, the Gaussian-process emulator per output, the implausibility
and the wave files.

No test here runs a study: the waves are driven by a fake run function (a smooth synthetic response, injected through the runner
interface) and the package is read only for its settings. The one test that runs the package keeps it short (a 1 kg batch, one stroke,
one overlap limit), as the other particle tests do. The tests that need ``crushdem`` 0.10.0 skip with that reason.
"""
from __future__ import annotations

import copy
import dataclasses
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from pipeline.dem import history_match as hm
from pipeline.dem import points, runs

FEED = "63/52"
POINT = points.by_id("63-52")
RELEASED = {"fracture_energy_scale": 1.0, "damage_gamma": 2.0, "restitution_ore_ore": 0.30, "restitution_ore_steel": 0.25,
            "rolling_friction_scale": 1.0, "throw_m": 0.010, "nip_angle_deg": 20.0}
MEASURED = SimpleNamespace(feed_class=FEED, throughput_kg_h=800.0, throughput_noise_kg_h=8.0, net_power_kw=0.34, net_power_noise_kw=0.0,
                           net_power_source="text, section 3.2, p. 10: measured 0.34 kW")
PACKAGE_ID = ("0.10.0", "0" * 64)


def _installed() -> str | None:
    try:
        from importlib.metadata import version

        return version("crushdem")
    except Exception:
        return None


def _at_least_0_10() -> bool:
    v = _installed()
    return v is not None and tuple(int(x) for x in v.split(".")[:2]) >= (0, 10)


needs_package = pytest.mark.skipif(not _at_least_0_10(), reason="crushdem 0.10.0 is not installed (requirements-precompute.txt)")


def _space() -> hm.Space:
    return hm.parameter_space(released=RELEASED)


class FakeRunner:
    """The run function of the tests: a smooth synthetic response of the unit coordinates, with a store keyed as the real one is, so a
    run that exists is loaded and never run again. ``scale`` multiplies both outputs, ``fail`` names the design indices that stall."""

    def __init__(self, space: hm.Space, scale: float = 1.0, fail: tuple = (), absurd: float = 1.0e9):
        self.space, self.scale, self.fail, self.absurd = space, scale, set(fail), absurd
        self.store: dict[str, dict] = {}
        self.ran: list[str] = []

    def key(self, values: dict, feed: str) -> str:
        return hm.hm_run_key(points.by_id(feed.replace("/", "-")), hm.RUN_SETTINGS, values, package_id=PACKAGE_ID)

    def response(self, values: dict, feed: str) -> tuple[float, float]:
        u = self.space.to_unit(values)
        a = 1.2 * (u[0] - 0.4) + 0.5 * (u[2] - 0.5) + 0.2 * np.sin(3.0 * u[5])
        b = 1.0 * (u[1] - 0.5) - 0.3 * (u[0] - 0.4) + 0.2 * u[6]
        return MEASURED.throughput_kg_h * self.scale * math.exp(a), MEASURED.net_power_kw * self.scale * math.exp(b)

    def run(self, values_list: list[dict], feed: str) -> list[dict]:
        out = []
        for i, values in enumerate(values_list):
            key = self.key(values, feed)
            if key in self.store:
                out.append({**self.store[key], "origin": "loaded"})
                continue
            q, p = self.response(values, feed)
            if i in self.fail:
                rec = {"status": "stalled", "error": None, "throughput_whole_run_kg_h": q * self.absurd, "net_power_whole_run_kw": p * self.absurd}
            else:
                rec = {"status": "complete", "error": None, "throughput_whole_run_kg_h": q, "net_power_whole_run_kw": p}
            self.store[key] = {**rec, "wall_s": None}
            self.ran.append(key)
            out.append({**self.store[key], "origin": "ran"})
        return out


def _run(tmp_path, wave, runner, feed=FEED):
    return hm.run_wave(tmp_path, wave, feed, runner, space=runner.space, measured=MEASURED, log=lambda s: None)


# --- the design: DM-035 -------------------------------------------------------------------------------------------------------------

def test_wave_one_is_a_maximin_latin_hypercube_with_one_point_in_each_stratum():
    space = _space()
    assert space.names == ("fracture_energy_scale", "damage_gamma", "restitution_ore_ore", "restitution_ore_steel", "rolling_friction_scale",
                           "throw_m", "nip_angle_deg")
    u = hm.latin_hypercube(9, space.dimension, hm.DESIGN_SEED)
    assert u.shape == (9, 7) and u.min() >= 0.0 and u.max() <= 1.0
    values = space.to_values(u)
    assert (hm.strata_counts(space.to_unit_many(values), 9) == 1).all()        # one point in each of the nine strata of every parameter
    ranges = {"fracture_energy_scale": (0.5, 8.0), "damage_gamma": (0.5, 8.0), "restitution_ore_ore": (0.10, 0.60),
              "restitution_ore_steel": (0.10, 0.60), "rolling_friction_scale": (0.0, 4.0), "throw_m": (0.006, 0.012), "nip_angle_deg": (15.0, 25.0)}
    for name, (lo, hi) in ranges.items():
        col = [v[name] for v in values]
        assert min(col) >= lo * (1 - 1e-12) and max(col) <= hi * (1 + 1e-12), name
        # the strata are equal widths on the parameter's own scale: the log parameters on their logarithm
        edges = np.linspace(math.log(lo), math.log(hi), 10) if name in ("fracture_energy_scale", "damage_gamma") else np.linspace(lo, hi, 10)
        got = np.log(col) if name in ("fracture_energy_scale", "damage_gamma") else np.asarray(col)
        assert sorted(int(np.searchsorted(edges, x, side="right")) - 1 for x in got) == list(range(9)), name
    assert np.array_equal(u, hm.latin_hypercube(9, 7, hm.DESIGN_SEED))        # a fixed seed gives the same design
    rng = np.random.default_rng(0)
    plain = [hm.min_distance((np.argsort(rng.random((9, 7)), axis=0) + rng.random((9, 7))) / 9.0) for _ in range(200)]
    assert hm.min_distance(u) >= float(np.median(plain))                        # maximin: no worse than the median plain hypercube


def test_a_later_wave_is_drawn_from_the_non_implausible_region(tmp_path):
    runner = FakeRunner(_space())
    first = _run(tmp_path, 1, runner)
    second = hm.design_wave(tmp_path, 2, FEED, runner.space, MEASURED)
    assert second["design"]["method"] == "non_implausible_rejection" and len(second["design"]["points"]) == 9
    assert second["design"]["candidates"] == hm.N_CANDIDATES
    assert second["design"]["non_implausible_share"] == first["region"]["share"] > 0.0
    region = hm.analyse([first], runner.space, MEASURED, 1)
    u = runner.space.to_unit_many([p["values"] for p in second["design"]["points"]])
    assert (region.implausibility(u) <= hm.THRESHOLD).all()                     # every point of the next wave is not implausible
    assert 0 < region.survivors.shape[0] <= hm.N_CANDIDATES


@pytest.fixture
def package_010(monkeypatch):
    """The command's package check passes (the version is read through ``installed_crushdem_version``); the space and the measurement are injected."""
    monkeypatch.setattr(hm, "installed_crushdem_version", lambda: "0.10.0")


def test_the_command_designs_wave_one_without_running(tmp_path, package_010):
    code = hm.main(["--wave", "1", "--runs", str(tmp_path), "--feed", FEED, "--design-only"], space=_space(), measured=MEASURED)
    doc = json.loads((tmp_path / "wave-01.json").read_text(encoding="utf-8"))
    assert code == 0 and doc["status"] == "designed" and doc["runs"] == [] and len(doc["design"]["points"]) == 9
    assert doc["design"]["method"] == "maximin_latin_hypercube" and doc["emulator"] is None and doc["region"] is None
    hm.validate_wave(doc, _space())
    again = hm.main(["--wave", "1", "--runs", str(tmp_path), "--feed", FEED, "--design-only"], space=_space(), measured=MEASURED)
    assert again == 0 and json.loads((tmp_path / "wave-01.json").read_text(encoding="utf-8"))["design"] == doc["design"]    # the same design
    assert not list(tmp_path.glob("single_particle-*"))                         # nothing ran, nothing was stored


def test_adversarial_a_design_with_two_points_in_one_stratum_is_refused(tmp_path):
    runner = FakeRunner(_space())
    doc = _run(tmp_path, 1, runner)
    hm.validate_wave(doc, runner.space)
    bad = copy.deepcopy(doc)
    bad["design"]["points"][1]["values"]["throw_m"] = bad["design"]["points"][0]["values"]["throw_m"]
    with pytest.raises(ValueError, match="throw_m"):
        hm.validate_wave(bad, runner.space)
    out = copy.deepcopy(doc)
    out["design"]["points"][3]["values"]["nip_angle_deg"] = 26.0
    with pytest.raises(ValueError, match="nip_angle_deg"):
        hm.validate_wave(out, runner.space)


# --- the run and its key: DM-036 ----------------------------------------------------------------------------------------------------

def _midpoint() -> dict:
    space = _space()
    return space.to_values(np.full((1, 7), 0.5))[0]


def test_the_run_key_changes_with_each_of_the_seven_values():
    base = _midpoint()
    key = lambda v, pid=PACKAGE_ID, point=POINT: hm.hm_run_key(point, hm.RUN_SETTINGS, v, package_id=pid)     # noqa: E731
    assert key(base) == key(dict(base)) and len(key(base)) == 64
    for name in hm.PARAMETER_NAMES:
        changed = dict(base)
        changed[name] = base[name] * (1.0 + 1e-6) if base[name] else 1e-6
        assert key(changed) != key(base), name
    assert key(base, pid=("0.10.1", PACKAGE_ID[1])) != key(base) and key(base, pid=(PACKAGE_ID[0], "1" * 64)) != key(base)
    assert key(base, point=points.by_id("31.5-26.5")) != key(base)
    with pytest.raises(ValueError, match="fracture_energy_scale"):
        key({k: v for k, v in base.items() if k != "fracture_energy_scale"})


@needs_package
def test_the_released_point_gives_the_settings_of_the_products_case():
    from crushdem.cases import barrios2020 as case

    space = hm.parameter_space()
    values = space.released_values()
    product = case.SETTINGS[points.PRODUCT_CASE]
    st = hm.settings_for(values)
    assert st.energy_parameters() == product.energy_parameters()
    assert (st.throw_m, st.nip_angle_deg) == (product.throw_m, product.nip_angle_deg)
    for f in dataclasses.fields(product):
        if f.name not in hm.PARAMETER_NAMES:
            assert getattr(st, f.name) == getattr(product, f.name), f.name         # contact, feed, ladder, bounds: the product's own
    assert values["damage_gamma"] == case.RELEASED_DAMAGE_GAMMA
    for p in space.parameters:
        assert p.low <= values[p.name] <= p.high, p.name                          # the released point lies inside the ranges
    assert hm.settings_for({**values, "fracture_energy_scale": 2.0}).energy_parameters()["fracture_energy_scale"] == 2.0


def test_adversarial_a_different_parameter_value_never_matches_a_stored_run(tmp_path):
    base = _midpoint()
    key = hm.hm_run_key(POINT, hm.RUN_SETTINGS, base, package_id=PACKAGE_ID)
    raw = runs.RawRun(point=POINT, case=points.PRODUCT_CASE, record={"marker": 1}, frames=None, key=key, wall_s=1.0)
    runs.save_raw(tmp_path, raw)
    found = runs.load_raw(tmp_path, POINT, key, points.PRODUCT_CASE)
    assert found is not None and found.record == {"marker": 1} and found.origin == "loaded"
    for name in hm.PARAMETER_NAMES:
        changed = dict(base)
        changed[name] = base[name] * (1.0 + 1e-6) if base[name] else 1e-6
        other = hm.hm_run_key(POINT, hm.RUN_SETTINGS, changed, package_id=PACKAGE_ID)
        assert runs.load_raw(tmp_path, POINT, other, points.PRODUCT_CASE) is None, name


# --- the emulator: DM-037 -----------------------------------------------------------------------------------------------------------

def _smooth(u: np.ndarray) -> np.ndarray:
    return np.sin(2.0 * u[:, 0]) + 0.5 * u[:, 1] ** 2 + u[:, 2] * u[:, 3] - 0.7 * u[:, 4] + 0.3 * np.cos(3.0 * u[:, 5]) + 0.2 * u[:, 6]


def test_the_emulator_interpolates_a_smooth_function_of_seven_inputs():
    x = hm.latin_hypercube(60, 7, 3)
    y = _smooth(x)
    gp = hm.fit_gp(x, y)
    mean, var = gp.predict(x)
    assert np.abs(mean - y).max() < 0.05 * y.std()                             # at the training points it returns the data
    xt = np.random.default_rng(11).random((400, 7))
    mean, var = gp.predict(xt)
    err = mean - _smooth(xt)
    assert math.sqrt(float(np.mean(err ** 2))) < 0.10 * y.std()
    assert (var >= 0.0).all()
    z = err / np.sqrt(np.maximum(var, 1e-300))
    assert float(np.mean(np.abs(z) <= 3.0)) > 0.9                                # its own uncertainty covers the error
    assert set(gp.hyper) >= {"length_scale", "signal_variance", "noise_variance", "mean", "log_marginal_likelihood"}
    assert len(gp.hyper["length_scale"]) == 7 and gp.hyper["noise_variance"] > 0.0


def test_leave_one_out_errors_are_near_unit_variance_on_a_draw_from_the_prior():
    n, d = 40, 7
    x = hm.latin_hypercube(n, d, 5)
    ell = np.full(d, 0.9)
    sq = ((x[:, None, :] - x[None, :, :]) / ell) ** 2
    k = 2.0 * np.exp(-0.5 * sq.sum(axis=2)) + 1e-3 * np.eye(n)
    variances = []
    for seed in range(6):
        y = 0.7 + np.linalg.cholesky(k) @ np.random.default_rng(seed).standard_normal(n)
        loo = hm.fit_gp(x, y).loo()
        e = np.asarray(loo["standardized_errors"])
        assert e.shape == (n,) and np.isfinite(e).all()
        variances.append(float(np.mean(e ** 2)))
    assert 0.6 < float(np.mean(variances)) < 1.6
    assert all(0.25 < v < 3.0 for v in variances)


def test_the_emulator_is_fitted_on_completed_runs_only(tmp_path):
    runner = FakeRunner(_space(), fail=(1, 4))
    doc = _run(tmp_path, 1, runner)
    assert len(doc["failed"]) == 2 and {f["status"] for f in doc["failed"]} == {"stalled"}
    em = doc["emulator"]
    assert em["n_train"] == 7 and len(em["training_runs"]) == 7
    assert not {f["id"] for f in doc["failed"]} & set(em["training_runs"])
    assert em["outputs"]["throughput"]["leave_one_out"]["n"] == 7 == em["outputs"]["net_power"]["leave_one_out"]["n"]
    assert set(em["outputs"]) == {"throughput", "net_power"}


def test_adversarial_a_failed_run_is_never_a_value_of_the_emulator(tmp_path):
    space = _space()
    planted = _run(tmp_path / "planted", 1, FakeRunner(space, fail=(2, 6)))        # two stalled runs carry absurd finite outputs
    assert all(math.isfinite(r["throughput_whole_run_kg_h"]) and r["throughput_whole_run_kg_h"] > 1e8
               for r in planted["runs"] if r["status"] != "complete")
    ok = [r for r in planted["runs"] if r["status"] == "complete"]
    x = space.to_unit_many([r["values"] for r in ok])
    z1 = np.array([r["outputs"]["throughput"] for r in ok])
    reference = hm.fit_gp(x, z1)
    got = planted["emulator"]["outputs"]["throughput"]["hyper"]
    assert np.allclose(got["length_scale"], reference.hyper["length_scale"]) and math.isclose(got["mean"], reference.hyper["mean"])
    assert max(abs(v) for v in planted["emulator"]["outputs"]["throughput"]["training_z"]) < 5.0     # the absurd value (log 1e9) is not among them
    # and a wave in which fewer than the minimum completed fits no emulator, and says so
    few = _run(tmp_path / "few", 1, FakeRunner(space, fail=tuple(range(8))))
    assert few["emulator"] is None and "completed" in few["region"]["reason"] and few["next_wave"]["possible"] is False


# --- the implausibility: DM-038 -----------------------------------------------------------------------------------------------------

def test_implausibility_is_zero_where_the_emulator_mean_is_the_target():
    assert hm.implausibility(np.array([0.0]), np.array([0.04]), 0.01, 0.01)[0] == 0.0
    assert hm.THRESHOLD == 3.0
    i = hm.implausibility(np.array([0.3, -0.3]), np.array([0.0, 0.0]), 0.0, 0.01)
    assert np.allclose(i, 3.0)                                                   # |0 - mu| / sqrt(v): the boundary of not implausible


def test_the_observation_variance_is_the_digitisation_noise_in_log_terms():
    v = hm.observation_variances(MEASURED)
    assert v["throughput"] == pytest.approx((8.0 / 800.0) ** 2) and v["net_power"] == 0.0     # a power the text states has no noise
    figure = SimpleNamespace(**{**vars(MEASURED), "net_power_noise_kw": 0.017, "net_power_source": "Fig. 14b, p. 12"})
    assert hm.observation_variances(figure)["net_power"] == pytest.approx((0.017 / 0.34) ** 2)


def test_adversarial_the_implausibility_uses_the_stated_variances():
    assert hm.V_DISC == {"throughput": 0.10 ** 2, "net_power": 0.15 ** 2}
    mu, s2, v_obs = 0.5, 0.04, 0.0001
    for j, disc in (("throughput", 0.01), ("net_power", 0.0225)):
        stated = hm.implausibility(np.array([mu]), np.array([s2]), v_obs, hm.V_DISC[j])[0]
        assert stated == pytest.approx(mu / math.sqrt(s2 + v_obs + disc))
        assert stated != pytest.approx(mu / math.sqrt(s2))                      # not the emulator variance alone
        assert stated != pytest.approx(mu / math.sqrt(s2 + v_obs))              # not without the discrepancy
        assert stated != pytest.approx(mu / math.sqrt(v_obs + disc))            # not without the emulator's own variance
    # the two outputs have different discrepancies, so one point has two different implausibilities
    assert hm.implausibility(np.array([0.5]), np.array([0.0]), 0.0, hm.V_DISC["throughput"])[0] > \
        hm.implausibility(np.array([0.5]), np.array([0.0]), 0.0, hm.V_DISC["net_power"])[0]


# --- the waves and their files: DM-039, DM-040 -----------------------------------------------------------------------------------------

def test_two_waves_run_end_to_end_with_a_fake_run_function_and_write_valid_wave_files(tmp_path):
    runner = FakeRunner(_space())
    first = _run(tmp_path, 1, runner)
    second = _run(tmp_path, 2, runner)
    for n, doc in ((1, first), (2, second)):
        on_disk = json.loads((tmp_path / f"wave-{n:02d}.json").read_text(encoding="utf-8"))
        assert on_disk == json.loads(json.dumps(doc))
        hm.validate_wave(on_disk, runner.space)
        assert on_disk["wave"] == n and on_disk["feed_class"] == FEED and on_disk["kind"] == "calibration" and on_disk["status"] == "analysed"
        assert len(on_disk["design"]["points"]) == 9 and len(on_disk["runs"]) == 9 and on_disk["failed"] == []
        assert set(on_disk["emulator"]["outputs"]) == {"throughput", "net_power"}
        for out in on_disk["emulator"]["outputs"].values():
            assert {"hyper", "leave_one_out", "training_z"} <= set(out) and len(out["leave_one_out"]["standardized_errors"]) == out["leave_one_out"]["n"]
        assert 0.0 <= on_disk["region"]["share"] <= 1.0 and on_disk["region"]["candidates"] == hm.N_CANDIDATES
        for r in on_disk["runs"]:
            assert r["outputs"]["throughput"] == pytest.approx(math.log(r["throughput_whole_run_kg_h"] / MEASURED.throughput_kg_h))
            assert r["outputs"]["net_power"] == pytest.approx(math.log(r["net_power_whole_run_kw"] / MEASURED.net_power_kw))
    assert first["design"]["method"] == "maximin_latin_hypercube" and second["design"]["method"] == "non_implausible_rejection"
    assert first["emulator"]["fitted_on_waves"] == [1] and second["emulator"]["fitted_on_waves"] == [1, 2]
    assert second["emulator"]["n_train"] == 18
    assert second["region"]["share"] > 0.0 and second["next_wave"] == {"possible": True, "reason": None}
    # running a wave again takes its design from its file and its runs from the store: nothing is run twice
    before = len(runner.ran)
    again = _run(tmp_path, 1, runner)
    assert again["design"] == first["design"] and len(runner.ran) == before
    assert {r["origin"] for r in again["runs"]} == {"loaded"}
    # a held-out feed runs points of the region and records ratios to the measurement, and no emulator
    held = hm.run_wave(tmp_path, 2, "31.5/26.5", runner, space=runner.space, measured=MEASURED, log=lambda s: None)
    on_disk = json.loads((tmp_path / "wave-02-31.5-26.5.json").read_text(encoding="utf-8"))
    hm.validate_wave(on_disk, runner.space)
    assert held["kind"] == "held_out" and on_disk["emulator"] is None and len(on_disk["runs"]) == 9
    region = hm.analyse([first, second], runner.space, MEASURED, 2)
    assert (region.implausibility(runner.space.to_unit_many([p["values"] for p in on_disk["design"]["points"]])) <= hm.THRESHOLD).all()
    for r in on_disk["runs"]:
        assert set(r["ratios"]) == {"throughput", "net_power", "energy"}
        assert r["ratios"]["energy"] == pytest.approx(r["ratios"]["net_power"] / r["ratios"]["throughput"])


def test_adversarial_a_wave_file_that_loses_a_field_or_gains_a_nan_is_refused(tmp_path):
    runner = FakeRunner(_space())
    doc = _run(tmp_path, 1, runner)
    for field in ("design", "runs", "failed", "emulator", "region", "next_wave", "parameters", "measured", "wave", "feed_class"):
        bad = copy.deepcopy(doc)
        del bad[field]
        with pytest.raises(ValueError, match=field):
            hm.validate_wave(bad, runner.space)
    nan = copy.deepcopy(doc)
    nan["runs"][0]["throughput_whole_run_kg_h"] = float("nan")
    with pytest.raises(ValueError, match="throughput_whole_run_kg_h"):
        hm.validate_wave(nan, runner.space)
    status = copy.deepcopy(doc)
    status["runs"][0]["status"] = "fine"
    with pytest.raises(ValueError, match="status"):
        hm.validate_wave(status, runner.space)
    hyper = copy.deepcopy(doc)
    hyper["emulator"]["outputs"]["throughput"]["hyper"]["noise_variance"] = float("inf")
    with pytest.raises(ValueError, match="noise_variance"):
        hm.validate_wave(hyper, runner.space)
    miscount = copy.deepcopy(doc)
    miscount["emulator"]["n_train"] = 8
    with pytest.raises(ValueError, match="n_train"):
        hm.validate_wave(miscount, runner.space)


def test_an_empty_region_designs_no_next_wave_and_the_file_says_so(tmp_path):
    runner = FakeRunner(_space(), scale=10.0)                    # every output ten times the measured: z = log 10 plus the response
    doc = _run(tmp_path, 1, runner)
    assert doc["region"]["non_implausible"] == 0 and doc["region"]["share"] == 0.0
    assert doc["next_wave"]["possible"] is False and "empty" in doc["next_wave"]["reason"]
    with pytest.raises(hm.NoNextWave, match="empty"):
        hm.design_wave(tmp_path, 2, FEED, runner.space, MEASURED)
    assert not (tmp_path / "wave-02.json").exists()


def test_adversarial_a_region_that_is_empty_is_never_filled_with_points(tmp_path, package_010):
    runner = FakeRunner(_space(), scale=10.0)
    _run(tmp_path, 1, runner)
    ran = len(runner.ran)
    with pytest.raises(hm.NoNextWave):
        _run(tmp_path, 2, runner)                                # running the next wave designs it first: it is refused
    assert len(runner.ran) == ran and not (tmp_path / "wave-02.json").exists()
    code = hm.main(["--wave", "2", "--runs", str(tmp_path), "--feed", FEED, "--design-only"], space=runner.space, measured=MEASURED)
    assert code == 3 and not (tmp_path / "wave-02.json").exists()      # the command says so with its own exit code
    with pytest.raises(hm.NoNextWave, match="wave 1"):           # a wave with no file before it has no region either
        hm.design_wave(tmp_path / "none", 3, FEED, runner.space, MEASURED)


# --- the command and the package: DM-041 -----------------------------------------------------------------------------------------------

def test_the_command_refuses_a_crushdem_below_0_10_0_with_the_install_line(tmp_path, monkeypatch):
    monkeypatch.setattr(hm, "installed_crushdem_version", lambda: "0.9.1")
    with pytest.raises(SystemExit) as exc:
        hm.main(["--wave", "1", "--runs", str(tmp_path / "runs"), "--feed", FEED, "--design-only"])
    assert 'crushdem[jit]==0.10.0' in str(exc.value) and "0.9.1" in str(exc.value)
    assert not (tmp_path / "runs").exists()


def test_adversarial_a_version_below_0_10_0_is_refused_and_0_10_0_is_not(tmp_path, monkeypatch):
    for bad in ("0.9.1", "0.9.9", None):
        monkeypatch.setattr(hm, "installed_crushdem_version", lambda bad=bad: bad)
        with pytest.raises(hm.PackageTooOld) as exc:
            hm.require_crushdem()
        assert "crushdem[jit]==0.10.0" in str(exc.value)
    for good in ("0.10.0", "0.10.1", "0.11.0", "1.0.0"):
        monkeypatch.setattr(hm, "installed_crushdem_version", lambda good=good: good)
        hm.require_crushdem()                                    # no refusal
    monkeypatch.setattr(hm, "installed_crushdem_version", lambda: "0.9.1")
    with pytest.raises(SystemExit):
        hm.main(["--wave", "1", "--runs", str(tmp_path), "--feed", FEED, "--design-only"])
    assert list(tmp_path.iterdir()) == []                        # nothing was written


# --- the real package, once, short -----------------------------------------------------------------------------------------------------

@needs_package
def test_a_short_real_run_goes_through_the_runner_and_is_found_again(tmp_path):
    """The one test that runs the package: a 1 kg batch, one stroke and one overlap limit at the 63/52 mm feed, through the runner's own pool,
    stored under the key of its seven values and loaded the second time."""
    space = hm.parameter_space()
    values = space.released_values()
    short = dataclasses.replace(hm.RUN_SETTINGS, mass_kg=1.0, max_strokes=1, overlaps=(0.3,))
    runner = hm.PackageRunner(tmp_path, jobs=1, threads=1, run_settings=short, log=lambda s: None)
    out = runner.run([values], FEED)[0]
    assert out["origin"] == "ran" and out["status"] in hm.STATUSES and set(out) >= {"throughput_whole_run_kg_h", "net_power_whole_run_kw"}
    stored = list(tmp_path.glob("single_particle-63-52-*.json"))
    assert len(stored) == 1 and runner.key(values, FEED)[:16] in stored[0].name
    again = runner.run([values], FEED)[0]
    assert again["origin"] == "loaded" and again["status"] == out["status"]
    assert again["throughput_whole_run_kg_h"] == out["throughput_whole_run_kg_h"]
    other = runner.key({**values, "damage_gamma": values["damage_gamma"] * 1.01}, FEED)
    assert other != runner.key(values, FEED)


def test_the_outcome_of_a_stored_record_is_read_through_the_documents_derivation():
    """The whole-run throughput and net power of a stored record of the product's run (0.9.1 or later) are those of the document's own
    ``_simulation_block``; the test reads a record of the data root when one exists and skips otherwise."""
    folder = Path("D:/_Datos/chancadem/dem-runs")
    files = sorted(folder.glob("single_particle-63-52-*.json")) if folder.is_dir() else []
    if not files:
        pytest.skip("no stored run of the product's case under the data root")
    from pipeline.dem import document

    try:
        rec = json.loads(files[0].read_text(encoding="utf-8"))["record"]
        case, comparison = document._package()
    except Exception as exc:                                            # the package is absent or the record is of another build
        pytest.skip(f"the stored record cannot be read: {exc}")
    out = hm.outcome_of_record(rec, POINT, 0.010)
    sim, _ = document._simulation_block(comparison, POINT, rec, 1.0, 17.5, None, False)
    assert out["status"] == sim["status"]
    assert out["throughput_whole_run_kg_h"] == sim["throughput_whole_run_kg_h"] and out["net_power_whole_run_kw"] == sim["net_power_whole_run_kw"]
