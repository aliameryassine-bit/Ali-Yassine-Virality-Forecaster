# TikTok validation for 0.3.0

Two tests address different decisions. Once day-one plays are available, the new update estimated day-seven views more accurately on average. Before publishing, the creative rubric showed no clear ability to rank 40 food videos.

## Day-one updates

We replayed **109,676 posts from 1,434 held-out creators**. For every post, both methods saw the same early count and the same earlier settled posts from that creator. A pre-publication judgment played no role. The new calculation ran on 102,417 eligible posts. The other 7,259 kept the previous estimate and are included in both columns.

| Measure | 0.2.0 regression | 0.3.0 update | Goal |
|---|---:|---:|---|
| Mean absolute error in log₁₀(views + 1) | 0.07020 | 0.06337 | Lower |
| Share of results inside the 80% interval | 87.87% | 80.54% | Near 80% |
| Interval score on the log scale | 0.38581 | 0.36458 | Lower |
| Brier score for at least 25% more plays | 0.14658 | 0.13607 | Lower |

Mean absolute log error fell **9.72%**. The paired 95% bootstrap interval for that reduction was **8.52% to 11.13%**, resampling entire creators 2,000 times. It describes variation across creators in this sample. A forecast that simply repeated the day-one total had mean absolute log error 0.13052. The 25% growth event occurred 42.47% of the time.

Results varied by account. Error fell for 914 creators, rose for 423 and stayed equal for 97. Use the account replay to check the tradeoff for a specific creator. A relative drop in log error does not mean every view estimate is 9.72% closer.

### Protocol

- Use [lingbow, TikTok Creator and Video Engagement (200K)](https://huggingface.co/datasets/lingbow/tiktok-video-engagement-200k/tree/ef0da889e05dea58754bc0ce2d0e2ed6b697fdf2), distributed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The dataset cites [When Does Trend-Following Pay Off? Evidence from Trending Content and Hashtag Use](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7371418). This research benchmark uses only dates, identifiers, lengths, the ad flag and aggregate counters. No records are bundled or loaded by the installed skill.
- Use positive durations up to 60 seconds, `is_ads = 0`, and nonnegative cumulative play counts on days 1 and 7. The data cover posts from June to November 2024. Dates are calendar observations, so the exact elapsed hours can vary. The benchmark represents day one as 1,440 minutes. It cannot verify results at exactly 24 and 168 hours.
- Split by creator, using SHA-256 of the UTF-8 author ID as an integer modulo five. Remainder zero was used to compare regression, empirical growth and mixtures and to select the 75% growth weight. This development set yielded 31,746 scored posts from 368 creators. Freeze the method before evaluating the other four groups.
- Within each creator, a post enters the training history only if its day-seven observation date is strictly earlier than the current day-one date. Each prediction needs five comparable posts. Keep counter decreases in the test set (30 instances) and omit them from future growth estimates. This test assumes the recorded snapshots were available on those dates.
- The previous estimate fits a log regression. With at least ten comparable posts, combine each regression quantile with the growth quantile from posts with similar starts. [Method details](../skills/virality-forecaster/references/methodology.md#7-nowcasting) include the neighborhood rule, weights and interval scoring formula. Both methods floor cumulative forecasts at the current count. The Brier event is reaching at least `ceil(1.25 × day-one views)`.
- The primary error averages over posts, so frequent posters count more. The creator split tests generalization to different accounts within this dataset. Missing checkpoints, selection of active creators and changes in distribution over time can affect the result. Other platforms, paid campaigns, draft judgments, exact hourly checkpoints and blends with pre-publication forecasts remain untested here.

## Blind review of food clips

In [Shofo TikTok General (Small)](https://huggingface.co/datasets/Shofo/shofo-tiktok-general-small/tree/93625fe8042be012276b2d88fd27860c4ee68200), filter to `bayashi.tiktok`, 5–60 seconds inclusive, excluding flagged ads. This gave 103 posts. The last 40 by publication date were reviewed, with 63 earlier posts available for baseline history. Selection used the niche, available history and duration, without using play counts.

The stock blind queue shuffled the 40 clips with seed 7. Four independent AI review sessions each judged ten different anonymized videos following the [six-part rubric](../skills/virality-forecaster/references/rubric.md). Each used the opening sheet, 18 timeline frames and measured video and audio features. No performance data, account history, trend context or anchors were supplied. Sound timing was available, while speech and ASMR quality were unverified. These were AI judgments in this evaluation, with no separate evaluation of Claude's scoring behavior. The [frozen score rows](food_scores.csv) contain only anonymous IDs and the six numerical judgments.

The judgment ranked **341 of 776 untied pairs correctly (44%)**. Spearman correlation with relative performance was **−0.18**, with a 95% bootstrap interval from **−0.45 to +0.12**. The sample gives no clear positive ranking signal. The pairs share posts and are dependent. The uncertainty estimate resamples videos and may understate time dependence.

Relative performance compares log plays with the median log plays of up to ten earlier posts published at least seven days before each clip. Shofo supplies play counts at indexing, so the posts differ in age and earlier totals may have been unknown at publication. This is a retrospective association on a curated subset of one account. It cannot validate day-seven predictions or prove that an edit causes more views. Rubric weights and starting reliability remain unchanged. No account calibration was applied.

## Reproduce the results

Use Python 3.12 with NumPy and PyArrow. PyArrow is needed only for these research scripts. Obtain the files from the pinned dataset revisions above under the respective terms. Put `videos.parquet`, `engagement_daily.parquet` and `metadata.parquet` in a directory outside the repository. The scripts verify the file hashes and print aggregate results. The video analysis uses the frozen judgments, so no media download is needed to check the arithmetic.

```sh
python3 benchmarks/tiktok.py /path/to/data --development
python3 benchmarks/tiktok.py /path/to/data
python3 benchmarks/food.py /path/to/data
```

Shofo supplies its dataset for research and experimental use. Rights in the videos remain with their holders. No source footage, captions, comments or individual performance counts are included here.
