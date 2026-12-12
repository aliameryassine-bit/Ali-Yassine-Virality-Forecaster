"""Lagged features for the predeclared panels. Store no captions or external identifiers."""

import argparse
import hashlib
import re
from bisect import bisect_left
from collections import defaultdict
from pathlib import Path
from statistics import median

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from panel import check, day, WINDOWS
from reference import build, log
from run import store

PINS = {
    "trend/trending_hashtags.parquet": "537c061b7aa729783ee432e4ef9b9c0bed33d48b98066400ff8639dfdda7e201",
    "trend/trending_music.parquet": "acc8eea7b254b0de6d7621774852bed0a94128c28f143cfe65fbd82f5ec6a20b",
    "small/engagement_daily.parquet": "746e98af1c06ebf041251b34505b13f54bb18374a4fb61a0f39fc15731697f82",
}
NAN = float("nan")


def verify(root):
    check(root)
    for name, digest in PINS.items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Check {name}")


def charts(root):
    tags, music, names = defaultdict(dict), defaultdict(dict), defaultdict(dict)
    for name, out in [("hashtags", tags), ("music", music)]:
        table = pq.read_table(
            root / "trend" / f"trending_{name}.parquet", filters=[("window_days", "=", 7)]
        )
        for row in table.to_pylist():
            assert row["country_code"] == "US"
            when = day(row["date"])
            key = "hashtag_id" if name == "hashtags" else "song_id"
            item = (
                101 - row["rank"],
                row["rank_diff"] if row["rank_diff"] is not None else 0,
                int(row["rank_diff_type"] == 4),
            )
            out[when][row[key]] = item
            if name == "music":
                out[when][row["clip_id"]] = item
            else:
                names[when][row["hashtag_name"].casefold()] = item[0]
    return tags, music, names


def words(s):
    return set(re.findall(r"\w+", (s or "").casefold()))


def lookup(board, d, ids):
    prior = board.get(d - 1)
    if not prior:
        return (NAN,) * 3
    return max((prior[k] for k in ids if k in prior), default=(0, 0, 0))


def textfit(s, board, d):
    # Literal matches to the ranked topic after removing tags. No future cards.
    return max(
        [board.get(d - 1, {}).get(k, 0) for k in words(re.sub(r"#\w+", "", s)) if len(k) >= 4], default=0
    )


def subset(t, field, ids):
    return t.filter(pc.is_in(t[field], value_set=ids))


def cohort(root, phase):
    """Use only the original development third for the primary rolling fit."""
    detail = phase == "content"
    base = root / ("small" if detail else "full")
    small = pq.read_table(root / "small/videos.parquet", columns=["author_id"])
    other = set(small["author_id"].unique().to_pylist())

    def member(k):
        n = int(hashlib.sha256(k.encode()).hexdigest(), 16)
        if detail:
            return True
        return k not in other and (n % 3 == 0) == (phase == "development")

    end = {"development": "2025-01-24", "final": "2025-03-13", "content": "2024-11-09"}[phase]
    fields = [
        "author_id",
        "video_id",
        "create_date",
        "duration",
        "desc",
        "sticker_text",
        "music_id",
        "create_time",
        "hashtags",
        "ratio",
        "desc_language",
        "music_selected_from",
        "music_owner_id",
    ]
    if detail:
        fields += [
            "transcript",
            "speaking_rate",
            "gpt_summary",
            "topic",
            "joy",
            "anger",
            "sadness",
            "surprise",
            "fear",
            "disgust",
        ]
    t = pq.read_table(
        base / "videos.parquet",
        columns=fields,
        filters=[
            ("create_date", "<=", end),
            ("duration", ">", 0),
            ("duration", "<=", 60),
            ("is_ads", "=", "0"),
        ],
    )
    authors = sorted(k for k in t["author_id"].unique().to_pylist() if member(k))
    t = subset(t, "author_id", pa.array(authors))
    ids = t["video_id"].unique()
    if len(t) != len(ids):
        raise ValueError("duplicate video")
    through = {"development": "2025-01-31", "final": "2025-03-20", "content": "2024-11-16"}[phase]
    points = []
    for age in (0, 1, 7):
        cols = ["video_id", "date", "play_count"]
        if age == 1:
            cols += [
                "like_count",
                "share_count",
                "comment_count",
                "collect_count",
                "download_count",
                "whatsapp_share_count",
            ]
        q = pq.read_table(
            base / "engagement_daily.parquet",
            columns=cols,
            filters=[("days_since_post", "=", age), ("date", "<=", through)],
        )
        q = subset(q, "video_id", ids)
        points.append({k: (day(d), *v) for k, d, *v in zip(*(x.to_pylist() for x in q.columns))})
        assert len(points[-1]) == len(q)
    q = pq.read_table(
        root / "full/creator_daily.parquet",
        columns=["author_id", "date", "follower_count"],
        filters=[("date", "<", end)],
    )
    q = subset(q, "author_id", pa.array(authors))
    fans = defaultdict(list)
    for a, d, n in zip(*(c.to_pylist() for c in q.columns)):
        if n is not None and n >= 0:
            fans[a].append((day(d), n))
    groups = defaultdict(list)
    for b in t.to_batches(max_chunksize=4096):
        for r in b.to_pylist():
            d = day(r["create_date"])
            obs = []
            for h, p in zip([0, 1, 7], points):
                value = p.get(r["video_id"])
                if value:
                    assert value[0] == d + h
                obs.append(value[1:] if value and value[1] is not None and value[1] >= 0 else None)
            groups[r["author_id"]].append(
                (
                    d,
                    r["video_id"],
                    r["duration"],
                    r["desc"],
                    r["sticker_text"],
                    r["music_id"],
                    *obs,
                    None,
                    r,
                )
            )
    del points, t, q, ids
    for i, a in enumerate(authors):
        yield i, sorted(groups.pop(a, [])), sorted(fans[a]), phase


