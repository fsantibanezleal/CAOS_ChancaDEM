"""The laboratory jaw in the chamber its paper draws (CAOS_ChancaDEM#197): the stored runs of the study, which of them count, and what they say
(catalog row ``dem-drawn-chamber``, DM-080 to DM-082).

The product's cases and both history matchings use a chamber of two flat plates 20 degrees apart, because the paper prints no angle. It draws
one: plates 32 to 35 degrees apart, one of them with a knee and an arc, grooved, on a pivot behind the plate. The runs in that chamber were
made apart from the product, one set after the other, each with its rules written before its first run. This module

* reads the raw records of the sets, which stay in the data root, into one compact record of every run (``collect``);
* states which runs count and by which figures (``entry``, ``ratios``): the one place where that is decided, for the document, the report
  and the page;
* builds ``dem/drawn-chamber.json`` from the committed records and the installed package (``build``).

    python data-pipeline/run.py drawn-chamber --collect <set>=<folder> [...]     writes data/examples/drawn-chamber/runs.json
    python data-pipeline/run.py drawn-chamber [--output <root>]                  builds the document from the committed files

It runs no simulation. The least energy that the breakage law asks for comes from ``data/examples/drawn-chamber/least-energy.json``, written by
``manuscripts/comminution-studio/figures/measure_least_energy.py``."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

from ..io.formats import write_json
from . import history_match as hm
from . import hm_document as hd

SCHEMA = "chancadem.dem.drawn-chamber/v1"
DOCUMENT_REL = "dem/drawn-chamber.json"
REPO = Path(__file__).resolve().parents[3]
FOLDER = REPO / "data" / "examples" / "drawn-chamber"
RUNS_NAME, LEAST_NAME = "runs.json", "least-energy.json"
FEEDS = ("63/52", "31.5/26.5", "16/13.2")                      # coarse to fine, the order of every table
MIDDLE_MM = {"63/52": 57.5, "31.5/26.5": 29.0, "16/13.2": 14.6}   # the mean size of each feed class in the paper [mm]
SIEVES_MM = (4.0, 4.75, 6.7, 8.0, 9.5, 13.2)                   # the product of a run is kept at these sieves [mm]
GAP_SIEVES_MM = (4.75, 6.7, 9.5, 13.2)                         # and compared with the measured one at these, all measured and all resolved [mm]
T_BOX, P_BOX = (0.8, 1.25), (0.7, 1.3)                         # the acceptance box of the history matching (clause 1) [dimensionless]
LOCKED_SHARE, WAITING_SHARE = 0.03, 0.015                      # a run counts as locked with at most these shares of its batch held and outside [dimensionless]
SEEDS = 3                                                      # the runs of each feed at a fitted friction
#: the sets in the order they were made
SETS = ("published_model", "paper_friction", "friction_from_middle_feed", "friction_from_coarse_feed", "corrected")
SECOND_HALF = "account_before_correction"                      # the third set was made in two halves, the second with the energy account
LOCKED_COUNTS = ("friction_from_coarse_feed", "corrected")     # the sets whose rule counts a locked run
FITTED = (("friction_from_middle_feed", 0.32), ("friction_from_coarse_feed", 0.60), ("corrected", 0.60))   # the friction fitted by each set
ACCOUNT = ("net", "breaks", "rolling", "sliding", "damping", "returned")
KEEP = ("name", "chamber", "friction_ore_steel", "rolling_law", "feed", "breakage_law", "contact", "min_diameter_m", "throw_m", "open_side_mm")   # of the settings
FLAT_NIP_DEG, FLAT_HEIGHT_MM, FLAT_TURN_RAD = 20.0, 226.7, 0.04378   # the chamber of two flat plates: the package's assumption


# ------------------------------------------------------------------------------------------------------------------------
# the records
# ------------------------------------------------------------------------------------------------------------------------
def _figures(series: Sequence[Mapping[str, Any]], k: int, measured: Any) -> dict:
    kg, t = series[k]["passed_kg"], series[k]["t_s"]
    q, p = 3600.0 * kg / t, sum(s["swing_plate_w"] for s in series[:k + 1]) / (k + 1) / 1e3
    return {"stroke": k + 1, "throughput_kg_h": q, "net_power_kw": p, "T": q / measured.throughput_kg_h, "P": p / measured.net_power_kw}


def _account(energy: Mapping[str, Any], passed_kg: float) -> dict:
    """The energy account of a run per kilogram passed [J/kg], and what does not close over the net work of the plates [dimensionless]."""
    def both(name: str) -> float:
        return energy[name]["spheres"] + energy[name]["walls"]
    net = energy["walls_j"]["given"] + energy["walls_j"]["returned"]
    parts = {"net": net, "breaks": energy["breakage_j"]["elastic"], "rolling": both("rolling_j"), "sliding_plates": energy["tangential_j"]["walls"], "sliding_spheres": energy["tangential_j"]["spheres"],
             "damping": both("normal_damping_j"), "returned": -energy["walls_j"]["returned"]}
    return {**{k: v / passed_kg for k, v in parts.items()}, "closure": abs(energy["residual_j"]) / net}


def _product(product: Mapping[str, Any] | None) -> dict | None:
    import numpy as np

    if not product or not product.get("sizes_m"):
        return None
    size, cum = np.array(product["sizes_m"]) * 1e3, np.array(product["cum_mass_passing"]) / product["cum_mass_passing"][-1] * 100
    rising = np.maximum.accumulate(cum) + 1e-9 * np.arange(len(cum))
    return {"P80_mm": float(np.interp(80, rising, size)), "passing": {f"{z:g}": float(np.interp(z, size, cum)) for z in SIEVES_MM}}


def compact(record: Mapping[str, Any], name: str, file: str, wall_s: float | None, measured: Any) -> dict | None:
    """One stored run as the study keeps it, over the whole run and to its last passage; None for a run that made no stroke."""
    x = record["attempts"][record["final_attempt"]]
    series, settings, batch = x["series"], x["settings"], record["mass_requested_kg"]
    if not series:
        return None
    end = series[-1]
    passed = end["passed_kg"]
    return {"set": name, "file": file, "feed_class": x["feed_class"], "seed": record["seed"], "status": x["status"], "strokes": x["strokes"], "held": end["n_hold"], "held_kg": end["hold_up_kg"],
            "waiting_kg": end["pending_kg"], "passed_kg": passed, "batch_kg": batch, "max_overlap": x["max_overlap_reached"], "overlap_limit": x["max_overlap_fraction"], "breaks": x["breakage"]["n_events"],
            "refused": x["breakage"]["n_deferred_placement"] + x["breakage"]["n_deferred_cap"], "settings": {n: settings.get(n) for n in KEEP}, "wall_h": None if wall_s is None else wall_s / 3600, "steps": x["steps"],
            "reading": {"whole": _figures(series, len(series) - 1, measured), "last_passage": _figures(series, hm.last_passage(series, batch), measured)}, "product": _product(x["product"]),
            "energy_j_kg": _account(x["energy"], passed) if x.get("energy") and passed > 0 else None}


def collect(folders: Sequence[tuple[str, Path]], measured_for=hm.package_measured) -> list[dict]:
    """The compact record of every stored run of the folders, in the order of the sets given. ``ValueError`` for a set of another name or a
    folder without a run."""
    out = []
    for name, folder in folders:
        if name not in (*SETS, SECOND_HALF):
            raise ValueError(f"{name!r} is not a set of the study: {', '.join((*SETS, SECOND_HALF))}")
        files = [f for f in sorted(Path(folder).glob("single_particle-*.json")) if not f.name.endswith(".wall.json")]
        if not files:
            raise ValueError(f"no stored run in the folder of {name}")
        for f in files:
            record = json.loads(f.read_text(encoding="utf-8"))["record"]
            wall = f.with_name(f.name[:-len(".json")] + ".wall.json")
            wall_s = json.loads(wall.read_text(encoding="utf-8"))["wall_s"] if wall.is_file() else None
            row = compact(record, name, f.name, wall_s, measured_for(record["attempts"][record["final_attempt"]]["feed_class"]))
            if row is not None:
                out.append(row)
    return out


def load(path: Path | None = None) -> list[dict]:
    """The runs of the committed record. The third set was made in two halves, the second with the energy account: its runs join the set, and a
    run made in both halves is kept once."""
    runs = json.loads((path or FOLDER / RUNS_NAME).read_text(encoding="utf-8"))
    first = {_same(r) for r in runs if r["set"] == "friction_from_coarse_feed"}
    return [{**r, "set": "friction_from_coarse_feed"} if r["set"] == SECOND_HALF else r for r in runs if not (r["set"] == SECOND_HALF and _same(r) in first)]


# ------------------------------------------------------------------------------------------------------------------------
# which runs count, and by which figures
# ------------------------------------------------------------------------------------------------------------------------
def friction(run: Mapping[str, Any]) -> float:
    """Between ore and plate; the paper's Table 4 where the settings leave it unset."""
    mu = run["settings"].get("friction_ore_steel")
    return 0.20 if mu is None else float(mu)


