from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any

import httpx
from aiogram import Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.callbacks.checkout import CheckoutCallback
from app.services.api import api_client
from app.states.checkout import CheckoutState

router = Router()
logger = logging.getLogger(__name__)


def _format_admin_order_text(
    order_id: Any,
    name: str,
    phone: str,
    cart_items: list[dict[str, Any]],
) -> str:
    lines = [
        f"New order #{order_id}",
        f"Name: {name}",
        f"Phone: {phone}",
        "",
        "Items:",
    ]
    total = Decimal("0")
    for item in cart_items:
        item_name = item.get("name", "Item")
        qty = int(item.get("quantity", 1))
        lt = item.get("line_total")
        if lt is not None:
            total += Decimal(str(lt))
        lines.append(f"- {item_name} x {qty}")
    lines.extend(["", f"Total: {total:.2f}"])
    return "\n".join(lines)


@router.callback_query(CheckoutCallback.filter())
async def start_checkout(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(CheckoutState.waiting_name)
    await callback.message.answer("Enter your name:")
    await callback.answer()


@router.message(CheckoutState.waiting_name)
async def checkout_name(message: Message, state: FSMContext) -> None:
    if not message.text:
        await message.answer("Please send your name as text.")
        return

    name = message.text.strip()
    if len(name) < 2:
        await message.answer("Name too short. Try again.")
        return

    await state.update_data(name=name)
    await state.set_state(CheckoutState.waiting_phone)
    await message.answer("Enter your phone number:")


@router.message(CheckoutState.waiting_phone)
async def checkout_phone(message: Message, state: FSMContext) -> None:
    if not message.text:
        await message.answer("Please send your phone as text.")
        return

    phone = message.text.strip()
    if len(phone) < 5:
        await message.answer("Invalid phone. Try again.")
        return

    data = await state.get_data()
    name = data.get("name")
    if not name:
        await state.clear()
        await message.answer("Session expired. Open checkout from the cart again.")
        return

    user = message.from_user
    if not user:
        await state.clear()
        return

    tg_id = user.id
    try:
        cart_items = await api_client.get_cart(tg_id)
    except httpx.HTTPError:
        logging.exception("get_cart before checkout failed for %s", tg_id)
        await message.answer("Could not load cart. Try again.")
        await state.clear()
        return

    if not cart_items:
        await message.answer("Cart is empty. Add a product via /catalog first.")
        await state.clear()
        return

    try:
        order = await api_client.create_order(
            telegram_id=tg_id,
            name=name,
            phone=phone,
        )
    except httpx.HTTPStatusError as exc:
        logging.exception("create_order failed for %s", user.id)
        err_text = "Failed to create order. Try again later."
        try:
            body = exc.response.json()
            if isinstance(body, dict) and body.get("error") == "Cart empty":
                err_text = "Cart is empty. Add a product via /catalog first."
        except (ValueError, TypeError):
            pass
        await message.answer(err_text)
        await state.clear()
        return
    except httpx.HTTPError:
        logging.exception("create_order failed for %s", user.id)
        await message.answer("Failed to create order. Try again later.")
        await state.clear()
        return

    order_id = order.get("order_id", order.get("id"))
    bot = message.bot
    await message.answer(
        f"Order created\n\nID заказа: {order_id}",
    )
    await state.clear()

    try:
        bot_settings = await api_client.get_settings()
        raw_admin = bot_settings.get("admin_chat_id")
        if raw_admin is None:
            logger.info("Admin notify skipped: admin_chat_id is null/missing in API settings")
            return
        admin_chat_id = int(raw_admin)
        text = _format_admin_order_text(order_id, name, phone, cart_items)
        logger.info(
            "Admin notify: sending order_id=%s to chat_id=%s (len=%s)",
            order_id,
            admin_chat_id,
            len(text),
        )
        await bot.send_message(chat_id=admin_chat_id, text=text)
        logger.info("Admin notify: sent OK for order_id=%s", order_id)
    except TelegramAPIError:
        logger.exception("Admin notify Telegram API error")
    except Exception as exc:
        logger.exception("Admin order notification failed: %s", exc)
