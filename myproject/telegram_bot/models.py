import secrets
from django.db import models
from django.contrib.auth.models import User


class TelegramUser(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="telegram")
    chat_id = models.BigIntegerField(unique=True, null=True, blank=True)
    link_code = models.CharField(max_length=32, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.link_code:
            self.link_code = secrets.token_hex(16)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} ({self.chat_id})"
