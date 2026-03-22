from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, WebAppInfo


def share_phone_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="Share phone number",
                    request_contact=True,
                )
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def main_menu_keyboard(webapp_url: str) -> ReplyKeyboardMarkup:
    rows: list[list[KeyboardButton]] = []
    url = (webapp_url or "").strip()
    if url:
        rows.append(
            [
                KeyboardButton(
                    text="Открыть магазин",
                    web_app=WebAppInfo(url=url),
                )
            ]
        )
    rows.append(
        [
            KeyboardButton(text="Каталог"),
            KeyboardButton(text="Корзина"),
        ]
    )
    rows.append([KeyboardButton(text="FAQ")])

    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True,
    )
