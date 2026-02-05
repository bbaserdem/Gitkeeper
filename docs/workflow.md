# Main Workflow

## Setup
- Create config file at `$XDG_CONFIG_HOME/gitkeeper/config.toml` or `~/.config/gitkeeper/config.toml`.
- Set `root`, `db_path`, and `ignore` patterns.
- Ensure Syncthing syncs the DB file path across machines.

## Scan
- Run `gitkeeper scan`.
- The tool finds repos under the root and records:
  - repo paths and categories
  - remotes and branch upstreams
  - primary branch in repo root
  - worktrees and HEAD SHAs

## Apply
- Run `gitkeeper apply`.
- The tool:
  - aborts if a Syncthing conflict file is found
  - creates missing category directories
  - clones missing repos using the upstream remote of the primary branch
  - checks out the primary branch at repo root
  - creates missing worktrees
  - syncs remotes and branch upstreams
  - removes worktree directories if removed in DB
  - prompts before deleting repos if tombstoned

## Status
- Run `gitkeeper status`.
- Shows drift summary by default.
- Use `--verbose` for per-repo details.
- Use `--git-status` for dirty and ahead/behind info.

## Utilities
- `gitkeeper pull-all` runs `git fetch` and `git pull --ff-only` across repo and worktrees.
- `gitkeeper open-worktrees` creates worktrees for all `origin` remote branches.

## Failure Modes
- Missing upstream for primary branch: apply warns and skips repo.
- Dirty worktree: pull-all skips and reports.
- Syncthing conflict: tool warns and exits.

