"""The document of the catalog row dem-run (``docs/contracts/schemas/dem-run.schema.json``, 5.0.0): the measurement, the particle simulation
of the product's case, of the second case and of the third case, and the population balance at the three operating points, with their
verdicts, the model of each case as the package returns it (how it feeds included) and what the comparison cannot settle (DM-003 to DM-008,
DM-019, DM-020, DM-032, DM-033, DM-076, DM-077).

``build`` is a pure function of the raw run records (``runs.RawRun``, nine: three cases at three points), the package's ``measured()``, its
named settings and the laboratory-jaw module of the canonical engine: no clock, no host, no path, no wall time, so two bakes of the same
records are byte identical. The window statistics, the verdicts and the resolved rule come from ``crushdem.comparison`` on the recorded
series (``window_statistics``, ``analyse_strokes``, ``compare_with_measurement``, ``relative_error``, ``band_verdict``); the particle
product on the document's sieves is the package's ``passing_at`` and ``d_percent``. The model blocks restate what the package returns
(``Settings.describe()``, ``tests_failure_overlap``, the contact table's effective moduli) and what a run's record carries (the time step
and the service interval): no value of a case's model is written in this module (DM-002). Nothing here reads the measurement into a
simulation block or the population balance block (DM-007), except the work index the measured energy implies, which the schema places
in the population balance as a reading of the measurement, and the one observation the second case reads, which the package's settings
hold and the document names with its source.

A run that ends in any state other than ``complete`` gives no window statistic and no verdict that needs one, even when the package
computed a window for it: its verdicts are ``not compared`` with the basis ``run_incomplete``; its series, its product so far and its
attempts are still recorded (DM-003). Every population-balance power verdict is ``not compared`` with the basis ``no_work_index``.
Every verdict says whether its quantity is held out: true everywhere except the quantities the second case's observation informs and the
throughput of the third case. The third case releases its batch at the measured throughput of the feed class, so its throughput follows
the feed when the chamber keeps up with it: the ratio of the throughput of a run's window to the rate its feed was given is stated for a
run fed at a rate (``rate_ratio``), the chamber kept up when that ratio is at least 1 minus the throughput band (the boundary counts as
kept up), and the verdict of a quantity the feed imposes is ``imposed`` when it did and ``held_back`` when it did not (the relative error
is stated in both, no band decides either, and neither is ever read as a prediction or as met or not met). The feed of every run, its level
and its rate, is read from the run's record, never recomputed here, and so is what left the jaw by another way than its discharge opening
(``escaped_spheres``, ``escaped_kg``: the spheres the package removed for leaving the jaw over its walls, never product); a record made by
a package that does not state it is refused.

Where the energy of a run went is the package's account of the whole run (``energy``, DM-077), restated in joules: what the plates gave and
got back, what the breaks took in total and by the size of the rock that broke, sliding, damping, rolling, what left with the product and what
is held at the end. An account whose balance does not close is refused, and so is a record without one.
"""
from __future__ import annotations

import math
from collections.abc import Mapping
from types import SimpleNamespace

import numpy as np

from ..core.trace import r6
from ..model.crusher import labjaw
from ..model.crusher.breakage import specific_energy
from ..model.crusher.capacity import bond_power
from ..model.crusher.sieve import passing_at_size
from . import points as P
from .runs import MISSING_PACKAGE, PackageMissing, RawRun, ladder_for, package_settings

SCHEMA = "chancadem.dem.run/v5"
KW_PER_W = 1.0e-3                 # [kW/W]
WH_PER_J = 1.0 / 3600.0           # J/kg to kWh/t: 1 kWh/t = 3600 J/kg [(kWh/t)/(J/kg)]
J_PER_KG_PER_KW_H_KG = 3600.0     # net power [W] times 3600 s/h over throughput [kg/h] is the specific energy [J/kg] [s/h]
QUANTITIES = ("throughput", "net_power", "reduction_ratio")
HELD_OUT = ("throughput", "net_power")          # the quantities no setting of the second case read
INFORMED = ("reduction_ratio",)                 # the quantity the second case's observation informs: it is a size of the product
OBSERVATION = "largest_sieve_with_product"      # the one observation of the jaw the second case reads
IMPOSED = ("throughput",)                       # the quantity the third case's feed sets: the batch is released at the measured throughput, which the chamber may not keep up with
THIRD_HELD_OUT = ("net_power", "reduction_ratio")   # the quantities of the third case no setting of it read
ENERGY_IN = ("given_j", "returned_j", "gravity_j", "feed_j")     # what came into the bed of a run [J]; what the plates got back is zero or below
ENERGY_OUT = ("breaks_j", "sliding_rock_j", "sliding_plates_j", "damping_rock_j", "damping_plates_j", "rolling_rock_j", "rolling_plates_j",
              "discharge_j", "held_j")                           # where it went [J]
# what each quantity of the ore's derivation is, for a reader of the document (the package names them as code; BL-043). A quantity the
# package adds without a label here is refused when the document is built, never printed under its code name.
ORE_QUANTITY = {
    "e_inf_j_kg": "the fracture energy a very large particle tends to (E_inf)",
    "d0_m": "the size scale of the fracture energy (d0)",
    "phi": "the exponent of the fracture energy's size dependence (phi)",
    "variance": "the spread of the fracture energies of one size",
    "gamma": "the damage exponent (gamma)",
    "a_max_percent": "the largest t10 of the breakage function (A)",
    "b_prime": "the rate of the breakage function (b')",
    "emax_ratio": "the upper limit of the fracture energy distribution",
    "force_to_energy": "how a breakage force becomes an energy",
    "min_diameter_m": "the smallest sphere kept",
}
ENERGY_BALANCE = 1.0e-6           # the largest residual of a run's energy account, as a share of the energy exchanged [dimensionless]: the balance
                                  # closes to round-off, so a larger one is an account of other things than the run
