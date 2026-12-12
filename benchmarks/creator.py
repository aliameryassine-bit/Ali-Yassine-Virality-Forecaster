"""Replay the creator-history evaluation. See investigation/sources.md for panel provenance."""
import argparse
from collections import defaultdict
import datetime as dt
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import sys

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "skills/virality-forecaster/scripts"))
import vforecast as vf  # noqa: E402

SMALL = "368a9c92a700fa9968bbfc40d8fda3c5a2921d24f17fb88e673e48d9bbb5a853"
LARGE = "f9011f772ffcd13698eb78b059964d530b16f91727436c3db0bb0d304b2655a1"
DAILY = "a89e95d2f5e9a4efb9a8de042562d381813e64a2d2d58360f32f2c0856e688af"
PROFILE = dict(platform="tiktok", min_age_days=7, window=10)
CUTOFF = dt.datetime(2024, 11, 9)


def check(path, expected):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(chunk)
    if sha.hexdigest() != expected:
        raise ValueError(f"{path.name} differs from the benchmark revision")


def accounts(small, large):
    check(small / "videos.parquet", SMALL)
    check(large / "videos.parquet", LARGE)
    check(large / "engagement_daily.parquet", DAILY)
    excluded = pq.read_table(small / "videos.parquet", columns=["author_id"])["author_id"].unique()
    videos = pq.read_table(large / "videos.parquet",
                           columns=["video_id", "author_id", "create_date", "duration", "desc", "sticker_text", "music_id"],
                           filters=[("duration", ">", 0), ("duration", "<=", 60), ("is_ads", "=", "0")])
    videos = videos.filter(pa.compute.invert(pa.compute.is_in(videos["author_id"], value_set=excluded)))
    if len(videos["video_id"].unique()) != len(videos):
        raise ValueError("Duplicate video")
    obs = {}
    for age in (0, 1, 7):
        cols = ["video_id", "date", "play_count"]
        if age == 1:
            cols += ["like_count", "share_count", "comment_count", "collect_count"]
        table = pq.read_table(large / "engagement_daily.parquet", columns=cols, filters=[("days_since_post", "=", age)])
        table = table.filter(pa.compute.is_in(table["video_id"], value_set=videos["video_id"]))
        obs[age] = {vid: (dt.datetime.fromisoformat(d), *values)
                    for vid, d, *values in zip(*(c.to_pylist() for c in table.columns))}
        if len(obs[age]) != len(table):
            raise ValueError("Duplicate observation")
    groups = defaultdict(list)
    for vid, author, date, dur, text, overlay, sound in zip(*(c.to_pylist() for c in videos.columns)):
        d = dt.datetime.fromisoformat(date)
        start, first, final = [obs[age].get(vid) for age in (0, 1, 7)]
        for age, point in [(0, start), (1, first), (7, final)]:
            if point and point[0] != d + dt.timedelta(days=age):
                raise ValueError("Mismatched date")
        if not final or final[1] is None or final[1] < 0:
            continue
        groups[author].append((d, vid, dur, text, overlay, sound, final[1], start[1] if start else None,
                               first[1:] if first and first[1] is not None and first[1] >= 0 else None))
    return [sorted(groups[a])[-90:] for a in sorted(groups)]


