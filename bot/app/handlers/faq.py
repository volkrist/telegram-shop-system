from __future__ import annotations

import logging

import httpx
from aiogram import Router
from aiogram.types import (
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
)

from app.services.api import api_client

router = Router()
logger = logging.getLogger(__name__)


@router.inline_query()
async def inline_faq(inline_query: InlineQuery) -> None:
    query = (inline_query.query or "").strip()

    try:
        items = await api_client.get_faq(query=query)
    except httpx.HTTPError:
        logger.exception("inline_faq: get_faq failed")
        await inline_query.answer([], cache_time=1, is_personal=True)
        return

    results: list[InlineQueryResultArticle] = []
    for item in items:
        q = str(item.get("question", ""))
        a = str(item.get("answer", ""))
        desc = (a[:100] + "…") if len(a) > 100 else a
        if not desc:
            desc = "Ответ"

        results.append(
            InlineQueryResultArticle(
                id=str(item.get("id", q))[:64],
                title=q[:64] if len(q) > 64 else q,
                description=desc[:200] if len(desc) > 200 else desc,
                input_message_content=InputTextMessageContent(
                    message_text=a or q,
                ),
            )
        )

    await inline_query.answer(results, cache_time=1, is_personal=True)
