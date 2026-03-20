from __future__ import annotations

import logging
from typing import Any, Awaitable, Callable, Dict

import httpx
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from app.services.api import api_client


class RegistrationMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        event_from_user = data.get("event_from_user")
        if event_from_user is None:
            return await handler(event, data)

        user = event_from_user

        try:
            customer = await api_client.upsert_customer(
                telegram_id=user.id,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
            )
            data["customer"] = customer
        except httpx.HTTPError as exc:
            # Do not break update handling if backend is temporarily unavailable.
            logging.exception("Customer upsert failed in middleware: %s", exc)
            data["customer"] = None

        return await handler(event, data)

