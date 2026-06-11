"""Tests for github_client module."""

from unittest.mock import MagicMock, patch

import pytest

from local_ci_bridge.github_client import GithubClient


@pytest.fixture
def client() -> GithubClient:
    return GithubClient(token="ghp_test", owner="testowner", repo="testrepo")


class TestGithubClient:
    def test_list_copilot_prs_filters_branches(self, client: GithubClient) -> None:
        mock_response = MagicMock()
        mock_response.json.return_value = [
            {"number": 1, "head": {"ref": "copilot/issue-1"}},
            {"number": 2, "head": {"ref": "feature/other"}},
            {"number": 3, "head": {"ref": "copilot/issue-2"}},
        ]
        mock_response.raise_for_status = MagicMock()

        with patch.object(client.session, "get", return_value=mock_response):
            prs = client.list_copilot_prs()

        assert len(prs) == 2
        assert prs[0]["number"] == 1
        assert prs[1]["number"] == 3

    def test_list_copilot_prs_empty(self, client: GithubClient) -> None:
        mock_response = MagicMock()
        mock_response.json.return_value = []
        mock_response.raise_for_status = MagicMock()

        with patch.object(client.session, "get", return_value=mock_response):
            prs = client.list_copilot_prs()

        assert prs == []

    def test_get_latest_commit_sha(self, client: GithubClient) -> None:
        mock_response = MagicMock()
        mock_response.json.return_value = [
            {"sha": "abc123"},
            {"sha": "def456"},
        ]
        mock_response.raise_for_status = MagicMock()

        with patch.object(client.session, "get", return_value=mock_response):
            sha = client.get_latest_commit_sha(pull_number=1)

        assert sha == "def456"

    def test_get_latest_commit_sha_no_commits(self, client: GithubClient) -> None:
        mock_response = MagicMock()
        mock_response.json.return_value = []
        mock_response.raise_for_status = MagicMock()

        with (
            patch.object(client.session, "get", return_value=mock_response),
            pytest.raises(ValueError, match="No commits found"),
        ):
            client.get_latest_commit_sha(pull_number=1)

    def test_post_pr_comment(self, client: GithubClient) -> None:
        mock_response = MagicMock()
        mock_response.json.return_value = {"id": 42}
        mock_response.raise_for_status = MagicMock()

        with patch.object(client.session, "post", return_value=mock_response) as mock_post:
            result = client.post_pr_comment(pull_number=1, body="test comment")

        assert result["id"] == 42
        mock_post.assert_called_once()
