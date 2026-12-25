"""The methods of the jaw-test study: the feed-dependent breakage operator and its ablations, and the alternatives it is
held against. Each is a class with ``fit(W, P, choices=None)``, ``predict(W)`` and ``choices()``; ``W`` holds the feed
fractions (n by 8), ``P`` the products (n by 10, percent passing; n by 1 for the specific energy). ``fit`` reads the
training tests alone. ``choices`` is what a fit decided (hyperparameters, penalty, number of components, scalars): given
back to ``fit`` it reproduces the model without a search. numpy only."""
from __future__ import annotations

import math

import numpy as np

from .tests import FEED_SIZES_MM, FEED_UPPER_MM, SIEVES_MM

X = np.array(FEED_SIZES_MM)
FEED_EDGES = np.array(FEED_UPPER_MM)
Y = np.array(SIEVES_MM)
U, V = np.log(X), np.log(Y)
SEED = 0


def physical(P: np.ndarray) -> np.ndarray:
    """A product made physical: clipped to 0 to 100, then the closest rising sequence with the sieve (pool adjacent
    violators: neighbours that fall are replaced by their mean until none does)."""
    P = np.clip(np.atleast_2d(P), 0, 100)
    if P.shape[1] == 1:
        return P
    out = []
    for row in P:
        blocks: list[list[float]] = []            # [mean, size]
        for value in row:
            blocks.append([value, 1])
            while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
                b = blocks.pop()
                a = blocks.pop()
                blocks.append([(a[0] * a[1] + b[0] * b[1]) / (a[1] + b[1]), a[1] + b[1]])
        out.append(np.concatenate([np.full(int(size), value) for value, size in blocks]))
    return np.array(out)


# ---- a minimiser without derivatives (Nelder and Mead 1965, the usual coefficients) -----------------------------------

def nelder_mead(f, x0, step, tol=1e-7, most=4000):
    n = len(x0)
    S = [np.array(x0, float)] + [np.array(x0, float) + step * np.eye(n)[i] for i in range(n)]
    F = [f(s) for s in S]
    used = n + 1
    while used < most:
        order = np.argsort(F)
        S = [S[i] for i in order]
        F = [F[i] for i in order]
        if abs(F[-1] - F[0]) < tol * (1 + abs(F[0])) and max(np.abs(S[-1] - S[0])) < 1e-4:
            break
        c = np.mean(S[:-1], axis=0)
        r = c + (c - S[-1])                                      # reflection
        fr = f(r)
        used += 1
        if fr < F[0]:
            e = c + 2 * (c - S[-1])                              # expansion
            fe = f(e)
            used += 1
            S[-1], F[-1] = (e, fe) if fe < fr else (r, fr)
        elif fr < F[-2]:
            S[-1], F[-1] = r, fr
        else:
            k = c + 0.5 * ((r if fr < F[-1] else S[-1]) - c)     # contraction
            fk = f(k)
            used += 1
            if fk < min(fr, F[-1]):
                S[-1], F[-1] = k, fk
            else:                                                # shrink towards the best
                S = [S[0]] + [S[0] + 0.5 * (s - S[0]) for s in S[1:]]
                F = [F[0]] + [f(s) for s in S[1:]]
                used += n
    i = int(np.argmin(F))
    return S[i], F[i]


def minimise(f, starts, step=0.5, restarts=2):
    """The best of Nelder and Mead from every start, each restarted until it no longer improves."""
    best = None
    for x0 in starts:
        x, v = nelder_mead(f, x0, step)
        for _ in range(restarts):
            x, w = nelder_mead(f, x, step / 2)
            if v - w < 1e-5:
                v = min(v, w)
                break
            v = w
        if best is None or v < best[1]:
            best = x, v
    return best


# ---- the proposed method: a breakage operator that depends on the feed ------------------------------------------------

def se(a: np.ndarray, b: np.ndarray, length: float) -> np.ndarray:
    """Squared-exponential kernel exp(-((a - b) / length)^2 / 2) between two sets of points."""
    return np.exp(-0.5 * ((a[:, None] - b[None, :]) / length) ** 2)


