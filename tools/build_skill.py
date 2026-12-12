#!/usr/bin/env python3
"""Build the Claude download, or verify its exact contents against the source."""
import argparse
import ast
import json
from pathlib import Path
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/virality-forecaster"
DOWNLOAD = ROOT / "downloads/ali-yassine-virality-forecaster-claude-skill.zip"


def payload():
    files = [SKILL / "SKILL.md", *sorted(SKILL.glob("references/*.md")), *sorted(SKILL.glob("scripts/*.py")),
             SKILL / "scripts/research_trees.json"]
    contents = {p.relative_to(SKILL.parent).as_posix(): p.read_bytes() for p in files}
    contents["virality-forecaster/LICENSE"] = (ROOT / "LICENSE").read_bytes()
    manifest = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    script = ast.parse(contents["virality-forecaster/scripts/vforecast.py"])
    version = next(ast.literal_eval(n.value) for n in script.body if isinstance(n, ast.Assign)
                   and any(getattr(t, "id", None) == "VERSION" for t in n.targets))
    if manifest["version"] != version or manifest["name"] != SKILL.name:
        raise SystemExit("Plugin name or version disagrees with the source.")
    if not contents["virality-forecaster/SKILL.md"].startswith(b"---\nname: virality-forecaster\ndescription: "):
        raise SystemExit("Check the skill name and description in SKILL.md.")
    return contents


def verify(path, files):
    with zipfile.ZipFile(path) as archive:
        if sorted(archive.namelist()) != sorted(files) or any(archive.read(k) != v for k, v in files.items()):
            raise SystemExit("Download differs from source. Run python tools/build_skill.py and commit the download.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check the existing download without rebuilding")
    args = parser.parse_args()
    files = payload()
    if not args.check:
        DOWNLOAD.parent.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=DOWNLOAD.parent) as tmp:
            built = Path(tmp) / DOWNLOAD.name
            with zipfile.ZipFile(built, "w") as archive:
                for name, data in files.items():
                    info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
                    info.create_system = 3
                    info.external_attr = 0o100644 << 16
                    archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            verify(built, files)
            built.replace(DOWNLOAD)
    verify(DOWNLOAD, files)
    print(f"Verified {len(files)} source files in {DOWNLOAD.name}")


if __name__ == "__main__":
    main()
