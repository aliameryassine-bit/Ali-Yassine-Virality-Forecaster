"""Generate aggregate research model parameters. No trained Python objects are serialized."""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
from learn import design, estimator
from reference import ROOT
from threadpoolctl import threadpool_limits

SCRIPTS = ROOT / "skills/virality-forecaster/scripts"
sys.path.insert(0, str(SCRIPTS))
MODES = ("D9", "U3w", "U4", "U9")


def serialize(model):
    trees = []
    for (tree,) in model._predictors:
        nodes = []
        for n in tree.nodes:
            if n["is_leaf"]:
                nodes.append(float(n["value"]))
            else:
                nodes.append(
                    [
                        int(n["feature_idx"]),
                        float(np.nan_to_num(n["num_threshold"], nan=0.0)),
                        int(n["left"]),
                        int(n["right"]),
                        int(n["missing_go_to_left"]),
                    ]
                )
        trees.append(nodes)
    return [float(model._baseline_prediction.item()), trees]


def examples(folder, age):
    batches = []
    for path in ("train.npy", "dev.npy"):
        rows = np.load(folder / path, mmap_mode="r")
        rows = rows[(rows["age"] == age) & (rows["horizon"] == 7) & (rows["stress"] == 0)]
        assert (rows["day"] + 7).max() < date(2025, 2, 1).toordinal()
        batches.append(rows)
    return np.concatenate(batches)


def train(folder, destination):
    import forecast_models as fm

    output = {
        "source": "lingbow/tiktok-video-engagement-1m@44d4b684f2d213941dae5928fc111cf4ab6cd257",
        "scope": "Noncommercial research. See references/evidence.md for attribution and limits.",
        "latest_outcome": "2025-01-31",
    }
    for mode in MODES:
        rows = examples(folder, int(mode.startswith("U")))
        features, anchor, truth, _ = design(rows, mode)
        shipping, center = fm.inputs(rows["past"], rows["current"], mode)
        np.testing.assert_allclose(features, shipping, atol=1e-12, equal_nan=True)
        np.testing.assert_allclose(center, anchor)
        models = []
        for q in [0.1, 0.5, 0.9]:
            fitted = estimator(mode, q).fit(features, truth)
            exported = serialize(fitted)
            np.testing.assert_allclose(
                fm.evaluate(shipping, exported), fitted.predict(features), atol=1e-11, rtol=0
            )
            models.append(exported)
        print(mode, len(rows), len(np.unique(rows["account"])), len(models[0][1]), flush=True)
        output[mode] = models
    text = json.dumps(output, allow_nan=False, separators=(",", ":")).replace("],[", "],\n[")
    destination.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path)
    ap.add_argument("destination", type=Path)
    args = ap.parse_args()
    with threadpool_limits(limits=1):
        train(args.folder, args.destination)
