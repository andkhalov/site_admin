"""Report and status handlers."""

import logging
from telegram import Update
from telegram.ext import ContextTypes

from services import git_ops, claude_runner, diary, testing
from utils import config
from utils.messaging import send_long

logger = logging.getLogger(__name__)


async def status_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /status — quick project status."""
    git_status = await git_ops.status()
    commits = await git_ops.log(5)
    commit_lines = "\n".join(
        f"  {c['hash'][:7]} — {c['message']}" for c in commits
    )

    site_ok, site_msg = await testing.check_site_url()
    site_icon = "✅" if site_ok else "❌"

    text = (
        f"Проект: {config.PROJ_FOLDER}\n"
        f"Сайт: {site_icon} {site_msg}\n\n"
        f"Git status:\n{git_status}\n\n"
        f"Последние коммиты:\n{commit_lines}"
    )
    await send_long(update.message.reply_text, text)


async def report_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /report — detailed analysis via Claude."""
    await update.message.reply_text("Генерирую отчёт, это может занять минуту...")

    prompt = (
        f"Сделай краткий отчёт о состоянии проекта в {config.PROJ_FOLDER}:\n"
        "1. Структура файлов (кратко)\n"
        "2. Последние изменения (git log -5)\n"
        "3. Состояние сайта\n"
        "4. Потенциальные проблемы\n"
        "Отвечай на русском, лаконично."
    )
    ok, report = await claude_runner.run(prompt)

    if not ok:
        await update.message.reply_text(
            f"Не удалось сгенерировать отчёт:\n{report}\n\n"
            "Claude не работает, обратитесь к админу."
        )
        return

    await send_long(update.message.reply_text, f"Отчёт по проекту:\n\n{report}")


async def diary_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /diary — show recent diary entries."""
    recent = diary.read_recent(5)
    await send_long(
        update.message.reply_text,
        f"Последние записи дневника:\n\n{recent}",
    )
