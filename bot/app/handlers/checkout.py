from __future__ import annotations

import logging

import httpx
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.callbacks.checkout import CheckoutCallback
from app.keyboards.orders import admin_order_status_keyboard, paid_keyboard
from app.services.api import api_client
from app.states.checkout import CheckoutStates

router = Router()
logger = logging.getLogger(__name__)


async def _cart_is_empty(telegram_id: int) -> bool:
    try:
        cart = await api_client.get_cart(telegram_id)
    except httpx.HTTPError:
        return True
    items = cart.get("items") or []
    return len(items) == 0


async def _get_customer_phone(telegram_id: int) -> str:
    try:
        customer = await api_client.get_customer(telegram_id)
    except httpx.HTTPError:
        return ""
    if not customer:
        return ""
    return (customer.get("phone_number") or "").strip()


async def _begin_checkout(message: Message, state: FSMContext, telegram_id: int) -> None:
    if await _cart_is_empty(telegram_id):
        await message.answer("Корзина пуста.")
        return

    await state.clear()
    await state.set_state(CheckoutStates.waiting_full_name)
    await message.answer("Введите ФИО получателя.")


@router.message(F.text == "Оформить заказ")
async def start_checkout_from_text(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await _begin_checkout(message, state, message.from_user.id)


@router.callback_query(CheckoutCallback.filter())
async def start_checkout_from_callback(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    telegram_id = callback.from_user.id

    if await _cart_is_empty(telegram_id):
        await callback.answer("Корзина пуста", show_alert=True)
        return

    await state.clear()
    await state.set_state(CheckoutStates.waiting_full_name)
    await callback.message.answer("Введите ФИО получателя.")
    await callback.answer()


@router.message(CheckoutStates.waiting_full_name)
async def checkout_full_name(message: Message, state: FSMContext) -> None:
    full_name = (message.text or "").strip()
    if not full_name:
        await message.answer("ФИО не должно быть пустым. Введите ФИО получателя.")
        return

    await state.update_data(full_name=full_name)
    await state.set_state(CheckoutStates.waiting_address)
    await message.answer("Введите адрес доставки.")


@router.message(CheckoutStates.waiting_address)
async def checkout_address(message: Message, state: FSMContext) -> None:
    address = (message.text or "").strip()
    if not address:
        await message.answer("Адрес не должен быть пустым. Введите адрес доставки.")
        return

    data = await state.get_data()
    full_name = data.get("full_name")
    if not full_name or not message.from_user:
        await state.clear()
        await message.answer("Сессия оформления сброшена. Начните снова.")
        return

    telegram_id = message.from_user.id
    phone = await _get_customer_phone(telegram_id)

    if not phone:
        await message.answer(
            "У вас не сохранён телефон в профиле. Сначала пройдите регистрацию через /start и отправьте контакт.",
        )
        await state.clear()
        return

    await state.update_data(address=address, phone=phone)
    await state.set_state(CheckoutStates.confirm)

    await message.answer(
        "Подтвердите заказ:\n\n"
        f"ФИО: {full_name}\n"
        f"Телефон: {phone}\n"
        f"Адрес: {address}\n\n"
        "Напишите ДА для подтверждения.",
    )


@router.message(CheckoutStates.confirm)
async def checkout_confirm(message: Message, state: FSMContext) -> None:
    answer = (message.text or "").strip().lower()
    if answer != "да":
        await message.answer("Оформление заказа отменено.")
        await state.clear()
        return

    if not message.from_user:
        await state.clear()
        return

    telegram_id = message.from_user.id
    data = await state.get_data()

    try:
        order = await api_client.create_order(
            telegram_id=telegram_id,
            name=data["full_name"],
            phone=data["phone"],
            address=data["address"],
        )
    except httpx.HTTPStatusError as exc:
        logger.exception("create_order failed")
        err = "Не удалось создать заказ."
        try:
            body = exc.response.json()
            if isinstance(body, dict) and isinstance(body.get("error"), str):
                err = body["error"]
        except (ValueError, TypeError):
            pass
        await message.answer(err)
        await state.clear()
        return
    except httpx.HTTPError:
        logger.exception("create_order failed")
        await message.answer("Не удалось создать заказ. Попробуйте позже.")
        await state.clear()
        return

    order_id = order.get("order_id", order.get("id"))
    if order_id is None:
        await message.answer("Заказ создан, но не получен номер. Обратитесь в поддержку.")
        await state.clear()
        return

    await message.answer(
        f"Заказ №{order_id} создан.\n"
        "Оплата: тестовая заглушка.\n"
        "После оплаты нажмите кнопку ниже.",
        reply_markup=paid_keyboard(int(order_id)),
    )

    try:
        settings = await api_client.get_settings()
        admin_chat_id = settings.get("admin_chat_id")
        if admin_chat_id is not None:
            await message.bot.send_message(
                chat_id=int(admin_chat_id),
                text=(
                    f"Новый заказ №{order_id}\n"
                    f"ФИО: {data['full_name']}\n"
                    f"Телефон: {data['phone']}\n"
                    f"Адрес: {data['address']}\n"
                    f"Telegram ID: {telegram_id}"
                ),
                reply_markup=admin_order_status_keyboard(int(order_id)),
            )
    except Exception:
        logger.exception("Admin notify failed")

    await state.clear()
