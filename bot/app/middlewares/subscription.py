from __future__ import annotations

import logging
from typing import Any, Awaitable, Callable, Dict, List

import httpx
from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from app.config import settings
from app.keyboards.inline import required_channels_keyboard
from app.services.api import api_client


VALID_STATUSES: List[str] = ["member", "administrator", "creator"]


class SubscriptionMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        # Skip if no user context
        event_from_user = data.get("event_from_user")
        if event_from_user is None:
            return await handler(event, data)

        user = event_from_user

        if not settings.subscription_check:
            return await handler(event, data)

        # Skip for commands (text or caption), contact, check_subscription callback
        if isinstance(event, Message):
            cmd_line = (event.text or event.caption or "").strip()
            if cmd_line.startswith("/"):
                return await handler(event, data)
            if event.contact:
                return await handler(event, data)
        if isinstance(event, CallbackQuery):
            if event.data == "check_subscription":
                return await handler(event, data)

        try:
            channels = await api_client.get_required_channels()
        except httpx.HTTPError as exc:
            logging.exception("Failed to fetch required channels: %s", exc)
            return await handler(event, data)

        if not channels:
            return await handler(event, data)

        bot = data["bot"]
        missing: list[dict[str, Any]] = []

        for ch in channels:
            chat_id = ch.get("chat_id")
            if chat_id is None:
                continue
            try:
                member = await bot.get_chat_member(chat_id=chat_id, user_id=user.id)
            except Exception as exc:  # noqa: BLE001
                logging.exception("Failed to check membership for %s: %s", chat_id, exc)
                missing.append(ch)
                continue

            if member.status not in VALID_STATUSES:
                missing.append(ch)

        if missing:
            target = event.message if isinstance(event, CallbackQuery) else event
            if isinstance(target, Message):
                await target.answer(
                    "Please subscribe to the required channels to continue.",
                    reply_markup=required_channels_keyboard(missing),
                )
            return None

        return await handler(event, data)

