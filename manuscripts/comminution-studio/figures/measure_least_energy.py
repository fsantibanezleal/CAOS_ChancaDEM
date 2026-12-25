#!/usr/bin/env python3
"""The least energy per kilogram that a breakage law asks for, with no machine (Section `sec:m-drawn` of the technical report).

Every sphere above a passing size breaks alone, at the energy it needs and no more; every piece under that size leaves. The laws are the package's own: the ore of the laboratory-jaw case, fitted on
the breakage forces of the paper's two coarse classes, and the gneiss of Tavares 2022, measured by impact. One tree of breaks is one sphere of the feed broken down to the passing size.

A break at more than the energy it needs makes finer pieces, so the sum over a tree could be smaller with harder blows. `--over` asks that: the same trees with every break at 1 to 3 times the energy it needs.

Reads   the installed package crushdem (0.12.0 or later: the case's ore and the stand-in rock)
Writes  data/examples/drawn-chamber/least-energy.json

Run:  python manuscripts/comminution-studio/figures/measure_least_energy.py [--trees 24]     (some minutes; numpy only)
      python manuscripts/comminution-studio/figures/measure_least_energy.py --over           (adds the harder blows to the file the first command wrote)
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[3] / "data" / "examples" / "drawn-chamber" / "least-energy.json"
FEEDS = {"63/52": (0.052, 0.063), "31.5/26.5": (0.0265, 0.0315), "16/13.2": (0.0132, 0.016)}   # the sieves of the three narrow feeds, in metres
DOWN_TO = (0.0132, 0.0075, 0.005)                                                              # passing sizes: the top size of the measured product, the closed-side setting, and finer
SIZES = (0.0575, 0.029, 0.0146, 0.010, 0.008, 0.005)                                           # where the median fracture energy of each law is stated
TREES = {"63/52": 1, "31.5/26.5": 5, "16/13.2": 20}                                              # spheres broken down per feed, times --trees: a coarse sphere has many more breaks in its tree
OVER, OVER_DOWN_TO = (1.0, 1.5, 2.0, 3.0), 0.0075                                                  # `--over`: the energy of a break over the one it needs, at the closed-side setting
SEED = 1


def one_tree(d: float, floor: float, ore, rng, api, over: float = 1.0) -> float:
    """The energy, in J, to bring one sphere of diameter `d` under `floor`, each break at `over` times the energy that sphere needs."""
    todo, joule = [d], 0.0
    while todo:
        s = todo.pop()
        if s <= floor:
            continue
        m = api["rho"] * math.pi / 6.0 * s**3
        e = over * float(api["fracture_energy_from_probability"](rng.random(), s, ore))
        joule += e * m
        todo += list(api["draw_progeny"](m, s, api["rho"], float(api["t10_of_energy"](e, s, ore)), ore.min_diameter, rng).diameters)
    return joule


def per_kg(limits: tuple[float, float], floor: float, ore, trees: int, api, over: float = 1.0) -> dict:
    """The mean over trees weighted by the mass of their sphere, and its standard error. Diameters are uniform inside the class by number, as the simulation draws them."""
    rng = np.random.default_rng(SEED)
    d = rng.uniform(*limits, trees)
    m = api["rho"] * math.pi / 6.0 * d**3
    j = np.array([one_tree(float(x), floor, ore, rng, api, over) for x in d])
    mean = float(j.sum() / m.sum())
    return {"j_kg": mean, "se_j_kg": float(np.sqrt(((j - mean * m) ** 2).sum()) / m.sum())}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--trees", type=int, default=24, help="spheres of the coarse feed broken down per law and passing size; 5 and 20 times as many of the two finer ones")
    ap.add_argument("--over", action="store_true", help="add to the file the same trees with every break at more than the energy it needs")
    a = ap.parse_args()
    import crushdem
    from crushdem.breakage.progeny import draw_progeny
    from crushdem.breakage.tavares import fracture_energy_from_probability, median_fracture_energy, t10_of_energy
    from crushdem.cases import barrios2020 as case
    from crushdem.machines.jaw import jaw_ore_barrios2020

    api = {"rho": 2700.0, "draw_progeny": draw_progeny, "fracture_energy_from_probability": fracture_energy_from_probability, "t10_of_energy": t10_of_energy}
    laws = {"breakage forces of the paper": case.paper_ore("A", min_diameter=0.004, route="fig6a")[0], "impact tests of a gneiss": jaw_ore_barrios2020(min_diameter=0.004)}
    t0, rows = time.time(), []
    if a.over:
        doc = json.loads(OUT.read_text(encoding="utf-8"))
        assert doc["package"] == f"crushdem {crushdem.__version__}", f"the file is of {doc['package']}: write it again first"
        for law, ore in laws.items():
            for feed, limits in FEEDS.items():
                for c in OVER:
                    rows.append({"law": law, "down_to_mm": 1e3 * OVER_DOWN_TO, "feed_class": feed, "over_needed": c, "trees": a.trees * TREES[feed], **per_kg(limits, OVER_DOWN_TO, ore, a.trees * TREES[feed], api, c)})
                    print(rows[-1], flush=True)
        OUT.write_text(json.dumps({**doc, "with_harder_blows": rows}, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"{OUT.name}: {len(rows)} means with harder blows, {time.time() - t0:.0f} s")
        return
    for law, ore in laws.items():
        for floor in DOWN_TO:
            for feed, limits in FEEDS.items():
                rows.append({"law": law, "down_to_mm": 1e3 * floor, "feed_class": feed, "trees": a.trees * TREES[feed], **per_kg(limits, floor, ore, a.trees * TREES[feed], api)})
                print(rows[-1], flush=True)
    median = [{"law": law, "size_mm": 1e3 * d, "j_kg": float(median_fracture_energy(d, ore))} for law, ore in laws.items() for d in SIZES]
    doc = {"package": f"crushdem {crushdem.__version__}", "seed": SEED, "smallest_sphere_mm": 4.0, "least_energy": rows, "median_fracture_energy": median}
    OUT.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{OUT.name}: {len(rows)} means, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
