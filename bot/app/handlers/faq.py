from __future__ import annotations

import html
import logging
import uuid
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


def _result_id() -> str:
    return str(uuid.uuid4())[:64]


@router.inline_query()
async def inline_faq(query: InlineQuery) -> None:
    search = (query.query or "").strip()
    try:
        items = await api_client.get_faq(query=search or None)
    except httpx.HTTPError:
        logger.exception("inline_faq: get_faq failed")
        await query.answer([], cache_time=1, is_personal=True)
        return

    results: list[InlineQueryResultArticle] = []
    for item in items:
        question = str(item.get("question", "Question"))
        answer = str(item.get("answer", ""))

        q_esc = html.escape(question)
        a_esc = html.escape(answer)
        desc = (answer[:77] + "…") if len(answer) > 80 else answer
        if not desc:
            desc = "Tap to see answer"

        results.append(
            InlineQueryResultArticle(
                id=_result_id(),
                title=question[:64] if len(question) > 64 else question,
                description=desc[:200] if len(desc) > 200 else desc,
                input_message_content=InputTextMessageContent(
                    message_text=f"<b>{q_esc}</b>\n\n{a_esc}",
                    parse_mode="HTML",
                ),
            )
        )

    await query.answer(results[:20], cache_time=1, is_personal=True)
