"""Git operations: fetch, checkout, clean, and status queries."""

import logging
import subprocess

logger = logging.getLogger(__name__)


class GitOperationError(RuntimeError):
    """Raised when a git command fails."""


def _run_git(repo_dir: str, args: list[str], timeout: int = 60) -> str:
    """Run a git command in the given repo directory and return stdout."""
    try:
        result = subprocess.run(
            ["git"] + args,
            cwd=repo_dir,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if result.returncode != 0:
            raise GitOperationError(
                f"git {' '.join(args)} failed (rc={result.returncode}): "
                f"{result.stderr.strip()}"
            )
        return result.stdout.strip()
    except subprocess.TimeoutExpired as exc:
        raise GitOperationError(f"git {' '.join(args)} timed out after {timeout}s") from exc


def fetch_and_checkout(repo_dir: str, branch: str, commit_sha: str) -> None:
    """Fetch the latest remote refs and checkout a specific branch and commit."""
    logger.info("Fetching and checking out %s at %s", branch, commit_sha)
    _run_git(repo_dir, ["fetch", "origin"])
    _run_git(repo_dir, ["checkout", branch])
    _run_git(repo_dir, ["reset", "--hard", commit_sha])
    logger.info("Checked out %s at %s", branch, commit_sha)


def clean_working_dir(repo_dir: str) -> None:
    """Clean the working directory to remove any leftover or untracked files."""
    logger.info("Cleaning working directory: %s", repo_dir)
    _run_git(repo_dir, ["checkout", "--", "."])
    _run_git(repo_dir, ["clean", "-fdx"])


def get_current_sha(repo_dir: str) -> str:
    """Get the current HEAD commit SHA."""
    sha = _run_git(repo_dir, ["rev-parse", "HEAD"])
    logger.info("Current SHA: %s", sha)
    return sha
