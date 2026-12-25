"""The facts the documents state, held to where each fact lives (RM-016 to RM-018, issue #195): the package versions of the README and
of the pages that name the particle engine against the requirement pins, the methods of the design document against the card index and
the cards, and the two result tables of the particle cards against the committed documents. Every reader is also run on a planted
text, so a check that reads nothing cannot pass."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIN_FILES = ("requirements-precompute.txt", "data-pipeline/requirements.txt", "notebooks/requirements.txt")
ENGINE_PAGES = {
    "docs/architecture/01_overview.md": r"stages/dem\.py, dem/, crushdem (\d+\.\d+\.\d+)",
    "docs/frameworks/07_dem_pbm_landscape/dem-pbm.md": r"published package `crushdem` (\d+\.\d+\.\d+)",
    "frontend/src/content/citations/methodology.ts": r"label: 'crushdem (\d+\.\d+\.\d+)'",
}
SIDES = ("measured", "simulation", "second_case", "third_case", "population_balance")


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def pins() -> dict[str, str]:
    out: dict[str, str] = {}
    for name in PIN_FILES:
        for line in read(name).splitlines():
            m = re.match(r"([A-Za-z0-9_.-]+)(?:\[[^\]]*\])?==([0-9][^\s;#]*)", line)
            if m:
                assert out.setdefault(m.group(1).lower(), m.group(2)) == m.group(2), f"{m.group(1)} has two pins"
    return out


def stated_versions(readme: str) -> list[tuple[str, str]]:
    """Every ``[package X.Y.Z](https://pypi.org/project/package/...)`` of the README's Packages row, and the version of its address."""
    row = next(line for line in readme.splitlines() if line.startswith("| Packages |"))
    out = []
    for name, version, address in re.findall(r"\[([A-Za-z0-9_.-]+) (\d[\w.]*)\]\((https://pypi\.org/project/[^)]*)\)", row):
        out.append((name.lower(), version))
        out += [(name.lower(), v) for v in re.findall(r"/(\d+\.\d+[\w.]*)/?$", address)]
    return out


def ladder(sdd: str) -> list[str]:
    """The ids of the table that follows the heading ``## Method ladder``."""
    section = re.search(r"^## Method ladder\b.*?(?=^## )", sdd, re.M | re.S)
    assert section, "the design document has no Method ladder"
    return re.findall(r"^\| ((?:M\d+)|(?:BS-\d+)|(?:B-lin)) \|", section.group(0), re.M)


def carded(index: str, base: Path) -> dict[str, Path]:
    """The method ids an index gives a card, with the card each row links."""
    out: dict[str, Path] = {}
    for line in index.splitlines():
        link = re.search(r"\]\(([^)#]+\.md)\)", line)
        if line.startswith("|") and link:
            for method in re.findall(r"\b(M\d+|BS-\d+|B-lin)\b", line):
                out.setdefault(method, (base / link.group(1)).resolve())
    return out


def table(page: str, first_cell: str) -> list[list[str]]:
    """The body rows of the table whose header starts with ``first_cell``."""
    lines = page.splitlines()
    at = next(i for i, line in enumerate(lines) if line.startswith(first_cell))
    rows = []
    for line in lines[at + 2:]:
        if not line.startswith("|"):
            break
        rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return rows


def number(source: dict, key: str) -> float | None:
    value = source.get(key)
    return value["value"] if isinstance(value, dict) else value


def particle_table_problems(page: str, document: dict) -> list[str]:
    """The cells of the particle card's result table that are not the document's value at the decimals shown, or whose signed percentage
    is not the departure from the measurement."""
    rows = table(page, "| Feed (mm) | Side |")
    points = {p["feed_class"]: p for p in document["points"]}
    problems, seen = [], 0
    feed, side = "", -1
    for row in rows:
        feed, side = (row[0], 0) if row[0] else (feed, side + 1)
        source, measured = points[feed][SIDES[side]], points[feed]["measured"]
        for text, key in zip(row[2:5], ("throughput_kg_h", "net_power_kw", "reduction_ratio"), strict=True):
            value = number(source, key)
            if value is None:
                if text != "no result":
                    problems.append(f"{feed} {SIDES[side]} {key}: {text!r}, and the document has no value")
                continue
            shown = re.match(r"\d+(?:\.(\d+))?", text)
            if not shown or f"{value:.{len(shown.group(1) or '')}f}" != shown.group(0):
                problems.append(f"{feed} {SIDES[side]} {key}: {text!r}, and the document says {value}")
            percent = re.search(r"([+-]\d+(?:\.(\d+))?) percent", text)
            if percent and side:
                departure = 100 * (value / number(measured, key) - 1)
                if f"{departure:+.{len(percent.group(2) or '')}f}" != percent.group(1):
                    problems.append(f"{feed} {SIDES[side]} {key}: {percent.group(0)}, and the departure is {departure:+.2f}")
            seen += 1
    assert seen == 3 * (3 * 4 + 2), f"the table was read in part: {seen} values"
    return problems


def history_table_problems(page: str, documents: list[dict]) -> list[str]:
    """The cells of the history-matching card's result table that are not what the two documents state, in the order of its columns."""
    def points(document: dict, feed: str | None) -> str:
        clause = document["verdict"]["clause_2"]
        found = clause["points_meeting"][feed] if feed else clause["points_meeting_at_every_feed"]
        return ", ".join(found) or "none"

    want = [
        [str(d["verdict"]["clause_1"]["survivors"]) for d in documents],
        [str(d["verdict"]["clause_1"]["in_box"]) for d in documents],
        [", ".join(d["verdict"]["clause_1"]["runs_in_box"]) or "none" for d in documents],
        [points(d, "31.5/26.5") for d in documents],
        [points(d, "16/13.2") for d in documents],
        [points(d, None) for d in documents],
        [f"`{d['verdict']['result']}`" for d in documents],
    ]
    rows = table(page, "| | Seven settings |")
    assert len(rows) == len(want), f"{len(rows)} rows, {len(want)} expected"
    return [f"{row[0]}: {row[1:]}, and the documents say {cells}" for row, cells in zip(rows, want, strict=True) if row[1:] != cells]


def seed_table_problems(page: str, document: dict) -> list[str]:
    """The cells of the same card's table on the replicates over seeds that are not what their document states."""
    order = ("63/52", "31.5/26.5", "16/13.2")
    feeds = {f["feed_class"]: f for f in document["feeds"]}

    def pair(ratios: dict, *names: str) -> str:
        return ", ".join(f"{ratios[n]:.2f}" for n in names)

    def named(feed: str, key: str) -> str:
        return "not read" if feeds[feed]["kind"] == "calibration" else ", ".join(p["id"] for p in feeds[feed]["points"] if p[key]) or "none"

    def of(feed_rows: list[dict], feed: str, point: str) -> dict | None:
        return next((p["mean_ratios"] for f in feed_rows if f["feed_class"] == feed for p in f["points"] if p["id"] == point), None)

    (point,) = document["confirmation"]["points_meeting"]
    new, half = document["confirmation"]["feeds"], document["step_check"]["feeds"]
    at_the_step = [document["calibration_check"], *(f for f in document["feeds"] if f["kind"] != "calibration")]
    want = [[f"{math.exp(feeds[f].get(key, feeds[f]['spread'])[q]['sd']):.3f}" for f in order]
            for key in ("spread", "spread_to_last_passage") for q in ("throughput", "net_power")]
    want += [[named(f, key) for f in order] for key in ("meets_on_mean", "seeds_disagree")]
    for rows_of, names in ((new, ("throughput", "energy")), (at_the_step, ("throughput", "net_power")), (half, ("throughput", "net_power"))):
        means = [of(rows_of, f, point) for f in order]
        want.append(["not read" if m is None else pair(m, *names) for m in means])
    rows = table(page, "| Reading | 63/52 mm |")
    assert len(rows) == len(want), f"{len(rows)} rows, {len(want)} expected"
    return [f"{row[0]}: {row[1:]}, and the document says {cells}" for row, cells in zip(rows, want, strict=True) if row[1:] != cells]


# --- RM-016: the versions ----------------------------------------------------------------------------------------------------------------


def test_the_readme_names_the_pinned_version_of_every_package_it_lists():
    stated, pinned = stated_versions(read("README.md")), pins()
    assert {name for name, _ in stated} >= {"crushdem", "numpy", "torch", "onnx", "onnxruntime", "jsonschema"}
    assert [(name, version, pinned.get(name)) for name, version in stated if pinned.get(name) != version] == []


def test_adversarial_an_older_version_in_the_text_or_in_the_address_is_read():
    row = "| Packages | [numpy 1.0.0](https://pypi.org/project/numpy/) and [crushdem 9.9.9](https://pypi.org/project/crushdem/9.9.8/) |"
    assert stated_versions(row) == [("numpy", "1.0.0"), ("crushdem", "9.9.9"), ("crushdem", "9.9.8")]


def test_the_pages_that_name_the_particle_engine_of_this_release_name_the_pinned_one():
    pinned = pins()["crushdem"]
    found = {page: re.findall(pattern, read(page)) for page, pattern in ENGINE_PAGES.items()}
    assert found == {page: [pinned] for page in ENGINE_PAGES}
    citation = read("frontend/src/content/citations/methodology.ts")
    assert f"https://pypi.org/project/crushdem/{pinned}/" in citation


# --- RM-017: the methods -----------------------------------------------------------------------------------------------------------------


def test_every_method_of_the_design_document_has_a_card_in_both_indexes():
    methods = ladder(read("docs/design/SDD.md"))
    assert len(methods) == len(set(methods)) and {"M1", "M17", "B-lin", "BS-2"} <= set(methods)
    for index in ("docs/frameworks.md", "docs/frameworks/README.md"):
        cards = carded(read(index), (ROOT / index).parent)
        assert [m for m in methods if m not in cards] == [], index
        assert [str(card) for card in cards.values() if not card.is_file()] == [], index


def test_the_overview_names_every_method_of_the_design_document():
    section = re.search(r"^## The method ladder\b.*?(?=^## )", read("docs/architecture/01_overview.md"), re.M | re.S).group(0)
    named = set(re.findall(r"\((M\d+|BS-\d+|B-lin)\)", section))
    assert named == set(ladder(read("docs/design/SDD.md")))


def test_adversarial_a_method_without_a_row_and_a_row_without_a_file_are_read(tmp_path):
    sdd = "## Method ladder\n\n| M1 | a |\n| M2 | b |\n| BS-9 | c |\n\n## Next\n\n| M3 | not of the ladder |\n"
    assert ladder(sdd) == ["M1", "M2", "BS-9"]
    (tmp_path / "one.md").write_text("card", encoding="utf-8")
    cards = carded("| [one](one.md) | M1 |\n| [two](two.md) | BS-9 |\ntext on M2\n", tmp_path)
    assert set(cards) == {"M1", "BS-9"} and [m for m, card in cards.items() if not card.is_file()] == ["BS-9"]


# --- RM-018: the result tables -----------------------------------------------------------------------------------------------------------


def test_the_particle_card_shows_the_numbers_of_the_document():
    page = read("docs/frameworks/07_dem_pbm_landscape/dem-pbm.md")
    assert particle_table_problems(page, json.loads(read("data/derived/dem/jaw-lab.json"))) == []


def test_adversarial_a_changed_number_and_a_changed_percentage_of_the_particle_card_are_reported():
    page, document = read("docs/frameworks/07_dem_pbm_landscape/dem-pbm.md"), json.loads(read("data/derived/dem/jaw-lab.json"))
    document["points"][0]["third_case"]["throughput_kg_h"] += 1.0
    document["points"][1]["population_balance"]["reduction_ratio"] *= 1.01
    problems = particle_table_problems(page, document)
    assert [p.split(":")[0] for p in problems] == ["63/52 third_case throughput_kg_h"] + ["31.5/26.5 population_balance reduction_ratio"] * 2


def test_the_history_matching_card_shows_the_results_of_the_two_documents():
    documents = [json.loads(read(f"data/derived/dem/{name}.json")) for name in ("history-match", "history-match-size-law")]
    page = read("docs/frameworks/21_history-matching/history-matching.md")
    assert history_table_problems(page, documents) == []


def test_adversarial_a_point_added_to_a_document_is_reported_by_the_history_matching_card():
    documents = [json.loads(read(f"data/derived/dem/{name}.json")) for name in ("history-match", "history-match-size-law")]
    documents[1]["verdict"]["clause_2"]["points_meeting"]["16/13.2"].append("p99")
    documents[0]["verdict"]["result"] = "accepted"
    problems = history_table_problems(read("docs/frameworks/21_history-matching/history-matching.md"), documents)
    assert [p.split(":")[0] for p in problems] == ["Points that meet clause 2 at 16/13.2 mm", "Result"]


def test_the_history_matching_card_shows_what_the_replicates_document_states():
    document = json.loads(read("data/derived/dem/seed-replicates.json"))
    assert seed_table_problems(read("docs/frameworks/21_history-matching/history-matching.md"), document) == []


def test_adversarial_a_changed_step_check_is_reported_by_the_history_matching_card():
    document = json.loads(read("data/derived/dem/seed-replicates.json"))
    document["step_check"]["feeds"][0]["points"][0]["mean_ratios"]["throughput"] = 1.42
    document["feeds"][2]["points"][4]["seeds_disagree"] = False
    problems = seed_table_problems(read("docs/frameworks/21_history-matching/history-matching.md"), document)
    assert [p.split(":")[0] for p in problems] == ["Points whose answer changes with the seed", "p4 with half the time step, T and P"]


def test_adversarial_a_changed_spread_to_the_last_passage_is_reported_by_the_history_matching_card():
    document = json.loads(read("data/derived/dem/seed-replicates.json"))
    document["feeds"][2]["spread_to_last_passage"]["net_power"]["sd"] = document["feeds"][2]["spread"]["net_power"]["sd"]
    problems = seed_table_problems(read("docs/frameworks/21_history-matching/history-matching.md"), document)
    assert [p.split(":")[0] for p in problems] == ["The same for the net power, stopped runs read to their last passage"]


# --- the manuscripts (RM-019) ---------------------------------------------------------------------------------------------------------------

MACRO = re.compile(r"\\(?:newcommand|providecommand)\{\\([A-Za-z]+)\}\{((?:[^{}]|\{[^{}]*\})*)\}")
TEXT_COMMAND = re.compile(r"\\(?:text|texttt|mathrm|mathbf|operatorname|mbox)\{[^{}]*\}")


def worded_macros(sources: list[str]) -> set[str]:
    """The macros without arguments whose value is words or a run name (``not met``, ``p1, p7 and p8``, ``0.96 to 0.98``): TeX sets them
    in math mode as a product of letters and drops the spaces."""
    values = {name: value for text in sources for name, value in MACRO.findall(text)}
    return {name for name, value in values.items()
            if re.search(r"(?<![A-Za-z])(?:[A-Za-z]{2,}|[a-z]\d)", re.sub(r"\\[A-Za-z]+", " ", TEXT_COMMAND.sub(" ", value)))}


def manuscript_wording_problems(name: str, text: str, worded: set[str]) -> list[str]:
    """What a reader of a manuscript cannot use: a requirement id of the design document (DM-042), outside a comment, and a macro whose
    value is words between dollar signs, where TeX drops the spaces and prints a hyphen as a minus sign."""
    problems = []
    for number, line in enumerate(text.splitlines(), start=1):
        printed = re.sub(r"(?<!\\)%.*", "", line)
        problems += [f"{name}:{number}: {hit}" for hit in re.findall(r"\b[A-Z]{2}-\d{3}\b", printed)]
        for span in re.findall(r"(?<!\\)\$([^$]+)(?<!\\)\$", printed):
            problems += [f"{name}:{number}: \\{used}" for used in re.findall(r"\\([A-Za-z]+)", TEXT_COMMAND.sub(" ", span)) if used in worded]
    return problems


def test_the_manuscripts_print_no_requirement_id_and_set_no_words_in_math_mode():
    sources = sorted((ROOT / "manuscripts").rglob("*.tex"))
    assert len(sources) > 20                                            # the report's sections and its generated tables are read
    texts = {path: path.read_text(encoding="utf-8") for path in sources}
    problems = []
    for manuscript in sorted({path.relative_to(ROOT / "manuscripts").parts[0] for path in sources}):
        own = {path: text for path, text in texts.items() if path.relative_to(ROOT / "manuscripts").parts[0] == manuscript}
        worded = worded_macros(list(own.values()))
        assert worded, manuscript                                       # every manuscript has macros in words, so none is read as numbers
        problems += [p for path, text in own.items() for p in manuscript_wording_problems(path.name, text, worded)]
    assert problems == []


def test_adversarial_a_requirement_id_and_words_in_math_mode_are_read():
    macros = ("\\newcommand{\\hmNearIds}{w03-p1 and w03-p2}\n\\newcommand{\\hmClauseTwo}{not met}\n\\newcommand{\\hmMeetMid}{p2}\n"
              "\\newcommand{\\hmSurv}{26{,}157}\n\\newcommand{\\tSmall}{1.7\\times10^{-6}}\n")
    worded = worded_macros([macros])
    assert worded == {"hmNearIds", "hmClauseTwo", "hmMeetMid"}
    planted = ("the rule (DM-042) holds\n% written under DM-042\nthe runs $\\hmNearIds$ passed\nthe run \\hmMeetMid{} passed\n"
               "clause 2 is $\\hmClauseTwo$ and $\\hmSurv$ survive in $\\tSmall$ s\n")
    assert manuscript_wording_problems("s.tex", planted, worded) == [r"s.tex:1: DM-042", r"s.tex:3: \hmNearIds", r"s.tex:5: \hmClauseTwo"]
