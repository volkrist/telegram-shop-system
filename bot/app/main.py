import asyncio
import logging

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from app.config import settings
from app.config.logging import setup_logging
from app.callbacks import orders as order_callbacks
from app.handlers import admin_orders as admin_orders_handlers
from app.handlers import cart as cart_handlers
from app.handlers import catalog as catalog_handlers
from app.handlers import checkout as checkout_handlers
from app.handlers import faq as faq_handlers
from app.handlers import menu as menu_handlers
from app.handlers import orders as orders_handlers
from app.handlers import start as start_handlers
from app.handlers import broadcasts as broadcasts_handlers
from app.handlers.cart import cmd_cart
from app.handlers.catalog import cmd_catalog
from app.handlers.menu import menu_faq
from app.handlers.start import cmd_help, cmd_id, cmd_start
from app.middlewares.customer import CustomerMiddleware
from app.middlewares.subscription import SubscriptionMiddleware
from app.middlewares.update_log import UpdateLogMiddleware


async def set_commands(bot: Bot) -> None:
    commands = [
        BotCommand(command="start", description="Запуск"),
        BotCommand(command="catalog", description="Каталог"),
        BotCommand(command="cart", description="Корзина"),
        BotCommand(command="orders", description="Мои заказы"),
        BotCommand(command="faq", description="FAQ"),
        BotCommand(command="help", description="Справка"),
        BotCommand(command="id", description="Ваш Telegram id"),
        BotCommand(
            command="send_broadcasts",
            description="Отправить рассылки (админ)",
        ),
        BotCommand(
            command="active_orders",
            description="Активные заказы (админ)",
        ),
    ]
    await bot.set_my_commands(commands)


async def main() -> None:
    setup_logging()

    bot = Bot(token=settings.bot_token)
    dp = Dispatcher(storage=MemoryStorage())

    customer_middleware = CustomerMiddleware()
    update_log_middleware = UpdateLogMiddleware()

    dp.message.middleware(customer_middleware)
    dp.callback_query.middleware(customer_middleware)
    dp.message.middleware(update_log_middleware)
    dp.callback_query.middleware(update_log_middleware)
    dp.message.middleware(SubscriptionMiddleware())
    dp.callback_query.middleware(SubscriptionMiddleware())

    commands_router = Router()
    commands_router.message.register(cmd_start, CommandStart())
    commands_router.message.register(cmd_help, Command("help"))
    commands_router.message.register(cmd_id, Command("id"))
    commands_router.message.register(cmd_catalog, Command("catalog"))
    commands_router.message.register(cmd_cart, Command("cart"))
    commands_router.message.register(menu_faq, Command("faq"))
    dp.include_router(commands_router)

    dp.include_router(broadcasts_handlers.router)
    dp.include_router(admin_orders_handlers.router)
    dp.include_router(order_callbacks.router)
    dp.include_router(catalog_handlers.router)
    dp.include_router(faq_handlers.router)
    dp.include_router(cart_handlers.router)
    dp.include_router(checkout_handlers.router)
    dp.include_router(orders_handlers.router)
    dp.include_router(menu_handlers.router)
    dp.include_router(start_handlers.router)

    await set_commands(bot)

    logging.info("Bot started successfully")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
