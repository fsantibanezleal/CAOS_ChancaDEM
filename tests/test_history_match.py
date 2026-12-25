"""History matching of the laboratory-jaw particle simulation (requirements DM-035 to DM-043): the design of the waves over the seven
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
import shutil
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from pipeline import __version__ as pipeline_version
from pipeline.dem import history_match as hm
from pipeline.dem import hm_document, points, runs

FEED = "63/52"
POINT = points.by_id("63-52")
ROOT = Path(__file__).resolve().parents[1]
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
        if len(u) > 7:                                          # the size-law space: the eighth input moves both outputs a little
            a, b = a + 0.1 * (u[7] - 0.5), b - 0.05 * (u[7] - 0.5)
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
    region = hm.analyse([first], runner.space, 1)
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
    product = case.SETTINGS[points.STUDIED_CASE]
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
    raw = runs.RawRun(point=POINT, case=points.STUDIED_CASE, record={"marker": 1}, frames=None, key=key, wall_s=1.0)
    runs.save_raw(tmp_path, raw)
    found = runs.load_raw(tmp_path, POINT, key, points.STUDIED_CASE)
    assert found is not None and found.record == {"marker": 1} and found.origin == "loaded"
    for name in hm.PARAMETER_NAMES:
        changed = dict(base)
        changed[name] = base[name] * (1.0 + 1e-6) if base[name] else 1e-6
        other = hm.hm_run_key(POINT, hm.RUN_SETTINGS, changed, package_id=PACKAGE_ID)
        assert runs.load_raw(tmp_path, POINT, other, points.STUDIED_CASE) is None, name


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
    _, var_train = gp.predict(x)
    assert float(var_train.max()) < 0.2 * float(var.mean())                     # it is sure where it has data and less sure away from it
    assert 0.5 < gp.loo()["mean_square"] < 2.0                                   # its leave-one-out errors are near unit variance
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
    region = hm.analyse([first, second], runner.space, 2)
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
    # since DM-057 a calibration wave 2 to 4 after an empty region is designed from its fallback: the region that designs nothing is wave 4's
    runner = FakeRunner(_space(), scale=10.0)                    # every output ten times the measured: z = log 10 plus the response
    for k in (1, 2, 3, 4):
        doc = _run(tmp_path, k, runner)
        assert doc["region"]["non_implausible"] == 0 and doc["region"]["share"] == 0.0
    assert doc["next_wave"]["possible"] is False and "empty" in doc["next_wave"]["reason"]
    with pytest.raises(hm.NoNextWave, match="empty"):
        hm.design_wave(tmp_path, 5, FEED, runner.space, MEASURED)
    assert not (tmp_path / "wave-05.json").exists()


def test_adversarial_a_region_that_is_empty_is_never_filled_with_points(tmp_path, package_010):
    runner = FakeRunner(_space(), scale=10.0)
    for k in (1, 2, 3, 4):
        _run(tmp_path, k, runner)
    ran = len(runner.ran)
    with pytest.raises(hm.NoNextWave):
        _run(tmp_path, 5, runner)                                # running the next wave designs it first: it is refused
    assert len(runner.ran) == ran and not (tmp_path / "wave-05.json").exists()
    code = hm.main(["--wave", "5", "--runs", str(tmp_path), "--feed", FEED, "--design-only"], space=runner.space, measured=MEASURED)
    assert code == 3 and not (tmp_path / "wave-05.json").exists()      # the command says so with its own exit code
    with pytest.raises(hm.NoNextWave, match="wave 1"):           # a wave with no file before it has no region either
        hm.design_wave(tmp_path / "none", 3, FEED, runner.space, MEASURED)


# --- the failed-run rule: DM-042 -----------------------------------------------------------------------------------------------------

BATCH_KG = 10.0


class StoppingRunner(FakeRunner):
    """The fake run function with stopped runs that carry the masses of their batch: ``partial`` maps a design index to a status and the
    share of the batch passed; ``overflow`` names the indices whose first run ends in a contact overflow (a run with ``max_contacts``
    set completes); ``calls`` records each call's ``max_contacts``."""

    def __init__(self, space, partial=None, overflow=(), **kw):
        super().__init__(space, **kw)
        self.partial, self.overflow, self.calls = dict(partial or {}), set(overflow), []

    def key(self, values, feed, max_contacts=None):
        return hm.hm_run_key(points.by_id(feed.replace("/", "-")), hm.RUN_SETTINGS, values, package_id=PACKAGE_ID, max_contacts=max_contacts)

    def run(self, values_list, feed, max_contacts=None):
        self.calls.append(max_contacts)
        out = []
        for i, values in enumerate(values_list):
            key = self.key(values, feed, max_contacts)
            if key in self.store:
                out.append({**self.store[key], "origin": "loaded"})
                continue
            q, p = self.response(values, feed)
            masses = {"mass_fed_kg": BATCH_KG, "mass_passed_kg": BATCH_KG, "pending_kg": 0.0}
            if max_contacts is None and i in self.overflow:
                rec = {"status": "worker_error", "error": "ContactOverflowError: a sphere has more than 32 simultaneous contacts; raise max_contacts",
                       "throughput_whole_run_kg_h": None, "net_power_whole_run_kw": None,
                       "mass_fed_kg": None, "mass_passed_kg": None, "pending_kg": None}
            elif max_contacts is None and i in self.partial:
                status, share = self.partial[i]
                rec = {"status": status, "error": None, "throughput_whole_run_kg_h": q * share, "net_power_whole_run_kw": p,
                       "mass_fed_kg": 0.8 * BATCH_KG, "mass_passed_kg": share * BATCH_KG, "pending_kg": 0.2 * BATCH_KG}
            else:
                rec = {"status": "complete", "error": None, "throughput_whole_run_kg_h": q, "net_power_whole_run_kw": p, **masses}
            self.store[key] = {**rec, "wall_s": None}
            self.ran.append(key)
            out.append({**self.store[key], "origin": "ran"})
        return out


def test_stopped_runs_enter_as_drained_or_choked_and_the_region_is_stated_under_both_rules(tmp_path):
    runner = StoppingRunner(_space(), partial={1: ("stalled", 0.995), 3: ("max_strokes", 0.40), 5: ("max_strokes", 0.99)})
    doc = hm.run_wave(tmp_path, 1, FEED, runner, space=runner.space, measured=MEASURED, log=lambda s: None, rule="2026-12-12")
    hm.validate_wave(doc, runner.space)
    by_id = {r["id"]: r for r in doc["runs"]}
    assert doc["failed_run_rule"] == "2026-12-12" and hm.FAILED_RUN_RULE == hm.SCREEN_RULE
    assert by_id["w01-p1"]["emulator_entry"] == "drained" and by_id["w01-p1"]["passed_share"] == pytest.approx(0.995)
    assert by_id["w01-p5"]["emulator_entry"] == "drained"                       # exactly 99 percent is drained
    assert by_id["w01-p3"]["emulator_entry"] == "choked" and by_id["w01-p3"]["throughput_upper_bound"] is True
    assert all(r["throughput_upper_bound"] is False for r in doc["runs"] if r["id"] != "w01-p3")
    assert doc["failed"] == [] and doc["emulator"]["n_train"] == 9
    assert {"w01-p1", "w01-p3", "w01-p5"} <= set(doc["emulator"]["training_runs"])
    rules = doc["regions_by_rule"]
    assert set(rules) == set(hm.FAILED_RUN_RULES)
    assert rules["2026-12-12"]["n_train"] == 9 and rules["2026-12-12"]["share"] == doc["region"]["share"]
    assert rules["2026-12-08"]["n_train"] == 6 and not {"w01-p1", "w01-p3", "w01-p5"} & set(rules["2026-12-08"]["training_runs"])
    # the rule of 2026-12-08 run as the wave's rule admits none of them
    old = hm.run_wave(tmp_path / "old", 1, FEED, StoppingRunner(_space(), partial=runner.partial), space=runner.space, measured=MEASURED,
                      log=lambda s: None, rule="2026-12-08")
    assert old["failed_run_rule"] == "2026-12-08" and old["emulator"]["n_train"] == 6
    assert {f["id"] for f in old["failed"]} == {"w01-p1", "w01-p3", "w01-p5"}


def test_a_contact_overflow_runs_again_once_with_max_contacts_64(tmp_path):
    runner = StoppingRunner(_space(), overflow=(4,))
    doc = _run(tmp_path, 1, runner)
    r = {x["id"]: x for x in doc["runs"]}["w01-p4"]
    assert runner.calls == [None, hm.RERUN_MAX_CONTACTS] and r["status"] == "complete" and r["emulator_entry"] == "complete"
    assert r["rerun"]["max_contacts"] == 64 and "ContactOverflowError" in r["rerun"]["first_error"]
    assert r["key"] == runner.key(r["values"], FEED, 64) != r["rerun"]["first_key"] == runner.key(r["values"], FEED)
    # the keys of runs that do not set max_contacts are the ones they had
    assert runner.key(r["values"], FEED) == hm.hm_run_key(POINT, hm.RUN_SETTINGS, r["values"], package_id=PACKAGE_ID)
    # running the wave again loads the second run and runs nothing
    before = len(runner.ran)
    again = _run(tmp_path, 1, runner)
    assert len(runner.ran) == before and {x["origin"] for x in again["runs"]} == {"loaded"}


