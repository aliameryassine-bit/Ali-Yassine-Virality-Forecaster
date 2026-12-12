<h1 align="center">
  <img src="docs/forecast.svg" width="100%" alt="Virality Forecaster by Ali Yassine. The sample draft has a 31% chance of reaching 10,000 views in seven days.">
</h1>

<p align="center">
  <strong>Estimate how a short video will perform against your own account history.</strong><br>
  Get a range before posting, update it as views come in, and check the forecast against the result.
</p>

<p align="center">
  <a href="https://raw.githubusercontent.com/aliameryassine-bit/Ali-Yassine-Virality-Forecaster/main/downloads/ali-yassine-virality-forecaster-claude-skill.zip"><strong>Download for Claude ↓</strong></a>
  &nbsp; · &nbsp; <a href="#install">Install</a>
  &nbsp; · &nbsp; <a href="#run-the-example">Run the example</a>
  &nbsp; · &nbsp; <a href="benchmarks/README.md">Benchmarks</a>
</p>

## Try it in Claude

Attach a draft and a [history CSV](examples/creator_template.csv) from one account. A useful first question gives Claude a specific decision to help with.

> Can this 22-second coffee tutorial reach 10,000 TikTok views in a week? Compare it with my last 40 posts, show the likely range, and suggest one edit I can test.

The [fictional coffee account](examples/creator_history.csv) behind the chart gives this result.

| Seven-day forecast | Estimate |
|---|---:|
| Typical result for this account | 7,190 views |
| Median for the draft | **7,000 views** |
| 80% prediction interval | 3,600–18,000 views |
| Chance of reaching 10,000 | **31%** |
| Account base rate for that goal | 28% |

The draft looks typical for this account. The estimate has low confidence because the account has no scored creative judgments yet. At **0:09**, the demonstration runs for six seconds without introducing a new step. A shorter cut is worth testing. Its effect on views is unknown.

## Install

**Claude**

1. Download the [skill ZIP](https://raw.githubusercontent.com/aliameryassine-bit/Ali-Yassine-Virality-Forecaster/main/downloads/ali-yassine-virality-forecaster-claude-skill.zip) and keep it compressed.
2. Open **Plugins → Add → Upload plugin**. If your sidebar shows **Customize**, use **Skills → + → Create skill → Upload a skill**.
3. Choose the ZIP and enable code execution. [Claude’s installation guide](https://support.claude.com/en/articles/12512180-use-skills-in-claude) covers workspace permissions.

**Claude Code**

```text
/plugin marketplace add aliameryassine-bit/Ali-Yassine-Virality-Forecaster
/plugin install virality-forecaster@virality-forecaster
```

For the command line, see [local setup and video analysis](docs/guide.md#local-setup).

## Run the example

From a checkout with Python 3.9+ and NumPy, run these commands to reproduce the chart and table. The sample uses a [saved creative assessment](examples/judge_sample.json) and needs no video upload or API key.

```sh
VF=skills/virality-forecaster/scripts/vforecast.py
D=virality-data/coffee-demo
python3 "$VF" profile --data "$D" --platform tiktok --history examples/creator_history.csv
python3 "$VF" forecast --data "$D" --judge examples/judge_sample.json --goal 10K --no-log
```

| When | What you can do |
|---|---|
| Before posting | [Compare two hooks](docs/guide.md#compare-hooks) or estimate the chance of hitting a view goal. |
| After posting | [Record early views and engagement](docs/guide.md#update-after-posting) to update the seven-day range. |
| At the end of the week | [Score your forecasts](docs/guide.md#score-the-outcome) and see which predictions held up. |

## How well does it work?

In a study of unflagged TikToks up to 60 seconds long, the default model’s **80% prediction interval contained 79.7% of draft outcomes**. The typical ten-post median had a mean absolute log error of 0.25883. The draft model scored 0.24463. Lower is better.

| Forecast | Posts | Creators | Mean absolute log error | 80% interval coverage |
|---|---:|---:|---:|---:|
| Before posting | 27,743 | 1,509 | 0.24463 | 79.70% |
| With day-one observations | 27,600 | 1,476 | 0.05974 | 82.33% |

The study held creative judgments neutral. The model ranked different posts correctly in 54.17% of same-day comparisons, with half credit for ties. That leaves substantial uncertainty when choosing a hook. [Read the evidence and limitations](benchmarks/README.md).

You can also use the workflow for Instagram Reels, YouTube Shorts and Snapchat Spotlight. Keep each platform and paid distribution separate. The TikTok measurements do not establish accuracy on those audiences.

## Project guide

- [Creator guide](docs/guide.md) · [Examples](examples/README.md) · [CSV and JSON formats](skills/virality-forecaster/references/data-formats.md)
- [Creative rubric](skills/virality-forecaster/references/rubric.md) · [Forecasting method](skills/virality-forecaster/references/methodology.md) · [Study design](benchmarks/investigation/README.md)
- [Contributing](CONTRIBUTING.md) · [Automated checks](https://github.com/aliameryassine-bit/Ali-Yassine-Virality-Forecaster/actions/workflows/tests.yml)

**Privacy.** The command-line forecast runs locally. Files you share in Claude are visible to Claude. Keep account exports, raw clips and forecast logs out of public issues.

**License.** [MIT](LICENSE) covers the code. The optional [research parameters](skills/virality-forecaster/references/evidence.md#research-model-provenance) are for noncommercial research only. The default model runs without them.

Created by [Ali Yassine](https://github.com/aliameryassine-bit).
