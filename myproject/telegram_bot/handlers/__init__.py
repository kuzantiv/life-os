from telegram_bot.handlers.start import router as start_router
from telegram_bot.handlers.expense import router as expense_router
from telegram_bot.handlers.menu import router as menu_router
from telegram_bot.handlers.voice import router as voice_router

routers = [start_router, menu_router, expense_router, voice_router]
