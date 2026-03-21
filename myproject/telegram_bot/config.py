import os
from dataclasses import dataclass


@dataclass
class BotConfig:
    TOKEN: str = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    WEBHOOK_URL: str = os.environ.get("TELEGRAM_WEBHOOK_URL", "")
    ADMIN_CHAT_IDS: list[int] = None

    def __post_init__(self):
        if self.ADMIN_CHAT_IDS is None:
            admin_ids = os.environ.get("TELEGRAM_ADMIN_CHAT_IDS", "")
            self.ADMIN_CHAT_IDS = [
                int(x.strip()) for x in admin_ids.split(",") if x.strip()
            ]


bot_config = BotConfig()
