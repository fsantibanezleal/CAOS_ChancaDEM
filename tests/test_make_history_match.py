"""The generator of the history-matching tables, macros and figures of the technical report
(manuscripts/comminution-studio/figures/make_history_match.py).

It writes the seven-parameter study's outputs from ``data/derived/dem/history-match.json`` (byte for byte as before) and, when the size-law
study's document exists and is not pending, the same set under the prefix ``hmsl`` plus the design table, kill 4 and the edge reading and
one table that sets the two studies side by side. The size-law side is built and tested against the committed contract fixture
``tests/fixtures/dem/history-match-size-law-planted.json`` (synthetic numbers; the real document is baked by the release)
and wave files that the tests plant. Every run writes into a temporary root (the module's ``HERE`` and ``mt.OUT`` are redirected).
"""
from __future__ import annotations

import contextlib
import copy
import importlib
import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "manuscripts" / "comminution-studio" / "figures"
TABLES_REL = "manuscripts/comminution-studio/tex/tables"
FIXTURE = ROOT / "tests" / "fixtures" / "dem" / "history-match-size-law-planted.json"

sys.path.insert(0, str(FIGURES))
gen = importlib.import_module("make_history_match")
barrios = importlib.import_module("crushdem.cases.barrios2020")
mt = gen.mt

SIZE_LAW_TABLES = ("space", "region", "runs", "held", "outcome", "edges", "signal", "sensitivity", "design", "size")
SIZE_LAW_FIGURES = ("region", "plane")
RELEASED_8 = {"fracture_energy_scale": 1.0, "damage_gamma": 2.0, "restitution_ore_ore": 0.30, "restitution_ore_steel": 0.25,
            "rolling_friction_scale": 1.0, "throw_m": 0.010, "nip_angle_deg": 20.0, "size_exponent": 1.82}
CAL_FILES = ("wave-01.json", "wave-02.json", "wave-03.json", "wave-04.json")
HELD_FILES = ("wave-04-31.5-26.5.json", "wave-04-16-13.2.json")
# the design each planted wave file carries: every method of history_match.DESIGN_METHODS, a fallback of each source
DESIGNS = {
    "wave-01.json": {"method": "maximin_latin_hypercube"},
    "wave-02.json": {"method": "empty_region_fallback", "source_wave": 1,
                     "fallback": {"source": "2026-12-12-screened", "pool": 4321, "rule_2026_12_12_non_implausible": 9000, "screen_kept": 4321,
                                  "pool_max_implausibility": None}},
    "wave-03.json": {"method": "empty_region_fallback", "source_wave": 2,
                     "fallback": {"source": "least_implausibility", "pool": 1000, "rule_2026_12_12_non_implausible": None, "screen_kept": None,
                                  "pool_max_implausibility": 4.5}},
    "wave-04.json": {"method": "non_implausible_rejection", "source_wave": 3},
    "wave-04-31.5-26.5.json": {"method": "non_implausible_rejection", "source_wave": 4},
    "wave-04-16-13.2.json": {"method": "non_implausible_rejection", "source_wave": 4},
}


def committed(rel: str) -> bytes:
    """The bytes of a file at HEAD."""
    return subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=ROOT, capture_output=True, check=True).stdout


def plant_waves(folder: Path, doc: dict) -> None:
    """The wave files a document names, with what the generator reads: runs[].wall_s and the design."""
    folder.mkdir(parents=True, exist_ok=True)
    for w in doc["calibration_waves"] + doc["held_out_waves"]:
        (folder / w["file"]).write_text(json.dumps({"runs": [{"id": r["id"], "wall_s": 100.0 + 7 * i} for i, r in enumerate(w["runs"])],
                                                    "design": {**DESIGNS[w["file"]], "points": []}}), encoding="utf-8")


def agreeing(doc: dict) -> dict:
    """The fixture with the stated region of its last wave set to what the pipeline's own functions give on its runs (the fixture's numbers are
    planted, so its stated region would not agree with a refit, which the generator refuses)."""
    doc = copy.deepcopy(doc)
    region = gen.hm.analyse(gen._waves_of(doc), gen._space_of(doc), len(doc["calibration_waves"]))
    stated = doc["calibration_waves"][-1]["regions_by_rule"][doc["primary_rule"]]
    survivors = region.non_implausible or 0                  # None when no emulator is fitted
    stated.update(candidates=gen.hm.N_CANDIDATES, non_implausible=survivors, share=survivors / gen.hm.N_CANDIDATES,
                  screened_out=region.screened_out)
    return doc


