import json
import logging
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Update

from telegram_bot.config import bot_config

logger = logging.getLogger(__name__)

bot = Bot(token=bot_config.TOKEN)
dp = Dispatcher()


@csrf_exempt
def webhook_view(request):
    if request.method == "POST":
        try:
            update = Update.model_validate_json(request.body)
            dp.feed_update(bot, update)
        except Exception as e:
            logger.error(f"Webhook error: {e}")
        return JsonResponse({"ok": True})
    return JsonResponse({"error": "Method not allowed"}, status=405)
