"""Build command execution and application startup as a subprocess."""

import logging
import subprocess
import threading
from dataclasses import dataclass

from local_ci_bridge.config import BuildConfig, StartConfig

logger = logging.getLogger(__name__)


@dataclass
class BuildResult:
    """Result of a build command execution."""

    success: bool = False
    log: str = ""
    return_code: int = -1


class AppProcess:
    """Handle for a running application subprocess."""

    def __init__(self, process: subprocess.Popen[str]) -> None:
        self.process = process
        self._log_lines: list[str] = []
        self._reader_thread: threading.Thread | None = None

    @property
    def pid(self) -> int:
        return self.process.pid

    def is_running(self) -> bool:
        """Check if the process is still running."""
        return self.process.poll() is None

    def collect_log(self) -> str:
        """Return all accumulated log output."""
        return "".join(self._log_lines)

    def terminate(self, timeout: int = 10) -> None:
        """Terminate the process gracefully, then kill if needed."""
        if self.is_running():
            self.process.terminate()
            try:
                self.process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                logger.warning("Process %d did not terminate, killing", self.pid)
                self.process.kill()
                self.process.wait()
        if self._reader_thread is not None and self._reader_thread.is_alive():
            self._reader_thread.join(timeout=5)


def _read_output(process: subprocess.Popen[str], log_lines: list[str]) -> None:
    """Read process stdout line by line into a shared buffer."""
    if process.stdout is None:
        return
    for line in iter(process.stdout.readline, ""):
        log_lines.append(line)
    process.stdout.close()


def build(config: BuildConfig, project_dir: str) -> BuildResult:
    """Execute the build command and return the result."""
    logger.info("Executing build command: %s", config.command)
    try:
        result = subprocess.run(
            config.command,
            shell=True,
            cwd=project_dir,
            capture_output=True,
            text=True,
            timeout=config.timeout_seconds,
        )
        log = result.stdout + result.stderr
        success = result.returncode == 0
        logger.info("Build completed: success=%s, rc=%d", success, result.returncode)
        return BuildResult(success=success, log=log, return_code=result.returncode)
    except subprocess.TimeoutExpired:
        msg = f"Build timed out after {config.timeout_seconds}s"
        logger.error(msg)
        return BuildResult(success=False, log=msg)


def start_app(config: StartConfig, project_dir: str) -> AppProcess:
    """Start the application as a background subprocess."""
    logger.info("Starting application: %s", config.command)
    process = subprocess.Popen(
        config.command,
        shell=True,
        cwd=project_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    app = AppProcess(process=process)
    log_lines: list[str] = []
    app._log_lines = log_lines
    app._reader_thread = threading.Thread(
        target=_read_output,
        args=(process, log_lines),
        daemon=True,
    )
    app._reader_thread.start()

    # Give the process a moment to fail immediately on startup
    try:
        process.wait(timeout=0.5)
        # If we get here, the process has already exited
        log_output = "".join(log_lines)
        logger.error(
            "Application exited immediately with rc=%d: %s",
            process.returncode,
            log_output[:200],
        )
    except subprocess.TimeoutExpired:
        # Process is still running, which is expected
        logger.info("Application started with PID %d", process.pid)

    return app
