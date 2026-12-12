"""Tail calibration candidate, preserving the fitted median and 80% interval exactly."""

import argparse
import json
from pathlib import Path
from statistics import NormalDist

import numpy as np
from scores import report, screen

ND = NormalDist()


def heavy_tail(prob):
    # Student t(3) with the same 10th, 50th and 90th percentiles.
    theta = np.arctan(
        np.array([ND.inv_cdf(p) if 0 < p < 1 else np.nan for p in prob])
        * (1.6377443536962095 / (3**0.5 * ND.inv_cdf(0.9)))
    )
    return np.where((prob > 0) & (prob < 1), 0.5 + (theta + np.sin(theta) * np.cos(theta)) / np.pi, prob)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("incumbent")
    ap.add_argument("trial")
    args = ap.parse_args()
    base = np.load("dev.npy", mmap_mode="r")
    data = base[(base["age"] == int(args.trial[0] == "U")) & (base["horizon"] == 7) & (base["stress"] == 0)]
    old = np.load(args.incumbent + ".npy")
    pred = old.copy()
    for i in [3, 4]:
        pred[:, i] = heavy_tail(old[:, i])
    out = report(data, old, pred)
    np.save(args.trial + ".npy", pred, allow_pickle=False)
    Path(args.trial + ".json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    print(
        args.trial,
        screen(out),
        np.round(out["gain"], 3),
        np.round(out["ci95"], 3).ravel(),
        "calibration",
        out["old"]["relative"]["ece"],
        out["candidate"]["relative"]["ece"],
    )
