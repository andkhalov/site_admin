"""Telegram message formatting helpers."""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

MAX_TG_MESSAGE = 4096


def truncate(text: str, limit: int = MAX_TG_MESSAGE) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 30] + "\n\n... (сообщение обрезано)"


def confirm_keyboard(callback_prefix: str = "confirm") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Да", callback_data=f"{callback_prefix}:yes"),
            InlineKeyboardButton("❌ Нет", callback_data=f"{callback_prefix}:no"),
        ]
    ])


def result_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Подтвердить", callback_data="result:accept"),
            InlineKeyboardButton("↩️ Откатить", callback_data="result:rollback"),
        ]
    ])


def rollback_keyboard(commits: list[dict]) -> InlineKeyboardMarkup:
    buttons = []
    for c in commits[:10]:
        label = f"{c['hash'][:7]} — {c['message'][:40]}"
        buttons.append([InlineKeyboardButton(label, callback_data=f"rollback:{c['hash']}")])
    buttons.append([InlineKeyboardButton("Отмена", callback_data="rollback:cancel")])
    return InlineKeyboardMarkup(buttons)


async def send_long(send_func, text: str, **kwargs):
    """Split long text into multiple messages."""
    chunks = []
    while text:
        if len(text) <= MAX_TG_MESSAGE:
            chunks.append(text)
            break
        split_at = text.rfind("\n", 0, MAX_TG_MESSAGE)
        if split_at == -1:
            split_at = MAX_TG_MESSAGE
        chunks.append(text[:split_at])
        text = text[split_at:].lstrip("\n")

    for chunk in chunks:
        await send_func(chunk, **kwargs)
