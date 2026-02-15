"""Handle change requests — the main workflow.

Flow:
1. User sends a text message describing what they want
2. Bot asks Claude to create a plan
3. Bot sends the plan for confirmation (Да/Нет)
4. On confirm: checkpoint commit → Claude executes → test → report → confirm/rollback
5. On final confirm: commit result
6. On rollback: git reset to checkpoint
"""

import logging
from telegram import Update, CallbackQuery
from telegram.ext import ContextTypes

from utils import config
from services import claude_runner, git_ops, testing, diary
from utils.messaging import confirm_keyboard, result_keyboard, send_long

logger = logging.getLogger(__name__)


async def handle_change_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """User sent a text message describing what they want to change."""
    task = update.message.text.strip()
    chat_id = update.effective_chat.id

    await update.message.reply_text("Анализирую запрос и составляю план...")

    # Ask Claude to create a plan (not execute yet)
    plan_prompt = (
        f"Пользователь просит: {task}\n\n"
        f"Проект находится в {config.PROJ_FOLDER}, приложение в {config.SITE_FOLDER}.\n"
        "Составь конкретный план действий: что именно нужно изменить, в каких файлах. "
        "НЕ выполняй изменения, только опиши план. Будь лаконичным."
    )
    ok, plan = await claude_runner.run(plan_prompt)

    if not ok:
        await update.message.reply_text(
            f"Не удалось составить план:\n\n{plan}\n\n"
            "Claude не работает, обратитесь к админу."
        )
        return

    # Store context for the callback
    context.user_data["pending_task"] = task
    context.user_data["pending_plan"] = plan

    await send_long(
        update.message.reply_text,
        f"Задача: {task}\n\n"
        f"План:\n{plan}\n\n"
        "Выполнить?",
        reply_markup=confirm_keyboard("change"),
    )


async def handle_change_callback(query: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
    """Handle Да/Нет on the change plan."""
    answer = query.data.split(":")[1]
    await query.answer()

    if answer == "no":
        context.user_data.pop("pending_task", None)
        context.user_data.pop("pending_plan", None)
        await query.edit_message_text("Отменено. Жду новых задач.")
        return

    task = context.user_data.get("pending_task", "")
    if not task:
        await query.edit_message_text("Ошибка: задача не найдена. Отправьте запрос заново.")
        return

    await query.edit_message_text("Выполняю...\n\n1️⃣ Создаю checkpoint коммит...")

    # Step 1: Checkpoint commit
    checkpoint_hash = await git_ops.get_current_hash()
    context.user_data["checkpoint_hash"] = checkpoint_hash
    ok, msg = await git_ops.commit_checkpoint(task[:50])
    if ok:
        checkpoint_hash = await git_ops.get_current_hash()
        context.user_data["checkpoint_hash"] = checkpoint_hash

    await query.message.reply_text("2️⃣ Выполняю изменения через Claude...")

    # Step 2: Execute changes
    exec_prompt = (
        f"Выполни следующую задачу в проекте:\n\n{task}\n\n"
        f"Проект: {config.PROJ_FOLDER}\nПриложение: {config.SITE_FOLDER}\n"
        "Сделай конкретные изменения в файлах. Отчитайся что сделал."
    )
    ok, result = await claude_runner.run(exec_prompt)

    if not ok:
        await query.message.reply_text(
            f"Ошибка выполнения:\n\n{result}\n\n"
            "Откатываю к checkpoint..."
        )
        await git_ops.rollback_to(context.user_data["checkpoint_hash"])
        diary.add_entry(
            action=f"Изменение: {task[:50]}",
            details=f"Ошибка: {result}",
            commit_before=checkpoint_hash,
            status="ошибка",
        )
        return

    await query.message.reply_text("3️⃣ Тестирую результат...")

    # Step 3: Test
    test_ok, test_msg = await testing.run_all_checks()
    context.user_data["change_result"] = result

    status_icon = "✅" if test_ok else "⚠️"
    await send_long(
        query.message.reply_text,
        f"Результат:\n\n{result}\n\n"
        f"Тесты: {status_icon}\n{test_msg}\n\n"
        "Подтвердить изменения или откатить?",
        reply_markup=result_keyboard(),
    )


async def handle_result_callback(query: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
    """Handle Подтвердить/Откатить after changes are made."""
    answer = query.data.split(":")[1]
    await query.answer()

    task = context.user_data.get("pending_task", "изменение")
    checkpoint = context.user_data.get("checkpoint_hash", "")

    if answer == "rollback":
        if checkpoint:
            ok, msg = await git_ops.rollback_to(checkpoint)
            diary.add_entry(
                action=f"Откат: {task[:50]}",
                details=f"Пользователь отклонил изменения.\n{msg}",
                commit_before=checkpoint,
                status="откат",
            )
            await query.edit_message_text(f"Откачено к состоянию до изменений.\n{msg}")
        else:
            await query.edit_message_text("Ошибка: не найден checkpoint для отката.")
    else:
        # Accept — commit the result
        ok, msg = await git_ops.commit_result("feat", task[:50])
        new_hash = await git_ops.get_current_hash()
        diary.add_entry(
            action=f"Изменение: {task[:50]}",
            details=context.user_data.get("change_result", ""),
            commit_before=checkpoint,
            commit_after=new_hash,
            status="ok",
        )
        await query.edit_message_text(
            f"Изменения подтверждены и закоммичены.\n"
            f"Коммит: `{new_hash[:7]}`"
        )

    # Cleanup
    for key in ["pending_task", "pending_plan", "checkpoint_hash", "change_result"]:
        context.user_data.pop(key, None)
