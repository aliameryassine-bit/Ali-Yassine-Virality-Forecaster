"""Mechanics and routing only. Synthetic examples are never accuracy evidence."""

from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import patch
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/virality-forecaster/scripts"))
import forecast_models as fm
import recent
import vforecast as vf


class EarlierPosts(unittest.TestCase):
    def setUp(self):
        self.ref = [(day, str(day), 4, 9) for day in [80, 81, 92]]
        self.active = self.ref + [
            (93, "a", 5, 99),
            (98, "b", 6, 999),
            (99, "c", 7, 99999),
            (100, "d", 9, 99999),
        ]
        today = datetime(2026, 1, 1)
        self.today = today
        self.series = [
            (today - timedelta(days=30 - i), str(i), vf.creator.describe(10, "hi"), 3 + i / 40)
            for i in range(12)
        ]

    def test_calendar_boundaries(self):
        f = recent.recent_features(self.active, 100, 2)
        self.assertEqual(len(f), 18)
        self.assertEqual(f[0], 2)
        self.assertAlmostEqual(f[1], 1.5)
        self.assertEqual(f[7], 3)
        self.assertEqual(f[13], 2)
        altered = self.active[:-2] + [(99, "c", 7, 1), (100, "d", 1, 1), (103, "f", 0, 0)]
        np.testing.assert_equal(f, recent.recent_features(altered, 100, 2))
        self.assertEqual(recent.recent_features(self.active[1:], 100, 2)[0], 0)

    def test_account_slope_both_directions(self):
        data = np.array([fm.padded([[2 + i * 0.05, 15, 0, 0, 15, i + 1] for i in range(10)])])
        current = np.array([[15, 0, 0, 50]])
        self.assertGreater(recent.account_text(data, current)[0], 0)
        data[:, :, 0] *= -1
        self.assertLess(recent.account_text(data, current)[0], 0)
        self.assertEqual(recent.account_text(data, np.array([[15, 0, 0, 0]]))[0], 0)
        data[:, -10, :] = np.nan
        self.assertEqual(recent.account_text(data, current)[0], 0)
        self.assertEqual(vf.creator.describe(10, "One one", "TWO", transcript="three").display_words, 2)

    def test_history_does_not_read_finals(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "history.csv"
            f.write_text(
                "video_id,posted_at,duration_s,views,views_24h,views_day0,is_ads\n"
                "a,2025-01-02,20,,75,23,0\nb,2025-01-01,18,44,41,21,1\n"
                "c,2025-01-03,61,55,50,5,0\n"
            )
            before = vf.pace_history(f.parent)
            self.assertEqual([x[1:] for x in before], [("a", 23, 75)])
            f.write_text(f.read_text().replace("20,,75", "20,500,75"))
            self.assertEqual(vf.pace_history(f.parent), before)

    def test_old_fallback_and_research_isolation(self):
        def curve(method, history=(), count=12):
            return vf.draft_curve(self.series[:count], vf.creator.describe(12), self.today, method, history)

        entries = [(self.today.toordinal() + d - 100, v, a, b) for d, v, a, b in self.active]
        with (
            patch.object(fm, "parameters", side_effect=AssertionError),
            patch.object(recent, "research_fit", side_effect=AssertionError),
        ):
            self.assertEqual(curve("local"), curve("local05", entries))
            self.assertGreater(curve("local", entries)[1], curve("local05")[1])
            self.assertIsNone(curve("local", entries, 2))
            self.assertIsNone(curve("legacy", entries))
        self.assertEqual(curve("research"), curve("research05", entries))
        prob = curve("research", entries)
        self.assertTrue(np.all(np.diff(prob) > 0))
        self.assertNotEqual(prob, curve("research05"))


class DayOne(unittest.TestCase):
    def setUp(self):
        self.profile = dict(platform="tiktok", window=10, min_age_days=7)
        self.pairs = [(100 + i, 150 + i * 3) for i in range(12)]
        self.snaps = [
            dict(video_id=str(i), age_min=1440, views=100 + i, likes=5 + i, comments=i, shares=1, saves=0)
            for i in range(13)
        ]
        self.samples = vf.panel_inputs(self.snaps, self.profile, 1440, "local", "day0")
        actual = {str(i): p[1] for i, p in enumerate(self.pairs)}
        self.history = [vf.completed_input(self.samples, k, actual) for k in actual]

    def model(self, method="local", prior=None):
        obj = vf.Nowcast(self.pairs, 112, 1440, self.profile, prior)
        return vf.attach_curve(obj, self.samples, "12", self.history, method)

    def test_eligibility(self):
        for ch in [dict(platform="reels"), dict(platform="shorts"), dict(paid=True), dict(min_age_days=14)]:
            self.assertFalse(vf.panel_inputs(self.snaps, {**self.profile, **ch}, 1440, "local", "day0"))
        for method, age, first in [
            ("local", 180, "day0"),
            ("local", 1440, "1h"),
            ("legacy", 1440, "day0"),
            ("local05", 1440, "day0"),
        ]:
            self.assertFalse(vf.panel_inputs(self.snaps, self.profile, age, method, first))
        self.assertIsNone(self.model(prior={"quantiles": {"p10": 60, "p50": 200, "p90": 400}}).panel)
        self.assertIsNone(self.model("local05").panel)
        self.assertIsNone(self.model("legacy").panel)
        self.history = self.history[:9]
        self.assertIsNone(self.model().panel)

    def test_missing_versus_zero_and_probability(self):
        with patch.object(fm, "parameters", side_effect=AssertionError):
            now = self.model()
            self.assertEqual(now.panel_mode, "account")
            self.assertEqual(now.probability(112), 1)
            self.assertGreaterEqual(now.probability(130), now.probability(180))
            self.assertTrue(np.all(np.diff([112, *now.quantiles().values()]) >= 0))
            self.samples["12"][-1] = np.nan
            self.assertIsNone(self.model().panel)
            self.samples["12"][-1] = 0.0
            for row in self.history[:-4]:
                row[-1] = np.nan
            self.assertIsNone(self.model().panel)

    def test_later_results_do_not_change_today(self):
        snaps = self.snaps + [dict(self.snaps[0], video_id=str(i)) for i in range(13, 21)]
        rows = [
            dict(
                video_id=str(i),
                posted_at=(datetime(2025, 1, 1) + timedelta(days=i)).isoformat(),
                views=200 + i * 4,
            )
            for i in range(21)
        ]

        def replay():
            return {k: v for k, v, _ in vf.replay_nowcasts(rows, snaps, self.profile, 1440)}

        first = replay()["18"]
        self.assertEqual(first.panel_mode, "account")
        rows[12]["views"] = 2000000
        rows[18]["views"] = 800000
        snaps[12]["likes"] = 500
        self.assertEqual(first.quantiles(), replay()["18"].quantiles())
