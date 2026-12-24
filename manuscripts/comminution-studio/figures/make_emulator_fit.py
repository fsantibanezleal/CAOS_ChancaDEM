"""What the region of wave 4 of the size-law study owes to the fit of its emulators: the counts of the study's own procedure and those of a
longer climb of the same likelihood, from the committed documents, so that no number of that text is typed.

Reads
  data/derived/dem/history-match-size-law.json   the runs of the calibration waves and the parameter space
  data/derived/dem/seed-replicates.json          the spread between seeds, the counts the study's procedure gave, the point p4

Writes
  tex/tables/numbers-emulator-fit.tex            the macros \\emf...
  tex/tables/tab-emulator-fit.tex                one row per reading and procedure

The two rows of the study's procedure must be the counts of the document: the script stops when they are not.

Run:  python manuscripts/comminution-studio/figures/make_emulator_fit.py     (any working directory; numpy, matplotlib; about a minute)
"""
from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from pathlib import Path
from typing import Mapping

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "data-pipeline"))

import make_tables as mt  # noqa: E402
from pipeline.dem import history_match as hm  # noqa: E402
from pipeline.dem import hm_document as hd  # noqa: E402

STUDY = ROOT / "data" / "derived" / "dem" / "history-match-size-law.json"
SEEDS = ROOT / "data" / "derived" / "dem" / "seed-replicates.json"
WAVE = 4
POINT = "p4"                             # the confirmed setting, whose reading at the calibration feed the emulators are asked for
LONGER = {"starts": 40, "iterations": 600}
READINGS = (("as_read", "as the study read it", "Read"), ("with_spread", "with the spread between seeds", "Spread"))


def inputs(study: Mapping, seeds: Mapping) -> tuple[list[dict], hm.Space, dict[str, float], np.ndarray]:
    """The calibration waves as the matching reads them, the space, the variances between seeds at the calibration feed and p4 on the unit cube."""
    space = hm.Space(tuple(hm.Parameter(*(p[k] for k in ("name", "low", "high", "log", "released"))) for p in study["parameters"]))
    waves = []
    for wave in study["calibration_waves"]:
        runs = [{"id": r["id"], "values": r["values"], "status": r["status"], "passed_share": r["passed_share"], "emulator_entry": r["entry"],
                 "outputs": None if r["ratios"] is None else {j: math.log(r["ratios"][j]) for j in hm.OUTPUTS}} for r in wave["runs"]]
        waves.append({"wave": wave["wave"], "runs": runs, "measured": study["measured"][0]})
    at = {f["feed_class"]: f for f in seeds["feeds"]}
    v_sim = {j: at[hm.CALIBRATION_FEED]["spread"][j]["variance"] for j in hm.OUTPUTS}
    values = next(p["values"] for p in at[hd.HELD_OUT_FEEDS[0]]["points"] if p["id"] == POINT)
    return waves, space, v_sim, space.to_unit(values)[None, :]


def refit(region: hm.Region, starts: int, iterations: int) -> hm.Region:
    """The same region with its emulators and its choke screen fitted again by a longer climb; a held noise stays held."""
    again = {"starts": starts, "iterations": iterations}
    fits = {j: hm.fit_gp(e.x, e.y, noise_variance=region.v_sim.get(j), **again) for j, e in region.emulators.items()}
    return replace(region, emulators=fits, screen=hm.fit_gp(region.screen.x, region.screen.y, **again))


def noise_only(region: hm.Region, v_sim: Mapping[str, float]) -> hm.Region:
    """The study's emulators with their noise set to the measured one and their length scales left as the study fitted them."""
    fits = {}
    for j, e in region.emulators.items():
        theta = np.array(e.theta)
        theta[-1] = math.log(v_sim[j] / float(np.var(e.y)))
        fits[j] = hm.GaussianProcess(e.x, e.y, theta)
    return replace(region, emulators=fits)


def composition(space: hm.Space, u: np.ndarray) -> dict:
    """Which settings the candidates in the box are: the ends of their fracture energy scale, the median and the largest size exponent and the
    percent of them below the released exponent. None for an empty box."""
    if not len(u):
        return dict.fromkeys(("scale_low", "scale_high", "exponent_median", "exponent_high", "exponent_below"))
    at = {p.name: (p, p.to_value(u[:, i])) for i, p in enumerate(space.parameters)}
    scale, (exponent, phi) = at["fracture_energy_scale"][1], at["size_exponent"]
    return {"scale_low": float(scale.min()), "scale_high": float(scale.max()), "exponent_median": float(np.median(phi)), "exponent_high": float(phi.max()),
            "exponent_below": 100 * float((phi < exponent.released).mean())}


