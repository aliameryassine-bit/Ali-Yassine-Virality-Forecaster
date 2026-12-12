# Contributing to Virality Forecaster

Small, reproducible examples make it easier to review changes. Use [fictional data](examples/README.md) in public reports. Remove account IDs, private captions, file paths, access tokens, screenshots of analytics and unpublished video.

## Development setup

The tested Python runtimes are 3.9 and 3.12. Install FFmpeg with `ffprobe` for video checks, then run these commands from the repository root.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install numpy pillow
python3 -m unittest discover -s tests -v
python3 tests/run_tests.py
python3 skills/virality-forecaster/scripts/vforecast.py selftest
```

The tests use synthetic examples to check software behavior. Forecast accuracy needs evaluation on real outcomes.

## Changing the skill

Keep the command-line forecast independent of research-only packages. If you change a bundled file, rebuild both downloads and verify them from isolated folders.

```sh
python3 tools/build_skill.py
python3 tools/build_skill.py --check
python3 tools/check_install.py
```

The ChatGPT ZIP includes `agents/openai.yaml`. All other files are identical across downloads. The builder copies the fictional inputs and blank CSV from `examples/` into each package. Keep its file list explicit.

The installation check exercises the default model with the optional research parameters removed. It restores them for independent research-mode checks. Keep the skill name, plugin metadata and install instructions consistent. Run `python3 tests/test_chat.py` to test both transfer directions and the notebook launcher. Commit both verified archives with their sources.

## Proposing a forecast change

1. Define the platform, posting conditions, observation cutoff, target and minimum worthwhile gain before fitting.
2. Use the same posts and forecast times for each comparator. Test against the creator's recent median and the relevant account model. Exclude future engagement and duplicate IDs.
3. Fit on earlier observations and test on later ones. Keep a separate group of creators for final evaluation when feasible. Report missing observations and abstentions.
4. Include post and creator counts, uncertainty, interval coverage and width, probability calibration and subgroup results. Keep pre-publication and post-publication forecasts separate.
5. Document which data and parameters are permitted for the intended use. Keep restricted fits out of the default calculation.

See the [benchmark protocol](benchmarks/investigation/protocol.md). Preserve the frozen study records. A changed estimator needs its own evaluation. Replaying a known sample checks reproducibility only.

## Pull requests

Explain the decision the change helps a creator make, list the checks you ran, and include a minimal example. For a bug, state the expected and observed behavior, platform, Python version and command. For documentation improvements, run the example you changed and verify its links.
