<h1 align="center">
  <img src="docs/forecast.svg" width="100%" alt="Virality Forecaster by Ali Yassine. The sample draft has a 31% chance of reaching 10,000 views in seven days.">
</h1>

<p align="center">
  <strong>How likely is your next short video to hit its goal?</strong><br>
  Get a view range from your own posts, update it as views come in, and see how close the forecast was.
</p>

<p align="center">
  <a href="https://raw.githubusercontent.com/aliameryassine-bit/Ali-Yassine-Virality-Forecaster/main/downloads/ali-yassine-virality-forecaster-chatgpt-skill.zip"><strong>ChatGPT ZIP ↓</strong></a>
  &nbsp; · &nbsp; <a href="https://raw.githubusercontent.com/aliameryassine-bit/Ali-Yassine-Virality-Forecaster/main/downloads/ali-yassine-virality-forecaster-claude-skill.zip"><strong>Claude ZIP ↓</strong></a>
  &nbsp; · &nbsp; <a href="#install">Install</a>
  &nbsp; · &nbsp; <a href="#run-the-example">Example</a>
  &nbsp; · &nbsp; <a href="benchmarks/README.md">Benchmarks</a>
</p>

## Install

Choose your app and keep the ZIP compressed. Both packages run the same calculations. You can try the example without sharing any data or setting up an API key.

### ChatGPT

1. Download the [ChatGPT ZIP](https://raw.githubusercontent.com/aliameryassine-bit/Ali-Yassine-Virality-Forecaster/main/downloads/ali-yassine-virality-forecaster-chatgpt-skill.zip).
2. Open **Plugins → Skills → Add → Upload from your computer**. Select the ZIP, review the scan and complete installation if prompted.
3. In a new chat, type `@` and choose **Virality Forecaster**, or ask for it by name.

**No Skills tab?** In a chat with Data Analysis, attach the ChatGPT ZIP and paste this message.

> Open the attached Virality Forecaster ZIP, read SKILL.md and run the coffee demo in Python. Explain the result in plain language. If you can’t run it, tell me what’s missing.

[ChatGPT skill availability](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) and [ZIP support](https://help.openai.com/en/articles/8555545-uploading-files-audio-and-videos-to-chatgpt) depend on your workspace and chat tools.

### Claude

1. Download the [Claude ZIP](https://raw.githubusercontent.com/aliameryassine-bit/Ali-Yassine-Virality-Forecaster/main/downloads/ali-yassine-virality-forecaster-claude-skill.zip).
2. Open **Plugins → Add → Upload plugin** and choose the ZIP. If your sidebar shows **Customize**, use **Customize → Skills → + → Create skill → Upload a skill**.
3. Enable the skill and **Code execution and file creation**. See [Claude’s setup guide](https://support.claude.com/en/articles/12512180-use-skills-in-claude) for workspace permissions.

For both apps, numerical forecasts require a chat that can run Python with NumPy. If your chat cannot inspect video, paste the script or attach a few key frames. The assistant should tell you what it could assess.

[Codex and Claude Code](docs/guide.md#developer-tools) · [Local Python setup](docs/guide.md#local-setup) · [Move an account between chats](docs/guide.md#continue-in-another-chat)

## Run the example

After installation, send the same message in either app.

> Use Virality Forecaster to run the coffee demo. Can the tutorial reach 10,000 TikTok views in a week? Show the usual result, likely range and one edit to try.

The demo uses a [fictional 40-post history](examples/creator_history.csv) and a [saved assessment](examples/judge_sample.json) of a 22-second moka pot tutorial.

| Seven-day forecast | Estimate |
|---|---:|
| Typical result for this account | 7,190 views |
| Median for the draft | **7,000 views** |
| 80% prediction interval | 3,600–18,000 views |
| Chance of reaching 10,000 | **31%** |
| Account base rate for that goal | 28% |

The draft looks typical for this account. The estimate has low confidence because the account has no scored creative judgments yet. At **0:09**, the demonstration runs for six seconds without introducing a new step. A shorter cut is worth testing. Its effect on views is unknown.

## Try your own video

Attach a draft or paste the script. Add a [history CSV](examples/creator_template.csv) or paste your last 10–30 view counts, newest first. Use one account, platform, distribution type and measurement window.

> This is an organic Instagram Reel. Based on my recent seven-day results, how likely is it to reach 10K? Give me one change to test and save my forecast for tomorrow.

If you have no comparable posts yet, ask for a hook or script review. With fewer than ten results, treat any estimate as provisional and skip precise odds.

| When | What you can do |
|---|---|
| Before posting | [Compare two hooks](docs/guide.md#compare-hooks) or estimate the chance of hitting a view goal. |
| After posting | [Record early views and engagement](docs/guide.md#update-after-posting) to update the seven-day range. |
| At the end of the week | [Score your forecasts](docs/guide.md#score-the-outcome) and see which predictions held up. |

## How well does it work?

In a study of unflagged TikToks up to 60 seconds long, the default model’s **80% prediction interval contained 79.7% of draft outcomes**. The median of the ten most recent posts had a mean absolute log error of 0.25883. The draft model scored 0.24463. Lower is better.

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

**Privacy.** The command-line forecast runs locally. When you use a chat app, share only files you want that service to process. Save the private `virality-data.zip` export if you want to continue later. Keep it separate from the public installation ZIPs.

**License.** [MIT](LICENSE) covers the code. The optional [research parameters](skills/virality-forecaster/references/evidence.md#research-model-provenance) are for noncommercial research only. The default model runs without them.

Created by [Ali Yassine](https://github.com/aliameryassine-bit).
