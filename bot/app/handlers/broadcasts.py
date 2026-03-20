from __future__ import annotations

import html
import logging

import httpx
from aiogram.types import Message

from app.services.api import api_client

logger = logging.getLogger(__name__)


def _build_broadcast_text(item: dict) -> str:
    title = str(item.get("title") or "").strip()
    message = str(item.get("message") or "").strip()

    parts: list[str] = []
    if title:
        parts.append(f"<b>{html.escape(title)}</b>")
    if message:
        if parts:
            parts.append("")
        parts.append(html.escape(message))

    return "\n".join(parts).strip() or "Empty broadcast"


async def send_broadcasts(message: Message) -> None:
    try:
        bot_settings = await api_client.get_settings()
    except httpx.HTTPError:
        await message.answer("Could not load settings.")
        return

    admin_chat_id = bot_settings.get("admin_chat_id")
    if not admin_chat_id or message.from_user.id != int(admin_chat_id):
        await message.answer("Access denied.")
        return

    try:
        broadcasts = await api_client.get_pending_broadcasts()
        customers = await api_client.get_customers()
    except httpx.HTTPError:
        await message.answer("Could not load broadcasts or customers.")
        return

    if not broadcasts:
        await message.answer("No pending broadcasts.")
        return

    if not customers:
        await message.answer("No customers to send to.")
        return

    total_sent = 0

    for broadcast in broadcasts:
        text = _build_broadcast_text(broadcast)
        sent_count = 0

        for customer in customers:
            telegram_id = customer.get("telegram_id")
            if not telegram_id:
                continue

            try:
                await message.bot.send_message(
                    chat_id=int(telegram_id),
                    text=text,
                    parse_mode="HTML",
                )
                sent_count += 1
                total_sent += 1
            except Exception:
                logger.exception(
                    "Broadcast %s: failed to send to %s",
                    broadcast.get("id"),
                    telegram_id,
                )

        try:
            await api_client.mark_broadcast_sent(int(broadcast["id"]))
        except httpx.HTTPError:
            logger.exception("mark_broadcast_sent failed for id=%s", broadcast.get("id"))

        await message.answer(
            f"Broadcast #{broadcast['id']} sent to {sent_count} users."
        )

    await message.answer(f"Done. Total messages sent: {total_sent}.")
