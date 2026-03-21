from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)


def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="💰 Добавить расход")],
            [KeyboardButton(text="📊 Статистика")],
            [KeyboardButton(text="📋 Меню")],
            [KeyboardButton(text="❓ Помощь")],
        ],
        resize_keyboard=True,
    )


def get_category_keyboard() -> InlineKeyboardMarkup:
    categories = [
        ("🍔 Еда", "cat_еда"),
        ("🚗 Транспорт", "cat_транспорт"),
        ("🎬 Развлечения", "cat_развлечения"),
        ("💊 Здоровье", "cat_здоровье"),
        ("👕 Одежда", "cat_одежда"),
        ("🏠 Дом", "cat_дом"),
        (
            "📱 Связь",
            "cat_связь",
        ),
        ("🎁 Подарки", "cat_подарки"),
        ("📦 Другое", "cat_другое"),
    ]

    buttons = [
        [InlineKeyboardButton(text=name, callback_data=data)]
        for name, data in categories
    ]

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_payment_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💵 Наличные", callback_data="pay_наличные")],
            [InlineKeyboardButton(text="💳 Карта", callback_data="pay_карта")],
        ]
    )


def get_confirm_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ Подтвердить")],
            [KeyboardButton(text="❌ Отмена")],
        ],
        resize_keyboard=True,
    )
