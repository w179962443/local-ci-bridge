"""Tests for reporter module."""

from local_ci_bridge.reporter import format_report


class TestFormatReport:
    def test_success_report(self) -> None:
        report = format_report("abc123", success=True, log_content="All good")
        assert "abc123" in report
        assert "Success" in report
        assert "All good" in report
        assert "<details>" in report

    def test_failure_report(self) -> None:
        report = format_report("def456", success=False, log_content="Build failed")
        assert "def456" in report
        assert "Failed" in report
        assert "Build failed" in report

    def test_report_contains_commit_sha(self) -> None:
        report = format_report("sha789xyz", success=True, log_content="ok")
        assert "sha789xyz" in report

    def test_report_contains_log_in_code_block(self) -> None:
        report = format_report("abc", success=True, log_content="log output here")
        assert "```" in report
        assert "log output here" in report
