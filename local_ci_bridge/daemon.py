"""Main daemon orchestration loop for Local CI Bridge."""

import logging
import time
from typing import Any

from local_ci_bridge.builder import AppProcess, BuildResult, build, start_app
from local_ci_bridge.cleanup import remove_injected_files, run_reset_command, stop_process
from local_ci_bridge.config import AppConfig, load_config
from local_ci_bridge.git_ops import clean_working_dir, fetch_and_checkout
from local_ci_bridge.github_client import GithubClient
from local_ci_bridge.health_check import wait_until_healthy
from local_ci_bridge.injector import inject_files
from local_ci_bridge.log_collector import trim_log
from local_ci_bridge.reporter import post_report
from local_ci_bridge.state import StateManager

logger = logging.getLogger(__name__)


def setup_logging() -> None:
    """Configure logging for the daemon."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def process_pr(
    client: GithubClient,
    config: AppConfig,
    state: StateManager,
    pr: dict[str, Any],
) -> None:
    """Process a single Copilot pull request."""
    pull_number: int = pr["number"]
    branch: str = pr["head"]["ref"]
    logger.info("Processing PR #%d (branch: %s)", pull_number, branch)

    try:
        commit_sha = client.get_latest_commit_sha(pull_number)
    except Exception:
        logger.exception("Failed to get latest commit for PR #%d", pull_number)
        return

    if state.is_processed(pull_number, commit_sha):
        logger.info(
            "PR #%d commit %s already processed, skipping",
            pull_number,
            commit_sha,
        )
        return

    # Step 1: Fetch and checkout code
    try:
        clean_working_dir(config.project.repo_dir)
        fetch_and_checkout(config.project.repo_dir, branch, commit_sha)
    except Exception:
        logger.exception("Git operations failed for PR #%d", pull_number)
        return

    # Step 2: Inject private files
    try:
        inject_files(config.inject_files, config.project.repo_dir)
    except Exception:
        logger.exception("File injection failed for PR #%d", pull_number)

    # Step 3: Build
    build_result: BuildResult = build(config.build, config.project.repo_dir)
    if not build_result.success:
        logger.error("Build failed for PR #%d", pull_number)
        log_content = trim_log(build_result.log, config.log)
        post_report(client, pull_number, commit_sha, success=False, log_content=log_content)
        _do_cleanup(config, None)
        state.mark_processed(pull_number, commit_sha)
        return

    # Step 4: Start application
    app: AppProcess | None = None
    try:
        app = start_app(config.start, config.project.repo_dir)
    except Exception:
        logger.exception("Failed to start application for PR #%d", pull_number)
        log_content = trim_log(build_result.log, config.log)
        post_report(client, pull_number, commit_sha, success=False, log_content=log_content)
        _do_cleanup(config, None)
        state.mark_processed(pull_number, commit_sha)
        return

    # Step 5: Health check
    health_result = wait_until_healthy(config.health_check)
    success = health_result.healthy

    # Step 6: Collect and report logs
    app_log = app.collect_log()
    combined_log = build_result.log + "\n" + app_log if build_result.log else app_log
    log_content = trim_log(combined_log, config.log)
    post_report(client, pull_number, commit_sha, success=success, log_content=log_content)

    # Step 7: Cleanup
    _do_cleanup(config, app)
    state.mark_processed(pull_number, commit_sha)


def _do_cleanup(config: AppConfig, app: AppProcess | None) -> None:
    """Run all cleanup steps."""
    if app is not None:
        stop_process(app)
    run_reset_command(config.cleanup, config.project.repo_dir)
    remove_injected_files(config.inject_files, config.project.repo_dir, config.cleanup)


def run_daemon(config_path: str) -> None:
    """Main daemon entry point. Polls for Copilot PRs and processes them."""
    setup_logging()

    config: AppConfig = load_config(config_path)
    client = GithubClient(
        token=config.github.token,
        owner=config.github.owner,
        repo=config.github.repo,
    )
    state = StateManager()

    logger.info(
        "Local CI Bridge daemon started (polling every %ds)",
        config.github.poll_interval_seconds,
    )

    while True:
        try:
            prs = client.list_copilot_prs()
            for pr in prs:
                process_pr(client, config, state, pr)
        except Exception:
            logger.exception("Error in daemon loop")

        logger.debug("Sleeping for %ds", config.github.poll_interval_seconds)
        time.sleep(config.github.poll_interval_seconds)
