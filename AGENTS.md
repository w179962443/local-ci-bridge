# AGENTS.md — Local CI Bridge

## Project Overview

Local CI Bridge is a lightweight daemon that bridges GitHub Copilot Coding Agent with local development environments. It polls GitHub for Copilot-created PRs, pulls code locally, injects private configuration files, builds and starts the application, runs health checks, collects logs, and reports results back as PR comments.

## Tech Stack

- **Language**: Python 3.10+
- **Dependencies**: `requests`, `PyYAML`
- **Dev Dependencies**: `ruff`, `mypy`, `pytest`, `pytest-cov`
- **Package Manager**: pip with `requirements.txt`

## Code Style

- Use `ruff` for linting and formatting (configured in `pyproject.toml`)
- Line length: 99 characters
- Use double quotes for strings
- Use `from __future__ import annotations` is NOT required (Python 3.10+ base)
- All public functions must have type annotations
- All modules must have docstrings
- Use `logging` module, never `print()` for application logic
- Use `pathlib.Path` for file system operations, never raw string paths
- Use dataclasses for structured data, never bare dicts
- Raise specific exceptions, never generic `Exception`
- All subprocess calls must have explicit timeouts

## Architecture

```
local_ci_bridge/
  __init__.py         # Package init, version
  __main__.py         # Entry point (python -m local_ci_bridge)
  config.py           # YAML config loading & validation dataclasses
  github_client.py    # GitHub REST API wrapper
  git_ops.py          # Git operations (fetch, checkout, clean)
  injector.py         # Private file injection
  builder.py          # Build command execution & app startup
  health_check.py     # HTTP health check polling
  log_collector.py    # Log collection, filtering & trimming
  reporter.py         # PR comment formatting & posting
  cleanup.py          # Process termination & environment reset
  state.py            # Persistent state (processed commits) via JSON
  daemon.py            # Main orchestration loop
```

Each module has a single responsibility. The `daemon.py` module orchestrates the flow; individual modules do not call each other directly.

## Module Interface Contracts

- `config.py`: `load_config(path) -> AppConfig`
- `github_client.py`: `GithubClient` class with methods `list_copilot_prs()`, `get_latest_commit_sha()`, `post_pr_comment()`
- `git_ops.py`: Functions `fetch_and_checkout()`, `clean_working_dir()`, `get_current_sha()`
- `injector.py`: Functions `inject_files()`, `remove_injected_files()`
- `builder.py`: Functions `build() -> BuildResult`, `start_app() -> AppProcess`; `AppProcess` has `is_running()`, `collect_log()`, `terminate()`
- `health_check.py`: Function `wait_until_healthy() -> HealthCheckResult`
- `log_collector.py`: Function `trim_log() -> str`
- `reporter.py`: Function `format_report() -> str`
- `cleanup.py`: Functions `stop_process()`, `run_reset_command()`, `remove_injected_files()`
- `state.py`: `StateManager` class with `load()`, `save()`, `is_processed()`, `mark_processed()`
- `daemon.py`: Function `run_daemon(config_path)`

## Error Handling

- All external operations (network, subprocess, filesystem) must catch specific exceptions
- Never let an exception in one PR processing cycle crash the daemon
- Log errors with full context using `logging.exception()` or `logging.error(..., exc_info=True)`
- Build/start failures should be reported to GitHub, not crash the daemon

## Configuration

- Config file is YAML (`config.yaml`)
- Never commit `config.yaml` with real tokens; use `config.example.yaml` as template
- All config fields must have sensible defaults except `github.token`, `github.owner`, `github.repo`

## Testing

- Use `pytest` for testing
- Mock external dependencies (GitHub API, git commands, subprocess calls)
- Never make real network calls in tests
- Test file naming: `test_<module>.py` under `tests/`
- Run tests: `make test`
- All tests must pass before considering a task complete

## Commands

```bash
make lint        # Run ruff linting
make format      # Run ruff auto-format
make typecheck   # Run mypy type checking
make test        # Run pytest
make validate    # Run all checks (lint + typecheck + test)
```

## Git Conventions

- Never modify `config.yaml` (contains secrets)
- Always add `config.yaml` to `.gitignore`
- Private injected files must never be tracked by git