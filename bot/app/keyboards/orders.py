from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def paid_keyboard(order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Я оплатил(а)",
                    callback_data=f"paid_{order_id}",
                )
            ]
        ]
    )


def admin_order_status_keyboard(order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Отправлен",
                    callback_data=f"ship_{order_id}",
                ),
                InlineKeyboardButton(
                    text="Отменить",
                    callback_data=f"cancel_{order_id}",
                ),
            ]
        ]
    )
