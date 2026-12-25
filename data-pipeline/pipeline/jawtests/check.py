"""The consistency of a jaw-tests-study document: the rules the schema cannot state. Every number follows from the stored
predictions, the measured tests and the written rule. Standard library only, so that the artifact check runs without numpy;
the bootstrap intervals are recomputed only when numpy is there (``intervals``)."""
from __future__ import annotations

import importlib.util

CLAUSES = ("gain_at_least_10_percent", "interval_below_zero", "mixture_difference_below_zero")
MIN_GAIN = 0.10
TOL = 2e-6


def _mean(xs) -> float:
    xs = list(xs)
    return sum(xs) / len(xs)


def test_errors(Q, P) -> list[float]:
    """The error of each test: the mean over the sieves of the absolute difference in points of cumulative passing."""
    return [_mean(abs(float(q) - float(p)) for q, p in zip(a, b)) for a, b in zip(Q, P)]


def means(Q, P, errors) -> dict:
    """The mean error, and the errors of the fines (under 0.063 mm), of the oversize (over 5.6 mm) and of the fraction over
    4 mm (the quantity the authors' tables print as oversize)."""

    def column(j: int) -> float:
        return round(_mean(abs(float(a[j]) - float(b[j])) for a, b in zip(Q, P)), 6)

    return {"mean_error": round(_mean(round(float(e), 6) for e in errors), 6), "mean_dust": column(0), "mean_oversize": column(9),
            "mean_over_4mm": column(8)}


def interval(d, groups, resamples: int, seed: int, percentiles) -> list[float]:
    """The percentile bootstrap interval of the mean of ``d`` (numpy ``default_rng(seed)``); with ``groups``, whole groups
    are resampled."""
    import numpy as np

    rng = np.random.default_rng(seed)
    d = np.asarray(d, dtype=float)
    if groups is None:
        m = d[rng.integers(0, len(d), (resamples, len(d)))].mean(axis=1)
    else:
        g = [d[np.array(groups) == x] for x in sorted(set(groups))]
        total, count = np.array([x.sum() for x in g]), np.array([len(x) for x in g])
        i = rng.integers(0, len(g), (resamples, len(g)))
        m = total[i].sum(axis=1) / count[i].sum(axis=1)
    return [float(x) for x in np.percentile(m, percentiles)]


def _block_errors(where: str, block: dict, P: list, names: list, folds: list) -> list[str]:
    found: list[str] = []
    Q, errors = block["predictions"], block["errors"]
    if len(Q) != len(names) or len(errors) != len(names):
        return [f"{where}: not one prediction and one error per test"]
    if any(min(r) < 0 or max(r) > 100 or any(b < a - 1e-9 for a, b in zip(r, r[1:])) for r in Q):
        found.append(f"{where}: a prediction leaves 0 to 100 or falls with the sieve")
    want = test_errors(Q, P)
    if any(abs(a - b) > TOL for a, b in zip(errors, want)):
        found.append(f"{where}: an error is not that of its prediction")
    for k, v in means(Q, P, want).items():
        if abs(block[k] - v) > TOL:
            found.append(f"{where}: {k} is not the errors'")
    if [c["held_out"] for c in block["choices"]] != folds:
        found.append(f"{where}: the choices are not those of the protocol's folds")
    return found


def errors(doc: dict, intervals: bool | None = None) -> list[str]:
    """Every way the numbers of ``doc`` fail to follow from each other; empty when they do. ``intervals`` None recomputes the
    bootstrap intervals when numpy can be imported."""
    if intervals is None:
        intervals = importlib.util.find_spec("numpy") is not None
    found: list[str] = []
    names = [t["name"] for t in doc["tests"]]
    groups = [t["mixture"] for t in doc["tests"]]
    P = [t["passing"] for t in doc["tests"]]
    energy = [t["specific_energy_j_kg"] for t in doc["tests"]]
    expected_folds = {"one_out": [[n] for n in names],
                      "mixture_out": [[n for n, g in zip(names, groups) if g == x] for x in sorted(set(groups))]}
    folds = {p["id"]: p["folds"] for p in doc["protocols"]}
    if folds != expected_folds:
        found.append("protocols: the folds are not one test and one mixture held out")
    if doc["left_out"]["name"] in names:
        found.append("the left-out test enters the folds")
    for m in doc["methods"]:
        mid = m["id"]
        for p, block in m["protocols"].items():
            found += _block_errors(f"{mid}/{p}", block, P, names, folds[p])
        if m["energy"] is not None:
            for p, block in m["energy"].items():
                want = [abs(q - e) for q, e in zip(block["predictions"], energy)]
                if len(block["errors"]) != len(want) or any(abs(a - b) > TOL for a, b in zip(block["errors"], want)):
                    found.append(f"{mid}/energy {p}: an error is not that of its prediction")
                if abs(block["mean_error"] - _mean(round(w, 6) for w in want)) > TOL:
                    found.append(f"{mid}/energy {p}: the mean is not the errors'")
        left = m["left_out"]
        if abs(left["error"] - test_errors([left["prediction"]], [doc["left_out"]["passing"]])[0]) > TOL:
            found.append(f"{mid}: the left-out error is not that of its prediction")
    ids = [m["id"] for m in doc["methods"]]
    if doc["stored_predictions"]["included"] != ("tabpfn" in ids):
        found.append("stored_predictions disagrees with the methods")
    if found:
        return found
    proposed = doc["rule"]["proposed"]
    for quantity in ("product", "energy"):
        raw = {}
        for p in ("one_out", "mixture_out"):
            table = {m["id"]: (m["protocols"] if quantity == "product" else m["energy"])[p]["errors"] for m in doc["methods"]
                     if m["role"] != "ablation" and (quantity == "product" or m["energy"] is not None)}
            own = table.pop(proposed)
            best = min(table, key=lambda a: _mean(table[a]))
            d = [a - b for a, b in zip(own, table[best])]
            row = doc["comparison"][quantity][p]
            raw[p] = {"relative": _mean(d) / _mean(table[best]), "difference": _mean(d), "interval": row["interval"]}
            where = f"comparison {quantity}/{p}"
            if row["best_alternative"] != best:
                found.append(f"{where}: the best alternative is {best}")
            want = {"error": _mean(own), "best_error": _mean(table[best]), "relative": raw[p]["relative"], "difference": _mean(d)}
            if any(abs(row[k] - v) > TOL for k, v in want.items()):
                found.append(f"{where}: the numbers are not those of the errors")
            if row["better_in"] != sum(x < 0 for x in d) or row["tests"] != len(d):
                found.append(f"{where}: better_in or tests is wrong")
            if intervals:
                b = doc["bootstrap"]
                for key, g in (("interval", None), ("interval_by_mixture", groups)):
                    iv = interval(d, g, b["resamples"], b["seed"], b["percentiles"])
                    if any(abs(a - c) > 1e-5 for a, c in zip(row[key], iv)):
                        found.append(f"{where}: {key} is not the bootstrap's")
                    if key == "interval":
                        raw[p]["interval"] = iv
        clauses = [raw["one_out"]["relative"] <= -MIN_GAIN, raw["one_out"]["interval"][1] < 0, raw["mixture_out"]["difference"] < 0]
        out = doc["outcome"][quantity]
        if out["clauses"] != dict(zip(CLAUSES, clauses)):
            found.append(f"outcome {quantity}: a clause does not follow from the numbers")
        if out["outcome"] != ("accepted" if all(clauses) else "not_accepted"):
            found.append(f"outcome {quantity}: not what the rule gives")
    return found