ENERGY_STEP = 5.0e-3              # the largest share of the energy exchanged that the time step may leave between the work into the contacts and what they held
LIMIT_CODES = ("feed_protocol_not_stated", "plates_toothed_modelled_flat", "throw_reference_not_stated", "nip_angle_assumed", "spheres")


def _package():
    """The package's case module and comparison protocol, or a refusal that names requirements-precompute.txt."""
    try:
        from crushdem import comparison
        from crushdem.cases import barrios2020 as case
    except ImportError as exc:
        raise PackageMissing(MISSING_PACKAGE) from exc
    return case, comparison


def _round(x):
    """Six significant digits on every float (``r6``), as the pipeline's other documents; a non-finite number is refused."""
    if isinstance(x, bool):
        return x
    if isinstance(x, float):
        if not math.isfinite(x):
            raise ValueError("the document holds a number that is not finite")
        return r6(x)
    if isinstance(x, dict):
        return {k: _round(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_round(v) for v in x]
    return x


# --- the verdicts ---------------------------------------------------------------------------------------------------------------

def _not_compared(first, second, band, basis) -> dict:
    return {"first": first, "second": second, "relative_error": None, "band": band, "verdict": "not compared", "basis": basis,
            "resolved": None, "edge_distance_se": None}


def _verdict(comparison, first, second, band, resolved=None, edge=None) -> dict:
    """The band rule of the package on two values: met when the absolute relative error is within the band."""
    return {"first": first, "second": second, "relative_error": comparison.relative_error(first, second), "band": band,
            "verdict": comparison.band_verdict(first, second, band), "basis": None, "resolved": resolved, "edge_distance_se": edge}


def _plain(comparison, first, second, band, absent_basis) -> dict:
    """A verdict that rests on no window statistic: not compared with ``absent_basis`` when a value is absent, the band rule otherwise."""
    if first is None or second is None:
        return _not_compared(first, second, band, absent_basis)
    return _verdict(comparison, first, second, band)


# --- the three sides -----------------------------------------------------------------------------------------------------------------

def _paper_simulation(case, point: P.Point) -> dict | None:
    """What the source paper's own simulation gave at the point, where the package's ``PAPER`` holds it (the feed of the paper's
    product, power and throughput text): context for the reader, used in no verdict. None where the paper states nothing."""
    if point.feed_class != case.DEFAULT_FEED_CLASS:
        return None
    power, flow = case.PAPER["simulated_mean_net_power_63_52_kw"], case.PAPER["paper_simulation_throughput_63_52_kg_h"]
    return {"net_power_kw": {"value": float(power["value"]), "source": f"{power['source']}, p. {power['page']}"},
            "throughput_kg_h": {"value": float(flow["value"]), "source": f"{flow['source']}, p. {flow['page']}"}}


def _measured_block(case, point: P.Point, f80: float) -> dict:
    m = case.measured(point.feed_class)
    prod = m.product
    sizes, passing = [float(s) for s in prod["sizes_mm"]], [float(v) for v in prod["passing_pct"]]
    p80 = float(np.interp(80.0, passing, sizes))                    # linear on the digitised curve, as the package's compare does
    p50 = float(np.interp(50.0, passing, sizes))
    j_kg = m.net_power_kw * 1e3 * J_PER_KG_PER_KW_H_KG / m.throughput_kg_h
    kwh_t = j_kg * WH_PER_J
    bond = bond_power(1.0, f80, p80, 1.0)
    power_noise = 0.0 if m.net_power_source.startswith("text") else m.net_power_noise_kw    # zero for a value the paper states in its text
    return {
        "throughput_kg_h": {"value": m.throughput_kg_h, "digitisation_noise": m.throughput_noise_kg_h, "source": m.throughput_source},
        "net_power_kw": {"value": m.net_power_kw, "digitisation_noise": power_noise, "source": m.net_power_source},
        "specific_energy_j_kg": j_kg, "specific_energy_kwh_t": kwh_t,
        "product": {"sieves_mm": sizes, "passing_pct": passing}, "product_source": prod["source"],
        "product_noise_pct": float(prod["noise_pct_max"]), "p80_mm": p80, "p50_mm": p50, "reduction_ratio": f80 / p80,
        "bond_kwh_t_per_wi": bond, "implied_work_index_kwh_t": kwh_t / bond,
    }


def _escape_of(flow: dict) -> tuple[int, float]:
    """The spheres and the mass a run's flow says left over the walls (outside the discharge opening), as its record states them. A record
    without them was made by a package older than crushdem 0.9.0, which counted such a sphere as product: it is refused, never read as none."""
    if "mass_escaped_kg" not in flow or "n_escaped" not in flow:
        raise ValueError("the run's record states no escaped mass: it was made by a package older than crushdem 0.9.0, run it again")
    return int(flow["n_escaped"]), float(flow["mass_escaped_kg"])


def _rate_ratio(throughput_kg_h: float | None, rate_kg_h: float | None) -> float | None:
    """The throughput the chamber kept over the rate the feed was given; null for a run fed without a rate or without a window."""
    return None if throughput_kg_h is None or rate_kg_h is None else throughput_kg_h / rate_kg_h


def _kept_up(ratio: float | None) -> bool | None:
    """Whether the chamber kept up with the rate: the ratio is at least 1 minus the throughput band (the boundary counts as kept up)."""
    return None if ratio is None else ratio >= 1.0 - P.BANDS["throughput"]


def _whole_run(rows: list[dict]) -> tuple[float | None, float | None]:
    """The whole run's throughput [kg/h] and net power [kW]: the mass passed over the run's time and the mean of the per-stroke powers."""
    if not rows:
        return None, None
    return rows[-1]["passed_kg"] / rows[-1]["t_s"] * 3600.0, float(np.mean([r["swing_plate_w"] for r in rows])) * KW_PER_W


def _simulation_block(comparison, point: P.Point, rec: dict, f80: float, open_side_mm: float, replay: dict | None,
                      with_replay: bool, with_energy: bool = True) -> tuple[dict, dict]:
    """The particle simulation of a run from its raw record, and the facts the verdicts need. ``open_side_mm`` is the open side of the
    run's own settings; the second case's block has no ``replay`` key (``with_replay`` false). A stored study reads its runs, which keep no
    energy account, with ``with_energy`` false."""
    final = rec["attempts"][rec["final_attempt"]]
    flow, prod, brk = final["flow"], final["product"], final["breakage"]
    rows = final["series"]
    complete = final["status"] == "complete"
    period = 1.0 / rec["frequency_hz"]
    min_d_m = rec["ore"]["min_diameter_m"]
    stats = comparison.window_statistics(rows, period) if (complete and rows) else {"window": None}
    window = stats["window"]
    whole_q, whole_p = _whole_run(rows)
    escaped_spheres, escaped_kg = _escape_of(flow)
    sim: dict = {"status": final["status"], "error": final["error"],
                 "attempts": [{"max_overlap_fraction": a["max_overlap_fraction"], "status": a["status"], "strokes": a["strokes"],
                               "stopped_during_stroke": a["stopped_during_stroke"], "max_overlap_reached": a["max_overlap_reached"],
                               "held_spheres": a["flow"]["n_hold"], "hold_up_kg": a["flow"]["hold_up_kg"],
                               "mass_passed_kg": a["flow"]["mass_out_kg"] + a["flow"]["fines_kg"],
                               "escaped_spheres": _escape_of(a["flow"])[0], "escaped_kg": _escape_of(a["flow"])[1],
                               "peak_particles": a["breakage"]["peak_particles"],
                               "deferred_placements": a["breakage"]["n_deferred_placement"]} for a in rec["attempts"]],
                 "capacity_slots": final["capacity"], "strokes": final["strokes"], "steps": final["steps"], "time_step_s": final["dt_s"],
                 "simulated_s": final["sim_time_s"], "mass_fed_kg": flow["mass_in_kg"], "mass_passed_kg": flow["mass_out_kg"] + flow["fines_kg"],
                 "held_spheres": flow["n_hold"], "hold_up_kg": flow["hold_up_kg"], "pending_kg": flow["pending_kg"],
                 "escaped_spheres": escaped_spheres, "escaped_kg": escaped_kg,
                 "feed": _feed_of(final), "level_waits": flow.get("n_level_waits")}
    if window is None:
        sim.update(window=None, throughput_kg_h=None, throughput_se_kg_h=None, net_power_kw=None, net_power_se_kw=None,
                   power_trend_stationary=None, specific_energy_j_kg=None, specific_energy_kwh_t=None,
                   window_strokes_above_overlap_reference=None, throughput_whole_run_kg_h=whole_q, net_power_whole_run_kw=whole_p)
    else:
        analysis = comparison.analyse_strokes(rows, period, mass_fed_kg=flow["mass_in_kg"], overlap_reference=P.OVERLAP_REFERENCE)
        sim.update(window={"first_stroke": window.first_stroke, "last_stroke": window.last_stroke, "strokes": window.n},
                   throughput_kg_h=stats["throughput"]["mean"], throughput_se_kg_h=stats["throughput"]["se"],
                   net_power_kw=stats["power"]["mean"] * KW_PER_W, net_power_se_kw=stats["power"]["se"] * KW_PER_W,
                   power_trend_stationary=stats["trend"]["stationary"], specific_energy_j_kg=stats["specific_energy_j_kg"],
                   specific_energy_kwh_t=stats["specific_energy_j_kg"] * WH_PER_J,
                   window_strokes_above_overlap_reference=analysis["window_overlap"]["n_strokes_above_reference"],
                   throughput_whole_run_kg_h=analysis["throughput_whole_run_kg_h"],
                   net_power_whole_run_kw=analysis["whole_run_mean_swing_plate_power_w"] * KW_PER_W)
    sim["rate_ratio"] = _rate_ratio(sim["throughput_kg_h"], sim["feed"]["rate_kg_h"])
    sim["kept_up"] = _kept_up(sim["rate_ratio"])
    passed_any = prod["total_kg"] > 0
    if passed_any:
        at = comparison.passing_at(prod, list(P.SIEVES_MM), min_d_m)
        sizes = prod["sizes_m"]
        p80, p50 = comparison.d_percent(prod, 0.8), comparison.d_percent(prod, 0.5)
        sim.update(product={"sieves_mm": list(P.SIEVES_MM), "passing_pct": [at[f"{s:g}"] for s in P.SIEVES_MM]}, p80_mm=p80, p50_mm=p50,
                   reduction_ratio=None if not p80 else f80 / p80, fines_below_minimum_pct=prod["fines_kg"] / prod["total_kg"] * 100.0,
                   largest_product_mm=1e3 * max(sizes) if sizes else None,
                   spheres_above_open_side=sum(1 for s in sizes if s > open_side_mm * 1e-3))
    else:
        sim.update(product=None, p80_mm=None, p50_mm=None, reduction_ratio=None, fines_below_minimum_pct=None, largest_product_mm=None,
                   spheres_above_open_side=None)
    sim.update(breakage={"events": brk["n_events"], "progeny": brk["n_progeny"], "peak_particles": brk["peak_particles"],
                         "deferred_placements": brk["n_deferred_placement"], "injected_energy_j": brk["injected_energy_j"],
                         "absorbed_energy_j": brk["absorbed_energy_j"], "kept_load": brk["n_retained_load"],
                         "kept_load_energy_j": brk["retained_energy_j"], "forced_breaks": brk["n_failure_breaks"],
                         "forced_fines": brk["n_failure_fines"], "forced_refused": brk["n_failure_refused"]},
               energy=_energy_of(final) if with_energy else None, mass_balance_residual_kg=final["mass_balance_residual_kg"],
               series={"stroke": [r["stroke"] for r in rows], "t_s": [r["t_s"] for r in rows], "plate_power_w": [r["swing_plate_w"] for r in rows],
                       "passed_kg": [r["passed_kg"] for r in rows], "held": [r["n_hold"] for r in rows],
                       "hold_up_kg": [r["hold_up_kg"] for r in rows], "pending_kg": [r["pending_kg"] for r in rows],
                       "max_overlap": [r["max_overlap"] for r in rows]})
    if with_replay:
        sim["replay"] = replay
    return sim, {"complete": complete, "window": window is not None, "rows": rows, "period": period}


def _energy_of(attempt: dict) -> dict:
    """Where the energy of the run went [J], from the package's account of the whole run (DM-077). What came in (the plates, gravity and the
    feed) is what the breaks, sliding, damping and rolling took, what left with the product and what is held at the end, but for what the
    time step leaves between the work into the contacts and the energy they hold or held when they ended (``time_step_j``) and round-off
    (``balance_residual_j``). A record without an account, one whose balance does not close, one in which the time step leaves more than
    half a percent of what was exchanged and one with energy in the weakened contacts of a broken rock (no case has them) are refused."""
    a = attempt.get("energy")
    if not a or not a.get("enabled"):
        raise ValueError("the run's record keeps no energy account: it was made by a package older than crushdem 0.13.0 or without it, run it again")
    if a["siblings_j"] != 0.0:
        raise ValueError(f"the run spent {a['siblings_j']:g} J in the weakened contacts between the pieces of a break, which no case has")
    pair = lambda name: (float(a[name]["spheres"]), float(a[name]["walls"]))          # noqa: E731
    slide, damp, roll = pair("tangential_j"), pair("normal_damping_j"), pair("rolling_j")
    out = {"given_j": float(a["walls_j"]["given"]), "returned_j": float(a["walls_j"]["returned"]), "gravity_j": float(a["gravity_j"]),
           "feed_j": float(a["feed_j"]["kinetic"]) + float(a["kinetic_start_j"]),
           "breaks_j": float(a["breakage_j"]["elastic"]) + float(a["breakage_j"]["kinetic"]),
           "sliding_rock_j": slide[0], "sliding_plates_j": slide[1], "damping_rock_j": damp[0], "damping_plates_j": damp[1],
           "rolling_rock_j": roll[0], "rolling_plates_j": roll[1],
           "discharge_j": float(a["discharge_j"]["kinetic"]) + float(a["discharge_j"]["elastic"]),
           "held_j": float(a["stored_j"]["kinetic"]) + float(a["stored_j"]["elastic"])}
    came = sum(out[k] for k in ENERGY_IN)
    went = sum(out[k] for k in ENERGY_OUT)
    work = pair("elastic_work_j")
    step = sum(work) - float(a["breakage_j"]["elastic"]) - float(a["discharge_j"]["elastic"]) - float(a["stored_j"]["elastic"])
    out.update(time_step_j=step, balance_residual_j=went + step - came)
    exchanged = float(a["exchanged_j"])
    if not abs(out["balance_residual_j"]) <= ENERGY_BALANCE * exchanged:
        raise ValueError(f"the energy account of the run does not close: {came:g} J came in and {went + step:g} J are accounted for")
    if not abs(step) <= ENERGY_STEP * exchanged:
        raise ValueError(f"the time step leaves {step:g} J between the work into the contacts and the energy they held, more than {ENERGY_STEP:g} of the {exchanged:g} J exchanged")
    sizes = a["breakage_by_size"]
    released = sum(float(c["elastic_j"]) for c in sizes)
    if sum(int(c["n_events"]) for c in sizes) != int(a["breakage_j"]["n_events"]) or not math.isclose(released, float(a["breakage_j"]["elastic"]), rel_tol=1e-9, abs_tol=1e-9):
        raise ValueError("the energy of the breaks by size is not the energy of the breaks")
    out["breaks_by_size"] = [{"from_mm": c["diameter_min_m"] * 1e3, "to_mm": c["diameter_max_m"] * 1e3, "events": int(c["n_events"]),
                              "released_j": float(c["elastic_j"])} for c in sizes if c["n_events"]]
    return out


def _feed_of(attempt: dict) -> dict:
    """The feed the run used, as its record states it: the height of the level it kept above the discharge opening [mm] (null for a feed
    that offered its batch at once) and the rate at which it released the batch [kg/h] (null when the batch was offered whole). A record
    without its feed was made by a package before the feed was recorded, and is refused."""
    if "feed" not in attempt:
        raise ValueError("the run's record states no feed: it was made by a package older than crushdem 0.8.0, run it again")
    feed = attempt["feed"]
    level, rate = feed.get("level"), feed.get("rate_kg_s")
    return {"level_height_mm": None if level is None else level["height_m"] * 1e3, "rate_kg_h": None if rate is None else rate * 3600.0}


def _population_balance(jaw, point: P.Point, ore: dict, measured: dict, f80: float) -> dict:
    """The laboratory-jaw module of the canonical engine at the point's operating values, with the ore's own fracture energies."""
    from crushdem.breakage import median_fracture_energy

    mean_mm = labjaw.class_mean_mm(point.lower_mm, point.upper_mm)
    e50 = median_fracture_energy(mean_mm / 1000.0, SimpleNamespace(e_inf=ore["e_inf_j_kg"], d0=ore["d0_m"], phi=ore["phi"]))
    axb = labjaw.axb_from_fracture_energy(ore["a_max_percent"], ore["b_prime"], e50)
    res = labjaw.evaluate_lab_jaw(jaw, point.lower_mm, point.upper_mm, P.CSS_MM, P.SPEED_RPM, axb)
    band = labjaw.king_band(jaw, point.lower_mm, point.upper_mm, P.CSS_MM, P.SPEED_RPM, axb, sieves_mm=P.SIEVES_MM)
    cap = res.capacity
    return {
        "classification": {"k1_mm": res.classification.k1, "k2_mm": res.classification.k2, "k3": res.classification.k3},
        "e50_j_kg": e50, "ore_axb": axb, "specific_energy_kwh_t": specific_energy(P.SPEED_RPM, jaw.throw_mm), "t10_pct": res.t10 * 100.0,
        "capacity": {"depth_m": cap.depth_m, "critical_speed_rpm": cap.critical_speed_rpm,
                     "regime": "below_critical_speed" if cap.branch == "low-speed" else "at_or_above_critical_speed",
                     "volumetric_m3_h": cap.vh_m3_h, "feed_factor": cap.k1, "throw_factor": cap.k2, "material_factor": cap.k3,
                     "density_t_m3": cap.density_t_m3},
        "throughput_kg_h": res.throughput_kg_h, "f80_mm": f80, "p80_mm": res.p80_mm, "p50_mm": res.p50_mm, "reduction_ratio": res.reduction_ratio,
        "product": {"sieves_mm": list(P.SIEVES_MM), "passing_pct": [passing_at_size(res.product, s) * 100.0 for s in P.SIEVES_MM]},
        "band": {"p80_mm": [band.p80.low, band.p80.high], "p50_mm": [band.p50.low, band.p50.high],
                 "reduction_ratio": [f80 / band.p80.high, f80 / band.p80.low],
                 "passing_low_pct": [band.passing[s].low * 100.0 for s in P.SIEVES_MM],
                 "passing_high_pct": [band.passing[s].high * 100.0 for s in P.SIEVES_MM]},
        "bond_kwh_t_per_wi": res.bond_kwh_t_per_wi, "implied_work_index_kwh_t": measured["specific_energy_kwh_t"] / res.bond_kwh_t_per_wi,
        "mass_closure": float(sum(res.product.mass)), "flags": list(res.flags),
    }


def _sim_verdicts(case, comparison, meas: dict, sim: dict, facts: dict, imposed: tuple = ()) -> dict:
    """The three verdicts of a particle run against the measurement. A verdict that rests on the run is not compared when it did not complete.
    A quantity in ``imposed`` (the third case's throughput) is set by the run's feed: its verdict is ``imposed`` (basis ``feed_rate_imposed``)
    when the chamber kept up with the rate and ``held_back`` (basis ``feed_rate_held_back``) when it did not, each with its relative error stated
    and no band decision, whatever the band would say."""
    complete, has_window = facts["complete"], facts["window"]
    bands = P.BANDS
    m_q, m_p, m_r = meas["throughput_kg_h"]["value"], meas["net_power_kw"]["value"], meas["reduction_ratio"]
    window_basis = "run_incomplete" if not complete else "no_window"
    ratio_basis = "run_incomplete" if not complete else "nothing_passed"
    s_ratio = sim["reduction_ratio"] if complete else None
    out: dict = {}
    if has_window:
        ref = comparison.compare_with_measurement(facts["rows"], facts["period"], {"power": m_p * 1e3, "throughput": m_q},
                                                  {"power": bands["net_power"], "throughput": bands["throughput"]})
        for q, key, scale in (("throughput", "throughput", 1.0), ("net_power", "power", KW_PER_W)):
            r = ref[key]
            z = r["z_edge"]
            out[q] = {"first": r["simulated"] * scale, "second": m_q if q == "throughput" else m_p, "relative_error": r["relative_error"],
                      "band": r["band"], "verdict": r["verdict"], "basis": None, "resolved": bool(r["resolved"]),
                      "edge_distance_se": z if math.isfinite(z) else None}
    else:
        out["throughput"] = _not_compared(None, m_q, bands["throughput"], window_basis)
        out["net_power"] = _not_compared(None, m_p, bands["net_power"], window_basis)
    out["reduction_ratio"] = (_not_compared(None, m_r, bands["reduction_ratio"], ratio_basis) if s_ratio is None
                              else _verdict(comparison, s_ratio, m_r, bands["reduction_ratio"]))
    for q in imposed:
        v = out[q]
        if v["verdict"] != "not compared":
            kept = sim["kept_up"]
            if kept is None:
                raise ValueError(f"the {q} of a run fed without a rate cannot be imposed: its record states no rate")
            out[q] = {"first": v["first"], "second": v["second"], "relative_error": v["relative_error"], "band": v["band"],
                      "verdict": "imposed" if kept else "held_back", "basis": "feed_rate_imposed" if kept else "feed_rate_held_back",
                      "resolved": None, "edge_distance_se": None}
    return out


def _verdicts(case, comparison, meas: dict, sim: dict, second: dict, third: dict, pb: dict, facts: dict, second_facts: dict,
              third_facts: dict) -> dict:
    """The fifteen verdicts of a point, each with ``held_out``. The population balance is compared with the product's case."""
    complete, has_window = facts["complete"], facts["window"]
    bands = P.BANDS
    m_q, m_p, m_r = meas["throughput_kg_h"]["value"], meas["net_power_kw"]["value"], meas["reduction_ratio"]
    window_basis = "run_incomplete" if not complete else "no_window"
    ratio_basis = "run_incomplete" if not complete else "nothing_passed"
    s_ratio = sim["reduction_ratio"] if complete else None
    s_q = sim["throughput_kg_h"] if has_window else None
    s_p = sim["net_power_kw"] if has_window else None
    pb_vs_meas = {"throughput": _verdict(comparison, pb["throughput_kg_h"], m_q, bands["throughput"]),
                  "net_power": _not_compared(None, m_p, bands["net_power"], "no_work_index"),
                  "reduction_ratio": _verdict(comparison, pb["reduction_ratio"], m_r, bands["reduction_ratio"])}
    pb_vs_sim = {"throughput": (_not_compared(pb["throughput_kg_h"], None, bands["throughput"], window_basis) if s_q is None
                                else _verdict(comparison, pb["throughput_kg_h"], s_q, bands["throughput"])),
                 "net_power": _not_compared(None, s_p, bands["net_power"], "no_work_index"),
                 "reduction_ratio": (_not_compared(pb["reduction_ratio"], None, bands["reduction_ratio"], ratio_basis) if s_ratio is None
                                     else _verdict(comparison, pb["reduction_ratio"], s_ratio, bands["reduction_ratio"]))}
    groups = {"simulation_vs_measured": _sim_verdicts(case, comparison, meas, sim, facts),
              "second_case_vs_measured": _sim_verdicts(case, comparison, meas, second, second_facts),
              "third_case_vs_measured": _sim_verdicts(case, comparison, meas, third, third_facts, IMPOSED),
              "population_balance_vs_measured": pb_vs_meas, "population_balance_vs_simulation": pb_vs_sim}
    for name, group in groups.items():
        for q, v in group.items():
            # the second case's observation informs only its reduction ratio; the third case's feed sets only its throughput
            v["held_out"] = not ((name == "second_case_vs_measured" and q in INFORMED) or (name == "third_case_vs_measured" and q in IMPOSED))
    return groups


# --- the model of each case, as the package returns it (DM-019) ------------------------------------------------------------------------

def _source_of(settings, field: str) -> str:
    """The source text the package gives a field of its settings; a field without one is refused, never filled in."""
    sources = dict(settings.sources)
    if field not in sources:
        raise ValueError(f"the package states no source for {field!r} of the settings {settings.name!r}")
    return sources[field]


def _feed_model(settings, d: dict) -> dict:
    """How the case feeds, as the package's settings state it: the feed, its level and its rate, each with the package's source where the
    value is not the default (a feed by level, a level and a rate each need one; a feed at once with no rate is the default and has none)."""
    out = {"feed": d["feed"], "feed_level": d["feed_level"], "feed_rate": d["feed_rate"]}
    out["feed_source"] = _source_of(settings, "feed") if d["feed"] != "at_once" else dict(settings.sources).get("feed")
    out["feed_level_source"] = _source_of(settings, "feed_level") if d["feed_level"] is not None else None
    out["feed_rate_source"] = _source_of(settings, "feed_rate") if d["feed_rate"] is not None else None
    return out


def _rolling_model(settings, d: dict) -> dict:
    """The law of the rolling resistance of the case (DM-076): what its settings state with the package's source, and the constant torque of
    the package's first versions for settings that state none."""
    law = d.get("rolling_law")
    return {"rolling_law": law or "directional", "rolling_law_source": _source_of(settings, "rolling_law") if law else None}


def _model(case, name: str, attempts: list[dict]) -> dict:
    """The model block of a case: the package's settings restated key by key, the moduli of its contact, the failure overlap of its tests,
    and the time step and the service interval of its runs. ``attempts`` are the final attempts of the case's runs."""
    from crushdem.core.materials import effective_modulus

    s = package_settings(name)
    d = s.describe()
    fo = case.tests_failure_overlap(s.contact)
    ore_mat = case.contact_table(s.contact).materials[0]
    steps = {(a["dt_s"], a["feed_every"]) for a in attempts}
    if len(steps) != 1:
        raise ValueError(f"the runs of {name!r} do not share one time step and service interval: {sorted(steps)}")
    dt_s, feed_every = next(iter(steps))
    for a in attempts:
        if a["settings"] != d:
            raise ValueError(f"a run of {name!r} was made with settings other than the installed package's: {a['settings']} against {d}")
    return {"package_settings": d["name"], "role": d["role"],
            "contact": {"name": d["contact"], "e_star_ore_steel_pa": effective_modulus(ore_mat, case.STEEL_MATERIAL),
                        "e_star_ore_ore_pa": effective_modulus(ore_mat, ore_mat), "source": _source_of(s, "contact")},
            "retained_load_fraction": d["retained_load_fraction"], "retained_load_source": _source_of(s, "retained_load_fraction"),
            "failure_overlap": {"value": d["failure_overlap_value"], "n_tests": fo["n_tests"],
                                "per_class": [{"size_class": cls, "diameter_mm": v["diameter_m"] * 1e3, "largest": v["max"], "median": v["median"]}
                                              for cls, v in fo["per_class"].items()],
                                "source": fo["source"], "assumption": fo["assumption"]},
            "throw_mm": d["throw_m"] * 1e3, "open_side_mm": d["open_side_mm"], "nip_angle_deg": d["nip_angle_deg"],
            **_feed_model(s, d), **_rolling_model(s, d), "time_step_s": dt_s, "service_interval_s": feed_every * dt_s}


def _limits(case, product_settings, second_settings) -> list[dict]:
    """What the comparison cannot settle, each coded, with the figure, table or page of the paper that shows it or the package's own
    statement of its assumption (the package's ``PAPER`` and settings texts; DM-020)."""
    paper, machine = case.PAPER, case.PAPER["machine_table_2_p3"]
    nip = _source_of(case.SETTINGS["nip_15"], "nip_angle_deg")
    return [
        {"code": "feed_protocol_not_stated",
         "source": f"{paper['batch_p3']}; the paper does not say how the batch was fed. Its measured net power falls to about zero for "
                   "seconds inside a test (Fig. 12a, p. 10: 'the low values represent lack of particles being compressed by the crusher "
                   "plates in those moments in time'), and its own simulations of the mixed feed ran 'in partially choke and non-choke feed "
                   "condition' (section 3.3, p. 12). The package keeps the chamber full to its feed opening and admits one layer of spheres "
                   "at a time, so no column of lumps stands over the opening; the third case also releases the batch at the measured "
                   "throughput of the feed class, which makes its throughput a setting and not a result"},
        {"code": "plates_toothed_modelled_flat",
         "source": "Fig. 9, pp. 8 and 9: the photographs of the chamber show a row of teeth along the plates, and the geometry of the paper's "
                   "own simulation came from the maker's manual and measurements of the wear surfaces (section 2.4, p. 6); the package models "
                   "both plates of its jaw as flat planes"},
        {"code": "throw_reference_not_stated", "source": f"Table 2, p. 3: {machine['throw_interpretation']}"},
        {"code": "nip_angle_assumed",
         "source": f"{nip} (in the package's jaw the nip angle fixes the height of the plates). The paper prints no angle, but its section of the "
                   "machine (Fig. 3, p. 4), scaled by the printed openings, draws the plates about 32 degrees apart with the jaw open and 35 "
                   "with it closed, 220 mm high, with the lower part of the swing plate curved; the chamber simulated here has two flat "
                   "plates at the assumed angle and is not the one that is drawn"},
        {"code": "spheres", "source": "the package's statement of its assumption: every particle is a sphere, and a sphere passes a sieve when its "
                                       "diameter is below the aperture (the notes of its comparison of the laboratory jaw case)"},
    ]


def _derivation(provenance: list[dict]) -> str:
    """The ore's derivation for a reader: each quantity by what it is, then the package's source of its value."""
    unknown = [p["name"] for p in provenance if p["name"] not in ORE_QUANTITY]
    if unknown:
        raise ValueError(f"the package derives ore quantities the document has no reader's name for: {unknown}")
    return " ".join(f"{ORE_QUANTITY[p['name']][0].upper()}{ORE_QUANTITY[p['name']][1:]}: {p['source']}." for p in provenance)


def build(raw_runs: Mapping[str, RawRun], version: str, replays: Mapping[str, dict] | None = None,
          settings: P.RunSettings = P.DEFAULT_SETTINGS) -> dict:
    """The document of dem-run from the raw records of the nine runs (a mapping from run id, ``<package settings>/<point id>``), the version
    that writes it and the replay blocks the stage encoded for the product's case (a mapping from point id; a point without one has
    ``replay: null``)."""
    case, comparison = _package()
    replays = replays or {}
    first_case, second_case, third_case = P.CASES
    run = lambda c, p: raw_runs[P.run_id(c, p)]                                       # noqa: E731
    first = run(first_case, P.POINTS[0]).record
    jaw = labjaw.OTSUKA_BARRIOS_2020
    ore_rec = first["ore"]
    for rid, rr in raw_runs.items():
        if rr.record["ore"] != ore_rec:
            raise ValueError(f"the run {rid} used an ore other than the product's case: the three cases share one contact and one ore")
        if rr.case != rid.split("/", 1)[0]:
            raise ValueError(f"the run {rid} holds a record of the settings {rr.case!r}")
    model = _model(case, first_case, [run(first_case, p).record["attempts"][-1] for p in P.POINTS])
    second_model = _model(case, second_case, [run(second_case, p).record["attempts"][-1] for p in P.POINTS])
    third_model = _model(case, third_case, [run(third_case, p).record["attempts"][-1] for p in P.POINTS])
    cls = labjaw.lab_classification(P.CSS_MM, jaw.throw_mm)
    if not math.isclose(cls.k2, model["open_side_mm"]) or P.CSS_MM != cls.k1:
        raise ValueError("the laboratory preset's first estimate is no longer K1 equal to the closed side and K2 to the open side of the product's case")
    second_throw = package_settings(second_case)
    ore = {"name": ore_rec["name"], "density_kg_m3": case.ORE_MATERIAL.density, "e_inf_j_kg": ore_rec["e_inf_j_kg"], "d0_mm": ore_rec["d0_m"] * 1e3,
           "phi": ore_rec["phi"], "variance": ore_rec["variance"], "gamma": ore_rec["gamma"], "a_max_percent": ore_rec["a_max_percent"],
           "b_prime": ore_rec["b_prime"], "derivation": _derivation(ore_rec["provenance"])}
    backends = {a["backend"] for rr in raw_runs.values() for a in rr.record["attempts"]}
    if len(backends) != 1:
        raise ValueError(f"the runs ran on more than one backend: {sorted(backends)}")
    pts, incomplete = [], []
    for point in P.POINTS:
        raw, raw2, raw3 = run(first_case, point), run(second_case, point), run(third_case, point)
        f80 = labjaw.class_f80_mm(point.lower_mm, point.upper_mm)
        meas = _measured_block(case, point, f80)
        sim, facts = _simulation_block(comparison, point, raw.record, f80, model["open_side_mm"], replays.get(point.id), True)
        sim2, facts2 = _simulation_block(comparison, point, raw2.record, f80, second_model["open_side_mm"], None, False)
        sim3, facts3 = _simulation_block(comparison, point, raw3.record, f80, third_model["open_side_mm"], None, False)
        pb = _population_balance(jaw, point, raw.record["ore"], meas, f80)
        for c, s in ((first_case, sim), (second_case, sim2), (third_case, sim3)):
            if s["status"] != "complete":
                incomplete.append(P.run_id(c, point))
        pts.append({"id": point.id, "feed_class": point.feed_class, "feed_mm": [point.lower_mm, point.upper_mm],
                    "feed_mean_mm": labjaw.class_mean_mm(point.lower_mm, point.upper_mm), "feed_f80_mm": f80, "measured": meas,
                    "paper_simulation": _paper_simulation(case, point), "simulation": sim, "second_case": sim2, "third_case": sim3,
                    "population_balance": pb, "verdicts": _verdicts(case, comparison, meas, sim, sim2, sim3, pb, facts, facts2, facts3)})
    from .runs import package_version

    doc = {
        "schema": SCHEMA, "engine_version": version,
        "machine": {"name": P.MACHINE_NAME, "gape_mm": jaw.gape_mm, "width_mm": jaw.width_mm, "throw_mm": jaw.throw_mm, "source": P.MACHINE_SOURCE},
        "source": {"paper": case.PAPER["reference"], "doi": P.PAPER_DOI, "license": P.PAPER_LICENSE,
                   "digitised": f"{case.load_digitised()['method']}; {P.PAPER_PACKAGE_DATA}"},
        "package": {"name": "crushdem", "version": package_version(), "backend": next(iter(backends))},
        "seed": first["seed"],
        "bands": {"throughput_relative": P.BANDS["throughput"], "net_power_relative": P.BANDS["net_power"],
                  "reduction_ratio_relative": P.BANDS["reduction_ratio"], "set": P.BANDS_SET},
        "settings": {"css_mm": P.CSS_MM, "oss_mm": model["open_side_mm"], "frequency_hz": first["frequency_hz"], "speed_rpm": 60.0 * first["frequency_hz"],
                     "batch_kg": first["mass_requested_kg"], "overlap_ladder": list(ladder_for(settings, first_case)),
                     "overlap_reference": P.OVERLAP_REFERENCE, "stall_strokes": settings.stall_strokes, "max_strokes": settings.max_strokes,
                     "minimum_sphere_mm": ore_rec["min_diameter_m"] * 1e3, "sieves_mm": list(P.SIEVES_MM)},
        "ore": ore,
        "preset": {"k1_over_css": cls.k1 / P.CSS_MM, "k2": "open-side setting", "k3": cls.k3, "first_estimate_source": P.PRESET_FIRST_ESTIMATE,
                   "k1_over_css_range": list(labjaw.KING_RANGES.alpha1), "k2_over_css_range": list(labjaw.KING_RANGES.alpha2),
                   "k3_range": list(labjaw.KING_RANGES.n), "ranges_source": labjaw.KING_RANGES.source, "capacity_model": P.PRESET_CAPACITY,
                   "material_factor": jaw.material_k3, "ore_link": P.PRESET_ORE_LINK, "power": P.PRESET_POWER},
        "model": model,
        "second_case": {"model": second_model,
                        "observation": {"quantity": OBSERVATION, "sieve_mm": second_model["open_side_mm"], "source": _source_of(second_throw, "throw_m")},
                        "read": {"open_side_mm": second_model["open_side_mm"], "throw_mm": second_model["throw_mm"]},
                        "held_out": list(HELD_OUT), "informed": list(INFORMED)},
        "third_case": {"model": third_model, "rate_source": _source_of(package_settings(third_case), "feed_rate"),
                       "imposed": list(IMPOSED), "held_out": list(THIRD_HELD_OUT)},
        "limits": _limits(case, package_settings(first_case), second_throw),
        "state": "partial" if incomplete else "available", "incomplete": sorted(incomplete), "points": pts,
    }
    return _round(doc)