def with_choke_screens(doc: dict) -> dict:
    """Waves with a screen that states everything, one that omits ``n`` (a wave with one label only) and two with none."""
    doc["calibration_waves"][1]["choke_screen"] = {"n_choked": 3, "ruled_out": 1200}
    doc["calibration_waves"][2]["choke_screen"] = {"n": 27, "n_choked": 4, "ruled_out": 900}
    return doc


def empty_study(doc: dict) -> dict:
    """The lists a size-law document may leave empty: no point meets at one feed or at both, a held-out run without ratios, a wave whose primary
    region is empty with no predicted ratio and no closest run, the edge reading with no point."""
    doc = copy.deepcopy(doc)
    v = doc["verdict"]
    v["clause_2"].update(met=False, points_meeting={"31.5/26.5": ["p1"], "16/13.2": []}, points_meeting_at_every_feed=[])
    v["kills"]["size_law_not_carrying"] = {"fired": True, "points_meeting_at_every_feed": []}
    v["edge"].update(points=[], at_edge=None)
    v["result"] = "killed"
    first = doc["held_out_waves"][0]["runs"][2]
    first.update(ratios=None, meets=None, entry=None)
    for wave in (doc["calibration_waves"][0],):
        wave["closest_run"] = None
        wave["predicted_ratio"] = None
        for reg in wave["regions_by_rule"].values():
            reg.update(non_implausible=0, share=0.0, reason="the region is empty", screened_out=None)
    doc["calibration_waves"][-1]["predicted_ratio"] = None
    v["clause_1"]["closest_run"] = None
    return doc


class Sandbox:
    """The module's paths redirected into a temporary root: the tables and figures go there, the documents and wave folders are the test's."""

    def __init__(self, root: Path):
        self.root, self.mp = root, pytest.MonkeyPatch()
        self.tables, self.figs = root / "tables", root / "figures"
        self.tables.mkdir(parents=True, exist_ok=True)
        self.figs.mkdir(parents=True, exist_ok=True)
        self.mp.setattr(mt, "OUT", self.tables)
        self.mp.setattr(gen, "HERE", self.figs)

    def size_law(self, doc: dict | None, name: str = "sl") -> None:
        folder = self.root / name
        self.mp.setattr(gen, "DOC_SL", folder / "history-match-size-law.json")
        self.mp.setattr(gen, "WAVES_SL", folder / "waves")
        if doc is not None:
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "history-match-size-law.json").write_text(json.dumps(doc), encoding="utf-8")
            plant_waves(folder / "waves", doc)

    def close(self) -> None:
        self.mp.undo()


def macros(path: Path) -> dict[str, str]:
    return dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{(.*)\}", path.read_text(encoding="utf-8")))


def run_size_law(tmp_path_factory, doc: dict, name: str) -> tuple[Path, Path, dict]:
    """write_study for the size-law study on a (planted) document: the tables folder, the figures folder and the document used."""
    root = tmp_path_factory.mktemp(name)
    box = Sandbox(root)
    try:
        box.size_law(doc, name)
        gen.write_study(doc, gen.size_law())
    finally:
        box.close()
    return box.tables, box.figs, doc


@pytest.fixture(scope="module")
def full(tmp_path_factory):
    """The size-law fixture, planted wave files, screens of every kind: everything the study writes."""
    doc = with_choke_screens(agreeing(json.loads(FIXTURE.read_text(encoding="utf-8"))))
    return run_size_law(tmp_path_factory, doc, "full")


@pytest.fixture(scope="module")
def empty(tmp_path_factory):
    """The same study with every list that may be empty empty and the blocks that may be null null."""
    doc = empty_study(agreeing(json.loads(FIXTURE.read_text(encoding="utf-8"))))
    return run_size_law(tmp_path_factory, doc, "empty")


@pytest.fixture(scope="module")
def seven_run(tmp_path_factory):
    """main() on the committed tree with no size-law document: what it writes and what it prints."""
    root = tmp_path_factory.mktemp("seven")
    box = Sandbox(root)
    buf = io.StringIO()
    try:
        box.size_law(None)
        with contextlib.redirect_stdout(buf):
            gen.main()
    finally:
        box.close()
    return box.tables, box.figs, buf.getvalue()


# --- the size-law study writes everything --------------------------------------------------------------------------------------------------

def test_size_law_writes_every_table_macro_file_and_figure(full):
    tables, figs, _ = full
    for t in SIZE_LAW_TABLES:
        assert (tables / f"tab-hmsl-{t}.tex").read_text(encoding="utf-8").count("\\toprule") == 1, t
    assert (tables / "numbers-history-match-size-law.tex").stat().st_size > 0
    for f in SIZE_LAW_FIGURES:
        assert (figs / f"fig-hmsl-{f}.pdf").read_bytes().startswith(b"%PDF"), f
    assert not list(tables.glob("tab-hm-*.tex")), "the size-law study writes none of the first study's files"


