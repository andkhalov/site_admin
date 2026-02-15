"""Rollback handler — show commits and roll back to selected one."""

import logging
from telegram import Update, CallbackQuery
from telegram.ext import ContextTypes

from services import git_ops, diary
from utils.messaging import rollback_keyboard, confirm_keyboard

logger = logging.getLogger(__name__)


async def rollback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /rollback — show last commits for selection."""
    commits = await git_ops.log(10)
    if not commits:
        await update.message.reply_text("Нет доступных коммитов для отката.")
        return

    await update.message.reply_text(
        "Выберите коммит для отката:",
        reply_markup=rollback_keyboard(commits),
    )


async def handle_rollback_callback(query: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
    """Handle commit selection for rollback."""
    data = query.data.split(":", 1)[1]
    await query.answer()

    if data == "cancel":
        await query.edit_message_text("Откат отменён.")
        return

    commit_hash = data
    context.user_data["rollback_target"] = commit_hash

    # Get commit message for display
    commits = await git_ops.log(20)
    commit_msg = next(
        (c["message"] for c in commits if c["hash"] == commit_hash),
        commit_hash[:7],
    )

    await query.edit_message_text(
        f"Откатить проект к коммиту?\n\n"
        f"`{commit_hash[:7]}` — {commit_msg}\n\n"
        "Все изменения после этого коммита будут потеряны!",
        reply_markup=confirm_keyboard("do_rollback"),
    )


async def handle_do_rollback_callback(query: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
    """Execute the actual rollback after confirmation."""
    answer = query.data.split(":")[1]
    await query.answer()

    if answer == "no":
        context.user_data.pop("rollback_target", None)
        await query.edit_message_text("Откат отменён.")
        return

    target = context.user_data.pop("rollback_target", None)
    if not target:
        await query.edit_message_text("Ошибка: не выбран коммит для отката.")
        return

    current_hash = await git_ops.get_current_hash()
    ok, msg = await git_ops.rollback_to(target)

    if ok:
        diary.add_entry(
            action=f"Откат к {target[:7]}",
            details=f"Откат выполнен.\nБыло: {current_hash[:7]}\nСтало: {target[:7]}",
            commit_before=current_hash,
            commit_after=target,
            status="ok",
        )
        await query.edit_message_text(
            f"Проект откачен к коммиту `{target[:7]}`.\n\n{msg}"
        )
    else:
        await query.edit_message_text(f"Ошибка отката:\n{msg}")
