"""The report's numbers on the size law of the fracture energy (manuscripts/comminution-studio/figures/make_size_law.py): every macro is the
package's refit at an exponent the study's space states, nothing is typed, and the outputs are written where the report reads them."""
from __future__ import annotations

import importlib
import math
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "manuscripts" / "comminution-studio" / "figures"
sys.path.insert(0, str(FIGURES))
sys.path.insert(0, str(ROOT / "data-pipeline"))
gen = importlib.import_module("make_size_law")
mt = gen.mt

from crushdem.cases import barrios2020 as b  # noqa: E402
from pipeline.dem import history_match as hm  # noqa: E402


@pytest.fixture(scope="module")
def written(tmp_path_factory):
    """The generator run into a temporary tables and figures folder: (tables, figures, macros)."""
    root = tmp_path_factory.mktemp("size-law")
    mp = pytest.MonkeyPatch()
    mp.setattr(mt, "OUT", root / "tables")
    mp.setattr(gen, "HERE", root / "figures")
    (root / "figures").mkdir()
    try:
        gen.main()
    finally:
        mp.undo()
    text = (root / "tables" / "numbers-size-law.tex").read_text(encoding="utf-8")
    return root / "tables", root / "figures", dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{(.*)\}", text))


def test_the_exponents_are_the_size_law_space_and_the_literature_span():
    p = next(q for q in hm.parameter_space(kind="size-law").parameters if q.name == "size_exponent")
    phis = gen.exponents()
    assert (phis["low"], phis["high"]) == hm.SIZE_EXPONENT_RANGE == (p.low, p.high)
    assert phis["released"] == p.released == pytest.approx(float(b.jaw_ore_barrios2020().phi))
    assert phis["span"] < phis["low"]


def test_every_macro_is_the_packages_refit_at_its_exponent(written):
    _, _, m = written
    for key, stem in gen.STEM.items():
        phi = gen.exponents()[key]
        info = b.paper_ore(phi=phi, route=gen.case_contact())[1]
        assert m[f"slPhi{stem}"] == f"{phi:.2f}"
        assert m[f"slDzero{stem}"] == f"{1000 * info['d0_m']:.1f}"
        assert m[f"slEinf{stem}"] == f"{info['e_inf_j_kg']:.2f}"
        assert m[f"slResFine{stem}"] == f"{info['fit_residual_ln'][2]:.2f}"
        assert m[f"slRatioFine{stem}"] == f"{math.exp(info['fit_residual_ln'][2]):.2f}"
    released = b.paper_ore(phi=gen.exponents()["released"], route=gen.case_contact())[1]
    assert m["slFreePhi"] == f"{released['free_three_class_fit']['phi']:.2f}"
    assert [m[f"slEMeas{s}"] for s in gen.CLASS_STEM] == [f"{e:.1f}" for e in released["e50_j_kg"].values()]


def test_the_ore_is_the_one_the_runs_of_the_product_case_break(written):
    """The energies are those of the product case's contact, the E_inf the report states for that model, and not the default route's: the
    two differ by one factor, which leaves d0, the residuals and the ratios alone, so only the energies can show a wrong route."""
    _, _, m = written
    assert gen.case_contact() == b.SETTINGS[gen.STUDIED_CASE].contact == "fig6a"
    dem = (FIGURES.parent / "tex" / "tables" / "numbers-dem.tex").read_text(encoding="utf-8")
    stated = dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{(.*)\}", dem))
    assert m["slEinfRel"] == stated["demEinfFig"] != stated["demEinfTable"]


def test_the_scale_and_the_exponent_together_move_the_two_classes_in_opposite_directions(written):
    _, _, m = written
    fine = [float(m[f"slRatioFine{s}"]) for s in ("Lo", "Hi")]
    assert float(m["slPairMid"]) == pytest.approx(gen.PAIR_SCALE, abs=0.005)                   # the middle class is an anchor of the refit
    assert float(m["slPairFine"]) == pytest.approx(gen.PAIR_SCALE * fine[1] / fine[0], abs=0.04) and float(m["slPairFine"]) > 1.0
    assert 0 < float(m["slBetweenPct"]) < 10


def test_the_coarse_classes_are_anchored_inside_the_range_and_not_at_the_span_low_end(written):
    """The reason the searched range starts above the literature's low end: inside it the two coarse classes are fitted exactly, at the
    span's low end d0 reaches the package's bound and the coarse residual is not zero."""
    _, _, m = written
    for stem in ("Lo", "Rel", "Hi"):
        assert float(m[f"slResCoarseMax{stem}"]) == 0.0
    assert float(m["slResCoarseMaxSpan"]) > 0.1
    assert float(m["slDzeroSpan"]) == pytest.approx(float(m["slDzeroBound"]), abs=0.5)


def test_the_fine_class_ratio_grows_with_the_exponent_and_stays_below_one(written):
    _, _, m = written
    ratios = [float(m[f"slRatioFine{s}"]) for s in ("Span", "Lo", "Rel", "Hi")]
    assert ratios == sorted(ratios) and ratios[-1] < 1.0


def test_the_table_and_the_figure_are_written_and_no_residual_reads_minus_zero(written):
    tables, figures, m = written
    table = (tables / "tab-size-law.tex").read_text(encoding="utf-8")
    assert table.count("\\\\") == 5                         # the header and the four exponents
    assert "-0.00" not in table and "+0.00" not in table
    assert (figures / "fig-size-law.pdf").stat().st_size > 1000
    assert all(re.fullmatch(r"sl[A-Za-z]+", k) for k in m)
