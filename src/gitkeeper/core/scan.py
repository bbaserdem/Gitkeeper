from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, List, Tuple

from pathspec import PathSpec

from .db import Database
from .git import get_branch_upstreams, get_default_branch, get_head_branch, get_remotes, get_worktrees, head_sha, is_repo
from .models import BranchRecord, RemoteRecord, RepoRecord, WorktreeRecord

logger = logging.getLogger(__name__)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def discover_repos(root: Path, ignore: PathSpec) -> List[Tuple[str, Path]]:
    repos: List[Tuple[str, Path]] = []
    if not root.exists():
        return repos
    for entry in root.iterdir():
        if not entry.is_dir():
            continue
        rel_entry = entry.name
        if ignore.match_file(rel_entry):
            continue
        if is_repo(entry):
            repos.append((".", entry))

    for category in root.iterdir():
        if not category.is_dir():
            continue
        rel_category = category.name
        if ignore.match_file(rel_category):
            continue
        for repo_dir in category.iterdir():
            if not repo_dir.is_dir():
                continue
            rel_repo = f"{rel_category}/{repo_dir.name}"
            if ignore.match_file(rel_repo):
                continue
            if repo_dir.name == "worktrees":
                continue
            if is_repo(repo_dir):
                repos.append((rel_category, repo_dir))
    return repos


def scan_to_db(root: Path, ignore_patterns: Iterable[str], db_path: Path) -> None:
    ignore = PathSpec.from_lines("gitwildmatch", ignore_patterns)
    db = Database(db_path)
    db.migrate()

    for category, repo_dir in discover_repos(root, ignore):
        repo_name = repo_dir.name
        if category == ".":
            relative_path = repo_name
        else:
            relative_path = f"{category}/{repo_name}"
        remotes = get_remotes(repo_dir)
        origin_url = remotes.get("origin", {}).get("fetch")
        repo_uuid = _hash(origin_url or relative_path)
        default_branch = get_default_branch(repo_dir)
        primary_branch = get_head_branch(repo_dir)

        repo = RepoRecord(
            repo_uuid=repo_uuid,
            category=category,
            repo_name=repo_name,
            relative_path=relative_path,
            origin_url=origin_url,
            default_branch=default_branch,
            primary_branch=primary_branch,
        )

        now = _now()
        db.upsert_repo(repo, created_at=now, updated_at=now)

        remote_records = []
        for name, urls in remotes.items():
            remote_records.append(
                RemoteRecord(
                    repo_uuid=repo_uuid,
                    remote_name=name,
                    fetch_url=urls.get("fetch") or "",
                    push_url=urls.get("push"),
                )
            )
        db.replace_remotes(repo_uuid, remote_records)

        branch_records = []
        for branch, (up_remote, up_merge) in get_branch_upstreams(repo_dir).items():
            branch_records.append(
                BranchRecord(
                    repo_uuid=repo_uuid,
                    branch_name=branch,
                    upstream_remote=up_remote,
                    upstream_merge=up_merge,
                )
            )
        db.replace_branches(repo_uuid, branch_records)

        worktree_records = []
        for wt in get_worktrees(repo_dir):
            if wt.detached:
                continue
            if wt.path.resolve() == repo_dir.resolve():
                continue
            if not wt.branch:
                continue
            try:
                relative = wt.path.relative_to(repo_dir)
            except ValueError:
                logger.warning("Skipping worktree outside repo root: %s", wt.path)
                continue
            branch_name = wt.branch
            if branch_name.startswith("refs/heads/"):
                branch_name = branch_name[len("refs/heads/") :]
            worktree_records.append(
                WorktreeRecord(
                    repo_uuid=repo_uuid,
                    branch_name=branch_name,
                    relative_path=str(relative),
                    head_sha=head_sha(wt.path),
                )
            )
        db.replace_worktrees(repo_uuid, worktree_records, created_at=now, updated_at=now)

    db.commit()
    db.close()
