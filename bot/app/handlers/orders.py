from __future__ import annotations

import httpx
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.services.api import api_client

router = Router()

_STATUS_LABELS: dict[str, str] = {
    "new": "новый",
    "pending_payment": "ожидает оплаты",
    "paid": "оплачен",
    "processing": "в обработке",
    "shipped": "отправлен",
    "completed": "завершён",
    "canceled": "отменён",
}


@router.message(Command("orders"))
async def cmd_orders(message: Message) -> None:
    user = message.from_user
    if not user:
        return
    try:
        items = await api_client.list_customer_orders(user.id)
    except httpx.HTTPError:
        await message.answer("Не удалось загрузить заказы. Попробуйте позже.")
        return
    if not items:
        await message.answer("Заказов пока нет.")
        return
    lines: list[str] = []
    for o in items:
        oid = o.get("id")
        st = str(o.get("status", ""))
        total = o.get("total", "")
        label = _STATUS_LABELS.get(st, st)
        lines.append(f"№{oid} — {label} — {total}")
    await message.answer("Ваши заказы:\n" + "\n".join(lines))
