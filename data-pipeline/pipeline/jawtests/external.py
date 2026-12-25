"""Contract jaw-tests-external: stored predictions of a method the product does not run (a pretrained tabular model).

``data/examples/jaw-tests-tabpfn.json`` holds the model's name, reference, weight hash and licence, the protocol, and the
predictions of the 22 folded tests in both protocols (product and energy) and of the left-out test. When the file is absent
or does not hold exactly the predictions of the 22 tests, the study is built without the method and says why; nothing
replaces it. Standard library only.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

from .tests import LEFT_OUT, PUBLISHED, REPO_ROOT, SIEVES_MM

EXTERNAL_JSON = REPO_ROOT / "data" / "examples" / "jaw-tests-tabpfn.json"
SCHEMA = "chancadem.jaw-tests-external/v1"
FOLDED = tuple(t for t in PUBLISHED if t != LEFT_OUT)
PRODUCT_KEYS = ("one_out", "mixture_out")
ENERGY_KEYS = ("energy_one_out", "energy_mixture_out")


@dataclass(frozen=True)
class External:
    data: dict | None
    reason: dict | None     # why the method is left out, English and Spanish; None when the data is used


def _why(en: str, es: str) -> External:
    return External(None, {"en": en, "es": es})


def _finite(values: list, size: int) -> bool:
    return isinstance(values, list) and len(values) == size and all(isinstance(v, (int, float)) and math.isfinite(v) for v in values)


def read_external(path: Path = EXTERNAL_JSON) -> External:
    if not path.is_file():
        return _why("The stored predictions of the pretrained tabular model are absent; the study is built without that method.",
                    "Faltan las predicciones guardadas del modelo tabular preentrenado; el estudio se construye sin ese método.")
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        ok = doc["schema"] == SCHEMA and doc["id"] == "tabpfn" and isinstance(doc["weights"]["sha256"], str)
        ok = ok and len(doc["left_out"]["product"]) == len(SIEVES_MM) and doc["left_out"]["test"] == LEFT_OUT
    except (OSError, ValueError, KeyError, TypeError):
        ok, doc = False, None
    if not ok:
        return _why("The stored predictions file is not a jaw-tests-external document; the study is built without that method.",
                    "El archivo de predicciones guardadas no es un documento jaw-tests-external; el estudio se construye sin ese método.")
    n = len(FOLDED)
    same = doc.get("tests") == list(FOLDED)
    same = same and all(isinstance(doc.get(k), list) and len(doc[k]) == n and all(_finite(r, len(SIEVES_MM)) for r in doc[k])
                        for k in PRODUCT_KEYS)
    same = same and all(_finite(doc.get(k), n) for k in ENERGY_KEYS)
    if not same:
        return _why("The stored predictions are of another set of tests than the study's 22; the study is built without that method.",
                    "Las predicciones guardadas son de otro conjunto de ensayos que los 22 del estudio; el estudio se construye sin ese método.")
    return External(doc, None)
