"""Post-lock sensitivity checks only. Equal account weighting and intervals for small strata.

Use only the frozen forecasts. This script cannot choose a model, refit parameters or
modify the reserved report. See investigation/README.md for interpretation.
"""

import argparse
import json
from pathlib import Path
import subprocess
import numpy as np
import pyarrow.parquet as pq
import pyarrow.compute as pc
from evaluate import drafts, score
from freeze import ROOT, verify_lock
from signals import verify
from finalists import fields
from run import packaged, selection, store
from scores import compare, summary
from export import BASE, ARTIFACT
import recent


def details(r, ref, pred, stats):
    for k, m in [("old", ref), ("candidate", pred)]:
        check = summary(r, m)
        for key, value in check.items():
            np.testing.assert_allclose(value, stats[k][key], atol=1.0e-11, rtol=0.0)
    accounts, ix = np.unique(r["account"], return_inverse=True)

    def per_creator(p):
        return np.bincount(ix, np.abs(r["actual"] - p[:, 1])) / np.bincount(ix)

    a, b = per_creator(ref), per_creator(pred)
    sample = np.random.default_rng(20261212).integers(len(a), size=(1000, len(a)))
    gains = 100 * (1 - b[sample].mean(axis=1) / a[sample].mean(axis=1))
    thin = r["depth"] < 10
    return dict(
        account_weighted=dict(
            n=len(accounts),
            old=float(a.mean()),
            new=float(b.mean()),
            reduction=float(100 * (1 - b.mean() / a.mean())),
            ci95=np.percentile(gains, [2.5, 97.5]).tolist(),
            improved=int(np.sum(b < a - 1.0e-10)),
            unchanged=int(np.sum(np.abs(b - a) <= 1.0e-10)),
            worse=int(np.sum(b > a + 1.0e-10)),
        ),
        small_history=compare(r[thin], ref[thin], pred[thin]),
    )


def audit(root, work):
    verify_lock()
    verify(root)
    old = json.loads(subprocess.check_output(["git", "show", BASE + ":" + ARTIFACT], cwd=ROOT))
    new = json.loads((ROOT / ARTIFACT).read_text())
    assert new.pop("recent") and old == new
    result = {"unchanged_research_keys": sorted(old)}
    small, large = [
        pq.read_table(root / panel / "videos.parquet", columns=["video_id", "author_id"])
        for panel in ["small", "full"]
    ]
    assert len(large["video_id"].unique()) == len(large)
    shared = pc.is_in(large["video_id"], value_set=small["video_id"])
    other = pc.invert(pc.is_in(large["author_id"], value_set=small["author_id"]))
    result["overlap"] = dict(
        large_unique=len(large),
        shared_video_ids=pc.sum(shared).as_py(),
        remaining_after_creator_exclusion=pc.sum(pc.and_(other, shared)).as_py(),
    )
    assert not result["overlap"]["remaining_after_creator_exclusion"]
    data = np.load(work / "final.npy", mmap_mode="r")
    ledger = json.loads((work / "reserved.json").read_text())
    with np.load(work / "final_extra.npz") as z:
        extra = fields({k[2:]: z[k] for k in ["d_live", "d_fresh", "d_yesterday"]}, "trajectory")
    d = selection(data, 0)
    for name in ("local", "research"):
        base = packaged(d, "D9" if name == "research" else "local")
        pred = drafts(d, extra, name)
        result[name] = details(d, base, pred, ledger[name])
    u = selection(data, 1)
    active = recent.eligible_updates(u["past"], u["current"])
    valid = u[active]
    knots = recent.update(valid["past"], valid["current"], valid["old"][:, :3])
    pred = u["old"].copy()
    pred[active] = [score(k, r) for k, r in zip(knots, valid)]
    result["update"] = details(u, u["old"], pred, ledger["update"])
    store(work / "sensitivity.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("data", type=Path)
    p.add_argument("work", type=Path)
    args = p.parse_args()
    audit(args.data, args.work)
