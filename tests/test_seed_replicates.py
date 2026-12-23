"""Replicates over seeds of an analysed wave (requirements DM-060 and DM-061). No test runs a study: a fake run function answers, and the
one test that runs the package runs a 1 kg batch for one stroke."""
from __future__ import annotations

import copy
import dataclasses
import json

import pytest
from test_history_match import FEED, MEASURED, PACKAGE_ID, RELEASED, FakeRunner, needs_package

from pipeline.dem import history_match as hm
from pipeline.dem import points, seed_replicates as sr


class FakeSeeds:
    """The run function of the replicates in the tests: the wave's response times a factor of the seed; ``stop`` and ``overflow`` name
    (position in the wave, seed) pairs."""

    def __init__(self, wave: FakeRunner, points_: list[dict], stop=(), overflow=()):
        self.wave, self.at = wave, {json.dumps(v, sort_keys=True): i for i, v in enumerate(points_)}
        self.stop, self.overflow, self.asked, self.calls = set(stop), set(overflow), [], 0

    def key(self, job: sr.Job) -> str:
        st = dataclasses.replace(hm.RUN_SETTINGS, seed=job.seed)
        return hm.hm_run_key(hm.point_for(job.feed), st, job.values, package_id=PACKAGE_ID, max_contacts=job.max_contacts)

    def run(self, jobs):
        self.calls += 1
        out = []
        for j in jobs:
            i = self.at[json.dumps(j.values, sort_keys=True)]
            self.asked.append((i, j.seed, j.max_contacts))
            q, p = self.wave.response(j.values, j.feed)
            rec = {"status": "complete", "error": None, "throughput_whole_run_kg_h": q * (1 + 0.1 * j.seed), "net_power_whole_run_kw": p,
                   "wall_s": 10.0, "origin": "ran", "mass_fed_kg": 6.0, "mass_passed_kg": 6.0, "pending_kg": 0.0}
            if (i, j.seed) in self.stop:
                rec.update(status="overlap_error", mass_passed_kg=3.0)
            if (i, j.seed) in self.overflow and j.max_contacts is None:
                rec.update(status="worker_error", error="ContactOverflowError: full", throughput_whole_run_kg_h=None, net_power_whole_run_kw=None)
            out.append(rec)
        return out


@pytest.fixture
def wave(tmp_path, monkeypatch):
    monkeypatch.setattr(hm, "installed_crushdem_version", lambda: "0.11.0")
    space = hm.parameter_space(released=RELEASED)
    runner = FakeRunner(space, fail=(7,))
    doc = hm.run_wave(tmp_path, 1, FEED, runner, space=space, measured=MEASURED, log=lambda s: None)
    return tmp_path, space, runner, doc


def _go(wave, seeds=(2, 3), **kw):
    folder, space, runner, doc = wave
    fake = FakeSeeds(runner, [r["values"] for r in doc["runs"]], **kw)
    return fake, sr.run_replicates(folder, 1, [FEED], seeds, fake, space=space, measured_for=lambda f: MEASURED, log=lambda s: None)[0]


def test_adversarial_every_point_of_the_wave_runs_once_at_every_seed_beside_the_waves_own_run(wave):
    folder, _, runner, doc = wave
    fake, out = _go(wave)
    assert sorted(fake.asked) == [(i, s, None) for i in range(9) for s in (2, 3)] and fake.calls == 1     # one pool for every job
    assert [(r["id"], r["seed"]) for r in out["runs"]] == [(f"w01-p{i}", s) for i in range(9) for s in (1, 2, 3)]
    assert out["seeds"] == [1, 2, 3] and out["source"] == "wave-01.json" and out["schema"] == sr.SCHEMA
    by = {(r["id"], r["seed"]): r for r in out["runs"]}
    q, p = runner.response(doc["runs"][4]["values"], FEED)
    r = by[("w01-p4", 3)]["ratios"]
    assert r["throughput"] == pytest.approx(1.3 * q / 800.0) and r["net_power"] == pytest.approx(p / 0.34)
    assert r["energy"] == pytest.approx((p / 0.34) / (1.3 * q / 800.0))
    own = by[("w01-p4", 1)]
    assert own["origin"] == "wave" and own["key"] == doc["runs"][4]["key"] and own["ratios"]["throughput"] == pytest.approx(q / 800.0)
    assert by[("w01-p7", 1)]["ratios"] is None and by[("w01-p7", 2)]["ratios"] is not None                # the wave's failed run, completed by a seed
    assert json.loads(sr.replicates_path(folder, 1, FEED).read_text(encoding="utf-8")) == out
    hm.check_folder(folder, wave[1])                                             # the file is not read as a wave of the folder


def test_adversarial_the_key_of_a_replicate_is_the_waves_key_at_seed_one_and_another_at_any_other(tmp_path):
    values = RELEASED
    runner = sr.SeedRunner(tmp_path)
    if hm.installed_crushdem_version() is None:
        pytest.skip("crushdem is not installed (requirements-precompute.txt)")
    assert runner.key(sr.Job(values, FEED, points.SEED)) == hm.PackageRunner(tmp_path).key(values, FEED)
    assert len({runner.key(sr.Job(values, FEED, s)) for s in (1, 2, 3)}) == 3


