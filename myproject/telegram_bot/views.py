import logging
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from aiogram.types import Update

logger = logging.getLogger(__name__)


@csrf_exempt
def webhook_view(request):
    if request.method == "POST":
        return JsonResponse(
            {"ok": True, "message": "Webhook endpoint - use bot.py for polling"}
        )
    return JsonResponse({"error": "Method not allowed"}, status=405)