def test_running_a_wave_again_goes_straight_to_the_stored_rerun_of_an_overflow(tmp_path):
    runner = StoppingRunner(_space(), overflow=(4,))
    first = _run(tmp_path, 1, runner)
    for key in [k for k, v in runner.store.items() if v["status"] == "worker_error"]:
        del runner.store[key]                                                    # the real store keeps no worker error
    runner.calls.clear()
    before = len(runner.ran)
    again = _run(tmp_path, 1, runner)
    assert len(runner.ran) == before and {x["origin"] for x in again["runs"]} == {"loaded"}
    assert runner.calls == [None, hm.RERUN_MAX_CONTACTS]                          # eight points at once, then p4 with its rerun's setting
    r = {x["id"]: x for x in again["runs"]}["w01-p4"]
    assert r["rerun"] == {x["id"]: x for x in first["runs"]}["w01-p4"]["rerun"] and r["status"] == "complete"
    assert r["key"] == runner.key(r["values"], FEED, hm.RERUN_MAX_CONTACTS)


def test_adversarial_a_worker_error_or_an_unknown_share_never_enters_and_a_mislabelled_file_is_refused(tmp_path):
    space = _space()
    runner = StoppingRunner(space, partial={2: ("stalled", 0.999)}, overflow=(6,))
    runner.run = _overflow_twice(runner)
    doc = _run(tmp_path, 1, runner)
    by_id = {r["id"]: r for r in doc["runs"]}
    assert by_id["w01-p6"]["status"] == "worker_error" and by_id["w01-p6"]["emulator_entry"] is None
    assert "w01-p6" not in doc["emulator"]["training_runs"] and {f["id"] for f in doc["failed"]} == {"w01-p6"}
    assert runner.calls.count(64) == 1                                          # run again once, never twice
    # a stopped run whose masses are absent stays out, as does a max_wall_time run that passed its whole batch
    assert hm.emulator_entry("stalled", None) is None and hm.emulator_entry("max_wall_time", 1.0) is None
    assert hm.emulator_entry("overlap_error", 1.0) is None and hm.emulator_entry("stalled", 0.5, "2026-12-08") is None
    with pytest.raises(ValueError, match="failed-run rule"):
        hm.emulator_entry("stalled", 0.5, "2026-12-31")
    # a file that marks a drained run as an upper bound, or a choked run as not one, or a share above one, is refused
    for field, value in (("throughput_upper_bound", True), ("passed_share", 1.5), ("emulator_entry", "partial")):
        bad = copy.deepcopy(doc)
        {r["id"]: r for r in bad["runs"]}["w01-p2"][field] = value
        with pytest.raises(ValueError):
            hm.validate_wave(bad, space)
    bad = copy.deepcopy(doc)
    bad["failed_run_rule"] = "2026-12-31"
    with pytest.raises(ValueError, match="failed_run_rule"):
        hm.validate_wave(bad, space)


def _overflow_twice(runner):
    """A run function whose contact overflow also overflows with max_contacts set: the second outcome stays a worker error."""
    original = runner.run

    def run(values_list, feed, max_contacts=None):
        if max_contacts is not None:
            runner.calls.append(max_contacts)
            return [{"status": "worker_error", "error": "ContactOverflowError: a sphere has more than 64 simultaneous contacts",
                     "throughput_whole_run_kg_h": None, "net_power_whole_run_kw": None, "mass_fed_kg": None, "mass_passed_kg": None,
                     "pending_kg": None, "wall_s": None, "origin": "ran"} for _ in values_list]
        return original(values_list, feed)
    return run


# --- the choke screen: DM-043 ---------------------------------------------------------------------------------------------------------

class ChokeRunner(StoppingRunner):
    """The fake run function with a choked corner: a point whose first unit coordinate is below ``edge`` stalls with 5 percent of its batch
    passed and a throughput a hundredth of the response."""

    def __init__(self, space, edge=1 / 3, **kw):
        super().__init__(space, **kw)
        self.edge = edge

    def run(self, values_list, feed, max_contacts=None):
        self.partial = {i: ("stalled", 0.05) for i, v in enumerate(values_list) if self.space.to_unit(v)[0] < self.edge}
        out = super().run(values_list, feed, max_contacts)
        for i, o in enumerate(out):
            if i in self.partial and o["origin"] == "ran":
                o["throughput_whole_run_kg_h"] *= 0.01 / 0.05
                self.store[self.key(values_list[i], feed, max_contacts)]["throughput_whole_run_kg_h"] = o["throughput_whole_run_kg_h"]
        return out


def test_the_choke_screen_keeps_choked_runs_out_of_the_emulators_and_rules_out_their_neighbourhood(tmp_path):
    space = _space()
    doc = _run(tmp_path, 1, ChokeRunner(space))
    hm.validate_wave(doc, space)
    assert doc["failed_run_rule"] == hm.SCREEN_RULE
    choked = {r["id"] for r in doc["runs"] if r["emulator_entry"] == "choked"}
    assert len(choked) == 3                                                       # one Latin-hypercube stratum in three of the first column
    em = doc["emulator"]
    assert em["n_train"] == 6 and not choked & set(em["training_runs"])
    screen = em["choke_screen"]
    assert screen["training_runs"] == [r["id"] for r in doc["runs"]] and sorted(screen["labels"]) == [-1] * 3 + [1] * 6
    assert {rid for rid, lab in zip(screen["training_runs"], screen["labels"]) if lab < 0} == choked
    assert doc["region"]["choke_screen"]["n_choked"] == 3 and doc["region"]["choke_screen"]["ruled_out"] >= 0
    assert set(doc["regions_by_rule"]) == set(hm.FAILED_RUN_RULES)
    assert doc["regions_by_rule"]["2026-12-12"]["n_train"] == 9 and doc["regions_by_rule"][hm.SCREEN_RULE]["n_train"] == 6
    # the screen predicts the labels at its runs and rules out the choked corner of the space
    screened = hm.analyse([doc], space, 1, hm.SCREEN_RULE)
    x = space.to_unit_many([r["values"] for r in doc["runs"]])
    labels = np.array([-1.0 if r["id"] in choked else 1.0 for r in doc["runs"]])
    assert (np.sign(screened.screen.predict(x)[0]) == labels).all()
    corner = screened.survivors[:, 0] < 0.15
    assert corner.mean() < 0.05


def test_adversarial_the_screen_needs_both_labels_and_a_file_whose_screen_disagrees_is_refused(tmp_path):
    space = _space()
    plain = _run(tmp_path / "plain", 1, StoppingRunner(space))                    # nothing choked: one label only, no screen
    assert plain["emulator"]["choke_screen"] is None and plain["region"]["choke_screen"] is None
    assert plain["regions_by_rule"][hm.SCREEN_RULE]["share"] == plain["regions_by_rule"]["2026-12-12"]["share"]
    doc = _run(tmp_path / "choke", 1, ChokeRunner(space))
    for edit in (lambda cs: cs["labels"].pop(), lambda cs: cs.update(labels=[1] * len(cs["labels"]))):
        bad = copy.deepcopy(doc)
        edit(bad["emulator"]["choke_screen"])
        with pytest.raises(ValueError, match="choke screen"):
            hm.validate_wave(bad, space)
    # a choked run with no logarithm (nothing passed) still labels the screen, and never enters the emulators
    zero = dict(doc["runs"][0], status="stalled", passed_share=0.0, outputs=None, emulator_entry=None, throughput_upper_bound=False)
    assert hm.screen_label(zero) == -1 and not hm.enters(zero, hm.SCREEN_RULE) and not hm.enters(zero, "2026-12-12")


# --- the command and the package: DM-041 -----------------------------------------------------------------------------------------------

def test_the_command_refuses_a_crushdem_below_0_10_0_with_the_install_line(tmp_path, monkeypatch):
    monkeypatch.setattr(hm, "installed_crushdem_version", lambda: "0.9.1")
    with pytest.raises(SystemExit) as exc:
        hm.main(["--wave", "1", "--runs", str(tmp_path / "runs"), "--feed", FEED, "--design-only"])
    assert 'crushdem[jit]==0.11.0' in str(exc.value) and "0.10.0 or later" in str(exc.value) and "0.9.1" in str(exc.value)
    assert not (tmp_path / "runs").exists()


def test_adversarial_a_version_below_0_10_0_is_refused_and_0_10_0_is_not(tmp_path, monkeypatch):
    for bad in ("0.9.1", "0.9.9", None):
        monkeypatch.setattr(hm, "installed_crushdem_version", lambda bad=bad: bad)
        with pytest.raises(hm.PackageTooOld) as exc:
            hm.require_crushdem()
        assert "crushdem[jit]==0.11.0" in str(exc.value) and "0.10.0 or later" in str(exc.value)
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
    stored = [f for f in tmp_path.glob("single_particle-63-52-*.json") if not f.name.endswith(".wall.json")]
    assert len(stored) == 1 and runner.key(values, FEED)[:16] in stored[0].name
    again = runner.run([values], FEED)[0]
    assert again["origin"] == "loaded" and again["status"] == out["status"]
    assert again["throughput_whole_run_kg_h"] == out["throughput_whole_run_kg_h"]
    other = runner.key({**values, "damage_gamma": values["damage_gamma"] * 1.01}, FEED)
    assert other != runner.key(values, FEED)
    # the outcome is the document's own derivation of the stored record, not a recomputation
    from pipeline.dem import document

    rec = json.loads(stored[0].read_text(encoding="utf-8"))["record"]
    _, comparison = document._package()
    sim, _ = document._simulation_block(comparison, POINT, rec, 1.0, 17.5, None, False, with_energy=False)
    assert "energy" not in rec["attempts"][-1] and sim["energy"] is None                                  # a study's run keeps no account
    assert out["status"] == sim["status"] == rec["attempts"][-1]["status"]
    assert out["throughput_whole_run_kg_h"] == sim["throughput_whole_run_kg_h"] and out["net_power_whole_run_kw"] == sim["net_power_whole_run_kw"]
    assert rec["settings"]["energy_parameters"]["damage_gamma"] == pytest.approx(values["damage_gamma"])      # the record is of the seven values


