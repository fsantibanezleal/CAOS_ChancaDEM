"""Three held-out predictors of the HP500 throughput and power against the setting-only line (catalog row hp500-subspace
2.0.0): the stiff-subspace engine, the multi-fidelity engine and the nested stack, under the strict
leave-one-survey-out of ``loo`` and the paired bootstrap of ``comparison``, with the accept and kill rules of the plan
(CAOS_MANAGE ``plans/chancadem/plan-methods-2026-12.md`` decision 3) evaluated in the document.

THE RULES ARE FIXED BEFORE ANY RUN. Every constant below (the grids, the step, the iterations, the thresholds) was written
before the first result and is never tuned after one. A method is accepted or killed by the rule as written; nothing here
reads a result to choose a rule.

THE STIFF-SUBSPACE ENGINE. The engine's eight fitted scalars (``Hp500Scalars``) are reparameterised in the coordinates
of ``crusherbayes.PRIORS``: u = 0 is the shipped calibration and one unit of u_j is one prior standard deviation of scalar j
(its natural log for the scalars that are logs). Inside a fold, on the NINE TRAINING SURVEYS' INPUTS ONLY (css and f80, never
a target, never the held-out survey), the Jacobian J of the engine's log throughput (and, apart, of its log power) with
respect to u is taken at u = 0 by central differences; its singular value decomposition J = U S V^T gives the stiff
directions. Only the coefficients z of the k leading right singular vectors are free: u = V_k z, ridge toward 0, fitted by
Gauss-Newton with the Jacobian frozen at the shipped calibration on log y - log engine(u) of the training rows (GN_ITERS
steps), and the held-out survey is predicted by the engine itself at u = V_k z. k (1 to 3, at most the numerical rank) and
the ridge penalty (``LAMBDA_GRID``) are chosen inside the fold by an inner leave-one-out on the nine training surveys (the
mean absolute percentage error of the engine at the u fitted on the other eight); a tie goes to the smaller k and then to
the larger penalty, and every such tie is recorded. The sloppy-model concept is Transtrum et al. 2015
(https://arxiv.org/abs/1501.07668); the choice of the free combinations by input-only sensitivity inside the held-out folds
is the product's.

THE MULTI-FIDELITY ENGINE. y = rho engine(x) + a + b css, with engine(x) the engine at its shipped constants (the
``hp500-backbone`` document: no scalar is calibrated) and (rho, a, b) fitted by ridge toward (1, 0, 0) on the nine training
surveys; the penalty is chosen by an inner leave-one-out over ``LAMBDA_GRID`` (ties to the larger). The ridge works on the
dimensionless parameters (rho - 1, a / ybar, b s_css / ybar), ybar the mean and s_css the standard deviation of the training
rows. Kennedy and O'Hagan 2000 (https://tonyohagan.co.uk/academic/abs/techrep9.html) is the autoregressive form. Tested on
throughput; power is reported and labelled exploratory.

THE NESTED STACK. Members: B-lin, the line on css and f80 (``loo`` M2) and the engine (``loo`` M0), each refit on the
training rows. In each outer fold the weights on the simplex maximise sum_j log sum_m w_m N(y_j | p_mj, s_m^2) over the nine
training surveys, p_mj the member's prediction of survey j fitted on the other eight (the inner leave-one-out) and s_m^2 the
member's mean squared inner residual (Yao et al. 2018, https://arxiv.org/abs/1704.02030, the log score of the predictive
densities); the maximum is found by the EM iteration of the mixture weights, which is concave. The stack's prediction is the
weighted mean of the members refit on the nine surveys. CrusherBayes is a member only of the EXPLORATORY variant: its
document holds one posterior per survey, so its prediction of a training survey was fitted with the held-out one inside the
sample, and the variant is therefore labelled not leakage free and carries no verdict.

PAIRED DIFFERENCE. d_i = APE_i(method) - APE_i(B-lin) in percentage points, resampled as ``comparison`` does
(numpy.random.default_rng(42).integers(0, n, size=(20000, n)), the 2.5 and 97.5 percent quantiles), by that module's
``paired``. Nothing here is asserted: every number comes from the code.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import NamedTuple

import numpy as np

from ..model.crusher import evaluate, operating_from_survey
from ..model.crusher.capacity import HP500_QREF
from . import blin, comparison, crusherbayes, loo

SCHEMA = "chancadem.hp500.subspace/v2"
TARGETS = ("tph", "kW")
BOOT_RESAMPLES, BOOT_SEED, QUANTILES = comparison.BOOT_RESAMPLES, comparison.BOOT_SEED, comparison.QUANTILES

# ---- protocol constants, fixed before any run ------------------------------------------------------------------------
SCALARS = tuple(p.name for p in crusherbayes.PRIORS)
K_GRID = (1, 2, 3)
LAMBDA_GRID = (1e-4, 1e-3, 1e-2, 1e-1, 1.0, 10.0, 100.0)
JAC_STEP = 0.05          # central difference, in prior standard deviations
GN_ITERS = 3
RANK_TOL = 1e-6          # a singular value below this fraction of the largest counts as zero
ACCEPT_DIFF_PTS = -3.0   # the plan: a paired mean difference of at most -3.0 points ...
ACCEPT_OTHER_MAX_PTS = 1.0   # ... the other target no worse than +1.0 point
STACK_MARGIN_PTS = 1.5   # the plan: the stack at least 1.5 points below its best member ...
STACK_MAX_L1 = 0.5       # ... and the weight vectors of two folds at most 0.5 apart in L1
EM_ITERS = 20000
EM_TOL = 1e-12
TIE_DECIMALS = 9

STIFF, MULTI, STACK, STACK_CB = "stiff_subspace", "multifidelity_discrepancy", "nested_stack", "nested_stack_crusherbayes"
ACCEPT, KILL = "accept_vs_setting_line", "kill_stack"
NAMES = {"tph": "throughput", "kW": "power"}

NO_CRUSHERBAYES = {
    "en": "CrusherBayes is not a member of the stack: its document (hp500/crusherbayes.json) is not in this build, so the stack has "
          "the three members that are refit inside the folds and no exploratory variant is written.",
    "es": "CrusherBayes no es miembro del apilamiento: su documento (hp500/crusherbayes.json) no está en esta versión, así que el "
          "apilamiento tiene los tres miembros que se reajustan dentro de los pliegues y no se escribe la variante exploratoria.",
}
MISMATCHED_CRUSHERBAYES = {
    "en": "CrusherBayes is not a member of the stack: its document was sampled on another set of surveys than the CrusherCal "
          "document, so its predictions cannot be paired; the stack has the three members that are refit inside the folds.",
    "es": "CrusherBayes no es miembro del apilamiento: su documento se muestreó sobre otro conjunto de muestreos que el de "
          "CrusherCal, así que sus predicciones no se pueden parear; el apilamiento tiene los tres miembros que se reajustan "
          "dentro de los pliegues.",
}


def _r(x: float, nd: int = 6) -> float:
    return round(float(x), nd)


def _ape(pred: np.ndarray, measured: np.ndarray) -> np.ndarray:
    return 100.0 * np.abs(np.asarray(pred, dtype=float) - measured) / measured


# ---- the survey table of the folds -----------------------------------------------------------------------------------
@dataclass(frozen=True)
class Data:
    """What a fold reads: the inputs (css, f80), the measured targets ``y`` (only the training rows of a fold are read), the
    engine at its shipped constants ``eta`` (an input-only quantity), the capacity shape and the Bond draw of the M0 member."""
    survey: tuple[int, ...]
    css: np.ndarray
    f80: np.ndarray
    y: dict[str, np.ndarray]
    eta: dict[str, np.ndarray]
    shape: np.ndarray
    pd: np.ndarray

    @property
    def n(self) -> int:
        return int(self.css.size)

    @property
    def feat(self) -> np.ndarray:
        return np.column_stack([self.css, self.f80])


def data_from_backbone(bb: dict) -> Data:
    """The fold data of a ``chancadem.hp500.backbone/v1`` document."""
    rows = bb["surveys"]
    col = lambda f: np.array([f(r) for r in rows], dtype=float)  # noqa: E731
    return Data(
        survey=tuple(int(r["n"]) for r in rows),
        css=col(lambda r: r["measured"]["css_mm"]), f80=col(lambda r: r["measured"]["f80_mm"]),
        y={"tph": col(lambda r: r["measured"]["feed_tph"]), "kW": col(lambda r: r["measured"]["power_kw"])},
        eta={"tph": col(lambda r: r["backbone"]["throughput_tph"]), "kW": col(lambda r: r["backbone"]["calibrated_power_kw"])},
        shape=col(lambda r: r["backbone"]["throughput_tph"]) / HP500_QREF,
        pd=col(lambda r: r["backbone"]["bond_power_kw"]),
    )


def _train(n: int, i: int) -> np.ndarray:
    return loo.fold_indices(n, i, leaky=False)


# ---- the inner choice ------------------------------------------------------------------------------------------------
class Choice(NamedTuple):
    """The chosen candidate ``(k, lambda)``, whether several candidates tied at the best score and whether every candidate
    failed (an infinite score), in which case the smaller k and the larger penalty are chosen."""
    key: tuple[int, float]
    tie: bool
    fallback: bool


def choose(scores: dict[tuple[int, float], float]) -> Choice:
    """The candidate with the lowest inner score; a tie goes to the smaller k and then to the larger penalty."""
    finite = {key: round(s, TIE_DECIMALS) for key, s in scores.items() if math.isfinite(s)}
    if not finite:
        return Choice((min(k for k, _ in scores), max(lam for _, lam in scores)), False, True)
    best = min(finite.values())
    tied = sorted((key for key, s in finite.items() if s == best), key=lambda key: (key[0], -key[1]))
    return Choice(tied[0], len(tied) > 1, False)


# ---- the stiff-subspace engine ---------------------------------------------------------------------------------------
_PRIORS = crusherbayes.PRIORS
_CENTRE = np.array([p.mu for p in _PRIORS])
_SD = np.array([p.sd for p in _PRIORS])
_LO = np.array([p.lo for p in _PRIORS])
_HI = np.array([p.hi for p in _PRIORS])


@lru_cache(maxsize=400_000)
def _engine_log(css: float, f80: float, u: tuple[float, ...]) -> tuple[float, float] | None:
    """The engine's (log throughput, log power) at the scalars u (prior standard deviations from the shipped calibration,
    clipped to the prior's bounds); None when the engine refuses the point."""
    theta = np.clip(_CENTRE + _SD * np.asarray(u), _LO, _HI)
    try:
        r = evaluate(operating_from_survey(css, f80), crusherbayes.scalars_of(theta))
    except (ArithmeticError, ValueError):
        return None
    if not (r.throughput_tph > 0 and r.power_kw > 0 and math.isfinite(r.throughput_tph) and math.isfinite(r.power_kw)):
        return None
    return math.log(r.throughput_tph), math.log(r.power_kw)


