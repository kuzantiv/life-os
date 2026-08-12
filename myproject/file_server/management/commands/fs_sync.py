from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from file_server.sync import sync_disk


class Command(BaseCommand):
    help = "Импортирует файлы, положенные в FILE_SERVER_ROOT напрямую, в базу."

    def add_arguments(self, parser):
        parser.add_argument(
            "--user",
            default=None,
            help="Имя пользователя, который будет указан как загрузивший файлы.",
        )

    def handle(self, *args, **options):
        owner = None
        if options["user"]:
            owner = User.objects.filter(username=options["user"]).first()
            if owner is None:
                self.stderr.write(f"Пользователь «{options['user']}» не найден.")
                return
        imported = sync_disk(owner=owner)
        if imported:
            self.stdout.write(f"Импортировано файлов: {len(imported)}")
            for name in imported:
                self.stdout.write(f"  • {name}")
        else:
            self.stdout.write("Новых файлов на диске нет.")
