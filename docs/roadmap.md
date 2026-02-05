# Development Roadmap

## Phase 0: Project Setup
- Align Python version to 3.12+.
- Clean dependencies in `pyproject.toml`.
- Establish package layout for core + CLI.

## Phase 1: Core Functionality
- Implement config loading and validation.
- Implement XDG path resolution.
- Implement SQLite schema and migrations.
- Implement git command wrappers.
- Implement scan logic.
- Implement apply logic with primary branch clone.

## Phase 2: CLI and UX
- Build Typer CLI with commands.
- Add logging and state tracking.
- Add drift summary output.

## Phase 3: Utilities
- Implement `pull-all` and `open-worktrees`.
- Add `sync` alias.

## Phase 4: Docs and Packaging
- Create MkDocs site with Material theme.
- Generate man pages from Typer.
- Update Nix flake with package + HM module.

## Phase 5: Testing
- Unit tests for config, DB, scan, apply, and git wrappers.

## Future
- Daemon mode for auto scan/apply.
- Host-specific overrides.
- Non-interactive automation flags.