def _logs(data: Data, rows: np.ndarray, u: np.ndarray, col: int) -> np.ndarray | None:
    out = []
    for r in rows:
        v = _engine_log(float(data.css[r]), float(data.f80[r]), tuple(float(x) for x in u))
        if v is None:
            return None
        out.append(v[col])
    return np.array(out)


def stiff_jacobian(data: Data, rows: np.ndarray, col: int) -> np.ndarray:
    """d log engine / d u at the shipped calibration on the survey ``rows`` (their inputs only), by central differences."""
    J = np.zeros((rows.size, len(SCALARS)))
    for j in range(len(SCALARS)):
        e = np.zeros(len(SCALARS))
        e[j] = JAC_STEP
        up, dn = _logs(data, rows, e, col), _logs(data, rows, -e, col)
        if up is None or dn is None:
            raise ValueError(f"the engine refuses the survey inputs at a step of {SCALARS[j]}")
        J[:, j] = (up - dn) / (2.0 * JAC_STEP)
    return J


def _fit_z(data: Data, target: str, col: int, rows: np.ndarray, Jk: np.ndarray, Vk: np.ndarray, lam: float) -> np.ndarray | None:
    """The coefficients z of the stiff directions on the survey ``rows``: ridge Gauss-Newton with the Jacobian frozen."""
    k = Vk.shape[1]
    z = np.zeros(k)
    if k == 0:
        return z
    logy = np.log(data.y[target][rows])
    root = math.sqrt(lam)
    for _ in range(GN_ITERS):
        f = _logs(data, rows, Vk @ z, col)
        if f is None:
            return None
        A = np.vstack([Jk, root * np.eye(k)])
        b = np.concatenate([logy - f, -root * z])
        z = z + np.linalg.lstsq(A, b, rcond=None)[0]
    return z


