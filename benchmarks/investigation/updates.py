"""Limited-history prediction, empirical and adaptive interval alternatives."""

from datetime import date
import numpy as np
from run import selection, local
from trials import estimate, growth_distribution
from learn import design, fit_predict
from measure import checkpoint
from pathlib import Path
import argparse


def goals(d):
    return np.column_stack((d["goal"], np.full(len(d), np.log10(10001))))


def growth(knots, d):
    return growth_distribution(knots, goals(d), d["known"])


def latent(q, d):
    return np.log(np.maximum(0, q[:, :3] - d["known"][:, None]) + 0.02)


def account_shift(h, x, channels):
    # Partial pooling within one creator, using standardized log rates only.
    old = np.log(h[:, :, 1] + 0.02)
    response = (old - np.nanmedian(old, axis=1)[:, None]).clip(-1.5, 1.5)
    valid = np.isfinite(old)
    z = h[:, :, channels].copy()
    query = x[:, channels].copy()
    if 2 in channels:
        k = channels.index(2)
        z[:, :, k] = np.log(z[:, :, k] + 0.03)
        query[:, k] = np.log(query[:, k] + 0.03)
    center = np.nansum(z, axis=1) / np.isfinite(z).sum(1).clip(min=1)
    dz = np.nan_to_num(z - center[:, None, :])
    scale = np.sqrt((dz**2).sum(1) / valid.sum(1)[:, None]).clip(0.1)
    dz = (dz / scale[:, None, :]).clip(-2, 2)
    nx = np.nan_to_num((query - center) / scale).clip(-2, 2)
    eye = np.eye(len(channels))
    slope = np.linalg.solve(
        dz.transpose(0, 2, 1) @ dz + 20 * eye, dz.transpose(0, 2, 1) @ np.nan_to_num(response[:, :, None])
    )
    return np.sum(slope[:, :, 0] * nx, axis=1).clip(-0.7, 0.7)


def adapted(d, orig, group):
    # Update a running distribution of forecast errors only when the outcome has settled.
    age = d["age"][0]
    knots = latent(orig, d) if age else orig[:, :3]
    med = knots[:, 1]
    truth = np.log(np.maximum(0, d["actual"] - d["known"]) + 0.02) if age else d["actual"]
    spread = np.maximum(0.02, np.where(truth >= med, knots[:, 2] - med, med - knots[:, 0]))
    scaled = abs(truth - med) / spread
    key = {
        "personal": d["account"],
        "depth": np.digitize(d["depth"], [10, 30]),
        "global": np.zeros(len(d)),
    }[group]
    factors = np.ones(len(d))
    for k in np.unique(key):
        ids = np.flatnonzero(key == k)
        ids = ids[np.argsort(d["day"][ids], kind="stable")]
        posted = d["day"][ids]
        days, start = np.unique(posted, return_index=True)
        for t, first, after in zip(days, start, [*start[1:], len(ids)]):
            n = np.searchsorted(posted + 7, t + age)
            width = 30 if group == "personal" else 1500
            values = scaled[ids[max(0, n - width) : n]]
            if len(values) >= (10 if group == "personal" else 100):
                f = np.quantile(values, 0.8).clip(0.7, 1.4)
                factors[ids[first:after]] = 1 + (f - 1) * len(values) / (len(values) + 20)
    result = med[:, None] + (knots - med[:, None]) * factors[:, None]
    return growth(result, d) if age else estimate(result, goals(d), np.zeros(len(d)))


def main(folder):
    src = np.load(folder / "dev.npy", mmap_mode="r")
    updates = selection(src, 1)
    base = updates["old"]
    # Unchanged when no compatible rates are available.
    for name, channels in [
        ("early", [2]),
        ("rates", [3, 4, 5, 6]),
        ("both", [2, 3, 4, 5, 6]),
        ("full", [0, 2, 3, 4, 5, 6]),
    ]:
        offset = account_shift(updates["past"], updates["current"], channels)
        q = latent(base, updates)
        proposed = growth(q + 0.5 * offset[:, None], updates)
        if name == "early":
            proposed[~np.isfinite(updates["current"][:, 2])] = base[~np.isfinite(updates["current"][:, 2])]
        checkpoint(folder, "G_" + name, updates, base, proposed)
    for mode in ("D9", "U9", "local"):
        d = selection(src, int(mode == "U9"))
        ref = local(d) if mode == "local" else np.load(folder / (mode + ".npy"))
        for method in ["personal"] if mode == "local" else ["global", "depth", "personal"]:
            checkpoint(folder, "I_" + mode + "_" + method, d, ref, adapted(d, ref, method))
    # Refit U9 chronologically and predict on masked data. Never use full held history as input.
    thin = selection(src, 1, 1)
    train = np.concatenate([selection(np.load(folder / "train.npy", mmap_mode="r"), 1), updates])
    data = np.concatenate([train, thin])
    x, _, y, _ = design(data, "U9")
    q = np.zeros((len(thin), 3))
    for month in (date(2024, 10, 1), date(2024, 11, 1), date(2024, 12, 1), date(2025, 1, 1)):
        prior = (data["day"] + 7 < month.toordinal()) & (data["stress"] == 0)
        sample = (
            (data["stress"] == 1)
            & (data["day"] >= month.toordinal())
            & (data["day"] < date(month.year + month.month // 12, 1 + month.month % 12, 1).toordinal())
        )
        q[sample[len(train) :]] = fit_predict(x, y, prior, sample, "U9", data["day"])
    q = q[:, 1:2] + 1.05 * (q - q[:, 1:2])
    q.sort(axis=1)
    q[:, 0] = np.minimum(q[:, 0], q[:, 1] - 0.02)
    q[:, 2] = np.maximum(q[:, 2], q[:, 1] + 0.02)
    ref = growth(q, thin)
    checkpoint(folder, "I_mask_adaptive", thin, ref, adapted(thin, ref, "global"))
    for factor in [1.05, 1.1, 1.2]:
        alt = growth(q[:, 1:2] + factor * (q - q[:, 1:2]), thin)
        checkpoint(folder, "I_mask_" + str(factor), thin, ref, alt)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    main(p.parse_args().folder)
