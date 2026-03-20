from aiogram.filters.callback_data import CallbackData


class CartActionCallback(CallbackData, prefix="cart"):
    action: str  # inc / dec / remove
    product_id: int


class CartClearCallback(CallbackData, prefix="cartclear"):
    pass
