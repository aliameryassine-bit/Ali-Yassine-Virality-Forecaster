# Rolling experiment log

Each row changes one part of the incumbent. Positive numbers mean a relative loss reduction in percent. Gains are evaluated before rounding. D denotes a draft experiment, U a day-one update. The methods are implemented in [trials.py](trials.py), [learn.py](learn.py) and [calibrate.py](calibrate.py). The runner repeats the original paired comparisons.

The rolling baseline covered 34,342 drafts from 862 creators and 31,591 updates from 824. Its largest gaps were sparse-history point error, 73.9% draft coverage, and weak goal probabilities for day-one updates. We prioritized correcting the distribution, then testing comparability and conditional growth. Dates within each window advance the account history. Each pooled fit uses only outcomes settled before the month begins. January ends on the 24th. The first training block ends with September 23 publications, allowing a full week before October. September 24–30 are historical context only.

| Trial | Against | Cases | Change | Error | Interval | Brier | Keep | Reason |
|---|---|---:|---|---:|---:|---:|---|---|
| D1 | Matched baseline | 911 | Sparse median and regularized empirical tails | +6.42 | +5.93 | +6.44 | No | Point and probability loss improved, coverage fell to 73.8%. |
| D1w | Matched baseline | 911 | Expand sparse interval distances by 25% | +6.42 | +7.58 | +7.10 | Yes | Coverage rose to 80.9%. |
| D2 | Matched baseline | 33,431 | Estimate the distribution from up to 30 settled levels | +0.63 | +4.59 | +0.73 | Yes | Improved interval score, little change in median error. |
| D3 | D2 | 33,431 | Weight text, sound and duration matches | +0.69 | +0.75 | +0.78 | No | Gains below 1%. |
| D4 | D2 | 33,431 | Use a ten-post half-life | +0.65 | +0.29 | +0.76 | No | Gains below 1%. |
| D5 | D2 | 33,431 | Shrink outlying tails toward a robust deviation estimate | +0.00 | -0.95 | -0.06 | No | Interval score deteriorated. |
| D6 | D2 | 33,431 | Temper similarity weights and count recent matches more | +1.45 | +1.18 | +1.84 | Yes | Improved all three losses. |
| D7 | Local | 34,342 | Train pooled trees using account summaries only | +0.15 | -2.30 | -0.66 | No | Worse interval score. |
| D8 | Local | 34,342 | Add draft length, text and sound comparisons to pooled trees | +1.57 | +0.86 | +0.62 | Yes | Better median error. |
| D9 | D8 | 34,342 | Include comparable quantiles and recent dispersion | +0.44 | +1.39 | +0.29 | Yes | Better interval score. |
| D10 | D9 | 34,342 | Use heavier probability tails | +0.00 | +0.00 | +0.61 | No | Calibration bins improved but Brier gain below 1%. |
| D11 | D9 | 34,342 | Add word counts and sound availability | +0.25 | +0.58 | +0.45 | No | Gains below 1%. |
| D12 | D9 | 34,342 | Double the number of draft trees | +0.09 | -0.03 | -0.05 | No | Extra complexity had little effect. |
| U1 | Matched baseline | 24,113 | Distance-weighted empirical growth distributions | -0.87 | -0.38 | -3.33 | No | Coverage fell to 73.2%. |
| U2 | Matched baseline | 24,113 | Fit growth slopes on each account with ridge regression | +0.02 | -0.42 | -2.54 | No | Coverage fell. Point error rose for smaller accounts. |
| U3 | Matched baseline | 31,591 | Pooled quantile trees on views and history | +2.29 | +4.24 | +2.89 | No | Better losses but coverage moved too far below target. |
| U3w | Matched baseline | 31,591 | Allow 5% more spread on transformed growth | +2.29 | +4.32 | +2.86 | Yes | Passed all three loss checks. |
| U4 | U3w | 31,591 | Add posting-date growth | +4.00 | +3.16 | +6.31 | Yes | Improved all three losses. |
| U5 | U4 | 31,591 | Add relative engagement at day one | +0.72 | +0.67 | +1.65 | Yes | More accurate goal probabilities. |
| U6 | U5 | 31,591 | Use heavier probability tails | +0.00 | +0.00 | +0.20 | No | Brier improvement below 1%. |
| U7 | U5 | 31,591 | Include local growth quantiles and rank of current views | +0.87 | +2.17 | +1.41 | Yes | Better interval and Brier scores. |
| U8 | U7 | 31,591 | Reduce each fit from 65 to 32 trees | -3.54 | -4.06 | -4.58 | No | Large regression across account sizes. |
| U9 | U7 | 31,591 | Use 130 trees per quantile | +1.30 | +1.31 | +1.09 | Yes | All three gains cleared 1%. |
| U10 | U9 | 31,591 | Use 260 trees per quantile | +0.49 | +0.28 | +0.34 | No | Every gain below 0.5%. |
| U11 | U9 | 31,591 | Give recent training data a 42-day half-life | -0.05 | -0.26 | -0.28 | No | All three losses worsened. |

D1 and D1w use naturally thin histories. D2–D6 use 10 or more earlier outcomes. The local candidate combines D1w and D6. U1 and U2 are scoped to observed pairs, keeping unsupported posts unchanged. A retained intermediate can be superseded by a later model. D8 and D9 avoid raw text in the trained parameters. U3w and U4 also supply fallbacks when detailed engagement measurements are unavailable.

## Whole-policy results against the matched baseline during development

| Model | Error reduction (95% interval) | Interval score reduction | Brier loss reduction | 80% coverage |
|---|---:|---:|---:|---:|
| Draft local | 2.22% (1.70–2.72%) | 5.79% | 2.73% | 77.86% |
| Draft research | 4.17% (3.52–4.86%) | 7.90% | 3.61% | 77.99% |
| Day one research | 8.88% (7.44–10.36%) | 11.14% | 12.72% | 79.03% |

## Stopping decision

The simple draft model earned a gain from interval estimation first. Recency, similarity and robust tails were individually insufficient. A bounded combination and a pooled numerical model cleared the threshold. Neither heavier tails, extra token features nor twice as many trees justified a further draft change. Growth matching and an account-specific ridge regression failed on the day-one task. A pooled fit using the available engagement and early trajectory did better. The last two update trials both fell short after U9. U10 failed to gain 1% on any loss and U11 increased all three.

This met the [stopping rule](protocol.md) for the available signals. It does not show that performance has reached an absolute ceiling. The [single final evaluation](README.md) was run after selection and has not been used to refit the models.
