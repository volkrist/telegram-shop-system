from __future__ import annotations

from typing import Any

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.callbacks.cart import CartActionCallback, CartClearCallback
from app.callbacks.checkout import CheckoutCallback


def build_cart_keyboard(items: list[dict[str, Any]]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    for item in items:
        product_id = item["product_id"]
        qty = item["quantity"]

        builder.button(
            text="➖",
            callback_data=CartActionCallback(action="dec", product_id=product_id).pack(),
        )
        builder.button(
            text=f"{qty}",
            callback_data="noop",
        )
        builder.button(
            text="➕",
            callback_data=CartActionCallback(action="inc", product_id=product_id).pack(),
        )
        builder.button(
            text="❌",
            callback_data=CartActionCallback(action="remove", product_id=product_id).pack(),
        )

    if items:
        builder.button(
            text="🧹 Clear cart",
            callback_data=CartClearCallback().pack(),
        )
        builder.button(
            text="✅ Checkout",
            callback_data=CheckoutCallback().pack(),
        )

    builder.adjust(4)
    return builder.as_markup()
