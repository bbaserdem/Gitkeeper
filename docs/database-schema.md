# Database Schema

## Overview
The database is a SQLite file synced across machines. It stores the minimal metadata needed to recreate repos and worktrees.

## Schema Versioning
- `meta` table contains a single integer `schema_version`.
- Migrations are applied in order using SQL files in the package.

## Tables

### meta
- `schema_version` INTEGER

### repos
- `repo_uuid` TEXT PRIMARY KEY
- `category` TEXT
- `repo_name` TEXT
- `relative_path` TEXT
- `origin_url` TEXT NULL
- `default_branch` TEXT NULL
- `primary_branch` TEXT NULL
- `created_at` TEXT
- `updated_at` TEXT

### remotes
- `repo_uuid` TEXT
- `remote_name` TEXT
- `fetch_url` TEXT
- `push_url` TEXT NULL

### branches
- `repo_uuid` TEXT
- `branch_name` TEXT
- `upstream_remote` TEXT NULL
- `upstream_merge` TEXT NULL

### worktrees
- `repo_uuid` TEXT
- `branch_name` TEXT
- `relative_path` TEXT
- `head_sha` TEXT
- `created_at` TEXT
- `updated_at` TEXT

### tombstones
- `repo_uuid` TEXT
- `deleted_at` TEXT
- `reason` TEXT NULL

## Notes
- `primary_branch` is the branch checked out at the repo root worktree.
- `worktrees.relative_path` is relative to the repo root, for example `worktrees/feature-x`.
- Tombstones are created only by explicit delete operations, not by absence.

## Repo UUID Strategy
- `repo_uuid = SHA-256(origin_url)` when origin exists.
- If origin missing, use `SHA-256(relative_path)`.

