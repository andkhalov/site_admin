#!/usr/bin/env python3
"""Admin Agent — Telegram bot daemon for managing a web project."""

import sys
import os
import logging

# Ensure the package root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)

from utils import config
from handlers import auth, changes, reports, files, rollback
from services import deploy

logging.basicConfig(
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("admin_agent")


# --- Guard: check authorization on every non-/start message ---

async def auth_guard(update: Update, context):
    """Check if user is authorized before processing."""
    if not update.effective_chat:
        return False
    chat_id = update.effective_chat.id
    if not auth.is_authorized(chat_id):
        # Check if this is a password attempt
        if update.message and update.message.text:
            handled = await auth.password_handler(update, context)
            if handled:
                return False  # password_handler already replied
        await update.message.reply_text(
            "Вы не авторизованы. Используйте /start для входа."
        )
        return False
    return True


# --- Message dispatcher ---

async def text_handler(update: Update, context):
    """Route text messages to appropriate handler."""
    if not await auth_guard(update, context):
        return

    # If user is awaiting password, handle it
    if context.user_data.get("awaiting_password"):
        await auth.password_handler(update, context)
        return

    # Otherwise treat as a change request
    await changes.handle_change_request(update, context)


# --- Command wrappers with auth check ---

async def cmd_status(update: Update, context):
    if not await auth_guard(update, context):
        return
    await reports.status_handler(update, context)


async def cmd_report(update: Update, context):
    if not await auth_guard(update, context):
        return
    await reports.report_handler(update, context)


async def cmd_diary(update: Update, context):
    if not await auth_guard(update, context):
        return
    await reports.diary_handler(update, context)


async def cmd_rollback(update: Update, context):
    if not await auth_guard(update, context):
        return
    await rollback.rollback_handler(update, context)


async def cmd_deploy(update: Update, context):
    if not await auth_guard(update, context):
        return
    await update.message.reply_text("Запускаю деплой...")
    ok, msg = await deploy.full_deploy()
    icon = "✅" if ok else "❌"
    await update.message.reply_text(f"Деплой: {icon}\n\n{msg}")


async def cmd_help(update: Update, context):
    await auth.help_handler(update, context)


# --- Callback query router ---

async def callback_router(update: Update, context):
    """Route inline keyboard callbacks."""
    query = update.callback_query
    if not query or not query.data:
        return

    prefix = query.data.split(":")[0]

    if prefix == "change":
        await changes.handle_change_callback(query, context)
    elif prefix == "result":
        await changes.handle_result_callback(query, context)
    elif prefix == "rollback":
        await rollback.handle_rollback_callback(query, context)
    elif prefix == "do_rollback":
        await rollback.handle_do_rollback_callback(query, context)
    else:
        await query.answer("Неизвестная команда")


# --- File handler wrapper ---

async def document_handler(update: Update, context):
    if not await auth_guard(update, context):
        return
    await files.file_handler(update, context)


async def photo_handler_wrapper(update: Update, context):
    if not await auth_guard(update, context):
        return
    await files.photo_handler(update, context)


# --- Main ---

def main():
    if not config.TG_BOT_KEY:
        logger.error("TG_BOT_KEY not set in .env")
        sys.exit(1)

    logger.info("Starting Admin Agent bot: %s", config.TG_BOT_NAME)
    logger.info("Managing project: %s", config.PROJ_FOLDER)
    logger.info("Site folder: %s", config.SITE_FOLDER)

    app = ApplicationBuilder().token(config.TG_BOT_KEY).build()

    # Commands
    app.add_handler(CommandHandler("start", auth.start_handler))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("report", cmd_report))
    app.add_handler(CommandHandler("diary", cmd_diary))
    app.add_handler(CommandHandler("rollback", cmd_rollback))
    app.add_handler(CommandHandler("deploy", cmd_deploy))

    # Callback queries (inline keyboard buttons)
    app.add_handler(CallbackQueryHandler(callback_router))

    # File uploads
    app.add_handler(MessageHandler(filters.Document.ALL, document_handler))
    app.add_handler(MessageHandler(filters.PHOTO, photo_handler_wrapper))

    # Text messages (change requests) — must be last
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    logger.info("Bot is running. Press Ctrl+C to stop.")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
