"""Contract jaw-test: the table of the 23 laboratory jaw tests and its reader.

The table ``data/examples/jaw-tests.csv`` holds, per test, the mass of each of the eight feed classes [kg], the mass of
each of the eleven product classes [g], the specific energy the paper prints [J/kg, idle energy included] and the mixture,
as published by Bortnowski, Ozdoba and Krol (2026), licensed CC BY 4.0. Values arrive as text and are parsed, never coerced.
A row outside ``docs/contracts/schemas/jaw-test.schema.json``, with a missing or non-numeric cell, a feed or product of
zero mass, a name used twice or an unknown mixture is rejected with its reason; the others are kept. The study is built
only when the accepted rows are the 23 published tests in their order (``is_published``). Standard library only.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from ..io.formats import read_csv_rows

REPO_ROOT = Path(__file__).resolve().parents[3]
TESTS_CSV = REPO_ROOT / "data" / "examples" / "jaw-tests.csv"

SOURCE = {
    "paper": "Bortnowski, Ozdoba & Krol 2026",
    "paper_doi": "10.3390/en19246055",
    "data_doi": "10.5281/zenodo.21239431",
    "license": "CC BY 4.0",
    "crusher": "one laboratory jaw (130 by 260 mm, closed-side setting 4 mm), one granite, one setting",
}
CITATION = (
    "Bortnowski, P.; Ozdoba, M.; Krol, R. Model-Based Feed Size Distribution Optimization and Sensitivity Analysis for "
    "Granite Jaw Crushing. Energies 2026, 19, 6055. https://doi.org/10.3390/en19246055; data "
    "https://doi.org/10.5281/zenodo.21239431 (CC BY 4.0)."
)

FEED_UPPER_MM = (12.4, 16.0, 22.4, 31.5, 45.0, 63.0, 128.0, 250.0)   # upper limits of the eight feed classes [mm]
FEED_SIZES_MM = (6.2, 14.1, 18.9, 26.6, 37.6, 53.3, 89.7, 178.6)     # characteristic sizes the data set states [mm]
PRODUCT_LOWER_MM = (0.0, 0.063, 0.125, 0.25, 0.5, 1.0, 1.6, 2.0, 3.15, 4.0, 5.6)   # lower limits of the eleven classes [mm]
SIEVES_MM = PRODUCT_LOWER_MM[1:]                                     # the ten sieves of the passing [mm]
FEED_COLUMNS = tuple(f"feed_kg_to_{u:g}_mm" for u in FEED_UPPER_MM)
PRODUCT_COLUMNS = tuple(f"product_g_from_{x:g}_mm" for x in PRODUCT_LOWER_MM)
ENERGY_COLUMN = "specific_energy_j_kg"
COLUMNS = ("test", "mixture", *FEED_COLUMNS, *PRODUCT_COLUMNS, ENERGY_COLUMN)
MIXTURES = ("p1", "p2", "p3", "p4", "p5", "p6")
LEFT_OUT = "p2_4"                                                    # measured, and left out of their fits by the authors
PUBLISHED = ("p1_1", "p1_2", "p1_3", "p1_4", "p2_1", "p2_2", "p2_3", "p2_4", "p3_1", "p3_2", "p3_3", "p3_4", "p4_1", "p4_2",
             "p4_3", "p4_4", "p5_1", "p5_3", "p5_4", "p6_1", "p6_2", "p6_3", "p6_4")
NAME = re.compile(r"^p[1-6]_[1-9]$")
# upper bounds [kg, g, J/kg]; they repeat the schema, which a contract test compares through the records
MAX_FEED_KG, MAX_PRODUCT_G, MAX_ENERGY = 100.0, 100_000.0, 100_000.0


@dataclass(frozen=True)
class JawTest:
    test: str
    mixture: str
    feed_kg: tuple[float, ...]             # eight feed classes
    product_g: tuple[float, ...]           # eleven product classes, finest first
    specific_energy_j_kg: float | None     # None only for the left-out test, which the paper does not print

    @property
    def feed_fraction(self) -> tuple[float, ...]:
        total = sum(self.feed_kg)
        return tuple(m / total for m in self.feed_kg)

    @property
    def passing(self) -> tuple[float, ...]:
        """Percent of cumulative passing at the ten sieves (the top class reaches 100 and is not a sieve)."""
        total, run, out = sum(self.product_g), 0.0, []
        for m in self.product_g[:-1]:
            run += m
            out.append(100.0 * run / total)
        return tuple(out)

    @property
    def d80_mm(self) -> float:
        """The feed's 80 percent passing size, read linearly inside its feed class [mm]."""
        edges = (0.0, *FEED_UPPER_MM)
        cum = [0.0]
        for f in self.feed_fraction:
            cum.append(cum[-1] + f)
        k = next(i for i, c in enumerate(cum) if c >= 0.8 - 1e-12)
        return edges[k - 1] + (edges[k] - edges[k - 1]) * (0.8 - cum[k - 1]) / (cum[k] - cum[k - 1])

    def record(self) -> dict:
        """The row as a jaw-test record: the columns of the table with parsed values."""
        out: dict = {"test": self.test, "mixture": self.mixture}
        out.update(zip(FEED_COLUMNS, self.feed_kg))
        out.update(zip(PRODUCT_COLUMNS, self.product_g))
        out[ENERGY_COLUMN] = self.specific_energy_j_kg
        return out


