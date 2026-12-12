"""Common metrics for all rolling, diagnostic and locked comparisons."""

from datetime import date

import numpy as np
from reference import REL


def losses(data, pred):
    y = data["actual"]
    l, m, h, p, fixed = pred.T
    assert (l <= m + 1e-10).all() and (m <= h + 1e-10).all()
    assert np.isfinite(pred[:, [0, 1, 2, 4]]).all() and np.isfinite(p[np.isfinite(data["goal"])]).all()
    assert np.nanmin(pred[:, 3:]) >= 0 and np.nanmax(pred[:, 3:]) <= 1
    return np.column_stack(
        (
            abs(y - m),
            h - l + 10 * np.maximum(0, np.maximum(l - y, y - h)),
            (p - (y >= data["goal"])) ** 2,
            ((l <= y) & (y <= h)).astype(float),
            h - l,
            (fixed - (y >= REL)) ** 2,
        )
    )


KEYS = ("mae", "interval", "brier", "coverage", "width", "brier_10k")


def bins(prob, hit):
    ok = np.isfinite(prob)
    if not ok.any():
        return {}
    prob, hit = prob[ok], hit[ok]
    binned = np.minimum((10 * prob).astype(int), 9)
    rows = []
    for k in range(10):
        ix = binned == k
        if ix.any():
            rows.append([k, int(ix.sum()), round(float(prob[ix].mean()), 6), round(float(hit[ix].mean()), 6)])
    return {
        "n": len(prob),
        "predicted": float(prob.mean()),
        "observed": float(hit.mean()),
        "ece": sum(n * abs(f - o) for _, n, f, o in rows) / len(prob),
        "bins": rows,
    }


def summary(data, pred, detail=False):
    values = losses(data, pred)
    result = dict(zip(KEYS, map(float, np.nanmean(values, axis=0))))
    result.update(n=len(data), accounts=len(np.unique(data["account"])))
    if detail:
        result["relative"] = bins(pred[:, 3], data["actual"] >= data["goal"])
        current = data["known"]
        pending = ~(current >= REL)
        result["already_reached_10k"] = int((~pending).sum())
        result["absolute_open"] = bins(pred[pending, 4], data["actual"][pending] >= REL)
        result["absolute"] = bins(pred[:, 4], data["actual"] >= REL)
        labels = (
            ["carry", "growth10", "growth_last"]
            if np.isfinite(current).any()
            else ["last", "recent10", "duration3"]
        )
        result["simple_mae"] = dict(
            zip(labels, map(float, abs(data["simple"] - data["actual"][:, None]).mean(axis=0)))
        )
    return result


def compare(data, incumbent, pred, bootstrap=True):
    old, new = losses(data, incumbent), losses(data, pred)
    avg0, avg1 = np.nanmean(old, axis=0), np.nanmean(new, axis=0)
    diff = 100 * (1 - avg1[:3] / avg0[:3])
    out = {"gain": diff.tolist(), "coverage_change_pp": 100 * (abs(avg1[3] - 0.8) - abs(avg0[3] - 0.8))}
    if bootstrap:
        accounts, ix = np.unique(data["account"], return_inverse=True)
        a = np.column_stack(
            [np.bincount(ix, np.nan_to_num(col)) for col in np.column_stack((old[:, :3], new[:, :3])).T]
        )
        rng = np.random.default_rng(20261212)
        sampled = []
        for _ in range(20):
            rows = a[rng.integers(len(accounts), size=(50, len(accounts)))].sum(axis=1)
            with np.errstate(divide="ignore", invalid="ignore"):
                sampled.extend(100 * (1 - rows[:, 3:] / rows[:, :3]))
        out["ci95"] = np.nanpercentile(sampled, [2.5, 97.5], axis=0).T.tolist()
    return out


def subsets(data):
    f = data["followers"]
    old = data["depth"] >= 10
    groups = {
        "below_10k": (f >= 0) & (f < 10000),
        "10k_to_100k": (f >= 10000) & (f < 100000),
        "100k_plus": f >= 100000,
        "unknown": f < 0,
        "thin": ~old,
        "established": old,
    }
    if np.isfinite(data["known"]).any():
        avail = np.isfinite(data["current"][:, 2])
        groups.update(two_inputs=avail, day_one_only=~avail)
    months = np.array([date.fromordinal(int(v)).strftime("%Y-%m") for v in data["day"]])
    groups.update({str(m): months == m for m in np.unique(months)})
    return {name: ix for name, ix in groups.items() if ix.any()}


def report(data, orig, candidate, detail=True):
    out = {
        "old": summary(data, orig, detail),
        "candidate": summary(data, candidate, detail),
        **compare(data, orig, candidate),
        "groups": {},
    }
    for key, keep in subsets(data).items():
        sub = data[keep]
        change = compare(sub, orig[keep], candidate[keep], len(sub) >= 500 and not key.startswith("20"))
        out["groups"][key] = dict(
            old=summary(sub, orig[keep]), candidate=summary(sub, candidate[keep]), **change
        )
    return out


def screen(stats, rolling=True):
    """Apply the precommitted loss, stability, coverage and subgroup checks."""
    groups = stats["groups"]
    eligible = []
    for j in range(3):
        wins = sum(group["gain"][j] > 0 for key, group in groups.items() if key.startswith("20"))
        if stats["gain"][j] >= 1 and stats["ci95"][j][0] > 0 and (not rolling or wins >= 3):
            eligible.append(KEYS[j])
    rejected = [
        key
        for key, group in groups.items()
        if "ci95" in group and group["gain"][0] < -2 and group["ci95"][0][1] < 0
    ]
    return {
        "qualifies": bool(
            eligible and not rejected and min(stats["gain"]) >= -0.5 and stats["coverage_change_pp"] <= 1
        ),
        "improved": eligible,
        "regressions": rejected,
    }