def law(run: Mapping[str, Any]) -> str:
    return "force_threshold_set" if run["settings"].get("breakage_law") == "force_threshold_set" else "energy"


def plates(run: Mapping[str, Any]) -> str:
    return {"drawn": "grooved", "drawn_smooth": "smooth"}.get(run["settings"].get("chamber") or "", "flat")


def _same(run: Mapping[str, Any]) -> tuple:
    return run["feed_class"], run["seed"], friction(run)


def entry(run: Mapping[str, Any]) -> str | None:
    """How a run counts, or None: ``complete``; ``drained``, it stopped after nearly the whole batch had passed; ``locked``, from the third set on,
    it stopped with the whole batch in and a rock or a few held."""
    batch = run["batch_kg"]
    if run["status"] == "complete":
        return "complete"
    if run["status"] != "stalled":
        return None
    if run["passed_kg"] >= hm.DRAINED_SHARE * batch:
        return "drained"
    locked = run["held_kg"] <= LOCKED_SHARE * batch and run["waiting_kg"] <= WAITING_SHARE * batch
    return "locked" if run["set"] in LOCKED_COUNTS and locked else None


def ended(run: Mapping[str, Any]) -> str:
    return entry(run) or ("overlap limit" if run["status"] == "overlap_error" else "choked")


