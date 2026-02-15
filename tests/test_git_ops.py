"""Tests for services/git_ops.py — uses actual git repo at PROJ_FOLDER."""

import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from services import git_ops


@pytest.mark.asyncio
async def test_status():
    result = await git_ops.status()
    assert isinstance(result, str)


@pytest.mark.asyncio
async def test_log():
    commits = await git_ops.log(5)
    assert isinstance(commits, list)
    if commits:
        assert "hash" in commits[0]
        assert "message" in commits[0]


@pytest.mark.asyncio
async def test_get_current_hash():
    h = await git_ops.get_current_hash()
    assert len(h) >= 7


@pytest.mark.asyncio
async def test_diff_stat():
    result = await git_ops.diff_stat()
    assert isinstance(result, str)
