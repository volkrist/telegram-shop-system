import httpx
from django.conf import settings


def send_telegram_message(chat_id: int, text: str) -> None:
    if not settings.BOT_TOKEN:
        return

    url = f"https://api.telegram.org/bot{settings.BOT_TOKEN}/sendMessage"

    with httpx.Client(timeout=10.0) as client:
        client.post(
            url,
            json={
                "chat_id": chat_id,
                "text": text,
            },
        )
