from aiogram.filters.callback_data import CallbackData


class CategoryCallback(CallbackData, prefix="cat"):
    category_id: int


class ProductPageCallback(CallbackData, prefix="page"):
    category_id: int
    page: int


class ProductCallback(CallbackData, prefix="product"):
    product_id: int


class AddToCartCallback(CallbackData, prefix="addcart"):
    product_id: int
