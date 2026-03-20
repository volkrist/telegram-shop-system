from __future__ import annotations

from typing import Any, Iterable

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def required_channels_keyboard(channels: Iterable[dict[str, Any]]) -> InlineKeyboardMarkup:
    buttons: list[list[InlineKeyboardButton]] = []

    for ch in channels:
        title = ch.get("title") or ch.get("username") or "Channel"
        invite_link = ch.get("invite_link") or ""
        username = ch.get("username") or ""

        if invite_link:
            url = invite_link
        elif username:
            url = f"https://t.me/{username.lstrip('@')}"
        else:
            continue

        buttons.append([InlineKeyboardButton(text=title, url=url)])

    buttons.append(
        [
            InlineKeyboardButton(
                text="Check subscription",
                callback_data="check_subscription",
            )
        ]
    )

    return InlineKeyboardMarkup(inline_keyboard=buttons)

