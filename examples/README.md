# Example files

Use the fictional coffee account to learn the workflow without sharing real analytics. Keep examples and real accounts in separate folders.

| File | Purpose |
|---|---|
| [creator_template.csv](creator_template.csv) | Blank upload template. Add one row per video. |
| [creator_history.csv](creator_history.csv) | Forty dated TikToks with captions, durations, day-one counts, seven-day views and sample retention curves. |
| [judge_sample.json](judge_sample.json) | A creative assessment of the moka pot tutorial, including two possible edits. |
| [pairs_sample.json](pairs_sample.json) | Pairwise judgments for comparing hooks in both orders. |
| [checkpoints_sample.csv](checkpoints_sample.csv) | Twenty dated posts for testing a day-one update. |
| [history_sample.csv](history_sample.csv) | A simple account profile for experimenting with the rubric alone. |

## Prepare a history

Start with a single account and platform. Give every post a unique ID, a publication timestamp and the same final observation window. For a seven-day forecast, put the count measured at seven days in `views`. Leave that cell empty until the post reaches the agreed age.

- Use `is_boosted` to identify promotion. Keep organic and boosted posts in separate files.
- Keep unknown values blank. Enter `0` only for a measured zero.
- Use only caption and overlay text available before posting. Include a sound ID when you know it.
- Exclude private information such as access tokens, viewer identifiers and personal messages.

[Run the example](../README.md#run-the-example) · [Follow the creator guide](../docs/guide.md) · [See field definitions](../skills/virality-forecaster/references/data-formats.md)
