# Seven-day TikTok forecasts

**Use the local model for creator work.** It reduced pre-publication log error by 2.10% on the locked comparison. The clearest signal was how the creator's other uploads had started in the past week. On 2,946 drafts without those readings, the gain was only 0.40%. The separate noncommercial research model had the lowest average error. Both draft models still overestimated the chance of doubling the baseline.

[Protocol](protocol.md) · [Sources and terms](sources.md) · [195 logged comparisons](rounds.md) · [Locked choices](selection.md) · [Study hashes](lock.json) · [Package hashes](packaged-files.json) · [Rolling results](development.json) · [Reserved results](reserved.json) · [Sensitivity](sensitivity.json) · [Reproduction and checkpoint](#reproduction-and-checkpoint)

## What was measured

The prediction target is cumulative TikTok plays on calendar day seven. Drafts get no engagement on the current video. Updates may use day-one observations, with no draft prior in the benchmark. Use a neutral judgment, one account per history, unflagged posts of positive duration up to 60 seconds and earlier checkpoints strictly before the prediction date. No trend source is needed for either shipped method. The dates do not establish exact hours or whether the creator later edited a caption. Promotion flags cannot exclude undisclosed boosts. There is no new validation here for paid campaigns, Shorts, Reels, Spotlight, other horizons, live judgments or creative interventions.

**Comparators.** The local draft baseline uses quantiles of comparable posts. The local update baseline matches similar starts and trajectories. The noncommercial research comparators use D9 for drafts and U9, U4 or U3w for updates, depending on which measurements are available. The [reference reconstruction](../cycle/README.md) reproduced the aggregate JSON for a separate cohort of 49,308 drafts and 49,188 updates byte for byte. The rolling D9 and U9 prediction arrays also matched. These checks confirm that the comparison used the intended baselines.

**Decision rule.** Before tuning, require a relative reduction of at least 1% in error, interval score or primary Brier loss, or a one-point increase in rank accuracy. Require a positive paired 95% lower bound, improvement in three of four rolling folds and confirmation in the locked comparison. Apply the same rule to the entire policy and its eligible population. The [protocol](protocol.md) also limits losses on other metrics, coverage, ranking and subgroups. The three changes passed both checks. No fitting or model changes followed the reserved test.

**Time and account separation.** Use the [1M and 200K releases](sources.md) as overlapping sources. Of 1,035,817 unique large-panel IDs, 209,543 also occur in the smaller panel. Excluding its creators leaves zero shared IDs. Exclude all 1,872 of those creators from both primary partitions. Split remaining creators by SHA-256 of their ID modulo three. Bucket zero supplies the rolling study and training. Fit on publications through September 23, 2024, then refit with observations settled before each month and test on October, November, December and January 1–24, 2025. All final pooled fits stop at outcomes through January 31. The additional research trees used 66,812 earlier posts from 906 accounts. Each forecast may use its own creator's earlier observations once available. No reserved creator enters a pooled fit.

Buckets one and two supply February 1–March 13, 2025 postings, with outcomes through March 20. They are distinct from both training and evaluation creators in the reference cohort. This was the first use of this comparison for the locked candidates. **It remains exploratory.** The same public panel appeared in the separate creator-history study, which scored up to the latest 30 posts and used up to 60 more for context. Repeated video IDs or checkpoint dates are rejected. There are no raw media fingerprints to identify reuploads under new IDs. There was no genuinely independent source with the same observations.

## Rolling development

Point error is the post-weighted mean absolute difference between predicted and observed log₁₀(plays + 1). A smaller value means closer estimates. A percentage reduction in this error does not translate to a percentage increase in actual views. The rows overlap. Do not combine their counts. Changes in each month below are relative reductions in error.

| Forecast | Posts / creators | Baseline → candidate | Reduction (95%) | Oct · Nov · Dec · Jan |
|---|---:|---:|---:|---:|
| Default draft | 34,342 / 862 | 0.248897 → 0.244311 | 1.84% (1.47–2.26%) | 1.58 · 1.83 · 1.81 · 2.16% |
| Research draft | 34,342 / 862 | 0.243931 → 0.239643 | 1.76% (1.39–2.15%) | 1.63 · 1.82 · 1.69 · 1.91% |
| Default day one | 31,591 / 824 | 0.060635 → 0.059453 | 1.95% (1.51–2.38%) | 2.00 · 2.39 · 1.93 · 1.65% |
| Research day one | 31,591 / 824 | 0.055253 → 0.055253 | Unchanged | Same forecast |

The last settled post scored 0.333295, the median of up to ten latest settled posts 0.257105 and the median of the three closest lengths among those ten 0.279488. At day one the last growth rate scored 0.092431, the median of ten growth rates 0.067031 and carrying views forward 0.129722. Default ranking on 40,996 pairs rose from 52.58% to 53.81%, up 1.24 points (0.54–2.04). Research ranking changed by −0.06 points (−0.34 to +0.24). Refer to the [rolling scorecard](development.json) for probability bins, group losses and widths, and the [U9 output](research_update_rolling.json) for the retained research update.

## Locked results

| Forecast | Posts / creators | Baseline → fitted error | Reduction (95%) | Eligible / eligible reduction |
|---|---:|---:|---:|---:|
| Default draft | 27,743 / 1,509 | 0.249862 → 0.244627 | 2.10% (1.70–2.50%) | 26,929 / 2.15% |
| Research draft | 27,743 / 1,509 | 0.245552 → 0.241130 | 1.80% (1.44–2.17%) | 24,797 / 2.02% |
| Default day one | 27,600 / 1,476 | 0.060647 → 0.059741 | 1.49% (1.08–1.95%) | 27,282 / 1.52% |
| Research day one | 27,600 / 1,476 | 0.055876 → 0.055876 | Identical policy | No change |

On these drafts the last settled post scored 0.342924, the ten-post median 0.258826 and the three closest lengths 0.284101. The day-one carry-forward score was 0.134917. Applying median recent growth scored 0.067396 and using only the last growth rate scored 0.095808. Use log counts for the median and distance in log duration for length matches. On the 24,797 drafts with qualifying earlier day-one pace, the default gain was 2.30% (1.86–2.74%). Without this signal it was 0.40% (0.06–0.73%) locally and zero in research.

All uncertainty intervals use 1,000 paired creator bootstrap draws, keeping every post or pair belonging to a sampled creator together. They describe variation across these creators. They omit selection across many trials, shared calendar shocks, missing data and future platform changes. Post weighting gives more influence to prolific accounts. In an additional [equal-creator check](sensitivity.json), the reductions were 1.18% (0.91–1.51%) for default drafts, 0.85% (0.55–1.15%) for research drafts and 1.92% (1.39–2.48%) for default updates. Default draft error fell for 827 accounts, rose for 573 and stayed unchanged for 109.

### Intervals and probabilities

Central 80% interval width is the mean distance between log-scale endpoints. Interval score adds ten times the distance outside the bounds, zero inside. The primary goal is at least twice the inverse-transformed recent median at draft time or at least 25% more plays after day one. Brier is mean squared probability error. Lower scores are better. ECE is the sample-weighted absolute gap between average predicted and observed frequency in ten equal probability bins.

| Forecast | Coverage | Width | Interval score | Primary Brier | 10K Brier |
|---|---:|---:|---:|---:|---:|
| Default draft | 79.10 → 79.70% | 0.7429 → 0.7429 | 1.31461 → 1.29458 | 0.11790 → 0.11600 | 0.03790 → 0.03737 |
| Research draft | 80.20 → 80.48% | 0.7495 → 0.7426 | 1.28130 → 1.25349 | 0.11604 → 0.11347 | 0.03731 → 0.03654 |
| Default day one | 82.50 → 82.33% | 0.1845 → 0.1828 | 0.33279 → 0.32643 | 0.13713 → 0.13178 | 0.01056 → 0.01041 |
| Research day one, unchanged | 80.59% | 0.1638 | 0.30239 | 0.11995 | 0.00953 |

| Forecast | Interval score reduction (95%) | Primary Brier reduction (95%) | Predicted → observed in 0.6.0 | ECE before → after |
|---|---:|---:|---:|---:|
| Default draft | 1.52% (1.16–1.88%) | 1.61% (1.03–2.26%) | 16.45 → 14.71% | 2.45 → 2.75 pp |
| Research draft | 2.17% (1.69–2.69%) | 2.21% (1.62–2.94%) | 16.55 → 14.71% | 2.49 → 2.53 pp |
| Default day one | 1.91% (1.36–2.63%) | 3.90% (3.29–4.54%) | 43.36 → 45.78% | 3.06 → 2.42 pp |
| Research day one | Unchanged | Unchanged | 44.85 → 45.78% | 1.70 pp unchanged |

All 27,743 drafts have a relative goal. Five zero-play starts leave 27,595 updates for the relative event. The 10K Brier includes 1,984 already successful updates. ECE for the remaining 25,616 pending 10K cases improved from 0.26 to 0.21 points locally, and stayed at 0.43 points in research. **Both draft doubling probabilities became less well calibrated by ECE.** Overall Brier improved because it also rewards discriminating between likely and unlikely events. Do not turn these results into promises of precise individual odds.

### Can it choose between posts?

Use different posts from the same creator on the same calendar day so they share a settled history. Exclude ties in actual views and count tied estimates as half right. The duration subset also requires the longer video to be no more than 1.5 times the shorter one's length.

| Pairs / creators | Default ranking | Change in points (95%) | Research ranking | Change in points (95%) |
|---|---:|---:|---:|---:|
| 36,183 / 835 | 53.11 → 54.17% | +1.06 (+0.27 to +1.90) | 55.94 → 55.86% | −0.08 (−0.37 to +0.24) |
| 18,005 / 695 at similar length | 51.87 → 53.38% | +1.51 (+0.34 to +2.69) | 53.12 → 53.16% | +0.04 (−0.33 to +0.46) |

The recent median ties on every pair. Three duration matches scored 51.15% overall. The account text term contributed 1.44 points (0.29–2.44) over pace alone on 19,024 text-eligible pairs. It is an association. Ranking remains difficult even between different posts. No comparison establishes that changing an opening, caption or sound improves the same video.

### Groups and overlap

| Followers when known | Drafts | Local error reduction (95%) | Research error reduction (95%) | Updates | Local update reduction (95%) |
|---|---:|---:|---:|---:|---:|
| Below 10K | 14,057 | 2.03% (1.47–2.67%) | 1.99% (1.43–2.55%) | 13,953 | 2.64% (2.03–3.39%) |
| 10K–99,999 | 9,401 | 2.38% (1.71–3.05%) | 1.76% (1.16–2.37%) | 9,369 | 1.16% (0.45–1.94%) |
| 100K+ | 4,280 | 1.74% (0.81–2.73%) | 1.50% (0.67–2.32%) | 4,273 | 0.48% (−0.21 to +1.24%) |

Five cases in each task had no earlier follower count. The largest accounts still have high error, low local draft coverage (74.79%) and inconclusive update gains. Local update error fell by 1.42% on 20,267 cases with two counts and by 1.63% on 7,333 without a usable posting-date count. With **only views** and engagement removed, both methods fall back to their reference calculations and scored 0.06355 locally and 0.06041 in research. The February and March point gains were positive for all three changes.

* **Short histories.** The 359 drafts with 3–9 earlier results improved by 0.86% (0.03–1.61%) locally and 1.21% (0.12–2.18%) in research. The 318 updates with 5–9 pairs keep the earlier method. The account forecasts abstained on another 61 drafts and 134 updates below their minimum. These counts do not validate new-account forecasts.
* **Masked observations.** Show only five earlier observations on the first eligible posting in each creator-month, with no extra recent draft readings. On 2,527 drafts, local and research coverage was 84.25% and 80.02%. On 2,520 updates the corresponding coverage was 83.61% and 76.35%. Under the same masks of zero and two observations, both methods abstained. These are existing creators with less visible history. Decline precise odds with sparse records.
* **Earlier use.** Outside the creator-history study’s last-30 selection, the 9,738 drafts from 246 creators improved by 2.77% locally (2.10–3.51%) and 2.52% in research (1.96–3.10%). The 9,722 updates improved 1.37% locally (0.61–2.21%). Outside even the latest 90, there were 2,783 drafts and 2,782 updates from just 53 creators. Draft gains were 3.42% and 3.22%. The update gain was inconclusive at 0.37% (−1.06 to +1.56%). These masks select for future posting frequency. They are sensitivity checks only and never enter a prediction.

## What changed the decision

The [ledger](rounds.md) contains controls, repeated checks and incremental comparisons. Its 195 rows share data. Findings from other papers motivated tests only. See the [source audit](sources.md) for licenses, linkage, dates and availability, and the [selection record](selection.md) for exact candidates.

| Route and reason to test | Evidence beyond the matching incumbent | Decision |
|---|---|---|
| Earlier posts awaiting seven-day outcomes | The lagged day-one median shift alone cut rolling local draft error 1.56% (1.24–1.93%). It does not distinguish drafts on the same day. | Keep with the creator's own word-density slope. The slope alone on top of pace added 0.29% error reduction and 1.24 ranking points. |
| Stronger comparable selection and robust history | A duration, caption and sound adjustment improved local error 0.14%. Bounded averaging gained 0.31%. Calendar decay worsened it by 2.00%. Removing all but basic history from the pooled draft estimator worsened error 1.88% and ranking 6.48 points. | Preserve the existing comparable-post estimator. A fixed preference for denser text improved ranking in development but imposed a common direction chosen from restricted data. Exclude it from local use. |
| Song and hashtag charts, trend fit and momentum | The previous US seven-day board matched 774 hashtag and 276 music cases, with 613 literal topic matches outside hashtags. A board was available on 32,277 of 34,342 rolling drafts. Joint inclusion worsened error by 0.017%. Prior performance on shared songs and tags excluding the creator gained at most 0.003% individually. | Reject as model inputs. Rank measures attention in one market. Literal topic matches cannot establish that footage fits a trend. Missing prior charts remain unknown for ID features. The literal-match count is zero when no vocabulary can be checked. |
| Caption, soundtrack metadata, posting schedule and creator context | Adding caption metadata alone gained 0.11% and audio metadata gained 0.12%. Profile, time and cadence gave no material gains. A large combination missed the ranking guard. Adding more fields to the research finalist gained 0.11% in error. | Keep the reduced research combination. The extra fit improves interval score 1.03% versus the simple research pace shift. More text adjustments on top gained at most 0.34% error and 0.71 ranking points. |
| Transcript, speech, visual summary, affect, semantic trend fit | Separate 200K study with a disjoint creator fifth, 26,983 posts and 373 creators. Refit monthly from August through November 9, 2024. The combined proxy test worsened interval score 3.35% and Brier 3.31%. | Reject these proxies. Retrospective annotations may have unknown timing. No tested conclusion about raw media follows. |
| Original clips, audio quality and viewer retention | The [metadata audit](overlap.py) found 6 shared IDs among 57,960 Shofo rows, only 3 at compatible length. No sufficiently large joined raw-media, watch-time and week-outcome sample. | Blocked. Preserve the existing per-account media option when it wins on local history. |
| Day-one engagement and growth | Local engagement rates alone improved error 1.53%. Adding earlier growth and requiring complete inputs with sufficient history improved the whole policy 1.95%. Additional day-zero engagement, differences and velocity gained 0.14% over U9. Stacking the account correction on U9 gained 0.20%. | Keep the local correction and preserve research day one. No evidence that it should override an existing draft prior. |
| Adaptive ranges and low-data safeguards | Delayed corrections by account, depth or overall recent errors missed the loss thresholds. On 2,698 masked updates, 10% wider research ranges covered 80.39%, but interval score deteriorated 1.11%. Even after the local update correction, adapting widths gained 0.70% on interval score. | Keep the tested local scale and existing research widths. Avoid precise odds for short histories. |
| Exact-hour, promoted, alternative-platform and randomized edit comparisons | Missing synchronized, labeled observations with equivalent target definitions. Apparent creator cold starts can be caused by missing earlier records. | Blocked. The [reference report](../cycle/final.json) includes the day-one and day-14 draft controls. Eligibility tests preserve these unchanged routes. |

## Reproduction and checkpoint

[Reference study](https://github.com/aliameryassine-bit/Ali-Yassine-Virality-Forecaster/tree/b58317ea840a425c91a112cf2946fdf5512358c5/benchmarks/cycle) · [Predeclared rules](https://github.com/aliameryassine-bit/Ali-Yassine-Virality-Forecaster/blob/610a749044178e246a13860fa103567b7f286bc1/benchmarks/investigation/protocol.md) · [Frozen study snapshot](https://github.com/aliameryassine-bit/Ali-Yassine-Virality-Forecaster/tree/5635db4ac106062fec08093c6b21eefdd26aae39/benchmarks/investigation) · [ChatGPT ZIP](https://raw.githubusercontent.com/aliameryassine-bit/Ali-Yassine-Virality-Forecaster/main/downloads/ali-yassine-virality-forecaster-chatgpt-skill.zip) · [Claude ZIP](https://raw.githubusercontent.com/aliameryassine-bit/Ali-Yassine-Virality-Forecaster/main/downloads/ali-yassine-virality-forecaster-claude-skill.zip)

The [study lock](lock.json) records the inputs frozen before evaluation. The [package manifest](packaged-files.json) separately checks the distributed code, display labels, documentation used by the benchmark and the original lock. To verify the untouched scientific record, run the hash check in the frozen worktree below. Replaying a known sample checks reproducibility only.

Use a full Git clone with the pinned reference and study commits. Start in the repository root in an isolated Python 3.12 environment. Obtain the data under their respective noncommercial terms. Keep the arrays and original data outside the repository. The public [cards and immutable revisions](sources.md), [panel checksums](../cycle/panel.py) and [additional checksums](signals.py) define the inputs. Place the 1M videos, creator_daily and engagement_daily parquet files in `full/`, the 200K videos and engagement_daily files in `small/`, and trending_hashtags and trending_music in `trend/` under DATA. The optional Shofo overlap check needs only its pinned `metadata.parquet` directly under DATA.

```sh
DATA=/absolute/path/to/data
WORK=/absolute/path/to/new-output
mkdir -p "$WORK"
python3 -m pip install numpy==2.3.5 pyarrow==26.0.1 scikit-learn==1.8.0 scipy==1.17.0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
git worktree add --detach "$WORK/study" 5635db4ac106062fec08093c6b21eefdd26aae39
(cd "$WORK/study" && python3 benchmarks/investigation/freeze.py)
git worktree add --detach "$WORK/reference" b58317ea840a425c91a112cf2946fdf5512358c5
(cd "$WORK/reference" && python3 benchmarks/cycle/run.py final "$DATA" "$WORK/replayed" --workers 5)
cmp benchmarks/cycle/final.json "$WORK/replayed/final.json"
bash benchmarks/investigation/replay.sh "$DATA" "$WORK/research" development
cmp benchmarks/investigation/rounds.md "$WORK/research/rounds.md"
cmp benchmarks/investigation/development.json "$WORK/research/development.json"
cmp benchmarks/investigation/research_update_rolling.json "$WORK/research/U9.json"
bash benchmarks/investigation/replay.sh "$DATA" "$WORK/research" reserved
cmp benchmarks/investigation/reserved.json "$WORK/research/reserved.json"
export PYTHONPATH="$PWD/benchmarks/investigation:$PWD/benchmarks/cycle:$PWD/skills/virality-forecaster/scripts"
python3 benchmarks/audit_reserve.py "$DATA" "$WORK/research"
cmp benchmarks/investigation/sensitivity.json "$WORK/research/sensitivity.json"
# Optional metadata-only check
python3 benchmarks/investigation/overlap.py "$DATA"
```

[replay.sh](replay.sh) records the exact sequence of fits, checks and output names. Each trial writes a JSON report plus a local prediction array. The serialized research fit is checked against the training runtime and the packaged file. Numerical libraries on different architectures may vary at the last decimal. The reserved phase refuses a changed lock or an existing final array. A repeated run of these data is a reproduction, never another holdout. The extra account-weighted and small-history intervals in [audit_reserve.py](../audit_reserve.py) were computed after selection. The script confirms equality to every locked overall loss and that all earlier research parameters stayed unchanged.

The reference JSON SHA-256 is `999704c9c976058a41b4e3a2422db0a68fd9dfe08a34fb453b047bcc0aeeb771`. The two rolling baseline prediction files had SHA-256 `c5f63869aeee951f6ad68df8071e208d71b2a253988f179f049d78ad0f3495a9` (D9) and `38124e9b56ae1f59c71b4bf7c078970d8a836a59c01f663ff9efefd22af4ead5` (U9). The study found agreement to absolute tolerance 1e-11 between the installed calculations and the public development reconstruction on 927 drafts and 852 fitted updates across 25 creators.

For the software checks, use Python 3.9 or 3.12 with NumPy, Pillow and FFmpeg. The installation tests extract both downloads, remove the research parameters while checking the local forecasts, then restore them and exercise research forecasts. They cover pending histories, draft forecasts, snapshots, updates and both replays. The transfer test starts a forecast in each package and restores it in the other for updating and scoring. Synthetic fixtures check software behavior only. These tests run the packaged code independently of the hosted chat interfaces.

```sh
unset PYTHONPATH
python3 -m unittest discover -s tests
python3 tests/run_tests.py
python3 skills/virality-forecaster/scripts/vforecast.py selftest
python3 tools/build_skill.py --check
python3 tools/check_install.py
sha256sum downloads/*-skill.zip
```

| Download | SHA-256 |
|---|---|
| ChatGPT | `dcb595e58d9dfc0b6e052de1906dc81a4d1136042cdb6b2f0e39350e4fde2f69` |
| Claude | `b9f69881165a419f84233f53d6cb386a041eefdd1e26644787d8216f151930d0` |

## Where to resume

The strongest feasible timing, comparison, text, early engagement and calibration changes were tested separately and together. The remaining incremental combinations missed the predeclared threshold or required unavailable inputs. The reserved comparison is now spent. No independent panel with timestamped clips, consistent week outcomes and reliable promotion status was verified. This is a limit of the evidence.

**Next experiment.** Freeze 0.6.0 on a later, consented panel that includes creators from their first post. Record UTC publication and observation times, geographic market, follower count, original clip, audio ID, pre-publication transcript and overlay, pre-upload chart snapshot, all promotion start times, and matched 1h, 3h, 24h and 168h counters plus early watch time and completion. Separate organic from promoted posts, platforms, view definitions and age windows. On earlier accounts, test one pre-publication feature first, the opening three seconds' visual similarity to the creator's earlier clips with day-seven results, above the local pace and text forecast. Test audio and transcript similarity separately. For updates, compare the locked day-one estimator with and without early retention. Reserve later creators before fitting, run the same loss and ranking rules and leave the final comparison unopened until selection. Randomize comparable audiences for any claim about edits.
