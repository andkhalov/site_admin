"""Tests for services/diary.py."""

import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from services import diary
from utils import config


def test_add_entry(tmp_path, monkeypatch):
    diary_path = str(tmp_path / "diary.md")
    monkeypatch.setattr(config, "DIARY_PATH", diary_path)
    monkeypatch.setattr(config, "MATERIALS_DIR", str(tmp_path))

    diary.add_entry(
        action="Test action",
        details="Some details here",
        commit_before="abc1234",
        commit_after="def5678",
        status="ok",
    )

    assert os.path.exists(diary_path)
    content = open(diary_path).read()
    assert "Test action" in content
    assert "Some details" in content
    assert "abc1234" in content


def test_add_file_entry(tmp_path, monkeypatch):
    diary_path = str(tmp_path / "diary.md")
    monkeypatch.setattr(config, "DIARY_PATH", diary_path)
    monkeypatch.setattr(config, "MATERIALS_DIR", str(tmp_path))

    diary.add_file_entry("test.pdf", "/path/to/test.pdf", "A test file")

    content = open(diary_path).read()
    assert "test.pdf" in content
    assert "A test file" in content


def test_read_recent_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DIARY_PATH", str(tmp_path / "nonexistent.md"))
    result = diary.read_recent()
    assert result == "(дневник пуст)"


def test_read_recent(tmp_path, monkeypatch):
    diary_path = str(tmp_path / "diary.md")
    monkeypatch.setattr(config, "DIARY_PATH", diary_path)
    monkeypatch.setattr(config, "MATERIALS_DIR", str(tmp_path))

    for i in range(3):
        diary.add_entry(action=f"Action {i}", details=f"Details {i}")

    result = diary.read_recent(2)
    assert "Action 2" in result
    assert "Action 1" in result