# --- the document: DM-044 to DM-047 -------------------------------------------------------------------------------------------------------
# The document (``hm_document``) is a pure reading of the wave files. The corpus below is made once with the fake run function (four
# calibration waves and the two held-out waves of wave 4, as the study does), on a small candidate set so it is quick; each test copies it
# and edits the copy.

HELD_OUT = ("31.5/26.5", "16/13.2")
VERSION = pipeline_version


def _measured_for(feed: str) -> SimpleNamespace:
    return SimpleNamespace(**{**vars(MEASURED), "feed_class": feed})


@pytest.fixture(scope="module")
def corpus(tmp_path_factory):
    folder = tmp_path_factory.mktemp("hm-corpus")
    mp = pytest.MonkeyPatch()
    mp.setattr(hm, "N_CANDIDATES", 4000)
    try:
        runner = FakeRunner(_space())
        for wave in (1, 2, 3, 4):
            hm.run_wave(folder, wave, FEED, runner, space=runner.space, measured=MEASURED, log=lambda s: None)
        for feed in HELD_OUT:
            hm.run_wave(folder, 4, feed, runner, space=runner.space, measured=_measured_for(feed), log=lambda s: None)
    finally:
        mp.undo()
    return folder


@pytest.fixture
def waves(corpus, tmp_path, monkeypatch):
    """A copy of the corpus the test may edit, with the small candidate set the corpus was made with."""
    monkeypatch.setattr(hm, "N_CANDIDATES", 4000)
    folder = tmp_path / "hm"
    shutil.copytree(corpus, folder, ignore=shutil.ignore_patterns("single_particle-*"))
    return folder


