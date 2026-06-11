"""Log collection, filtering, and trimming for PR comments."""

import logging
import re

from local_ci_bridge.config import LogConfig

logger = logging.getLogger(__name__)


def trim_log(raw_log: str, config: LogConfig) -> str:
    """Trim and filter raw log output to fit within PR comment size limits.

    Filtering rules:
    1. Only keep lines containing ERROR or WARN level markers
    2. If the filtered result is empty and the raw log is empty,
       return a success message
    3. If no error/warn lines exist but there is a raw log, return success message
    4. Truncate to max_chars, keeping the tail of the log
    """
    if not raw_log.strip():
        return "Application started successfully, no error logs."

    lines = raw_log.splitlines()
    filtered = _filter_lines(lines)

    if not filtered:
        return "Application started successfully, no error logs."

    result = "\n".join(filtered)
    return _truncate(result, config.max_chars)


def _filter_lines(lines: list[str]) -> list[str]:
    """Keep only ERROR and WARN level log lines."""
    error_warn_pattern = re.compile(r"\b(ERROR|WARN|SEVERE|CRITICAL|FATAL)\b", re.IGNORECASE)
    filtered = [line for line in lines if error_warn_pattern.search(line)]

    if not filtered and lines:
        return lines[-20:]

    return filtered


def _truncate(text: str, max_chars: int) -> str:
    """Truncate text to max_chars, keeping the tail."""
    if len(text) <= max_chars:
        return text

    truncation_notice = f"... [truncated, showing last {max_chars} chars]\n"
    available = max_chars - len(truncation_notice)
    if available <= 0:
        return truncation_notice

    return truncation_notice + text[-available:]
