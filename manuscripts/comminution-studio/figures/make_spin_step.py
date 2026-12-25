#!/usr/bin/env python3
"""The step that keeps the spin of a loaded sphere, for the technical report: the number S of the report's equation for the settings the text
names, and how many settings of each history matching pass it at the step they were run with.

S = kappa dt^2 / 4 + lambda dt / 2, with kappa = (5/2)(2Z/3) k_t / m and lambda = (5/2)(2Z/3) eta_t / m for a sphere of mass m pressed by Z bodies
much larger than it, spread evenly. Above 1 the integrator turns the spin of that sphere round at every step. The constant torque of rolling
resistance, which the two studies use, adds neither a spring nor a dashpot, so S has those of the tangential force alone; the rolling spring of the
product's three cases adds a quarter of k_t and a twentieth of eta_t. The package computes the same number, and the script fails when the two differ.

Reads
  data/derived/dem/history-match.json, history-match-size-law.json, seed-replicates.json   the settings
  crushdem.cases.barrios2020.contact_table                                                 the contact of each setting

Writes
  tex/tables/numbers-spin-step.tex   the macros \\sps...
  tex/tables/tab-spin-step.tex       S of the named settings by the overlap and by what presses the sphere

Run:  python manuscripts/comminution-studio/figures/make_spin_step.py     (any working directory; numpy, matplotlib and crushdem)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any, Mapping

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "data-pipeline"))

import make_tables as mt  # noqa: E402
from crushdem import ParticleState, spin_step_number as of_package, stable_time_step  # noqa: E402
from crushdem.cases import barrios2020 as jaw  # noqa: E402
from pipeline.dem import history_match as hm  # noqa: E402
from pipeline.dem.points import PRODUCT_CASE, SECOND_CASE, STUDIED_CASE, THIRD_CASE  # noqa: E402

DEM = ROOT / "data" / "derived" / "dem"
STUDIES = {"Seven": "history-match.json", "Size": "history-match-size-law.json"}
OVERLAPS = {0.1: "Tenth", 0.2: "Fifth", 0.3: "Limit"}      # shares of the radius; the last is the overlap limit of the runs
CONTACTS = 6
RAYLEIGH_SHARE = 0.1                                       # the time step of the case, a share of the Rayleigh time of its smallest sphere
BODIES = (("ore", 0), ("steel", 1))
ROLLING = {"directional": (0.0, 0.0), "spring": (0.25, 0.05)}     # what each rolling law adds to k_t and to eta_t, as shares of them


def spin_step_number(table: Any, radius: float, overlap: float, dt: float, against: int, contacts: float = CONTACTS, law: str = "directional") -> float:
    """S of a sphere of the ore of ``radius`` [m] pressed by ``contacts`` bodies of the material ``against`` at an overlap stated as a share of the radius."""
    spring, dashpot = ROLLING[law]
    mass = table.materials[0].density * 4.0 / 3.0 * math.pi * radius ** 3
    side = radius * math.sqrt(overlap)
    k_t = 8.0 * table.g_eff[0, against] * side
    eta_t = table.xt[0, against] * table.alpha[0, against] * math.sqrt(mass * 4.0 / 3.0 * table.e_eff[0, against] * side)
    across = 2.5 * (2.0 * contacts / 3.0) / mass
    number = float(across * ((1.0 + spring) * k_t * dt * dt / 4.0 + (1.0 + dashpot) * eta_t * dt / 2.0))
    package = float(of_package(table, radius, overlap, dt, against=against, contacts=contacts, rolling_law=law))
    if not math.isclose(number, package, rel_tol=1e-9):
        raise SystemExit(f"spin step: S is {number} here and {package} in the package")
    return number


def of_settings(settings: Any) -> dict[tuple[str, float], float]:
    """S of the smallest sphere of the case under ``settings``, by the body that presses it and the overlap, at the step of the case."""
    table = jaw.contact_table(settings.contact, settings=settings)
    radius = 0.5 * jaw.paper_ore()[0].min_diameter
    law = settings.rolling_law or "directional"
    dt = stable_time_step(ParticleState.from_arrays([[0, 0, 0]], [radius], table, material=[0]), table, RAYLEIGH_SHARE)
    out = {(body, x): spin_step_number(table, radius, x, dt, against, law=law) for body, against in BODIES for x in OVERLAPS}
    out[("half", 0.3)] = max(spin_step_number(table, radius, 0.3, dt / 2.0, against, law=law) for _, against in BODIES)
    return out


def distinct(study: Mapping) -> list[dict]:
    """The settings of a study, each once although it may have been run at two feeds."""
    runs = [r for wave in (*study["calibration_waves"], *study["held_out_waves"]) for r in wave["runs"]]
    return [json.loads(x) for x in sorted({json.dumps(r["values"], sort_keys=True) for r in runs})]


def passing(numbers: list[dict], overlap: float) -> int:
    """How many settings pass 1 for a sphere pressed by six bodies of the material that gives the larger S."""
    return sum(max(n[(body, overlap)] for body, _ in BODIES) > 1.0 for n in numbers)


def readings() -> dict:
    load = lambda name: json.loads((DEM / name).read_text(encoding="utf-8"))  # noqa: E731
    studies = {key: load(name) for key, name in STUDIES.items()}
    middle = next(f for f in load("seed-replicates.json")["feeds"] if f["feed_class"] == "31.5/26.5")
    confirmed = next(p["values"] for p in middle["points"] if p["id"] == "p4")
    weak = next(r["values"] for w in studies["Size"]["calibration_waves"] for r in w["runs"] if r["id"] == "w04-p4")
    cases = [jaw.SETTINGS[name] for name in (PRODUCT_CASE, SECOND_CASE, THIRD_CASE)]
    if any(of_settings(s) != of_settings(cases[0]) for s in cases[1:]):
        raise SystemExit("spin step: the three cases do not have one S, so they need a row each")
    return {"named": [("the product's three cases", cases[0]), ("the same with the constant torque", jaw.SETTINGS[STUDIED_CASE]), ("p4, the confirmed setting", hm.settings_for(confirmed)),
                      ("w04-p4, a calibration run", hm.settings_for(weak))],
            "studies": {key: [of_settings(hm.settings_for(v)) for v in distinct(doc)] for key, doc in studies.items()}}


def numbers(r: Mapping) -> str:
    lines = [("Contacts", CONTACTS)]
    for key, rows in r["studies"].items():
        lines.append((f"{key}Settings", len(rows)))
        lines += [(f"{key}Above{name}", passing(rows, x)) for x, name in OVERLAPS.items()]
        lines.append((f"{key}AboveHalf", sum(n[("half", 0.3)] > 1.0 for n in rows)))
    for name, (_, settings) in zip(("CaseWorst", "TorqueWorst"), r["named"]):
        case = of_settings(settings)
        lines.append((name, f"{max(case[(body, 0.3)] for body, _ in BODIES):.3f}"))
    return "\n".join(f"\\newcommand{{\\sps{name}}}{{{value}}}" for name, value in lines)


def shown(number: float) -> str:
    """Two decimals, and a third where two would print 1.00 for a number that is not 1: the table is read by the side of 1 a number is on."""
    return f"{number:.3f}" if f"{number:.2f}" == "1.00" else f"{number:.2f}"


def table(r: Mapping) -> str:
    rows = []
    for words, settings in r["named"]:
        s = of_settings(settings)
        contact = jaw.contact_table(settings.contact, settings=settings)
        for body, against in BODIES:
            rows.append([words, body, f"${contact.restitution[0, against]:.2f}$", *(f"${shown(s[(body, x)])}$" for x in OVERLAPS)])
            words = ""
    head = ["Setting", "pressed by", "restitution", *(f"${x:.1f}$" for x in OVERLAPS)]
    return mt.tabular("@{}l l r r r r@{}", head, rows, r" & & & \multicolumn{3}{c}{$S$ at an overlap of} \\ \cmidrule(l){4-6}")


def main() -> None:
    r = readings()
    mt.write("numbers-spin-step", numbers(r))
    mt.write("tab-spin-step", table(r))
    print("spin step: numbers and table written to", mt.OUT)


if __name__ == "__main__":
    main()
