import logging
import re
from asgiref.sync import sync_to_async
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

from telegram_bot.models import TelegramUser
from telegram_bot.keyboards import get_main_menu_keyboard

router = Router()
logger = logging.getLogger(__name__)


class LinkState(StatesGroup):
    waiting_for_code = State()


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    args = message.text.split()[1:] if len(message.text.split()) > 1 else None

    if args and args[0].startswith("link_"):
        link_code = args[0][5:]
        await handle_link(message, link_code, state)
    else:
        await show_welcome(message)


@router.message(F.text.regexp(r"^[a-f0-9]{32}$", flags=re.IGNORECASE))
async def handle_link_code_directly(message: Message):
    """Handle direct code input (32 hex characters)"""
    link_code = message.text.lower()

    existing = await sync_to_async(
        TelegramUser.objects.filter(chat_id=message.from_user.id).first
    )()

    if existing:
        await message.answer(
            "✅ Ваш аккаунт уже привязан!", reply_markup=get_main_menu_keyboard()
        )
        return

    await handle_link(message, link_code, None)


async def show_welcome(message: Message):
    user = message.from_user

    existing = await sync_to_async(TelegramUser.objects.filter(chat_id=user.id).first)()

    if existing:
        await message.answer(
            f"👋 С возвращением, {user.first_name}!\n\n"
            "Я ваш помощник для учёта расходов.",
            reply_markup=get_main_menu_keyboard(),
        )
    else:
        await message.answer(
            f"👋 Привет, {user.first_name}!\n\n"
            "Я бот для учёта расходов. Чтобы начать:\n\n"
            "1️⃣ Зайдите в приложение Life-OS\n"
            '2️⃣ Откройте раздел "Профиль"\n'
            "3️⃣ Скопируйте код привязки\n\n"
            "📎 Вставьте код сюда"
        )


async def handle_link(message: Message, link_code: str, state: FSMContext):
    telegram_user = await sync_to_async(
        TelegramUser.objects.filter(link_code=link_code).first
    )()

    if not telegram_user:
        await message.answer("❌ Неверный код привязки. Попробуйте ещё раз.")
        return

    if await sync_to_async(
        TelegramUser.objects.filter(chat_id=message.from_user.id).exists
    )():
        await message.answer(
            "⚠️ Этот Telegram аккаунт уже привязан к другому пользователю."
        )
        return

    username = await sync_to_async(lambda: telegram_user.user.username)()
    telegram_user.chat_id = message.from_user.id
    await sync_to_async(telegram_user.save)()

    await message.answer(
        f"✅ Отлично! Вы привязали Telegram к аккаунту {username}\n\n"
        "Теперь можете добавлять расходы прямо здесь!",
        reply_markup=get_main_menu_keyboard(),
    )
    logger.info(f"User {username} linked Telegram chat_id={message.from_user.id}")
