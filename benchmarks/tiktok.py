"""Reproduce the TikTok day-one replay on local, pinned Parquet files. See README.md."""
import argparse
from collections import defaultdict
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/virality-forecaster/scripts"))
import vforecast as vf  # noqa: E402

FILES = {
    "videos.parquet": "368a9c92a700fa9968bbfc40d8fda3c5a2921d24f17fb88e673e48d9bbb5a853",
    "engagement_daily.parquet": "746e98af1c06ebf041251b34505b13f54bb18374a4fb61a0f39fc15731697f82",
}
PROFILE = {"platform": "tiktok", "min_age_days": 7}


def accounts(folder, development):
    for name, digest in FILES.items():
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"{name} differs from the benchmark revision")
    videos = pq.read_table(folder / "videos.parquet", columns=["video_id", "author_id", "create_date"],
                           filters=[("duration", ">", 0), ("duration", "<=", 60), ("is_ads", "=", "0")])
    daily = pq.read_table(folder / "engagement_daily.parquet",
                          columns=["video_id", "date", "days_since_post", "play_count"],
                          filters=[("days_since_post", "in", [1, 7])])
    points = {(vid, age): (dt.date.fromisoformat(d), views)
              for vid, d, age, views in zip(*(c.to_pylist() for c in daily.columns))}
    if len(points) != len(daily):
        raise ValueError("Duplicate daily observations")
    groups = defaultdict(list)
    for vid, author, date in zip(*(col.to_pylist() for col in videos.columns)):
        if (int(hashlib.sha256(author.encode()).hexdigest(), 16) % 5 == 0) != development:
            continue
        if (vid, 1) not in points or (vid, 7) not in points:
            continue
        start = dt.date.fromisoformat(date)
        day1, x = points[vid, 1]
        day7, y = points[vid, 7]
        if day1 != start + dt.timedelta(days=1) or day7 != start + dt.timedelta(days=7):
            raise ValueError("Observation dates disagree with the stated ages")
        if x is not None and y is not None and min(x, y) >= 0:
            groups[author].append((date, vid, x, y))
    return groups


def measurements(posts):
    rows = [dict(video_id=vid, posted_at=d, views=y) for d, vid, _, y in posts]
    snaps = [dict(video_id=vid, age_min=1440, views=x) for _, vid, x, _ in posts]
    if len({r["video_id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate video")
    for _, model, y in vf.replay_nowcasts(rows, snaps, PROFILE, 1440):
        old = vf.nowcast_errors(model, y, regression_only=True)
        new = vf.nowcast_errors(model, y)
        goal = math.ceil(1.25 * model.views)
        brier = [(model.probability(goal, regression_only=reg) - (y >= goal)) ** 2 for reg in (True, False)]
        yield [1, int(bool(model.growth)), *old, *new, *brier, int(y < model.views),
               abs(math.log10(y + 1) - model.x), int(y >= goal)]


def summarize(groups):
    totals = []
    for posts in groups.values():
        values = list(measurements(posts))
        if values:
            totals.append(np.sum(values, axis=0))
    totals = np.array(totals)
    n, changed, *scores = np.sum(totals, axis=0)
    # Resample whole creators, keeping both forecasts and every post together.
    rng = np.random.default_rng(20261212)
    gains = []
    for _ in range(2000):
        draw = totals[rng.integers(len(totals), size=len(totals))]
        gains.append(100 * (1 - draw[:, 5].sum() / draw[:, 2].sum()))
    result = dict(creators=len(totals), posts=int(n), adjusted=int(changed),
                  decreased=int(scores[8]), creators_improved=int(np.sum(totals[:, 5] < totals[:, 2])),
                  creators_tied=int(np.sum(totals[:, 5] == totals[:, 2])),
                  error_reduction_pct=100 * (1 - scores[3] / scores[0]),
                  error_reduction_95_pct=np.percentile(gains, [2.5, 97.5]).tolist(),
                  no_growth_error=scores[9] / n, growth_event_rate=scores[10] / n)
    for label, offset, brier_index in [("regression", 0, 6), ("current", 3, 7)]:
        result[label] = dict(mean_absolute_log10_error=scores[offset] / n, coverage=scores[offset+1] / n,
                             interval_score=scores[offset+2] / n, brier_25pct_growth=scores[brier_index] / n)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--development", action="store_true", help="use the development split instead of the holdout")
    args = parser.parse_args()
    print(json.dumps(summarize(accounts(args.folder, args.development)), indent=2))
