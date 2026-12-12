"""Additional pre-post and early growth routes prompted by the first diagnostics."""

from pathlib import Path
import argparse
from collections import defaultdict, deque
from bisect import bisect_left
from statistics import median

import numpy as np
import pyarrow.parquet as pq
from signals import verify, cohort, subset, words, day, log, momentum, NAN
from panel import WINDOWS
import pyarrow as pa


def ratios(counts):
    return [log(v) - log(counts[0]) if v is not None and v >= 0 else NAN for v in counts[1:5]]


def expand(root, folder):
    verify(root)
    groups = list(cohort(root, "development"))
    ids = pa.array([p[1] for i, posts, _, _ in groups for p in posts])
    table = pq.read_table(
        root / "full/engagement_daily.parquet",
        columns=[
            "video_id",
            "date",
            "play_count",
            "like_count",
            "share_count",
            "comment_count",
            "collect_count",
        ],
        filters=[("days_since_post", "=", 0), ("date", "<=", "2025-01-24")],
    )
    table = subset(table, "video_id", ids)
    origin = {k: (day(d), *v) for k, d, *v in zip(*(c.to_pylist() for c in table.columns))}
    assert len(origin) == len(table)
    # A leave-creator-out measure of attention to sounds and tags within this panel.
    registry = defaultdict(list)

    def keys(p):
        return ["m" + p[5]] if p[5] else []

    def tags(p):
        return ["t" + item["hashtag_id"] for item in (p[-1]["hashtags"] or []) if item["hashtag_id"]]

    for i, posts, _, _ in groups:
        levels = deque(maxlen=10)
        before = 0
        for p in posts:
            while before < len(posts) and posts[before][0] + 1 < p[0]:
                if posts[before][7]:
                    levels.append(log(posts[before][7][0]))
                before += 1
            if not p[7] or len(levels) < 3:
                continue
            for key in set(tags(p) + keys(p)):
                registry[key].append((p[0], i, np.clip(log(p[7][0]) - median(levels), -1, 1)))
    for k in registry:
        registry[k].sort()

    def heat(names, i, d):
        recent, earlier, contributors = 0, 0, set()
        total = 0.0
        for key in set(names):
            entries = registry[key]
            start = bisect_left(entries, (d - 15,))
            stop = bisect_left(entries, (d - 1,))
            for time, owner, value in entries[start:stop]:
                if owner == i:
                    continue
                if time < d - 8:
                    earlier += 1
                else:
                    recent += 1
                    total += value
                    contributors.add(owner)
        return [len(contributors), recent, (recent + 1) / (earlier + 1), total / (recent + 5)]

    out = {part: defaultdict(list) for part in ("train", "dev")}
    for i, posts, _, _ in groups:
        hist = [p for p in posts if p[8]]
        pub = [p[0] for p in hist]
        eligible = [p[0] for p in hist if p[7] and p[7][0] <= p[8][0]]
        starts = [p[0] for p in posts if p[6]]
        early = [log(p[6][0]) for p in posts if p[6]]
        dated = [p[0] for p in posts if p[7]]
        first = [log(p[7][0]) for p in posts if p[7]]
        for j, p in enumerate(hist):
            d = p[0]
            key = "train" if d <= day(WINDOWS["training"][1]) else "dev"
            if key == "dev" and d < day(WINDOWS["development"][0]):
                continue
            block = out[key]
            if bisect_left(pub, d - 7) >= 3:
                end = bisect_left(starts, d)
                z = bisect_left(starts, d - 7)
                block["d_yesterday"].append(momentum(early[z:end], early[max(0, z - 10) : z]))
                a, b = bisect_left(dated, d - 7), bisect_left(dated, d - 1)
                vals = first[a:b]
                past = first[max(0, a - 10) : a]
                slow = median(past) if past else NAN
                block["d_fresh"].append(
                    [
                        len(vals),
                        median(vals[-3:]) - slow if vals else NAN,
                        median(vals[-5:]) - slow if vals else NAN,
                        np.mean([v > slow for v in vals]) if vals else NAN,
                        np.std(vals) if len(vals) >= 2 else NAN,
                    ]
                )
                block["d_tagheat"].append(heat(tags(p), i, d))
                block["d_trackheat"].append(heat(keys(p), i, d))
                block["d_density"].append([log(len(words((p[3] or "") + " " + (p[4] or "")))) - log(p[2])])
            if p[7] and bisect_left(eligible, d - 6) >= 5:
                point = origin.get(p[1])
                assert point is None or point[0] == d
                available = point and point[1] is not None and 0 <= point[1] <= p[7][0]
                block["u_open"].append(ratios(point[1:]) if available else [NAN] * 4)
                block["u_delta"].append(
                    [
                        log(v - u) - log(p[7][0] - point[1])
                        if available and u is not None and v is not None and v >= u >= 0
                        else NAN
                        for v, u in zip(p[7][1:5], point[2:])
                    ]
                    if available
                    else [NAN] * 4
                )
                block["u_velocity"].append(
                    [
                        (log(p[7][0]) - log(point[1])) if available else NAN,
                        (p[7][0] - point[1]) / (p[7][0] + 1) if available else NAN,
                        int(p[-1]["create_time"][11:13]),
                    ]
                )
    for name in out:
        prior = dict(np.load(folder / (name + "_extra.npz")))
        for k, v in out[name].items():
            assert len(v) == len(prior[k[:2] + "audit"])
            prior[k] = np.asarray(v, float)
            print(k, len(v), np.sum(np.isfinite(prior[k][:, 0]) & (prior[k][:, 0] != 0)), flush=True)
        np.savez(folder / (name + "_extra.npz"), **prior)


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("data", type=Path)
    args.add_argument("work", type=Path)
    p = args.parse_args()
    expand(p.data, p.work)
