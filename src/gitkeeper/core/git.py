from __future__ import annotations

import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class WorktreeInfo:
    path: Path
    branch: Optional[str]
    detached: bool


def _run_git(args: List[str], cwd: Optional[Path] = None) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def git_version() -> str:
    return _run_git(["--version"])


def ensure_git_version(min_version: Tuple[int, int]) -> None:
    version_str = git_version()
    parts = version_str.split()
    if len(parts) < 3:
        raise RuntimeError(f"Unexpected git version string: {version_str}")
    version_nums = parts[2].split(".")
    major = int(version_nums[0])
    minor = int(version_nums[1]) if len(version_nums) > 1 else 0
    if (major, minor) < min_version:
        raise RuntimeError(
            f"git >= {min_version[0]}.{min_version[1]} required, found {major}.{minor}"
        )


def is_repo(path: Path) -> bool:
    git_path = path / ".git"
    return git_path.exists()


def get_head_branch(path: Path) -> Optional[str]:
    try:
        head = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], cwd=path)
    except subprocess.CalledProcessError:
        return None
    if head == "HEAD":
        return None
    return head


def get_default_branch(path: Path) -> Optional[str]:
    try:
        ref = _run_git(["symbolic-ref", "refs/remotes/origin/HEAD"], cwd=path)
        return ref.split("/")[-1]
    except subprocess.CalledProcessError:
        return get_head_branch(path)


def get_remotes(path: Path) -> Dict[str, Dict[str, Optional[str]]]:
    output = _run_git(["remote", "-v"], cwd=path)
    remotes: Dict[str, Dict[str, Optional[str]]] = {}
    if not output:
        return remotes
    for line in output.splitlines():
        parts = line.split()
        if len(parts) < 3:
            continue
        name, url, kind = parts[0], parts[1], parts[2]
        kind = kind.strip("()")
        entry = remotes.setdefault(name, {"fetch": None, "push": None})
        entry[kind] = url
    return remotes


def get_branch_upstreams(path: Path) -> Dict[str, Tuple[Optional[str], Optional[str]]]:
    upstreams: Dict[str, Tuple[Optional[str], Optional[str]]] = {}
    try:
        output = _run_git(["config", "--get-regexp", r"^branch\\..*\\.remote"], cwd=path)
    except subprocess.CalledProcessError:
        return upstreams

    for line in output.splitlines():
        key, value = line.split(maxsplit=1)
        branch = key.split(".")[1]
        upstreams[branch] = (value, None)

    for branch in list(upstreams.keys()):
        try:
            merge = _run_git(["config", f"branch.{branch}.merge"], cwd=path)
        except subprocess.CalledProcessError:
            merge = None
        upstreams[branch] = (upstreams[branch][0], merge)
    return upstreams


def get_worktrees(path: Path) -> List[WorktreeInfo]:
    output = _run_git(["worktree", "list", "--porcelain"], cwd=path)
    worktrees: List[WorktreeInfo] = []
    current: Dict[str, str] = {}
    for line in output.splitlines():
        if not line:
            if current:
                worktrees.append(_parse_worktree(current))
                current = {}
            continue
        key, value = line.split(maxsplit=1)
        current[key] = value
    if current:
        worktrees.append(_parse_worktree(current))
    return worktrees


def _parse_worktree(data: Dict[str, str]) -> WorktreeInfo:
    branch = data.get("branch")
    detached = "detached" in data
    return WorktreeInfo(path=Path(data["worktree"]), branch=branch, detached=detached)


def is_dirty(path: Path) -> bool:
    output = _run_git(["status", "--porcelain"], cwd=path)
    return bool(output)


def fetch(path: Path) -> None:
    _run_git(["fetch"], cwd=path)


def pull_ff_only(path: Path) -> None:
    _run_git(["pull", "--ff-only"], cwd=path)


def clone_repo(url: str, path: Path, remote_name: str) -> None:
    _run_git(["clone", "-o", remote_name, url, str(path)])


def set_remote(path: Path, name: str, fetch_url: str, push_url: Optional[str]) -> None:
    try:
        _run_git(["remote", "set-url", name, fetch_url], cwd=path)
    except subprocess.CalledProcessError:
        _run_git(["remote", "add", name, fetch_url], cwd=path)
    if push_url:
        _run_git(["remote", "set-url", "--push", name, push_url], cwd=path)


def remove_remote(path: Path, name: str) -> None:
    _run_git(["remote", "remove", name], cwd=path)


def switch_branch(path: Path, branch: str, remote: Optional[str] = None) -> None:
    try:
        _run_git(["rev-parse", "--verify", branch], cwd=path)
        _run_git(["switch", branch], cwd=path)
        return
    except subprocess.CalledProcessError:
        pass

    if remote:
        _run_git(["switch", "-t", f"{remote}/{branch}"], cwd=path)
    else:
        _run_git(["switch", branch], cwd=path)


def worktree_add(path: Path, worktree_path: Path, branch: str, remote: Optional[str] = None) -> None:
    args = ["worktree", "add", str(worktree_path)]
    if remote:
        args += ["-b", branch, "--track", f"{remote}/{branch}"]
    else:
        args += [branch]
    _run_git(args, cwd=path)


def worktree_remove(path: Path, worktree_path: Path) -> None:
    _run_git(["worktree", "remove", str(worktree_path)], cwd=path)


def list_remote_branches(path: Path, remote: str) -> List[str]:
    output = _run_git(["for-each-ref", f"refs/remotes/{remote}", "--format=%(refname:short)"], cwd=path)
    branches = []
    for line in output.splitlines():
        if line.endswith("/HEAD"):
            continue
        branches.append(line.split("/", 1)[1])
    return branches


def head_sha(path: Path) -> str:
    return _run_git(["rev-parse", "HEAD"], cwd=path)


def branch_exists(path: Path, branch: str) -> bool:
    try:
        _run_git(["rev-parse", "--verify", f"refs/heads/{branch}"], cwd=path)
        return True
    except subprocess.CalledProcessError:
        return False
