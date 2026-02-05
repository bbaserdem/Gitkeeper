from __future__ import annotations

from collections import defaultdict
from typing import Dict, List

from .db import Database


def db_tree(db_path) -> List[str]:
    db = Database(db_path)
    db.migrate()

    repos = db.list_repos()
    worktrees_by_repo: Dict[str, List[str]] = defaultdict(list)
    remotes_by_repo: Dict[str, List[str]] = defaultdict(list)
    branches_by_repo: Dict[str, List[str]] = defaultdict(list)
    for repo in repos:
        for wt in db.list_worktrees(repo["repo_uuid"]):
            worktrees_by_repo[repo["repo_uuid"]].append(wt["relative_path"])
        for remote in db.list_remotes(repo["repo_uuid"]):
            fetch_url = remote["fetch_url"]
            push_url = remote["push_url"]
            if push_url and push_url != fetch_url:
                remotes_by_repo[repo["repo_uuid"]].append(
                    f"{remote['remote_name']}: {fetch_url} (push {push_url})"
                )
            else:
                remotes_by_repo[repo["repo_uuid"]].append(
                    f"{remote['remote_name']}: {fetch_url}"
                )
        for branch in db.list_branches(repo["repo_uuid"]):
            upstream = None
            if branch["upstream_remote"] and branch["upstream_merge"]:
                merge_ref = branch["upstream_merge"].replace("refs/heads/", "")
                upstream = f"{branch['upstream_remote']}/{merge_ref}"
            if upstream:
                branches_by_repo[repo["repo_uuid"]].append(
                    f"{branch['branch_name']} -> {upstream}"
                )
            else:
                branches_by_repo[repo["repo_uuid"]].append(branch["branch_name"])

    lines: List[str] = []
    categories: Dict[str, List[tuple]] = defaultdict(list)
    for repo in repos:
        categories[repo["category"]].append(repo)

    for category in sorted(categories.keys()):
        lines.append(category)
        repo_list = sorted(categories[category], key=lambda r: r["repo_name"])
        for idx, repo in enumerate(repo_list):
            repo_prefix = "└── " if idx == len(repo_list) - 1 else "├── "
            child_prefix = "    " if idx == len(repo_list) - 1 else "│   "
            lines.append(f"{repo_prefix}{repo['repo_name']}")

            primary = repo["primary_branch"]
            if primary:
                lines.append(f"{child_prefix}├── primary: {primary}")

            remotes = sorted(remotes_by_repo.get(repo["repo_uuid"], []))
            branches = sorted(branches_by_repo.get(repo["repo_uuid"], []))
            worktrees = sorted(worktrees_by_repo.get(repo["repo_uuid"], []))

            groups = [
                ("remotes", remotes),
                ("branches", branches),
                ("worktrees", worktrees),
            ]
            visible_groups = [(name, items) for name, items in groups if items]
            for g_idx, (name, items) in enumerate(visible_groups):
                group_last = g_idx == len(visible_groups) - 1
                group_prefix = "└── " if group_last else "├── "
                lines.append(f"{child_prefix}{group_prefix}{name}")
                item_prefix = "    " if group_last else "│   "
                for i_idx, item in enumerate(items):
                    item_last = i_idx == len(items) - 1
                    item_branch = "└── " if item_last else "├── "
                    lines.append(f"{child_prefix}{item_prefix}{item_branch}{item}")

    db.close()
    return lines
