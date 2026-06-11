"""HTTP health check polling for application readiness."""

import logging
import time
from dataclasses import dataclass

import requests

from local_ci_bridge.config import HealthCheckConfig

logger = logging.getLogger(__name__)


@dataclass
class HealthCheckResult:
    """Result of a health check sequence."""

    healthy: bool = False
    attempts: int = 0
    last_status_code: int = 0
    error_message: str = ""


def wait_until_healthy(config: HealthCheckConfig) -> HealthCheckResult:
    """Poll the health check endpoint until it responds or times out.

    Returns a HealthCheckResult indicating whether the application became healthy.
    """
    logger.info(
        "Starting health check polling: %s (interval=%ds, max_retries=%d)",
        config.url,
        config.interval_seconds,
        config.max_retries,
    )

    for attempt in range(1, config.max_retries + 1):
        try:
            resp = requests.get(config.url, timeout=5)
            if resp.status_code == 200:
                logger.info("Health check passed on attempt %d", attempt)
                return HealthCheckResult(
                    healthy=True,
                    attempts=attempt,
                    last_status_code=resp.status_code,
                )
            logger.debug(
                "Health check attempt %d: status %d",
                attempt,
                resp.status_code,
            )
        except requests.ConnectionError:
            logger.debug("Health check attempt %d: connection refused", attempt)
        except requests.Timeout:
            logger.debug("Health check attempt %d: timeout", attempt)
        except requests.RequestException as e:
            logger.debug("Health check attempt %d: %s", attempt, e)

        time.sleep(config.interval_seconds)

    error_msg = f"Application did not become healthy after " f"{config.max_retries} attempts"
    logger.error(error_msg)
    return HealthCheckResult(healthy=False, attempts=config.max_retries, error_message=error_msg)
