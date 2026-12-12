"""Chronological and end-to-end checks for the account-local models."""
import contextlib
import datetime as dt
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/virality-forecaster/scripts"
sys.path.insert(0, str(SCRIPTS))
import creator_model as cm  # noqa: E402
import vforecast as vf  # noqa: E402


class CreatorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = self.root / "creator"
        self.judge = ROOT / "examples/judge_sample.json"

    def run_cli(self, command, *args):
        buf = io.StringIO()
        argv = ["vf", command, "--data", str(self.data)] + list(map(str, args))
        with patch.object(sys, "argv", argv), contextlib.redirect_stdout(buf):
            vf.main()
        return buf.getvalue()

    def load(self, platform="tiktok"):
        self.run_cli("profile", "--platform", platform, "--history", ROOT / "examples/creator_history.csv")

    def forecast(self, *args):
        path = self.root / "preview.json"
        self.run_cli("forecast", "--judge", self.judge, "--goal", "10K", "--no-log", "--out", path, *args)
        return vf.read_json(path)

    def test_feature_evidence_and_gates(self):
        f = cm.describe(21, "coffee", media={"visual": [0.] * 56, "audio": [.2] * 8})
        other = cm.describe(21, "coffee", media={"visual": [1.] * 56, "audio": [.9] * 8})
        past = [(str(i), other if i < 10 else f, 3.0 if i < 10 else 4.0) for i in range(20)]
        basic = cm.estimate(past, f)
        extra = cm.estimate(past, f, media=True)
        self.assertGreater(extra["shift"], basic["shift"])
        self.assertIn("audio", extra["matches"][0]["signals"])
        self.assertIsNone(cm.estimate(past[:9], f))
        self.assertIsNone(cm.estimate(past, cm.describe(61)))
        for losses, method in [([], "similar"), ([(.4, .3, .2)] * 14, "similar"),
                               ([(.4, .3, .2)] * 15, "multimedia"), ([(.2, .4, .5)] * 30, "baseline")]:
            result = vf.select_draft(past, f, losses)
            self.assertEqual(result["method"], method)
            if method == "baseline":
                self.assertEqual(result["shift"], 0)

    def test_historical_replay_cannot_see_same_day_or_future(self):
        start = dt.datetime(2025, 1, 1)
        rows = [(start + dt.timedelta(days=i), str(i), cm.describe(15, str(i % 3)), i / 100 + 2)
                for i in range(60)]
        cases = list(vf.replay_drafts(rows))
        self.assertEqual(cases[0][:2], (17, 10))
        self.assertEqual(cases[-1][2]["n_replayed"], 30)
        replacement = [(*r[:2], cm.describe(50, "changed"), 9) for r in rows[10:17]]
        revised = list(vf.replay_drafts(rows[:10] + replacement + rows[17:]))
        self.assertEqual(cases[0][2], revised[0][2])
        self.assertEqual(cases[0][-1], revised[0][-1])

    def test_replay_and_preview_leave_account_unchanged(self):
        self.load()
        before = {p: p.read_bytes() for p in self.data.glob("*") if p.is_file()}
        self.assertIn("29 eligible", self.run_cli("backtest-drafts"))
        record = self.forecast()
        old = self.forecast("--no-creator")
        self.assertEqual(record["median_without_adjustment"], old["quantiles"]["p50"])
        self.assertEqual(record["base"], old["base"])
        self.assertEqual(record["thresholds"], old["thresholds"])
        self.assertNotEqual(record["p"], old["p"])
        self.assertEqual(len(record["creator_model"]["matches"]), 3)
        self.assertEqual(len(record["creator_model"]["retention"]["percent_by_second"]), 11)
        self.assertEqual(record["creator_model"]["topic_activity"]["latest_10"], 1)
        edited = self.forecast("--edits")
        self.assertEqual(record["p"], edited["p"])
        self.assertTrue(edited["edits"])
        self.assertEqual(before, {p: p.read_bytes() for p in self.data.rglob("*") if p.is_file()})

    def test_incomplete_profiles_use_original_method(self):
        self.run_cli("profile", "--platform", "tiktok", "--views", "100,120,110,180,210")
        self.assertNotIn("creator_model", self.forecast())
        with self.assertRaises(SystemExit):
            self.run_cli("backtest-drafts")
        self.load()
        for platform, lag in [("reels", 7), ("tiktok", 30)]:
            p = vf.read_json(self.data / "profile.json")
            p.update(platform=platform, min_age_days=lag)
            self.assertEqual(vf.draft_history(self.data, p), [])

    def test_retention_uses_a_fixed_cohort_and_common_prefix(self):
        f = cm.describe(20)
        posts = [(str(i), f, 3) for i in range(5)]
        curves = {k: [100, 90, 60, 50] for k, _, _ in posts}
        self.assertIsNone(cm.retention_curve(posts[:-1], f, [1]*4, curves))
        curves["0"] = [100, 80, 60]
        result = cm.retention_curve(posts, f, [1]*5, curves)
        self.assertEqual(result["percent_by_second"], [100, 88, 60])
        self.assertEqual(result["steepest_drop_ending_s"], 2)
        for raw in ["[100,NaN]", "[100,-3]", "bad", "[false,0]", "[110,70]"]:
            with self.assertRaises(SystemExit):
                vf.parse_retention({"retention_pct": raw})

    def test_two_readings_stay_monotone_and_invert(self):
        self.load()
        self.run_cli("snapshot", "--video-id", "test", "--age-min", 1440, "--views", 8000, "--views-day0", 3500)
        self.run_cli("nowcast", "--video-id", "test", "--goal", 10000)
        log = self.data / "predictions.jsonl"
        record = vf.read_jsonl(log)[-1]
        self.assertEqual(record["method"], "trajectory")
        self.assertEqual(record["channels"], ["views", "growth"])
        self.assertGreaterEqual(record["quantiles"]["p10"], 8000)
        self.assertIn("similar starts: mean absolute log10 error", self.run_cli("backtest-nowcast"))
        self.run_cli("nowcast", "--video-id", "test", "--growth-start", "off")
        self.assertEqual(len(vf.read_jsonl(log)), 1)
        self.assertEqual(vf.read_jsonl(log)[0]["method"], "local_growth")
        pairs = [(120+i, 170+i*9) for i in range(35)]
        model = vf.Nowcast(pairs, 150, 1440, {"platform": "tiktok"})
        history = [(cm.trajectory(42, a), .01*i) for i, (a, _) in enumerate(pairs)]
        model.use_trajectory(cm.trajectory(40, 150), history)
        levels = [model.log_quantile(i/100) for i in range(1, 100)]
        self.assertEqual(sorted(levels), levels)
        for name, p in (("p10", .1), ("p50", .5), ("p90", .9)):
            self.assertAlmostEqual(model.probability(model.quantiles()[name]), 1-p, places=6)
        self.assertEqual(model.probability(150), 1.0)

    def test_day_zero_is_distinct_from_hourly_and_missing_rates_are_not_zero(self):
        snaps = [dict(video_id="v", age_min=60, views=10),
                 dict(video_id="v", age_min=1440, views=40, views_day0=20, likes=0)]
        a = vf.growth_inputs(snaps)["v"]
        self.assertNotEqual(a, vf.growth_inputs(snaps, "60")["v"])
        self.assertFalse(vf.growth_inputs(snaps, "180"))
        self.assertIsNotNone(a[2])
        self.assertIsNone(a[3])
        self.assertIsNone(cm.trajectory(50, 40))
        for age, day0 in [(60, 2), (1440, 100)]:
            with self.assertRaises(SystemExit):
                self.run_cli("snapshot", "--age-min", age, "--views", 33, "--views-day0", day0, "--video-id", "v")

    def test_resolve_recalibrates_once_per_post_and_preserves_input(self):
        self.load()
        for i in range(5):
            ident = f"draft{i}"
            j = vf.read_json(self.judge)
            j["subscores"]["hold"] = i+2
            j["video_id"] = ident
            vf.write_json(self.root / "judge.json", j)
            self.run_cli("forecast", "--judge", self.root / "judge.json")
            self.run_cli("resolve", "--video-id", ident, "--views", (i+1)*2000, "--posted-at", f"2025-07-{i+1:02}")
        self.run_cli("resolve", "--video-id", "draft4", "--views", 10001)
        cal = vf.read_json(self.data / "calibration.json")
        self.assertEqual(cal["targets"]["views"]["live"]["n"], 5)
        self.assertIn("combined forecast", self.run_cli("scoreboard"))
        self.assertEqual(vf.read_csv(self.data / "history.csv")[0][-1]["caption"], j["caption"])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs FFmpeg")
    def test_index_directory_and_feature_compatibility(self):
        folder = self.root / "clips"
        folder.mkdir()
        dst = self.data / "analysis"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=120x180:r=16:d=3",
                        "-f", "lavfi", "-i", "sine=frequency=440:duration=3", "-c:v", "mpeg4",
                        str(folder / "clip.mp4")], check=True)
        script = str(SCRIPTS / "analyze_video.py")
        cmd = [sys.executable, script, "--index-dir", str(folder), "--out", str(dst)]
        subprocess.run(cmd, check=True, capture_output=True)
        out = vf.read_json(dst / "clip/features.json")
        self.assertEqual(len(out["per_second"]), 3)
        self.assertEqual(len(out["visual"]), 56)
        self.assertEqual(len(out["audio"]), 8)
        feature = vf.draft_features(self.data, "clip", {})
        self.assertEqual(feature.duration, 3)
        self.assertTrue(feature.visual and feature.audio)
        self.assertFalse((dst / "clip/frames").exists())
        (folder / "clip.mov").touch()
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
