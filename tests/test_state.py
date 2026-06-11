"""Tests for state module."""

from pathlib import Path

from local_ci_bridge.state import StateManager


class TestStateManager:
    def test_new_state_is_empty(self, tmp_path: Path) -> None:
        state = StateManager(state_path=str(tmp_path / "state.json"))
        assert state._data == {}

    def test_mark_and_check_processed(self, tmp_path: Path) -> None:
        state = StateManager(state_path=str(tmp_path / "state.json"))
        state.mark_processed(1, "abc123")

        assert state.is_processed(1, "abc123") is True
        assert state.is_processed(1, "def456") is False
        assert state.is_processed(2, "abc123") is False

    def test_persistence(self, tmp_path: Path) -> None:
        state_path = str(tmp_path / "state.json")
        state1 = StateManager(state_path=state_path)
        state1.mark_processed(1, "abc123")

        # Create a new StateManager to load from disk
        state2 = StateManager(state_path=state_path)
        assert state2.is_processed(1, "abc123") is True

    def test_overwrite_on_new_commit(self, tmp_path: Path) -> None:
        state = StateManager(state_path=str(tmp_path / "state.json"))
        state.mark_processed(1, "abc123")
        assert state.is_processed(1, "abc123") is True

        state.mark_processed(1, "def456")
        assert state.is_processed(1, "abc123") is False
        assert state.is_processed(1, "def456") is True

    def test_corrupted_state_file(self, tmp_path: Path) -> None:
        state_path = tmp_path / "state.json"
        state_path.write_text("invalid json{{{", encoding="utf-8")

        state = StateManager(state_path=str(state_path))
        assert state._data == {}