# prior mean and standard deviation of each log hyperparameter; s1, s2, st, se are shares of the spread between tests,
# lx, ly, ln lengths in ln(size)
PRIOR = {"s1": (math.log(0.5), 1.0), "s2": (math.log(0.5), 1.0), "st": (math.log(0.5), 1.0), "se": (math.log(0.2), 1.0),
         "lx": (0.0, 0.5), "ly": (math.log(1.5), 0.5), "ln": (math.log(1.5), 0.5)}


class Operator:
    """A Gaussian process over feed distributions. With A the feed fractions minus their training mean and Z the products
    standardised per sieve, the prior is Z = level + f(A) + noise, with covariance

        cov(Z[t, y], Z[t', y']) = k(A_t, A_t') Ky(y, y') + delta(t, t') N(y, y')
        k = s1^2 S / <diag S> + s2^2 S^2 / <diag S^2>,   S = A Kx A^T       (superposition and its square)
        N = st^2 Kn + (se^2 + 1e-8) I

    Kx smooth over the feed classes, Ky and Kn over the sieves (both in ln size), a free level per sieve, and the
    hyperparameters by the restricted likelihood with the priors of ``PRIOR``. ``second`` keeps the square (the effect of
    the classes on each other); ``smooth_x`` and ``smooth_y`` keep the smoothness."""

    def __init__(self, second: bool = True, smooth_x: bool = True, smooth_y: bool = True):
        self.second, self.smooth_x, self.smooth_y = second, smooth_x, smooth_y
        self.names = ["s1"] + (["s2"] if second else []) + ["st", "se"] + (["lx"] if smooth_x else []) + (["ly", "ln"] if smooth_y else [])

    def _kernels(self, h, m, v):
        k = {**dict(s2=0.0, lx=None, ly=None, ln=None), **{n: math.exp(x) for n, x in zip(self.names, h)}}
        Kx = se(U, U, k["lx"]) if self.smooth_x else np.eye(len(U))
        Ky = se(v, v, k["ly"]) if self.smooth_y else np.eye(m)
        Kn = se(v, v, k["ln"]) if self.smooth_y else np.eye(m)
        return k, Kx, Ky, k["st"] ** 2 * Kn + (k["se"] ** 2 + 1e-8) * np.eye(m)

    def _feed(self, k, Kx, A, B, scale=None):
        """The kernel between feeds, each term divided by its mean over the training feeds so s1 and s2 are shares."""
        S = A @ Kx @ B.T
        if scale is None:
            scale = max(np.mean(np.diag(S)), 1e-12), max(np.mean(np.diag(S) ** 2), 1e-24)
        return k["s1"] ** 2 * S / scale[0] + k["s2"] ** 2 * S ** 2 / scale[1], scale

    def _search(self, A, Z):
        n, m = Z.shape
        Q = np.linalg.svd(np.eye(n) - 1.0 / n)[0][:, :n - 1]     # contrasts: the free level leaves the likelihood
        C = Q.T @ Z

        def loss(h):
            if np.any(np.abs(h) > 8):
                return 1e6 + float(np.sum(np.abs(h)))
            k, Kx, Ky, N = self._kernels(h, m, self.v)
            F, _ = self._feed(k, Kx, A, A)
            L = np.linalg.cholesky(N)
            Li = np.linalg.inv(L)
            d, E = np.linalg.eigh(Li @ Ky @ Li.T)
            f, G = np.linalg.eigh(Q.T @ F @ Q)
            R = G.T @ C @ Li.T @ E
            D = np.maximum(f, 0)[:, None] * np.maximum(d, 0)[None, :] + 1.0
            nll = 0.5 * np.sum(R ** 2 / D) + 0.5 * np.sum(np.log(D)) + (n - 1) * np.sum(np.log(np.diag(L)))
            return float(nll + sum(0.5 * ((x - PRIOR[a][0]) / PRIOR[a][1]) ** 2 for a, x in zip(self.names, h)))

        mid = np.array([PRIOR[a][0] for a in self.names])
        width = np.array([PRIOR[a][1] for a in self.names])
        rng = np.random.default_rng(SEED)
        starts = [mid] + [mid + rng.normal(size=len(mid)) * width for _ in range(5)]
        return minimise(loss, starts)[0]

    def fit(self, W, P, choices=None):
        n, m = P.shape
        self.v = V if m == len(V) else np.zeros(m)
        self.mid, self.sd = W.mean(axis=0), P.std(axis=0, ddof=1) + 1e-12
        self.level = P.mean(axis=0)
        A, Z = W - self.mid, (P - self.level) / self.sd
        if choices is None:
            self.h = self._search(A, Z)
        else:
            self.h = np.array([choices["parameters"][f"log_{a}"] for a in self.names])
        k, Kx, Ky, N = self._kernels(self.h, m, self.v)
        F, self.scale = self._feed(k, Kx, A, A)
        big = np.kron(Ky, F) + np.kron(N, np.eye(n))
        H = np.kron(np.eye(m), np.ones((n, 1)))
        z = Z.T.reshape(-1)
        Bi = np.linalg.solve(big, np.column_stack([H, z]))
        self.beta = np.linalg.solve(H.T @ Bi[:, :-1], H.T @ Bi[:, -1])      # the level per sieve
        self.alpha = (Bi[:, -1] - Bi[:, :-1] @ self.beta).reshape(m, n)
        self.A, self.k, self.Kx, self.Ky = A, k, Kx, Ky
        return self

    def predict(self, W):
        F, _ = self._feed(self.k, self.Kx, W - self.mid, self.A, self.scale)
        return self.level + self.sd * (self.beta + (F @ (self.Ky @ self.alpha).T))

    def choices(self) -> dict:
        return {"parameters": {f"log_{a}": float(x) for a, x in zip(self.names, self.h)}}


