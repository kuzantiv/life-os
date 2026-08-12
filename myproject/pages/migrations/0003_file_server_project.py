from django.db import migrations

NEW_PROJECTS = [
    {
        "name": "Файловый сервер",
        "description": "Личное хранилище для семьи: файлы, фильмы, общий доступ",
        "url": "/files/",
        "icon": "📁",
        "order": 2,
    },
]


def add_file_server_project(apps, schema_editor):
    Project = apps.get_model("pages", "Project")
    for data in NEW_PROJECTS:
        Project.objects.get_or_create(
            url=data["url"],
            defaults={
                "name": data["name"],
                "description": data["description"],
                "icon": data["icon"],
                "order": data["order"],
            },
        )


def remove_file_server_project(apps, schema_editor):
    Project = apps.get_model("pages", "Project")
    Project.objects.filter(url="/files/").delete()


class Migration(migrations.Migration):

    dependencies = [
        ("pages", "0002_default_projects"),
    ]

    operations = [
        migrations.RunPython(add_file_server_project, remove_file_server_project),
    ]