def _snapshot(folder) -> dict:
    return {p.name: p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def _edit(folder, feed: str, fn) -> None:
    path = hm.wave_path(folder, 4, feed)
    doc = json.loads(path.read_text(encoding="utf-8"))
    fn(doc)
    path.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")


def _ratios(throughput: float, power: float) -> dict:
    return {"throughput": throughput, "net_power": power, "energy": power / throughput}


def _plant(folder, feed: str, table: dict) -> None:
    """Set held-out runs by point index: ``(throughput ratio, power ratio, entry)``; a choked entry also marks its throughput an upper bound."""
    def edit(doc):
        for i, (t, p, entry) in table.items():
            r = doc["runs"][i]
            r["ratios"] = _ratios(t, p)
            r["emulator_entry"] = entry
            r["throughput_upper_bound"] = entry == "choked"
            r["status"] = "complete" if entry == "complete" else "max_strokes"
            r["passed_share"] = {"complete": 1.0, "drained": 0.995, "choked": 0.5}[entry]
    _edit(folder, feed, edit)


class _NoRun:
    """A run function that fails the test when it is touched: the document command never runs a simulation."""

    def key(self, *a, **k):
        raise AssertionError("the document command asked for a run key")

    def run(self, *a, **k):
        raise AssertionError("the document command ran a simulation")


def test_the_document_command_builds_from_wave_files_and_runs_nothing(waves, tmp_path, package_010):
    out = tmp_path / "out"
    assert hm.main(["--document", "--runs", str(waves), "--output", str(out)], space=_space()) == 0
    first = (out / "dem" / "history-match.json").read_bytes()
    doc = json.loads(first)
    assert doc["schema"] == "chancadem.dem.history-match/v1" and doc["engine_version"] == pipeline_version
    out2 = tmp_path / "out2"
    assert hm.main(["--document", "--runs", str(waves), "--output", str(out2)], space=_space()) == 0
    assert (out2 / "dem" / "history-match.json").read_bytes() == first          # two builds, the same bytes
    assert hm_document.build(waves, _space(), VERSION) == hm_document.build(waves, _space(), VERSION)


def test_the_document_command_lists_the_document_in_an_existing_index_and_writes_no_index_otherwise(waves, tmp_path, package_010):
    """DM-049: building the document refreshes the index's files and the readiness record, so the web reads it and a staged release tree
    admits it without a second bake; without an index the command writes neither (they are the bake's)."""
    out = tmp_path / "out"
    (out / "manifests").mkdir(parents=True)
    (out / "manifests" / "index.json").write_text(json.dumps({"schema": "chancadem.index/v1", "cases": [], "files": []}), encoding="utf-8")
    assert hm.main(["--document", "--runs", str(waves), "--output", str(out)], space=_space()) == 0
    index = json.loads((out / "manifests" / "index.json").read_text(encoding="utf-8"))
    assert "dem/history-match.json" in index["files"] and index["cases"] == []
    ready = json.loads((out / "readiness.json").read_text(encoding="utf-8"))      # the readiness of the tree is rewritten with it
    assert next(c for c in ready["contracts"] if c["id"] == "dem-history-match")["state"] == "available"
    bare = tmp_path / "bare"
    assert hm.main(["--document", "--runs", str(waves), "--output", str(bare)], space=_space()) == 0
    assert not (bare / "manifests").exists() and not (bare / "readiness.json").exists()


def test_adversarial_the_document_command_never_runs_designs_or_writes_a_wave(waves, tmp_path, package_010, monkeypatch):
    monkeypatch.setattr(hm, "PackageRunner", lambda *a, **k: _NoRun())
    monkeypatch.setattr(hm, "run_wave", lambda *a, **k: pytest.fail("the document command ran a wave"))
    monkeypatch.setattr(hm, "design_wave", lambda *a, **k: pytest.fail("the document command designed a wave"))
    before = _snapshot(waves)
    assert hm.main(["--document", "--runs", str(waves), "--output", str(tmp_path / "out")], space=_space(), runner=_NoRun()) == 0
    assert _snapshot(waves) == before                                           # no wave written, none changed, nothing added
    with pytest.raises(SystemExit):                                             # a wave and the document are two commands
        hm.main(["--document", "--wave", "1", "--runs", str(waves)], space=_space())
    with pytest.raises(SystemExit):
        hm.main(["--wave", "1", "--runs", str(waves), "--output", str(tmp_path)], space=_space())
    assert _snapshot(waves) == before


def test_the_document_states_the_parameters_the_measurements_and_every_wave(waves):
    doc = hm_document.build(waves, _space(), VERSION)
    assert doc["engine_version"] == VERSION and doc["primary_rule"] == hm.FAILED_RUN_RULE and doc["failed_run_rules"] == list(hm.FAILED_RUN_RULES)
    assert [p["name"] for p in doc["parameters"]] == list(hm.PARAMETER_NAMES)
    assert all(set(p) == {"name", "low", "high", "log", "released"} for p in doc["parameters"])
    assert [m["feed_class"] for m in doc["measured"]] == [FEED, *HELD_OUT]
    assert doc["files"] == {"calibration": [f"wave-0{k}.json" for k in (1, 2, 3, 4)],
                            "held_out": ["wave-04-31.5-26.5.json", "wave-04-16-13.2.json"], "missing": []}
    assert doc["thresholds"] == {"implausibility_cutoff": 3.0, "calibration_box": {"throughput": [0.8, 1.25], "net_power": [0.7, 1.3]},
                                 "held_out": {"throughput_max": 1.5, "energy_min": 0.5}, "kill_throughput": 2.0}
    assert [w["wave"] for w in doc["calibration_waves"]] == [1, 2, 3, 4]
    assert [w["feed_class"] for w in doc["held_out_waves"]] == list(HELD_OUT)
    for w in doc["calibration_waves"]:
        assert len(w["runs"]) == 9 and set(w["regions_by_rule"]) == set(hm.FAILED_RUN_RULES) and w["closest_run"] is not None
        assert set(w["predicted_ratio"]) == {"throughput", "net_power"} and set(w["runs"][0]) >= {"id", "values", "status", "entry", "passed_share", "ratios"}
        for r in w["runs"]:
            assert r["ratios"] is None or all(v > 0 for v in r["ratios"].values())
    for w in doc["held_out_waves"]:
        assert [r["id"] for r in w["runs"]] == [f"p{i}" for i in range(9)] and all("meets" in r for r in w["runs"])
    text = json.dumps(doc)
    assert str(waves) not in text and "\\" not in text and ":/" not in text    # no local path reaches the document


def test_the_verdict_follows_the_clauses_and_a_choked_run_never_meets(waves):
    far = (3.0, 3.0, "complete")                                               # a point that meets nowhere
    _plant(waves, HELD_OUT[0], {i: far for i in range(9)} | {0: (1.0, 1.0, "complete"), 1: (1.4, 0.8, "complete"), 2: (0.5, 1.0, "choked"),
                                                           3: (1.5, 0.8, "complete"), 4: (1.0, 0.4, "complete")})
    _plant(waves, HELD_OUT[1], {i: far for i in range(9)} | {0: (1.0, 1.0, "complete"), 1: (1.0, 1.0, "drained"), 2: (0.5, 1.0, "choked")})
    doc = hm_document.build(waves, _space(), VERSION)
    runs = {w["feed_class"]: {r["id"]: r for r in w["runs"]} for w in doc["held_out_waves"]}
    assert [runs[HELD_OUT[0]][f"p{i}"]["meets"] for i in range(5)] == [True, True, False, True, False]   # choked false, the limit 1.5 meets, energy 0.4 fails
    assert runs[HELD_OUT[0]]["p2"]["ratios"]["throughput"] == 0.5 and runs[HELD_OUT[0]]["p2"]["entry"] == "choked"
    c2 = doc["verdict"]["clause_2"]
    assert c2["reading"] == "per_parameter_set" and c2["points_meeting"] == {HELD_OUT[0]: ["p0", "p1", "p3"], HELD_OUT[1]: ["p0", "p1"]}
    assert c2["points_meeting_at_every_feed"] == ["p0", "p1"] and c2["met"] is True
    # the result is a function of the clauses
    decide = hm_document.decide
    assert decide(True, True, [False, False, False], None) == "accepted" and decide(True, False, [False, False, False], None) == "neither"
    assert decide(False, True, [False, False, False], None) == "neither" and decide(True, True, [False, True, False], None) == "killed"
    assert decide(True, True, [False, False, False], "wave-04.json is absent") == "pending"
    assert doc["verdict"]["result"] == decide(doc["verdict"]["clause_1"]["met"], True, [k["fired"] for k in doc["verdict"]["kills"].values()], None)
    c1 = doc["verdict"]["clause_1"]
    assert 0 <= c1["in_box"] <= c1["survivors"] and c1["candidates"] == 4000 and c1["met"] == (c1["in_box"] > 0)
    assert c1["in_box_share_of_region"] == (c1["in_box"] / c1["survivors"] if c1["survivors"] else None) and c1["agrees_with_wave_file"] is True
    assert doc["verdict"]["kills"]["region_empty"] == {"fired": c1["survivors"] == 0, "wave": 4, "candidates": 4000, "survivors": c1["survivors"]}


def test_adversarial_a_choked_run_meets_nothing_and_never_counts_against_the_region(waves):
    far = (3.0, 3.0, "complete")
    _plant(waves, HELD_OUT[0], {i: far for i in range(9)} | {0: (1.0, 1.0, "complete")})
    _plant(waves, HELD_OUT[1], {i: far for i in range(9)} | {0: (1.0, 1.0, "choked")})      # its ratios are inside the limits, its throughput an upper bound
    v = hm_document.build(waves, _space(), VERSION)["verdict"]
    assert v["clause_2"]["points_meeting"] == {HELD_OUT[0]: ["p0"], HELD_OUT[1]: []}
    assert v["clause_2"]["points_meeting_at_every_feed"] == [] and v["clause_2"]["met"] is False
    # a throughput ratio above 2.0 at every point of a feed fires that kill; a choked run above it is no evidence, so it does not
    _plant(waves, HELD_OUT[1], {i: (2.5, 1.0, "complete") for i in range(9)})
    v = hm_document.build(waves, _space(), VERSION)["verdict"]
    assert v["kills"]["held_out_throughput"]["fired"] is True and v["result"] == "killed"
    assert v["kills"]["held_out_throughput"]["feeds"][HELD_OUT[1]]["fired"] is True and v["kills"]["held_out_throughput"]["feeds"][HELD_OUT[0]]["fired"] is False
    _plant(waves, HELD_OUT[1], {0: (2.5, 1.0, "choked")})
    k = hm_document.build(waves, _space(), VERSION)["verdict"]["kills"]["held_out_throughput"]
    assert k["feeds"][HELD_OUT[1]] == {"runs_with_ratios": 9, "above_limit": 8, "min_throughput_ratio": 2.5, "fired": False} and k["fired"] is False


def test_adversarial_a_local_path_or_an_invalid_wave_file_never_reaches_the_document(waves, tmp_path, package_010):
    with pytest.raises(ValueError, match="local path"):
        hm_document.check_no_local_path({"files": {"calibration": ["D:/_Training/chancadem-hm/wave-01.json"]}})
    with pytest.raises(ValueError, match="local path"):
        hm_document.check_no_local_path({"note": "C:\\Users\\someone"})
    other = tmp_path / "other"
    shutil.copytree(waves, other)
    _edit(waves, HELD_OUT[0], lambda d: d["measured"].update(net_power_source="read from D:\\_Training\\chancadem-hm\\paper.pdf"))
    out = tmp_path / "out"
    assert hm.main(["--document", "--runs", str(waves), "--output", str(out)], space=_space()) == 3
    assert not out.exists()
    _edit(other, FEED, lambda d: d.pop("runs"))                                    # a wave file that lost a field is refused, naming it
    assert hm.main(["--document", "--runs", str(other), "--output", str(out)], space=_space()) == 3 and not out.exists()


def test_adversarial_missing_wave_files_leave_the_verdict_pending_and_no_file_refuses(waves, tmp_path, package_010):
    hm.wave_path(waves, 4, FEED).unlink()
    doc = hm_document.build(waves, _space(), VERSION)
    v = doc["verdict"]
    assert v["result"] == "pending" and "wave-04.json" in v["pending_reason"] and doc["files"]["missing"] == ["wave-04.json"]
    assert v["clause_1"]["met"] is None and v["kills"]["region_empty"]["fired"] is None and len(doc["calibration_waves"]) == 3
    assert v["clause_2"]["met"] is not None                                        # the held-out files exist: that clause is still read
    hm.wave_path(waves, 4, HELD_OUT[1]).unlink()
    v = hm_document.build(waves, _space(), VERSION)["verdict"]
    assert v["result"] == "pending" and "wave-04-16-13.2.json" in v["pending_reason"] and v["clause_2"]["met"] is None
    assert v["kills"]["held_out_throughput"]["fired"] is None and v["clause_2"]["points_meeting_at_every_feed"] is None
    # no wave file at all: a message, exit code 3, nothing written
    empty, out = tmp_path / "empty", tmp_path / "out"
    empty.mkdir()
    assert hm.main(["--document", "--runs", str(empty), "--output", str(out)], space=_space()) == 3
    assert not out.exists()


def test_adversarial_a_held_out_run_without_ratios_is_listed_and_counts_in_neither_direction(waves):
    def lose(doc):
        r = doc["runs"][3]
        r.update(status="overlap_error", ratios=None, outputs=None, emulator_entry=None, throughput_upper_bound=False, passed_share=None,
                 throughput_whole_run_kg_h=None, net_power_whole_run_kw=None, used_by_emulator=False, observed_implausibility=None)
        doc["failed"].append({"id": r["id"], "status": "overlap_error", "error": None, "reason": "overlap_error"})
    _edit(waves, HELD_OUT[0], lose)
    _plant(waves, HELD_OUT[0], {i: (2.5, 1.0, "complete") for i in range(9) if i != 3})
    doc = hm_document.build(waves, _space(), VERSION)
    run = next(r for w in doc["held_out_waves"] if w["feed_class"] == HELD_OUT[0] for r in w["runs"] if r["id"] == "p3")
    assert run["ratios"] is None and run["meets"] is None and run["entry"] is None
    ev = doc["verdict"]["kills"]["held_out_throughput"]["feeds"][HELD_OUT[0]]
    assert ev["runs_with_ratios"] == 8 and ev["above_limit"] == 8 and "p3" not in doc["verdict"]["clause_2"]["points_meeting"][HELD_OUT[0]]


COMMITTED_WAVES = ROOT / "data" / "examples" / "history-match"
COMMITTED_DOCUMENT = ROOT / "data" / "derived" / "dem" / "history-match.json"
WAVE_FILES = ["wave-01.json", "wave-02.json", "wave-03.json", "wave-04.json", "wave-04-31.5-26.5.json", "wave-04-16-13.2.json"]


def test_the_release_generation_builds_the_document_from_the_committed_wave_files() -> None:
    """DM-050: the generation workflow has a step that builds the document from the committed wave files, after the particle
    document, so a staged release tree holds it; the folder holds the six wave files the document reads."""
    config = json.loads((ROOT / "scripts" / "local" / "workflow.json").read_text(encoding="utf-8"))
    steps = config["generation"]
    args = [s["args"] for s in steps if s["script"] == "data-pipeline/run.py"]
    want = ["history-match", "--document", "--runs", "data/examples/history-match", "--output", "{derived}"]
    assert want in args and args.index(want) > args.index(["dem", "--output", "{derived}"])
    assert sorted(p.name for p in COMMITTED_WAVES.glob("wave-*.json")) == sorted(WAVE_FILES)
    assert {f"data/examples/history-match/{n}" for n in WAVE_FILES} <= set(config["stage_inputs"])   # in the admitted source identity


def _document_from(folder: Path, out: Path) -> dict:
    assert hm.main(["--document", "--runs", str(folder), "--output", str(out)]) == 0
    doc = json.loads((out / "dem" / "history-match.json").read_text(encoding="utf-8"))
    doc.pop("engine_version")                                                   # the release stamp; readiness judges it, not this test
    return doc


@needs_package
def test_adversarial_the_committed_wave_files_rebuild_the_committed_document_and_a_missing_one_is_caught(tmp_path) -> None:
    """DM-050: the committed wave files rebuild the committed document (all but its release stamp); with one held-out wave file
    removed the document built differs (it is pending), so the comparison fails a tree whose inputs are not the document's."""
    committed = json.loads(COMMITTED_DOCUMENT.read_text(encoding="utf-8"))
    committed.pop("engine_version")
    assert _document_from(COMMITTED_WAVES, tmp_path / "a") == committed
    planted = tmp_path / "planted"
    shutil.copytree(COMMITTED_WAVES, planted)
    (planted / "wave-04-16-13.2.json").unlink()
    rebuilt = _document_from(planted, tmp_path / "b")
    assert rebuilt != committed and rebuilt["verdict"]["result"] == "pending"



# --- the size-law space: DM-051 to DM-053 ------------------------------------------------------------------------------------------------

def _at_least_0_11() -> bool:
    v = _installed()
    return v is not None and tuple(int(x) for x in v.split(".")[:2]) >= (0, 11)


needs_size_exponent = pytest.mark.skipif(not _at_least_0_11(), reason="crushdem 0.11.0 is not installed (requirements-precompute.txt)")
RELEASED_8 = {**RELEASED, "size_exponent": 1.82}


def _space8() -> hm.Space:
    return hm.parameter_space(released=RELEASED_8, kind="size-law")


@pytest.fixture
def package_011(monkeypatch):
    monkeypatch.setattr(hm, "installed_crushdem_version", lambda: "0.11.0")


def test_the_size_law_space_has_eight_parameters_and_the_seven_are_unchanged():
    s8, s7 = _space8(), _space()
    assert s8.names == hm.PARAMETER_NAMES + ("size_exponent",) == hm.SIZE_LAW_NAMES and s8.dimension == 8
    last = s8.parameters[-1]
    assert (last.name, last.low, last.high, last.log, last.released) == ("size_exponent", 1.30, 2.30, False, 1.82)
    assert hm.SIZE_EXPONENT_RANGE == (1.30, 2.30) and hm.SPACES == ("seven", "size-law")
    assert s8.parameters[:7] == s7.parameters and s7.dimension == 7 and hm.space_kind(s7) == "seven" and hm.space_kind(s8) == "size-law"
    with pytest.raises(ValueError, match="seven.*size-law"):
        hm.parameter_space(released=RELEASED, kind="eight")


@needs_size_exponent
def test_the_size_law_space_takes_its_released_exponent_from_the_package():
    space = hm.parameter_space(kind="size-law")
    assert space.released_values()["size_exponent"] == pytest.approx(1.82)
    assert hm.package_released(size_law=True)["size_exponent"] == pytest.approx(1.82) and "size_exponent" not in hm.package_released()


def test_wave_one_of_the_size_law_space_has_one_point_in_each_stratum_of_all_eight_columns(tmp_path, package_011):
    code = hm.main(["--wave", "1", "--runs", str(tmp_path), "--space", "size-law", "--design-only"], space=_space8(), measured=MEASURED)
    doc = json.loads((tmp_path / "wave-01.json").read_text(encoding="utf-8"))
    assert code == 0 and doc["status"] == "designed" and len(doc["design"]["points"]) == 9
    assert [p["name"] for p in doc["parameters"]] == list(hm.SIZE_LAW_NAMES)
    hm.validate_wave(doc, _space8())
    pts = [p["values"] for p in doc["design"]["points"]]
    assert all(set(v) == set(hm.SIZE_LAW_NAMES) for v in pts)
    assert all(1.30 <= v["size_exponent"] <= 2.30 for v in pts)
    assert (hm.strata_counts(_space8().to_unit_many(pts), 9) == 1).all()
    assert doc["design"]["seed"] == hm.DESIGN_SEED


def test_adversarial_a_size_law_design_out_of_range_or_with_two_points_in_a_stratum_is_refused(tmp_path, package_011):
    assert hm.main(["--wave", "1", "--runs", str(tmp_path), "--space", "size-law", "--design-only"], space=_space8(), measured=MEASURED) == 0
    doc = json.loads((tmp_path / "wave-01.json").read_text(encoding="utf-8"))
    hm.validate_wave(doc, _space8())                                             # the unplanted file passes

    def planted(change):
        d = copy.deepcopy(doc)
        change(d)
        return d

    for v in (2.31, 1.29):
        bad = planted(lambda d: d["design"]["points"][0]["values"].__setitem__("size_exponent", v))
        with pytest.raises(ValueError, match="size_exponent"):
            hm.validate_wave(bad, _space8())
    for name in ("size_exponent", "nip_angle_deg"):                             # move point 1 into point 0's stratum of one column
        bad = planted(lambda d: d["design"]["points"][1]["values"].__setitem__(name, d["design"]["points"][0]["values"][name]))
        with pytest.raises(ValueError, match=f"two points in one of the 9 strata of {name}"):
            hm.validate_wave(bad, _space8())
    seven_list = planted(lambda d: d.__setitem__("parameters", d["parameters"][:7]))
    with pytest.raises(ValueError, match="parameters of the file"):
        hm.validate_wave(seven_list, _space8())


def _key_payload_digest(values, package_id=PACKAGE_ID):
    import hashlib

    payload = {"case": points.STUDIED_CASE, "point": dataclasses.asdict(POINT), "settings": dataclasses.asdict(hm.RUN_SETTINGS),
               "parameters": {n: float(values[n]) for n in sorted(hm.PARAMETER_NAMES)}, "package": package_id[0], "files": package_id[1]}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def test_adversarial_a_seven_value_key_that_gains_a_field_is_caught_and_eight_values_differ():
    seven = _midpoint()
    key = lambda v: hm.hm_run_key(POINT, hm.RUN_SETTINGS, v, package_id=PACKAGE_ID)      # noqa: E731
    assert key(seven) == _key_payload_digest(seven)                                        # a stray key in the payload would fail this
    eight = {**seven, "size_exponent": 1.82}
    assert key(eight) != key(seven) and key({**seven, "size_exponent": 1.83}) != key(eight)
    assert key(eight) == key(dict(eight)) and len(key(eight)) == 64
    with pytest.raises(ValueError, match="throw_m"):
        key({k: v for k, v in eight.items() if k != "throw_m"})
    with pytest.raises(ValueError, match="throw_m"):
        key({k: v for k, v in seven.items() if k != "throw_m"})


@needs_size_exponent
def test_settings_for_carries_the_size_exponent_and_never_runs_the_released_ore_silently():
    from crushdem.cases import barrios2020 as case

    product = case.SETTINGS[points.STUDIED_CASE]
    values = hm.parameter_space(kind="size-law").released_values()
    st = hm.settings_for(values)
    assert st.size_exponent == pytest.approx(1.82)
    for f in dataclasses.fields(product):
        if f.name not in hm.SIZE_LAW_NAMES:
            assert getattr(st, f.name) == getattr(product, f.name), f.name
    assert hm.settings_for({**values, "size_exponent": 2.1}).size_exponent == 2.1
    seven = {k: v for k, v in values.items() if k != "size_exponent"}
    assert hm.settings_for(seven).size_exponent is None
    with pytest.raises(ValueError, match="size_exponent"):
        hm.settings_for({k: v for k, v in values.items() if k != "throw_m"})


def test_adversarial_a_crushdem_below_0_11_0_is_refused_for_the_size_law_space_and_nothing_is_written(tmp_path, monkeypatch):
    monkeypatch.setattr(hm, "installed_crushdem_version", lambda: "0.10.0")
    with pytest.raises(SystemExit) as exc:
        hm.main(["--wave", "1", "--runs", str(tmp_path / "runs"), "--space", "size-law", "--design-only"])
    assert "crushdem[jit]==0.11.0" in str(exc.value) and "0.10.0" in str(exc.value) and "0.11.0 or later" in str(exc.value)
    assert not (tmp_path / "runs").exists()
    monkeypatch.setattr(hm, "installed_crushdem_version", lambda: None)
    with pytest.raises(SystemExit):
        hm.main(["--wave", "1", "--runs", str(tmp_path / "runs"), "--space", "size-law", "--design-only"])
    assert not (tmp_path / "runs").exists()
    monkeypatch.setattr(hm, "installed_crushdem_version", lambda: "0.10.0")
    hm.require_crushdem()                                                       # the seven-parameter space still runs on 0.10.0
    with pytest.raises(hm.PackageTooOld):
        hm.require_crushdem(hm.SIZE_LAW_MIN)


def _snapshot(folder: Path) -> dict:
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def test_adversarial_a_wave_file_of_the_other_space_is_refused_in_both_directions_and_nothing_is_written(tmp_path, package_011):
    seven_dir, eight_dir = tmp_path / "seven", tmp_path / "eight"
    assert hm.main(["--wave", "1", "--runs", str(seven_dir), "--design-only"], space=_space(), measured=MEASURED) == 0
    assert hm.main(["--wave", "1", "--runs", str(eight_dir), "--space", "size-law", "--design-only"], space=_space8(), measured=MEASURED) == 0
    for folder, args, space in ((seven_dir, ["--space", "size-law"], _space8()), (eight_dir, [], _space())):
        before = _snapshot(folder)
        for wave in ("1", "2"):                                  # wave 1 finds the file; wave 2 reads it as history
            with pytest.raises(SystemExit) as exc:
                hm.main(["--wave", wave, "--runs", str(folder), "--design-only", *args], space=space, measured=MEASURED)
            assert exc.value.code not in (0, 3, None) and "size_exponent" in str(exc.value) and "throw_m" in str(exc.value)
            assert str(exc.value).startswith("history-match:")
        assert _snapshot(folder) == before
    with pytest.raises(hm.SpaceMismatch):
        hm.design_wave(seven_dir, 1, FEED, _space8(), MEASURED)
    with pytest.raises(hm.SpaceMismatch):
        hm._calibration_history(eight_dir, 1, _space())
    assert issubclass(hm.SpaceMismatch, ValueError)


def test_adversarial_any_wave_file_of_the_other_space_in_the_folder_is_refused_before_wave_one(tmp_path, package_011):
    """DM-053 reads the whole folder: a held-out or later wave file of the other space refuses even the design of wave 1, which reads
    no earlier file, and the folder is left as it was."""
    seven_dir, eight_dir = tmp_path / "seven", tmp_path / "eight"
    assert hm.main(["--wave", "1", "--runs", str(seven_dir), "--design-only"], space=_space(), measured=MEASURED) == 0
    assert hm.main(["--wave", "1", "--runs", str(eight_dir), "--space", "size-law", "--design-only"], space=_space8(), measured=MEASURED) == 0
    text = {d: (d / "wave-01.json").read_text(encoding="utf-8") for d in (seven_dir, eight_dir)}
    for src, dst, args, space in ((seven_dir, eight_dir, ["--space", "size-law"], _space8()), (eight_dir, seven_dir, [], _space())):
        (dst / "wave-01.json").unlink()
        (dst / "wave-04-16-13.2.json").write_text(text[src], encoding="utf-8")
        before = _snapshot(dst)
        with pytest.raises(SystemExit) as exc:
            hm.main(["--wave", "1", "--runs", str(dst), "--design-only", *args], space=space, measured=MEASURED)
        assert exc.value.code not in (0, 3, None) and "wave-04-16-13.2.json" in str(exc.value) and "size_exponent" in str(exc.value)
        assert _snapshot(dst) == before
    with pytest.raises(hm.SpaceMismatch):
        hm.check_folder(seven_dir, _space())


def test_the_size_law_document_is_built_to_its_own_path_and_the_seven_parameter_document_is_not_touched(tmp_path, package_011, capsys):
    """DM-054: ``--document --space size-law`` is no longer refused: it builds ``dem/history-match-size-law.json`` and never the seven one."""
    runs = tmp_path / "runs"
    runner = FakeRunner(_space8())
    _run(runs, 1, runner)
    out = tmp_path / "out"
    assert hm.main(["--document", "--runs", str(runs), "--space", "size-law", "--output", str(out)], space=_space8()) == 0
    assert sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()) == ["dem/history-match-size-law.json"]
    doc = json.loads((out / "dem" / "history-match-size-law.json").read_text(encoding="utf-8"))
    assert [p["name"] for p in doc["parameters"]] == list(hm.SIZE_LAW_NAMES) and doc["verdict"]["result"] == "pending"
    assert "history-match-size-law.json" in capsys.readouterr().out


