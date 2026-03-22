from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery

from app.services.api import api_client

router = Router()
logger = logging.getLogger(__name__)


@router.callback_query(F.data.startswith("paid_"))
async def mark_order_paid(callback: CallbackQuery) -> None:
    if not callback.data or not callback.from_user:
        await callback.answer()
        return
    try:
        order_id = int(callback.data.split("_", 1)[1])
    except (ValueError, IndexError):
        await callback.answer("Некорректные данные", show_alert=True)
        return

    try:
        await api_client.mark_order_paid(
            order_id=order_id,
            telegram_id=callback.from_user.id,
        )
    except Exception as exc:
        logger.exception("mark_order_paid failed")
        await callback.answer(f"Ошибка: {exc}", show_alert=True)
        return

    if callback.message:
        await callback.message.answer(
            f"Заказ №{order_id}: статус обновлён на «Оплачен».",
        )
    await callback.answer("Статус обновлён")


@router.callback_query(F.data.startswith("ship_"))
async def ship_order(callback: CallbackQuery) -> None:
    if not callback.data or not callback.from_user:
        await callback.answer()
        return
    try:
        order_id = int(callback.data.split("_", 1)[1])
    except (ValueError, IndexError):
        await callback.answer("Некорректные данные", show_alert=True)
        return

    try:
        await api_client.admin_set_order_status(
            order_id=order_id,
            status="shipped",
            admin_telegram_id=callback.from_user.id,
        )
    except Exception as exc:
        logger.exception("ship_order failed")
        await callback.answer(f"Ошибка: {exc}", show_alert=True)
        return

    await callback.answer("Заказ отмечен как отправленный")


@router.callback_query(F.data.startswith("cancel_"))
async def cancel_order(callback: CallbackQuery) -> None:
    if not callback.data or not callback.from_user:
        await callback.answer()
        return
    try:
        order_id = int(callback.data.split("_", 1)[1])
    except (ValueError, IndexError):
        await callback.answer("Некорректные данные", show_alert=True)
        return

    try:
        await api_client.admin_set_order_status(
            order_id=order_id,
            status="canceled",
            admin_telegram_id=callback.from_user.id,
        )
    except Exception as exc:
        logger.exception("cancel_order failed")
        await callback.answer(f"Ошибка: {exc}", show_alert=True)
        return

    await callback.answer("Заказ отменён")
