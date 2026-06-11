"""YAML configuration loading and validation dataclasses."""

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)


@dataclass
class GithubConfig:
    token: str = ""
    owner: str = ""
    repo: str = ""
    poll_interval_seconds: int = 30


@dataclass
class ProjectConfig:
    repo_dir: str = ""


@dataclass
class InjectFileRule:
    src: str = ""
    dst: str = ""


@dataclass
class BuildConfig:
    command: str = ""
    timeout_seconds: int = 180


@dataclass
class StartConfig:
    command: str = ""
    timeout_seconds: int = 120


@dataclass
class HealthCheckConfig:
    url: str = "http://localhost:8080/actuator/health"
    interval_seconds: int = 3
    max_retries: int = 40


@dataclass
class LogConfig:
    max_chars: int = 3000


@dataclass
class CleanupConfig:
    reset_command: str = ""
    remove_injected: bool = True


@dataclass
class AppConfig:
    github: GithubConfig = field(default_factory=GithubConfig)
    project: ProjectConfig = field(default_factory=ProjectConfig)
    inject_files: list[InjectFileRule] = field(default_factory=list)
    build: BuildConfig = field(default_factory=BuildConfig)
    start: StartConfig = field(default_factory=StartConfig)
    health_check: HealthCheckConfig = field(default_factory=HealthCheckConfig)
    log: LogConfig = field(default_factory=LogConfig)
    cleanup: CleanupConfig = field(default_factory=CleanupConfig)


class ConfigError(ValueError):
    """Raised when configuration is invalid or missing required fields."""


def _get_int(data: dict[str, Any], key: str, default: int) -> int:
    val = data.get(key, default)
    return int(val) if not isinstance(val, int) else val


def _get_bool(data: dict[str, Any], key: str, default: bool) -> bool:
    val = data.get(key, default)
    return bool(val) if not isinstance(val, bool) else val


def _parse_github(data: dict[str, Any]) -> GithubConfig:
    return GithubConfig(
        token=str(data.get("token", "")),
        owner=str(data.get("owner", "")),
        repo=str(data.get("repo", "")),
        poll_interval_seconds=_get_int(data, "poll_interval_seconds", 30),
    )


def _parse_project(data: dict[str, Any]) -> ProjectConfig:
    return ProjectConfig(repo_dir=str(data.get("repo_dir", "")))


def _parse_inject_files(data: list[dict[str, str]]) -> list[InjectFileRule]:
    return [InjectFileRule(src=item["src"], dst=item["dst"]) for item in data]


def _parse_build(data: dict[str, Any]) -> BuildConfig:
    return BuildConfig(
        command=str(data.get("command", "")),
        timeout_seconds=_get_int(data, "timeout_seconds", 180),
    )


def _parse_start(data: dict[str, Any]) -> StartConfig:
    return StartConfig(
        command=str(data.get("command", "")),
        timeout_seconds=_get_int(data, "timeout_seconds", 120),
    )


def _parse_health_check(data: dict[str, Any]) -> HealthCheckConfig:
    return HealthCheckConfig(
        url=str(data.get("url", "http://localhost:8080/actuator/health")),
        interval_seconds=_get_int(data, "interval_seconds", 3),
        max_retries=_get_int(data, "max_retries", 40),
    )


def _parse_log(data: dict[str, Any]) -> LogConfig:
    return LogConfig(max_chars=_get_int(data, "max_chars", 3000))


def _parse_cleanup(data: dict[str, Any]) -> CleanupConfig:
    return CleanupConfig(
        reset_command=str(data.get("reset_command", "")),
        remove_injected=_get_bool(data, "remove_injected", True),
    )


def load_config(path: str) -> AppConfig:
    """Load and validate configuration from a YAML file."""
    config_path = Path(path)
    if not config_path.exists():
        raise ConfigError(f"Configuration file not found: {path}")

    with config_path.open("r", encoding="utf-8") as f:
        data: dict[str, Any] = yaml.safe_load(f)

    if data is None:
        raise ConfigError(f"Configuration file is empty: {path}")

    config = AppConfig(
        github=_parse_github(data.get("github", {})),
        project=_parse_project(data.get("project", {})),
        inject_files=_parse_inject_files(data.get("inject_files", [])),
        build=_parse_build(data.get("build", {})),
        start=_parse_start(data.get("start", {})),
        health_check=_parse_health_check(data.get("health_check", {})),
        log=_parse_log(data.get("log", {})),
        cleanup=_parse_cleanup(data.get("cleanup", {})),
    )

    _validate(config)
    logger.info("Configuration loaded from %s", path)
    return config


def _validate(config: AppConfig) -> None:
    """Validate required configuration fields."""
    errors: list[str] = []
    if not config.github.token:
        errors.append("github.token is required")
    if not config.github.owner:
        errors.append("github.owner is required")
    if not config.github.repo:
        errors.append("github.repo is required")
    if not config.project.repo_dir:
        errors.append("project.repo_dir is required")
    if not config.build.command:
        errors.append("build.command is required")
    if not config.start.command:
        errors.append("start.command is required")

    if errors:
        raise ConfigError("Configuration errors: " + "; ".join(errors))
