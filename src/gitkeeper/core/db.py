from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable, Optional

from .models import BranchRecord, RemoteRecord, RepoRecord, WorktreeRecord

MIGRATIONS = [
    """
    CREATE TABLE IF NOT EXISTS meta (
        schema_version INTEGER NOT NULL
    );

    CREATE TABLE IF NOT EXISTS repos (
        repo_uuid TEXT PRIMARY KEY,
        category TEXT NOT NULL,
        repo_name TEXT NOT NULL,
        relative_path TEXT NOT NULL,
        origin_url TEXT,
        default_branch TEXT,
        primary_branch TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS remotes (
        repo_uuid TEXT NOT NULL,
        remote_name TEXT NOT NULL,
        fetch_url TEXT NOT NULL,
        push_url TEXT,
        PRIMARY KEY (repo_uuid, remote_name)
    );

    CREATE TABLE IF NOT EXISTS branches (
        repo_uuid TEXT NOT NULL,
        branch_name TEXT NOT NULL,
        upstream_remote TEXT,
        upstream_merge TEXT,
        PRIMARY KEY (repo_uuid, branch_name)
    );

    CREATE TABLE IF NOT EXISTS worktrees (
        repo_uuid TEXT NOT NULL,
        branch_name TEXT NOT NULL,
        relative_path TEXT NOT NULL,
        head_sha TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        PRIMARY KEY (repo_uuid, branch_name)
    );

    CREATE TABLE IF NOT EXISTS tombstones (
        repo_uuid TEXT PRIMARY KEY,
        deleted_at TEXT NOT NULL,
        reason TEXT
    );
    """,
]


class Database:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row

    def close(self) -> None:
        self.conn.close()

    def migrate(self) -> None:
        cur = self.conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS meta (schema_version INTEGER NOT NULL)")
        row = cur.execute("SELECT schema_version FROM meta").fetchone()
        current = row[0] if row else 0

        for version, sql in enumerate(MIGRATIONS, start=1):
            if version > current:
                cur.executescript(sql)
                cur.execute("DELETE FROM meta")
                cur.execute("INSERT INTO meta (schema_version) VALUES (?)", (version,))
        self.conn.commit()

    def upsert_repo(self, repo: RepoRecord, created_at: str, updated_at: str) -> None:
        self.conn.execute(
            """
            INSERT INTO repos (
                repo_uuid, category, repo_name, relative_path, origin_url,
                default_branch, primary_branch, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(repo_uuid) DO UPDATE SET
                category=excluded.category,
                repo_name=excluded.repo_name,
                relative_path=excluded.relative_path,
                origin_url=excluded.origin_url,
                default_branch=excluded.default_branch,
                primary_branch=excluded.primary_branch,
                updated_at=excluded.updated_at
            """,
            (
                repo.repo_uuid,
                repo.category,
                repo.repo_name,
                repo.relative_path,
                repo.origin_url,
                repo.default_branch,
                repo.primary_branch,
                created_at,
                updated_at,
            ),
        )

    def replace_remotes(self, repo_uuid: str, remotes: Iterable[RemoteRecord]) -> None:
        self.conn.execute("DELETE FROM remotes WHERE repo_uuid = ?", (repo_uuid,))
        self.conn.executemany(
            "INSERT INTO remotes (repo_uuid, remote_name, fetch_url, push_url) VALUES (?, ?, ?, ?)",
            [(r.repo_uuid, r.remote_name, r.fetch_url, r.push_url) for r in remotes],
        )

    def replace_branches(self, repo_uuid: str, branches: Iterable[BranchRecord]) -> None:
        self.conn.execute("DELETE FROM branches WHERE repo_uuid = ?", (repo_uuid,))
        self.conn.executemany(
            "INSERT INTO branches (repo_uuid, branch_name, upstream_remote, upstream_merge) VALUES (?, ?, ?, ?)",
            [(b.repo_uuid, b.branch_name, b.upstream_remote, b.upstream_merge) for b in branches],
        )

    def replace_worktrees(
        self, repo_uuid: str, worktrees: Iterable[WorktreeRecord], created_at: str, updated_at: str
    ) -> None:
        self.conn.execute("DELETE FROM worktrees WHERE repo_uuid = ?", (repo_uuid,))
        self.conn.executemany(
            """
            INSERT INTO worktrees (
                repo_uuid, branch_name, relative_path, head_sha, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (w.repo_uuid, w.branch_name, w.relative_path, w.head_sha, created_at, updated_at)
                for w in worktrees
            ],
        )

    def list_repos(self):
        return self.conn.execute("SELECT * FROM repos").fetchall()

    def list_remotes(self, repo_uuid: str):
        return self.conn.execute(
            "SELECT * FROM remotes WHERE repo_uuid = ?", (repo_uuid,)
        ).fetchall()

    def list_branches(self, repo_uuid: str):
        return self.conn.execute(
            "SELECT * FROM branches WHERE repo_uuid = ?", (repo_uuid,)
        ).fetchall()

    def list_worktrees(self, repo_uuid: str):
        return self.conn.execute(
            "SELECT * FROM worktrees WHERE repo_uuid = ?", (repo_uuid,)
        ).fetchall()

    def get_tombstone(self, repo_uuid: str) -> Optional[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM tombstones WHERE repo_uuid = ?", (repo_uuid,)
        ).fetchone()

    def commit(self) -> None:
        self.conn.commit()
