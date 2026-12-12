# Ali Yassine Virality Forecaster

Created by Ali Yassine.

Estimate how a TikTok, Instagram Reel, YouTube Short or Snapchat Spotlight post might perform against your own recent results. Compare openings before publishing, update the forecast after posting and check it against the final numbers. For paid ads, compare retention and engagement rates under similar distribution conditions.

**[Download the Claude skill](downloads/ali-yassine-virality-forecaster-claude-skill.zip?raw=true)** · [Try the example](#try-the-example) · [See the method](skills/virality-forecaster/references/methodology.md)

## What would I change before posting?

The sample account has 40 fictional coffee videos. A typical post gets about 7,190 views. The draft has a strong opening, but at 0:09 the viewer spends six seconds watching a demonstration without a new instruction.

| Seven-day outcome | Draft forecast | Account base rate |
|---|---:|---:|
| Reach 10,000 views | 34% | 28% |
| Beat the current baseline | 61% | 53% |
| Reach twice the baseline | 20% | 16% |
| Reach three times the baseline | 9% | 7% |
| Reach ten times the baseline | 0.9% | 0.7% |

The forecast median is **8,600 views** with an 80% interval of **3,300 to 18,000**. Confidence is low because the judge has no scored forecasts on this account. The base rates are smoothed estimates from past results.

The first edit to try is cutting the six-second stretch to two seconds. If that moves the hold score from 4.5 to 5.5, the model increases the chance of hitting 10K by 2.0 percentage points. Improving the first frame from 5.5 to 6 moves it by 1.2 points in a separate scenario. Both estimates depend on the assumed scores. Test one change at a time to measure what works.

## What changed in 0.3.0

- **Better day-one TikTok updates.** For a seven-day forecast with at least ten comparable posts, the update gives more weight to how videos with similar early views grew.
- **Test your own history.** Import first-hour, three-hour or first-day views in one CSV. Replay past updates without changing the saved forecasts or calibration.
- **Check the limits.** The blind comparison flags inconclusive rankings. A creative suggestion can still help you plan an edit when the numbers give no clear winner.

Existing account folders work as they are. Previously issued forecasts keep their original numbers. [See the validation results](benchmarks/README.md) or [try a replay](#test-your-own-day-one-updates).

## Install

**Claude Code**

```
/plugin marketplace add aliameryassine-bit/Ali-Yassine-Virality-Forecaster
/plugin install virality-forecaster@virality-forecaster
```

Or copy `skills/virality-forecaster` into `~/.claude/skills/` (all your projects) or `.claude/skills/` (one project).

**Claude apps (web and desktop)**

1. [Download the Claude-ready skill ZIP](downloads/ali-yassine-virality-forecaster-claude-skill.zip?raw=true). Do not use GitHub’s **Code → Download ZIP**, which contains the full repository.
2. In Claude, go to Customize > Skills, click **+**, then **Create skill** > **Upload a skill**, and upload the skill ZIP without extracting it.

Code execution needs to be on (Settings > Capabilities). See Anthropic’s guide [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

**Requirements**

- Python 3.9 or newer, with `numpy` and `Pillow`
- `ffmpeg` and `ffprobe`
- Optional, to read the spoken words: `pip install sherpa-onnx` (downloads a Whisper model from GitHub on first use) or `pip install faster-whisper` (downloads from Hugging Face)

Use `--transcribe off` for offline video analysis or `--transcript-file` for text you already have.

## Use it

Try a question like one of these.

- "Will this go viral? My last 10 TikToks got 5300, 4100, 12000, 3900, 7200, 6100, 4800, 9100, 5500, 6600 views after a week. Can I reach 10K?" (attach the video)
- "Which of these two hooks should I post?" (attach both)
- "Here's my script for tomorrow's Reel. What will hurt it?"
- "Posted an hour ago, 1.4K views and 22 shares. Is it taking off?"
- "It finished the week at 18,400 views." (scores the forecast)
- "Here are my last 30 videos and their views. How accurate are you, compared with Higgsfield?"

The skill keeps a small data folder per account (`virality-data/`). In temporary sessions it exports a private archive. Bring it back next time to keep your history.

## Try the example

From the repository root, use a fresh sample folder. The sample scores and context are fictional. The example uses all 40 rows as settled history.

```sh
VF=skills/virality-forecaster/scripts/vforecast.py
D=virality-data/example-coffee
python3 "$VF" profile --data "$D" --platform tiktok --history examples/history_sample.csv --min-age-days 0
python3 "$VF" forecast --data "$D" --judge examples/judge_sample.json --goal 10K --no-log
python3 "$VF" forecast --data "$D" --judge examples/judge_sample.json --goal 10K --edits
python3 "$VF" rank --data "$D" --pairs examples/pairs_sample.json
```

For a real account, keep the default seven-day maturity filter unless you have another consistent outcome horizon. Omit `--no-log` to record a real forecast. See [accepted formats and examples](skills/virality-forecaster/references/data-formats.md) for CSV columns, judge files, checkpoints and goals.

## Test your own day-one updates

Start with the [fictional 20-post CSV](examples/checkpoints_sample.csv). For your account, use a fresh folder and replace the sample with dated rows for the same creator. Put cumulative first-day plays in `views_24h` and the seven-day total in `views`.

```sh
VF=skills/virality-forecaster/scripts/vforecast.py
D=virality-data/example-updates
python3 "$VF" profile --data "$D" --platform tiktok --history examples/checkpoints_sample.csv
python3 "$VF" backtest-nowcast --data "$D" --age-min 1440
```

The example has 15 eligible updates. The first five establish history. The report compares errors on the same posts, checks how often the 80% range held and penalizes unnecessarily wide ranges. A replay uses only earlier settled outcomes. It leaves forecasts and calibration untouched.

## How it works

1. **Inspect the video.** `analyze_video.py` samples the opening at quarter-second intervals. It produces a timeline, pacing and motion measurements, sound onset and an optional transcript.
2. **Judge the creative.** Claude records observations before rating stop power, hold, share and save potential, comment trigger, rewatch potential and audience fit. The [rubric](skills/virality-forecaster/references/rubric.md) defines each score on a 1–7 scale.
3. **Estimate the odds.** `vforecast.py` combines the judgment with the account's distribution of results relative to its rolling baseline. With weak evidence it keeps odds close to the base rates.
4. **Update after posting.** The skill compares early views with previous posts at a similar age. A numeric projection requires five or more comparable posts with final counts.
5. **Score the outcome.** The scoreboard checks probabilities and ranges against real results. It updates reliability for future forecasts.

Claude supplies the judgments. The script calculates the probabilities. Read the [methodology](skills/virality-forecaster/references/methodology.md) for formulas and assumptions.

## How accurate is it?

**After posting**, we tested day-one to day-seven updates on 109,676 TikToks from 1,434 creators held out of development. Average absolute error on log-transformed view counts fell **9.7%** against 0.2.0. The 80% ranges covered **80.5%** of results, previously 87.9%. Error fell for 914 creators. The test used daily observations, so exact elapsed hours vary.

**Before posting**, a separate blind review of 40 food TikToks ranked 44% of untied video pairs correctly. The rank correlation was −0.18 with a 95% interval from −0.45 to +0.12. This single-account sample gave no clear evidence that the rubric could pick a winner. Treat the starting correlation of 0.25 as an assumption and check it on your own posts.

[Read the two protocols, limitations and reproduction steps](benchmarks/README.md). [Simulations](skills/virality-forecaster/references/methodology.md#9-what-simulation-shows) check the arithmetic under stated assumptions.

### Does it beat Higgsfield?

There is no head-to-head result here on real creator data. Compare blind judgments with another predictor's pre-publication scores on the same posts. Aim for 30 or more eligible videos plus earlier history for the baselines. Check the paired interval for the difference in rank correlation. An interval spanning zero supports no clear winner. An optional blend can be evaluated separately. For background, see [evidence and limitations](skills/virality-forecaster/references/evidence.md).

This project is independent of Higgsfield.

## Your data

Keep one private data folder per account, platform, distribution type and outcome horizon. The optional speech engines may download models. Claude sees the frames and transcripts you share. Trend checks can involve public web searches. Keep data exports private because they may contain captions, transcripts, paths and analytics.

## Development

```
python tests/run_tests.py                                         # end-to-end checks
python -m unittest discover -s tests -v                            # regression cases
python tools/build_skill.py                                        # rebuild the Claude download
python tools/build_skill.py --check                                # verify archive contents
python tests/calibration_sim.py                                   # calibration on simulated accounts
python skills/virality-forecaster/scripts/vforecast.py selftest   # quick statistical self-test
```

Skill test cases for `claude plugin eval` are in `skills/virality-forecaster/evals/`.

After changing the runtime or documentation, rebuild and commit the download. The checks compare every bundled file with the source and verify the plugin version. A release tag such as `v0.3.0` runs the tests and attaches the same verified package as `virality-forecaster.zip`.

```
.claude-plugin/          plugin and marketplace manifests (Claude Code)
skills/virality-forecaster/
  SKILL.md               instructions Claude follows
  scripts/               analyze_video.py, vforecast.py
  references/            rubric, data formats, methodology, evidence
  evals/                 test cases
examples/                sample history, judge file and pairs file
tests/                   end-to-end tests, regressions and calibration simulation
tools/build_skill.py     build or verify the installable skill
```

## Contributing

For a backtest contribution, share the rank correlation, sample size, platform and niche without personal data. Include backtest evidence with proposals to change the rubric or weights.

## References

Full list with links in [`evidence.md`](skills/virality-forecaster/references/evidence.md#9-references).

## License

MIT
