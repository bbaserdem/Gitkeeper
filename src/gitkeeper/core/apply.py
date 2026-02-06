from __future__ import annotations

import logging
import shutil
from pathlib import Path

from .db import Database
from .git import (
    branch_exists,
    clone_repo,
    get_remotes,
    get_worktrees,
    remove_remote,
    set_remote,
    switch_branch,
    worktree_add,
    worktree_remove,
)

logger = logging.getLogger(__name__)


def _detect_sync_conflict(db_path: Path) -> bool:
    parent = db_path.parent
    if not parent.exists():
        return False
    base = db_path.name
    for entry in parent.iterdir():
        if entry.name == base:
            continue
        if base in entry.name and "sync-conflict" in entry.name:
            return True
    return False


def _prompt_yes_no(message: str) -> bool:
    answer = input(f"{message} [y/N]: ").strip().lower()
    return answer in {"y", "yes"}


def apply_from_db(root: Path, db_path: Path) -> None:
    if _detect_sync_conflict(db_path):
        raise RuntimeError("Syncthing conflict detected for DB file. Resolve conflicts first.")

    db = Database(db_path)
    db.migrate()

    repos = db.list_repos()
    for repo in repos:
        repo_path = root / repo["relative_path"]
        category_path = root / repo["category"]
        category_path.mkdir(parents=True, exist_ok=True)

        primary_branch = repo["primary_branch"]

        remotes_rows = db.list_remotes(repo["repo_uuid"])
        remotes = {row["remote_name"]: row for row in remotes_rows}

        branches_rows = db.list_branches(repo["repo_uuid"])
        branches = {row["branch_name"]: row for row in branches_rows}

        if not repo_path.exists():
            if not primary_branch:
                logger.warning("Skipping %s: no primary branch recorded", repo_path)
                continue
            upstream_remote = None
            if primary_branch in branches:
                upstream_remote = branches[primary_branch]["upstream_remote"]
            if not upstream_remote:
                logger.warning("Skipping %s: no upstream for primary branch", repo_path)
                continue
            remote_row = remotes.get(upstream_remote)
            if not remote_row:
                logger.warning("Skipping %s: no remote URL for %s", repo_path, upstream_remote)
                continue
            clone_repo(remote_row["fetch_url"], repo_path, upstream_remote)

            for name, row in remotes.items():
                set_remote(repo_path, name, row["fetch_url"], row["push_url"])

            switch_branch(repo_path, primary_branch, upstream_remote)
        else:
            current = get_remotes(repo_path)
            for name in list(current.keys()):
                if name not in remotes:
                    remove_remote(repo_path, name)
            for name, row in remotes.items():
                set_remote(repo_path, name, row["fetch_url"], row["push_url"])

        for branch, row in branches.items():
            upstream_remote = row["upstream_remote"]
            upstream_merge = row["upstream_merge"]
            if not upstream_remote or not upstream_merge:
                continue
            _set_branch_upstream(repo_path, branch, upstream_remote, upstream_merge)

        desired_worktrees = {
            row["relative_path"]: row for row in db.list_worktrees(repo["repo_uuid"])
        }

        for rel_path, row in desired_worktrees.items():
            wt_path = repo_path / rel_path
            if wt_path.exists():
                continue
            branch = row["branch_name"]
            upstream_remote = None
            if branch in branches:
                upstream_remote = branches[branch]["upstream_remote"]
            wt_path.parent.mkdir(parents=True, exist_ok=True)
            if branch_exists(repo_path, branch):
                worktree_add(repo_path, wt_path, branch, None)
                continue
            if not upstream_remote:
                logger.warning(
                    "Skipping worktree %s: branch %s has no upstream and does not exist",
                    wt_path,
                    branch,
                )
                continue
            worktree_add(repo_path, wt_path, branch, upstream_remote)

        try:
            current_worktrees = get_worktrees(repo_path)
        except Exception:
            current_worktrees = []
        for wt in current_worktrees:
            if wt.path.resolve() == repo_path.resolve():
                continue
            try:
                rel = wt.path.relative_to(repo_path)
            except ValueError:
                continue
            rel_str = str(rel)
            if rel_str not in desired_worktrees:
                try:
                    worktree_remove(repo_path, wt.path)
                except Exception as exc:
                    logger.warning("Failed to remove worktree %s: %s", wt.path, exc)

        tombstone = db.get_tombstone(repo["repo_uuid"])
        if tombstone and repo_path.exists():
            if _prompt_yes_no(f"Delete repo at {repo_path}?"):
                shutil.rmtree(repo_path)

    db.commit()
    db.close()


def _set_branch_upstream(path: Path, branch: str, remote: str, merge: str) -> None:
    import subprocess

    subprocess.run(["git", "-C", str(path), "config", f"branch.{branch}.remote", remote], check=True)
    subprocess.run(["git", "-C", str(path), "config", f"branch.{branch}.merge", merge], check=True)
