"""Small, deterministic regression cases for the public commands. No network access."""
import contextlib
import csv
import datetime as dt
import io
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "virality-forecaster" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import vforecast as vf  # noqa: E402


class Commands(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = self.root / "account"
        self.judge = ROOT / "examples" / "judge_sample.json"
        self.output = self.root / "forecast.json"
        self.original = ["--judge", self.judge, "--video-id", "one", "--out", self.output]

    def command(self, name, *args):
        buf = io.StringIO()
        argv = ["vforecast", name, "--data", str(self.data)] + [str(a) for a in args]
        with patch.object(sys, "argv", argv), contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            vf.main()
        return buf.getvalue()

    def profile(self, views="100,100,100,100,100,100"):
        self.command("profile", "--views", views)

    def forecasts(self):
        return vf.read_jsonl(self.data / "predictions.jsonl")

    def test_exact_multiples_and_goal_survive_a_changed_baseline(self):
        self.profile()
        self.command("forecast", *self.original, "--goal", "200", "--multiples", "1.5,2,3")
        p = self.forecasts()[0]
        self.assertEqual(p["p"]["x2"], p["p"]["views_ge_200"])
        self.assertEqual(p["thresholds"]["counts"]["x2"], 200)
        self.profile("1500,1500,1500,1500")
        self.command("resolve", "--video-id", "one", "--views", 200)
        hits = self.forecasts()[0]["actual"]["hits"]
        self.assertTrue(hits["x2"] and hits["views_ge_200"] and hits["x1.5"])
        self.assertFalse(hits["x3"])

    def test_legacy_record_can_be_resolved(self):
        self.profile()
        self.command("forecast", *self.original)
        p = self.forecasts()[0]
        p["thresholds"].pop("counts")
        p.pop("version")
        vf.write_jsonl(self.data / "predictions.jsonl", [p])
        self.command("resolve", "--video-id", "one", "--views", 200)
        self.assertTrue(self.forecasts()[0]["actual"]["hits"]["x2"])

    def test_goal_below_exact_threshold_is_a_miss(self):
        self.profile()
        self.command("forecast", *self.original, "--goal", "10K")
        self.command("resolve", "--video-id", "one", "--views", 9999)
        self.assertFalse(self.forecasts()[0]["actual"]["hits"]["views_ge_10000"])

    def test_no_history_withholds_odds_per_target(self):
        self.profile()
        self.command("forecast", *self.original, "--target", "views,hook_rate")
        views, hook = self.forecasts()
        self.assertIn("x2", views["p"])
        self.assertFalse(hook["p"] or hook["base"] or hook["thresholds"])
        self.assertIsNone(hook["quantiles"]["p50"])
        self.assertEqual(hook["confidence"], "low")

    def test_zero_baseline_omits_multiples(self):
        self.profile("0,0,0,0,0")
        self.command("forecast", *self.original, "--goal", "1K")
        fc = self.forecasts()[0]
        self.assertNotIn("x2", fc["p"])
        self.assertIn("views_ge_1000", fc["p"])

    def test_edits_are_independent_ordered_and_never_logged(self):
        self.command("profile", "--history", ROOT / "examples/history_sample.csv", "--min-age-days", 0)
        self.command("forecast", *self.original, "--goal", "10K", "--edits")
        fc = vf.read_json(self.output)
        self.assertEqual(len(fc["edits"]), 2)
        self.assertGreater(fc["edits"][0]["delta_pp"], fc["edits"][1]["delta_pp"])
        for edit in fc["edits"]:
            self.assertEqual(edit["event"], "views_ge_10000")
            self.command("forecast", *self.original, "--goal", "10K", "--set", f"{edit['moves']}={edit['to']}")
            self.assertEqual(edit["p"], vf.read_json(self.output)["what_if"]["p"][edit["event"]])
        self.assertFalse(self.forecasts())
        self.assertFalse((self.data / "library").exists())

    def test_bad_input_cannot_replace_the_profile(self):
        self.profile()
        path = self.data / "history.csv"
        before = path.read_bytes()
        bad = self.root / "bad.csv"
        for lines in ("id,views\na,1\na,2\nb,3", "platform,views\nreels,9\ntiktok,6\nshorts,8",
                      "views,hook_rate\n8,110%\n9,90%\n12,24%", "id,views\n../bad,3\nb,4\nc,5"):
            with self.subTest(lines=lines), self.assertRaises(SystemExit):
                bad.write_text(lines)
                self.command("profile", "--history", bad)
            self.assertEqual(path.read_bytes(), before)
        for args in (["--views", "2,-1,4,5"], ["--window", "1"], ["--min-age-days", "nan"]):
            with self.subTest(args=args), self.assertRaises(SystemExit):
                self.command("profile", *args)
            self.assertEqual(path.read_bytes(), before)

    def test_invalid_forecasts_do_not_create_entries(self):
        self.profile()
        for args in (["--set", "hold=8"], ["--multiples", "0,2"], ["--goal", "nan"],
                     ["--goal", "2.5"], ["--video-id", "../escape"], ["--goal", "10K", "--target", "likes"]):
            with self.subTest(args=args), self.assertRaises(SystemExit):
                self.command("forecast", *self.original, *args)
        bad = self.root / "judge.json"
        for score in (-1, float("nan"), 9, True):
            with self.subTest(score=score), self.assertRaises(SystemExit):
                vf.write_json(bad, {"subscores": {"hold": score}})
                self.command("forecast", "--judge", bad)
        self.assertFalse(self.forecasts())

    def test_anchor_one_is_first_percentile_and_unsourced_context_is_neutral(self):
        j = vf.read_json(self.judge)
        j["anchor_percentile"] = 1
        j["context"]["sources"] = []
        signal = vf.judge_signal([j], "views")
        self.assertLess(signal["anchor_z"], 0)
        self.assertEqual(signal["context_z"], 0)

    def test_only_earlier_settled_posts_can_shift_the_baseline(self):
        dates = [dt.datetime(2025, 1, d) for d in (1, 2, 8, 9, 18)]
        base, rp = vf.rolling_rp([1, 3, 5, 100, 8], dates=dates, lag_days=7)
        self.assertEqual(base[:4], [None, None, None, 2])
        self.assertEqual(rp[3], 98)
        for size in range(2, 6):
            prefix = vf.rolling_rp([1, 3, 5, 100, 8][:size], dates=dates[:size], lag_days=7)[1]
            self.assertEqual(prefix, rp[:size])
        self.assertEqual(vf.rolling_rp([None, 2, 3, 4])[0], [None, None, None, 2.5])

    def test_later_results_cannot_change_a_past_comparison(self):
        a = vf.rolling_rp([1, 3, 2, 40, 1000])[1]
        b = vf.rolling_rp([1, 3, 2, 1, -3])[1]
        self.assertEqual(a[:3], b[:3])
        self.assertEqual(a[:3], [None, None, 0])

    def test_bidirectional_rank_rejects_malformed_votes(self):
        f = self.root / "pairs.json"
        a = dict(a="A", b="B", winner="A", margin=1)
        b = dict(a="B", b="A", winner="B", margin=1)
        for votes in ([], [a], [a, dict(b, winner="unknown")], [a, dict(b, margin=4)], [a, dict(b, a="A")]):
            vf.write_json(f, {"items": ["A", "B"], "comparisons": votes})
            with self.subTest(votes=votes), self.assertRaises(SystemExit):
                self.command("rank", "--pairs", f)
        vf.write_json(f, {"items": ["A", "B"], "comparisons": [a, b]})
        self.command("rank", "--pairs", f, "--out", self.output)
        rank = vf.read_json(self.output)
        self.assertEqual(rank["inconsistent_pairs"], 1)
        self.assertEqual(rank["verdict"], "toss-up")
        self.assertAlmostEqual(rank["p_top_beats_second"], 0.5)

    def test_correction_is_used_and_preserves_omitted_fields(self):
        self.profile()
        args = ["--video-id", "one", "--age-min", 60]
        self.command("snapshot", *args, "--views", "1.4K", "--shares", 20, "--completion-rate", "30%")
        self.command("snapshot", *args, "--views", "1.5K")
        rows = vf.read_snapshots(self.data)
        self.assertEqual(len(rows), 1)
        self.assertEqual(float(rows[0]["shares"]), 20)
        self.assertEqual(float(rows[0]["completion_rate"]), .3)
        out = self.command("nowcast", "--video-id", "one")
        self.assertIn("1,500 views", out)
        self.assertNotIn("final views (80% range)", out)
        with self.assertRaises(SystemExit):
            self.command("forecast", *self.original)
        self.assertFalse(self.forecasts())

    def test_zero_pace_and_repeat_nowcast_do_not_double_count(self):
        self.profile()
        for i in range(5):
            self.command("snapshot", "--video-id", f"v{i+1:03}", "--views", 0, "--age-min", 60)
        self.command("forecast", *self.original, "--goal", "110")
        self.command("snapshot", "--video-id", "one", "--age-min", 60, "--views", 111)
        for _ in range(2):
            out = self.command("nowcast", "--video-id", "one")
            self.assertIn("median at this age is zero", out)
        self.assertEqual(len(self.forecasts()), 2)
        now = self.forecasts()[-1]
        self.assertEqual(now["p"]["views_ge_110"], 1)
        self.assertGreaterEqual(now["quantiles"]["p10"], 111)
        self.command("resolve", "--video-id", "one", "--views", 200)
        now = self.forecasts()[-1]
        self.assertTrue(now["actual"]["hits"]["x2"])
        self.assertIn("60 min: n=1", self.command("scoreboard"))
        with self.assertRaises(SystemExit):
            self.command("nowcast", "--video-id", "one")

    def test_nowcast_day_one_is_scoped_and_inverts_the_reported_quantiles(self):
        pairs = [(100 + i, 130 + 5 * i) for i in range(50)]
        cfg = {"platform": "Tik Tok", "min_age_days": 7}
        model = vf.Nowcast(pairs, 100, 1440, cfg)
        self.assertEqual(len(model.growth), 25)
        self.assertEqual(model.probability(100), 1.0)
        for key, p in (("p10", .1), ("p50", .5), ("p90", .9)):
            self.assertAlmostEqual(model.probability(model.quantiles()[key]), 1 - p, places=6)
        for age, n, platform, lag in [(60, 50, "tiktok", 7), (1440, 9, "tiktok", 7),
                                      (1440, 50, "reels", 7), (1440, 50, "tiktok", 30)]:
            old = vf.Nowcast(pairs[:n], 100, age, dict(platform=platform, min_age_days=lag))
            self.assertFalse(old.growth)
            self.assertEqual(old.log_quantile(.5), old.log_quantile(.5, regression_only=True))

    def test_equal_early_counts_never_break_ties_by_row_order(self):
        pairs = [(0, i) for i in range(45)]
        a, b = [vf.Nowcast(items, 0, 1440, {"platform": "tiktok"}) for items in (pairs, pairs[::-1])]
        self.assertEqual(len(a.growth), 45)
        for p in (0.01, .1, .5, .9, .99):
            self.assertAlmostEqual(a.log_quantile(p), b.log_quantile(p))
        flat = vf.Nowcast([(100, 100)] * 15, 100, 1440, {"platform": "tiktok"})
        self.assertGreaterEqual(flat.quantiles()["p10"], 100)
        self.assertEqual(flat.probability(100), 1)
        self.assertLess(flat.probability(101), .5)

    def test_replay_never_uses_unsettled_or_future_results(self):
        start = dt.date(2020, 1, 1)
        rows = [dict(video_id=str(i), views=100+i, posted_at=str(start + dt.timedelta(days=i))) for i in range(21)]
        snaps = [dict(video_id=str(i), views=30+i, age_min=1440) for i in range(21)]
        profile = {"min_age_days": 7, "platform": "tiktok"}

        def run():
            return {vid: model.quantiles() for vid, model, _ in vf.replay_nowcasts(rows[::-1], snaps, profile, 1440)}

        first = run()
        self.assertEqual(list(first), [str(i) for i in range(11, 21)])
        # At day 11 + 1, row 5's result is dated that same day. Exclude it and all later results.
        for r in rows[5:]:
            r["views"] *= 10000
        second = run()
        self.assertEqual(first["11"], second["11"])
        self.assertNotEqual(first["12"], second["12"])

    def test_replay_rejects_bad_ages_and_undated_results(self):
        self.profile()
        for age in ("60", "nan", "-1", "0", "10080"):
            with self.subTest(age=age), self.assertRaises(SystemExit):
                self.command("backtest-nowcast", "--age-min", age)
        dated = [dict(video_id="one", views=100, posted_at="2025-01-02")]
        with self.assertRaises(SystemExit):
            list(vf.replay_nowcasts(dated, [], {"min_age_days": 0}, 1440))

    def test_csv_checkpoints_live_update_and_read_only_replay(self):
        source = self.root / "sample.csv"
        source.write_text("video_id,posted_at,views_24h,views\n" + "".join(
            f"p{i},2024-01-{i+1:02d},1K,{1100 + i * 7}\n" for i in range(22)))
        self.command("profile", "--history", source, "--platform", "tiktok")
        self.command("snapshot", "--video-id", "p0", "--age-min", 1440, "--views", 995)
        rows = vf.read_csv(self.data / "history.csv")[0]
        snaps = vf.read_snapshots(self.data, rows)
        self.assertEqual(len(snaps), 22)
        self.assertEqual(float(next(r for r in snaps if r["video_id"] == "p0")["views"]), 995)
        self.command("forecast", *self.original, "--goal", "1300")
        self.command("snapshot", "--video-id", "one", "--age-min", 1440, "--views", 1200)
        self.command("nowcast", "--video-id", "one")
        now = self.forecasts()[-1]
        self.assertEqual(now["n_comparables"], 22)
        self.assertEqual(now["method"], "local_growth")
        self.assertEqual(now["goal_views"], 1300)
        self.assertGreaterEqual(now["quantiles"]["p10"], 1200)

        def state():
            return {p: p.read_bytes() for p in self.data.rglob("*") if p.is_file()}

        before = state()
        report = self.command("backtest-nowcast")
        self.assertIn("11 posts", report)
        self.assertIn("Similar-start adjustments: 6", report)
        self.assertIn("regression alone", report)
        self.assertEqual(state(), before)
        source.write_text("video_id,posted_at,views_24h,views\na,2024-01-01,-1,1250\n")
        with self.assertRaises(SystemExit):
            self.command("profile", "--history", source)
        self.assertEqual(state(), before)

    def test_training_uses_one_valid_nearest_checkpoint_per_post(self):
        snaps = [dict(video_id=k, age_min=m, views=v) for k, m, v in
                 [("a", 900, 50), ("a", 1440, 84), ("b", 1440, 110), ("c", 30, 8), ("d", 1440, 0)]]
        finals = dict.fromkeys("abcd", 100)
        self.assertEqual(vf.comparable_views(snaps, finals, 1440), {"a": (84, 100), "d": (0, 100)})
        self.assertEqual(vf.comparable_views(snaps, finals, 1100, horizon_days=1), {"a": (50, 100)})

    def test_poor_ranking_warns_and_zero_weight_uses_base_rates(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            vf.score_block(list(range(10)), list(reversed(range(10))), "judge")
        self.assertIn("No clear positive ranking signal", buf.getvalue())
        self.profile(",".join(str(100 + i) for i in range(50)))
        vf.write_json(self.data / "calibration.json", {"targets": {"views": {"backtest": {"r": -.18, "n": 40}}}})
        self.command("forecast", *self.original, "--goal", "140")
        entry = self.forecasts()[0]
        self.assertEqual(entry["confidence"], "low")
        self.assertEqual(entry["r_used"], 0)
        self.assertEqual(entry["p"], entry["base"])
        self.assertIn("zero weight", " ".join(entry["confidence_reasons"]))

    def test_invalid_snapshots_fail_before_write(self):
        for age, views in ((0, 3), (-1, 2), (60, "inf"), (60, -3), (60, "nan")):
            with self.subTest(age=age, views=views), self.assertRaises(SystemExit):
                self.command("snapshot", "--video-id", "one", "--age-min", age, "--views", views)
        self.assertFalse((self.data / "snapshots.csv").exists())

    def test_brier_is_defined_for_no_hits_and_zero_reference_error(self):
        self.profile()
        for i in range(5):
            self.command("forecast", "--judge", self.judge, "--video-id", str(i), "--goal", "1B")
            self.command("resolve", "--video-id", str(i), "--views", 100)
        out = self.command("scoreboard")
        goal_line = next(line for line in out.splitlines() if "1,000,000,000" in line)
        self.assertIn("Brier", goal_line)
        self.assertIn("only one outcome", goal_line)
        self.assertNotIn("nan", out.lower())

    def test_backtest_queue_binds_each_judgment_to_one_history(self):
        f = self.root / "hist.csv"
        with f.open("w", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(["id", "views", "video_path", "external"])
            for i in range(12):
                clip = self.root / f"{i}.mp4"
                clip.touch()
                writer.writerow([i, 10 + i*i, clip, i if i > 2 else ""])
        self.command("profile", "--history", f)
        self.command("backtest-prepare")
        queue = vf.read_json(self.data / "blind/queue.json")
        self.assertEqual(len(queue), 10)
        judgments = self.data / "blind/judgments"
        for i, item in enumerate(queue):
            ident = item["anon_id"]
            vf.write_json(judgments / f"{ident}.json", {"anon_id": ident, "subscores": {"hold": 1 + i % 7}})
        bad = judgments / "duplicate.json"
        shutil.copy(judgments / "b001.json", bad)
        with self.assertRaises(SystemExit):
            self.command("backtest-score")
        bad.unlink()
        out = self.command("backtest-score", "--compare", "external")
        self.assertIn("this skill (matched sample)", out)
        self.assertIn("on the same 7 videos", out)
        self.command("profile", "--window", 3)
        with self.assertRaises(SystemExit):
            self.command("backtest-score", "--apply")
        self.command("backtest-prepare", "--seed", 3)
        self.assertFalse(list(judgments.glob("*.json")))
        self.assertEqual(len(list(self.data.glob("blind-archive-*/judgments/*.json"))), 10)

    def test_stack_uses_only_training_rows_for_each_rank_transform(self):
        rng = np.random.default_rng(42)
        x, y = rng.normal(size=(32, 2)), rng.normal(size=32)
        with patch.object(vf, "normal_scores", wraps=vf.normal_scores) as ranks:
            coef, score = vf.fit_stack(x, y)
        self.assertTrue(math.isfinite(score) and np.isfinite(coef).all())
        fold_sizes = [len(c.args[0]) for c in ranks.call_args_list]
        self.assertEqual(fold_sizes.count(31), 32 * 3)

    def test_export_skips_its_own_archive(self):
        self.profile()
        path = self.data / "export.zip"
        self.command("export", "--out", path)
        with zipfile.ZipFile(path) as archive:
            self.assertEqual(sorted(archive.namelist()), ["account/history.csv", "account/profile.json"])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires ffmpeg")
    def test_untimed_text_and_truncated_ending(self):
        clip = SCRIPTS.parent / "evals/pick-between-two-hooks/files/sample_clip_a.mp4"
        script = self.root / "lines.txt"
        script.write_text("This is an untimed script.")
        result = subprocess.run([sys.executable, str(SCRIPTS / "analyze_video.py"), str(clip), "--out", str(self.root),
                                 "--max-seconds", "3.5", "--transcript-file", str(script)],
                                text=True, capture_output=True, check=True)
        self.assertIn("untimed text excerpt", result.stdout)
        self.assertNotIn("first 3 seconds:", result.stdout)
        self.assertNotIn("Nones", result.stdout)
        analysis = vf.read_json(self.root / "analysis.json")
        self.assertIsNone(analysis["motion"]["loop_similarity"])
        self.assertEqual(analysis["sheets"]["hook_times_s"], [i / 4 for i in range(13)])


if __name__ == "__main__":
    unittest.main()
