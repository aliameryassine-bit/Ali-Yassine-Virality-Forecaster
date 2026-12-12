"""Reconstruct the original forecast on each prefix. Do not import the candidate here."""

import importlib.util
import json
import math
import statistics
import subprocess
import sys
import tempfile
from bisect import bisect_left
from datetime import date, datetime
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from panel import WINDOWS, day

BASE = "441bec25378d55e0d162e96bff526bbda4c01d19"
ROOT = Path(__file__).resolve().parents[2]
PROFILE = {"platform": "tiktok", "window": 10, "min_age_days": 7}
WINDOW = 60
REL = math.log10(10001)
META = [
    ("account", "i4"),
    ("day", "i4"),
    ("followers", "i8"),
    ("depth", "i4"),
    ("stress", "i1"),
    ("age", "i2"),
    ("horizon", "i2"),
    ("actual", "f8"),
    ("goal", "f8"),
    ("known", "f8"),
    ("simple", "f8", 3),
    ("old", "f8", 5),
    ("current", "f8", 7),
    ("past", "f8", (WINDOW, 7)),
]
DTYPE = np.dtype(META)
REFERENCE = None


def load_release():
    global REFERENCE
    if REFERENCE is not None:
        return REFERENCE
    mods = {}
    saved = sys.modules.get("creator_model")
    try:
        with tempfile.TemporaryDirectory() as temp:
            for name in ("creator_model", "vforecast"):
                path = Path(temp, name + ".py")
                source = f"{BASE}:skills/virality-forecaster/scripts/{name}.py"
                path.write_bytes(subprocess.check_output(["git", "show", source], cwd=ROOT))
                spec = importlib.util.spec_from_file_location(name, path)
                mod = importlib.util.module_from_spec(spec)
                if name == "creator_model":
                    sys.modules[name] = mod
                spec.loader.exec_module(mod)
                mods[name] = mod
    finally:
        if saved is not None:
            sys.modules["creator_model"] = saved
        else:
            sys.modules.pop("creator_model", None)
    REFERENCE = mods["vforecast"]
    manifest = subprocess.check_output(["git", "show", f"{BASE}:.claude-plugin/plugin.json"], cwd=ROOT)
    assert REFERENCE.VERSION == json.loads(manifest)["version"]
    return REFERENCE


def log(n):
    return math.log10(n + 1)


def channels(x, zero, totals):
    def ratio(count):
        return log(count) - log(x) if count is not None and count >= 0 else np.nan

    speed = log(x) - log(zero) if zero is not None and 0 <= zero <= x else np.nan
    return [log(x), np.nan, speed, *(ratio(n) for n in totals)]


def previous(marg, base, shift, goal, vf):
    sd = math.sqrt(1 - 0.25**2)
    q = [max(0, base + marg.q(shift + sd * vf.phinv(p))) for p in (0.1, 0.5, 0.9)]
    probs = [1 - vf.phi((marg.z(t - base) - shift) / sd) if math.isfinite(t) else np.nan for t in (goal, REL)]
    return [*q, *probs]


