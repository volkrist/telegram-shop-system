from __future__ import annotations

import asyncio
import logging

import httpx
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.filters.is_admin import IsAdmin
from app.services.api import api_client

router = Router()
logger = logging.getLogger(__name__)


async def _send_one_broadcast(bot, broadcast: dict) -> None:
    customers = await api_client.get_all_customers()

    sent = 0
    errors = 0

    for customer in customers:
        telegram_id = customer.get("telegram_id")
        if not telegram_id:
            continue

        try:
            image = broadcast.get("image")
            text = broadcast.get("text") or broadcast.get("message") or ""

            if image:
                await bot.send_photo(
                    chat_id=int(telegram_id),
                    photo=image,
                    caption=text or None,
                )
            else:
                await bot.send_message(
                    chat_id=int(telegram_id),
                    text=text or " ",
                )
            sent += 1
        except Exception:
            logger.exception(
                "Broadcast %s: failed to send to %s",
                broadcast.get("id"),
                telegram_id,
            )
            errors += 1

    try:
        await api_client.mark_broadcast_sent(
            int(broadcast["id"]),
            sent_count=sent,
            error_count=errors,
        )
    except httpx.HTTPError:
        logger.exception("mark_broadcast_sent failed for id=%s", broadcast.get("id"))


async def _run_broadcasts(bot) -> None:
    try:
        broadcasts = await api_client.get_pending_broadcasts()
    except httpx.HTTPError:
        logger.exception("get_pending_broadcasts in background task failed")
        return

    for broadcast in broadcasts:
        await _send_one_broadcast(bot, broadcast)


@router.message(IsAdmin(), Command("send_broadcasts"))
async def send_broadcasts(message: Message) -> None:
    asyncio.create_task(_run_broadcasts(message.bot))
    await message.answer("Рассылка принята в обработку и отправляется в фоне.")