def score(posts):
    series, rows, snaps = [], [], []
    selected = {v[1] for v in posts[-30:] if v[0] > CUTOFF}
    if not selected:
        return {}
    for d, vid, dur, text, overlay, music, y, day0, checkpoint in posts:
        series.append((d, vid, vf.creator.describe(dur, text, overlay, music), vf.to_latent(y, "count")))
        rows.append(dict(video_id=vid, posted_at=d.isoformat(), views=y))
        if checkpoint:
            x, likes, shares, comments, saves = checkpoint
            snaps.append(dict(video_id=vid, age_min=1440, views=x, views_day0=day0, likes=likes,
                              shares=shares, comments=comments, saves=saves))

    totals = defaultdict(float)
    eligible = []
    for i, end, choice, marg, target, _ in vf.replay_drafts(series):
        if series[i][1] not in selected:
            continue
        totals["drafts"] += 1
        totals["adjusted"] += choice["method"] != "baseline"
        for name, shift in [("previous", 0), ("history", choice["history_only"]), ("current", choice["shift"])]:
            totals[name] += abs(target - marg.q(shift))
            p = 1 - vf.phi((marg.z(0) - shift) / (1 - .25 ** 2) ** .5)
            totals[name + "_brier"] += (p - (target > 0)) ** 2
        eligible.append((i, end, target, choice))

    # Score the second draft twice. The shared-history comparison uses only the first draft's past.
    for ix, (i, end, target, choice) in enumerate(eligible):
        past = [row[1:] for row in series[max(0, end - 30):end]]
        for j, _, other, second in eligible[ix+1:]:
            days = (series[j][0] - series[i][0]).days
            if days > 7:
                break
            if days < 1:
                continue
            if other != target:
                totals["rolling_pairs"] += 1
                for field in ("shift", "history_only"):
                    product = (choice[field] - second[field]) * (target - other)
                    totals[field + "_wins"] += 0.5 if product == 0 else float(product > 0)
            if series[i][3] == series[j][3]:
                continue
            totals["shared_pairs"] += 1
            right = vf.creator.estimate(past, series[j][2])
            delta = choice["shift"] - right["shift"] if choice["method"] != "baseline" else 0
            totals["shared_ties"] += delta == 0
            totals["shared_wins"] += 0.5 if delta == 0 else float(delta * (series[i][3] - series[j][3]) > 0)

    for vid, model, y in vf.replay_nowcasts(rows, snaps, PROFILE, 1440):
        if vid not in selected:
            continue
        totals["updates"] += 1
        totals["linked"] += bool(model.neighbors)
        for previous, name in [(True, "old"), (False, "new")]:
            error, covered, interval = vf.nowcast_errors(model, y, previous_version=previous)
            totals[name + "_error"] += error
            totals[name + "_coverage"] += covered
            totals[name + "_interval"] += interval
            if model.neighbors:
                totals[name + "_linked"] += error
    return dict(totals)


def summarize(accounts):
    rng = np.random.default_rng(20261212)
    out = {}
    for n, old, new in [("drafts", "previous", "current"), ("updates", "old_error", "new_error"),
                         ("linked", "old_linked", "new_linked")]:
        values = np.array([[a.get(n, 0), a[old], a[new]] for a in accounts if a.get(n)])
        size, a, b = values.sum(axis=0)
        changes = []
        for _ in range(2000):
            _, x, y = values[rng.integers(len(values), size=len(values))].sum(axis=0)
            changes.append(100 * (1 - y / x))
        out[n] = dict(creators=len(values), n=int(size), previous=a / size, current=b / size,
                      reduction_pct=100 * (1 - b / a), ci95=np.percentile(changes, [2.5, 97.5]).tolist(),
                      improved=int(sum(values[:, 2] < values[:, 1])), tied=int(sum(values[:, 2] == values[:, 1])))
    for denom, fields in [("drafts", ["adjusted", "history", "current_brier", "previous_brier", "history_brier"]),
                          ("rolling_pairs", ["shift_wins", "history_only_wins"]),
                          ("shared_pairs", ["shared_wins", "shared_ties"]),
                          ("updates", ["old_coverage", "new_coverage", "old_interval", "new_interval"])]:
        total = sum(v.get(denom, 0) for v in accounts)
        out.setdefault(denom, {"n": int(total)})
        for key in fields:
            out[denom][key] = sum(v.get(key, 0) for v in accounts) / total
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("small", type=Path)
    ap.add_argument("large", type=Path)
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()
    groups = accounts(args.small, args.large)
    with Pool(args.workers) as pool:
        print(json.dumps(summarize(pool.map(score, groups)), indent=2))
