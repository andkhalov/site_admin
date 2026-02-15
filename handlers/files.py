"""File upload handler — receive files via Telegram, save and analyze."""

import os
import logging
from telegram import Update
from telegram.ext import ContextTypes

from services import claude_runner, diary
from utils import config
from utils.messaging import send_long

logger = logging.getLogger(__name__)


async def file_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle incoming file/document from Telegram."""
    document = update.message.document
    if not document:
        return

    filename = document.file_name or "unnamed_file"
    await update.message.reply_text(f"Получен файл: {filename}\nСохраняю и анализирую...")

    # Ensure materials directory exists
    os.makedirs(config.MATERIALS_DIR, exist_ok=True)

    # Download file
    save_path = os.path.join(config.MATERIALS_DIR, filename)
    tg_file = await context.bot.get_file(document.file_id)
    await tg_file.download_to_drive(save_path)

    logger.info("File saved: %s -> %s", filename, save_path)

    # Analyze the file with Claude
    analyze_prompt = (
        f"Получен файл '{filename}', сохранён в {save_path}.\n"
        "Проанализируй содержимое файла и дай краткий пересказ на русском. "
        "Если это документ — опиши основные тезисы. "
        "Если изображение — опиши что на нём. "
        "Если код — опиши что делает."
    )
    ok, summary = await claude_runner.run(analyze_prompt)

    if not ok:
        summary = "(не удалось проанализировать файл автоматически)"

    # Log to diary
    diary.add_file_entry(filename, save_path, summary)

    # Store file location in context for future questions
    files_registry = context.bot_data.setdefault("files", {})
    files_registry[filename] = {
        "path": save_path,
        "summary": summary,
    }

    await send_long(
        update.message.reply_text,
        f"Файл сохранён: `{save_path}`\n\n"
        f"Анализ:\n{summary}\n\n"
        "Можете задавать вопросы по этому файлу.",
    )


async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle photo uploads (compressed images)."""
    photo = update.message.photo[-1]  # Largest size
    await update.message.reply_text("Получено фото. Сохраняю...")

    os.makedirs(config.MATERIALS_DIR, exist_ok=True)

    filename = f"photo_{photo.file_unique_id}.jpg"
    save_path = os.path.join(config.MATERIALS_DIR, filename)
    tg_file = await context.bot.get_file(photo.file_id)
    await tg_file.download_to_drive(save_path)

    diary.add_file_entry(filename, save_path, "Фото получено через Telegram")

    files_registry = context.bot_data.setdefault("files", {})
    files_registry[filename] = {"path": save_path, "summary": "Фото"}

    await update.message.reply_text(f"Фото сохранено: `{save_path}`")