# ---- the alternatives -------------------------------------------------------------------------------------------------

class Mean:
    """The mean product of the training tests."""

    def fit(self, W, P, choices=None):
        self.p = P.mean(axis=0)
        return self

    def predict(self, W):
        return np.repeat(self.p[None, :], len(W), axis=0)

    def choices(self) -> dict:
        return {}


class Regression:
    """Least squares at every sieve on named features of the feed (the forms of the paper)."""

    def __init__(self, features):
        self.features = features

    def fit(self, W, P, choices=None):
        D = np.column_stack([np.ones(len(W)), self.features(W)])
        self.c = np.linalg.lstsq(D, P, rcond=None)[0]
        return self

    def predict(self, W):
        return np.column_stack([np.ones(len(W)), self.features(W)]) @ self.c

    def choices(self) -> dict:
        return {}


def fine_and_coarse(W):
    """The mass under 12.4 mm and over 45 mm of the feed [percent]."""
    return 100 * np.column_stack([W[:, 0], W[:, 5:].sum(axis=1)])


def d80(W):
    """The feed's 80 percent passing size [mm], linear inside its feed class."""
    cum = np.concatenate([np.zeros((len(W), 1)), np.cumsum(W, axis=1)], axis=1)
    edges = np.concatenate([[0.0], FEED_EDGES])
    out = []
    for r in cum:
        k = int(np.searchsorted(r, 0.8 - 1e-12))
        out.append(edges[k - 1] + (edges[k] - edges[k - 1]) * (0.8 - r[k - 1]) / (r[k] - r[k - 1]))
    return np.array(out)


def only_d80(W):
    return d80(W)[:, None]


def standard(A):
    """Column mean and standard deviation (1 where a column does not vary)."""
    mean, sd = A.mean(axis=0), A.std(axis=0, ddof=1)
    return mean, np.where(sd > 1e-12, sd, 1.0)


def pick(grid, predict, W, P):
    """The grid value of least squared error, outputs standardised, leaving one training test out at a time."""
    n = len(W)
    sd = P.std(axis=0, ddof=1) + 1e-12
    cost = [sum(float(np.sum(((predict(g, np.arange(n) != i, [i])[0] - P[i]) / sd) ** 2)) for i in range(n)) for g in grid]
    return list(grid)[int(np.argmin(cost))]


class _Standardised:
    """Shared by ridge and partial least squares: the standardised linear model (mean_W, sd_W, mean_P, sd_P, coefficients)."""

    @staticmethod
    def _one(c, W):
        m, s, q, r, b = c
        return q + r * ((W - m) / s @ b)

    def predict(self, W):
        return self._one(self.c, W)