def reduced(group):
    i, posts, followers, phase = group
    return (i, [(*p[:7], p[7][:5] if p[7] else None, *p[8:10]) for p in posts], followers, phase)


def momentum(live, prior):
    """Use views of distinct previous posts on their first day. No selection by final availability."""
    if not live or len(prior) < 3:
        return [0] + [NAN] * 5
    b = median(prior[-10:])
    return [len(live), median(live) - b, live[-1] - b, max(live) - b, median(prior[-3:]) - b, b]


def extras(accounts, boards, phase):
    tags, music, names = boards
    out = defaultdict(list)
    for i, posts, followers, _ in accounts:
        fdates = [k for k, n in followers]
        starts = [p[0] for p in posts if p[6]]
        initial = [log(p[6][0]) for p in posts if p[6]]
        dated = [p[0] for p in posts if p[7]]
        day1 = [log(p[7][0]) for p in posts if p[7]]
        hist = [p for p in posts if p[8]]
        pub = [p[0] for p in hist]
        days = [p[0] for p in posts]
        paired = [p for p in hist if p[7] and p[7][0] <= p[8][0]]
        pdays = [p[0] for p in paired]
        start, end, _ = map(day, WINDOWS[phase])
        visible = [(p, words(p[3]) | words(p[4] or "")) for p in hist]
        token = [k for p, k in visible]
        for j, p in enumerate(hist):
            d = p[0]
            if d < start or d > end:
                continue
            n = bisect_left(pub, d - 7)
            k = bisect_left(pdays, d - 6)
            if n < 3 and (not p[7] or k < 5):
                continue
            r = p[-1]
            cap = p[3] or ""
            overlay = p[4] or ""
            sound = p[5]
            ids = [v["hashtag_id"] for v in r["hashtags"] or []]
            htag = lookup(tags, d, ids)
            track = lookup(music, d, [sound])
            fit = textfit(cap + " " + overlay, names, d)
            hour = int(r["create_time"][11:13])

            def follow(lag):
                loc = bisect_left(fdates, d - lag)
                return log(followers[loc - 1][1]) if loc else NAN

            fans = follow(0)
            earlier = bisect_left(days, d)
            a = bisect_left(dated, d - 7)
            b = bisect_left(dated, d - 1)
            live = day1[a:b]
            past = day1[max(0, a - 10) : a]
            m = momentum(live, past)
            if n >= 3:
                prev = hist[max(0, n - 30) : n]
                y = [log(v[8][0]) for v in prev]
                center = median(y[-10:])

                def matched(test):
                    values = [val for val, pr in zip(y, prev) if test(pr)]
                    return [len(values), median(values) - center if values else NAN]

                prevtext = token[max(0, n - 30) : n]
                match = [len(t & token[j]) / (1 + len(t)) for t in prevtext]
                lang = r["desc_language"]
                acts = [q[7] for q in prev[-10:] if q[7]]
                rates = [
                    median([log(c[z]) - log(c[0]) for c in acts if c[z] is not None and c[z] >= 0] or [NAN])
                    for z in range(1, 5)
                ]
                cols = dict(
                    clock=[
                        hour,
                        (d - 1) % 7,
                        *matched(lambda x: abs(int(x[-1]["create_time"][11:13]) - hour) <= 2),
                    ],
                    cadence=[
                        earlier - bisect_left(days, d - 7),
                        earlier - bisect_left(days, d - 28),
                        d - days[earlier - 1],
                    ],
                    profile=[fans, fans - center, fans - follow(7), fans - follow(28)],
                    live=[*m, m[-1] - center],
                    prior_rates=rates,
                    hashtags=list(htag),
                    sound=list(track),
                    fit=[fit, min(fit, htag[0]), min(fit, track[0])],
                    caption=[
                        len(cap),
                        len(ids),
                        len(overlay),
                        len(words(overlay)),
                        cap.count("?"),
                        cap.count("!"),
                        cap.count("@"),
                        len(re.findall(r"[^\w\s]", cap)),
                        int(lang == "en"),
                        *matched(lambda x: x[-1]["desc_language"] == lang),
                    ],
                    audio=[
                        int(bool(sound)),
                        int(r["music_owner_id"] == r["author_id"]),
                        int(bool(overlay)),
                        *matched(lambda x: x[-1]["music_selected_from"] == r["music_selected_from"]),
                    ],
                    style=[
                        max(match),
                        sum(match),
                        sum(w * (v - center) for w, v in zip(match, y)) / (1 + sum(match)),
                        *matched(lambda x: x[-1]["ratio"] == r["ratio"]),
                    ],
                    audit=[int(len(hist) - j > 30), int(len(hist) - j > 90), i, d, n],
                )
                e0, e1 = bisect_left(starts, d - 7), bisect_left(starts, d)
                cols["yesterday"] = momentum(initial[e0:e1], initial[max(0, e0 - 10) : e0])
                slow = median(past) if past else NAN
                cols["fresh"] = [
                    len(live),
                    median(live[-3:]) - slow if live else NAN,
                    median(live[-5:]) - slow if live else NAN,
                    np.mean([v > slow for v in live]) if live else NAN,
                    np.std(live) if len(live) >= 2 else NAN,
                ]
                if phase == "content":
                    speech = r["transcript"] or ""
                    summary = r["gpt_summary"] or ""
                    st = words(speech)
                    gt = words(summary)

                    def related(values):
                        affinity = [len(t & values) / max(1, len(t | values)) for t in values_cache]
                        return [
                            max(affinity),
                            sum(affinity),
                            sum(x * (v - center) for x, v in zip(affinity, y)) / (1 + sum(affinity)),
                        ]

                    values_cache = [words(x[-1]["transcript"]) for x in prev]
                    cols["speech"] = [len(speech), len(st), r["speaking_rate"], *related(st)]
                    values_cache = [words(x[-1]["gpt_summary"]) for x in prev]
                    cols["content"] = [
                        len(gt),
                        *related(gt),
                        *matched(lambda x: x[-1]["topic"] == r["topic"]),
                    ]
                    cols["affect"] = [
                        r[t] for t in ("joy", "anger", "sadness", "fear", "disgust", "surprise")
                    ]
                    cols["semantic"] = [
                        textfit(speech, names, d),
                        textfit(summary, names, d),
                        len(words(re.sub(r"#\w+", "", cap) + " " + overlay) & gt) / max(1, len(gt)),
                        len(st & gt) / max(1, len(st)),
                    ]
                    cols["fold"] = [int(hashlib.sha256(r["author_id"].encode()).hexdigest(), 16) % 5]
                for key, vals in cols.items():
                    out["d_" + key].append(vals)
            if k >= 5 and p[7]:
                counts = p[7]

                def ratio(pair):
                    return (
                        log(pair[0]) - log(pair[1]) if all(x is not None and x >= 0 for x in pair) else NAN
                    )

                out["u_clock"].append([hour, (d - 1) % 7])
                out["u_profile"].append([fans, fans - follow(7), fans - log(counts[0])])
                out["u_format"].append([p[2], len(cap), len(overlay), len(ids)])
                out["u_live"].append(m)
                for z, key in [(5, "download"), (6, "whatsapp")]:
                    out["u_" + key].append([ratio((counts[z], counts[0])), ratio((counts[z], counts[2]))])
                out["u_chart"].append([*htag, *track, fit])
                out["u_audit"].append([int(len(hist) - j > 30), int(len(hist) - j > 90), i, d, k])
    return {key: np.asarray(values, float) for key, values in out.items()}


