import logging
from asgiref.sync import sync_to_async
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message

from telegram_bot.models import TelegramUser
from telegram_bot.keyboards import get_main_menu_keyboard

router = Router()
logger = logging.getLogger(__name__)

CATEGORY_LABELS = {
    "food": "Еда",
    "transport": "Транспорт",
    "entertainment": "Развлечения",
    "health": "Здоровье",
    "shopping": "Покупки",
    "bills": "Счета",
    "bad_habits": "Вредные привычки",
    "other": "Другое",
}


@router.message(Command("menu"))
@router.message(F.text == "📋 Меню")
async def cmd_menu(message: Message):
    if not await check_registration(message):
        return

    await message.answer("📋 Главное меню:", reply_markup=get_main_menu_keyboard())


@router.message(Command("stats"))
@router.message(F.text == "📊 Статистика")
async def cmd_stats(message: Message):
    if not await check_registration(message):
        return

    telegram_user = await sync_to_async(TelegramUser.objects.get)(
        chat_id=message.from_user.id
    )

    from expenses.models import Expense
    from django.db.models import Sum
    from datetime import datetime, timedelta

    today = datetime.now().date()
    month_start = today.replace(day=1)

    month_total = (
        await sync_to_async(
            lambda: Expense.objects.filter(
                user=telegram_user.user, date__gte=month_start
            ).aggregate(total=Sum("amount"))["total"]
        )()
        or 0
    )

    week_total = (
        await sync_to_async(
            lambda: Expense.objects.filter(
                user=telegram_user.user, date__gte=today - timedelta(days=7)
            ).aggregate(total=Sum("amount"))["total"]
        )()
        or 0
    )

    recent = await sync_to_async(
        lambda: list(
            Expense.objects.filter(user=telegram_user.user).order_by("-date")[:5]
        )
    )()

    text = f"📊 Статистика за {today.strftime('%B %Y')}\n\n"
    text += f"💰 За месяц: {month_total} ₽\n"
    text += f"📅 За неделю: {week_total} ₽\n\n"
    text += "🧾 Последние расходы:\n"

    for exp in recent:
        category_label = CATEGORY_LABELS.get(exp.category, exp.category)
        text += f"• {exp.amount} ₽ — {category_label} ({exp.date.strftime('%d.%m')})\n"

    await message.answer(text, reply_markup=get_main_menu_keyboard())


@router.message(Command("help"))
@router.message(F.text == "❓ Помощь")
async def cmd_help(message: Message):
    await message.answer(
        "❓ Справка по командам:\n\n"
        "/start — Начать работу\n"
        "/add — Добавить расход\n"
        "/menu — Главное меню\n"
        "/stats — Статистика\n"
        "/help — Эта справка\n\n"
        "💡 Добавить расход можно:\n"
        "• Текстом: «Купил продукты 1500 карта»\n"
        "• 🎤 Голосовым сообщением!\n\n"
        "После голосового — нажмите ✅ Подтвердить"
    )


async def check_registration(message: Message) -> bool:
    if not await sync_to_async(
        TelegramUser.objects.filter(chat_id=message.from_user.id).exists
    )():
        await message.answer("⚠️ Сначала привяжите аккаунт через /start")
        return False
    return True