@dataclass
class TestReport:
    accepted: list[JawTest] = field(default_factory=list)
    rejected: list[tuple[dict, str]] = field(default_factory=list)   # the raw row and its reason
    total: int = 0


def _number(name: str, text: str | None, maximum: float) -> float:
    if text is None or not str(text).strip():
        raise ValueError(f"{name} is missing or empty")
    try:
        value = float(str(text).strip())
    except ValueError:
        raise ValueError(f"{name} {str(text)!r} is not a number") from None
    if not math.isfinite(value) or not 0 <= value <= maximum:
        raise ValueError(f"{name} {str(text)!r} is outside [0, {maximum:g}]")
    return value


def _parse(row: dict[str, str]) -> JawTest:
    for name in COLUMNS:
        if name not in row or row[name] is None:
            raise ValueError(f"column {name} is missing")
    test, mixture = str(row["test"]).strip(), str(row["mixture"]).strip()
    if not NAME.match(test):
        raise ValueError(f"test {test!r} is not a name of the form p1_1")
    if mixture not in MIXTURES or mixture != test.split("_")[0]:
        raise ValueError(f"mixture {mixture!r} is not the mixture of test {test}")
    feed = tuple(_number(c, row[c], MAX_FEED_KG) for c in FEED_COLUMNS)
    product = tuple(_number(c, row[c], MAX_PRODUCT_G) for c in PRODUCT_COLUMNS)
    if sum(feed) <= 0:
        raise ValueError("the feed has no mass")
    if sum(product) <= 0:
        raise ValueError("the product has no mass")
    energy = None
    if str(row[ENERGY_COLUMN]).strip() or test != LEFT_OUT:
        energy = _number(ENERGY_COLUMN, row[ENERGY_COLUMN], MAX_ENERGY)
        if energy <= 0:
            raise ValueError(f"{ENERGY_COLUMN} must be above 0")
    return JawTest(test=test, mixture=mixture, feed_kg=feed, product_g=product, specific_energy_j_kg=energy)


def validate_rows(rows: list[dict[str, str]]) -> TestReport:
    """Parse every row, reject the invalid ones with their reason, keep the first of a duplicated name."""
    report = TestReport(total=len(rows))
    seen: set[str] = set()
    for row in rows:
        try:
            t = _parse(row)
            if t.test in seen:
                raise ValueError(f"duplicate test {t.test}")
        except ValueError as e:
            report.rejected.append((row, str(e)))
            continue
        seen.add(t.test)
        report.accepted.append(t)
    return report


def read_tests(path: Path = TESTS_CSV) -> TestReport:
    return validate_rows(read_csv_rows(path))


def is_published(report: TestReport) -> bool:
    """True when the report holds the 23 published tests, in their order, and nothing was rejected."""
    return not report.rejected and tuple(t.test for t in report.accepted) == PUBLISHED