def test_size_law_macros_are_letters_only_and_do_not_collide_with_the_first_study(full, seven_run):
    tables, _, _ = full
    text = (tables / "numbers-history-match-size-law.tex").read_text(encoding="utf-8")
    lines = [ln for ln in text.splitlines() if not ln.startswith("%")]
    assert lines and all(re.fullmatch(r"\\newcommand\{\\hmsl[A-Za-z]+\}\{.*\}", ln) for ln in lines)
    names = [re.match(r"\\newcommand\{\\([A-Za-z]+)\}", ln).group(1) for ln in lines]
    assert len(names) == len(set(names)), "a macro defined twice"
    first = set(macros(seven_run[0] / "numbers-history-match.tex"))
    assert not first & set(names)
    assert all(not n.startswith("hmsl") for n in first)


def test_size_law_macros_cover_the_first_study_names(full, seven_run):
    """Every macro of the first study that the size-law document supports exists under the other prefix (the near-empty runs of wave 3 and the
    redraw of the held-out design are facts of the first study, and a point has an ``OverPct`` macro only where it is over the limit)."""
    tables, _, _ = full
    sl = set(macros(tables / "numbers-history-match-size-law.tex"))
    first_only = {"Near", "RedrawGap"}
    missing = [n for n in macros(seven_run[0] / "numbers-history-match.tex")
               if "hmsl" + n[2:] not in sl and not any(n[2:].startswith(f) for f in first_only) and not n.endswith("OverPct")]
    assert not missing, missing


def test_a_point_over_the_throughput_limit_says_by_how_much_and_no_other_does(full, seven_run):
    """``<Feed>P<Digit>OverPct`` is the percentage by which a held-out run's throughput ratio is over the limit of the condition, recomputed here
    from each document; a point at or under the limit, or without ratios, has none."""
    tables, _, planted = full
    digit = ["Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"]
    first = json.loads((ROOT / "data" / "derived" / "dem" / "history-match.json").read_text(encoding="utf-8"))
    for prefix, doc, path in (("hm", first, seven_run[0] / "numbers-history-match.tex"), ("hmsl", planted, tables / "numbers-history-match-size-law.tex")):
        limit = doc["thresholds"]["held_out"]["throughput_max"]
        want = {f"{prefix}{gen.FEED_STEM[w['feed_class']]}P{digit[int(r['id'][1:])]}OverPct": f"{100 * (r['ratios']['throughput'] / limit - 1):.1f}"
                for w in doc["held_out_waves"] for r in w["runs"] if r["ratios"] is not None and r["ratios"]["throughput"] > limit}
        assert want and {n: v for n, v in macros(path).items() if n.endswith("OverPct")} == want


def test_edge_kill_four_and_size_parameter_macros_are_read_from_the_document(full):
    tables, _, doc = full
    m = macros(tables / "numbers-history-match-size-law.tex")
    edge = doc["verdict"]["edge"]
    size = next(p for p in doc["parameters"] if p["name"] == "size_exponent")
    assert m["hmslEdgeThreshold"] == f"{edge['threshold']:g}" == "2.25"
    assert m["hmslEdgeUpper"] == f"{edge['upper']:g}" and m["hmslEdgeMargin"] == f"{edge['margin']:g}"
    assert m["hmslEdgeAt"] == "yes" and m["hmslEdgeN"] == str(len(edge["points"]))
    assert m["hmslEdgePoints"] == " and ".join(f"{p['id']} at {p['size_exponent']:.2f}" for p in edge["points"])
    assert m["hmslKillFour"] == "not fired"
    assert (m["hmslSizeLo"], m["hmslSizeHi"], m["hmslSizeReleased"]) == (f"{size['low']:g}", f"{size['high']:g}", f"{size['released']:g}")
    assert m["hmslResult"] == "at the edge" and "_" not in m["hmslResult"]
    assert m["hmslNParams"] == "8" and m["hmslPackage"] == doc["crushdem"]


