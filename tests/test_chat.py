"""Exercise the actual downloads as a notebook and as an extracted CLI."""

import contextlib
import hashlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]
BUILDER = runpy.run_path(str(ROOT / "tools/build_skill.py"))
DOWNLOADS = BUILDER["DOWNLOADS"]


class ChatPackages(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.folders = {}
        for host, download in DOWNLOADS.items():
            parent = self.work / f"{host} files"
            BUILDER["verify"](download, BUILDER["payload"](host))
            with zipfile.ZipFile(download) as package:
                self.assertIsNone(package.testzip())
                package.extractall(parent)
            self.folders[host] = parent / "virality-forecaster"

    def call(self, host, *args):
        folder = self.folders[host]
        if host == "chatgpt":
            vf = runpy.run_path(str(folder / "__main__.py"))["run"]
            with contextlib.redirect_stdout(io.StringIO()) as out:
                vf(*args)
            return out.getvalue()
        return subprocess.check_output(
            [sys.executable, "-B", "-E", str(folder), *map(str, args)],
            cwd=self.work, text=True,
        )

    def test_only_chatgpt_interface_differs(self):
        with zipfile.ZipFile(DOWNLOADS["chatgpt"]) as gpt, zipfile.ZipFile(DOWNLOADS["claude"]) as claude:
            prefix = "virality-forecaster/"
            meta = prefix + "agents/openai.yaml"
            self.assertEqual(set(gpt.namelist()), set(claude.namelist()) | {meta})
            self.assertIn(b"$virality-forecaster", gpt.read(meta))
            self.assertEqual([x for x in gpt.namelist() if x.endswith("SKILL.md")], [prefix + "SKILL.md"])
            for name in claude.namelist():
                self.assertTrue(name.startswith(prefix))
                self.assertEqual(gpt.read(name), claude.read(name))
            for file in ("creator_history.csv", "judge_sample.json", "creator_template.csv"):
                self.assertEqual(gpt.read(prefix + "assets/" + file), (ROOT / "examples" / file).read_bytes())

    def test_install_links_and_checksums(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        evidence = (ROOT / "benchmarks/investigation/README.md").read_text(encoding="utf-8")
        for host, archive in DOWNLOADS.items():
            name = archive.relative_to(ROOT).as_posix()
            self.assertIn(f"/main/{name}", readme)
            self.assertIn(hashlib.sha256(archive.read_bytes()).hexdigest(), evidence)
        for folder in (".claude-plugin", ".agents/plugins"):
            market = json.loads((ROOT / folder / "marketplace.json").read_text(encoding="utf-8"))
            self.assertEqual(market["plugins"][0]["name"], "virality-forecaster")

    def test_isolated_demo(self):
        for host, folder in self.folders.items():
            with self.subTest(host=host):
                result = self.call(host, "demo")
                self.assertIn("Fictional coffee account", result)
                self.assertIn("31%   (base rate 28%)", result)
                self.assertIn("3,600 to 18,000 views, median 7,000", result)
                self.assertFalse(any(folder.rglob("profile.json")))
                self.assertFalse(any(folder.rglob("predictions.jsonl")))
        self.assertFalse((self.work / "virality-data").exists())

    def test_notebook_restores_state_on_bad_input(self):
        before = sys.path, sys.argv, sys.modules.get("recent")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.call("chatgpt", "forecast", "--missing-argument")
        for a, b in zip(before, (sys.path, sys.argv, sys.modules.get("recent"))):
            self.assertIs(a, b)
        self.assertIn("FORECAST", self.call("chatgpt", "demo"))

    def test_continue_in_another_app(self):
        # Use the same judgment for both runs. Model-generated judgments may vary.
        outcomes = []
        for start, finish in (("chatgpt", "claude"), ("claude", "chatgpt")):
            assets = self.folders[start] / "assets"
            initial = self.work / f"{start} account"
            restored = self.work / f"continued in {finish}"
            private = self.work / f"{start} export.zip"
            self.call(start, "profile", "--data", initial, "--platform", "tiktok",
                      "--history", assets / "creator_history.csv")
            self.call(start, "forecast", "--data", initial, "--judge", assets / "judge_sample.json",
                      "--goal", "10K")
            self.call(start, "export", "--data", initial, "--out", private)
            with zipfile.ZipFile(private) as z:
                self.assertFalse(any(x.endswith((".py", "SKILL.md")) for x in z.namelist()))
            self.call(finish, "import", "--data", restored, "--zip", private)
            log = restored / "predictions.jsonl"
            self.assertEqual(log.read_bytes(), (initial / log.name).read_bytes())
            key = ("--data", restored, "--video-id", "draft-moka-pot-myth")
            self.call(finish, "snapshot", *key, "--age-min", 1440, "--views", 6300,
                      "--views-day0", 2400, "--likes", 390, "--comments", 18, "--shares", 52, "--saves", 33)
            self.assertIn("P(reaches 10,000 views or more)", self.call(finish, "nowcast", *key))
            rows = [json.loads(row) for row in log.read_text().splitlines()]
            self.assertEqual([row["kind_of_forecast"] for row in rows], ["prepost", "nowcast"])
            self.assertTrue(all("views_ge_10000" in row["p"] for row in rows))
            outcomes.append([(row["quantiles"], row["p"]) for row in rows])
            self.assertIn("2 forecast(s) scored", self.call(finish, "resolve", *key, "--views", 9450))
            self.assertIn("1 resolved pre-post forecasts", self.call(finish, "scoreboard", "--data", restored))
        self.assertEqual(outcomes[0], outcomes[1])


if __name__ == "__main__":
    unittest.main()
