# Forecast evaluation

[Study design and results](investigation/README.md) · [Data sources and terms](investigation/sources.md) · [Experiment log](investigation/rounds.md) · [Reproduce the study](investigation/README.md#reproduction-and-checkpoint)

How well does the forecaster estimate seven-day TikTok views for a creator it has never trained on? We tested the default account model and the separate noncommercial research fit. The draft task excludes all engagement on the unpublished video. The day-one task uses observations from that video.

## Results on reserved creators

| Forecast | Posts | Creators | Mean absolute log error ↓ | Coverage of 80% interval |
|---|---:|---:|---:|---:|
| Recent ten-post median | 27,743 | 1,509 | 0.25883 | — |
| **Local draft** | 27,743 | 1,509 | **0.24463** | 79.70% |
| Research draft | 27,743 | 1,509 | 0.24113 | 80.48% |
| Median growth from ten earlier posts | 27,600 | 1,476 | 0.06740 | — |
| **Local day-one update** | 27,600 | 1,476 | **0.05974** | 82.33% |
| Research day-one update | 27,600 | 1,476 | 0.05588 | 80.59% |

Error measures the absolute distance between the median forecast and the outcome on the log₁₀(views + 1) scale, averaged over posts. Coverage measures how often actual views fell within the forecast range. The [full scorecard](investigation/reserved.json) includes interval widths, Brier losses, reliability bins and paired confidence intervals.

## What to take away

- **Timing matters.** Day-one forecasts have access to observed performance. Compare forecasts made at the same time and for the same horizon.
- **Ranking is difficult.** The default ranked 54.17% of 36,183 same-creator, same-day pairs correctly, with half credit for ties. Comparisons involve distinct posts. An edit's causal effect requires a controlled experiment.
- **Odds need context.** The average local draft probability of doubling the baseline was 16.45%. The observed frequency was 14.71%. On accounts with at least 100,000 followers, the local draft interval covered only 74.79%.
- **New accounts need more evidence.** Only 359 drafts had three to nine prior results. Masking the history of established accounts does not reproduce the conditions of a first upload.

## Study boundaries

The sample covers unflagged TikToks up to 60 seconds long. We used calendar-day observations and held creative judgments neutral. Unreported boosts are possible. Separate tests would be needed for other platforms, paid distribution, specific edits or exact-hour predictions.

The evaluation used four rolling monthly windows followed by a fixed comparison on a different group of creators. Earlier outcomes from those creators could inform their own history once settled. The public dataset overlaps other analyses, so the results remain exploratory. See the [overlap audit](investigation/sensitivity.json) and [sampling rules](investigation/protocol.md).

## Research files

| Directory or file | Purpose |
|---|---|
| [investigation](investigation/) | Research questions, locked choices, numerical results and reproduction commands |
| [cycle](cycle/) | Reference estimators, chronological split construction and scoring functions |
| [audit_reserve.py](audit_reserve.py) | Check panel overlap, account weighting and sparse histories |
| [creator.py](creator.py) | Compare creator-history estimates using the pinned full and small panels |
| [food.py](food.py) and [food_scores.csv](food_scores.csv) | Exploratory blind judgments on a single food account |
| [tiktok.py](tiktok.py) | Replay early checkpoints for an additional account sample |

The repository includes aggregate results, anonymized rubric scores and a separate numerical research fit. Consult the [source-specific permissions](investigation/sources.md) before obtaining any panel data. The default local forecaster needs no external dataset.
