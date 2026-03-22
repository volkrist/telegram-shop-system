from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any

import httpx
from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.callbacks.cart import CartActionCallback, CartClearCallback
from app.keyboards.cart import build_cart_keyboard
from app.services.api import api_client

router = Router()


_EMPTY_CART_HINT = (
    "\n\nCheckout appears here after you add items: "
    "/catalog → open a product → Add to cart → /cart."
)


def _format_cart(items: list[dict[str, Any]]) -> str:
    if not items:
        return "Cart is empty." + _EMPTY_CART_HINT

    lines: list[str] = []
    total = Decimal("0")

    for item in items:
        name = item.get("name") or item.get("product_name") or "Product"
        qty = int(item.get("quantity", 1))
        price = Decimal(str(item.get("price", "0")))
        line_s = item.get("line_total")
        if line_s is not None:
            line_total = Decimal(str(line_s))
        else:
            line_total = price * qty
        total += line_total

        lines.append(f"{name} × {qty} = {line_total:.2f}")

    lines.append(f"\nTotal: {total:.2f}")
    return "\n".join(lines)


async def cmd_cart(message: Message, state: FSMContext) -> None:
    await state.clear()
    user = message.from_user
    if not user:
        return

    try:
        data = await api_client.get_cart(user.id)
    except Exception as exc:
        logging.exception("get_cart failed for %s: %s", user.id, exc)
        await message.answer("Could not load cart. Try again later.")
        return

    items = data.get("items") or []
    await message.answer(
        _format_cart(items),
        reply_markup=build_cart_keyboard(items),
    )


@router.callback_query(CartActionCallback.filter())
async def cart_action(
    callback: CallbackQuery,
    callback_data: CartActionCallback,
) -> None:
    user = callback.from_user
    if not user:
        await callback.answer()
        return

    tg_id = user.id

    try:
        data = await api_client.get_cart(tg_id)
    except httpx.HTTPError:
        await callback.answer("Could not load cart.", show_alert=True)
        return

    items = data.get("items") or []

    target = next(
        (i for i in items if int(i["product_id"]) == callback_data.product_id),
        None,
    )

    if not target:
        await callback.answer()
        return

    qty = int(target["quantity"])

    try:
        if callback_data.action == "inc":
            await api_client.update_cart(callback_data.product_id, tg_id, qty + 1)

        elif callback_data.action == "dec":
            if qty <= 1:
                await api_client.remove_from_cart(callback_data.product_id, tg_id)
            else:
                await api_client.update_cart(callback_data.product_id, tg_id, qty - 1)

        elif callback_data.action == "remove":
            await api_client.remove_from_cart(callback_data.product_id, tg_id)

        data = await api_client.get_cart(tg_id)
    except httpx.HTTPError:
        await callback.answer("Could not update cart.", show_alert=True)
        return

    items = data.get("items") or []
    await callback.message.edit_text(
        _format_cart(items),
        reply_markup=build_cart_keyboard(items),
    )
    await callback.answer()


@router.callback_query(CartClearCallback.filter())
async def on_clear_cart(callback: CallbackQuery) -> None:
    user = callback.from_user
    if not user:
        await callback.answer()
        return

    try:
        await api_client.clear_cart(user.id)
    except httpx.HTTPError:
        await callback.answer("Could not clear cart.", show_alert=True)
        return

    await callback.message.edit_text("Cart cleared.", reply_markup=None)
    await callback.answer()
