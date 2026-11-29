#!/usr/bin/env bash
# The final measurement (docs/study/50-final-deploy-checklist.md section 5), in the same
# order and with the same scripts, on small stand-in sets from the development sets
# (eval/rehearsal_sets.py): every step runs once before it runs on the test sets, and no
# test item is read. About $1-2 (rerankers, agent, judges, 20 answers). Run from backend/
# with the local OpenSearch up and the local index built:
#   cd backend && AWS_PROFILE=<profile> ../eval/rehearse_final.sh
# Then undo what it wrote: ../eval/rehearse_final.sh --clean
set -euo pipefail
E=../eval
D=../data/eval
GEN=rehearsal_gen REAL=rehearsal_real SUPP=rehearsal_supp UNANS=rehearsal_unanswerable
VERSION=rehearsal-final

if [[ "${1:-}" == "--clean" ]]; then
  uv run python $E/rehearsal_sets.py --remove
  rm -rf "$D/results/retrieval-70docs/"rehearsal_* "$D/results/answers/$VERSION" \
         "$D/results/answers/yesno-$VERSION.csv"
  git checkout -- "$D/SHA256SUMS" "$D/results/repool.json"  # repool records the sets it pooled
  git status --short -- "$D"
  exit 0
fi

uv run python $E/rehearsal_sets.py
# 1. every system on every part (the list repool --final requires)
SYSTEMS=$(uv run python -c "import sys; sys.path.insert(0, '$E'); from repool import FINAL_SYSTEMS; print(' '.join(FINAL_SYSTEMS))")
for s in $GEN $REAL $SUPP; do
  uv run python $E/run_retrieval.py --set $D/$s.jsonl --systems $SYSTEMS
done
# 2. pool with all of them, then re-score (dry run first: it stops if a file is missing)
uv run python $E/repool.py --final --dry-run --sets $GEN $REAL $SUPP
uv run python $E/repool.py --final --sets $GEN $REAL $SUPP
# 3. the summaries again (repool re-scores the rows, not summary.*), and the combined one
for s in $GEN $REAL $SUPP; do
  uv run python $E/run_retrieval.py --set $D/$s.jsonl
done
uv run python $E/run_retrieval.py --set $D/$GEN.jsonl $D/$REAL.jsonl
# 4. answers, by part, then their slices and the yes/no openers to read
uv run python $E/answers.py --set fresh --fresh-sets $GEN $REAL $SUPP $UNANS --version $VERSION
uv run python $E/answer_slices.py $VERSION $GEN $REAL $SUPP
uv run python $E/yesno.py --count $VERSION
echo "rehearsal done: read the summaries above, then ../eval/rehearse_final.sh --clean"
