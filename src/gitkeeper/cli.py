from __future__ import annotations

import sys
from pathlib import Path

import typer

from . import __version__
from .core.apply import apply_from_db
from .core.config import load_config, resolve_config_path
from .core.git import ensure_git_version
from .core.logging import Verbosity, setup_logging
from .core.scan import scan_to_db
from .core.state import update_state
from .core.show import db_tree
from .core.status import status_report
from .core.utilities import open_all_worktrees, pull_all

app = typer.Typer(add_completion=False)
config_app = typer.Typer(add_completion=False)


@app.callback()
def main(
    verbose: int = typer.Option(0, "-v", help="Increase verbosity", count=True),
    quiet: int = typer.Option(0, "-q", help="Decrease verbosity", count=True),
    version: bool = typer.Option(
        False, "--version", help="Show version and exit", is_eager=True
    ),
) -> None:
    if version:
        typer.echo(__version__)
        raise typer.Exit()

    level = Verbosity.NORMAL + verbose - quiet
    setup_logging(level)
    ensure_git_version((2, 30))


def _config_paths():
    config = load_config()
    root = config.root.expanduser()
    db_path = config.db_path.expanduser()
    return config, root, db_path


@app.command()
def scan() -> None:
    """Scan repos under root and update the database."""
    config, root, db_path = _config_paths()
    scan_to_db(root, config.ignore, db_path)
    update_state("last_scan")


@app.command()
def apply() -> None:
    """Apply database state to local filesystem."""
    config, root, db_path = _config_paths()
    apply_from_db(root, db_path)
    update_state("last_apply")


@app.command()
def status(
    verbose: bool = typer.Option(False, "--verbose", help="Show per-repo details"),
    git_status: bool = typer.Option(False, "--git-status", help="Show dirty state"),
) -> None:
    """Show drift summary."""
    config, root, db_path = _config_paths()
    report = status_report(root, config.ignore, db_path, git_status)

    typer.echo("Drift summary")
    typer.echo(f"Missing repos: {len(report.missing_repos)}")
    typer.echo(f"Extra repos: {len(report.extra_repos)}")
    typer.echo(f"Missing worktrees: {len(report.missing_worktrees)}")
    typer.echo(f"Extra worktrees: {len(report.extra_worktrees)}")
    typer.echo(f"Remote diffs: {len(report.remote_diffs)}")
    if git_status:
        typer.echo(f"Dirty paths: {len(report.dirty_paths)}")

    if verbose:
        _print_list("Missing repos", report.missing_repos)
        _print_list("Extra repos", report.extra_repos)
        _print_list("Missing worktrees", report.missing_worktrees)
        _print_list("Extra worktrees", report.extra_worktrees)
        _print_list("Remote diffs", report.remote_diffs)
        if git_status:
            _print_list("Dirty paths", report.dirty_paths)


@app.command("pull-all")
def pull_all_cmd() -> None:
    """Fetch and fast-forward pull across repos and worktrees."""
    config, root, db_path = _config_paths()
    pull_all(root, config.ignore, db_path)


@app.command("open-worktrees")
def open_worktrees_cmd() -> None:
    """Create worktrees for all origin branches."""
    config, root, db_path = _config_paths()
    open_all_worktrees(root, config.ignore, db_path)


@app.command()
def sync() -> None:
    """Scan then apply."""
    config, root, db_path = _config_paths()
    scan_to_db(root, config.ignore, db_path)
    apply_from_db(root, db_path)
    update_state("last_scan")
    update_state("last_apply")


@app.command()
def show() -> None:
    """Show database contents as a tree."""
    config, _root, db_path = _config_paths()
    lines = db_tree(db_path)
    if not lines:
        typer.echo("Database is empty.")
        return
    for line in lines:
        typer.echo(line)


@app.command()
def version() -> None:
    """Show version and exit."""
    typer.echo(__version__)


@config_app.command("show")
def config_show() -> None:
    """Show resolved config values."""
    config_path = resolve_config_path()
    config = load_config()
    typer.echo(f"config_path = {config_path}")
    typer.echo(f"root = {config.root}")
    typer.echo(f"db_path = {config.db_path}")
    typer.echo(f"ignore = {config.ignore}")


app.add_typer(config_app, name="config")


def _print_list(title: str, items: list[str]) -> None:
    if not items:
        return
    typer.echo("")
    typer.echo(f"{title}:")
    for item in items:
        typer.echo(f"- {item}")


def run() -> None:
    app()


if __name__ == "__main__":
    run()
