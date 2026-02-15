"""Tests for services/claude_runner.py."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from services.claude_runner import _find_claude_cli


def test_find_claude_cli():
    """Claude CLI must be found on this host (installed as VS Code extension)."""
    result = _find_claude_cli()
    assert result is not None, "Claude CLI should be found on this host"
    assert os.path.isfile(result)
    assert "claude" in result
