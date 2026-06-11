"""Tests for cleanup module."""

from unittest.mock import MagicMock, patch

from local_ci_bridge.builder import AppProcess
from local_ci_bridge.cleanup import remove_injected_files, run_reset_command, stop_process
from local_ci_bridge.config import CleanupConfig, InjectFileRule


class TestStopProcess:
    def test_stops_running_process(self) -> None:
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.pid = 12345
        mock_process.wait.return_value = 0

        app = AppProcess(process=mock_process)
        stop_process(app)

        mock_process.terminate.assert_called_once()

    def test_handles_already_stopped(self) -> None:
        mock_process = MagicMock()
        mock_process.poll.return_value = 1
        mock_process.pid = 12345

        app = AppProcess(process=mock_process)
        stop_process(app)

        mock_process.terminate.assert_not_called()


class TestRunResetCommand:
    @patch("local_ci_bridge.cleanup.subprocess.run")
    def test_runs_reset_command(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        config = CleanupConfig(reset_command="make reset")
        run_reset_command(config, "/project")

        mock_run.assert_called_once()

    @patch("local_ci_bridge.cleanup.subprocess.run")
    def test_skips_when_no_command(self, mock_run: MagicMock) -> None:
        config = CleanupConfig(reset_command="")
        run_reset_command(config, "/project")

        mock_run.assert_not_called()


class TestRemoveInjectedFiles:
    def test_removes_when_configured(self, tmp_path) -> None:
        project_dir = tmp_path / "project"
        project_dir.mkdir()
        env_file = project_dir / ".env"
        env_file.write_text("test", encoding="utf-8")

        rules = [InjectFileRule(src="/secrets/.env", dst=".env")]
        config = CleanupConfig(remove_injected=True)
        remove_injected_files(rules, str(project_dir), config)

        assert not env_file.exists()

    def test_skips_when_disabled(self, tmp_path) -> None:
        project_dir = tmp_path / "project"
        project_dir.mkdir()
        env_file = project_dir / ".env"
        env_file.write_text("test", encoding="utf-8")

        rules = [InjectFileRule(src="/secrets/.env", dst=".env")]
        config = CleanupConfig(remove_injected=False)
        remove_injected_files(rules, str(project_dir), config)

        assert env_file.exists()
