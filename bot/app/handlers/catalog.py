from __future__ import annotations

import html
import logging
from typing import Any

import httpx
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, InputMediaPhoto, Message

from app.callbacks.catalog import (
    AddToCartCallback,
    CategoryCallback,
    ProductCallback,
    ProductPageCallback,
)
from app.config import settings
from app.keyboards.catalog import (
    PAGE_SIZE,
    build_categories_keyboard,
    build_product_card_keyboard,
    build_products_keyboard,
)
from app.services.api import api_client

router = Router()


def _media_origin() -> str:
    base = settings.api_base_url.rstrip("/")
    if base.endswith("/api"):
        base = base[: -len("/api")]
    return base.rstrip("/")


def _absolute_media_url(url: str) -> str:
    if url.startswith("http://") or url.startswith("https://"):
        return url
    origin = _media_origin()
    return f"{origin}/{url.lstrip('/')}"


def _normalize_image_entries(images: Any) -> list[str]:
    if not images:
        return []
    if not isinstance(images, list):
        return []
    out: list[str] = []
    for item in images:
        if isinstance(item, str) and item:
            out.append(item)
        elif isinstance(item, dict):
            u = item.get("image")
            if u:
                out.append(str(u))
    return out


def _filter_root_categories(categories: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [item for item in categories if item.get("parent_id") is None]


def _filter_child_categories(
    categories: list[dict[str, Any]],
    parent_id: int,
) -> list[dict[str, Any]]:
    return [item for item in categories if item.get("parent_id") == parent_id]


def _format_product_text(product: dict[str, Any]) -> str:
    name = html.escape(str(product.get("name", "Unnamed product")))
    description = html.escape(str(product.get("description") or "No description."))
    price = html.escape(str(product.get("price", "-")))
    return f"<b>{name}</b>\n\n{description}\n\nPrice: {price}"


async def _send_product_card(
    source: Message | CallbackQuery,
    product: dict[str, Any],
) -> None:
    raw_images = _normalize_image_entries(product.get("images"))
    text = _format_product_text(product)
    keyboard = build_product_card_keyboard(product_id=int(product["id"]))

    chat = source.message.chat if isinstance(source, CallbackQuery) else source.chat
    bot = source.bot

    media_items: list[InputMediaPhoto] = []

    async with httpx.AsyncClient(timeout=30.0) as client:
        for i, image_ref in enumerate(raw_images):
            url = _absolute_media_url(image_ref)
            try:
                response = await client.get(url)
                response.raise_for_status()
            except httpx.HTTPError as exc:
                logging.warning("Skip product image %s: %s", url, exc)
                continue
            ext = ".jpg"
            ct = response.headers.get("content-type", "")
            if "png" in ct:
                ext = ".png"
            elif "webp" in ct:
                ext = ".webp"
            media_items.append(
                InputMediaPhoto(
                    media=BufferedInputFile(response.content, filename=f"img{i}{ext}"),
                )
            )

    if media_items:
        await bot.send_media_group(chat_id=chat.id, media=media_items)

    await bot.send_message(
        chat_id=chat.id,
        text=text,
        reply_markup=keyboard,
        parse_mode="HTML",
    )


async def cmd_catalog(message: Message, state: FSMContext) -> None:
    await state.clear()
    try:
        categories = await api_client.get_categories()
    except Exception as exc:
        logging.exception("cmd_catalog failed: %s", exc)
        await message.answer("Could not load catalog right now. Try again later.")
        return

    root_categories = _filter_root_categories(categories)

    if not root_categories:
        await message.answer("Catalog is empty right now.")
        return

    await message.answer(
        "Choose a category:",
        reply_markup=build_categories_keyboard(root_categories),
    )


@router.callback_query(CategoryCallback.filter())
async def open_category(
    callback: CallbackQuery,
    callback_data: CategoryCallback,
) -> None:
    try:
        categories = await api_client.get_categories()
    except httpx.HTTPError:
        await callback.answer("Could not load category.", show_alert=True)
        return

    child_categories = _filter_child_categories(categories, callback_data.category_id)

    if child_categories:
        await callback.message.edit_text(
            "Choose a subcategory:",
            reply_markup=build_categories_keyboard(child_categories),
        )
        await callback.answer()
        return

    try:
        products = await api_client.get_products(category_id=callback_data.category_id)
    except httpx.HTTPError:
        await callback.answer("Could not load products.", show_alert=True)
        return

    if not products:
        await callback.message.edit_text("There are no products in this category yet.")
        await callback.answer()
        return

    await callback.message.edit_text(
        "Products:",
        reply_markup=build_products_keyboard(
            products=products,
            category_id=callback_data.category_id,
            page=1,
            page_size=PAGE_SIZE,
        ),
    )
    await callback.answer()


@router.callback_query(ProductPageCallback.filter())
async def open_product_page(
    callback: CallbackQuery,
    callback_data: ProductPageCallback,
) -> None:
    try:
        products = await api_client.get_products(category_id=callback_data.category_id)
    except httpx.HTTPError:
        await callback.answer("Could not load products.", show_alert=True)
        return

    if not products:
        await callback.message.edit_text("There are no products in this category yet.")
        await callback.answer()
        return

    await callback.message.edit_reply_markup(
        reply_markup=build_products_keyboard(
            products=products,
            category_id=callback_data.category_id,
            page=callback_data.page,
            page_size=PAGE_SIZE,
        )
    )
    await callback.answer()


@router.callback_query(ProductCallback.filter())
async def open_product(
    callback: CallbackQuery,
    callback_data: ProductCallback,
) -> None:
    try:
        product = await api_client.get_product(callback_data.product_id)
    except httpx.HTTPError:
        await callback.answer("Could not load product.", show_alert=True)
        return

    if not product:
        await callback.answer("Product not found.", show_alert=True)
        return

    await _send_product_card(callback, product)
    await callback.answer()


@router.callback_query(AddToCartCallback.filter())
async def add_to_cart_callback(
    callback: CallbackQuery,
    callback_data: AddToCartCallback,
) -> None:
    user = callback.from_user
    if not user:
        await callback.answer()
        return

    try:
        await api_client.add_to_cart(
            telegram_id=user.id,
            product_id=callback_data.product_id,
            quantity=1,
        )
    except httpx.HTTPError:
        await callback.answer("Could not add to cart.", show_alert=True)
        return

    await callback.answer("Added to cart.")


@router.callback_query(F.data == "noop")
async def noop_callback(callback: CallbackQuery) -> None:
    await callback.answer()
