from .models import Project

DEFAULT_PROJECTS = [
    {
        "name": "Трекер расходов",
        "description": "Учет расходов с кэшбеком, статистикой и Telegram-ботом",
        "url": "/expenses/",
        "icon": "💰",
        "order": 0,
    },
    {
        "name": "Кузантив Караоке",
        "description": "Личный каталог песен для караоке: категории, бары, наборы песен",
        "url": "/karaoke/",
        "icon": "🎤",
        "order": 1,
    },
    {
        "name": "Файловый сервер",
        "description": "Личное хранилище для семьи: файлы, фильмы, общий доступ",
        "url": "/files/",
        "icon": "📁",
        "order": 2,
    },
]


def ensure_default_projects():
    """Создать дефолтные проекты, если в базе их вообще нет."""
    if Project.objects.exists():
        return
    for data in DEFAULT_PROJECTS:
        Project.objects.create(**data)
