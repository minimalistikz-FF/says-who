"""The statistics, with numpy only."""
from math import erfc, exp, lgamma, log, sqrt

import numpy as np


def slope(x, y, rounds=12):
    """Slope of y = b x that a few wild points cannot move (Huber). Works on the last axis, so many samples cost little more than one."""
    with np.errstate(divide="ignore", invalid="ignore"):
        b = np.median(y / x, -1, keepdims=True)
        for _ in range(rounds):
            r = np.abs(y - b * x)
            w = np.minimum(1, 1.5 * (1.4826 * np.median(r, -1, keepdims=True) + 1e-9) / np.maximum(r, 1e-9))
            b = (w * x * y).sum(-1, keepdims=True) / (w * x * x).sum(-1, keepdims=True)
    return b[..., 0]


def least_squares(x, y):
    """Slope of y = b x in which every point counts, also the zeros of an instrument that did not notice."""
    return (x * y).sum(-1) / (x * x).sum(-1)


def slope_range(x, y, how=slope, samples=200):
    """The slope and its 95% interval, by drawing the pairs again and again."""
    keep = np.linspace(0, len(x) - 1, min(len(x), 1500)).astype(int)
    x, y = x[keep], y[keep]
    i = np.random.default_rng(1).integers(0, len(x), (samples, len(x)))
    lo, hi = np.percentile(how(x[i], y[i]), [2.5, 97.5])
    return float(how(x, y)), float(lo), float(hi)


def median_range(x, z=2.0):
    """Median with its interval, from the ranks (95% with z = 2)."""
    x, n = np.sort(x), len(x)
    k = z * sqrt(n) / 2
    return float(np.median(x)), float(x[max(0, int(np.floor(n / 2 - k)))]), float(x[min(n - 1, int(np.ceil(n / 2 + k)))])


def versus(a, b):
    """Mann-Whitney: how often a value of a beats one of b, and the two-sided p. Ties included."""
    n, m = len(a), len(b)
    if n < 3 or m < 3:
        return 0.5, 1.0
    _, inv, c = np.unique(np.r_[a, b], return_inverse=True, return_counts=True)
    ranks = (np.cumsum(c) - (c - 1) / 2)[inv]
    u = ranks[:n].sum() - n * (n + 1) / 2
    var = n * m / 12 * (n + m + 1 - (c**3 - c).sum() / ((n + m) * (n + m - 1)))
    return float(u / (n * m)), erfc(abs(u - n * m / 2) / sqrt(2 * var)) if var > 0 else 1.0


def more_often(a, n, b, m):
    """One-sided p that a out of n is more than b out of m."""
    q = (a + b) / (n + m)
    return 0.5 * erfc((a / n - b / m) / sqrt(2 * max(q * (1 - q) * (1 / n + 1 / m), 1e-12)))


def altogether(p):
    """Many p, each about one event, in one: how likely it is that all of them together are only chance (Fisher)."""
    x = -float(np.sum(np.log(p)))
    return min(1.0, sum(exp(i * log(x) - lgamma(i + 1) - x) for i in range(len(p)))) if x > 0 else 1.0


def survivors(p, q=0.01):
    """Benjamini-Hochberg: which findings stand after trying so many pairs."""
    p = np.asarray(p, float)
    r = np.zeros(len(p), bool)
    if len(p):
        o = np.argsort(p)
        ok = np.where(p[o] <= q * np.arange(1, len(p) + 1) / len(p))[0]
        if len(ok):
            r[o[: ok[-1] + 1]] = True
    return r


def z_of(p):
    """The normal quantile of a two-sided p, by halving."""
    a, b = 0.0, 12.0
    for _ in range(40):
        m = (a + b) / 2
        a, b = (m, b) if erfc(m / sqrt(2)) > p else (a, m)
    return max(a, 0.5)


def mid3(a, b, c):
    """Median of three, much faster than sorting."""
    return np.maximum(np.minimum(a, b), np.minimum(np.maximum(a, b), c))


def steps(x, least=25.0):
    """Clean steps of a power on the grid of 10 seconds: where, and how many watts. One for each step."""
    n = len(x)
    if n < 20:
        return np.zeros(0, int), np.zeros(0)
    w = [x[3 + s: n - 4 + s] for s in (-3, -2, -1, 2, 3, 4)]
    d = mid3(*w[3:]) - mid3(*w[:3])
    with np.errstate(invalid="ignore"):
        i = np.where(np.abs(d) >= least)[0]
        still = np.maximum(15, 0.15 * np.abs(d[i]))
        for g in (w[:3], w[3:]):
            v = np.stack([q[i] for q in g])
            keep = np.ptp(v, 0) < still
            i, still = i[keep], still[keep]
    if not len(i):
        return np.zeros(0, int), np.zeros(0)
    run = np.cumsum(np.r_[0, np.diff(i) > 4])  # the same step is seen from several positions: keep the largest
    o = np.lexsort((-np.abs(d[i]), run))
    best = np.sort(i[o[np.r_[True, np.diff(run[o]) > 0]]])
    return best + 3, d[best]


def jump(x, k, hop=1):
    """How much x changes at the positions k. `hop` is the pace of the slower of the two instruments: one reading of room is left on each side for who is late."""
    def at(j):
        return x[np.clip(k + j, 0, len(x) - 1)]
    return mid3(at(1 + hop), at(1 + 2 * hop), at(1 + 3 * hop)) - mid3(at(-hop), at(-2 * hop), at(-3 * hop))


def calm(x, k, hop=1):
    """How much x moved by itself just before and just after the positions k. A step says how large it is only if everything else stood still."""
    def spread(js):
        return np.ptp(np.stack([x[np.clip(k + j, 0, len(x) - 1)] for j in js]), 0)
    return np.maximum(spread((-hop, -2 * hop, -3 * hop)), spread((1 + hop, 1 + 2 * hop, 1 + 3 * hop)))
