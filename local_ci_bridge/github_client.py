"""GitHub REST API wrapper for polling Copilot PRs and posting comments."""

import logging
from typing import Any

import requests

logger = logging.getLogger(__name__)

GITHUB_API_BASE = "https://api.github.com"


class GithubClient:
    """Client for interacting with the GitHub REST API."""

    def __init__(self, token: str, owner: str, repo: str) -> None:
        self.token = token
        self.owner = owner
        self.repo = repo
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"token {token}",
                "Accept": "application/vnd.github.v3+json",
                "User-Agent": "local-ci-bridge/0.1.0",
            }
        )

    def list_copilot_prs(self) -> list[dict[str, Any]]:
        """List open pull requests from Copilot branches.

        Returns PRs whose head branch starts with 'copilot/'.
        """
        url = f"{GITHUB_API_BASE}/repos/{self.owner}/{self.repo}/pulls"
        params = {"state": "open"}
        try:
            resp = self.session.get(url, params=params, timeout=30)
            resp.raise_for_status()
            all_prs = resp.json()
            copilot_prs = [
                pr for pr in all_prs if pr.get("head", {}).get("ref", "").startswith("copilot/")
            ]
            logger.info(
                "Found %d Copilot PRs out of %d open PRs",
                len(copilot_prs),
                len(all_prs),
            )
            return copilot_prs
        except requests.RequestException as e:
            logger.error("Failed to list PRs: %s", e)
            raise

    def get_latest_commit_sha(self, pull_number: int) -> str:
        """Get the SHA of the latest commit in a pull request."""
        url = f"{GITHUB_API_BASE}/repos/{self.owner}/{self.repo}" f"/pulls/{pull_number}/commits"
        try:
            resp = self.session.get(url, timeout=30)
            resp.raise_for_status()
            commits: list[dict[str, Any]] = resp.json()
            if not commits:
                raise ValueError(f"No commits found in PR #{pull_number}")
            latest_sha: str = commits[-1]["sha"]
            logger.info("Latest commit SHA for PR #%d: %s", pull_number, latest_sha)
            return latest_sha
        except requests.RequestException as e:
            logger.error("Failed to get commits for PR #%d: %s", pull_number, e)
            raise

    def post_pr_comment(self, pull_number: int, body: str) -> dict[str, Any]:
        """Post a comment on a pull request."""
        url = f"{GITHUB_API_BASE}/repos/{self.owner}/{self.repo}" f"/issues/{pull_number}/comments"
        try:
            resp = self.session.post(url, json={"body": body}, timeout=30)
            resp.raise_for_status()
            logger.info("Posted comment on PR #%d", pull_number)
            result: dict[str, Any] = resp.json()
            return result
        except requests.RequestException as e:
            logger.error("Failed to post comment on PR #%d: %s", pull_number, e)
            raise
