"""Contract jaw-tests-study: the two hold-out protocols, the errors, the comparison, the written rule and the document
``data/derived/jaw-tests/study.json`` (``build``). The rule, written before any fit (JT-005): ``accepted`` when, with one
test out, the operator's mean error is at least 10 percent below the best alternative's and the upper end of the 95 percent
bootstrap interval of the paired difference is below 0, and, with a mixture out, the mean paired difference to the best
alternative there is below 0; ``not_accepted`` otherwise. The same rule reads the specific energy. No fold reads a held-out
product. Predictions are rounded to 3 decimals (energy 2) and every number of the document follows from them."""
from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import check, methods
from .external import FOLDED
from .tests import FEED_SIZES_MM, FEED_UPPER_MM, LEFT_OUT, SIEVES_MM, SOURCE, CITATION, JawTest

SCHEMA = "chancadem.jaw-tests.study/v1"
MIN_GAIN = 0.10
BOOTSTRAP_SEED = 0
RESAMPLES = 10_000
PERCENTILES = (2.5, 97.5)
PROPOSED = "feed_operator"
PROTOCOLS = ("one_out", "mixture_out")


@dataclass(frozen=True)
class Method:
    id: str
    name_en: str
    name_es: str
    role: str                              # proposed, alternative, ablation
    factory: Callable | None               # None: the predictions are stored, not run here
    reference: str | None = None
    energy: bool = True                    # also run on the specific energy


ALL_METHODS = (
    Method(PROPOSED, "Feed-dependent breakage operator", "Operador de fractura dependiente de la alimentación", "proposed",
           methods.Operator),
    Method("mean", "Mean of the training tests", "Media de los ensayos de entrenamiento", "alternative", methods.Mean),
    Method("two_term_regression", "Regression on the fines and coarse of the feed", "Regresión sobre finos y gruesos de la alimentación",
           "alternative", lambda: methods.Regression(methods.fine_and_coarse), "Bortnowski, Ozdoba and Krol 2026, https://doi.org/10.3390/en19246055"),
    Method("d80_regression", "Regression on the feed D80", "Regresión sobre el D80 de la alimentación", "alternative",
           lambda: methods.Regression(methods.only_d80)),
    Method("ridge", "Ridge regression on the eight fractions", "Regresión ridge sobre las ocho fracciones", "alternative",
           methods.Ridge, "Hoerl and Kennard 1970"),
    Method("partial_least_squares", "Partial least squares", "Mínimos cuadrados parciales", "alternative",
           methods.PartialLeastSquares, "Wold, Sjostrom and Eriksson 2001"),
    Method("gaussian_process", "Gaussian process on the fractions", "Proceso gaussiano sobre las fracciones", "alternative",
           methods.GaussianProcess, "Rasmussen and Williams 2006"),
    Method("population_balance", "Population balance of the engine (Whiten), five scalars fitted",
           "Balance de población del motor (Whiten), cinco escalares ajustados", "alternative", methods.PopulationBalance,
           "Whiten 1972", energy=False),
    Method("tabpfn", "Pretrained tabular model (TabPFN v2)", "Modelo tabular preentrenado (TabPFN v2)", "alternative", None),
    Method("feed_operator_superposition", "Operator with superposition alone", "Operador solo con superposición", "ablation",
           lambda: methods.Operator(second=False), energy=False),
    Method("feed_operator_rough_feed", "Operator not smooth over the feed classes", "Operador sin suavidad entre clases de alimentación",
           "ablation", lambda: methods.Operator(smooth_x=False), energy=False),
    Method("feed_operator_rough_sieves", "Operator not smooth over the sieves", "Operador sin suavidad entre tamices", "ablation",
           lambda: methods.Operator(smooth_y=False), energy=False),
)
RUN_METHODS = tuple(m for m in ALL_METHODS if m.factory is not None)


