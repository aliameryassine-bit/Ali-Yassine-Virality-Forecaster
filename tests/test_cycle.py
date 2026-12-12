import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks/cycle"))
import trials  # noqa: E402


class TrialChecks(unittest.TestCase):
    def test_weight_order_ties_and_missing(self):
        y = np.array([[np.nan, 2, 1, 3], [3, 3, 3, 3]], dtype=float)
        self.assertTrue(np.allclose(trials.quantiles(y, np.ones_like(y)), [[1, 2, 3], [3, 3, 3]]))

    def test_probabilities_and_ranges(self):
        p = trials.estimate(np.array([[1.0, 2.0, 4.0]]), np.array([[1.0, 4.0]]), np.zeros(1))
        self.assertTrue(np.allclose(p, [[1.0, 2.0, 4.0, 0.9, 0.1]]))

    def test_no_outcome_access(self):
        past = np.full((2, 60, 7), np.nan)
        past[:, -6:, :2] = 1
        pred = trials.draft(past, np.ones((2, 7)))
        self.assertTrue(np.all(np.diff(pred, axis=1) > 0))
        self.assertEqual(pred[0, 1], 1)

    def test_tail_transform_keeps_knots(self):
        # The transformation is defined on a full probability scale.
        import math
        from statistics import NormalDist

        normal = NormalDist()
        for p in [0.1, 0.5, 0.9]:
            theta = math.atan(normal.inv_cdf(p) * 1.6377443536962095 / (3**0.5 * normal.inv_cdf(0.9)))
            self.assertAlmostEqual(0.5 + (theta + math.sin(theta) * math.cos(theta)) / math.pi, p)


sys.path.insert(0, str(ROOT / "skills/virality-forecaster/scripts"))
import datetime as dt  # noqa: E402
import math  # noqa: E402

import forecast_models as fm  # noqa: E402
import vforecast as vf  # noqa: E402


class InstalledModels(unittest.TestCase):
    def test_calendar_leakage_and_eligibility(self):
        dates = [dt.datetime(2025, 1, 1) + dt.timedelta(days=i) for i in range(25)]
        rows = [dict(video_id=str(i), posted_at=d.isoformat(), views=200 + i) for i, d in enumerate(dates)]
        snaps = [
            dict(video_id=str(i), age_min=1440, views=150 + i, views_day0=40 + i) for i in range(len(rows))
        ]
        profile = dict(platform="tiktok", window=10, min_age_days=7)

        def replay():
            return {k: v for k, v, _ in vf.replay_nowcasts(rows, snaps, profile, 1440, method="research")}

        before = replay()
        self.assertEqual(before["11"].panel_mode, "U4")
        # At day 11 the day-one checkpoint is date 12. Post 5 settles on date 12.
        rows[5]["views"] = 1000000
        snaps[5]["views"] = 1200
        self.assertEqual(before["11"].quantiles(), replay()["11"].quantiles())
        for update in (
            dict(platform="reels"),
            dict(platform="shorts"),
            dict(min_age_days=14),
            dict(paid=True),
        ):
            self.assertFalse(vf.panel_inputs(snaps, {**profile, **update}, 1440, "research", "day0"))
        for age in (60, 180, 1439, 1441):
            self.assertFalse(vf.panel_inputs(snaps, profile, age, "research", "day0"))
        self.assertFalse(vf.panel_inputs(snaps, profile, 1440, "research", "60"))

    def test_paid_and_organic_must_stay_separate(self):
        with self.assertRaises(SystemExit):
            vf.validate_history([dict(video_id="one", is_ads=1), dict(video_id="two", is_ads=0)], "tiktok")
        self.assertTrue(vf.paid_flag(dict(distribution="boosted")))
        self.assertFalse(vf.paid_flag(dict(is_boosted="no")))

    def test_quantile_probabilities_and_cumulative_floor(self):
        for curve in (fm.Curve([2.0, 3.0, 5.0], shift=0.2), fm.Curve([-3.0, -2.0, -1.0], initial=2.0)):
            for q in (0.1, 0.25, 0.5, 0.75, 0.9):
                self.assertAlmostEqual(curve.above(curve.log_quantile(q)), 1 - q, places=10)
        floored = fm.Curve([-6.0, -5.0, -4.0], initial=2.0)
        self.assertEqual(floored.log_quantile(0.1), 2.0)
        self.assertEqual(floored.probability(99), 1.0)

    def test_sparse_branch_declines_under_three(self):
        now = dt.datetime(2025, 3, 1)
        f = vf.creator.describe(20, "coffee")
        rows = [(now - dt.timedelta(days=i), str(i), f, 3.0) for i in range(20, 0, -1)]
        for method in ("local", "research"):
            self.assertIsNone(vf.draft_curve(rows[:2], f, now, method))
            self.assertIsNone(vf.draft_curve(rows, vf.creator.describe(61), now, method))
            lo, mid, hi = vf.draft_curve(rows[:4], f, now, method)
            self.assertLess(lo, mid)
            self.assertGreater(hi, mid)
        self.assertIsNone(vf.draft_curve(rows, f, now, "legacy"))

    def test_partial_and_absent_channels(self):
        hist = np.full((3, 60, 7), np.nan)
        hist[:, -9:, :] = [3.0, 0.1, 0.3, -1, -2, -2.5, -2.0]
        current = hist[:, -1, :].copy()
        current[:, 1] = np.nan
        current[0, 2:] = np.nan
        current[1, 5] = np.nan
        self.assertEqual(fm.update_modes(hist, current).tolist(), ["U3w", "U4", "U9"])
        for method in ("U3w", "U4", "U9"):
            all_q = fm.predict(hist, current, method)
            self.assertTrue(np.all(np.diff(all_q, axis=1) > 0))
            for i in range(3):
                self.assertTrue(
                    np.allclose(fm.predict(hist[i : i + 1], current[i : i + 1], method)[0], all_q[i])
                )

    def test_draft_fit_and_goals_match_shipping_curve(self):
        now = dt.datetime(2025, 3, 1)
        f = vf.creator.describe(20, "coffee")
        series = [(now - dt.timedelta(days=80 - i), str(i), f, math.log10(100 + i)) for i in range(65)]
        for mode in ("local", "research"):
            knots = vf.draft_curve(series, f, now, mode)
            marg = vf.Marginal([-0.2, -0.1, 0.2, 0.4], "count")
            original = vf.make_forecast(0, 0.25, marg, 2.1, "count", goal=200)
            base = original["base"].copy()
            vf.apply_curve(original, knots, 2.1, marg, 0, 0.25)
            self.assertAlmostEqual(original["p"]["views_ge_200"], fm.Curve(knots).probability(200))
            self.assertEqual(original["base"], base)
            self.assertAlmostEqual(original["quantiles"]["p50"], 10 ** knots[1] - 1)

    def test_draft_past_padding_and_reference(self):
        h = fm.padded([[3.0, 20.0, 0.4, 0.0, 10.0]] * 12)[None, :, :]
        x = np.array([[24.0]])
        old = fm.predict(h, x, "D9")
        h[:, :, 5:] = 99999
        self.assertTrue(np.array_equal(old, fm.predict(h, x, "D9")))
        self.assertTrue(np.allclose(fm.predict(h, x, "local"), trials.draft(h, x, analog=True)))