def test_two_size_law_waves_run_end_to_end_with_a_fake_run_function_and_write_valid_wave_files(tmp_path):
    runner = FakeRunner(_space8())
    first, second = _run(tmp_path, 1, runner), _run(tmp_path, 2, runner)
    for n, doc in ((1, first), (2, second)):
        on_disk = json.loads((tmp_path / f"wave-{n:02d}.json").read_text(encoding="utf-8"))
        hm.validate_wave(on_disk, runner.space)
        assert [p["name"] for p in on_disk["parameters"]] == list(hm.SIZE_LAW_NAMES) and on_disk["status"] == "analysed"
        assert all(len(r["values"]) == 8 and "size_exponent" in r["values"] for r in on_disk["runs"])
        assert all(1.30 <= p["values"]["size_exponent"] <= 2.30 for p in on_disk["design"]["points"])
    assert second["emulator"]["n_train"] == 18 and second["design"]["method"] == "non_implausible_rejection"


# --- the size-law study's document: DM-054 to DM-056 ------------------------------------------------------------------------------------

EDGE_UPPER, EDGE_THRESHOLD = 2.30, 2.25
SIZE_LAW_DOCUMENT = "dem/history-match-size-law.json"


@pytest.fixture(scope="module")
def corpus8(tmp_path_factory):
    """A complete planted size-law study (waves 1 to 4 and both held-out waves) made with the fake run function over the eight parameters."""
    folder = tmp_path_factory.mktemp("hm-corpus8")
    mp = pytest.MonkeyPatch()
    mp.setattr(hm, "N_CANDIDATES", 4000)
    try:
        runner = FakeRunner(_space8())
        for wave in (1, 2, 3, 4):
            hm.run_wave(folder, wave, FEED, runner, space=runner.space, measured=MEASURED, log=lambda s: None)
        for feed in HELD_OUT:
            hm.run_wave(folder, 4, feed, runner, space=runner.space, measured=_measured_for(feed), log=lambda s: None)
    finally:
        mp.undo()
    return folder


