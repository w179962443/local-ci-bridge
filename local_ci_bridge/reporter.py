"""PR comment formatting and posting for CI results."""

import logging

from local_ci_bridge.github_client import GithubClient

logger = logging.getLogger(__name__)


def format_report(
    commit_sha: str,
    success: bool,
    log_content: str,
) -> str:
    """Format a CI result report as a GitHub PR comment in Markdown.

    Args:
        commit_sha: The commit SHA that triggered this CI run.
        success: Whether the application started successfully.
        log_content: The filtered and trimmed log content.

    Returns:
        A formatted Markdown string for the PR comment.
    """
    status_icon = "\u2705" if success else "\u274c"
    status_text = "Startup Success" if success else "Startup Failed"

    report = (
        f"## \U0001f916 Local CI Run Result\n\n"
        f"**Commit**: `{commit_sha}`\n"
        f"**Status**: {status_icon} {status_text}\n\n"
        f"<details>\n"
        f"<summary>Log Details</summary>\n\n"
        f"```\n{log_content}\n```\n\n"
        f"</details>"
    )
    return report


def post_report(
    client: GithubClient,
    pull_number: int,
    commit_sha: str,
    success: bool,
    log_content: str,
) -> None:
    """Format and post a CI result report as a PR comment."""
    report = format_report(commit_sha, success, log_content)
    try:
        client.post_pr_comment(pull_number, report)
        logger.info("Posted report for commit %s on PR #%d", commit_sha, pull_number)
    except Exception:
        logger.exception(
            "Failed to post report for commit %s on PR #%d",
            commit_sha,
            pull_number,
        )
