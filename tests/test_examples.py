"""Check that the public example, template and chart tell the same story as the CLI."""

import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/virality-forecaster/scripts/vforecast.py"
EXAMPLES = ROOT / "examples"


class CreatorExamples(unittest.TestCase):
    def command(self, folder, name, *args):
        return subprocess.check_output(
            [sys.executable, str(SCRIPT), name, "--data", str(folder), *map(str, args)],
            cwd=ROOT,
            text=True,
        )

    def test_readme_forecast(self):
        with tempfile.TemporaryDirectory() as work:
            output = Path(work) / "forecast.json"
            self.command(
                work, "profile", "--platform", "tiktok", "--history", EXAMPLES / "creator_history.csv"
            )
            report = self.command(
                work,
                "forecast",
                "--judge",
                EXAMPLES / "judge_sample.json",
                "--goal",
                "10K",
                "--no-log",
                "--out",
                output,
            )
            data = json.loads(output.read_text(encoding="utf-8"))
            self.assertFalse((Path(work) / "predictions.jsonl").exists())
            self.assertEqual(data["n_history"], 40)
            self.assertEqual(data["creator_model"]["method"], "local")
            self.assertEqual(data["confidence"], "low")
            self.assertIn("3,600 to 18,000 views, median 7,000", report)
            chance = f"{data['p']['views_ge_10000']:.0%}"
            self.assertEqual(chance, "31%")
            readme = (ROOT / "README.md").read_text(encoding="utf-8")
            self.assertIn(f"**{chance}**", readme)
            chart = ElementTree.parse(ROOT / "docs/forecast.svg")
            self.assertIn(chance, [node.text for node in chart.iter("{http://www.w3.org/2000/svg}text")])

    def test_template_preserves_pending_post(self):
        with tempfile.TemporaryDirectory() as work:
            template = (EXAMPLES / "creator_template.csv").read_text(encoding="utf-8")
            headers = next(csv.reader(template.splitlines()))
            self.assertEqual(len(set(headers)), len(headers))
            pending = dict(
                video_id="pending",
                posted_at="2025-08-01",
                views_24h="550",
                duration_s="12",
                is_boosted="0",
                on_screen_text="Stir once",
            )
            with (EXAMPLES / "creator_history.csv").open(encoding="utf-8") as source:
                history = list(csv.DictReader(source))
            source = Path(work) / "upload.csv"
            with source.open("w", newline="", encoding="utf-8") as f:
                rows = csv.DictWriter(f, fieldnames=headers, extrasaction="ignore")
                rows.writeheader()
                rows.writerows(history)
                rows.writerow(pending)
            self.command(work, "profile", "--platform", "tiktok", "--history", source)
            with (Path(work) / "history.csv").open(encoding="utf-8") as f:
                stored = next(row for row in csv.DictReader(f) if row["video_id"] == "pending")
            self.assertEqual(stored["views_24h"], "550")
            self.assertEqual(stored["views"], "")
            self.assertEqual(stored["is_boosted"], "0")
            self.assertEqual(stored["on_screen_text"], "Stir once")
