"""Incremental and compatibility comparisons for the strongest standalone signals."""

from pathlib import Path
import argparse
import numpy as np
from run import selection, local
from measure import checkpoint
from updates import account_shift, latent, growth
from alternatives import adjust


def calibrated(data, amount, spread, cols):
    orig = data["old"]
    q = latent(orig, data)
    rate = account_shift(data["past"], data["current"], cols)
    q = q[:, 1:2] + spread * (q - q[:, 1:2]) + amount * rate[:, None]
    q[:, 0] = np.minimum(q[:, 0], q[:, 1] - 0.02)
    q[:, 2] = np.maximum(q[:, 2], q[:, 1] + 0.02)
    trial = growth(q, data)
    usable = np.isfinite(data["current"][:, 3:7]).all(1) & (
        np.isfinite(data["past"][:, :, 3:7]).all(2).sum(1) >= 5
    )
    trial[~usable] = orig[~usable]
    return trial


def main(folder):
    source = np.load(folder / "dev.npy", mmap_mode="r")

    def get(label):
        return np.load(folder / (label + ".npy"))

    u = selection(source, 1)
    for name, cols in [
        ("likes", [3]),
        ("shares", [4]),
        ("comments", [5]),
        ("saves", [6]),
        ("responses", [3, 4, 5, 6]),
        ("mix", [2, 3, 4, 5, 6]),
    ]:
        alt = calibrated(u, 0.5, 1, cols)
        checkpoint(folder, "B_" + name, u, u["old"], alt)
    for amount, width in [(0.5, 0.95), (0.75, 1), (0.75, 0.95), (1, 1), (1, 0.95), (0.75, 0.9)]:
        trial = calibrated(u, amount, width, [2, 3, 4, 5, 6])
        checkpoint(folder, f"B_{amount}_{width}", u, u["old"], trial)
    d = selection(source, 0)
    live = np.load(folder / "dev_extra.npz")["d_live"]
    ref = local(d)
    for k in ("density", "joint", "rate"):
        checkpoint(folder, "X_" + k, d, get("A_live"), get("A_live+" + k))
    checkpoint(folder, "X_refit", d, get("R_live"), get("D_live+caption+audio"))
    for tag in ("A", "R"):
        old = ref if tag == "A" else get("D9")
        use = get(tag + "_live+density" if tag == "A" else "R_live")
        scope = live[:, 0] > 0
        checkpoint(folder, tag + "_recent_only", d[scope], old[scope], use[scope])
        for name in ("match", "smooth"):
            from account import corrected

            if tag == "A":
                base = corrected(d, live, [name])
                mix = adjust(d, live, base, ["live", "density"])
                checkpoint(folder, "X_" + name, d, use, mix)
        for target in ("personal", "global"):
            from updates import adapted

            alt = adapted(d, use, target)
            checkpoint(folder, "X_" + tag + "_" + target, d, use, alt)
    for tag in ("A", "R"):
        a = get(tag + "_live+density" if tag == "A" else "R_live")
        rate = get(tag + "_live+rate")
        checkpoint(folder, "X_" + tag + "_rate", d, a, rate)
    early = get("U9")
    updated = growth(
        latent(early, u) + 0.25 * account_shift(u["past"], u["current"], [2, 3, 4, 5, 6])[:, None], u
    )
    checkpoint(folder, "X_update", u, early, updated)


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("work", type=Path)
    main(args.parse_args().work)
