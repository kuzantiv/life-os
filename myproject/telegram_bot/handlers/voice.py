import logging
from asgiref.sync import sync_to_async
from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from telegram_bot.models import TelegramUser
from telegram_bot.keyboards import get_main_menu_keyboard, get_confirm_keyboard

router = Router()
logger = logging.getLogger(__name__)


class VoiceState(StatesGroup):
    waiting_for_confirmation = State()


@router.message(F.voice)
async def handle_voice(message: Message, state: FSMContext):
    if not await check_registration(message):
        return

    if not message.from_user or not message.voice:
        return

    transcription = getattr(message.voice, "transcription", None)

    if not transcription:
        await message.answer(
            "❌ Голосовое сообщение не было распознано Telegram.\n\n"
            "Попробуйте:\n"
            "1. Записать голосовое ещё раз\n"
            "2. Или введите расход текстом"
        )
        return

    await state.update_data(
        recognized_text=transcription,
    )

    await message.answer(
        f'🎤 Я услышал:\n\n"{transcription}"\n\n✅ Подтверждаете?',
        reply_markup=get_confirm_keyboard(),
    )
    await state.set_state(VoiceState.waiting_for_confirmation)


@router.message(F.text == "✅ Подтвердить")
async def confirm_expense(message: Message, state: FSMContext):
    data = await state.get_data()
    recognized_text = data.get("recognized_text", "")

    if not recognized_text:
        await message.answer("❌ Что-то пошло не так. Попробуйте снова.")
        await state.clear()
        return

    from telegram_bot.handlers.expense import parse_expense_text, save_expense

    parsed = parse_expense_text(recognized_text)

    if not parsed:
        await message.answer(
            f'❌ Не удалось распознать сумму из: "{recognized_text}"\n\n'
            "Попробуйте произнести сумму ещё раз."
        )
        await state.clear()
        return

    original_message = type(
        "obj", (object,), {"text": recognized_text, "from_user": message.from_user}
    )()
    await save_expense(original_message, parsed)
    await state.clear()


@router.message(F.text == "❌ Отмена")
async def cancel_expense(message: Message, state: FSMContext):
    await message.answer(
        "❌ Отменено. Напишите заново.", reply_markup=get_main_menu_keyboard()
    )
    await state.clear()


async def check_registration(message: Message) -> bool:
    if not await sync_to_async(
        TelegramUser.objects.filter(chat_id=message.from_user.id).exists
    )():
        await message.answer("⚠️ Сначала привяжите аккаунт через /start")
        return False
    return True
