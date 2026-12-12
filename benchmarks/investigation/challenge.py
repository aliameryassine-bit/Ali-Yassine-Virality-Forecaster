"""Stress the candidate policies, including incremental value beyond the simplest usable shift."""

import argparse
from pathlib import Path
import numpy as np
from run import selection, local, store
from updates import goals, adapted
from trials import estimate
from measure import checkpoint, evaluate
import recent
from finalists import fields


def study(folder):
    source = np.load(folder / "dev.npy", mmap_mode="r")

    def get(label):
        return np.load(folder / (label + ".npy"))

    out = {}
    d = selection(source, 0)
    extra = fields(
        {k[2:]: v for k, v in np.load(folder / "dev_extra.npz").items() if k.startswith("d_")}, "trajectory"
    )
    usable = extra[:, 0] > 0
    base = local(d)
    current = get("K_L_density")
    text = recent.account_text(d["past"], d["current"])
    x = d["current"]
    out["local"] = evaluate(d, base, current)
    q = recent.draft(d["past"], x, "local", base[:, :3], extra)
    np.testing.assert_allclose(estimate(q, goals(d), np.zeros(len(d))), current, atol=1.0e-11, rtol=0)
    ref = get("D9")
    choice = get("F_mix_trajectory")
    out["research"] = evaluate(d, ref, choice)
    for name, b, p in [("local", base, current), ("research", ref, choice)]:
        out[name + "_pace"] = checkpoint(folder, "Z_" + name + "_pace", d[usable], b[usable], p[usable])
        for option in ["personal"] if name == "local" else ["personal", "global"]:
            checkpoint(folder, "Z_" + name + "_" + option, d, p, adapted(d, p, option))
    use = (np.sum(d["past"][:, -30:, 5] > 0, axis=1) >= 5) & (x[:, 3] > 0) & (d["depth"] >= 10)
    out["local_eligible"] = evaluate(d[use | usable], base[use | usable], current[use | usable])
    checkpoint(folder, "Z_text", d[use], get("A_live")[use], current[use])
    for name, offset in [("text", text), ("rate", get("K_R_rate")[:, 1] - get("R_live")[:, 1])]:
        alt = estimate(choice[:, :3] + offset[:, None], goals(d), np.zeros(len(d)))
        checkpoint(folder, "Z_mix_" + name, d, choice, alt)
    checkpoint(folder, "Z_comparison", d, choice, get("K_mix_counters"))
    u = selection(source, 1)
    orig = u["old"]
    update = get("K_growth_narrow")
    ok = recent.eligible_updates(u["past"], u["current"])
    out["update"] = evaluate(u, orig, update)
    out["eligible"] = evaluate(u[ok], orig[ok], update[ok])
    np.testing.assert_allclose(orig[~ok], update[~ok], atol=1.0e-11, rtol=0)
    checkpoint(folder, "Z_update_personal", u, update, adapted(u, update, "personal"))
    store(folder / "development.json", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    study(parser.parse_args().work)
