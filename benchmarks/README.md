# TikTok validation

## Current 0.6.0 review

Read the [0.6.0 research and results](investigation/README.md), [source audit](investigation/sources.md), [rolling comparisons](investigation/rounds.md) and [locked assessment](investigation/reserved.json). The reserved accounts are distinct from the 0.5.0 training and test groups. Earlier 0.4.0 work still limits independence. This comparison uses different samples from the tables below.

## 0.5.0 review

Read the [chronological comparison](cycle/README.md), [predeclared rules](cycle/protocol.md), [experiment log](cycle/rounds.md) and [held-out scores](cycle/final.json). The studies below describe earlier versions and different cohorts. Do not add the reported reductions.

## 0.4.0 compared with 0.3.0

**The improvement was clearest for estimating view counts.** Choosing between drafts is harder. When we compared two posts with the same prior information, the model picked the higher-view post 53.93% of the time with half credit for predicted ties. A 60–65% ranking target remains unmet.

Each row compares the two methods on exactly the same posts. The error is mean absolute error in log₁₀(views + 1) at day seven. A reduction in this error cannot be read as a percentage increase in views or a percentage-point increase in accuracy.

| Forecast | Posts | Creators | 0.3.0 error | 0.4.0 error | Reduction (95% interval) |
|---|---:|---:|---:|---:|---:|
| Before posting, neutral judgment | 45,451 | 2,310 | 0.27173 | 0.26327 | 3.11% (2.71–3.49%) |
| Day one, all eligible | 45,453 | 2,533 | 0.06687 | 0.06524 | 2.43% (2.03–2.83%) |
| Day one, subset with two usable readings and enough past pairs | 32,081 | 2,100 | 0.05980 | 0.05750 | 3.84% (3.20–4.47%) |

The draft and update cohorts overlap. Do not add them together. For draft forecasts, error fell for 1,490 accounts, rose for 776 and was unchanged for 44. Day-one error fell for 1,296 accounts, rose for 804 and was unchanged for 433. Whole creators were sampled with replacement 2,000 times for paired percentile intervals. The averages weight each post equally, giving more influence to frequent posters.

### What drove the draft result?

The large panel contains descriptions, sticker text, duration and music IDs. We had no footage or blind judgments for these posts. We held the six-part rubric neutral on both sides, with the same assumed reliability of 0.25, to isolate the creator adjustment. It was active for 83.62% of eligible posts. The Brier score for beating the recent baseline fell from 0.25827 to 0.24755 (lower is better). These tests cannot validate the combined rubric and media model at this scale.

**A simpler check almost tied the new model.** Using only the longer history correction without matching content or applying the replay selection rule produced error 0.26325 and Brier 0.24723. Recent account history explains most of the reduction. The test does not show lower aggregate error from creative similarity alone.

Two same-account ranking checks used posts one to seven days apart, excluding equal outcomes and giving half credit for tied predictions.

- **Shared history.** Give both posts the earlier post's history and selection rule. Compare their predicted ordering with actual day-seven views. Across 162,719 pairs, the model scored 53.93%. Predictions tied on 17.30%. A history-only rule always ties here and earns 50%.
- **Rolling history.** Use the history available before each publication. Compare the two estimated shifts with the outcomes relative to their respective baselines. Across 162,990 pairs, the model scored 56.76% versus 55.88% for the history-only correction. The available history can change between posts, so this is a different question.

Pairs share creators and videos. Neither test represents a randomized comparison of two edits shown to the same audience. Caption availability at publication is assumed. The dataset cannot rule out later caption changes.

### What changed after posting?