@pytest.fixture
def waves8(corpus8, tmp_path, monkeypatch):
    monkeypatch.setattr(hm, "N_CANDIDATES", 4000)
    folder = tmp_path / "hm8"
    shutil.copytree(corpus8, folder, ignore=shutil.ignore_patterns("single_particle-*"))
    return folder


def _plant_size_law(folder, meeting: dict) -> None:
    """Plant the held-out waves of a size-law folder: the points named in ``meeting`` (index to ``size_exponent``) meet the condition at
    both feeds; the others sit far outside it at both. Each file stays valid and the nine points stay the same at the two feeds."""
    far, ok = (3.0, 3.0, "complete"), (1.0, 1.0, "complete")
    for feed in HELD_OUT:
        _plant(folder, feed, {i: far for i in range(9)} | {i: ok for i in meeting})

        def set_exponent(doc):
            for i, x in meeting.items():
                doc["runs"][i]["values"]["size_exponent"] = x
                doc["design"]["points"][i]["values"]["size_exponent"] = x
        _edit(folder, feed, set_exponent)


def _verdict8(folder) -> dict:
    return hm_document.build(folder, _space8(), VERSION)["verdict"]          # build validates every wave file it reads


def test_the_size_law_document_states_the_eight_parameters_kill_4_and_the_edge_reading(waves8):
    _plant_size_law(waves8, {1: 2.28})
    doc = hm_document.build(waves8, _space8(), VERSION)
    assert [p["name"] for p in doc["parameters"]] == list(hm.SIZE_LAW_NAMES) and len(doc["parameters"]) == 8
    assert all(len(r["values"]) == 8 for w in doc["calibration_waves"] for r in w["runs"])
    v = doc["verdict"]
    assert v["clause_1"]["met"] is True and v["clause_2"]["points_meeting_at_every_feed"] == ["p1"]
    assert v["kills"]["size_law_not_carrying"] == {"fired": False, "points_meeting_at_every_feed": ["p1"]}
    assert v["edge"] == {"parameter": "size_exponent", "upper": EDGE_UPPER, "margin": 0.05, "threshold": EDGE_THRESHOLD,
                         "points": [{"id": "p1", "size_exponent": 2.28}], "at_edge": True}
    assert hm_document.EDGE_MARGIN == 0.05 and hm_document.DOCUMENT_REL_SIZE_LAW == SIZE_LAW_DOCUMENT


def test_adversarial_every_meeting_point_at_2_25_or_above_gives_at_edge_and_exactly_2_25_counts(waves8):
    _plant_size_law(waves8, {0: 2.25, 3: 2.30, 6: 2.27})
    v = _verdict8(waves8)
    assert v["clause_2"]["points_meeting_at_every_feed"] == ["p0", "p3", "p6"]                   # the order of the clause's list
    assert [p["size_exponent"] for p in v["edge"]["points"]] == [2.25, 2.30, 2.27] and v["edge"]["at_edge"] is True
    assert v["edge"]["threshold"] == EDGE_THRESHOLD and v["result"] == "at_edge"
    assert all(v["kills"][k]["fired"] is False for k in v["kills"])


def test_adversarial_one_meeting_point_below_the_edge_is_an_acceptance_and_never_at_the_edge(waves8):
    _plant_size_law(waves8, {2: 2.24})                                                       # the only point meets at 2.24: below 2.25
    v = _verdict8(waves8)
    assert v["edge"]["at_edge"] is False and v["result"] == "accepted"
    _plant_size_law(waves8, {2: 2.30, 5: 2.249999})                                          # one of two is below: still no edge
    v = _verdict8(waves8)
    assert v["edge"]["at_edge"] is False and v["result"] == "accepted" and len(v["edge"]["points"]) == 2
    _plant_size_law(waves8, {2: 1.5})
    assert _verdict8(waves8)["result"] == "accepted"


def test_adversarial_no_point_meeting_at_both_feeds_fires_kill_4_and_the_result_is_killed(waves8):
    _plant_size_law(waves8, {})
    v = _verdict8(waves8)
    assert v["clause_2"]["met"] is False and v["kills"]["size_law_not_carrying"] == {"fired": True, "points_meeting_at_every_feed": []}
    assert v["edge"]["points"] == [] and v["edge"]["at_edge"] is None and v["result"] == "killed"
    far, ok = (3.0, 3.0, "complete"), (1.0, 1.0, "complete")                                 # a point per feed, never the same one: still kill 4
    _plant(waves8, HELD_OUT[0], {i: far for i in range(9)} | {0: ok})
    _plant(waves8, HELD_OUT[1], {i: far for i in range(9)} | {1: ok})
    v = _verdict8(waves8)
    assert v["clause_2"]["points_meeting"] == {HELD_OUT[0]: ["p0"], HELD_OUT[1]: ["p1"]} and v["kills"]["size_law_not_carrying"]["fired"] is True


def test_adversarial_a_missing_held_out_file_is_pending_with_kill_4_clause_2_and_the_edge_null(waves8):
    _plant_size_law(waves8, {1: 2.28})
    hm.wave_path(waves8, 4, HELD_OUT[1]).unlink()
    v = _verdict8(waves8)
    assert v["result"] == "pending" and v["pending_reason"] and v["clause_2"]["met"] is None
    assert v["kills"]["size_law_not_carrying"] == {"fired": None, "points_meeting_at_every_feed": None}
    assert v["edge"] == {"parameter": "size_exponent", "upper": EDGE_UPPER, "margin": 0.05, "threshold": EDGE_THRESHOLD, "points": None, "at_edge": None}


def test_the_result_of_a_size_law_document_follows_the_four_kills_and_the_edge():
    decide = hm_document.decide
    quiet = [False, False, False, False]
    assert decide(True, True, quiet, None, edge=True) == "at_edge" and decide(True, True, quiet, None, edge=False) == "accepted"
    assert decide(True, True, quiet, None, edge=None) == "accepted" and decide(True, True, [False, False, False, True], None, edge=True) == "killed"
    assert decide(False, True, quiet, None, edge=True) == "neither" and decide(True, False, quiet, None, edge=None) == "neither"
    assert decide(True, True, quiet, "a file is absent", edge=True) == "pending"
    assert decide(True, True, [False, False, False], None) == "accepted"                      # the seven-parameter call is as it was


def test_adversarial_kill_4_is_never_fired_while_pending_and_never_missed_while_clause_2_is_false(waves8):
    for meeting in ({}, {0: 2.0}):
        _plant_size_law(waves8, meeting)
        v = _verdict8(waves8)
        assert v["kills"]["size_law_not_carrying"]["fired"] is (v["clause_2"]["met"] is False)
    hm.wave_path(waves8, 4, HELD_OUT[0]).unlink()
    assert _verdict8(waves8)["kills"]["size_law_not_carrying"]["fired"] is None


