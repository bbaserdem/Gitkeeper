from __future__ import annotations

import subprocess
from pathlib import Path

from gitkeeper.core import git


def test_get_branch_upstreams_uses_expected_regex(monkeypatch):
    calls = []

    def fake_run_git(args, cwd=None):
        calls.append(args)
        if args[:2] == ["config", "--get-regexp"]:
            # simulate git config output
            return "branch.main.remote origin\n"
        if args[:2] == ["config", "branch.main.merge"]:
            return "refs/heads/main"
        raise subprocess.CalledProcessError(1, args)

    monkeypatch.setattr(git, "_run_git", fake_run_git)

    result = git.get_branch_upstreams(Path("."))
    assert result == {"main": ("origin", "refs/heads/main")}

    # Verify regex string passed to git config.
    assert calls[0] == ["config", "--get-regexp", r"^branch\..*\.remote"]