def _predict_u(data: Data, row: int, u: np.ndarray, col: int) -> float | None:
    v = _engine_log(float(data.css[row]), float(data.f80[row]), tuple(float(x) for x in u))
    return None if v is None else math.exp(v[col])


def subspace_fold(data: Data, i: int) -> dict[str, dict]:
    """The stiff-subspace engine on survey ``i`` held out: per target the prediction and the fold's record (k, lambda,
    the numerical rank, the singular values, z, the inner MAPE of the chosen candidate, whether it tied or fell back)."""
    train = _train(data.n, i)
    out: dict[str, dict] = {}
    for col, t in enumerate(TARGETS):
        J = stiff_jacobian(data, train, col)
        _, S, Vt = np.linalg.svd(J, full_matrices=False)
        V = Vt.T
        rank = int(np.sum(S > RANK_TOL * S[0])) if S[0] > 0 else 0
        ks = [k for k in K_GRID if k <= rank] or [0]
        pos = {int(r): p for p, r in enumerate(train)}
        scores: dict[tuple[int, float], float] = {}
        for k in ks:
            Vk = V[:, :k]
            for lam in LAMBDA_GRID:
                ape = []
                for j in train:
                    inner = train[train != j]
                    Jk = J[[pos[int(r)] for r in inner]] @ Vk
                    z = _fit_z(data, t, col, inner, Jk, Vk, lam)
                    p = None if z is None else _predict_u(data, int(j), Vk @ z, col)
                    if p is None:
                        ape = None
                        break
                    ape.append(100.0 * abs(p - data.y[t][j]) / data.y[t][j])
                scores[(k, lam)] = float(np.mean(ape)) if ape is not None else math.inf
        pick = choose(scores)
        k, lam = pick.key
        Vk = V[:, :k]
        z = _fit_z(data, t, col, train, J @ Vk, Vk, lam)
        pred = None if z is None else _predict_u(data, i, Vk @ z, col)
        if pred is None:   # the engine refused the fitted point: the shipped engine answers, recorded as a fallback
            z, pred = np.zeros(k), _predict_u(data, i, np.zeros(len(SCALARS)), col)
            pick = Choice(pick.key, pick.tie, True)
        out[t] = {"pred": float(pred), "record": {
            "survey": data.survey[i], "k": int(k), "lambda": float(lam), "rank": rank,
            "singular_values": [_r(s) for s in S], "z": [_r(v) for v in z],
            "inner_mape_pct": _r(scores[pick.key]) if math.isfinite(scores[pick.key]) else None,
            "tie": bool(pick.tie), "fallback": bool(pick.fallback)}}
    return out


