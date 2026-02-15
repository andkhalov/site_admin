"""Operations diary — logs all agent actions to PROJ_FOLDER/materials/diary.md."""

import os
from datetime import datetime
from utils import config


def _ensure_dir():
    if config.MATERIALS_DIR:
        os.makedirs(config.MATERIALS_DIR, exist_ok=True)


def add_entry(action: str, details: str, commit_before: str = "", commit_after: str = "", status: str = "ok"):
    """Append an entry to the diary."""
    _ensure_dir()
    if not config.DIARY_PATH:
        return

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"\n## {now} — {action}\n\n"
    entry += f"**Статус:** {status}\n\n"
    entry += f"{details}\n"
    if commit_before:
        entry += f"\n- Коммит до: `{commit_before[:7]}`\n"
    if commit_after:
        entry += f"- Коммит после: `{commit_after[:7]}`\n"
    entry += "\n---\n"

    header_needed = not os.path.exists(config.DIARY_PATH)
    with open(config.DIARY_PATH, "a", encoding="utf-8") as f:
        if header_needed:
            f.write("# Дневник операций\n\n")
            f.write("Автоматический журнал действий Admin Agent.\n\n---\n")
        f.write(entry)


def add_file_entry(filename: str, saved_path: str, summary: str):
    """Log a received file."""
    add_entry(
        action=f"Получен файл: {filename}",
        details=f"Сохранён: `{saved_path}`\n\nСодержание: {summary}",
    )


def read_recent(n: int = 5) -> str:
    """Read last N entries from the diary."""
    if not config.DIARY_PATH or not os.path.exists(config.DIARY_PATH):
        return "(дневник пуст)"
    with open(config.DIARY_PATH, "r", encoding="utf-8") as f:
        content = f.read()
    sections = content.split("\n## ")
    if len(sections) <= 1:
        return content
    recent = sections[-n:]
    return "\n## ".join(recent)
