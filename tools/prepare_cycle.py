"""Use the same anonymous author index in both development blocks. No final rows are read."""

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks/cycle"))
from panel import WINDOWS, day, streams
from reference import build
from run import store


def prepare(directory, work, workers):
    work.mkdir(parents=True, exist_ok=True)
    # The panels are separately filtered by date in the general runner. Here the index is
    # allocated once, so the final fit can count distinct training accounts across blocks.
    development = list(streams(directory, "development"))
    end = day(WINDOWS["training"][1])
    early = (
        (idx, [r for r in posts if r[0] <= end], followers, "training")
        for idx, posts, followers, _ in development
    )
    for prefix, samples in (("train", early), ("dev", development)):
        rows, counts = build(samples, workers)
        if prefix == "train":
            rows = rows[(rows["horizon"] == 7) & (rows["stress"] == 0)]
        np.save(work / (prefix + ".npy"), rows, allow_pickle=False)
        store(work / (prefix + "counts.json"), counts)
        del rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    prepare(args.data, args.work, args.workers)
