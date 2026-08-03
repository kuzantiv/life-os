from django.db import migrations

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
]


def create_default_projects(apps, schema_editor):
    Project = apps.get_model("pages", "Project")
    for data in DEFAULT_PROJECTS:
        Project.objects.get_or_create(
            url=data["url"],
            defaults={
                "name": data["name"],
                "description": data["description"],
                "icon": data["icon"],
                "order": data["order"],
            },
        )


def remove_default_projects(apps, schema_editor):
    Project = apps.get_model("pages", "Project")
    urls = [data["url"] for data in DEFAULT_PROJECTS]
    Project.objects.filter(url__in=urls).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("pages", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_default_projects, remove_default_projects),
    ]