# ---- the multi-fidelity engine ---------------------------------------------------------------------------------------
def multifidelity_fit(data: Data, target: str, idx: np.ndarray, lam: float) -> tuple[float, float, float]:
    """(rho, a, b) of y = rho engine + a + b css on the survey rows ``idx``, ridge toward (1, 0, 0) with penalty ``lam`` on the
    dimensionless parameters (rho - 1, a / ybar, b s_css / ybar)."""
    y, eta, css = data.y[target][idx], data.eta[target][idx], data.css[idx]
    ybar = float(y.mean())
    s = float(css.std()) or 1.0
    X = np.column_stack([eta / ybar, np.ones(idx.size), css / s])
    A = np.vstack([X, math.sqrt(lam) * np.eye(3)])
    q = np.linalg.lstsq(A, np.concatenate([(y - eta) / ybar, np.zeros(3)]), rcond=None)[0]
    return 1.0 + float(q[0]), float(q[1]) * ybar, float(q[2]) * ybar / s


def _mf_predict(data: Data, target: str, row: int, coef: tuple[float, float, float]) -> float:
    return coef[0] * data.eta[target][row] + coef[1] + coef[2] * data.css[row]


def multifidelity_fold(data: Data, i: int) -> dict[str, dict]:
    """The multi-fidelity engine on survey ``i`` held out: per target the prediction and the fold's record (lambda, rho,
    a, b, the inner MAPE)."""
    train = _train(data.n, i)
    out: dict[str, dict] = {}
    for t in TARGETS:
        scores: dict[tuple[int, float], float] = {}
        for lam in LAMBDA_GRID:
            ape = [100.0 * abs(_mf_predict(data, t, int(j), multifidelity_fit(data, t, train[train != j], lam)) - data.y[t][j]) / data.y[t][j]
                   for j in train]
            scores[(0, lam)] = float(np.mean(ape))
        pick = choose(scores)
        lam = pick.key[1]
        coef = multifidelity_fit(data, t, train, lam)
        out[t] = {"pred": float(_mf_predict(data, t, i, coef)), "record": {
            "survey": data.survey[i], "lambda": float(lam), "rho": _r(coef[0]), "a": _r(coef[1]), "b": _r(coef[2]),
            "inner_mape_pct": _r(scores[pick.key]), "tie": bool(pick.tie)}}
    return out


