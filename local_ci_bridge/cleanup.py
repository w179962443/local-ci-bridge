"""Process termination and environment reset after CI runs."""

import logging
import subprocess

from local_ci_bridge.builder import AppProcess
from local_ci_bridge.config import CleanupConfig, InjectFileRule
from local_ci_bridge.injector import remove_injected_files as _remove_injected

logger = logging.getLogger(__name__)


def stop_process(app: AppProcess) -> None:
    """Terminate the running application process."""
    logger.info("Stopping application process (PID %d)", app.pid)
    try:
        app.terminate()
        logger.info("Application process stopped")
    except Exception:
        logger.exception("Failed to stop application process")


def run_reset_command(config: CleanupConfig, project_dir: str) -> None:
    """Execute the configured reset/cleanup command."""
    if not config.reset_command:
        logger.info("No reset command configured, skipping")
        return

    logger.info("Running reset command: %s", config.reset_command)
    try:
        result = subprocess.run(
            config.reset_command,
            shell=True,
            cwd=project_dir,
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode != 0:
            logger.warning(
                "Reset command exited with rc=%d: %s",
                result.returncode,
                result.stderr.strip()[:500],
            )
        else:
            logger.info("Reset command completed successfully")
    except subprocess.TimeoutExpired:
        logger.error("Reset command timed out")
    except Exception:
        logger.exception("Failed to run reset command")


def remove_injected_files(
    rules: list[InjectFileRule],
    project_dir: str,
    config: CleanupConfig,
) -> None:
    """Remove injected private files if configured to do so."""
    if not config.remove_injected:
        logger.info("Injected file removal disabled in config, skipping")
        return
    _remove_injected(rules, project_dir)
