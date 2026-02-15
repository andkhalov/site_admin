import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the same directory as this package
_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_ENV_PATH)


def get(key: str, default: str = "") -> str:
    return os.getenv(key, default)


TG_BOT_KEY = get("TG_BOT_KEY")
TG_BOT_NAME = get("TG_BOT_NAME")
BOT_PASS = get("BOT_PASS")
SITE_FOLDER = get("SITE_FOLDER")
PROJ_FOLDER = get("PROJ_FOLDER")
SITE_URL = get("SITE_URL")
CLAUDE_CLI_PATH = get("CLAUDE_CLI_PATH", "claude")
GUNICORN_SERVICE = get("GUNICORN_SERVICE", "quinta-gunicorn")

MATERIALS_DIR = os.path.join(PROJ_FOLDER, "materials") if PROJ_FOLDER else ""
DIARY_PATH = os.path.join(MATERIALS_DIR, "diary.md") if MATERIALS_DIR else ""
AUTH_FILE = Path(__file__).resolve().parent.parent / "authorized_users.json"