# ---- the nested stack ------------------------------------------------------------------------------------------------
MEMBERS = ("B_lin", "line_css_f80", "engine_M0")
CRUSHERBAYES = "crusherbayes"


def _member_predict(data: Data, member: str, target: str, fit_rows: np.ndarray, row: int) -> float:
    y = data.y[target]
    if member == "B_lin":
        return blin.predict_line(blin.fit_line(data.css, y, fit_rows), float(data.css[row]))
    if member == "line_css_f80":
        return loo.predict_freeform(loo.fit_freeform(data.feat, y, fit_rows), data.feat[row])
    if target == "tph":
        return loo.predict_capacity(loo.fit_capacity_base(data.shape, y, fit_rows), data.shape, row)
    zeta, pn = loo.fit_power_form(data.pd, y, fit_rows)
    return zeta * data.pd[row] + pn


def stack_weights(y: np.ndarray, preds: np.ndarray, sigma2: np.ndarray) -> np.ndarray:
    """The weights on the simplex that maximise sum_j log sum_m w_m N(y_j | preds[m, j], sigma2[m]), by the EM iteration of
    a mixture's weights from the uniform vector (the objective is concave in w, so the iteration reaches its maximum)."""
    y, preds, sigma2 = np.asarray(y, float), np.asarray(preds, float), np.asarray(sigma2, float)
    m = preds.shape[0]
    logd = -0.5 * (y[None, :] - preds) ** 2 / sigma2[:, None] - 0.5 * np.log(2.0 * math.pi * sigma2)[:, None]   # (m, n)
    w = np.full(m, 1.0 / m)
    for _ in range(EM_ITERS):
        a = np.log(np.maximum(w, 1e-300))[:, None] + logd
        a -= a.max(axis=0, keepdims=True)
        r = np.exp(a)
        r /= r.sum(axis=0, keepdims=True)
        new = r.mean(axis=1)
        done = float(np.max(np.abs(new - w))) < EM_TOL
        w = new
        if done:
            break
    return w / w.sum()


def max_l1_distance(weights: list[dict[str, float]]) -> float:
    """The largest L1 distance between the weight vectors of any two folds (0 with a single fold)."""
    best = 0.0
    for a in range(len(weights)):
        for b in range(a + 1, len(weights)):
            best = max(best, sum(abs(weights[a][k] - weights[b][k]) for k in weights[a]))
    return best


def stack_fold(data: Data, i: int, crusherbayes_pred: dict[str, np.ndarray] | None = None) -> dict[str, dict]:
    """The nested stack on survey ``i`` held out. Per target: the stack's prediction and the fold's record (the weights,
    the members' inner residual deviations, the members' predictions of the held-out survey). ``crusherbayes_pred`` (per
    target, the CrusherBayes held-out predictions of every survey) adds the exploratory member, whose inner predictions
    are the document's and therefore saw the held-out survey."""
    train = _train(data.n, i)
    out: dict[str, dict] = {}
    for t in TARGETS:
        members = list(MEMBERS) + ([CRUSHERBAYES] if crusherbayes_pred is not None else [])
        inner = np.empty((len(members), train.size))
        outer = np.empty(len(members))
        for m, name in enumerate(members):
            if name == CRUSHERBAYES:
                inner[m] = np.asarray(crusherbayes_pred[t], float)[train]
                outer[m] = float(crusherbayes_pred[t][i])
                continue
            for p, j in enumerate(train):
                inner[m, p] = _member_predict(data, name, t, train[train != j], int(j))
            outer[m] = _member_predict(data, name, t, train, i)
        y = data.y[t][train]
        floor = (1e-6 * float(y.mean())) ** 2
        sigma2 = np.maximum(np.mean((y[None, :] - inner) ** 2, axis=1), floor)
        w = stack_weights(y, inner, sigma2)
        out[t] = {"pred": float(w @ outer), "record": {
            "survey": data.survey[i], "members": members,
            "weights": {name: _r(w[m]) for m, name in enumerate(members)},
            "sigma": {name: _r(math.sqrt(sigma2[m])) for m, name in enumerate(members)},
            "member_pred": {name: _r(outer[m], 4) for m, name in enumerate(members)}}}
    return out