def ratios(run: Mapping[str, Any]) -> dict | None:
    """Throughput and net power over the measured ones: of the whole run when it completed, to its last passage when it stopped and counts."""
    how = entry(run)
    return None if how is None else run["reading"]["whole" if how == "complete" else "last_passage"]


def gmean(x: Sequence[float]) -> float:
    return math.exp(sum(math.log(v) for v in x) / len(x))


def inside(t: float, p: float) -> bool:
    return T_BOX[0] <= t <= T_BOX[1] and P_BOX[0] <= p <= P_BOX[1]


def measured() -> dict[str, dict]:
    """The measured throughput, net power, energy per kilogram, P80 and passing of each feed, from the package's reading of the paper."""
    import numpy as np
    from crushdem.cases import barrios2020 as case

    out = {}
    for f in FEEDS:
        m = case.measured(f)
        size, passing = np.array(m.product["sizes_mm"], float), np.array(m.product["passing_pct"], float)
        out[f] = {"T": m.throughput_kg_h, "P": m.net_power_kw, "E": 3.6e6 * m.net_power_kw / m.throughput_kg_h, "P80": float(np.interp(80.0, passing, size)),
                  "passing": {s: float(np.interp(s, size, passing)) for s in GAP_SIEVES_MM}}
    return out


def largest_gap(run: Mapping[str, Any], of: Mapping[str, dict]) -> float:
    """The largest distance, with its sign, between the product of a run and the measured one over the compared sieves [percentage points]."""
    return max((run["product"]["passing"][f"{s:g}"] - of[run["feed_class"]]["passing"][s] for s in GAP_SIEVES_MM), key=abs)


