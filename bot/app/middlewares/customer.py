from __future__ import annotations

import logging
from typing import Any, Awaitable, Callable, Dict

import httpx
from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from app.services.api import api_client

logger = logging.getLogger(__name__)


class CustomerMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = None

        if isinstance(event, Message):
            user = event.from_user
        elif isinstance(event, CallbackQuery):
            user = event.from_user
        else:
            user = data.get("event_from_user")

        if user:
            try:
                customer = await api_client.upsert_customer(
                    telegram_id=user.id,
                    username=user.username,
                    first_name=user.first_name,
                    last_name=user.last_name,
                )
                data["customer"] = customer
            except httpx.HTTPError as exc:
                logger.exception("Customer upsert failed: %s", exc)
                data["customer"] = None

        return await handler(event, data)
