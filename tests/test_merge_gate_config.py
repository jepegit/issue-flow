"""The test command and yolo size-limit settings."""

from __future__ import annotations

from pathlib import Path

import pytest

from issue_flow.config import Settings
from issue_flow.config_ops import parse_config_value


def _config(root: Path, body: str) -> None:
    folder = root / ".issueflows"
    folder.mkdir()
    (folder / "config.toml").write_text(f"[issueflow]\n{body}\n", encoding="utf-8")


def test_defaults(tmp_path: Path) -> None:
    settings = Settings()
    assert settings.resolve_test_command(tmp_path) == ""
    assert settings.resolve_yolo_max_files(tmp_path) == 10
    assert settings.resolve_yolo_max_lines(tmp_path) == 400


def test_project_config_wins_over_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ISSUEFLOW_TEST_COMMAND", "from-env")
    monkeypatch.setenv("ISSUEFLOW_YOLO_MAX_FILES", "7")
    monkeypatch.setenv("ISSUEFLOW_YOLO_MAX_LINES", "70")
    _config(tmp_path, 'test_command = "npm test"\nyolo_max_files = 0')
    settings = Settings()
    assert settings.resolve_test_command(tmp_path) == "npm test"
    assert settings.resolve_yolo_max_files(tmp_path) == 0
    assert settings.resolve_yolo_max_lines(tmp_path) == 70


def test_invalid_limits_fall_back_to_the_default(tmp_path: Path) -> None:
    _config(tmp_path, 'yolo_max_files = -1\nyolo_max_lines = "many"')
    settings = Settings()
    assert settings.resolve_yolo_max_files(tmp_path) == 10
    assert settings.resolve_yolo_max_lines(tmp_path) == 400


def test_config_set_accepts_zero_but_not_negative_limits() -> None:
    assert parse_config_value("yolo_max_files", "0") == 0
    with pytest.raises(ValueError, match="0 \\(no limit\\) or more"):
        parse_config_value("yolo_max_files", "-1")
