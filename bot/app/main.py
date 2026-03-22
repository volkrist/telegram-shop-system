import asyncio
import logging

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from app.config import settings
from app.handlers import cart as cart_handlers
from app.handlers import catalog as catalog_handlers
from app.handlers import checkout as checkout_handlers
from app.handlers import faq as faq_handlers
from app.handlers import menu as menu_handlers
from app.handlers import start as start_handlers
from app.handlers.broadcasts import send_broadcasts
from app.handlers.cart import cmd_cart
from app.handlers.catalog import cmd_catalog
from app.handlers.start import cmd_help, cmd_id, cmd_start
from app.middlewares.registration import RegistrationMiddleware
from app.middlewares.subscription import SubscriptionMiddleware


async def set_commands(bot: Bot) -> None:
    commands = [
        BotCommand(command="start", description="Start bot"),
        BotCommand(command="catalog", description="Open catalog"),
        BotCommand(command="cart", description="View cart"),
        BotCommand(command="help", description="Help"),
        BotCommand(command="id", description="Your Telegram user id"),
        BotCommand(command="send_broadcasts", description="Send pending broadcasts (admin)"),
    ]
    await bot.set_my_commands(commands)


async def main() -> None:
    logging.basicConfig(level=logging.INFO)

    bot = Bot(token=settings.bot_token)
    dp = Dispatcher(storage=MemoryStorage())
    dp.message.middleware(RegistrationMiddleware())
    dp.message.middleware(SubscriptionMiddleware())
    dp.callback_query.middleware(SubscriptionMiddleware())

    commands_router = Router()
    commands_router.message.register(cmd_start, CommandStart())
    commands_router.message.register(cmd_help, Command("help"))
    commands_router.message.register(cmd_id, Command("id"))
    commands_router.message.register(cmd_catalog, Command("catalog"))
    commands_router.message.register(cmd_cart, Command("cart"))
    commands_router.message.register(send_broadcasts, Command("send_broadcasts"))
    dp.include_router(commands_router)

    dp.include_router(catalog_handlers.router)
    dp.include_router(faq_handlers.router)
    dp.include_router(cart_handlers.router)
    dp.include_router(checkout_handlers.router)
    dp.include_router(menu_handlers.router)
    dp.include_router(start_handlers.router)

    await set_commands(bot)

    logging.info("Bot started successfully")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
