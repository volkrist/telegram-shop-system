from __future__ import annotations

import logging
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from app.services.api import api_client

logger = logging.getLogger(__name__)


class UpdateLogMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        telegram_id = None
        update_type = event.__class__.__name__.lower()
        payload: dict = {}

        if isinstance(event, Message):
            if event.from_user:
                telegram_id = event.from_user.id
            payload = {
                "text": event.text,
                "message_id": event.message_id,
                "chat_id": event.chat.id if event.chat else None,
            }

        elif isinstance(event, CallbackQuery):
            if event.from_user:
                telegram_id = event.from_user.id
            payload = {
                "data": event.data,
                "message_id": event.message.message_id if event.message else None,
                "chat_id": event.message.chat.id if event.message and event.message.chat else None,
            }

        if telegram_id:
            try:
                await api_client.create_update_log(
                    telegram_id=telegram_id,
                    update_type=update_type,
                    payload=payload,
                )
            except Exception:
                logger.debug("create_update_log failed", exc_info=True)

        return await handler(event, data)
