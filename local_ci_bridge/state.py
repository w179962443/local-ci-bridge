"""Persistent state tracking for processed commits via JSON file."""

import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class StateManager:
    """Manages persistent state to track which PR commits have been processed.

    State is stored as a JSON file mapping ``"pr_<number>"`` to commit SHA strings.
    """

    def __init__(self, state_path: str = "state.json") -> None:
        self._path = Path(state_path)
        self._data: dict[str, str] = {}
        self.load()

    def load(self) -> None:
        """Load state from the JSON file."""
        if self._path.exists():
            try:
                text = self._path.read_text(encoding="utf-8")
                self._data = json.loads(text)
                logger.info("Loaded state from %s (%d entries)", self._path, len(self._data))
            except (json.JSONDecodeError, OSError) as e:
                logger.warning("Failed to load state from %s: %s", self._path, e)
                self._data = {}
        else:
            self._data = {}
            logger.info("No existing state file at %s, starting fresh", self._path)

    def save(self) -> None:
        """Persist current state to the JSON file."""
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps(self._data, indent=2), encoding="utf-8")
            logger.debug("State saved to %s", self._path)
        except OSError as e:
            logger.error("Failed to save state to %s: %s", self._path, e)

    def is_processed(self, pull_number: int, commit_sha: str) -> bool:
        """Check if a specific commit in a PR has already been processed."""
        key = f"pr_{pull_number}"
        return self._data.get(key) == commit_sha

    def mark_processed(self, pull_number: int, commit_sha: str) -> None:
        """Mark a specific commit in a PR as processed and save state."""
        key = f"pr_{pull_number}"
        self._data[key] = commit_sha
        self.save()
        logger.info("Marked PR #%d commit %s as processed", pull_number, commit_sha)
