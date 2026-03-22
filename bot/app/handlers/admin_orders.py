from __future__ import annotations

import logging

import httpx
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.filters.is_admin import IsAdmin
from app.services.api import api_client

router = Router()
logger = logging.getLogger(__name__)


@router.message(IsAdmin(), Command("active_orders"))
async def active_orders(message: Message) -> None:
    if not message.from_user:
        return

    admin_id = message.from_user.id

    try:
        data = await api_client.admin_get_active_orders(admin_id)
    except httpx.HTTPError:
        logger.exception("admin_get_active_orders failed")
        await message.answer("Нет доступа или ошибка API.")
        return

    orders = data.get("items") or []

    if not orders:
        await message.answer("Активных заказов нет.")
        return

    text_lines = ["Активные заказы:\n"]

    for o in orders:
        text_lines.append(
            f"№{o['id']} — {o['status']} — {o['total']}",
        )

    await message.answer("\n".join(text_lines))
