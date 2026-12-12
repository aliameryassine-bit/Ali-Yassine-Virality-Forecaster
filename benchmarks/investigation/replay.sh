#!/usr/bin/env bash
# Run from the repository root with the approved public research files outside the checkout.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
study=benchmarks/investigation
export PYTHONPATH="$PWD/$study:$PWD/benchmarks/cycle:$PWD/skills/virality-forecaster/scripts${PYTHONPATH:+:$PYTHONPATH}"
DATA=${1:?Pass the directory of parquet files}
WORK=${2:?Pass a new research output directory}
mode=${3:-development}
python3 "$study/freeze.py"
if [[ "$mode" == "reserved" ]]; then
    python3 "$study/signals.py" final "$DATA" "$WORK" --workers 5
    python3 "$study/evaluate.py" "$WORK"
    exit
fi
[[ "$mode" == development ]]
python3 tools/prepare_cycle.py "$DATA" "$WORK" --workers 6
LEARN=$PWD/benchmarks/cycle/learn.py
(cd "$WORK"; python3 "$LEARN" combined D9; python3 "$LEARN" base U9)
python3 "$study/signals.py" development "$DATA" "$WORK"
python3 "$study/signals.py" content "$DATA" "$WORK"
python3 "$study/edge.py" "$DATA" "$WORK"
python3 "$study/account.py" "$WORK" live smooth length match tempo spread pace robust
python3 "$study/research.py" "$WORK" D live pulse profile cadence clock prior_rates hashtags sound fit hashtags+sound+fit caption audio style history
python3 "$study/research.py" "$WORK" U clock format profile live download whatsapp chart
python3 "$study/alternatives.py" "$WORK" A shape words density joint rich short rate dispersion
python3 "$study/alternatives.py" "$WORK" R live cautious light shape words density joint rich short rate dispersion
python3 "$study/research.py" "$WORK" C empty speech content affect semantic hashtags+sound+fit caption+audio content+speech+affect+semantic content+speech+affect+semantic+hashtags+sound+fit+caption+audio
python3 "$study/research.py" "$WORK" D caption+audio caption+audio+style+hashtags+sound+fit live+caption+audio live+caption+audio+style+profile+clock+cadence+prior_rates+hashtags+sound+fit
python3 "$study/research.py" "$WORK" U clock+format+profile+live+chart+download+whatsapp
python3 "$study/updates.py" "$WORK"
python3 "$study/alternatives.py" "$WORK" A live live+density live+joint live+rate live+joint+density
python3 "$study/alternatives.py" "$WORK" R live+density live+joint live+rate
python3 "$study/research.py" "$WORK" D yesterday fresh live+yesterday+fresh density live+density+caption+audio tagheat trackheat trackheat+tagheat+sound+hashtags+fit live+density+caption+audio+tagheat+trackheat+fresh+yesterday
python3 "$study/research.py" "$WORK" U open delta velocity open+delta+velocity open+delta+velocity+download+whatsapp+profile+format
for script in combine portable compact finalists challenge; do
    python3 "$study/$script.py" "$WORK"
done
python3 "$study/export.py" "$WORK" "$WORK/fit.json"
cmp "$WORK/fit.json" skills/virality-forecaster/scripts/research_trees.json
python3 "$study/transport.py" "$DATA"
python3 "$study/record.py" "$WORK"
