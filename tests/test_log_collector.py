"""Tests for log_collector module."""

from local_ci_bridge.config import LogConfig
from local_ci_bridge.log_collector import trim_log


class TestTrimLog:
    def test_empty_log_returns_success(self) -> None:
        config = LogConfig(max_chars=3000)
        result = trim_log("", config)
        assert "successfully" in result.lower() or "no error" in result.lower()

    def test_whitespace_only_log_returns_success(self) -> None:
        config = LogConfig(max_chars=3000)
        result = trim_log("   \n  \n  ", config)
        assert "successfully" in result.lower() or "no error" in result.lower()

    def test_filters_error_lines(self) -> None:
        config = LogConfig(max_chars=3000)
        log = "INFO: Starting app\nERROR: Database connection failed\nWARN: Config missing"
        result = trim_log(log, config)
        assert "ERROR" in result
        assert "WARN" in result
        assert "INFO" not in result

    def test_keeps_last_lines_when_no_errors(self) -> None:
        config = LogConfig(max_chars=3000)
        log = "\n".join([f"INFO: Line {i}" for i in range(30)])
        result = trim_log(log, config)
        assert len(result) > 0

    def test_truncates_long_log(self) -> None:
        config = LogConfig(max_chars=100)
        log = "\n".join([f"ERROR: Long error message line number {i}" for i in range(100)])
        result = trim_log(log, config)
        assert len(result) <= config.max_chars + 50  # Account for truncation notice

    def test_preserves_order(self) -> None:
        config = LogConfig(max_chars=3000)
        log = "ERROR: First\nWARN: Second\nERROR: Third"
        result = trim_log(log, config)
        lines = result.split("\n")
        assert "First" in lines[0]
        assert "Third" in lines[-1]