def means(runs: Sequence[Mapping[str, Any]], of: Mapping[str, dict]) -> list[dict]:
    """Per fitted friction and feed, over the runs of the energy law that count: geometric means of the ratios, the mean P80 and passing."""
    out = []
    for name, mu in FITTED:
        for f in FEEDS:
            mine = [r for r in runs if r["set"] == name and r["feed_class"] == f and law(r) == "energy" and abs(friction(r) - mu) < 1e-9]
            q = [(r, ratios(r)) for r in mine if entry(r)]
            row: dict[str, Any] = {"set": name, "mu": mu, "feed": f, "runs": len(mine), "counted": len(q)}
            if q:
                row.update(T=gmean([x["T"] for _, x in q]), P=gmean([x["P"] for _, x in q]), T_whole=gmean([r["reading"]["whole"]["T"] for r, _ in q]), P_whole=gmean([r["reading"]["whole"]["P"] for r, _ in q]),
                           P80=sum(r["product"]["P80_mm"] for r, _ in q) / len(q), gap=max((largest_gap(r, of) for r, _ in q), key=abs),
                           passing={f"{s:g}": sum(r["product"]["passing"][f"{s:g}"] for r, _ in q) / len(q) for s in SIEVES_MM})
                row["inside"] = inside(row["T"], row["P"])
            out.append(row)
    return out


def result(rows: Sequence[Mapping[str, Any]]) -> str:
    """Of the three feeds at one fitted friction: ``inside`` when every mean lies in the box, ``pending`` when a feed has fewer runs than the design
    asks and nothing has failed yet, else ``outside``. A feed whose runs were all made and none counts fails."""
    if any(("T" in r and not r["inside"] and r["counted"] == SEEDS) or (r["runs"] >= SEEDS and not r["counted"]) for r in rows):
        return "outside"
    return "pending" if any(r["runs"] < SEEDS for r in rows) else "inside" if all(r.get("inside") for r in rows) else "outside"


def energies(runs: Sequence[Mapping[str, Any]]) -> dict[str, dict]:
    """Per feed, the mean over the corrected runs that count, at the fitted friction, of each part of the account [J/kg passed]."""
    out = {}
    for f in FEEDS:
        mine = [r["energy_j_kg"] for r in runs if r["set"] == "corrected" and r["feed_class"] == f and entry(r) and abs(friction(r) - FITTED[-1][1]) < 1e-9 and r["energy_j_kg"]]
        if mine:
            mine = [{**e, "sliding": e["sliding_plates"] + e["sliding_spheres"]} for e in mine]
            out[f] = {"n": len(mine), "closure": max(e["closure"] for e in mine), **{k: sum(e[k] for e in mine) / len(mine) for k in ACCOUNT}}
    return out


