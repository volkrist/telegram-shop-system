from __future__ import annotations

from math import ceil
from typing import Any

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.callbacks.catalog import (
    AddToCartCallback,
    CategoryCallback,
    ProductCallback,
    ProductPageCallback,
)

PAGE_SIZE = 5


def build_categories_keyboard(categories: list[dict[str, Any]]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    for category in categories:
        category_id = category.get("id")
        name = category.get("name", "Unnamed category")

        if not category_id:
            continue

        builder.button(
            text=str(name),
            callback_data=CategoryCallback(category_id=int(category_id)).pack(),
        )

    builder.adjust(1)
    return builder.as_markup()


def build_products_keyboard(
    products: list[dict[str, Any]],
    category_id: int,
    page: int,
    page_size: int = PAGE_SIZE,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    total_items = len(products)
    total_pages = max(1, ceil(total_items / page_size))
    current_page = max(1, min(page, total_pages))

    start = (current_page - 1) * page_size
    end = start + page_size
    page_items = products[start:end]

    for product in page_items:
        product_id = product.get("id")
        name = product.get("name", "Unnamed product")
        price = product.get("price")

        if not product_id:
            continue

        text = str(name)
        if price is not None:
            text = f"{name} — {price}"

        builder.button(
            text=text,
            callback_data=ProductCallback(product_id=int(product_id)).pack(),
        )

    if total_pages > 1:
        if current_page > 1:
            builder.button(
                text="← Prev",
                callback_data=ProductPageCallback(
                    category_id=category_id,
                    page=current_page - 1,
                ).pack(),
            )

        builder.button(
            text=f"{current_page}/{total_pages}",
            callback_data="noop",
        )

        if current_page < total_pages:
            builder.button(
                text="Next →",
                callback_data=ProductPageCallback(
                    category_id=category_id,
                    page=current_page + 1,
                ).pack(),
            )

    builder.adjust(1)

    if total_pages > 1:
        rows_export = builder.export()
        product_rows = len(page_items)
        nav_rows = rows_export[product_rows:]
        nav_buttons = [btn for row in nav_rows for btn in row]
        product_rows_only = rows_export[:product_rows]
        markup_rows = product_rows_only + [nav_buttons]
        builder = InlineKeyboardBuilder(markup=markup_rows)

    return builder.as_markup()


def build_product_card_keyboard(product_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(
        text="Add to cart",
        callback_data=AddToCartCallback(product_id=product_id).pack(),
    )

    builder.adjust(1)
    return builder.as_markup()