def test_the_size_law_document_is_built_by_the_command_to_its_own_path_with_no_local_path(waves8, tmp_path, package_011):
    _plant_size_law(waves8, {1: 2.28})
    out = tmp_path / "out"
    before = _snapshot(waves8)
    assert hm.main(["--document", "--space", "size-law", "--runs", str(waves8), "--output", str(out)], space=_space8()) == 0
    assert _snapshot(waves8) == before                                                       # the folder is only read
    assert not (out / "dem" / "history-match.json").exists()
    text = (out / SIZE_LAW_DOCUMENT).read_text(encoding="utf-8")
    doc = json.loads(text)
    assert doc["verdict"]["result"] == "at_edge" and str(waves8) not in text
    assert hm_document.write(hm_document.build(waves8, _space8(), VERSION), tmp_path / "again").read_text(encoding="utf-8") == text


def test_adversarial_a_folder_of_the_other_space_is_refused_for_the_document_and_nothing_is_written(waves, waves8, tmp_path, package_011):
    for folder, args, space in ((waves, ["--space", "size-law"], _space8()), (waves8, [], _space())):
        out = tmp_path / ("out-" + folder.name)
        with pytest.raises(SystemExit) as exc:
            hm.main(["--document", "--runs", str(folder), "--output", str(out), *args], space=space)
        assert exc.value.code not in (0, 3, None) and "size_exponent" in str(exc.value) and str(exc.value).startswith("history-match:")
        assert not out.exists()


def test_the_document_command_of_the_size_law_study_with_no_wave_file_exits_3_and_writes_nothing(tmp_path, package_011):
    runs = tmp_path / "empty"
    runs.mkdir()
    assert hm.main(["--document", "--space", "size-law", "--runs", str(runs), "--output", str(tmp_path / "out")], space=_space8()) == 3
    assert not (tmp_path / "out").exists()


@needs_package
def test_adversarial_the_committed_seven_parameter_document_rebuilds_byte_for_byte_and_has_neither_new_field(tmp_path):
    """DM-055: the seven-parameter document is byte-identical to that of 1.0.0, and has no ``edge`` and no ``size_law_not_carrying``."""
    committed = COMMITTED_DOCUMENT.read_bytes()
    doc = json.loads(committed)
    assert "edge" not in doc["verdict"] and "size_law_not_carrying" not in doc["verdict"]["kills"] and len(doc["parameters"]) == 7
    rebuilt = hm_document.build(COMMITTED_WAVES, hm.parameter_space(), doc["engine_version"])
    assert hm_document.write(rebuilt, tmp_path).read_bytes() == committed


# --- the design of a calibration wave after an empty region: DM-057 -------------------------------------------------------------------------

def _planted(tmp_path, scale: float, choke: bool, name: str) -> Path:
    """A folder with the analysed wave 1 of a fake study whose region is empty under the primary rule: ``choke`` adds a choked corner."""
    folder = tmp_path / name
    space = _space()
    runner = ChokeRunner(space, scale=scale) if choke else FakeRunner(space, scale=scale)
    doc = _run(folder, 1, runner)
    assert doc["region"]["non_implausible"] == 0
    return folder


def _fallback_of(folder: Path, wave: int = 2) -> dict:
    return hm.design_wave(folder, wave, FEED, _space(), MEASURED, log=lambda s: None)


def _pool_check(folder: Path, doc: dict) -> tuple[np.ndarray, dict]:
    """The pool recomputed from the wave files, never from the design, and the unit points of the design."""
    space = _space()
    history = [json.loads((folder / "wave-01.json").read_text(encoding="utf-8"))]
    primary = hm.analyse(history, space, 1)
    pool, fb = hm.fallback_pool(history, space, 1, primary)
    assert fb == doc["design"]["fallback"]
    return pool, fb


def test_adversarial_every_point_after_a_choke_is_a_row_the_rule_of_2026_12_12_admits_and_the_screen_keeps(tmp_path):
    folder = _planted(tmp_path, 2.0, True, "screened")
    doc = _fallback_of(folder)
    d = doc["design"]
    fb = d["fallback"]
    assert d["method"] == "empty_region_fallback" and fb["source"] == "2026-12-12-screened" and fb["pool_max_implausibility"] is None
    assert d["source_wave"] == 1 and d["seed"] == hm.CANDIDATE_SEED + 1 and d["tries"] is None and d["candidates"] == hm.N_CANDIDATES
    assert d["non_implausible"] == 0 and d["non_implausible_share"] == 0.0 and len(d["points"]) == 9
    assert 0 < fb["screen_kept"] <= fb["rule_2026_12_12_non_implausible"] and fb["pool"] == fb["screen_kept"]
    hm.validate_wave(doc, _space())
    # every point is a row of the pool: not implausible under the rule of 2026-12-12 and kept by the screen
    history = [json.loads((folder / "wave-01.json").read_text(encoding="utf-8"))]
    other = hm.analyse(history, _space(), 1, "2026-12-12")
    primary = hm.analyse(history, _space(), 1)
    u = np.array([p["unit"] for p in d["points"]])
    assert (other.implausibility(u) <= hm.THRESHOLD).all() and (primary.screen.predict(u)[0] >= 0.0).all()
    pool, _ = _pool_check(folder, doc)
    assert all((pool == row).all(axis=1).any() for row in u)
    assert np.array_equal(u, hm.maximin_subset(pool, hm.WAVE_SIZE))                 # the same maximin rule as every later wave
    assert hm.min_distance(u) > 0.0


def test_adversarial_every_point_with_the_screened_set_empty_is_among_the_thousand_least_implausible(tmp_path):
    for scale, choke, name in ((4.0, True, "rule_empty"), (10.0, False, "no_screen")):
        folder = _planted(tmp_path, scale, choke, name)
        doc = _fallback_of(folder)
        fb = doc["design"]["fallback"]
        assert doc["design"]["method"] == "empty_region_fallback" and fb["source"] == "least_implausibility" and fb["pool"] == hm.FALLBACK_LEAST
        assert math.isfinite(fb["pool_max_implausibility"]) and fb["pool_max_implausibility"] > hm.THRESHOLD
        assert fb["screen_kept"] == (None if not choke else 0)
        hm.validate_wave(doc, _space())
        history = [json.loads((folder / "wave-01.json").read_text(encoding="utf-8"))]
        primary = hm.analyse(history, _space(), 1)
        u = np.array([p["unit"] for p in doc["design"]["points"]])
        imp = primary.implausibility(np.random.default_rng(hm.CANDIDATE_SEED + 1).random((hm.N_CANDIDATES, 7)))
        cut = np.sort(imp)[hm.FALLBACK_LEAST - 1]
        assert (primary.implausibility(u) <= cut + 1e-12).all()                  # each point is among the 1,000 least implausible
        assert fb["pool_max_implausibility"] == pytest.approx(cut)
        pool, _ = _pool_check(folder, doc)
        assert pool.shape == (hm.FALLBACK_LEAST, 7) and all((pool == row).all(axis=1).any() for row in u)
    assert _fallback_of(tmp_path / "rule_empty")["design"]["fallback"]["rule_2026_12_12_non_implausible"] == 0


class _RulesEverythingOut:
    """A choke screen that predicts the choked label everywhere."""

    def predict(self, u):
        return np.full(len(u), -1.0), np.zeros(len(u))


def test_adversarial_a_screen_that_keeps_nothing_or_no_screen_at_all_gives_the_counts_the_pool_follows(tmp_path):
    folder = _planted(tmp_path, 2.0, True, "stubbed")
    history = [json.loads((folder / "wave-01.json").read_text(encoding="utf-8"))]
    space = _space()
    other = hm.analyse(history, space, 1, "2026-12-12")
    n = other.survivors.shape[0]
    assert n > 0
    primary = hm.analyse(history, space, 1)
    primary.screen = _RulesEverythingOut()                                      # the 2026-12-12 set is not empty and the screen keeps none of it
    pool, fb = hm.fallback_pool(history, space, 1, primary)
    assert fb["source"] == "least_implausibility" and fb["rule_2026_12_12_non_implausible"] == n and fb["screen_kept"] == 0 and pool.shape[0] == 1000
    primary.screen = None                                                       # no screen (one label only): the 2026-12-12 survivors as they are
    pool, fb = hm.fallback_pool(history, space, 1, primary)
    assert fb == {"source": "2026-12-12-screened", "pool": n, "rule_2026_12_12_non_implausible": n, "screen_kept": None,
                  "pool_max_implausibility": None} and np.array_equal(pool, other.survivors)
    with pytest.raises(ValueError, match="no non-implausible"):                 # a region that is not empty has no fallback
        hm.fallback_pool(history, space, 1, hm.analyse(history, space, 1, "2026-12-12"))


def test_a_pool_of_fewer_than_nine_gives_the_pool(tmp_path):
    space = _space()
    pool = np.random.default_rng(1).random((5, space.dimension))
    assert np.array_equal(np.sort(hm.maximin_subset(pool, hm.WAVE_SIZE), axis=0), np.sort(pool, axis=0))


def test_the_design_after_an_empty_region_is_reproduced_byte_for_byte_and_run_wave_runs_it(tmp_path):
    a, b = _planted(tmp_path, 10.0, False, "a"), _planted(tmp_path, 10.0, False, "b")
    assert _fallback_of(a)["design"] == _fallback_of(b)["design"]
    assert (a / "wave-02.json").read_bytes() == (b / "wave-02.json").read_bytes()
    runner = FakeRunner(_space(), scale=10.0)
    doc = _run(a, 2, runner)                                                    # the designed file is kept and its runs are made
    assert doc["status"] == "analysed" and doc["design"]["method"] == "empty_region_fallback" and doc["emulator"]["n_train"] == 18
    hm.validate_wave(json.loads((a / "wave-02.json").read_text(encoding="utf-8")), _space())


