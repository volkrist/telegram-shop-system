from __future__ import annotations

import logging

import httpx
from aiogram import F, Router
from aiogram.filters.command import CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove

from app.config import settings
from app.keyboards.inline import required_channels_keyboard
from app.keyboards.reply import main_menu_keyboard, share_phone_keyboard
from app.services.api import api_client


router = Router()


async def cmd_start(
    message: Message,
    state: FSMContext,
    command: CommandObject,
    customer: dict | None = None,
) -> None:
    await state.clear()
    customer = customer or {}
    phone_number = (customer.get("phone_number") or "").strip()
    start_param = (command.args or "").strip()

    if not phone_number and message.from_user:
        try:
            fresh = await api_client.get_customer(message.from_user.id)
        except httpx.HTTPError:
            fresh = None
        if fresh:
            phone_number = (fresh.get("phone_number") or "").strip()

    async def send_product_deeplink() -> None:
        if not start_param.startswith("product_") or not message.from_user:
            return
        try:
            product_id = int(start_param.split("_", 1)[1])
            product = await api_client.get_product(product_id)
            if product:
                text = f"{product['name']}\nЦена: {product['price']}"
                await message.answer(text)
        except (ValueError, IndexError, httpx.HTTPError):
            logging.exception("Deep link product_%s failed", start_param)

    if not phone_number:
        await message.answer(
            "Привет! Чтобы завершить регистрацию, поделитесь номером телефона.",
            reply_markup=share_phone_keyboard(),
        )
        await send_product_deeplink()
    else:
        await message.answer(
            "Добро пожаловать в магазин.",
            reply_markup=main_menu_keyboard(settings.webapp_url),
        )
        await send_product_deeplink()


@router.message(F.contact)
async def handle_contact(message: Message) -> None:
    contact = message.contact
    if not contact:
        return

    if not message.from_user or contact.user_id != message.from_user.id:
        await message.answer(
            "Please send your own contact using the button.",
            reply_markup=share_phone_keyboard(),
        )
        return

    user = message.from_user
    try:
        await api_client.upsert_customer(
            telegram_id=user.id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name,
            phone_number=contact.phone_number,
        )
    except httpx.HTTPError as exc:
        logging.exception("Customer phone upsert failed: %s", exc)
        await message.answer("Temporary server issue. Please try again in a moment.")
        return

    await message.answer(
        "Регистрация завершена. Можешь открыть магазин.",
        reply_markup=main_menu_keyboard(settings.webapp_url),
    )


@router.callback_query(F.data == "check_subscription")
async def check_subscription_again(callback: CallbackQuery) -> None:
    user = callback.from_user
    if not user:
        await callback.answer()
        return

    try:
        channels = await api_client.get_required_channels()
    except httpx.HTTPError as exc:
        logging.exception("Failed to fetch required channels on recheck: %s", exc)
        await callback.answer("Temporary server issue, try again later.", show_alert=True)
        return

    if not channels:
        await callback.answer("No required channels configured.", show_alert=True)
        return

    bot = callback.bot
    missing: list[dict] = []

    for ch in channels:
        chat_id = ch.get("chat_id")
        if chat_id is None:
            continue
        try:
            member = await bot.get_chat_member(chat_id=chat_id, user_id=user.id)
        except Exception as exc:  # noqa: BLE001
            logging.exception("Failed to check membership on recheck for %s: %s", chat_id, exc)
            missing.append(ch)
            continue

        if member.status not in ("member", "administrator", "creator"):
            missing.append(ch)

    if missing:
        await callback.message.edit_text(
            "You are still not subscribed to all required channels.",
            reply_markup=required_channels_keyboard(missing),
        )
        await callback.answer()
    else:
        await callback.message.edit_text("Subscription confirmed. You can continue.")
        await callback.answer()


async def cmd_help(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Available commands:\n"
        "/start – registration\n"
        "/catalog – browse products\n"
        "/cart – view your cart\n"
        "/help – this help\n"
        "/id – your Telegram user id (for BotSettings admin_chat_id)",
        reply_markup=ReplyKeyboardRemove(),
    )


async def cmd_id(message: Message, state: FSMContext) -> None:
    await state.clear()
    if message.from_user:
        await message.answer(str(message.from_user.id))
    else:
        await message.answer("No user context.")


@router.message(F.text.startswith("/"))
async def fallback_message(message: Message) -> None:
    logging.info("Fallback message handler got text=%r", message.text)
    await message.answer(
        "Command received, but no specific handler matched yet.",
        reply_markup=ReplyKeyboardRemove(),
    )