# ------------------------------------------------------------------------------------------------------------------------
# the two chambers
# ------------------------------------------------------------------------------------------------------------------------
def geometry() -> dict:
    """The drawn machine as the package builds it, and what follows from it for a smooth sphere between the plates."""
    import numpy as np
    from crushdem.machines import jaw_drawn as j

    m = {k: v for k, (v, _) in j.DRAWN.items()}
    p = j._place(0.0075, 0.010)
    machine = j.jaw_barrios2020_drawn()
    prov = {row[0]: row[1] for row in machine.provenance}
    lean = m["fixed_lean_deg"]
    a_open = lean + m["swing_lean_deg"]
    a_closed = a_open + math.degrees(p["angle"])

    def hold(deg: float) -> float:
        return math.tan(math.radians(deg) / 2)

    pitch = j.PLATE_WIDTH / j.GROOVES
    ridge = math.sqrt(1 - (pitch / 0.057) ** 2)                 # cos of the angle at which a sphere of 57 mm meets the two ridges
    knee, radius = p["knee"], m["arc_radius_m"]                 # the swing plate as a line of points, open: its face down to the knee, then the arc
    tilt, span = math.radians(m["swing_lean_deg"]), math.radians(m["arc_span_deg"])
    face = np.linspace(1, 0, 200)[:, None] * m["swing_face_m"] * np.array([math.sin(tilt), math.cos(tilt)]) + knee
    turn = np.linspace(0, span, 400)
    arc = np.stack([knee[0] + radius * (1 - np.cos(turn)), knee[1] - radius * np.sin(turn)], axis=1)
    line = np.concatenate([face, arc[1:]])
    shut = j._turn(line, p["pivot"], -p["angle"])
    slope = math.tan(math.radians(lean))

    def horizontal(q: Any) -> float:
        return float((q[:, 0] + slope * q[:, 1]).min())

    return {"m": m, "p": p, "line": line, "shut": shut, "slope": slope, "open_deg": a_open, "closed_deg": a_closed, "hold_open": hold(a_open), "hold_closed": hold(a_closed), "hold_flat": hold(FLAT_NIP_DEG),
            "groove_open": ridge * hold(a_open), "groove_closed": ridge * hold(a_closed), "horizontal_open": 1e3 * horizontal(line), "horizontal_closed": 1e3 * horizontal(shut),
            "feed_mm": 1e3 * float(prov["top_gap_m"]), "height_mm": 1e3 * p["height"], "turn_deg": math.degrees(p["angle"]), "gap_open": 1e3 * p["gap_open"], "gap_closed": 1e3 * p["gap_closed"],
            "lift_knee": 1e3 * float(shut[199, 1] - line[199, 1]), "across_knee": 1e3 * float(line[199, 0] - shut[199, 0]), "faces": sum(len(w.faces) for w in machine.walls if hasattr(w, "faces"))}


def outlines(g: Mapping[str, Any]) -> dict[str, dict[str, list[list[float]]]]:
    """The section of both chambers [mm]: the fixed plate and the swing plate, open and closed, as lines of points from the top down."""
    import numpy as np

    tilt = math.radians(FLAT_NIP_DEG)
    closed = np.array([[7.5 + FLAT_HEIGHT_MM * math.tan(tilt), FLAT_HEIGHT_MM], [7.5, 0.0]])
    c, s = math.cos(FLAT_TURN_RAD), math.sin(FLAT_TURN_RAD)
    opened = closed[0] + (closed - closed[0]) @ np.array([[c, s], [-s, c]])
    pick = [0, 199, *range(199 + 33, 598, 33), 598]             # the top, the knee and twelve steps of the arc

    def rows(q: Any) -> list[list[float]]:
        return [[round(float(x), 3), round(float(z), 3)] for x, z in q]

    return {"flat": {"fixed": [[0.0, FLAT_HEIGHT_MM], [0.0, 0.0]], "swing_open": rows(opened), "swing_closed": rows(closed)},
            "drawn": {"fixed": rows([(-g["slope"] * g["height_mm"], g["height_mm"]), (0.0, 0.0)]), "swing_open": rows(1e3 * g["line"][pick]), "swing_closed": rows(1e3 * g["shut"][pick])}}