def test_a_wave_with_an_empty_region_says_which_pool_the_next_wave_is_drawn_from(tmp_path):
    for scale, choke, source in ((2.0, True, "2026-12-12-screened"), (10.0, False, "least_implausibility")):
        space = _space()
        doc = _run(tmp_path / source, 1, ChokeRunner(space, scale=scale) if choke else FakeRunner(space, scale=scale))
        nxt = doc["next_wave"]
        assert set(nxt) == {"possible", "reason"} and nxt["possible"] is True
        assert "empty under the primary rule" in nxt["reason"] and "wave 2" in nxt["reason"] and source in nxt["reason"]
        assert f"({_fallback_of(tmp_path / source)['design']['fallback']['pool']} candidates)" in nxt["reason"]
    assert not (tmp_path / "least_implausibility" / "wave-03.json").exists()    # run_wave designs nothing beyond its own wave


def test_adversarial_a_non_empty_region_designs_as_it_did_with_no_fallback_block(tmp_path):
    runner = FakeRunner(_space())
    first = _run(tmp_path, 1, runner)
    assert first["next_wave"] == {"possible": True, "reason": None}
    second = hm.design_wave(tmp_path, 2, FEED, runner.space, MEASURED, log=lambda s: None)
    assert second["design"]["method"] == "non_implausible_rejection" and "fallback" not in second["design"]
    region = hm.analyse([first], runner.space, 1)
    assert np.allclose(runner.space.to_unit_many([p["values"] for p in second["design"]["points"]]), hm.maximin_subset(region.survivors, 9))
    assert set(second["design"]) == {"method", "seed", "tries", "candidates", "non_implausible", "non_implausible_share", "source_wave", "points"}


def test_adversarial_the_fallback_never_reaches_a_held_out_wave_or_wave_five_or_a_source_with_no_emulator(tmp_path):
    folder = _planted(tmp_path, 10.0, False, "chain")
    runner = FakeRunner(_space(), scale=10.0)
    for k in (2, 3, 4):                                                         # waves 2 to 4 always run
        doc = _run(folder, k, runner)
        assert doc["design"]["method"] == "empty_region_fallback" and doc["region"]["non_implausible"] == 0
        assert doc["next_wave"]["possible"] is (k < 4) and doc["design"]["source_wave"] == k - 1
    assert "drawn from" not in doc["next_wave"]["reason"] and doc["next_wave"]["reason"].startswith("the non-implausible region is empty")
    with pytest.raises(hm.NoNextWave, match="empty"):
        hm.design_wave(folder, 5, FEED, runner.space, MEASURED)                 # wave 5 after an empty wave 4
    for feed in ("16/13.2", "31.5/26.5"):
        with pytest.raises(hm.NoNextWave, match="empty"):
            hm.design_wave(folder, 4, feed, runner.space, MEASURED)             # a held-out feed at a wave number of the fallback
        assert not (folder / f"wave-04-{feed.replace('/', '-')}.json").exists()
    assert not (folder / "wave-05.json").exists()
    # a source with fewer than three admitted runs fits no emulator and has no fallback
    few = tmp_path / "few"
    doc = _run(few, 1, FakeRunner(_space(), fail=tuple(range(8))))
    assert doc["emulator"] is None and doc["next_wave"]["possible"] is False
    with pytest.raises(hm.NoNextWave, match="fewer than"):
        hm.design_wave(few, 2, FEED, runner.space, MEASURED)


def test_adversarial_a_fallback_design_without_a_valid_block_or_another_method_with_one_is_refused(tmp_path):
    space = _space()
    doc = _fallback_of(_planted(tmp_path, 10.0, False, "v"))
    hm.validate_wave(doc, space)
    for label, edit in (("no block", lambda d: d.pop("fallback")), ("unknown source", lambda d: d["fallback"].update(source="elsewhere")),
                        ("pool zero", lambda d: d["fallback"].update(pool=0)), ("pool float", lambda d: d["fallback"].update(pool=1000.0)),
                        ("pool bool", lambda d: d["fallback"].update(pool=True)), ("count negative", lambda d: d["fallback"].update(screen_kept=-1)),
                        ("count missing", lambda d: d["fallback"].pop("screen_kept")),
                        ("max none", lambda d: d["fallback"].update(pool_max_implausibility=None)),
                        ("max nan", lambda d: d["fallback"].update(pool_max_implausibility=float("nan"))),
                        ("max inf", lambda d: d["fallback"].update(pool_max_implausibility=float("inf"))),
                        ("block not a mapping", lambda d: d.update(fallback=[1]))):
        bad = copy.deepcopy(doc)
        edit(bad["design"])
        with pytest.raises(ValueError, match="fallback"):
            hm.validate_wave(bad, space)
        assert label
    screened = copy.deepcopy(doc)                                                # a screened source states no maximum
    screened["design"]["fallback"].update(source="2026-12-12-screened")
    with pytest.raises(ValueError, match="pool_max_implausibility"):
        hm.validate_wave(screened, space)
    screened["design"]["fallback"]["pool_max_implausibility"] = None
    hm.validate_wave(screened, space)
    for method in ("non_implausible_rejection", "maximin_latin_hypercube"):
        other = copy.deepcopy(doc)
        other["design"]["method"] = method
        with pytest.raises(ValueError, match="fallback"):
            hm.validate_wave(other, space)
    plain = _run(tmp_path / "plain", 1, FakeRunner(space))
    plain["design"]["fallback"] = copy.deepcopy(doc["design"]["fallback"])
    with pytest.raises(ValueError, match="fallback"):
        hm.validate_wave(plain, space)


def test_adversarial_the_command_designs_after_an_empty_region_with_exit_0_and_after_an_empty_wave_four_with_exit_3(tmp_path, package_010):
    folder = _planted(tmp_path, 10.0, False, "cmd")
    code = hm.main(["--wave", "2", "--runs", str(folder), "--feed", FEED, "--design-only"], space=_space(), measured=MEASURED)
    assert code == 0 and json.loads((folder / "wave-02.json").read_text(encoding="utf-8"))["design"]["method"] == "empty_region_fallback"
    runner = FakeRunner(_space(), scale=10.0)
    for k in (2, 3, 4):
        _run(folder, k, runner)
    before = sorted(p.name for p in folder.iterdir())
    code = hm.main(["--wave", "5", "--runs", str(folder), "--feed", FEED, "--design-only"], space=_space(), measured=MEASURED)
    assert code == 3 and sorted(p.name for p in folder.iterdir()) == before


def test_the_fallback_applies_to_the_size_law_space_and_its_files_validate(tmp_path):
    space = _space8()
    doc = _run(tmp_path, 1, FakeRunner(space, scale=10.0))
    assert doc["next_wave"]["possible"] is True and "wave 2" in doc["next_wave"]["reason"]
    second = hm.design_wave(tmp_path, 2, FEED, space, MEASURED, log=lambda s: None)
    hm.validate_wave(second, space)
    assert second["design"]["method"] == "empty_region_fallback" and all(1.30 <= p["values"]["size_exponent"] <= 2.30 for p in second["design"]["points"])


# --- the committed size-law study in the release generation (DM-050 for the size-law space, 0.20.000) ----------------------------------

COMMITTED_SIZE_LAW_WAVES = ROOT / "data" / "examples" / "history-match-size-law"
COMMITTED_SIZE_LAW_DOCUMENT = ROOT / "data" / "derived" / "dem" / "history-match-size-law.json"
SEVEN_STEP = ["history-match", "--document", "--runs", "data/examples/history-match", "--output", "{derived}"]
SIZE_LAW_STEP = ["history-match", "--document", "--space", "size-law", "--runs", "data/examples/history-match-size-law", "--output", "{derived}"]


def test_the_release_generation_builds_the_size_law_document_from_its_committed_wave_files() -> None:
    """The generation workflow builds the size-law document from its own committed wave files, after the seven-parameter one; the
    folder holds the study's six wave files (four calibration waves, two held-out waves at wave 4), and they are stage inputs."""
    config = json.loads((ROOT / "scripts" / "local" / "workflow.json").read_text(encoding="utf-8"))
    args = [s["args"] for s in config["generation"] if s["script"] == "data-pipeline/run.py"]
    assert SIZE_LAW_STEP in args and args.index(SIZE_LAW_STEP) > args.index(SEVEN_STEP)
    assert sorted(p.name for p in COMMITTED_SIZE_LAW_WAVES.glob("wave-*.json")) == sorted(WAVE_FILES)
    assert {f"data/examples/history-match-size-law/{n}" for n in WAVE_FILES} <= set(config["stage_inputs"])


def _size_law_document_from(folder: Path, out: Path) -> dict:
    assert hm.main(["--space", "size-law", "--document", "--runs", str(folder), "--output", str(out)]) == 0
    doc = json.loads((out / "dem" / "history-match-size-law.json").read_text(encoding="utf-8"))
    doc.pop("engine_version")                                                   # the release stamp; readiness judges it, not this test
    return doc


@needs_size_exponent
def test_adversarial_the_committed_size_law_wave_files_rebuild_the_committed_document_and_a_missing_one_is_caught(tmp_path) -> None:
    """The committed size-law wave files rebuild the committed size-law document (all but its release stamp); with one held-out wave
    file removed the document built differs (it is pending)."""
    committed = json.loads(COMMITTED_SIZE_LAW_DOCUMENT.read_text(encoding="utf-8"))
    committed.pop("engine_version")
    assert _size_law_document_from(COMMITTED_SIZE_LAW_WAVES, tmp_path / "a") == committed
    planted = tmp_path / "planted"
    shutil.copytree(COMMITTED_SIZE_LAW_WAVES, planted)
    (planted / "wave-04-16-13.2.json").unlink()
    rebuilt = _size_law_document_from(planted, tmp_path / "b")
    assert rebuilt != committed and rebuilt["verdict"]["result"] == "pending"
