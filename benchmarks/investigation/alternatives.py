"""One change at a time on top of the selected baseline. No global parameter fits."""

import argparse
from pathlib import Path
import numpy as np
from run import selection, local
from trials import estimate
from measure import checkpoint


def adjust(data, m, ref, recipes):
    knots = ref[:, :3].copy()
    h = data["past"][:, -30:]
    y = h[:, :, 0]
    x = data["current"]
    n = data["depth"].clip(max=30)
    z = np.log10(1 + h[:, :, 1])
    q = np.log10(1 + h[:, :, 5])
    length = np.log10(1 + x[:, 0])
    tokens = np.log10(1 + x[:, 3])
    center = np.nanmedian(y, axis=1)
    dy = (y - center[:, None]).clip(-0.5, 0.5)
    for recipe in recipes:
        if recipe in ("shape", "density", "words", "joint"):
            delta = np.zeros(len(y))
            for base, current in (
                [(q - z, tokens - length)]
                if recipe == "density"
                else [(q, tokens)]
                if recipe == "words"
                else [(z, length)]
                if recipe == "shape"
                else [(z, length), (q, tokens)]
            ):
                avg = np.nanmean(base, axis=1)
                dz = base - avg[:, None]
                effect = np.nansum(dy * dz, axis=1) / (np.nansum(dz**2, axis=1) + 5)
                delta += effect * (current - avg)
            knots += np.where(n >= 10, delta.clip(-0.1, 0.1), 0)[:, None]
        elif recipe in ("rate", "short", "rich"):
            difference = (
                (tokens - length) - np.nanmedian(q - z, axis=1)
                if recipe == "rate"
                else (
                    np.nanmedian(z, axis=1) - length
                    if recipe == "short"
                    else tokens - np.nanmedian(q, axis=1)
                )
            )
            knots += np.where(n >= 10, difference.clip(-1, 1) / 20, 0)[:, None]
        elif recipe in ("live", "cautious", "light"):
            count = m[:, 0]
            change = 0.5 * count / (count + 5) * np.nan_to_num(m[:, 1]).clip(-0.5, 0.5)
            if recipe == "cautious":
                change *= count >= 3
            if recipe == "light":
                change *= 0.5
            knots += change[:, None]
        elif recipe == "dispersion":
            # Convert the observed interquartile spread into a normal-equivalent width.
            iqr = np.diff(np.nanpercentile(y, [25, 75], axis=1), axis=0)[0]
            total = knots[:, 2] - knots[:, 0]
            scale = (1.9 * iqr / total).clip(0.7, 1.4)
            knots = knots[:, 1:2] + (knots - knots[:, 1:2]) * (1 + 0.5 * (scale - 1) * (n >= 10))[:, None]
        else:
            raise ValueError(recipe)
    return estimate(
        knots, np.column_stack([data["goal"], np.full(len(data), np.log10(10001))]), np.zeros(len(data))
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("tag")
    p.add_argument("names", nargs="+")
    opts = p.parse_args()
    folder = opts.folder
    data = selection(np.load(folder / "dev.npy", mmap_mode="r"), 0)
    live = np.load(folder / "dev_extra.npz")["d_live"]
    ref = local(data) if opts.tag == "A" else np.load(folder / "D9.npy")
    for key in opts.names:
        new = adjust(data, live, ref, key.split("+"))
        checkpoint(folder, opts.tag + "_" + key, data, ref, new)