def resting(g: Mapping[str, Any], d_mm: float) -> dict:
    """Where a smooth sphere of ``d_mm`` coming down between the open plates first touches both: the angle between them there [degrees], the friction
    that holds it, and its centre [mm]."""
    import numpy as np

    r, line, lean = d_mm / 2, 1e3 * g["line"], math.atan(g["slope"])
    along, normal = np.array([-math.sin(lean), math.cos(lean)]), np.array([math.cos(lean), math.sin(lean)])
    fine = np.concatenate([np.linspace(p, q, 6, endpoint=False) for p, q in zip(line[:-1], line[1:])] + [line[-1:]])
    centres = np.arange(0.0, g["height_mm"] * 1.05, 0.05)[:, None] * along + r * normal
    clear = np.array([np.linalg.norm(fine - c, axis=1).min() - r for c in centres])
    k = int(np.nonzero(clear < 0)[0].max()) + 1                 # the last place, from above, where it is still free
    q = fine[np.linalg.norm(fine - centres[k], axis=1).argmin()]
    to_swing = (q - centres[k]) / np.linalg.norm(q - centres[k])
    angle = math.degrees(math.pi - math.acos(float(np.clip(to_swing @ -normal, -1, 1))))
    return {"angle_deg": angle, "holding_friction": math.tan(math.radians(angle) / 2), "x_mm": float(centres[k][0]), "z_mm": float(centres[k][1])}


# ------------------------------------------------------------------------------------------------------------------------
# the document
# ------------------------------------------------------------------------------------------------------------------------
def _run(r: Mapping[str, Any]) -> dict:
    q, whole = ratios(r), r["reading"]["whole"]
    e = r["energy_j_kg"]
    return {"set": r["set"], "feed_class": r["feed_class"], "seed": r["seed"], "case": r["settings"]["name"], "plates": plates(r), "breakage": law(r), "friction": friction(r), "throw_mm": 1e3 * r["settings"]["throw_m"],
            "status": r["status"], "entry": entry(r), "strokes": r["strokes"], "last_passage": r["reading"]["last_passage"]["stroke"], "held": r["held"], "held_kg": r["held_kg"], "waiting_kg": r["waiting_kg"],
            "batch_kg": r["batch_kg"], "ratios": None if q is None else {"throughput": q["T"], "net_power": q["P"], "energy": q["P"] / q["T"]},
            "ratios_whole_run": {"throughput": whole["T"], "net_power": whole["P"]}, "p80_mm": r["product"]["P80_mm"] if r["product"] else None, "passing": r["product"]["passing"] if r["product"] else None,
            "account_j_kg": None if e is None else {**{k: e[k] for k in ACCOUNT if k != "sliding"}, "sliding": e["sliding_plates"] + e["sliding_spheres"], "closure": e["closure"]}}