class Ridge(_Standardised):
    """Ridge regression on the eight fractions; the penalty by leaving one training test out."""

    GRID = np.logspace(-3, 3, 25)

    def _coef(self, W, P, lam):
        m, s = standard(W)
        q, r = standard(P)
        A = (W - m) / s
        return m, s, q, r, np.linalg.solve(A.T @ A + lam * np.eye(A.shape[1]), A.T @ ((P - q) / r))

    def fit(self, W, P, choices=None):
        if choices is None:
            self.lam = pick(self.GRID, lambda lam, a, b: self._one(self._coef(W[a], P[a], lam), W[b]), W, P)
        else:
            self.lam = choices["penalty"]
        self.c = self._coef(W, P, self.lam)
        return self

    def choices(self) -> dict:
        return {"penalty": float(self.lam)}


class PartialLeastSquares(_Standardised):
    """Partial least squares with several outputs (NIPALS), standardised, one to five components."""

    def _coef(self, W, P, n_components):
        m, s = standard(W)
        q, r = standard(P)
        A, B = (W - m) / s, (P - q) / r
        weights, loadings, outputs = [], [], []
        for _ in range(n_components):
            u = B[:, [int(np.argmax(B.var(axis=0)))]]
            for _ in range(500):
                w = A.T @ u
                w /= np.linalg.norm(w) + 1e-15
                t = A @ w
                c = B.T @ t / (t.T @ t)
                un = B @ c / (c.T @ c)
                if np.linalg.norm(un - u) < 1e-10 * np.linalg.norm(un):
                    break
                u = un
            p = A.T @ t / (t.T @ t)
            A = A - t @ p.T
            B = B - t @ c.T
            weights.append(w)
            loadings.append(p)
            outputs.append(c)
        w, p, c = (np.hstack(x) for x in (weights, loadings, outputs))
        return m, s, q, r, w @ np.linalg.solve(p.T @ w, c.T)

    def fit(self, W, P, choices=None):
        if choices is None:
            self.n = pick(range(1, 6), lambda n, a, b: self._one(self._coef(W[a], P[a], n), W[b]), W, P)
        else:
            self.n = choices["components"]
        self.c = self._coef(W, P, self.n)
        return self

    def choices(self) -> dict:
        return {"components": int(self.n)}


class GaussianProcess:
    """A Gaussian process with one length on the eight standardised fractions, the same for every sieve, each sieve on its
    own; amplitude, length and noise by the restricted likelihood."""

    NAMES = ("log_amplitude", "log_length", "log_noise")
    STARTS = ((-0.5, 1.0, -0.5), (0.0, 2.0, -1.0), (-1.0, 0.0, 0.0))

    def fit(self, W, P, choices=None):
        n, m = P.shape
        self.m, self.s = standard(W)
        self.q, self.r = standard(P)
        A = (W - self.m) / self.s
        Z = (P - self.q) / self.r
        D2 = ((A[:, None] - A[None]) ** 2).sum(axis=2)
        Q = np.linalg.svd(np.eye(n) - 1.0 / n)[0][:, :n - 1]
        C = Q.T @ Z

        def loss(h):
            if np.any(np.abs(h) > 8):
                return 1e6 + float(np.sum(np.abs(h)))
            K = math.exp(2 * h[0]) * np.exp(-0.5 * D2 / math.exp(2 * h[1]))
            f, G = np.linalg.eigh(Q.T @ K @ Q)
            d = np.maximum(f, 0) + math.exp(2 * h[2]) + 1e-8
            return float(0.5 * np.sum((G.T @ C) ** 2 / d[:, None]) + 0.5 * m * np.sum(np.log(d)))

        if choices is None:
            self.h = minimise(loss, [np.array(x) for x in self.STARTS])[0]
        else:
            self.h = np.array([choices["parameters"][k] for k in self.NAMES])
        K = math.exp(2 * self.h[0]) * np.exp(-0.5 * D2 / math.exp(2 * self.h[1])) + (math.exp(2 * self.h[2]) + 1e-8) * np.eye(n)
        o = np.ones(n)
        Ki = np.linalg.inv(K)
        self.b = (o @ Ki @ Z) / (o @ Ki @ o)
        self.a = Ki @ (Z - self.b)
        self.A = A
        return self

    def predict(self, W):
        A = (W - self.m) / self.s
        K = math.exp(2 * self.h[0]) * np.exp(-0.5 * ((A[:, None] - self.A[None]) ** 2).sum(axis=2) / math.exp(2 * self.h[1]))
        return self.q + self.r * (self.b + K @ self.a)

    def choices(self) -> dict:
        return {"parameters": {k: float(x) for k, x in zip(self.NAMES, self.h)}}


