"""A single comparison of fixed policies. No fitting and no external features."""

import json
import argparse
from pathlib import Path
import numpy as np
from run import packaged, selection, store
from reference import REL
from scores import summary, compare
from measure import evaluate
from freeze import verify_lock
from finalists import fields
import forecast_models as fm
import recent


def score(k, row):
    level = float(row["known"]) if row["age"] else None
    curve = fm.Curve(k, level)
    return [curve.log_quantile(p) for p in (0.1, 0.5, 0.9)] + [
        curve.above(float(row["goal"])),
        curve.above(REL),
    ]


def drafts(rows, extra, method):
    result = np.empty((len(rows), 5))
    for start in range(0, len(rows), 4096):
        sl = slice(start, start + 4096)
        chunk = rows[sl]
        h, x = chunk["past"], chunk["current"]
        q = fm.predict(h, x, "local" if method == "local" else "D9")
        adjusted = recent.draft(h, x, method, q, extra[sl])
        result[sl] = [score(k, r) for k, r in zip(adjusted, chunk)]
    return result


def diagnostic(rows, old, new, mask):
    if not mask.any():
        return {}
    r, a, b = rows[mask], old[mask], new[mask]
    return dict(old=summary(r, a), candidate=summary(r, b), **compare(r, a, b))


def assess(rows, base, pred, use, audit):
    stats = evaluate(rows, base, pred, False)
    stats["eligible"] = evaluate(rows[use], base[use], pred[use], False)
    stats["promote"] = all(r["decision"]["qualifies"] for r in (stats, stats["eligible"]))
    for col, name in enumerate(("outside_old_last30", "outside_old_last90")):
        stats[name] = diagnostic(rows, base, pred, audit[:, col] == 1)
    return stats


def reserved(directory):
    verify_lock()
    target = directory / "reserved.json"
    if target.exists():
        raise ValueError("Already scored this comparison")
    rows = np.load(directory / "final.npy", mmap_mode="r")
    result = {"abstentions": json.loads((directory / "finalcounts.json").read_text())}
    with np.load(directory / "final_extra.npz") as data:
        extra = fields({k[2:]: data[k] for k in ["d_live", "d_fresh", "d_yesterday"]}, "trajectory")
        audit = data["d_audit"]
        update_audit = data["u_audit"]
    d = selection(rows, 0)
    pace = extra[:, 0] > 0
    text = (d["depth"] >= 10) & ((d["past"][:, -30:, 5] > 0).sum(1) >= 5) & (d["current"][:, 3] > 0)
    for name in ("local", "research"):
        use = (text | pace) if name == "local" else pace
        base = packaged(d, "D9" if name == "research" else "local")
        pred = drafts(d, extra, name)
        np.testing.assert_allclose(pred[~use], base[~use], atol=1.0e-11, rtol=0)
        s = assess(d, base, pred, use, audit)
        s["pace"] = diagnostic(d, base, pred, pace)
        s["no_pace"] = diagnostic(d, base, pred, ~pace)
        if name == "local":
            no_text = d.copy()
            no_text["current"][:, 3] = 0
            without = drafts(no_text, extra, name)
            s["text_increment"] = evaluate(d[text], without[text], pred[text], False)
            del no_text
        result[name] = s
    del d
    u = selection(rows, 1)
    base = u["old"]
    use = recent.eligible_updates(u["past"], u["current"])
    pred = base.copy()
    eligible = u[use]
    knots = recent.update(eligible["past"], eligible["current"], base[use, :3])
    pred[use] = [score(k, r) for k, r in zip(knots, eligible)]
    result["update"] = assess(u, base, pred, use, update_audit)
    unchanged = packaged(u, "update")
    result["research_update"] = summary(u, unchanged, True)
    result["research_update"]["difference_from_local"] = compare(u, pred, unchanged)
    del u, eligible
    for name, age, stress in [("draft_five", 0, 1), ("update_five", 1, 1), ("views_only", 1, 2)]:
        r = selection(rows, age, stress)
        if age:
            assert not recent.eligible_updates(r["past"], r["current"]).any()
        else:
            assert not recent.account_text(r["past"], r["current"]).any()
        result[name] = {
            "local": summary(r, r["old"] if age else packaged(r, "local"), True),
            "research": summary(r, packaged(r, "update" if age else "D9"), True),
        }
    store(target, result)
    for name in ("local", "research", "update"):
        s = result[name]
        print(name, s["old"]["n"], s["gain"], s["decision"], s["eligible"]["decision"], s["promote"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    reserved(parser.parse_args().work)
