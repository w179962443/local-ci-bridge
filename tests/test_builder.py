"""Tests for builder module."""

from unittest.mock import MagicMock, patch

from local_ci_bridge.builder import build


class TestBuild:
    @patch("local_ci_bridge.builder.subprocess.run")
    def test_build_success(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="BUILD SUCCESS",
            stderr="",
        )
        from local_ci_bridge.config import BuildConfig

        config = BuildConfig(command="make build", timeout_seconds=60)
        result = build(config, "/project")

        assert result.success is True
        assert result.return_code == 0
        assert "BUILD SUCCESS" in result.log

    @patch("local_ci_bridge.builder.subprocess.run")
    def test_build_failure(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(
            returncode=1,
            stdout="",
            stderr="BUILD FAILED",
        )
        from local_ci_bridge.config import BuildConfig

        config = BuildConfig(command="make build", timeout_seconds=60)
        result = build(config, "/project")

        assert result.success is False
        assert result.return_code == 1
        assert "BUILD FAILED" in result.log

    @patch("local_ci_bridge.builder.subprocess.run")
    def test_build_timeout(self, mock_run: MagicMock) -> None:
        import subprocess

        mock_run.side_effect = subprocess.TimeoutExpired(cmd="make build", timeout=60)
        from local_ci_bridge.config import BuildConfig

        config = BuildConfig(command="make build", timeout_seconds=60)
        result = build(config, "/project")

        assert result.success is False
        assert "timed out" in result.log
