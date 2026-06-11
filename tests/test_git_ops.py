"""Tests for git_ops module."""

from unittest.mock import MagicMock, patch

import pytest

from local_ci_bridge.git_ops import (
    GitOperationError,
    clean_working_dir,
    fetch_and_checkout,
    get_current_sha,
)


class TestFetchAndCheckout:
    @patch("local_ci_bridge.git_ops._run_git")
    def test_fetch_and_checkout_success(self, mock_run: MagicMock) -> None:
        fetch_and_checkout("/repo", "copilot/issue-1", "abc123")
        assert mock_run.call_count == 3
        mock_run.assert_any_call("/repo", ["fetch", "origin"])
        mock_run.assert_any_call("/repo", ["checkout", "copilot/issue-1"])
        mock_run.assert_any_call("/repo", ["reset", "--hard", "abc123"])

    @patch("local_ci_bridge.git_ops._run_git")
    def test_fetch_and_checkout_git_failure(self, mock_run: MagicMock) -> None:
        mock_run.side_effect = GitOperationError("git failed")
        with pytest.raises(GitOperationError):
            fetch_and_checkout("/repo", "copilot/issue-1", "abc123")


class TestCleanWorkingDir:
    @patch("local_ci_bridge.git_ops._run_git")
    def test_clean_working_dir(self, mock_run: MagicMock) -> None:
        clean_working_dir("/repo")
        assert mock_run.call_count == 2
        mock_run.assert_any_call("/repo", ["checkout", "--", "."])
        mock_run.assert_any_call("/repo", ["clean", "-fdx"])


class TestGetCurrentSha:
    @patch("local_ci_bridge.git_ops._run_git")
    def test_get_current_sha(self, mock_run: MagicMock) -> None:
        mock_run.return_value = "abc123def456"
        sha = get_current_sha("/repo")
        assert sha == "abc123def456"
        mock_run.assert_called_once_with("/repo", ["rev-parse", "HEAD"])