def counts(region: hm.Region, u: np.ndarray, where: np.ndarray, space: hm.Space) -> dict:
    keep = (region.implausibility(u) <= hm.THRESHOLD) & (region.screen.predict(u)[0] >= 0.0)
    ratios = [np.exp(region.emulators[j].predict(u)[0]) for j in hm.OUTPUTS]
    box = keep & hd.in_box(*ratios)
    return {"region": int(keep.sum()), "box": int(box.sum()), **composition(space, u[box]),
            "likelihood": region.emulators["throughput"].hyper["log_marginal_likelihood"],
            "throughput": float(np.exp(region.emulators["throughput"].predict(where)[0][0])), "net_power": float(np.exp(region.emulators["net_power"].predict(where)[0][0])),
            "implausibility": float(region.implausibility(where)[0])}


def readings(study: Mapping, seeds: Mapping, starts: int = LONGER["starts"], iterations: int = LONGER["iterations"]) -> dict:
    """The counts of both readings by both procedures, and those of the measured noise put into the study's own emulators."""
    waves, space, v_sim, where = inputs(study, seeds)
    u = np.random.default_rng(hm.CANDIDATE_SEED + WAVE).random((hm.N_CANDIDATES, space.dimension))
    out: dict = {"runs": None, "study": {}, "longer": {}}
    for key, _, _ in READINGS:
        region = hm.analyse(waves, space, WAVE, v_sim=v_sim if key == "with_spread" else None)
        out["runs"] = len(region.training_ids)
        out["study"][key] = counts(region, u, where, space)
        said = seeds["region"][key]
        if (out["study"][key]["region"], out["study"][key]["box"]) != (said["non_implausible"], said["in_box"]):
            raise ValueError(f"the study's procedure gives {out['study'][key]} and the document states {said['non_implausible']} and {said['in_box']}")
        out["longer"][key] = counts(refit(region, starts, iterations), u, where, space)
        if key == "as_read":
            swapped = noise_only(region, v_sim)
            out["noise_only"] = counts(swapped, u, where, space)["region"]
            out["noise_only_with_term"] = counts(replace(swapped, v_sim=v_sim), u, where, space)["region"]
    return out


def _count(n: int) -> str:
    return f"{n:,}".replace(",", "{,}")


def numbers(r: Mapping) -> str:
    lines = [("Runs", r["runs"]), ("Starts", LONGER["starts"]), ("Steps", LONGER["iterations"]), ("StudyStarts", hm.GP_STARTS), ("StudySteps", hm.GP_ITERATIONS),
             ("NoiseOnly", _count(r["noise_only"])), ("NoiseOnlyTerm", _count(r["noise_only_with_term"]))]
    for procedure, stem in (("study", ""), ("longer", "Longer")):
        for key, _, name in READINGS:
            c = r[procedure][key]
            lines += [(f"{stem}Region{name}", _count(c["region"])), (f"{stem}Box{name}", _count(c["box"])),
                      (f"{stem}Imp{name}", f"{c['implausibility']:.2f}"), (f"{stem}Throughput{name}", f"{c['throughput']:.2f}"),
                      (f"{stem}NetPower{name}", f"{c['net_power']:.2f}"), (f"{stem}Scale{name}", f"{c['scale_low']:.2f}"),
                      (f"{stem}Exponent{name}", f"{c['exponent_median']:.2f}"), (f"{stem}Below{name}", f"{c['exponent_below']:.0f}")]
    every = [r[procedure][key] for procedure in ("study", "longer") for key, _, _ in READINGS]
    lines += [("ScaleLowest", f"{min(c['scale_low'] for c in every):.2f}"), ("ScaleHighest", f"{max(c['scale_low'] for c in every):.2f}")]
    return "\n".join(f"\\newcommand{{\\emf{name}}}{{{value}}}" for name, value in lines)


def table(r: Mapping) -> str:
    rows = []
    for procedure, words in (("study", f"{hm.GP_STARTS} starts of {hm.GP_ITERATIONS} steps (the study)"),
                             ("longer", f"{LONGER['starts']} starts of {LONGER['iterations']} steps")):
        for key, reading, _ in READINGS:
            c = r[procedure][key]
            rows.append([words, reading, f"${c['likelihood']:.3f}$", f"${_count(c['region'])}$", f"${_count(c['box'])}$", f"${c['scale_low']:.2f}$",
                         f"${c['exponent_median']:.2f}$", f"${c['throughput']:.2f}$",
                         f"${c['implausibility']:.2f}$"])
            words = ""
    head = ["Climb of the likelihood", "Reading", r"$\ln L$, throughput", "non-implausible", "in the box", "lowest $s$", "median $\\phi$", "throughput", "implausibility"]
    return mt.tabular("@{}l l r r r r r r r@{}", head, rows, r" & & & \multicolumn{2}{c}{candidates} & \multicolumn{2}{c}{those in the box} & \multicolumn{2}{c}{" + POINT + r" at $63/52$~mm} \\"
                      r" \cmidrule(lr){4-5}\cmidrule(lr){6-7}\cmidrule(l){8-9}")


def main() -> None:
    r = readings(*(json.loads(p.read_text(encoding="utf-8")) for p in (STUDY, SEEDS)))
    mt.write("numbers-emulator-fit", numbers(r))
    mt.write("tab-emulator-fit", table(r))
    print("emulator fit: numbers and table written to", mt.OUT)


if __name__ == "__main__":
    main()
