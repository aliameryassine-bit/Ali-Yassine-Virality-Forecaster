"""Re-run a single paired comparison on the same development rows."""

import argparse
import json
from pathlib import Path

import numpy as np
from scores import report, screen
from trials import predict


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("rows", type=Path)
    ap.add_argument("incumbent")
    ap.add_argument("trial")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--subset", default="all")
    args = ap.parse_args()
    base = np.load(args.rows, mmap_mode="r")
    age = int(args.trial[0] == "U")
    mask = (base["age"] == age) & (base["horizon"] == 7) & (base["stress"] == 0)
    if args.subset == "thin":
        mask &= base["depth"] < 10
    if args.subset == "full":
        mask &= base["depth"] >= 10
    if args.subset == "two":
        mask &= np.isfinite(base["current"][:, 2])
    if args.subset == "single":
        mask &= ~np.isfinite(base["current"][:, 2])
    data = base[mask]
    old = predict(data, args.incumbent)
    new = predict(data, args.trial)
    out = report(data, old, new)
    print(args.incumbent, args.trial, args.subset, len(data), screen(out))
    for key in ["old", "candidate"]:
        s = out[key]
        print(
            key,
            np.round(
                [s[k] for k in ("mae", "interval", "brier", "coverage", "width", "brier_10k")]
                + [s["relative"]["ece"]],
                6,
            ),
        )
    print("gain", np.round(out["gain"], 3), "CI", np.round(out["ci95"], 2).ravel())
    print(
        "folds", np.round([g["gain"] for k, g in out["groups"].items() if k.startswith("20")], 2).T.tolist()
    )
    print(
        "point gain by group",
        {k: round(g["gain"][0], 2) for k, g in out["groups"].items() if not k.startswith("20")},
    )
    if args.out:
        args.out.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
