"""Cross-check exported forecasts against chronological calls on public development accounts."""

from pathlib import Path
import argparse
from datetime import datetime
import math
import numpy as np
from run import selection
from reference import get_account
from signals import cohort, charts, extras, reduced, verify
import recent
import vforecast as vf
import forecast_models as fm
from finalists import fields


def compare(root):
    verify(root)
    boards = charts(root)
    n = nd = nu = live = 0
    for account in cohort(root, "development"):
        if len(account[1]) < 35 or len(account[1]) > 220:
            continue
        aid, posts, followers, key = reduced(account)
        raw, _ = get_account((aid, posts, followers, key))
        data = selection(raw, 0)
        updates = selection(raw, 1)
        if not len(data) or not len(updates):
            continue
        meta = extras([account], boards, "development")
        extra = fields({k[2:]: v for k, v in meta.items() if k.startswith("d_")}, "trajectory")
        series = []
        rows = []
        snaps = []
        entries = []
        for t, vid, sec, txt, over, sound, zero, x, y, _ in posts:
            when = datetime.fromordinal(t)
            entries.append((t, vid, zero[0] if zero else None, x[0] if x else None))
            if y:
                series.append((when, vid, vf.creator.describe(sec, txt, over, sound), math.log10(y[0] + 1)))
                rows.append(dict(posted_at=when.isoformat(), video_id=vid, views=y[0]))
            if x:
                snaps.append(
                    dict(
                        video_id=vid,
                        age_min=1440,
                        views=x[0],
                        views_day0=zero[0] if zero else None,
                        likes=x[1],
                        shares=x[2],
                        comments=x[3],
                        saves=x[4],
                    )
                )
        for method in ("local", "research"):
            measured = []
            pace = []
            for when, vid, f, _ in series:
                if when < datetime(2024, 10, 1):
                    continue
                earlier = [z for z in series if z[0].toordinal() + 7 < when.toordinal()]
                q = vf.draft_curve(earlier, f, when, method, entries)
                if q is None:
                    continue
                center = np.median([z[3] for z in earlier[-10:]])
                pace.append(recent.recent_features(entries, when.toordinal(), center))
                measured.append(q)
            np.testing.assert_allclose(extra, pace, rtol=0, atol=1.0e-11, equal_nan=True)
            h, x = data["past"], data["current"]
            q = fm.predict(h, x, "local" if method == "local" else "D9")
            np.testing.assert_allclose(measured, recent.draft(h, x, method, q, extra), rtol=0, atol=1.0e-11)
        idx = {r[1]: r[0] for r in posts}
        profile = dict(platform="tiktok", window=10, min_age_days=7)
        cur = [
            model
            for v, model, y in vf.replay_nowcasts(rows, snaps, profile, 1440, method="local")
            if idx[v] >= datetime(2024, 10, 1).toordinal()
        ]
        h, x = updates["past"], updates["current"]
        ix = recent.eligible_updates(h, x)
        knots = recent.update(h[ix], x[ix], updates["old"][ix, :3])
        actual = [item for item in cur if item.panel]
        if len(knots):
            np.testing.assert_allclose(
                knots, [[m.panel.low, m.panel.mid, m.panel.high] for m in actual], rtol=0, atol=1.0e-11
            )
        n += 1
        nd += len(data)
        nu += len(actual)
        live += int((extra[:, 0] > 0).sum())
        if n >= 25:
            break
    print(n, nd, nu, live, "creators, drafts, fitted updates and draft pace cases matched")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("data", type=Path)
    compare(args.parse_args().data)
