"""Restrict pooled challengers to signals the creator can provide from dated history."""

import argparse
from datetime import date
from pathlib import Path
import numpy as np
from trials import estimate
from updates import goals
from measure import checkpoint
from research import load
from learn import fit_predict, design, assemble


def fields(extra, kind):
    m = extra["live"]
    blocks = [m]
    if kind in ("trajectory", "zero"):
        blocks.append(extra["yesterday"])
    if kind in ("trajectory", "last"):
        blocks.append(extra["fresh"])
    return np.column_stack(blocks)


def study(folder):
    pre, a = load(folder, "train", 0)
    d, b = load(folder, "dev", 0)
    rows = np.concatenate([pre, d])
    x, anchor, y, target = design(rows, "D9")
    ref = np.load(folder / "D9.npy")
    incumbent = np.load(folder / "R_live.npy")
    for kind in ["lean", "cues", "counters"]:
        checkpoint(folder, "X_mix_" + kind, d, incumbent, np.load(folder / ("K_mix_" + kind + ".npy")))
    for kind in ["trajectory", "zero", "last"]:
        f = np.column_stack([x, np.vstack([fields(a, kind), fields(b, kind)])])
        result = ref.copy()
        for mo in [date(2024, t, 1) for t in (10, 11, 12)] + [date(2025, 1, 1)]:
            use = rows["day"] + 7 < mo.toordinal()
            test = (rows["day"] >= mo.toordinal()) & (
                rows["day"] < date(mo.year + mo.month // 12, 1 + mo.month % 12, 1).toordinal()
            )
            knots = fit_predict(f, y, use, test, "D9", rows["day"])
            result[test[len(pre) :]] = assemble(knots, anchor[test], target[test], False)
        result[b["live"][:, 0] == 0] = ref[b["live"][:, 0] == 0]
        mix = estimate((incumbent[:, :3] + result[:, :3]) * 0.5, goals(d), np.zeros(len(d)))
        for key, pred in [(kind, result), ("mix_" + kind, mix)]:
            checkpoint(folder, "F_" + key, d, ref, pred)
            checkpoint(folder, "F_add_" + key, d, incumbent, pred)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    study(p.parse_args().work)