def build(version: str, folder: Path | None = None) -> dict:
    """The document for the product ``version`` from the committed files and the installed package. ``FileNotFoundError`` when a file is absent."""
    import crushdem

    folder = folder or FOLDER
    runs, least = load(folder / RUNS_NAME), json.loads((folder / LEAST_NAME).read_text(encoding="utf-8"))
    of, g = measured(), geometry()
    rows, account = means(runs, of), energies(runs)
    doc = {
        "schema": SCHEMA, "engine_version": version, "crushdem": crushdem.__version__,
        "source": "Barrios et al. 2020, https://doi.org/10.3390/min10080717: the chamber measured on its Figs. 3, 8b and 9, the measurements as the package reads them",
        "rules": {"box": {"throughput": list(T_BOX), "net_power": list(P_BOX)}, "drained_share": hm.DRAINED_SHARE, "locked_share": LOCKED_SHARE, "waiting_share": WAITING_SHARE, "progress_share": hm.PROGRESS_SHARE,
                  "seeds": SEEDS},
        "chamber": {"open_deg": g["open_deg"], "closed_deg": g["closed_deg"], "flat_deg": FLAT_NIP_DEG, "height_mm": g["height_mm"], "turn_deg": g["turn_deg"], "largest_sphere_open_mm": g["gap_open"],
                    "largest_sphere_closed_mm": g["gap_closed"], "outlines_mm": outlines(g), "resting": [{"feed_class": f, "diameter_mm": MIDDLE_MM[f], **resting(g, MIDDLE_MM[f])} for f in FEEDS]},
        "measured": [{"feed_class": f, "throughput_kg_h": of[f]["T"], "net_power_kw": of[f]["P"], "energy_j_kg": of[f]["E"], "p80_mm": of[f]["P80"]} for f in FEEDS],
        "runs": [_run(r) for r in sorted(runs, key=lambda r: (SETS.index(r["set"]), law(r), FEEDS.index(r["feed_class"]), plates(r), friction(r), r["settings"]["name"], r["seed"], r["overlap_limit"], r["file"]))],
        "fitted": [{"set": name, "friction": mu, "result": result([r for r in rows if r["set"] == name]),
                    "feeds": [{"feed_class": r["feed"], "runs": r["runs"], "counted": r["counted"], "ratios": {"throughput": r["T"], "net_power": r["P"], "energy": r["P"] / r["T"]} if "T" in r else None,
                               "p80_mm": r.get("P80"), "largest_gap_points": r.get("gap"), "inside": r.get("inside")} for r in rows if r["set"] == name]} for name, mu in FITTED],
        "account": [{"feed_class": f, "runs": v["n"], "closure": v["closure"], **{k: v[k] for k in ACCOUNT}} for f, v in account.items()],
        "least_energy": {"package": least["package"], "rows": least["least_energy"], "median_fracture_energy": least["median_fracture_energy"]},
    }
    hd.check_no_local_path(doc)
    return doc


def write(doc: dict, root: str | Path) -> Path:
    """Write the document to ``<root>/dem/drawn-chamber.json`` (compact JSON; a number that is not finite is refused)."""
    json.dumps(doc, allow_nan=False)
    path = Path(root) / DOCUMENT_REL
    write_json(path, doc)
    return path


def main(argv: Sequence[str] | None = None) -> int:
    """``run.py drawn-chamber [--output <root>]`` builds the document from the committed files (3 and nothing written when one is absent);
    ``run.py drawn-chamber --collect <set>=<folder> [...]`` writes the committed record of the runs from their raw records."""
    from .. import __version__
    from ..pipeline import PipelinePaths, refresh_files, write_readiness

    ap = argparse.ArgumentParser(prog="run.py drawn-chamber", description=__doc__.split("\n\n")[0])
    ap.add_argument("--output", type=Path, help="the root the document is written under (default data/derived of the repository)")
    ap.add_argument("--collect", nargs="+", metavar="SET=FOLDER", help="write the record of the runs from the folders of their raw records")
    args = ap.parse_args(argv)
    if args.collect:
        if args.output:
            ap.error("--output goes with the document, not with --collect")
        try:
            runs = collect([(name, Path(folder)) for name, _, folder in (a.partition("=") for a in args.collect)])
        except ValueError as exc:
            raise SystemExit(f"drawn-chamber: {exc}") from exc
        hd.check_no_local_path(runs)
        FOLDER.mkdir(parents=True, exist_ok=True)
        (FOLDER / RUNS_NAME).write_text(json.dumps(runs, indent=1, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
        print(f"drawn-chamber: {len(runs)} runs in {len(args.collect)} sets -> {FOLDER / RUNS_NAME}")
        return 0
    try:
        doc = build(__version__)
    except FileNotFoundError as exc:
        print(f"drawn-chamber: {exc.filename} is absent: nothing written", file=sys.stderr)
        return 3
    paths = PipelinePaths.from_output(args.output)
    path = write(doc, paths.root)
    if (paths.manifests / "index.json").is_file():
        refresh_files(paths)
        write_readiness(paths)
    counted = sum(r["entry"] is not None for r in doc["runs"])
    print(f"drawn-chamber: {counted} of {len(doc['runs'])} runs count; " + ", ".join(f"friction {x['friction']:g} {x['result']}" for x in doc["fitted"]) + f" -> {path}")
    return 0
