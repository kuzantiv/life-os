import logging
import re
from datetime import datetime
from asgiref.sync import sync_to_async
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from telegram_bot.models import TelegramUser
from telegram_bot.keyboards import get_main_menu_keyboard, get_category_keyboard

router = Router()
logger = logging.getLogger(__name__)


class ExpenseState(StatesGroup):
    waiting_for_expense = State()
    waiting_for_amount = State()
    waiting_for_category = State()


CATEGORY_KEYWORDS = {
    "food": [
        "еда",
        "продукты",
        "супермаркет",
        "магазин",
        "обед",
        "ужин",
        "завтрак",
        "сигареты",
    ],
    "transport": ["транспорт", "автобус", "метро", "такси", "бензин", "заправка"],
    "entertainment": ["кино", "театр", "концерт", "игры", "развлечения"],
    "health": ["аптека", "врач", "медицина", "больница"],
    "shopping": ["одежда", "обувь", "магазин одежды"],
    "bills": ["дом", "ремонт", "мебель", "хозяйство", "связь", "телефон", "интернет"],
    "bad_habits": ["сигареты", "алкоголь"],
    "other": [],
}


def parse_expense_text(text: str) -> dict | None:
    text = text.lower().strip()

    amount_match = re.search(r"(\d+[\.,]?\d*)\s*(руб|р|₽)?", text)
    if not amount_match:
        return None

    amount = float(amount_match.group(1).replace(",", "."))

    category = "другое"
    for cat, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in text:
                category = cat
                break
        if category != "другое":
            break

    payment_method = "наличные"
    if any(word in text for word in ["карта", "картой", "bank", "visa", "mastercard"]):
        payment_method = "карта"

    return {"amount": amount, "category": category, "payment_method": payment_method}


@router.message(Command("add"))
@router.message(F.text == "💰 Добавить расход")
async def cmd_add_expense(message: Message, state: FSMContext):
    if not await check_registration(message):
        return

    await message.answer(
        "💰 Введите расход в свободной форме:\n\n"
        "Пример: Купил продукты 1500 карта\n\n"
        "Или просто сумму: 500"
    )
    await state.set_state(ExpenseState.waiting_for_amount)


@router.message(F.text.regexp(r"\d"))
async def handle_expense_text(message: Message, state: FSMContext):
    """Handle any text containing a number - treat as expense input"""
    if not await check_registration(message):
        return

    if not message.text:
        return

    parsed = parse_expense_text(message.text)

    if not parsed:
        return

    await save_expense(message, parsed)
    await state.clear()


async def process_amount_input(message: Message, state: FSMContext):
    await message.answer("🏷️ Выберите категорию:", reply_markup=get_category_keyboard())
    await state.set_state(ExpenseState.waiting_for_category)


@router.message(ExpenseState.waiting_for_amount)
async def handle_amount(message: Message, state: FSMContext):
    if not message.text:
        return

    parsed = parse_expense_text(message.text)

    if not parsed:
        await message.answer("❌ Не удалось распознать сумму. Введите число.")
        return

    await save_expense(message, parsed)
    await state.clear()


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


async def save_expense(message: Message, parsed: dict):
    from django.contrib.auth.models import User
    from expenses.models import Expense

    telegram_user = await sync_to_async(TelegramUser.objects.get)(
        chat_id=message.from_user.id
    )

    user_id = telegram_user.user_id
    user = await sync_to_async(User.objects.get)(id=user_id)

    expense = await sync_to_async(Expense.objects.create)(
        user=user,
        item=message.text[:200] if message.text else "Расход",
        amount=parsed["amount"],
        category=parsed["category"],
    )

    category_label = CATEGORY_LABELS.get(parsed["category"], parsed["category"])

    await message.answer(
        f"✅ Расход сохранён!\n\n"
        f"💵 Сумма: {parsed['amount']} ₽\n"
        f"🏷️ Категория: {category_label}",
        reply_markup=get_main_menu_keyboard(),
    )
    logger.info(f"Expense saved: user={user.username}, amount={parsed['amount']}")


async def check_registration(message: Message) -> bool:
    if not await sync_to_async(
        TelegramUser.objects.filter(chat_id=message.from_user.id).exists
    )():
        await message.answer("⚠️ Сначала привяжите аккаунт через /start")
        return False
    return True
