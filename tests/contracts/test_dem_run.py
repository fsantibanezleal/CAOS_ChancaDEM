"""Catalog row dem-run 4.0.0 (producer side and swap): the document of the discrete element runs of the laboratory jaw crusher,
``data/derived/dem/jaw-lab.json``, and the replay file of each point. The same assertions run on the provider tree
(``docs/contracts/fixtures/data/derived/dem/``, the released document copied), on the committed bake when present, and on a document
built here from records in the package's own shape (``built sample``: the builder of the stage on nine records made without a
simulation, so the rules are tested on the new shape before the real bake exists). The simulation is never run here (DM-018): these
tests read documents; the stage's own tests are ``tests/test_dem_stage.py``.

The rules a schema cannot state: every verdict follows its band; a verdict is ``not compared`` exactly when its basis says so; the third
case's throughput is ``imposed`` when its run gives a value and its chamber kept up with the rate it was given, ``held_back`` when it did
not, and nothing else is; every run states what left over the walls and, fed at a rate, the ratio of the throughput to it; each verdict says whether its quantity is held out;
every simulation block states the feed its run used; the population-balance block is the laboratory-jaw module at the point's operating
values; the model of each case is what the installed package returns for its settings; the limits are the five coded items, each with
its source; the replay file is the file the document names, by its byte count and sha256 digest.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import pytest

import contract_schemas as cs

DOC_REL = "dem/jaw-lab.json"
BUILT = "built sample"
ROOTS = {"committed bake": cs.DERIVED_ROOTS["bake"], "provider tree": cs.DERIVED_ROOTS["fixture"], BUILT: Path("/no-such-root-the-sample-is-built-in-memory")}
POINT_IDS = ["63-52", "31.5-26.5", "16-13.2"]
PRODUCT, SECOND, THIRD = "single_particle_spring", "open_side_from_product_spring", "fed_at_measured_rate_spring"
PAIRS = ("simulation_vs_measured", "second_case_vs_measured", "third_case_vs_measured", "population_balance_vs_measured",
         "population_balance_vs_simulation")
SIM_PAIRS = {"simulation_vs_measured": "simulation", "second_case_vs_measured": "second_case",
             "third_case_vs_measured": "third_case"}      # the pairs that rest on a particle run, and its block
CASE_BLOCKS = ((PRODUCT, "simulation"), (SECOND, "second_case"), (THIRD, "third_case"))
QUANTITIES = ("throughput", "net_power", "reduction_ratio")
LIMIT_CODES = ("feed_protocol_not_stated", "plates_toothed_modelled_flat", "throw_reference_not_stated", "nip_angle_assumed", "spheres")
# the laboratory-jaw module's values at the three points, recomputed for 2.0.0 with the ore of the product's case (the contact of the paper's
# Fig. 6a): throughput kg/h, P80 mm, reduction ratio. The values of 1.1.1 (the ore of the paper's Table 3 contact) were
# 547.0, 5.88, 10.41 at 63-52; 826.2, 6.99, 4.39 at 31.5-26.5; 876.7, 10.34, 1.50 at 16-13.2: only the ore's energies moved them.
REVIEWED = {"63-52": (547.0, 5.80, 10.56), "31.5-26.5": (826.2, 5.81, 5.28), "16-13.2": (876.7, 9.50, 1.64)}
ROUNDING = 2e-5   # six significant digits: the relative error a rounded document can show


def built_sample() -> dict:
    """The builder of the stage on nine records made without a simulation (``tests/test_dem_stage.py``)."""
    if importlib.util.find_spec("crushdem") is None:
        pytest.skip("crushdem is not installed: the sample is built through the package's own settings")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from test_dem_stage import fake_document

    return fake_document()


def load(label: str) -> tuple[Path, dict]:
    if label == BUILT:
        return ROOTS[label], built_sample()
    root = ROOTS[label]
    path = root / DOC_REL
    if not path.is_file():
        if label == "provider tree":
            pytest.fail(f"missing {path}: the provider tree copies the released document (run.py fixtures)")
        pytest.skip(f"{path} is absent: the committed bake holds no particle-simulation document (readiness says missing)")
    return root, cs.load_json(path)


@pytest.fixture(params=list(ROOTS))
def doc_root(request):
    return load(request.param)


def point(doc: dict, pid: str) -> dict:
    return next(p for p in doc["points"] if p["id"] == pid)


def verdict_errors(doc: dict) -> list[str]:
    """Every verdict against its band and its basis, against the values of the blocks it compares, and against what the document says is
    held out."""
    out: list[str] = []
    bands = {"throughput": doc["bands"]["throughput_relative"], "net_power": doc["bands"]["net_power_relative"],
             "reduction_ratio": doc["bands"]["reduction_ratio_relative"]}
    informed = doc["second_case"]["informed"]
    imposed = doc["third_case"]["imposed"]
    for p in doc["points"]:
        s, s2, s3, pb, m = p["simulation"], p["second_case"], p["third_case"], p["population_balance"], p["measured"]
        values = {
            "simulation_vs_measured": {"throughput": (s["throughput_kg_h"], m["throughput_kg_h"]["value"]),
                                       "net_power": (s["net_power_kw"], m["net_power_kw"]["value"]),
                                       "reduction_ratio": (s["reduction_ratio"], m["reduction_ratio"])},
            "second_case_vs_measured": {"throughput": (s2["throughput_kg_h"], m["throughput_kg_h"]["value"]),
                                        "net_power": (s2["net_power_kw"], m["net_power_kw"]["value"]),
                                        "reduction_ratio": (s2["reduction_ratio"], m["reduction_ratio"])},
            "third_case_vs_measured": {"throughput": (s3["throughput_kg_h"], m["throughput_kg_h"]["value"]),
                                       "net_power": (s3["net_power_kw"], m["net_power_kw"]["value"]),
                                       "reduction_ratio": (s3["reduction_ratio"], m["reduction_ratio"])},
            "population_balance_vs_measured": {"throughput": (pb["throughput_kg_h"], m["throughput_kg_h"]["value"]),
                                               "net_power": (None, m["net_power_kw"]["value"]),
                                               "reduction_ratio": (pb["reduction_ratio"], m["reduction_ratio"])},
            "population_balance_vs_simulation": {"throughput": (pb["throughput_kg_h"], s["throughput_kg_h"]),
                                                 "net_power": (None, s["net_power_kw"]),
                                                 "reduction_ratio": (pb["reduction_ratio"], s["reduction_ratio"])},
        }
        for pair in PAIRS:
            block = p[SIM_PAIRS.get(pair, "simulation")]
            for q in QUANTITIES:
                v, where = p["verdicts"][pair][q], f"{p['id']} {pair} {q}"
                first, second = values[pair][q]
                if v["band"] != bands[q]:
                    out.append(f"{where}: band {v['band']} is not the document's {bands[q]}")
                if v["held_out"] is not (not ((pair == "second_case_vs_measured" and q in informed) or (pair == "third_case_vs_measured" and q in imposed))):
                    out.append(f"{where}: held_out {v['held_out']!r} does not follow what the second case is informed by and the third case's feed sets")
                is_imposed = pair == "third_case_vs_measured" and q in imposed
                if v["verdict"] in ("imposed", "held_back") or v["basis"] in ("feed_rate_imposed", "feed_rate_held_back"):
                    if not is_imposed:
                        out.append(f"{where}: {v['verdict']} outside the third case's throughput")
                        continue
                    expected = ("imposed", "feed_rate_imposed") if block["kept_up"] is True else ("held_back", "feed_rate_held_back")
                    if block["kept_up"] is None or (v["verdict"], v["basis"]) != expected:
                        out.append(f"{where}: {v['verdict']} with basis {v['basis']} where the run's kept_up is {block['kept_up']!r}")
                    if (v["resolved"], v["edge_distance_se"]) != (None, None):
                        out.append(f"{where}: an imposed verdict with {v['resolved']}, {v['edge_distance_se']}")
                    if (v["first"], v["second"]) != (first, second) or v["first"] is None or v["second"] is None:
                        out.append(f"{where}: first and second are not the values of the blocks ({first}, {second})")
                    elif abs((v["first"] - v["second"]) / v["second"] - v["relative_error"]) > 1e-4:
                        out.append(f"{where}: relative_error {v['relative_error']} is not that of its values")
                    continue
                if is_imposed and v["verdict"] != "not compared":
                    out.append(f"{where}: the third case's throughput is set by its feed and must be imposed, not {v['verdict']}")
                if v["basis"] is not None:
                    if v["verdict"] != "not compared" or v["relative_error"] is not None or v["resolved"] is not None or v["edge_distance_se"] is not None:
                        out.append(f"{where}: basis {v['basis']} but the verdict is {v['verdict']} with a number")
                    if v["first"] is not None and v["second"] is not None:
                        out.append(f"{where}: not compared although both values are present")
                    if q == "net_power" and pair not in SIM_PAIRS and v["basis"] != "no_work_index":
                        out.append(f"{where}: a population-balance power verdict must say no_work_index, not {v['basis']}")
                    if pair not in SIM_PAIRS and q == "net_power" and v["first"] is not None:
                        out.append(f"{where}: the population balance states no power")
                    if v["basis"] == "run_incomplete" and block["status"] == "complete":
                        out.append(f"{where}: run_incomplete for a complete run")
                    continue
                if v["verdict"] not in ("met", "not met") or v["first"] is None or v["second"] is None:
                    out.append(f"{where}: no basis but not a verdict of two values")
                    continue
                if (v["first"], v["second"]) != (first, second):
                    out.append(f"{where}: first and second are not the values of the blocks ({first}, {second})")
                rel = (v["first"] - v["second"]) / v["second"]
                if abs(rel - v["relative_error"]) > 1e-4 * max(1.0, abs(rel)):
                    out.append(f"{where}: relative_error {v['relative_error']} is not {rel}")
                if abs(abs(rel) - v["band"]) > 1e-4 and v["verdict"] != ("met" if abs(rel) <= v["band"] else "not met"):
                    out.append(f"{where}: {v['verdict']} against |{rel:.4f}| and band {v['band']}")
                window_based = pair in SIM_PAIRS and q in ("throughput", "net_power")
                if window_based != isinstance(v["resolved"], bool) or (window_based and v["edge_distance_se"] is None):
                    out.append(f"{where}: resolved {v['resolved']!r} and edge {v['edge_distance_se']!r} do not match a window-based verdict")
            if block["status"] != "complete" and pair != "population_balance_vs_measured":
                for q in QUANTITIES:
                    if p["verdicts"][pair][q]["verdict"] != "not compared":
                        out.append(f"{p['id']} {pair} {q}: a verdict rests on a run that did not complete")
    return out


def escape_errors(doc: dict) -> list[str]:
    """DM-032, DM-033: every block and every attempt states the spheres and the mass that left outside the discharge opening (counts and
    masses never null, the block's those of its final attempt); a block states the ratio of its throughput to the rate its feed released
    the batch at, and whether the chamber kept up (at least 1 minus the throughput band), null where there is no rate or no window."""
    out: list[str] = []
    band = doc["bands"]["throughput_relative"]
    for p in doc["points"]:
        for _, name in CASE_BLOCKS:
            b, where = p[name], f"{p['id']} {name}"
            for item, label in [(b, "block")] + [(a, f"attempt {i + 1}") for i, a in enumerate(b["attempts"])]:
                if not isinstance(item["escaped_spheres"], int) or isinstance(item["escaped_spheres"], bool) or item["escaped_spheres"] < 0:
                    out.append(f"{where} {label}: escaped_spheres {item['escaped_spheres']!r} is not a count")
                if not isinstance(item["escaped_kg"], (int, float)) or item["escaped_kg"] < 0 or (item["escaped_spheres"] == 0 and item["escaped_kg"] != 0):
                    out.append(f"{where} {label}: escaped_kg {item['escaped_kg']!r} does not follow the count {item['escaped_spheres']}")
            if (b["escaped_spheres"], b["escaped_kg"]) != (b["attempts"][-1]["escaped_spheres"], b["attempts"][-1]["escaped_kg"]):
                out.append(f"{where}: the block's escapes are not those of its final attempt")
            rate, throughput = b["feed"]["rate_kg_h"], b["throughput_kg_h"]
            if rate is None or throughput is None:
                if (b["rate_ratio"], b["kept_up"]) != (None, None):
                    out.append(f"{where}: a ratio {b['rate_ratio']!r} and kept_up {b['kept_up']!r} without a rate or a window")
                continue
            if b["rate_ratio"] is None or abs(b["rate_ratio"] - throughput / rate) > 1e-4 * max(1.0, abs(throughput / rate)):
                out.append(f"{where}: rate_ratio {b['rate_ratio']!r} is not the throughput over the rate {throughput / rate}")
            elif b["kept_up"] is not (b["rate_ratio"] >= 1.0 - band) and abs(b["rate_ratio"] - (1.0 - band)) > 1e-4:
                out.append(f"{where}: kept_up {b['kept_up']!r} for a ratio of {b['rate_ratio']}")
    return out


def runs_that_stopped(doc: dict) -> list[str]:
    """The runs of any case whose final attempt did not complete, named <package settings>/<point id>, sorted."""
    return sorted(f"{name}/{p['id']}" for p in doc["points"] for name, block in CASE_BLOCKS if p[block]["status"] != "complete")


def incomplete_errors(doc: dict) -> list[str]:
    """DM-003: a run of any case that did not complete states no window statistic, and the document names it by case and point and
    says ``partial``."""
    out: list[str] = []
    stopped = runs_that_stopped(doc)
    if doc["incomplete"] != stopped:
        out.append(f"incomplete {doc['incomplete']} is not the runs that did not complete {stopped}")
    if doc["state"] != ("partial" if stopped else "available"):
        out.append(f"state {doc['state']} with {len(stopped)} runs that did not complete")
    for p in doc["points"]:
        for _, block in CASE_BLOCKS:
            s = p[block]
            if s["status"] == "complete":
                continue
            prefix = p["id"] if block == "simulation" else f"{p['id']} {block}"
            for key in ("window", "throughput_kg_h", "throughput_se_kg_h", "net_power_kw", "net_power_se_kw", "specific_energy_j_kg",
                        "specific_energy_kwh_t"):
                if s[key] is not None:
                    out.append(f"{prefix}: {key} is stated for a run that ended with {s['status']}")
    return out


def replay_errors(root: Path, doc: dict, index_files: list[str] | None = None) -> list[str]:
    out: list[str] = []
    for p in doc["points"]:
        r = p["simulation"]["replay"]
        if r is None:
            continue
        where = f"{p['id']} replay"
        path = root / r["file"]
        if not path.is_file():
            out.append(f"{where}: missing {path}")
            continue
        data = path.read_bytes()
        if len(data) != r["bytes"]:
            out.append(f"{where}: {len(data)} bytes on disk, the document names {r['bytes']}")
        if hashlib.sha256(data).hexdigest() != r["sha256"]:
            out.append(f"{where}: the sha256 digest differs from the document's")
        if len(data) != 8 * r["spheres"] or sum(r["count"]) != r["spheres"]:
            out.append(f"{where}: {len(data)} bytes, {r['spheres']} spheres, counts sum {sum(r['count'])}")
        lengths = {len(r[k]) for k in ("t_s", "stroke", "plate_bottom_x_mm", "plate_bottom_z_mm", "count")}
        if lengths != {r["frames"]}:
            out.append(f"{where}: the per-frame lists have lengths {sorted(lengths)}, not {r['frames']}")
        if r["file"] != f"dem/jaw-lab-{p['id']}.frames.bin" or (index_files is not None and r["file"] not in index_files):
            out.append(f"{where}: the file {r['file']} is not the point's file or is not listed by the index")
        if min(r["stroke"]) != r["first_stroke"] or max(r["stroke"]) != r["last_stroke"] or r["last_stroke"] > p["simulation"]["strokes"] + 1:
            out.append(f"{where}: the strokes do not match the run")
    return out


# --- the schema and the three sides -----------------------------------------------------------------------------------------------

def test_dem_run_validates(doc_root):
    root, doc = doc_root
    assert cs.errors("dem-run", doc) == []
    assert doc["schema"] == "chancadem.dem.run/v5" and [p["id"] for p in doc["points"]] == POINT_IDS
    assert doc["state"] == ("partial" if doc["incomplete"] else "available")
    assert doc["incomplete"] == runs_that_stopped(doc)
    assert doc["package"]["name"] == "crushdem" and doc["seed"] == 1 and doc["settings"]["speed_rpm"] == 60.0 * doc["settings"]["frequency_hz"]
    assert doc["settings"]["oss_mm"] == doc["settings"]["css_mm"] + doc["machine"]["throw_mm"] == doc["model"]["open_side_mm"]
    assert doc["settings"]["sieves_mm"] == sorted(doc["settings"]["sieves_mm"])
    text = json.dumps(doc)
    assert "wall" not in text and "2026-11" not in text and "\\\\" not in text      # no wall time, no date, no path
    index = cs.load_json(root / "manifests" / "index.json") if (root / "manifests" / "index.json").is_file() else None
    if index is not None:
        assert DOC_REL in index["files"]


def test_every_point_carries_the_three_sides(doc_root):
    _, doc = doc_root
    assert_three_sides(doc)
    assert incomplete_errors(doc) == []


def assert_three_sides(doc: dict) -> None:
    sieves = doc["settings"]["sieves_mm"]
    for p in doc["points"]:
        m, s, pb = p["measured"], p["simulation"], p["population_balance"]
        for k in ("throughput_kg_h", "net_power_kw"):
            assert m[k]["source"] and m[k]["value"] > 0, (p["id"], k)
        assert m["product_source"] and len(m["product"]["sieves_mm"]) == len(m["product"]["passing_pct"]) == 9
        assert m["specific_energy_j_kg"] == pytest.approx(m["net_power_kw"]["value"] * 1e3 * 3600 / m["throughput_kg_h"]["value"], rel=ROUNDING * 3)
        assert m["implied_work_index_kwh_t"] == pytest.approx(m["specific_energy_kwh_t"] / m["bond_kwh_t_per_wi"], rel=ROUNDING * 3)
        assert m["reduction_ratio"] == pytest.approx(p["feed_f80_mm"] / m["p80_mm"], rel=ROUNDING * 3)
        for name, block in CASE_BLOCKS:                                        # the same quantities for each case, each in its own block
            s = p[block]
            assert s["feed"]["level_height_mm"] is not None and (s["level_waits"] is None) == (s["feed"]["level_height_mm"] is None), (p["id"], block)
            if name == THIRD:                                                     # released at the measured throughput of the feed class
                assert s["feed"]["rate_kg_h"] == pytest.approx(m["throughput_kg_h"]["value"], rel=ROUNDING * 3), p["id"]
            else:
                assert s["feed"]["rate_kg_h"] is None, (p["id"], block)
            series = s["series"]
            assert {len(v) for v in series.values()} == {s["strokes"]}, (p["id"], block)
            assert s["product"] is None or (s["product"]["sieves_mm"] == sieves and len(s["product"]["passing_pct"]) == len(sieves))
            assert s["status"] == s["attempts"][-1]["status"] and s["attempts"][-1]["strokes"] == s["strokes"]
            assert (s["window"] is None) == (s["throughput_kg_h"] is None) == (s["net_power_kw"] is None)
            if s["status"] != "complete":
                assert s["window"] is None and s["net_power_se_kw"] is None and s["specific_energy_j_kg"] is None
                assert s["attempts"][-1]["stopped_during_stroke"] is not None or s["status"] != "overlap_error"
            assert abs(s["mass_balance_residual_kg"]) < 1e-3
            assert s["breakage"]["forced_fines"] <= s["breakage"]["forced_breaks"]
        s = p["simulation"]
        assert pb["product"]["sieves_mm"] == sieves and len(pb["product"]["passing_pct"]) == len(sieves)
        assert len(pb["band"]["passing_low_pct"]) == len(pb["band"]["passing_high_pct"]) == len(sieves)
        assert pb["band"]["p80_mm"][0] <= pb["p80_mm"] <= pb["band"]["p80_mm"][1]
        # the paper's own simulated values are context: stated with their source where the paper has them, and no verdict uses them
        ps = p["paper_simulation"]
        assert (ps is not None) == (p["id"] == "63-52"), p["id"]
        if ps is not None:
            for k in ("net_power_kw", "throughput_kg_h"):
                assert ps[k]["value"] > 0 and "p. " in ps[k]["source"], (p["id"], k)
            used = {v[side] for pair in p["verdicts"].values() for v in pair.values() for side in ("first", "second")}
            assert ps["net_power_kw"]["value"] not in used and ps["throughput_kg_h"]["value"] not in used
        assert pb["mass_closure"] == pytest.approx(1.0, abs=1e-5) and pb["f80_mm"] == p["feed_f80_mm"]
        assert set(p["verdicts"]) == set(PAIRS) and all(set(p["verdicts"][pair]) == set(QUANTITIES) for pair in PAIRS)
        assert "replay" in p["simulation"] and "replay" not in p["second_case"] and "replay" not in p["third_case"]


def test_every_verdict_follows_its_band(doc_root):
    _, doc = doc_root
    assert verdict_errors(doc) == []


def test_the_population_balance_block_is_the_engine_at_the_point(doc_root):
    """DM-006: the module called again at the point's operating values gives the block."""
    _, doc = doc_root
    assert_engine_block(doc)


def assert_engine_block(doc: dict) -> None:
    from pipeline.model.crusher import labjaw
    from pipeline.model.crusher.breakage import specific_energy
    from pipeline.model.crusher.sieve import passing_at_size

    css, speed, jaw = doc["settings"]["css_mm"], doc["settings"]["speed_rpm"], labjaw.OTSUKA_BARRIOS_2020
    assert (jaw.gape_mm, jaw.width_mm, jaw.throw_mm) == (doc["machine"]["gape_mm"], doc["machine"]["width_mm"], doc["machine"]["throw_mm"])
    ore = doc["ore"]
    sieves = tuple(doc["settings"]["sieves_mm"])
    for p in doc["points"]:
        lo, hi = p["feed_mm"]
        pb = p["population_balance"]
        e50 = ore["e_inf_j_kg"] * (1.0 + (ore["d0_mm"] / p["feed_mean_mm"]) ** ore["phi"])
        assert pb["e50_j_kg"] == pytest.approx(e50, rel=1e-4)
        axb = labjaw.axb_from_fracture_energy(ore["a_max_percent"], ore["b_prime"], pb["e50_j_kg"])
        assert pb["ore_axb"] == pytest.approx(axb, rel=ROUNDING)
        res = labjaw.evaluate_lab_jaw(jaw, lo, hi, css, speed, pb["ore_axb"])
        band = labjaw.king_band(jaw, lo, hi, css, speed, pb["ore_axb"], sieves_mm=sieves)
        assert pb["throughput_kg_h"] == pytest.approx(res.throughput_kg_h, rel=ROUNDING * 3)
        assert (pb["p80_mm"], pb["p50_mm"]) == (pytest.approx(res.p80_mm, rel=ROUNDING * 3), pytest.approx(res.p50_mm, rel=ROUNDING * 3))
        assert pb["reduction_ratio"] == pytest.approx(res.reduction_ratio, rel=ROUNDING * 3)
        assert p["feed_f80_mm"] == pytest.approx(labjaw.class_f80_mm(lo, hi), rel=ROUNDING) and pb["f80_mm"] == p["feed_f80_mm"]
        assert pb["bond_kwh_t_per_wi"] == pytest.approx(res.bond_kwh_t_per_wi, rel=ROUNDING * 3)
        assert pb["specific_energy_kwh_t"] == pytest.approx(specific_energy(speed, jaw.throw_mm), rel=ROUNDING * 3)
        assert pb["t10_pct"] == pytest.approx(res.t10 * 100.0, rel=ROUNDING * 3)
        assert pb["flags"] == list(res.flags)
        assert pb["classification"] == {"k1_mm": pytest.approx(res.classification.k1), "k2_mm": pytest.approx(res.classification.k2),
                                         "k3": pytest.approx(res.classification.k3)}
        cap = res.capacity
        assert pb["capacity"]["feed_factor"] == pytest.approx(cap.k1, rel=ROUNDING * 3) and pb["capacity"]["throw_factor"] == pytest.approx(cap.k2, rel=ROUNDING * 3)
        assert pb["capacity"]["depth_m"] == pytest.approx(cap.depth_m, rel=ROUNDING * 3)
        for got, want in zip(pb["product"]["passing_pct"], (passing_at_size(res.product, s) * 100.0 for s in sieves)):
            assert got == pytest.approx(want, rel=ROUNDING * 3, abs=1e-6)
        assert pb["band"]["p80_mm"] == [pytest.approx(band.p80.low, rel=ROUNDING * 3), pytest.approx(band.p80.high, rel=ROUNDING * 3)]
        assert pb["band"]["passing_high_pct"] == [pytest.approx(band.passing[s].high * 100.0, rel=ROUNDING * 3, abs=1e-6) for s in sieves]


def test_the_population_balance_block_shows_the_values_reviewed_before_the_bake(doc_root):
    """A difference from these values means the stage called the module with other inputs (the values moved from 1.1.1 only through the
    ore's energies: see ``REVIEWED``)."""
    _, doc = doc_root
    for pid, (q, p80, rr) in REVIEWED.items():
        pb = point(doc, pid)["population_balance"]
        assert pb["throughput_kg_h"] == pytest.approx(q, abs=0.06) and pb["p80_mm"] == pytest.approx(p80, abs=0.006)
        assert pb["reduction_ratio"] == pytest.approx(rr, abs=0.006)


def test_the_replay_file_is_the_one_the_document_names(doc_root):
    root, doc = doc_root
    index_path = root / "manifests" / "index.json"
    listed = cs.load_json(index_path)["files"] if index_path.is_file() else None
    assert replay_errors(root, doc, listed) == []        # every replay file is listed by the index (case-index 2.0.0)
    if listed is not None:
        assert [f for f in listed if f.endswith(".bin")] == [p["simulation"]["replay"]["file"] for p in doc["points"] if p["simulation"]["replay"]]
    for p in doc["points"]:
        r = p["simulation"]["replay"]
        if r is None:
            continue
        data = (root / r["file"]).read_bytes()
        e = r["encoding"]
        assert all(len(e[k]) == 2 and e[k][0] < e[k][1] for k in ("x_range_mm", "y_range_mm", "z_range_mm"))
        # the ranges come from the geometry: two gapes beyond the opening, the discharge level and the hopper's top (never the data's extremes)
        g = r["geometry"]
        assert e["x_range_mm"][0] <= g["fixed_plate_x_mm"] - 1 and e["z_range_mm"][0] < g["discharge_z_mm"]
        assert e["z_range_mm"][1] == pytest.approx(g["fixed_plate_z_mm"][1] + g["hopper_height_mm"], abs=1e-2)
        # the plate's bottom edge keeps the plate's length from the pivot at every frame
        px, pz = g["swing_pivot_mm"]
        ex, ez = g["swing_closed_bottom_mm"]
        length = math.hypot(ex - px, ez - pz)
        for x, z in zip(r["plate_bottom_x_mm"], r["plate_bottom_z_mm"]):
            assert math.hypot(x - px, z - pz) == pytest.approx(length, rel=1e-4)
        assert len(data) == r["bytes"] <= 1_500_000


# --- adversarial copies the schema and the rules must refuse -----------------------------------------------------------------------------

def test_adversarial_documents_are_refused(doc_root):
    root, doc = doc_root
    assert cs.errors("dem-run", doc) == []

    def refused(change, part: str):
        bad = copy.deepcopy(doc)
        change(bad)
        problems = cs.errors("dem-run", bad)
        assert problems and any(part in e for e in problems), (part, problems[:3])

    refused(lambda d: d["points"][0].pop("population_balance"), "population_balance")                              # a missing side
    refused(lambda d: d["points"][1].pop("simulation"), "simulation")
    refused(lambda d: d["points"][2].pop("measured"), "measured")
    refused(lambda d: d["points"][0]["verdicts"]["simulation_vs_measured"]["throughput"].update(verdict="maybe"), "verdict")   # outside the enum
    refused(lambda d: d["points"][0]["verdicts"]["simulation_vs_measured"]["throughput"].update(basis="wall"), "basis")
    refused(lambda d: d["points"][0]["simulation"].update(wall_s=12.0), "wall_s")                                   # a wall time added
    refused(lambda d: d.update(baked_at="2026-11-21"), "baked_at")                                                  # a date added
    refused(lambda d: d["points"][0]["simulation"]["attempts"][0].update(status="crashed"), "status")
    refused(lambda d: d["points"].pop(), "points")
    refused(lambda d: d["points"][0]["measured"]["throughput_kg_h"].update(value="798.7"), "value")
    refused(lambda d: d.update(state="running"), "state")


def test_adversarial_rule_violations_are_found(doc_root):
    root, doc = doc_root
    assert verdict_errors(doc) == []
    bad = copy.deepcopy(doc)
    v = bad["points"][1]["verdicts"]["population_balance_vs_measured"]["reduction_ratio"]
    v["verdict"] = "met" if v["verdict"] == "not met" else "not met"
    assert any("against" in e for e in verdict_errors(bad))                                                       # a verdict that contradicts its band
    bad = copy.deepcopy(doc)
    bad["points"][0]["verdicts"]["population_balance_vs_measured"]["net_power"].update(basis=None)
    assert verdict_errors(bad)                                                                                    # a power verdict of the population balance without its basis
    bad = copy.deepcopy(doc)
    bad["points"][0]["verdicts"]["simulation_vs_measured"]["throughput"]["relative_error"] += 0.5
    assert verdict_errors(bad) or bad["points"][0]["verdicts"]["simulation_vs_measured"]["throughput"]["basis"] is not None
    bad = copy.deepcopy(doc)
    r = next((p["simulation"]["replay"] for p in bad["points"] if p["simulation"]["replay"]), None)
    if r is not None:
        r["sha256"] = "0" * 64
        assert any("sha256" in e for e in replay_errors(root, bad))
        r["sha256"] = hashlib.sha256(b"").hexdigest()
        r["bytes"] += 1
        assert any("bytes" in e for e in replay_errors(root, bad))


def test_adversarial_a_statistic_or_a_verdict_on_a_run_that_did_not_complete_is_found(doc_root):
    """DM-003: a complete run of a copy is turned into one that stopped, with its window statistics and its verdicts left in place:
    the statistics, the document's state and every verdict that rests on the run are each reported."""
    _, doc = doc_root
    assert incomplete_errors(doc) == [] and verdict_errors(doc) == []
    done = next(i for i, p in enumerate(doc["points"]) if p["simulation"]["status"] == "complete")
    bad = copy.deepcopy(doc)
    sim = bad["points"][done]["simulation"]
    sim["status"] = sim["attempts"][-1]["status"] = "overlap_error"
    pid = bad["points"][done]["id"]
    found = incomplete_errors(bad)
    assert any("incomplete" in e for e in found)                                              # the document does not name it
    assert any(f"{pid}: window is stated" in e for e in found) and any(f"{pid}: net_power_kw is stated" in e for e in found)
    resting = [e for e in verdict_errors(bad) if "rests on a run that did not complete" in e]
    assert {e.split(":")[0] for e in resting} >= {f"{pid} simulation_vs_measured throughput", f"{pid} simulation_vs_measured net_power",
                                                 f"{pid} population_balance_vs_simulation throughput"}
    named = copy.deepcopy(bad)                                                                # naming it is not enough: the statistics stay refused
    named["incomplete"] = runs_that_stopped(named)
    named["state"] = "partial"
    assert any("window is stated" in e for e in incomplete_errors(named)) and not any("incomplete" in e for e in incomplete_errors(named))
    second = next(i for i, p in enumerate(doc["points"]) if p["second_case"]["status"] == "complete" and p["second_case"]["window"] is not None)
    other = copy.deepcopy(doc)                                                                # the same for a run of the second case
    block = other["points"][second]["second_case"]
    block["status"] = block["attempts"][-1]["status"] = "stalled"
    pid2 = other["points"][second]["id"]
    found = incomplete_errors(other)
    assert any("incomplete" in e for e in found) and any(f"{pid2} second_case: window is stated" in e for e in found)
    resting = {e.split(":")[0] for e in verdict_errors(other) if "rests on a run that did not complete" in e}
    assert resting >= {f"{pid2} second_case_vs_measured throughput", f"{pid2} second_case_vs_measured net_power"}
    other["incomplete"] = runs_that_stopped(other)
    other["state"] = "partial"
    # named by case and point, beside the runs the document itself already names (a document may hold a run that did not complete)
    assert f"{SECOND}/{pid2}" in other["incomplete"] and set(other["incomplete"]) == set(doc["incomplete"]) | {f"{SECOND}/{pid2}"}
    assert not any("incomplete" in e for e in incomplete_errors(other))
    silent = copy.deepcopy(doc)                                                               # a partial document that says available
    if silent["incomplete"]:
        silent["state"] = "available"
        assert any("state available" in e for e in incomplete_errors(silent))


def test_adversarial_a_point_without_a_source_a_whole_curve_or_a_derived_value_is_found(doc_root):
    """DM-004: a measured value without its source, a product curve that lost a value, a measured energy that does not follow from
    the measured power and throughput, a reduction ratio that is not F80 over P80 and a verdict that uses the paper's own simulated
    value are each refused."""
    _, doc = doc_root
    assert_three_sides(doc)

    def refused(change):
        bad = copy.deepcopy(doc)
        change(bad)
        with pytest.raises((AssertionError, KeyError)):
            assert_three_sides(bad)

    refused(lambda d: d["points"][0]["measured"]["throughput_kg_h"].update(source=""))
    refused(lambda d: d["points"][1]["measured"]["net_power_kw"].pop("source"))
    refused(lambda d: d["points"][0]["measured"]["product"]["passing_pct"].pop())
    refused(lambda d: d["points"][2]["population_balance"]["product"]["passing_pct"].pop())
    refused(lambda d: d["points"][0]["measured"].update(specific_energy_j_kg=d["points"][0]["measured"]["specific_energy_j_kg"] * 1.01))
    refused(lambda d: d["points"][1]["measured"].update(reduction_ratio=d["points"][1]["measured"]["reduction_ratio"] * 1.01))
    refused(lambda d: d["points"][0]["simulation"]["series"]["stroke"].pop())
    refused(lambda d: d["points"][0]["verdicts"].pop("population_balance_vs_simulation"))
    with_paper = next((i for i, p in enumerate(doc["points"]) if p["paper_simulation"] is not None), None)
    assert with_paper is not None
    refused(lambda d: d["points"][with_paper]["verdicts"]["simulation_vs_measured"]["net_power"].update(
        second=d["points"][with_paper]["paper_simulation"]["net_power_kw"]["value"]))
    refused(lambda d: d["points"][1].update(paper_simulation=copy.deepcopy(d["points"][with_paper]["paper_simulation"])))


def test_adversarial_a_population_balance_block_that_is_not_the_engines_is_found(doc_root):
    """DM-006: a block whose throughput, product size, classification, ore link, product curve or spread was written by anything but
    the laboratory-jaw module at the point's operating values does not survive the module being called again."""
    _, doc = doc_root
    assert_engine_block(doc)

    def refused(change):
        bad = copy.deepcopy(doc)
        change(bad["points"][1]["population_balance"])
        with pytest.raises(AssertionError):
            assert_engine_block(bad)

    refused(lambda pb: pb.update(throughput_kg_h=pb["throughput_kg_h"] * 1.01))
    refused(lambda pb: pb.update(p80_mm=pb["p80_mm"] + 0.02))
    refused(lambda pb: pb.update(reduction_ratio=pb["reduction_ratio"] * 1.01))
    refused(lambda pb: pb["classification"].update(k3=2.4))
    refused(lambda pb: pb.update(ore_axb=pb["ore_axb"] * 1.05))
    refused(lambda pb: pb.update(t10_pct=pb["t10_pct"] + 0.5))
    refused(lambda pb: pb["product"]["passing_pct"].__setitem__(3, pb["product"]["passing_pct"][3] + 0.5))
    refused(lambda pb: pb["band"]["p80_mm"].__setitem__(0, pb["band"]["p80_mm"][0] * 0.9))
    refused(lambda pb: pb["capacity"].update(throw_factor=pb["capacity"]["throw_factor"] * 1.02))
    bad = copy.deepcopy(doc)                                                                   # a machine other than the paper's jaw
    bad["machine"]["gape_mm"] = 150.0
    with pytest.raises(AssertionError):
        assert_engine_block(bad)


def test_the_package_is_not_needed_to_read_the_document():
    """The document-level tests run without crushdem: the stage's tests that need it skip with a reason (tests/test_dem_stage.py)."""
    assert importlib.util.find_spec("pipeline") is not None


# --- DM-004, DM-005, DM-019, DM-020 at 2.0.0 -----------------------------------------------------------------------------------------

def second_case_errors(doc: dict) -> list[str]:
    """DM-004: each point carries the second case in a block of its own, the same quantities as the product's case, no replay; the document
    names the observation the second case reads and what it takes from it."""
    out: list[str] = []
    sc = doc["second_case"]
    if sc["model"]["package_settings"] != SECOND or doc["model"]["package_settings"] != PRODUCT:
        out.append("the two models are not the product's case and the second case")
    obs = sc["observation"]
    if obs["quantity"] != "largest_sieve_with_product" or not obs["source"] or obs["sieve_mm"] != sc["read"]["open_side_mm"]:
        out.append("the observation is not the one sieve the open side is read from, with its source")
    if sc["read"]["open_side_mm"] != sc["model"]["open_side_mm"] or sc["read"]["throw_mm"] != sc["model"]["throw_mm"]:
        out.append("what the second case reads is not the open side and the throw of its model")
    if sc["model"]["open_side_mm"] >= doc["model"]["open_side_mm"]:
        out.append("the second case's open side is not the smaller one the observation gives")
    for p in doc["points"]:
        a, b = p["simulation"], p["second_case"]
        if b is a or b == a:
            out.append(f"{p['id']}: the second case is the product's block")
        if "replay" in b:
            out.append(f"{p['id']}: the second case has a replay (no replay file is written for it)")
        if set(a) - {"replay"} != set(b):
            out.append(f"{p['id']}: the second case's block does not hold the product's keys {sorted(set(a) - {'replay'} ^ set(b))}")
        if b["capacity_slots"] != a["capacity_slots"]:
            out.append(f"{p['id']}: the two cases ran with other particle slots")
    return out


def test_adversarial_every_point_carries_the_second_case_in_its_own_block(doc_root):
    """DM-004: the same quantities of the second case in a block of its own per point; a second case folded into the product's block, given a
    replay, or left without its observation is found."""
    _, doc = doc_root
    assert second_case_errors(doc) == []
    for change, part in ((lambda d: d["points"][1].update(second_case=copy.deepcopy(d["points"][1]["simulation"])), "second case"),
                         (lambda d: d["points"][0]["second_case"].update(replay=None), "replay"),
                         (lambda d: d["points"][2]["second_case"].pop("breakage"), "keys"),
                         (lambda d: d["second_case"]["observation"].update(source=""), "observation"),
                         (lambda d: d["second_case"]["observation"].update(quantity="the_throw"), "observation"),
                         (lambda d: d["second_case"]["read"].update(open_side_mm=d["model"]["open_side_mm"] + 1), "reads"),
                         (lambda d: d["second_case"]["model"].update(package_settings=PRODUCT), "two models"),
                         (lambda d: d["second_case"]["model"].update(open_side_mm=d["model"]["open_side_mm"]), "smaller one")):
        bad = copy.deepcopy(doc)
        change(bad)
        found = second_case_errors(bad)
        assert found and any(part in e for e in found), (part, found)
    assert {len(p["second_case"]["series"]["stroke"]) for p in doc["points"]} and all(set(p["second_case"]) >= {"status", "throughput_kg_h", "net_power_kw", "p80_mm"}
                                                                                   for p in doc["points"])


def test_adversarial_a_verdict_of_the_second_case_says_what_is_held_out(doc_root):
    """DM-005: every verdict says whether its quantity is held out: true everywhere but the reduction ratio of the second case; a flipped
    flag, a missing one and a second case that names another informed quantity are each found."""
    _, doc = doc_root
    assert verdict_errors(doc) == []
    assert doc["second_case"]["held_out"] == ["throughput", "net_power"] and doc["second_case"]["informed"] == ["reduction_ratio"]
    for p in doc["points"]:
        for pair in PAIRS:
            for q, v in p["verdicts"][pair].items():
                assert v["held_out"] is not ((pair == "second_case_vs_measured" and q == "reduction_ratio")
                                             or (pair == "third_case_vs_measured" and q == "throughput")), (p["id"], pair, q)
    for pid in range(3):
        for pair, q in (("second_case_vs_measured", "reduction_ratio"), ("second_case_vs_measured", "throughput"), ("simulation_vs_measured", "net_power"),
                        ("population_balance_vs_measured", "throughput")):
            bad = copy.deepcopy(doc)
            v = bad["points"][pid]["verdicts"][pair][q]
            v["held_out"] = not v["held_out"]
            assert any("held_out" in e for e in verdict_errors(bad)), (pid, pair, q)
    bad = copy.deepcopy(doc)
    bad["second_case"]["informed"] = ["throughput"]                                               # the observation informs another quantity
    assert any("held_out" in e for e in verdict_errors(bad))
    for p in doc["points"]:                                                                       # the second case's verdicts rest on its own run
        s2 = p["second_case"]
        v = p["verdicts"]["second_case_vs_measured"]
        if s2["status"] == "complete" and s2["window"] is not None:
            assert v["throughput"]["first"] == s2["throughput_kg_h"] and v["net_power"]["first"] == s2["net_power_kw"]


def model_errors(doc: dict) -> list[str]:
    """DM-019: the model block of each case equals what the installed package returns for its settings (``Settings.describe()``, the failure
    overlap of its tests, the effective moduli of its contact), and the time step and the service interval are those of the case's runs."""
    from crushdem.cases import barrios2020 as case
    from crushdem.core.materials import effective_modulus

    def close(a, b) -> bool:
        return a == b if not isinstance(a, float) or not isinstance(b, float) else math.isclose(a, b, rel_tol=ROUNDING * 3)

    out: list[str] = []
    for where, block, runs_of in (("model", doc["model"], "simulation"), ("second_case.model", doc["second_case"]["model"], "second_case"),
                                  ("third_case.model", doc["third_case"]["model"], "third_case")):
        s = case.SETTINGS[block["package_settings"]]
        d, fo = s.describe(), case.tests_failure_overlap(s.contact)
        ore = case.contact_table(s.contact).materials[0]
        sources = dict(s.sources)
        want = {"role": d["role"], "retained_load_fraction": d["retained_load_fraction"], "retained_load_source": sources["retained_load_fraction"],
                "throw_mm": d["throw_m"] * 1e3, "open_side_mm": d["open_side_mm"], "nip_angle_deg": d["nip_angle_deg"],
                "feed": d["feed"], "feed_level": d["feed_level"], "feed_rate": d["feed_rate"], "feed_source": sources.get("feed"),
                "feed_level_source": sources.get("feed_level"), "feed_rate_source": sources.get("feed_rate"),
                "rolling_law": d.get("rolling_law") or "directional", "rolling_law_source": sources.get("rolling_law")}
        for k, v in want.items():
            if not close(block[k], v):
                out.append(f"{where}.{k}: {block[k]!r} is not the package's {v!r}")
        c = block["contact"]
        for k, v in (("name", d["contact"]), ("e_star_ore_steel_pa", effective_modulus(ore, case.STEEL_MATERIAL)),
                     ("e_star_ore_ore_pa", effective_modulus(ore, ore)), ("source", sources["contact"])):
            if not close(c[k], v):
                out.append(f"{where}.contact.{k}: {c[k]!r} is not the package's {v!r}")
        f = block["failure_overlap"]
        for k, v in (("value", d["failure_overlap_value"]), ("n_tests", fo["n_tests"]), ("source", fo["source"]), ("assumption", fo["assumption"])):
            if not close(f[k], v):
                out.append(f"{where}.failure_overlap.{k}: {f[k]!r} is not the package's {v!r}")
        classes = [(k, v["diameter_m"] * 1e3, v["max"], v["median"]) for k, v in fo["per_class"].items()]
        got = [(r["size_class"], r["diameter_mm"], r["largest"], r["median"]) for r in f["per_class"]]
        if len(got) != len(classes) or not all(a[0] == b[0] and all(close(x, y) for x, y in zip(a[1:], b[1:])) for a, b in zip(got, classes)):
            out.append(f"{where}.failure_overlap.per_class: {got} is not the package's {classes}")
        if not close(f["value"], max(r["largest"] for r in f["per_class"])):
            out.append(f"{where}.failure_overlap.value is not the largest of its classes")
        steps = {p[runs_of]["time_step_s"] for p in doc["points"]}
        if steps != {block["time_step_s"]} and not all(close(x, block["time_step_s"]) for x in steps):
            out.append(f"{where}.time_step_s {block['time_step_s']} is not the runs' {sorted(steps)}")
        ratio = block["service_interval_s"] / block["time_step_s"]
        if ratio < 1 or abs(ratio - round(ratio)) > 1e-3:
            out.append(f"{where}.service_interval_s is not a whole number of time steps")
    if doc["settings"]["oss_mm"] != doc["model"]["open_side_mm"]:
        out.append("settings.oss_mm is not the open side of the product's case")
    return out


@pytest.fixture
def needs_package():
    if importlib.util.find_spec("crushdem") is None:
        pytest.skip("crushdem is not installed: the model blocks are compared with what the package returns")


def test_adversarial_the_model_of_each_case_is_the_packages_settings(doc_root, needs_package):
    """DM-019: the model blocks are recomputed from the installed package; one value of either block changed is found, and the counters of
    the two rules are present in both cases' runs."""
    _, doc = doc_root
    assert model_errors(doc) == []
    changes = {
        "a modulus": lambda d: d["model"]["contact"].update(e_star_ore_steel_pa=d["model"]["contact"]["e_star_ore_steel_pa"] * 1.01),
        "the ore-ore modulus": lambda d: d["second_case"]["model"]["contact"].update(e_star_ore_ore_pa=1.0e9),
        "a contact name": lambda d: d["model"]["contact"].update(name="table3"),
        "the failure overlap": lambda d: d["model"]["failure_overlap"].update(value=d["model"]["failure_overlap"]["value"] * 1.02),
        "a class median": lambda d: d["second_case"]["model"]["failure_overlap"]["per_class"][0].update(median=0.5),
        "the test count": lambda d: d["model"]["failure_overlap"].update(n_tests=89),
        "the retained fraction": lambda d: d["model"].update(retained_load_fraction=0.9),
        "the throw": lambda d: d["model"].update(throw_mm=11.0),
        "the second throw": lambda d: d["second_case"]["model"].update(throw_mm=6.0),
        "the open side": lambda d: d["second_case"]["model"].update(open_side_mm=14.0),
        "the nip angle": lambda d: d["model"].update(nip_angle_deg=25.0),
        "a role": lambda d: d["model"].update(role="another role"),
        "a source": lambda d: d["second_case"]["model"].update(retained_load_source="a made-up source"),
        "the time step": lambda d: d["model"].update(time_step_s=d["model"]["time_step_s"] * 2),
        "the service interval": lambda d: d["second_case"]["model"].update(service_interval_s=d["second_case"]["model"]["time_step_s"] * 1.5),
        "the settings' open side": lambda d: d["settings"].update(oss_mm=18.0),
        "the level": lambda d: d["model"].update(feed_level=0.65),
        "the third case's rate source": lambda d: d["third_case"]["model"].update(feed_rate_source="a made-up source"),
        "the feed": lambda d: d["second_case"]["model"].update(feed="at_once"),
        "the rolling law": lambda d: d["third_case"]["model"].update(rolling_law="directional"),
        "the source of the rolling law": lambda d: d["model"].update(rolling_law_source=None),
    }
    for what, change in changes.items():
        bad = copy.deepcopy(doc)
        change(bad)
        assert model_errors(bad), what
    for p in doc["points"]:
        for _, block in CASE_BLOCKS:
            assert all(isinstance(p[block]["breakage"][k], (int, float)) for k in ("kept_load", "kept_load_energy_j", "forced_breaks", "forced_fines", "forced_refused"))


def limit_errors(doc: dict) -> list[str]:
    """DM-020: the five coded limits, each once and in the schema's order, each with a source text that is more than a label."""
    out: list[str] = []
    codes = [x["code"] for x in doc["limits"]]
    if codes != list(LIMIT_CODES):
        out.append(f"the codes {codes} are not the five, each once, in order")
    for x in doc["limits"]:
        if not isinstance(x["source"], str) or len(x["source"].split()) < 6:
            out.append(f"{x['code']}: no source text")
    text = " ".join(x["source"] for x in doc["limits"]).lower()
    for word in ("classical", "state of the art", "sota", "beyond", "tier"):
        if word in text:
            out.append(f"a limit source holds the internal word {word!r}")
    return out


def test_adversarial_every_limit_of_the_comparison_has_its_code_and_its_source(doc_root):
    """DM-020: the document lists the five limits as coded items with their sources; a missing code, a repeated one, an unknown one, an
    empty source and a reordered list are each found (the schema refuses them too)."""
    _, doc = doc_root
    assert limit_errors(doc) == []
    for what, change in {"a missing code": lambda d: d["limits"].pop(3), "a repeated code": lambda d: d["limits"].__setitem__(1, copy.deepcopy(d["limits"][0])),
                         "an unknown code": lambda d: d["limits"][2].update(code="throw_is_vague"), "an empty source": lambda d: d["limits"][4].update(source=""),
                         "a label for a source": lambda d: d["limits"][0].update(source="Fig. 12"),
                         "a reordered list": lambda d: d["limits"].reverse(), "an internal word": lambda d: d["limits"][1].update(source="the plates are toothed, the state of the art models them flat")}.items():
        bad = copy.deepcopy(doc)
        change(bad)
        assert limit_errors(bad), what
        if what in ("a missing code", "a repeated code", "an unknown code", "an empty source"):
            assert cs.errors("dem-run", bad), what                                                  # the schema refuses these on its own


# --- the schema at 5.0.0 (ADR-0080: the contract changes on both sides; the web side is frontend/src/lib/contract.test.ts) -------------------------

LIMIT_CODES = ("feed_protocol_not_stated", "plates_toothed_modelled_flat", "throw_reference_not_stated", "nip_angle_assumed", "spheres")


def written_model(name: str, open_side_mm: float, throw_mm: float, rate: str | None = None) -> dict:
    """A model block as the schema states it, written by hand for the schema tests (the producer test compares the real block with the package)."""
    return {"feed": "by_level", "feed_level": 1.0, "feed_rate": rate, "feed_source": "the feed keeps a level", "feed_level_source": "full to the opening",
            "feed_rate_source": None if rate is None else "Fig. 14a, p. 12", "rolling_law": "spring", "rolling_law_source": "the law of the package", "package_settings": name, "role": "the role of the settings", "contact": {"name": "fig6a", "e_star_ore_steel_pa": 3.0e8,
            "e_star_ore_ore_pa": 2.0e8, "source": "Fig. 6a, p. 7"}, "retained_load_fraction": 1.0, "retained_load_source": "the package's requirement",
            "failure_overlap": {"value": 0.1, "n_tests": 90, "per_class": [{"size_class": "63/53", "diameter_mm": 57.5, "largest": 0.1, "median": 0.05}],
                                "source": "Fig. 6b, p. 7", "assumption": "taken for every size"},
            "throw_mm": throw_mm, "open_side_mm": open_side_mm, "nip_angle_deg": 20.0, "time_step_s": 1.0e-6, "service_interval_s": 5.0e-5}


def written_limits() -> list[dict]:
    return [{"code": c, "source": f"the source of {c}"} for c in LIMIT_CODES]


def upgraded(doc: dict) -> dict:
    """A document of the shape of 5.0.0 written by hand from a document of 1.1.1, 2.0.0, 3.0.0 or 4.0.2 (or a copy of one already at 5.0.0): the
    new keys with plausible values, for the tests of the schema alone."""
    d = copy.deepcopy(doc)
    if d["schema"].endswith("/v5"):
        return d
    if d["schema"].endswith("/v4"):
        return to_v5(d)
    if d["schema"].endswith("/v3"):
        return to_v5(to_v4(d))
    if d["schema"].endswith("/v2"):
        return to_v5(to_v4(to_v3(d)))
    d["schema"] = "chancadem.dem.run/v2"
    d["model"] = written_model(PRODUCT, 17.5, 10.0)
    d["second_case"] = {"model": written_model(SECOND, 13.2, 5.7),
                        "observation": {"quantity": "largest_sieve_with_product", "sieve_mm": 13.2, "source": "Fig. 7a, p. 7"},
                        "read": {"open_side_mm": 13.2, "throw_mm": 5.7}, "held_out": ["throughput", "net_power"], "informed": ["reduction_ratio"]}
    d["limits"] = written_limits()
    d["incomplete"] = sorted(f"{PRODUCT}/{i}" for i in d["incomplete"])
    for p in d["points"]:
        p["simulation"]["breakage"].update(kept_load=3, kept_load_energy_j=1.5, forced_breaks=2, forced_fines=1, forced_refused=0)
        second = copy.deepcopy(p["simulation"])
        second.pop("replay")
        p["second_case"] = second
        p["verdicts"]["second_case_vs_measured"] = copy.deepcopy(p["verdicts"]["simulation_vs_measured"])
        for pair, group in p["verdicts"].items():
            for q, v in group.items():
                v["held_out"] = not (pair == "second_case_vs_measured" and q == "reduction_ratio")
    return to_v5(to_v4(to_v3(d)))


def written_energy(passed_kg: float) -> dict:
    """An energy account that closes, written by hand: 700 J came in for each kilogram passed."""
    e = {"given_j": 720.0, "returned_j": -40.0, "gravity_j": 20.0, "feed_j": 0.0, "breaks_j": 450.0, "sliding_rock_j": 40.0, "sliding_plates_j": 60.0,
         "damping_rock_j": 30.0, "damping_plates_j": 20.0, "rolling_rock_j": 50.0, "rolling_plates_j": 45.0, "discharge_j": 1.0, "held_j": 3.9, "time_step_j": 0.1,
         "balance_residual_j": 0.0}
    e = {k: v * max(passed_kg, 1.0) for k, v in e.items()}
    return {**e, "breaks_by_size": [{"from_mm": 4.0, "to_mm": 5.65685, "events": 40, "released_j": 0.25 * e["breaks_j"]},
                                    {"from_mm": 45.2548, "to_mm": 64.0, "events": 4, "released_j": 0.75 * e["breaks_j"]}]}


def to_v5(d: dict) -> dict:
    """The keys of 5.0.0 added by hand to a document of 4.0.2: the names of the three cases with the rolling spring, the law of each model and
    the energy account of each run."""
    d["schema"] = "chancadem.dem.run/v5"
    for name, model in ((PRODUCT, d["model"]), (SECOND, d["second_case"]["model"]), (THIRD, d["third_case"]["model"])):
        model.update(package_settings=name, rolling_law="spring", rolling_law_source="the law of the package")
    d["incomplete"] = sorted(r.replace("/", "_spring/") if "_spring/" not in r else r for r in d["incomplete"])
    for p in d["points"]:
        for block in ("simulation", "second_case", "third_case"):
            p[block]["energy"] = written_energy(p[block]["mass_passed_kg"])
    return d


def to_v4(d: dict) -> dict:
    """The keys of 4.0.0 added by hand to a document of 3.0.0: what left over the walls in every block and attempt, the rate the chamber kept
    in every block, and the third case's throughput verdict `imposed` or `held_back`."""
    d["schema"] = "chancadem.dem.run/v4"
    band = d["bands"]["throughput_relative"]
    for p in d["points"]:
        for block in ("simulation", "second_case", "third_case"):
            b = p[block]
            b.update(escaped_spheres=0, escaped_kg=0.0)
            for a in b["attempts"]:
                a.update(escaped_spheres=0, escaped_kg=0.0)
            rate, throughput = b["feed"]["rate_kg_h"], b["throughput_kg_h"]
            ratio = None if rate is None or throughput is None else throughput / rate
            b.update(rate_ratio=ratio, kept_up=None if ratio is None else ratio >= 1.0 - band)
        t = p["verdicts"]["third_case_vs_measured"]["throughput"]
        if t["verdict"] == "imposed" and p["third_case"]["kept_up"] is False:
            t.update(verdict="held_back", basis="feed_rate_held_back")
    return d


def to_v3(d: dict) -> dict:
    """The keys of 3.0.0 added by hand to a document of 2.0.0: how each case feeds, the feed of each run, the third case and its verdicts."""
    d["schema"] = "chancadem.dem.run/v3"
    for model in (d["model"], d["second_case"]["model"]):
        model.update({k: v for k, v in written_model(model["package_settings"], model["open_side_mm"], model["throw_mm"]).items() if k.startswith("feed")})
    d["third_case"] = {"model": written_model(THIRD, d["model"]["open_side_mm"], d["model"]["throw_mm"], rate="measured"),
                       "rate_source": "Fig. 14a, p. 12", "imposed": ["throughput"], "held_out": ["net_power", "reduction_ratio"]}
    for p in d["points"]:
        for block in ("simulation", "second_case"):
            p[block].update(feed={"level_height_mm": 226.7, "rate_kg_h": None}, level_waits=4)
        third = copy.deepcopy(p["second_case"])
        third["feed"] = {"level_height_mm": 226.7, "rate_kg_h": p["measured"]["throughput_kg_h"]["value"]}
        p["third_case"] = third
        group = copy.deepcopy(p["verdicts"]["simulation_vs_measured"])
        for q, v in group.items():
            v["held_out"] = q != "throughput"
        t = group["throughput"]
        if t["verdict"] != "not compared":
            t.update(verdict="imposed", basis="feed_rate_imposed", resolved=None, edge_distance_se=None)
        elif t["basis"] not in ("run_incomplete", "no_window"):
            t.update(basis="run_incomplete")
        p["verdicts"]["third_case_vs_measured"] = group
    return d


def new_shape_sample() -> dict:
    """The shape of 5.0.0 on the provider tree's document (the released 4.0.2 one until the runs of 5.0.0 are baked)."""
    path = cs.DERIVED_ROOTS["fixture"] / DOC_REL
    if not path.is_file():
        pytest.fail(f"missing {path}: the provider tree copies the released document (run.py fixtures)")
    return upgraded(cs.load_json(path))


def test_the_schema_at_5_0_0_accepts_the_new_shape_and_states_its_version():
    schema = cs.load_json(cs.SCHEMAS / "dem-run.schema.json")
    assert "dem-run 5.0.0" in schema["description"] and schema["properties"]["schema"]["const"] == "chancadem.dem.run/v5"
    assert {"model", "second_case", "third_case", "limits"} <= set(schema["required"])
    assert cs.errors("dem-run", new_shape_sample()) == []


def test_adversarial_the_schema_refuses_a_document_that_lacks_a_block_of_the_new_shape_or_breaks_one():
    good = new_shape_sample()
    assert cs.errors("dem-run", good) == []

    def refused(change, part: str):
        bad = copy.deepcopy(good)
        change(bad)
        problems = cs.errors("dem-run", bad)
        assert problems and any(part in e for e in problems), (part, problems[:3])

    refused(lambda d: d.pop("model"), "model")
    refused(lambda d: d.pop("second_case"), "second_case")
    refused(lambda d: d.pop("limits"), "limits")
    refused(lambda d: d["points"][1].pop("second_case"), "second_case")
    refused(lambda d: d["points"][0]["verdicts"].pop("second_case_vs_measured"), "second_case_vs_measured")
    refused(lambda d: d["points"][2]["verdicts"]["simulation_vs_measured"]["throughput"].pop("held_out"), "held_out")
    refused(lambda d: d["points"][0]["verdicts"]["second_case_vs_measured"]["net_power"].update(held_out="yes"), "held_out")
    refused(lambda d: d["limits"][2].update(code="throw_is_vague"), "code")                         # a code outside the set
    refused(lambda d: d["limits"].pop(), "limits")                                                    # a missing code
    refused(lambda d: d["limits"].append(copy.deepcopy(d["limits"][0])), "limits")                  # a code twice
    refused(lambda d: d["limits"][1].update(source=""), "source")                                     # an empty source
    refused(lambda d: d["model"].pop("failure_overlap"), "failure_overlap")
    refused(lambda d: d["second_case"]["model"]["contact"].pop("e_star_ore_steel_pa"), "e_star_ore_steel_pa")
    refused(lambda d: d["second_case"].update(held_out=["throughput"]), "held_out")
    refused(lambda d: d["second_case"]["observation"].update(quantity="the_throw"), "quantity")
    refused(lambda d: d["points"][0]["second_case"].update(replay=None), "replay")                  # the second case has no replay file
    refused(lambda d: d["points"][0]["simulation"]["breakage"].pop("forced_breaks"), "forced_breaks")
    refused(lambda d: d["points"][0]["second_case"]["breakage"].pop("kept_load"), "kept_load")
    refused(lambda d: d.update(incomplete=["63-52"]), "incomplete")                                  # the runs are named by case and point
    refused(lambda d: d["model"].update(package_settings=SECOND), "package_settings")
    refused(lambda d: d["third_case"]["model"].update(package_settings=PRODUCT), "package_settings")
    refused(lambda d: d["model"].update(package_settings="single_particle"), "package_settings")      # the name of the torque of 0.21.000
    for model in (lambda d: d["model"], lambda d: d["second_case"]["model"], lambda d: d["third_case"]["model"]):         # 5.0.0: the law of the rolling resistance
        refused(lambda d, model=model: model(d).pop("rolling_law"), "rolling_law")
        refused(lambda d, model=model: model(d).pop("rolling_law_source"), "rolling_law_source")
        refused(lambda d, model=model: model(d).update(rolling_law="none"), "rolling_law")
    refused(lambda d: d["points"][1]["verdicts"].pop("third_case_vs_measured"), "third_case_vs_measured")
    refused(lambda d: d["points"][2]["simulation"].pop("level_waits"), "level_waits")
    refused(lambda d: d["points"][1]["third_case"].pop("feed"), "feed")
    refused(lambda d: d["points"][0]["second_case"]["feed"].pop("rate_kg_h"), "rate_kg_h")
    refused(lambda d: d["third_case"].update(held_out=["net_power"]), "held_out")
    for block in ("simulation", "second_case", "third_case"):                                   # 5.0.0: where the energy of the run went
        refused(lambda d, block=block: d["points"][1][block].pop("energy"), "energy")
        refused(lambda d, block=block: d["points"][1][block].update(energy=None), "energy")
        for key in written_energy(1.0):
            refused(lambda d, block=block, key=key: d["points"][1][block]["energy"].pop(key), key)
        refused(lambda d, block=block: d["points"][0][block]["energy"].update(returned_j=5.0), "returned_j")                # what the plates get back is zero or below
        refused(lambda d, block=block: d["points"][0][block]["energy"].update(siblings_j=0.0), "siblings_j")
        refused(lambda d, block=block: d["points"][0][block]["energy"]["breaks_by_size"][0].update(events=0), "events")     # a class without a break is left out
    for block in ("simulation", "second_case", "third_case"):                                   # 4.0.0: the escape record and the rate the chamber kept
        for key in ("escaped_spheres", "escaped_kg", "rate_ratio", "kept_up"):
            refused(lambda d, block=block, key=key: d["points"][1][block].pop(key), key)
        refused(lambda d, block=block: d["points"][0][block]["attempts"][-1].pop("escaped_spheres"), "escaped_spheres")
        refused(lambda d, block=block: d["points"][0][block]["attempts"][-1].pop("escaped_kg"), "escaped_kg")
        refused(lambda d, block=block: d["points"][2][block].update(escaped_spheres=None), "escaped_spheres")
        refused(lambda d, block=block: d["points"][2][block].update(escaped_kg=-0.001), "escaped_kg")
        refused(lambda d, block=block: d["points"][2][block].update(escaped_spheres=1.5), "escaped_spheres")
        refused(lambda d, block=block: d["points"][2][block].update(kept_up="yes"), "kept_up")
        refused(lambda d, block=block: d["points"][2][block].update(rate_ratio="0.9"), "rate_ratio")
    t = good["points"][0]["verdicts"]["third_case_vs_measured"]["throughput"]
    assert cs.errors("dem-run", good) == [] and t["verdict"] in ("imposed", "held_back")
    ok = copy.deepcopy(good)                                                                      # held_back is a verdict of the third case's throughput
    ok["points"][0]["verdicts"]["third_case_vs_measured"]["throughput"].update(verdict="held_back", basis="feed_rate_held_back")
    assert cs.errors("dem-run", ok) == []
    refused(lambda d: d["points"][0]["verdicts"]["third_case_vs_measured"]["throughput"].update(verdict="held_back", basis="feed_rate_imposed"), "basis")
    refused(lambda d: d["points"][0]["verdicts"]["third_case_vs_measured"]["throughput"].update(verdict="imposed", basis="feed_rate_held_back"), "basis")
    refused(lambda d: d["points"][0]["verdicts"]["third_case_vs_measured"]["net_power"].update(verdict="held_back", basis="feed_rate_held_back"), "held_back")
    refused(lambda d: d["points"][0]["verdicts"]["simulation_vs_measured"]["throughput"].update(verdict="held_back", basis="feed_rate_held_back"), "held_back")


def test_adversarial_the_escape_record_and_the_rate_the_chamber_kept_follow_the_runs(doc_root):
    """DM-032, DM-033: every block and attempt states what left over the walls, never null; a block fed at a rate states the ratio of its
    throughput to it and whether the chamber kept up; the throughput verdict of the third case is imposed exactly when it did and held_back
    exactly when it did not, never the other way; each planted violation is found by the rules."""
    _, doc = doc_root
    assert escape_errors(doc) == [] and verdict_errors(doc) == []
    i = next(i for i, p in enumerate(doc["points"]) if p["third_case"]["kept_up"] is not None)

    def found(rule, change) -> list[str]:
        bad = copy.deepcopy(doc)
        change(bad)
        return rule(bad)

    third = lambda d: d["points"][i]["third_case"]                                             # noqa: E731
    verdict = lambda d: d["points"][i]["verdicts"]["third_case_vs_measured"]["throughput"]     # noqa: E731
    assert any("escaped_spheres" in e for e in found(escape_errors, lambda d: third(d).update(escaped_spheres=None)))
    assert any("escaped_kg" in e for e in found(escape_errors, lambda d: third(d).update(escaped_kg=0.5, escaped_spheres=0)))
    assert any("final attempt" in e for e in found(escape_errors, lambda d: third(d).update(escaped_spheres=third(d)["escaped_spheres"] + 3, escaped_kg=1.0)))
    assert any("rate_ratio" in e for e in found(escape_errors, lambda d: third(d).update(rate_ratio=third(d)["rate_ratio"] * 1.5)))
    assert any("kept_up" in e for e in found(escape_errors, lambda d: third(d).update(kept_up=not third(d)["kept_up"])))
    assert any("without a rate" in e for e in found(escape_errors, lambda d: d["points"][i]["simulation"].update(rate_ratio=1.0, kept_up=True)))
    kept = third(doc)["kept_up"]
    wrong = ("held_back", "feed_rate_held_back") if kept else ("imposed", "feed_rate_imposed")
    assert any("kept_up" in e for e in found(verdict_errors, lambda d: verdict(d).update(verdict=wrong[0], basis=wrong[1])))
    for word in ("met", "not met"):                                                              # a held-back throughput is never read as a band decision
        assert any("must be imposed" in e for e in found(verdict_errors, lambda d: verdict(d).update(verdict=word, basis=None, resolved=True, edge_distance_se=1.0)))


# --- the third case at 3.0.0 (D1 of #119) -----------------------------------------------------------------------------------------

def third_case_errors(doc: dict) -> list[str]:
    """D1-3, D1-4: each point carries the third case in a block of its own with the product's keys and no replay; the document names the
    package's settings, the source of the rate, the imposed quantity and the held-out ones; the third case's model is the product's but
    for the rate."""
    out: list[str] = []
    tc = doc["third_case"]
    if tc["model"]["package_settings"] != THIRD or tc["model"]["feed_rate"] != "measured":
        out.append("the third model is not the package's settings fed at the measured rate")
    if not tc["rate_source"] or tc["rate_source"] != tc["model"]["feed_rate_source"]:
        out.append("the third case's rate has no source, or not its model's")
    if (tc["imposed"], tc["held_out"]) != (["throughput"], ["net_power", "reduction_ratio"]):
        out.append(f"the third case imposes {tc['imposed']} and holds out {tc['held_out']}")
    same = ("contact", "retained_load_fraction", "failure_overlap", "throw_mm", "open_side_mm", "nip_angle_deg", "feed", "feed_level")
    for k in same:
        if tc["model"][k] != doc["model"][k]:
            out.append(f"the third case's model differs from the product's in {k}")
    for p in doc["points"]:
        a, c = p["simulation"], p["third_case"]
        if c is a or c == a:
            out.append(f"{p['id']}: the third case is the product's block")
        if "replay" in c:
            out.append(f"{p['id']}: the third case has a replay (no replay file is written for it)")
        if set(a) - {"replay"} != set(c):
            out.append(f"{p['id']}: the third case's block does not hold the product's keys")
    return out


def test_adversarial_every_point_carries_the_third_case_and_its_throughput_is_imposed(doc_root):
    """D1-3, D1-4, D1-5: the third case in a block of its own; its throughput verdict imposed (never met or not met), nothing else imposed;
    each planted violation is found by the rules, and the schema refuses an imposed verdict outside the third case's throughput."""
    _, doc = doc_root
    assert third_case_errors(doc) == [] and verdict_errors(doc) == []
    for change, part in ((lambda d: d["points"][1].update(third_case=copy.deepcopy(d["points"][1]["simulation"])), "third case"),
                         (lambda d: d["points"][0]["third_case"].update(replay=None), "replay"),
                         (lambda d: d["third_case"].update(rate_source=""), "rate"),
                         (lambda d: d["third_case"]["model"].update(throw_mm=d["model"]["throw_mm"] + 1.0), "throw_mm"),
                         (lambda d: d["third_case"].update(imposed=["net_power"]), "imposes")):
        bad = copy.deepcopy(doc)
        change(bad)
        found = third_case_errors(bad)
        assert found and any(part in e for e in found), (part, found)
    done = [i for i, p in enumerate(doc["points"]) if p["verdicts"]["third_case_vs_measured"]["throughput"]["verdict"] == "imposed"]
    assert done, "no point of the sample has an imposed throughput"
    i = done[0]

    def found_by_rules(change) -> list[str]:
        bad = copy.deepcopy(doc)
        change(bad)
        return verdict_errors(bad)

    def as_band(v):                                                                        # the imposed verdict rewritten as a band decision
        v.update(verdict="met" if abs(v["relative_error"]) <= v["band"] else "not met", basis=None, resolved=True, edge_distance_se=1.0)

    assert any("must be imposed" in e for e in found_by_rules(lambda d: as_band(d["points"][i]["verdicts"]["third_case_vs_measured"]["throughput"])))
    assert any("imposed outside" in e for e in found_by_rules(
        lambda d: d["points"][i]["verdicts"]["simulation_vs_measured"]["throughput"].update(verdict="imposed", basis="feed_rate_imposed")))
    assert any("relative_error" in e for e in found_by_rules(
        lambda d: d["points"][i]["verdicts"]["third_case_vs_measured"]["throughput"].update(relative_error=0.0)))
    assert any("held_out" in e for e in found_by_rules(
        lambda d: d["points"][i]["verdicts"]["third_case_vs_measured"]["net_power"].update(held_out=False)))

    def refused(change, part: str):
        bad = copy.deepcopy(doc)
        change(bad)
        problems = cs.errors("dem-run", bad)
        assert problems and any(part in e for e in problems), (part, problems[:3])

    refused(lambda d: d["points"][i]["verdicts"]["simulation_vs_measured"]["throughput"].update(verdict="imposed"), "imposed")
    refused(lambda d: d["points"][i]["verdicts"]["third_case_vs_measured"]["net_power"].update(verdict="imposed"), "imposed")
    refused(lambda d: d["points"][i]["verdicts"]["third_case_vs_measured"]["throughput"].update(verdict="met", basis=None), "met")
    refused(lambda d: d["points"][i]["verdicts"]["third_case_vs_measured"]["throughput"].update(held_out=True), "held_out")
    refused(lambda d: d["points"][0].pop("third_case"), "third_case")
    refused(lambda d: d.pop("third_case"), "third_case")
    refused(lambda d: d["third_case"]["model"].update(feed_rate=None), "measured")
    refused(lambda d: d["points"][0]["third_case"].pop("feed"), "feed")
    refused(lambda d: d["model"].update(feed="by_level", feed_level=None), "feed_level")
    refused(lambda d: d["model"].update(feed_rate_source="a source of a rate it does not have"), "feed_rate_source")
