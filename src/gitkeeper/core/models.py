from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class RepoRecord:
    repo_uuid: str
    category: str
    repo_name: str
    relative_path: str
    origin_url: Optional[str]
    default_branch: Optional[str]
    primary_branch: Optional[str]


@dataclass(frozen=True)
class RemoteRecord:
    repo_uuid: str
    remote_name: str
    fetch_url: str
    push_url: Optional[str]


@dataclass(frozen=True)
class BranchRecord:
    repo_uuid: str
    branch_name: str
    upstream_remote: Optional[str]
    upstream_merge: Optional[str]


@dataclass(frozen=True)
class WorktreeRecord:
    repo_uuid: str
    branch_name: str
    relative_path: str
    head_sha: str
