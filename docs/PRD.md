# Gitkeeper PRD

## Overview
Gitkeeper is a CLI tool that keeps git repositories organized and consistent across multiple machines by syncing a small SQLite database through an external file sync system (Syncthing). It scans a single repo root directory, records repo structure, remotes, branch upstreams, and worktrees, and applies that state on another machine.

## Problem Statement
Multi-machine workflows with git repos often drift because repositories change frequently and file syncing full repos is error-prone. Users forget to pull updates before working on another machine, leading to rebases and merges. Gitkeeper solves this by syncing only metadata and recreating repositories and worktrees to mirror the source machine.

## Goals
- Discover repositories in a single root and store their structure in a database.
- Recreate repositories and worktrees on other machines using the database.
- Sync repo-local git configuration for remotes and branch upstreams.
- Provide safe utilities to update repos and open worktrees.
- Keep the CLI interactive and explicit for potentially destructive steps.

## Non-Goals
- No background daemon or auto sync in v1.
- No cloud syncing of repositories themselves.
- No Windows support in v1.
- No encryption or telemetry.
- No destructive git maintenance commands.

## Users
- Developers with multiple computers.
- Users who keep repos organized under a single root directory.

## Assumptions
- All machines use the same root path.
- Git version is >= 2.30.
- Python version is >= 3.12.
- Syncthing handles DB file syncing.
- Primary worktree is always the repo root.

## Success Criteria
- Scanning populates DB with repo state and worktrees.
- Apply recreates missing repos and worktrees and mirrors remotes.
- No unexpected deletions without user confirmation.
- Users can recover from drift with a single `scan` then `apply`.

## Key Features
- `scan` to record repo state.
- `apply` to restore repo and worktree state.
- `status` to show drift summary.
- `pull-all` with `--ff-only` behavior.
- `open-worktrees` to create worktrees for all `origin` branches.

## Key Constraints
- Database is single SQLite file and is synced externally.
- DB conflicts via Syncthing stop execution and show a warning.
- No concurrent DB merge support.
- Git config writes are repo-local only.

## Risks and Mitigations
- Syncthing conflicts. Mitigation: detect `sync-conflict` suffix and abort.
- Missing upstream info. Mitigation: warn and skip cloning.
- Dirty worktrees during pull. Mitigation: skip and report.

## Future Scope
- Daemon mode for auto scan/apply.
- Host-specific overrides.
- Optional non-interactive mode.

