# Creator guide

[Install in Claude](../README.md#install) · [Start with an export](#start-with-an-export) · [Compare hooks](#compare-hooks) · [Update](#update-after-posting) · [Score](#score-the-outcome)

## Start with an export

Use one account, one platform, one type of distribution and one final observation window. For example, collect organic TikToks with views measured seven days after publication. Save a separate file for boosted posts.

Use the [blank CSV](../examples/creator_template.csv) or inspect the [filled example](../examples/creator_history.csv). Keep one stable ID per video. If you have only a few results, ask for a broad comparison. The view model needs at least three settled posts. With fewer than ten, treat the estimate as provisional and avoid precise odds.

| Information | What it contributes |
|---|---|
| Publication date, duration and seven-day views | Establish the account baseline and find comparable posts. |
| Caption, on-screen text and sound ID | Identify similarities among the creator's own uploads. |
| First-day views on recent uploads | Show how the account has been performing while their final counts are still pending. |
| Early likes, shares, saves and comments | Help estimate remaining growth after the new video is published. |

Keep `views` blank until the total is known. A posting-date reading goes in `views_day0`. Keep it separate from an exact one-hour or three-hour reading. Use the same sampling schedule throughout. See the [complete format reference](../skills/virality-forecaster/references/data-formats.md).

## Local setup

Run these commands from the repository root in a POSIX shell. Use Python 3.9 or later. NumPy runs the forecast. Video inspection also needs Pillow and the `ffmpeg` and `ffprobe` executables.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install numpy pillow
VF=skills/virality-forecaster/scripts/vforecast.py
D=virality-data/coffee-walkthrough
python3 "$VF" profile --data "$D" --platform tiktok --history examples/creator_history.csv
```

The commands below use the same shell and fictional account. For a real post, change the folder, history and judgment together.

### Record a draft forecast

```sh
python3 "$VF" forecast --data "$D" --judge examples/judge_sample.json --goal 10K
```

The forecast is logged under the ID in the judgment. Use `--no-log` to try a scenario without saving it. The [rubric](../skills/virality-forecaster/references/rubric.md) explains how to score a draft before seeing its performance.

**Reading the result.** The sample median is about 7,000 views. The 80% interval runs from roughly 3,600 to 18,000. The goal of 10,000 is plausible, although most of the estimated probability is below it. On a real account, compare the probability with the account base rate and review the confidence notes.

### Inspect a private clip

```sh
AV=skills/virality-forecaster/scripts/analyze_video.py
python3 "$AV" draft.mp4 --out "$D/analysis/my-draft" --transcribe off
```

Replace `draft.mp4` with your local file and `my-draft` with the video ID. The analysis samples frames, measures motion and checks the audio track. Use `--transcript-file` for a transcript you already have. Optional speech engines may download models. To index a directory of clips named by video ID, use `--index-dir videos --out "$D/analysis"`. The forecaster checks whether media matching has helped this account before applying it.

## Compare hooks

Ask Claude to judge each pair in both orders. Keep the audience, promise and payoff the same. Look closely at where the openings differ and how many comparisons reverse when the order changes.

```sh
python3 "$VF" rank --data "$D" --pairs examples/pairs_sample.json
python3 "$VF" forecast --data "$D" --judge examples/judge_sample.json --goal 10K --edits
```

The second command changes one scoring assumption at a time. A higher estimated chance gives you an edit to test. Only a controlled comparison with viewers can measure its effect.

## Update after posting

A checkpoint needs a video ID, an age in minutes and the cumulative views at that moment. These example counts are fictional. Use the ID from the draft forecast to link the observations.

```sh
python3 "$VF" snapshot --data "$D" --video-id draft-moka-pot-myth --age-min 1440 \
  --views 6300 --views-day0 2400 --likes 390 --comments 18 --shares 52 --saves 33
python3 "$VF" nowcast --data "$D" --video-id draft-moka-pot-myth --goal 10K
```

A numeric update needs at least five settled posts with comparable checkpoints. For an exact one-hour or three-hour starting count, record that checkpoint separately and select `--growth-start 60` or `--growth-start 180`. Use the same convention when replaying. An incomplete history may support only a qualitative pace comparison.

## Score the outcome

Once the agreed window ends, record the observed count. In this example the video finished the week just below its goal.

```sh
python3 "$VF" resolve --data "$D" --video-id draft-moka-pot-myth --views 9450
python3 "$VF" scoreboard --data "$D"
```

A single miss tells you little about a probability forecast. Over a series of forecasts, check whether events given similar odds happen about that often. Also track how often actual views land inside the 80% range and how wide those ranges are.

## Check the account history

Use a separate folder for an evaluation. These commands restrict each forecast to information available at that point in time and keep original predictions intact.

```sh
CHECK=virality-data/coffee-replay
python3 "$VF" profile --data "$CHECK" --platform tiktok --history examples/creator_history.csv
python3 "$VF" backtest-drafts --data "$CHECK"
python3 "$VF" backtest-nowcast --data "$CHECK" --age-min 1440
```

For the sample's 29 drafts with ten or more earlier observations, the mean absolute log error is 0.20257, compared with 0.21033 for the recent median. Seven drafts with fewer observations appear separately. These numbers illustrate the commands. For measured performance see the [public benchmark](../benchmarks/README.md).

### Research use

The default `--model local` computes forecasts from account history. The optional `--model research` loads a numerical fit for noncommercial research on compatible TikToks. See the [terms and data sources](../skills/virality-forecaster/references/evidence.md#research-model-provenance). Keep research results separate from commercial creator advice.

### Protect your data

The default local data folder, `virality-data/`, is ignored by Git. It may contain captions, file paths, clips, transcripts and analytics. Treat exported archives as private. Share only the inputs you intend Claude to process. Keep private records out of issues, pull requests and public examples.