def methods_sha256() -> str:
    """The sha256 of the methods' source (LF line ends): the code that made the choices a document stores."""
    return hashlib.sha256(Path(methods.__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def stored_choices(doc: object, tests: list[JawTest]) -> dict | None:
    """``doc`` when its choices are those of this code and of these tests, so that ``build`` can take them instead of
    searching; None otherwise."""
    if not isinstance(doc, dict) or doc.get("methods_sha256") != methods_sha256():
        return None
    rows = [_test_row(t, np.round(np.array(t.passing), 6)) for t in tests if t.test != LEFT_OUT]
    return doc if doc.get("tests") == rows else None


def folds_of(names: list[str], groups: list[str]) -> dict[str, list[list[int]]]:
    """One test out, and one mixture out (the mixtures in sorted order)."""
    return {"one_out": [[i] for i in range(len(names))],
            "mixture_out": [[i for i, g in enumerate(groups) if g == x] for x in sorted(set(groups))]}


def run_folds(factory, W, Y, folds, step=methods.physical, reuse: list[dict] | None = None) -> tuple[np.ndarray, list[dict]]:
    """The predictions of the held-out rows of every fold (NaN elsewhere) and the choices of each fold. Each fold fits on
    the rows outside it alone; ``reuse`` gives the choices of each fold, so that no search runs."""
    out = np.full(Y.shape, np.nan)
    choices = []
    for i, held in enumerate(folds):
        train = ~np.isin(np.arange(len(W)), held)
        model = factory().fit(W[train], Y[train], None if reuse is None else reuse[i])
        out[held] = step(model.predict(W[held]))
        choices.append(model.choices())
    return out, choices


def _no_step(Q):
    return np.atleast_2d(Q)


def interval(d: np.ndarray, groups: list[str] | None = None) -> list[float]:
    """The 95 percent bootstrap interval of a mean paired difference; with ``groups``, whole groups are resampled."""
    return check.interval(d, groups, RESAMPLES, BOOTSTRAP_SEED, PERCENTILES)


def compare(proposed: np.ndarray, alternatives: dict[str, np.ndarray], groups: list[str]) -> dict:
    """The proposed method's errors against those of the alternative of least mean error."""
    best = min(alternatives, key=lambda a: alternatives[a].mean())
    d = proposed - alternatives[best]
    return {"best_alternative": best, "error": float(proposed.mean()), "best_error": float(alternatives[best].mean()),
            "relative": float(d.mean() / alternatives[best].mean()), "difference": float(d.mean()), "interval": interval(d),
            "interval_by_mixture": interval(d, groups), "better_in": int((d < 0).sum()), "tests": len(d)}


def reading(one_out: dict, mixture_out: dict) -> tuple[str, list[bool]]:
    """The written rule: the outcome and whether each of its three clauses holds."""
    clauses = [one_out["relative"] <= -MIN_GAIN, one_out["interval"][1] < 0, mixture_out["difference"] < 0]
    return ("accepted" if all(clauses) else "not_accepted"), clauses


def _rounded(x, digits: int):
    return np.round(x, digits).tolist()


def _block(Q: np.ndarray, P: np.ndarray, choices: list[dict], folds, names) -> dict:
    e = check.test_errors(Q, P)
    return {"predictions": Q.tolist(), "errors": _rounded(e, 6), **check.means(Q, P, e),
            "choices": [{"held_out": [names[i] for i in f], **c} for f, c in zip(folds, choices)]}


def _energy_block(q: np.ndarray, e_true: np.ndarray, choices, folds, names) -> dict:
    e = np.abs(q - e_true)
    return {"predictions": q.tolist(), "errors": _rounded(e, 6), "mean_error": round(float(np.mean(_rounded(e, 6))), 6),
            "choices": [{"held_out": [names[i] for i in f], **c} for f, c in zip(folds, choices)]}


def _stored_choices(reuse: dict | None, mid: str, quantity: str, protocol: str) -> list[dict] | None:
    if reuse is None:
        return None
    m = next(m for m in reuse["methods"] if m["id"] == mid)
    block = m["left_out"] if protocol == "left_out" else (m["protocols"] if quantity == "product" else m["energy"])[protocol]
    return block["choices"]


def build(tests: list[JawTest], external: dict | None, version: str, *, reuse: dict | None = None,
          missing_reason: dict | None = None, log: Callable[[str], None] = lambda line: None) -> dict:
    """The study of the 23 published tests. ``external`` is the stored-predictions document or None (then ``missing_reason``
    says why); ``reuse`` is an earlier document whose stored choices are taken instead of searching."""
    folded = [t for t in tests if t.test != LEFT_OUT]
    left = next(t for t in tests if t.test == LEFT_OUT)
    if tuple(t.test for t in folded) != FOLDED:
        raise ValueError("the study takes the 22 folded tests of the published table, in its order")
    names = [t.test for t in folded]
    groups = [t.mixture for t in folded]
    W = np.array([t.feed_fraction for t in folded])
    P = np.array([t.passing for t in folded])
    E = np.array([t.specific_energy_j_kg for t in folded])
    P = np.round(P, 6)                                                  # the document's measured passing
    folds = folds_of(names, groups)
    W_left = np.array([left.feed_fraction])
    P_left = np.round(np.array(left.passing), 6)

    rows = []
    for m in ALL_METHODS:
        if m.factory is None and external is None:
            continue
        log(m.id)
        protocols, energy = {}, {}
        for p in PROTOCOLS:
            fs = folds[p]
            if m.factory is None:
                Q = methods.physical(np.array(external[p]))
                choices: list[dict] = [{} for _ in fs]
                q = np.array(external["energy_" + p], dtype=float)
                e_choices: list[dict] = [{} for _ in fs]
            else:
                Q, choices = run_folds(m.factory, W, P, fs, reuse=_stored_choices(reuse, m.id, "product", p))
                if m.energy:
                    q_full, e_choices = run_folds(m.factory, W, E[:, None], fs, _no_step, _stored_choices(reuse, m.id, "energy", p))
                    q = q_full[:, 0]
            protocols[p] = _block(np.round(Q, 3), P, choices, fs, names)
            if m.energy:
                energy[p] = _energy_block(np.round(q, 2), E, e_choices, fs, names)
        if m.factory is None:
            left_pred, left_choices = methods.physical(np.array([external["left_out"]["product"]])), {}
        else:
            model = m.factory().fit(W, P, _stored_choices(reuse, m.id, "product", "left_out"))
            left_pred, left_choices = methods.physical(model.predict(W_left)), model.choices()
        left_pred = np.round(left_pred[0], 3)
        rows.append({"id": m.id, "name": {"en": m.name_en, "es": m.name_es}, "role": m.role,
                     "run": "stored" if m.factory is None else "here",
                     "reference": external["reference"] if m.factory is None else m.reference,
                     "protocols": protocols, "energy": energy if m.energy else None,
                     "left_out": {"prediction": left_pred.tolist(), "error": round(float(np.abs(left_pred - P_left).mean()), 6),
                                  "choices": left_choices}})

    comparison, outcome = {}, {}
    for quantity in ("product", "energy"):
        raw = {p: _comparison_of(rows, quantity, p, groups) for p in PROTOCOLS}
        comparison[quantity] = {p: {k: _round6(v) for k, v in raw[p].items()} for p in PROTOCOLS}
        word, clauses = reading(raw["one_out"], raw["mixture_out"])
        outcome[quantity] = {"outcome": word, "clauses": dict(zip(check.CLAUSES, clauses))}

    return {
        "schema": SCHEMA,
        "engine_version": version,
        "methods_sha256": methods_sha256(),
        "source": {**SOURCE, "citation": CITATION},
        "sieves_mm": list(SIEVES_MM),
        "feed_classes": [{"upper_limit_mm": u, "size_mm": s} for u, s in zip(FEED_UPPER_MM, FEED_SIZES_MM)],
        "tests": [_test_row(t, p) for t, p in zip(folded, P)],
        "left_out": {**_test_row(left, P_left),
                     "reason": {"en": "Measured by the authors and left out of their own fits; predicted from the other 22 and reported apart.",
                                "es": "Medido por los autores y excluido de sus propios ajustes; se predice con los otros 22 y se informa aparte."}},
        "protocols": [
            {"id": "one_out", "name": {"en": "One test out", "es": "Dejando un ensayo fuera"}, "folds": [[names[i] for i in f] for f in folds["one_out"]]},
            {"id": "mixture_out", "name": {"en": "One mixture out", "es": "Dejando una mezcla fuera"},
             "folds": [[names[i] for i in f] for f in folds["mixture_out"]]},
        ],
        "rule": {
            "proposed": PROPOSED,
            "clauses": [
                {"id": check.CLAUSES[0], "threshold": MIN_GAIN,
                 "statement": {"en": "With one test out, the mean error is at least 10 percent below that of the best alternative.",
                               "es": "Dejando un ensayo fuera, el error medio es al menos 10 por ciento menor que el de la mejor alternativa."}},
                {"id": check.CLAUSES[1], "threshold": 0.0,
                 "statement": {"en": "With one test out, the upper end of the 95 percent bootstrap interval of the paired difference is below 0.",
                               "es": "Dejando un ensayo fuera, el extremo superior del intervalo bootstrap del 95 por ciento de la diferencia pareada es menor que 0."}},
                {"id": check.CLAUSES[2], "threshold": 0.0,
                 "statement": {"en": "With a mixture out, the mean paired difference to the best alternative is below 0.",
                               "es": "Dejando una mezcla fuera, la diferencia pareada media con la mejor alternativa es menor que 0."}},
            ],
        },
        "bootstrap": {"resamples": RESAMPLES, "seed": BOOTSTRAP_SEED, "percentiles": list(PERCENTILES)},
        "stored_predictions": {"included": external is not None, "reason": None if external is not None else missing_reason},
        "methods": rows,
        "comparison": comparison,
        "outcome": outcome,
    }


def _comparison_of(rows: list[dict], quantity: str, protocol: str, groups: list[str]) -> dict:
    """The operator against the alternatives (the ablations are not alternatives) on the document's stored errors."""
    errors = {r["id"]: np.array(r["protocols"][protocol]["errors"] if quantity == "product" else r["energy"][protocol]["errors"])
              for r in rows if r["role"] != "ablation" and (quantity == "product" or r["energy"] is not None)}
    return compare(errors.pop(PROPOSED), errors, groups)


def _round6(value):
    if isinstance(value, float):
        return round(value, 6)
    return [round(x, 6) for x in value] if isinstance(value, list) else value


def _test_row(t: JawTest, passing: np.ndarray) -> dict:
    return {"name": t.test, "mixture": t.mixture, "feed_fraction": [round(f, 8) for f in t.feed_fraction], "d80_mm": round(t.d80_mm, 4),
            "passing": passing.tolist(), "specific_energy_j_kg": t.specific_energy_j_kg}
