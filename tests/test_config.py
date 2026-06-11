"""Tests for config module."""

from pathlib import Path

import pytest

from local_ci_bridge.config import ConfigError, load_config


def _write_config(content: str, tmp_path: Path) -> str:
    config_file = tmp_path / "config.yaml"
    config_file.write_text(content, encoding="utf-8")
    return str(config_file)


class TestLoadConfig:
    def test_loads_full_config(self, tmp_path: Path) -> None:
        config_file = _write_config(
            """
github:
  token: "ghp_test123"
  owner: "test-owner"
  repo: "test-repo"
  poll_interval_seconds: 15
project:
  repo_dir: "/tmp/workspace"
inject_files:
  - src: "/secrets/.env"
    dst: ".env"
build:
  command: "make build"
  timeout_seconds: 120
start:
  command: "make run"
  timeout_seconds: 60
health_check:
  url: "http://localhost:8080/health"
  interval_seconds: 5
  max_retries: 20
log:
  max_chars: 5000
cleanup:
  reset_command: "make reset"
  remove_injected: false
""",
            tmp_path,
        )
        config = load_config(config_file)
        assert config.github.token == "ghp_test123"
        assert config.github.owner == "test-owner"
        assert config.github.repo == "test-repo"
        assert config.github.poll_interval_seconds == 15
        assert config.project.repo_dir == "/tmp/workspace"
        assert len(config.inject_files) == 1
        assert config.inject_files[0].src == "/secrets/.env"
        assert config.inject_files[0].dst == ".env"
        assert config.build.command == "make build"
        assert config.build.timeout_seconds == 120
        assert config.start.command == "make run"
        assert config.health_check.url == "http://localhost:8080/health"
        assert config.log.max_chars == 5000
        assert config.cleanup.reset_command == "make reset"
        assert config.cleanup.remove_injected is False

    def test_loads_minimal_config(self, tmp_path: Path) -> None:
        config_file = _write_config(
            """
github:
  token: "ghp_min"
  owner: "owner"
  repo: "repo"
project:
  repo_dir: "/tmp/ws"
build:
  command: "make"
start:
  command: "make start"
""",
            tmp_path,
        )
        config = load_config(config_file)
        assert config.github.token == "ghp_min"
        assert config.github.poll_interval_seconds == 30
        assert config.inject_files == []
        assert config.log.max_chars == 3000

    def test_missing_config_file(self) -> None:
        with pytest.raises(ConfigError, match="not found"):
            load_config("/nonexistent/path/config.yaml")

    def test_missing_required_fields(self, tmp_path: Path) -> None:
        config_file = _write_config(
            """
project:
  repo_dir: "/tmp/ws"
""",
            tmp_path,
        )
        with pytest.raises(ConfigError, match="github.token is required"):
            load_config(config_file)

    def test_empty_config_file(self, tmp_path: Path) -> None:
        config_file = _write_config("", tmp_path)
        with pytest.raises(ConfigError, match="empty"):
            load_config(str(config_file))

    def test_missing_build_command(self, tmp_path: Path) -> None:
        config_file = _write_config(
            """
github:
  token: "ghp_x"
  owner: "o"
  repo: "r"
project:
  repo_dir: "/tmp/ws"
start:
  command: "run"
""",
            tmp_path,
        )
        with pytest.raises(ConfigError, match="build.command is required"):
            load_config(config_file)

    def test_missing_start_command(self, tmp_path: Path) -> None:
        config_file = _write_config(
            """
github:
  token: "ghp_x"
  owner: "o"
  repo: "r"
project:
  repo_dir: "/tmp/ws"
build:
  command: "build"
""",
            tmp_path,
        )
        with pytest.raises(ConfigError, match="start.command is required"):
            load_config(config_file)
