"""Nonparametric account alternatives. No pooled fit."""

import numpy as np
from run import selection
from trials import estimate, quantiles
import forecast_models as fm
from measure import checkpoint
from pathlib import Path
import argparse


def corrected(data, m, recipe):
    h = data["past"][:, -30:]
    y = h[:, :, 0]
    x = data["current"]
    n = data["depth"].clip(max=30)
    knots = fm.local_draft(h, x)
    mid = knots[:, 1]
    dist = abs(np.log10((h[:, :, 1] + 1) / (x[:, 0:1] + 1)))
    weights = fm.proximity(h, dist)
    unif = np.ones_like(y)
    if "tempo" in recipe:
        decay = np.exp2(-np.maximum(0, h[:, :, 4] - h[:, -1:, 4]) / 14)
        q = quantiles(y, weights * decay)
        knots = np.where(n[:, None] >= 10, q[:, 1:2] + knots - mid[:, None], knots)
    if "smooth" in recipe:
        w = np.where(np.isfinite(y), weights, 0)
        q = quantiles(y, weights, probs=(0.2, 0.8))
        level = np.nansum(y.clip(*[a[:, None] for a in q.T]) * w, axis=1) / w.sum(axis=1)
        knots = knots + np.where(n >= 10, (level - mid) * 0.5, 0)[:, None]
    if "length" in recipe:
        # Learn whether longer clips work on this account. Bound tail influence.
        z = np.log10(1 + h[:, :, 1])
        dz = z - np.nanmean(z, axis=1, keepdims=True)
        dy = (y - np.nanmedian(y, axis=1)[:, None]).clip(-0.5, 0.5)
        coef = np.nansum(dy * dz, axis=1) / (np.nansum(dz**2, axis=1) + 2)
        shift = coef * (np.log10(1 + x[:, 0]) - np.nanmean(z, axis=1))
        knots += np.where(n >= 10, shift.clip(-0.2, 0.2), 0)[:, None]
    if "match" in recipe:
        # Contrast bounded outcomes at similar durations and captions to the recent account center.
        w = np.where(np.isfinite(y), np.exp(3 * h[:, :, 2] + 1.5 * h[:, :, 3] - 3 * dist), 0)
        obs = (y - mid[:, None]).clip(-0.45, 0.45)
        effect = np.nansum(w * (obs - np.nanmean(obs, axis=1)[:, None]), axis=1) / (w.sum(axis=1) + 10)
        knots += np.where(n >= 10, 0.6 * effect, 0)[:, None]
    if "spread" in recipe:
        q = quantiles(y, unif)
        delta = q - q[:, 1:2]
        knots = knots + 0.5 * (delta - (knots - knots[:, 1:2])) * (n >= 10)[:, None]
    if "live" in recipe or "pace" in recipe or "robust" in recipe:
        count = m[:, 0]
        a = np.nan_to_num(m[:, 1]).clip(-0.5, 0.5)
        if "live" in recipe:
            change = 0.5 * count / (count + 5) * a
        if "pace" in recipe:
            change = count / (count + 10) * a
        if "robust" in recipe:
            change = 0.5 * count / (count + 5) * a.clip(-0.3, 0.3)
        knots += change[:, None]
    return estimate(
        knots, np.column_stack([data["goal"], np.full(len(data), np.log10(10001))]), np.zeros(len(data))
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("names", nargs="+")
    opts = p.parse_args()
    folder = opts.folder
    data = selection(np.load(folder / "dev.npy", mmap_mode="r"), 0)
    live = np.load(folder / "dev_extra.npz")["d_live"]
    ref = corrected(data, live, [])
    for key in opts.names:
        new = corrected(data, live, key.split("_"))
        checkpoint(folder, "L_" + key, data, ref, new)