class PopulationBalance:
    """The product's population balance (Whiten 1972) at the setting of the tests: K1, K2, K3, t10 and the fine slope of the
    breakage function by least squares. Within a feed class the passing is a straight line in the logarithm of size; under
    12.4 mm it is proportional to size. The grid, the classification C(d), the Austin breakage and the closing of its
    columns over the grid classes are those of ``model/crusher``: for the same parameters both give the same product
    (JT-010)."""

    EDGES = 256.0 / np.sqrt(2.0) ** np.arange(29)
    MID = np.sqrt(EDGES[:-1] * EDGES[1:])
    BETA = 4.2
    NAMES = ("log_k1", "log_k2_gap", "log_k3", "t10_logit", "fine_slope_logit")
    STARTS = ((3, 2, 2.3, 0, -1), (1.5, 4, 1, -1, 0), (4, 0.5, 2.3, 1, -1), (2, 6, 3, -1, -1.5))

    def __init__(self):
        e = self.EDGES
        lower = np.concatenate([[0.0], FEED_EDGES[:-1]])
        spread = []
        for a, b in zip(lower, FEED_EDGES):
            c = np.clip(e / b, 0, 1) if a == 0 else np.clip((np.log(e) - math.log(a)) / (math.log(b) - math.log(a)), 0, 1)
            spread.append(np.append(c[:-1] - c[1:], c[-1]))      # the last class is all that is finer than the grid
        self.spread = np.array(spread)                           # feed class to grid class (8 by 29)

    def operator(self, h):
        """The class-to-class product operator (28 by 28), per unit of parent."""
        k1 = math.exp(h[0])
        k2 = k1 * (1.05 + math.exp(h[1]))
        k3 = math.exp(h[2])
        t10 = 0.02 + 0.6 / (1 + math.exp(-h[3]))
        g = 0.05 + 1.5 / (1 + math.exp(-h[4]))
        d = self.MID
        r = np.clip((k2 - d) / (k2 - k1), 0, 1)
        c = np.where(d <= k1, 0.0, np.where(d >= k2, 1.0, 1 - r ** k3))
        n = len(d)
        phi = np.clip((t10 - 0.1 ** self.BETA) / (0.1 ** g - 0.1 ** self.BETA), 0.02, 0.98)
        up = np.minimum(self.EDGES[:-1, None], d[None, :]) / d[None, :]
        dn = np.minimum(self.EDGES[1:, None] / d[None, :], 1.0)

        def cum(u):
            return phi * u ** g + (1 - phi) * u ** self.BETA

        b = np.tril(cum(up) - cum(dn), -1)
        total = b.sum(axis=0)
        b = b / np.where(total > 0, total, 1.0)                  # the engine's columns sum to 1 over the grid classes
        return (1 - c)[:, None] * np.linalg.solve(np.eye(n) - b * c[None, :], np.eye(n))

    def predict(self, W, h=None):
        f = W @ self.spread
        p = f[:, :-1] @ self.operator(self.h if h is None else h).T
        low = f[:, -1]                                           # the feed that is finer than the grid
        cum = 100 * np.column_stack([low, low[:, None] + np.cumsum(p[:, ::-1], axis=1)])
        e = np.log(self.EDGES[::-1])
        return np.array([np.interp(V, e, c) for c in cum])

    def fit(self, W, P, choices=None):
        if choices is None:
            sd = P.std(axis=0, ddof=1) + 1e-12

            def loss(h):
                if np.any(np.abs(h) > 8):
                    return 1e6 + float(np.sum(np.abs(h)))
                return float(np.sum(((self.predict(W, h) - P) / sd) ** 2))

            starts = [np.array([math.log(k1), math.log(q), math.log(k3), t, g]) for k1, q, k3, t, g in self.STARTS]
            self.h = minimise(loss, starts)[0]
        else:
            self.h = np.array([choices["parameters"][k] for k in self.NAMES])
        return self

    def choices(self) -> dict:
        return {"parameters": {k: float(x) for k, x in zip(self.NAMES, self.h)}}