# ---- the rules -------------------------------------------------------------------------------------------------------
def accept_conditions(mean_diff: float, ci_upper: float, other_diff: float) -> dict[str, bool]:
    """The accept rule of the plan on one target: the paired mean difference at most -3.0 points, the upper bound of its 95
    percent interval below 0, the other target's mean difference at most +1.0 point."""
    return {"diff_at_most": bool(mean_diff <= ACCEPT_DIFF_PTS), "upper_below_zero": bool(ci_upper < 0.0),
            "other_target_within": bool(other_diff <= ACCEPT_OTHER_MAX_PTS)}


def stack_conditions(margin_pts: float, max_l1: float) -> dict[str, bool]:
    """The kill rule of the stack on one target: at least 1.5 points below its best member and no two folds' weight vectors
    more than 0.5 apart in L1 (a stack that fails a clause is killed)."""
    return {"margin_at_least": bool(margin_pts >= STACK_MARGIN_PTS), "weights_stable": bool(max_l1 <= STACK_MAX_L1)}


def accept_checks(paired: dict[str, dict], exploratory: tuple[str, ...] = ()) -> dict[str, dict]:
    """The accept rule on each target from the paired rows (``comparison.paired`` blocks)."""
    out = {}
    for t in TARGETS:
        other = paired[[x for x in TARGETS if x != t][0]]
        numbers = {"mean_diff_pts": paired[t]["mean_diff_pts"], "ci_upper": paired[t]["ci95"][1],
                   "other_target_mean_diff_pts": other["mean_diff_pts"]}
        cond = accept_conditions(numbers["mean_diff_pts"], numbers["ci_upper"], numbers["other_target_mean_diff_pts"])
        out[t] = {"passes": all(cond.values()), "exploratory": t in exploratory, "numbers": numbers, "conditions": cond}
    return out


def paired_block(pred: np.ndarray, ref_pred: np.ndarray, measured: np.ndarray, idx: np.ndarray) -> dict:
    """The paired difference of predictions against a reference's over the resamples ``idx``: ``comparison.paired``."""
    return comparison.paired(_ape(pred, measured), _ape(ref_pred, measured), idx)


def accept_rule(measured: dict[str, np.ndarray], preds: dict[str, np.ndarray], blin_ape: dict[str, np.ndarray], idx: np.ndarray,
                exploratory: tuple[str, ...] = ()) -> dict[str, dict]:
    """The accept rule on synthetic or real predictions: per target ``{"paired": ..., "check": ...}``."""
    paired = {t: comparison.paired(_ape(preds[t], measured[t]), np.asarray(blin_ape[t], float), idx) for t in TARGETS}
    checks = accept_checks(paired, exploratory)
    return {t: {"paired": paired[t], "check": checks[t]} for t in TARGETS}


def _clauses(check: dict) -> str:
    failed = [c for c, ok in check["conditions"].items() if not ok]
    return "fails " + ", ".join(failed) if failed else "passes every clause"


def method_verdict(rule: str, per_target: dict[str, dict], exploratory: tuple[str, ...] = ()) -> dict[str, str]:
    """The verdict of a method from its targets' checks: ``accepted`` or ``killed`` under the accept rule, ``retained`` or
    ``killed`` under the stack rule; a target in ``exploratory`` carries no part of it. One target that passes is enough."""
    decisive = [t for t in TARGETS if t not in exploratory]
    passed = [t for t in decisive if per_target[t]["check"]["passes"]]
    where = " and ".join(NAMES[t] for t in decisive)
    detail = "; ".join(f"{NAMES[t]} {_clauses(per_target[t]['check'])}" for t in decisive)
    if rule == ACCEPT:
        verdict = "accepted" if passed else "killed"
        nums = per_target[passed[0] if passed else decisive[0]]["check"]["numbers"]
        figures = (f" (mean difference against B-lin {nums['mean_diff_pts']:+.2f} points, 95 percent interval upper bound "
                   f"{nums['ci_upper']:+.2f}, other target {nums['other_target_mean_diff_pts']:+.2f})") if nums else ""
        basis = f"decided on {where}: {detail}{figures}; accept needs a difference of at most {ACCEPT_DIFF_PTS} points, an upper " \
                f"bound below 0 and the other target at most {ACCEPT_OTHER_MAX_PTS:+.1f} point"
    else:
        verdict = "retained" if passed else "killed"
        basis = f"decided on {where}: {detail}; the stack is retained on a target when it is at least {STACK_MARGIN_PTS} points " \
                f"below its best member and its weights stay within {STACK_MAX_L1} in L1 between folds"
    return {"verdict": verdict, "basis": basis}


