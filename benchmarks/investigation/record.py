"""Generate a human-readable ledger from per-comparison aggregate checkpoints."""

import argparse
import json
from pathlib import Path

INTRO = """# Rolling comparisons

Each row is one matched comparison recorded before the reserved study. Includes control, repeated, subgroup and incremental checks. Rows share posts and do not count as independent evidence. Positive changes favor the challenger. Error is mean absolute log10(plays + 1) error. Error, interval score and Brier columns give relative reductions in percent. Parentheses are paired 95% creator intervals. Cover is the percentage inside the 80% interval. Width is mean log width. Rank is the change in percentage points on all same-creator, same-day pairs with unequal outcomes. Each trial JSON also records duration-matched rankings, reliability bins, follower and history groups and monthly estimates. A screen pass allows further testing. See [final selection](selection.md) for what advanced.

* L and A use the local quantile baseline. R and D use the refitted D9 research draft model. U uses its corresponding day-one model. C uses the separate 200K panel with its own refitted comparator and creator split. The empty control is a self-comparison.
* G and B start from local day-one updates. B splits engagement channels or changes shift and scale. I tests range recalibration against the named model or a five-pair stress test. I_mask compares the same masked research forecasts before and after scaling.
* X measures the value of an extra signal. X_density, X_joint and X_rate compare with A_live. X_smooth and X_match compare with A_live+density. X_refit and X_mix compare with R_live. X_A and X_R start from A_live+density and R_live respectively. X_update starts from U9. P tests portable combinations, with the comparator defined in [portable.py](portable.py).
* K_L and K_R combine local signals on the corresponding reference forecast. K_increment compares with pace alone. K_growth and K_eligible use the local day-one baseline. Other K and F rows use D9, except add rows which compare with R_live.
* Z tests eligible groups, ablations or additions to the locked choices. Z_text compares with pace alone. Z_comparison adds more metadata to the proposed research draft recipe. See [challenge.py](challenge.py).
* The order of execution and feature combinations is in [replay.sh](replay.sh). Each checkpoint stores the candidate predictions locally to make the incremental comparisons reproducible. Only aggregate results belong in the repository.

| Check | Posts / creators | Error % (95%) | Interval % | Brier % | Cover % | Width | Rank pp | Screen |
|---|---:|---:|---:|---:|---:|---:|---:|---|
"""


def render(folder):
    lines = []
    for path in sorted(folder.glob("*_*.json")):
        d = json.loads(path.read_text())
        if "decision" not in d:
            continue
        k = d["candidate"]
        decision = d["decision"]
        verdict = "passes" if decision["qualifies"] else ", ".join(decision["regressions"]) or "below gate"
        rank = f"{d['ranking']['delta_pp']:+.2f}" if "ranking" in d else "—"
        lo, hi = d["ci95"][0]
        a, b, c = d["gain"]
        lines.append(
            f"| `{path.stem}` | {k['n']:,} / {k['accounts']:,} | {a:+.3f} ({lo:+.2f}, {hi:+.2f}) | {b:+.3f} | {c:+.3f} | {100 * k['coverage']:.2f} | {k['width']:.4f} | {rank} | {verdict} |"
        )
    (folder / "rounds.md").write_text(INTRO + "\n".join(lines) + "\n")
    print(len(lines), "logged comparisons")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("folder", type=Path)
    render(args.parse_args().folder)
