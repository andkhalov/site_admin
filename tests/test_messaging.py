"""Tests for utils/messaging.py."""

import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from utils.messaging import truncate, confirm_keyboard, result_keyboard, rollback_keyboard


def test_truncate_short():
    assert truncate("hello") == "hello"


def test_truncate_long():
    text = "x" * 5000
    result = truncate(text, limit=100)
    assert len(result) <= 100
    assert "обрезано" in result


def test_confirm_keyboard():
    kb = confirm_keyboard("test")
    assert len(kb.inline_keyboard) == 1
    buttons = kb.inline_keyboard[0]
    assert len(buttons) == 2
    assert buttons[0].callback_data == "test:yes"
    assert buttons[1].callback_data == "test:no"


def test_result_keyboard():
    kb = result_keyboard()
    buttons = kb.inline_keyboard[0]
    assert buttons[0].callback_data == "result:accept"
    assert buttons[1].callback_data == "result:rollback"


def test_rollback_keyboard():
    commits = [
        {"hash": "abc1234567890", "message": "first commit"},
        {"hash": "def4567890123", "message": "second commit"},
    ]
    kb = rollback_keyboard(commits)
    # 2 commit buttons + 1 cancel button
    assert len(kb.inline_keyboard) == 3
    assert kb.inline_keyboard[0][0].callback_data == "rollback:abc1234567890"
    assert kb.inline_keyboard[2][0].callback_data == "rollback:cancel"
