"""Fit quantiles on earlier dates. The benchmark records contain no raw text or account IDs as predictors."""

import argparse
import json
from datetime import date
from pathlib import Path

import numpy as np
from scores import report, screen
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits
from trials import estimate, growth_distribution, predict, quantiles


def median(y):
    return np.nanmedian(y, axis=1)


def components(y):
    center = median(y)
    return [
        center,
        median(y[:, -10:]) - center,
        median(y[:, -3:]) - center,
        median(abs(y - center[:, None])),
        np.nanstd(y, axis=1),
        y[:, -1] - center,
    ]


def inputs(h, x, mode):
    """Pooling uses numerical summaries of the same visible history as the local method."""
    n = np.isfinite(h[:, :, 0]).sum(axis=1)
    if mode.startswith("U"):
        z, growth = h[:, :, 0], np.log(h[:, :, 1] + 0.02)
        vars = [x[:, 0], n, x[:, 0] - median(z), *components(z), *components(growth)]
        if mode not in ("U3", "U3w"):
            speed = h[:, :, 2]
            speed = np.where(np.any(np.isfinite(speed), axis=1)[:, None], speed, 0)
            vars.extend([x[:, 2], x[:, 2] - median(speed), median(speed)])
        if mode in ("U5", "U6", "U7", "U8", "U9", "U10", "U11"):
            for i in range(3, 7):
                field = h[:, :, i]
                field = np.where(np.any(np.isfinite(field), axis=1)[:, None], field, 0)
                vars.extend([x[:, i], x[:, i] - median(field)])
        if mode in ("U7", "U8", "U9", "U10", "U11"):
            # Conditioning on position within this creator's own recent distribution.
            loc = x[:, 0:1] - z
            fast = np.log(x[:, 2:3] + 0.03) - np.log(h[:, :, 2] + 0.03)
            comps = np.exp(-2 * abs(loc) - np.nan_to_num(abs(fast), nan=0.7))
            local = quantiles(growth, comps)
            vars.extend(
                [
                    *local.T,
                    np.nansum(comps, axis=1),
                    np.nanmin(abs(loc), axis=1),
                    (z < x[:, 0:1]).sum(axis=1) / n,
                    np.nanstd(growth[:, -10:], axis=1),
                ]
            )
        return np.column_stack(vars), x[:, 0]
    y = h[:, :, 0]
    base = median(y[:, -10:])
    vars = [base, n, *components(y), h[:, -1, 4], np.nanmax(h[:, :, 4], axis=1)]
    if mode != "D7":
        length = np.log10(x[:, 0] + 1)
        dist = abs(length[:, None] - np.log10(h[:, :, 1] + 1))
        vars.extend([length, length - median(np.log10(h[:, :, 1] + 1))])
        for weights in [np.exp(-7 * dist), h[:, :, 2], h[:, :, 3]]:
            total = np.nansum(weights, axis=1)
            vars.extend(
                [
                    np.nanmax(weights, axis=1),
                    total,
                    np.nansum(weights * (y - base[:, None]).clip(-1, 1), axis=1) / (total + 1),
                ]
            )
    if mode in ("D9", "D11", "D12"):
        # Relative novelty, uncommonly short/long, and drift in the middle and tails.
        close = np.exp2(np.arange(-59, 1) / 12) * (
            1 + 2 * np.exp(-7 * dist) + 6 * h[:, :, 2] + 3 * h[:, :, 3]
        )
        q = quantiles(y, close)
        vars.extend(
            [
                *list((q - base[:, None]).T),
                np.nanmin(dist, axis=1),
                np.nanmedian(h[:, -10:, 2], axis=1),
                np.nanmax(h[:, -10:, 2], axis=1),
                np.nanmean(y[:, -10:] - base[:, None], axis=1),
                np.nanstd(y[:, -10:], axis=1),
                y[:, -1] - base,
                median(y[:, -5:]) - base,
                median(y[:, -25:]) - base,
            ]
        )
    if mode == "D11":
        terms = h[:, :, 5]
        length = x[:, 3]
        vars.extend(
            [
                length,
                length - median(terms),
                x[:, 4],
                length / np.maximum(1, x[:, 0]),
                np.nanmean(terms, axis=1),
            ]
        )
    return np.column_stack(vars), base