The new update matches both the level of day-one views and growth from a posting-date observation. Where complete it can also match likes, shares plus saves, and comments per play. Fewer than ten usable historical pairs or a missing current pair leaves the older estimate unchanged. The 80% interval contained 79.72% of outcomes, previously 80.16%. Mean interval score improved from 0.37061 to 0.36687. The [methodology](../skills/virality-forecaster/references/methodology.md#7-nowcasting) gives the formula.

The panel records calendar dates. Day zero is a reading on the publication date and day one is a reading the next day. We mapped day one to 1,440 minutes. This tests neither exact 24- and 168-hour outcomes nor the optional one- and three-hour starting points. Pre-publication priors were omitted from the update comparison.

### Study population and reproduction

1. Use the pinned [200K panel](https://huggingface.co/datasets/lingbow/tiktok-video-engagement-200k/tree/ef0da889e05dea58754bc0ce2d0e2ed6b697fdf2) and [1M panel](https://huggingface.co/datasets/lingbow/tiktok-video-engagement-1m/tree/44d4b684f2d213941dae5928fc111cf4ab6cd257) by lingbow. Both are for noncommercial research under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The datasets cite [When Does Trend-Following Pay Off? Evidence from Trending Content and Hashtag Use](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7371418). The installed skill uses only the supplied account history. It contains no panel data or weights fitted to individual creators.
2. Develop the scoring rules on the smaller panel, using the creator hash group with remainder zero described below. Freeze the scoring rules and evaluation plan before testing the larger panel. Exclude all 1,872 authors from the smaller panel, including those previously used to evaluate 0.3.0. This leaves 3,054 candidate creators before eligibility checks.
3. Keep posts with positive durations up to 60 seconds, `is_ads = 0` and a nonnegative day-seven count. Retain up to 90 latest such posts per account. Score only posts in the last 30 that were published after November 9, 2024. Each replay uses earlier counts whose seven-day observation date was strictly before the prediction date. A draft needs ten settled predecessors, an update needs five with comparable checkpoints. Keep the cases where the new method falls back.
4. Use Python 3.12 with NumPy and PyArrow. Put `videos.parquet` from the smaller panel in one directory and `videos.parquet` and `engagement_daily.parquet` from the larger panel in another. The script verifies their hashes and reports aggregates.

```sh
python3 benchmarks/creator.py /path/to/200k /path/to/1m --workers 4
```

These creators are new to this evaluation, but both panels come from the same data source. Selection, missing observations, changing recommendations and audience differences limit generalization. The results cannot establish performance on paid campaigns or other platforms.

### Retrospective media check

We reused the 40 frozen blind judgments and 63 preceding clips from the food study below. All 103 clips were indexed for motion, color layout and audio statistics. The original judgment signal, multiplied by the starting reliability, was combined with each historical creator adjustment. The selection rule chose media features for 23 of the 40 scored clips. The default combination scored **54%** of untied pairs correctly versus **44%** for the original judgments. Spearman correlation moved from −0.18 to +0.11 (95% interval −0.24 to +0.41 for the combined result). Mean absolute log error moved from 0.14839 to 0.14622.

This is a small, reused sample with counts at different ages. It offers no clear evidence of a repeatable advantage from media. Always using the simpler correction or always using media gave 57% each in separate exploratory comparisons. Neither figure describes the default policy. The replay here requires strictly earlier settlement for all methods. The original food study below permits equality at the seven-day boundary.

To reproduce, use the [Shofo revision](https://huggingface.co/datasets/Shofo/shofo-tiktok-general-small/tree/93625fe8042be012276b2d88fd27860c4ee68200) under its research terms. Place `metadata.parquet` in the Shofo directory. Filter the 103 clips as below, sort by `date_posted` then `video_id` ascending and use the `file_name` field to obtain each source video. Name local copies `r000.mp4` through `r102.mp4` in that order. With FFmpeg and ffprobe installed, run the following from the repository root.

```sh
python3 skills/virality-forecaster/scripts/analyze_video.py --index-dir /path/to/clips --out /path/to/food/analysis
python3 benchmarks/food.py /path/to/shofo --features /path/to/food
```

## Previous study for 0.3.0

Two tests address different decisions. Once day-one plays are available, the new update estimated day-seven views more accurately on average. Before publishing, the creative rubric showed no clear ability to rank 40 food videos.

### Day-one updates

We replayed **109,676 posts from 1,434 held-out creators**. For every post, both methods saw the same early count and the same earlier settled posts from that creator. A pre-publication judgment played no role. The new calculation ran on 102,417 eligible posts. The other 7,259 kept the previous estimate and are included in both columns.

| Measure | 0.2.0 regression | 0.3.0 update | Goal |
|---|---:|---:|---|
| Mean absolute error in log₁₀(views + 1) | 0.07020 | 0.06337 | Lower |
| Share of results inside the 80% interval | 87.87% | 80.54% | Near 80% |
| Interval score on the log scale | 0.38581 | 0.36458 | Lower |
| Brier score for at least 25% more plays | 0.14658 | 0.13607 | Lower |

Mean absolute log error fell **9.72%**. The paired 95% bootstrap interval for that reduction was **8.52% to 11.13%**, resampling entire creators 2,000 times. It describes variation across creators in this sample. A forecast that simply repeated the day-one total had mean absolute log error 0.13052. The 25% growth event occurred 42.47% of the time.

Results varied by account. Error fell for 914 creators, rose for 423 and stayed equal for 97. Use the account replay to check the tradeoff for a specific creator. A relative drop in log error does not mean every view estimate is 9.72% closer.

#### Protocol

- Use [lingbow, TikTok Creator and Video Engagement (200K)](https://huggingface.co/datasets/lingbow/tiktok-video-engagement-200k/tree/ef0da889e05dea58754bc0ce2d0e2ed6b697fdf2), distributed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The dataset cites [When Does Trend-Following Pay Off? Evidence from Trending Content and Hashtag Use](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7371418). This research benchmark uses only dates, identifiers, lengths, the ad flag and aggregate counters. No records are bundled or loaded by the installed skill.
- Use positive durations up to 60 seconds, `is_ads = 0`, and nonnegative cumulative play counts on days 1 and 7. The data cover posts from June to November 2024. Dates are calendar observations, so the exact elapsed hours can vary. The benchmark represents day one as 1,440 minutes. It cannot verify results at exactly 24 and 168 hours.
- Split by creator, using SHA-256 of the UTF-8 author ID as an integer modulo five. Remainder zero was used to compare regression, empirical growth and mixtures and to select the 75% growth weight. This development set yielded 31,746 scored posts from 368 creators. Freeze the method before evaluating the other four groups.
- Within each creator, a post enters the training history only if its day-seven observation date is strictly earlier than the current day-one date. Each prediction needs five comparable posts. Keep counter decreases in the test set (30 instances) and omit them from future growth estimates. This test assumes the recorded snapshots were available on those dates.
- The previous estimate fits a log regression. With at least ten comparable posts, combine each regression quantile with the growth quantile from posts with similar starts. [Method details](../skills/virality-forecaster/references/methodology.md#7-nowcasting) include the neighborhood rule, weights and interval scoring formula. Both methods floor cumulative forecasts at the current count. The Brier event is reaching at least `ceil(1.25 × day-one views)`.
- The primary error averages over posts, so frequent posters count more. The creator split tests generalization to different accounts within this dataset. Missing checkpoints, selection of active creators and changes in distribution over time can affect the result. Other platforms, paid campaigns, draft judgments, exact hourly checkpoints and blends with pre-publication forecasts remain untested here.

### Blind review of food clips

In [Shofo TikTok General (Small)](https://huggingface.co/datasets/Shofo/shofo-tiktok-general-small/tree/93625fe8042be012276b2d88fd27860c4ee68200), filter to `bayashi.tiktok`, 5–60 seconds inclusive, excluding flagged ads. This gave 103 posts. The last 40 by publication date were reviewed, with 63 earlier posts available for baseline history. Selection used the niche, available history and duration, without using play counts.

The stock blind queue shuffled the 40 clips with seed 7. Four independent AI review sessions each judged ten different anonymized videos following the [six-part rubric](../skills/virality-forecaster/references/rubric.md). Each used the opening sheet, 18 timeline frames and measured video and audio features. No performance data, account history, trend context or anchors were supplied. Sound timing was available, while speech and ASMR quality were unverified. These were AI judgments in this evaluation, with no separate evaluation of Claude's scoring behavior. The [frozen score rows](food_scores.csv) contain only anonymous IDs and the six numerical judgments.

The judgment ranked **341 of 776 untied pairs correctly (44%)**. Spearman correlation with relative performance was **−0.18**, with a 95% bootstrap interval from **−0.45 to +0.12**. The sample gives no clear positive ranking signal. The pairs share posts and are dependent. The uncertainty estimate resamples videos and may understate time dependence.

Relative performance compares log plays with the median log plays of up to ten earlier posts published at least seven days before each clip. Shofo supplies play counts at indexing, so the posts differ in age and earlier totals may have been unknown at publication. This is a retrospective association on a curated subset of one account. It cannot validate day-seven predictions or prove that an edit causes more views. Rubric weights and starting reliability remain unchanged. No account calibration was applied.

### Reproduce the 0.3.0 results

Use Python 3.12 with NumPy and PyArrow. PyArrow is needed only for these research scripts. Obtain the files from the pinned dataset revisions above under the respective terms. Put `videos.parquet`, `engagement_daily.parquet` and `metadata.parquet` in a directory outside the repository. The scripts verify the file hashes and print aggregate results. The video analysis uses the frozen judgments, so no media download is needed to check the arithmetic.

```sh
python3 benchmarks/tiktok.py /path/to/data --development
python3 benchmarks/tiktok.py /path/to/data
python3 benchmarks/food.py /path/to/data
```

Shofo supplies its dataset for research and experimental use. Rights in the videos remain with their holders. No source footage, captions, comments or individual performance counts are included here.
