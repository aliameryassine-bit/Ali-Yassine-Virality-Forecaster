"""Measure compact, deployable alternatives with no trend service or extra metadata."""

import argparse
from pathlib import Path
import numpy as np
from run import selection, local
from trials import estimate
from updates import goals
from measure import checkpoint
from combine import calibrated


def recent_target(d, m, kind):
    y = d["past"][:, -30:, 0]
    median = np.nanmedian(y, axis=1)
    count = m[:, 0]
    gap = np.nan_to_num(m[:, 1])
    shift = 0.5 * count / (count + 5) * gap.clip(-0.5, 0.5)
    if kind == "activity":
        return shift
    if kind == "anchor":
        return 0.5 * count / (count + 5) * (gap + d["current"][:, 1] - median).clip(-0.5, 0.5)
    if kind == "blend":
        return 0.5 * count / (count + 5) * (gap + 0.5 * (d["current"][:, 1] - median)).clip(-0.5, 0.5)
    if kind == "early":
        return 0.5 * count / (count + 3) * gap.clip(-0.5, 0.5)
    if kind == "last":
        return 0.5 * count / (count + 5) * (0.7 * gap + 0.3 * np.nan_to_num(m[:, 2])).clip(-0.5, 0.5)
    raise ValueError(kind)


def run(folder):
    src = np.load(folder / "dev.npy", mmap_mode="r")

    def get(label):
        return np.load(folder / (label + ".npy"))

    d = selection(src, 0)
    m = np.load(folder / "dev_extra.npz")["d_live"]
    ref = local(d)
    for tag in ("A", "R"):
        old = ref if tag == "A" else get("D9")
        fresh = get("A_live+density") if tag == "A" else get("R_live")
        for method in ("anchor", "blend", "early", "last"):
            inc = recent_target(d, m, method) - recent_target(d, m, "activity")
            alt = estimate(fresh[:, :3] + inc[:, None], goals(d), np.zeros(len(d)))
            checkpoint(folder, "P_" + tag + "_" + method, d, fresh, alt)
        # When the history has no text there is no evidence about caption density.
        for method in ("density", "rate"):
            h = d["past"][:, -30:, 5]
            available = (np.nansum(h > 0, axis=1) >= 5) & (d["current"][:, 3] > 0)
            pred = get(tag + "_live+" + method)
            pred[~available] = get(tag + "_live")[~available]
            checkpoint(folder, "P_" + tag + "_" + method, d, old, pred)
    u = selection(src, 1)
    orig = u["old"]
    for strength in (0.25, 0.5):
        new = calibrated(u, strength, 1, [2, 3, 4, 5, 6])
        # Blend spreads in original log view units, preserving the observed floor.
        x0 = u["known"]
        mixed = new[:, 1:2] + 0.5 * ((new[:, :3] - new[:, 1:2]) + (orig[:, :3] - orig[:, 1:2]))
        new = estimate(mixed, goals(u), x0)
        checkpoint(folder, "P_growth_" + str(strength), u, orig, new)
    # Check that a more complex draft fit actually helps vs the simple shift.
    for name in [
        "live+yesterday+fresh",
        "live+density+caption+audio",
        "live+density+caption+audio+tagheat+trackheat+fresh+yesterday",
    ]:
        checkpoint(folder, "P_" + name, d, get("R_live"), get("D_" + name))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    run(p.parse_args().work)
