"""Reproduce the rolling comparisons or open the locked window with the shipped predictors."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from panel import streams
from reference import REL, ROOT, build
from scores import report, screen, summary
from trials import predict

SCRIPTS = ROOT / "skills/virality-forecaster/scripts"
sys.path.insert(0, str(SCRIPTS))
import forecast_models as fm  # noqa: E402
import vforecast as vf  # noqa: E402


def store(path, payload):
    path.write_text(json.dumps(payload, indent=2, allow_nan=False, sort_keys=True) + "\n", encoding="utf-8")


def compare(data, old, pred, rolling):
    result = report(data, old, pred)
    result["decision"] = screen(result, rolling)
    return result


def selection(rows, age, stress=0, horizon=7):
    return rows[(rows["age"] == age) & (rows["stress"] == stress) & (rows["horizon"] == horizon)]


def local(data):
    pred = predict(data, "D6")
    thin = data["depth"] < 10
    if thin.any():
        pred[thin] = predict(data[thin], "D1w")
    return pred


def rolling_scores(folder):
    """Refit without looking at outcomes inside each monthly evaluation window."""
    from calibrate import heavy_tail
    from learn import rolling
    from threadpoolctl import threadpool_limits

    base = np.load(folder / "dev.npy", mmap_mode="r")
    training = np.load(folder / "train.npy", mmap_mode="r")
    log = {}
    for age in (0, 1):
        data = selection(base, age)
        prior = selection(training, age)
        full = data["depth"] >= 10
        two = np.isfinite(data["current"][:, 2])
        old = data["old"]
        result = {"base": old}
        experiments = (
            [
                ("base", "D1", ~full),
                ("base", "D1w", ~full),
                ("base", "D2", full),
                *(("D2", f"D{i}", full) for i in [3, 4, 5, 6]),
            ]
            if not age
            else [("base", "U1", two), ("base", "U2", two)]
        )
        for parent, name, subset in experiments:
            sub = data[subset]
            log[name] = compare(sub, predict(sub, parent), predict(sub, name), True)
        if not age:
            result["combined"] = local(data)
            log["local"] = compare(data, old, result["combined"], True)
        steps = (
            [
                ("combined", "D7"),
                ("combined", "D8"),
                ("D8", "D9"),
                ("D9", "D10"),
                ("D9", "D11"),
                ("D9", "D12"),
            ]
            if not age
            else [
                ("base", "U3"),
                ("base", "U3w"),
                ("U3w", "U4"),
                ("U4", "U5"),
                ("U5", "U6"),
                ("U5", "U7"),
                ("U7", "U8"),
                ("U7", "U9"),
                ("U9", "U10"),
                ("U9", "U11"),
            ]
        )
        for parent, name in steps:
            if name in ("U6", "D10"):
                output = result[parent].copy()
                for col in (3, 4):
                    output[:, col] = heavy_tail(output[:, col])
            else:
                with threadpool_limits(limits=1):
                    output = rolling(data, prior, name)
            result[name] = output
            log[name] = compare(data, result[parent], output, True)
            print(name, log[name]["decision"], flush=True)
        log["update" if age else "draft"] = compare(data, old, result["U9" if age else "D9"], True)
    return log


def packaged(data, name):
    """Score only the production kernels and goal inversion, in bounded batches."""
    out = np.empty((len(data), 5))
    for start in range(0, len(data), 4096):
        part = data[start : start + 4096]
        h, x = part["past"], part["current"]
        modes = fm.update_modes(h, x) if name == "update" else np.full(len(part), name)
        for route in np.unique(modes):
            ids = np.flatnonzero(modes == route)
            knots = fm.predict(h[ids], x[ids], str(route))
            for i, k in zip(ids, knots):
                c = fm.Curve(k, float(x[i, 0]) if name == "update" else None)
                out[start + i] = [
                    c.log_quantile(0.1),
                    c.log_quantile(0.5),
                    c.log_quantile(0.9),
                    c.above(float(part["goal"][i])),
                    c.above(REL),
                ]
    return out


def evaluate(rows, counts):
    result = {"abstentions": counts}
    for age in [0, 1]:
        name = "update" if age else "draft"
        for stress in range(3 if age else 2):
            data = selection(rows, age, stress)
            key = name + ("", "_five", "_one_reading")[stress]
            pred = packaged(data, "update" if age else "D9")
            result[key] = compare(data, data["old"], pred, False)
            if not age:
                direct = packaged(data, "local")
                np.testing.assert_allclose(direct, local(data), atol=1e-10, rtol=0, equal_nan=True)
                result[key + "_local"] = compare(data, data["old"], direct, False)
                result[key + "_vs_local"] = compare(data, direct, pred, False)
            else:
                methods, n = np.unique(fm.update_modes(data["past"], data["current"]), return_counts=True)
                result[key]["routes"] = dict(zip(map(str, methods), map(int, n)))
            print(key, result[key]["decision"], flush=True)
    for lag in (1, 14):
        rows_control = selection(rows, 0, 0, lag)
        # Both drafts and day-one updates route to the unmodified calculation outside scope.
        config = {"platform": "tiktok", "window": 10, "min_age_days": lag}
        assert not vf.draft_history(Path("."), config)
        assert not vf.panel_inputs(
            [{"age_min": 1440, "views": 20, "video_id": "a"}], config, 1440, "research", "day0"
        )
        result["unchanged_day_" + str(lag)] = summary(rows_control, rows_control["old"], True)
    return result


def manifest():
    folder = Path(__file__).parent
    paths = [
        *sorted(SCRIPTS.glob("*.py")),
        SCRIPTS / "research_trees.json",
        *sorted(folder.glob("*.py")),
        folder / "protocol.md",
        folder / "selection.md",
    ]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["prepare", "rolling", "lock", "final"])
    parser.add_argument("data", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    args.work.mkdir(exist_ok=True, parents=True)
    if args.stage == "prepare":
        for split, prefix in [("training", "train"), ("development", "dev")]:
            rows, counts = build(streams(args.data, split), args.workers)
            if split == "training":
                rows = rows[(rows["horizon"] == 7) & (rows["stress"] == 0)]
            np.save(args.work / (prefix + ".npy"), rows, allow_pickle=False)
            store(args.work / (prefix + "counts.json"), counts)
            del rows
    elif args.stage == "rolling":
        store(args.work / "rolling.json", rolling_scores(args.work))
    elif args.stage == "lock":
        store(args.work / "lock.json", manifest())
    else:
        expected = json.loads((Path(__file__).parent / "lock.json").read_text())
        if manifest() != expected:
            raise SystemExit("The runtime or evaluator differs from the frozen files.")
        if (args.work / "final.json").exists():
            raise SystemExit("The completed results already exist in this output folder.")
        rows, counts = build(streams(args.data, "final"), args.workers)
        store(args.work / "final.json", evaluate(rows, counts))


if __name__ == "__main__":
    main()
