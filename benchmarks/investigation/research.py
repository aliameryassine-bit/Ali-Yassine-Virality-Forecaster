"""Refit the original quantile learners with individual feature blocks on expanding windows."""

import argparse
from datetime import date
from pathlib import Path
import numpy as np
from run import selection
from learn import assemble, fit_predict, design
from measure import checkpoint
from threadpoolctl import threadpool_limits


def load(folder, name, age):
    data = selection(np.load(folder / (name + ".npy"), mmap_mode="r"), age)
    tag = "u_" if age else "d_"
    with np.load(folder / (name + "_extra.npz")) as x:
        extra = {k[2:]: x[k] for k in x.files if k.startswith(tag)}
    return data, extra


def addblocks(a, extra, names):
    fields = [a]
    for name in names:
        if name == "audit" or name == "fold":
            raise ValueError(name)
        if name == "history":
            fields = [a[:, :10]]
        elif name == "empty":
            continue
        elif name == "pulse":
            fields.append(extra["live"][:, :2])
        elif name == "level":
            fields.append(extra["profile"][:, :1])
        elif name == "hour":
            fields.append(extra["clock"][:, :1])
        elif name == "length":
            fields.append(extra["format"][:, :1])
        elif name == "recent":
            fields.append(extra["live"][:, [0, 1, 2, 3]])
        elif name == "tempo":
            fields.append(extra["cadence"][:, :1])
        else:
            fields.append(extra[name])
    return np.column_stack(fields)


def study(folder, tag, names):
    age = int(tag == "U")
    mode = "U9" if age else "D9"
    if tag == "C":
        rows, extra = load(folder, "content", 0)
        months = [date(2024, t, 1) for t in (8, 9, 10, 11)]
        # Keep a distinct fifth of creators out of all the fits.
        valid = extra["fold"].ravel() == 4
        idx = (rows["day"] >= months[0].toordinal()) & valid
    else:
        pre, old = load(folder, "train", age)
        dev, new = load(folder, "dev", age)
        rows = np.concatenate([pre, dev])
        extra = {k: np.concatenate([old[k], new[k]]) for k in old}
        months = [date(2024, t, 1) for t in (10, 11, 12)] + [date(2025, 1, 1)]
        valid = np.ones(len(rows), bool)
        idx = np.arange(len(rows)) >= len(pre)
        del pre, dev
    days = rows["day"]
    x, anchor, y, goals = design(rows, mode)
    folds = []
    for mo in months:
        train = days + 7 < mo.toordinal()
        if tag == "C":
            train &= ~valid
        test = (
            idx
            & (days >= mo.toordinal())
            & (days < date(mo.year + mo.month // 12, 1 + mo.month % 12, 1).toordinal())
        )
        assert (days[train] + 7).max() < days[test].min()
        folds.append((train, test))
    sample = rows[idx]
    del rows
    for name in names:
        key = tag + "_" + name
        features = addblocks(x, extra, name.split("+"))
        out = np.full((len(sample), 5), np.nan)
        for train, test in folds:
            knots = fit_predict(features, y, train, test, mode, days)
            if age:
                knots = knots[:, 1:2] + 1.05 * (knots - knots[:, 1:2])
            out[test[idx]] = assemble(knots, anchor[test], goals[test], age)
        if key == "C_empty":
            np.save(folder / "C_empty.npy", out)
        ref = np.load(folder / (("C_empty" if tag == "C" else mode) + ".npy"))
        checkpoint(folder, key, sample, ref, out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("tag", choices=["C", "D", "U"])
    p.add_argument("names", nargs="+")
    opts = p.parse_args()
    with threadpool_limits(limits=1):
        study(opts.folder, opts.tag, opts.names)