def test_design_table_and_macros_come_from_the_wave_files(full):
    tables, _, _ = full
    m = macros(tables / "numbers-history-match-size-law.tex")
    assert m["hmslNFallbackWaves"] == "2"
    assert m["hmslDesignOne"] == "maximin Latin hypercube"
    assert m["hmslDesignTwo"] == m["hmslDesignThree"] == "maximin subset of the fallback pool"
    assert m["hmslDesignFour"] == "maximin subset of the region"
    assert m["hmslFallbackPoolTwo"] == "4{,}321" and m["hmslFallbackPoolThree"] == "1{,}000"
    assert "FallbackPoolOne" not in "".join(m) and "FallbackPoolFour" not in "".join(m)
    assert m["hmslFallbackSourceTwo"] == "candidates admitted by the rule of 2026-12-12 and kept by the choke screen"
    assert m["hmslFallbackSourceThree"] == "the 1{,}000 candidates of least primary implausibility"
    assert m["hmslDesignHeldMid"] == "maximin subset of the region of wave 4"
    table = (tables / "tab-hmsl-design.tex").read_text(encoding="utf-8")
    rows = [ln for ln in table.splitlines() if ln.endswith("\\\\") and "Wave &" not in ln]
    assert len(rows) == 6                                          # four calibration waves and two held-out waves
    assert "$4{,}321$" in table and "$1{,}000$" in table and "maximin Latin hypercube" in table
    assert "the 1{,}000 candidates of least primary implausibility" in table


def test_held_table_has_the_size_exponent_column(full):
    tables, _, doc = full
    held = (tables / "tab-hmsl-held.tex").read_text(encoding="utf-8")
    assert "Size exponent" in held and held.count("&") % 8 == 0
    first = doc["held_out_waves"][0]["runs"][0]
    assert f"${first['values']['size_exponent']:.2f}$" in held
    assert "Size exponent" not in (full[0] / "tab-hmsl-region.tex").read_text(encoding="utf-8")


def test_outcome_table_has_the_four_kills_and_the_edge_reading(full):
    tables, _, doc = full
    out = (tables / "tab-hmsl-outcome.tex").read_text(encoding="utf-8")
    for label in ("Clause 1", "Clause 2", "Kill 1", "Kill 2", "Kill 3", "Kill 4", "Edge: threshold", "Edge: points", "Edge: reading", "Result"):
        assert label in out, label
    assert "$2.25$" in out and "$2.28$" in out and "$2.26$" in out and "at the edge" in out
    assert "at\\_edge" not in out
    space = (tables / "tab-hmsl-space.tex").read_text(encoding="utf-8")
    assert "size exponent of the fracture energy" in space
    assert len([ln for ln in space.splitlines() if ln.endswith("\\\\")]) == 1 + len(doc["parameters"]) == 9


def test_screens_that_are_missing_or_state_no_n_give_zero_and_dashes(full):
    tables, _, _ = full
    m = macros(tables / "numbers-history-match-size-law.tex")
    assert m["hmslScreenSeenOne"] == "0" and m["hmslScreenSeenTwo"] == "0" and m["hmslScreenSeenThree"] == "27"
    assert m["hmslScreenOutTwo"] == "1{,}200" and m["hmslScreenChokedTwo"] == "3"
    assert m["hmslScreenN"] == "0"                                  # the last wave has no screen
    region = (tables / "tab-hmsl-region.tex").read_text(encoding="utf-8")
    assert " -- \\\\" in region and "1200" in region and "900" in region


# --- every list that may be empty ----------------------------------------------------------------------------------------------------------

def test_empty_lists_and_null_blocks_write_every_file_and_say_none(empty):
    tables, figs, _ = empty
    for t in SIZE_LAW_TABLES:
        assert (tables / f"tab-hmsl-{t}.tex").is_file(), t
    for f in SIZE_LAW_FIGURES:
        assert (figs / f"fig-hmsl-{f}.pdf").is_file(), f
    m = macros(tables / "numbers-history-match-size-law.tex")
    assert m["hmslMeetFine"] == "none" and m["hmslMeetFineN"] == "0" and m["hmslMeetMid"] == "p1"
    assert m["hmslMeetBoth"] == "0"
    assert m["hmslEdgePoints"] == "none" and m["hmslEdgeN"] == "0" and m["hmslEdgeAt"] == "not evaluated"
    assert m["hmslKillFour"] == "fired" and m["hmslResult"] == "killed"
    assert m["hmslSharePrimOne"] == "0.00"                                         # wave 1: the region is empty
    assert m["hmslClosestOne"] == "none" and m["hmslClosestIdOne"] == "none"
    assert m["hmslPredTMin"] == "none" and m["hmslPredPMax"] == "none"             # the last wave has no predicted ratio
    assert m["hmslClosestId"] == "none" and m["hmslClosestI"] == "none"
    assert m["hmslHeldNoRatiosMid"] == "1"


def test_empty_study_tables_say_so(empty):
    tables, _, _ = empty
    out = (tables / "tab-hmsl-outcome.tex").read_text(encoding="utf-8")
    assert "Kill 4 & no point meets the held-out condition at both feeds & fired & points meeting at both feeds: none" in out
    assert "Edge: points" in out and "not evaluated" in out
    held = (tables / "tab-hmsl-held.tex").read_text(encoding="utf-8")
    assert "none & -- & -- & -- & --" in held


