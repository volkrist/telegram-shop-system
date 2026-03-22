from __future__ import annotations

import httpx
from aiogram.filters import BaseFilter
from aiogram.types import Message

from app.services.api import api_client


class IsAdmin(BaseFilter):
    async def __call__(self, message: Message) -> bool:
        if not message.from_user:
            return False
        try:
            bot_settings = await api_client.get_settings()
        except httpx.HTTPError:
            return False
        admin_id = bot_settings.get("admin_chat_id")
        return str(message.from_user.id) == str(admin_id)
