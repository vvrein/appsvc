---
name: sync-microdevops-formula
description: >-
  Use this skill when the user asks to sync, copy, export, or open a PR with
  the current `appsvc` snapshot into `microdevops-com/microdevops-formula`.
---

# Sync `appsvc` snapshot to `microdevops-formula`

`appsvc` is developed in [github.com/vvrein/appsvc](https://github.com/vvrein/appsvc)
and periodically mirrored as a clean snapshot (no commit history) into the
`appsvc/` subdirectory of
[github.com/microdevops-com/microdevops-formula](https://github.com/microdevops-com/microdevops-formula).

## Repositories & paths

- **Upstream (source of truth):** `git@github.com:vvrein/appsvc.git` (branch `master`)
- **Downstream (PR target):** `git@github.com:microdevops-com/microdevops-formula.git` (base branch `master`, path `appsvc/`)
- **Typical local checkout:** `/home/vrein/work/github.com/microdevops-com/microdevops-formula` (clone there if missing; never disturb its current working branch or untracked files — always use a temporary `git worktree`).

## Procedure

### 1. Pre-flight checks on `vvrein/appsvc`
1. Verify `git status` in `appsvc` is clean and on `master` at the intended commit (`SHA=$(git rev-parse --short HEAD)`).
2. Ensure tests pass in `appsvc` before exporting.

### 2. Fetch downstream and check for unported drift
1. Fetch `origin` in the local `microdevops-formula` clone (or clone `git@github.com:microdevops-com/microdevops-formula.git` if not present):
   ```bash
   git -C /home/vrein/work/github.com/microdevops-com/microdevops-formula fetch origin
   ```
2. Inspect commits touching `appsvc/` on `origin/master` since the previous sync:
   ```bash
   git -C /home/vrein/work/github.com/microdevops-com/microdevops-formula log -n 10 --oneline origin/master -- appsvc/
   ```
3. **Stop and ask the user** if `origin/master` has any downstream-only commits to `appsvc/` that were not already incorporated into `vvrein/appsvc` — never silently overwrite someone else's merged changes.

### 3. Create an isolated worktree on `origin/master`
Never switch branches or clean untracked files in the main `microdevops-formula` working tree. Use a temporary worktree:
```bash
BRANCH="vvrein/appsvc-sync-$(git rev-parse --short HEAD)"
WT="/tmp/microdevops-formula-sync-$(git rev-parse --short HEAD)"
git -C /home/vrein/work/github.com/microdevops-com/microdevops-formula worktree add -b "$BRANCH" "$WT" origin/master
```

### 4. Export a clean snapshot (no history)
Replace `$WT/appsvc` with the exact tracked tree of `vvrein/appsvc` `HEAD` using `git archive` (this automatically excludes `.git`, `.venv`, `.pytest_cache`, `__pycache__`, and untracked files), then drop upstream-only files that do not belong inside the monorepo subdirectory:
```bash
rm -rf "$WT/appsvc"
mkdir -p "$WT/appsvc"
git archive HEAD | tar -x -C "$WT/appsvc"
rm -rf "$WT/appsvc/.agents" "$WT/appsvc/LICENSE"
```
Excluded from downstream:
- `.agents/` — workspace agent skills specific to the standalone `appsvc` repo.
- `LICENSE` — `microdevops-formula` already carries the same GPL v3 `LICENSE` at repo root; no formula subdirectory ships a duplicate.

### 5. Verify the exported snapshot
1. Check `git -C "$WT" status -s` and `git -C "$WT" diff --stat`:
   - Confirm **only** files under `appsvc/` changed.
   - Confirm no cache/venv/untracked/secret files leaked in.
2. Run pytest inside `$WT/appsvc` to verify the exported snapshot is self-contained and green:
   ```bash
   ~/python-venvs/appsvc/bin/python -m pytest -q "$WT/appsvc/tests" --ignore="$WT/appsvc/tests/test_emit.py"
   ```

### 6. Commit, push branch, and open PR
1. Commit as a single snapshot commit on `$BRANCH` citing the exact upstream `vvrein/appsvc` SHA (include the `Co-Authored-By:` trailer):
   ```bash
   git -C "$WT" add -A appsvc/
   git -C "$WT" commit -m "chore(appsvc): sync snapshot from vvrein/appsvc@<shortsha>"
   ```
2. Push `$BRANCH` to `origin` (`microdevops-com/microdevops-formula`):
   ```bash
   git -C "$WT" push -u origin "$BRANCH"
   ```
3. Create the PR against `master` using `gh pr create --repo microdevops-com/microdevops-formula --base master --head "$BRANCH"`:
   - State clearly that this is a snapshot sync from `https://github.com/vvrein/appsvc` at commit `<shortsha>` (no history).
   - Summarize the user-facing changes (from `CHANGELOG.md` since the previous sync commit).
   - Report the test verification run.

### 7. Clean up the temporary worktree
```bash
git -C /home/vrein/work/github.com/microdevops-com/microdevops-formula worktree remove "$WT"
```
(Delete the local branch `$BRANCH` as well if no further edits are needed: `git -C ... branch -D "$BRANCH"`.)
