"""Reply-keyboard пункты главного меню (те же сценарии, что /catalog и /cart)."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.handlers.cart import cmd_cart
from app.handlers.catalog import cmd_catalog

router = Router()


@router.message(F.text == "Каталог")
async def menu_catalog(message: Message, state: FSMContext) -> None:
    await cmd_catalog(message, state)


@router.message(F.text == "Корзина")
async def menu_cart(message: Message, state: FSMContext) -> None:
    await cmd_cart(message, state)


@router.message(F.text == "FAQ")
async def menu_faq(message: Message) -> None:
    await message.answer(
        "Открой inline FAQ: в любом чате набери @username бота и текст запроса "
        "(без отправки сообщения — выбери вариант из списка над клавиатурой)."
    )
