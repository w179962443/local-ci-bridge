"""Tests for injector module."""

from pathlib import Path

from local_ci_bridge.config import InjectFileRule
from local_ci_bridge.injector import inject_files, remove_injected_files


class TestInjectFiles:
    def test_injects_files(self, tmp_path: Path) -> None:
        src_file = tmp_path / "secrets" / ".env"
        src_file.parent.mkdir(parents=True)
        src_file.write_text("DB_PASSWORD=secret", encoding="utf-8")

        project_dir = tmp_path / "project"
        project_dir.mkdir()

        rules = [InjectFileRule(src=str(src_file), dst=".env")]
        inject_files(rules, str(project_dir))

        dst_file = project_dir / ".env"
        assert dst_file.exists()
        assert dst_file.read_text(encoding="utf-8") == "DB_PASSWORD=secret"

    def test_injects_to_subdirectory(self, tmp_path: Path) -> None:
        src_file = tmp_path / "data" / "app.db"
        src_file.parent.mkdir(parents=True)
        src_file.write_text("dbdata", encoding="utf-8")

        project_dir = tmp_path / "project"
        project_dir.mkdir()

        rules = [InjectFileRule(src=str(src_file), dst="data/app.db")]
        inject_files(rules, str(project_dir))

        dst_file = project_dir / "data" / "app.db"
        assert dst_file.exists()
        assert dst_file.read_text(encoding="utf-8") == "dbdata"

    def test_skips_missing_source(self, tmp_path: Path) -> None:
        project_dir = tmp_path / "project"
        project_dir.mkdir()

        rules = [InjectFileRule(src="/nonexistent/file", dst=".env")]
        inject_files(rules, str(project_dir))

        assert not (project_dir / ".env").exists()

    def test_injects_multiple_files(self, tmp_path: Path) -> None:
        src1 = tmp_path / ".env"
        src1.write_text("ENV=dev", encoding="utf-8")
        src2 = tmp_path / "app.db"
        src2.write_text("data", encoding="utf-8")

        project_dir = tmp_path / "project"
        project_dir.mkdir()

        rules = [
            InjectFileRule(src=str(src1), dst=".env"),
            InjectFileRule(src=str(src2), dst="data/app.db"),
        ]
        inject_files(rules, str(project_dir))

        assert (project_dir / ".env").exists()
        assert (project_dir / "data" / "app.db").exists()


class TestRemoveInjectedFiles:
    def test_removes_injected_files(self, tmp_path: Path) -> None:
        project_dir = tmp_path / "project"
        project_dir.mkdir()
        env_file = project_dir / ".env"
        env_file.write_text("test", encoding="utf-8")

        rules = [InjectFileRule(src="/secrets/.env", dst=".env")]
        remove_injected_files(rules, str(project_dir))

        assert not env_file.exists()

    def test_handles_missing_files(self, tmp_path: Path) -> None:
        project_dir = tmp_path / "project"
        project_dir.mkdir()

        rules = [InjectFileRule(src="/secrets/.env", dst=".env")]
        remove_injected_files(rules, str(project_dir))
