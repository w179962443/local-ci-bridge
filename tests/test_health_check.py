"""Tests for health_check module."""

from unittest.mock import MagicMock, patch

from local_ci_bridge.config import HealthCheckConfig
from local_ci_bridge.health_check import wait_until_healthy


class TestWaitUntilHealthy:
    @patch("local_ci_bridge.health_check.requests.get")
    def test_healthy_on_first_try(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(status_code=200)
        config = HealthCheckConfig(
            url="http://localhost:8080/health",
            interval_seconds=0,
            max_retries=5,
        )
        result = wait_until_healthy(config)

        assert result.healthy is True
        assert result.attempts == 1

    @patch("local_ci_bridge.health_check.requests.get")
    @patch("local_ci_bridge.health_check.time.sleep")
    def test_healthy_after_retries(self, mock_sleep: MagicMock, mock_get: MagicMock) -> None:
        mock_get.side_effect = [
            MagicMock(status_code=503),
            MagicMock(status_code=200),
        ]
        config = HealthCheckConfig(
            url="http://localhost:8080/health",
            interval_seconds=0,
            max_retries=5,
        )
        result = wait_until_healthy(config)

        assert result.healthy is True
        assert result.attempts == 2

    @patch("local_ci_bridge.health_check.requests.get")
    @patch("local_ci_bridge.health_check.time.sleep")
    def test_never_healthy(self, mock_sleep: MagicMock, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(status_code=503)
        config = HealthCheckConfig(
            url="http://localhost:8080/health",
            interval_seconds=0,
            max_retries=3,
        )
        result = wait_until_healthy(config)

        assert result.healthy is False
        assert result.attempts == 3

    @patch("local_ci_bridge.health_check.requests.get")
    @patch("local_ci_bridge.health_check.time.sleep")
    def test_connection_refused(self, mock_sleep: MagicMock, mock_get: MagicMock) -> None:
        import requests

        mock_get.side_effect = requests.ConnectionError()
        config = HealthCheckConfig(
            url="http://localhost:8080/health",
            interval_seconds=0,
            max_retries=2,
        )
        result = wait_until_healthy(config)

        assert result.healthy is False
