"""Research candidates, including the ones that did not pass the screen."""

import math
from statistics import NormalDist

import numpy as np

ND = NormalDist()
Z = ND.inv_cdf(0.9)


def estimate(knots, goals, minimum):
    """Asymmetric log distribution through three central knots."""
    lo, mid, hi = knots.T
    result = np.empty((len(lo), 5))
    result[:, :3] = np.maximum(knots, minimum[:, None])
    for j, t in enumerate(goals.T):
        z = Z * (t - mid) / np.where(t >= mid, hi - mid, mid - lo)
        result[:, j + 3] = [ND.cdf(-v) for v in z]
        result[t <= minimum, j + 3] = 1.0
    return result


def quantiles(x, weights, probs=(0.1, 0.5, 0.9)):
    """Linear interpolation between centered weight ranks."""
    order = np.argsort(x, axis=1, kind="stable")
    w = np.take_along_axis(np.where(np.isfinite(x), weights, 0), order, axis=1)
    y = np.take_along_axis(x, order, axis=1)
    ranks = (w.cumsum(axis=1) - 0.5 * w) / w.sum(axis=1)[:, None]
    ans = []
    ix = np.arange(len(y))
    for p in probs:
        upper = np.minimum((ranks < p).sum(axis=1), (w > 0).sum(axis=1) - 1)
        lower = np.maximum(upper - 1, 0)
        f = np.clip((p - ranks[ix, lower]) / np.maximum(ranks[ix, upper] - ranks[ix, lower], 1e-12), 0, 1)
        ans.append(y[ix, lower] + f * (y[ix, upper] - y[ix, lower]))
    return np.column_stack(ans)


def draft(past, current, window=30, similar=False, decay=False, robust=False, analog=False):
    h = past[:, -window:]
    y = h[:, :, 0]
    n = np.isfinite(y).sum(axis=1)
    weights = np.ones_like(y)
    if decay:
        weights *= np.exp2(np.arange(1 - window, 1) / 10)
    if similar:
        length = abs(np.log10((h[:, :, 1] + 1) / (current[:, 0:1] + 1)))
        weights = np.exp(2 * (h[:, :, 2] + h[:, :, 3] + 0.25 * np.exp(-5 * length)))
    if analog:
        # Count recent examples as stronger analogues. Cap leverage of a single text match.
        dist = abs(np.log10((h[:, :, 1] + 1) / (current[:, 0:1] + 1)))
        weights = np.exp2(np.arange(1 - window, 1) / 12) * (
            1 + 2 * np.exp(-7 * dist) + 6 * h[:, :, 2] + 3 * h[:, :, 3]
        )
    lo, median, hi = quantiles(y, weights).T
    # Sparse histories need non-zero predictive tails even for a run of equal counts.
    w = n / (n + 10)
    down = w * (median - lo) + (1 - w) * 0.35
    up = w * (hi - median) + (1 - w) * 0.45
    if robust:
        mad = np.nanmedian(abs(y - median[:, None]), axis=1)
        stable = np.maximum(0.15, 2.2 * mad)
        down = 0.6 * down + 0.4 * stable
        up = 0.6 * up + 0.4 * stable * 1.35
    return np.column_stack((median - down, median, median + up))


def predict(data, name):
    out = data["old"].copy()
    if name == "base":
        return out
    goals = np.column_stack((data["goal"], np.full(len(data), math.log10(10001))))
    h, x = data["past"], data["current"]
    if name in ("D1", "D1w"):
        v = data["depth"] < 10
        knots = draft(h[v], x[v])
        if name == "D1w":
            knots = knots[:, 1:2] + 1.25 * (knots - knots[:, 1:2])
        out[v] = estimate(knots, goals[v], np.zeros(int(v.sum())))
        return out
    if name in ("D2", "D3", "D4", "D5", "D6"):
        return estimate(
            draft(h, x, similar=name == "D3", decay=name == "D4", robust=name == "D5", analog=name == "D6"),
            goals,
            np.zeros(len(data)),
        )
    if name in ("U1", "U2"):
        paired = (data["depth"] >= 10) & np.isfinite(x[:, 2])
        knots = (update if name == "U1" else ridge)(h[paired], x[paired])
        out[paired] = growth_distribution(knots, goals[paired], x[paired, 0])
        return out
    raise ValueError(name)


def growth_distribution(knots, goals, initial):
    # The latent quantity is the logarithm of day-one to final log growth plus an offset.
    result = estimate(
        knots, np.log(np.maximum(0, goals - initial[:, None]) + 0.02), np.full(len(initial), -np.inf)
    )
    result[:, :3] = initial[:, None] + np.maximum(0, np.exp(result[:, :3]) - 0.02)
    result[:, 3:][goals <= initial[:, None]] = 1.0
    return result


def update(past, current):
    hist = past[:, :, 0]
    change = past[:, :, 2]
    paired = np.isfinite(change)

    def log_speed(t):
        return np.log(t + 0.03)

    speed = np.where(paired, log_speed(change), log_speed(current[:, 2])[:, None])
    distance = abs(hist - current[:, 0:1]) / 0.35 + abs(speed - log_speed(current[:, 2:3])) / 0.55
    weights = np.exp(-np.minimum(8, distance))
    weights[~paired] *= 0.15
    y = np.log(past[:, :, 1] + 0.02)
    k = quantiles(y, weights)
    broad = quantiles(y, np.ones_like(weights))
    k = 0.7 * k + 0.3 * broad
    k[:, 0] = np.minimum(k[:, 0], k[:, 1] - 0.12)
    k[:, 2] = np.maximum(k[:, 2], k[:, 1] + 0.12)
    return k


def ridge(h, x):
    # Within-account regularized local regression. Shrink slopes when the history is short.
    mask = np.isfinite(h[:, :, 0])
    count = mask.sum(axis=1)

    def center(v):
        return np.nan_to_num(v - np.nansum(v, axis=1)[:, None] / count[:, None])

    zero = np.log(x[:, 2:3] + 0.03)
    speed = np.log(h[:, :, 2] + 0.03)
    good = np.isfinite(speed)
    avg = np.nansum(speed, axis=1, keepdims=True) / good.sum(axis=1, keepdims=True).clip(min=1)
    change = np.where(good, speed - avg, 0)
    y = np.log(h[:, :, 1] + 0.02)
    dx = center(h[:, :, 0])
    new = x[:, 0:1] - np.nanmean(h[:, :, 0], axis=1, keepdims=True)
    cov = np.stack([dx, change], axis=2)
    query = np.column_stack((new, zero - avg))
    prior = np.array([0.0, 0.4])
    b = cov.transpose(0, 2, 1) @ cov + np.eye(2) * 6
    v = (cov.transpose(0, 2, 1) @ center(y)[:, :, None])[:, :, 0] + 6 * prior
    coef = np.linalg.solve(b, v[:, :, None])[:, :, 0].clip(-1, 1)
    offset = np.sum((query[:, None, :] - cov) * coef[:, None, :], axis=2).clip(-1.3, 1.3)
    residual = y + offset
    q = quantiles(residual, np.ones_like(y))
    q[:, 0] = np.minimum(q[:, 0], q[:, 1] - 0.12)
    q[:, 2] = np.maximum(q[:, 2], q[:, 1] + 0.12)
    return q
