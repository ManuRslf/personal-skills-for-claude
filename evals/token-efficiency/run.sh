#!/usr/bin/env bash
# One headless Claude Code run on a fresh copy of a base repo, plus post-run checks.
# Usage: BUDGET=10 bash run.sh <base_repo> <out_dir> <run_id> <prompt_file> [extra claude args...]
# Optional: SUBDIR=<folder Claude starts in>, CHECKS="<pnpm scripts>" (empty: none).
# Writes <out_dir>/raw/<run_id>.{jsonl,err,secs,patch,checks,*.log}; work copy in $WORK_ROOT/<run_id>/.
set -uo pipefail
base=$1 out=$2 id=$3 prompt_file=$4; shift 4
work="${WORK_ROOT:-$HOME/.cache/te-evals/work}/$id/$(basename "$base")"; raw="$out/raw"
mkdir -p "$raw" "$(dirname "$work")"; rm -rf "$work"; cp -a "$base" "$work"
base_sha=$(git -C "$work" rev-parse HEAD)
start=$(date +%s)
(cd "$work/${SUBDIR:-}" && claude -p "$(cat "$prompt_file")" --output-format stream-json --verbose \
  --permission-mode auto --no-session-persistence --max-budget-usd "${BUDGET:-10}" "$@" \
  </dev/null >"$raw/$id.jsonl" 2>"$raw/$id.err") || echo "claude exit $?" >>"$raw/$id.err"
echo $(( $(date +%s) - start )) >"$raw/$id.secs"
cd "$work" && git add -A -N . && git diff "$base_sha" >"$raw/$id.patch"
for c in ${CHECKS-typecheck test lint}; do
  if pnpm -s "$c" >"$raw/$id.$c.log" 2>&1; then echo "$c PASS"; else echo "$c FAIL"; fi
done >"$raw/$id.checks"
