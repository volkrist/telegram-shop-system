import hashlib
import hmac
import json
import time
from typing import Any
from urllib.parse import parse_qsl


class TelegramInitDataError(ValueError):
    pass


def _build_data_check_string(parsed: dict[str, str]) -> str:
    pairs = []
    for key in sorted(parsed.keys()):
        if key == "hash":
            continue
        pairs.append(f"{key}={parsed[key]}")
    return "\n".join(pairs)


def validate_telegram_init_data(
    init_data: str,
    bot_token: str,
    max_age_seconds: int = 86400,
) -> dict[str, Any]:
    if not init_data:
        raise TelegramInitDataError("initData is required")

    if not bot_token:
        raise TelegramInitDataError("BOT_TOKEN is not configured on backend")

    parsed = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed.get("hash")
    if not received_hash:
        raise TelegramInitDataError("hash is missing in initData")

    auth_date_raw = parsed.get("auth_date")
    if not auth_date_raw:
        raise TelegramInitDataError("auth_date is missing in initData")

    try:
        auth_date = int(auth_date_raw)
    except ValueError as exc:
        raise TelegramInitDataError("auth_date must be an integer") from exc

    now = int(time.time())
    if auth_date > now + 60:
        raise TelegramInitDataError("auth_date is in the future")

    if now - auth_date > max_age_seconds:
        raise TelegramInitDataError("initData is expired")

    secret_key = hmac.new(
        b"WebAppData",
        bot_token.encode("utf-8"),
        hashlib.sha256,
    ).digest()

    data_check_string = _build_data_check_string(parsed)
    calculated_hash = hmac.new(
        secret_key,
        data_check_string.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(calculated_hash, received_hash):
        raise TelegramInitDataError("invalid initData signature")

    user_raw = parsed.get("user")
    user: dict[str, Any] | None = None
    if user_raw:
        try:
            decoded = json.loads(user_raw)
            if isinstance(decoded, dict):
                user = decoded
        except json.JSONDecodeError:
            user = None

    return {
        "auth_date": auth_date,
        "query_id": parsed.get("query_id"),
        "chat_type": parsed.get("chat_type"),
        "chat_instance": parsed.get("chat_instance"),
        "start_param": parsed.get("start_param"),
        "can_send_after": parsed.get("can_send_after"),
        "user": user,
        "raw": parsed,
    }
