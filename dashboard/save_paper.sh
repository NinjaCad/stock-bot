#!/bin/bash
# Adds the newest trading day to record.jsonl on the paper-trading branch. Run by .github/workflows/pages.yml.
set -euo pipefail
cd "$(dirname "$0")/.."
branch=paper-trading
work=$(mktemp -d)/record

found=0
git ls-remote --exit-code origin "refs/heads/$branch" > /dev/null || found=$?
start=""
if [ "$found" -eq 0 ]; then
  git fetch --quiet --depth=1 origin "$branch"
  git worktree add --quiet --detach "$work" FETCH_HEAD
elif [ "$found" -eq 2 ]; then   # 2 means the branch does not exist yet; any other failure must not restart the record
  git worktree add --quiet --orphan -b "$branch" "$work"
  start="--start"
else
  echo "Could not reach the record" >&2; exit 1
fi

record="$work/record.jsonl"
if [ -f "$record" ]; then cp "$record" "$work.before"; else : > "$work.before"; fi
python3 dashboard/paper.py "$record" $start
# Stop if any earlier line changed.
python3 -c 'import sys; a, b = (open(p, "rb").read() for p in sys.argv[1:]); sys.exit(not b.startswith(a))' "$work.before" "$record"

git -C "$work" add record.jsonl
if ! git -C "$work" diff --cached --quiet; then
  git -C "$work" -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
    commit --quiet -m "Record $(tail -n 1 "$record" | cut -d'"' -f4)"
  git -C "$work" push --quiet origin "HEAD:refs/heads/$branch"   # never forced
fi
mkdir -p dashboard/.cache
cp "$record" dashboard/.cache/paper.jsonl   # the page only shows what was saved
