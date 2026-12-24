"""The report's numbers on the step that keeps the spin of a loaded sphere (manuscripts/comminution-studio/figures/make_spin_step.py): the equation
against the values of the package's own documentation, and every sentence of the report that counts settings."""
from __future__ import annotations

import importlib
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "manuscripts" / "comminution-studio" / "figures"))
gen = importlib.import_module("make_spin_step")
TABLES = ROOT / "manuscripts" / "comminution-studio" / "tex" / "tables"

# docs/contact.md of crushdem 0.12.0, "The step that keeps the spin of a loaded sphere": six contacts, no rolling friction, overlaps 0.1, 0.2 and 0.3
PACKAGE = {"the product's three cases": {"ore": (0.50, 0.60, 0.67), "steel": (0.67, 0.82, 0.92)},
           "p4, the confirmed setting": {"ore": (0.80, 0.96, 1.07), "steel": (0.41, 0.51, 0.58)},
           "w04-p4, a calibration run": {"ore": (0.86, 1.04, 1.16), "steel": (1.02, 1.23, 1.38)}}


@pytest.fixture(scope="module")
def r() -> dict:
    return gen.readings()


def test_the_equation_gives_the_values_the_package_documents(r):
    for words, settings in r["named"]:
        s = gen.of_settings(settings)
        for body, row in PACKAGE[words].items():
            assert [round(s[(body, x)], 2) for x in gen.OVERLAPS] == list(row), (words, body)


def test_the_equation_is_the_packages_own_function_where_the_installed_release_has_it(r):
    crushdem = importlib.import_module("crushdem")
    if not hasattr(crushdem, "spin_step_number"):
        pytest.skip(f"crushdem {crushdem.__version__} has no spin_step_number (it comes with 0.12.0); the documented values are held by the test above")
    for _, settings in r["named"]:
        table = gen.jaw.contact_table(settings.contact, settings=settings)
        for against in (0, 1):
            own = gen.spin_step_number(table, 0.002, 0.2, 1.4e-6, against)
            assert own == pytest.approx(crushdem.spin_step_number(table, 0.002, 0.2, 1.4e-6, against=against, contacts=gen.CONTACTS, rolling_law="directional"))


def test_the_product_s_three_cases_have_one_contact(r):
    points = importlib.import_module("pipeline.dem.points")
    first = gen.of_settings(r["named"][0][1])
    for case in points.CASES:
        assert gen.of_settings(gen.jaw.SETTINGS[case]) == first, case


def test_the_sentences_of_the_report_hold(r):
    """The product's cases stay below 1, both studies have settings above it, none at half the step, and the setting that did not move is exposed."""
    case = gen.of_settings(r["named"][0][1])
    assert max(case.values()) < 1.0
    for rows in r["studies"].values():
        assert 0 < gen.passing(rows, 0.1) < gen.passing(rows, 0.2) < gen.passing(rows, 0.3) < len(rows)
        assert all(n[("half", 0.3)] < 1.0 for n in rows)
    weak = gen.of_settings(r["named"][2][1])
    assert min(weak[(body, 0.3)] for body in ("ore", "steel")) > 1.0


def test_the_committed_macros_and_table_are_the_generators(r):
    for name, fresh in (("numbers-spin-step", gen.numbers(r)), ("tab-spin-step", gen.table(r))):
        committed = (TABLES / f"{name}.tex").read_text(encoding="utf-8")
        assert fresh.strip() in committed, name


def test_adversarial_half_the_step_and_twice_the_contacts_move_the_number_as_the_equation_says(r):
    settings = r["named"][1][1]
    table = gen.jaw.contact_table(settings.contact, settings=settings)
    whole, half, more = (gen.spin_step_number(table, 0.002, 0.3, dt, 0, z) for dt, z in ((1.4e-6, 6), (0.7e-6, 6), (1.4e-6, 12)))
    assert whole / 4 < half < whole / 2 + 1e-12
    assert more == pytest.approx(2 * whole)


def test_adversarial_a_setting_run_at_two_feeds_is_counted_once():
    run = {"values": {"b": 2.0, "a": 1.0}}
    study = {"calibration_waves": [{"runs": [run]}], "held_out_waves": [{"runs": [{"values": {"a": 1.0, "b": 2.0}}]}, {"runs": [{"values": {"a": 1.0, "b": 3.0}}]}]}
    assert len(gen.distinct(study)) == 2
    assert not re.search(r"[A-Z]:[\\/]", (TABLES / "numbers-spin-step.tex").read_text(encoding="utf-8"))
