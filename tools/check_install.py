"""Smoke-test isolated ChatGPT and Claude downloads using fictional input only."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import csv
import subprocess
import sys
import tempfile
import zipfile
from build_skill import DOWNLOADS, payload, verify


def check(work, host):
    download = DOWNLOADS[host]
    verify(download, payload(host))
    with zipfile.ZipFile(download) as archive:
        assert archive.testzip() is None
        archive.extractall(work)
    code = work / "virality-forecaster" / "scripts"
    data = work / "account"
    examples = work / "virality-forecaster" / "assets"

    def run(command, *args):
        return subprocess.run(
            [sys.executable, "-E", str(code / "vforecast.py"), command, "--data", str(data), *args],
            cwd=work,
            check=True,
            stdout=subprocess.PIPE,
            text=True,
        ).stdout

    with (examples / "creator_history.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    today = datetime.now(timezone.utc).date()
    for age in (5, 4, 3):
        rows.append(
            dict(
                video_id=f"pending{age}",
                posted_at=(today - timedelta(days=age)).isoformat(),
                duration_s=20,
                caption="test coffee",
                views_24h=4400,
                views_day0=2000,
            )
        )
    history = work / "import.csv"
    with history.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    run("profile", "--history", str(history), "--platform", "tiktok")
    run(
        "snapshot",
        "--video-id",
        "newpost",
        "--age-min",
        "1440",
        "--views",
        "4300",
        "--views-day0",
        "3000",
        "--likes",
        "85",
        "--comments",
        "4",
        "--shares",
        "22",
        "--saves",
        "10",
    )
    params = code / "research_trees.json"
    off = work / params.name
    params.rename(off)
    for name in ("local", "local05", "research", "research05"):
        if name == "research":
            off.rename(params)
        draft = run(
            "forecast",
            "--judge",
            str(examples / "judge_sample.json"),
            "--goal",
            "10K",
            "--no-log",
            "--model",
            name,
        )
        assert f"creator model: {name}," in draft, draft
        assert ("Recent pace from 3 earlier posts" in draft) == (name in ("local", "research")), draft
        assert "DRAFT REPLAY" in run("backtest-drafts", "--model", name)
        assert "interval score" in run("backtest-nowcast", "--age-min", "1440", "--model", name)
        update = run("nowcast", "--video-id", "newpost", "--model", name)
        assert "final views (80% range)" in update, update
        assert ("Account growth from" in update) == (name == "local"), update
        assert ("noncommercial research model U9" in update) == name.startswith("research"), update
        print(host, name, "passed profile, draft, update and both replays")


if __name__ == "__main__":
    for host in DOWNLOADS:
        with tempfile.TemporaryDirectory() as work:
            check(Path(work), host)
