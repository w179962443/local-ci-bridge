"""Private file injection: copy local secrets into the project directory."""

import logging
import shutil
from pathlib import Path

from local_ci_bridge.config import InjectFileRule

logger = logging.getLogger(__name__)


def inject_files(rules: list[InjectFileRule], project_dir: str) -> None:
    """Copy private files into the project directory based on injection rules."""
    for rule in rules:
        src = Path(rule.src)
        dst = Path(project_dir) / rule.dst
        if not src.exists():
            logger.warning("Injection source not found, skipping: %s", src)
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        logger.info("Injected %s -> %s", src, dst)


def remove_injected_files(rules: list[InjectFileRule], project_dir: str) -> None:
    """Remove injected private files from the project directory."""
    for rule in rules:
        dst = Path(project_dir) / rule.dst
        if dst.exists():
            dst.unlink()
            logger.info("Removed injected file: %s", dst)
        else:
            logger.debug("Injected file already removed: %s", dst)
