"""Recompute the exploratory ranking from frozen, outcome-blind judgments."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import random
import sys

import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "skills/virality-forecaster/scripts"))
import vforecast as vf  # noqa: E402

METADATA = "ffeaafb1a8e27181d1869eab09c5ff0d6f371b4c5e2b9aa9f14b9e9977b59809"
SCORES = "2b385c86249532c8c2300f03eb29164e883c88de9c5d1c1320400fa73a80b6a4"


def main(folder):
    source, scores = folder / "metadata.parquet", HERE / "food_scores.csv"
    for path, digest in [(source, METADATA), (scores, SCORES)]:
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"{path.name} differs from the frozen benchmark")
    posts = pq.read_table(source, filters=[("creator", "=", "bayashi.tiktok")],
                          columns=["video_id", "date_posted", "duration_ms", "is_ad", "engagement_metrics"])
    posts = sorted((p for p in posts.to_pylist() if not p["is_ad"] and 5000 <= p["duration_ms"] <= 60000),
                   key=lambda p: (p["date_posted"], p["video_id"]))
    rows = [dict(posted_at=p["date_posted"], views=json.loads(p["engagement_metrics"])["play_count"])
            for p in posts]
    relative = vf.history_rp(rows, "views", window=10, lag_days=7)[3]
    outcomes = relative[-40:]
    random.Random(7).shuffle(outcomes)
    with scores.open(encoding="utf-8") as fh:
        judges = list(csv.DictReader(fh))
    if (len(rows) != 103 or None in outcomes or
            [r["anon_id"] for r in judges] != [f"b{i:03d}" for i in range(1, 41)]):
        raise ValueError("Check cohort and judgment IDs")
    z = [vf.judge_signal([{"subscores": {k: float(r[k]) for k in vf.SUBSCORES}}], "views",
                         use_anchor=False, use_context=False)["z"] for r in judges]
    vf.score_block(z, outcomes, "food clips")
    pairs = [(z[i] - z[j]) * (outcomes[i] - outcomes[j]) for i in range(len(z)) for j in range(i)]
    print(f"Correct pairs {sum(x > 0 for x in pairs)} of {sum(x != 0 for x in pairs)} excluding ties")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    main(parser.parse_args().folder)