def main():
    arg = argparse.ArgumentParser()
    arg.add_argument("phase", choices=["development", "content", "final"])
    arg.add_argument("root", type=Path)
    arg.add_argument("work", type=Path)
    arg.add_argument("--workers", type=int, default=5)
    opts = arg.parse_args()
    phase, root, folder = opts.phase, opts.root, opts.work
    folder.mkdir(exist_ok=True, parents=True)
    if phase == "final":
        from freeze import verify_lock

        verify_lock()
        if (folder / "final.npy").exists():
            raise ValueError("Reserved sample already built")
    verify(root)
    WINDOWS["content"] = ("2024-06-24", "2024-11-09", "2024-11-16")
    accounts = list(cohort(root, phase))
    print(phase, len(accounts), flush=True)
    if phase != "development":
        rows, counts = build(map(reduced, accounts), opts.workers)
        np.save(folder / (phase + ".npy"), rows, allow_pickle=False)
        store(folder / (phase + "counts.json"), counts)
        del rows
    boards = charts(root)
    for name in ["train", "dev"] if phase == "development" else [phase]:
        extra = extras(accounts, boards, {"dev": "development", "train": "training"}.get(name, name))
        source = np.load(folder / (name + ".npy"), mmap_mode="r")
        for age, tag in enumerate(["d", "u"]):
            data = source[(source["age"] == age) & (source["stress"] == 0) & (source["horizon"] == 7)]
            np.testing.assert_array_equal(
                extra[tag + "_audit"][:, 2:],
                np.column_stack([data[k] for k in ("account", "day", "depth")]),
            )
        np.savez(folder / (name + "_extra.npz"), **extra)
        print(name, {k: len(v) for k, v in extra.items() if k.endswith("audit")}, flush=True)


if __name__ == "__main__":
    main()
