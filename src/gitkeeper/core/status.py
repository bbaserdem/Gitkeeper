from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Tuple

from pathspec import PathSpec

from .db import Database
from .git import get_remotes, get_worktrees, is_repo, is_dirty
from .scan import discover_repos

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DriftReport:
    missing_repos: List[str]
    extra_repos: List[str]
    missing_worktrees: List[str]
    extra_worktrees: List[str]
    remote_diffs: List[str]
    dirty_paths: List[str]


def status_report(root: Path, ignore_patterns: Iterable[str], db_path: Path, include_git: bool) -> DriftReport:
    ignore = PathSpec.from_lines("gitwildmatch", ignore_patterns)
    db = Database(db_path)
    db.migrate()

    db_repos = {row["relative_path"]: row for row in db.list_repos()}
    local_repo_pairs = discover_repos(root, ignore)
    local_repos = {}
    for cat, path in local_repo_pairs:
        if cat == ".":
            rel = path.name
        else:
            rel = f"{cat}/{path.name}"
        local_repos[rel] = path

    missing_repos = sorted(set(db_repos.keys()) - set(local_repos.keys()))
    extra_repos = sorted(set(local_repos.keys()) - set(db_repos.keys()))

    missing_worktrees: List[str] = []
    extra_worktrees: List[str] = []
    remote_diffs: List[str] = []
    dirty_paths: List[str] = []

    for rel_path, repo in db_repos.items():
        repo_path = root / rel_path
        if not repo_path.exists():
            continue
        if not is_repo(repo_path):
            continue

        db_worktrees = {row["relative_path"] for row in db.list_worktrees(repo["repo_uuid"])}
        try:
            current_worktrees = get_worktrees(repo_path)
        except Exception:
            current_worktrees = []
        local_worktrees = set()
        for wt in current_worktrees:
            if wt.path.resolve() == repo_path.resolve():
                continue
            try:
                rel = wt.path.relative_to(repo_path)
            except ValueError:
                continue
            local_worktrees.add(str(rel))

        for wt in sorted(db_worktrees - local_worktrees):
            missing_worktrees.append(f"{rel_path}:{wt}")
        for wt in sorted(local_worktrees - db_worktrees):
            extra_worktrees.append(f"{rel_path}:{wt}")

        db_remotes = {row["remote_name"]: row for row in db.list_remotes(repo["repo_uuid"])}
        local_remotes = get_remotes(repo_path)
        for name, row in db_remotes.items():
            local = local_remotes.get(name)
            if not local:
                remote_diffs.append(f"{rel_path}:{name} missing")
                continue
            if local.get("fetch") != row["fetch_url"]:
                remote_diffs.append(f"{rel_path}:{name} fetch url differs")
            if row["push_url"] and local.get("push") != row["push_url"]:
                remote_diffs.append(f"{rel_path}:{name} push url differs")
        for name in local_remotes.keys():
            if name not in db_remotes:
                remote_diffs.append(f"{rel_path}:{name} extra")

        if include_git:
            if is_dirty(repo_path):
                dirty_paths.append(rel_path)
            for wt in current_worktrees:
                if wt.path.resolve() == repo_path.resolve():
                    continue
                if is_dirty(wt.path):
                    try:
                        rel = wt.path.relative_to(repo_path)
                        dirty_paths.append(f"{rel_path}:{rel}")
                    except ValueError:
                        dirty_paths.append(str(wt.path))

    db.close()

    return DriftReport(
        missing_repos=missing_repos,
        extra_repos=extra_repos,
        missing_worktrees=missing_worktrees,
        extra_worktrees=extra_worktrees,
        remote_diffs=remote_diffs,
        dirty_paths=dirty_paths,
    )
