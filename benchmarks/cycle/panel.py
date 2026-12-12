"""Read the pinned public panel and build chronological account streams for one split."""

import hashlib
from collections import defaultdict
from datetime import date
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

HASHES = {
    "small/videos.parquet": "368a9c92a700fa9968bbfc40d8fda3c5a2921d24f17fb88e673e48d9bbb5a853",
    "full/videos.parquet": "f9011f772ffcd13698eb78b059964d530b16f91727436c3db0bb0d304b2655a1",
    "full/engagement_daily.parquet": "a89e95d2f5e9a4efb9a8de042562d381813e64a2d2d58360f32f2c0856e688af",
    "full/creator_daily.parquet": "fa9c1d63cad6f97aa3c78643ad19e4e159f218892f20fc854aaf0ee64f892c77",
}
WINDOWS = {
    "training": ("2024-06-09", "2024-09-23", "2024-09-30"),
    "development": ("2024-10-01", "2025-01-24", "2025-01-31"),
    "final": ("2025-02-01", "2025-03-13", "2025-03-20"),
}


def check(directory):
    for name, digest in HASHES.items():
        h = hashlib.sha256()
        with (Path(directory) / name).open("rb") as stream:
            for buf in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(buf)
        if h.hexdigest() != digest:
            raise ValueError(f"{name} differs from the pinned revision")


def day(value):
    return date.fromisoformat(value).toordinal()


def streams(directory, split):
    """Filter IDs and timestamps before converting observations to Python values."""
    check(directory)
    directory = Path(directory)
    _start, end, through = WINDOWS[split]
    small = pq.read_table(directory / "small/videos.parquet", columns=["author_id", "create_date"])
    assert pc.max(small["create_date"]).as_py() == "2024-11-09"
    held = set(small["author_id"].unique().to_pylist())
    source = directory / "full"
    v = pq.read_table(
        source / "videos.parquet",
        columns=["author_id", "video_id", "create_date", "duration", "desc", "sticker_text", "music_id"],
        filters=[
            ("duration", ">", 0),
            ("duration", "<=", 60),
            ("is_ads", "=", "0"),
            ("create_date", "<=", end),
        ],
    )
    authors = sorted(set(v["author_id"].unique().to_pylist()))
    if split != "final":
        authors = [
            a for a in authors if a not in held and int(hashlib.sha256(a.encode()).hexdigest(), 16) % 3 == 0
        ]
    else:
        authors = [a for a in authors if a in held]
    v = v.filter(pc.is_in(v["author_id"], value_set=pa.array(authors)))
    author_ids = v["author_id"].unique()
    ids = v["video_id"].unique()
    if len(ids) != len(v):
        raise ValueError("Duplicate video")
    followers = defaultdict(list)
    t = pq.read_table(
        source / "creator_daily.parquet",
        columns=["author_id", "date", "follower_count"],
        filters=[("date", "<", end)],
    )
    t = t.filter(pc.is_in(t["author_id"], value_set=author_ids))
    for a, d, n in zip(*(x.to_pylist() for x in t.columns)):
        if n is not None and n >= 0:
            followers[a].append((day(d), n))
    observations = {}
    for age in [0, 1, 7, 14]:
        cols = ["video_id", "date", "play_count"]
        if age == 1:
            cols.extend(["like_count", "share_count", "comment_count", "collect_count"])
        t = pq.read_table(
            source / "engagement_daily.parquet",
            columns=cols,
            filters=[("days_since_post", "=", age), ("date", "<=", through)],
        )
        t = t.filter(pc.is_in(t["video_id"], value_set=ids))
        observations[age] = {
            vid: (day(d), *values) for vid, d, *values in zip(*(x.to_pylist() for x in t.columns))
        }
        if len(t) != len(observations[age]):
            raise ValueError("Duplicate checkpoint")
    by_author = defaultdict(list)
    for a, vid, posted, seconds, caption, overlay, sound in zip(*(c.to_pylist() for c in v.columns)):
        d = day(posted)
        counts = []
        for age in [0, 1, 7, 14]:
            record = observations[age].get(vid)
            if record and record[0] != d + age:
                raise ValueError("Observation date mismatch")
            counts.append(record[1:] if record and record[1] is not None and record[1] >= 0 else None)
        by_author[a].append((d, vid, seconds, caption, overlay, sound, *counts))
    for idx, a in enumerate(authors):
        yield (idx, sorted(by_author[a]), sorted(followers[a]), split)
