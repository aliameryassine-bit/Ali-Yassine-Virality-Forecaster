"""One paired scoreboard. No post is sampled independently of its creator."""

import itertools
from datetime import date
import numpy as np
from scores import report
from run import store


def pairs(records):
    a = records["account"]
    d = records["day"]
    y = records["actual"]
    groups = {}
    for i, k in enumerate(zip(a, d)):
        groups.setdefault(k, []).append(i)
    ix = [(i, j) for g in groups.values() for i, j in itertools.combinations(g, 2) if y[i] != y[j]]
    return np.array(ix, int).reshape(-1, 2).T


def ranks(r, ref, new, match=False):
    a, b = pairs(r)
    if match:
        length = r["current"][:, 0]
        ok = np.maximum(length[a], length[b]) <= 1.5 * np.minimum(length[a], length[b])
        a, b = a[ok], b[ok]
    if not len(a):
        return {}
    z = np.sign(r["actual"][a] - r["actual"][b])

    def wins(v):
        return (1 + np.sign(v[a] - v[b]) * z) / 2

    orig, alt = wins(ref[:, 1]), wins(new[:, 1])
    ids, ix = np.unique(r["account"][a], return_inverse=True)
    ct = np.bincount(ix)
    diff = np.bincount(ix, alt - orig)
    rnd = np.random.default_rng(501).integers(len(ct), size=(1000, len(ct)))
    dates = np.array([date.fromordinal(int(x)).month for x in r["day"][a]])
    return dict(
        n=len(a),
        accounts=len(ct),
        old=orig.mean(),
        new=alt.mean(),
        delta_pp=100 * (alt - orig).mean(),
        ci95_pp=np.percentile(100 * diff[rnd].sum(1) / ct[rnd].sum(1), [2.5, 97.5]).tolist(),
        ties=float((alt == 0.5).mean()),
        wins=sum(int((alt[m == dates] - orig[m == dates]).mean() > 0) for m in set(dates)),
        recent10=float(wins(r["simple"][:, 1]).mean()),
        duration3=float(wins(r["simple"][:, 2]).mean()),
    )


def evaluate(r, ref, new, rolling=True):
    s = report(r, ref, new)
    rank = ranks(r, ref, new) if not r["age"][0] else {}
    if rank:
        s["ranking"] = rank
        s["durations"] = ranks(r, ref, new, True)
    qualifies = []
    for i, k in enumerate(["error", "interval", "brier"]):
        wins = sum(
            int(group["gain"][i] > 0) for name, group in s["groups"].items() if name.startswith("20")
        )
        if s["gain"][i] >= 1 and s["ci95"][i][0] > 0 and (not rolling or wins >= 3):
            qualifies.append(k)
    if rank and rank["delta_pp"] >= 1 and rank["ci95_pp"][0] > 0 and (not rolling or rank["wins"] >= 3):
        qualifies.append("ranking")
    problems = [
        k for k, g in s["groups"].items() if "ci95" in g and g["gain"][0] < -2 and g["ci95"][0][1] < 0
    ]
    if min(s["gain"]) < -0.5:
        problems.append("loss")
    if s["coverage_change_pp"] > 1:
        problems.append("coverage")
    if rank and rank["delta_pp"] < -0.5:
        problems.append("rank")
    s["decision"] = dict(
        improved=qualifies, regressions=problems, qualifies=bool(qualifies and not problems)
    )
    return s


def checkpoint(folder, key, rows, ref, new, rolling=True):
    s = evaluate(rows, ref, new, rolling)
    store(folder / (key + ".json"), s)
    np.save(folder / (key + ".npy"), new, allow_pickle=False)
    print(
        key,
        len(rows),
        np.round(s["gain"], 3),
        "cover/width",
        np.round([s["candidate"][k] for k in ("coverage", "width")], 4),
        "rank Δ",
        round(s.get("ranking", {}).get("delta_pp", 0), 2),
        s["decision"],
        flush=True,
    )
    return s
