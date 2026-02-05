from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable

from pathspec import PathSpec

from .db import Database
from .git import (
    branch_exists,
    fetch,
    get_worktrees,
    is_dirty,
    list_remote_branches,
    pull_ff_only,
    worktree_add,
)
from .scan import discover_repos

logger = logging.getLogger(__name__)


def pull_all(root: Path, ignore_patterns: Iterable[str], db_path: Path) -> None:
    ignore = PathSpec.from_lines("gitwildmatch", ignore_patterns)
    db = Database(db_path)
    db.migrate()

    for _category, repo_path in discover_repos(root, ignore):
        if is_dirty(repo_path):
            logger.warning("Skipping dirty repo: %s", repo_path)
            continue
        fetch(repo_path)
        try:
            pull_ff_only(repo_path)
        except Exception as exc:
            logger.warning("Pull failed for %s: %s", repo_path, exc)

        try:
            worktrees = get_worktrees(repo_path)
        except Exception:
            worktrees = []
        for wt in worktrees:
            if wt.path.resolve() == repo_path.resolve():
                continue
            if is_dirty(wt.path):
                logger.warning("Skipping dirty worktree: %s", wt.path)
                continue
            fetch(wt.path)
            try:
                pull_ff_only(wt.path)
            except Exception as exc:
                logger.warning("Pull failed for %s: %s", wt.path, exc)

    db.close()


def open_all_worktrees(root: Path, ignore_patterns: Iterable[str], db_path: Path) -> None:
    ignore = PathSpec.from_lines("gitwildmatch", ignore_patterns)
    db = Database(db_path)
    db.migrate()

    for _category, repo_path in discover_repos(root, ignore):
        try:
            worktrees = get_worktrees(repo_path)
        except Exception:
            worktrees = []
        existing = {wt.branch for wt in worktrees if wt.branch}
        for branch in list_remote_branches(repo_path, "origin"):
            if branch in existing:
                continue
            wt_path = repo_path / "worktrees" / branch
            wt_path.parent.mkdir(parents=True, exist_ok=True)
            if branch_exists(repo_path, branch):
                worktree_add(repo_path, wt_path, branch, None)
            else:
                worktree_add(repo_path, wt_path, branch, "origin")

    db.close()
