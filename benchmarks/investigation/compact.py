"""Last incremental comparisons. Require deployable inputs and fall back when those are unavailable."""

import argparse
from pathlib import Path
import numpy as np
from run import local, selection
from trials import estimate
from updates import goals, account_shift, latent, growth
from measure import checkpoint
from alternatives import adjust
from research import load
from learn import fit_predict, design, assemble
from datetime import date


def columns(rows, extra, kind):
    x = rows["current"]
    h = rows["past"][:, -30:]
    density = np.log10((1 + x[:, 3]) / (1 + x[:, 0]))
    prior = np.log10((1 + h[:, :, 5]) / (1 + h[:, :, 1]))
    m = extra["live"]
    blocks = [
        m[:, [0, 1]],
        density,
        density - np.nanmedian(prior, axis=1),
        x[:, 3],
        np.nanmedian(h[:, :, 5], axis=1),
    ]
    if kind in ("cues", "counters"):
        blocks.extend([extra["caption"][:, :8], extra["audio"][:, 2]])
    if kind == "counters":
        blocks.extend([m[:, 2:], extra["fresh"], extra["yesterday"]])
    return np.column_stack(blocks)


def study(folder):
    pre, a = load(folder, "train", 0)
    d, b = load(folder, "dev", 0)
    rows = np.concatenate([pre, d])
    x, anchor, y, target = design(rows, "D9")
    ref = np.load(folder / "D9.npy")
    incumbent = np.load(folder / "R_live.npy")
    for kind in ["lean", "cues", "counters"]:
        f = np.column_stack([x, np.vstack([columns(pre, a, kind), columns(d, b, kind)])])
        result = ref.copy()
        for mo in [date(2024, t, 1) for t in (10, 11, 12)] + [date(2025, 1, 1)]:
            use = rows["day"] + 7 < mo.toordinal()
            test = (rows["day"] >= mo.toordinal()) & (
                rows["day"] < date(mo.year + mo.month // 12, 1 + mo.month % 12, 1).toordinal()
            )
            knots = fit_predict(f, y, use, test, "D9", rows["day"])
            result[test[len(pre) :]] = assemble(knots, anchor[test], target[test], False)
        result[b["live"][:, 0] == 0] = ref[b["live"][:, 0] == 0]
        checkpoint(folder, "K_" + kind, d, ref, result)
        checkpoint(folder, "K_add_" + kind, d, incumbent, result)
        checkpoint(
            folder,
            "K_mix_" + kind,
            d,
            ref,
            estimate((incumbent[:, :3] + result[:, :3]) * 0.5, goals(d), np.zeros(len(d))),
        )
    for kind in ("density", "joint", "rate"):
        for label, pred in [("L", local(d)), ("R", ref)]:
            candidate = adjust(d, b["live"], pred, ["live", kind])
            usable = (np.sum(d["past"][:, -30:, 5] > 0, axis=1) >= 5) & (d["current"][:, 3] > 0)
            candidate[~usable] = adjust(d, b["live"], pred, ["live"])[~usable]
            checkpoint(folder, "K_" + label + "_" + kind, d, pred, candidate)
            checkpoint(
                folder,
                "K_increment_" + label + "_" + kind,
                d,
                adjust(d, b["live"], pred, ["live"]),
                candidate,
            )
    # Independent question: reduce estimated variance on the same creator as more variation is explained.
    u = selection(np.load(folder / "dev.npy", mmap_mode="r"), 1)
    orig = u["old"]
    offset = account_shift(u["past"], u["current"], [2, 3, 4, 5, 6])
    q = latent(orig, u)
    for name, f in [("narrow", 0.975), ("neutral", 1), ("weak", 0.95)]:
        knots = q[:, 1:2] + f * (q - q[:, 1:2]) + 0.5 * offset[:, None]
        knots[:, 0] = np.minimum(knots[:, 0], knots[:, 1] - 0.02)
        knots[:, 2] = np.maximum(knots[:, 2], knots[:, 1] + 0.02)
        alt = growth(knots, u)
        alt[u["depth"] < 10] = orig[u["depth"] < 10]
        checkpoint(folder, "K_growth_" + name, u, orig, alt)
        k = u["depth"] >= 10
        checkpoint(folder, "K_eligible_" + name, u[k], orig[k], alt[k])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    study(p.parse_args().work)
