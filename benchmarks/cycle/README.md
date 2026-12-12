# Reference models and scoring

The [main study](../investigation/README.md) uses the time splits, scoring functions and fitted baselines in this directory. The numbers below describe a **separate reference cohort**. Never add its cases to the main study.

[Methods](protocol.md) · [Rolling comparisons](rounds.md) · [Model choices](selection.md) · [Data and timing](#data-and-timing) · [Results](final.json)

## Performance on the reference cohort

For the seven-day total, the account-only draft forecast lowered mean absolute log error by **1.97%** against the matched baseline. The optional noncommercial research model reduced it by **4.12%** for drafts and **5.01%** for updates with day-one engagement. With only day-one views available, the reduction was **3.93%**. The forecast for a draft holds the creative judgment neutral. There is no measured lift from changing an opening, editing a clip or choosing an audio track.

The [predeclared rules](protocol.md), [chosen models](selection.md), [frozen file checksums](lock.json), [rolling experiment log](rounds.md) and [full held-out metrics](final.json) accompany this summary. All comparisons use the same posts on both sides. Cohorts overlap. Never add their counts.

### Calendar-day outcomes

| Prediction | Posts / accounts | Matched baseline error | Fitted model error | Reduction and paired 95% interval |
|---|---:|---:|---:|---:|
| Draft, local | 49,308 / 1,717 | 0.281225 | 0.275693 | 1.97% (1.58–2.37%) |
| Draft, research | 49,308 / 1,717 | 0.281225 | 0.269652 | 4.12% (3.64–4.60%) |
| Day one, research with engagement | 49,188 / 1,714 | 0.067197 | 0.063833 | 5.01% (2.33–7.01%) |
| Day one, views-only sensitivity check | 49,188 / 1,714 | 0.071103 | 0.068307 | 3.93% (2.78–5.28%) |

The research draft model also beat the local draft model by 2.19% (1.84–2.57%). Here the local day-one comparator uses the matched growth calculation. For drafts, the creator's last settled post scored 0.381219, the median of up to ten latest settled posts 0.288304 and the median of the three closest durations among those ten 0.315176. For updates, carrying day-one plays forward scored 0.140489, applying the last comparable growth rate 0.106427 and applying the median of ten growth rates 0.075236.

These are post-weighted mean absolute differences in log₁₀(views + 1). A reduction in error does not translate directly into extra views or the same percentage change in raw count error. We resampled creators with all their posts 1,000 times and computed the difference within each draw. Intervals describe variation across these creators. They omit uncertainty from trying multiple ideas and from future platform changes.

### Ranges and goal probabilities

A useful 80% interval should cover about four of every five outcomes without being unnecessarily wide. Width is the average difference between upper and lower bounds on the log scale. Interval score adds ten times the distance outside the bounds. Lower scores are better.

| Sample and method | Coverage | Width | Interval score | Primary Brier | 10K Brier |
|---|---:|---:|---:|---:|---:|
| Draft baseline | 74.59% | 0.7980 | 1.48520 | 0.13474 | 0.04639 |
| Draft local | 77.76% | 0.8043 | 1.42465 | 0.13447 | 0.04622 |
| Draft research | 79.53% | 0.8176 | 1.37749 | 0.13170 | 0.04486 |
| Day one baseline | 83.18% | 0.2057 | 0.37758 | 0.14835 | 0.01289 |
| Day one research | 80.12% | 0.1791 | 0.34838 | 0.13263 | 0.01222 |
| Views only baseline | 82.37% | 0.2018 | 0.38583 | 0.15888 | 0.01340 |
| Views only research | 80.17% | 0.1872 | 0.37506 | 0.14888 | 0.01309 |

Brier loss is the mean squared difference between a probability and a zero-or-one outcome. Lower is better. Calibration also matters. The table gives the sample-weighted absolute gap in ten equal probability bins (ECE). Detailed bins in the JSON are ordered by zero-based bin number, count, mean predicted probability and observed fraction.

| Goal | Eligible | Observed | Forecast baseline → research | ECE baseline → research |
|---|---:|---:|---:|---:|
| Draft reaches 2× baseline | 49,308 | 17.11% | 15.03% → 19.40% | 2.51 → 2.44 pp |
| Day one grows at least 25% | 49,186 | 46.70% | 43.59% → 46.07% | 3.11 → 1.18 pp |
| Draft reaches 10K | 49,308 | 9.85% | 10.30% → 9.72% | 1.26 → 1.61 pp |
| Day one reaches 10K, still pending | 45,863 | 3.27% | 3.30% → 3.08% | 0.36 → 0.28 pp |

For the doubling threshold, inverse-transform the median of the latest ten settled log counts, then multiply by two. Two updates with zero day-one plays had no relative goal. Absolute Brier scores above include the 3,325 updates already at 10K, where the event was certain. Calibration of pending events is shown separately. Research interval score improved by 7.25% (6.23–8.29%) before posting and 7.73% (4.95–10.06%) at day one. Primary Brier loss fell 2.26% (1.38–3.13%) and 10.60% (8.71–12.24%) respectively. The local model's 0.20% Brier gain for draft doubling was inconclusive (−0.65 to +1.06%). **Probability calibration did not improve everywhere.** The research model overpredicted doubling by 2.29 percentage points and 10K draft ECE increased. No recalibration followed this test.

## Where the estimates are weakest

| Followers before posting | Draft posts | Research draft error reduction | Day-one posts | Research day-one error reduction |
|---|---:|---:|---:|---:|
| Under 10K | 20,168 | 4.04% | 20,109 | 9.37% |
| 10K–99,999 | 20,509 | 4.04% | 20,469 | 3.74% |
| 100K or more | 8,631 | 4.35% | 8,610 | 2.56% |

Day-one goal loss increased about 2% in the largest follower group. The local draft interval covered only 72.0% there. Research point error decreased in February and in March for both targets. For 36,130 day-one forecasts with a posting-date observation the reduction was 3.75%. For 13,058 without it but with engagement it was 7.41%. The separate views-only check hides all extra early signals on the same updates. The two-count model without engagement was supported in development but was never selected in the complete final cohort.

**Sparse histories.** Only 34 eligible drafts and 28 eligible updates naturally had fewer than ten prior observations. The research intervals covered 64.7% and 92.9% of those small groups. Five draft cases and twelve update cases lacked the required minimum and received no numeric account forecast. These counts cannot establish accuracy for genuinely new accounts.

For a separate access restriction, we exposed five real preceding posts on the first eligible observation per account and month. Draft error fell from 0.36047 to 0.29025 on 3,180 posts and coverage rose from 75.22% to 78.21%. On 3,177 updates, error fell from 0.08738 to 0.06536 but **coverage fell from 82.91% to 75.26%**, failing the predeclared coverage check. Do not rely on precise day-one odds with that little history. Showing zero or two preceding observations instead produced no numeric forecast in either task. These are masked histories of real posts from active creators. They are distinct from observing new creators. These diagnostic results did not change the selected fits.

**Other horizons.** Day-one draft outcomes (50,206 posts, 1,720 accounts) and day-14 draft outcomes (40,291 posts, 1,687 accounts) keep the original method. Its errors were 0.26493 and 0.29186, with coverage of 74.80% and 71.12%. Those are reference measurements for unchanged routes. Scope tests check that neither new estimator runs there. No suitable Reels, Shorts, Spotlight or verified paid cohorts were available. Tests of routing on those platforms do not measure accuracy.

## Data and timing

Use the [1M source](https://huggingface.co/datasets/lingbow/tiktok-video-engagement-1m/tree/44d4b684f2d213941dae5928fc111cf4ab6cd257) and the [200K exclusion list](https://huggingface.co/datasets/lingbow/tiktok-video-engagement-200k/tree/ef0da889e05dea58754bc0ce2d0e2ed6b697fdf2) from lingbow. The source datasets are provided under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). See Zhang, W., Xie, Y., and Wang, L. (2026), [When Does Trend-Following Pay Off? Evidence from Trending Content and Hashtag Use](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7371418). The packaged research parameters are aggregate quantile trees trained for noncommercial evaluation. The account model requires no panel or pretrained data. Neither route uploads user analytics.

- All 1,872 authors in the small panel were excluded from tuning and training this cycle. Their smaller-panel posts ended on November 9, 2024. The creator-history analysis excluded these authors as well. Their later February 1–March 13, 2025 outcomes in the large panel were untouched until after the code and parameters were locked. This time split uses a later window of posts from known creators.
- The development sample contained 990 other creators with eligible metadata. Fit on earlier examples and retest month by month, October through January 24. The final draft fit used 66,812 earlier examples from 906 accounts. Each update fit used 62,425 from 862. All training outcomes were available by January 31. The test allows earlier results from each new creator to enter its own history once settled. The pooled trees never refit on test creators.
- Training and scoring use the same earlier dates, excluding an outcome that matured on the prediction date itself. At publication, the model can see the clip's duration, caption, overlay and music ID. Their availability before upload is assumed. The source cannot detect later text changes. A day-one update can additionally see its measured counters. It never uses the current post's final engagement or future follower counts. The actor ID groups examples, and follower counts are only for auditing.
- Keep unflagged TikToks with positive duration up to 60 seconds. No positive ad flags appeared in this panel. Undisclosed promotion remains possible. Missing outcome dates, observation schedules and selection of active creators can affect results. Day zero is a reading on the posting date. Subsequent observations are calendar dates, without a verified common hour. There is no test here of exact 24- or 168-hour outcomes, real-time trends, audio and visual judgment, ranking two edits, live calibrated judges or the effect of an edit.

## Reproduction

The reference cohort has a dedicated [frozen checkout](https://github.com/aliameryassine-bit/Ali-Yassine-Virality-Forecaster/tree/b58317ea840a425c91a112cf2946fdf5512358c5/benchmarks/cycle). Run the following in a full Git clone with isolated Python 3.12. Choose external directories for the inputs and results. The main [replay instructions](../investigation/README.md#reproduction-and-checkpoint) include the frozen comparison.

1. Place the 200K `videos.parquet` under `$DATA/small`. Place the 1M `videos.parquet`, `creator_daily.parquet` and `engagement_daily.parquet` under `$DATA/full`. Check the source terms before downloading.
2. Run the development replay, then the rolling comparisons. The full numerical report includes per-fold losses, confidence intervals, subgroup checks and decisions. The included [experiment log](rounds.md) summarizes those comparisons.
3. Optionally regenerate the aggregate fits to a new file. Export checks feature parity and compares each tree ensemble's predictions with the training runtime. Keep the bundled parameters for the published final comparison.
4. The last command verifies the lock and evaluates the existing locked policy. Reproducing a published holdout does not create another fresh test. Do not select new parameters with this window.

```sh
DATA=/absolute/path/to/data
WORK=/absolute/path/to/new-work-directory
mkdir -p "$WORK"
git worktree add --detach "$WORK/reference" b58317ea840a425c91a112cf2946fdf5512358c5
cd "$WORK/reference"
python3 -m pip install numpy==2.3.5 pyarrow==26.0.1 scikit-learn==1.8.0 scipy==1.17.0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python3 tools/prepare_cycle.py "$DATA" "$WORK" --workers 4
python3 benchmarks/cycle/run.py rolling "$DATA" "$WORK"
python3 benchmarks/cycle/export_fit.py "$WORK" "$WORK/research_trees.json"
python3 benchmarks/cycle/run.py final "$DATA" "$WORK" --workers 4
```

The preparation helper assigns the same anonymous creator IDs to both earlier blocks so the distinct training counts agree across dates. It writes the numerical arrays locally. Treat these intermediates as research data. The `rolling` and `final` stages output aggregate JSON. `final.json` groups `draft`, `draft_local`, `update` and overlapping diagnostics. Gains are listed in order of log error, interval score and primary Brier loss. Each confidence interval uses the same order. Abstention keys are checkpoint day, horizon day and mask code separated by slashes. Mask 0 means the observed records, 1 means restricted history and 2 means first-day views only.

## Next experiment

Obtain a new consented panel with true upload timestamps and exact one-hour, three-hour, 24-hour and 168-hour readouts, explicit promotion flags and the original media. Enroll new accounts from their first post. Freeze a time-forward split by account. First test whether a separate interval calibration fitted on earlier creators with five to nine observations restores coverage while retaining the point-error gain. Measure opening, transcript and audio features on identical unseen posts afterwards. Only prospective randomized comparisons can establish whether an edit caused a change in performance.
