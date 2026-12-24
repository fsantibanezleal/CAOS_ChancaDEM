"""The report's numbers on what the region of the size-law study owes to the fit of its emulators
(manuscripts/comminution-studio/figures/make_emulator_fit.py): the study's rows are the document's, and a document that says otherwise is refused."""
from __future__ import annotations

import copy
import importlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "manuscripts" / "comminution-studio" / "figures"
TABLES = ROOT / "manuscripts" / "comminution-studio" / "tex" / "tables"
sys.path.insert(0, str(FIGURES))
gen = importlib.import_module("make_emulator_fit")


@pytest.fixture(scope="module")
def docs() -> tuple[dict, dict]:
    return tuple(json.loads(p.read_text(encoding="utf-8")) for p in (gen.STUDY, gen.SEEDS))


@pytest.fixture(scope="module")
def short(docs) -> dict:
    """The readings with the study's own climb in the place of the longer one, which must then change nothing."""
    return gen.readings(*docs, starts=gen.hm.GP_STARTS, iterations=gen.hm.GP_ITERATIONS)


def test_the_same_climb_gives_the_same_counts_and_the_study_rows_are_the_document_s(short, docs):
    assert short["longer"] == short["study"]
    for key, _, _ in gen.READINGS:
        said = docs[1]["region"][key]
        assert (short["study"][key]["region"], short["study"][key]["box"]) == (said["non_implausible"], said["in_box"])


def test_the_noise_alone_gives_less_of_the_growth_than_the_refit(short):
    """The report says that little of the growth is the noise by itself."""
    before, after = short["study"]["as_read"]["region"], short["study"]["with_spread"]["region"]
    assert before < short["noise_only"] < short["noise_only_with_term"] < (before + after) / 2


def test_the_committed_macros_and_table_state_the_study_s_rows(short):
    macros = dict(re.findall(r"\\newcommand\{\\emf([A-Za-z]+)\}\{(.*)\}", (TABLES / "numbers-emulator-fit.tex").read_text(encoding="utf-8")))
    fresh = dict(re.findall(r"\\newcommand\{\\emf([A-Za-z]+)\}\{(.*)\}", gen.numbers(short)))
    assert set(macros) == set(fresh)
    own = [k for k in fresh if not k.startswith("Longer")]
    assert {k: macros[k] for k in own} == {k: fresh[k] for k in own}
    body = (TABLES / "tab-emulator-fit.tex").read_text(encoding="utf-8")
    for name in ("RegionRead", "BoxRead", "RegionSpread", "BoxSpread", "LongerRegionRead", "LongerBoxRead", "LongerRegionSpread", "LongerBoxSpread"):
        assert f"${macros[name]}$" in body, name


def test_the_report_s_sentences_on_the_longer_climb_hold_in_the_committed_macros():
    """The region nearly doubles by both procedures, the count in the box does not hold, and the longer climb rules p4 out."""
    m = dict(re.findall(r"\\newcommand\{\\emf([A-Za-z]+)\}\{(.*)\}", (TABLES / "numbers-emulator-fit.tex").read_text(encoding="utf-8")))
    n = {k: float(v.replace("{,}", "")) for k, v in m.items()}
    for stem in ("", "Longer"):
        assert 1.8 < n[f"{stem}RegionSpread"] / n[f"{stem}RegionRead"] < 2.0
        assert n[f"{stem}BoxRead"] > 0 and n[f"{stem}BoxSpread"] > 0
    assert n["LongerBoxSpread"] > 2 * n["BoxSpread"]
    assert n["BelowRead"] == 100 and n["LongerBelowSpread"] < 60                      # the preference for low exponents is gone in the last row
    scales = [n[f"{stem}Scale{key}"] for stem in ("", "Longer") for key in ("Read", "Spread")]
    assert (n["ScaleLowest"], n["ScaleHighest"]) == (min(scales), max(scales)) and n["ScaleLowest"] > 1.5
    assert n["ThroughputRead"] > 1.25 and n["NetPowerRead"] > 1.3                      # p4 was not expected in the box at the coarse feed
    assert n["ImpSpread"] <= gen.hm.THRESHOLD < n["LongerImpSpread"]


def test_the_composition_of_the_box_is_read_on_its_own_candidates():
    space = gen.hm.Space((gen.hm.Parameter("fracture_energy_scale", 1.0, 4.0, True, 1.0), gen.hm.Parameter("size_exponent", 1.0, 3.0, False, 2.0)))
    got = gen.composition(space, np.array([[0.0, 0.1], [0.5, 0.4], [1.0, 0.9]]))
    assert got == pytest.approx({"scale_low": 1.0, "scale_high": 4.0, "exponent_median": 1.8, "exponent_high": 2.8, "exponent_below": 200 / 3})
    assert set(gen.composition(space, np.empty((0, 2))).values()) == {None}


def test_adversarial_a_document_with_another_count_is_refused(docs):
    study, seeds = docs[0], copy.deepcopy(docs[1])
    seeds["region"]["as_read"]["in_box"] += 1
    with pytest.raises(ValueError, match="the document states"):
        gen.readings(study, seeds, starts=1, iterations=1)


def test_adversarial_a_held_noise_stays_held_in_the_longer_climb(docs):
    waves, space, v_sim, _ = gen.inputs(*docs)
    region = gen.refit(gen.hm.analyse(waves, space, gen.WAVE, v_sim=v_sim), starts=2, iterations=20)
    for j, variance in v_sim.items():
        assert region.emulators[j].hyper["noise_variance"] == pytest.approx(variance, rel=1e-9)
    free = gen.refit(gen.hm.analyse(waves, space, gen.WAVE), starts=2, iterations=20)
    assert not np.isclose(free.emulators["throughput"].hyper["noise_variance"], v_sim["throughput"], rtol=0.1)
