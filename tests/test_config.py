"""Tests for utils/config.py."""

import os
import sys

# Ensure admin_gent is in path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def test_config_loads():
    from utils import config

    # These should be loaded from .env
    assert config.TG_BOT_KEY, "TG_BOT_KEY should be set"
    assert config.PROJ_FOLDER, "PROJ_FOLDER should be set"
    assert config.SITE_FOLDER, "SITE_FOLDER should be set"


def test_config_paths():
    from utils import config

    assert config.MATERIALS_DIR.endswith("materials")
    assert config.DIARY_PATH.endswith("diary.md")


def test_config_get():
    from utils import config

    os.environ["TEST_VAR_XYZ"] = "hello"
    assert config.get("TEST_VAR_XYZ") == "hello"
    assert config.get("NONEXISTENT_VAR", "default") == "default"
    del os.environ["TEST_VAR_XYZ"]