# ---- the document ----------------------------------------------------------------------------------------------------
def reference_ape(loo_doc: dict, target: str) -> np.ndarray:
    """B-lin's held-out absolute percentage errors from the LOO document, as ``comparison`` reads them."""
    block = loo_doc["loo"][target]
    return _ape(np.array(block["strict"]["pred"]["B_lin"], dtype=float), np.array(block["measured"], dtype=float))


def _input(path: str, doc: dict) -> dict:
    return {"path": path, "schema": str(doc["schema"]), "engine_version": str(doc["engine_version"])}


def _target_block(pred: list[float], measured: np.ndarray, ref_ape: np.ndarray, idx: np.ndarray, folds: list[dict]) -> dict:
    pred_r = np.array([_r(p, 4) for p in pred])
    ape = np.array([_r(v) for v in _ape(pred_r, measured)])
    return {"pred": [float(v) for v in pred_r], "ape_pct": [float(v) for v in ape], "mape_pct": _r(ape.mean()),
            "paired": comparison.paired(ape, ref_ape, idx), "folds": folds}


def _method(mid: str, label: str, rule: str, leakage_free: bool, folds: dict[str, list[dict]], preds: dict[str, list[float]],
            measured: dict[str, np.ndarray], ref_ape: dict[str, np.ndarray], idx: np.ndarray, exploratory: tuple[str, ...]) -> dict:
    targets = {t: _target_block(preds[t], measured[t], ref_ape[t], idx, folds[t]) for t in TARGETS}
    return {"id": mid, "label": label, "rule": rule, "leakage_free": leakage_free, "targets": targets, "stack": None,
            "verdict": None, "_exploratory": exploratory}


def _stack_reading(method: dict, members: list[str]) -> dict:
    out = {}
    for t in TARGETS:
        block = method["targets"][t]
        member_mape = {}
        for name in members:
            ape = np.array([_r(v) for v in _ape(np.array([f["member_pred"][name] for f in block["folds"]]), np.array(method["_measured"][t]))])
            member_mape[name] = _r(ape.mean())
        best = min(members, key=lambda n: (member_mape[n], members.index(n)))
        weights = [f["weights"] for f in block["folds"]]
        out[t] = {"members": members, "member_mape_pct": member_mape, "best_member": best, "best_member_mape_pct": member_mape[best],
                  "margin_pts": _r(member_mape[best] - block["mape_pct"]),
                  "max_l1_weight_distance": _r(max_l1_distance(weights)),
                  "mean_weights": {n: _r(float(np.mean([w[n] for w in weights]))) for n in members}}
    return out


def _judge(method: dict, measured: dict[str, np.ndarray]) -> dict:
    """Attach the checks and the verdict of ``method`` (a row of ``_method``) and drop the working keys."""
    exploratory = method.pop("_exploratory")
    method["_measured"] = measured
    if method["rule"] == ACCEPT:
        checks = accept_checks({t: method["targets"][t]["paired"] for t in TARGETS}, exploratory)
    else:
        members = method["targets"]["tph"]["folds"][0]["members"]
        method["stack"] = _stack_reading(method, members)
        checks = {}
        for t in TARGETS:
            s = method["stack"][t]
            cond = stack_conditions(s["margin_pts"], s["max_l1_weight_distance"])
            checks[t] = {"passes": all(cond.values()), "exploratory": t in exploratory,
                         "numbers": {"best_member": s["best_member"], "best_member_mape_pct": s["best_member_mape_pct"],
                                     "margin_pts": s["margin_pts"], "max_l1_weight_distance": s["max_l1_weight_distance"]},
                         "conditions": cond}
    for t in TARGETS:
        method["targets"][t]["check"] = checks[t]
    method.pop("_measured")
    if method["leakage_free"]:
        method["verdict"] = method_verdict(method["rule"], {t: method["targets"][t] for t in TARGETS}, exploratory)
    else:
        method["verdict"] = {"verdict": "not_evaluated", "basis": "the CrusherBayes member predicted each training survey from a "
                             "posterior fitted on the other nine surveys, the held-out one among them, so the weights and the "
                             "prediction read the held-out survey: the variant is reported for information and is not judged"}
    return method