def get_account(item):
    vf = load_release()
    aid, posts, followers, split = item
    start, stop, through = map(day, WINDOWS[split])
    follower_days = [p[0] for p in followers]
    records, abstentions, tested = [], {}, set()

    def init(d, depth, age, horizon, stress, y):
        key = (age, horizon, stress)
        if depth < (5 if age else 3):
            abstentions[key] = abstentions.get(key, 0) + 1
            return None
        row = np.empty(1, dtype=DTYPE)[0]
        j = bisect_left(follower_days, d)
        row["account"], row["day"], row["followers"] = aid, d, followers[j - 1][1] if j else -1
        row["depth"], row["age"], row["horizon"], row["stress"] = depth, age, horizon, stress
        row["actual"], row["known"] = log(y), np.nan
        for field in ("current", "past", "simple", "old"):
            row[field].fill(np.nan)
        records.append(row)
        return row

    def trials(d, count, age, horizon):
        yield count, 0
        key = (age, date.fromordinal(d).month)
        if count >= 5 and key not in tested and horizon == 7:
            tested.add(key)
            for k in (0, 2, 5):
                yield k, 1

    # None of the three outcomes is required for entry into either other horizon.
    for horizon, slot in [(1, 7), (14, 9), (7, 8)]:
        data = [p for p in posts if p[slot] is not None and p[0] + horizon <= through]
        dates = [p[0] for p in data]
        ys = [log(p[slot][0]) for p in data]
        features = [vf.creator.describe(*p[2:6]) for p in data]
        series = [(datetime.fromordinal(d), p[1], f, y) for d, p, f, y in zip(dates, data, features, ys)]
        cases = (
            {i: (end, choice, marg) for i, end, choice, marg, _, _ in vf.replay_drafts(series)}
            if horizon == 7
            else {}
        )
        rp = vf.rolling_rp(ys, 10)[1]
        for i, p in enumerate(data):
            d = p[0]
            if not start <= d <= stop:
                continue
            end = bisect_left(dates, d - horizon)
            for n, stress in trials(d, end, 0, horizon):
                r = init(d, n, 0, horizon, stress, p[slot][0])
                if r is None:
                    continue
                a = end - n
                recent = ys[max(a, end - 10) : end]
                base = statistics.median(recent)
                raw = vf.from_latent(base, "count")
                goal = log(vf.snap_roundoff(raw * 2)) if raw > 0 else np.nan
                shift = 0
                if i in cases and not stress:
                    earlier, decision, marg = cases[i]
                    assert earlier == end
                    shift = decision["shift"]
                else:
                    resid = vf.rolling_rp(ys[a:end], 10)[1][2:] if stress else rp[2:end]
                    marg = vf.Marginal([round(x, 5) for x in resid], "count")
                r["old"] = previous(marg, base, shift, goal, vf)
                r["goal"] = goal
                draft = features[i]
                r["current"][:5] = [draft.duration, base, shift, len(draft.tokens), bool(draft.music)]
                nearby = sorted(
                    range(end - 1, max(a, end - 10) - 1, -1),
                    key=lambda j: abs(math.log((draft.duration + 1) / (features[j].duration + 1))),
                )[:3]
                r["simple"] = [recent[-1], base, statistics.median(ys[j] for j in nearby)]
                if horizon == 7:
                    for j in range(max(a, end - WINDOW), end):
                        features_j = features[j]
                        info = vf.creator.affinity(draft, features_j, False)
                        r["past"][j - end, :6] = [
                            ys[j],
                            features_j.duration,
                            info.get("text", 0),
                            info.get("music", 0),
                            d - dates[j],
                            len(features_j.tokens),
                        ]

    # The update gets one more calendar day to learn settled results.
    paired = [p for p in posts if p[7] is not None and p[8] is not None and p[0] + 7 <= through]
    earlier = []
    cursor = 0
    for p in paired:
        d = p[0]
        while cursor < len(paired) and paired[cursor][0] + 7 < d + 1:
            q = paired[cursor]
            u, v = q[7][0], q[8][0]
            if u <= v:
                first = q[6][0] if q[6] else None
                vec = channels(u, first, q[7][1:])
                vec[1] = log(v) - log(u)
                earlier.append(((u, v), vec, vf.creator.trajectory(first, u, *q[7][1:])))
            cursor += 1
        if not start <= d <= stop:
            continue
        x, y = p[7][0], p[8][0]
        zero = p[6][0] if p[6] else None
        for n, stress in trials(d, len(earlier), 1, 7):
            r = init(d, n, 1, 7, stress, y)
            if r is None:
                continue
            subset = earlier[-n:]
            model = vf.Nowcast([it[0] for it in subset], x, 1440, PROFILE)
            r["current"] = channels(x, zero, p[7][1:])
            r["past"][-n:] = [it[1] for it in subset[-WINDOW:]]
            growth = [it[1][1] for it in subset[-10:]]
            r["simple"] = [log(x), log(x) + statistics.median(growth), log(x) + growth[-1]]
            r["known"] = log(x)
            goal = math.ceil(x * 1.25) if x else None
            r["goal"] = log(goal) if goal else np.nan

            def baseline(model=model, goal=goal):
                return [
                    *(model.log_quantile(v) for v in (0.1, 0.5, 0.9)),
                    model.probability(goal) if goal else np.nan,
                    model.probability(10000),
                ]

            no_pair = baseline()
            current = vf.creator.trajectory(zero, x, *p[7][1:])
            if current is not None:
                model.use_trajectory(current, [(info, v[1]) for _, v, info in subset if info is not None])
            r["old"] = baseline() if model.neighbors else no_pair
            if not stress:
                masked = r.copy()
                masked["current"][2:] = np.nan
                masked["past"][:, 2:] = np.nan
                masked["stress"], masked["old"] = 2, no_pair
                records.append(masked)
    return np.array(records, dtype=DTYPE), abstentions


def build(items, workers):
    arrays, counts = [], {}
    with Pool(workers) as pool:
        for i, (part, omitted) in enumerate(pool.imap(get_account, items, chunksize=4)):
            if len(part):
                arrays.append(part)
            for group, n in omitted.items():
                key = "/".join(map(str, group))
                counts[key] = counts.get(key, 0) + n
            if (i + 1) % 200 == 0:
                print(f"Replayed {i + 1} creators", file=sys.stderr, flush=True)
    return np.concatenate(arrays), counts
