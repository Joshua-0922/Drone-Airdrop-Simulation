#!/usr/bin/env bash
# Bring an OLD-NAME branch up to date with origin/main WITHOUT rename-induced conflicts.
#
#   scripts/merge_main_airdrop.sh <branch>        (branch = name on origin, e.g. junsang)
#
# How: the merge base and the branch tip are both passed through
# migrate_to_airdrop.py, then merged with origin/main using the transformed base.
# The rename therefore never appears as a change on either side; only real
# content edits can conflict. Result goes to a NEW branch `<branch>-airdrop` in a
# new worktree next to this repo (`../airdrop-merge-<branch>`); the original
# branch and origin are not modified. Nothing is pushed.
#   - clean: the worktree already holds the finished merge commit.
#   - conflicts: files hold <<<<<<< markers, MERGE_HEAD is set; resolve, then
#     `git add -A && git commit`.
set -euo pipefail
B=${1:?usage: $0 <branch-on-origin>}
ROOT=$(git rev-parse --show-toplevel); WT="$(dirname "$ROOT")/airdrop-merge-$B"
git fetch -q origin
git rev-parse -q --verify "origin/$B" >/dev/null || { echo "origin/$B not found" >&2; exit 1; }
[ -e "$WT" ] && { echo "already exists: $WT" >&2; exit 1; }
TMP=$(mktemp -d)
if [ -n "${MIGRATE_SCRIPT:-}" ]; then cp "$MIGRATE_SCRIPT" "$TMP/migrate.py"   # override (testing)
else git show origin/main:scripts/migrate_to_airdrop.py > "$TMP/migrate.py"; fi

transform() {  # $1 = commit, $2 = worktree path; leaves a detached worktree holding one transform commit
  git worktree add -q --detach "$2" "$1"
  ( cd "$2" && python3 -I "$TMP/migrate.py" >/dev/null && git add -A &&
    git -c commit.gpgsign=false commit -q --allow-empty -m "refactor: apply airdrop rename (migration)" )
}

M=$(git merge-base origin/main "origin/$B")
transform "$M" "$TMP/base"; MP=$(git -C "$TMP/base" rev-parse HEAD)
transform "origin/$B" "$WT"
git worktree remove --force "$TMP/base"

cd "$WT"; git switch -q -c "$B-airdrop"
set +e; OUT=$(git merge-tree --write-tree --name-only --merge-base="$MP" HEAD origin/main); RC=$?; set -e
T=$(printf '%s\n' "$OUT" | head -1)
if [ "$RC" -eq 0 ]; then
  C=$(git -c commit.gpgsign=false commit-tree "$T" -p HEAD -p origin/main -m "Merge origin/main into $B (airdrop rename applied to merge base)")
  git reset -q --hard "$C"
  echo "No conflicts. Merge commit $(git rev-parse --short HEAD) on branch $B-airdrop in $WT"
else
  git -c commit.gpgsign=false merge -s ours --no-commit --no-ff origin/main >/dev/null
  git read-tree --reset -u "$T"
  echo "Genuine content conflicts (resolve markers, then: git add -A && git commit) in $WT:"
  printf '%s\n' "$OUT" | awk 'NR>1 && /^$/ {exit} NR>1'
fi
