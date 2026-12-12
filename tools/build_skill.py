#!/usr/bin/env python3
"""Build both chat downloads or compare all archived files with the checkout."""
import argparse
import ast
import json
from pathlib import Path
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/virality-forecaster"
DOWNLOADS = {
    host: ROOT / f"downloads/ali-yassine-virality-forecaster-{host}-skill.zip"
    for host in ("chatgpt", "claude")
}

# Ship the same engine, instructions and example on both platforms. Keep personal
# analytics, evaluation clips and unrelated files out even if present locally.
SHARED = (
    "SKILL.md",
    "__main__.py",
    "references/data-formats.md",
    "references/evidence.md",
    "references/methodology.md",
    "references/rubric.md",
    "scripts/analyze_video.py",
    "scripts/creator_model.py",
    "scripts/forecast_models.py",
    "scripts/recent.py",
    "scripts/research_trees.json",
    "scripts/vforecast.py",
)
EXAMPLES = ("creator_history.csv", "creator_template.csv", "judge_sample.json")


def payload(host):
    if host not in DOWNLOADS:
        raise ValueError(f"Unknown chat host: {host}")
    files = {name: SKILL / name for name in SHARED}
    files["LICENSE"] = ROOT / "LICENSE"
    for name in EXAMPLES:
        files[f"assets/{name}"] = ROOT / "examples" / name
    if host == "chatgpt":
        files["agents/openai.yaml"] = SKILL / "agents/openai.yaml"
    contents = {f"{SKILL.name}/{name}": path.read_bytes() for name, path in files.items()}

    script = ast.parse(contents["virality-forecaster/scripts/vforecast.py"])
    version = next(ast.literal_eval(n.value) for n in script.body if isinstance(n, ast.Assign)
                   and any(getattr(t, "id", None) == "VERSION" for t in n.targets))
    for path in (ROOT / "plugin.json", ROOT / ".claude-plugin/plugin.json"):
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if manifest["version"] != version or manifest["name"] != SKILL.name:
            raise SystemExit(f"Plugin name or version in {path} disagrees with the source.")
    if not contents["virality-forecaster/SKILL.md"].startswith(b"---\nname: virality-forecaster\ndescription: "):
        raise SystemExit("Check the skill name and description in SKILL.md.")
    return contents


def verify(path, files):
    with zipfile.ZipFile(path) as archive:
        if sorted(archive.namelist()) != sorted(files) or any(archive.read(k) != v for k, v in files.items()):
            raise SystemExit(f"{path.name} differs from source. Run python tools/build_skill.py and commit both downloads.")


def build(path, files):
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        built = Path(tmp) / path.name
        with zipfile.ZipFile(built, "w") as archive:
            for name, data in files.items():
                info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        verify(built, files)
        built.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check both downloads without rebuilding")
    args = parser.parse_args()
    for host, path in DOWNLOADS.items():
        files = payload(host)
        if not args.check:
            build(path, files)
        verify(path, files)
        print(f"Verified {len(files)} source files in {path.name}")


if __name__ == "__main__":
    main()
