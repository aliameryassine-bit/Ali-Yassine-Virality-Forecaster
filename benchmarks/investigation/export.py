"""Build only the new research quantiles using outcomes available by January 31."""

import argparse
import json
from pathlib import Path
import subprocess
import numpy as np
from finalists import fields
from research import load
from learn import design, estimator
from export_fit import serialize
from reference import ROOT
from panel import day
import forecast_models as fm

BASE = "b58317ea840a425c91a112cf2946fdf5512358c5"
ARTIFACT = "skills/virality-forecaster/scripts/research_trees.json"


def export(folder, target):
    pre, a = load(folder, "train", 0)
    dev, b = load(folder, "dev", 0)
    rows = np.concatenate([pre, dev])
    assert (rows["day"] + 7).max() < day("2025-02-01")
    x, _, y, _ = design(rows, "D9")
    features = np.column_stack([x, np.vstack([fields(a, "trajectory"), fields(b, "trajectory")])])
    original = subprocess.check_output(["git", "show", BASE + ":" + ARTIFACT], cwd=ROOT)
    payload = json.loads(original)
    trees = []
    for q in [0.1, 0.5, 0.9]:
        fit = estimator("D9", q).fit(features, y)
        encoded = serialize(fit)
        np.testing.assert_allclose(
            fm.evaluate(features, encoded), fit.predict(features), rtol=0, atol=1.0e-11
        )
        trees.append(encoded)
    payload["recent"] = trees
    target.write_text(
        json.dumps(payload, allow_nan=False, separators=(",", ":")).replace("],[", "],\n[") + "\n"
    )
    print(len(rows), len(np.unique(rows["account"])), "training posts and creators. Export parity passed.")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("work", type=Path)
    args.add_argument("destination", type=Path)
    p = args.parse_args()
    export(p.work, p.destination)