def test_a_region_with_no_survivor_gives_a_sensitivity_and_a_signal_table(tmp_path_factory):
    """The live refits on a document whose last region is empty and whose emulators fit nothing: ``none`` and ``--``, never an exception."""
    doc = json.loads(FIXTURE.read_text(encoding="utf-8"))
    for w in doc["calibration_waves"]:                       # no run enters an emulator: every ratio null
        for r in w["runs"]:
            r.update(ratios=None, entry=None, status="stalled")
    doc = agreeing(doc)
    doc["verdict"]["kills"]["parameter_outside_range"]["parameters"] = None
    tables, _, _ = run_size_law(tmp_path_factory, doc, "nofit")
    m = macros(tables / "numbers-history-match-size-law.tex")
    assert m["hmslLooTMs"] == "none" and m["hmslSigPrimOne"] == "none" and m["hmslNNearUniform"] == "0"
    assert m["hmslNOutside"] == "0" and m["hmslEdgeMaxName"] == "none"
    assert "--" in (tables / "tab-hmsl-sensitivity.tex").read_text(encoding="utf-8")
    assert "none & -- & -- & -- & -- & -- & -- & --" in (tables / "tab-hmsl-edges.tex").read_text(encoding="utf-8")


# --- the document's absence, its pending state, a missing wave file, a disagreement -----------------------------------------------------------

@pytest.fixture
def stub_study(monkeypatch, tmp_path):
    """main() with the studies' writers recorded instead of run (the seven-parameter refit takes seconds; its bytes are tested below)."""
    calls: list[str] = []
    monkeypatch.setattr(mt, "OUT", tmp_path / "tables")
    monkeypatch.setattr(gen, "HERE", tmp_path / "figs")
    monkeypatch.setattr(gen, "write_study", lambda doc, st: calls.append(st.stem))
    monkeypatch.setattr(gen, "tab_studies", lambda a, b: calls.append("studies"))
    return calls


def test_a_pending_size_law_document_writes_none_and_says_why(stub_study, monkeypatch, tmp_path, capsys):
    pending = copy.deepcopy(json.loads(FIXTURE.read_text(encoding="utf-8")))
    pending["verdict"].update(result="pending", pending_reason="wave files missing or not analysed: wave-04.json")
    path = tmp_path / "history-match-size-law.json"
    path.write_text(json.dumps(pending), encoding="utf-8")
    monkeypatch.setattr(gen, "DOC_SL", path)
    gen.main()                                                       # returns: exit status 0
    assert stub_study == ["hm"]
    out = capsys.readouterr().out
    assert "the size-law outputs were not written" in out and "pending" in out and "wave-04.json" in out
    assert not list((tmp_path / "tables").glob("*hmsl*")) and not (tmp_path / "tables" / "tab-hm-studies.tex").exists()


