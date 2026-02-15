"""Authentication handler — password-based access control."""

import json
import logging
from telegram import Update
from telegram.ext import ContextTypes

from utils import config

logger = logging.getLogger(__name__)

_authorized: set[int] = set()


def _load_authorized():
    global _authorized
    try:
        if config.AUTH_FILE.exists():
            data = json.loads(config.AUTH_FILE.read_text())
            _authorized = set(data)
    except Exception:
        _authorized = set()


def _save_authorized():
    try:
        config.AUTH_FILE.write_text(json.dumps(list(_authorized)))
    except Exception as e:
        logger.error("Failed to save authorized users: %s", e)


def is_authorized(chat_id: int) -> bool:
    if not _authorized:
        _load_authorized()
    return chat_id in _authorized


def authorize(chat_id: int):
    _authorized.add(chat_id)
    _save_authorized()


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    chat_id = update.effective_chat.id
    if is_authorized(chat_id):
        await update.message.reply_text(
            "Вы уже авторизованы. Отправьте текстовое сообщение с задачей или используйте команды:\n\n"
            "/status — состояние проекта\n"
            "/report — подробный отчёт\n"
            "/rollback — откат изменений\n"
            "/deploy — деплой\n"
            "/diary — дневник операций\n"
            "/help — справка"
        )
        return

    await update.message.reply_text(
        "Добро пожаловать! Для доступа введите пароль:"
    )
    context.user_data["awaiting_password"] = True


async def password_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Check password from user."""
    if not context.user_data.get("awaiting_password"):
        return False  # Not handling this message

    chat_id = update.effective_chat.id
    text = update.message.text.strip()

    if text == config.BOT_PASS:
        authorize(chat_id)
        context.user_data["awaiting_password"] = False
        logger.info("User %s authorized", chat_id)
        await update.message.reply_text(
            "Авторизация успешна! Теперь вы можете управлять проектом.\n\n"
            "Просто напишите что хотите сделать, или используйте команды:\n"
            "/status — состояние проекта\n"
            "/report — подробный отчёт\n"
            "/rollback — откат изменений\n"
            "/deploy — деплой\n"
            "/diary — дневник операций\n"
            "/help — справка"
        )
        return True

    await update.message.reply_text("Неверный пароль. Попробуйте ещё раз:")
    return True


async def help_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command."""
    await update.message.reply_text(
        "Я — Admin Agent, управляю вашим проектом.\n\n"
        "Команды:\n"
        "/status — текущее состояние проекта (git status)\n"
        "/report — подробный анализ проекта\n"
        "/rollback — откатить изменения к предыдущей версии\n"
        "/deploy — задеплоить текущую версию\n"
        "/diary — последние записи из дневника\n"
        "/help — эта справка\n\n"
        "Или просто напишите текстом что хотите сделать — "
        "я составлю план и попрошу подтверждение перед любым изменением.\n\n"
        "Также можете отправить файл — я сохраню его и проанализирую."
    )