def build(backbone: dict, loo_doc: dict, cb: dict | None, version: str) -> dict:
    """The ``chancadem.hp500.subspace/v2`` document from ``hp500-backbone``, ``hp500-loo`` and, when present,
    ``hp500-crusherbayes``. Pure: no file I/O. Deterministic: no random draw but the bootstrap's seeded one."""
    data = data_from_backbone(backbone)
    n = data.n
    if int(loo_doc["n"]) != n or any(loo_doc["loo"][t]["measured"] != [_r(v, 2) for v in data.y[t]] for t in TARGETS):
        raise ValueError("the LOO document and the backbone document are not on the same surveys")
    note = dict(NO_CRUSHERBAYES)
    if cb is not None and (int(cb["n"]) != n or any(cb["loo"][t]["measured"] != loo_doc["loo"][t]["measured"] for t in TARGETS)):
        cb, note = None, dict(MISMATCHED_CRUSHERBAYES)
    idx = np.random.default_rng(BOOT_SEED).integers(0, n, size=(BOOT_RESAMPLES, n))
    measured = {t: np.array(loo_doc["loo"][t]["measured"], dtype=float) for t in TARGETS}
    ref = {t: np.array([_r(v) for v in reference_ape(loo_doc, t)]) for t in TARGETS}

    def collect(fold, label: str, mid: str, rule: str, leakage_free: bool, exploratory: tuple[str, ...]) -> dict:
        res = [fold(i) for i in range(n)]
        return _judge(_method(mid, label, rule, leakage_free, {t: [r[t]["record"] for r in res] for t in TARGETS},
                              {t: [r[t]["pred"] for r in res] for t in TARGETS}, measured, ref, idx, exploratory), measured)

    methods = [
        collect(lambda i: subspace_fold(data, i), "The engine with its stiff directions free (singular vectors of the training "
                "surveys' sensitivities, k and the ridge by an inner leave-one-out)", STIFF, ACCEPT, True, ()),
        collect(lambda i: multifidelity_fold(data, i), "The engine at its shipped constants with a scale and two discrepancy "
                "scalars, ridge toward (1, 0, 0)", MULTI, ACCEPT, True, ("kW",)),
        collect(lambda i: stack_fold(data, i), "The nested stack of B-lin, the line on css and f80 and the engine, weights by the "
                "inner leave-one-out log predictive density", STACK, KILL, True, ()),
    ]
    if cb is not None:
        cbp = {t: np.array(cb["loo"][t]["pred_mean"], dtype=float) for t in TARGETS}
        methods.append(collect(lambda i: stack_fold(data, i, cbp), "The same stack with CrusherBayes as a fourth member "
                               "(exploratory: its predictions of the training surveys saw the held-out one)", STACK_CB,
                               KILL, False, ()))
    return {
        "schema": SCHEMA,
        "source": dict(loo_doc["source"]),
        "engine_version": version,
        "n": n,
        "bootstrap": {"method": comparison.BOOT_METHOD, "resamples": BOOT_RESAMPLES, "seed": BOOT_SEED, "quantiles": list(QUANTILES)},
        "inputs": {"backbone": _input("hp500/backbone.json", backbone), "loo": _input("hp500/loo.json", loo_doc),
                   "crusherbayes": None if cb is None else _input("hp500/crusherbayes.json", cb)},
        "crusherbayes": {"included": cb is not None, "note": None if cb is not None else note},
        "protocol": {
            "folds": "strict leave-one-survey-out: in every fold the Jacobian, the singular vectors, k, the penalty, the "
                     "coefficients and the weights are computed from the nine training surveys; the held-out survey enters only "
                     "the prediction",
            "scalars": list(SCALARS), "k_grid": list(K_GRID), "lambda_grid": list(LAMBDA_GRID), "jacobian_step": JAC_STEP,
            "gauss_newton_iterations": GN_ITERS, "rank_tolerance": RANK_TOL,
            "rules": {"accept_diff_pts": ACCEPT_DIFF_PTS, "accept_other_max_pts": ACCEPT_OTHER_MAX_PTS,
                      "stack_margin_pts": STACK_MARGIN_PTS, "stack_max_l1": STACK_MAX_L1}},
        "measured": {t: [_r(v, 2) for v in measured[t]] for t in TARGETS},
        "reference": {"method": "B_lin", "targets": {t: {"mape_pct": float(loo_doc["loo"][t]["strict"]["B_lin"]["mape_pct"]),
                                                          "ape_pct": [float(v) for v in ref[t]]} for t in TARGETS}},
        "methods": methods,
    }