def test_a_contact_overflow_runs_again_once_with_max_contacts_64(wave):
    fake, out = _go(wave, overflow=[(2, 3)])
    r = next(x for x in out["runs"] if (x["id"], x["seed"]) == ("w01-p2", 3))
    assert fake.asked[-1] == (2, 3, hm.RERUN_MAX_CONTACTS) and fake.calls == 2 and r["status"] == "complete"
    assert r["rerun"]["first_key"] != r["key"] and "ContactOverflowError" in r["rerun"]["first_error"]


def test_the_longest_runs_of_the_wave_go_first(wave):
    folder, space, runner, doc = wave
    for i, r in enumerate(doc["runs"]):
        r["wall_s"] = float(i)
    hm.write_wave(hm.wave_path(folder, 1, FEED), doc)
    fake, _ = _go(wave)
    assert [a[0] for a in fake.asked] == [i for i in range(8, -1, -1) for _ in (2, 3)]


@pytest.mark.parametrize("seeds", [(), (1, 2), (2, 2), (0,), (-3,)])
def test_adversarial_seeds_that_repeat_the_wave_or_each_other_are_refused(wave, seeds):
    with pytest.raises(ValueError, match="seeds are different positive integers"):
        _go(wave, seeds=seeds)
    assert not sr.replicates_path(wave[0], 1, FEED).exists()


@pytest.mark.parametrize("plant, says", [
    (lambda d: d.update(status="designed"), "not analysed"),
    (lambda d: d.update(crushdem="0.10.0"), "differs from its run by the seed only"),
    (lambda d: d["measured"].update(throughput_kg_h=801.0), "another measurement"),
    (lambda d: d["parameters"].pop(), "states the parameters"),
])
def test_adversarial_a_wave_that_is_not_the_one_to_repeat_is_refused_before_anything_runs(wave, plant, says):
    folder, space, runner, doc = wave
    path = hm.wave_path(folder, 1, FEED)
    bad = copy.deepcopy(doc)
    plant(bad)
    path.write_text(json.dumps(bad), encoding="utf-8")
    fake = FakeSeeds(runner, [r["values"] for r in doc["runs"]])
    with pytest.raises(ValueError, match=says):
        sr.run_replicates(folder, 1, [FEED], (2,), fake, space=space, measured_for=lambda f: MEASURED, log=lambda s: None)
    assert fake.asked == [] and not sr.replicates_path(folder, 1, FEED).exists()


def test_adversarial_a_file_that_loses_a_run_or_changes_the_waves_own_run_is_refused(wave):
    doc = wave[3]
    _, out = _go(wave, stop=[(5, 2)])
    r = next(x for x in out["runs"] if (x["id"], x["seed"]) == ("w01-p5", 2))
    assert r["status"] == "overlap_error" and r["ratios"] is None and r["emulator_entry"] is None        # a stopped run gives no reading
    sr.validate_replicates(out, doc)
    plants = (lambda d: d["runs"].pop(), lambda d: d["runs"].append(d["runs"][0]), lambda d: d["runs"][1].update(key=d["runs"][2]["key"]),
              lambda d: d["runs"][0].update(net_power_whole_run_kw=0.1), lambda d: d["runs"][1]["values"].update(damage_gamma=9.0),
              lambda d: d["runs"][1].update(ratios=None), lambda d: d["runs"][1]["ratios"].update(energy=float("nan")))
    for plant in plants:
        bad = copy.deepcopy(out)
        plant(bad)
        with pytest.raises(ValueError):
            sr.validate_replicates(bad, doc)


def test_the_command_writes_a_file_per_feed_and_refuses_with_status_one(wave, capsys):
    folder, space, runner, doc = wave
    fake = FakeSeeds(runner, [r["values"] for r in doc["runs"]])
    args = ["--wave", "1", "--runs", str(folder), "--seeds", "2"]
    kw = {"space": space, "measured_for": lambda f: MEASURED, "runner": fake}
    assert sr.main(args, **kw) == 1 and "there is no wave file wave-01-31.5-26.5.json" in capsys.readouterr().err and fake.asked == []
    assert sr.main([*args, "--feed", FEED], **kw) == 0 and sr.replicates_path(folder, 1, FEED).is_file()


@needs_package
def test_a_short_real_replicate_is_stored_under_its_seed_and_found_again(tmp_path):
    values = hm.parameter_space().released_values()
    short = dataclasses.replace(hm.RUN_SETTINGS, mass_kg=1.0, max_strokes=1, overlaps=(0.3,))
    runner = sr.SeedRunner(tmp_path, jobs=1, run_settings=short, log=lambda s: None)
    job = sr.Job(values, FEED, 2)
    first = runner.run([job])[0]
    stored = [f for f in tmp_path.glob("single_particle-63-52-*.json") if not f.name.endswith(".wall.json")]
    assert first["origin"] == "ran" and len(stored) == 1 and runner.key(job)[:16] in stored[0].name
    assert json.loads(stored[0].read_text(encoding="utf-8"))["record"]["seed"] == 2                       # the package ran with the seed asked for
    again = runner.run([job])[0]
    assert again["origin"] == "loaded" and again["throughput_whole_run_kg_h"] == first["throughput_whole_run_kg_h"]
