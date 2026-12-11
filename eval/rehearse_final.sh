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

# repool writes the sets' checksums and its log: kept aside here and put back by --clean,
# never reset from git (a real, uncommitted pooling of the test sets would be lost)
KEEP=(SHA256SUMS results/repool.json)
BACKUP=$D/.rehearsal-backup

if [[ "${1:-}" == "--clean" ]]; then
  [[ -d "$BACKUP" ]] || { echo "no $BACKUP: nothing to put back"; exit 1; }
  uv run python $E/rehearsal_sets.py --remove
  rm -rf "$D/results/retrieval-70docs/"rehearsal_* "$D/results/answers/$VERSION" \
         "$D/results/answers/yesno-$VERSION.csv"
  for f in "${KEEP[@]}"; do cp "$BACKUP/$(basename "$f")" "$D/$f"; done
  rm -rf "$BACKUP"
  git status --short -- "$D"
  exit 0
fi

[[ -d "$BACKUP" ]] && { echo "$BACKUP exists: run --clean after the last rehearsal first"; exit 1; }
mkdir -p "$BACKUP"
for f in "${KEEP[@]}"; do cp "$D/$f" "$BACKUP/"; done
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
# 5. README's tables, as they will be printed from the test sets' summaries
uv run python $E/report_tables.py --sets $GEN $REAL $SUPP
echo "rehearsal done: read the summaries above, then ../eval/rehearse_final.sh --clean"
