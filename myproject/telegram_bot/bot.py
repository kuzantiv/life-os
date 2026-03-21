import logging
import asyncio
import sys
import os
from pathlib import Path

env_path = Path(__file__).resolve().parent.parent.parent / ".env"
if env_path.exists():
    for line in env_path.read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip()

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "myproject.settings")

import django

django.setup()

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import BotCommand

from telegram_bot.config import bot_config
from telegram_bot.handlers import start, menu, expense

logger = logging.getLogger(__name__)

bot = Bot(token=bot_config.TOKEN)
dp = Dispatcher()

dp.include_routers(start.router, menu.router, expense.router)


async def set_commands():
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Начать работу"),
            BotCommand(command="add", description="Добавить расход"),
            BotCommand(command="menu", description="Главное меню"),
            BotCommand(command="stats", description="Статистика"),
            BotCommand(command="help", description="Помощь"),
        ]
    )


async def on_startup():
    await set_commands()
    logger.info("Telegram bot started")


async def on_shutdown():
    await bot.session.close()
    logger.info("Telegram bot stopped")


async def main():
    logging.basicConfig(level=logging.INFO)
    await on_startup()
    await dp.start_polling(bot, on_shutdown=on_shutdown)


if __name__ == "__main__":
    asyncio.run(main())