def estimator(mode, q):
    size = {"U8": 32, "U9": 130, "U10": 260, "U11": 130, "D12": 130}.get(mode, 65)
    return HistGradientBoostingRegressor(
        loss="quantile",
        quantile=q,
        max_iter=size,
        max_leaf_nodes=8,
        min_samples_leaf=65,
        learning_rate=0.09,
        early_stopping=False,
        random_state=52,
    )


def fit_predict(features, truth, train, test, mode, days):
    result = []
    for q in [0.1, 0.5, 0.9]:
        model = estimator(mode, q)
        weights = None
        if mode == "U11":
            weights = np.exp2((days[train] - days[train].max()) / 42)
        model.fit(features[train], truth[train], sample_weight=weights)
        result.append(model.predict(features[test]))
    return np.column_stack(result)


def assemble(knots, anchor, goals, age):
    knots.sort(axis=1)
    knots[:, 0] = np.minimum(knots[:, 0], knots[:, 1] - 0.02)
    knots[:, 2] = np.maximum(knots[:, 2], knots[:, 1] + 0.02)
    if age:
        return growth_distribution(knots, goals, anchor)
    return estimate(knots + anchor[:, None], goals, np.zeros(len(goals)))


def design(data, mode):
    age = mode[0] == "U"
    features, anchor = inputs(data["past"], data["current"], mode)
    truth = data["actual"] - anchor
    if age:
        truth = np.log(np.maximum(0, truth) + 0.02)
    goals = np.column_stack((data["goal"], np.full(len(data), np.log10(10001))))
    return features, anchor, truth, goals


def rolling(data, train_rows, mode):
    allrows = np.concatenate((train_rows, data))
    features, anchor, truth, goals = design(allrows, mode)
    age = mode[0] == "U"
    out = np.empty((len(data), 5))
    for mo in [date(2024, 10, 1), date(2024, 11, 1), date(2024, 12, 1), date(2025, 1, 1)]:
        cutoff = mo.toordinal()
        train = allrows["day"] + 7 < cutoff
        test = (allrows["day"] >= cutoff) & (
            allrows["day"] < date(mo.year + mo.month // 12, 1 + mo.month % 12, 1).toordinal()
        )
        assert (allrows["day"][train] + 7).max() < allrows["day"][test].min()
        print(mo, mode, "earlier", train.sum(), "later", test.sum(), flush=True)
        knots = fit_predict(features, truth, train, test, mode, allrows["day"])
        if mode.startswith("U") and mode != "U3":
            knots = knots[:, 1:2] + 1.05 * (knots - knots[:, 1:2])
        out[test[len(train_rows) :]] = assemble(knots, anchor[test], goals[test], age)
    return out


def development(name):
    data = np.load(name, mmap_mode="r")
    return data[(data["age"] == int(MODE[0] == "U")) & (data["horizon"] == 7) & (data["stress"] == 0)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("incumbent")
    ap.add_argument("mode")
    args = ap.parse_args()
    MODE = args.mode
    data = development("dev.npy")
    with threadpool_limits(limits=1):
        output = rolling(data, development("train.npy"), MODE)
    np.save(MODE + ".npy", output, allow_pickle=False)
    if args.incumbent == "combined":
        before = predict(data, "D6")
        sel = data["depth"] < 10
        before[sel] = predict(data[sel], "D1w")
    elif args.incumbent == "base":
        before = data["old"]
    else:
        before = np.load(args.incumbent + ".npy")
    stats = report(data, before, output)
    Path(MODE + ".json").write_text(json.dumps(stats, indent=2, allow_nan=False) + "\n")
    print(MODE, screen(stats), np.round(stats["gain"], 3), np.round(stats["ci95"], 3).ravel())
    print("coverage", stats["candidate"]["coverage"], "ece", stats["candidate"]["relative"]["ece"])
    print("by group", {k: np.round(g["gain"], 2).tolist() for k, g in stats["groups"].items()})