def test_no_size_law_document_writes_none_and_says_why(stub_study, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(gen, "DOC_SL", tmp_path / "absent" / "history-match-size-law.json")
    gen.main()
    assert stub_study == ["hm"]
    out = capsys.readouterr().out
    assert "the size-law outputs were not written" in out and "does not exist" in out
    assert not list((tmp_path / "tables").glob("*hmsl*")) and not (tmp_path / "tables" / "tab-hm-studies.tex").exists()


def test_a_usable_size_law_document_is_written_after_the_first_study(stub_study, monkeypatch, tmp_path):
    path = tmp_path / "history-match-size-law.json"
    shutil.copy(FIXTURE, path)
    monkeypatch.setattr(gen, "DOC_SL", path)
    gen.main()
    assert stub_study == ["hm", "hmsl", "studies"]


@pytest.mark.parametrize("which", ["seven", "size-law"])
def test_a_wave_file_the_document_names_but_is_absent_exits_one_naming_it(tmp_path, capsys, which):
    doc = agreeing(json.loads(FIXTURE.read_text(encoding="utf-8")))
    folder = tmp_path / "waves"
    plant_waves(folder, doc)
    (folder / "wave-03.json").unlink()
    st = gen.Study(tmp_path / "doc.json", folder, "hmsl", "hmsl", "numbers-x", which == "size-law")
    with pytest.raises(SystemExit) as exc:
        gen.numbers(doc, st)
    assert exc.value.code == 1
    assert "wave-03.json" in capsys.readouterr().err


def test_a_live_region_that_differs_from_the_document_is_refused():
    doc = json.loads(FIXTURE.read_text(encoding="utf-8"))
    with pytest.raises(SystemExit, match="disagree"):
        gen.live(doc, gen.size_law())


# --- the first study is unchanged, byte for byte -------------------------------------------------------------------------------------------

def test_the_first_study_writes_the_committed_bytes(seven_run):
    tables, figs, printed = seven_run
    # tab-hm-studies sets the two studies side by side: committed once both documents exist, and not an output of the first study alone.
    # tab-hm-product is written by make_run_products.py from the product sizes of both studies (tests/test_hm_products.py)
    others = {"tab-hm-studies.tex", "tab-hm-product.tex"}
    names = sorted(p.name for p in (ROOT / TABLES_REL).glob("tab-hm-*.tex") if p.name not in others) + ["numbers-history-match.tex"]
    assert len(names) >= 11
    for name in names:
        assert (tables / name).read_bytes() == committed(f"{TABLES_REL}/{name}"), name
    assert "the size-law outputs were not written" in printed
    assert not list(tables.glob("*hmsl*")) and not (tables / "tab-hm-studies.tex").exists()
    assert not list(figs.glob("fig-hmsl-*"))


def test_the_first_study_figures_are_the_committed_ones_but_for_the_creation_date(seven_run, tmp_path):
    """The PDFs carry a creation date: the page count and, where pdftotext is installed, the extracted text are compared."""
    _, figs, _ = seven_run
    pdftotext = shutil.which("pdftotext")
    for name in ("fig-hm-region.pdf", "fig-hm-plane.pdf"):
        old = tmp_path / ("old-" + name)
        old.write_bytes(committed(f"manuscripts/comminution-studio/figures/{name}"))
        new = figs / name
        pages = [len(re.findall(rb"/Type\s*/Page\b", p.read_bytes())) for p in (old, new)]
        assert pages[0] == pages[1] == 1, name
        if pdftotext:
            text = [subprocess.run([pdftotext, str(p), "-"], capture_output=True, text=True, check=True).stdout for p in (old, new)]
            assert text[0] == text[1] and text[0].strip(), name


# --- the two studies side by side ----------------------------------------------------------------------------------------------------------

def test_the_studies_table_sets_the_two_side_by_side(tmp_path, monkeypatch):
    monkeypatch.setattr(mt, "OUT", tmp_path)
    doc7 = json.loads((ROOT / "data" / "derived" / "dem" / "history-match.json").read_text(encoding="utf-8"))
    doc_sl = json.loads(FIXTURE.read_text(encoding="utf-8"))
    gen.tab_studies(doc7, doc_sl)
    text = (tmp_path / "tab-hm-studies.tex").read_text(encoding="utf-8")
    rows = [ln for ln in text.splitlines() if ln.endswith("\\\\") and not ln.startswith("Quantity")]
    assert len(rows) == 2 + 4 + 4 + 1                              # package, parameters, four wave shares, closest, clauses, both feeds, result
    for label in ("Package crushdem", "Parameters", "Region, primary rule, wave 1", "Closest calibration run", "Clause 1", "Clause 2",
                  "Points meeting the held-out condition at both feeds", "Result"):
        assert any(r.startswith(label) for r in rows), label
    assert all(r.count("&") == 2 for r in rows)
    assert doc7["crushdem"] in text and doc_sl["crushdem"] in text
    assert "at the edge" in text and doc7["verdict"]["result"] in text
    pdfless = [ln for ln in rows if ln.startswith("Parameters")][0]
    assert f"{len(doc7['parameters'])} & {len(doc_sl['parameters'])}" in pdfless


# --- nothing a reader should not see -------------------------------------------------------------------------------------------------------

FORBIDDEN = re.compile(r"decision|state[ -]of[ -]the[ -]art|\bsota\b|\bBS-\d|\btiers?\b|classical|\u2014|\u2192", re.IGNORECASE)


def test_no_internal_word_in_a_generated_file(full, empty, seven_run):
    for tables in (full[0], empty[0], seven_run[0]):
        for path in tables.glob("*.tex"):
            if path.name.startswith(("tab-contracts", "numbers-contracts", "schema-")):
                continue                                           # the contracts' own tables, not this generator's
            assert not FORBIDDEN.search(path.read_text(encoding="utf-8")), path.name


# --- why a calibration wave had an empty region and what the next one was drawn from (the design after an empty region, DM-057) -------

def test_an_empty_region_before_the_last_wave_states_its_reason_and_the_next_waves_pool(empty):
    """Wave 1 of the empty study has an empty primary region: its least implausibility, the ratio its throughput emulator reverts to, its
    complete and choked runs, and the counts of the fallback pool of wave 2 (from wave 2's file), each read, never typed."""
    tables, _, doc = empty
    m = macros(tables / "numbers-history-match-size-law.tex")
    assert m["hmslNEmptyWaves"] == "1"
    wave = doc["calibration_waves"][0]
    complete = [r["ratios"]["throughput"] for r in wave["runs"] if r["entry"] == "complete" and r["ratios"] is not None]
    choked = [r["ratios"]["throughput"] for r in wave["runs"] if r["entry"] == "choked" and r["ratios"] is not None]
    assert m["hmslCompleteNOne"] == str(len(complete)) and m["hmslChokedNOne"] == str(len(choked))
    assert m["hmslCompleteTLoOne"] == (f"{min(complete):.2f}" if complete else "none")
    assert m["hmslCompleteTHiOne"] == (f"{max(complete):.2f}" if complete else "none")
    assert m["hmslChokedTHiOne"] == (f"{max(choked):.2f}" if choked else "none")
    fb = DESIGNS["wave-02.json"]["fallback"]
    assert m["hmslFallbackRuleCountTwo"] == f"{fb['rule_2026_12_12_non_implausible']:,}".replace(",", "{,}")
    assert m["hmslFallbackScreenKeptTwo"] == f"{fb['screen_kept']:,}".replace(",", "{,}")
    for name in ("hmslLeastIOne", "hmslEmuTOne"):
        assert m[name] == "none" or float(m[name]) > 0.0, (name, m[name])
    assert m["hmslEmuSigOne"] == "none" or float(m["hmslEmuSigOne"]) > 0.0


def test_no_empty_region_gives_zero_and_no_wave_macro(full):
    tables, _, _ = full
    m = macros(tables / "numbers-history-match-size-law.tex")
    assert m["hmslNEmptyWaves"] == "0"
    assert not [k for k in m if k.startswith(("hmslLeastI", "hmslEmuT", "hmslFallbackRuleCount"))]


def test_the_size_exponent_of_the_survivors_and_of_those_in_the_box_is_counted_by_fifths(tmp_path, monkeypatch):
    """Five survivors by hand: exponents 1.30, 1.40, 1.60, 1.90 and 2.30; the first three have emulated ratios in the box."""
    monkeypatch.setattr(mt, "OUT", tmp_path)
    space = gen.hm.parameter_space(released=RELEASED_8, kind="size-law")
    names = list(space.names)
    u = gen.np.full((5, 8), 0.5)
    u[:, names.index("size_exponent")] = [0.0, 0.1, 0.3, 0.6, 1.0]
    u[:, names.index("fracture_energy_scale")] = [0.25, 0.5, 1.0, 0.0, 0.0]                 # 0.5 x 16^u: 1, 2, 8; the two outside the box 0.5
    region = SimpleNamespace(survivors=u, non_implausible=5, survivor_means={
        "throughput": gen.np.log([1.0, 0.9, 1.2, 1.5, 1.6]), "net_power": gen.np.log([1.0, 0.8, 1.2, 1.0, 1.0])})
    macros = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{(.*)\}", "\n".join(gen.size_exponent_live(region, space, gen.size_law()))))
    exact = [gen.np.exp(barrios.paper_ore(phi=x, route="fig6a")[1]["fit_residual_ln"][2]) for x in (1.30, 1.40, 1.60)]
    fine = [q * k for q, k in zip(exact, (1.0, 2.0, 8.0))]
    assert macros == {"hmslSurvSizeMedian": "1.60", "hmslSurvSizeBelow": "60.0", "hmslBoxSizeMedian": "1.40", "hmslBoxSizeBelow": "100.0",
                      "hmslBoxSizeMax": "1.60", "hmslBoxScaleLo": "1.00", "hmslBoxScaleMedian": "2.00", "hmslBoxScaleHi": "8.00",
                      # the finest class: the refit's ratio at 1.30, 1.40 and 1.60 (0.301, 0.316, 0.347) times the scale
                      "hmslBoxFineLo": "%.2f" % fine[0], "hmslBoxFineMedian": "%.2f" % fine[1], "hmslBoxFineHi": "%.2f" % fine[2]}
    assert 0.25 < fine[0] < 0.35 and fine[2] > 2.5
    rows = [ln for ln in (tmp_path / "tab-hmsl-size.tex").read_text(encoding="utf-8").splitlines() if " to " in ln]
    cells = [[c.strip(" $\\") for c in ln.split("&")][1:] for ln in rows]
    assert cells == [["2", "2", "100.0"], ["1", "1", "100.0"], ["0", "0", "--"], ["1", "0", "0.0"], ["1", "0", "0.0"]]


def test_adversarial_no_survivor_and_none_in_the_box_say_none(tmp_path, monkeypatch):
    monkeypatch.setattr(mt, "OUT", tmp_path)
    space = gen.hm.parameter_space(released=RELEASED_8, kind="size-law")
    none = SimpleNamespace(survivors=gen.np.zeros((0, 0)), non_implausible=0, survivor_means={})
    assert all(line.endswith("{none}") for line in gen.size_exponent_live(none, space, gen.size_law()))
    far = SimpleNamespace(survivors=gen.np.full((2, 8), 0.5), non_implausible=2,
                          survivor_means={"throughput": gen.np.log([3.0, 3.0]), "net_power": gen.np.log([1.0, 1.0])})
    text = "\n".join(gen.size_exponent_live(far, space, gen.size_law()))
    assert "hmslSurvSizeMedian}{1.80}" in text and "hmslBoxSizeMedian}{none}" in text and "hmslBoxSizeMax}{none}" in text


def _held_run(pid, t, p, e, entry="complete", meets=None, values=None):
    ratios = None if t is None else {"throughput": t, "net_power": p, "energy": e}
    return {"id": pid, "ratios": ratios, "entry": entry, "meets": meets, "status": entry, "values": values or dict(RELEASED_8)}


def test_the_held_out_points_are_read_at_the_calibration_feed_by_the_emulators(tmp_path, monkeypatch):
    """Two points whose emulated ratios are set by hand: one inside the box, one outside in throughput; the table states the settings, those
    ratios, the net power at the two held-out feeds and the part of the condition each run fails."""
    monkeypatch.setattr(mt, "OUT", tmp_path)
    space = gen.hm.parameter_space(released=RELEASED_8, kind="size-law")
    k = list(space.names).index("size_exponent")

    class Emulator:
        def __init__(self, low, high):
            self.low, self.high = low, high

        def predict(self, u):
            return gen.np.log(gen.np.where(u[:, k] < 0.5, self.low, self.high)), None

    a, b = dict(RELEASED_8, size_exponent=1.4), dict(RELEASED_8, size_exponent=2.2)
    doc = {"thresholds": {"held_out": {"throughput_max": 1.5, "energy_min": 0.5}}, "held_out_waves": [
        {"feed_class": "31.5/26.5", "runs": [_held_run("p0", 1.4, 2.0, 1.5, meets=True, values=a), _held_run("p1", 1.6, 3.0, 0.4, meets=False, values=b)]},
        {"feed_class": "16/13.2", "runs": [_held_run("p0", 1.2, 0.5, 0.4, meets=False, values=a), _held_run("p1", 0.2, 1.0, 5.0, "choked", False, b)]}]}
    region = SimpleNamespace(emulators={"throughput": Emulator(1.0, 1.7), "net_power": Emulator(0.9, 1.0)})
    macros = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{(.*)\}", "\n".join(gen.held_at_the_coarse_feed(doc, region, space, gen.size_law()))))
    assert macros == {"hmslHeldPredBoxN": "1", "hmslHeldPredBoxIds": "p0", "hmslHeldPredN": "2"}
    rows = [[c.strip(" $\\") for c in ln.split("&")] for ln in (tmp_path / "tab-hmsl-coarse.tex").read_text(encoding="utf-8").splitlines() if ln.startswith("p")]
    assert [r[2:] for r in rows] == [["1.40", "1.00", "0.90", "yes", "2.00", "meets", "0.50", "energy"],
                                     ["2.20", "1.70", "1.00", "no", "3.00", "throughput and energy", "1.00", "choked"]]
    # adversarial: no emulator, a point whose settings differ between the feeds, and a reading that contradicts the document
    none = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{(.*)\}", "\n".join(gen.held_at_the_coarse_feed(doc, SimpleNamespace(emulators=None), space, gen.size_law()))))
    assert none == {"hmslHeldPredBoxN": "none", "hmslHeldPredBoxIds": "none", "hmslHeldPredN": "0"}
    doc["held_out_waves"][1]["runs"][0]["values"] = b
    with pytest.raises(SystemExit, match="other settings"):
        gen.held_at_the_coarse_feed(doc, region, space, gen.size_law())
    doc["held_out_waves"][1]["runs"][0].update(values=a, meets=True)
    with pytest.raises(SystemExit, match="differs from the document"):
        gen.held_at_the_coarse_feed(doc, region, space, gen.size_law())


def test_the_names_of_near_points_are_written_one_under_the_other():
    fig, ax = gen.plt.subplots(figsize=(3.5, 3.5))
    ax.set_xlim(0.0, 10.0)
    ax.set_ylim(0.0, 10.0)
    gen._name_points(ax, [("a", 5.0, 5.0), ("b", 5.05, 4.98), ("c", 5.0, 1.0)])
    fig.canvas.draw()
    boxes = {t.get_text(): t.get_window_extent() for t in ax.texts}
    gen.plt.close(fig)
    assert len(boxes) == 3 and not boxes["a"].overlaps(boxes["b"]) and not boxes["b"].overlaps(boxes["c"])
