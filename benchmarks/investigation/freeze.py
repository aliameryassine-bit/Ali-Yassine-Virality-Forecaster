"""Refuse to evaluate a different recipe on the reserved accounts."""

import hashlib
import sys
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCK = HERE / "lock.json"


def manifest():
    package = ROOT / "skills/virality-forecaster/scripts"
    paths = [
        *package.glob("*.py"),
        package / "research_trees.json",
        *(ROOT / "benchmarks/cycle").glob("*.py"),
        *HERE.glob("*.py"),
        HERE / "protocol.md",
        HERE / "selection.md",
        HERE / "replay.sh",
        ROOT / "tools/prepare_cycle.py",
        ROOT / "tests/test_recent.py",
    ]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def verify_lock():
    expected = json.loads(LOCK.read_text())
    actual = manifest()
    if expected != actual:
        raise ValueError(
            "Different locked files: "
            + str([k for k in set(expected) | set(actual) if expected.get(k) != actual.get(k)])
        )


if __name__ == "__main__":
    if sys.argv[1:] != ["--create"]:
        verify_lock()
    else:
        with LOCK.open("x") as f:
            json.dump(manifest(), f, indent=2, sort_keys=True)
            f.write("\n")
    print("Checked frozen forecast, data reconstruction, tests and decision rules")
