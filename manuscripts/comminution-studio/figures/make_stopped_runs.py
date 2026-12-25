#!/usr/bin/env python3
"""What the waiting strokes of a stopped run do to the figures the history matching read (CAOS_ChancaDEM#212).

A run of the laboratory jaw whose batch has passed except for a rock or two locked in the chamber goes on for a fixed number of strokes
before the package calls it stalled. The failed-run rules admit it as drained with its whole-run figures, so its throughput and its net
power count those strokes. This script sets the two figures beside those read to the last stroke that passed rock (more than a thousandth
of the batch since the stroke before it, the test the package's own stall rule uses), for every drained run of the two studies and of
their seeds. It changes no result of the studies.

Reads:
  data/derived/dem/{history-match,history-match-size-law,seed-replicates}.json   which runs entered as drained, and with what ratios
  manuscripts/comminution-studio/data/drained-runs-last-passage.json             the figures of those runs; written by this script from
                                                                                 the raw records when it is called with --records

Writes:
  tex/tables/numbers-stopped-runs.tex   the macros \\sr<Quantity> the text cites
  tex/tables/tab-stopped-runs.tex       one row per drained run

Run:  python manuscripts/comminution-studio/figures/make_stopped_runs.py
      python manuscripts/comminution-studio/figures/make_stopped_runs.py --records <folder of raw records> [<folder> ...]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "data-pipeline"))

import make_tables as mt  # noqa: E402
from pipeline.dem import history_match as hm  # noqa: E402

DEM = ROOT / "data" / "derived" / "dem"
DATA = HERE.parent / "data" / "drained-runs-last-passage.json"
STUDY = {"history-match": "seven parameters", "history-match-size-law": "size law", "seed-replicates": "seeds of the size law"}
THROUGHPUT_MAX, ENERGY_MIN = 1.5, 0.5          # the held-out condition of the studies, asserted against the documents below


def drained() -> list[dict]:
    """Every run the committed documents admit as drained: its study, feed, point, seed, and the ratios they state. A run of a wave
    that the seed study reads again is listed once, under its wave."""
    out: list[dict] = []
    for name in ("history-match", "history-match-size-law"):
        d = json.loads((DEM / f"{name}.json").read_text(encoding="utf-8"))
        assert (d["thresholds"]["held_out"]["throughput_max"], d["thresholds"]["held_out"]["energy_min"]) == (THROUGHPUT_MAX, ENERGY_MIN)
        for part, held in (("calibration_waves", False), ("held_out_waves", True)):
            for w in d[part]:
                out += [{"study": name, "feed": w["feed_class"], "id": r["id"], "seed": 1, "held_out": held, "ratios": r["ratios"]}
                        for r in w["runs"] if r.get("entry") == "drained"]
    d = json.loads((DEM / "seed-replicates.json").read_text(encoding="utf-8"))
    for f in d["feeds"]:
        for p in f["points"]:
            out += [{"study": "seed-replicates", "feed": f["feed_class"], "id": p["id"], "seed": r["seed"], "held_out": f["kind"] == "held_out", "ratios": r["ratios"]}
                    for r in p["runs"] if r["emulator_entry"] == "drained" and r["origin"] == "ran"]
    return out


def from_records(folders: list[Path]) -> list[dict]:
    """The drained runs of the documents, each found among the raw records by its whole-run throughput and its feed."""
    want, found = drained(), []
    measured = {m["feed_class"]: m for m in json.loads((DEM / "history-match.json").read_text(encoding="utf-8"))["measured"]}
    for folder in folders:
        for path in sorted(folder.glob("single_particle-*.json")):
            if path.name.endswith(".wall.json"):
                continue
            r = json.loads(path.read_text(encoding="utf-8")).get("record")
            if not r:
                continue
            a = r["attempts"][r["final_attempt"]]
            if a["status"] == "complete" or not a["series"] or a["series"][-1]["passed_kg"] <= 0.0:
                continue
            s, m = a["series"], measured[a["feed_class"]]
            q = lambda j: 3600.0 * s[j]["passed_kg"] / s[j]["t_s"] / m["throughput_kg_h"]                                                # noqa: B023, E731
            p = lambda j: sum(x["swing_plate_w"] for x in s[:j + 1]) / (j + 1) / 1e3 / m["net_power_kw"]                                 # noqa: B023, E731
            hit = next((w for w in want if w["feed"] == a["feed_class"] and abs(w["ratios"]["throughput"] / q(len(s) - 1) - 1) < 1e-5), None)
            if hit is None:
                continue
            want.remove(hit)
            k = hm.last_passage(s, r["mass_requested_kg"])
            found.append({**{x: hit[x] for x in ("study", "feed", "id", "seed", "held_out")}, "strokes": len(s), "last_passage": k + 1, "held": s[-1]["n_hold"],
                          "whole_run": {"throughput": q(len(s) - 1), "net_power": p(len(s) - 1)}, "to_last_passage": {"throughput": q(k), "net_power": p(k)}})
    assert not want, f"no raw record for {[(w['study'], w['feed'], w['id'], w['seed']) for w in want]}"
    return sorted(found, key=lambda x: (list(STUDY).index(x["study"]), x["feed"], x["id"], x["seed"]))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", nargs="+", type=Path)
    args = ap.parse_args()
    if args.records:
        DATA.write_text(json.dumps({"progress_share": hm.PROGRESS_SHARE, "runs": from_records(args.records)}, indent=1) + "\n", encoding="utf-8", newline="\n")
    runs, stated = json.loads(DATA.read_text(encoding="utf-8"))["runs"], drained()
    key = lambda x: (x["study"], x["feed"], x["id"], x["seed"])                                                                          # noqa: E731
    by = {key(r): r for r in runs}
    assert set(by) == {key(w) for w in stated}, "the data file and the committed documents list different drained runs"
    rows, flips = [], 0
    for w in stated:
        r = by[key(w)]
        a, b = r["whole_run"], r["to_last_passage"]
        assert abs(a["throughput"] / w["ratios"]["throughput"] - 1) < 1e-5 and abs(a["net_power"] / w["ratios"]["net_power"] - 1) < 1e-5, key(w)
        meets = [q["throughput"] <= THROUGHPUT_MAX and q["net_power"] / q["throughput"] >= ENERGY_MIN for q in (a, b)]
        flips += int(r["held_out"] and meets[0] != meets[1])
        rows.append([STUDY[r["study"]], r["feed"], r["id"].replace("w0", "wave "), str(r["seed"]), f"{r['strokes']}", f"{r['last_passage']}", str(r["held"]),
                     f"{a['throughput']:.3f}", f"{b['throughput']:.3f}", f"{a['net_power']:.3f}", f"{b['net_power']:.3f}"])
    mt.write("tab-stopped-runs", mt.tabular("@{}L{0.17\\textwidth} l l r r r r r r r r@{}",
                                            ["Study", "Feed (mm)", "Run", "Seed", "Strokes", "Last passage", "Held", "$T$, whole", "$T$, to it", "$P$, whole", "$P$, to it"], rows))
    waited = [r for r in runs if r["strokes"] > r["last_passage"]]
    wait = sorted({r["strokes"] - r["last_passage"] for r in waited})
    low = [1 - r["whole_run"]["throughput"] / r["to_last_passage"]["throughput"] for r in waited]
    energy = lambda q: q["net_power"] / q["throughput"]                                                                                  # noqa: E731
    lead = max(waited, key=lambda r: r["to_last_passage"]["throughput"] / r["whole_run"]["throughput"])
    mac = {"srRuns": len(runs), "srWaited": len(waited), "srWait": wait[0] if len(wait) == 1 else f"{wait[0]} to {wait[-1]}",
           "srLowMin": f"{100 * min(low):.0f}", "srLowMax": f"{100 * max(low):.0f}", "srHeldOut": sum(r["held_out"] for r in runs), "srFlips": flips,
           "srEnergyMax": f"{100 * max(abs(energy(r['to_last_passage']) / energy(r['whole_run']) - 1) for r in waited):.0f}",
           "srWorstTraining": f"{max((math.log(r['to_last_passage']['throughput'] / r['whole_run']['throughput']) for r in runs if not r['held_out']), default=0.0):.2f}",
           "srLeadPoint": lead["id"], "srLeadSeed": lead["seed"], "srLeadFeed": lead["feed"], "srLeadStrokes": lead["strokes"], "srLeadWait": lead["strokes"] - lead["last_passage"]}
    mt.write("numbers-stopped-runs", "\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in mac.items()))
    print(mac)
    for r in rows:
        print("  ", " | ".join(r))


if __name__ == "__main__":
    main()
